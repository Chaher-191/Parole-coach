/**
 * Dictée vocale : la voix est convertie en TEXTE par le navigateur.
 *
 * Ce module ne mesure ni la prononciation, ni le débit, ni les hésitations :
 * il ne reçoit que la transcription. L'audio n'est jamais envoyé au backend.
 *
 * L'interface `SpeechInput` permettra de brancher plus tard un moteur de
 * conversation vocale bidirectionnelle (voir docs/ARCHITECTURE.md) sans
 * toucher aux écrans.
 */

export interface SpeechCallbacks {
  /** Texte stabilisé depuis le début de la dictée en cours. */
  onFinal: (text: string) => void;
  /** Texte provisoire, susceptible de changer. */
  onInterim: (text: string) => void;
  onError: (message: string) => void;
  onEnd: () => void;
}

export interface SpeechInput {
  readonly supported: boolean;
  start(callbacks: SpeechCallbacks): void;
  stop(): void;
}

// Typage minimal de l'API Web Speech (non standardisée dans lib.dom).
interface RecognitionResult {
  isFinal: boolean;
  0: { transcript: string };
}
interface RecognitionEvent {
  resultIndex: number;
  results: ArrayLike<RecognitionResult>;
}
interface Recognition {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: RecognitionEvent) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
}
type RecognitionCtor = new () => Recognition;

function getCtor(): RecognitionCtor | null {
  const w = globalThis as unknown as { SpeechRecognition?: RecognitionCtor; webkitSpeechRecognition?: RecognitionCtor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

const ERRORS: Record<string, string> = {
  "not-allowed": "Accès au micro refusé. Autorisez le micro dans les réglages du navigateur.",
  "service-not-allowed": "La reconnaissance vocale n'est pas autorisée dans ce navigateur.",
  "no-speech": "Aucune parole détectée. Réessayez en parlant près du micro.",
  "audio-capture": "Aucun micro détecté.",
  network: "La reconnaissance vocale du navigateur nécessite une connexion réseau.",
};

export class BrowserDictation implements SpeechInput {
  private recognition: Recognition | null = null;

  constructor(private lang = "fr-FR") {}

  get supported(): boolean {
    return getCtor() !== null;
  }

  start(cb: SpeechCallbacks): void {
    const Ctor = getCtor();
    if (!Ctor) {
      cb.onError("La dictée vocale n'est pas prise en charge par ce navigateur. Utilisez le clavier.");
      return;
    }
    const rec = new Ctor();
    rec.lang = this.lang;
    rec.continuous = true;
    rec.interimResults = true;
    let finalText = "";
    rec.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i];
        if (r.isFinal) finalText += (finalText ? " " : "") + r[0].transcript.trim();
        else interim += r[0].transcript;
      }
      cb.onFinal(finalText);
      cb.onInterim(interim.trim());
    };
    rec.onerror = (e) => {
      if (e.error !== "aborted") cb.onError(ERRORS[e.error] ?? "La dictée s'est interrompue.");
    };
    rec.onend = () => {
      this.recognition = null;
      cb.onEnd();
    };
    this.recognition = rec;
    rec.start();
  }

  stop(): void {
    this.recognition?.stop();
  }
}
