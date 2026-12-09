from .errors import error_response
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt

from flask import (
    Blueprint,
    request,
    jsonify,
    current_app,
    g
)

from sqlalchemy.exc import IntegrityError
from . import db
from .models import User


auth_bp = Blueprint("auth", __name__)


# TOKEN REQUIRED
def token_required(function):

    @wraps(function)
    def decorated(*args, **kwargs):

        header = request.headers.get(
            "Authorization", ""
        )

        parts = header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return error_response(
                "unauthorized",
                "Bearer token is required",
                401
            )

        token = parts[1]

        try:
            payload = jwt.decode(
                token,
                current_app.config["SECRET_KEY"],
                algorithms=["HS256"],
                options={
                    "require": ["exp", "sub"]
                }
            )

            user_id = int(payload["sub"])

        except jwt.ExpiredSignatureError:
            return error_response(
                "unauthorized",
                "Token has expired",
                401
            )

        except (jwt.InvalidTokenError, ValueError, TypeError):
            return error_response(
                "unauthorized",
                "Invalid token",
                401
            )

        user = db.session.get(User, user_id)

        if user is None:
            return error_response(
                "unauthorized",
                "User not found",
                401
            )

        g.current_user_id = user.id
        g.current_user = user

        return function(*args, **kwargs)

    return decorated


# ADMIN REQUIRED
def admin_required(function):

    @wraps(function)
    @token_required
    def decorated(*args, **kwargs):

        if g.current_user.role != "admin":
            return error_response(
                "forbidden",
                "Administrator access required",
                403
            )

        return function(*args, **kwargs)

    return decorated


# REGISTER
@auth_bp.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "validation_error",
            "JSON object is required",
            400
        )

    for field in ("username", "email", "password"):
        if (
            not isinstance(data.get(field), str)
            or not data[field].strip()
        ):
            return error_response(
                "validation_error",
                f"{field} is required",
                400
            )

    if set(data) - {"username", "email", "password"}:
        return error_response(
            "validation_error",
            "Unsupported registration fields",
            400
        )

    username = data["username"].strip()
    email = data["email"].strip().lower()
    password = data["password"]

    if len(username) > 80 or len(email) > 120:
        return error_response(
            "validation_error",
            "Username or email is too long",
            400
        )

    if "@" not in email:
        return error_response(
            "validation_error",
            "Invalid email address",
            400
        )

    if len(password) < 8:
        return error_response(
            "validation_error",
            "Password must be at least 8 characters",
            400
        )

    user = User(
        username=username,
        email=email,
        role="user"
    )

    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return error_response(
            "conflict",
            "Username or email already exists",
            409
        )

    return jsonify({
        "message": "User registered successfully",
        "user": user.to_dict()
    }), 201


# LOGIN
@auth_bp.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "validation_error",
            "JSON object is required",
            400
        )

    email = data.get("email")
    username = data.get("username")
    password = data.get("password")

    if (
        not isinstance(password, str)
        or not password
        or not (
            isinstance(email, str) and email.strip()
            or isinstance(username, str) and username.strip()
        )
    ):
        return error_response(
            "validation_error",
            "Email or username and password are required",
            400
        )

    if isinstance(email, str) and email.strip():
        user = User.query.filter_by(
            email=email.strip().lower()
        ).first()

    else:
        user = User.query.filter_by(
            username=username.strip()
        ).first()

    if user is None or not user.check_password(password):
        return error_response(
            "unauthorized",
            "Invalid credentials",
            401
        )

    lifetime = current_app.config[
        "JWT_LIFETIME_SECONDS"
    ]

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user.id),
        "iat": now,
        "exp": now + timedelta(seconds=lifetime)
    }

    token = jwt.encode(
        payload,
        current_app.config["SECRET_KEY"],
        algorithm="HS256"
    )

    return jsonify({
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": lifetime,
        "user": user.to_dict()
    }), 200
