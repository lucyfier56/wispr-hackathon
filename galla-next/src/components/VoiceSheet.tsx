"use client";
import { useEffect, useRef, useState } from "react";
import { recordShopkeeper, forgetShopkeeper, type Recording } from "@/listen/listener";
import { getSetting } from "@/lib/db";
import { setUI } from "@/lib/ui";
import { useLiveQuery } from "dexie-react-hooks";

const LINES = [
  "Haan, do doodh, ek Maggi. Aadha kilo cheeni, bees rupaye ka dhaniya.",
  "Cash mila. Ravi bhaiya ke khaate mein likh do. Aaj ka total kitna hua?",
  "Chhe ande, ek dahi, ek bread. Sau ka note diya, tees wapas.",
];
const NEED = 20; // seconds

/** Teach Galla the shopkeeper's voice, so their lines come back labelled "You". */
export function VoiceSheet() {
  const known = useLiveQuery(async () => (await getSetting<string[]>("voice:shopIds", [])).length > 0, []);
  const [rec, setRec] = useState<Recording | null>(null);
  const [phase, setPhase] = useState<"idle" | "rec" | "saving" | "done" | "error">("idle");
  const [secs, setSecs] = useState(0);
  const [err, setErr] = useState("");
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => () => {
    if (timer.current) clearInterval(timer.current);
  }, []);

  const start = async () => {
    setErr("");
    try {
      const r = await recordShopkeeper();
      setRec(r);
      setPhase("rec");
      timer.current = setInterval(() => setSecs(r.seconds()), 200);
    } catch (e) {
      setErr((e as Error).message);
      setPhase("error");
    }
  };
  const stop = async () => {
    if (!rec) return;
    if (timer.current) clearInterval(timer.current);
    setPhase("saving");
    try {
      await rec.stop();
      setPhase("done");
    } catch (e) {
      setErr((e as Error).message);
      setPhase("error");
    }
    setRec(null);
  };
  const close = () => {
    if (rec) rec.cancel();
    setUI({ sheet: null });
  };

  return (
    <>
      <div className="scrim" onClick={close} />
      <div className="sheet" role="dialog" aria-label="Your voice">
        <div className="grab" />
        <div className="why">Your voice</div>
        <h4>{phase === "done" ? "Galla knows your voice" : "Teach Galla your voice"}</h4>
        {phase === "idle" && (
          <>
            <div className="qt">
              Talk alone for about {NEED} seconds, the way you do at the counter. Then your repeat-backs, “cash mila” and “khaate mein” are
              always read as yours, and every other voice gets its own bill.
            </div>
            {known && <div className="hint">Galla already knows a voice on this phone. Recording again replaces it.</div>}
            <button className="btn p" onClick={start}>
              Start recording
            </button>
            {known && (
              <button className="btn s" style={{ marginTop: 8 }} onClick={async () => { await forgetShopkeeper(); setUI({ sheet: null }); }}>
                Forget my voice
              </button>
            )}
          </>
        )}
        {phase === "rec" && (
          <>
            <div className="qt">Read these out, or just talk:</div>
            {LINES.map((l) => (
              <div key={l} className="hint" style={{ fontSize: 16, color: "var(--ink)" }}>
                “{l}”
              </div>
            ))}
            <div style={{ height: 6, background: "rgba(31,27,22,.08)", borderRadius: 3, margin: "14px 0" }}>
              <div style={{ height: 6, borderRadius: 3, background: "var(--acc)", width: `${Math.min(100, (secs / NEED) * 100)}%` }} />
            </div>
            <button className="btn p" onClick={stop} disabled={secs < 8}>
              {secs < NEED ? `Recording… ${Math.floor(secs)} s` : "Done"}
            </button>
          </>
        )}
        {phase === "saving" && <div className="qt">Learning your voice…</div>}
        {phase === "done" && (
          <>
            <div className="qt">From now on Galla shows your lines as “You”. Audio was not kept, only a voice signature.</div>
            <button className="btn p" onClick={() => setUI({ sheet: null })}>
              Back to the counter
            </button>
          </>
        )}
        {phase === "error" && (
          <>
            <div className="qt">{err || "Something went wrong."}</div>
            <button className="btn p" onClick={() => { setPhase("idle"); setSecs(0); }}>
              Try again
            </button>
          </>
        )}
      </div>
    </>
  );
}
