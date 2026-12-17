from contextlib import contextmanager
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config
import errors

app = Flask(__name__)


class BillingError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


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


def plan_to_json(row):
    return {
        "plan_code": row["plan_code"],
        "plan_name": row["plan_name"],
        "coverage_percent": round(float(row["coverage_percent"]), 2),
        "max_coverage": round(float(row["max_coverage"]), 2),
    }


def invoice_to_json(row):
    return {
        "invoice_id": row["invoice_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "consultation_fee": float(row["consultation_fee"]),
        "loyalty_discount": float(row["loyalty_discount"]),
        "insurance_covered": float(row["insurance_covered"]),
        "booking_fee": float(row["booking_fee"]),
        "total": float(row["total"]),
        "status": row["status"],
    }


def validate_ids(body, fields):
    if not isinstance(body, dict):
        return None, errors.error(
            400,
            "VALIDATION_ERROR",
            "Request body must be a JSON object",
        )

    values = {}
    for field in fields:
        value = body.get(field)
        if type(value) is not int or value <= 0:
            return None, errors.error(
                400,
                "VALIDATION_ERROR",
                f"{field} must be a positive integer",
            )
        values[field] = value
    return values, None


def calculate_price(patient_id, doctor_id):
    # Step 1: Get the doctor's consultation fee.
    try:
        doctor_response = requests.get(
            f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
            timeout=config.TIMEOUT,
        )
    except requests.RequestException:
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Doctor service unavailable")
    if doctor_response.status_code == 404:
        raise BillingError(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    if doctor_response.status_code != 200:
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Doctor service unavailable")
    try:
        doctor_data = doctor_response.json()
        fee = Decimal(str(doctor_data["consultation_fee"]))
    except (InvalidOperation, KeyError, TypeError, ValueError):
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Doctor service unavailable")

    # Step 2: Get the patient's insurance plan and completed visits.
    try:
        patient_response = requests.get(
            f"{config.PATIENT_URL}/api/patients/{patient_id}",
            timeout=config.TIMEOUT,
        )
    except requests.RequestException:
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Patient service unavailable")
    if patient_response.status_code == 404:
        raise BillingError(404, "NOT_FOUND", f"Patient {patient_id} not found")
    if patient_response.status_code != 200:
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Patient service unavailable")
    try:
        patient_data = patient_response.json()
        plan_code = patient_data["insurance_plan_code"]
        completed_visits = patient_data["completed_visits"]
        if type(completed_visits) is not int:
            raise TypeError("completed_visits must be an integer")
    except (KeyError, TypeError, ValueError):
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Patient service unavailable")

    # Step 3: Treat any failed upstream response as unavailable.
    if not isinstance(fee, Decimal) or not fee.is_finite():
        raise BillingError(503, "SERVICE_UNAVAILABLE", "Doctor service unavailable")

    # Step 4: Look up any insurance plan in Billing's own table.
    coverage_percent = Decimal("0")
    max_coverage = Decimal("0")
    if plan_code:
        with get_cursor() as (_conn, cursor):
            cursor.execute(
                "SELECT plan_code, coverage_percent, max_coverage FROM insurance_plans WHERE plan_code = %s",
                (plan_code,),
            )
            plan = cursor.fetchone()
        if plan is None:
            raise BillingError(
                404,
                "NOT_FOUND",
                f"Insurance plan '{plan_code}' not found",
            )
        coverage_percent = Decimal(str(plan["coverage_percent"]))
        max_coverage = Decimal(str(plan["max_coverage"]))

    # Step 5: Calculate and round every monetary amount to cents.
    def money(value):
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    fee = money(fee)
    if completed_visits >= config.LOYALTY_THRESHOLD:
        loyalty_discount = money(
            fee * Decimal(str(config.LOYALTY_DISCOUNT_PERCENT)) / Decimal("100")
        )
    else:
        loyalty_discount = money(Decimal("0"))
    after_discount = money(fee - loyalty_discount)
    if plan_code:
        insurance_covered = money(
            min(
                after_discount * coverage_percent / Decimal("100"),
                max_coverage,
            )
        )
    else:
        insurance_covered = money(Decimal("0"))
    booking_fee = money(Decimal(str(config.BOOKING_FEE)))
    total = money(after_discount - insurance_covered + booking_fee)

    # Step 6: Return the shared calculation for quotes and invoices.
    return {
        "consultation_fee": fee,
        "loyalty_discount": loyalty_discount,
        "insurance_plan": plan_code,
        "insurance_covered": insurance_covered,
        "booking_fee": booking_fee,
        "total": total,
    }


def price_to_json(patient_id, doctor_id, price):
    return {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": float(price["consultation_fee"]),
        "loyalty_discount": float(price["loyalty_discount"]),
        "insurance_plan": price["insurance_plan"],
        "insurance_covered": float(price["insurance_covered"]),
        "booking_fee": float(price["booking_fee"]),
        "total": float(price["total"]),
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
    return jsonify({"service": "billing", "status": "UP"})


@app.get("/api/billing/plans/<plan_code>")
def get_plan(plan_code):
    normalized_code = plan_code.strip().upper()
    try:
        with get_cursor() as (_conn, cursor):
            cursor.execute(
                "SELECT plan_code, plan_name, coverage_percent, max_coverage FROM insurance_plans WHERE plan_code = %s",
                (normalized_code,),
            )
            plan = cursor.fetchone()
            if plan is None:
                return errors.error(
                    404, "NOT_FOUND", f"Insurance plan '{plan_code}' not found"
                )
            return jsonify(plan_to_json(plan))
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.post("/api/billing/quote")
def quote():
    ids, validation_error = validate_ids(
        request.get_json(silent=True),
        ("patient_id", "doctor_id"),
    )
    if validation_error is not None:
        return validation_error

    try:
        price = calculate_price(ids["patient_id"], ids["doctor_id"])
        return jsonify(price_to_json(ids["patient_id"], ids["doctor_id"], price))
    except BillingError as exc:
        return errors.error(exc.status, exc.code, exc.message)
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.post("/api/billing/invoices")
def create_invoice():
    ids, validation_error = validate_ids(
        request.get_json(silent=True),
        ("appointment_id", "patient_id", "doctor_id"),
    )
    if validation_error is not None:
        return validation_error

    try:
        price = calculate_price(ids["patient_id"], ids["doctor_id"])
        with get_cursor() as (conn, cursor):
            cursor.execute(
                """
                INSERT INTO invoices (
                    appointment_id, patient_id, consultation_fee,
                    loyalty_discount, insurance_covered, booking_fee, total
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    ids["appointment_id"],
                    ids["patient_id"],
                    price["consultation_fee"],
                    price["loyalty_discount"],
                    price["insurance_covered"],
                    price["booking_fee"],
                    price["total"],
                ),
            )
            conn.commit()
            invoice = {
                "invoice_id": cursor.lastrowid,
                "appointment_id": ids["appointment_id"],
                "patient_id": ids["patient_id"],
                "consultation_fee": price["consultation_fee"],
                "loyalty_discount": price["loyalty_discount"],
                "insurance_covered": price["insurance_covered"],
                "booking_fee": price["booking_fee"],
                "total": price["total"],
                "status": "ISSUED",
            }
        return jsonify(invoice_to_json(invoice)), 201
    except BillingError as exc:
        return errors.error(exc.status, exc.code, exc.message)
    except mysql.connector.errors.IntegrityError as exc:
        if exc.errno == 1062:
            return errors.error(
                409,
                "INVOICE_EXISTS",
                f"Appointment {ids['appointment_id']} already has an invoice",
            )
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.get("/api/billing/invoices/<int:appointment_id>")
def get_invoice(appointment_id):
    try:
        with get_cursor() as (_conn, cursor):
            cursor.execute(
                """
                SELECT invoice_id, appointment_id, patient_id, consultation_fee,
                       loyalty_discount, insurance_covered, booking_fee, total, status
                FROM invoices
                WHERE appointment_id = %s
                """,
                (appointment_id,),
            )
            invoice = cursor.fetchone()
            if invoice is None:
                return errors.error(
                    404,
                    "NOT_FOUND",
                    f"Invoice for appointment {appointment_id} not found",
                )
            return jsonify(invoice_to_json(invoice))
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.put("/api/billing/invoices/<int:appointment_id>/cancel")
def cancel_invoice(appointment_id):
    try:
        with get_cursor() as (conn, cursor):
            # The conditional update lets only one concurrent request cancel an issued invoice.
            cursor.execute(
                """
                UPDATE invoices
                SET status = 'CANCELLED'
                WHERE appointment_id = %s AND status = 'ISSUED'
                """,
                (appointment_id,),
            )
            conn.commit()
            if cursor.rowcount == 0:
                cursor.execute(
                    """
                    SELECT invoice_id, appointment_id, patient_id,
                           consultation_fee, loyalty_discount,
                           insurance_covered, booking_fee, total, status
                    FROM invoices
                    WHERE appointment_id = %s
                    """,
                    (appointment_id,),
                )
                invoice = cursor.fetchone()
                if invoice is None:
                    return errors.error(
                        404,
                        "NOT_FOUND",
                        f"Invoice for appointment {appointment_id} not found",
                    )
                return errors.error(
                    409,
                    "INVALID_STATUS",
                    f"Invoice for appointment {appointment_id} is already cancelled",
                )

            cursor.execute(
                """
                SELECT invoice_id, appointment_id, patient_id,
                       consultation_fee, loyalty_discount,
                       insurance_covered, booking_fee, total, status
                FROM invoices
                WHERE appointment_id = %s
                """,
                (appointment_id,),
            )
            invoice = cursor.fetchone()
            if invoice is None:
                return errors.error(
                    404,
                    "NOT_FOUND",
                    f"Invoice for appointment {appointment_id} not found",
                )
            return jsonify(invoice_to_json(invoice))
    except mysql.connector.Error:
        app.logger.exception("Database error cancelling invoice")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, debug=False)