from flask import Blueprint
from flask_jwt_extended import current_user, jwt_required

from ..services import tips_service
from ..utils import decimals_to_float, today

bp = Blueprint("tips", __name__)


@bp.get("/tips")
@jwt_required()
def get_tips():
    return decimals_to_float(tips_service.get_tips(current_user.id, today()))
