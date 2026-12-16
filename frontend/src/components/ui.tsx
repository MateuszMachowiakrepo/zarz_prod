import { AlertCircle, CheckCircle2, CircleDashed, OctagonAlert } from "lucide-react";
import type { ComponentProps, ReactNode } from "react";
import type { ApiError } from "@/lib/api";
import type { Status } from "@/lib/types";

/** Pole formularza z etykietą i błędem powiązanym z polem (czytniki ekranu). */
export function Field({
  label,
  error,
  hint,
  name,
  ...input
}: { label: string; error?: string; hint?: string; name: string } & ComponentProps<"input">) {
  const note = error ?? hint;
  return (
    <div>
      <label htmlFor={name} className="mb-1 block font-semibold">
        {label}
      </label>
      <input
        id={name}
        name={name}
        className="field"
        aria-invalid={Boolean(error)}
        aria-describedby={note ? `${name}-note` : undefined}
        {...input}
      />
      {note && (
        <p id={`${name}-note`} className={`mt-1 text-sm ${error ? "text-danger" : "text-muted"}`}>
          {note}
        </p>
      )}
    </div>
  );
}

export function ErrorNote({ children }: { children: ReactNode }) {
  return (
    <p role="alert" className="flex gap-2 rounded-xl bg-danger-soft p-3 text-danger">
      <AlertCircle className="mt-0.5 size-5 shrink-0" aria-hidden />
      <span>{children}</span>
    </p>
  );
}

/** Stan ładowania i błędu dla widoków, które nie mają jeszcze danych. */
export function Pending({ error, retry }: { error?: ApiError; retry: () => void }) {
  if (!error) return <p className="py-10 text-center text-muted">Wczytuję dane…</p>;
  return (
    <div className="space-y-3 py-6">
      <ErrorNote>{error.message}</ErrorNote>
      <button type="button" className="btn-secondary" onClick={retry}>
        Spróbuj ponownie
      </button>
    </div>
  );
}

export function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-3xl font-extrabold tracking-tight">{title}</h1>
      {children}
    </div>
  );
}

export const STATUS: Record<Status, { label: string; color: string; icon: typeof CheckCircle2 }> = {
  ok: { label: "W normie", color: "var(--color-status-ok)", icon: CheckCircle2 },
  warning: { label: "Blisko limitu", color: "var(--color-status-warning)", icon: AlertCircle },
  exceeded: { label: "Ponad limit", color: "var(--color-status-exceeded)", icon: OctagonAlert },
  unplanned: { label: "Bez limitu", color: "var(--color-status-unplanned)", icon: CircleDashed },
};

/** Status to zawsze ikona i tekst, nigdy sam kolor. */
export function StatusBadge({ status, note }: { status: Status; note?: string }) {
  const { label, color, icon: Icon } = STATUS[status];
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
      <Icon className="size-4 shrink-0" style={{ color }} aria-hidden />
      <span>
        {label}
        {note && <span className="text-muted"> {note}</span>}
      </span>
    </span>
  );
}
