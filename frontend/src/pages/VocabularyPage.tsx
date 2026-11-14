import { useState, type FormEvent } from "react";
import { BookOpen, Pencil, Plus, RotateCcw, Search, Sparkles, Trash2 } from "lucide-react";
import { api, ApiError } from "../api/client";
import type { Observation, VocabEntry, VocabStatus } from "../api/types";
import ObservationCard from "../components/ObservationCard";
import { Alert, Badge, Button, Card, EmptyState, Field, PageHeader, Spinner, cx, inputClass } from "../components/ui";
import { formatDate } from "../lib/format";
import { useApi } from "../lib/hooks";
import { VOCAB_STATUS } from "../lib/labels";

type Tab = "carnet" | "revision" | "reformulations";
const STATUS_TONE: Record<VocabStatus, "neutral" | "warning" | "accent" | "success"> = {
  a_decouvrir: "neutral",
  a_pratiquer: "warning",
  en_cours: "accent",
  maitrise: "success",
};

export default function VocabularyPage() {
  const [tab, setTab] = useState<Tab>("carnet");
  return (
    <>
      <PageHeader title="Vocabulaire" subtitle="Votre bibliothèque personnelle de mots, d'expressions et de reformulations." />
      <div className="mb-5 flex gap-1 rounded-xl bg-surface-2 p-1" role="tablist" aria-label="Sections du vocabulaire">
        {([["carnet", "Carnet"], ["revision", "Réviser"], ["reformulations", "Reformulations"]] as const).map(([k, label]) => (
          <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={cx("flex-1 rounded-lg py-2 text-sm sm:flex-none sm:px-5", tab === k ? "bg-surface font-medium shadow-card" : "text-muted")}>
            {label}
          </button>
        ))}
      </div>
      {tab === "carnet" ? <Notebook /> : tab === "revision" ? <Review /> : <Reformulations />}
    </>
  );
}

