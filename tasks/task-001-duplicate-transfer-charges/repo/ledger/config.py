import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str
    db_latency: float = 0.0
    fee_bps: int = 50
    fee_min_minor: int = 10
    fee_account: str = "fees"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            db_path=os.environ.get("LEDGER_DB_PATH", "ledger.db"),
            db_latency=float(os.environ.get("LEDGER_DB_LATENCY", "0")),
            fee_bps=int(os.environ.get("LEDGER_FEE_BPS", "50")),
            fee_min_minor=int(os.environ.get("LEDGER_FEE_MIN_MINOR", "10")),
        )
