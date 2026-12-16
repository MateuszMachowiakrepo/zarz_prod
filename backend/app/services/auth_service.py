import bcrypt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ..errors import ApiError
from ..extensions import db
from ..models import Category, User
from ..schemas import LoginIn, RegisterIn

DEFAULT_CATEGORIES = ("Czynsz", "Jedzenie", "Transport", "Rachunki", "Rozrywka")

# Porównanie z tym hashem wyrównuje czas odpowiedzi dla nieistniejących kont.
_DUMMY_HASH = bcrypt.hashpw(b"nieistniejace-konto", bcrypt.gensalt())


def register(data: RegisterIn) -> User:
    user = User(
        email=data.email.lower(),
        display_name=data.display_name,
        password_hash=bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode(),
    )
    db.session.add(user)
    try:
        db.session.flush()
    except IntegrityError as error:
        message = "Konto z tym adresem e-mail już istnieje."
        raise ApiError(409, "email_taken", message, {"email": message}) from error
    db.session.add_all(Category(user_id=user.id, name=name) for name in DEFAULT_CATEGORIES)
    db.session.commit()
    return user


def authenticate(data: LoginIn) -> User:
    user = db.session.scalar(select(User).where(func.lower(User.email) == data.email.lower()))
    stored = user.password_hash.encode() if user else _DUMMY_HASH
    # bcrypt przyjmuje najwyżej 72 bajty; dłuższe hasło i tak nie mogło zostać zapisane.
    password = data.password.encode()
    matches = bcrypt.checkpw(password[:72], stored) and len(password) <= 72
    if user is None or not matches:
        raise ApiError(401, "invalid_credentials", "Nieprawidłowy e-mail lub hasło.")
    return user
