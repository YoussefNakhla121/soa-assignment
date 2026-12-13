from contextlib import contextmanager
from http import HTTPStatus
import math

import mysql.connector
from flask import Blueprint, current_app, jsonify, request

import config
import errors
from service_client import ServiceDown, call_service

book_bp = Blueprint("appointment_book", __name__)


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


def release_slot(slot_id):
    try:
        call_service(
            "PUT",
            f"{config.DOCTOR_URL}/api/slots/{slot_id}/release",
        )
    except ServiceDown:
        current_app.logger.warning(
            "Could not release doctor slot %s during booking compensation",
            slot_id,
        )


def service_unavailable():
    return errors.error(
        HTTPStatus.SERVICE_UNAVAILABLE,
        "SERVICE_UNAVAILABLE",
        "A required service is unavailable",
    )


def is_positive_integer(value):
    return type(value) is int and value > 0


def numeric_amounts(invoice):
    values = {}
    for field in ("total", "insurance_covered", "booking_fee"):
        value = invoice.get(field)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
        ):
            return None
        try:
            amount = float(value)
        except OverflowError:
            return None
        if not math.isfinite(amount):
            return None
        values[field] = round(amount, 2)
    return values


def insert_appointment(patient_id, doctor_id, slot_id, reason):
    with get_cursor() as (conn, cursor):
        try:
            cursor.execute(
                """
                INSERT INTO appointments (
                    patient_id, doctor_id, slot_id, reason, status
                )
                VALUES (%s, %s, %s, %s, 'CONFIRMED')
                """,
                (patient_id, doctor_id, slot_id, reason),
            )
            appointment_id = cursor.lastrowid
            conn.commit()
            return appointment_id
        except Exception:
            conn.rollback()
            raise


