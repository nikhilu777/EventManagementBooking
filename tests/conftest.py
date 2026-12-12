from datetime import datetime, timedelta, timezone

import pytest

from app import create_app, db
from app.models import Event, User


@pytest.fixture
def app():
    application = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "test-secret-key-with-at-least-32-characters",
            "JWT_SECRET_KEY": "test-jwt-secret-key-with-at-least-32-characters",
            "ADMIN_ACCESS_CODE": "9898",
        }
    )
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_user(app, client):
    def create(email="person@example.com", password="correct-horse-battery"):
        response = client.post(
            "/api/auth/register",
            json={"name": "Test Person", "email": email, "password": password},
        )
        assert response.status_code == 201
        login = client.post(
            "/api/auth/login", json={"email": email, "password": password}
        )
        return login.get_json()["access_token"]

    return create


@pytest.fixture
def admin_headers(app, client):
    with app.app_context():
        admin = User(
            name="Event Admin",
            email="admin@example.com",
            password_hash=User.hash_password("admin-secret-password"),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()

    login = client.post(
        "/api/auth/admin-login",
        json={
            "email": "admin@example.com",
            "password": "admin-secret-password",
            "code": "9898",
        },
    )
    return {"Authorization": f"Bearer {login.get_json()['access_token']}"}


@pytest.fixture
def user_headers(make_user):
    token = make_user()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def make_event(app):
    def create(**overrides):
        starts_at = datetime.now(timezone.utc) + timedelta(days=2)
        values = {
            "event_code": "EVT-001",
            "name": "Summer Sound",
            "venue": "Riverside Hall",
            "category": "concert",
            "starts_at": starts_at,
            "ticket_price": 25.50,
            "seats_available": 10,
        }
        values.update(overrides)
        with app.app_context():
            event = Event(**values)
            db.session.add(event)
            db.session.commit()
            return event.id

    return create
