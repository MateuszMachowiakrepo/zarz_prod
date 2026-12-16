"use client";

import { useApi } from "@/lib/api";
import { pln } from "@/lib/format";
import type { Forecast, Tips } from "@/lib/types";
import { AlertCard } from "./alert-card";
import { PageTitle, Pending } from "./ui";

export function TipsView() {
  const tips = useApi<Tips>("/tips");
  const forecast = useApi<Forecast>("/analytics/forecast");
  return (
    <>
      <PageTitle title="Wskazówki" />
      {!tips.data || !forecast.data ? (
        <Pending
          error={tips.error ?? forecast.error}
          retry={() => {
            tips.mutate();
            forecast.mutate();
          }}
        />
      ) : (
        <div className="grid grid-cols-1 items-start gap-4 lg:grid-cols-5">
          <div className="space-y-4 lg:col-span-3">
            <section className="card">
              <h2 className="text-lg font-bold">Twój miesiąc</h2>
              {tips.data.alerts.length === 0 ? (
                <p className="mt-2 text-muted">
                  {forecast.data.income === null
                    ? "Ustal budżet na ten miesiąc, a podpowiemy, jak się w nim zmieścić."
                    : "Wszystko mieści się w limitach. Tak trzymaj!"}
                </p>
              ) : (
                <div className="mt-3 space-y-3">
                  {tips.data.alerts.map((alert) => (
                    <AlertCard key={alert.name} alert={alert} detailed />
                  ))}
                </div>
              )}
            </section>
            <ForecastCard forecast={forecast.data} />
          </div>
          <section className="card lg:col-span-2">
            <h2 className="text-lg font-bold">Jak oszczędzać na co dzień</h2>
            <ul className="mt-3 space-y-4">
              {tips.data.general.map((tip) => (
                <li key={tip.title}>
                  <h3 className="font-semibold">{tip.title}</h3>
                  <p className="text-muted">{tip.body}</p>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </>
  );
}

function ForecastCard({ forecast }: { forecast: Forecast }) {
  if (forecast.categories.length === 0) return null;
  return (
    <section className="card">
      <h2 className="text-lg font-bold">Prognoza na koniec miesiąca</h2>
      <p className="mt-1 text-sm text-muted">
        Liczymy ją z dotychczasowego tempa. Kategorie z wydatkami w mniej niż trzech dniach, np.
        czynsz, zostają bez zmian.
      </p>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full text-sm tabular-nums">
          <thead>
            <tr className="text-left text-muted">
              <th className="py-2 font-medium">Kategoria</th>
              <th className="py-2 pl-3 text-right font-medium">Wydano</th>
              <th className="py-2 pl-3 text-right font-medium">Prognoza</th>
              <th className="py-2 pl-3 text-right font-medium">Limit</th>
            </tr>
          </thead>
          <tbody>
            {forecast.categories.map((category) => (
              <tr key={category.category_id} className="border-t border-line">
                <th scope="row" className="py-2 text-left font-semibold">
                  {category.name}
                </th>
                <td className="py-2 pl-3 text-right whitespace-nowrap">{pln(category.spent)}</td>
                <td className="py-2 pl-3 text-right whitespace-nowrap">{pln(category.forecast)}</td>
                <td className="py-2 pl-3 text-right whitespace-nowrap">
                  {category.limit === null ? "–" : pln(category.limit)}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t-2 border-ink font-bold">
              <th scope="row" className="py-2 text-left">
                Razem
              </th>
              <td className="py-2 pl-3 text-right whitespace-nowrap">{pln(forecast.spent)}</td>
              <td className="py-2 pl-3 text-right whitespace-nowrap">{pln(forecast.forecast)}</td>
              <td className="py-2 pl-3 text-right whitespace-nowrap">
                {forecast.income === null ? "–" : pln(forecast.income)}
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
    </section>
  );
}
