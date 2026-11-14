import { useState } from "react";
import { ArrowDown, Bookmark, BookmarkCheck } from "lucide-react";
import { api } from "../api/client";
import type { Observation, VocabVariant } from "../api/types";
import { OBSERVATION_TYPE, POSITIVE_TYPES } from "../lib/labels";
import { formatDate } from "../lib/format";
import { Badge, SourceBadge, cx } from "./ui";

/** Comparaison « expression originale → reformulation », avec explication. */
export default function ObservationCard({ obs, onChange, showDate }: { obs: Observation; onChange?: (o: Observation) => void; showDate?: boolean }) {
  const positive = POSITIVE_TYPES.includes(obs.type);
  const [saving, setSaving] = useState(false);

  async function toggleBookmark() {
    setSaving(true);
    try {
      const updated = await api<Observation>(`/api/observations/${obs.id}`, { method: "PATCH", body: { bookmarked: !obs.bookmarked } });
      onChange?.(updated);
    } finally {
      setSaving(false);
    }
  }

  return (
    <article className="animate-in rounded-2xl border border-line bg-surface p-4 shadow-card sm:p-5">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={positive ? "success" : obs.is_priority ? "warning" : "neutral"}>{OBSERVATION_TYPE[obs.type]}</Badge>
        {obs.is_priority && !positive && <Badge tone="warning">Prioritaire</Badge>}
        <SourceBadge source={obs.source} />
        {showDate && <span className="text-xs text-muted">{formatDate(obs.created_at)}</span>}
        {obs.reformulation && (
          <button
            onClick={toggleBookmark}
            disabled={saving}
            className="ml-auto grid size-9 place-items-center rounded-lg text-muted hover:bg-surface-2 hover:text-ink"
            aria-pressed={obs.bookmarked}
            aria-label={obs.bookmarked ? "Retirer des reformulations favorites" : "Garder cette reformulation"}
            title={obs.bookmarked ? "Retirer des favoris" : "Garder cette reformulation"}
          >
            {obs.bookmarked ? <BookmarkCheck className="size-[18px] text-accent" /> : <Bookmark className="size-[18px]" />}
          </button>
        )}
      </div>

      <div className="mt-3">
        <p className="text-xs font-medium uppercase tracking-wide text-muted">{positive ? "Votre expression" : "Expression originale"}</p>
        <blockquote className={cx("mt-1 rounded-xl px-3.5 py-2.5 text-[15px]", positive ? "bg-success-soft" : "bg-surface-2")}>« {obs.excerpt} »</blockquote>
      </div>

      {obs.reformulation && (
        <>
          <ArrowDown className="mx-auto my-1.5 size-4 text-muted" aria-hidden />
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-muted">Reformulation proposée</p>
            <blockquote className="mt-1 rounded-xl bg-accent-soft px-3.5 py-2.5 text-[15px]">« {obs.reformulation} »</blockquote>
          </div>
        </>
      )}

      <div className="mt-3">
        <p className="text-xs font-medium uppercase tracking-wide text-muted">Explication</p>
        <p className="mt-1 text-[15px]">{obs.explanation}</p>
      </div>

      {obs.vocabulary.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-2">
          {obs.vocabulary.map((v) => (
            <VocabChip key={v.term + v.alternative} v={v} />
          ))}
        </div>
      )}

      {obs.exercise && (
        <p className="mt-3 rounded-xl border border-dashed border-line px-3.5 py-2.5 text-sm">
          <span className="font-medium">À vous : </span>
          {obs.exercise}
        </p>
      )}
    </article>
  );
}

function VocabChip({ v }: { v: VocabVariant }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-line px-3 py-1 text-sm">
      <span className="text-muted line-through decoration-muted/50">{v.term}</span>
      <span aria-hidden>→</span>
      <span className="font-medium">{v.alternative}</span>
    </span>
  );
}
