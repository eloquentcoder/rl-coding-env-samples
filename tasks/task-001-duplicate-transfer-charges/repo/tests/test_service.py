import pytest

from ledger import InvalidRequest, UnknownAccount, accounts


def balance(service, account):
    return accounts.get_balance(service.conn, account)


def test_transfer_moves_money_and_charges_fee(service):
    result = service.transfer("k1", "alice", "bob", 10_000)
    assert result.status == "completed"
    assert result.fee_minor == 50
    assert balance(service, "alice") == 89_950
    assert balance(service, "bob") == 10_000
    assert balance(service, "fees") == 50


def test_retry_returns_original_result(service):
    first = service.transfer("k1", "alice", "bob", 10_000)
    second = service.transfer("k1", "alice", "bob", 10_000)
    assert second == first
    assert balance(service, "alice") == 89_950


def test_insufficient_funds_rejected(service):
    result = service.transfer("k1", "bob", "alice", 500)
    assert result.status == "rejected"
    assert result.reason == "insufficient_funds"
    assert balance(service, "bob") == 0


def test_unknown_account(service):
    with pytest.raises(UnknownAccount):
        service.transfer("k1", "carol", "bob", 100)
    with pytest.raises(UnknownAccount):
        service.transfer("k2", "alice", "carol", 100)
    assert balance(service, "alice") == 100_000


def test_invalid_requests(service):
    with pytest.raises(InvalidRequest):
        service.transfer("", "alice", "bob", 100)
    with pytest.raises(InvalidRequest):
        service.transfer("k1", "alice", "alice", 100)
    with pytest.raises(InvalidRequest):
        service.transfer("k1", "alice", "bob", 0)