def cancel_appointment(appointment_id):
    with get_cursor() as (conn, cursor):
        try:
            cursor.execute(
                """
                UPDATE appointments
                SET status = 'CANCELLED'
                WHERE appointment_id = %s
                """,
                (appointment_id,),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise


@book_bp.post("/api/appointments/book")
def book_appointment():
    try:
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return errors.error(
                HTTPStatus.BAD_REQUEST,
                "VALIDATION_ERROR",
                "Request body must be a JSON object",
            )

        patient_id = body.get("patient_id")
        doctor_id = body.get("doctor_id")
        slot_id = body.get("slot_id")
        for field, value in (
            ("patient_id", patient_id),
            ("doctor_id", doctor_id),
            ("slot_id", slot_id),
        ):
            if not is_positive_integer(value):
                return errors.error(
                    HTTPStatus.BAD_REQUEST,
                    "VALIDATION_ERROR",
                    f"{field} must be a positive integer",
                )

        reason = body.get("reason")
        if (
            not isinstance(reason, str)
            or not reason.strip()
            or len(reason) > 255
        ):
            return errors.error(
                HTTPStatus.BAD_REQUEST,
                "VALIDATION_ERROR",
                "reason must be a non-empty string of at most 255 characters",
            )

        try:
            patient_status, patient = call_service(
                "GET",
                f"{config.PATIENT_URL}/api/patients/{patient_id}",
            )
        except ServiceDown:
            return service_unavailable()
        if patient_status == HTTPStatus.NOT_FOUND:
            return errors.error(
                HTTPStatus.NOT_FOUND,
                "NOT_FOUND",
                f"Patient {patient_id} not found",
            )
        if patient_status != HTTPStatus.OK or not isinstance(patient, dict):
            return service_unavailable()

        try:
            slot_status, slot = call_service(
                "GET",
                f"{config.DOCTOR_URL}/api/slots/{slot_id}",
            )
        except ServiceDown:
            return service_unavailable()
        if slot_status == HTTPStatus.NOT_FOUND:
            return errors.error(
                HTTPStatus.NOT_FOUND,
                "NOT_FOUND",
                f"Slot {slot_id} not found",
            )
        if (
            slot_status != HTTPStatus.OK
            or not isinstance(slot, dict)
            or not is_positive_integer(slot.get("doctor_id"))
        ):
            return service_unavailable()
        if slot["doctor_id"] != doctor_id:
            return errors.error(
                HTTPStatus.BAD_REQUEST,
                "VALIDATION_ERROR",
                "The slot does not belong to the requested doctor",
            )

        try:
            doctor_status, doctor = call_service(
                "GET",
                f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
            )
        except ServiceDown:
            return service_unavailable()
        if doctor_status == HTTPStatus.NOT_FOUND:
            return errors.error(
                HTTPStatus.NOT_FOUND,
                "NOT_FOUND",
                f"Doctor {doctor_id} not found",
            )
        if (
            doctor_status != HTTPStatus.OK
            or not isinstance(doctor, dict)
            or not is_positive_integer(doctor.get("doctor_id"))
            or doctor["doctor_id"] != doctor_id
            or not isinstance(doctor.get("name"), str)
            or not doctor["name"].strip()
            or not isinstance(doctor.get("room"), str)
            or not doctor["room"].strip()
        ):
            return service_unavailable()

        try:
            reserve_status, reserved_slot = call_service(
                "PUT",
                f"{config.DOCTOR_URL}/api/slots/{slot_id}/reserve",
            )
        except ServiceDown:
            return service_unavailable()
        if reserve_status == HTTPStatus.CONFLICT:
            return errors.error(
                HTTPStatus.CONFLICT,
                "SLOT_NOT_AVAILABLE",
                f"Slot {slot_id} is not available",
            )
        if reserve_status == HTTPStatus.NOT_FOUND:
            return errors.error(
                HTTPStatus.NOT_FOUND,
                "NOT_FOUND",
                f"Slot {slot_id} not found",
            )
        if (
            reserve_status != HTTPStatus.OK
            or not isinstance(reserved_slot, dict)
            or not is_positive_integer(reserved_slot.get("slot_id"))
            or reserved_slot["slot_id"] != slot_id
            or not isinstance(reserved_slot.get("slot_date"), str)
            or not reserved_slot["slot_date"]
            or not isinstance(reserved_slot.get("start_time"), str)
            or not reserved_slot["start_time"]
        ):
            return service_unavailable()

        try:
            appointment_id = insert_appointment(
                patient_id,
                doctor_id,
                slot_id,
                reason,
            )
        except Exception:
            current_app.logger.exception("Database error creating appointment")
            release_slot(slot_id)
            return errors.error(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "INTERNAL_ERROR",
                "Database error",
            )

        invoice_request = {
            "appointment_id": appointment_id,
            "patient_id": patient_id,
            "doctor_id": doctor_id,
        }
        try:
            invoice_status, invoice = call_service(
                "POST",
                f"{config.BILLING_URL}/api/billing/invoices",
                json=invoice_request,
            )
        except ServiceDown:
            invoice_status, invoice = None, None

        amounts = (
            numeric_amounts(invoice)
            if invoice_status == HTTPStatus.CREATED and isinstance(invoice, dict)
            else None
        )
        if amounts is None:
            release_slot(slot_id)
            cancel_appointment(appointment_id)
            return service_unavailable()

        notification = "FAILED"
        try:
            notification_status, _ = call_service(
                "POST",
                f"{config.NOTIFICATION_URL}/api/notifications/send",
                json={
                    "appointment_id": appointment_id,
                    "type": "CONFIRMED",
                },
            )
            if notification_status == HTTPStatus.CREATED:
                notification = "SENT"
        except Exception:
            current_app.logger.exception(
                "Could not send confirmation notification for appointment %s",
                appointment_id,
            )

        return jsonify(
            {
                "appointment_id": appointment_id,
                "status": "CONFIRMED",
                "doctor": {
                    "doctor_id": doctor["doctor_id"],
                    "name": doctor["name"],
                    "room": doctor["room"],
                },
                "slot": {
                    "slot_id": reserved_slot["slot_id"],
                    "slot_date": reserved_slot["slot_date"],
                    "start_time": reserved_slot["start_time"],
                },
                "invoice": amounts,
                "notification": notification,
            }
        ), HTTPStatus.CREATED
    except Exception:
        current_app.logger.exception("Unexpected error while booking appointment")
        return errors.error(
            HTTPStatus.INTERNAL_SERVER_ERROR,
            "INTERNAL_ERROR",
            "Unexpected server error",
        )
