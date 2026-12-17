from contextlib import contextmanager
from datetime import datetime
from http import HTTPStatus

import mysql.connector
from flask import Blueprint, current_app, jsonify, request

import config
import errors
from service_client import ServiceDown, call_service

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
    has_patient = "patient_id" in request.args
    has_doctor = "doctor_id" in request.args

    if not has_patient and not has_doctor:
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "A patient_id or doctor_id with date must be provided",
        )

    if has_patient and has_doctor:
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "Provide only one filter: patient_id or doctor_id with date",
        )

    if has_patient:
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

    doctor_id_text = request.args.get("doctor_id", "")
    if not doctor_id_text.isascii() or not doctor_id_text.isdecimal():
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "doctor_id must be a positive integer",
        )

    doctor_id = int(doctor_id_text)
    if doctor_id <= 0:
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "doctor_id must be a positive integer",
        )

    date_text = request.args.get("date")
    if date_text is None:
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "date is required",
        )
    try:
        parsed_date = datetime.strptime(date_text, "%Y-%m-%d")
        if parsed_date.strftime("%Y-%m-%d") != date_text:
            raise ValueError
    except ValueError:
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "Date must use the YYYY-MM-DD format",
        )

    try:
        with get_cursor() as cursor:
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id, reason,
                       status, created_at
                FROM appointments
                WHERE doctor_id = %s
                """,
                (doctor_id,),
            )
            appointments = cursor.fetchall()
    except mysql.connector.Error:
        current_app.logger.exception("Database error fetching appointments")
        return errors.error(500, "INTERNAL_ERROR", "Database error")

    slot_cache = {}
    result = []
    for appointment in appointments:
        slot_id = appointment["slot_id"]
        if slot_id not in slot_cache:
            try:
                status, slot = call_service(
                    "GET",
                    f"{config.DOCTOR_URL}/api/slots/{slot_id}",
                )
            except ServiceDown:
                return errors.error(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "SERVICE_UNAVAILABLE",
                    "Doctor service unavailable",
                )
            if (
                status != HTTPStatus.OK
                or not isinstance(slot, dict)
                or not isinstance(slot.get("slot_date"), str)
                or not slot["slot_date"]
                or not isinstance(slot.get("start_time"), str)
                or not slot["start_time"]
            ):
                return errors.error(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "SERVICE_UNAVAILABLE",
                    "Invalid response from Doctor service",
                )
            slot_cache[slot_id] = slot

        slot = slot_cache[slot_id]
        if slot["slot_date"] == date_text:
            item = appointment_to_json(appointment)
            item["slot_date"] = slot["slot_date"]
            item["start_time"] = slot["start_time"]
            result.append(item)

    result.sort(key=lambda item: item["start_time"])
    return jsonify(result)
