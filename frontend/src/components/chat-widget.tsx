"use client";

import { MessageCircle, Send, Trash2, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api, toApiError, useApi } from "@/lib/api";
import type { ChatMessage } from "@/lib/types";
import { ErrorNote, Pending } from "./ui";

const SUGGESTIONS = [
  "Jak zacząć odkładać pieniądze?",
  "Czym jest poduszka finansowa?",
  "Czym różni się lokata od obligacji?",
];

export function ChatWidget() {
  const [open, setOpen] = useState(false);
  return open ? (
    <ChatPanel onClose={() => setOpen(false)} />
  ) : (
    <button
      type="button"
      onClick={() => setOpen(true)}
      className="btn fixed bottom-[calc(4.3rem+env(safe-area-inset-bottom))] left-4 z-20 rounded-full bg-ink text-white shadow-lg hover:bg-brand-dark md:right-6 md:bottom-6 md:left-auto"
    >
      <MessageCircle className="size-5" aria-hidden /> Zapytaj o finanse
    </button>
  );
}

function ChatPanel({ onClose }: { onClose: () => void }) {
  const { data: messages, error: loadError, mutate } = useApi<ChatMessage[]>("/chat/messages");
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState<string | null>(null);
  const [error, setError] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);

  // Klamry są potrzebne: nowe przeglądarki zwracają ze scrollIntoView Promise,
  // a React potraktowałby go jako funkcję sprzątającą.
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages, pending, error]);
  useEffect(() => {
    input.current?.focus();
  }, []);

  async function send(text: string) {
    const message = text.trim();
    if (!message || pending) return;
    setPending(message);
    setDraft("");
    setError("");
    try {
      const added = await api<ChatMessage[]>("/chat/messages", "POST", { message });
      await mutate((current = []) => [...current, ...added], { revalidate: false });
    } catch (caught) {
      setError(toApiError(caught).message);
      setDraft(message);
    }
    setPending(null);
  }

  async function clear() {
    if (!window.confirm("Usunąć całą rozmowę?")) return;
    try {
      await api("/chat/messages", "DELETE");
      await mutate([], { revalidate: false });
      setError("");
    } catch (caught) {
      setError(toApiError(caught).message);
    }
  }

  return (
    <section
      aria-label="Chatbot finansowy"
      onKeyDown={(event) => event.key === "Escape" && onClose()}
      className="fixed inset-0 z-30 flex flex-col bg-white shadow-2xl md:inset-auto md:right-6 md:bottom-6 md:h-[min(38rem,calc(100dvh-3rem))] md:w-96 md:rounded-2xl md:border md:border-line"
    >
      <header className="flex items-center gap-1 border-b border-line py-2 pr-2 pl-4">
        <h2 className="mr-auto font-bold">Asystent finansowy</h2>
        {messages && messages.length > 0 && (
          <button type="button" className="btn px-2 text-muted" onClick={clear} aria-label="Usuń rozmowę">
            <Trash2 className="size-5" aria-hidden />
          </button>
        )}
        <button type="button" className="btn px-2" onClick={onClose} aria-label="Zamknij czat">
          <X aria-hidden />
        </button>
      </header>

      <div className="flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
        {!messages && <Pending error={loadError} retry={() => mutate()} />}
        {messages?.length === 0 && !pending && (
          <div className="space-y-2">
            <p>Zapytaj o budżet, oszczędzanie albo podstawy inwestowania.</p>
            {SUGGESTIONS.map((text) => (
              <button
                key={text}
                type="button"
                className="btn-secondary w-full justify-start text-left font-medium"
                onClick={() => send(text)}
              >
                {text}
              </button>
            ))}
          </div>
        )}
        {messages?.map((message) => (
          <Bubble key={message.id} role={message.role}>
            {message.content}
          </Bubble>
        ))}
        {pending && (
          <>
            <Bubble role="user">{pending}</Bubble>
            <p className="text-muted">Piszę odpowiedź…</p>
          </>
        )}
        {error && <ErrorNote>{error}</ErrorNote>}
        <div ref={end} />
      </div>

      <form
        className="border-t border-line p-3"
        onSubmit={(event) => {
          event.preventDefault();
          send(draft);
        }}
      >
        <div className="flex items-end gap-2">
          <label htmlFor="chat-input" className="sr-only">
            Twoje pytanie
          </label>
          <textarea
            id="chat-input"
            ref={input}
            rows={2}
            maxLength={1000}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                send(draft);
              }
            }}
            placeholder="Napisz pytanie"
            className="field resize-none py-2"
          />
          <button
            type="submit"
            className="btn-primary px-3"
            disabled={pending !== null || !draft.trim()}
            aria-label="Wyślij"
          >
            <Send className="size-5" aria-hidden />
          </button>
        </div>
        <p className="mt-2 text-xs text-muted">
          Odpowiada AI i może się mylić. To ogólne informacje, a nie rekomendacja inwestycyjna. Nie
          podawaj danych osobowych.
        </p>
      </form>
    </section>
  );
}

function Bubble({ role, children }: { role: ChatMessage["role"]; children: string }) {
  return (
    <p
      className={`w-fit max-w-[85%] rounded-2xl px-4 py-2 break-words whitespace-pre-wrap ${
        role === "user" ? "ml-auto bg-ink text-white" : "bg-paper"
      }`}
    >
      <span className="sr-only">{role === "user" ? "Ty: " : "Asystent: "}</span>
      {children}
    </p>
  );
}
