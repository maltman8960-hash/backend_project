
from datetime import datetime, timezone

from flask import (
    Blueprint,
    request,
    jsonify,
    g
)

from sqlalchemy.exc import IntegrityError

from . import db
from .models import User, Event, Booking
from .auth import token_required, admin_required
from .errors import error_response

main_bp = Blueprint("main", __name__)





# HEALTH CHECK
@main_bp.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy"
    }), 200


# GET CURRENT USER
@main_bp.route("/users/me", methods=["GET"])
@token_required
def get_current_user():

    return jsonify(
        g.current_user.to_dict()
    ), 200


# UPDATE CURRENT USER
# UPDATE EVENT
@main_bp.route("/events/<int:event_id>", methods=["PATCH"])
@token_required
def update_event(event_id):

    event = db.session.get(Event, event_id)

    # Check whether the event exists
    if event is None:
        return error_response(
            "not_found",
            "Event not found",
            404
        )

    # Check event ownership
    if event.user_id != g.current_user_id:
        return error_response(
            "forbidden",
            "You do not own this event",
            403
        )

    # Validate the requested changes
    try:
        values = validate_event(
            request.get_json(silent=True),
            partial=True
        )
    except ValueError as exc:
        return error_response(
            "validation_error",
            str(exc),
            400
        )

    # Prevent capacity from falling below existing bookings
    if "capacity" in values:
        booking_count = Booking.query.filter_by(
            event_id=event.id
        ).count()

        if values["capacity"] < booking_count:
            return error_response(
                "conflict",
                "Capacity cannot be below existing bookings",
                409
            )

    # Apply validated changes
    for field, value in values.items():
        setattr(event, field, value)

    db.session.commit()

    return jsonify(event.to_dict()), 200


# GET ALL USERS - ADMIN ONLY
@main_bp.route("/users", methods=["GET"])
@admin_required
def get_users():

    users = User.query.all()

    return jsonify([
        user.to_dict() for user in users
    ]), 200


# VALIDATE EVENT DATA
def validate_event(data, partial=False):

    if not isinstance(data, dict) or not data:
        raise ValueError("JSON object is required")

    allowed = {
        "title",
        "description",
        "location",
        "event_date",
        "capacity"
    }

    if set(data) - allowed:
        raise ValueError("Unsupported event fields")

    required = {
        "title",
        "location",
        "event_date",
        "capacity"
    }

    if not partial:
        for field in sorted(required):
            if field not in data:
                raise ValueError(
                    f"{field} is required"
                )

    result = {}

    for field, limit in (
        ("title", 150),
        ("location", 200)
    ):
        if field in data:
            value = data[field]

            if (
                not isinstance(value, str)
                or not value.strip()
                or len(value.strip()) > limit
            ):
                raise ValueError(f"Invalid {field}")

            result[field] = value.strip()

    if "description" in data:
        if not isinstance(data["description"], str):
            raise ValueError("Invalid description")

        result["description"] = data["description"]

    if "capacity" in data:
        capacity = data["capacity"]

        if type(capacity) is not int or capacity < 1:
            raise ValueError(
                "Capacity must be a positive integer"
            )

        result["capacity"] = capacity

    if "event_date" in data:
        try:
            event_date = datetime.fromisoformat(
                data["event_date"].replace("Z", "+00:00")
            )

            if event_date.tzinfo is not None:
                event_date = event_date.astimezone(
                    timezone.utc
                ).replace(tzinfo=None)

            result["event_date"] = event_date

        except (ValueError, TypeError, AttributeError):
            raise ValueError(
                "Event date must use ISO format"
            )

    return result




# GET SINGLE EVENT

@main_bp.route("/events", methods=["GET"])
@token_required
def get_events():

    # Read pagination parameters
    try:
        page = int(request.args.get("page", "1"))
        per_page = int(request.args.get("per_page", "10"))

    except ValueError:
        return error_response(
            "validation_error",
            "page and per_page must be integers",
            400
        )

    # Validate positive integers
    if page < 1 or per_page < 1:
        return error_response(
            "validation_error",
            "page and per_page must be positive integers",
            400
        )

    # Enforce maximum page size
    if per_page > 50:
        return error_response(
            "validation_error",
            "per_page cannot exceed 50",
            400
        )

    # Query only events owned by the authenticated user
    query = Event.query.filter_by(
        user_id=g.current_user_id
    ).order_by(Event.event_date, Event.id)

    # Apply pagination
    pagination = query.paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    # Return pagination metadata and serialized events
    return jsonify({
        "page": page,
        "per_page": per_page,
        "total": pagination.total,
        "pages": pagination.pages,
        "items": [
            event.to_dict()
            for event in pagination.items
        ]
    }), 200


