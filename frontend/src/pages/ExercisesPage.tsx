import { useState } from "react";
import { CheckCircle2, Dumbbell, Sparkles, Trash2 } from "lucide-react";
import { api, ApiError } from "../api/client";
import type { Exercise, InputMode } from "../api/types";
import Composer from "../components/Composer";
import { Alert, Badge, Button, Card, EmptyState, PageHeader, Spinner, SourceBadge, cx } from "../components/ui";
import { useAuth } from "../lib/auth";
import { formatDate } from "../lib/format";
import { useApi } from "../lib/hooks";

export default function ExercisesPage() {
  const { data, setData, loading, error } = useApi<Exercise[]>("/api/exercises");
  const [generating, setGenerating] = useState(false);
  const [genError, setGenError] = useState<string | null>(null);
  const [openId, setOpenId] = useState<number | null>(null);

  const pending = data?.filter((e) => e.status === "a_faire") ?? [];
  const done = data?.filter((e) => e.status === "termine") ?? [];

  async function generate() {
    setGenerating(true);
    setGenError(null);
    try {
      const created = await api<Exercise[]>("/api/exercises/generate?count=4", { method: "POST" });
      setData((l) => [...created, ...(l ?? [])]);
      setOpenId(created[0]?.id ?? null);
    } catch (e) {
      setGenError(e instanceof ApiError ? e.message : "Génération impossible.");
    } finally {
      setGenerating(false);
    }
  }

  const update = (ex: Exercise) => setData((l) => (l ?? []).map((x) => (x.id === ex.id ? ex : x)));

  return (
    <>
      <PageHeader
        title="Exercices"
        subtitle="Des exercices courts, construits à partir de vos séances, de votre vocabulaire et de vos critères les moins élevés."
        action={<Button onClick={generate} loading={generating}><Sparkles className="size-4" aria-hidden /> Proposer des exercices</Button>}
      />
      {genError && <div className="mb-4"><Alert>{genError}</Alert></div>}
      {loading ? (
        <Spinner />
      ) : error ? (
        <Alert>{error.message}</Alert>
      ) : !data?.length ? (
        <Card>
          <EmptyState icon={<Dumbbell className="size-5" />} title="Aucun exercice" action={<Button size="sm" onClick={generate} loading={generating}>Proposer des exercices</Button>}>
            Les exercices s'appuient sur vos observations de séance. Sans séance, vous recevrez des exercices généraux.
          </EmptyState>
        </Card>
      ) : (
        <div className="space-y-8">
          <section>
            <h2 className="mb-3 text-[15px] font-semibold">À faire ({pending.length})</h2>
            {pending.length ? (
              <div className="space-y-3">
                {pending.map((ex) => (
                  <ExerciseItem key={ex.id} ex={ex} open={openId === ex.id} onToggle={() => setOpenId(openId === ex.id ? null : ex.id)} onUpdate={update} onDelete={() => setData((l) => (l ?? []).filter((x) => x.id !== ex.id))} />
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted">Tout est fait. Demandez de nouveaux exercices quand vous le souhaitez.</p>
            )}
          </section>
          {done.length > 0 && (
            <section>
              <h2 className="mb-3 text-[15px] font-semibold">Terminés ({done.length})</h2>
              <div className="space-y-3">
                {done.map((ex) => (
                  <ExerciseItem key={ex.id} ex={ex} open={openId === ex.id} onToggle={() => setOpenId(openId === ex.id ? null : ex.id)} onUpdate={update} onDelete={() => setData((l) => (l ?? []).filter((x) => x.id !== ex.id))} />
                ))}
              </div>
            </section>
          )}
        </div>
      )}
    </>
  );
}

function ExerciseItem({ ex, open, onToggle, onUpdate, onDelete }: { ex: Exercise; open: boolean; onToggle: () => void; onUpdate: (e: Exercise) => void; onDelete: () => void }) {
  const { status, user } = useAuth();
  const aiAvailable = !!status?.ai.configured && !!user?.ai_consent;
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selfMode, setSelfMode] = useState(!aiAvailable);
  const [rating, setRating] = useState<number | null>(null);

  async function submit(_mode: InputMode) {
    setBusy(true);
    setError(null);
    try {
      const path = selfMode ? `/api/exercises/${ex.id}/self-assess` : `/api/exercises/${ex.id}/answer`;
      onUpdate(await api<Exercise>(path, { method: "POST", body: { answer, self_rating: rating, mode: selfMode ? "self" : "ai" } }));
    } catch (e) {
      if (e instanceof ApiError && (e.code === "ai_unavailable" || e.code === "consent_required")) setSelfMode(true);
      setError(e instanceof ApiError ? e.message : "Envoi impossible.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card as="article" className="p-0">
      <button onClick={onToggle} aria-expanded={open} className="flex w-full items-start gap-3 p-4 text-left sm:p-5">
        <span className={cx("mt-0.5 grid size-8 shrink-0 place-items-center rounded-lg", ex.status === "termine" ? "bg-success-soft text-success" : "bg-accent-soft text-accent")}>
          {ex.status === "termine" ? <CheckCircle2 className="size-4" /> : <Dumbbell className="size-4" />}
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-center gap-2">
            <span className="font-semibold">{ex.title}</span>
            {ex.is_demo && <Badge tone="demo">Fictif</Badge>}
          </span>
          <span className={cx("mt-1 block whitespace-pre-line text-[15px]", !open && "line-clamp-2 text-muted")}>{ex.prompt}</span>
        </span>
      </button>
      {open && (
        <div className="animate-in space-y-4 border-t border-line p-4 sm:p-5">
          {ex.rationale && <p className="text-sm text-muted">Pourquoi cet exercice : {ex.rationale}</p>}
          {ex.status === "a_faire" ? (
            <>
              {!aiAvailable && <Alert tone="info">L'évaluation par l'IA est indisponible (pas de clé d'API ou consentement non donné). Vous pouvez vous auto-évaluer : votre note ne sera pas comptée comme une estimation du coach.</Alert>}
              {aiAvailable && (
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" className="size-4 accent-[var(--accent)]" checked={selfMode} onChange={(e) => setSelfMode(e.target.checked)} />
                  M'auto-évaluer plutôt que demander un retour au coach
                </label>
              )}
              {selfMode && (
                <fieldset>
                  <legend className="mb-2 text-sm font-medium">Votre auto-évaluation</legend>
                  <div className="flex gap-2">
                    {[1, 2, 3, 4, 5].map((n) => (
                      <button key={n} type="button" onClick={() => setRating(n)} aria-pressed={rating === n} className={cx("size-10 rounded-xl border text-sm font-medium", rating === n ? "border-accent bg-accent text-accent-fg" : "border-line hover:bg-surface-2")}>
                        {n}
                      </button>
                    ))}
                  </div>
                </fieldset>
              )}
              {error && <Alert>{error}</Alert>}
              <Composer value={answer} onChange={setAnswer} onSubmit={submit} busy={busy || (selfMode && rating === null)} submitLabel={selfMode ? "Enregistrer ma réponse" : "Envoyer au coach"} placeholder="Votre réponse…" />
              {busy && <p className="text-sm text-muted">Le coach lit votre réponse…</p>}
            </>
          ) : (
            <Result ex={ex} />
          )}
          <div className="flex justify-end">
            <Button
              size="sm"
              variant="ghost"
              onClick={async () => {
                await api(`/api/exercises/${ex.id}`, { method: "DELETE" });
                onDelete();
              }}
            >
              <Trash2 className="size-4" aria-hidden /> Supprimer
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}

function Result({ ex }: { ex: Exercise }) {
  return (
    <div className="space-y-3">
      <div>
        <p className="text-xs font-medium uppercase tracking-wide text-muted">Votre réponse {ex.completed_at && `· ${formatDate(ex.completed_at)}`}</p>
        <p className="mt-1 whitespace-pre-wrap rounded-xl bg-surface-2 px-3.5 py-2.5">{ex.answer}</p>
      </div>
      {ex.feedback ? (
        <div className="space-y-2 rounded-xl border border-line p-4">
          <div className="flex flex-wrap items-center gap-2">
            {ex.feedback_source && <SourceBadge source={ex.feedback_source} />}
            <Badge tone="accent">Estimation : {ex.feedback.score} / 5</Badge>
          </div>
          <p>{ex.feedback.feedback}</p>
          {ex.feedback.strength && <p><span className="font-medium">Point fort : </span>{ex.feedback.strength}</p>}
          <p><span className="font-medium">Piste : </span>{ex.feedback.suggestion}</p>
          {ex.feedback.improved_version && <blockquote className="rounded-xl bg-accent-soft px-3.5 py-2.5">« {ex.feedback.improved_version} »</blockquote>}
        </div>
      ) : (
        <p className="text-sm text-muted">Auto-évaluation : {ex.self_rating} / 5 (non comptée dans la progression).</p>
      )}
    </div>
  );
}
