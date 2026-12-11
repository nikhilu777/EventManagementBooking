import pytest

from app import create_app
from app.models import User


def test_app_rejects_short_signing_secrets():
    with pytest.raises(RuntimeError, match="at least 32 characters"):
        create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                "SECRET_KEY": "short",
                "JWT_SECRET_KEY": "also-short",
            }
        )


def test_registration_and_login(client):
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Avery Customer",
            "email": "avery@example.com",
            "password": "safe-password-123",
        },
    )

    assert registration.status_code == 201
    assert registration.get_json()["user"]["role"] == "user"

    login = client.post(
        "/api/auth/login",
        json={"email": "avery@example.com", "password": "safe-password-123"},
    )

    assert login.status_code == 200
    assert login.get_json()["access_token"]


def test_public_registration_cannot_grant_admin_role(app, client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Untrusted Admin",
            "email": "untrusted@example.com",
            "password": "safe-password-123",
            "role": "admin",
        },
    )

    assert response.status_code == 201
    with app.app_context():
        account = User.query.filter_by(email="untrusted@example.com").one()
        assert account.role == "user"


def test_login_rejects_incorrect_password(client):
    client.post(
        "/api/auth/register",
        json={
            "name": "Avery Customer",
            "email": "avery@example.com",
            "password": "safe-password-123",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={"email": "avery@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
