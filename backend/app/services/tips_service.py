"""Silnik wskazówek: alert + konkretne działanie + porady z bazy wiedzy (tabela tips)."""

from datetime import date
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

from sqlalchemy import select

from ..extensions import db
from ..models import Tip
from ..utils import format_pln
from .analytics_service import ZERO, MonthForecast, forecast_month

MAX_TIPS_PER_ALERT = 2


def _shift_suggestion(missing: Decimal, free: dict[str, Decimal]) -> str | None:
    """Szuka kategorii z zapasem, która w całości pokryje brakującą kwotę."""
    if not free:
        return None
    donor = max(free, key=free.get)
    if free[donor] < missing:
        return None
    rounded = (missing / 10).to_integral_value(ROUND_CEILING) * 10
    amount = rounded if rounded <= free[donor] else missing
    free[donor] -= amount
    return (
        f"Przesuń {format_pln(amount)} z kategorii {donor}, "
        "a zmieścisz się w budżecie do końca miesiąca."
    )


def _action(severity: str, left: Decimal, daily: Decimal, days_left: int) -> str:
    """Działanie, gdy żadna kategoria nie ma wystarczającego zapasu."""
    if severity == "exceeded":
        return (
            "Wstrzymaj wydatki, które mogą poczekać do pierwszego, "
            "a w kolejnym budżecie zaplanuj wyższy limit."
        )
    if days_left > 1 and daily > 0:
        return f"Wydawaj do {format_pln(daily)} dziennie, a zmieścisz się w limicie."
    return f"Do końca miesiąca możesz wydać jeszcze {format_pln(left)}."


def build_alerts(forecast: MonthForecast, tips: list[Tip]) -> list[dict]:
    # Zapas: ile zostanie w kategorii przy obecnym tempie. Wspólna pula dla wszystkich alertów,
    # żeby nie zaproponować dwa razy tych samych pieniędzy.
    free = {
        c.name: c.limit - c.forecast
        for c in forecast.categories
        if c.limit is not None and c.limit > c.forecast
    }
    items = [(c.category_id, c.name, c.limit, c.spent, c.forecast) for c in forecast.categories]
    # Cały budżet może być zagrożony, nawet gdy żadna kategoria z limitem nie jest
    # (np. przez wydatki w kategoriach bez limitu).
    items.append((None, "Cały budżet", forecast.income, forecast.spent, forecast.forecast))

    alerts = []
    for category_id, name, limit, spent, projected in items:
        if limit is None or projected <= limit:
            continue
        severity = "exceeded" if spent > limit else "at_risk"
        missing = projected - limit
        over = spent - limit if severity == "exceeded" else missing
        left = max(limit - spent, ZERO)
        daily = (left / max(forecast.days_left, 1)).to_integral_value(ROUND_FLOOR)

        action = _shift_suggestion(missing, free) if category_id else None
        action = action or _action(severity, left, daily, forecast.days_left)

        fields = {
            "kategoria": name,
            "kwota": format_pln(over),
            "dziennie": format_pln(daily),
        }
        matching = [
            tip
            for tip in tips
            if tip.trigger == severity and tip.category_match in (None, name.lower())
        ]
        alerts.append(
            {
                "category_id": category_id,
                "name": name,
                "severity": severity,
                "limit": limit,
                "spent": spent,
                "forecast": projected,
                "over": over,
                "action": action,
                "tips": [
                    {"title": tip.title, "body": tip.body.format(**fields)}
                    for tip in matching[:MAX_TIPS_PER_ALERT]
                ],
            }
        )
    # Najpierw przekroczenia, potem ryzyka; w grupie od największej kwoty.
    return sorted(alerts, key=lambda a: (a["severity"] != "exceeded", -a["over"]))


def get_tips(user_id: int, today: date) -> dict:
    forecast = forecast_month(user_id, today, today)
    tips = list(db.session.scalars(select(Tip).order_by(Tip.priority, Tip.id)))
    return {
        "month": forecast.month.strftime("%Y-%m"),
        "alerts": build_alerts(forecast, tips),
        "general": [
            {"title": tip.title, "body": tip.body} for tip in tips if tip.trigger == "general"
        ],
    }
