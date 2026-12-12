import secrets

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def _login_response(user, admin_code_verified=False):
    claims = {"role": user.role}
    if admin_code_verified:
        claims["admin_code_verified"] = True
    access_token = create_access_token(
        identity=str(user.id),
        additional_claims=claims,
    )
    return jsonify(access_token=access_token, user=user.to_dict()), 200


@auth_bp.post("/register")
def register():
    data = _json_body()
    if data is None:
        return jsonify(error="validation_error", message="A JSON object is required."), 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    if not isinstance(name, str) or not name.strip():
        return jsonify(error="validation_error", message="name is required."), 400
    if len(name.strip()) > 120:
        return jsonify(error="validation_error", message="name must be 120 characters or fewer."), 400
    if not isinstance(email, str) or "@" not in email or len(email) > 255:
        return jsonify(error="validation_error", message="A valid email is required."), 400
    if not isinstance(password, str) or len(password) < 8:
        return jsonify(error="validation_error", message="password must contain at least 8 characters."), 400

    user = User(
        name=name.strip(),
        email=email.strip().lower(),
        password_hash=User.hash_password(password),
        role="user",
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="conflict", message="An account with that email already exists."), 409

    return jsonify(user=user.to_dict()), 201


@auth_bp.post("/login")
def login():
    data = _json_body()
    if data is None:
        return jsonify(error="validation_error", message="A JSON object is required."), 400
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify(error="validation_error", message="email and password are required."), 400

    user = User.query.filter_by(email=email.strip().lower()).first()
    if user is None or not user.check_password(password):
        return jsonify(error="unauthorized", message="Email or password is incorrect."), 401

    if user.role == "admin":
        return jsonify(
            error="admin_login_required",
            message="Administrator accounts must use the admin sign-in tab.",
        ), 403

    return _login_response(user)


@auth_bp.post("/admin-login")
def admin_login():
    data = _json_body()
    if data is None:
        return jsonify(error="validation_error", message="A JSON object is required."), 400

    email = data.get("email")
    password = data.get("password")
    code = data.get("code")
    if not all(isinstance(value, str) and value for value in (email, password, code)):
        return jsonify(
            error="validation_error",
            message="email, password, and code are required.",
        ), 400

    configured_code = current_app.config.get("ADMIN_ACCESS_CODE")
    if not isinstance(configured_code, str) or not configured_code:
        return jsonify(
            error="configuration_error",
            message="Administrator sign-in is not configured.",
        ), 503

    user = User.query.filter_by(email=email.strip().lower()).first()
    if (
        user is None
        or user.role != "admin"
        or not user.check_password(password)
        or not secrets.compare_digest(code.strip(), configured_code)
    ):
        return jsonify(
            error="unauthorized",
            message="Administrator email, password, or access code is incorrect.",
        ), 401

    return _login_response(user, admin_code_verified=True)
