from http import HTTPStatus

import mysql.connector
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

import config
import errors
from book_routes import book_bp, get_cursor
from read_routes import appointment_to_json, read_bp
from service_client import ServiceDown, call_service

app = Flask(__name__)
app.register_blueprint(read_bp)
app.register_blueprint(book_bp)


def set_status(conn, cursor, appointment_id, from_status, to_status):
    cursor.execute(
        """
        UPDATE appointments
        SET status = %s
        WHERE appointment_id = %s AND status = %s
        """,
        (to_status, appointment_id, from_status),
    )
    conn.commit()
    return cursor.rowcount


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
    return jsonify({"service": "appointment", "status": "UP"})


@app.put("/api/appointments/<int:appointment_id>/cancel")
def cancel_appointment(appointment_id):
    try:
        with get_cursor() as (conn, cursor):
            # Step 1: Change only a confirmed appointment.
            if set_status(
                conn, cursor, appointment_id, "CONFIRMED", "CANCELLED"
            ) == 0:
                cursor.execute(
                    """
                    SELECT appointment_id, patient_id, doctor_id, slot_id,
                           reason, status, created_at
                    FROM appointments
                    WHERE appointment_id = %s
                    """,
                    (appointment_id,),
                )
                appointment = cursor.fetchone()
                if appointment is None:
                    return errors.error(
                        HTTPStatus.NOT_FOUND,
                        "NOT_FOUND",
                        f"Appointment {appointment_id} not found",
                    )
                return errors.error(
                    HTTPStatus.CONFLICT,
                    "INVALID_STATUS",
                    f"Appointment {appointment_id} is {appointment['status']}, "
                    "only CONFIRMED appointments can be cancelled",
                )

            # Step 2: Read the slot needed by the Doctor Service.
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id,
                       reason, status, created_at
                FROM appointments
                WHERE appointment_id = %s
                """,
                (appointment_id,),
            )
            appointment = cursor.fetchone()
            if appointment is None:
                return errors.error(
                    HTTPStatus.NOT_FOUND,
                    "NOT_FOUND",
                    f"Appointment {appointment_id} not found",
                )
            slot_id = appointment["slot_id"]

            # Step 3: Release the Doctor Service slot.
            try:
                release_status, _ = call_service(
                    "PUT",
                    f"{config.DOCTOR_URL}/api/slots/{slot_id}/release",
                )
            except ServiceDown:
                release_status = None
            if release_status not in (
                HTTPStatus.OK,
                HTTPStatus.CONFLICT,
            ):
                # Undo: Restore the appointment because the slot was not released.
                set_status(
                    conn, cursor, appointment_id, "CANCELLED", "CONFIRMED"
                )
                return errors.error(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "SERVICE_UNAVAILABLE",
                    "Could not release the slot, appointment was not cancelled",
                )

            # Step 4: Cancel the Billing Service invoice.
            try:
                billing_status, _ = call_service(
                    "PUT",
                    f"{config.BILLING_URL}/api/billing/invoices/"
                    f"{appointment_id}/cancel",
                )
            except ServiceDown:
                billing_status = None
            if billing_status not in (
                HTTPStatus.OK,
                HTTPStatus.CONFLICT,
            ):
                # Undo: Reserve the released slot again, best effort.
                try:
                    reserve_status, _ = call_service(
                        "PUT",
                        f"{config.DOCTOR_URL}/api/slots/{slot_id}/reserve",
                    )
                    if reserve_status != HTTPStatus.OK:
                        app.logger.error(
                            "Could not re-reserve doctor slot %s after "
                            "invoice cancellation failed (status %s)",
                            slot_id,
                            reserve_status,
                        )
                except ServiceDown:
                    app.logger.error(
                        "Could not re-reserve doctor slot %s after "
                        "invoice cancellation failed",
                        slot_id,
                    )

                # Undo: Restore the appointment after attempting to reserve its slot.
                set_status(
                    conn, cursor, appointment_id, "CANCELLED", "CONFIRMED"
                )
                return errors.error(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "SERVICE_UNAVAILABLE",
                    "Could not cancel the invoice, appointment was not cancelled",
                )

            # Step 5: Send a cancellation notification without blocking success.
            try:
                notification_status, _ = call_service(
                    "POST",
                    f"{config.NOTIFICATION_URL}/api/notifications/send",
                    json={
                        "appointment_id": appointment_id,
                        "type": "CANCELLED",
                    },
                )
                if notification_status != HTTPStatus.CREATED:
                    app.logger.warning(
                        "Could not send cancellation notification for "
                        "appointment %s (status %s)",
                        appointment_id,
                        notification_status,
                    )
            except Exception:
                app.logger.warning(
                    "Could not send cancellation notification for "
                    "appointment %s",
                    appointment_id,
                    exc_info=True,
                )

            # Step 6: Return the appointment in the existing JSON shape.
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id,
                       reason, status, created_at
                FROM appointments
                WHERE appointment_id = %s
                """,
                (appointment_id,),
            )
            appointment = cursor.fetchone()
            if appointment is None:
                return errors.error(
                    HTTPStatus.NOT_FOUND,
                    "NOT_FOUND",
                    f"Appointment {appointment_id} not found",
                )
            return jsonify(appointment_to_json(appointment))
    except mysql.connector.Error:
        app.logger.exception("Database error cancelling appointment")
        return errors.error(
            HTTPStatus.INTERNAL_SERVER_ERROR,
            "INTERNAL_ERROR",
            "Database error",
        )


