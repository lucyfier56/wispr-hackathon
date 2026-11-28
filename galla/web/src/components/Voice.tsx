import { NO_STT_HINT, sttLabel } from "../format";
import { isActive, startListening, stopListening } from "../live";
import { useStore } from "../store";
import type { Color, SpeakerDecision, SpeakerSegment } from "../types";

const CYCLE: Color[] = ["blue", "green", "orange", "purple", "teal", "pink"];

export const REASONS: Record<string, string> = {
  match: "voice matched",
  new: "new voice",
  continued: "same speaker carrying on",
  short: "too short to tell",
  uncertain: "not sure whose voice",
  ambiguous: "two voices sound alike",
  pyannote: "pyannote live",
  "pyannote+voiceprint": "pyannote, corrected by voiceprint",
  speechmatics: "Speechmatics live",
  "speechmatics+voiceprint": "Speechmatics, corrected by voiceprint",
};

const DIARIZER_NAMES: Record<string, string> = { pyannote: "pyannote", speechmatics: "Speechmatics" };

function diarizerTag(state: string, name: string | null): [string, string] | null {
  const n = DIARIZER_NAMES[name ?? ""] ?? name ?? "live";
  if (state === "connecting") return ["pending", `speakers: ${n} connecting…`];
  if (state === "live") return ["ok", `speakers: ${n} live`];
  if (state === "failed") return ["warn", `speakers: local (${n} failed)`];
  return null;
}

/** Colour for a speaker: their cart's colour if they have one, else by customer number. */
export function useSpeakerColor() {
  const carts = useStore((s) => s.carts);
  return (d: Pick<SpeakerDecision, "role" | "key">, fallback?: Color | null): Color | null => {
    if (d.role !== "customer" || !d.key) return null;
    const cart = carts.find((c) => c.customer_key === d.key);
    if (cart) return cart.color;
    if (fallback) return fallback;
    const n = Number(d.key.replace(/\D/g, "")) || 1;
    return CYCLE[(n - 1) % CYCLE.length];
  };
}

export function SpeakerChip({ d, color }: {
  d: Pick<SpeakerDecision, "role" | "key" | "label">; color: Color | null;
}) {
  const cls = d.role === "shop" ? "shop" : d.role === "unknown" ? "unknown" : `c-${color}`;
  return <span className={`spk ${cls}`}>{d.label}</span>;
}

export function LevelMeter({ level, speaking }: { level: number; speaking?: boolean }) {
  return (
    <span className={`meter${speaking ? " speaking" : ""}`} aria-label="microphone level">
      <i style={{ width: `${Math.min(100, Math.round(level * 160))}%` }} />
    </span>
  );
}

export function SegmentRow({ s, showTime = true }: { s: SpeakerSegment; showTime?: boolean }) {
  const colorOf = useSpeakerColor();
  return (
    <li className="seg">
      {showTime && <time>{new Date(s.start * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</time>}
      <SpeakerChip d={s} color={colorOf(s, s.color)} />
      <span className="why" title={Object.entries(s.scores).map(([k, v]) => `${k} ${v.toFixed(2)}`).join(", ")}>
        {REASONS[s.reason] ?? s.reason}
        {s.score > 0 && <> · {s.score.toFixed(2)}</>} · {s.duration.toFixed(1)} s
      </span>
      <span className="said">
        {s.error ? <em className="warn-text">{s.error}</em>
          : s.text !== undefined ? (s.text || <em>(no words heard)</em>)
          : s.transcribing ? <em>transcribing…</em> : null}
      </span>
    </li>
  );
}

/** Mic button + level + what Galla just heard. Shown on the Counter screen. */
export function LiveStrip() {
  const { mic, status, segments } = useStore();
  const on = mic.source !== null;
  if (!on && segments.length === 0 && !mic.error) return null;
  const recent = segments.slice(-4).reverse();
  return (
    <section className={`panel live-strip${on ? " on" : ""}`}>
      <div className="live-head">
        <b>{on ? (mic.source === "file" ? "Playing a recording as live" : "Listening") : "Mic off"}</b>
        {on && <LevelMeter level={mic.level} speaking={mic.speaking} />}
        {on && !mic.stt && (
          <span className="tag warn" title="Add SARVAM_API_KEY or GROQ_API_KEY to .env to turn speech into text and carts">
            speakers only · no text
          </span>
        )}
        {on && mic.stt && <span className="tag ok">text: {sttLabel(mic.stt) ?? mic.stt}</span>}
        {on && mic.diarizer && (() => {
          const tag = diarizerTag(mic.diarizer, mic.diarizerName);
          return tag && <span className={`tag ${tag[0]}`}>{tag[1]}</span>;
        })()}
        {mic.error && <span className="warn-text">{mic.error}</span>}
        {!status?.shop_enrolled && <span className="warn-text">Shopkeeper's voice not enrolled (Voices tab)</span>}
      </div>
      {recent.length > 0 && <ol className="segs">{recent.map((s) => <SegmentRow key={s.id} s={s} />)}</ol>}
    </section>
  );
}

export function MicButton() {
  const { mic, status } = useStore();
  const on = mic.source !== null;
  const ready = Boolean(status?.live_mic_ready);
  const enrolled = Boolean(status?.shop_enrolled);
  const title = !ready ? `Voiceprints unavailable: ${status?.voiceprint_error || "starting"}`
    : !enrolled ? "Enroll the shopkeeper's voice first (Voices tab)"
    : sttLabel(status?.stt) ? "Listen to the counter" : `Listen for speakers (${NO_STT_HINT} for text and carts)`;
  return on ? (
    <button className="primary stop" onClick={() => stopListening()}>■ Stop mic</button>
  ) : (
    <button className="ghost" disabled={!ready || !enrolled} title={title}
      onClick={() => { if (!isActive()) startListening().catch(() => undefined); }}>
      🎙 Start mic
    </button>
  );
}
