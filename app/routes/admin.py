"""Admin-only maintenance routes."""

import hmac

from flask import Blueprint, current_app, jsonify, request

from app.extensions import db
from app.models import Task

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _bearer_token():
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    return token.strip() if scheme.lower() == "bearer" and token.strip() else None


@bp.post("/reset")
def reset():
    """Delete every task. Requires the admin token in an Authorization: Bearer header."""
    token = _bearer_token()
    if token is None:
        return jsonify({"error": "authentication required"}), 401
    expected = current_app.config.get("ADMIN_TOKEN")
    if not expected or not hmac.compare_digest(token, expected):
        return jsonify({"error": "forbidden"}), 403
    deleted = Task.query.delete()
    db.session.commit()
    return jsonify({"deleted": deleted})
