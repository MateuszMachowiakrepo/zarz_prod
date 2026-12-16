from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required

from ..models import Expense
from ..schemas import ExpenseFilters, ExpenseIn, ExpensePatch
from ..services import expense_service

bp = Blueprint("expenses", __name__)


def _expense_json(expense: Expense) -> dict:
    return {
        "id": expense.id,
        "category_id": expense.category_id,
        "category_name": expense.category.name,
        "amount": float(expense.amount),
        "spent_on": expense.spent_on.isoformat(),
        "description": expense.description,
    }


@bp.get("/expenses")
@jwt_required()
def list_expenses():
    filters = ExpenseFilters.model_validate(request.args.to_dict())
    items, total = expense_service.list_expenses(current_user.id, filters)
    return {
        "items": [_expense_json(e) for e in items],
        "total": total,
        "page": filters.page,
        "per_page": filters.per_page,
    }


@bp.post("/expenses")
@jwt_required()
def create_expense():
    data = ExpenseIn.model_validate(request.get_json())
    return _expense_json(expense_service.create_expense(current_user.id, data)), 201


@bp.get("/expenses/<int:expense_id>")
@jwt_required()
def get_expense(expense_id: int):
    return _expense_json(expense_service.get_expense(current_user.id, expense_id))


@bp.patch("/expenses/<int:expense_id>")
@jwt_required()
def update_expense(expense_id: int):
    data = ExpensePatch.model_validate(request.get_json())
    return _expense_json(expense_service.update_expense(current_user.id, expense_id, data))


@bp.delete("/expenses/<int:expense_id>")
@jwt_required()
def delete_expense(expense_id: int):
    expense_service.delete_expense(current_user.id, expense_id)
    return "", 204
