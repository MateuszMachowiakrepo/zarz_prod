import os

import pytest
from flask_migrate import upgrade

from app import create_app
from app.extensions import db


@pytest.fixture(scope="session")
def app():
    # Osobna zmienna, żeby testy nigdy nie wyczyściły bazy deweloperskiej.
    url = os.environ["TEST_DATABASE_URL"]
    app = create_app(
        {"SQLALCHEMY_DATABASE_URI": url, "TESTING": True, "CHAT_MODEL": "claude-opus-5-5"}
    )
    with app.app_context():
        upgrade()
    return app


@pytest.fixture(autouse=True)
def clean_database(app):
    with app.app_context():
        db.session.execute(db.text("TRUNCATE users RESTART IDENTITY CASCADE"))
        db.session.commit()


@pytest.fixture
def context(app):
    with app.app_context():
        yield


class ApiClient:
    """Klient testowy, który jak przeglądarka odsyła token CSRF z ciasteczka."""

    def __init__(self, app):
        self.http = app.test_client()
        self.user_id = None

    def call(self, method, path, json=None, csrf=True, **kwargs):
        cookie = self.http.get_cookie("csrf_access_token")
        headers = {"X-CSRF-TOKEN": cookie.value} if cookie and csrf else {}
        return self.http.open(f"/api{path}", method=method, json=json, headers=headers, **kwargs)

    def get(self, path, **kwargs):
        return self.call("GET", path, **kwargs)

    def post(self, path, json=None, **kwargs):
        return self.call("POST", path, json, **kwargs)

    def register(self, email="ala@example.com"):
        body = {"email": email, "password": "bezpieczne-haslo", "display_name": "Ala"}
        response = self.post("/auth/register", body)
        assert response.status_code == 201, response.json
        self.user_id = response.json["id"]
        self.categories = {c["name"]: c["id"] for c in self.get("/categories").json}
        return self

    def budget(self, month, income, **percents):
        allocations = [
            {"category_id": self.categories[name], "percent": percent}
            for name, percent in percents.items()
        ]
        return self.call("PUT", f"/budgets/{month}", {"income": income, "allocations": allocations})

    def expense(self, name, amount, spent_on, description=""):
        return self.post(
            "/expenses",
            {
                "category_id": self.categories[name],
                "amount": amount,
                "spent_on": spent_on,
                "description": description,
            },
        )


@pytest.fixture
def new_client(app):
    return lambda: ApiClient(app)


@pytest.fixture
def user(new_client):
    return new_client().register()
