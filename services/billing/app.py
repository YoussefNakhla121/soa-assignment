from contextlib import contextmanager

import mysql.connector
from flask import Flask, jsonify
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


def plan_to_json(row):
    return {
        "plan_code": row["plan_code"],
        "plan_name": row["plan_name"],
        "coverage_percent": round(float(row["coverage_percent"]), 2),
        "max_coverage": round(float(row["max_coverage"]), 2),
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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, debug=False)