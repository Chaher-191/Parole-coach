import { useState, type FormEvent } from "react";
import { FlaskConical, MessagesSquare, Mic, Sparkles } from "lucide-react";
import { api, ApiError } from "../api/client";
import { Alert, Button, Field, inputClass } from "../components/ui";
import { useAuth } from "../lib/auth";

export default function AuthPage() {
  const { login, status } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"form" | "demo" | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy("form");
    try {
      const path = mode === "login" ? "/api/auth/login" : "/api/auth/register";
      const body = mode === "login" ? { email, password } : { email, password, display_name: name };
      const { access_token } = await api<{ access_token: string }>(path, { method: "POST", body });
      await login(access_token);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Erreur inattendue.");
    } finally {
      setBusy(null);
    }
  }

  async function demo() {
    setError(null);
    setBusy("demo");
    try {
      const { access_token } = await api<{ access_token: string }>("/api/auth/demo", { method: "POST" });
      await login(access_token);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Erreur inattendue.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <section className="hidden flex-col justify-between bg-accent p-12 text-accent-fg lg:flex">
        <div className="flex items-center gap-2.5">
          <img src="/favicon.svg" alt="" className="size-9 rounded-lg ring-2 ring-white/30" />
          <span className="text-lg font-semibold">Parole</span>
        </div>
        <div className="max-w-md">
          <h1 className="text-4xl font-semibold leading-tight">Mieux penser, mieux expliquer, mieux argumenter.</h1>
          <p className="mt-4 text-lg opacity-90">Un interlocuteur qui vous écoute, vous fait approfondir vos idées et vous aide à trouver les mots justes.</p>
          <ul className="mt-8 space-y-3 opacity-95">
            <li className="flex gap-3"><MessagesSquare className="size-5 shrink-0" aria-hidden /> Des conversations authentiques, sans interruptions inutiles</li>
            <li className="flex gap-3"><Sparkles className="size-5 shrink-0" aria-hidden /> Des reformulations expliquées, à retrouver dans votre carnet</li>
            <li className="flex gap-3"><Mic className="size-5 shrink-0" aria-hidden /> La dictée vocale quand votre navigateur la prend en charge</li>
          </ul>
        </div>
        <p className="text-sm opacity-75">Vos conversations restent les vôtres : export et suppression à tout moment.</p>
      </section>

      <section className="flex items-center justify-center px-4 py-10">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2.5 lg:hidden">
            <img src="/favicon.svg" alt="" className="size-9" />
            <span className="text-lg font-semibold">Parole</span>
          </div>
          <h2 className="text-2xl font-semibold">{mode === "login" ? "Bon retour" : "Créer un compte"}</h2>
          <p className="mt-1 text-muted">{mode === "login" ? "Connectez-vous pour reprendre vos séances." : "Quelques secondes suffisent."}</p>

          <form onSubmit={submit} className="mt-6 flex flex-col gap-4">
            {mode === "register" && (
              <Field id="name" label="Prénom ou pseudonyme">
                <input id="name" className={inputClass} value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} autoComplete="nickname" />
              </Field>
            )}
            <Field id="email" label="Adresse e-mail">
              <input id="email" type="email" className={inputClass} value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
            </Field>
            <Field id="password" label="Mot de passe" hint={mode === "register" ? "10 caractères minimum." : undefined}>
              <input
                id="password"
                type="password"
                className={inputClass}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={mode === "register" ? 10 : 1}
                autoComplete={mode === "login" ? "current-password" : "new-password"}
              />
            </Field>
            {error && <Alert>{error}</Alert>}
            <Button type="submit" loading={busy === "form"}>
              {mode === "login" ? "Se connecter" : "Créer mon compte"}
            </Button>
          </form>

          <p className="mt-4 text-center text-sm text-muted">
            {mode === "login" ? "Pas encore de compte ?" : "Déjà inscrit ?"}{" "}
            <button className="font-medium text-accent hover:underline" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(null); }}>
              {mode === "login" ? "Créer un compte" : "Se connecter"}
            </button>
          </p>

          {status?.demo_enabled !== false && (
            <div className="mt-8 rounded-2xl border border-dashed border-line p-4">
              <p className="flex items-center gap-2 font-medium"><FlaskConical className="size-4 text-demo" aria-hidden /> Découvrir sans compte</p>
              <p className="mt-1 text-sm text-muted">Un compte temporaire avec des séances et analyses <strong>fictives</strong>, séparé des données réelles.</p>
              <Button variant="secondary" className="mt-3 w-full" onClick={demo} loading={busy === "demo"}>
                Essayer le mode démonstration
              </Button>
            </div>
          )}

          {status && !status.ai.configured && (
            <p className="mt-4 text-xs text-muted">
              Note : aucune clé d'API d'IA n'est configurée sur ce serveur. Le coach IA est indisponible ; le mode démonstration utilise des réponses pré-écrites.
            </p>
          )}
        </div>
      </section>
    </div>
  );
}
