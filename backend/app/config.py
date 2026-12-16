import os
from datetime import timedelta

DEV_JWT_SECRET = "tylko-do-pracy-lokalnej-zmien-na-serwerze"  # noqa: S105


def _flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    return default if not value else value.lower() in {"1", "true", "yes"}


def load_config() -> dict:
    production = os.getenv("APP_ENV", "development") == "production"
    secret = os.getenv("JWT_SECRET_KEY") or DEV_JWT_SECRET
    if production and (secret == DEV_JWT_SECRET or len(secret) < 32):
        raise RuntimeError("APP_ENV=production wymaga JWT_SECRET_KEY o długości min. 32 znaków.")

    return {
        "SQLALCHEMY_DATABASE_URI": os.getenv(
            "DATABASE_URL", "postgresql+psycopg://budzet:budzet@localhost:5432/budzet"
        ),
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        "JWT_SECRET_KEY": secret,
        "JWT_ACCESS_TOKEN_EXPIRES": timedelta(hours=12),
        # Token leży w ciasteczku httpOnly, więc skrypt na stronie go nie odczyta.
        # Przed CSRF chroni nagłówek X-CSRF-TOKEN (double submit).
        "JWT_TOKEN_LOCATION": ["cookies"],
        "JWT_COOKIE_CSRF_PROTECT": True,
        "JWT_COOKIE_SAMESITE": "Lax",
        "JWT_COOKIE_SECURE": _flag("COOKIE_SECURE", production),
        "JWT_SESSION_COOKIE": False,
        "CHAT_MODEL": os.getenv("CHAT_MODEL") or "claude-opus-5-5",
        "CHAT_DAILY_LIMIT": int(os.getenv("CHAT_DAILY_LIMIT") or 30),
        "MAX_CONTENT_LENGTH": 64 * 1024,
    }
