import { create } from "zustand";
import type { Item } from "./catalog";
import { BRANDS } from "./catalog";
import type { Bill, Lang } from "./db";
import { live, money } from "./format";

export interface Prefs {
  replyLang: Lang;
  speak: boolean;
  sounds: boolean;
  shopName: string;
}

export const usePrefs = create<Prefs & { setPrefs: (p: Partial<Prefs>) => void }>((set) => ({
  replyLang: "Hindi",
  speak: true,
  sounds: true,
  shopName: "Sharma General Store",
  setPrefs: (p) => set(p),
}));

const prefs = () => usePrefs.getState();

/** A bill's title in the reply language: "Doodh, Maggi". */
export function spokenTitle(b: Bill, items: Record<string, Item>, lang: Lang = prefs().replyLang): string {
  const names = live(b).map((l) => {
    const it = l.itemId ? items[l.itemId] : null;
    if (!it) return l.heard ?? "item";
    return lang === "Hindi" ? it.say_hi : it.short;
  });
  const n = names.slice(0, 2).map((x, i) => (i || BRANDS.has(x) ? x : x[0].toUpperCase() + x.slice(1)));
  return n.join(", ") || "Bill";
}

type L = Lang;
const pick = (lang: L, hi: string, en: string) => (lang === "English" ? en : hi);

export const T = {
  upiClosed: (t: string, a: number, l = prefs().replyLang) => pick(l, `${t} ka ${money(a)} aa gaya`, `${t} bill, ${money(a)} received`),
  cashClosed: (t: string, l = prefs().replyLang) => pick(l, `${t} bill, cash mila`, `${t} bill, paid in cash`),
  change: (a: number, l = prefs().replyLang) => pick(l, `${money(a)} wapas dijiye`, `Give back ${money(a)}`),
  khata: (name: string, a: number, total: number, l = prefs().replyLang) =>
    pick(l, `${name} ke khaate mein ${money(a)}. Kul ${money(total)}`, `${money(a)} on ${name}'s khata. Now ${money(total)}`),
  newKhata: (name: string, a: number, l = prefs().replyLang) =>
    pick(l, `${name}, naya khaata, ${money(a)}`, `New khata for ${name}, ${money(a)}`),
  loose: (item: string, opts: string[], l = prefs().replyLang) =>
    pick(
      l,
      `${item} kiska hai? ${opts.map((o) => `${o} wale`).join(", ")}, ya naya?`,
      `Whose ${item.toLowerCase()}? ${opts.join(", ")}, or someone new?`,
    ),
  upiTwo: (a: number, titles: string[], l = prefs().replyLang) =>
    pick(
      l,
      `${money(a)} aaye. ${titles.map((t) => `${t} wala`).join(" ya ")}?`,
      `${money(a)} received. ${titles.map((t) => `${t} bill`).join(" or ")}?`,
    ),
  upiNone: (a: number, l = prefs().replyLang) => pick(l, `${money(a)} aaye, koi bill nahi`, `${money(a)} received, no bill matches`),
  today: (total: number, n: number, l = prefs().replyLang) =>
    pick(l, `Aaj ${money(total)}, ${n} bill`, `Today ${money(total)} in ${n} bills`),
  balance: (name: string, a: number, l = prefs().replyLang) =>
    a > 0
      ? pick(l, `${name} ke ${money(a)} baaki`, `${name} owes ${money(a)}`)
      : pick(l, `${name} ka koi baaki nahi`, `${name} owes nothing`),
  repaid: (name: string, a: number, now: number, l = prefs().replyLang) =>
    pick(l, `${name} ne ${money(a)} diye. Abhi ${money(now)} baaki`, `${name} paid ${money(a)}. Now owes ${money(now)}`),
  cancel: (t: string, l = prefs().replyLang) => pick(l, `${t} bill cancel`, `${t} bill cleared`),
  price: (item: string, price: string, l = prefs().replyLang) => pick(l, `${item} ${price}`, `${item} is ${price}`),
  stock: (item: string, l = prefs().replyLang) => pick(l, `Haan, ${item} hai`, `Yes, we have ${item}`),
  noStock: (item: string, l = prefs().replyLang) => pick(l, `${item} nahi hai`, `No ${item}, it's not in the shop's items`),
};

let voices: SpeechSynthesisVoice[] = [];
if (typeof window !== "undefined" && "speechSynthesis" in window) {
  const load = () => (voices = window.speechSynthesis.getVoices());
  load();
  window.speechSynthesis.onvoiceschanged = load;
}

/** When Galla's own voice is playing (wall-clock ms), so the mic can ignore it. */
export const speaking = { from: 0, to: 0 };

function browserSpeak(text: string) {
  if (!("speechSynthesis" in window)) return;
  try {
    const u = new SpeechSynthesisUtterance(text.replace(/₹([\d,.]+)/g, "$1 rupees"));
    const v =
      voices.find((x) => x.lang === "en-IN") ?? voices.find((x) => x.lang.startsWith("hi")) ?? voices.find((x) => x.lang.startsWith("en"));
    if (v) u.voice = v;
    u.lang = v?.lang ?? "en-IN";
    u.rate = 1.02;
    speaking.from = Date.now();
    speaking.to = Date.now() + 1000 + text.length * 80;
    u.onend = () => (speaking.to = Date.now() + 300);
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(u);
  } catch {
    /* speech is best effort */
  }
}

let ttsOk: boolean | null = null;
let current: HTMLAudioElement | null = null;
let seq = 0;

/** Speak a reply aloud: Sarvam's voice from /api/tts when the server has a key, else the phone's own voice. */
export function speak(text: string) {
  if (typeof window === "undefined" || !prefs().speak) return;
  const my = ++seq;
  void (async () => {
    if (ttsOk === null) {
      try {
        ttsOk = !!(await (await fetch("/api/status")).json()).tts;
      } catch {
        ttsOk = false;
      }
    }
    if (!ttsOk) return browserSpeak(text);
    try {
      speaking.from = Date.now();
      speaking.to = Date.now() + 15000;
      const r = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, lang: prefs().replyLang }),
      });
      if (!r.ok) throw new Error(await r.text());
      const url = URL.createObjectURL(await r.blob());
      if (my !== seq) return URL.revokeObjectURL(url); // a newer reply took over
      current?.pause();
      const a = new Audio(url);
      current = a;
      a.onended = a.onerror = () => {
        speaking.to = Date.now() + 300;
        URL.revokeObjectURL(url);
      };
      await a.play();
    } catch (e) {
      console.warn("[galla] Sarvam voice failed, using the phone's voice", e);
      if (my === seq) browserSpeak(text);
    }
  })();
}

let ctx: AudioContext | null = null;
function tone(freqs: number[], dur: number, gain = 0.05) {
  if (typeof window === "undefined" || !prefs().sounds) return;
  try {
    ctx = ctx ?? new AudioContext();
    const t0 = ctx.currentTime;
    freqs.forEach((f, i) => {
      const o = ctx!.createOscillator();
      const g = ctx!.createGain();
      o.type = "sine";
      o.frequency.value = f;
      const st = t0 + i * dur * 0.6;
      g.gain.setValueAtTime(0, st);
      g.gain.linearRampToValueAtTime(gain, st + 0.01);
      g.gain.exponentialRampToValueAtTime(0.0001, st + dur);
      o.connect(g).connect(ctx!.destination);
      o.start(st);
      o.stop(st + dur + 0.02);
    });
  } catch {
    /* sound is best effort */
  }
}

export const sound = {
  tick: () => tone([1320], 0.08, 0.03),
  paid: () => tone([660, 990], 0.22, 0.05),
};
