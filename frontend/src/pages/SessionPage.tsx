import { useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, BookOpen, CheckCircle2, Dumbbell, Mic, RefreshCw, Target, Trash2 } from "lucide-react";
import { api, ApiError } from "../api/client";
import type { SessionDetail } from "../api/types";
import ObservationCard from "../components/ObservationCard";
import { Alert, Badge, Button, Card, CardTitle, EmptyState, Spinner, cx } from "../components/ui";
import { formatDate, formatDuration, formatTime } from "../lib/format";
import { useApi } from "../lib/hooks";
import { EXERCISE_TYPE, POSITIVE_TYPES, VOCAB_STATUS } from "../lib/labels";

export default function SessionPage() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { data, setData, error, loading } = useApi<SessionDetail>(`/api/sessions/${id}`);
  const [tab, setTab] = useState<"bilan" | "transcription">("bilan");
  const [busy, setBusy] = useState<"delete" | "reanalyze" | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  if (loading) return <Spinner label="Chargement de la séance…" />;
  if (error || !data) return <Alert>{error?.message ?? "Séance introuvable."}</Alert>;

  const improvements = data.observations.filter((o) => !POSITIVE_TYPES.includes(o.type));
  const positives = data.observations.filter((o) => POSITIVE_TYPES.includes(o.type));

  async function remove() {
    setBusy("delete");
    try {
      await api(`/api/sessions/${data!.id}`, { method: "DELETE" });
      navigate("/historique");
    } catch (e) {
      setActionError(e instanceof ApiError ? e.message : "Suppression impossible.");
      setBusy(null);
    }
  }
  async function reanalyze() {
    setBusy("reanalyze");
    setActionError(null);
    try {
      setData(await api<SessionDetail>(`/api/sessions/${data!.id}/reanalyze`, { method: "POST" }));
    } catch (e) {
      setActionError(e instanceof ApiError ? e.message : "Analyse impossible.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <Link to="/historique" className="inline-flex items-center gap-1 text-sm text-muted hover:text-ink">
          <ArrowLeft className="size-4" aria-hidden /> Historique
        </Link>
        <div className="mt-2 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            {params.get("bilan") && <p className="mb-1 flex items-center gap-1.5 text-sm font-medium text-success"><CheckCircle2 className="size-4" aria-hidden /> Séance terminée — voici votre bilan</p>}
            <h1 className="text-2xl font-semibold tracking-tight">{data.topic_title}</h1>
            <p className="mt-1 text-sm text-muted">
              {formatDate(data.started_at)} à {formatTime(data.started_at)} · {formatDuration(data.active_seconds)} de temps actif · {data.message_count} messages
            </p>
          </div>
          <div className="flex gap-2">
            {data.status === "ended" && data.analysis_status !== "complete" && !data.is_demo && (
              <Button size="sm" variant="secondary" onClick={reanalyze} loading={busy === "reanalyze"}>
                <RefreshCw className="size-4" aria-hidden /> Relancer l'analyse
              </Button>
            )}
            <Button size="sm" variant="danger" onClick={() => setConfirmDelete(true)}>
              <Trash2 className="size-4" aria-hidden /> Supprimer
            </Button>
          </div>
        </div>
      </div>

      {confirmDelete && (
        <Alert
          title="Supprimer définitivement cette séance ?"
          action={
            <div className="flex gap-2">
              <Button size="sm" variant="danger" onClick={remove} loading={busy === "delete"}>Supprimer</Button>
              <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(false)}>Annuler</Button>
            </div>
          }
        >
          Les messages, l'analyse et les estimations de cette séance seront effacés. Les mots ajoutés à votre carnet sont conservés.
        </Alert>
      )}
      {actionError && <Alert>{actionError}</Alert>}
      {data.analysis_note && <Alert tone={data.is_demo ? "demo" : "warning"}>{data.analysis_note}</Alert>}

      <div className="flex gap-1 rounded-xl bg-surface-2 p-1" role="tablist" aria-label="Contenu de la séance">
        {(["bilan", "transcription"] as const).map((t) => (
          <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)} className={cx("flex-1 rounded-lg py-2 text-sm sm:flex-none sm:px-5", tab === t ? "bg-surface font-medium shadow-card" : "text-muted")}>
            {t === "bilan" ? "Bilan pédagogique" : "Transcription"}
          </button>
        ))}
      </div>

      {tab === "transcription" ? (
        <Card>
          <ol className="space-y-4">
            {data.messages.map((m) => (
              <li key={m.id}>
                <p className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-muted">
                  {m.role === "user" ? "Vous" : "Coach"} · {formatTime(m.created_at)}
                  {m.input_mode === "dictee" && <span className="inline-flex items-center gap-1 normal-case"><Mic className="size-3" aria-hidden /> dicté</span>}
                  {m.source === "demo" && <Badge tone="demo">fictif</Badge>}
                </p>
                <p className="mt-1 whitespace-pre-wrap">{m.content}</p>
              </li>
            ))}
          </ol>
        </Card>
      ) : data.status === "active" ? (
        <Card>
          <EmptyState icon={<Target className="size-5" />} title="Séance en cours" action={<Link to="/coach"><Button size="sm">Reprendre</Button></Link>}>
            Le bilan sera disponible une fois la séance terminée.
          </EmptyState>
        </Card>
      ) : (
        <>
          <Card>
            <CardTitle>Synthèse</CardTitle>
            <p>{data.summary}</p>
            {data.text_stats && (
              <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-line pt-4 text-sm sm:grid-cols-4">
                <div><dt className="text-muted">Interventions</dt><dd className="font-semibold tabular-nums">{data.text_stats.user_messages}</dd></div>
                <div><dt className="text-muted">Mots</dt><dd className="font-semibold tabular-nums">{data.text_stats.total_words}</dd></div>
                <div><dt className="text-muted">Mots / intervention</dt><dd className="font-semibold tabular-nums">{data.text_stats.avg_words_per_message.toString().replace(".", ",")}</dd></div>
                <div><dt className="text-muted">Variété lexicale</dt><dd className="font-semibold tabular-nums">{data.text_stats.lexical_variety === null ? "—" : `${Math.round(data.text_stats.lexical_variety * 100)} %`}</dd></div>
              </dl>
            )}
            {data.text_stats && <p className="mt-2 text-xs text-muted">Indicateurs calculés sur le texte uniquement. {data.text_stats.notes.join(" ")}</p>}
          </Card>

          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardTitle icon={<CheckCircle2 className="size-4" />}>Points forts</CardTitle>
              {data.strengths.length ? (
                <ul className="list-disc space-y-1.5 pl-5">{data.strengths.map((s) => <li key={s}>{s}</li>)}</ul>
              ) : (
                <p className="text-sm text-muted">Aucun point fort relevé automatiquement{data.analysis_status === "heuristic_only" ? " (l'analyse IA n'a pas été réalisée)" : ""}.</p>
              )}
            </Card>
            <Card>
              <CardTitle icon={<Target className="size-4" />}>Trois axes prioritaires</CardTitle>
              {data.improvements.length ? (
                <ol className="list-decimal space-y-1.5 pl-5">{data.improvements.map((s) => <li key={s}>{s}</li>)}</ol>
              ) : (
                <p className="text-sm text-muted">Aucun axe d'amélioration identifié.</p>
              )}
            </Card>
          </div>

          {data.follow_up_exercise && (
            <Card className="border-accent/40 bg-accent-soft">
              <CardTitle icon={<Dumbbell className="size-4" />}>Exercice court pour réutiliser vos nouvelles formulations</CardTitle>
              <p>{data.follow_up_exercise}</p>
              <Link to="/exercices" className="mt-3 inline-block text-sm font-medium text-accent hover:underline">Aller aux exercices →</Link>
            </Card>
          )}

          <section>
            <h2 className="mb-3 text-[15px] font-semibold">Observations et reformulations</h2>
            {improvements.length ? (
              <div className="grid gap-3 lg:grid-cols-2">
                {improvements.map((o) => <ObservationCard key={o.id} obs={o} onChange={(u) => setData({ ...data, observations: data.observations.map((x) => (x.id === u.id ? u : x)) })} />)}
              </div>
            ) : (
              <Card><p className="text-sm text-muted">Aucune observation pour cette séance.</p></Card>
            )}
          </section>

          {positives.length > 0 && (
            <section>
              <h2 className="mb-3 text-[15px] font-semibold">À conserver</h2>
              <div className="grid gap-3 lg:grid-cols-2">{positives.map((o) => <ObservationCard key={o.id} obs={o} />)}</div>
            </section>
          )}

          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardTitle icon={<BookOpen className="size-4" />}>Vocabulaire découvert</CardTitle>
              {data.vocabulary.length ? (
                <ul className="divide-y divide-line">
                  {data.vocabulary.map((v) => (
                    <li key={v.id} className="flex items-center justify-between gap-3 py-2">
                      <span><span className="text-muted">{v.term}</span> → <span className="font-medium">{v.alternative}</span></span>
                      <Badge>{VOCAB_STATUS[v.status]}</Badge>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">Aucun mot ajouté au carnet pour cette séance.</p>
              )}
            </Card>
            <Card>
              <CardTitle icon={<Dumbbell className="size-4" />}>Exercices recommandés</CardTitle>
              {data.recommended_exercises.length ? (
                <ul className="space-y-2">
                  {data.recommended_exercises.map((e, i) => (
                    <li key={i}><Badge>{EXERCISE_TYPE[e.type] ?? e.type}</Badge><p className="mt-1 text-sm">{e.instruction}</p></li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">Générez des exercices adaptés depuis la page Exercices.</p>
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
