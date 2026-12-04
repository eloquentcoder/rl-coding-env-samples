import sqlite3
import time
from importlib import resources

from .config import Settings


class Connection:
    """Thin wrapper over sqlite3 that pays the configured latency per statement."""

    def __init__(self, raw: sqlite3.Connection, latency: float):
        self.raw = raw
        self.latency = latency

    def execute(self, sql: str, params=()):
        if self.latency:
            time.sleep(self.latency)
        return self.raw.execute(sql, params)

    def commit(self) -> None:
        self.raw.commit()

    def rollback(self) -> None:
        self.raw.rollback()

    def close(self) -> None:
        self.raw.close()


def connect(settings: Settings) -> Connection:
    raw = sqlite3.connect(settings.db_path, timeout=5)
    raw.execute("PRAGMA journal_mode=WAL")
    return Connection(raw, settings.db_latency)


def init_schema(settings: Settings) -> None:
    raw = sqlite3.connect(settings.db_path)
    raw.executescript(resources.files("ledger").joinpath("schema.sql").read_text())
    raw.commit()
    raw.close()
