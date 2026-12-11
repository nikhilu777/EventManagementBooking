from flask import Blueprint, jsonify, request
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

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role},
    )
    return jsonify(access_token=access_token, user=user.to_dict()), 200
