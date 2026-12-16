"use client";

import { Pencil, Trash2 } from "lucide-react";
import { useState } from "react";
import { api, refreshAll, toApiError, useApi } from "@/lib/api";
import { currentMonth, longDate, monthRange } from "@/lib/dates";
import { plural, pln } from "@/lib/format";
import type { Category, Expense, ExpensePage } from "@/lib/types";
import { useExpenseDialog } from "./expense-dialog";
import { RangeFilter } from "./range-filter";
import { ErrorNote, PageTitle, Pending } from "./ui";

export function Expenses() {
  const { open } = useExpenseDialog();
  const { data: categories = [] } = useApi<Category[]>("/categories");
  const [filters, setFilters] = useState(() => ({
    ...monthRange(currentMonth()),
    category_id: "",
    q: "",
    page: 1,
  }));
  const [deleteError, setDeleteError] = useState("");

  const query = new URLSearchParams(
    Object.entries(filters)
      .filter(([, value]) => value !== "")
      .map(([key, value]) => [key, String(value)]),
  );
  const { data, error, isLoading, mutate } = useApi<ExpensePage>(`/expenses?${query}`);
  const pages = data ? Math.max(1, Math.ceil(data.total / data.per_page)) : 1;

  async function remove(expense: Expense) {
    if (!window.confirm(`Usunąć wydatek ${pln(expense.amount)} (${expense.category_name})?`)) return;
    setDeleteError("");
    try {
      await api(`/expenses/${expense.id}`, "DELETE");
      if (data?.items.length === 1 && filters.page > 1) {
        setFilters({ ...filters, page: filters.page - 1 });
      }
    } catch (caught) {
      setDeleteError(toApiError(caught).message);
    }
    await refreshAll();
  }

  return (
    <>
      <PageTitle title="Wydatki" />
      <RangeFilter
        value={filters}
        onChange={(range) => setFilters({ ...filters, ...range, page: 1 })}
      />
      <div className="mb-4 flex flex-wrap gap-2">
        <select
          aria-label="Kategoria"
          className="field w-auto"
          value={filters.category_id}
          onChange={(event) => setFilters({ ...filters, category_id: event.target.value, page: 1 })}
        >
          <option value="">Wszystkie kategorie</option>
          {categories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
        <input
          type="search"
          aria-label="Szukaj w opisach"
          placeholder="Szukaj w opisach"
          maxLength={100}
          className="field w-auto flex-1 sm:max-w-xs"
          value={filters.q}
          onChange={(event) => setFilters({ ...filters, q: event.target.value, page: 1 })}
        />
      </div>

      {deleteError && <ErrorNote>{deleteError}</ErrorNote>}
      {!data ? (
        <Pending error={error} retry={() => mutate()} />
      ) : (
        <section
          aria-busy={isLoading}
          className={`card transition-opacity ${isLoading ? "opacity-60" : ""}`}
        >
          {error && <ErrorNote>{error.message}</ErrorNote>}
          <p className="text-sm text-muted" role="status">
            {data.total} {plural(data.total, "wydatek", "wydatki", "wydatków")}
          </p>
          {data.total === 0 && (
            <div className="py-6 text-center">
              <p>Nic tu nie ma. Zmień filtry albo dodaj wydatek.</p>
              <button type="button" className="btn-primary mt-4" onClick={() => open()}>
                Dodaj wydatek
              </button>
            </div>
          )}
          <ul className="mt-1 divide-y divide-line">
            {data.items.map((expense) => (
              <li key={expense.id} className="flex items-center gap-2 py-2">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold">
                    {expense.description || expense.category_name}
                  </p>
                  <p className="text-sm text-muted">
                    {expense.category_name}, {longDate(expense.spent_on)}
                  </p>
                </div>
                <p className="font-semibold whitespace-nowrap tabular-nums">{pln(expense.amount)}</p>
                <button
                  type="button"
                  className="btn px-2 text-muted hover:text-ink"
                  aria-label={`Edytuj wydatek ${expense.description || expense.category_name}`}
                  onClick={() => open(expense)}
                >
                  <Pencil className="size-5" aria-hidden />
                </button>
                <button
                  type="button"
                  className="btn px-2 text-muted hover:text-danger"
                  aria-label={`Usuń wydatek ${expense.description || expense.category_name}`}
                  onClick={() => remove(expense)}
                >
                  <Trash2 className="size-5" aria-hidden />
                </button>
              </li>
            ))}
          </ul>
          {pages > 1 && (
            <nav aria-label="Strony" className="mt-4 flex items-center justify-center gap-3">
              <button
                type="button"
                className="btn-secondary"
                disabled={filters.page === 1}
                onClick={() => setFilters({ ...filters, page: filters.page - 1 })}
              >
                Poprzednia
              </button>
              <span>
                {filters.page} z {pages}
              </span>
              <button
                type="button"
                className="btn-secondary"
                disabled={filters.page >= pages}
                onClick={() => setFilters({ ...filters, page: filters.page + 1 })}
              >
                Następna
              </button>
            </nav>
          )}
        </section>
      )}
    </>
  );
}
