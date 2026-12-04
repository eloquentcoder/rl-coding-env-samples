from dataclasses import dataclass, field


@dataclass(frozen=True)
class MonthlyPay:
    """One month's pay components, in kobo."""

    basic: int
    housing: int = 0
    transport: int = 0
    other: int = 0

    @property
    def gross(self) -> int:
        return self.basic + self.housing + self.transport + self.other

    @property
    def pensionable(self) -> int:
        return self.basic + self.housing + self.transport


@dataclass
class Employee:
    employee_id: str
    annual_rent: int = 0  # kobo, as declared by the employee
    months: dict[int, MonthlyPay] = field(default_factory=dict)  # month number -> pay

    def __post_init__(self):
        if self.months:
            numbers = sorted(self.months)
            if numbers != list(range(numbers[0], numbers[-1] + 1)):
                raise ValueError("months must be consecutive")
            if numbers[0] < 1 or numbers[-1] > 12:
                raise ValueError("months must be between 1 and 12")
