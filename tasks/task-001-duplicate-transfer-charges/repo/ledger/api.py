"""Request handling for POST /transfers, independent of the web framework."""

import json

from .errors import IdempotencyConflict, InvalidRequest, UnknownAccount
from .service import TransferService

REQUIRED = ("idempotency_key", "source", "dest", "amount_minor")


def handle_transfer(service: TransferService, body: bytes) -> tuple[int, dict]:
    try:
        payload = json.loads(body or b"{}")
    except json.JSONDecodeError:
        return 422, {"error": "invalid_json"}
    missing = [field for field in REQUIRED if field not in payload]
    if missing:
        return 422, {"error": f"missing fields: {', '.join(missing)}"}
    try:
        result = service.transfer(
            payload["idempotency_key"], payload["source"], payload["dest"], payload["amount_minor"]
        )
    except UnknownAccount:
        return 404, {"error": "unknown_account"}
    except IdempotencyConflict:
        return 409, {"error": "idempotency_conflict"}
    except InvalidRequest as exc:
        return 422, {"error": str(exc)}
    body = {
        "status": result.status,
        "transfer_id": result.transfer_id,
        "amount_minor": result.amount_minor,
        "fee_minor": result.fee_minor,
    }
    if result.reason:
        body["reason"] = result.reason
    return (201 if result.status == "completed" else 200), body
