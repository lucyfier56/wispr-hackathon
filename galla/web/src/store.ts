import { create } from "zustand";
import { api } from "./api";
import { sttLabel } from "./format";
import { chime, speak } from "./speech";
import type {
  Cart, Clarification, ClosingCart, DemoState, MicState, PartialLine, Payment, Reply, ReplyLang,
  Scenario, ServerEvent, Snapshot, SpeakerSegment, Status, Summary, TranscriptLine, Item,
  VoiceStatus,
} from "./types";

const CLOSED_CART_VISIBLE_MS = 3800;

function pref<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem(`galla.${key}`);
    return v === null ? fallback : (JSON.parse(v) as T);
  } catch {
    return fallback;
  }
}
function savePref(key: string, value: unknown) {
  try {
    localStorage.setItem(`galla.${key}`, JSON.stringify(value));
  } catch {
    /* private mode */
  }
}

function toPayment(p: any): Payment {
  return {
    id: p.id ?? p.payment_id,
    amount: p.amount ?? p.amount_inr,
    status: p.status,
    matched_cart_id: p.matched_cart_id ?? null,
    letter: p.letter ?? null,
    source: p.source ?? "",
    at: p.at ?? p.received_at,
  };
}

const EMPTY_SUMMARY: Summary = {
  total: 0, upi: 0, cash: 0, credit: 0, bills: 0, unmatched_count: 0, unmatched_amount: 0,
  credit_outstanding: 0,
};

interface State {
  connected: boolean;
  status: Status | null;
  carts: Cart[];
  closing: Record<string, ClosingCart>;
  focusedId: string | null;
  transcript: TranscriptLine[];
  partial: PartialLine | null;
  clarifications: Clarification[];
  payments: Payment[];
  summary: Summary;
  reply: Reply | null;
  demo: DemoState;
  scenarios: Scenario[];
  replyLang: ReplyLang;
  ttsOn: boolean;
  chimeOn: boolean;
  speed: number;
  scenario: string;
  dataVersion: number;
  catalog: Record<string, Item>;
  voices: VoiceStatus | null;
  segments: SpeakerSegment[];
  mic: MicState;

  setConnected: (v: boolean) => void;
  applySnapshot: (s: Snapshot) => void;
  refresh: () => Promise<void>;
  handle: (e: ServerEvent) => void;
  setPrefs: (p: Prefs) => void;
}

type Prefs = { ttsOn?: boolean; chimeOn?: boolean; speed?: number; scenario?: string };

