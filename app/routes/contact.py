import re
import smtplib
import ssl
from email.message import EmailMessage

from flask import Blueprint, current_app, jsonify, request

from app import db
from app.models import ContactMessage

contact_bp = Blueprint("contact", __name__, url_prefix="/api/contact")
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


@contact_bp.post("/careers")
def send_careers_message():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="validation_error", message="A JSON object is required."), 400

    name = data.get("name")
    email = data.get("email")
    body = data.get("message")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
        return jsonify(
            error="validation_error",
            message="name is required and must be 120 characters or fewer.",
        ), 400
    if (
        not isinstance(email, str)
        or len(email) > 254
        or not EMAIL_PATTERN.fullmatch(email.strip())
    ):
        return jsonify(error="validation_error", message="A valid email is required."), 400
    if not isinstance(body, str) or not body.strip() or len(body.strip()) > 5000:
        return jsonify(
            error="validation_error",
            message="message is required and must be 5000 characters or fewer.",
        ), 400

    contact_message = ContactMessage(
        name=name.strip(),
        email=email.strip(),
        message=body.strip(),
    )
    db.session.add(contact_message)
    db.session.commit()

    smtp_host = current_app.config.get("SMTP_HOST")
    smtp_username = current_app.config.get("SMTP_USERNAME")
    smtp_password = current_app.config.get("SMTP_PASSWORD")
    smtp_from = current_app.config.get("SMTP_FROM") or smtp_username
    recipient = current_app.config.get("CEO_CONTACT_EMAIL")
    if not all((smtp_host, smtp_username, smtp_password, smtp_from, recipient)):
        return jsonify(
            message="Your message was saved to the admin inbox.",
            email_sent=False,
        ), 201

    try:
        smtp_port = int(current_app.config.get("SMTP_PORT", 587))
    except (TypeError, ValueError):
        current_app.logger.error("Contact email delivery has an invalid SMTP port.")
        return jsonify(
            message=(
                "Your message was saved to the admin inbox, but email notification "
                "is not configured correctly."
            ),
            email_sent=False,
        ), 201
    if not 1 <= smtp_port <= 65535:
        current_app.logger.error("Contact email delivery has an invalid SMTP port.")
        return jsonify(
            message=(
                "Your message was saved to the admin inbox, but email notification "
                "is not configured correctly."
            ),
            email_sent=False,
        ), 201

    email_message = EmailMessage()
    email_message["Subject"] = "New message from the Events careers page"
    email_message["From"] = smtp_from
    email_message["To"] = recipient
    email_message["Reply-To"] = email.strip()
    email_message.set_content(
        f"Name: {name.strip()}\n"
        f"Email: {email.strip()}\n\n"
        f"Message:\n{body.strip()}\n"
    )

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(smtp_username, smtp_password)
            smtp.send_message(email_message)
    except (OSError, smtplib.SMTPException):
        current_app.logger.exception("Unable to deliver a Careers page message.")
        return jsonify(
            message=(
                "Your message was saved to the admin inbox, but the email "
                "notification could not be sent."
            ),
            email_sent=False,
        ), 201

    return jsonify(
        message="Your message was saved to the admin inbox and emailed to the CEO.",
        email_sent=True,
    ), 201
