/* eslint-disable @typescript-eslint/no-explicit-any */
import { afterEach, describe, expect, it, vi } from "vitest";
import { BrowserVoice, pickVoice } from "../speech/voice";

function installFakeSynth(voices: any[] = []) {
  const spoken: any[] = [];
  const synth = {
    speak: vi.fn((u: any) => spoken.push(u)),
    cancel: vi.fn(),
    getVoices: () => voices,
  };
  class FakeUtterance {
    lang = ""; rate = 1; voice: any = null; onend: any = null; onerror: any = null;
    constructor(public text: string) {}
  }
  (globalThis as any).speechSynthesis = synth;
  (globalThis as any).SpeechSynthesisUtterance = FakeUtterance;
  return { synth, spoken };
}

afterEach(() => {
  delete (globalThis as any).speechSynthesis;
  delete (globalThis as any).SpeechSynthesisUtterance;
});

describe("voix du coach", () => {
  it("se déclare non prise en charge sans synthèse vocale, sans planter", () => {
    const v = new BrowserVoice();
    expect(v.supported).toBe(false);
    const onEnd = vi.fn();
    v.speak("Bonjour", onEnd);
    expect(onEnd).toHaveBeenCalled();
    expect(() => v.stop()).not.toThrow();
  });

  it("lit le texte en français et coupe la lecture précédente", () => {
    const { synth, spoken } = installFakeSynth([{ lang: "en-US", name: "en" }, { lang: "fr-FR", name: "fr" }]);
    const v = new BrowserVoice();
    expect(v.supported).toBe(true);
    v.speak("Bonjour, de quoi veux-tu parler ?");
    expect(synth.cancel).toHaveBeenCalledTimes(1);
    expect(spoken[0].text).toBe("Bonjour, de quoi veux-tu parler ?");
    expect(spoken[0].lang).toBe("fr-FR");
    expect(spoken[0].voice.name).toBe("fr");
  });

  it("prévient une seule fois à la fin de la lecture", () => {
    const { spoken } = installFakeSynth();
    const onEnd = vi.fn();
    new BrowserVoice().speak("Salut", onEnd);
    spoken[0].onend();
    spoken[0].onerror();
    expect(onEnd).toHaveBeenCalledTimes(1);
  });

  it("une voix défaillante ne fait pas planter la conversation", () => {
    const { synth } = installFakeSynth();
    synth.speak.mockImplementation(() => { throw new Error("voix indisponible"); });
    const onEnd = vi.fn();
    expect(() => new BrowserVoice().speak("Bonjour", onEnd)).not.toThrow();
    expect(onEnd).toHaveBeenCalledTimes(1);
  });

  it("ne lit pas un texte vide", () => {
    const { synth } = installFakeSynth();
    new BrowserVoice().speak("   ");
    expect(synth.speak).not.toHaveBeenCalled();
  });

  it("choisit la meilleure voix française disponible", () => {
    const voices = [
      { lang: "fr-CA", name: "québécoise" },
      { lang: "fr_FR", name: "en ligne" },
      { lang: "fr-FR", name: "locale", localService: true },
    ];
    expect(pickVoice(voices, "fr-FR")?.name).toBe("locale");
    expect(pickVoice([{ lang: "fr-CA", name: "québécoise" }], "fr-FR")?.name).toBe("québécoise");
    expect(pickVoice([{ lang: "en-US", name: "en" }], "fr-FR")).toBeNull();
  });
});
