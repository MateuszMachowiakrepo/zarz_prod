/** Daty trzymamy jako tekst RRRR-MM-DD, żeby strefa czasowa nie przesuwała dni. */
export type Range = { from: string; to: string };

function iso(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${String(date.getDate()).padStart(2, "0")}`;
}

export function parseIso(value: string): Date {
  const [year, month, day = 1] = value.split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function today(): string {
  return iso(new Date());
}

export function currentMonth(): string {
  return today().slice(0, 7);
}

export function shiftMonth(month: string, by: number): string {
  const date = parseIso(month);
  return iso(new Date(date.getFullYear(), date.getMonth() + by, 1)).slice(0, 7);
}

export function monthRange(month: string): Range {
  const date = parseIso(month);
  return { from: `${month}-01`, to: iso(new Date(date.getFullYear(), date.getMonth() + 1, 0)) };
}

export function lastDays(count: number): Range {
  const now = new Date();
  const from = new Date(now.getFullYear(), now.getMonth(), now.getDate() - count + 1);
  return { from: iso(from), to: iso(now) };
}

/** Ile dni zostało do pierwszego dnia kolejnego miesiąca. */
export function daysToFirst(): number {
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate() - now.getDate() + 1;
}

export function monthName(month: string): string {
  return parseIso(month).toLocaleDateString("pl-PL", { month: "long", year: "numeric" });
}

export function shortDate(value: string): string {
  return parseIso(value).toLocaleDateString("pl-PL", { day: "numeric", month: "short" });
}

export function longDate(value: string): string {
  return parseIso(value).toLocaleDateString("pl-PL", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}
