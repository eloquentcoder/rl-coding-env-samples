from decimal import Decimal

# (width of band in kobo, rate). None = everything above.
BANDS = [
    (800_000 * 100, Decimal("0.00")),
    (2_200_000 * 100, Decimal("0.15")),
    (9_000_000 * 100, Decimal("0.18")),
    (13_000_000 * 100, Decimal("0.21")),
    (25_000_000 * 100, Decimal("0.23")),
    (None, Decimal("0.25")),
]


def annual_tax(taxable) -> Decimal:
    """Exact annual tax, in kobo, on annual taxable income in kobo."""
    remaining = Decimal(taxable)
    tax = Decimal(0)
    for width, rate in BANDS:
        if remaining <= 0:
            break
        portion = remaining if width is None else min(remaining, Decimal(width))
        tax += portion * rate
        remaining -= portion
    return tax
