from flask import Blueprint, current_app, request
from flask_jwt_extended import current_user, jwt_required

from ..models import ChatMessage
from ..schemas import ChatIn
from ..services import chat_service

bp = Blueprint("chatbot", __name__)


def _message_json(message: ChatMessage) -> dict:
    return {"id": message.id, "role": message.role, "content": message.content}


@bp.get("/chat/messages")
@jwt_required()
def list_messages():
    return [_message_json(m) for m in chat_service.history(current_user.id)]


@bp.post("/chat/messages")
@jwt_required()
def send_message():
    data = ChatIn.model_validate(request.get_json())
    messages = chat_service.send(
        current_user.id,
        data.message,
        model=current_app.config["CHAT_MODEL"],
        daily_limit=current_app.config["CHAT_DAILY_LIMIT"],
    )
    return [_message_json(m) for m in messages], 201


@bp.delete("/chat/messages")
@jwt_required()
def clear_messages():
    chat_service.clear_history(current_user.id)
    return "", 204
