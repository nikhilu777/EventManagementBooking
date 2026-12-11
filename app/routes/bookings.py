from datetime import datetime, timezone
from decimal import Decimal

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import select

from app import db
from app.models import Booking, Event
from app.validation import ValidationError, parse_ticket_count

bookings_bp = Blueprint("bookings", __name__, url_prefix="/api")


def _current_user_id():
    return int(get_jwt_identity())


@bookings_bp.post("/events/<int:event_id>/book")
@jwt_required()
def book_event(event_id):
    data = request.get_json(silent=True)
    try:
        tickets = parse_ticket_count(
            data.get("tickets") if isinstance(data, dict) else None
        )
    except ValidationError as error:
        return jsonify(error="validation_error", message=str(error)), 400

    event = db.session.execute(
        select(Event).where(Event.id == event_id).with_for_update()
    ).scalar_one_or_none()
    if event is None:
        return jsonify(error="not_found", message="Event not found."), 404
    if event.starts_at <= datetime.now(timezone.utc).replace(tzinfo=None):
        return jsonify(error="conflict", message="This event has already started."), 409
    if tickets > event.seats_available:
        return jsonify(
            error="conflict",
            message=f"Only {event.seats_available} seats are available.",
        ), 409

    total_price = Decimal(event.ticket_price) * tickets
    booking = Booking(
        user_id=_current_user_id(),
        event_id=event.id,
        tickets=tickets,
        total_price=total_price,
        status="confirmed",
    )
    event.seats_available -= tickets
    db.session.add(booking)
    db.session.commit()
    return jsonify(booking=booking.to_dict()), 201


@bookings_bp.get("/bookings/me")
@jwt_required()
def my_bookings():
    bookings = (
        Booking.query.filter_by(user_id=_current_user_id())
        .order_by(Booking.booked_at.desc())
        .all()
    )
    return jsonify(bookings=[booking.to_dict() for booking in bookings]), 200


@bookings_bp.post("/bookings/<int:booking_id>/cancel")
@jwt_required()
def cancel_booking(booking_id):
    booking = db.session.execute(
        select(Booking).where(Booking.id == booking_id).with_for_update()
    ).scalar_one_or_none()
    if booking is None:
        return jsonify(error="not_found", message="Booking not found."), 404
    if booking.user_id != _current_user_id():
        return jsonify(error="forbidden", message="You cannot cancel another user's booking."), 403
    if booking.status == "cancelled":
        return jsonify(error="conflict", message="This booking has already been cancelled."), 409

    event = db.session.execute(
        select(Event).where(Event.id == booking.event_id).with_for_update()
    ).scalar_one()
    if event.starts_at <= datetime.now(timezone.utc).replace(tzinfo=None):
        return jsonify(error="conflict", message="Bookings cannot be cancelled after an event starts."), 409

    booking.status = "cancelled"
    event.seats_available += booking.tickets
    db.session.commit()
    return jsonify(booking=booking.to_dict()), 200
