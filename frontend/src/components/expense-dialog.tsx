"use client";

import { X } from "lucide-react";
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { ApiError, api, refreshAll, toApiError, useApi } from "@/lib/api";
import { today } from "@/lib/dates";
import { parseNumber, toInput } from "@/lib/format";
import type { Category, Expense } from "@/lib/types";
import { ErrorNote, Field, Pending } from "./ui";

type Target = { expense?: Expense };
const DialogContext = createContext<{ open: (expense?: Expense) => void }>({ open: () => {} });

export const useExpenseDialog = () => useContext(DialogContext);

/** Jedno okno do dodawania i edycji wydatku, dostępne z każdego widoku. */
export function ExpenseDialogProvider({ children }: { children: React.ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [target, setTarget] = useState<Target | null>(null);
  const open = useCallback((expense?: Expense) => setTarget({ expense }), []);

  useEffect(() => {
    if (target) dialog.current?.showModal();
    else dialog.current?.close();
  }, [target]);

  return (
    <DialogContext value={{ open }}>
      {children}
      <dialog
        ref={dialog}
        aria-labelledby="expense-title"
        onClose={() => setTarget(null)}
        className="w-[min(30rem,calc(100vw-2rem))] rounded-2xl p-6 backdrop:bg-ink/50"
      >
        {target && (
          <>
            <div className="mb-4 flex items-center justify-between">
              <h2 id="expense-title" className="text-xl font-bold">
                {target.expense ? "Edytuj wydatek" : "Dodaj wydatek"}
              </h2>
              <button
                type="button"
                className="btn px-2"
                onClick={() => setTarget(null)}
                aria-label="Zamknij"
              >
                <X aria-hidden />
              </button>
            </div>
            <ExpenseForm expense={target.expense} onSaved={() => setTarget(null)} />
          </>
        )}
      </dialog>
    </DialogContext>
  );
}

function ExpenseForm({ expense, onSaved }: { expense?: Expense; onSaved: () => void }) {
  const { data: categories, error: loadError, mutate } = useApi<Category[]>("/categories");
  const [error, setError] = useState<ApiError>();
  const [busy, setBusy] = useState(false);

  if (!categories) return <Pending error={loadError} retry={() => mutate()} />;
  if (categories.length === 0) {
    return <p>Nie masz jeszcze żadnej kategorii. Dodaj ją w zakładce Budżet.</p>;
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const amount = parseNumber(String(form.get("amount")));
    if (amount === null) {
      const message = "Podaj kwotę, np. 12,50.";
      setError(new ApiError(422, "validation_error", message, { amount: message }));
      return;
    }
    setBusy(true);
    setError(undefined);
    try {
      await api(expense ? `/expenses/${expense.id}` : "/expenses", expense ? "PATCH" : "POST", {
        amount,
        category_id: Number(form.get("category_id")),
        spent_on: form.get("spent_on"),
        description: form.get("description"),
      });
      onSaved();
      await refreshAll();
    } catch (caught) {
      setError(toApiError(caught));
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      {error && Object.keys(error.fields).length === 0 && <ErrorNote>{error.message}</ErrorNote>}
      <Field
        label="Kwota (zł)"
        name="amount"
        inputMode="decimal"
        autoComplete="off"
        autoFocus
        required
        defaultValue={expense && toInput(expense.amount)}
        error={error?.fields.amount}
      />
      <fieldset>
        <legend className="mb-1 font-semibold">Kategoria</legend>
        <div className="flex max-h-40 flex-wrap gap-2 overflow-y-auto p-0.5">
          {categories.map((category, index) => (
            <label
              key={category.id}
              className="flex min-h-11 cursor-pointer items-center rounded-full border border-line px-4 has-checked:border-brand-dark has-checked:bg-brand-soft has-checked:font-semibold has-focus-visible:outline-2 has-focus-visible:outline-brand-dark"
            >
              <input
                type="radio"
                name="category_id"
                value={category.id}
                required
                defaultChecked={expense ? expense.category_id === category.id : index === 0}
                className="sr-only"
              />
              {category.name}
            </label>
          ))}
        </div>
      </fieldset>
      <Field
        label="Data"
        name="spent_on"
        type="date"
        required
        defaultValue={expense?.spent_on ?? today()}
        error={error?.fields.spent_on}
      />
      <Field
        label="Opis (opcjonalnie)"
        name="description"
        maxLength={200}
        autoComplete="off"
        defaultValue={expense?.description}
        error={error?.fields.description}
      />
      <button type="submit" className="btn-primary w-full" disabled={busy}>
        {expense ? "Zapisz zmiany" : "Dodaj wydatek"}
      </button>
    </form>
  );
}
