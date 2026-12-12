from datetime import datetime, timedelta, timezone


def test_admin_dashboard_reports_booking_metrics_and_event_performance(
    app, client, admin_headers, user_headers, make_event
):
    event_id = make_event(event_code="EVT-BUSINESS", name="Business Showcase")
    confirmed = client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": 2},
    ).get_json()["booking"]
    cancelled = client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": 1},
    ).get_json()["booking"]
    client.post(
        f"/api/bookings/{cancelled['id']}/cancel",
        headers=user_headers,
    )

    response = client.get("/api/admin/dashboard", headers=admin_headers)

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["metrics"] == {
        "total_events": 1,
        "upcoming_events": 1,
        "total_bookings": 2,
        "active_bookings": 1,
        "confirmed_bookings": 1,
        "confirmed_tickets": 2,
        "confirmed_booking_value": 51.0,
        "cancelled_bookings": 1,
        "cancelled_booking_value": 25.5,
        "total_booking_value": 76.5,
    }
    assert payload["top_events"][0]["event_name"] == "Business Showcase"
    assert payload["top_events"][0]["confirmed_tickets"] == 2
    assert payload["recent_bookings"][0]["status"] == "cancelled"


def test_admin_dashboard_is_forbidden_to_regular_users(client, user_headers):
    response = client.get("/api/admin/dashboard", headers=user_headers)

    assert response.status_code == 403


def test_admin_dashboard_requires_authentication(client):
    response = client.get("/api/admin/dashboard")

    assert response.status_code == 401


def test_admin_booking_list_includes_customer_name_and_email(
    client, admin_headers, user_headers, make_event
):
    event_id = make_event(event_code="EVT-OWNER")
    client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": 2},
    )

    response = client.get("/api/admin/bookings", headers=admin_headers)

    assert response.status_code == 200
    booking = response.get_json()["bookings"][0]
    assert booking["customer"]["name"] == "Test Person"
    assert booking["customer"]["email"] == "person@example.com"
    assert booking["event"]["event_code"] == "EVT-OWNER"


def test_admin_can_verify_booking_ticket_code(
    client, admin_headers, user_headers, make_event
):
    event_id = make_event(event_code="EVT-VERIFY")
    booking = client.post(
        f"/api/events/{event_id}/book",
        headers=user_headers,
        json={"tickets": 1},
    ).get_json()["booking"]

    response = client.post(
        "/api/admin/tickets/verify",
        headers=admin_headers,
        json={"ticket_code": booking["ticket_codes"][0]},
    )

    assert response.status_code == 200
    result = response.get_json()
    assert result["valid"] is True
    assert result["customer"]["name"] == "Test Person"
    assert result["customer"]["email"] == "person@example.com"


def test_admin_event_list_includes_past_events_and_is_admin_only(
    client, admin_headers, user_headers, make_event
):
    past_id = make_event(
        event_code="EVT-PAST",
        starts_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    upcoming_id = make_event(event_code="EVT-UPCOMING")

    response = client.get("/api/admin/events", headers=admin_headers)

    assert response.status_code == 200
    assert {event["id"] for event in response.get_json()["events"]} == {
        past_id,
        upcoming_id,
    }

    response = client.get("/api/admin/events", headers=user_headers)

    assert response.status_code == 403
