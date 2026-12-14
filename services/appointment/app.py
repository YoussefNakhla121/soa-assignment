from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

import config
import errors
from book_routes import book_bp
from read_routes import read_bp

app = Flask(__name__)
app.register_blueprint(read_bp)
app.register_blueprint(book_bp)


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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, debug=False)
