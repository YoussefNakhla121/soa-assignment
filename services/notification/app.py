from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config
import errors

app = Flask(__name__)


class NotificationError(Exception):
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


def request_service_json(url, service_name):
    try:
        response = requests.get(url, timeout=config.TIMEOUT)
    except requests.RequestException as exc:
        raise NotificationError(
            503, "SERVICE_UNAVAILABLE", f"{service_name} service unavailable"
        ) from exc

    if response.status_code == 404:
        raise NotificationError(
            404, "NOT_FOUND", f"Resource not found in {service_name} service"
        )
    if response.status_code != 200:
        raise NotificationError(
            503, "SERVICE_UNAVAILABLE", f"{service_name} service unavailable"
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise NotificationError(
            503, "SERVICE_UNAVAILABLE", f"{service_name} service unavailable"
        ) from exc
    if not isinstance(data, dict):
        raise NotificationError(
            503, "SERVICE_UNAVAILABLE", f"{service_name} service unavailable"
        )
    return data


def required_text(data, field, service_name):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise NotificationError(
            503, "SERVICE_UNAVAILABLE", f"{service_name} service unavailable"
        )
    return value.strip()


def appointment_data(appointment_id):
    data = request_service_json(
        f"{config.APPOINTMENT_URL}/api/appointments/{appointment_id}",
        "Appointment",
    )
    try:
        patient_id = data["patient_id"]
        doctor_id = data["doctor_id"]
        slot_id = data["slot_id"]
        if any(
            type(value) is not int or value <= 0
            for value in (patient_id, doctor_id, slot_id)
        ):
            raise TypeError
    except (KeyError, TypeError):
        raise NotificationError(
            503, "SERVICE_UNAVAILABLE", "Appointment service unavailable"
        )
    return patient_id, doctor_id, slot_id


def get_notification_details(patient_id, doctor_id, slot_id, appointment_id, kind):
    patient = request_service_json(
        f"{config.PATIENT_URL}/api/patients/{patient_id}",
        "Patient",
    )
    patient_name = required_text(patient, "name", "Patient")
    patient_email = required_text(patient, "email", "Patient")
    patient_phone = required_text(patient, "phone", "Patient")

    doctor = request_service_json(
        f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
        "Doctor",
    )
    doctor_name = required_text(doctor, "name", "Doctor")
    room = required_text(doctor, "room", "Doctor")

    slot = request_service_json(
        f"{config.DOCTOR_URL}/api/slots/{slot_id}",
        "Doctor",
    )
    slot_date = required_text(slot, "slot_date", "Doctor")
    start_time = required_text(slot, "start_time", "Doctor")

    total = None
    if kind == "CONFIRMED":
        invoice = request_service_json(
            f"{config.BILLING_URL}/api/billing/invoices/{appointment_id}",
            "Billing",
        )
        try:
            total = Decimal(str(invoice["total"]))
            if not total.is_finite():
                raise InvalidOperation
        except (KeyError, InvalidOperation, TypeError, ValueError):
            raise NotificationError(
                503, "SERVICE_UNAVAILABLE", "Billing service unavailable"
            )

    return {
        "patient_name": patient_name,
        "patient_email": patient_email,
        "patient_phone": patient_phone,
        "doctor_name": doctor_name,
        "room": room,
        "slot_date": slot_date,
        "start_time": start_time,
        "total": total,
    }


def build_messages(appointment_id, kind, details):
    clinic = config.CLINIC_NAME
    date_time = f"{details['slot_date']} {details['start_time']}"
    if kind == "CONFIRMED":
        amount = f"{details['total']:.2f} EGP"
        subject = f"[{clinic}] Appointment #{appointment_id} confirmed"
        body = (
            f"Dear {details['patient_name'].split()[0]}, your appointment with "
            f"{details['doctor_name']} is on {details['slot_date']} at "
            f"{details['start_time']}, room {details['room']}. Amount due: {amount}."
        )
        sms = (
            f"{clinic}: Appt #{appointment_id} confirmed {date_time}. Pay {amount}."
        )
    else:
        labels = {
            "CANCELLED": ("cancelled", "has been cancelled"),
            "COMPLETED": ("completed", "has been completed"),
            "RESCHEDULED": ("rescheduled", "has been rescheduled"),
        }
        short_label, sentence = labels[kind]
        subject = f"[{clinic}] Appointment #{appointment_id} {short_label}"
        body = (
            f"Dear {details['patient_name'].split()[0]}, your appointment with "
            f"{details['doctor_name']} on {date_time} in room {details['room']} "
            f"{sentence}."
        )
        sms = (
            f"{clinic}: Appt #{appointment_id} {short_label} {date_time}, "
            f"room {details['room']}."
        )

    return sms, subject, body


def log_notifications(appointment_id, patient_id, kind, subject, body, sms):
    conn = get_db()
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.executemany(
            """
            INSERT INTO notification_log
                (appointment_id, patient_id, channel, type, message)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                (appointment_id, patient_id, "EMAIL", kind, f"{subject}\n{body}"),
                (appointment_id, patient_id, "SMS", kind, sms),
            ),
        )
        conn.commit()
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            conn.close()


def notification_to_json(row):
    sent_at = row["sent_at"]
    if isinstance(sent_at, (datetime, date)):
        sent_at = (
            sent_at.isoformat(sep=" ")
            if isinstance(sent_at, datetime)
            else sent_at.isoformat()
        )
    return {
        "notification_id": row["notification_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "channel": row["channel"],
        "type": row["type"],
        "message": row["message"],
        "sent_at": sent_at,
    }


@app.errorhandler(HTTPException)
def handle_http_exception(exception):
    code_map = {400: "BAD_REQUEST", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return errors.error(
        exception.code,
        code_map.get(exception.code, "HTTP_ERROR"),
        exception.description,
    )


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
    return jsonify({"service": "notification", "status": "UP"})


@app.post("/api/notifications/send")
def send_notification():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return errors.error(
            400, "VALIDATION_ERROR", "Request body must be a JSON object"
        )

    appointment_id = body.get("appointment_id")
    kind = body.get("type")
    if type(appointment_id) is not int or appointment_id <= 0:
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "appointment_id must be a positive integer",
        )
    allowed_types = {"CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"}
    if not isinstance(kind, str) or kind not in allowed_types:
        return errors.error(
            400,
            "VALIDATION_ERROR",
            "type must be CONFIRMED, CANCELLED, COMPLETED, or RESCHEDULED",
        )

    try:
        patient_id, doctor_id, slot_id = appointment_data(appointment_id)
        details = get_notification_details(
            patient_id, doctor_id, slot_id, appointment_id, kind
        )
        sms, subject, email_body = build_messages(appointment_id, kind, details)
        log_notifications(
            appointment_id,
            patient_id,
            kind,
            subject,
            email_body,
            sms,
        )
    except NotificationError as exc:
        return errors.error(exc.status, exc.code, exc.message)
    except mysql.connector.Error:
        app.logger.exception("Database error logging notifications")
        return errors.error(500, "INTERNAL_ERROR", "Database error")

    print(f"EMAIL TO: {details['patient_email']}", flush=True)
    print(f"Subject: {subject}", flush=True)
    print(f"Body: {email_body}", flush=True)
    print(f"SMS TO: {details['patient_phone']} | {sms}", flush=True)
    return jsonify({"logged": 2}), 201


@app.get("/api/notifications")
def list_notifications():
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
        with get_cursor() as (_conn, cursor):
            cursor.execute(
                """
                SELECT notification_id, appointment_id, patient_id, channel,
                       type, message, sent_at
                FROM notification_log
                WHERE patient_id = %s
                ORDER BY sent_at DESC, notification_id DESC
                """,
                (patient_id,),
            )
            return jsonify(
                [notification_to_json(row) for row in cursor.fetchall()]
            )
    except mysql.connector.Error:
        app.logger.exception("Database error fetching notifications")
        return errors.error(500, "INTERNAL_ERROR", "Database error")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, debug=False)
