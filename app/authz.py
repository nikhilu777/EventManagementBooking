from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from app import db
from app.models import User


def admin_required(view):
    @wraps(view)
    @jwt_required()
    def wrapped(*args, **kwargs):
        user = db.session.get(User, int(get_jwt_identity()))
        if user is None:
            return jsonify(error="unauthorized", message="Account no longer exists."), 401
        if user.role != "admin":
            return jsonify(error="forbidden", message="Administrator access is required."), 403
        if not get_jwt().get("admin_code_verified"):
            return jsonify(
                error="forbidden",
                message="Administrator sign-in with the access code is required.",
            ), 403
        return view(*args, **kwargs)

    return wrapped
