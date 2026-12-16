"use client";

import { useState } from "react";
import { type Range, currentMonth, lastDays, monthRange, shiftMonth } from "@/lib/dates";

const PRESETS: { label: string; range: () => Range }[] = [
  { label: "Ten miesiąc", range: () => monthRange(currentMonth()) },
  { label: "Poprzedni miesiąc", range: () => monthRange(shiftMonth(currentMonth(), -1)) },
  { label: "Ostatnie 30 dni", range: () => lastDays(30) },
  {
    label: "Ostatnie 3 miesiące",
    range: () => ({
      from: monthRange(shiftMonth(currentMonth(), -2)).from,
      to: monthRange(currentMonth()).to,
    }),
  },
];

export function RangeFilter({ value, onChange }: { value: Range; onChange: (range: Range) => void }) {
  // Niedokończona albo odwrócona para dat zostaje w polach, ale nie odpytuje API.
  const [draft, setDraft] = useState(value);
  const invalid = draft.from !== "" && draft.to !== "" && draft.from > draft.to;

  function update(next: Range) {
    setDraft(next);
    if (next.from && next.to && next.from <= next.to) onChange(next);
  }

  return (
    <div className="mb-5">
      <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Przedział dat">
        {PRESETS.map(({ label, range }) => {
          const preset = range();
          const active = preset.from === value.from && preset.to === value.to;
          return (
            <button
              key={label}
              type="button"
              aria-pressed={active}
              onClick={() => update(preset)}
              className="btn-secondary text-sm aria-pressed:border-brand-dark aria-pressed:bg-brand-soft"
            >
              {label}
            </button>
          );
        })}
        <div className="flex items-center gap-2 text-sm">
          <label className="flex items-center gap-2">
            od
            <input
              type="date"
              className="field w-auto text-sm"
              value={draft.from}
              onChange={(event) => update({ ...draft, from: event.target.value })}
            />
          </label>
          <label className="flex items-center gap-2">
            do
            <input
              type="date"
              className="field w-auto text-sm"
              value={draft.to}
              onChange={(event) => update({ ...draft, to: event.target.value })}
            />
          </label>
        </div>
      </div>
      {invalid && (
        <p role="alert" className="mt-2 text-sm text-danger">
          Data początkowa musi być wcześniejsza niż końcowa.
        </p>
      )}
    </div>
  );
}
