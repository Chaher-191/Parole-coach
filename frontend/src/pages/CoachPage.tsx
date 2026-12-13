import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CircleStop, FlaskConical, MessageCircleQuestion, Mic, ShieldCheck, Sparkles, Square, Volume2, VolumeX } from "lucide-react";
import { api, ApiError } from "../api/client";
import type { Exchange, InputMode, Message, SessionDetail, Topic, User } from "../api/types";
import Composer from "../components/Composer";
import { Alert, Badge, Button, Card, PageHeader, Spinner, cx, inputClass } from "../components/ui";
import { useAuth } from "../lib/auth";
import { formatTime } from "../lib/format";
import { useApi, useCoachVoice } from "../lib/hooks";

type CoachState = "idle" | "thinking" | "error";

export default function CoachPage() {
  const active = useApi<SessionDetail | null>("/api/sessions/active");
  const { user, status } = useAuth();

  if (active.loading) return <Spinner label="Chargement de la conversation…" />;
  if (active.error) return <Alert>{active.error.message}</Alert>;

  const aiReady = !!status?.ai.configured;
  const canChat = aiReady || !!user?.is_demo;

  if (!canChat)
    return (
      <>
        <PageHeader title="Coach IA" />
        <Alert tone="warning" title="Coach IA indisponible">
          Aucune clé d'API n'est configurée sur le serveur, le coach ne peut donc pas répondre. L'administrateur doit renseigner <code>ANTHROPIC_API_KEY</code> dans
          le fichier <code>.env</code> du backend puis redémarrer. En attendant, vous pouvez gérer votre vocabulaire, consulter l'historique, ou découvrir
          l'application avec le mode démonstration.
        </Alert>
      </>
    );

  if (aiReady && user && !user.ai_consent) return <ConsentCard />;

  return active.data ? <Conversation initial={active.data} /> : <TopicPicker onStarted={(s) => active.setData(s)} />;
}

