"""Modele ORM. Źródłem prawdy o schemacie są migracje SQL w migrations/versions."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .extensions import db


def _pk() -> Mapped[int]:
    return mapped_column(BigInteger, Identity(always=True), primary_key=True)


def _created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class User(db.Model):
    __tablename__ = "users"

    id: Mapped[int] = _pk()
    email: Mapped[str] = mapped_column(String(254))
    display_name: Mapped[str] = mapped_column(String(60))
    password_hash: Mapped[str] = mapped_column(String(60))
    created_at: Mapped[datetime] = _created_at()

    __table_args__ = (Index("uq_users_email", text("lower(email)"), unique=True),)


class Category(db.Model):
    __tablename__ = "categories"

    id: Mapped[int] = _pk()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = _created_at()

    __table_args__ = (
        Index("uq_categories_user_name", "user_id", text("lower(name)"), unique=True),
        # Cel klucza złożonego z expenses: wydatek nie może wskazać cudzej kategorii.
        UniqueConstraint("user_id", "id", name="uq_categories_user_id_id"),
    )


class Budget(db.Model):
    __tablename__ = "budgets"

    id: Mapped[int] = _pk()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    month: Mapped[date] = mapped_column(Date)
    income: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    # Utrzymywane przez trigger na allocations; CHECK pilnuje sumy <= 100%.
    allocated_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), server_default=text("0"))
    created_at: Mapped[datetime] = _created_at()

    allocations: Mapped[list["Allocation"]] = relationship(
        back_populates="budget",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Allocation.id",
    )

    __table_args__ = (
        UniqueConstraint("user_id", "month", name="uq_budgets_user_month"),
        CheckConstraint("EXTRACT(DAY FROM month) = 1", name="ck_budgets_month_first_day"),
        CheckConstraint("income >= 0", name="ck_budgets_income"),
        CheckConstraint("allocated_percent BETWEEN 0 AND 100", name="ck_budgets_allocated_percent"),
    )


class Allocation(db.Model):
    __tablename__ = "allocations"

    id: Mapped[int] = _pk()
    budget_id: Mapped[int] = mapped_column(ForeignKey("budgets.id", ondelete="CASCADE"))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    percent: Mapped[Decimal] = mapped_column(Numeric(5, 2))

    budget: Mapped[Budget] = relationship(back_populates="allocations")
    category: Mapped[Category] = relationship(lazy="joined")

    __table_args__ = (
        UniqueConstraint("budget_id", "category_id", name="uq_allocations_budget_category"),
        CheckConstraint("percent > 0 AND percent <= 100", name="ck_allocations_percent"),
        Index("ix_allocations_category", "category_id"),
    )


class Expense(db.Model):
    __tablename__ = "expenses"

    id: Mapped[int] = _pk()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    category_id: Mapped[int] = mapped_column(BigInteger)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    spent_on: Mapped[date] = mapped_column(Date)
    description: Mapped[str] = mapped_column(String(200), server_default=text("''"))
    created_at: Mapped[datetime] = _created_at()

    category: Mapped[Category] = relationship(
        lazy="joined",
        primaryjoin="Expense.category_id == Category.id",
        foreign_keys=[category_id],
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "category_id"],
            ["categories.user_id", "categories.id"],
            name="fk_expenses_category",
        ),
        CheckConstraint("amount > 0", name="ck_expenses_amount"),
        Index(
            "ix_expenses_user_date",
            "user_id",
            text("spent_on DESC"),
            text("id DESC"),
            postgresql_include=["category_id", "amount"],
        ),
        Index("ix_expenses_category", "category_id"),
    )


class Tip(db.Model):
    """Baza wiedzy wskazówek. W treści działają pola {kategoria}, {kwota} i {dziennie}."""

    __tablename__ = "tips"

    id: Mapped[int] = _pk()
    trigger: Mapped[str] = mapped_column(String(10))
    # Nazwa kategorii małymi literami; NULL = wskazówka pasuje do każdej.
    category_match: Mapped[str | None] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text)
    priority: Mapped[int] = mapped_column(SmallInteger, server_default=text("100"))

    __table_args__ = (
        CheckConstraint("trigger IN ('exceeded', 'at_risk', 'general')", name="ck_tips_trigger"),
    )


class ChatMessage(db.Model):
    __tablename__ = "chat_messages"

    id: Mapped[int] = _pk()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(9))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = _created_at()

    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="ck_chat_messages_role"),
        Index("ix_chat_messages_user", "user_id", "id"),
    )
