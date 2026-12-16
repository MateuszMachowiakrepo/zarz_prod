import useSWR, { mutate } from "swr";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
  }
}

function csrfToken(): string {
  return document.cookie.match(/(?:^|; )csrf_access_token=([^;]+)/)?.[1] ?? "";
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: {
        ...(body !== undefined && { "Content-Type": "application/json" }),
        ...(method !== "GET" && { "X-CSRF-TOKEN": csrfToken() }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "network", "Brak połączenia. Sprawdź internet i spróbuj ponownie.");
  }
  if (response.status === 204) return undefined as T;

  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    throw new ApiError(
      response.status,
      data?.error?.code ?? "unknown",
      data?.error?.message ?? "Serwer nie odpowiada. Spróbuj ponownie za chwilę.",
      data?.error?.fields,
    );
  }
  return data as T;
}

/** Dane z API. Przy zmianie adresu zostaje poprzedni widok, żeby układ nie skakał. */
export function useApi<T>(path: string | null) {
  return useSWR<T, ApiError>(path, (key: string) => api<T>(key), {
    keepPreviousData: true,
    shouldRetryOnError: false,
  });
}

/** Po każdym zapisie odświeża wszystkie widoczne dane: wykresy, listy i wskazówki. */
export function refreshAll() {
  return mutate(() => true);
}

export function toApiError(error: unknown): ApiError {
  return error instanceof ApiError
    ? error
    : new ApiError(0, "unknown", "Coś poszło nie tak. Spróbuj ponownie.");
}