function ConsentCard() {
  const { status, setUser } = useAuth();
  const [busy, setBusy] = useState(false);
  return (
    <>
      <PageHeader title="Coach IA" />
      <Card className="max-w-2xl">
        <h2 className="flex items-center gap-2 text-lg font-semibold">
          <ShieldCheck className="size-5 text-accent" aria-hidden /> Avant de commencer
        </h2>
        <p className="mt-2 text-muted">Pour vous répondre, le coach envoie certaines données au fournisseur d'IA configuré ({status?.privacy.provider}).</p>
        <p className="mt-4 text-sm font-medium">Données transmises</p>
        <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">{status?.privacy.sent_to_ai_provider.map((s) => <li key={s}>{s}</li>)}</ul>
        <p className="mt-3 text-sm font-medium">Jamais transmises</p>
        <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">{status?.privacy.never_sent.map((s) => <li key={s}>{s}</li>)}</ul>
        <p className="mt-3 text-sm text-muted">Évitez de partager des informations sensibles (santé, coordonnées, données d'autrui). Vous pourrez retirer votre accord dans les paramètres.</p>
        <Button
          className="mt-5"
          loading={busy}
          onClick={async () => {
            setBusy(true);
            try {
              setUser(await api<User>("/api/me", { method: "PATCH", body: { ai_consent: true } }));
            } finally {
              setBusy(false);
            }
          }}
        >
          J'ai compris, continuer
        </Button>
      </Card>
    </>
  );
}

function TopicPicker({ onStarted }: { onStarted: (s: SessionDetail) => void }) {
  const topics = useApi<{ topics: Topic[]; categories: Record<string, string> }>("/api/topics");
  const [custom, setCustom] = useState("");
  const [starting, setStarting] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function start(body: { topic_id?: string; custom_topic?: string }, key: string) {
    setStarting(key);
    setError(null);
    try {
      onStarted(await api<SessionDetail>("/api/sessions", { method: "POST", body }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Impossible de démarrer la séance.");
    } finally {
      setStarting(null);
    }
  }

  return (
    <>
      <PageHeader title="Nouvelle conversation" subtitle="Le coach vous demande de quoi vous voulez parler, ou vous choisissez vous-même un sujet ci-dessous." />
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      <Card className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="flex items-center gap-2 font-semibold">
            <MessageCircleQuestion className="size-5 text-accent" aria-hidden /> Laisser le coach me demander
          </h2>
          <p className="mt-1 text-sm text-muted">Il vous demande si vous avez un sujet en tête et, sinon, vous en propose quelques-uns.</p>
        </div>
        <Button onClick={() => start({}, "open")} loading={starting === "open"} disabled={starting !== null && starting !== "open"} className="shrink-0">
          Démarrer la conversation
        </Button>
      </Card>
      <p className="mb-3 text-sm font-medium text-muted">Ou choisissez vous-même :</p>
      <Card className="mb-6">
        <form
          className="flex flex-col gap-3 sm:flex-row"
          onSubmit={(e) => {
            e.preventDefault();
            if (custom.trim()) start({ custom_topic: custom.trim() }, "custom");
          }}
        >
          <label htmlFor="custom" className="sr-only">Sujet libre</label>
          <input id="custom" className={inputClass} value={custom} onChange={(e) => setCustom(e.target.value)} placeholder="Proposez votre propre sujet…" maxLength={200} />
          <Button type="submit" disabled={!custom.trim()} loading={starting === "custom"} className="shrink-0">
            Commencer
          </Button>
        </form>
      </Card>
      {topics.loading ? (
        <Spinner />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2">
          {topics.data?.topics.map((t) => (
            <button
              key={t.id}
              disabled={starting !== null}
              onClick={() => start({ topic_id: t.id }, t.id)}
              className="group rounded-2xl border border-line bg-surface p-4 text-left shadow-card transition hover:border-accent disabled:opacity-60"
            >
              <Badge>{t.category_label}</Badge>
              <p className="mt-2 font-semibold group-hover:text-accent">{t.title}</p>
              <p className="mt-1 text-sm text-muted">{t.brief}</p>
              {starting === t.id && <p className="mt-2 text-sm text-accent">Le coach prépare son ouverture…</p>}
            </button>
          ))}
        </div>
      )}
    </>
  );
}

interface BubbleVoice {
  speaking: boolean;
  onPlay: () => void;
  onStop: () => void;
}

function Bubble({ m, voice }: { m: Message; voice?: BubbleVoice }) {
  const mine = m.role === "user";
  return (
    <li className={cx("animate-in flex", mine ? "justify-end" : "justify-start")}>
      <div className={cx("max-w-[88%] sm:max-w-[75%]")}>
        <div className={cx("whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-[15px] leading-relaxed", mine ? "rounded-br-md bg-accent text-accent-fg" : "rounded-bl-md border border-line bg-surface")}>
          {m.content}
        </div>
        <p className={cx("mt-1 flex items-center gap-1.5 px-1 text-xs text-muted", mine && "justify-end")}>
          {m.source === "demo" && (
            <span className="inline-flex items-center gap-1 text-demo">
              <FlaskConical className="size-3" aria-hidden /> Réponse pré-écrite (démo, pas d'IA)
            </span>
          )}
          {m.input_mode === "dictee" && (
            <span className="inline-flex items-center gap-1">
              <Mic className="size-3" aria-hidden /> dicté
            </span>
          )}
          <span>{formatTime(m.created_at)}</span>
          {voice && (
            <button
              type="button"
              onClick={voice.speaking ? voice.onStop : voice.onPlay}
              className="ml-1 inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 hover:bg-surface-2 hover:text-ink"
              aria-label={voice.speaking ? "Arrêter la lecture" : "Réécouter ce message"}
            >
              {voice.speaking ? <Square className="size-3" aria-hidden /> : <Volume2 className="size-3" aria-hidden />}
              {voice.speaking ? "Arrêter" : "Écouter"}
            </button>
          )}
        </p>
      </div>
    </li>
  );
}

function Conversation({ initial }: { initial: SessionDetail }) {
  const navigate = useNavigate();
  const [messages, setMessages] = useState<Message[]>(initial.messages);
  const [draft, setDraft] = useState("");
  const [state, setState] = useState<CoachState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [ending, setEnding] = useState(false);
  const [confirmEnd, setConfirmEnd] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);
  const userTurns = messages.filter((m) => m.role === "user").length;
  const voice = useCoachVoice();
  const { enabled: voiceOn, speak, stop: stopVoice } = voice;
  const spokenUpTo = useRef<number | null>(null);

  // Lit à voix haute chaque nouvelle réponse du coach (et l'ouverture d'une séance qui vient de démarrer).
  useEffect(() => {
    const last = messages[messages.length - 1];
    if (spokenUpTo.current === null) {
      // Premier affichage : on ne relit pas une séance reprise après un rechargement.
      spokenUpTo.current = userTurns === 0 ? -1 : last?.id ?? -1;
    }
    if (!last || last.role !== "assistant" || last.id <= 0 || last.id === spokenUpTo.current) return;
    spokenUpTo.current = last.id;
    if (voiceOn) speak(last.id, last.content);
  }, [messages, userTurns, voiceOn, speak]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, state]);

  async function send(mode: InputMode) {
    const content = draft.trim();
    if (!content) return;
    const pending: Message = { id: -Date.now(), role: "user", content, input_mode: mode, source: "user", created_at: new Date().toISOString() };
    setMessages((ms) => [...ms, pending]);
    setDraft("");
    setState("thinking");
    setError(null);
    try {
      const ex = await api<Exchange>(`/api/sessions/${initial.id}/messages`, { method: "POST", body: { content, input_mode: mode } });
      setMessages((ms) => [...ms.filter((m) => m.id !== pending.id), ex.user_message, ex.coach_message]);
      setState("idle");
    } catch (e) {
      // Le message n'a pas été enregistré : on le remet dans le champ pour réessayer.
      setMessages((ms) => ms.filter((m) => m.id !== pending.id));
      setDraft(content);
      setState("error");
      setError(e instanceof ApiError ? e.message : "Le message n'a pas pu être envoyé.");
    }
  }

  async function end() {
    stopVoice();
    setEnding(true);
    setError(null);
    try {
      await api<SessionDetail>(`/api/sessions/${initial.id}/end`, { method: "POST" });
      navigate(`/historique/${initial.id}?bilan=1`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Impossible de terminer la séance.");
      setEnding(false);
    }
  }

  const statusLabel = ending ? "Analyse de la séance…" : state === "thinking" ? "Le coach réfléchit…" : state === "error" ? "Message non envoyé" : "À l'écoute";

  return (
    <div className="flex min-h-[calc(100dvh-12rem)] flex-col lg:min-h-[calc(100dvh-5rem)]">
      <header className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm text-muted">Séance en cours</p>
          <h1 className="truncate text-xl font-semibold">{initial.topic_title}</h1>
        </div>
        <div className="flex items-center gap-3">
          {voice.supported && (
            <Button
              variant="ghost"
              size="sm"
              onClick={voice.toggle}
              aria-pressed={voiceOn}
              title={voiceOn ? "Couper la voix du coach" : "Activer la voix du coach"}
            >
              {voiceOn ? <Volume2 className="size-4" aria-hidden /> : <VolumeX className="size-4" aria-hidden />}
              {voiceOn ? "Voix activée" : "Voix coupée"}
            </Button>
          )}
          <span className="flex items-center gap-2 text-sm text-muted" role="status" aria-live="polite">
            <span className={cx("size-2.5 rounded-full", state === "error" ? "bg-danger" : state === "thinking" || ending ? "animate-pulse bg-warning" : "bg-success")} aria-hidden />
            {statusLabel}
          </span>
          <Button variant="secondary" size="sm" onClick={() => setConfirmEnd(true)} disabled={ending || state === "thinking"}>
            <CircleStop className="size-4" aria-hidden /> Terminer
          </Button>
        </div>
      </header>

      {confirmEnd && (
        <div className="mb-4">
          <Alert
            tone="info"
            title="Terminer la séance ?"
            action={
              <div className="flex gap-2">
                <Button size="sm" onClick={end} loading={ending}>
                  <Sparkles className="size-4" aria-hidden /> Terminer et analyser
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setConfirmEnd(false)} disabled={ending}>Continuer</Button>
              </div>
            }
          >
            {userTurns === 0
              ? "Vous n'avez pas encore répondu : il n'y aura rien à analyser."
              : `Le coach va analyser vos ${userTurns} intervention(s) et préparer votre bilan : trois axes prioritaires et un exercice court.`}
          </Alert>
        </div>
      )}

      <ol className="flex flex-1 flex-col gap-4 pb-4" aria-label="Conversation" aria-live="polite">
        {messages.map((m) => (
          <Bubble
            key={m.id}
            m={m}
            voice={
              voice.supported && m.role === "assistant" && m.id > 0
                ? { speaking: voice.speakingId === m.id, onPlay: () => speak(m.id, m.content), onStop: stopVoice }
                : undefined
            }
          />
        ))}
        {state === "thinking" && (
          <li className="flex" aria-label="Le coach rédige sa réponse">
            <div className="flex gap-1 rounded-2xl rounded-bl-md border border-line bg-surface px-4 py-3.5">
              {[0, 1, 2].map((i) => <span key={i} className="typing-dot size-2 rounded-full bg-muted" />)}
            </div>
          </li>
        )}
      </ol>
      <div ref={bottom} />

      <div className="sticky bottom-20 z-10 bg-bg pb-2 pt-2 lg:bottom-0 lg:pb-6">
        {error && <div className="mb-2"><Alert>{error}</Alert></div>}
        <Composer value={draft} onChange={setDraft} onSubmit={send} busy={state === "thinking"} disabled={ending} onListenStart={stopVoice} />
      </div>
    </div>
  );
}
