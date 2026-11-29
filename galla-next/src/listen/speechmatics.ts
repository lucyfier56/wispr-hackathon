/**
 * Speechmatics realtime, straight from the browser with a short-lived key from
 * /api/speakers. Used for WHO spoke and WHEN (speaker labels per word); the words
 * themselves come from Sarvam. Same session settings as the upstream galla/ app
 * (server/app/speaker/speechmatics_live.py): diarization "speaker", sensitivity 0.7,
 * max_delay 0.7 s fixed, end of utterance after 0.4 s of silence, and the shopkeeper's
 * enrolled identifiers under the label SHOPKEEPER.
 */
import { RATE } from "./audio";

export const SHOP_LABEL = "SHOPKEEPER";

export interface SMConfig {
  token: string;
  url: string;
  language: string;
  model: string;
  sensitivity: number;
  maxDelay: number;
}

export interface Word {
  spk: string; // "SHOPKEEPER", "S1", "S2", … ("UU" = unknown)
  a: number; // seconds since the stream started
  b: number;
  text: string;
  punct: boolean;
}

export type SMState = "connecting" | "live" | "failed" | "closed";

export async function fetchConfig(): Promise<SMConfig> {
  const r = await fetch("/api/speakers", { method: "POST" });
  const b = await r.json().catch(() => ({}));
  if (!r.ok || !b.token) throw new Error(b.error || `speaker labels unavailable (${r.status})`);
  return b as SMConfig;
}

function words(m: { results?: unknown[] }): Word[] {
  const out: Word[] = [];
  for (const r of (m.results ?? []) as Array<Record<string, unknown>>) {
    const alt = (r.alternatives as Array<Record<string, string>> | undefined)?.[0];
    if (!alt) continue;
    out.push({
      spk: alt.speaker || "UU",
      a: Number(r.start_time),
      b: Number(r.end_time),
      text: alt.content ?? "",
      punct: r.type === "punctuation",
    });
  }
  return out;
}

export class SMStream {
  state: SMState = "connecting";
  error = "";
  /** Absolute mic sample where Speechmatics' time 0 is. */
  offset: number | null = null;
  partial: Word[] = [];
  /** Seconds of audio Speechmatics has finalised. */
  progress = 0;
  onFinal: (w: Word[]) => void = () => {};
  onUtteranceEnd: (t: number) => void = () => {};
  onState: (s: SMState) => void = () => {};
  private ws: WebSocket;
  private seq = 0;
  private speakers: Array<{ label: string; speaker_identifiers: string[] }> | null = null;
  private wordCount: Record<string, number> = {};
  private ended: (() => void) | null = null;
  private ready: Promise<void>;

  constructor(cfg: SMConfig, opts: { shopIds?: string[]; getSpeakers?: boolean } = {}) {
    const sdc: Record<string, unknown> = { speaker_sensitivity: cfg.sensitivity };
    if (opts.shopIds?.length) sdc.speakers = [{ label: SHOP_LABEL, speaker_identifiers: opts.shopIds.slice(0, 50) }];
    if (opts.getSpeakers) sdc.get_speakers = true;
    const start = {
      message: "StartRecognition",
      audio_format: { type: "raw", encoding: "pcm_s16le", sample_rate: RATE },
      transcription_config: {
        language: cfg.language,
        operating_point: cfg.model,
        diarization: "speaker",
        max_delay: cfg.maxDelay,
        max_delay_mode: "fixed",
        enable_partials: true,
        conversation_config: { end_of_utterance_silence_trigger: 0.4 },
        speaker_diarization_config: sdc,
      },
    };
    this.ws = new WebSocket(`${cfg.url}?jwt=${encodeURIComponent(cfg.token)}`);
    this.ws.binaryType = "arraybuffer";
    this.ready = new Promise((resolve, reject) => {
      const t = setTimeout(() => reject(new Error("Speechmatics took too long to start")), 15000);
      this.ws.onopen = () => this.ws.send(JSON.stringify(start));
      this.ws.onerror = () => {
        clearTimeout(t);
        this.fail("connection error");
        reject(new Error(this.error));
      };
      this.ws.onclose = (e) => {
        clearTimeout(t);
        if (this.state === "connecting") {
          this.fail(`closed before start (${e.code} ${e.reason})`);
          reject(new Error(this.error));
        } else if (this.state === "live") {
          this.fail(`closed (${e.code} ${e.reason})`);
        }
        this.ended?.();
      };
      this.ws.onmessage = (e) => {
        if (typeof e.data !== "string") return;
        let m: Record<string, unknown>;
        try {
          m = JSON.parse(e.data);
        } catch {
          return;
        }
        switch (m.message) {
          case "RecognitionStarted":
            clearTimeout(t);
            this.state = "live";
            this.onState("live");
            resolve();
            break;
          case "AddTranscript": {
            const w = words(m as { results?: unknown[] });
            for (const x of w) if (!x.punct) this.wordCount[x.spk] = (this.wordCount[x.spk] ?? 0) + 1;
            const end = Number((m.metadata as Record<string, number> | undefined)?.end_time);
            if (Number.isFinite(end)) {
              this.progress = Math.max(this.progress, end);
              this.partial = this.partial.filter((p) => p.a >= end);
            }
            if (w.length) this.onFinal(w);
            break;
          }
          case "AddPartialTranscript":
            this.partial = words(m as { results?: unknown[] });
            break;
          case "EndOfUtterance": {
            const end = Number((m.metadata as Record<string, number> | undefined)?.end_time);
            this.onUtteranceEnd(Number.isFinite(end) ? end : this.progress);
            break;
          }
          case "SpeakersResult":
            this.speakers = (m.speakers as typeof this.speakers) ?? [];
            break;
          case "EndOfTranscript":
            this.ended?.();
            break;
          case "Error":
            this.fail(`${m.type}: ${m.reason}`);
            clearTimeout(t);
            reject(new Error(this.error));
            break;
        }
      };
    });
  }

  private fail(why: string) {
    if (this.state === "closed") return;
    this.state = "failed";
    this.error = why;
    this.onState("failed");
  }

  open() {
    return this.ready;
  }

  get live() {
    return this.state === "live";
  }

  /** Send mic audio; remembers where Speechmatics' clock starts. */
  feed(pcm: Int16Array, atSample: number) {
    if (!this.live || this.ws.readyState !== WebSocket.OPEN) return;
    if (this.offset === null) this.offset = atSample;
    this.ws.send(pcm.slice().buffer);
    this.seq++;
  }

  /** End the stream and wait for the final words (and speaker identifiers, if asked for). */
  async finish(timeoutMs = 20000) {
    if (this.ws.readyState === WebSocket.OPEN) {
      const done = new Promise<void>((r) => (this.ended = r));
      this.ws.send(JSON.stringify({ message: "EndOfStream", last_seq_no: this.seq }));
      await Promise.race([done, new Promise((r) => setTimeout(r, timeoutMs))]);
    }
    const speakers = this.speakers;
    const counts = this.wordCount;
    this.close();
    return { speakers, counts };
  }

  close() {
    this.state = "closed";
    try {
      this.ws.close();
    } catch {
      /* already closed */
    }
  }
}
