from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required

from ..models import Budget, Category
from ..schemas import BudgetIn, CategoryIn
from ..services import budget_service
from ..utils import parse_month

bp = Blueprint("budget", __name__)


def _category_json(category: Category) -> dict:
    return {"id": category.id, "name": category.name}


def _budget_json(budget: Budget) -> dict:
    return {
        "month": budget.month.strftime("%Y-%m"),
        "income": float(budget.income),
        "allocated_percent": float(sum(a.percent for a in budget.allocations)),
        "allocations": [
            {
                "category_id": a.category_id,
                "name": a.category.name,
                "percent": float(a.percent),
            }
            for a in budget.allocations
        ],
    }


@bp.get("/categories")
@jwt_required()
def list_categories():
    return [_category_json(c) for c in budget_service.list_categories(current_user.id)]


@bp.post("/categories")
@jwt_required()
def create_category():
    data = CategoryIn.model_validate(request.get_json())
    return _category_json(budget_service.save_category(current_user.id, data)), 201


@bp.patch("/categories/<int:category_id>")
@jwt_required()
def rename_category(category_id: int):
    data = CategoryIn.model_validate(request.get_json())
    return _category_json(budget_service.save_category(current_user.id, data, category_id))


@bp.delete("/categories/<int:category_id>")
@jwt_required()
def delete_category(category_id: int):
    budget_service.delete_category(current_user.id, category_id)
    return "", 204


@bp.get("/budgets")
@jwt_required()
def list_budgets():
    return [_budget_json(b) for b in budget_service.list_budgets(current_user.id)]


@bp.get("/budgets/<month>")
@jwt_required()
def get_budget(month: str):
    return _budget_json(budget_service.get_budget(current_user.id, parse_month(month)))


@bp.put("/budgets/<month>")
@jwt_required()
def save_budget(month: str):
    data = BudgetIn.model_validate(request.get_json())
    return _budget_json(budget_service.save_budget(current_user.id, parse_month(month), data))


@bp.delete("/budgets/<month>")
@jwt_required()
def delete_budget(month: str):
    budget_service.delete_budget(current_user.id, parse_month(month))
    return "", 204
