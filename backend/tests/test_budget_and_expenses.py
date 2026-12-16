import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db


def test_budget_is_created_replaced_and_deleted(user):
    assert user.budget("2026-12", 2000, Czynsz=45, Jedzenie=30).status_code == 200
    # 100% w innym układzie: zapis nie może się potknąć o stary podział.
    response = user.budget("2026-12", 2500.5, Jedzenie=60, Transport=40)
    assert response.json["income"] == 2500.5
    assert response.json["allocated_percent"] == 100
    assert [a["name"] for a in response.json["allocations"]] == ["Jedzenie", "Transport"]
    assert len(user.get("/budgets").json) == 1
    assert user.call("DELETE", "/budgets/2026-12").status_code == 204
    assert user.get("/budgets/2026-12").status_code == 404


def test_api_rejects_allocations_over_100_percent(user):
    response = user.budget("2026-12", 2000, Czynsz=60, Jedzenie=40.01)
    assert response.status_code == 422
    assert "100.01%" in response.json["error"]["message"]


def test_database_rejects_allocations_over_100_percent(user, context):
    user.budget("2026-12", 2000, Czynsz=60, Jedzenie=40)
    with pytest.raises(IntegrityError, match="ck_budgets_allocated_percent"):
        db.session.execute(db.text("UPDATE allocations SET percent = percent + 1"))
    db.session.rollback()


def test_allocated_percent_follows_allocations(user, context):
    user.budget("2026-12", 2000, Czynsz=60, Jedzenie=40)
    db.session.execute(db.text("DELETE FROM allocations WHERE percent = 60"))
    db.session.execute(db.text("UPDATE allocations SET percent = 25.5"))
    assert float(db.session.scalar(db.text("SELECT allocated_percent FROM budgets"))) == 25.5


@pytest.mark.parametrize("month", ["2026-13", "2026-1", "grudzien", "1999-01", "2026-12-01"])
def test_month_format(user, month):
    assert user.budget(month, 100).status_code == 422


def test_categories_crud(user):
    created = user.post("/categories", {"name": "  Siłownia "})
    assert created.json["name"] == "Siłownia"
    assert user.post("/categories", {"name": "siłownia"}).status_code == 409
    path = f"/categories/{created.json['id']}"
    assert user.call("PATCH", path, {"name": "Sport"}).json["name"] == "Sport"
    assert user.call("DELETE", path).status_code == 204


def test_used_category_cannot_be_deleted(user):
    user.expense("Jedzenie", 10, "2026-12-01")
    response = user.call("DELETE", f"/categories/{user.categories['Jedzenie']}")
    assert response.status_code == 409
    assert response.json["error"]["code"] == "category_in_use"


def test_expenses_crud(user):
    created = user.expense("Jedzenie", 12.34, "2026-12-05", "Obiad")
    assert created.status_code == 201
    path = f"/expenses/{created.json['id']}"
    changed = user.call("PATCH", path, {"amount": 20, "category_id": user.categories["Transport"]})
    assert changed.json["amount"] == 20
    assert changed.json["category_name"] == "Transport"
    assert changed.json["description"] == "Obiad"
    assert user.call("DELETE", path).status_code == 204
    assert user.get(path).status_code == 404


@pytest.mark.parametrize(
    "change", [{"amount": 0}, {"amount": -5}, {"amount": 1.234}, {"spent_on": "05.12.2026"}]
)
def test_expense_validation(user, change):
    body = {"category_id": user.categories["Jedzenie"], "amount": 5, "spent_on": "2026-12-05"}
    response = user.post("/expenses", body | change)
    assert response.status_code == 422
    assert set(response.json["error"]["fields"]) == set(change)


def test_expenses_pagination_and_filters(user):
    for day in range(1, 26):
        user.expense("Jedzenie", day, f"2026-12-{day:02}", f"Zakup 100% nr {day}")
    user.expense("Transport", 50, "2026-11-30", "Bilet")

    page = user.get("/expenses?page=2&per_page=10").json
    assert page["total"] == 26
    assert [e["amount"] for e in page["items"]] == list(range(15, 5, -1))
    assert user.get("/expenses?from=2026-12-10&to=2026-12-12").json["total"] == 3
    assert user.get(f"/expenses?category_id={user.categories['Transport']}").json["total"] == 1
    assert user.get("/expenses?q=BILET").json["total"] == 1
    # Znak % to zwykły tekst, a nie symbol wieloznaczny.
    assert user.get("/expenses?q=0%25 nr").json["total"] == 25
    assert user.get("/expenses?q=%25Bilet").json["total"] == 0


def test_users_cannot_touch_each_others_data(user, new_client):
    expense = user.expense("Jedzenie", 10, "2026-12-01").json
    user.budget("2026-12", 2000, Jedzenie=30)
    other = new_client().register("ola@example.com")

    path = f"/expenses/{expense['id']}"
    assert other.get(path).status_code == 404
    assert other.call("PATCH", path, {"amount": 1}).status_code == 404
    assert other.call("DELETE", path).status_code == 404
    assert other.get("/expenses").json["total"] == 0
    assert other.get("/budgets").json == []
    assert other.get("/analytics/summary?from=2026-12-01&to=2026-12-31").json["spent"] == 0

    other.categories = user.categories
    assert other.expense("Jedzenie", 10, "2026-12-01").status_code == 404
    assert other.budget("2026-12", 2000, Jedzenie=30).status_code == 404
