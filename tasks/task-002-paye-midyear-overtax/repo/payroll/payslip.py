from dataclasses import dataclass

from .bands import annual_tax
from .components import Employee
from .money import to_kobo
from .reliefs import nhf, pension, rent_relief, taxable_before_rent


@dataclass(frozen=True)
class Payslip:
    month: int
    gross: int
    pension: int
    nhf: int
    paye: int


def run_year(employee: Employee) -> list[Payslip]:
    """Produce the year's payslips for one employee."""
    relief = rent_relief(employee.annual_rent)
    slips = []
    for month in sorted(employee.months):
        pay = employee.months[month]
        annual_taxable = max(0, taxable_before_rent(pay) * 12 - relief)
        paye = to_kobo(annual_tax(annual_taxable) / 12)
        slips.append(
            Payslip(
                month=month,
                gross=pay.gross,
                pension=to_kobo(pension(pay)),
                nhf=to_kobo(nhf(pay)),
                paye=paye,
            )
        )
    return slips
