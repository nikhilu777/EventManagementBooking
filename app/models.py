from datetime import date, timezone
from decimal import Decimal

from werkzeug.security import check_password_hash, generate_password_hash

from app import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    created_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.current_timestamp()
    )

    bookings = db.relationship("Booking", back_populates="user")
    profile = db.relationship(
        "UserProfile",
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )

    @staticmethod
    def hash_password(password):
        return generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        profile = self.profile
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "phone_number": profile.phone_number if profile else "",
            "date_of_birth": (
                profile.date_of_birth.isoformat()
                if profile and profile.date_of_birth
                else ""
            ),
        }


class UserProfile(db.Model):
    __tablename__ = "user_profiles"

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    phone_number = db.Column(db.String(32), nullable=True)
    date_of_birth = db.Column(db.Date, nullable=True)

    user = db.relationship("User", back_populates="profile")


class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    event_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    name = db.Column(db.String(160), nullable=False)
    venue = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(40), nullable=False, index=True)
    starts_at = db.Column(db.DateTime, nullable=False, index=True)
    ticket_price = db.Column(db.Numeric(10, 2), nullable=False)
    seats_available = db.Column(db.Integer, nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.current_timestamp()
    )

    bookings = db.relationship("Booking", back_populates="event")

    def to_dict(self):
        starts_at = self.starts_at.replace(tzinfo=timezone.utc)
        return {
            "id": self.id,
            "event_code": self.event_code,
            "name": self.name,
            "venue": self.venue,
            "category": self.category,
            "starts_at": starts_at.isoformat().replace("+00:00", "Z"),
            "ticket_price": float(Decimal(self.ticket_price)),
            "seats_available": self.seats_available,
        }


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="RESTRICT"), nullable=False
    )
    tickets = db.Column(db.Integer, nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=False)
    booked_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.current_timestamp()
    )
    status = db.Column(db.String(20), nullable=False, default="confirmed", index=True)

    user = db.relationship("User", back_populates="bookings")
    event = db.relationship("Event", back_populates="bookings")

    def to_dict(self):
        from app.tickets import create_ticket_code

        return {
            "id": self.id,
            "event": self.event.to_dict(),
            "tickets": self.tickets,
            "ticket_codes": [
                create_ticket_code(self.id, ticket_number)
                for ticket_number in range(1, self.tickets + 1)
            ],
            "total_price": float(Decimal(self.total_price)),
            "booked_at": self.booked_at.replace(tzinfo=timezone.utc)
            .isoformat()
            .replace("+00:00", "Z"),
            "status": self.status,
        }


class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), nullable=False)
    message = db.Column(db.Text, nullable=False)
    submitted_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.current_timestamp()
    )

    def to_dict(self):
        submitted_at = self.submitted_at
        if submitted_at.tzinfo is None:
            submitted_at = submitted_at.replace(tzinfo=timezone.utc)
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "message": self.message,
            "submitted_at": submitted_at.isoformat().replace("+00:00", "Z"),
        }
