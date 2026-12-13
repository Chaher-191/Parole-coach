import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "../api/client";
import { BrowserDictation, type SpeechInput } from "../speech/dictation";
import { BrowserVoice, type SpeechOutput } from "../speech/voice";

export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(path !== null);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    if (path === null) return;
    const ctrl = new AbortController();
    setLoading(true);
    setError(null);
    api<T>(path, { signal: ctrl.signal })
      .then((d) => setData(d))
      .catch((e) => {
        if ((e as Error).name !== "AbortError") setError(e instanceof ApiError ? e : new ApiError(0, String(e)));
      })
      .finally(() => {
        if (!ctrl.signal.aborted) setLoading(false);
      });
    return () => ctrl.abort();
  }, [path, nonce]);

  const reload = useCallback(() => setNonce((n) => n + 1), []);
  return { data, setData, error, loading, reload };
}

/** Dictée : `base` est le texte déjà présent dans le champ au démarrage. */
export function useDictation(onChange: (text: string) => void, engine?: SpeechInput) {
  const ref = useRef<SpeechInput>(engine ?? new BrowserDictation());
  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [used, setUsed] = useState(false);

  const start = useCallback(
    (base: string) => {
      setError(null);
      setListening(true);
      setUsed(true);
      const prefix = base.trim() ? base.trim() + " " : "";
      ref.current.start({
        onFinal: (t) => t && onChange(prefix + t),
        onInterim: setInterim,
        onError: (m) => setError(m),
        onEnd: () => {
          setListening(false);
          setInterim("");
        },
      });
    },
    [onChange],
  );
  const stop = useCallback(() => ref.current.stop(), []);
  useEffect(() => () => ref.current.stop(), []);

  return { supported: ref.current.supported, listening, interim, error, used, setUsed, start, stop };
}

const VOICE_KEY = "parole.coachVoice";

function readVoicePref(): boolean {
  try {
    return localStorage.getItem(VOICE_KEY) !== "off";
  } catch {
    return true;
  }
}

/**
 * Voix du coach : lecture à voix haute des réponses, activée par défaut.
 * Le choix (activée / coupée) est mémorisé dans ce navigateur.
 */
export function useCoachVoice(engine?: SpeechOutput) {
  const ref = useRef<SpeechOutput>(engine ?? new BrowserVoice());
  const [enabled, setEnabled] = useState(readVoicePref);
  const [speakingId, setSpeakingId] = useState<number | null>(null);

  const stop = useCallback(() => {
    ref.current.stop();
    setSpeakingId(null);
  }, []);

  const speak = useCallback((id: number, text: string) => {
    setSpeakingId(id);
    ref.current.speak(text, () => setSpeakingId((cur) => (cur === id ? null : cur)));
  }, []);

  const toggle = useCallback(() => {
    setEnabled((on) => {
      const next = !on;
      try {
        localStorage.setItem(VOICE_KEY, next ? "on" : "off");
      } catch {
        /* stockage indisponible : le choix vaut pour cette page seulement */
      }
      if (!next) ref.current.stop();
      return next;
    });
    setSpeakingId(null);
  }, []);

  useEffect(() => () => ref.current.stop(), []);

  return { supported: ref.current.supported, enabled, speakingId, speak, stop, toggle };
}