function Notebook() {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState<VocabStatus | "">("");
  const params = new URLSearchParams();
  if (q.trim()) params.set("q", q.trim());
  if (status) params.set("status", status);
  const { data, setData, error, loading } = useApi<VocabEntry[]>(`/api/vocabulary?${params}`);
  const [editing, setEditing] = useState<VocabEntry | "new" | null>(null);

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1" role="search">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
          <label htmlFor="vq" className="sr-only">Rechercher dans le carnet</label>
          <input id="vq" className={inputClass + " pl-10"} placeholder="Rechercher un mot, une définition…" value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <label htmlFor="vs" className="sr-only">Filtrer par état</label>
        <select id="vs" className={inputClass + " sm:w-56"} value={status} onChange={(e) => setStatus(e.target.value as VocabStatus | "")}>
          <option value="">Tous les états</option>
          {Object.entries(VOCAB_STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <Button onClick={() => setEditing("new")} className="shrink-0"><Plus className="size-4" aria-hidden /> Ajouter</Button>
      </div>

      {editing && (
        <EntryForm
          entry={editing === "new" ? null : editing}
          onCancel={() => setEditing(null)}
          onSaved={(e) => {
            setData((list) => {
              const l = list ?? [];
              return l.some((x) => x.id === e.id) ? l.map((x) => (x.id === e.id ? e : x)) : [e, ...l];
            });
            setEditing(null);
          }}
        />
      )}

      {loading && !data ? (
        <Spinner />
      ) : error ? (
        <Alert>{error.message}</Alert>
      ) : !data?.length ? (
        <Card>
          <EmptyState icon={<BookOpen className="size-5" />} title={q || status ? "Aucun résultat" : "Votre carnet est vide"}>
            {q || status ? "Modifiez la recherche ou le filtre." : "Les mots découverts pendant vos séances s'ajoutent automatiquement. Vous pouvez aussi ajouter les vôtres."}
          </EmptyState>
        </Card>
      ) : (
        <ul className="grid gap-3 md:grid-cols-2">
          {data.map((v) => (
            <li key={v.id} className="rounded-2xl border border-line bg-surface p-4 shadow-card">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-lg font-semibold">{v.alternative ?? v.term}</p>
                  {v.alternative && <p className="text-sm text-muted">au lieu de « {v.term} »</p>}
                </div>
                <div className="flex shrink-0">
                  <button className="grid size-9 place-items-center rounded-lg text-muted hover:bg-surface-2 hover:text-ink" aria-label={`Modifier ${v.term}`} onClick={() => setEditing(v)}><Pencil className="size-4" /></button>
                  <button
                    className="grid size-9 place-items-center rounded-lg text-muted hover:bg-danger-soft hover:text-danger"
                    aria-label={`Supprimer ${v.term}`}
                    onClick={async () => {
                      if (!window.confirm(`Supprimer « ${v.alternative ?? v.term} » du carnet ?`)) return;
                      await api(`/api/vocabulary/${v.id}`, { method: "DELETE" });
                      setData((l) => (l ?? []).filter((x) => x.id !== v.id));
                    }}
                  >
                    <Trash2 className="size-4" />
                  </button>
                </div>
              </div>
              {v.definition && <p className="mt-2 text-[15px]">{v.definition}</p>}
              {v.example && <p className="mt-1 text-[15px] italic text-muted">« {v.example} »</p>}
              <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-muted">
                <Badge tone={STATUS_TONE[v.status]}>{VOCAB_STATUS[v.status]}</Badge>
                {v.is_demo && <Badge tone="demo">Fictif</Badge>}
                <span>Ajouté le {formatDate(v.created_at)}</span>
                {v.session_title && <span>· Séance « {v.session_title} »</span>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function EntryForm({ entry, onCancel, onSaved }: { entry: VocabEntry | null; onCancel: () => void; onSaved: (e: VocabEntry) => void }) {
  const [form, setForm] = useState({
    term: entry?.term ?? "",
    alternative: entry?.alternative ?? "",
    definition: entry?.definition ?? "",
    example: entry?.example ?? "",
    status: entry?.status ?? ("a_decouvrir" as VocabStatus),
  });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const body = { ...form, alternative: form.alternative || null, definition: form.definition || null, example: form.example || null };
    try {
      onSaved(entry ? await api<VocabEntry>(`/api/vocabulary/${entry.id}`, { method: "PATCH", body }) : await api<VocabEntry>("/api/vocabulary", { method: "POST", body }));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Enregistrement impossible.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="animate-in">
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
        <h2 className="font-semibold sm:col-span-2">{entry ? "Modifier l'entrée" : "Nouvelle entrée"}</h2>
        <Field id="f-term" label="Mot ou expression d'origine"><input id="f-term" className={inputClass} value={form.term} onChange={set("term")} required maxLength={200} /></Field>
        <Field id="f-alt" label="Formulation alternative"><input id="f-alt" className={inputClass} value={form.alternative} onChange={set("alternative")} maxLength={300} /></Field>
        <Field id="f-def" label="Définition simple"><textarea id="f-def" className={inputClass} rows={2} value={form.definition} onChange={set("definition")} maxLength={1000} /></Field>
        <Field id="f-ex" label="Exemple d'utilisation"><textarea id="f-ex" className={inputClass} rows={2} value={form.example} onChange={set("example")} maxLength={1000} /></Field>
        <Field id="f-st" label="État d'apprentissage">
          <select id="f-st" className={inputClass} value={form.status} onChange={set("status")}>
            {Object.entries(VOCAB_STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </Field>
        {error && <div className="sm:col-span-2"><Alert>{error}</Alert></div>}
        <div className="flex gap-2 sm:col-span-2">
          <Button type="submit" loading={busy}>Enregistrer</Button>
          <Button type="button" variant="ghost" onClick={onCancel}>Annuler</Button>
        </div>
      </form>
    </Card>
  );
}

function Review() {
  const { data, loading, error, reload } = useApi<VocabEntry[]>("/api/vocabulary/review-queue?limit=10");
  const [index, setIndex] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [busy, setBusy] = useState(false);

  if (loading) return <Spinner />;
  if (error) return <Alert>{error.message}</Alert>;
  if (!data?.length)
    return (
      <Card>
        <EmptyState icon={<Sparkles className="size-5" />} title="Rien à réviser">Tous vos mots sont maîtrisés, ou votre carnet est vide.</EmptyState>
      </Card>
    );
  if (index >= data.length)
    return (
      <Card>
        <EmptyState icon={<Sparkles className="size-5" />} title="Révision terminée" action={<Button size="sm" variant="secondary" onClick={() => { setIndex(0); reload(); }}><RotateCcw className="size-4" aria-hidden /> Nouvelle série</Button>}>
          {data.length} mot(s) révisé(s). Pour ancrer un mot, réemployez-le dans une conversation.
        </EmptyState>
      </Card>
    );

  const v = data[index];
  async function grade(result: "a_revoir" | "correct" | "facile") {
    setBusy(true);
    try {
      await api(`/api/vocabulary/${v.id}/review`, { method: "POST", body: { result } });
      setRevealed(false);
      setIndex((i) => i + 1);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="mx-auto max-w-xl text-center">
      <p className="text-sm text-muted">Carte {index + 1} sur {data.length}</p>
      <p className="mt-4 text-sm text-muted">Quelle formulation plus précise pour…</p>
      <p className="mt-1 text-2xl font-semibold">« {v.term} »</p>
      {revealed ? (
        <div className="animate-in mt-5 rounded-xl bg-accent-soft p-4 text-left">
          <p className="text-lg font-semibold">{v.alternative ?? v.term}</p>
          {v.definition && <p className="mt-1">{v.definition}</p>}
          {v.example && <p className="mt-1 italic text-muted">« {v.example} »</p>}
        </div>
      ) : (
        <p className="mt-5 text-sm text-muted">Formulez votre réponse à voix haute, puis vérifiez.</p>
      )}
      <div className="mt-6 flex flex-wrap justify-center gap-2">
        {!revealed ? (
          <Button onClick={() => setRevealed(true)}>Afficher la réponse</Button>
        ) : (
          <>
            <Button variant="secondary" onClick={() => grade("a_revoir")} disabled={busy}>À revoir</Button>
            <Button variant="secondary" onClick={() => grade("correct")} disabled={busy}>Je l'avais</Button>
            <Button onClick={() => grade("facile")} disabled={busy}>Facile</Button>
          </>
        )}
      </div>
    </Card>
  );
}

function Reformulations() {
  const [onlyKept, setOnlyKept] = useState(false);
  const { data, setData, loading, error } = useApi<Observation[]>(`/api/observations?with_reformulation=true${onlyKept ? "&bookmarked=true" : ""}`);
  return (
    <div className="space-y-4">
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" className="size-4 accent-[var(--accent)]" checked={onlyKept} onChange={(e) => setOnlyKept(e.target.checked)} />
        Seulement les reformulations gardées
      </label>
      {loading && !data ? (
        <Spinner />
      ) : error ? (
        <Alert>{error.message}</Alert>
      ) : !data?.length ? (
        <Card>
          <EmptyState icon={<Sparkles className="size-5" />} title="Aucune reformulation">Les reformulations proposées à la fin de vos séances seront rassemblées ici.</EmptyState>
        </Card>
      ) : (
        <div className="grid gap-3 lg:grid-cols-2">
          {data.map((o) => <ObservationCard key={o.id} obs={o} showDate onChange={(u) => setData((l) => (l ?? []).map((x) => (x.id === u.id ? u : x)))} />)}
        </div>
      )}
    </div>
  );
}
