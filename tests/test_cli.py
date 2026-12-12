from datetime import datetime, timezone

from app import db
from app.models import Event


def test_seed_demo_events_is_additive_and_idempotent(app, make_event):
    existing_id = make_event(event_code="CUSTOM-001", name="A real event")
    outdated_demo_id = make_event(
        event_code="EVENTS-DEMO-001",
        name="Old demo title",
        venue="Old demo venue",
        seats_available=17,
    )
    runner = app.test_cli_runner()

    first_run = runner.invoke(args=["seed-demo-events"])

    assert first_run.exit_code == 0
    assert "Added 19 demo events; updated 1" in first_run.output
    with app.app_context():
        events = Event.query.order_by(Event.id).all()
        seeded_codes = {event.event_code for event in events}
        assert existing_id in {event.id for event in events}
        assert outdated_demo_id in {event.id for event in events}
        assert len(seeded_codes) == 21
        assert {"concert", "conference", "sports", "theatre"} <= {
            event.category for event in events
        }
        demo_events = [
            event for event in events if event.event_code.startswith("EVENTS-DEMO-")
        ]
        updated_demo = db.session.get(Event, outdated_demo_id)
        assert updated_demo.name == "Bengaluru After Dark Music Fest"
        assert updated_demo.venue == "Indiranagar Open-Air Stage"
        assert float(updated_demo.ticket_price) == 399
        assert updated_demo.seats_available == 17
        indian_cities = (
            "Bengaluru",
            "Mumbai",
            "Chennai",
            "Tumkur",
            "Tiptur",
            "Mangalore",
            "Mysore",
        )
        assert all(
            any(
                city.casefold() in f"{event.name} {event.venue}".casefold()
                for city in indian_cities
            )
            for event in demo_events
        )
        utc_now = datetime.now(timezone.utc).replace(tzinfo=None)
        assert all(
            event.starts_at > utc_now
            and event.ticket_price > 0
            and event.seats_available > 0
            for event in demo_events
        )
        first_count = len(events)

    second_run = runner.invoke(args=["seed-demo-events"])

    assert second_run.exit_code == 0
    assert "Added 0 demo events; updated 0" in second_run.output
    with app.app_context():
        assert Event.query.count() == first_count