export const useStore = create<State>((set, get) => ({
  connected: false,
  status: null,
  carts: [],
  closing: {},
  focusedId: null,
  transcript: [],
  partial: null,
  clarifications: [],
  payments: [],
  summary: EMPTY_SUMMARY,
  reply: null,
  demo: { running: false, scenario: null, step: 0, total: 0, speed: 1 },
  scenarios: [],
  replyLang: "hi-IN",
  ttsOn: pref("ttsOn", true),
  chimeOn: pref("chimeOn", true),
  speed: pref("speed", 1),
  scenario: pref("scenario", "kirana_rush"),
  dataVersion: 0,
  catalog: {},
  voices: null,
  segments: [],
  mic: { source: null, level: 0, speaking: false, progress: 0, stt: null, error: null, diarizer: null, diarizerName: null },

  setConnected: (v) => set({ connected: v }),

  applySnapshot: (s) =>
    set((st) => ({
      status: s.status,
      carts: s.carts,
      focusedId: s.focused_cart_id,
      transcript: s.transcript,
      partial: null,
      clarifications: s.clarifications,
      payments: s.payments.map(toPayment),
      summary: s.summary,
      demo: s.demo,
      scenarios: s.scenarios,
      // A scenario saved in this browser may no longer exist (e.g. a renamed demo).
      scenario: s.scenarios.some((x) => x.name === st.scenario) ? st.scenario
        : (s.scenarios.find((x) => x.name === "kirana_rush") ?? s.scenarios[0])?.name ?? st.scenario,
      replyLang: s.reply_lang,
      voices: s.voices ?? st.voices,
      closing: {},
      dataVersion: st.dataVersion + 1,
    })),

  refresh: async () => {
    const s = await api.state();
    get().applySnapshot(s);
  },

  setPrefs: (p) => {
    Object.entries(p).forEach(([k, v]) => savePref(k, v));
    set(p);
  },

  handle: (e) => {
    const d = e.data;
    switch (e.type) {
      case "hello":
        set({ status: d.status });
        break;
      case "transcript.partial":
        set({ partial: d });
        break;
      case "transcript.final":
        set((s) => ({ partial: null, transcript: [...s.transcript, d].slice(-80) }));
        break;
      case "cart.opened":
      case "cart.updated": {
        const cart = d as Cart;
        set((s) => {
          const exists = s.carts.some((c) => c.id === cart.id);
          return {
            carts: exists ? s.carts.map((c) => (c.id === cart.id ? cart : c)) : [...s.carts, cart],
          };
        });
        if (get().chimeOn) chime();
        break;
      }
      case "cart.closed": {
        const closing: ClosingCart = {
          cart: d.cart, method: d.method, customer: d.customer, total: d.total, at: Date.now(),
        };
        set((s) => ({
          carts: s.carts.filter((c) => c.id !== d.cart_id),
          closing: { ...s.closing, [d.cart_id]: closing },
          dataVersion: s.dataVersion + 1,
        }));
        window.setTimeout(() => {
          set((s) => {
            const next = { ...s.closing };
            delete next[d.cart_id];
            return { closing: next };
          });
        }, CLOSED_CART_VISIBLE_MS);
        break;
      }
      case "focus":
        set({ focusedId: d.cart_id });
        break;
      case "clarify.request":
        set((s) => ({ clarifications: [...s.clarifications.filter((c) => c.id !== d.id), d] }));
        break;
      case "clarify.resolved":
        set((s) => ({ clarifications: s.clarifications.filter((c) => c.id !== d.id) }));
        break;
      case "payment.received":
        set((s) => ({ payments: [toPayment(d), ...s.payments].slice(0, 50) }));
        break;
      case "payment.updated":
        set((s) => ({
          payments: s.payments.map((p) =>
            p.id === d.payment_id ? { ...p, status: d.status, matched_cart_id: d.matched_cart_id, letter: d.letter ?? p.letter } : p,
          ),
        }));
        break;
      case "summary.updated":
        set({ summary: d });
        break;
      case "tts.say":
        set({ reply: { ...d, at: Date.now() } });
        if (get().ttsOn) speak(d.text, d.lang, d.text_en);
        break;
      case "demo.state":
        set({ demo: d });
        break;
      case "settings":
        set({ replyLang: d.reply_lang });
        break;
      case "speaker.segment":
        set((s) => ({ segments: [...s.segments, d as SpeakerSegment].slice(-60) }));
        break;
      case "speaker.text":
        set((s) => ({
          segments: s.segments.map((g) => (g.id === d.segment_id ? { ...g, text: d.text } : g)),
        }));
        break;
      case "stt.error": {
        const name = sttLabel(get().status?.stt) ?? "Speech-to-text";
        const why = d.status === 401 || d.status === 403 ? `${name} rejected the key (check .env)`
          : d.status === 429 ? `${name} rate limit, slow down` : `Speech-to-text failed (${d.status})`;
        set((s) => ({
          segments: s.segments.map((g) => (g.id === d.segment_id ? { ...g, error: why } : g)),
          mic: { ...s.mic, error: why },
        }));
        break;
      }
      case "mic.state":
        set((s) => ({
          status: s.status ? { ...s.status, listening: d.listening } : s.status,
          mic: d.listening ? s.mic : { ...s.mic, speaking: false },
        }));
        break;
      case "mic.activity":
        set((s) => ({ mic: { ...s.mic, speaking: d.speaking } }));
        break;
      case "diarizer.state":
        set((s) => ({ mic: { ...s.mic, diarizer: d.state, diarizerName: d.name ?? s.mic.diarizerName,
          error: d.state === "failed" ? `${d.name ?? "speaker"} stream failed, using local voiceprints (${d.error})` : s.mic.error } }));
        break;
      case "voices.updated":
        set((s) => ({
          voices: d,
          status: s.status ? { ...s.status, shop_enrolled: d.shop_enrolled, listening: d.listening }
            : s.status,
        }));
        break;
      case "reset":
        set({ reply: null, segments: [] });
        get().refresh().catch(() => undefined);
        break;
      default:
        break;
    }
  },
}));
