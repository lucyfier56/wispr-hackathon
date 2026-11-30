"use client";
/**
 * Live listening: the "working part" of the upstream galla/ proof of concept, moved
 * into the browser.
 *
 *   mic ─► 16 kHz PCM ─┬─► Speechmatics realtime (who spoke, word timings) ─► one clip per speaker turn
 *                      └─► ring buffer (last 60 s) ◄───────────────── cut the clip ┘
 *   clip ─► /api/stt (Sarvam saaras, translit, with item/khata spelling hints) ─► agent turn
 *
 * The shopkeeper's voice comes back labelled SHOPKEEPER once they've taught Galla their
 * voice (Settings). Without Speechmatics a simple loudness detector cuts the clips and
 * the lines go to the agent unlabelled. Audio never leaves the phone except as these
 * clips, and is never stored.
 */
import { inject } from "@/agent/runtime";
import { db, getSetting, nextId, setSetting, type Lang } from "@/lib/db";
import { setUI, ui } from "@/lib/ui";
import { speaking } from "@/lib/voice";
import { RATE, Ring, startMic, wav, type Mic } from "./audio";
import { fetchConfig, SHOP_LABEL, SMStream, type Word } from "./speechmatics";

export interface ServerStatus {
  stt: boolean;
  speakers: boolean;
  tts: boolean;
  model: boolean;
  modelName?: string;
  sttModel?: string;
}

let statusP: Promise<ServerStatus> | null = null;
export function serverStatus(): Promise<ServerStatus> {
  statusP ??= fetch("/api/status")
    .then((r) => r.json())
    .catch(() => {
      statusP = null;
      return { stt: false, speakers: false, tts: false, model: false };
    });
  return statusP;
}

// ------------------------------------------------------------------ state
let mic: Mic | null = null;
let ring: Ring | null = null;
let sm: SMStream | null = null;
let smRetry: ReturnType<typeof setTimeout> | null = null;
let smFails = 0;
let tick: ReturnType<typeof setInterval> | null = null;
let wakeLock: { release: () => Promise<void> } | null = null;
let running = false;
let speakerMap: Record<string, string> = {};
let enrolled = false;

export const isListening = () => running;

// Speechmatics words waiting to become a clip
let pending: Word[] = [];
let lastFinalAt = 0;

// Fallback loudness detector (when Speechmatics is not live)
const vad = { on: false, start: 0, quiet: 0, floor: 0.004 };

// ------------------------------------------------------------------ clips → text → agent
let order: Promise<void> = Promise.resolve();

async function keyterms(): Promise<string[]> {
  const names = (await db.khata.orderBy("at").reverse().toArray()).map((k) => k.name.split(" ")[0]);
  const items = await db.items.toArray();
  const out: string[] = [];
  const add = (t?: string) => {
    if (t && !out.some((o) => o.toLowerCase() === t.toLowerCase()) && out.length < 50) out.push(t);
  };
  [...new Set(names)].slice(0, 12).forEach(add);
  items.forEach((i) => add(i.keyterms?.[0]));
  items.forEach((i) => i.keyterms?.slice(1).forEach(add));
  items.filter((i) => i.learned).forEach((i) => add(i.name_en));
  return out;
}

async function label(spk: string | null): Promise<string> {
  if (!spk) return "unlabelled";
  if (spk === SHOP_LABEL) return "shopkeeper";
  if (spk === "UU") return "unknown";
  if (!speakerMap[spk]) {
    const n = (await nextId("voice")).slice("voice".length);
    speakerMap[spk] = `${enrolled ? "customer" : "voice"}_${n}`;
  }
  return speakerMap[spk];
}

/** Wall-clock ms of mic sample 0 (re-estimated on every chunk). */
let wall0 = 0;
/** Where the last clip ended, so clips never overlap (an overlap bills the same words twice). */
let lastEnd = 0;

