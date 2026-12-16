"""Schemat bazy: 7 tabel i pilnowanie sumy alokacji <= 100%."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE TABLE users (
        id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        email         VARCHAR(254) NOT NULL,
        display_name  VARCHAR(60)  NOT NULL,
        password_hash VARCHAR(60)  NOT NULL,
        created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
    );
    CREATE UNIQUE INDEX uq_users_email ON users (lower(email));

    CREATE TABLE categories (
        id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id    BIGINT      NOT NULL REFERENCES users (id) ON DELETE CASCADE,
        name       VARCHAR(40) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        CONSTRAINT uq_categories_user_id_id UNIQUE (user_id, id)
    );
    CREATE UNIQUE INDEX uq_categories_user_name ON categories (user_id, lower(name));

    CREATE TABLE budgets (
        id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id           BIGINT         NOT NULL REFERENCES users (id) ON DELETE CASCADE,
        month             DATE           NOT NULL,
        income            NUMERIC(10, 2) NOT NULL,
        allocated_percent NUMERIC(5, 2)  NOT NULL DEFAULT 0,
        created_at        TIMESTAMPTZ    NOT NULL DEFAULT now(),
        CONSTRAINT uq_budgets_user_month UNIQUE (user_id, month),
        CONSTRAINT ck_budgets_month_first_day CHECK (EXTRACT(DAY FROM month) = 1),
        CONSTRAINT ck_budgets_income CHECK (income >= 0),
        CONSTRAINT ck_budgets_allocated_percent CHECK (allocated_percent BETWEEN 0 AND 100)
    );

    CREATE TABLE allocations (
        id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        budget_id   BIGINT        NOT NULL REFERENCES budgets (id) ON DELETE CASCADE,
        category_id BIGINT        NOT NULL REFERENCES categories (id),
        percent     NUMERIC(5, 2) NOT NULL,
        CONSTRAINT uq_allocations_budget_category UNIQUE (budget_id, category_id),
        CONSTRAINT ck_allocations_percent CHECK (percent > 0 AND percent <= 100)
    );
    CREATE INDEX ix_allocations_category ON allocations (category_id);

    CREATE TABLE expenses (
        id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id     BIGINT         NOT NULL REFERENCES users (id) ON DELETE CASCADE,
        category_id BIGINT         NOT NULL,
        amount      NUMERIC(10, 2) NOT NULL,
        spent_on    DATE           NOT NULL,
        description VARCHAR(200)   NOT NULL DEFAULT '',
        created_at  TIMESTAMPTZ    NOT NULL DEFAULT now(),
        CONSTRAINT fk_expenses_category FOREIGN KEY (user_id, category_id)
            REFERENCES categories (user_id, id),
        CONSTRAINT ck_expenses_amount CHECK (amount > 0)
    );
    CREATE INDEX ix_expenses_user_date ON expenses (user_id, spent_on DESC, id DESC)
        INCLUDE (category_id, amount);
    CREATE INDEX ix_expenses_category ON expenses (category_id);

    CREATE TABLE tips (
        id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        trigger        VARCHAR(10)  NOT NULL,
        category_match VARCHAR(40),
        title          VARCHAR(120) NOT NULL,
        body           TEXT         NOT NULL,
        priority       SMALLINT     NOT NULL DEFAULT 100,
        CONSTRAINT ck_tips_trigger CHECK (trigger IN ('exceeded', 'at_risk', 'general'))
    );

    CREATE TABLE chat_messages (
        id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id    BIGINT      NOT NULL REFERENCES users (id) ON DELETE CASCADE,
        role       VARCHAR(9)  NOT NULL,
        content    TEXT        NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        CONSTRAINT ck_chat_messages_role CHECK (role IN ('user', 'assistant'))
    );
    CREATE INDEX ix_chat_messages_user ON chat_messages (user_id, id);

    -- CHECK nie widzi innych wierszy, dlatego trigger utrzymuje sumę w budgets.allocated_percent,
    -- a limit 100% egzekwuje CHECK na tej kolumnie. Zmiana o różnicę (zamiast SUM) blokuje wiersz
    -- budżetu i pozostaje poprawna przy równoległych zapisach.
    CREATE FUNCTION trg_allocations_sync() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF TG_OP <> 'DELETE' AND NOT EXISTS (
            SELECT 1 FROM budgets b JOIN categories c ON c.user_id = b.user_id
            WHERE b.id = NEW.budget_id AND c.id = NEW.category_id
        ) THEN
            RAISE EXCEPTION 'Kategoria % nie należy do właściciela budżetu', NEW.category_id
                USING ERRCODE = 'foreign_key_violation';
        END IF;
        IF TG_OP <> 'INSERT' THEN
            UPDATE budgets SET allocated_percent = allocated_percent - OLD.percent
            WHERE id = OLD.budget_id;
        END IF;
        IF TG_OP <> 'DELETE' THEN
            UPDATE budgets SET allocated_percent = allocated_percent + NEW.percent
            WHERE id = NEW.budget_id;
        END IF;
        RETURN NULL;
    END $$;

    CREATE TRIGGER allocations_sync AFTER INSERT OR UPDATE OR DELETE ON allocations
        FOR EACH ROW EXECUTE FUNCTION trg_allocations_sync();
    """)


def downgrade():
    op.execute("""
    DROP TABLE chat_messages, tips, expenses, allocations, budgets, categories, users;
    DROP FUNCTION trg_allocations_sync();
    """)
