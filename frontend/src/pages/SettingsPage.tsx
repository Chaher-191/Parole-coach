import { useState, type FormEvent } from "react";
import { Download, Monitor, Moon, ShieldCheck, Sun, Trash2 } from "lucide-react";
import { api, ApiError, downloadExport } from "../api/client";
import type { CorrectionStyle, Level, User } from "../api/types";
import { Alert, Badge, Button, Card, CardTitle, Field, PageHeader, cx, inputClass } from "../components/ui";
import { useAuth, useTheme } from "../lib/auth";
import { CORRECTION, LEVEL } from "../lib/labels";

export default function SettingsPage() {
  const { user, setUser, status, logout } = useAuth();
  const { theme, setTheme } = useTheme();
  const [form, setForm] = useState({
    display_name: user!.display_name,
    main_goal: user!.main_goal ?? "",
    level: user!.level,
    correction_style: user!.correction_style,
  });
  const [retention, setRetention] = useState(user!.retention_days?.toString() ?? "");
  const [saved, setSaved] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [confirm, setConfirm] = useState<"history" | "account" | null>(null);

  async function patch(body: object, key: string, message: string) {
    setBusy(key);
    setError(null);
    setSaved(null);
    try {
      setUser(await api<User>("/api/me", { method: "PATCH", body }));
      setSaved(message);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Enregistrement impossible.");
    } finally {
      setBusy(null);
    }
  }

  function saveProfile(e: FormEvent) {
    e.preventDefault();
    patch(form, "profile", "Profil enregistré.");
  }

  return (
    <div className="space-y-6">
      <PageHeader title="Paramètres" />
      {saved && <Alert tone="info">{saved}</Alert>}
      {error && <Alert>{error}</Alert>}

      <Card>
        <CardTitle>Profil et coach</CardTitle>
        <form onSubmit={saveProfile} className="grid gap-4 sm:grid-cols-2">
          <Field id="s-name" label="Prénom ou pseudonyme"><input id="s-name" className={inputClass} value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} required maxLength={80} /></Field>
          <Field id="s-level" label="Niveau" hint="Le coach adapte son vocabulaire et ses exigences.">
            <select id="s-level" className={inputClass} value={form.level} onChange={(e) => setForm({ ...form, level: e.target.value as Level })}>
              {Object.entries(LEVEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </Field>
          <div className="sm:col-span-2">
            <Field id="s-goal" label="Objectif principal" hint="Par exemple : défendre mes idées en réunion, être plus à l'aise en soirée…">
              <textarea id="s-goal" className={inputClass} rows={2} value={form.main_goal} onChange={(e) => setForm({ ...form, main_goal: e.target.value })} maxLength={500} />
            </Field>
          </div>
          <fieldset className="sm:col-span-2">
            <legend className="mb-2 text-sm font-medium">Corrections pendant la conversation</legend>
            <div className="grid gap-2 sm:grid-cols-3">
              {(Object.keys(CORRECTION) as CorrectionStyle[]).map((k) => (
                <label key={k} className={cx("cursor-pointer rounded-xl border p-3", form.correction_style === k ? "border-accent bg-accent-soft" : "border-line hover:bg-surface-2")}>
                  <input type="radio" name="correction" className="sr-only" checked={form.correction_style === k} onChange={() => setForm({ ...form, correction_style: k })} />
                  <span className="font-medium">{CORRECTION[k].label}</span>
                  <span className="mt-0.5 block text-sm text-muted">{CORRECTION[k].help}</span>
                </label>
              ))}
            </div>
            <p className="mt-2 text-xs text-muted">Dans tous les cas, le bilan de fin de séance présente trois axes prioritaires et un exercice court.</p>
          </fieldset>
          <div className="sm:col-span-2"><Button type="submit" loading={busy === "profile"}>Enregistrer</Button></div>
        </form>
      </Card>

      <Card>
        <CardTitle>Apparence</CardTitle>
        <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Thème">
          {([["light", "Clair", Sun], ["dark", "Sombre", Moon], ["system", "Système", Monitor]] as const).map(([k, label, Icon]) => (
            <button key={k} role="radio" aria-checked={theme === k} onClick={() => setTheme(k)} className={cx("flex items-center gap-2 rounded-xl border px-4 py-2.5 text-sm", theme === k ? "border-accent bg-accent-soft font-medium" : "border-line hover:bg-surface-2")}>
              <Icon className="size-4" aria-hidden /> {label}
            </button>
          ))}
        </div>
      </Card>

      <Card>
        <CardTitle icon={<ShieldCheck className="size-4" />}>Confidentialité et données</CardTitle>
        <div className="space-y-5">
          <div>
            <p className="flex flex-wrap items-center gap-2 font-medium">
              Fournisseur d'IA
              {status?.ai.configured ? <Badge tone="success">{status.ai.provider} · {status.ai.model}</Badge> : <Badge tone="warning">Non configuré</Badge>}
            </p>
            <p className="mt-2 text-sm font-medium">Données transmises au fournisseur</p>
            <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">{status?.privacy.sent_to_ai_provider.map((s) => <li key={s}>{s}</li>)}</ul>
            <p className="mt-2 text-sm font-medium">Jamais transmises</p>
            <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">{status?.privacy.never_sent.map((s) => <li key={s}>{s}</li>)}</ul>
            <p className="mt-2 text-sm text-muted">{status?.privacy.dictation_note}</p>
            <label className="mt-3 flex items-start gap-2 text-sm">
              <input type="checkbox" className="mt-0.5 size-4 accent-[var(--accent)]" checked={user!.ai_consent} onChange={(e) => patch({ ai_consent: e.target.checked }, "consent", e.target.checked ? "Accord enregistré." : "Accord retiré : le coach IA ne recevra plus vos messages.")} />
              J'accepte que mes messages soient transmis au fournisseur d'IA pour obtenir les réponses et analyses du coach.
            </label>
          </div>

          <div className="border-t border-line pt-5">
            <p className="font-medium">Conservation des séances</p>
            <p className="mt-1 text-sm text-muted">Les séances plus anciennes que la durée choisie sont supprimées automatiquement (au démarrage du serveur). Laissez vide pour les conserver.</p>
            <form
              className="mt-3 flex flex-wrap items-end gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                patch(retention ? { retention_days: Number(retention) } : { clear_retention: true }, "retention", "Règle de conservation enregistrée.");
              }}
            >
              <Field id="s-ret" label="Durée (jours)">
                <input id="s-ret" type="number" min={1} max={3650} className={inputClass + " w-36"} value={retention} onChange={(e) => setRetention(e.target.value)} placeholder="illimitée" />
              </Field>
              <Button type="submit" variant="secondary" loading={busy === "retention"}>Appliquer</Button>
            </form>
          </div>

          <div className="flex flex-wrap gap-2 border-t border-line pt-5">
            <Button variant="secondary" loading={busy === "export"} onClick={async () => { setBusy("export"); try { await downloadExport(); } catch (e) { setError(e instanceof ApiError ? e.message : "Export impossible."); } finally { setBusy(null); } }}>
              <Download className="size-4" aria-hidden /> Exporter mes données (JSON)
            </Button>
            <Button variant="danger" onClick={() => setConfirm("history")}><Trash2 className="size-4" aria-hidden /> Supprimer l'historique</Button>
            <Button variant="danger" onClick={() => setConfirm("account")}><Trash2 className="size-4" aria-hidden /> Supprimer mon compte</Button>
          </div>

          {confirm && (
            <Alert
              title={confirm === "history" ? "Supprimer tout l'historique des séances ?" : "Supprimer définitivement votre compte ?"}
              action={
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    variant="danger"
                    loading={busy === "delete"}
                    onClick={async () => {
                      setBusy("delete");
                      try {
                        if (confirm === "history") {
                          await api("/api/sessions", { method: "DELETE" });
                          setSaved("Historique supprimé.");
                        } else {
                          await api("/api/account", { method: "DELETE" });
                          logout();
                        }
                        setConfirm(null);
                      } catch (e) {
                        setError(e instanceof ApiError ? e.message : "Suppression impossible.");
                      } finally {
                        setBusy(null);
                      }
                    }}
                  >
                    Confirmer
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setConfirm(null)}>Annuler</Button>
                </div>
              }
            >
              {confirm === "history"
                ? "Séances, messages, analyses et estimations seront effacés. Le carnet de vocabulaire est conservé."
                : "Toutes vos données (séances, vocabulaire, exercices, progression) seront effacées. Cette action est irréversible."}
            </Alert>
          )}
        </div>
      </Card>
    </div>
  );
}
