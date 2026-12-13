from contextlib import contextmanager

import mysql.connector
from flask import Blueprint, current_app, jsonify, request

import config
import errors

read_bp = Blueprint("appointment_read", __name__)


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
        yield cursor
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            conn.close()


def appointment_to_json(row):
    created_at = row["created_at"]
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"],
        "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


@read_bp.get("/api/appointments/<int:appointment_id>")
def get_appointment(appointment_id):
    try:
        with get_cursor() as cursor:
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id, reason,
                       status, created_at
                FROM appointments
                WHERE appointment_id = %s
                """,
                (appointment_id,),
            )
            appointment = cursor.fetchone()
            if appointment is None:
                return errors.error(
                    404,
                    "NOT_FOUND",
                    f"Appointment {appointment_id} not found",
                )
            return jsonify(appointment_to_json(appointment))
    except mysql.connector.Error:
        current_app.logger.exception("Database error fetching appointment")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


@read_bp.get("/api/appointments")
def list_patient_appointments():
    patient_id_text = request.args.get("patient_id", "")
    if not patient_id_text.isascii() or not patient_id_text.isdecimal():
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "patient_id must be a positive integer",
        )

    patient_id = int(patient_id_text)
    if patient_id <= 0:
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "patient_id must be a positive integer",
        )

    try:
        with get_cursor() as cursor:
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id, reason,
                       status, created_at
                FROM appointments
                WHERE patient_id = %s
                ORDER BY created_at DESC, appointment_id DESC
                """,
                (patient_id,),
            )
            return jsonify(
                [appointment_to_json(row) for row in cursor.fetchall()]
            )
    except mysql.connector.Error:
        current_app.logger.exception("Database error fetching appointments")
        return errors.error(500, "INTERNAL_ERROR", "Database error")