/** Send one clip [a, b) to speech-to-text, then (in order) to the agent. */
function clip(a: number, b: number, spk: string | null, smText = "") {
  if (!ring) return;
  a = Math.max(a, lastEnd);
  if (b - a < RATE * 0.3) return;
  lastEnd = b;
  const pcm = ring.slice(a, b);
  if (pcm.length < RATE * 0.3) return;
  // Galla's own spoken reply coming back through the mic: not a person at the counter
  const ta = wall0 + (a / RATE) * 1000;
  const tb = wall0 + (b / RATE) * 1000;
  const overlap = Math.min(tb, speaking.to) - Math.max(ta, speaking.from);
  if (overlap > 0.4 * (tb - ta)) return;
  const stt = (async () => {
    const [terms, who] = await Promise.all([keyterms(), label(spk)]);
    const form = new FormData();
    form.append("file", wav(pcm), "clip.wav");
    form.append("keyterms", JSON.stringify(terms));
    let text = "";
    let lang: Lang = "Hindi";
    try {
      const r = await fetch("/api/stt", { method: "POST", body: form });
      const b = await r.json();
      if (!r.ok) throw new Error(b.error || r.statusText);
      text = String(b.text ?? "");
      if (b.lang === "en-IN") lang = "English";
    } catch (e) {
      console.warn("[galla] speech-to-text failed, using the speaker stream's words", e);
      text = smText; // Devanagari from Speechmatics; the model reads it fine
    }
    return { who, text: text.trim(), lang };
  })();
  order = order.then(async () => {
    const r = await stt.catch(() => null);
    if (!running || !r || !/[\p{L}\p{N}]/u.test(r.text)) return;
    inject({ type: "speech", speaker: r.who, lang: r.lang, text: r.text });
  });
}

// ------------------------------------------------------------------ Speechmatics segmentation
function flush(upTo = Infinity) {
  if (!sm || sm.offset === null || !ring) return;
  const take = pending.filter((w) => w.b <= upTo + 0.05);
  pending = pending.filter((w) => w.b > upTo + 0.05);
  // one clip per stretch of the same speaker
  const turns: Word[][] = [];
  for (const w of take) {
    const cur = turns[turns.length - 1];
    if (w.punct && cur) cur.push(w);
    else if (cur && (cur[cur.length - 1].spk === w.spk || w.spk === "UU")) cur.push(w);
    else if (!w.punct) turns.push([w]);
  }
  // fold one-word blips into the neighbouring turn (diarization flicker)
  const merged: Word[][] = [];
  for (const t of turns) {
    const real = t.filter((w) => !w.punct);
    const prev = merged[merged.length - 1];
    if (prev && real.length === 1 && real[0].b - real[0].a < 0.35) prev.push(...t);
    else merged.push(t);
  }
  const off = sm.offset;
  for (const t of merged) {
    const real = t.filter((w) => !w.punct);
    if (!real.length) continue;
    const votes: Record<string, number> = {};
    for (const w of real) votes[w.spk] = (votes[w.spk] ?? 0) + (w.b - w.a);
    const spk = Object.entries(votes).sort((a, b) => b[1] - a[1])[0][0];
    const a = off + Math.max(0, real[0].a - 0.25) * RATE;
    const b = off + (real[real.length - 1].b + 0.3) * RATE;
    const text = t.map((w) => (w.punct ? w.text : ` ${w.text}`)).join("").trim();
    clip(a, b, spk, text);
  }
}

async function connectSpeakers() {
  if (!running) return;
  try {
    const cfg = await fetchConfig();
    const shopIds = await getSetting<string[]>("voice:shopIds", []);
    enrolled = shopIds.length > 0;
    const s = new SMStream(cfg, { shopIds });
    sm = s;
    s.onFinal = (w) => {
      pending.push(...w);
      lastFinalAt = Date.now();
    };
    s.onUtteranceEnd = (t) => flush(t);
    s.onState = (st) => {
      setUI({ speakers: st === "live" ? "live" : st === "connecting" ? "connecting" : "off" });
      if (st === "failed" && running && sm === s) {
        flush();
        sm = null;
        smFails++;
        console.warn("[galla] speaker labels stopped:", s.error);
        smRetry = setTimeout(connectSpeakers, Math.min(30000, 2000 * smFails));
      }
    };
    setUI({ speakers: "connecting" });
    await s.open();
    smFails = 0;
  } catch (e) {
    console.warn("[galla] speaker labels unavailable, cutting lines by loudness:", e);
    setUI({ speakers: "off" });
    sm = null;
    smFails++;
    if (running && smFails < 6) smRetry = setTimeout(connectSpeakers, Math.min(30000, 3000 * smFails));
  }
}

// ------------------------------------------------------------------ fallback: loudness detector
function vadStep(rms: number) {
  if (!ring) return;
  const thr = Math.max(0.012, vad.floor * 3.5);
  if (!vad.on) {
    vad.floor = vad.floor * 0.97 + Math.min(rms, 0.05) * 0.03;
    if (rms > thr) {
      vad.on = true;
      vad.start = ring.total - RATE * 0.4; // a little before, so the first word is whole
      vad.quiet = 0;
    }
    return;
  }
  vad.quiet = rms > thr * 0.7 ? 0 : vad.quiet + 1;
  const long = ring.total - vad.start > RATE * 12;
  if (vad.quiet >= 6 || long) {
    vad.on = false;
    const end = ring.total - (long ? 0 : RATE * 0.3);
    if (end - vad.start > RATE * 0.6) clip(vad.start, end, null);
  }
}

