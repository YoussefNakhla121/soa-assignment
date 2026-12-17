from contextlib import contextmanager

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

import config
import errors

app = Flask(__name__)


def get_db():
    return mysql.connector.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
    )


@contextmanager
def get_cursor():
    conn = get_db()
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True, buffered=True)
        yield conn, cursor
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            conn.close()


def patient_to_json(row):
    return {
        "patient_id": row["patient_id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "insurance_plan_code": row["insurance_plan_code"],
        "completed_visits": int(row["completed_visits"]),
    }


@app.errorhandler(HTTPException)
def handle_http_exception(e):
    code_map = {400: "BAD_REQUEST", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return errors.error(e.code, code_map.get(e.code, "HTTP_ERROR"), e.description)


@app.errorhandler(404)
def handle_not_found(_exception):
    return errors.error(404, "NOT_FOUND", "Resource not found")


@app.errorhandler(405)
def handle_method_not_allowed(_exception):
    return errors.error(405, "METHOD_NOT_ALLOWED", "Method not allowed")


@app.errorhandler(500)
def handle_internal_error(_exception):
    return errors.error(500, "INTERNAL_ERROR", "Unexpected server error")


@app.get("/health")
def health():
    return jsonify({"service": "patient", "status": "UP"})


def validate_insurance_plan(plan_code):
    normalized = plan_code.strip().upper()
    if not normalized:
        return None, errors.error(400, "BAD_REQUEST", "Invalid insurance plan code")
    try:
        resp = requests.get(
            f"{config.BILLING_URL}/api/billing/plans/{normalized}", timeout=3
        )
    except requests.RequestException:
        app.logger.exception("Failed to contact Billing service")
        return None, errors.error(
            503, "SERVICE_UNAVAILABLE", "Billing service unreachable"
        )

    if resp.status_code == 404:
        return None, errors.error(
            400, "INVALID_INSURANCE_PLAN", f"Insurance plan '{normalized}' not found"
        )
    if resp.status_code != 200:
        return None, errors.error(
            502, "UPSTREAM_ERROR", "Unexpected response from Billing service"
        )
    return normalized, None


@app.post("/api/patients/register")
def register_patient():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""
    raw_plan = data.get("insurance_plan_code")

    if not name:
        return errors.error(
            400, "VALIDATION_ERROR", "Name must not be empty"
        )
    if "@" not in email:
        return errors.error(
            400, "VALIDATION_ERROR", "Email must contain @"
        )
    if len(phone) != 11 or not phone.startswith("01") or not phone.isdigit():
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "Phone must be 11 digits starting with 01",
        )
    if len(password) < 6:
        return errors.error(
            400, "VALIDATION_ERROR", "Password must be at least 6 characters"
        )

    plan_code = None
    if raw_plan is not None and str(raw_plan).strip() != "":
        plan_code, plan_err = validate_insurance_plan(str(raw_plan))
        if plan_err is not None:
            return plan_err

    password_hash = generate_password_hash(password)

    try:
        with get_cursor() as (conn, cursor):
            cursor.execute(
                """
                INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code, completed_visits)
                VALUES (%s, %s, %s, %s, %s, 0)
                """,
                (name, email, phone, password_hash, plan_code),
            )
            patient_id = cursor.lastrowid
            conn.commit()

            cursor.execute(
                """
                SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
                FROM patients WHERE patient_id = %s
                """,
                (patient_id,),
            )
            row = cursor.fetchone()
            return jsonify(patient_to_json(row)), 201
    except mysql.connector.IntegrityError:
        return errors.error(
            409, "EMAIL_EXISTS", "A patient with that email already exists"
        )
    except mysql.connector.Error:
        app.logger.exception("Database error during patient registration")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.post("/api/patients/login")
def login_patient():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return errors.error(
            400, "VALIDATION_ERROR", "email and password are required"
        )

    try:
        with get_cursor() as (_conn, cursor):
            cursor.execute(
                """
                SELECT patient_id, name, email, phone, password_hash, insurance_plan_code, completed_visits
                FROM patients WHERE email = %s
                """,
                (email,),
            )
            row = cursor.fetchone()
            if row is None or not check_password_hash(row["password_hash"], password):
                return errors.error(
                    401, "INVALID_CREDENTIALS", "Invalid email or password"
                )
            return jsonify({
                "patient_id": row["patient_id"],
                "name": row["name"],
            })
    except mysql.connector.Error:
        app.logger.exception("Database error during login")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.get("/api/patients/<int:patient_id>")
def get_patient(patient_id):
    try:
        with get_cursor() as (_conn, cursor):
            cursor.execute(
                """
                SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
                FROM patients WHERE patient_id = %s
                """,
                (patient_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return errors.error(404, "NOT_FOUND", "Patient not found")
            return jsonify(patient_to_json(row))
    except mysql.connector.Error:
        app.logger.exception("Database error fetching patient")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.get("/api/patients/<int:patient_id>/appointments")
def get_patient_appointments(patient_id):
    try:
        with get_cursor() as (_conn, cursor):
            cursor.execute(
                """
                SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
                FROM patients WHERE patient_id = %s
                """,
                (patient_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return errors.error(404, "NOT_FOUND", "Patient not found")
    except mysql.connector.Error:
        app.logger.exception("Database error fetching patient")
        return errors.error(500, "INTERNAL_ERROR", "Database error")

    try:
        response = requests.get(
            f"{config.APPOINTMENT_URL}/api/appointments",
            params={"patient_id": patient_id},
            timeout=3,
        )
    except requests.RequestException:
        app.logger.exception("Failed to contact Appointment service")
        return errors.error(
            503, "SERVICE_UNAVAILABLE", "Appointment service unreachable"
        )

    if response.status_code != 200:
        return errors.error(
            503, "SERVICE_UNAVAILABLE", "Appointment service unavailable"
        )

    try:
        appointments = response.json()
    except ValueError:
        return errors.error(
            503, "SERVICE_UNAVAILABLE", "Invalid response from Appointment service"
        )
    if not isinstance(appointments, list):
        return errors.error(
            503, "SERVICE_UNAVAILABLE", "Invalid response from Appointment service"
        )

    result = patient_to_json(row)
    result["appointments"] = appointments
    return jsonify(result)


@app.put("/api/patients/<int:patient_id>/visits")
def increment_visits(patient_id):
    try:
        with get_cursor() as (conn, cursor):
            cursor.execute(
                """
                UPDATE patients
                SET completed_visits = completed_visits + 1
                WHERE patient_id = %s
                """,
                (patient_id,),
            )
            if cursor.rowcount == 0:
                return errors.error(404, "NOT_FOUND", "Patient not found")
            conn.commit()

            cursor.execute(
                """
                SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
                FROM patients WHERE patient_id = %s
                """,
                (patient_id,),
            )
            row = cursor.fetchone()
            return jsonify(patient_to_json(row))
    except mysql.connector.Error:
        app.logger.exception("Database error updating visits")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, debug=False)