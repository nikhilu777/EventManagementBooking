from itsdangerous import BadSignature, URLSafeSerializer
from flask import current_app


def _serializer():
    return URLSafeSerializer(current_app.config["SECRET_KEY"], salt="event-ticket-v1")


def create_ticket_code(booking_id, ticket_number):
    return _serializer().dumps(
        {"booking_id": booking_id, "ticket_number": ticket_number}
    )


def read_ticket_code(ticket_code):
    try:
        payload = _serializer().loads(ticket_code)
    except BadSignature:
        return None

    booking_id = payload.get("booking_id")
    ticket_number = payload.get("ticket_number")
    if (
        isinstance(booking_id, bool)
        or not isinstance(booking_id, int)
        or booking_id < 1
        or isinstance(ticket_number, bool)
        or not isinstance(ticket_number, int)
        or ticket_number < 1
    ):
        return None
    return payload
