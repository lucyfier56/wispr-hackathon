import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { decodeFile, playPcm, RATE, recordMic, stopPlayback } from "../audio";
import {
  LevelMeter, REASONS, SegmentRow, SpeakerChip, useSpeakerColor,
} from "../components/Voice";
import { NO_STT_HINT, sttLabel } from "../format";
import { replayRecording, startListening, stopListening } from "../live";
import { useStore } from "../store";
import type { Color, EnrolQuality, LabelResult, SpeakerDecision } from "../types";

const MIN_ENROL_S = 20;
const MAX_ENROL_S = 75;

const SCRIPT = [
  "Namaste! Aaj kya chahiye? Doodh, cheeni, Maggi, sab hai.",
  "Do packet doodh, ek kilo cheeni, aur aadha kilo toor dal. Kul ek sau bees rupaye.",
  "Cash denge ya UPI? Theek hai, GPay kar dijiye.",
  "Ravi bhaiya, aapka pachaas rupaye khaate mein likh diya.",
  "Good morning! Fresh bread and eggs came in today. Anything else?",
  "Vanakkam anna, enna venum? Rendu paal, oru Maggi, seri.",
];

export function Voices() {
  const voices = useStore((s) => s.voices);
  useEffect(() => {
    api.voices().then((v) => useStore.setState({ voices: v })).catch(() => undefined);
  }, []);
  return (
    <div className="screen voices">
      <h1>Voices</h1>
      <p className="hint lead">Galla tells people apart by their voiceprint, computed on this laptop;
        no audio or voiceprint leaves it. The shopkeeper's voice is learned once; customers are
        picked up as they speak.</p>
      {voices && !voices.ready && (
        <p className="warn">Voiceprints are not available on the server: {voices.error}</p>
      )}
      <EnrolPanel />
      <LivePanel />
      <RecordingPanel />
    </div>
  );
}

