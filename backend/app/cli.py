from datetime import timedelta
from decimal import Decimal

import click
from flask import Flask

from .extensions import db
from .models import Expense
from .schemas import BudgetIn, RegisterIn
from .services import auth_service, budget_service
from .utils import today

DEMO_SPLIT = {"Czynsz": 45, "Jedzenie": 30, "Transport": 10, "Rozrywka": 10, "Rachunki": 5}
# (kategoria, kwota, opis, ile dni temu); wpisy sprzed bieżącego miesiąca trafiają na 1. dzień.
DEMO_EXPENSES = [
    ("Czynsz", "900", "Pokój", 99),
    ("Rachunki", "45", "Internet", 12),
    ("Jedzenie", "92.40", "Zakupy na tydzień", 13),
    ("Jedzenie", "28.50", "Obiad na mieście", 10),
    ("Jedzenie", "86.30", "Zakupy na tydzień", 6),
    ("Jedzenie", "34.80", "Pizza ze znajomymi", 3),
    ("Jedzenie", "18.00", "Lunch na uczelni", 0),
    ("Transport", "70", "Bilet okresowy", 14),
    ("Transport", "20", "Przejazd nocny", 5),
    ("Rozrywka", "107", "Koncert", 7),
    ("Rozrywka", "129", "Prezent i wyjście", 2),
]


def register_cli(app: Flask) -> None:
    @app.cli.command("seed-demo")
    @click.option("--email", required=True)
    @click.option("--password", required=True)
    def seed_demo(email: str, password: str):
        """Tworzy konto demonstracyjne z budżetem i wydatkami w bieżącym miesiącu."""
        data = RegisterIn(email=email, password=password, display_name="Demo")
        user = auth_service.register(data)
        ids = {c.name: c.id for c in budget_service.list_categories(user.id)}
        allocations = [{"category_id": ids[n], "percent": p} for n, p in DEMO_SPLIT.items()]
        first_day = today().replace(day=1)
        budget_service.save_budget(
            user.id, first_day, BudgetIn(income=2000, allocations=allocations)
        )
        db.session.add_all(
            Expense(
                user_id=user.id,
                category_id=ids[name],
                amount=Decimal(amount),
                description=description,
                spent_on=max(first_day, today() - timedelta(days=days_ago)),
            )
            for name, amount, description, days_ago in DEMO_EXPENSES
        )
        db.session.commit()
        click.echo(f"Utworzono konto demo: {email}")
