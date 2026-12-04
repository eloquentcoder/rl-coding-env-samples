import json

from ledger.api import handle_transfer


def call(service, **payload):
    return handle_transfer(service, json.dumps(payload).encode())


def test_created(service):
    status, body = call(service, idempotency_key="k1", source="alice", dest="bob", amount_minor=1_000)
    assert status == 201 and body["status"] == "completed" and body["fee_minor"] == 10


def test_rejected_is_200(service):
    status, body = call(service, idempotency_key="k1", source="bob", dest="alice", amount_minor=1_000)
    assert status == 200 and body["reason"] == "insufficient_funds"


def test_missing_fields(service):
    status, body = call(service, source="alice")
    assert status == 422


def test_unknown_wallet(service):
    status, _ = call(service, idempotency_key="k1", source="nobody", dest="bob", amount_minor=1)
    assert status == 404
