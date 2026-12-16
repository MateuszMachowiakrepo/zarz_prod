from sqlalchemy import func, select

from ..errors import not_found
from ..extensions import db
from ..models import Expense
from ..schemas import ExpenseFilters, ExpenseIn, ExpensePatch
from .budget_service import get_category


def list_expenses(user_id: int, filters: ExpenseFilters) -> tuple[list[Expense], int]:
    conditions = [Expense.user_id == user_id]
    if filters.category_id is not None:
        conditions.append(Expense.category_id == filters.category_id)
    if filters.date_from:
        conditions.append(Expense.spent_on >= filters.date_from)
    if filters.date_to:
        conditions.append(Expense.spent_on <= filters.date_to)
    if filters.q:
        conditions.append(Expense.description.icontains(filters.q, autoescape=True))

    total = db.session.scalar(select(func.count()).select_from(Expense).where(*conditions))
    query = (
        select(Expense)
        .where(*conditions)
        .order_by(Expense.spent_on.desc(), Expense.id.desc())
        .limit(filters.per_page)
        .offset((filters.page - 1) * filters.per_page)
    )
    return list(db.session.scalars(query)), total


def get_expense(user_id: int, expense_id: int) -> Expense:
    query = select(Expense).where(Expense.user_id == user_id, Expense.id == expense_id)
    expense = db.session.scalar(query)
    if expense is None:
        raise not_found("wydatek")
    return expense


def create_expense(user_id: int, data: ExpenseIn) -> Expense:
    get_category(user_id, data.category_id)
    expense = Expense(user_id=user_id, **data.model_dump())
    db.session.add(expense)
    db.session.commit()
    return expense


def update_expense(user_id: int, expense_id: int, data: ExpensePatch) -> Expense:
    expense = get_expense(user_id, expense_id)
    changes = data.model_dump(exclude_none=True)
    if "category_id" in changes:
        get_category(user_id, changes["category_id"])
    for field, value in changes.items():
        setattr(expense, field, value)
    db.session.commit()
    return expense


def delete_expense(user_id: int, expense_id: int) -> None:
    db.session.delete(get_expense(user_id, expense_id))
    db.session.commit()
