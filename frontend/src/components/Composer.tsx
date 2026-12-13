import { useCallback, useEffect, useRef, type KeyboardEvent } from "react";
import { Mic, MicOff, SendHorizonal } from "lucide-react";
import type { InputMode } from "../api/types";
import { useDictation } from "../lib/hooks";
import { cx } from "./ui";

interface Props {
  value: string;
  onChange: (v: string) => void;
  onSubmit: (mode: InputMode) => void;
  disabled?: boolean;
  busy?: boolean;
  placeholder?: string;
  submitLabel?: string;
  maxLength?: number;
  /** Appelé quand la dictée démarre (par exemple pour couper la voix du coach). */
  onListenStart?: () => void;
}

/**
 * Saisie clavier + dictée. La transcription s'inscrit dans le champ :
 * l'utilisateur la relit et la corrige AVANT l'envoi (jamais d'envoi automatique).
 */
export default function Composer({ value, onChange, onSubmit, disabled, busy, placeholder, submitLabel = "Envoyer", maxLength = 4000, onListenStart }: Props) {
  const ref = useRef<HTMLTextAreaElement>(null);
  const stableOnChange = useCallback((t: string) => onChange(t), [onChange]);
  const dictation = useDictation(stableOnChange);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 240) + "px";
  }, [value, dictation.interim]);

  // Un champ vidé (après envoi) repart en mode clavier.
  const { setUsed } = dictation;
  useEffect(() => {
    if (!value) setUsed(false);
  }, [value, setUsed]);

  const submit = () => {
    if (!value.trim() || disabled || busy) return;
    dictation.stop();
    onSubmit(dictation.used ? "dictee" : "clavier");
  };

  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing && window.matchMedia("(pointer: fine)").matches) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div>
      <div className={cx("flex items-end gap-2 rounded-2xl border bg-surface p-2 shadow-card transition-colors", dictation.listening ? "border-accent" : "border-line")}>
        <label htmlFor="composer" className="sr-only">Votre message</label>
        <textarea
          id="composer"
          ref={ref}
          rows={1}
          value={value + (dictation.interim ? (value ? " " : "") + dictation.interim : "")}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={onKey}
          maxLength={maxLength}
          readOnly={dictation.listening}
          disabled={disabled}
          placeholder={dictation.listening ? "Je vous écoute…" : placeholder ?? "Écrivez ou dictez votre réponse…"}
          className="max-h-60 min-h-11 flex-1 resize-none bg-transparent px-2.5 py-2.5 text-[15px] leading-relaxed placeholder:text-muted/70 focus:outline-none"
        />
        {dictation.supported && (
          <button
            type="button"
            onClick={() => {
              if (dictation.listening) dictation.stop();
              else {
                onListenStart?.();
                dictation.start(value);
              }
            }}
            disabled={disabled}
            className={cx(
              "grid size-11 shrink-0 place-items-center rounded-xl transition-colors",
              dictation.listening ? "bg-danger-soft text-danger" : "text-muted hover:bg-surface-2 hover:text-ink",
            )}
            aria-label={dictation.listening ? "Arrêter la dictée" : "Dicter ma réponse"}
            aria-pressed={dictation.listening}
            title={dictation.listening ? "Arrêter la dictée" : "Dicter (reconnaissance vocale du navigateur)"}
          >
            {dictation.listening ? <MicOff className="size-5" /> : <Mic className="size-5" />}
          </button>
        )}
        <button
          type="button"
          onClick={submit}
          disabled={!value.trim() || disabled || busy || dictation.listening}
          className="grid size-11 shrink-0 place-items-center rounded-xl bg-accent text-accent-fg transition-colors hover:bg-accent-hover disabled:opacity-40"
          aria-label={submitLabel}
          title={submitLabel}
        >
          <SendHorizonal className="size-5" />
        </button>
      </div>
      <div className="mt-1.5 flex flex-wrap items-center justify-between gap-x-4 gap-y-1 px-1 text-xs text-muted" aria-live="polite">
        {dictation.error ? (
          <span className="text-danger">{dictation.error}</span>
        ) : dictation.listening ? (
          <span className="flex items-center gap-1.5 text-accent">
            <span className="size-2 animate-pulse rounded-full bg-danger" aria-hidden /> Dictée en cours — relisez la transcription avant d'envoyer.
          </span>
        ) : dictation.supported ? (
          <span>La dictée transcrit votre voix en texte ; elle n'évalue pas la prononciation.</span>
        ) : (
          <span>Dictée vocale non prise en charge par ce navigateur : utilisez le clavier.</span>
        )}
        <span className="tabular-nums">{value.length > maxLength * 0.8 ? `${value.length} / ${maxLength}` : ""}</span>
      </div>
    </div>
  );
}
