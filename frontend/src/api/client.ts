/** Client HTTP minimal. Aucune clé d'IA ne transite par le navigateur :
 *  seul le jeton de session de l'utilisateur est envoyé au backend. */

const TOKEN_KEY = "parole.token";
const BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public code?: string,
  ) {
    super(message);
  }
}

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* stockage indisponible : la session durera le temps de l'onglet */
  }
}

type Listener = () => void;
const unauthorizedListeners = new Set<Listener>();
export function onUnauthorized(fn: Listener): () => void {
  unauthorizedListeners.add(fn);
  return () => unauthorizedListeners.delete(fn);
}

function messageFrom(status: number, body: unknown): { message: string; code?: string } {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return { message: detail };
  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    const d = detail as { message?: string; code?: string };
    return { message: d.message ?? "Erreur inattendue.", code: d.code };
  }
  if (Array.isArray(detail)) {
    return { message: "Certaines informations saisies sont invalides. Vérifiez le formulaire.", code: "validation" };
  }
  if (status >= 500) return { message: "Le serveur rencontre un problème. Réessayez plus tard." };
  return { message: "La requête n'a pas abouti." };
}

export async function api<T>(path: string, options: { method?: string; body?: unknown; signal?: AbortSignal } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body !== undefined) headers["Content-Type"] = "application/json";

  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      method: options.method ?? "GET",
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: options.signal,
    });
  } catch (e) {
    if ((e as Error).name === "AbortError") throw e;
    throw new ApiError(0, "Impossible de joindre le serveur. Vérifiez que le backend est démarré.", "network");
  }

  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && token) {
      setToken(null);
      unauthorizedListeners.forEach((fn) => fn());
    }
    const { message, code } = messageFrom(res.status, body);
    throw new ApiError(res.status, message, code);
  }
  return body as T;
}

export async function downloadExport(): Promise<void> {
  const data = await api<unknown>("/api/account/export");
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "mes-donnees-coach.json";
  a.click();
  URL.revokeObjectURL(url);
}
