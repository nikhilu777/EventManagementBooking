from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app import db
from app.models import Event


DEMO_EVENTS = (
    ("EVENTS-DEMO-001", "Bengaluru After Dark Music Fest", "Indiranagar Open-Air Stage", "concert", 5, 20, "399.00", 84),
    ("EVENTS-DEMO-002", "Bengaluru Ideas for Tomorrow", "MG Road Innovation Hall", "conference", 6, 18, "299.00", 42),
    ("EVENTS-DEMO-003", "Bengaluru City Lights Run Club", "Cubbon Park Run Grounds", "sports", 7, 19, "199.00", 260),
    ("EVENTS-DEMO-004", "Chennai: A Midsummer Night's Dream", "Marina Arts Theatre", "theatre", 8, 19, "650.00", 75),
    ("EVENTS-DEMO-005", "Mumbai Rooftop Sessions: Golden Hour", "Bandra Skyline Terrace", "concert", 10, 19, "499.00", 46),
    ("EVENTS-DEMO-006", "Mysore Design Futures Summit", "Mysore Convention Pavilion", "conference", 12, 9, "1499.00", 320),
    ("EVENTS-DEMO-007", "Mumbai Courtside: City vs. Metro", "Andheri Sports Arena", "sports", 14, 19, "899.00", 54),
    ("EVENTS-DEMO-008", "Mysore: The Last Encore", "Mysore Rangayana Theatre", "theatre", 16, 20, "799.00", 63),
    ("EVENTS-DEMO-009", "Chennai: The Neon Garden", "OMR Live Music Hall", "concert", 18, 20, "599.00", 210),
    ("EVENTS-DEMO-010", "Tumkur Makers & Builders Meetup", "Tumkur Innovation Hub", "conference", 20, 18, "199.00", 120),
    ("EVENTS-DEMO-011", "Tiptur Sunset Skate Jam", "Tiptur Skate Park", "sports", 22, 17, "149.00", 100),
    ("EVENTS-DEMO-012", "Mangalore Laugh Lines Live", "Mangalore Coastal Comedy House", "theatre", 24, 20, "499.00", 40),
    ("EVENTS-DEMO-013", "Mysore Acoustic Evening", "Mysore Heritage Courtyard", "concert", 26, 19, "249.00", 64),
    ("EVENTS-DEMO-014", "Chennai Creative Exchange", "Adyar Arts Forum", "conference", 28, 10, "349.00", 74),
    ("EVENTS-DEMO-015", "Chennai Sunday League Finals", "Chennai City Football Ground", "sports", 30, 16, "399.00", 500),
    ("EVENTS-DEMO-016", "Tiptur Open Stage: One Night Only", "Tiptur Community Theatre", "theatre", 32, 19, "199.00", 110),
    ("EVENTS-DEMO-017", "Mangalore Vinyl & Vibes", "Mangalore Harbor Social", "concert", 34, 18, "299.00", 92),
    ("EVENTS-DEMO-018", "Bengaluru Future in Motion Forum", "Bengaluru Grand Exchange", "conference", 36, 9, "999.00", 215),
    ("EVENTS-DEMO-019", "Tumkur Night Ride Circuit", "Tumkur Civic Square", "sports", 38, 19, "199.00", 180),
    ("EVENTS-DEMO-020", "Mumbai After Hours: A New Play", "Mumbai Workshop Theatre", "theatre", 40, 20, "699.00", 53),
)


def add_demo_events():
    demo_codes = [item[0] for item in DEMO_EVENTS]
    existing_events = {
        event.event_code: event
        for event in Event.query.filter(Event.event_code.in_(demo_codes)).all()
    }
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    added = 0
    updated = 0

    for code, name, venue, category, days, hour, price, seats in DEMO_EVENTS:
        existing_event = existing_events.get(code)
        if existing_event:
            if (
                existing_event.name != name
                or existing_event.venue != venue
                or Decimal(existing_event.ticket_price) != Decimal(price)
            ):
                existing_event.name = name
                existing_event.venue = venue
                existing_event.ticket_price = Decimal(price)
                updated += 1
            continue
        starts_at = (now + timedelta(days=days)).replace(
            hour=hour, minute=0, second=0, microsecond=0
        )
        db.session.add(
            Event(
                event_code=code,
                name=name,
                venue=venue,
                category=category,
                starts_at=starts_at,
                ticket_price=Decimal(price),
                seats_available=seats,
            )
        )
        added += 1

    if added or updated:
        db.session.commit()
    return added, updated
