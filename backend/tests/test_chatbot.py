"""Testy czatu: prawdziwe SDK Anthropic, podmieniony jest tylko transport HTTP."""

import json

import anthropic
import httpx2
import pytest

from app.services import chat_service

RealClient = anthropic.Anthropic


@pytest.fixture
def model(monkeypatch):
    """Zastępuje API modelu. `model.reply` ustala odpowiedź, `model.requests` zbiera żądania."""

    class Model:
        requests: list[dict] = []
        status, reply, stop_reason = 200, "Odkładaj stałą kwotę.", "end_turn"

        def handle(self, request):
            self.requests.append(json.loads(request.content))
            if self.status != 200:
                body = {"type": "error", "error": {"type": "api_error", "message": "x"}}
                return httpx2.Response(self.status, json=body)
            content = [{"type": "text", "text": self.reply}] if self.reply else []
            return httpx2.Response(
                200,
                json={
                    "id": "msg_1",
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-opus-5-5",
                    "content": content,
                    "stop_reason": self.stop_reason,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 1, "output_tokens": 1},
                },
            )

    fake = Model()
    fake.requests = []

    def client(**options):
        transport = httpx2.MockTransport(fake.handle)
        http_client = anthropic.DefaultHttpxClient(transport=transport)
        return RealClient(**options | {"max_retries": 0}, api_key="test", http_client=http_client)

    monkeypatch.setattr(chat_service.anthropic, "Anthropic", client)
    return fake


def ask(user, text):
    return user.post("/chat/messages", {"message": text})


def test_conversation_is_stored_and_sent_as_context(user, model):
    response = ask(user, "Jak oszczędzać?")
    assert response.status_code == 201
    assert [m["role"] for m in response.json] == ["user", "assistant"]
    ask(user, "A coś więcej?")

    sent = model.requests[1]
    assert [m["content"] for m in sent["messages"]] == [
        "Jak oszczędzać?",
        "Odkładaj stałą kwotę.",
        "A coś więcej?",
    ]
    assert "rekomendacji inwestycyjnych" in sent["system"]
    assert sent["fallbacks"] == "default"
    assert len(user.get("/chat/messages").json) == 4

    assert user.call("DELETE", "/chat/messages").status_code == 204
    assert user.get("/chat/messages").json == []


def test_haiku_is_called_without_fallbacks(user, model, app, monkeypatch):
    monkeypatch.setitem(app.config, "CHAT_MODEL", "claude-haiku-5-5")
    assert ask(user, "Co to jest ETF?").status_code == 201
    assert "fallbacks" not in model.requests[0]


def test_refusal_gets_polite_reply(user, model):
    model.stop_reason, model.reply = "refusal", ""
    assert ask(user, "...").json[1]["content"] == chat_service.REFUSAL_REPLY


@pytest.mark.parametrize(
    ("status", "expected", "code"),
    [
        (429, 503, "chat_busy"),
        (401, 503, "chat_not_configured"),
        (500, 502, "chat_unavailable"),
        (400, 502, "chat_unavailable"),
    ],
)
def test_api_errors_do_not_store_messages(user, model, status, expected, code):
    model.status = status
    response = ask(user, "Cześć")
    assert (response.status_code, response.json["error"]["code"]) == (expected, code)
    assert user.get("/chat/messages").json == []


def test_empty_reply_is_an_error(user, model):
    model.reply = ""
    assert ask(user, "Cześć").status_code == 502


def test_missing_api_key_is_reported(user, monkeypatch, tmp_path):
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    # Pusty katalog konfiguracji: test nie może użyć logowania `ant` z tego komputera.
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
    response = ask(user, "Cześć")
    assert response.status_code == 503
    assert response.json["error"]["code"] == "chat_not_configured"


def test_daily_limit(user, model, app, monkeypatch):
    monkeypatch.setitem(app.config, "CHAT_DAILY_LIMIT", 1)
    assert ask(user, "1").status_code == 201
    assert ask(user, "2").status_code == 429
    assert len(model.requests) == 1


def test_message_validation(user, model):
    assert ask(user, "   ").status_code == 422
    assert ask(user, "x" * 1001).status_code == 422
