from decimal import Decimal

from .components import MonthlyPay

PENSION_RATE = Decimal("0.08")
NHF_RATE = Decimal("0.025")
RENT_RELIEF_RATE = Decimal("0.20")
RENT_RELIEF_CAP = 500_000 * 100  # kobo


def pension(pay: MonthlyPay) -> Decimal:
    return pay.pensionable * PENSION_RATE


def nhf(pay: MonthlyPay) -> Decimal:
    return pay.basic * NHF_RATE


def taxable_before_rent(pay: MonthlyPay) -> Decimal:
    """Gross less pension and NHF for one month."""
    return pay.gross - pension(pay) - nhf(pay)


def rent_relief(annual_rent: int) -> Decimal:
    """Annual rent relief, in kobo."""
    return min(annual_rent, RENT_RELIEF_CAP) * RENT_RELIEF_RATE
