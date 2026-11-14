import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ProgressPoint, WeekActivity } from "../api/types";
import { formatScore, formatShortDate } from "../lib/format";

const axis = { stroke: "var(--text-muted)", fontSize: 12, tickLine: false, axisLine: false } as const;

function TooltipBox({ title, lines }: { title: string; lines: string[] }) {
  return (
    <div className="max-w-64 rounded-xl border border-line bg-surface px-3 py-2 text-sm shadow-card">
      <p className="font-medium">{title}</p>
      {lines.map((l) => (
        <p key={l} className="text-muted">{l}</p>
      ))}
    </div>
  );
}

/** Données accessibles sous forme de tableau (lecteurs d'écran, impression). */
function DataTable({ caption, head, rows }: { caption: string; head: string[]; rows: (string | number)[][] }) {
  return (
    <details className="mt-2 text-sm">
      <summary className="cursor-pointer text-muted hover:text-ink">Voir les données</summary>
      <table className="mt-2 w-full text-left">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="text-muted">{head.map((h) => <th key={h} className="py-1 pr-3 font-medium">{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-t border-line">{r.map((c, j) => <td key={j} className="py-1 pr-3 tabular-nums">{c}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}

export function ActivityChart({ data, metric }: { data: WeekActivity[]; metric: "sessions" | "minutes" }) {
  const label = metric === "sessions" ? "Séances" : "Minutes actives";
  const rows = data.map((d) => ({ ...d, label: formatShortDate(d.week_start) }));
  return (
    <div>
      <div className="h-48" role="img" aria-label={`${label} par semaine, sur les ${data.length} dernières semaines`}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} margin={{ top: 8, right: 4, left: -24, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--chart-grid)" />
            <XAxis dataKey="label" {...axis} interval="preserveStartEnd" />
            <YAxis {...axis} allowDecimals={false} width={48} />
            <Tooltip
              cursor={{ fill: "var(--surface-2)" }}
              content={({ active, payload }) =>
                active && payload?.length ? (
                  <TooltipBox title={`Semaine du ${payload[0].payload.label}`} lines={[`${payload[0].value} ${metric === "sessions" ? "séance(s)" : "min actives"}`]} />
                ) : null
              }
            />
            <Bar dataKey={metric} fill="var(--chart-1)" radius={[4, 4, 0, 0]} maxBarSize={28} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <DataTable caption={`${label} par semaine`} head={["Semaine du", label]} rows={rows.map((r) => [r.label, r[metric]])} />
    </div>
  );
}

export function ScoreChart({ points, title }: { points: ProgressPoint[]; title: string }) {
  const rows = points.map((p, i) => ({ ...p, idx: i + 1, label: formatShortDate(p.date) }));
  return (
    <div>
      <div className="h-44" role="img" aria-label={`Évolution estimée : ${title}`}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 8, right: 12, left: -24, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--chart-grid)" />
            <XAxis dataKey="idx" {...axis} tickFormatter={(i) => rows[i - 1]?.label ?? ""} />
            <YAxis domain={[1, 5]} ticks={[1, 2, 3, 4, 5]} {...axis} width={48} />
            <Tooltip
              cursor={{ stroke: "var(--text-muted)", strokeDasharray: "3 3" }}
              content={({ active, payload }) => {
                if (!active || !payload?.length) return null;
                const p = payload[0].payload as (typeof rows)[number];
                return <TooltipBox title={`${p.label} · ${formatScore(p.score)} / 5`} lines={[p.context, ...(p.rationale ? [p.rationale] : [])]} />;
              }}
            />
            <Line type="monotone" dataKey="score" stroke="var(--chart-1)" strokeWidth={2} dot={{ r: 4, fill: "var(--chart-1)", stroke: "var(--surface)", strokeWidth: 2 }} activeDot={{ r: 6 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <DataTable caption={title} head={["Date", "Contexte", "Estimation"]} rows={rows.map((r) => [r.label, r.context, `${formatScore(r.score)} / 5`])} />
    </div>
  );
}
