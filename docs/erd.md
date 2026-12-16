# Schemat bazy danych

Źródłem prawdy są migracje w `backend/migrations/versions`.

```mermaid
erDiagram
    users ||--o{ categories : ma
    users ||--o{ budgets : planuje
    users ||--o{ expenses : zapisuje
    users ||--o{ chat_messages : pisze
    budgets ||--o{ allocations : dzieli
    categories ||--o{ allocations : otrzymuje
    categories ||--o{ expenses : grupuje

    users {
        bigint id PK
        varchar email "unikalny bez względu na wielkość liter"
        varchar display_name
        varchar password_hash "bcrypt"
        timestamptz created_at
    }
    categories {
        bigint id PK
        bigint user_id FK
        varchar name "unikalna dla użytkownika"
        timestamptz created_at
    }
    budgets {
        bigint id PK
        bigint user_id FK
        date month "1. dzień miesiąca, unikalny dla użytkownika"
        numeric income
        numeric allocated_percent "CHECK 0-100, liczone przez trigger"
        timestamptz created_at
    }
    allocations {
        bigint id PK
        bigint budget_id FK
        bigint category_id FK
        numeric percent "CHECK > 0 i <= 100"
    }
    expenses {
        bigint id PK
        bigint user_id FK
        bigint category_id FK
        numeric amount "CHECK > 0"
        date spent_on
        varchar description
        timestamptz created_at
    }
    tips {
        bigint id PK
        varchar trigger "exceeded, at_risk, general"
        varchar category_match "NULL = każda kategoria"
        varchar title
        text body
        smallint priority
    }
    chat_messages {
        bigint id PK
        bigint user_id FK
        varchar role "user, assistant"
        text content
        timestamptz created_at
    }
```

## Decyzje

- **Suma podziału ≤ 100%.** `CHECK` widzi tylko jeden wiersz, więc trigger na `allocations`
  utrzymuje sumę w `budgets.allocated_percent`, a limit egzekwuje `CHECK` na tej kolumnie.
  To jedyne świadome odstępstwo od 3NF (wartość pochodna).
- **Własność danych.** Klucz złożony `(user_id, category_id)` w `expenses` i trigger na
  `allocations` nie pozwalają użyć kategorii innego użytkownika nawet przy błędzie w API.
- **Usuwanie.** Kategorii z wydatkami lub w budżecie nie da się usunąć. Usunięcie użytkownika
  kasuje wszystkie jego dane.

## Funkcje i widoki

| Obiekt | Do czego |
|---|---|
| `fn_budget_status(wydano, limit)` | status: `ok` < 70%, `warning` 70–100%, `exceeded` > 100%, `unplanned` bez limitu |
| `fn_category_summary(użytkownik, od, do)` | limit, suma wydatków i status kategorii w przedziale dat |
| `v_report_expenses` | pojedyncze wydatki dla Power BI |
| `v_report_budget_status` | plan i wykonanie na kategorię i miesiąc dla Power BI |

Limit dla przedziału dat to suma pełnych limitów wszystkich miesięcy, których przedział dotyka.
Przeliczanie na dni zawyżałoby wykorzystanie opłat jednorazowych, np. czynszu płaconego 1. dnia.

## Wydajność

Indeks `ix_expenses_user_date (user_id, spent_on DESC, id DESC) INCLUDE (category_id, amount)`
obsługuje listę wydatków i sumy bez sięgania do tabeli. Pomiar `EXPLAIN ANALYZE` z 16.12.2026 na
100 tys. wydatków (20 użytkowników, PostgreSQL 16): miesiąc jednego użytkownika 0,14 ms, podsumowanie
całego roku 1,4 ms.
