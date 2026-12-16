import calendar
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from .errors import ApiError

WARSAW = ZoneInfo("Europe/Warsaw")


def today() -> date:
    return datetime.now(WARSAW).date()


def month_bounds(day: date) -> tuple[date, date]:
    last = calendar.monthrange(day.year, day.month)[1]
    return day.replace(day=1), day.replace(day=last)


def parse_month(value: str) -> date:
    try:
        month = date.fromisoformat(f"{value}-01")
    except ValueError:
        month = None
    if month is None or not 2000 <= month.year <= 2100:
        raise ApiError(422, "validation_error", "Podaj miesiąc w formacie RRRR-MM.")
    return month


def format_pln(amount: Decimal) -> str:
    """1234.5 -> '1 234,50 zł', 40 -> '40 zł'."""
    text = f"{amount:,.2f}".replace(",", " ").replace(".", ",").removesuffix(",00")
    return f"{text} zł"


def decimals_to_float(value):
    """Zamienia Decimal na liczby JSON w całej strukturze odpowiedzi."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {key: decimals_to_float(item) for key, item in value.items()}
    if isinstance(value, list):
        return [decimals_to_float(item) for item in value]
    return value
