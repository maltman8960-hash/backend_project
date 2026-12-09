
from datetime import datetime, timezone

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from . import db


# ==========================================
# USER MODEL
# ==========================================

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    username = db.Column(
        db.String(80),
        unique=True,
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="user",
        server_default="user"
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    # Relationship to events owned by this user
    events = db.relationship(
        "Event",
        back_populates="owner"
    )

    # Relationship to user bookings
    bookings = db.relationship(
        "Booking",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    # Hash password
    def set_password(self, password):
        self.password_hash = generate_password_hash(
            password
        )

    # Verify password
    def check_password(self, password):
        return check_password_hash(
            self.password_hash,
            password
        )

    # Convert user to dictionary
    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role
        }


# ==========================================
# EVENT MODEL
# ==========================================

class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Required event owner foreign key
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False,
        default=""
    )

    location = db.Column(
        db.String(200),
        nullable=False
    )

    event_date = db.Column(
        db.DateTime,
        nullable=False
    )

    capacity = db.Column(
        db.Integer,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    # Relationship to event owner
    owner = db.relationship(
        "User",
        back_populates="events"
    )

    # Relationship to event bookings
    bookings = db.relationship(
        "Booking",
        back_populates="event",
        cascade="all, delete-orphan"
    )

    # Database constraints
    __table_args__ = (
        db.CheckConstraint(
            "capacity > 0",
            name="positive_capacity"
        ),
    )

    # Convert event to dictionary
    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "description": self.description,
            "location": self.location,
            "event_date": self.event_date.isoformat(),
            "capacity": self.capacity,
            "available_spots": (
                self.capacity - len(self.bookings)
            )
        }


# ==========================================
# BOOKING MODEL
# ==========================================

class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("events.id"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    # Relationship to user
    user = db.relationship(
        "User",
        back_populates="bookings"
    )

    # Relationship to event
    event = db.relationship(
        "Event",
        back_populates="bookings"
    )

    # Prevent duplicate bookings
    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "event_id",
            name="unique_user_event_booking"
        ),
    )

    # Convert booking to dictionary
    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "event_id": self.event_id,
            "created_at": self.created_at.isoformat()
        }
