-- Konto tylko do odczytu dla Power BI: widzi wyłącznie widoki raportowe,
-- bez tabel z e-mailami, hasłami i rozmowami.
--   docker compose exec -T db psql -U budzet -v haslo=TWOJE_HASLO < db/powerbi_reader.sql
CREATE ROLE powerbi_reader LOGIN PASSWORD :'haslo';
GRANT USAGE ON SCHEMA public TO powerbi_reader;
GRANT SELECT ON v_report_expenses, v_report_budget_status TO powerbi_reader;
