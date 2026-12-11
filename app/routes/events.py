from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import db
from app.authz import admin_required
from app.models import Booking, Event
from app.validation import (
    ValidationError,
    parse_event_data,
    parse_filter_datetime,
    parse_positive_integer,
)

events_bp = Blueprint("events", __name__, url_prefix="/api/events")


def _upcoming_events():
    utc_now = datetime.now(timezone.utc).replace(tzinfo=None)
    return select(Event).where(Event.starts_at > utc_now)


def _filtered_events():
    statement = _upcoming_events()
    name = request.args.get("name", "").strip()
    venue = request.args.get("venue", "").strip()
    category = request.args.get("category", "").strip().lower()
    if name:
        statement = statement.where(Event.name.ilike(f"%{name}%"))
    if venue:
        statement = statement.where(Event.venue.ilike(f"%{venue}%"))
    if category:
        statement = statement.where(Event.category == category)

    try:
        starts_from = parse_filter_datetime(request.args.get("date_from"), "date_from")
        starts_to = parse_filter_datetime(request.args.get("date_to"), "date_to")
        min_price = request.args.get("min_price")
        max_price = request.args.get("max_price")
        minimum = None
        maximum = None
        if starts_from:
            statement = statement.where(Event.starts_at >= starts_from)
        if starts_to:
            statement = statement.where(Event.starts_at <= starts_to)
        if min_price is not None:
            minimum = Decimal(min_price)
            if not minimum.is_finite() or minimum < 0:
                raise ValidationError("min_price must be a non-negative amount.")
            statement = statement.where(Event.ticket_price >= minimum)
        if max_price is not None:
            maximum = Decimal(max_price)
            if not maximum.is_finite() or maximum < 0:
                raise ValidationError("max_price must be a non-negative amount.")
            statement = statement.where(Event.ticket_price <= maximum)
    except InvalidOperation as error:
        raise ValidationError("min_price and max_price must be valid amounts.") from error
    except ValueError as error:
        raise ValidationError(str(error)) from error

    if starts_from and starts_to and starts_from > starts_to:
        raise ValidationError("date_from must be earlier than or equal to date_to.")
    if min_price is not None and max_price is not None and minimum > maximum:
        raise ValidationError("min_price must be less than or equal to max_price.")
    return statement.order_by(Event.starts_at.asc())


@events_bp.get("")
def list_events():
    try:
        events = db.session.execute(_filtered_events()).scalars().all()
    except ValidationError as error:
        return jsonify(error="validation_error", message=str(error)), 400
    return jsonify(events=[event.to_dict() for event in events]), 200


@events_bp.get("/search")
def search_events():
    return list_events()


@events_bp.post("")
@admin_required
def create_event():
    try:
        values = parse_event_data(request.get_json(silent=True))
    except ValidationError as error:
        return jsonify(error="validation_error", message=str(error)), 400

    event = Event(**values)
    db.session.add(event)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="conflict", message="event_code must be unique."), 409
    return jsonify(event=event.to_dict()), 201


@events_bp.put("/<int:event_id>")
@admin_required
def update_event(event_id):
    event = db.session.execute(
        select(Event).where(Event.id == event_id).with_for_update()
    ).scalar_one_or_none()
    if event is None:
        return jsonify(error="not_found", message="Event not found."), 404

    current_values = {
        "event_code": event.event_code,
        "name": event.name,
        "venue": event.venue,
        "category": event.category,
        "starts_at": event.starts_at,
        "ticket_price": event.ticket_price,
        "seats_available": event.seats_available,
    }
    try:
        values = parse_event_data(request.get_json(silent=True), existing=current_values)
    except ValidationError as error:
        return jsonify(error="validation_error", message=str(error)), 400

    for field, value in values.items():
        setattr(event, field, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="conflict", message="event_code must be unique."), 409
    return jsonify(event=event.to_dict()), 200


@events_bp.delete("/<int:event_id>")
@admin_required
def delete_event(event_id):
    event = db.session.execute(
        select(Event).where(Event.id == event_id).with_for_update()
    ).scalar_one_or_none()
    if event is None:
        return jsonify(error="not_found", message="Event not found."), 404
    if Booking.query.filter_by(event_id=event_id).first():
        return jsonify(
            error="conflict",
            message="Events with booking history cannot be deleted.",
        ), 409
    db.session.delete(event)
    db.session.commit()
    return jsonify(message="Event deleted."), 200


@events_bp.post("/<int:event_id>/add-seats")
@admin_required
def add_seats(event_id):
    event = db.session.execute(
        select(Event).where(Event.id == event_id).with_for_update()
    ).scalar_one_or_none()
    if event is None:
        return jsonify(error="not_found", message="Event not found."), 404
    data = request.get_json(silent=True)
    try:
        seats = parse_positive_integer(
            data.get("seats") if isinstance(data, dict) else None, "seats"
        )
    except ValidationError as error:
        return jsonify(error="validation_error", message=str(error)), 400

    event.seats_available += seats
    db.session.commit()
    return jsonify(event=event.to_dict()), 200
