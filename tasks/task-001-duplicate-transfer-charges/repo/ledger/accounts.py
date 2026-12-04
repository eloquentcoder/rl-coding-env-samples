from .db import Connection
from .errors import UnknownAccount


def open_account(conn: Connection, account_id: str, balance_minor: int = 0) -> None:
    conn.execute(
        "INSERT INTO accounts (account_id, balance_minor) VALUES (?, ?)",
        (account_id, balance_minor),
    )
    conn.commit()


def get_balance(conn: Connection, account_id: str) -> int:
    row = conn.execute(
        "SELECT balance_minor FROM accounts WHERE account_id = ?", (account_id,)
    ).fetchone()
    if row is None:
        raise UnknownAccount(account_id)
    return row[0]


def set_balance(conn: Connection, account_id: str, balance_minor: int) -> None:
    cur = conn.execute(
        "UPDATE accounts SET balance_minor = ? WHERE account_id = ?",
        (balance_minor, account_id),
    )
    if cur.rowcount == 0:
        raise UnknownAccount(account_id)


def exists(conn: Connection, account_id: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM accounts WHERE account_id = ?", (account_id,)
    ).fetchone()
    return row is not None
