import { useState } from "react";
import { Link } from "react-router-dom";
import { ChevronRight, History, Search, Trash2 } from "lucide-react";
import { api } from "../api/client";
import type { SessionSummary } from "../api/types";
import { Alert, Badge, Button, Card, EmptyState, PageHeader, Spinner, inputClass } from "../components/ui";
import { formatDate, formatDuration } from "../lib/format";
import { useApi } from "../lib/hooks";

const ANALYSIS: Record<SessionSummary["analysis_status"], { label: string; tone: "success" | "warning" | "neutral" | "danger" }> = {
  complete: { label: "Analysée", tone: "success" },
  heuristic_only: { label: "Analyse partielle", tone: "warning" },
  none: { label: "Non analysée", tone: "neutral" },
  failed: { label: "Échec d'analyse", tone: "danger" },
};

export default function HistoryPage() {
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  const { data, error, loading, reload } = useApi<SessionSummary[]>(`/api/sessions${query ? `?q=${encodeURIComponent(query)}` : ""}`);
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);

  return (
    <>
      <PageHeader
        title="Historique"
        subtitle="Retrouvez vos séances, leurs transcriptions et leurs bilans."
        action={data && data.length > 0 && !query && <Button variant="danger" size="sm" onClick={() => setConfirm(true)}><Trash2 className="size-4" aria-hidden /> Tout supprimer</Button>}
      />
      {confirm && (
        <div className="mb-4">
          <Alert
            title="Supprimer tout l'historique ?"
            action={
              <div className="flex gap-2">
                <Button size="sm" variant="danger" loading={busy} onClick={async () => { setBusy(true); try { await api("/api/sessions", { method: "DELETE" }); setConfirm(false); reload(); } finally { setBusy(false); } }}>Tout supprimer</Button>
                <Button size="sm" variant="ghost" onClick={() => setConfirm(false)}>Annuler</Button>
              </div>
            }
          >
            Toutes les séances, messages, analyses et estimations de progression seront effacés définitivement. Votre carnet de vocabulaire est conservé.
          </Alert>
        </div>
      )}
      <form className="relative mb-4" onSubmit={(e) => { e.preventDefault(); setQuery(q.trim()); }} role="search">
        <Search className="pointer-events-none absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
        <label htmlFor="hq" className="sr-only">Rechercher un sujet</label>
        <input id="hq" className={inputClass + " pl-10"} placeholder="Rechercher un sujet…" value={q} onChange={(e) => { setQ(e.target.value); if (!e.target.value) setQuery(""); }} />
      </form>
      {loading ? (
        <Spinner />
      ) : error ? (
        <Alert>{error.message}</Alert>
      ) : !data?.length ? (
        <Card>
          <EmptyState icon={<History className="size-5" />} title={query ? "Aucune séance ne correspond" : "Aucune séance pour l'instant"} action={!query && <Link to="/coach"><Button size="sm">Commencer une conversation</Button></Link>}>
            {query ? "Essayez un autre mot-clé." : "Vos séances apparaîtront ici, avec leur bilan."}
          </EmptyState>
        </Card>
      ) : (
        <ul className="space-y-2">
          {data.map((s) => (
            <li key={s.id}>
              <Link to={`/historique/${s.id}`} className="flex items-center gap-4 rounded-2xl border border-line bg-surface p-4 shadow-card transition hover:border-accent">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">{s.topic_title}</p>
                  <p className="mt-0.5 text-sm text-muted">{formatDate(s.started_at)} · {s.status === "active" ? "en cours" : formatDuration(s.active_seconds)} · {s.message_count} messages</p>
                </div>
                <div className="hidden flex-wrap justify-end gap-1.5 sm:flex">
                  {s.is_demo && <Badge tone="demo">Fictif</Badge>}
                  {s.status === "active" ? <Badge tone="accent">En cours</Badge> : <Badge tone={ANALYSIS[s.analysis_status].tone}>{ANALYSIS[s.analysis_status].label}</Badge>}
                </div>
                <ChevronRight className="size-4 shrink-0 text-muted" aria-hidden />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
