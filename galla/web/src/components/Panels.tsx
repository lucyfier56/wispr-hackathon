import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { money } from "../format";
import { useStore } from "../store";
import type { Color, Status, TranscriptLine } from "../types";

/* ------------------------------------------------------------------ status chips */
type Chip = { label: string; value: string; tone: "ok" | "off" | "pending" };

function chipsFor(s: Status | null): Chip[] {
  if (!s) return [];
  return [
    {
      label: "Live mic",
      value: s.live_mic_ready ? "Sarvam" : s.pending.stt ? "key set · next build" : "key not set",
      tone: s.live_mic_ready ? "ok" : s.pending.stt ? "pending" : "off",
    },
    {
      label: "Parser",
      value: s.parser === "rules" ? (s.llm_key_set ? "rules · LLM next build" : "rules · LLM key not set")
        : "LLM + rules",
      tone: s.parser === "rules" ? (s.llm_key_set ? "pending" : "off") : "ok",
    },
    { label: "Voice", value: s.tts === "sarvam" ? "Sarvam" : "browser", tone: "ok" },
    {
      label: "Speakers",
      value: s.diarization ? "ElevenLabs" : s.pending.diarization ? "key set · next build" : "demo labels",
      tone: s.diarization ? "ok" : s.pending.diarization ? "pending" : "off",
    },
  ];
}

export function StatusChips() {
  const status = useStore((s) => s.status);
  const connected = useStore((s) => s.connected);
  return (
    <div className="chips">
      <span className={`chip ${connected ? "ok" : "off"}`} title="Connection to the Galla server">
        <i className="dot" />{connected ? "connected" : "reconnecting…"}
      </span>
      {chipsFor(status).map((c) => (
        <span key={c.label} className={`chip ${c.tone}`}><b>{c.label}</b> {c.value}</span>
      ))}
    </div>
  );
}

/* ------------------------------------------------------------------ demo controls */
export function ControlBar() {
  const { demo, scenarios, speed, scenario, status, setPrefs } = useStore();
  const [busy, setBusy] = useState(false);
  const run = async () => {
    setBusy(true);
    try {
      await api.startDemo(scenario, speed);
    } finally {
      setBusy(false);
    }
  };
  const current = scenarios.find((s) => s.name === scenario);
  return (
    <div className="controls">
      <div className="control-group">
        {demo.running ? (
          <button className="primary stop" onClick={() => api.stopDemo()}>■ Stop demo</button>
        ) : (
          <button className="primary" disabled={busy} onClick={run}>▶ Run demo</button>
        )}
        <select value={demo.running && demo.scenario ? demo.scenario : scenario}
          disabled={demo.running} onChange={(e) => setPrefs({ scenario: e.target.value })}
          aria-label="Demo scenario">
          {scenarios.map((s) => <option key={s.name} value={s.name}>{s.title}</option>)}
        </select>
        <select value={speed} onChange={(e) => setPrefs({ speed: Number(e.target.value) })}
          aria-label="Demo speed">
          {[0.5, 1, 1.5, 2, 3].map((v) => <option key={v} value={v}>{v}×</option>)}
        </select>
        {demo.running && <span className="progress">line {demo.step} of {demo.total}</span>}
      </div>
      <div className="control-group">
        <button className="ghost" disabled={!status?.live_mic_ready}
          title={status?.live_mic_ready ? "Start listening" : "Live mic needs SARVAM_API_KEY (coming in the next build)"}>
          🎙 Start mic
        </button>
        <button className="ghost" onClick={() => {
          if (window.confirm("Clear all carts, bills, khata and payments?")) api.reset();
        }}>↺ Reset</button>
      </div>
      {current && !demo.running && <p className="hint">{current.description}</p>}
    </div>
  );
}

/* ------------------------------------------------------------------ transcript */
function speakerName(role: TranscriptLine["speaker_role"], key: string | null): string {
  if (role === "shop") return "Shopkeeper";
  if (role === "customer" && key) return `Customer ${key.replace(/\D/g, "") || ""}`.trim();
  return "Unknown";
}

