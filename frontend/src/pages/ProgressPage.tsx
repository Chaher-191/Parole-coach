import { useMemo, useState } from "react";
import { Info, LineChart, Target, TrendingDown, TrendingUp, Minus } from "lucide-react";
import type { Progress } from "../api/types";
import { ActivityChart, ScoreChart } from "../components/Charts";
import { Alert, Card, CardTitle, EmptyState, PageHeader, Spinner, cx, inputClass } from "../components/ui";
import { formatScore } from "../lib/format";
import { useApi } from "../lib/hooks";

const CRITERIA_HELP: Record<string, string> = {
  clarte: "Vos idées sont-elles compréhensibles du premier coup ?",
  precision_vocabulaire: "Les mots choisis sont-ils justes et spécifiques ?",
  structure: "Le raisonnement suit-il un ordre logique : idée, justification, exemple, conclusion ?",
  qualite_arguments: "Vos opinions sont-elles justifiées, illustrées et confrontées aux objections ?",
  approfondissement: "Développez-vous, nuancez-vous, relancez-vous l'échange ?",
};

export default function ProgressPage() {
  const { data, loading, error } = useApi<Progress>("/api/progress");
  const [context, setContext] = useState("");

  const contexts = useMemo(() => {
    const set = new Set<string>();
    Object.values(data?.series ?? {}).forEach((pts) => pts.forEach((p) => set.add(p.context)));
    return [...set].sort();
  }, [data]);

  if (loading) return <Spinner />;
  if (error || !data) return <Alert>{error?.message ?? "Chargement impossible."}</Alert>;

  const total = Object.values(data.series).reduce((n, s) => n + s.length, 0);
  const hasActivity = data.activity.some((a) => a.sessions > 0);

  return (
    <div className="space-y-6">
      <PageHeader title="Progression" subtitle="L'évolution de vos compétences, à partir des estimations réellement enregistrées." />
      <Alert tone="info">{data.disclaimer}</Alert>

      {total === 0 ? (
        <Card>
          <EmptyState icon={<LineChart className="size-5" />} title="Pas encore de données">
            Les estimations apparaissent après l'analyse IA d'une séance ou l'évaluation d'un exercice par le coach. Aucun chiffre n'est inventé en attendant.
          </EmptyState>
        </Card>
      ) : (
        <>
          {data.to_work.length > 0 && (
            <Card>
              <CardTitle icon={<Target className="size-4" />}>À travailler en priorité</CardTitle>
              <ul className="grid gap-3 sm:grid-cols-2">
                {data.to_work.map((c) => (
                  <li key={c.key} className="rounded-xl bg-surface-2 p-4">
                    <p className="font-medium">{c.label} <span className="text-sm font-normal text-muted">· {formatScore(c.recent_avg)} / 5</span></p>
                    <p className="mt-1 text-sm"><span className="font-medium">Objectif suivant : </span>{c.next_goal}</p>
                  </li>
                ))}
              </ul>
            </Card>
          )}

          <Card>
            <CardTitle icon={<TrendingUp className="size-4" />}>Comparaisons entre activités similaires</CardTitle>
            <p className="mb-3 text-sm text-muted">
              Une tendance n'est calculée qu'à partir de {data.min_points_for_trend} estimations dans un même contexte (moyenne de la première moitié comparée à la seconde).
            </p>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[520px] text-left text-sm">
                <thead className="text-muted">
                  <tr>
                    <th className="py-2 pr-3 font-medium">Critère</th>
                    <th className="py-2 pr-3 font-medium">Contexte</th>
                    <th className="py-2 pr-3 font-medium">Points</th>
                    <th className="py-2 font-medium">Évolution</th>
                  </tr>
                </thead>
                <tbody>
                  {data.comparisons.map((c) => (
                    <tr key={c.criterion + c.context} className="border-t border-line">
                      <td className="py-2 pr-3">{c.criterion_label}</td>
                      <td className="py-2 pr-3 text-muted">{c.context}</td>
                      <td className="py-2 pr-3 tabular-nums">{c.count}</td>
                      <td className="py-2">
                        {c.delta === null ? (
                          <span className="text-muted">Données insuffisantes</span>
                        ) : (
                          <span className={cx("inline-flex items-center gap-1 tabular-nums", c.delta > 0.2 ? "text-success" : c.delta < -0.2 ? "text-danger" : "text-muted")}>
                            {c.delta > 0.2 ? <TrendingUp className="size-4" aria-hidden /> : c.delta < -0.2 ? <TrendingDown className="size-4" aria-hidden /> : <Minus className="size-4" aria-hidden />}
                            {formatScore(c.earlier_avg)} → {formatScore(c.recent_avg)}
                            <span className="sr-only">{c.delta > 0.2 ? "en progrès" : c.delta < -0.2 ? "en recul" : "stable"}</span>
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <section>
            <div className="mb-3 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <h2 className="text-[15px] font-semibold">Évolution par critère</h2>
              <div>
                <label htmlFor="ctx" className="sr-only">Filtrer par contexte</label>
                <select id="ctx" className={inputClass + " sm:w-72"} value={context} onChange={(e) => setContext(e.target.value)}>
                  <option value="">Tous les contextes</option>
                  {contexts.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
            </div>
            <div className="grid gap-4 md:grid-cols-2">
              {data.criteria.map((c) => {
                const pts = (data.series[c.key] ?? []).filter((p) => !context || p.context === context);
                return (
                  <Card key={c.key}>
                    <h3 className="font-semibold">{c.label}</h3>
                    <p className="mb-3 flex gap-1.5 text-sm text-muted"><Info className="mt-0.5 size-3.5 shrink-0" aria-hidden />{CRITERIA_HELP[c.key]}</p>
                    {pts.length ? <ScoreChart points={pts} title={c.label} /> : <p className="py-8 text-center text-sm text-muted">Aucune estimation{context ? " dans ce contexte" : ""}.</p>}
                  </Card>
                );
              })}
            </div>
          </section>
        </>
      )}

      {hasActivity && (
        <Card>
          <CardTitle>Régularité : séances par semaine</CardTitle>
          <ActivityChart data={data.activity} metric="sessions" />
        </Card>
      )}
    </div>
  );
}
