"""Download files attached to tasks."""

from flask import Blueprint, current_app, send_from_directory

bp = Blueprint("attachments", __name__, url_prefix="/attachments")


@bp.get("/<path:filename>")
def download(filename):
    # send_from_directory rejects paths that escape the directory and returns 404.
    return send_from_directory(current_app.config["ATTACHMENTS_DIR"], filename)