export function Transcript() {
  const { transcript, partial, carts } = useStore();
  const list = useRef<HTMLOListElement>(null);
  useEffect(() => {
    if (list.current) list.current.scrollTop = list.current.scrollHeight;
  }, [transcript, partial]);
  const colorFor = (key: string | null): Color | null =>
    carts.find((c) => c.customer_key === key)?.color ?? null;
  const lines = transcript.slice(-8);
  return (
    <section className="panel transcript">
      <h2>Live transcript</h2>
      {lines.length === 0 && !partial && (
        <p className="empty">Press <b>Run demo</b> to hear a counter rush, or try a line below.</p>
      )}
      <ol ref={list}>
        {lines.map((t) => {
          const color = t.color ?? (t.speaker_role === "customer" ? colorFor(t.customer_key) : null);
          return (
            <li key={t.id} className={`utt r-${t.speaker_role}${color ? ` c-${color}` : ""}`}>
              <span className="speaker">{speakerName(t.speaker_role, t.customer_key)}
                {t.cart_letter && <b> · {t.cart_letter}</b>}</span>
              <span className="text">{t.text}</span>
            </li>
          );
        })}
        {partial && (
          <li className={`utt partial r-${partial.speaker_role}${colorFor(partial.customer_key)
            ? ` c-${colorFor(partial.customer_key)}` : ""}`}>
            <span className="speaker">{speakerName(partial.speaker_role, partial.customer_key)}</span>
            <span className="text">{partial.text}<i className="caret" /></span>
          </li>
        )}
      </ol>
    </section>
  );
}

/* ------------------------------------------------------------------ reply bubble */
export function ReplyBubble() {
  const reply = useStore((s) => s.reply);
  const [fresh, setFresh] = useState(false);
  useEffect(() => {
    if (!reply) return;
    setFresh(true);
    const t = window.setTimeout(() => setFresh(false), 2500);
    return () => window.clearTimeout(t);
  }, [reply]);
  return (
    <section className={`panel reply${fresh ? " fresh" : ""}`}>
      <h2>Galla says</h2>
      {reply ? (
        <>
          <p className="said" lang={reply.lang}>{reply.text}</p>
          {reply.text !== reply.text_en && <p className="said-en">{reply.text_en}</p>}
        </>
      ) : (
        <p className="empty">Galla speaks when a bill closes, credit is written, or a question is asked.</p>
      )}
    </section>
  );
}

/* ------------------------------------------------------------------ which customer? */
export function Tray() {
  const clarifications = useStore((s) => s.clarifications);
  if (clarifications.length === 0) return null;
  return (
    <section className="panel tray">
      <h2>Needs an answer</h2>
      {clarifications.map((c) => (
        <div key={c.id} className="question">
          <p className="q">{c.question}</p>
          {c.kind === "utterance" && c.text && <p className="quote">“{c.text}”</p>}
          {c.kind === "payment" && c.amount != null && <p className="quote">{money(c.amount)} received</p>}
          <div className="answers">
            {c.options.map((o) => (
              <button key={o.cart_id} className={`answer c-${o.color}`}
                onClick={() => api.resolve(c.id, o.cart_id)}>
                <span className="badge sm">{o.letter}</span> {o.color} · {money(o.total)}
              </button>
            ))}
            {c.allow_new && <button className="answer" onClick={() => api.resolve(c.id, "new")}>+ New cart</button>}
          </div>
          <p className="hint">Or say the colour: “blue”, “green”{c.allow_new ? ", or “new”" : ""}.</p>
        </div>
      ))}
    </section>
  );
}

