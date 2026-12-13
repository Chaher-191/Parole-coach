/**
 * Voix du coach : le navigateur lit à voix haute les réponses du coach
 * (synthèse vocale Web Speech), pendant que le texte reste affiché à l'écran.
 *
 * Tout se passe dans le navigateur : aucun audio n'est envoyé au backend.
 * L'interface `SpeechOutput` permettra plus tard de brancher une voix plus
 * naturelle (service de synthèse externe) sans toucher aux écrans.
 */

export interface SpeechOutput {
  readonly supported: boolean;
  /** Lit le texte ; coupe toute lecture en cours. `onEnd` est appelé à la fin ou à l'arrêt. */
  speak(text: string, onEnd?: () => void): void;
  stop(): void;
}

interface Utterance {
  text: string;
  lang: string;
  rate: number;
  voice: unknown;
  onend: (() => void) | null;
  onerror: (() => void) | null;
}
interface SynthVoice {
  lang: string;
  name: string;
  localService?: boolean;
}
interface Synth {
  speak(u: Utterance): void;
  cancel(): void;
  getVoices(): SynthVoice[];
}

function env(): { synth: Synth; Utterance: new (text: string) => Utterance } | null {
  const w = globalThis as unknown as { speechSynthesis?: Synth; SpeechSynthesisUtterance?: new (text: string) => Utterance };
  return w.speechSynthesis && w.SpeechSynthesisUtterance ? { synth: w.speechSynthesis, Utterance: w.SpeechSynthesisUtterance } : null;
}

/** Choisit une voix de la langue demandée, en préférant la variante exacte (fr-FR) puis une voix locale. */
export function pickVoice<V extends SynthVoice>(voices: V[], lang: string): V | null {
  const base = lang.split("-")[0].toLowerCase();
  const norm = (l: string) => l.replace("_", "-").toLowerCase();
  const exact = voices.filter((v) => norm(v.lang) === lang.toLowerCase());
  const sameBase = voices.filter((v) => norm(v.lang).split("-")[0] === base);
  const pool = exact.length ? exact : sameBase;
  return pool.find((v) => v.localService) ?? pool[0] ?? null;
}

export class BrowserVoice implements SpeechOutput {
  constructor(private lang = "fr-FR", private rate = 1) {}

  get supported(): boolean {
    return env() !== null;
  }

  speak(text: string, onEnd?: () => void): void {
    const e = env();
    if (!e || !text.trim()) {
      onEnd?.();
      return;
    }
    let done = false;
    const finish = () => {
      if (!done) {
        done = true;
        onEnd?.();
      }
    };
    // Une voix défaillante ne doit jamais bloquer la conversation : le texte reste affiché.
    try {
      e.synth.cancel();
      const u = new e.Utterance(text);
      u.lang = this.lang;
      u.rate = this.rate;
      const voice = pickVoice(e.synth.getVoices(), this.lang);
      if (voice) u.voice = voice;
      u.onend = finish;
      u.onerror = finish;
      e.synth.speak(u);
    } catch {
      finish();
    }
  }

  stop(): void {
    try {
      env()?.synth.cancel();
    } catch {
      /* rien à arrêter */
    }
  }
}
