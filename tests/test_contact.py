import smtplib


def test_careers_message_is_sent_to_the_configured_ceo(
    app, client, monkeypatch
):
    sent_messages = []
    smtp_calls = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            smtp_calls.append((host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def starttls(self, context):
            assert context is not None

        def login(self, username, password):
            assert username == "mailer@example.com"
            assert password == "private-app-password"

        def send_message(self, message):
            sent_messages.append(message)

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    app.config.update(
        SMTP_HOST="smtp.example.com",
        SMTP_PORT=587,
        SMTP_USERNAME="mailer@example.com",
        SMTP_PASSWORD="private-app-password",
        SMTP_FROM="mailer@example.com",
        CEO_CONTACT_EMAIL="nikhil@example.com",
    )

    response = client.post(
        "/api/contact/careers",
        json={
            "name": "Avery Applicant",
            "email": "avery@example.com",
            "message": "I would like to learn about career opportunities.",
            "to": "attacker@example.com",
        },
    )

    assert response.status_code == 201
    assert response.get_json()["email_sent"] is True
    assert smtp_calls == [("smtp.example.com", 587, 10)]
    assert len(sent_messages) == 1
    assert sent_messages[0]["To"] == "nikhil@example.com"
    assert sent_messages[0]["Reply-To"] == "avery@example.com"
    assert "Avery Applicant" in sent_messages[0].get_content()
    assert "career opportunities" in sent_messages[0].get_content()


def test_careers_message_rejects_invalid_email(client):
    response = client.post(
        "/api/contact/careers",
        json={"name": "Avery", "email": "not-an-email", "message": "Hello."},
    )

    assert response.status_code == 400


def test_careers_message_is_saved_without_smtp_and_visible_to_admin(
    app, client, admin_headers, user_headers
):
    app.config.update(
        SMTP_HOST=None,
        SMTP_USERNAME=None,
        SMTP_PASSWORD=None,
        SMTP_FROM=None,
    )

    response = client.post(
        "/api/contact/careers",
        json={
            "name": "Avery",
            "email": "avery@example.com",
            "message": "Hello.",
        },
    )

    assert response.status_code == 201
    assert response.get_json()["email_sent"] is False
    assert "saved" in response.get_json()["message"].lower()

    inbox = client.get("/api/admin/messages", headers=admin_headers)

    assert inbox.status_code == 200
    messages = inbox.get_json()["messages"]
    assert len(messages) == 1
    assert messages[0]["name"] == "Avery"
    assert messages[0]["email"] == "avery@example.com"
    assert messages[0]["message"] == "Hello."
    assert messages[0]["submitted_at"]
    assert client.get("/api/admin/messages").status_code == 401
    assert client.get("/api/admin/messages", headers=user_headers).status_code == 403


def test_admin_can_delete_a_careers_message(
    client, admin_headers, user_headers
):
    sent = client.post(
        "/api/contact/careers",
        json={
            "name": "Avery",
            "email": "avery@example.com",
            "message": "Hello.",
        },
    )
    message_id = client.get(
        "/api/admin/messages", headers=admin_headers
    ).get_json()["messages"][0]["id"]

    assert client.delete(
        f"/api/admin/messages/{message_id}"
    ).status_code == 401
    assert client.delete(
        f"/api/admin/messages/{message_id}", headers=user_headers
    ).status_code == 403

    deleted = client.delete(
        f"/api/admin/messages/{message_id}", headers=admin_headers
    )

    assert sent.status_code == 201
    assert deleted.status_code == 200
    assert client.get(
        "/api/admin/messages", headers=admin_headers
    ).get_json()["messages"] == []


def test_message_is_retained_when_smtp_delivery_fails(
    app, client, admin_headers, monkeypatch
):
    class FailedSMTP:
        def __init__(self, *_args, **_kwargs):
            raise smtplib.SMTPException("SMTP unavailable")

    monkeypatch.setattr(smtplib, "SMTP", FailedSMTP)
    app.config.update(
        SMTP_HOST="smtp.example.com",
        SMTP_PORT=587,
        SMTP_USERNAME="mailer@example.com",
        SMTP_PASSWORD="private-app-password",
        SMTP_FROM="mailer@example.com",
    )

    response = client.post(
        "/api/contact/careers",
        json={
            "name": "Avery",
            "email": "avery@example.com",
            "message": "Keep this message.",
        },
    )

    assert response.status_code == 201
    assert response.get_json()["email_sent"] is False
    messages = client.get(
        "/api/admin/messages", headers=admin_headers
    ).get_json()["messages"]
    assert len(messages) == 1
    assert messages[0]["message"] == "Keep this message."