/* ------------------------------------------------------------------ 1. enrol shopkeeper */
function EnrolPanel() {
  const voices = useStore((s) => s.voices);
  const [rec, setRec] = useState<Awaited<ReturnType<typeof recordMic>> | null>(null);
  const [secs, setSecs] = useState(0);
  const [level, setLevel] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<EnrolQuality | null>(null);

  const finishRef = useRef<() => void>(() => undefined);
  useEffect(() => {
    if (!rec) return;
    const t = window.setInterval(() => {
      const s = rec.seconds();
      setSecs(s);
      if (s >= MAX_ENROL_S) finishRef.current();
    }, 250);
    return () => window.clearInterval(t);
  }, [rec]);

  const start = async () => {
    setError(null);
    setResult(null);
    stopListening();
    try {
      setRec(await recordMic(setLevel));
      setSecs(0);
    } catch (e) {
      setError((e as Error).name === "NotAllowedError"
        ? "Microphone permission was denied." : (e as Error).message);
    }
  };
  const save = async (pcm: Int16Array) => {
    setBusy(true);
    try {
      const r = await api.enroll(pcm);
      setResult(r.quality);
      useStore.setState({ voices: r });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const finish = () => {
    if (!rec) return;
    const pcm = rec.stop();
    setRec(null);
    setLevel(0);
    save(pcm);
  };
  finishRef.current = finish;
  const cancel = () => {
    rec?.stop();
    setRec(null);
    setLevel(0);
  };
  const upload = async (f: File | undefined) => {
    if (!f) return;
    setError(null);
    try {
      save(await decodeFile(f));
    } catch {
      setError("Couldn't read that file. Try a .wav, .m4a or .mp3 recording.");
    }
  };

  const q = result ?? voices?.shop_quality ?? null;
  return (
    <section className="panel">
      <h2>1 · Shopkeeper's voice</h2>
      {voices?.shop_enrolled && !rec ? (
        <p className="ok-line">✓ Saved: {q?.speech_seconds ?? voices.shop_seconds} s of speech
          {q && <> · consistency {q.consistency.toFixed(2)}</>}
          <span className="hint"> (survives restarts)</span></p>
      ) : !rec && <p>Not enrolled yet. Galla needs this to know who the shopkeeper is.</p>}
      {q?.warnings?.map((w) => <p key={w} className="warn">{w}</p>)}

      {rec ? (
        <div className="enrol-rec">
          <p><b>Shopkeeper only:</b> read these aloud the way you talk at the counter. No one else
            should speak. Stop after 30–60 s.</p>
          <ol className="script">{SCRIPT.map((l) => <li key={l}>{l}</li>)}</ol>
          <div className="rec-bar">
            <span className="rec-dot" /> {secs.toFixed(0)} s
            <LevelMeter level={level} speaking />
            <button className="primary" disabled={secs < MIN_ENROL_S || busy} onClick={finish}>
              {secs < MIN_ENROL_S ? `Keep talking (${Math.ceil(MIN_ENROL_S - secs)} s)` : "■ Stop and save"}
            </button>
            <button className="ghost" onClick={cancel}>Cancel</button>
          </div>
        </div>
      ) : (
        <div className="row">
          <button className="primary" disabled={!voices?.ready || busy} onClick={start}>
            ● {voices?.shop_enrolled ? "Record again" : "Record shopkeeper (30–60 s)"}
          </button>
          <label className={`ghost file${!voices?.ready || busy ? " disabled" : ""}`}>
            or upload a recording
            <input type="file" accept="audio/*,video/*" disabled={!voices?.ready || busy}
              onChange={(e) => { upload(e.target.files?.[0]); e.target.value = ""; }} />
          </label>
          {voices?.shop_enrolled && (
            <button className="link" disabled={busy}
              onClick={() => { if (window.confirm("Forget the shopkeeper's voice?")) api.forgetShop().then((v) => useStore.setState({ voices: v })); }}>
              Forget
            </button>
          )}
          {busy && <span className="hint">Learning the voice…</span>}
        </div>
      )}
      {error && <p className="warn">{error}</p>}
    </section>
  );
}

/* ------------------------------------------------------------------ 2. live test */
function LivePanel() {
  const { voices, mic, segments, status } = useStore();
  const on = mic.source !== null;
  type Heard = Pick<SpeakerDecision, "role" | "key" | "label"> & { clips: number; seconds: number };
  const heard = new Map<string, Heard>();
  for (const s of segments) {
    const k = s.key ?? "unknown";
    const h = heard.get(k) ?? { label: s.label, clips: 0, seconds: 0, key: s.key, role: s.role };
    h.clips += 1;
    h.seconds += s.duration;
    heard.set(k, h);
  }
  const colorOf = useSpeakerColor();
  return (
    <section className="panel">
      <h2>2 · Live test</h2>
      <p className="hint">Take turns: the shopkeeper and two or three others, a sentence or two
        each. The shopkeeper should always show as <b>Shopkeeper</b>, and each new person should get
        the next <b>Customer</b> number and keep it.</p>
      <div className="row">
        {mic.source === "mic" ? (
          <button className="primary stop" onClick={() => stopListening()}>■ Stop listening</button>
        ) : (
          <button className="primary" disabled={!voices?.ready || on}
            onClick={() => startListening().catch(() => undefined)}>🎙 Start listening</button>
        )}
        {on && <LevelMeter level={mic.level} speaking={mic.speaking} />}
        {on && <span className="hint">{mic.speaking ? "hearing speech…" : "waiting for speech"}</span>}
        <span className={`tag ${sttLabel(status?.stt) ? "ok" : ""}`}>
          {sttLabel(status?.stt) ? `text + carts: ${sttLabel(status?.stt)}` : `speakers only (${NO_STT_HINT})`}
        </span>
        <button className="link" onClick={() => {
          api.resetVoices().then((v) => useStore.setState({ voices: v, segments: [] }));
        }}>Clear customer voices</button>
      </div>
      {!voices?.shop_enrolled && voices?.ready && (
        <p className="warn">Enroll the shopkeeper first, or everyone (including them) will be a customer.</p>
      )}
      {mic.error && <p className="warn">{mic.error}</p>}
      {heard.size > 0 && (
        <div className="heard">
          {[...heard.values()].map((h) => (
            <span key={h.label + h.key} className="heard-item">
              <SpeakerChip d={h} color={colorOf(h)} />
              {h.clips} × · {h.seconds.toFixed(0)} s
            </span>
          ))}
        </div>
      )}
      {segments.length > 0 && (
        <ol className="segs long">{[...segments].reverse().map((s) => <SegmentRow key={s.id} s={s} />)}</ol>
      )}
      <p className="hint small">Thresholds: same voice ≥ {voices?.thresholds.match ?? "–"}, new voice
        &lt; {voices?.thresholds.new ?? "–"} (change with SPEAKER_MATCH / SPEAKER_NEW in .env).</p>
    </section>
  );
}

/* ------------------------------------------------------------------ 3. test a recording */
const TIMELINE_COLORS: Color[] = ["blue", "green", "orange", "purple", "teal", "pink"];

function RecordingPanel() {
  const voices = useStore((s) => s.voices);
  const mic = useStore((s) => s.mic);
  const [pcm, setPcm] = useState<Int16Array | null>(null);
  const [name, setName] = useState("");
  const [result, setResult] = useState<LabelResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [aloud, setAloud] = useState(true);
  const input = useRef<HTMLInputElement>(null);

  const load = async (f: File | undefined) => {
    if (!f) return;
    setError(null);
    setResult(null);
    setBusy(true);
    try {
      const p = await decodeFile(f);
      setPcm(p);
      setName(f.name);
      setResult(await api.labelRecording(p));
    } catch (e) {
      setError((e as Error).message.includes("decode") || (e as Error).name === "EncodingError"
        ? "Couldn't read that file. Try a .wav, .m4a or .mp3 recording." : (e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const color = (key: string | null, role: string): string => {
    if (role === "shop") return "shop";
    if (!key) return "unknown";
    const n = Number(key.replace(/\D/g, "")) || 1;
    return `c-${TIMELINE_COLORS[(n - 1) % TIMELINE_COLORS.length]}`;
  };

  return (
    <section className="panel">
      <h2>3 · Test a recording</h2>
      <p className="hint">Record a role-play at the counter on a phone (any format), then load it
        here to see who Galla thinks spoke when. Click a row to hear that stretch.</p>
      <div className="row">
        <button className="primary" disabled={!voices?.ready || busy} onClick={() => input.current?.click()}>
          {busy ? "Listening…" : "Load a recording"}
        </button>
        <input ref={input} type="file" accept="audio/*,video/*" hidden
          onChange={(e) => { load(e.target.files?.[0]); e.target.value = ""; }} />
        {pcm && <span className="hint">{name} · {(pcm.length / RATE).toFixed(1)} s</span>}
        {pcm && (mic.source === "file" ? (
          <button className="primary stop" onClick={() => stopListening()}>■ Stop</button>
        ) : (
          <>
            <button className="ghost" disabled={mic.source !== null}
              title="Stream it through the live path: speaker labels, and text and carts if a speech-to-text key is set"
              onClick={() => replayRecording(pcm, aloud).catch(() => undefined)}>
              ▶ Play into the counter
            </button>
            <label className="toggle inline"><input type="checkbox" checked={aloud}
              onChange={(e) => setAloud(e.target.checked)} /> play aloud</label>
          </>
        ))}
        {mic.source === "file" && <span className="hint">{Math.round(mic.progress * 100)}% · watch the Counter tab</span>}
      </div>
      {error && <p className="warn">{error}</p>}
      {result && pcm && (
        <>
          {!result.shop_enrolled && <p className="warn">No shopkeeper enrolled, so everyone shows as a customer.</p>}
          <div className="timeline" title="Who spoke when">
            {result.segments.map((s, i) => (
              <button key={i} className={`tl ${color(s.key, s.role)}`}
                style={{ left: `${(s.start / result.duration) * 100}%`, width: `${Math.max(0.4, (s.duration / result.duration) * 100)}%` }}
                title={`${s.label} · ${s.start.toFixed(1)}–${s.end.toFixed(1)} s`}
                onClick={() => playPcm(pcm, s.start, s.end)} />
            ))}
          </div>
          <div className="heard">
            {result.speakers.map((sp) => (
              <span key={sp.label} className="heard-item">
                <span className={`spk ${color(sp.key, sp.key === "shop" ? "shop" : sp.key ? "customer" : "unknown")}`}>{sp.label}</span>
                {sp.clips} × · {sp.seconds.toFixed(0)} s
              </span>
            ))}
          </div>
          <table className="segtable">
            <thead><tr><th>time</th><th>speaker</th><th>why</th><th>score</th><th>top scores</th><th /></tr></thead>
            <tbody>
              {result.segments.map((s, i) => (
                <tr key={i} onClick={() => playPcm(pcm, s.start, s.end)}>
                  <td>{s.start.toFixed(1)}–{s.end.toFixed(1)} s</td>
                  <td><span className={`spk ${color(s.key, s.role)}`}>{s.label}</span></td>
                  <td>{REASONS[s.reason] ?? s.reason}</td>
                  <td>{s.score ? s.score.toFixed(2) : "–"}</td>
                  <td className="muted">{Object.entries(s.scores).map(([k, v]) => `${k} ${v.toFixed(2)}`).join(", ")}</td>
                  <td><button className="link" onClick={(e) => { e.stopPropagation(); playPcm(pcm, s.start, s.end); }}>▶</button></td>
                </tr>
              ))}
            </tbody>
          </table>
          <button className="link" onClick={() => stopPlayback()}>stop sound</button>
        </>
      )}
    </section>
  );
}
