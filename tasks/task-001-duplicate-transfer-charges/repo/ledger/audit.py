from .db import Connection
from .models import TransferResult


def record(conn: Connection, source: str, dest: str, result: TransferResult) -> None:
    conn.execute(
        "INSERT INTO audit_log (transfer_id, source, dest, amount, fee, status) VALUES (?, ?, ?, ?, ?, ?)",
        (result.transfer_id, source, dest, result.amount_minor, result.fee_minor, result.status),
    )


def history(conn: Connection, account_id: str) -> list[tuple]:
    return conn.execute(
        "SELECT transfer_id, source, dest, amount, fee, status FROM audit_log "
        "WHERE source = ? OR dest = ? ORDER BY id",
        (account_id, account_id),
    ).fetchall()
