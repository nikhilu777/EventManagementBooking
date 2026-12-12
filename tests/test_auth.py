import pytest
from flask_jwt_extended import create_access_token

from app import create_app, db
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


def test_admin_login_requires_admin_credentials_and_access_code(app, client):
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Regular User",
            "email": "person@example.com",
            "password": "safe-password-123",
        },
    )
    assert registration.status_code == 201

    with app.app_context():
        admin = User(
            name="Event Admin",
            email="admin@example.com",
            password_hash=User.hash_password("admin-secret-password"),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()

    payload = {
        "email": "admin@example.com",
        "password": "admin-secret-password",
        "code": "wrong-code",
    }
    wrong_code = client.post("/api/auth/admin-login", json=payload)
    assert wrong_code.status_code == 401

    regular_user = client.post(
        "/api/auth/admin-login",
        json={
            "email": "person@example.com",
            "password": "safe-password-123",
            "code": "9898",
        },
    )
    assert regular_user.status_code == 401

    payload["code"] = "9898"
    login = client.post("/api/auth/admin-login", json=payload)
    assert login.status_code == 200
    assert login.get_json()["user"]["role"] == "admin"
    assert login.get_json()["access_token"]


def test_admin_account_must_use_admin_login(client, app):
    with app.app_context():
        admin = User(
            name="Event Admin",
            email="admin@example.com",
            password_hash=User.hash_password("admin-secret-password"),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()

    response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "admin-secret-password"},
    )
    assert response.status_code == 403
    assert "admin" in response.get_json()["message"].lower()


def test_admin_api_rejects_tokens_without_verified_access_code(app, client):
    with app.app_context():
        admin = User(
            name="Event Admin",
            email="admin@example.com",
            password_hash=User.hash_password("admin-secret-password"),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()
        token = create_access_token(
            identity=str(admin.id),
            additional_claims={"role": "admin"},
        )

    response = client.get(
        "/api/admin/dashboard",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    assert "access code" in response.get_json()["message"].lower()
