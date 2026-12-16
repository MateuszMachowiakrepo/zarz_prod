"use client";

import { Check, ChevronLeft, ChevronRight, Pencil, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { api, refreshAll, toApiError, useApi } from "@/lib/api";
import { currentMonth, monthName, shiftMonth } from "@/lib/dates";
import { parseNumber, percent, pln, toInput } from "@/lib/format";
import type { Budget, Category } from "@/lib/types";
import { ErrorNote, Field, PageTitle, Pending } from "./ui";

const SUGGESTED: Record<string, number> = {
  Czynsz: 45,
  Jedzenie: 30,
  Transport: 10,
  Rachunki: 5,
  Rozrywka: 10,
};

export function BudgetWizard() {
  const [month, setMonth] = useState(currentMonth);
  const categories = useApi<Category[]>("/categories");
  const budgets = useApi<Budget[]>("/budgets");

  return (
    <>
      <PageTitle title="Budżet">
        <div className="flex items-center gap-1">
          <button
            type="button"
            className="btn-secondary px-2"
            aria-label="Poprzedni miesiąc"
            onClick={() => setMonth(shiftMonth(month, -1))}
          >
            <ChevronLeft aria-hidden />
          </button>
          <p className="min-w-40 text-center font-semibold" aria-live="polite">
            {monthName(month)}
          </p>
          <button
            type="button"
            className="btn-secondary px-2"
            aria-label="Następny miesiąc"
            onClick={() => setMonth(shiftMonth(month, 1))}
          >
            <ChevronRight aria-hidden />
          </button>
        </div>
      </PageTitle>
      {!categories.data || !budgets.data ? (
        <Pending
          error={categories.error ?? budgets.error}
          retry={() => {
            categories.mutate();
            budgets.mutate();
          }}
        />
      ) : (
        <BudgetForm
          key={month}
          month={month}
          categories={categories.data}
          budgets={budgets.data}
        />
      )}
    </>
  );
}

function BudgetForm({
  month,
  categories,
  budgets,
}: {
  month: string;
  categories: Category[];
  budgets: Budget[];
}) {
  const saved = budgets.find((budget) => budget.month === month);
  // Nowy miesiąc zaczyna się od kopii ostatniego budżetu, a pierwszy od propozycji podziału.
  const [template] = useState(() => saved ?? budgets[0]);
  const [income, setIncome] = useState(template ? toInput(template.income) : "");
  const [percents, setPercents] = useState<Record<number, string>>(() =>
    Object.fromEntries(
      template
        ? template.allocations.map((item) => [item.category_id, toInput(item.percent)])
        : categories.map((item) => [item.id, String(SUGGESTED[item.name] ?? 0)]),
    ),
  );
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const incomeValue = parseNumber(income);
  const values = categories.map((category) => parseNumber(percents[category.id] || "0"));
  // Zaokrąglenie usuwa błędy w rodzaju 0.1 + 0.2.
  const total = Math.round(values.reduce<number>((sum, value) => sum + (value ?? 0), 0) * 100) / 100;
  const tooMuch = total > 100;

  function setPercent(id: number, value: string) {
    setPercents((current) => ({ ...current, [id]: value }));
    setDone(false);
  }

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    setDone(false);
    try {
      await action();
      await refreshAll();
      return true;
    } catch (caught) {
      setError(toApiError(caught).message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (incomeValue === null) return setError("Podaj miesięczny przychód, np. 2000.");
    if (values.includes(null)) return setError("Udziały kategorii muszą być liczbami, np. 12,5.");
    const allocations = categories
      .map((category, index) => ({ category_id: category.id, percent: values[index] ?? 0 }))
      .filter((item) => item.percent > 0);
    setDone(await run(() => api(`/budgets/${month}`, "PUT", { income: incomeValue, allocations })));
  }

  function removeBudget() {
    if (!window.confirm(`Usunąć budżet na ${monthName(month)}? Wydatki zostaną.`)) return;
    run(() => api(`/budgets/${month}`, "DELETE"));
  }

  return (
    <div className="grid grid-cols-1 items-start gap-4 lg:grid-cols-3">
      <form id="budget" onSubmit={save} className="card space-y-6 lg:col-span-2">
        {!saved && template && template.month !== month && (
          <p className="rounded-xl bg-brand-soft p-3">
            Skopiowaliśmy budżet z miesiąca: {monthName(template.month)}. Zmień, co trzeba, i zapisz.
          </p>
        )}
        <div className="max-w-xs">
          <Field
            label="1. Miesięczny przychód (zł)"
            name="income"
            inputMode="decimal"
            autoComplete="off"
            required
            hint="Stypendium, praca, pieniądze od rodziny: razem."
            value={income}
            onChange={(event) => {
              setIncome(event.target.value);
              setDone(false);
            }}
          />
        </div>

        <fieldset>
          <legend className="font-semibold">2. Podział na kategorie</legend>
          <p className="text-sm text-muted">Kategoria z udziałem 0% nie wejdzie do budżetu.</p>
          <ul className="mt-3 divide-y divide-line">
            {categories.map((category, index) => (
              <CategoryRow
                key={category.id}
                category={category}
                value={percents[category.id] ?? "0"}
                amount={
                  incomeValue === null || values[index] === null
                    ? null
                    : (incomeValue * values[index]) / 100
                }
                onChange={(value) => setPercent(category.id, value)}
                run={run}
              />
            ))}
          </ul>
        </fieldset>
      </form>

      <aside className="card space-y-4 lg:sticky lg:top-4">
        <div>
          <h2 className="text-muted">{tooMuch ? "Za dużo o" : "Do rozdzielenia"}</h2>
          <p className={`text-4xl font-extrabold ${tooMuch ? "text-danger" : ""}`}>
            {percent(Math.abs(100 - total))}
          </p>
          {incomeValue !== null && (
            <p className="text-muted">
              {pln(Math.round(Math.abs(100 - total) * incomeValue) / 100)} z {pln(incomeValue)}
            </p>
          )}
        </div>
        <div
          role="meter"
          aria-label="Rozdzielona część przychodu"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Math.min(total, 100)}
          aria-valuetext={percent(total)}
          className="h-3 overflow-hidden rounded-full bg-track"
        >
          <div
            className={`h-full rounded-full ${tooMuch ? "bg-status-exceeded" : "bg-brand"}`}
            style={{ width: `${Math.min(total, 100)}%` }}
          />
        </div>
        {tooMuch && <ErrorNote>Suma podziału nie może przekroczyć 100%.</ErrorNote>}
        {error && <ErrorNote>{error}</ErrorNote>}
        <button type="submit" form="budget" className="btn-primary w-full" disabled={busy || tooMuch}>
          Zapisz budżet
        </button>
        {done && (
          <p role="status" className="flex flex-wrap items-center gap-2 font-semibold">
            <Check className="text-brand-dark" aria-hidden /> Budżet zapisany.
            <Link href="/dashboard" className="text-brand-dark underline">
              Przejdź do dashboardu
            </Link>
          </p>
        )}
        {saved && (
          <button type="button" className="btn w-full text-danger" disabled={busy} onClick={removeBudget}>
            Usuń budżet
          </button>
        )}
      </aside>

      <AddCategory run={run} busy={busy} />
    </div>
  );
}

type Run = (action: () => Promise<unknown>) => Promise<boolean>;

function CategoryRow({
  category,
  value,
  amount,
  onChange,
  run,
}: {
  category: Category;
  value: string;
  amount: number | null;
  onChange: (value: string) => void;
  run: Run;
}) {
  const id = `percent-${category.id}`;

  function rename() {
    const name = window.prompt("Nowa nazwa kategorii", category.name)?.trim();
    if (name && name !== category.name) {
      run(() => api(`/categories/${category.id}`, "PATCH", { name }));
    }
  }

  function remove() {
    if (!window.confirm(`Usunąć kategorię ${category.name}?`)) return;
    run(() => api(`/categories/${category.id}`, "DELETE"));
  }

  return (
    <li className="grid grid-cols-[1fr_auto] items-center gap-x-3 py-3 sm:grid-cols-[9rem_1fr_auto_5.5rem_auto]">
      <label htmlFor={id} className="truncate font-semibold" title={category.name}>
        {category.name}
      </label>
      <input
        type="range"
        min={0}
        max={100}
        aria-label={`${category.name}: suwak udziału`}
        className="order-last col-span-2 h-11 w-full accent-brand-dark sm:order-none sm:col-span-1"
        value={parseNumber(value) ?? 0}
        onChange={(event) => onChange(event.target.value)}
      />
      <span className="flex items-center gap-1">
        <input
          id={id}
          inputMode="decimal"
          autoComplete="off"
          className="field w-16 text-right"
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
        %
      </span>
      <span className="text-right whitespace-nowrap text-muted tabular-nums">
        {amount === null ? "–" : pln(Math.round(amount * 100) / 100)}
      </span>
      <span className="flex justify-end">
        <button
          type="button"
          className="btn px-2 text-muted hover:text-ink"
          aria-label={`Zmień nazwę kategorii ${category.name}`}
          onClick={rename}
        >
          <Pencil className="size-4" aria-hidden />
        </button>
        <button
          type="button"
          className="btn px-2 text-muted hover:text-danger"
          aria-label={`Usuń kategorię ${category.name}`}
          onClick={remove}
        >
          <Trash2 className="size-4" aria-hidden />
        </button>
      </span>
    </li>
  );
}

function AddCategory({ run, busy }: { run: Run; busy: boolean }) {
  const [name, setName] = useState("");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (await run(() => api("/categories", "POST", { name }))) setName("");
  }

  return (
    <form onSubmit={submit} className="card flex items-end gap-2 lg:col-span-2">
      <div className="flex-1">
        <Field
          label="Nowa kategoria"
          name="new-category"
          placeholder="np. Siłownia"
          maxLength={40}
          required
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
      </div>
      <button type="submit" className="btn-secondary" disabled={busy || !name.trim()}>
        <Plus className="size-5" aria-hidden /> Dodaj
      </button>
    </form>
  );
}
