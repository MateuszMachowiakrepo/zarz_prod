import { Lightbulb } from "lucide-react";
import { pln } from "@/lib/format";
import type { Alert } from "@/lib/types";

export function AlertCard({ alert, detailed = false }: { alert: Alert; detailed?: boolean }) {
  return (
    <article className="rounded-2xl bg-hint p-4">
      <p className="flex gap-2">
        <Lightbulb className="mt-0.5 size-5 shrink-0 text-status-warning" aria-hidden />
        <span>
          <b>
            {alert.name}:{" "}
            {alert.severity === "exceeded"
              ? `+${pln(alert.over)} ponad limit.`
              : `w tym tempie zabraknie ${pln(alert.over)}.`}
          </b>{" "}
          {alert.action}
        </span>
      </p>
      {detailed && (
        <>
          <p className="mt-2 text-sm text-muted">
            Wydano {pln(alert.spent)} z {pln(alert.limit)}, prognoza na koniec miesiąca:{" "}
            {pln(alert.forecast)}.
          </p>
          <ul className="mt-3 space-y-2">
            {alert.tips.map((tip) => (
              <li key={tip.title} className="rounded-xl bg-white p-3">
                <b>{tip.title}.</b> {tip.body}
              </li>
            ))}
          </ul>
        </>
      )}
    </article>
  );
}
