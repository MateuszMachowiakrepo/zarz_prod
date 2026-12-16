from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    current_user,
    jwt_required,
    set_access_cookies,
    unset_jwt_cookies,
)

from ..extensions import db, jwt
from ..models import User
from ..schemas import LoginIn, RegisterIn
from ..services import auth_service

bp = Blueprint("auth", __name__)


@jwt.user_lookup_loader
def load_user(_header, payload) -> User | None:
    return db.session.get(User, int(payload["sub"]))


def _user_json(user: User) -> dict:
    return {"id": user.id, "email": user.email, "display_name": user.display_name}


def _logged_in(user: User, status: int):
    response = jsonify(_user_json(user))
    response.status_code = status
    set_access_cookies(response, create_access_token(identity=str(user.id)))
    return response


@bp.post("/auth/register")
def register():
    return _logged_in(auth_service.register(RegisterIn.model_validate(request.get_json())), 201)


@bp.post("/auth/login")
def login():
    return _logged_in(auth_service.authenticate(LoginIn.model_validate(request.get_json())), 200)


@bp.post("/auth/logout")
def logout():
    response = jsonify({})
    unset_jwt_cookies(response)
    return response


@bp.get("/auth/me")
@jwt_required()
def me():
    return _user_json(current_user)
