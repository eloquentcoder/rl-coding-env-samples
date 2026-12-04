"""Monthly wallet statements."""

from dataclasses import dataclass

from . import accounts, audit
from .db import Connection


@dataclass(frozen=True)
class StatementLine:
    transfer_id: str
    direction: str  # "in" or "out"
    amount_minor: int
    fee_minor: int


@dataclass(frozen=True)
class Statement:
    account_id: str
    closing_balance_minor: int
    lines: list[StatementLine]

    @property
    def total_in(self) -> int:
        return sum(line.amount_minor for line in self.lines if line.direction == "in")

    @property
    def total_out(self) -> int:
        return sum(line.amount_minor + line.fee_minor for line in self.lines if line.direction == "out")


def build_statement(conn: Connection, account_id: str) -> Statement:
    lines = []
    for transfer_id, source, dest, amount, fee, status in audit.history(conn, account_id):
        if status != "completed":
            continue
        if source == account_id:
            lines.append(StatementLine(transfer_id, "out", amount, fee))
        elif dest == account_id:
            lines.append(StatementLine(transfer_id, "in", amount, 0))
    return Statement(account_id, accounts.get_balance(conn, account_id), lines)


def render_text(statement: Statement) -> str:
    rows = [f"Statement for {statement.account_id}"]
    for line in statement.lines:
        sign = "+" if line.direction == "in" else "-"
        fee = f" (fee {line.fee_minor / 100:,.2f})" if line.fee_minor else ""
        rows.append(f"{line.transfer_id}  {sign}{line.amount_minor / 100:,.2f}{fee}")
    rows.append(f"Closing balance: {statement.closing_balance_minor / 100:,.2f}")
    return "\n".join(rows)
