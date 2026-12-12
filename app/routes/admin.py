from datetime import datetime, timezone
from decimal import Decimal

from flask import Blueprint, jsonify, request
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app import db
from app.authz import admin_required
from app.models import Booking, ContactMessage, Event
from app.tickets import read_ticket_code

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.get("/messages")
@admin_required
def list_contact_messages():
    messages = db.session.execute(
        select(ContactMessage).order_by(
            ContactMessage.submitted_at.desc(), ContactMessage.id.desc()
        )
    ).scalars().all()
    return jsonify(messages=[message.to_dict() for message in messages]), 200


@admin_bp.delete("/messages/<int:message_id>")
@admin_required
def delete_contact_message(message_id):
    message = db.session.execute(
        select(ContactMessage).where(ContactMessage.id == message_id)
    ).scalar_one_or_none()
    if message is None:
        return jsonify(error="not_found", message="Contact message was not found."), 404

    db.session.delete(message)
    db.session.commit()
    return jsonify(message="Contact message deleted."), 200


@admin_bp.get("/events")
@admin_required
def list_events_for_admin():
    events = db.session.execute(
        select(Event).order_by(Event.starts_at.asc(), Event.id.asc())
    ).scalars().all()
    return jsonify(events=[event.to_dict() for event in events]), 200


@admin_bp.get("/bookings")
@admin_required
def list_bookings_for_admin():
    """Return booking records with owner details for the protected admin panel."""
    bookings = db.session.execute(
        select(Booking)
        .options(joinedload(Booking.event), joinedload(Booking.user))
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
    ).scalars().all()
    return jsonify(
        bookings=[
            {
                "id": booking.id,
                "tickets": booking.tickets,
                "total_price": _money(booking.total_price),
                "booked_at": _as_utc_string(booking.booked_at),
                "status": booking.status,
                "event": booking.event.to_dict(),
                "customer": {
                    "id": booking.user.id,
                    "name": booking.user.name,
                    "email": booking.user.email,
                },
            }
            for booking in bookings
        ]
    ), 200


@admin_bp.post("/tickets/verify")
@admin_required
def verify_ticket():
    data = request.get_json(silent=True)
    ticket_code = data.get("ticket_code") if isinstance(data, dict) else None
    if not isinstance(ticket_code, str) or not ticket_code:
        return jsonify(error="validation_error", message="ticket_code is required."), 400

    payload = read_ticket_code(ticket_code)
    if payload is None:
        return jsonify(error="validation_error", message="Ticket code is invalid."), 400

    booking = db.session.execute(
        select(Booking)
        .options(joinedload(Booking.event), joinedload(Booking.user))
        .where(Booking.id == payload["booking_id"])
    ).scalar_one_or_none()
    if booking is None or payload["ticket_number"] > booking.tickets:
        return jsonify(error="not_found", message="Ticket was not found."), 404

    valid = booking.status == "confirmed" and booking.event.starts_at > datetime.now(
        timezone.utc
    ).replace(tzinfo=None)
    return jsonify(
        valid=valid,
        message="Ticket is valid." if valid else "Ticket is cancelled or the event has started.",
        ticket_number=payload["ticket_number"],
        booking_id=booking.id,
        booking_status=booking.status,
        event={
            "event_code": booking.event.event_code,
            "name": booking.event.name,
            "venue": booking.event.venue,
            "starts_at": _as_utc_string(booking.event.starts_at),
        },
        customer={"name": booking.user.name, "email": booking.user.email},
    ), 200


def _money(value):
    return float(Decimal(value or 0))


def _as_utc_string(value):
    return value.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


@admin_bp.get("/dashboard")
@admin_required
def dashboard():
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    confirmed = Booking.status == "confirmed"
    cancelled = Booking.status == "cancelled"

    total_events = db.session.scalar(select(func.count(Event.id))) or 0
    upcoming_events = db.session.scalar(
        select(func.count(Event.id)).where(Event.starts_at > now)
    ) or 0
    total_bookings = db.session.scalar(select(func.count(Booking.id))) or 0
    active_bookings = db.session.scalar(
        select(func.count(Booking.id))
        .join(Event, Event.id == Booking.event_id)
        .where(confirmed, Event.starts_at > now)
    ) or 0

    confirmed_count, confirmed_tickets, confirmed_value = db.session.execute(
        select(
            func.count(Booking.id),
            func.coalesce(func.sum(Booking.tickets), 0),
            func.coalesce(func.sum(Booking.total_price), 0),
        ).where(confirmed)
    ).one()
    cancelled_count, cancelled_value = db.session.execute(
        select(
            func.count(Booking.id),
            func.coalesce(func.sum(Booking.total_price), 0),
        ).where(cancelled)
    ).one()

    top_events = db.session.execute(
        select(
            Event.name,
            Event.event_code,
            Event.starts_at,
            Event.seats_available,
            func.count(Booking.id).label("confirmed_bookings"),
            func.coalesce(func.sum(Booking.tickets), 0).label("confirmed_tickets"),
            func.coalesce(func.sum(Booking.total_price), 0).label("confirmed_value"),
        )
        .join(Booking, Booking.event_id == Event.id)
        .where(confirmed)
        .group_by(
            Event.id,
            Event.name,
            Event.event_code,
            Event.starts_at,
            Event.seats_available,
        )
        .order_by(func.sum(Booking.total_price).desc(), Event.starts_at.asc())
        .limit(5)
    ).all()

    recent_bookings = db.session.execute(
        select(Booking)
        .options(joinedload(Booking.event))
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
        .limit(10)
    ).scalars().all()

    return jsonify(
        metrics={
            "total_events": total_events,
            "upcoming_events": upcoming_events,
            "total_bookings": total_bookings,
            "active_bookings": active_bookings,
            "confirmed_bookings": confirmed_count,
            "confirmed_tickets": confirmed_tickets,
            "confirmed_booking_value": _money(confirmed_value),
            "cancelled_bookings": cancelled_count,
            "cancelled_booking_value": _money(cancelled_value),
            "total_booking_value": _money(
                Decimal(confirmed_value or 0) + Decimal(cancelled_value or 0)
            ),
        },
        top_events=[
            {
                "event_name": row.name,
                "event_code": row.event_code,
                "starts_at": _as_utc_string(row.starts_at),
                "seats_available": row.seats_available,
                "confirmed_bookings": row.confirmed_bookings,
                "confirmed_tickets": row.confirmed_tickets,
                "confirmed_booking_value": _money(row.confirmed_value),
            }
            for row in top_events
        ],
        recent_bookings=[
            {
                "id": booking.id,
                "event_name": booking.event.name,
                "event_code": booking.event.event_code,
                "tickets": booking.tickets,
                "total_price": _money(booking.total_price),
                "booked_at": _as_utc_string(booking.booked_at),
                "status": booking.status,
            }
            for booking in recent_bookings
        ],
    ), 200