/* ------------------------------------------------------------------ payments */
export function PaymentPanel() {
  const { carts, payments, closing } = useStore();
  const [amount, setAmount] = useState("");
  const send = (value: number) => {
    if (value > 0) api.simulatePayment(value);
    setAmount("");
  };
  const letterOf = (cartId: string | null) =>
    cartId ? (carts.find((c) => c.id === cartId) ?? closing[cartId]?.cart)?.letter : undefined;
  const recent = payments.slice(0, 5);
  return (
    <section className="panel payments">
      <h2>UPI payment simulator</h2>
      <form className="pay-form" onSubmit={(e) => { e.preventDefault(); send(Number(amount)); }}>
        <span className="rupee">₹</span>
        <input inputMode="decimal" placeholder="amount received" value={amount}
          onChange={(e) => setAmount(e.target.value.replace(/[^\d.]/g, ""))} />
        <button type="submit" className="primary" disabled={!Number(amount)}>Send</button>
      </form>
      {carts.length > 0 && (
        <div className="quick">
          {carts.map((c) => (
            <button key={c.id} className={`quick-pay c-${c.color}`} onClick={() => send(c.total_rounded)}
              title={`Simulate ₹${c.total_rounded} arriving`}>
              {money(c.total_rounded)} <small>{c.letter}</small>
            </button>
          ))}
        </div>
      )}
      {recent.length > 0 && (
        <ul className="pay-list">
          {recent.map((p) => (
            <li key={p.id} className={`pay s-${p.status}`}>
              <span className="amt">{money(p.amount)}</span>
              {p.status === "matched" && <span className="tag ok">closed cart {p.letter ?? letterOf(p.matched_cart_id) ?? ""}</span>}
              {p.status === "ambiguous" && <span className="tag warn">which cart?</span>}
              {p.status === "unmatched" && (
                <>
                  <span className="tag warn">no matching bill</span>
                  {carts.length > 0 && (
                    <select defaultValue="" onChange={(e) => e.target.value && api.assignPayment(p.id, e.target.value)}
                      aria-label="Attach to cart">
                      <option value="" disabled>attach to…</option>
                      {carts.map((c) => <option key={c.id} value={c.id}>Cart {c.letter} · {money(c.total)}</option>)}
                    </select>
                  )}
                </>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/* ------------------------------------------------------------------ today */
export function SummaryCard() {
  const s = useStore((st) => st.summary);
  return (
    <section className="panel summary">
      <h2>Today</h2>
      <p className="big">{money(s.total)}</p>
      <div className="tiles">
        <div><span>UPI</span><b>{money(s.upi)}</b></div>
        <div><span>Cash</span><b>{money(s.cash)}</b></div>
        <div><span>Khata</span><b>{money(s.credit)}</b></div>
      </div>
      <p className="meta">
        {s.bills} bill{s.bills === 1 ? "" : "s"}
        {s.unmatched_count > 0 && <> · <span className="warn-text">{s.unmatched_count} payment{s.unmatched_count === 1 ? "" : "s"} not matched ({money(s.unmatched_amount)})</span></>}
      </p>
    </section>
  );
}

/* ------------------------------------------------------------------ try a line */
const SAMPLES: { role: string; key: string | null; text: string }[] = [
  { role: "customer", key: "cust1", text: "Anna, rendu paal packet, oru Maggi" },
  { role: "customer", key: "cust2", text: "Bhaiya, aadha kilo cheeni, bees rupaye ka dhaniya" },
  { role: "shop", key: null, text: "Haan, do doodh, ek Maggi" },
  { role: "customer", key: "cust1", text: "Illa, moonu paal" },
  { role: "shop", key: null, text: "Ravi anna ka khaate mein likh do" },
  { role: "shop", key: null, text: "cash mila" },
  { role: "shop", key: null, text: "Aaj ka total?" },
  { role: "unknown", key: null, text: "Oru bread packet" },
];

const SPEAKERS = [
  { value: "cust1", label: "Customer 1" },
  { value: "cust2", label: "Customer 2" },
  { value: "cust3", label: "Customer 3" },
  { value: "shop", label: "Shopkeeper" },
  { value: "unknown", label: "Unknown speaker" },
];

export function TestConsole() {
  const [speaker, setSpeaker] = useState("cust1");
  const [text, setText] = useState("");
  const send = (sp: string, t: string) => {
    if (!t.trim()) return;
    const role = sp === "shop" ? "shop" : sp === "unknown" ? "unknown" : "customer";
    api.utterance(role, t.trim(), role === "customer" ? sp : null);
    setText("");
  };
  return (
    <details className="panel console">
      <summary>Try a line without the mic <span>(testing only — at the counter, nobody types)</span></summary>
      <form onSubmit={(e) => { e.preventDefault(); send(speaker, text); }}>
        <select value={speaker} onChange={(e) => setSpeaker(e.target.value)} aria-label="Speaker">
          {SPEAKERS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
        </select>
        <input value={text} onChange={(e) => setText(e.target.value)}
          placeholder="e.g. rendu paal packet, oru Maggi" />
        <button type="submit" className="primary" disabled={!text.trim()}>Say it</button>
      </form>
      <div className="samples">
        {SAMPLES.map((s) => (
          <button key={s.text} className="sample" onClick={() => send(s.key ?? s.role, s.text)}
            title={`Say as ${SPEAKERS.find((x) => x.value === (s.key ?? s.role))?.label}`}>
            <small>{SPEAKERS.find((x) => x.value === (s.key ?? s.role))?.label}</small> {s.text}
          </button>
        ))}
      </div>
    </details>
  );
}
