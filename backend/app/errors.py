from flask import Flask
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException

from .extensions import db, jwt


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, fields: dict | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.fields = status, code, message, fields or {}

    def response(self):
        return {
            "error": {"code": self.code, "message": self.message, "fields": self.fields}
        }, self.status


def not_found(what: str) -> ApiError:
    return ApiError(404, "not_found", f"Nie znaleziono: {what}.")


MESSAGES = {
    "missing": "To pole jest wymagane.",
    "string_too_short": "Za krótka wartość (min. {min_length} zn.).",
    "string_too_long": "Za długa wartość (maks. {max_length} zn.).",
    "greater_than": "Wartość musi być większa niż {gt}.",
    "greater_than_equal": "Wartość musi wynosić co najmniej {ge}.",
    "less_than_equal": "Wartość może wynosić najwyżej {le}.",
    "decimal_parsing": "Podaj liczbę.",
    "decimal_type": "Podaj liczbę.",
    "decimal_max_places": "Podaj najwyżej {decimal_places} miejsca po przecinku.",
    "decimal_max_digits": "Ta liczba jest za duża.",
    "decimal_whole_digits": "Ta liczba jest za duża.",
    "date_from_datetime_parsing": "Podaj datę w formacie RRRR-MM-DD.",
    "date_parsing": "Podaj datę w formacie RRRR-MM-DD.",
    "extra_forbidden": "Nieznane pole.",
}


def _translate(error: dict) -> str:
    context = error.get("ctx", {})
    if error["type"] == "value_error":
        # Adresy e-mail sprawdza biblioteka z angielskimi komunikatami, resztę piszemy sami.
        return "Podaj poprawny adres e-mail." if "reason" in context else str(context["error"])
    return MESSAGES.get(error["type"], "Nieprawidłowa wartość.").format(**context)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def api_error(error: ApiError):
        db.session.rollback()
        return error.response()

    @app.errorhandler(ValidationError)
    def validation_error(error: ValidationError):
        fields = {
            ".".join(str(part) for part in item["loc"]) or "_": _translate(item)
            for item in error.errors()
        }
        message = fields.get("_", "Popraw zaznaczone pola.")
        return ApiError(422, "validation_error", message, fields).response()

    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        messages = {
            400: "Nieprawidłowe żądanie.",
            404: "Nie ma takiego adresu.",
            405: "Niedozwolona metoda.",
            413: "Żądanie jest za duże.",
            415: "Wyślij dane w formacie JSON.",
        }
        message = messages.get(error.code, "Coś poszło nie tak. Spróbuj ponownie.")
        return ApiError(error.code, "http_error", message).response()

    def unauthorized(*_args):
        return ApiError(401, "unauthorized", "Zaloguj się, aby kontynuować.").response()

    jwt.unauthorized_loader(unauthorized)
    jwt.invalid_token_loader(unauthorized)
    jwt.expired_token_loader(unauthorized)
    jwt.user_lookup_error_loader(unauthorized)
