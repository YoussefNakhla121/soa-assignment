from flask import jsonify


def error(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status
