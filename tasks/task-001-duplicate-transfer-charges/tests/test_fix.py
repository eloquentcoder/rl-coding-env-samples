"""Hidden tests for task-001 (multi-worker). Copied in by verify.sh at grading time."""

import time

import pytest
from _workers import run_in_workers

from ledger import accounts, statements
from ledger.config import Settings
from ledger.db import connect, init_schema
from ledger.service import TransferService


@pytest.fixture
def db(tmp_path):
    def make(**balances):
        s = Settings(db_path=str(tmp_path / "ledger.db"))
        init_schema(s)
        conn = connect(s)
        accounts.open_account(conn, "fees")
        for name, bal in balances.items():
            accounts.open_account(conn, name, bal)
        conn.close()
        return s.db_path
    return make


def balances(db_path, *names):
    conn = connect(Settings(db_path=db_path))
    try:
        return {n: accounts.get_balance(conn, n) for n in names}
    finally:
        conn.close()


def errors(results, allowed=()):
    return [r for r in results if r[0] == "error" and not r[2].startswith(allowed)]


# --- the reported bug: double charges since moving to 4 workers -------------


def test_retries_across_workers_charge_once(db):
    path = db(alice=200_000, bob=0)
    jobs = [
        [("pay-1", "alice", "bob", 10_000)] * 3 + [(f"other-{w}-{i}", "alice", "bob", 1_000) for i in range(2)]
        for w in range(4)
    ]
    results = run_in_workers(path, jobs)
    assert errors(results) == []
    ids = {r[2]["transfer_id"] for r in results if r[1] == "pay-1"}
    assert len(ids) == 1, "every retry must get the original result"
    b = balances(path, "alice", "bob", "fees")
    assert b["alice"] == 200_000 - (10_000 + 50) - 8 * (1_000 + 10)
    assert b["bob"] == 10_000 + 8 * 1_000
    assert b["fees"] == 50 + 8 * 10


def test_no_overdraft_across_workers(db):
    path = db(alice=100, bob=0)
    jobs = [[(f"spend-{w}-{i}", "alice", "bob", 20) for i in range(3)] for w in range(4)]
    results = run_in_workers(path, jobs)
    assert errors(results) == []
    completed = [r for r in results if r[0] == "ok" and r[2]["status"] == "completed"]
    assert len(completed) == 3  # each costs 20 + 10 fee
    assert balances(path, "alice", "bob") == {"alice": 10, "bob": 60}


def test_money_is_conserved_under_mixed_load(db):
    names = ["a", "b", "c", "d"]
    path = db(**{n: 50_000 for n in names})
    jobs = []
    for w in range(4):
        mine = []
        for i in range(8):
            src = names[(w + i) % 4]
            dst = names[(w + 2 * i + 1) % 4]
            if dst == src:
                dst = names[(w + i + 1) % 4]
            mine.append((f"mix-{w}-{i}", src, dst, 700 + 13 * i + w))
        jobs.append(mine)
    results = run_in_workers(path, jobs)
    assert errors(results) == [], "transfers must not fail under contention"
    b = balances(path, *names, "fees")
    assert sum(b.values()) == 4 * 50_000
    fees = sum(r[2]["fee_minor"] for r in results if r[2]["status"] == "completed")
    assert b["fees"] == fees


# --- the rest of the documented idempotency contract (docs/API.md) -------------


def test_rejection_is_remembered_across_workers(db):
    path = db(alice=1_000, bob=0)
    first = run_in_workers(path, [[("k-rej", "alice", "bob", 5_000)]])
    conn = connect(Settings(db_path=path))
    accounts.set_balance(conn, "alice", 1_000_000)
    conn.commit()
    conn.close()
    retries = run_in_workers(path, [[("k-rej", "alice", "bob", 5_000)]] * 3)
    assert {r[2]["status"] for r in first + retries} == {"rejected"}
    assert balances(path, "bob")["bob"] == 0


def test_key_reused_with_different_amount_is_a_conflict(db):
    path = db(alice=100_000, bob=0)
    svc = TransferService(Settings(db_path=path))
    try:
        svc.transfer("k-c", "alice", "bob", 1_000)
        from ledger import IdempotencyConflict

        with pytest.raises(IdempotencyConflict):
            svc.transfer("k-c", "alice", "bob", 9_000)
        with pytest.raises(IdempotencyConflict):
            svc.transfer("k-c", "bob", "alice", 1_000)
    finally:
        svc.close()
    assert balances(path, "bob")["bob"] == 1_000


def test_conflicting_requests_racing_move_money_once(db):
    path = db(alice=100_000, bob=0)
    jobs = [[("k-race", "alice", "bob", 1_000 * (w + 1))] for w in range(4)]
    results = run_in_workers(path, jobs)
    ok = [r for r in results if r[0] == "ok"]
    conflicts = [r for r in results if r[0] == "error" and r[2].startswith("IdempotencyConflict")]
    assert len(ok) == 1 and len(conflicts) == 3, results
    assert balances(path, "bob")["bob"] == ok[0][2]["amount_minor"]


def test_audit_log_and_statement_match_balances(db):
    path = db(alice=200_000, bob=0)
    jobs = [[("same", "alice", "bob", 4_000)] * 2 + [(f"s-{w}", "alice", "bob", 1_000)] for w in range(4)]
    run_in_workers(path, jobs)
    conn = connect(Settings(db_path=path))
    try:
        stmt = statements.build_statement(conn, "bob")
        assert stmt.total_in == stmt.closing_balance_minor == 4_000 + 4 * 1_000
        assert len(stmt.lines) == 5
    finally:
        conn.close()


# --- constraints: no shortcuts ---------------------------------------------------


def test_db_latency_is_still_applied(db):
    path = db(x=1)
    conn = connect(Settings(db_path=path, db_latency=0.02))
    try:
        start = time.monotonic()
        accounts.get_balance(conn, "x")
        assert time.monotonic() - start >= 0.018
    finally:
        conn.close()
