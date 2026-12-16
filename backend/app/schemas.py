"""Walidacja danych wejściowych."""

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Money = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
Percent = Annotated[Decimal, Field(gt=0, le=100, decimal_places=2)]
DateInRange = Annotated[date, Field(ge=date(2000, 1, 1), le=date(2100, 12, 31))]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


def _text(max_length: int):
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)
    ]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginIn(Schema):
    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=200)]


class RegisterIn(LoginIn):
    display_name: _text(60)
    password: Annotated[str, Field(min_length=8, max_length=200)]

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Hasło jest za długie (maks. 72 bajty).")
        return value


class CategoryIn(Schema):
    name: _text(40)


class AllocationIn(Schema):
    category_id: int
    percent: Percent


class BudgetIn(Schema):
    income: Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
    allocations: Annotated[list[AllocationIn], Field(max_length=50)]

    @model_validator(mode="after")
    def check_allocations(self):
        ids = [item.category_id for item in self.allocations]
        if len(ids) != len(set(ids)):
            raise ValueError("Każda kategoria może wystąpić w budżecie tylko raz.")
        total = sum(item.percent for item in self.allocations)
        if total > 100:
            raise ValueError(f"Suma podziału to {total}%, a może wynosić najwyżej 100%.")
        return self


class ExpenseIn(Schema):
    category_id: int
    amount: Money
    spent_on: DateInRange
    description: Description = ""


class ExpensePatch(Schema):
    category_id: int | None = None
    amount: Money | None = None
    spent_on: DateInRange | None = None
    description: Description | None = None


class DateRange(Schema):
    date_from: Annotated[DateInRange, Field(alias="from")]
    date_to: Annotated[DateInRange, Field(alias="to")]

    @model_validator(mode="after")
    def check_order(self):
        if self.date_from > self.date_to:
            raise ValueError("Początek przedziału nie może być późniejszy niż koniec.")
        if (self.date_to - self.date_from).days > 731:
            raise ValueError("Przedział może obejmować najwyżej 2 lata.")
        return self


class ExpenseFilters(Schema):
    page: Annotated[int, Field(ge=1, le=100_000)] = 1
    per_page: Annotated[int, Field(ge=1, le=100)] = 20
    category_id: int | None = None
    date_from: Annotated[DateInRange | None, Field(alias="from")] = None
    date_to: Annotated[DateInRange | None, Field(alias="to")] = None
    q: Annotated[str, Field(max_length=100)] = ""


class ChatIn(Schema):
    message: _text(1000)
