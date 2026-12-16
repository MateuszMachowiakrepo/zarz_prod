# Budżet studencki

Aplikacja webowa do zarządzania budżetem studenckim: podział miesięcznego przychodu na kategorie,
szybkie wpisywanie wydatków, wykresy w kolorach statusu, prognoza i wskazówki oraz chatbot finansowy.
Projekt studentów Politechniki Poznańskiej.

## Uruchomienie

Potrzebny jest Docker z Compose 2.24 lub nowszym.

```bash
docker compose up --build
```

Aplikacja działa pod adresem http://localhost:3000. Migracje bazy wykonują się same.

Konto z przykładowymi danymi do prezentacji:

```bash
docker compose exec backend flask seed-demo --email demo@example.com --password WYBIERZ_HASLO
```

### Chatbot

Bez klucza API działa wszystko poza czatem. Aby go włączyć, skopiuj `backend/.env.example` do
`backend/.env`, wpisz `ANTHROPIC_API_KEY` i uruchom `docker compose up -d` ponownie. Za użycie API
płaci właściciel klucza, dlatego liczbę pytań ogranicza `CHAT_DAILY_LIMIT`. Do modelu trafia tylko
treść rozmowy, bez danych o budżecie i wydatkach.

## Budowa

```
przeglądarka → frontend (Next.js) → /api → backend (Flask) → PostgreSQL ← Power BI (widoki)
                                               └→ API modelu językowego
```

| Katalog | Zawartość |
|---|---|
| `frontend/` | Next.js, Tailwind CSS, Recharts; test E2E w `e2e/` |
| `backend/app/blueprints/` | adresy API: auth, budget, expenses, analytics, tips, chatbot |
| `backend/app/services/` | logika: status budżetu, analityka w Pandas, prognoza, wskazówki, czat |
| `backend/migrations/` | schemat bazy, funkcje i widoki SQL, baza wiedzy wskazówek |
| `docs/` | [API](docs/openapi.yaml), [schemat bazy](docs/erd.md), [Power BI](docs/power-bi.md) |

**Prognoza** to średnie dzienne tempo wydatków w kategorii pomnożone przez liczbę dni miesiąca.
Kategorie z wydatkami w mniej niż 3 dniach (np. czynsz) nie są przeliczane.

## Praca bez Dockera

Potrzebne: Python 3.12, Node.js 26 i PostgreSQL 16 z bazami `budzet` i `budzet_test`.

```bash
# backend (port 5000)
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://budzet:budzet@localhost:5432/budzet
flask db upgrade && flask run

# frontend (port 3000)
cd frontend
npm install && npm run dev
```

Flask nie wczytuje sam pliku `backend/.env`, więc bez Dockera ustaw zmienne w terminalu lub w PyCharmie.

## Testy

```bash
cd backend && ruff check . && TEST_DATABASE_URL=postgresql+psycopg://budzet:budzet@localhost:5432/budzet_test pytest --cov=app
cd frontend && npm run lint && npm run typecheck
cd frontend && npx playwright install chromium && npm run test:e2e   # na uruchomionej aplikacji
```

Testy backendu czyszczą bazę z `TEST_DATABASE_URL`, więc nie wskazuj w niej bazy z danymi.

## Wdrożenie i kopie zapasowe

Na serwerze ustaw `APP_ENV=production` i losowy `JWT_SECRET_KEY` (`backend/.env`) oraz własne
`DB_PASSWORD` przed pierwszym startem. W trybie produkcyjnym logowanie działa tylko przez HTTPS.

```bash
docker compose exec -T db pg_dump -U budzet -Fc budzet > kopia.dump
docker compose exec -T db pg_restore -U budzet -d budzet --clean --if-exists < kopia.dump
```
