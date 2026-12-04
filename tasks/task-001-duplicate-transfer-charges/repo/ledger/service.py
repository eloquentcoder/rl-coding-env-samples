import threading
import uuid

from . import accounts, audit
from .config import Settings
from .db import connect
from .errors import InvalidRequest
from .fees import FeeSchedule
from .idempotency import IdempotencyStore
from .models import TransferResult


class TransferService:
    """Moves money between wallets.

    Every transfer carries an idempotency key (see docs/API.md); a retry with
    the same key returns the original result instead of moving money again.
    """

    # Money movement is serialized so two transfers never interleave.
    _lock = threading.Lock()

    def __init__(self, settings: Settings):
        self.settings = settings
        self.conn = connect(settings)
        self.fees = FeeSchedule(settings.fee_bps, settings.fee_min_minor)
        self.keys = IdempotencyStore(self.conn)

    def close(self) -> None:
        self.conn.close()

    def transfer(self, idempotency_key: str, source: str, dest: str, amount_minor: int) -> TransferResult:
        if not idempotency_key:
            raise InvalidRequest("idempotency_key is required")
        if source == dest:
            raise InvalidRequest("source and destination must differ")
        if not isinstance(amount_minor, int) or amount_minor <= 0:
            raise InvalidRequest("amount_minor must be a positive integer")

        previous = self.keys.lookup(idempotency_key)
        if previous is not None:
            return previous

        request_hash = IdempotencyStore.request_hash(source, dest, amount_minor)
        with self._lock:
            try:
                result = self._move(source, dest, amount_minor)
                self.keys.remember(idempotency_key, request_hash, result)
                audit.record(self.conn, source, dest, result)
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise
        return result

    def _move(self, source: str, dest: str, amount: int) -> TransferResult:
        fee = self.fees.fee_for(amount)
        source_balance = accounts.get_balance(self.conn, source)
        if not accounts.exists(self.conn, dest):
            accounts.get_balance(self.conn, dest)  # raises UnknownAccount
        if source_balance < amount + fee:
            return TransferResult("rejected", None, amount, fee, "insufficient_funds")

        accounts.set_balance(self.conn, source, source_balance - amount - fee)
        dest_balance = accounts.get_balance(self.conn, dest)
        accounts.set_balance(self.conn, dest, dest_balance + amount)
        fee_balance = accounts.get_balance(self.conn, self.settings.fee_account)
        accounts.set_balance(self.conn, self.settings.fee_account, fee_balance + fee)
        return TransferResult("completed", str(uuid.uuid4()), amount, fee)
