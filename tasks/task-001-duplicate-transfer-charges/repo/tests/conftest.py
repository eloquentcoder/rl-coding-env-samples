import pytest

from ledger import accounts
from ledger.config import Settings
from ledger.db import connect, init_schema
from ledger.service import TransferService


@pytest.fixture
def settings(tmp_path):
    s = Settings(db_path=str(tmp_path / "ledger.db"))
    init_schema(s)
    conn = connect(s)
    accounts.open_account(conn, "fees")
    accounts.open_account(conn, "alice", 100_000)
    accounts.open_account(conn, "bob", 0)
    conn.close()
    return s


@pytest.fixture
def service(settings):
    svc = TransferService(settings)
    yield svc
    svc.close()
