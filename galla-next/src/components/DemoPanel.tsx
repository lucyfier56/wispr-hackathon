"use client";
import { useEffect, useState } from "react";
import { create } from "zustand";
import { FLOWS, STAGES, backOnline, type Ctx, type Flow } from "@/demo/flows";
import { canHear, inject, onQueueChange, queueLength, waitForQueue } from "@/agent/runtime";
import { markOnboarded, seedSampleDay, wipe } from "@/lib/seed";
import { setUI, useUI } from "@/lib/ui";
import type { Lang } from "@/lib/db";
import { isListening, stopListening } from "@/listen/listener";

interface DemoState {
  flow: Flow | null;
  stepI: number;
  ctx: Ctx;
  running: boolean;
  note: string;
  set: (p: Partial<DemoState>) => void;
}
export const useDemo = create<DemoState>((set) => ({ flow: null, stepI: 0, ctx: {}, running: false, note: "", set: (p) => set(p) }));
const demo = () => useDemo.getState();

let seeding: Promise<void> = Promise.resolve();
export function startFlow(f: Flow) {
  seeding = seeding.then(() => seedFlow(f)).catch(() => {});
  return seeding;
}
async function seedFlow(f: Flow) {
  if (isListening()) await stopListening({ remember: false }); // scripted flows and the live mic don't mix
  demo().set({ flow: f, stepI: 0, ctx: {}, running: true, note: "" });
  await waitForQueue();
  const ctx: Ctx = {};
  await f.seed(ctx);
  demo().set({ ctx, running: false });
  try {
    history.replaceState(null, "", "#" + f.id);
  } catch {}
}

async function doStep(i: number) {
  const { flow, stepI, ctx, running } = demo();
  if (!flow || i !== stepI || running) return;
  const s = flow.steps[i];
  demo().set({ running: true, note: "" });
  try {
    if (s.ev) {
      const ok = inject(s.ev);
      if (!ok) demo().set({ note: "Galla can't hear right now, so that line was lost (like at a real counter)" });
      await waitForQueue();
    }
    if (s.tap) await s.tap(ctx);
  } finally {
    demo().set({ stepI: i + 1, running: false });
  }
}

export function FlowList() {
  const flow = useDemo((s) => s.flow);
  return (
    <nav className="flows" aria-label="Flows">
      {STAGES.map((st, i) => (
        <div key={st} style={{ display: "contents" }}>
          <div className="stg">{st}</div>
          {FLOWS.filter((f) => f.st === i).map((f) => (
            <button key={f.id} aria-current={flow?.id === f.id} onClick={() => startFlow(f)}>
              {f.n}
            </button>
          ))}
        </div>
      ))}
    </nav>
  );
}

function FlowSelect() {
  const flow = useDemo((s) => s.flow);
  return (
    <select className="fsel" value={flow?.id ?? ""} onChange={(e) => { const f = FLOWS.find((x) => x.id === e.target.value); if (f) startFlow(f); }} aria-label="Flow">
      <option value="" disabled>
        Pick a flow…
      </option>
      {STAGES.map((st, i) => (
        <optgroup key={st} label={st}>
          {FLOWS.filter((f) => f.st === i).map((f) => (
            <option key={f.id} value={f.id}>
              {f.n}
            </option>
          ))}
        </optgroup>
      ))}
    </select>
  );
}

function FlowSteps() {
  const { flow, stepI, running, note } = useDemo();
  if (!flow)
    return (
      <div className="panel">
        <h3>Drive the counter</h3>
        <div className="goal">Pick one of the 22 flows to set the scene, then tap what the customer or shopkeeper says. Or type your own lines below.</div>
      </div>
    );
  const idx = FLOWS.indexOf(flow);
  return (
    <div className="panel">
      <h3>{flow.n}</h3>
      <div className="goal">{flow.goal}</div>
      <div className="chips">
        {flow.steps.map((s, i) => (
          <button
            key={i}
            className={`chip${i < stepI ? " done" : ""}${i === stepI && !running ? " next" : ""}${i === stepI && running ? " run" : ""}`}
            disabled={i > stepI || (running && i === stepI)}
            onClick={() => doStep(i)}
          >
            <span className="no">{i < stepI ? "✓" : i === stepI && running ? "" : i + 1}</span>
            <span>
              <span className="w">{s.w}</span>
              <div className="x">{s.x}</div>
              {s.n && <div className="nt">{s.n}</div>}
            </span>
          </button>
        ))}
      </div>
      {note && <div className="err">{note}</div>}
      <div className="pfoot">
        <button onClick={() => startFlow(flow)}>Restart this flow</button>
        {stepI >= flow.steps.length && idx < FLOWS.length - 1 && (
          <button onClick={() => startFlow(FLOWS[idx + 1])}>Next flow: {FLOWS[idx + 1].n}</button>
        )}
      </div>
    </div>
  );
}

