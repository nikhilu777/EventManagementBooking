from datetime import date, timedelta


def test_user_can_view_and_update_their_profile(client, user_headers):
    response = client.patch(
        "/api/users/me",
        headers=user_headers,
        json={
            "name": "Alex Customer",
            "email": "alex@example.com",
            "phone_number": "+1 (555) 123-4567",
            "date_of_birth": "1994-06-12",
        },
    )

    assert response.status_code == 200
    profile = response.get_json()["user"]
    assert profile["name"] == "Alex Customer"
    assert profile["email"] == "alex@example.com"
    assert profile["phone_number"] == "+1 (555) 123-4567"
    assert profile["date_of_birth"] == "1994-06-12"

    response = client.get("/api/users/me", headers=user_headers)

    assert response.status_code == 200
    assert response.get_json()["user"] == profile


def test_profile_rejects_future_birth_date(client, user_headers):
    response = client.patch(
        "/api/users/me",
        headers=user_headers,
        json={"date_of_birth": (date.today() + timedelta(days=1)).isoformat()},
    )

    assert response.status_code == 400
    assert "future" in response.get_json()["message"]


def test_profile_rejects_email_used_by_another_account(client, user_headers, make_user):
    make_user(email="taken@example.com")

    response = client.patch(
        "/api/users/me",
        headers=user_headers,
        json={"email": "taken@example.com"},
    )

    assert response.status_code == 409


def test_profile_requires_authentication(client):
    response = client.get("/api/users/me")

    assert response.status_code == 401
