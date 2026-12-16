"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiError, api, toApiError } from "@/lib/api";
import { Logo } from "./logo";
import { ErrorNote, Field } from "./ui";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const [error, setError] = useState<ApiError>();
  const [busy, setBusy] = useState(false);
  const register = mode === "register";

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError(undefined);
    try {
      await api(`/auth/${mode}`, "POST", body);
      // Pełne przeładowanie czyści z pamięci dane poprzedniego konta.
      window.location.assign(register ? "/budzet" : "/dashboard");
    } catch (caught) {
      setError(toApiError(caught));
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-6 px-5 py-8">
      <Logo />
      <div className="card p-6">
        <h1 className="text-2xl font-extrabold">{register ? "Załóż konto" : "Zaloguj się"}</h1>
        {/* method="post": gdyby JavaScript się nie wczytał, hasło nie trafi do adresu strony. */}
        <form onSubmit={submit} method="post" className="mt-5 space-y-4">
          {error && Object.keys(error.fields).length === 0 && (
            <ErrorNote>{error.message}</ErrorNote>
          )}
          {register && (
            <Field
              label="Imię"
              name="display_name"
              autoComplete="given-name"
              maxLength={60}
              required
              error={error?.fields.display_name}
            />
          )}
          <Field
            label="E-mail"
            name="email"
            type="email"
            autoComplete="email"
            required
            error={error?.fields.email}
          />
          <Field
            label="Hasło"
            name="password"
            type="password"
            autoComplete={register ? "new-password" : "current-password"}
            minLength={register ? 8 : undefined}
            required
            hint={register ? "Co najmniej 8 znaków." : undefined}
            error={error?.fields.password}
          />
          <button type="submit" className="btn-primary w-full" disabled={busy}>
            {register ? "Załóż konto" : "Zaloguj się"}
          </button>
        </form>
      </div>
      <p className="text-center">
        {register ? "Masz już konto? " : "Nie masz konta? "}
        <Link
          href={register ? "/logowanie" : "/rejestracja"}
          className="font-semibold text-brand-dark underline"
        >
          {register ? "Zaloguj się" : "Załóż je za darmo"}
        </Link>
      </p>
    </main>
  );
}