// ------------------------------------------------------------------ start / stop
export async function startListening(): Promise<void> {
  if (running) return;
  const st = await serverStatus();
  if (!st.stt) {
    setUI({ mic: "nokey" });
    return;
  }
  ring = new Ring(60);
  try {
    mic = await startMic(({ pcm, rms }) => {
      if (!ring) return;
      const at = ring.total;
      ring.push(pcm);
      wall0 = Date.now() - (ring.total / RATE) * 1000;
      if (sm?.live) {
        sm.feed(pcm, at);
        // a turn that never got an end-of-utterance (constant chatter): cut it anyway
        if (pending.length && (Date.now() - lastFinalAt > 1500 || pending[pending.length - 1].b - pending[0].a > 10)) flush();
        vad.on = false;
      } else vadStep(rms);
      setUI({ level: rms });
    });
  } catch (e) {
    ring = null;
    const name = (e as Error).name;
    setUI({ mic: name === "NotAllowedError" || name === "SecurityError" ? "blocked" : "blocked", micError: (e as Error).message });
    return;
  }
  running = true;
  lastEnd = 0;
  speakerMap = {};
  pending = [];
  setUI({ mic: "on", micError: null });
  await setSetting("listening", true);
  try {
    wakeLock = await (navigator as unknown as { wakeLock?: { request: (t: string) => Promise<typeof wakeLock> } }).wakeLock?.request("screen") ?? null;
  } catch {
    /* best effort */
  }
  if (st.speakers) void connectSpeakers();
  else setUI({ speakers: "off" });
  tick = setInterval(() => {
    if (sm?.live && pending.length && Date.now() - lastFinalAt > 1500) flush();
  }, 300);
}

export async function stopListening(opts: { remember?: boolean } = {}) {
  running = false;
  if (smRetry) clearTimeout(smRetry);
  if (tick) clearInterval(tick);
  flush();
  sm?.close();
  sm = null;
  mic?.stop();
  mic = null;
  ring = null;
  pending = [];
  wakeLock?.release().catch(() => {});
  wakeLock = null;
  if (ui().mic === "on") setUI({ mic: "paused" });
  setUI({ speakers: "off", level: 0 });
  if (opts.remember !== false) await setSetting("listening", false);
}

/** Restart with fresh settings (e.g. after the shopkeeper taught Galla their voice). */
export async function restartListening() {
  if (!running) return;
  await stopListening({ remember: false });
  await startListening();
}

// ------------------------------------------------------------------ teach Galla the shopkeeper's voice
export interface Recording {
  seconds: () => number;
  level: () => number;
  stop: () => Promise<number>; // resolves with the number of identifiers saved
  cancel: () => void;
}

export async function recordShopkeeper(): Promise<Recording> {
  const wasRunning = running;
  if (running) await stopListening({ remember: false });
  const cfg = await fetchConfig();
  const s = new SMStream(cfg, { getSpeakers: true });
  await s.open();
  let samples = 0;
  let lvl = 0;
  let m: Mic;
  try {
    m = await startMic(({ pcm, rms }) => {
      s.feed(pcm, samples);
      samples += pcm.length;
      lvl = rms;
    });
  } catch (e) {
    s.close();
    throw e;
  }
  const resume = () => {
    if (wasRunning) void startListening();
  };
  return {
    seconds: () => samples / RATE,
    level: () => lvl,
    cancel: () => {
      m.stop();
      s.close();
      resume();
    },
    stop: async () => {
      m.stop();
      const { speakers, counts } = await s.finish();
      try {
        if (!speakers?.length) throw new Error("Galla couldn't pick out a voice. Try again somewhere quieter.");
        const main = [...speakers].sort((a, b) => (counts[b.label] ?? 0) - (counts[a.label] ?? 0))[0];
        const ids = main.speaker_identifiers ?? [];
        if (!ids.length) throw new Error("Galla couldn't pick out a voice. Try again somewhere quieter.");
        await setSetting("voice:shopIds", ids);
        await setSetting("voice:at", Date.now());
        return ids.length;
      } finally {
        resume();
      }
    },
  };
}

export async function forgetShopkeeper() {
  await setSetting("voice:shopIds", []);
  await restartListening();
}
