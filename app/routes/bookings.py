from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO

import qrcode
from flask import Blueprint, Response, jsonify, request
from qrcode.image.svg import SvgPathImage
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import select

from app import db
from app.models import Booking, Event
from app.tickets import read_ticket_code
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


def _ticket_qr_response(ticket_code, as_attachment=False):
    payload = read_ticket_code(ticket_code)
    if payload is None:
        return jsonify(error="not_found", message="Ticket code is invalid."), 404

    booking = db.session.get(Booking, payload["booking_id"])
    if (
        booking is None
        or payload["ticket_number"] > booking.tickets
        or booking.status != "confirmed"
    ):
        return jsonify(error="not_found", message="This ticket is not valid."), 404

    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=4,
    )
    qr.add_data(ticket_code)
    qr.make(fit=True)
    image = qr.make_image(image_factory=SvgPathImage)
    output = BytesIO()
    image.save(output)
    headers = {"Cache-Control": "private, no-store"}
    if as_attachment:
        headers["Content-Disposition"] = (
            f"attachment; filename=\"event-ticket-{booking.id}-"
            f"{payload['ticket_number']}.svg\""
        )
    return Response(
        output.getvalue(),
        mimetype="image/svg+xml",
        headers=headers,
    )


@bookings_bp.get("/tickets/<ticket_code>/qr.svg")
def ticket_qr(ticket_code):
    return _ticket_qr_response(ticket_code)


@bookings_bp.get("/tickets/<ticket_code>/download.svg")
def download_ticket_qr(ticket_code):
    return _ticket_qr_response(ticket_code, as_attachment=True)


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
    cancellation_fee = (Decimal(booking.total_price) * Decimal("0.50")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    estimated_refund = Decimal(booking.total_price) - cancellation_fee
    db.session.commit()
    return jsonify(
        booking=booking.to_dict(),
        cancellation_fee=float(cancellation_fee),
        estimated_refund_amount=float(estimated_refund),
        payment_processed=False,
    ), 200
