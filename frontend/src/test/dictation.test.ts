/* eslint-disable @typescript-eslint/no-explicit-any */
import { describe, expect, it, vi } from "vitest";
import { BrowserDictation } from "../speech/dictation";

describe("dictée", () => {
  it("signale clairement l'absence de prise en charge", () => {
    const d = new BrowserDictation();
    expect(d.supported).toBe(false);
    const onError = vi.fn();
    d.start({ onError, onFinal: vi.fn(), onInterim: vi.fn(), onEnd: vi.fn() });
    expect(onError).toHaveBeenCalledWith(expect.stringContaining("clavier"));
  });

  it("assemble les segments finaux et provisoires", () => {
    let instance: any;
    class FakeRecognition {
      onresult: any; onerror: any; onend: any; lang = ""; continuous = false; interimResults = false;
      constructor() { instance = this; }
      start() {}
      stop() { this.onend?.(); }
    }
    (globalThis as any).webkitSpeechRecognition = FakeRecognition;
    const onFinal = vi.fn();
    const onInterim = vi.fn();
    const d = new BrowserDictation();
    d.start({ onError: vi.fn(), onFinal, onInterim, onEnd: vi.fn() });
    instance.onresult({ resultIndex: 0, results: [{ isFinal: true, 0: { transcript: "bonjour " } }, { isFinal: false, 0: { transcript: "tout le" } }] });
    expect(onFinal).toHaveBeenLastCalledWith("bonjour");
    expect(onInterim).toHaveBeenLastCalledWith("tout le");
    expect(instance.lang).toBe("fr-FR");
    delete (globalThis as any).webkitSpeechRecognition;
  });
});
