import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError, setToken } from "../api/client";

function mockFetch(status: number, body: unknown) {
  vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } })));
}

afterEach(() => {
  vi.unstubAllGlobals();
  setToken(null);
});

describe("client API", () => {
  it("transmet le jeton et renvoie le JSON", async () => {
    setToken("abc");
    mockFetch(200, { ok: true });
    await expect(api("/api/x")).resolves.toEqual({ ok: true });
    const init = (fetch as unknown as { mock: { calls: [string, RequestInit][] } }).mock.calls[0][1];
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer abc");
  });

  it("expose le code d'erreur explicite quand l'IA n'est pas configurée", async () => {
    mockFetch(503, { detail: { code: "ai_unavailable", message: "Aucune clé d'API" } });
    const err = await api<unknown>("/api/sessions", { method: "POST", body: {} }).catch((e: ApiError) => e) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("ai_unavailable");
    expect(err.message).toContain("clé");
  });

  it("traduit les erreurs de validation en message lisible", async () => {
    mockFetch(422, { detail: [{ loc: ["body", "email"], msg: "invalid" }] });
    const err = await api<unknown>("/api/auth/register", { method: "POST", body: {} }).catch((e: ApiError) => e) as ApiError;
    expect(err.code).toBe("validation");
  });

  it("efface le jeton sur une réponse 401", async () => {
    setToken("expire");
    mockFetch(401, { detail: "Authentification requise." });
    await api("/api/me").catch(() => undefined);
    expect(localStorage.getItem("parole.token")).toBeNull();
  });
});
