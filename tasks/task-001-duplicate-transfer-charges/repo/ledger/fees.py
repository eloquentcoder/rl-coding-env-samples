from dataclasses import dataclass


@dataclass(frozen=True)
class FeeSchedule:
    """fee = max(minimum, amount * bps / 10_000), rounded half up, in minor units."""

    basis_points: int = 50
    minimum_minor: int = 10

    def fee_for(self, amount_minor: int) -> int:
        if amount_minor <= 0:
            raise ValueError("amount must be positive")
        proportional = (amount_minor * self.basis_points + 5_000) // 10_000
        return max(self.minimum_minor, proportional)
