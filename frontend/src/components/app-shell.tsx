"use client";

import { BarChart3, LayoutDashboard, Lightbulb, LogOut, PieChart, Plus, Receipt } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect } from "react";
import { api, useApi } from "@/lib/api";
import type { User } from "@/lib/types";
import { ChatWidget } from "./chat-widget";
import { ExpenseDialogProvider, useExpenseDialog } from "./expense-dialog";
import { Logo } from "./logo";
import { Pending } from "./ui";

const LINKS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/budzet", label: "Budżet", icon: PieChart },
  { href: "/wydatki", label: "Wydatki", icon: Receipt },
  { href: "/wskazowki", label: "Wskazówki", icon: Lightbulb },
  { href: "/raport", label: "Raport", icon: BarChart3 },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { data: user, error, mutate } = useApi<User>("/auth/me");
  const loggedOut = error?.status === 401;

  useEffect(() => {
    if (loggedOut) window.location.replace("/logowanie");
  }, [loggedOut]);

  if (!user || loggedOut) {
    return (
      <main className="mx-auto max-w-md px-5">
        <Pending error={loggedOut ? undefined : error} retry={() => mutate()} />
      </main>
    );
  }
  return (
    <ExpenseDialogProvider>
      <Header user={user} />
      <main className="mx-auto max-w-6xl px-4 pt-6 pb-40 md:pb-28">{children}</main>
      <MobileNav />
      <ChatWidget />
    </ExpenseDialogProvider>
  );
}

function Header({ user }: { user: User }) {
  const pathname = usePathname();
  const { open } = useExpenseDialog();

  async function logout() {
    await api("/auth/logout", "POST").catch(() => undefined);
    // Pełne przeładowanie czyści z pamięci dane konta.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign("/");
  }

  return (
    <header className="border-b border-line bg-white">
      <div className="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3">
        <Logo href="/dashboard" />
        <nav aria-label="Główna" className="ml-4 hidden gap-1 md:flex">
          {LINKS.map(({ href, label }) => (
            <Link
              key={href}
              href={href}
              aria-current={pathname === href ? "page" : undefined}
              className="rounded-lg px-3 py-2 font-medium text-muted hover:text-ink aria-[current]:bg-brand-soft aria-[current]:text-ink"
            >
              {label}
            </Link>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-2">
          <button type="button" className="btn-primary hidden md:inline-flex" onClick={() => open()}>
            <Plus className="size-5" aria-hidden /> Dodaj wydatek
          </button>
          <button
            type="button"
            className="btn px-3 text-muted hover:text-ink"
            onClick={logout}
            title={`Wyloguj: ${user.display_name}`}
          >
            <LogOut className="size-5" aria-hidden />
            <span className="sr-only">Wyloguj</span>
          </button>
        </div>
      </div>
    </header>
  );
}

function MobileNav() {
  const pathname = usePathname();
  const { open } = useExpenseDialog();
  return (
    <nav
      aria-label="Główna (telefon)"
      className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-white pb-[env(safe-area-inset-bottom)] md:hidden"
    >
      <button
        type="button"
        onClick={() => open()}
        className="btn-primary absolute -top-14 right-4 rounded-full shadow-lg"
      >
        <Plus className="size-5" aria-hidden /> Wydatek
      </button>
      <ul className="grid grid-cols-5">
        {LINKS.map(({ href, label, icon: Icon }) => (
          <li key={href}>
            <Link
              href={href}
              aria-current={pathname === href ? "page" : undefined}
              className="flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium text-muted aria-[current]:text-brand-dark"
            >
              <Icon className="size-5" aria-hidden />
              {label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
