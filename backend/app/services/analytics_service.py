"""Analiza budżetu: sumy kategorii liczy funkcja SQL, szeregi czasowe i prognozę Pandas."""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd
from sqlalchemy import func, select, text

from ..extensions import db
from ..models import Budget, Expense
from ..utils import month_bounds

CENT = Decimal("0.01")
ZERO = Decimal("0.00")

# Mniej dni z wydatkami to za mało, by mówić o tempie. Dzięki temu czynsz zapłacony raz
# nie jest mnożony przez liczbę dni miesiąca.
MIN_DAYS_FOR_TREND = 3


@dataclass
class CategoryForecast:
    category_id: int
    name: str
    limit: Decimal | None
    spent: Decimal
    forecast: Decimal


@dataclass
class MonthForecast:
    month: date
    days_left: int  # łącznie z dniem dzisiejszym
    income: Decimal | None
    spent: Decimal
    forecast: Decimal
    categories: list[CategoryForecast]


def budget_status(spent: Decimal, limit: Decimal | None) -> str:
    """Odpowiednik fn_budget_status z bazy (zgodność pilnuje test)."""
    if limit is None:
        return "unplanned"
    if spent > limit:
        return "exceeded"
    if limit > 0 and spent >= Decimal("0.7") * limit:
        return "warning"
    return "ok"


def usage_percent(spent: Decimal, limit: Decimal | None) -> Decimal | None:
    """Zaokrągla połówki w górę, tak jak ROUND w PostgreSQL (wbudowane round() robi inaczej)."""
    if not limit:
        return None
    return (100 * spent / limit).quantize(Decimal("0.1"), ROUND_HALF_UP)


def category_summary(user_id: int, start: date, end: date) -> list[dict]:
    query = text("SELECT * FROM fn_category_summary(:user_id, :start, :end)")
    rows = db.session.execute(query, {"user_id": user_id, "start": start, "end": end})
    return [dict(row) for row in rows.mappings()]


def planned_income(user_id: int, start: date, end: date) -> Decimal | None:
    query = select(func.sum(Budget.income)).where(
        Budget.user_id == user_id, Budget.month.between(start.replace(day=1), end)
    )
    return db.session.scalar(query)


def load_expenses(user_id: int, start: date, end: date) -> pd.DataFrame:
    """Wydatki z przedziału. Kwoty w groszach (int), żeby sumy w Pandas były dokładne."""
    query = select(Expense.category_id, Expense.spent_on, Expense.amount).where(
        Expense.user_id == user_id, Expense.spent_on.between(start, end)
    )
    rows = db.session.execute(query).all()
    return pd.DataFrame(
        {
            "category_id": pd.Series([row.category_id for row in rows], dtype="int64"),
            "spent_on": pd.to_datetime([row.spent_on for row in rows]),
            "cents": pd.Series([int(row.amount * 100) for row in rows], dtype="int64"),
        }
    )


def daily_totals(frame: pd.DataFrame, start: date, end: date) -> list[dict]:
    days = pd.date_range(start, end, freq="D")
    daily = frame.groupby("spent_on")["cents"].sum().reindex(days, fill_value=0)
    return [
        {"date": day.date().isoformat(), "spent": cents / 100, "cumulative": total / 100}
        for day, cents, total in zip(days, daily, daily.cumsum(), strict=True)
    ]


def summary(user_id: int, start: date, end: date) -> dict:
    categories = category_summary(user_id, start, end)
    income = planned_income(user_id, start, end)
    spent = sum((row["spent"] for row in categories), ZERO)
    return {
        "from": start.isoformat(),
        "to": end.isoformat(),
        "income": income,
        "spent": spent,
        "remaining": None if income is None else income - spent,
        "status": budget_status(spent, income),
        "categories": [
            {
                "category_id": row["category_id"],
                "name": row["category_name"],
                "limit": row["limit_amount"],
                "spent": row["spent"],
                "status": row["status"],
                "usage_percent": usage_percent(row["spent"], row["limit_amount"]),
            }
            for row in categories
        ],
        "daily": daily_totals(load_expenses(user_id, start, end), start, end),
    }


def forecast_month(user_id: int, month: date, today: date) -> MonthForecast:
    """Prognoza na koniec miesiąca: średnie dzienne tempo × liczba dni miesiąca."""
    start, end = month_bounds(month)
    elapsed = min(max((today - start).days + 1, 0), end.day)
    frame = load_expenses(user_id, start, end)
    past = frame[frame["spent_on"] <= pd.Timestamp(today)]
    stats = past.groupby("category_id").agg(
        cents=("cents", "sum"), active_days=("spent_on", "nunique")
    )

    categories = []
    for row in category_summary(user_id, start, end):
        spent = forecast = row["spent"]
        if row["category_id"] in stats.index:
            stat = stats.loc[row["category_id"]]
            if stat["active_days"] >= MIN_DAYS_FOR_TREND:
                projected = Decimal(int(stat["cents"])) / 100 * end.day / elapsed
                # Wydatki wpisane z przyszłą datą są już w spent, więc bierzemy większą z wartości.
                forecast = max(spent, projected.quantize(CENT, ROUND_HALF_UP))
        categories.append(
            CategoryForecast(
                row["category_id"], row["category_name"], row["limit_amount"], spent, forecast
            )
        )

    return MonthForecast(
        month=start,
        days_left=0 if today > end else (end - max(today, start)).days + 1,
        income=planned_income(user_id, start, end),
        spent=sum((c.spent for c in categories), ZERO),
        forecast=sum((c.forecast for c in categories), ZERO),
        categories=categories,
    )
