import json
from dataclasses import asdict, dataclass
from typing import Optional


@dataclass(frozen=True)
class TransferResult:
    status: str  # "completed" or "rejected"
    transfer_id: Optional[str]
    amount_minor: int
    fee_minor: int
    reason: Optional[str] = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)

    @classmethod
    def from_json(cls, raw: str) -> "TransferResult":
        return cls(**json.loads(raw))
