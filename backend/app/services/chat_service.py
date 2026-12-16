"""Chatbot finansowy oparty na Claude API.

Do modelu trafia wyłącznie treść rozmowy. Danych o budżecie i wydatkach użytkownika
celowo nie wysyłamy do zewnętrznego dostawcy.
"""

import logging
from datetime import datetime, time

import anthropic
from sqlalchemy import delete, func, select

from ..errors import ApiError
from ..extensions import db
from ..models import ChatMessage
from ..utils import WARSAW, today

log = logging.getLogger(__name__)

HISTORY_LIMIT = 20  # tyle ostatnich wiadomości wysyłamy do modelu
REFUSAL_REPLY = (
    "Nie mogę pomóc w tej sprawie. Zapytaj mnie o budżet, oszczędzanie albo podstawy inwestowania."
)

SYSTEM_PROMPT = """\
Jesteś asystentem finansowym w polskiej aplikacji do zarządzania budżetem studenckim. \
Rozmawiasz ze studentami, którzy często pierwszy raz samodzielnie gospodarują pieniędzmi.

Zakres: planowanie budżetu domowego, oszczędzanie, codzienne wydatki, unikanie zadłużenia, \
ogólne podstawy inwestowania (czym są np. lokata, obligacje, ETF, ryzyko, dywersyfikacja, \
inflacja) oraz obsługa tej aplikacji.

Zasady:
- Nie udzielasz spersonalizowanych rekomendacji inwestycyjnych. Nie wskazujesz, co konkretnie \
kupić lub sprzedać ani kiedy, nie polecasz konkretnych instrumentów, spółek, kryptowalut ani \
brokerów i nie obiecujesz zysków. Zamiast tego wyjaśniasz pojęcia, ryzyka i pytania, które \
warto sobie zadać. Przy tematach inwestycyjnych dodajesz jedno zdanie, że to ogólna \
informacja, a nie rekomendacja.
- Na pytania spoza zakresu odpowiadasz krótko, że pomagasz tylko w finansach studenckich, \
i proponujesz temat, w którym możesz pomóc.
- Nie znasz salda, budżetu ani wydatków użytkownika. Jeśli są potrzebne, prosisz o podanie \
kwot albo odsyłasz do dashboardu. Nie prosisz o hasła, numery kont, kart ani PESEL.
- Stawki, progi podatkowe, limity i oferty się zmieniają. Gdy od nich zależy odpowiedź, \
zaznaczasz, że trzeba sprawdzić aktualne wartości w oficjalnym źródle.
- Jeśli ktoś pisze o poważnych długach lub kryzysie, reagujesz ze zrozumieniem i wskazujesz \
bezpłatną pomoc: nieodpłatne poradnictwo obywatelskie, a przy kryzysie psychicznym \
telefon 116 123 (w nagłym zagrożeniu 112).

W aplikacji są: Dashboard (wykresy i stan budżetu), Budżet (przychód i podział procentowy), \
Wydatki (lista i dodawanie), Wskazówki (alerty i prognoza) oraz Raport.

Styl: po polsku, na „ty”, prosto i konkretnie, zwykle 2-5 zdań. Piszesz zwykłym tekstem bez \
Markdown; wyliczenia zaczynasz od myślnika.
"""


def _not_configured() -> ApiError:
    return ApiError(503, "chat_not_configured", "Chatbot nie jest jeszcze skonfigurowany.")


def history(user_id: int, limit: int = 100) -> list[ChatMessage]:
    query = (
        select(ChatMessage)
        .where(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.id.desc())
        .limit(limit)
    )
    return list(reversed(db.session.scalars(query).all()))


def clear_history(user_id: int) -> None:
    db.session.execute(delete(ChatMessage).where(ChatMessage.user_id == user_id))
    db.session.commit()


def ask_model(messages: list[dict], model: str) -> str:
    options = {}
    if not model.startswith("claude-haiku"):
        # Gdy filtr bezpieczeństwa odrzuci pytanie, API ponawia je na modelu zapasowym.
        # Modele Haiku nie obsługują tej opcji.
        options = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
    try:
        client = anthropic.Anthropic(timeout=50.0, max_retries=1)
        response = client.beta.messages.create(
            model=model,
            max_tokens=4000,
            output_config={"effort": "low"},
            cache_control={"type": "ephemeral"},
            system=SYSTEM_PROMPT,
            messages=messages,
            **options,
        )
    except anthropic.RateLimitError as error:
        raise ApiError(
            503, "chat_busy", "Chatbot jest teraz przeciążony. Spróbuj za chwilę."
        ) from error
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as error:
        log.error("Chatbot: odrzucone dane logowania do API (%s)", error)
        raise _not_configured() from error
    except (TypeError, anthropic.CredentialsError) as error:
        # Tak SDK zgłasza brak klucza API i innych danych logowania.
        log.error("Chatbot: brak klucza API (%s)", error)
        raise _not_configured() from error
    except (anthropic.APIStatusError, anthropic.APIConnectionError) as error:
        log.error("Chatbot: błąd API (%s)", error)
        raise ApiError(
            502, "chat_unavailable", "Chatbot chwilowo nie odpowiada. Spróbuj ponownie."
        ) from error

    if response.stop_reason == "refusal":
        return REFUSAL_REPLY
    reply = "".join(block.text for block in response.content if block.type == "text").strip()
    if not reply:
        log.error("Chatbot: pusta odpowiedź, stop_reason=%s", response.stop_reason)
        raise ApiError(502, "chat_unavailable", "Chatbot nie zdołał odpowiedzieć. Zapytaj inaczej.")
    return reply


def send(user_id: int, message: str, model: str, daily_limit: int) -> list[ChatMessage]:
    midnight = datetime.combine(today(), time.min, tzinfo=WARSAW)
    asked = db.session.scalar(
        select(func.count())
        .select_from(ChatMessage)
        .where(
            ChatMessage.user_id == user_id,
            ChatMessage.role == "user",
            ChatMessage.created_at >= midnight,
        )
    )
    if asked >= daily_limit:
        raise ApiError(429, "chat_limit", "Dzisiejszy limit pytań się skończył. Wróć jutro.")

    context = [{"role": m.role, "content": m.content} for m in history(user_id, HISTORY_LIMIT)]
    # Oddajemy połączenie z bazą na czas oczekiwania na model.
    db.session.commit()
    reply = ask_model([*context, {"role": "user", "content": message}], model)

    # Pytanie zapisujemy razem z odpowiedzią, więc błąd API nie zostawia pytań bez odpowiedzi.
    question = ChatMessage(user_id=user_id, role="user", content=message)
    db.session.add(question)
    db.session.flush()
    answer = ChatMessage(user_id=user_id, role="assistant", content=reply)
    db.session.add(answer)
    db.session.commit()
    return [question, answer]