# CREATE EVENT - ADMIN ONLY
@main_bp.route("/events", methods=["POST"])
@token_required
def create_event():

    try:
        values = validate_event(
            request.get_json(silent=True)
        )

    except ValueError as exc:
        return error_response(
            "validation_error",
            str(exc),
            400
        )

    event = Event(user_id=g.current_user_id, **values)

    db.session.add(event)
    db.session.commit()

    return jsonify(event.to_dict()), 201


# UPDATE EVENT - ADMIN ONLY

# DELETE EVENT

@main_bp.route("/events/<int:event_id>", methods=["DELETE"])
@token_required
def delete_event(event_id):

    event = db.session.get(Event, event_id)

    if event is None:
        return error_response(
            "not_found", "Event not found", 404
        )

    if event.user_id != g.current_user_id:
        return error_response(
            "forbidden", "You do not own this event", 403
        )

    db.session.delete(event)
    db.session.commit()

    return "", 204

# CREATE BOOKING
@main_bp.route("/bookings", methods=["POST"])
@token_required
def create_booking():

    data = request.get_json(silent=True)

    if (
        not isinstance(data, dict)
        or set(data) != {"event_id"}
        or type(data["event_id"]) is not int
    ):
        return error_response(
            "validation_error",
            "An integer event_id is required",
            400
        )

    event = db.session.get(
        Event,
        data["event_id"]
    )

    if event is None:
        return jsonify({
            "error": "Not found"
        }), 404

    existing = Booking.query.filter_by(
        user_id=g.current_user_id,
        event_id=event.id
    ).first()

    if existing:
        return error_response(
            "conflict",
            "You already booked this event",
            409
        )

    if event.event_date <= datetime.now(timezone.utc).replace(
        tzinfo=None
    ):
        return error_response(
            "conflict",
            "This event has already started",
            409
        )

    if len(event.bookings) >= event.capacity:
        return error_response(
            "conflict",
            "Event is fully booked",
            409
        )

    booking = Booking(
        user_id=g.current_user_id,
        event_id=event.id
    )

    try:
        db.session.add(booking)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return error_response(
            "conflict",
            "Booking could not be created",
            409
        )

    return jsonify(booking.to_dict()), 201


# GET MY BOOKINGS
@main_bp.route("/bookings", methods=["GET"])
@token_required
def get_bookings():

    bookings = Booking.query.filter_by(
        user_id=g.current_user_id
    ).all()

    return jsonify([
        booking.to_dict() for booking in bookings
    ]), 200


# GET SINGLE BOOKING
@main_bp.route(
    "/bookings/<int:booking_id>",
    methods=["GET"]
)
@token_required
def get_booking(booking_id):

    booking = db.session.get(
        Booking,
        booking_id
    )

    if booking is None:
        return jsonify({
            "error": "Not found"
        }), 404

    if booking.user_id != g.current_user_id:
        return error_response(
            "forbidden",
            "You do not own this booking",
            403
        )

    return jsonify(booking.to_dict()), 200


# CANCEL BOOKING
@main_bp.route(
    "/bookings/<int:booking_id>",
    methods=["DELETE"]
)
@token_required
def cancel_booking(booking_id):

    booking = db.session.get(
        Booking,
        booking_id
    )

    if booking is None:
        return jsonify({
            "error": "Not found"
        }), 404

    if booking.user_id != g.current_user_id:
        return error_response(
            "forbidden",
            "You do not own this booking",
            403
        )

    db.session.delete(booking)
    db.session.commit()

    return "", 204

# GET SINGLE EVENT
@main_bp.route("/events/<int:event_id>", methods=["GET"])
@token_required
def get_event(event_id):

    # Look up the event by ID
    event = db.session.get(Event, event_id)

    # Check whether the event exists
    if event is None:
        return error_response(
            "not_found",
            "Event not found",
            404
        )

    # Check event ownership
    if event.user_id != g.current_user_id:
        return error_response(
            "forbidden",
            "You do not own this event",
            403
        )

    # Return the event
    return jsonify(event.to_dict()), 200