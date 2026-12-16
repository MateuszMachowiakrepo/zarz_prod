"use client";

import Link from "next/link";
import { useState } from "react";
import { useApi } from "@/lib/api";
import { type Range, currentMonth, daysToFirst, monthRange } from "@/lib/dates";
import { plural, pln } from "@/lib/format";
import type { Summary, Tips } from "@/lib/types";
import { AlertCard } from "./alert-card";
import { CumulativeChart, UsageChart } from "./charts";
import { useExpenseDialog } from "./expense-dialog";
import { RangeFilter } from "./range-filter";
import { ErrorNote, PageTitle, Pending, StatusBadge } from "./ui";

export function Dashboard() {
  const [range, setRange] = useState<Range>(() => monthRange(currentMonth()));
  const { data, error, isLoading, mutate } = useApi<Summary>(
    `/analytics/summary?from=${range.from}&to=${range.to}`,
  );
  const thisMonth = monthRange(currentMonth());
  const isCurrentMonth = range.from === thisMonth.from && range.to === thisMonth.to;

  return (
    <>
      <PageTitle title="Dashboard" />
      <RangeFilter value={range} onChange={setRange} />
      {error && data && <ErrorNote>{error.message}</ErrorNote>}
      {!data ? (
        <Pending error={error} retry={() => mutate()} />
      ) : (
        <div
          aria-busy={isLoading}
          className={`grid grid-cols-1 items-start gap-4 transition-opacity lg:grid-cols-5 ${isLoading ? "opacity-60" : ""}`}
        >
          <Headline summary={data} isCurrentMonth={isCurrentMonth} />
          {data.categories.length > 0 && <CategoriesCard summary={data} />}
          {data.spent > 0 && (
            <section className="card lg:col-span-5">
              <h2 className="text-lg font-bold">Wydatki narastająco</h2>
              <CumulativeChart daily={data.daily} income={data.income} />
            </section>
          )}
        </div>
      )}
    </>
  );
}

function Headline({ summary, isCurrentMonth }: { summary: Summary; isCurrentMonth: boolean }) {
  const { open } = useExpenseDialog();
  const { data: tips } = useApi<Tips>(isCurrentMonth ? "/tips" : null);
  const { income, spent, remaining } = summary;
  const days = daysToFirst();

  return (
    <section className="card flex flex-col gap-4 lg:col-span-2">
      {remaining === null ? (
        <div>
          <h2 className="text-lg font-bold">Brak budżetu na ten okres</h2>
          <p className="mt-1 text-muted">
            {spent > 0 && `Wydano ${pln(spent)}. `}
            Ustal przychód i podział, a zobaczysz, ile możesz jeszcze wydać.
          </p>
          <Link href="/budzet" className="btn-primary mt-4">
            Ustal budżet
          </Link>
        </div>
      ) : (
        <div>
          <h2 className="text-muted">{remaining >= 0 ? "Możesz jeszcze wydać" : "Ponad budżet"}</h2>
          <p className="text-5xl font-extrabold tracking-tight">{pln(Math.abs(remaining))}</p>
          <p className="mt-2 text-muted">
            Wydano {pln(spent)} z {pln(income ?? 0)}
            {isCurrentMonth &&
              `, do pierwszego: ${days} ${plural(days, "dzień", "dni", "dni")}`}
          </p>
        </div>
      )}
      {isCurrentMonth && tips && tips.alerts.length > 0 && (
        <div className="space-y-3">
          {tips.alerts.slice(0, 2).map((alert) => (
            <AlertCard key={alert.name} alert={alert} />
          ))}
          <Link href="/wskazowki" className="inline-block font-semibold text-brand-dark underline">
            Zobacz wszystkie wskazówki
          </Link>
        </div>
      )}
      {spent === 0 && remaining !== null && (
        <div>
          <p className="text-muted">W tym okresie nie ma jeszcze wydatków.</p>
          <button type="button" className="btn-primary mt-3" onClick={() => open()}>
            Dodaj pierwszy wydatek
          </button>
        </div>
      )}
    </section>
  );
}

function CategoriesCard({ summary }: { summary: Summary }) {
  return (
    <section className="card lg:col-span-3">
      <h2 className="text-lg font-bold">Wykorzystanie limitów</h2>
      <UsageChart categories={summary.categories} />
      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-sm tabular-nums">
          <thead>
            <tr className="text-left text-muted">
              <th className="py-2 font-medium">Kategoria</th>
              <th className="py-2 pl-3 text-right font-medium">Wydano</th>
              <th className="py-2 pl-3 text-right font-medium">Limit</th>
              <th className="py-2 pl-3 text-right font-medium">Zostało</th>
              <th className="py-2 pl-4 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {summary.categories.map((category) => (
              <tr key={category.category_id} className="border-t border-line">
                <th scope="row" className="py-2 text-left font-semibold">
                  {category.name}
                </th>
                <td className="py-2 pl-3 text-right whitespace-nowrap">{pln(category.spent)}</td>
                <td className="py-2 pl-3 text-right whitespace-nowrap">
                  {category.limit === null ? "–" : pln(category.limit)}
                </td>
                <td className="py-2 pl-3 text-right whitespace-nowrap">
                  {category.limit === null ? "–" : pln(category.limit - category.spent)}
                </td>
                <td className="py-2 pl-4">
                  <StatusBadge status={category.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {summary.from.slice(0, 7) !== summary.to.slice(0, 7) && (
        <p className="mt-3 text-sm text-muted">
          Limit to suma miesięcznych limitów wszystkich miesięcy, które obejmuje wybrany okres.
        </p>
      )}
    </section>
  );
}
