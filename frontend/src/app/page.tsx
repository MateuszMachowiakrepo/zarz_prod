import Link from "next/link";
import { Logo } from "@/components/logo";

const EXAMPLE = [
  { name: "Czynsz · 45%", spent: 900, limit: 900, color: "bg-status-warning" },
  { name: "Jedzenie · 30%", spent: 380, limit: 600, color: "bg-status-ok" },
  { name: "Transport · 10%", spent: 90, limit: 200, color: "bg-status-ok" },
  { name: "Rozrywka · 10%", spent: 236, limit: 200, color: "bg-status-exceeded" },
];

export default function LandingPage() {
  return (
    <div className="mx-auto flex min-h-dvh max-w-6xl flex-col px-5">
      <header className="flex items-center justify-between py-5">
        <Logo />
        <Link href="/logowanie" className="btn font-semibold hover:text-brand-dark">
          Zaloguj się
        </Link>
      </header>

      <main className="grid flex-1 grid-cols-1 items-center gap-10 py-8 lg:grid-cols-2">
        <div>
          <h1 className="text-5xl font-extrabold tracking-tight text-balance sm:text-6xl">
            Dociągnij do pierwszego. <span className="text-brand">Bez stresu.</span>
          </h1>
          <p className="mt-5 max-w-md text-lg text-muted">
            Podziel przychód na własne kategorie, wpisuj wydatki w kilka sekund i od razu sprawdzaj,
            ile jeszcze możesz wydać.
          </p>
          <Link href="/rejestracja" className="btn-primary mt-7 px-6 text-lg">
            Załóż darmowe konto
          </Link>
          <p className="mt-4 text-sm text-muted">
            Działa w przeglądarce telefonu. Bez podpinania konta bankowego.
          </p>
        </div>

        <figure className="card p-6 shadow-lg">
          <figcaption className="flex justify-between gap-4">
            <span className="font-bold">Przykładowy budżet: 2 000 zł</span>
            <span className="text-sm text-muted">do pierwszego: 9 dni</span>
          </figcaption>
          <ul className="mt-4 space-y-3">
            {EXAMPLE.map((row) => (
              <li key={row.name}>
                <div className="flex justify-between text-sm">
                  <span className="font-semibold">{row.name}</span>
                  <span className="text-muted">
                    <b className="text-ink">{row.spent}</b> / {row.limit} zł
                  </span>
                </div>
                <div className="relative mt-1 h-3 rounded-full bg-track">
                  <div
                    className={`h-full rounded-full ${row.color}`}
                    style={{ width: `${Math.min((row.spent / row.limit) * 85, 100)}%` }}
                  />
                  <div className="absolute inset-y-[-3px] left-[85%] w-0.5 bg-ink" />
                </div>
              </li>
            ))}
          </ul>
          <p className="mt-4 rounded-xl bg-hint p-3 text-sm">
            <b>Rozrywka: +36 zł ponad limit.</b> Przesuń 40 zł z Transportu, a zmieścisz się w
            budżecie do końca miesiąca.
          </p>
        </figure>
      </main>

      <footer className="py-6 text-sm text-muted">Projekt studentów Politechniki Poznańskiej</footer>
    </div>
  );
}
