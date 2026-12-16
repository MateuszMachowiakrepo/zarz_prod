from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..errors import ApiError, not_found
from ..extensions import db
from ..models import Allocation, Budget, Category
from ..schemas import BudgetIn, CategoryIn


def list_categories(user_id: int) -> list[Category]:
    query = select(Category).where(Category.user_id == user_id).order_by(Category.id)
    return list(db.session.scalars(query))


def get_category(user_id: int, category_id: int) -> Category:
    query = select(Category).where(Category.user_id == user_id, Category.id == category_id)
    category = db.session.scalar(query)
    if category is None:
        raise not_found("kategoria")
    return category


def save_category(user_id: int, data: CategoryIn, category_id: int | None = None) -> Category:
    if category_id is None:
        category = Category(user_id=user_id, name=data.name)
        db.session.add(category)
    else:
        category = get_category(user_id, category_id)
        category.name = data.name
    try:
        db.session.commit()
    except IntegrityError as error:
        message = "Masz już kategorię o tej nazwie."
        raise ApiError(409, "category_exists", message, {"name": message}) from error
    return category


def delete_category(user_id: int, category_id: int) -> None:
    db.session.delete(get_category(user_id, category_id))
    try:
        db.session.commit()
    except IntegrityError as error:
        raise ApiError(
            409,
            "category_in_use",
            "Ta kategoria ma wydatki lub jest w budżecie. Najpierw je usuń albo zmień jej nazwę.",
        ) from error


def list_budgets(user_id: int) -> list[Budget]:
    query = select(Budget).where(Budget.user_id == user_id).order_by(Budget.month.desc())
    return list(db.session.scalars(query))


def get_budget(user_id: int, month: date) -> Budget:
    query = select(Budget).where(Budget.user_id == user_id, Budget.month == month)
    budget = db.session.scalar(query)
    if budget is None:
        raise not_found("budżet na ten miesiąc")
    return budget


def save_budget(user_id: int, month: date, data: BudgetIn) -> Budget:
    """Tworzy budżet miesiąca albo w całości zastępuje istniejący."""
    owned = {category.id for category in list_categories(user_id)}
    if any(item.category_id not in owned for item in data.allocations):
        raise not_found("kategoria")

    query = select(Budget).where(Budget.user_id == user_id, Budget.month == month)
    budget = db.session.scalar(query.with_for_update())
    if budget is None:
        budget = Budget(user_id=user_id, month=month, income=data.income)
        db.session.add(budget)
    budget.income = data.income
    budget.allocations.clear()
    try:
        # Najpierw usuwamy stary podział, żeby suma w trakcie zapisu nie przekroczyła 100%.
        db.session.flush()
        budget.allocations.extend(
            Allocation(category_id=item.category_id, percent=item.percent)
            for item in data.allocations
        )
        db.session.commit()
    except IntegrityError as error:
        raise ApiError(
            409, "budget_conflict", "Budżet zmienił się w międzyczasie. Odśwież i spróbuj ponownie."
        ) from error
    return budget


def delete_budget(user_id: int, month: date) -> None:
    db.session.delete(get_budget(user_id, month))
    db.session.commit()
