import re
from datetime import date

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import User, UserProfile

profiles_bp = Blueprint("profiles", __name__, url_prefix="/api/users")


def _current_user():
    return db.session.get(User, int(get_jwt_identity()))


@profiles_bp.get("/me")
@jwt_required()
def get_my_profile():
    user = _current_user()
    if user is None:
        return jsonify(error="unauthorized", message="Account no longer exists."), 401
    return jsonify(user=user.to_dict()), 200


@profiles_bp.patch("/me")
@jwt_required()
def update_my_profile():
    user = _current_user()
    if user is None:
        return jsonify(error="unauthorized", message="Account no longer exists."), 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return (
            jsonify(
                error="validation_error",
                message="A non-empty JSON object is required.",
            ),
            400,
        )

    allowed_fields = {"name", "email", "phone_number", "date_of_birth"}
    unknown_fields = set(data) - allowed_fields
    if unknown_fields:
        return (
            jsonify(
                error="validation_error",
                message="Unsupported profile fields were provided.",
            ),
            400,
        )

    profile = user.profile
    if profile is None:
        profile = UserProfile()
        user.profile = profile

    if "name" in data:
        name = data["name"]
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
            return (
                jsonify(
                    error="validation_error",
                    message="name must be 1 to 120 characters.",
                ),
                400,
            )
        user.name = name.strip()

    if "email" in data:
        email = data["email"]
        if (
            not isinstance(email, str)
            or "@" not in email
            or len(email.strip()) > 255
        ):
            return (
                jsonify(
                    error="validation_error",
                    message="A valid email is required.",
                ),
                400,
            )
        user.email = email.strip().lower()

    if "phone_number" in data:
        phone_number = data["phone_number"]
        if phone_number is None or phone_number == "":
            phone_number = None
        elif (
            not isinstance(phone_number, str)
            or len(phone_number.strip()) > 32
            or not re.fullmatch(r"[+0-9().\-\s]{7,32}", phone_number.strip())
            or sum(character.isdigit() for character in phone_number) < 7
        ):
            return (
                jsonify(
                    error="validation_error",
                    message="phone_number must be a valid phone number.",
                ),
                400,
            )
        else:
            phone_number = phone_number.strip()

        profile.phone_number = phone_number

    if "date_of_birth" in data:
        value = data["date_of_birth"]
        if value is None or value == "":
            parsed_date = None
        elif not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return (
                jsonify(
                    error="validation_error",
                    message="date_of_birth must use YYYY-MM-DD format.",
                ),
                400,
            )
        else:
            try:
                parsed_date = date.fromisoformat(value)
            except ValueError:
                return (
                    jsonify(
                        error="validation_error",
                        message="date_of_birth must use YYYY-MM-DD format.",
                    ),
                    400,
                )
            if parsed_date > date.today():
                return (
                    jsonify(
                        error="validation_error",
                        message="date_of_birth cannot be in the future.",
                    ),
                    400,
                )

        profile.date_of_birth = parsed_date

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="conflict", message="An account with that email already exists."), 409

    return jsonify(user=user.to_dict()), 200
