import pytest

from app import create_app
from app.extensions import db


def test_register_creates_account_with_default_categories(user):
    assert user.get("/auth/me").json["email"] == "ala@example.com"
    assert "Jedzenie" in user.categories


def test_password_is_stored_as_bcrypt(user, context):
    stored = db.session.scalar(db.text("SELECT password_hash FROM users"))
    assert stored.startswith("$2b$")


def test_email_is_unique_ignoring_case(user, new_client):
    body = {"email": "ALA@example.com", "password": "bezpieczne-haslo", "display_name": "B"}
    response = new_client().post("/auth/register", body)
    assert response.status_code == 409
    assert "email" in response.json["error"]["fields"]


@pytest.mark.parametrize(
    "change", [{"email": "zly"}, {"password": "krotkie"}, {"password": "ż" * 40}]
)
def test_register_validation(new_client, change):
    body = {"email": "a@example.com", "password": "bezpieczne-haslo", "display_name": "A"}
    response = new_client().post("/auth/register", body | change)
    assert response.status_code == 422
    assert set(response.json["error"]["fields"]) == set(change)


def test_login_and_logout(user, new_client):
    client = new_client()
    good = {"email": "Ala@example.com", "password": "bezpieczne-haslo"}
    assert client.post("/auth/login", good | {"password": "inne-haslo"}).status_code == 401
    assert client.post("/auth/login", good | {"email": "x@example.com"}).status_code == 401
    assert client.post("/auth/login", good | {"password": "x" * 100}).status_code == 401
    assert client.post("/auth/login", good).status_code == 200
    assert client.get("/auth/me").status_code == 200
    client.post("/auth/logout")
    assert client.get("/auth/me").status_code == 401


def test_token_cookie_is_http_only(new_client):
    body = {"email": "a@example.com", "password": "bezpieczne-haslo", "display_name": "A"}
    cookies = new_client().post("/auth/register", body).headers.getlist("Set-Cookie")
    token = next(c for c in cookies if c.startswith("access_token_cookie="))
    assert "HttpOnly" in token and "SameSite=Lax" in token


def test_write_without_csrf_token_is_rejected(user):
    assert user.post("/categories", {"name": "X"}, csrf=False).status_code == 401


@pytest.mark.parametrize(
    "path", ["/auth/me", "/categories", "/budgets", "/expenses", "/tips", "/chat/messages"]
)
def test_endpoints_require_login(new_client, path):
    assert new_client().get(path).status_code == 401


def test_production_requires_own_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        create_app()


def test_health_and_unknown_address(new_client):
    assert new_client().get("/health").json == {"status": "ok"}
    assert new_client().get("/nie-ma").json["error"]["code"] == "http_error"
