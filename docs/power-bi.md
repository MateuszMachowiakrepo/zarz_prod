# Raport Power BI

Baza jest przygotowana, sam raport (`.pbix`) trzeba złożyć w Power BI Desktop.

1. Utwórz konto tylko do odczytu: polecenie jest w `db/powerbi_reader.sql`.
2. W Power BI Desktop: **Pobierz dane → Baza danych PostgreSQL**, serwer `localhost:5432`, baza
   `budzet`, użytkownik `powerbi_reader`. Wybierz `v_report_expenses` i `v_report_budget_status`.
3. Dodaj tabelę dat i połącz ją z `v_report_expenses[spent_on]` oraz `v_report_budget_status[month]`:

   ```dax
   Daty = ADDCOLUMNS(CALENDARAUTO(), "Miesiąc", FORMAT([Date], "YYYY-MM"))
   Wydano = SUM(v_report_expenses[amount])
   Limit = SUM(v_report_budget_status[limit_amount])
   Wykorzystanie = DIVIDE(SUM(v_report_budget_status[spent]), [Limit])
   ```

4. Dodaj fragmentator dat, słupki wydatków według kategorii i wykorzystanie limitu. Kolory statusu:
   `#2F9E5A`, `#E3A12F`, `#D9473F`.
5. Porównaj sumy z dashboardem dla tego samego konta i przedziału (zadanie T093).
6. Adres do osadzenia ustaw w zmiennej `POWERBI_EMBED_URL` i uruchom ponownie frontend.

**Uwaga na dane:** widoki obejmują wszystkich użytkowników, a „Publikuj w sieci Web” tworzy raport
dostępny publicznie. Publikuj wyłącznie raport odfiltrowany do konta demonstracyjnego
(`user_id` konta demo), nigdy z danymi testerów.
