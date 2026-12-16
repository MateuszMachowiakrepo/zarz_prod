from datetime import date
from decimal import Decimal

import pytest

from app.extensions import db
from app.services.analytics_service import budget_status, forecast_month
from app.services.tips_service import get_tips

TODAY = date(2026, 12, 16)


@pytest.mark.parametrize(
    ("spent", "limit", "expected"),
    [
        ("69.99", "100", "ok"),
        ("70", "100", "warning"),
        ("100", "100", "warning"),
        ("100.01", "100", "exceeded"),
        ("0", "0", "ok"),
        ("1", "0", "exceeded"),
        ("5", None, "unplanned"),
    ],
)
def test_status_thresholds_match_in_python_and_sql(context, spent, limit, expected):
    spent, limit = Decimal(spent), limit and Decimal(limit)
    assert budget_status(spent, limit) == expected
    query = db.text("SELECT fn_budget_status(CAST(:s AS numeric), CAST(:l AS numeric))")
    assert db.session.scalar(query, {"s": spent, "l": limit}) == expected


def summary(user, start, end):
    response = user.get(f"/analytics/summary?from={start}&to={end}")
    assert response.status_code == 200, response.json
    return response.json


def test_new_expense_is_immediately_visible_in_summary(user):
    user.budget("2026-12", 2000, Czynsz=45, Jedzenie=30)
    user.expense("Czynsz", 900, "2026-12-01")
    user.expense("Jedzenie", 100.10, "2026-12-03")
    user.expense("Jedzenie", 100.20, "2026-12-03")
    user.expense("Rozrywka", 20, "2026-12-05")

    result = summary(user, "2026-12-01", "2026-12-31")
    assert (result["income"], result["spent"], result["remaining"]) == (2000, 1120.3, 879.7)
    rows = {c["name"]: c for c in result["categories"]}
    assert rows["Czynsz"]["status"] == "warning" and rows["Czynsz"]["usage_percent"] == 100
    assert rows["Jedzenie"]["spent"] == 200.3 and rows["Jedzenie"]["limit"] == 600
    assert rows["Rozrywka"]["status"] == "unplanned" and rows["Rozrywka"]["limit"] is None
    assert len(result["daily"]) == 31
    assert result["daily"][2] == {"date": "2026-12-03", "spent": 200.3, "cumulative": 1100.3}


def test_summary_for_any_range(user):
    user.budget("2026-11", 1000, Jedzenie=50)
    user.budget("2026-12", 2000, Jedzenie=50)
    user.expense("Jedzenie", 10, "2026-11-19")
    user.expense("Jedzenie", 20, "2026-11-20")
    user.expense("Jedzenie", 30, "2026-12-10")
    user.expense("Jedzenie", 40, "2026-12-11")
    result = summary(user, "2026-11-20", "2026-12-10")
    assert result["spent"] == 50
    assert result["categories"][0]["limit"] == 1500


def test_summary_without_budget_and_bad_ranges(user):
    result = summary(user, "2026-12-01", "2026-12-02")
    assert result["income"] is None and result["remaining"] is None
    for query in ("from=2026-12-02&to=2026-12-01", "from=2020-01-01&to=2026-01-01", "from=x"):
        assert user.get(f"/analytics/summary?{query}").status_code == 422


def test_forecast_extrapolates_trend_but_not_one_off_costs(user, context):
    user.budget("2026-12", 2000, Czynsz=45, Jedzenie=30)
    user.expense("Czynsz", 900, "2026-12-01")
    for day in (2, 8, 15):
        user.expense("Jedzenie", 160, f"2026-12-{day:02}")

    result = forecast_month(user.user_id, TODAY, TODAY)
    rows = {c.name: c for c in result.categories}
    assert rows["Czynsz"].forecast == 900
    assert rows["Jedzenie"].forecast == 930  # 480 zł / 16 dni × 31 dni
    assert result.days_left == 16

    past = forecast_month(user.user_id, TODAY, date(2027, 1, 5))
    assert past.days_left == 0 and past.forecast == past.spent == 1380


def test_exceeded_category_gets_concrete_action(user, context):
    """Scenariusz z grafiki promocyjnej: rozrywka +36 zł, zapas w transporcie."""
    user.budget("2026-12", 2000, Czynsz=45, Transport=10, Rozrywka=10)
    user.expense("Czynsz", 900, "2026-12-01")
    user.expense("Transport", 90, "2026-12-02")
    user.expense("Rozrywka", 236, "2026-12-10")

    alerts = get_tips(user.user_id, TODAY)["alerts"]
    assert len(alerts) == 1
    assert alerts[0]["name"] == "Rozrywka" and alerts[0]["severity"] == "exceeded"
    assert alerts[0]["over"] == 36
    assert alerts[0]["action"].startswith("Przesuń 40\u00a0zł z kategorii Transport")
    assert alerts[0]["tips"][0]["title"] == "Przejdź na darmowe wyjścia"
    assert "36\u00a0zł" in alerts[0]["tips"][1]["body"]


def test_risk_of_exceeding_is_reported_before_it_happens(user, context):
    user.budget("2026-12", 2000, Jedzenie=30)
    for day in (2, 8, 15):
        user.expense("Jedzenie", 160, f"2026-12-{day:02}")
    alert = get_tips(user.user_id, TODAY)["alerts"][0]
    assert alert["severity"] == "at_risk" and alert["over"] == 330
    assert "7\u00a0zł dziennie" in alert["action"]  # 120 zł / 16 dni
    assert alert["tips"]


def test_custom_category_still_gets_a_tip(user, context):
    category = user.post("/categories", {"name": "Kot {x}"}).json
    user.categories["Kot {x}"] = category["id"]
    user.budget("2026-12", 1000, **{"Kot {x}": 10})
    user.expense("Kot {x}", 150, "2026-12-02")
    alert = get_tips(user.user_id, TODAY)["alerts"][0]
    assert len(alert["tips"]) == 1 and "Kot {x}" in alert["tips"][0]["body"]


def test_overspending_outside_plan_raises_total_alert(user, context):
    user.budget("2026-12", 1000, Jedzenie=10)
    user.expense("Rozrywka", 1200, "2026-12-02")
    alerts = get_tips(user.user_id, TODAY)["alerts"]
    assert [a["name"] for a in alerts] == ["Cały budżet"]


def test_no_alerts_without_budget(user):
    result = user.get("/tips").json
    assert result["alerts"] == [] and result["general"]


def test_forecast_endpoint(user):
    user.budget("2026-01", 1000, Jedzenie=50)
    result = user.get("/analytics/forecast?month=2026-01").json
    assert result["month"] == "2026-01" and result["income"] == 1000


def test_report_views_agree_with_application(user, context):
    user.budget("2026-12", 2000, Czynsz=45, Jedzenie=30)
    user.expense("Jedzenie", 709.5, "2026-12-03")  # 118,25%: połówka przy zaokrąglaniu
    user.expense("Rozrywka", 20, "2026-12-05")
    report = db.session.execute(db.text("SELECT * FROM v_report_budget_status"))
    from_views = {
        (
            r.category_id,
            r.limit_amount,
            r.spent,
            r.status,
            None if r.usage_percent is None else float(r.usage_percent),
        )
        for r in report
    }
    from_api = {
        (c["category_id"], c["limit"], c["spent"], c["status"], c["usage_percent"])
        for c in summary(user, "2026-12-01", "2026-12-31")["categories"]
    }
    assert from_views == from_api
    assert db.session.scalar(db.text("SELECT SUM(amount) FROM v_report_expenses")) == 729.5
