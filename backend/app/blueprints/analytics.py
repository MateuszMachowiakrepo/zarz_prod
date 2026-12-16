from dataclasses import asdict

from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required

from ..schemas import DateRange
from ..services import analytics_service
from ..utils import decimals_to_float, parse_month, today

bp = Blueprint("analytics", __name__)


@bp.get("/analytics/summary")
@jwt_required()
def summary():
    period = DateRange.model_validate(request.args.to_dict())
    return decimals_to_float(
        analytics_service.summary(current_user.id, period.date_from, period.date_to)
    )


@bp.get("/analytics/forecast")
@jwt_required()
def forecast():
    month = parse_month(request.args.get("month") or today().strftime("%Y-%m"))
    result = asdict(analytics_service.forecast_month(current_user.id, month, today()))
    return decimals_to_float({**result, "month": month.strftime("%Y-%m")})
