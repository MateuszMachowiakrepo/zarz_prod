"""Analityka: status budżetu, podsumowanie kategorii i widoki dla Power BI."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    -- Progi z karty projektu: < 70% ok, 70-100% warning, > 100% exceeded.
    -- unplanned = wydatki w kategorii, która nie ma limitu.
    CREATE FUNCTION fn_budget_status(p_spent NUMERIC, p_limit NUMERIC) RETURNS TEXT
    LANGUAGE sql IMMUTABLE AS $$
        SELECT CASE
            WHEN p_limit IS NULL THEN 'unplanned'
            WHEN p_spent > p_limit THEN 'exceeded'
            WHEN p_limit > 0 AND p_spent >= 0.7 * p_limit THEN 'warning'
            ELSE 'ok'
        END
    $$;

    -- Limit dla przedziału = suma pełnych limitów miesięcy, których przedział dotyka.
    -- Proporcja dzienna fałszowałaby opłaty jednorazowe, np. czynsz płacony 1. dnia miesiąca.
    CREATE FUNCTION fn_category_summary(p_user_id BIGINT, p_from DATE, p_to DATE)
    RETURNS TABLE (
        category_id BIGINT, category_name VARCHAR, limit_amount NUMERIC, spent NUMERIC, status TEXT
    ) LANGUAGE sql STABLE AS $$
        WITH limits AS (
            SELECT a.category_id, SUM(ROUND(b.income * a.percent / 100, 2)) AS limit_amount
            FROM budgets b JOIN allocations a ON a.budget_id = b.id
            WHERE b.user_id = p_user_id
              AND b.month BETWEEN date_trunc('month', p_from)::date AND p_to
            GROUP BY a.category_id
        ), spending AS (
            SELECT e.category_id, SUM(e.amount) AS spent
            FROM expenses e
            WHERE e.user_id = p_user_id AND e.spent_on BETWEEN p_from AND p_to
            GROUP BY e.category_id
        )
        SELECT c.id, c.name, l.limit_amount, COALESCE(s.spent, 0),
               fn_budget_status(COALESCE(s.spent, 0), l.limit_amount)
        FROM categories c
        LEFT JOIN limits l ON l.category_id = c.id
        LEFT JOIN spending s ON s.category_id = c.id
        WHERE c.user_id = p_user_id AND (l.category_id IS NOT NULL OR s.category_id IS NOT NULL)
        ORDER BY l.limit_amount DESC NULLS LAST, c.name
    $$;

    -- Widoki raportowe celowo nie zawierają e-maili ani nazw użytkowników.
    CREATE VIEW v_report_expenses AS
        SELECT e.id AS expense_id, e.user_id, e.category_id, c.name AS category_name,
               e.spent_on, date_trunc('month', e.spent_on)::date AS month,
               e.amount, e.description
        FROM expenses e JOIN categories c ON c.id = e.category_id;

    CREATE VIEW v_report_budget_status AS
        WITH limits AS (
            SELECT b.user_id, b.month, a.category_id, a.percent,
                   ROUND(b.income * a.percent / 100, 2) AS limit_amount
            FROM budgets b JOIN allocations a ON a.budget_id = b.id
        ), spending AS (
            SELECT user_id, date_trunc('month', spent_on)::date AS month, category_id,
                   SUM(amount) AS spent
            FROM expenses GROUP BY 1, 2, 3
        )
        SELECT user_id, month, category_id, c.name AS category_name, l.percent, l.limit_amount,
               COALESCE(s.spent, 0) AS spent,
               ROUND(100 * COALESCE(s.spent, 0) / NULLIF(l.limit_amount, 0), 1) AS usage_percent,
               fn_budget_status(COALESCE(s.spent, 0), l.limit_amount) AS status
        FROM limits l
        FULL JOIN spending s USING (user_id, month, category_id)
        JOIN categories c USING (user_id)
        WHERE c.id = category_id;
    """)


def downgrade():
    op.execute("""
    DROP VIEW v_report_budget_status, v_report_expenses;
    DROP FUNCTION fn_category_summary(BIGINT, DATE, DATE);
    DROP FUNCTION fn_budget_status(NUMERIC, NUMERIC);
    """)
