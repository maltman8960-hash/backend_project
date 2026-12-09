from flask import jsonify


def error_response(error, message, status):
    return jsonify({
        "error": error,
        "message": message
    }), status