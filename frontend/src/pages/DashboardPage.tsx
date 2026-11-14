import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, BookOpen, Eye, Gauge, MessagesSquare, Target } from "lucide-react";
import type { Dashboard } from "../api/types";
import { ActivityChart } from "../components/Charts";
import ObservationCard from "../components/ObservationCard";
import { Alert, Badge, Button, Card, CardTitle, EmptyState, Skeleton, Stat, cx } from "../components/ui";
import { formatMinutes, formatScore } from "../lib/format";
import { useApi } from "../lib/hooks";
import { VOCAB_STATUS } from "../lib/labels";

function greeting(): string {
  const h = new Date().getHours();
  return h < 5 ? "Bonsoir" : h < 18 ? "Bonjour" : "Bonsoir";
}

export default function DashboardPage() {
  const { data, error, loading, reload } = useApi<Dashboard>("/api/dashboard");
  const [metric, setMetric] = useState<"sessions" | "minutes">("sessions");

  if (loading && !data)
    return (
      <div className="space-y-4" aria-busy="true">
        <Skeleton className="h-16 w-2/3" />
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-24" />)}</div>
        <Skeleton className="h-64" />
      </div>
    );
  if (error || !data) return <Alert action={<Button size="sm" variant="secondary" onClick={reload}>Réessayer</Button>}>{error?.message ?? "Impossible de charger le tableau de bord."}</Alert>;

  const hasActivity = data.session_count > 0;
  const assessed = data.skills.filter((s) => s.recent_avg !== null);
  const vocabTotal = Object.values(data.vocabulary).reduce((a, b) => a + b, 0);

  return (
    <div className="space-y-6">
      <section className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight sm:text-[28px]">
            {greeting()}, {data.display_name}
          </h1>
          {data.main_goal ? (
            <p className="mt-1 flex items-start gap-2 text-muted">
              <Target className="mt-1 size-4 shrink-0" aria-hidden /> <span>Objectif : {data.main_goal}</span>
            </p>
          ) : (
            <p className="mt-1 text-muted">
              Définissez votre objectif principal dans les <Link to="/parametres" className="text-accent hover:underline">paramètres</Link> pour orienter le coach.
            </p>
          )}
        </div>
        <Link to="/coach">
          <Button className="w-full sm:w-auto">
            <MessagesSquare className="size-4" aria-hidden /> {data.active_session_id ? "Reprendre la conversation" : "Commencer une conversation"}
          </Button>
        </Link>
      </section>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Séances terminées" value={data.session_count} />
        <Stat label="Temps d'entraînement" value={formatMinutes(data.total_minutes)} hint="Temps actif estimé" />
        <Stat label="Mots au carnet" value={vocabTotal} hint={`${data.vocabulary.maitrise} maîtrisé(s)`} />
        <Stat label="Exercices à faire" value={data.pending_exercises} />
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <CardTitle
            icon={<Gauge className="size-4" />}
            action={
              hasActivity && (
                <div className="flex rounded-lg bg-surface-2 p-0.5 text-sm" role="group" aria-label="Indicateur affiché">
                  {(["sessions", "minutes"] as const).map((m) => (
                    <button key={m} onClick={() => setMetric(m)} aria-pressed={metric === m} className={cx("rounded-md px-2.5 py-1", metric === m ? "bg-surface font-medium shadow-card" : "text-muted")}>
                      {m === "sessions" ? "Séances" : "Minutes"}
                    </button>
                  ))}
                </div>
              )
            }
          >
            Activité des 8 dernières semaines
          </CardTitle>
          {hasActivity ? (
            <ActivityChart data={data.activity} metric={metric} />
          ) : (
            <EmptyState icon={<Gauge className="size-5" />} title="Pas encore d'activité">
              Le graphique se remplira avec vos vraies séances : aucune statistique n'est affichée avant.
            </EmptyState>
          )}
        </Card>

        <Card className="lg:col-span-2">
          <CardTitle icon={<Eye className="size-4" />}>Compétences travaillées</CardTitle>
          {assessed.length ? (
            <ul className="space-y-3">
              {data.skills.map((s) => (
                <li key={s.key}>
                  <div className="flex justify-between text-sm">
                    <span>{s.label}</span>
                    <span className="tabular-nums text-muted">{s.recent_avg === null ? "pas encore évalué" : `${formatScore(s.recent_avg)} / 5`}</span>
                  </div>
                  <div className="mt-1 h-2 rounded-full bg-surface-2" aria-hidden>
                    {s.recent_avg !== null && <div className="h-2 rounded-full bg-accent" style={{ width: `${(s.recent_avg / 5) * 100}%` }} />}
                  </div>
                </li>
              ))}
              <li className="pt-1 text-xs text-muted">Moyenne des 3 dernières estimations pédagogiques — pas une mesure scientifique.</li>
            </ul>
          ) : (
            <EmptyState icon={<Eye className="size-5" />} title="Aucune estimation">
              Les estimations apparaissent après l'analyse IA d'une séance.
            </EmptyState>
          )}
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <section className="lg:col-span-3">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-[15px] font-semibold">Dernières observations du coach</h2>
            <Link to="/historique" className="flex items-center gap-1 text-sm text-accent hover:underline">
              Historique <ArrowRight className="size-3.5" aria-hidden />
            </Link>
          </div>
          {data.latest_observations.length ? (
            <div className="space-y-3">
              {data.latest_observations.slice(0, 2).map((o) => <ObservationCard key={o.id} obs={o} onChange={reload} />)}
            </div>
          ) : (
            <Card>
              <EmptyState icon={<MessagesSquare className="size-5" />} title="Aucune observation pour l'instant" action={<Link to="/coach"><Button size="sm">Démarrer une séance</Button></Link>}>
                Terminez une séance pour recevoir des reformulations et des pistes d'amélioration.
              </EmptyState>
            </Card>
          )}
        </section>

        <Card className="lg:col-span-2">
          <CardTitle icon={<BookOpen className="size-4" />} action={<Link to="/vocabulaire" className="text-sm text-accent hover:underline">Réviser</Link>}>
            Vocabulaire à réviser
          </CardTitle>
          {data.to_review.length ? (
            <ul className="divide-y divide-line">
              {data.to_review.map((v) => (
                <li key={v.id} className="flex items-center justify-between gap-3 py-2.5">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{v.alternative ?? v.term}</p>
                    {v.alternative && <p className="truncate text-sm text-muted">au lieu de « {v.term} »</p>}
                  </div>
                  <Badge>{VOCAB_STATUS[v.status]}</Badge>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState icon={<BookOpen className="size-5" />} title="Rien à réviser">
              Les mots découverts pendant vos séances s'ajouteront ici.
            </EmptyState>
          )}
        </Card>
      </div>
    </div>
  );
}