const SPEAKERS = [
  ["customer_1", "Customer 1"],
  ["customer_2", "Customer 2"],
  ["customer_3", "Customer 3"],
  ["customer_4", "Customer 4"],
  ["shopkeeper", "Shopkeeper"],
  ["unknown", "Unclear speaker"],
  ["background", "TV / background"],
] as const;

function FreeTools() {
  const [speaker, setSpeaker] = useState<string>("customer_1");
  const [lang, setLang] = useState<Lang>("Hindi");
  const [text, setText] = useState("");
  const [amt, setAmt] = useState("");
  const [q, setQ] = useState(0);
  const { mic, agentError } = useUI();
  useEffect(() => {
    const off = onQueueChange(() => setQ(queueLength()));
    return () => {
      off();
    };
  }, []);
  const send = () => {
    if (!text.trim()) return;
    if (!canHear()) return alertLost();
    inject({ type: "speech", speaker, lang, text: text.trim() });
    setText("");
  };
  const alertLost = () => useDemo.getState().set({ note: "Galla can't hear right now, so that line was lost" });
  return (
    <>
      <div className="tool">
        <h4>Say a line at the counter</h4>
        <div className="rowf">
          <select value={speaker} onChange={(e) => setSpeaker(e.target.value)} aria-label="Speaker">
            {SPEAKERS.map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
          <select value={lang} onChange={(e) => setLang(e.target.value as Lang)} aria-label="Language">
            <option>Hindi</option>
            <option>English</option>
          </select>
        </div>
        <div className="rowf">
          <input
            type="text"
            placeholder="Bhaiya, do doodh packet, ek Maggi"
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            aria-label="What was said"
          />
          <button className="b" onClick={send} disabled={!text.trim()}>
            Say
          </button>
        </div>
        <div className="note">This is the mock boundary: the line goes in as a diarized transcript. The model, tools, bills and khata are real.</div>
      </div>
      <div className="tool">
        <h4>UPI payment arrives</h4>
        <div className="rowf">
          <input type="number" placeholder="₹" value={amt} onChange={(e) => setAmt(e.target.value)} aria-label="Amount" min={1} />
          <button
            className="b"
            disabled={!(+amt > 0)}
            onClick={() => {
              inject({ type: "payment", amount: +amt });
              setAmt("");
            }}
          >
            Send ₹{amt || "…"}
          </button>
        </div>
      </div>
      <div className="tool">
        <h4>Phone conditions</h4>
        <div className="tg">
          <button className="b s" onClick={() => setUI({ mic: mic === "blocked" ? (isListening() ? "on" : "paused") : "blocked" })}>
            {mic === "blocked" ? "Unblock mic" : "Block mic"}
          </button>
          <button className="b s" onClick={() => (mic === "offline" ? backOnline() : setUI({ mic: "offline", offlineSince: Date.now() }))}>
            {mic === "offline" ? "Back online" : "Go offline"}
          </button>
          <button className="b s" onClick={() => setUI({ mic: mic === "nokey" ? (isListening() ? "on" : "paused") : "nokey" })}>
            {mic === "nokey" ? "Speech key on" : "No speech key"}
          </button>
        </div>
      </div>
      <div className="tool">
        <h4>Data on this phone</h4>
        <div className="tg">
          <button className="b s" onClick={async () => { await wipe(); await markOnboarded(true); await seedSampleDay(); useDemo.getState().set({ flow: null }); }}>
            Load a sample day
          </button>
          <button className="b s" onClick={async () => { await wipe(); await markOnboarded(false); useDemo.getState().set({ flow: null }); }}>
            Start fresh
          </button>
        </div>
        <div className="note">Bills, khata and items live in this browser (IndexedDB). Nothing is stored on a server.</div>
      </div>
      <div className="qstat">{q > 0 ? `Galla is working through ${q} event${q > 1 ? "s" : ""}…` : ""}</div>
      {agentError && <div className="err">Model error: {agentError}</div>}
    </>
  );
}

export function DemoPanel({ compact }: { compact?: boolean }) {
  return (
    <div>
      {compact && <FlowSelect />}
      {!compact && <div className="fselwrap"><FlowSelect /></div>}
      <FlowSteps />
      <FreeTools />
    </div>
  );
}
