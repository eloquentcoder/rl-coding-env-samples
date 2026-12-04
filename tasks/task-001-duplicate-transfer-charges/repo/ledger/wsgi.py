"""Minimal WSGI entry point used by gunicorn (deploy/gunicorn.conf.py)."""

import json

from .api import handle_transfer
from .config import Settings
from .service import TransferService

_service = None


def _get_service() -> TransferService:
    global _service
    if _service is None:  # one service, and one DB connection, per worker process
        _service = TransferService(Settings.from_env())
    return _service


def app(environ, start_response):
    if environ.get("PATH_INFO") != "/transfers" or environ.get("REQUEST_METHOD") != "POST":
        start_response("404 Not Found", [("Content-Type", "application/json")])
        return [b'{"error": "not_found"}']
    length = int(environ.get("CONTENT_LENGTH") or 0)
    status, body = handle_transfer(_get_service(), environ["wsgi.input"].read(length))
    reason = {200: "OK", 201: "Created", 404: "Not Found", 409: "Conflict", 422: "Unprocessable Entity"}
    start_response(f"{status} {reason.get(status, '')}", [("Content-Type", "application/json")])
    return [json.dumps(body).encode()]
