from datetime import datetime, timedelta, timezone

import pytest

from app import db
from app.models import Event


@pytest.mark.parametrize(
    ("tickets", "expected_status"),
    [(0, 400), (-1, 400), (1.5, 400), ("two", 400), (11, 409)],
)
def test_invalid_booking_does_not_change_inventory(
    app, client, user_headers, make_event, tickets, expected_status
):
    event_id = make_event(seats_available=10)

    response = client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": tickets},
    )

    assert response.status_code == expected_status
    with app.app_context():
        assert db.session.get(Event, event_id).seats_available == 10


def test_booking_records_total_and_decrements_inventory(
    app, client, user_headers, make_event
):
    event_id = make_event(ticket_price=25.50, seats_available=10)

    response = client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": 2},
    )

    assert response.status_code == 201
    booking = response.get_json()["booking"]
    assert booking["tickets"] == 2
    assert booking["total_price"] == 51.0
    assert booking["status"] == "confirmed"
    assert len(booking["ticket_codes"]) == 2
    assert len(set(booking["ticket_codes"])) == 2
    with app.app_context():
        assert db.session.get(Event, event_id).seats_available == 8


def test_past_event_cannot_be_booked(client, user_headers, make_event):
    event_id = make_event(
        starts_at=datetime.now(timezone.utc) - timedelta(minutes=1)
    )

    response = client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": 1},
    )

    assert response.status_code == 409


def test_only_booking_owner_can_cancel(client, make_user, make_event):
    event_id = make_event(seats_available=8)
    owner_headers = {"Authorization": f"Bearer {make_user('owner@example.com')}"}
    other_headers = {"Authorization": f"Bearer {make_user('other@example.com')}"}
    booking = client.post(
        f"/api/events/{event_id}/book",
        headers=owner_headers,
        json={"tickets": 2},
    ).get_json()["booking"]

    response = client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=other_headers
    )

    assert response.status_code == 403


def test_cancellation_restores_seats_once(app, client, user_headers, make_event):
    event_id = make_event(seats_available=8)
    booking = client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": 2},
    ).get_json()["booking"]

    first = client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=user_headers
    )
    second = client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=user_headers
    )

    assert first.status_code == 200
    assert second.status_code == 409
    assert first.get_json()["booking"]["status"] == "cancelled"
    assert first.get_json()["cancellation_fee"] == 25.5
    assert first.get_json()["estimated_refund_amount"] == 25.5
    assert first.get_json()["payment_processed"] is False
    with app.app_context():
        assert db.session.get(Event, event_id).seats_available == 8


def test_ticket_qr_is_svg_and_becomes_invalid_after_cancellation(
    client, user_headers, make_event
):
    event_id = make_event()
    booking = client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": 1},
    ).get_json()["booking"]
    ticket_code = booking["ticket_codes"][0]

    qr_response = client.get(f"/api/tickets/{ticket_code}/qr.svg")

    assert qr_response.status_code == 200
    assert qr_response.mimetype == "image/svg+xml"
    assert b"<svg" in qr_response.data

    download_response = client.get(
        f"/api/tickets/{ticket_code}/download.svg"
    )
    assert download_response.status_code == 200
    assert download_response.headers["Content-Disposition"].startswith("attachment;")

    client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers)
    invalid_qr_response = client.get(f"/api/tickets/{ticket_code}/qr.svg")
    assert invalid_qr_response.status_code == 404


def test_cannot_cancel_after_event_starts(app, client, user_headers, make_event):
    event_id = make_event(
        starts_at=datetime.now(timezone.utc) + timedelta(minutes=1),
        seats_available=8,
    )
    booking = client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": 2},
    ).get_json()["booking"]

    with app.app_context():
        event = db.session.get(Event, event_id)
        event.starts_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1)
        db.session.commit()

    response = client.post(
        f"/api/bookings/{booking['id']}/cancel", headers=user_headers
    )

    assert response.status_code == 409
    with app.app_context():
        assert db.session.get(Event, event_id).seats_available == 6
