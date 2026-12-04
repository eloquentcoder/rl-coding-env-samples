from decimal import Decimal

KOBO_PER_NAIRA = 100


def naira(amount) -> int:
    """Convert a naira amount to integer kobo."""
    return int(Decimal(str(amount)) * KOBO_PER_NAIRA)


def to_kobo(value) -> int:
    """Round an exact kobo amount to a whole kobo for a deduction."""
    return int(round(float(value)))
