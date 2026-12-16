"use client";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { shortDate, today } from "@/lib/dates";
import { percent, pln } from "@/lib/format";
import type { CategorySummary, DailyTotal, Status } from "@/lib/types";
import { STATUS, StatusBadge } from "./ui";

const AXIS = { fill: "var(--color-muted)", fontSize: 12 };
const ROW_HEIGHT = 44;

function TooltipBox({ children }: { children: React.ReactNode }) {
  return <div className="rounded-xl border border-line bg-white p-3 text-sm shadow-lg">{children}</div>;
}

/** Słupek na kategorię: ile procent limitu zostało wykorzystane, w kolorze statusu. */
export function UsageChart({ categories }: { categories: CategorySummary[] }) {
  const rows = categories
    .filter((category) => category.usage_percent !== null)
    .map((category) => ({ ...category, usage: category.usage_percent ?? 0 }));
  if (rows.length === 0) return null;

  // Skrajne przekroczenie ucinamy na 200%, żeby nie spłaszczyć pozostałych słupków.
  // Dokładną wartość pokazuje podpis.
  const max = Math.min(Math.max(120, ...rows.map((row) => row.usage)), 200);
  const data = rows.map((row) => ({
    ...row,
    bar: Math.min(row.usage, max),
    fill: STATUS[row.status].color,
  }));
  const statuses = (["ok", "warning", "exceeded"] as Status[]).filter((status) =>
    rows.some((row) => row.status === status),
  );

  return (
    <div>
      <div style={{ height: rows.length * ROW_HEIGHT + 50 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ top: 20, right: 48, bottom: 0, left: 0 }}>
            <CartesianGrid horizontal={false} syncWithTicks stroke="var(--color-line)" />
            <XAxis
              type="number"
              domain={[0, max]}
              ticks={[0, 50, 100, 150, 200].filter((tick) => tick <= max)}
              tickFormatter={(value: number) => `${value}%`}
              tick={AXIS}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              type="category"
              dataKey="name"
              width={96}
              tick={{ ...AXIS, fill: "var(--color-ink)", fontSize: 13 }}
              tickFormatter={(name: string) => (name.length > 13 ? `${name.slice(0, 12)}…` : name)}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              cursor={{ fill: "var(--color-track)", opacity: 0.5 }}
              content={({ active, payload }) => {
                const row = payload?.[0]?.payload as CategorySummary | undefined;
                if (!active || !row) return null;
                return (
                  <TooltipBox>
                    <p className="font-bold">
                      {pln(row.spent)} z {pln(row.limit ?? 0)}
                    </p>
                    <p className="text-muted">{row.name}</p>
                    <StatusBadge status={row.status} />
                  </TooltipBox>
                );
              }}
            />
            <Bar dataKey="bar" barSize={18} radius={[0, 4, 4, 0]} isAnimationActive={false}>
              <LabelList
                dataKey="usage"
                position="right"
                formatter={(value) => percent(Number(value))}
                fill="var(--color-ink)"
                fontSize={13}
                fontWeight={600}
              />
            </Bar>
            <ReferenceLine
              x={100}
              stroke="var(--color-muted)"
              strokeWidth={1.5}
              strokeDasharray="6 4"
              label={{ value: "Limit 100%", position: "top", ...AXIS }}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <ul className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-sm" aria-label="Legenda">
        {statuses.map((status) => (
          <li key={status}>
            <StatusBadge status={status} note={THRESHOLDS[status]} />
          </li>
        ))}
      </ul>
    </div>
  );
}

const THRESHOLDS: Partial<Record<Status, string>> = {
  ok: "(poniżej 70%)",
  warning: "(70–100%)",
  exceeded: "(powyżej 100%)",
};

/** Wydatki narastająco na tle zaplanowanego przychodu. */
export function CumulativeChart({ daily, income }: { daily: DailyTotal[]; income: number | null }) {
  // Dni, które jeszcze nie nadeszły, nie mają danych, więc linia kończy się na dziś.
  const data = daily.map((day) => (day.date > today() ? { ...day, cumulative: null } : day));

  return (
    <>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 20, right: 12, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--color-line)" />
            <XAxis
              dataKey="date"
              tickFormatter={shortDate}
              tick={AXIS}
              axisLine={{ stroke: "var(--color-line)" }}
              tickLine={false}
              minTickGap={32}
            />
            <YAxis
              domain={[0, "auto"]}
              tickFormatter={(value: number) => Math.round(value).toLocaleString("pl-PL")}
              tick={AXIS}
              axisLine={false}
              tickLine={false}
              width={48}
            />
            <Tooltip
              cursor={{ stroke: "var(--color-muted)" }}
              content={({ active, payload }) => {
                const day = payload?.[0]?.payload as DailyTotal | undefined;
                if (!active || !day || day.cumulative === null) return null;
                return (
                  <TooltipBox>
                    <p className="font-bold">{pln(day.cumulative)} łącznie</p>
                    <p>{pln(day.spent)} tego dnia</p>
                    <p className="text-muted">{shortDate(day.date)}</p>
                  </TooltipBox>
                );
              }}
            />
            {income !== null && (
              <ReferenceLine
                y={income}
                ifOverflow="extendDomain"
                stroke="var(--color-muted)"
                strokeWidth={1.5}
                strokeDasharray="6 4"
                label={{ value: `Przychód ${pln(income)}`, position: "insideTopLeft", dy: -18, ...AXIS }}
              />
            )}
            <Area
              type="linear"
              dataKey="cumulative"
              stroke="var(--color-ink)"
              strokeWidth={2}
              fill="var(--color-ink)"
              fillOpacity={0.1}
              activeDot={{ r: 5, stroke: "white", strokeWidth: 2 }}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      <details className="mt-3 text-sm">
        <summary className="font-semibold">Pokaż dane w tabeli</summary>
        <table className="mt-2 w-full tabular-nums">
          <thead>
            <tr className="text-left text-muted">
              <th className="py-1 font-medium">Dzień</th>
              <th className="py-1 text-right font-medium">Wydatki</th>
              <th className="py-1 text-right font-medium">Łącznie</th>
            </tr>
          </thead>
          <tbody>
            {daily
              .filter((day) => day.spent > 0)
              .map((day) => (
                <tr key={day.date} className="border-t border-line">
                  <td className="py-1">{shortDate(day.date)}</td>
                  <td className="py-1 text-right">{pln(day.spent)}</td>
                  <td className="py-1 text-right">{pln(day.cumulative)}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </details>
    </>
  );
}
