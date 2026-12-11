from datetime import datetime, timedelta, timezone


def test_event_creation_requires_admin(client, user_headers):
    response = client.post(
        "/api/events",
        headers=user_headers,
        json={
            "event_code": "EVT-NEW",
            "name": "New Show",
            "venue": "Main Hall",
            "category": "concert",
            "starts_at": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
            "ticket_price": 30,
            "seats_available": 20,
        },
    )

    assert response.status_code == 403


def test_event_code_must_be_unique(client, admin_headers, make_event):
    make_event(event_code="EVT-DUPLICATE")
    response = client.post(
        "/api/events",
        headers=admin_headers,
        json={
            "event_code": "EVT-DUPLICATE",
            "name": "Another Show",
            "venue": "Main Hall",
            "category": "concert",
            "starts_at": (datetime.now(timezone.utc) + timedelta(days=4)).isoformat(),
            "ticket_price": 30,
            "seats_available": 20,
        },
    )

    assert response.status_code == 409
    assert "event_code" in response.get_json()["message"].lower()


def test_event_update_rejects_an_existing_code(client, admin_headers, make_event):
    event_id = make_event(event_code="EVT-ORIGINAL")
    make_event(event_code="EVT-TAKEN")
    response = client.put(
        f"/api/events/{event_id}",
        headers=admin_headers,
        json={"event_code": "EVT-TAKEN"},
    )

    assert response.status_code == 409
    assert "event_code" in response.get_json()["message"].lower()


def test_admin_can_add_seats(client, admin_headers, make_event):
    event_id = make_event(seats_available=10)

    response = client.post(
        f"/api/events/{event_id}/add-seats",
        headers=admin_headers,
        json={"seats": 5},
    )

    assert response.status_code == 200
    assert response.get_json()["event"]["seats_available"] == 15


def test_event_search_filters_upcoming_events(client, make_event):
    make_event(name="Jazz Night", category="concert")
    make_event(
        event_code="EVT-002",
        name="Design Summit",
        category="conference",
        venue="Convention Center",
    )

    response = client.get("/api/events/search?category=concert&name=jazz")

    assert response.status_code == 200
    assert [event["name"] for event in response.get_json()["events"]] == ["Jazz Night"]
