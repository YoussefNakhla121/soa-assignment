from contextlib import contextmanager
from datetime import datetime

import mysql.connector
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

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


def doctor_to_json(row):
    return {
        "doctor_id": row["doctor_id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "consultation_fee": round(float(row["consultation_fee"]), 2),
        "room": row["room"],
    }


def slot_to_json(row):
    return {
        "slot_id": row["slot_id"],
        "doctor_id": row["doctor_id"],
        "slot_date": row["slot_date"].isoformat(),
        "start_time": (datetime.min + row["start_time"]).strftime("%H:%M"),
        "status": row["status"],
    }


def get_slot(cursor, slot_id):
    cursor.execute(
        "SELECT slot_id, doctor_id, slot_date, start_time, status FROM slots WHERE slot_id = %s",
        (slot_id,),
    )
    return cursor.fetchone()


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
    return jsonify({"service": "doctor", "status": "UP"})


@app.get("/api/doctors")
def list_doctors():
    specialty = request.args.get("specialty", "")
    try:
        with get_cursor() as (_conn, cursor):
            if specialty:
                cursor.execute(
                    "SELECT doctor_id, name, specialty, consultation_fee, room FROM doctors WHERE specialty = %s ORDER BY doctor_id",
                    (specialty,),
                )
            else:
                cursor.execute(
                    "SELECT doctor_id, name, specialty, consultation_fee, room FROM doctors ORDER BY doctor_id",
                    (),
                )
            return jsonify([doctor_to_json(row) for row in cursor.fetchall()])
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.get("/api/doctors/<int:doctor_id>")
def get_doctor(doctor_id):
    try:
        with get_cursor() as (_conn, cursor):
            cursor.execute(
                "SELECT doctor_id, name, specialty, consultation_fee, room FROM doctors WHERE doctor_id = %s",
                (doctor_id,),
            )
            doctor = cursor.fetchone()
            if doctor is None:
                return errors.error(
                    404, "NOT_FOUND", f"Doctor {doctor_id} not found"
                )
            return jsonify(doctor_to_json(doctor))
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.get("/api/doctors/<int:doctor_id>/slots")
def list_doctor_slots(doctor_id):
    date_text = request.args.get("date")
    try:
        with get_cursor() as (_conn, cursor):
            cursor.execute(
                "SELECT doctor_id FROM doctors WHERE doctor_id = %s",
                (doctor_id,),
            )
            if cursor.fetchone() is None:
                return errors.error(
                    404, "NOT_FOUND", f"Doctor {doctor_id} not found"
                )

            slot_date = None
            if date_text is not None:
                try:
                    parsed_date = datetime.strptime(date_text, "%Y-%m-%d")
                    if parsed_date.strftime("%Y-%m-%d") != date_text:
                        raise ValueError
                    slot_date = parsed_date.date()
                except ValueError:
                    return errors.error(
                        400,
                        "VALIDATION_ERROR",
                        "Date must use the YYYY-MM-DD format",
                    )

            if slot_date is not None:
                cursor.execute(
                    "SELECT slot_id, doctor_id, slot_date, start_time, status FROM slots WHERE doctor_id = %s AND status = 'AVAILABLE' AND slot_date = %s ORDER BY slot_date, start_time",
                    (doctor_id, slot_date),
                )
            else:
                cursor.execute(
                    "SELECT slot_id, doctor_id, slot_date, start_time, status FROM slots WHERE doctor_id = %s AND status = 'AVAILABLE' ORDER BY slot_date, start_time",
                    (doctor_id,),
                )
            return jsonify([slot_to_json(row) for row in cursor.fetchall()])
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.get("/api/slots/<int:slot_id>")
def get_slot_by_id(slot_id):
    try:
        with get_cursor() as (_conn, cursor):
            slot = get_slot(cursor, slot_id)
            if slot is None:
                return errors.error(404, "NOT_FOUND", f"Slot {slot_id} not found")
            return jsonify(slot_to_json(slot))
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.put("/api/slots/<int:slot_id>/reserve")
def reserve_slot(slot_id):
    try:
        with get_cursor() as (conn, cursor):
            cursor.execute(
                "UPDATE slots SET status='BOOKED' WHERE slot_id=%s AND status='AVAILABLE'",
                (slot_id,),
            )
            conn.commit()
            if cursor.rowcount == 0:
                slot = get_slot(cursor, slot_id)
                if slot is None:
                    return errors.error(
                        404, "NOT_FOUND", f"Slot {slot_id} not found"
                    )
                return errors.error(
                    409,
                    "SLOT_NOT_AVAILABLE",
                    f"Slot {slot_id} is already booked",
                )

            slot = get_slot(cursor, slot_id)
            return jsonify(slot_to_json(slot))
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@app.put("/api/slots/<int:slot_id>/release")
def release_slot(slot_id):
    try:
        with get_cursor() as (conn, cursor):
            cursor.execute(
                "UPDATE slots SET status='AVAILABLE' WHERE slot_id=%s AND status='BOOKED'",
                (slot_id,),
            )
            conn.commit()
            if cursor.rowcount == 0:
                slot = get_slot(cursor, slot_id)
                if slot is None:
                    return errors.error(
                        404, "NOT_FOUND", f"Slot {slot_id} not found"
                    )
                return errors.error(
                    409, "INVALID_STATUS", f"Slot {slot_id} is not booked"
                )

            slot = get_slot(cursor, slot_id)
            return jsonify(slot_to_json(slot))
    except mysql.connector.Error:
        app.logger.exception("Database error")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, debug=False)