@app.put("/api/appointments/<int:appointment_id>/complete")
def complete_appointment(appointment_id):
    try:
        with get_cursor() as (conn, cursor):
            # Step 1: Change only a confirmed appointment.
            if set_status(
                conn, cursor, appointment_id, "CONFIRMED", "COMPLETED"
            ) == 0:
                cursor.execute(
                    """
                    SELECT appointment_id, status
                    FROM appointments
                    WHERE appointment_id = %s
                    """,
                    (appointment_id,),
                )
                appointment = cursor.fetchone()
                if appointment is None:
                    return errors.error(
                        HTTPStatus.NOT_FOUND,
                        "NOT_FOUND",
                        f"Appointment {appointment_id} not found",
                    )
                return errors.error(
                    HTTPStatus.CONFLICT,
                    "INVALID_STATUS",
                    f"Appointment {appointment_id} is {appointment['status']}, "
                    "only CONFIRMED appointments can be completed",
                )

            # Step 2: Read the patient needed by the Patient Service.
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id,
                       reason, status, created_at
                FROM appointments
                WHERE appointment_id = %s
                """,
                (appointment_id,),
            )
            appointment = cursor.fetchone()
            if appointment is None:
                return errors.error(
                    HTTPStatus.NOT_FOUND,
                    "NOT_FOUND",
                    f"Appointment {appointment_id} not found",
                )
            patient_id = appointment["patient_id"]

            # Step 3: Add one completed visit in the Patient Service.
            try:
                patient_status, _ = call_service(
                    "PUT",
                    f"{config.PATIENT_URL}/api/patients/{patient_id}/visits",
                )
            except ServiceDown:
                patient_status = None
            if patient_status != HTTPStatus.OK:
                # Undo: Restore the appointment because the visit was not updated.
                set_status(
                    conn, cursor, appointment_id, "COMPLETED", "CONFIRMED"
                )
                return errors.error(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    "SERVICE_UNAVAILABLE",
                    "Could not update the patient's visits, "
                    "appointment was not completed",
                )

            # Step 4: Send a completion notification without blocking success.
            try:
                notification_status, _ = call_service(
                    "POST",
                    f"{config.NOTIFICATION_URL}/api/notifications/send",
                    json={
                        "appointment_id": appointment_id,
                        "type": "COMPLETED",
                    },
                )
                if notification_status != HTTPStatus.CREATED:
                    app.logger.warning(
                        "Could not send completion notification for "
                        "appointment %s (status %s)",
                        appointment_id,
                        notification_status,
                    )
            except Exception:
                app.logger.warning(
                    "Could not send completion notification for "
                    "appointment %s",
                    appointment_id,
                    exc_info=True,
                )

            # Step 5: Return the appointment in the existing JSON shape.
            cursor.execute(
                """
                SELECT appointment_id, patient_id, doctor_id, slot_id,
                       reason, status, created_at
                FROM appointments
                WHERE appointment_id = %s
                """,
                (appointment_id,),
            )
            appointment = cursor.fetchone()
            if appointment is None:
                return errors.error(
                    HTTPStatus.NOT_FOUND,
                    "NOT_FOUND",
                    f"Appointment {appointment_id} not found",
                )
            return jsonify(appointment_to_json(appointment))
    except mysql.connector.Error:
        app.logger.exception("Database error completing appointment")
        return errors.error(
            HTTPStatus.INTERNAL_SERVER_ERROR,
            "INTERNAL_ERROR",
            "Database error",
        )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, debug=False)
