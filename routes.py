
from flask import Blueprint, request, jsonify, g, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError

from . import db
from .models import User
from .auth import token_required, create_access_token

main_bp = Blueprint("main", __name__)


# -------------------------
# REGISTER
# -------------------------

@main_bp.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "A JSON object is required"
        }), 400

   
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not all(isinstance(value, str) for value in (username, email, password)):
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "Username, email, and password are required"
        }), 400

    username = username.strip()
    email = email.strip()

    if not username or not email or not password:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "Username, email, and password are required"
        }), 400

    if len(username) > 80 or len(email) > 120 or len(password) < 8:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "Username or email is too long, or password is too short"
        }), 400

    user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password)
    )

    db.session.add(user)

    try:
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        existing_username = User.query.filter_by(
            username=username
        ).first()

        if existing_username:
            return jsonify({
                "code": "USERNAME_TAKEN",
                "message": "Username already in use"
            }), 409

        return jsonify({
            "code": "EMAIL_TAKEN",
            "message": "Email address already in use"
        }), 409

    return jsonify({
        "id": user.id,
        "username": user.username,
        "email": user.email
    }), 201


# -------------------------
# LOGIN
# -------------------------

@main_bp.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "A JSON object is required"
        }), 400

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "Username and password are required"
        }), 400

    user = User.query.filter_by(username=username.strip()).first()

    if user is None or not check_password_hash(
        user.password_hash, password
    ):
        return jsonify({
            "code": "UNAUTHORIZED",
            "message": "Invalid username or password"
        }), 401

    expires_in = current_app.config.get(
    "JWT_LIFETIME_SECONDS", 3600
)

    access_token = create_access_token(
        user_id=user.id,
        username=user.username
    )

    return jsonify({
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": expires_in,
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email
        }
    }), 200


# -------------------------
# GET MY PROFILE
# -------------------------

@main_bp.route("/users/me", methods=["GET"])
@token_required
def get_my_profile():

    user = db.session.get(User, g.current_user_id)

    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "User not found"
        }), 404

    return jsonify({
        "id": user.id,
        "username": user.username,
        "email": user.email
    }), 200


# -------------------------
# UPDATE MY PROFILE
# -------------------------

@main_bp.route("/users/me", methods=["PATCH"])
@token_required
def update_my_profile():

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "A JSON object is required"
        }), 400

    if set(data.keys()) != {"email"}:
        return jsonify({
            "code": "FORBIDDEN",
            "message": "You cannot update protected or unsupported fields"
        }), 403

    email = data.get("email")

    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "A valid email is required"
        }), 400

    email = email.strip()

    if len(email) > 120:
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "Email address is too long"
        }), 400

    user = db.session.get(User, g.current_user_id)

    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "User not found"
        }), 404

    user.email = email

    try:
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "code": "EMAIL_TAKEN",
            "message": "Email address is already in use"
        }), 409

    return jsonify({
        "message": "Profile updated successfully",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email
        }
    }), 200
