import hashlib
from collections import OrderedDict

from .db import Connection
from .models import TransferResult

_CACHE_SIZE = 10_000


class IdempotencyStore:
    """Remembers the result of each idempotency key.

    Recent results are kept in a small in-memory cache so retries don't pay a
    database round trip.
    """

    def __init__(self, conn: Connection):
        self.conn = conn
        self._recent: "OrderedDict[str, TransferResult]" = OrderedDict()

    @staticmethod
    def request_hash(source: str, dest: str, amount_minor: int) -> str:
        return hashlib.sha256(f"{source}|{dest}|{amount_minor}".encode()).hexdigest()

    def lookup(self, key: str):
        if key in self._recent:
            self._recent.move_to_end(key)
            return self._recent[key]
        row = self.conn.execute(
            "SELECT response FROM idempotency_keys WHERE key = ? ORDER BY created_at DESC LIMIT 1",
            (key,),
        ).fetchone()
        if row is None:
            return None
        result = TransferResult.from_json(row[0])
        self._remember_locally(key, result)
        return result

    def remember(self, key: str, request_hash: str, result: TransferResult) -> None:
        self.conn.execute(
            "INSERT INTO idempotency_keys (key, request_hash, response) VALUES (?, ?, ?)",
            (key, request_hash, result.to_json()),
        )
        self._remember_locally(key, result)

    def _remember_locally(self, key: str, result: TransferResult) -> None:
        self._recent[key] = result
        if len(self._recent) > _CACHE_SIZE:
            self._recent.popitem(last=False)
