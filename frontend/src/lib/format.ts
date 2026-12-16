const whole = new Intl.NumberFormat("pl-PL", {
  style: "currency",
  currency: "PLN",
  maximumFractionDigits: 0,
  useGrouping: "always",
} as Intl.NumberFormatOptions);
const exact = new Intl.NumberFormat("pl-PL", {
  style: "currency",
  currency: "PLN",
  useGrouping: "always",
} as Intl.NumberFormatOptions);

/** 40 -> "40 zł", 12.5 -> "12,50 zł" */
export function pln(amount: number): string {
  return (Number.isInteger(amount) ? whole : exact).format(amount);
}

export function percent(value: number): string {
  return `${value.toLocaleString("pl-PL", { maximumFractionDigits: 1 })}%`;
}

/** Przyjmuje "12,50", "1 200" i "12.5". Zwraca null, gdy to nie jest liczba. */
export function parseNumber(text: string): number | null {
  const normalized = text.replace(/\s/g, "").replace(",", ".");
  return /^\d+(\.\d+)?$/.test(normalized) ? Number(normalized) : null;
}

/** Liczba jako tekst do pola formularza: 12.5 -> "12,5" */
export function toInput(value: number): string {
  return String(value).replace(".", ",");
}

export function plural(count: number, one: string, few: string, many: string): string {
  if (count === 1) return one;
  const tens = count % 100;
  const units = count % 10;
  return units >= 2 && units <= 4 && (tens < 12 || tens > 14) ? few : many;
}
