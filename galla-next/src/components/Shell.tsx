"use client";
import { useEffect, useState } from "react";
import { GallaApp } from "./GallaApp";
import { DemoPanel, FlowList, startFlow } from "./DemoPanel";
import { FLOWS } from "@/demo/flows";

let booted = false;

/** On a laptop: the phone in a frame with the demo tools beside it. On a phone: the app, full screen. */
export function Shell() {
  const [mode, setMode] = useState<"desk" | "phone" | null>(null);
  const [scale, setScale] = useState(1);
  useEffect(() => {
    const mq = window.matchMedia("(min-width: 760px)");
    const fit = () => {
      setMode(mq.matches ? "desk" : "phone");
      setScale(Math.min(1, (window.innerHeight - 48) / 844));
    };
    fit();
    mq.addEventListener("change", fit);
    window.addEventListener("resize", fit);
    const h = location.hash.slice(1);
    const f = FLOWS.find((x) => x.id === h);
    if (f && !booted) void startFlow(f);
    booted = true;
    return () => {
      mq.removeEventListener("change", fit);
      window.removeEventListener("resize", fit);
    };
  }, []);
  if (!mode) return null;
  if (mode === "phone") return <GallaApp framed={false} />;
  return (
    <div className="desk">
      <div className="col flowcol">
        <div className="brand">Galla</div>
        <div className="brand-sub">Voice billing for the kirana counter. Prototype, 22 flows</div>
        <FlowList />
      </div>
      <div style={{ width: 414 * scale, height: 844 * scale, position: "sticky", top: 24 }}>
        <div className="phone" style={{ transform: `scale(${scale})`, transformOrigin: "0 0", width: 414 }}>
          <div className="vp">
            <GallaApp framed />
          </div>
        </div>
      </div>
      <div className="col">
        <DemoPanel />
      </div>
    </div>
  );
}
