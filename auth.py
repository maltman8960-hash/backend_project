
from functools import wraps
from datetime import datetime, timedelta, timezone

import jwt
from flask import request, jsonify, current_app, g


def create_access_token(user_id, username):
    """Create a signed JWT access token."""

    secret = current_app.config.get("JWT_SECRET")
    algorithm = current_app.config.get("JWT_ALG", "HS256")
    lifetime = current_app.config.get("JWT_LIFETIME_SECONDS", 3600)

    if not secret:
        raise RuntimeError("JWT_SECRET is not configured")

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "username": username,
        "iat": now,
        "exp": now + timedelta(seconds=lifetime)
    }

    token = jwt.encode(
        payload,
        secret,
        algorithm=algorithm
    )

    return token


def token_required(f):
    """Protect a route by requiring a valid Bearer JWT."""

    @wraps(f)
    def decorated(*args, **kwargs):

        auth_header = request.headers.get("Authorization")

        if not auth_header:
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "Authorization header is required"
            }), 401

        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "Authorization header must use Bearer token"
            }), 401

        token = parts[1]

        secret = current_app.config.get("JWT_SECRET")
        algorithm = current_app.config.get("JWT_ALG", "HS256")

        if not secret:
            raise RuntimeError("JWT_SECRET is not configured")

        try:
            payload = jwt.decode(
                token,
                secret,
                algorithms=[algorithm]
            )

            user_id = int(payload["sub"])

        except jwt.ExpiredSignatureError:
            return jsonify({
                "code": "TOKEN_EXPIRED",
                "message": "Your access token has expired"
            }), 401

        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
            return jsonify({
                "code": "INVALID_TOKEN",
                "message": "Invalid or malformed access token"
            }), 401

        # Store authenticated user ID for protected routes.
        g.current_user_id = user_id

        return f(*args, **kwargs)

    return decorated
