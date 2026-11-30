"use client";
import { useLiveQuery } from "dexie-react-hooks";
import { useEffect, useRef, useState } from "react";
import { db, getSetting, setSetting, type Bill, type Line } from "@/lib/db";
import * as D from "@/lib/domain";
import {
  ago,
  billTitle,
  billTotal,
  blocked,
  clock,
  dayLabel,
  lineAmt,
  live,
  money,
  qtyText,
  startOfDay,
  wasText,
  type ItemMap,
} from "@/lib/format";
import { setUI, useUI } from "@/lib/ui";
import { usePrefs, type Prefs } from "@/lib/voice";
import { backOnline, playSampleRush, startListening } from "@/demo/flows";
import { SheetView } from "./Sheet";
import { isListening, serverStatus, stopListening, type ServerStatus } from "@/listen/listener";

// ---------------------------------------------------------------- icons
const Ic = {
  heard: (
    <svg className="mk" viewBox="0 0 16 16">
      <circle cx="8" cy="8" r="5.5" fill="none" stroke="#b9b0a2" strokeWidth="1.5" />
    </svg>
  ),
  ok: (
    <svg className="mk" viewBox="0 0 16 16">
      <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="#2747c7" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  unsure: (
    <svg className="mk" viewBox="0 0 16 16">
      <circle cx="8" cy="8" r="6.5" fill="#fbe7c2" />
      <text x="8" y="11.5" textAnchor="middle" fontSize="10" fontWeight="600" fill="#9a5b00">
        ?
      </text>
    </svg>
  ),
  paid: (
    <svg width="16" height="16" viewBox="0 0 16 16" style={{ verticalAlign: -3, marginRight: 6 }}>
      <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="#15803d" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  gear: (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5">
      <circle cx="10" cy="10" r="2.5" />
      <path d="M10 2.5v2M10 15.5v2M2.5 10h2M15.5 10h2M4.7 4.7l1.4 1.4M13.9 13.9l1.4 1.4M4.7 15.3l1.4-1.4M13.9 6.1l1.4-1.4" />
    </svg>
  ),
};
const TAB_IC: Record<string, string> = {
  Counter: "M3 7h16v11H3zM6 7V4h10v3",
  Today: "M4 18V9M10 18V4M16 18v-6",
  Khata: "M5 3h11a2 2 0 012 2v14H7a2 2 0 01-2-2zM5 17a2 2 0 012-2h11",
};

// ---------------------------------------------------------------- data
function useItems(): ItemMap {
  const items = useLiveQuery(() => db.items.toArray(), []);
  return Object.fromEntries((items ?? []).map((i) => [i.id, i]));
}

function useNow(ms = 15000) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), ms);
    return () => clearInterval(t);
  }, [ms]);
  return now;
}

function useKhata() {
  return useLiveQuery(async () => {
    const all = await db.khata.toArray();
    const m = new Map<string, { n: string; owe: number; last: number; entries: typeof all }>();
    for (const e of all) {
      const c = m.get(e.name) ?? { n: e.name, owe: 0, last: 0, entries: [] };
      c.owe += e.amount;
      c.last = Math.max(c.last, e.at);
      c.entries.push(e);
      m.set(e.name, c);
    }
    return [...m.values()].map((c) => ({ ...c, entries: c.entries.sort((a, b) => b.at - a.at) })).sort((a, b) => b.owe - a.owe);
  }, []);
}

function useToday() {
  return useLiveQuery(async () => {
    const from = startOfDay(Date.now());
    const closed = (await db.bills.where("closedAt").aboveOrEqual(from).toArray()).sort((a, b) => (b.closedAt ?? 0) - (a.closedAt ?? 0));
    const paid = closed.filter((b) => b.method !== "cancel");
    const by = (m: string) => paid.filter((b) => b.method === m).reduce((s, b) => s + (b.total ?? 0), 0);
    return { closed, total: paid.reduce((s, b) => s + (b.total ?? 0), 0), bills: paid.length, upi: by("upi"), cash: by("cash"), khata: by("khata") };
  }, []);
}

// ---------------------------------------------------------------- long-press
function useLongPress() {
  const t = useRef<ReturnType<typeof setTimeout> | null>(null);
  const fired = useRef(false);
  return (fn: () => void) => ({
    onPointerDown: () => {
      fired.current = false;
      t.current = setTimeout(() => {
        fired.current = true;
        fn();
      }, 450);
    },
    onPointerUp: () => t.current && clearTimeout(t.current),
    onPointerLeave: () => t.current && clearTimeout(t.current),
    onPointerCancel: () => t.current && clearTimeout(t.current),
    onContextMenu: (e: React.MouseEvent) => {
      e.preventDefault();
      if (t.current) clearTimeout(t.current);
      if (!fired.current) fn();
    },
  });
}

// ---------------------------------------------------------------- pieces
function Status() {
  const mic = useUI((s) => s.mic);
  const busy = useUI((s) => s.busy);
  const level = useUI((s) => s.level);
  const bars = (
    <span className="lvl">
      <b />
      <b />
      <b />
    </span>
  );
  const map = {
    on: ["", "Listening"],
    paused: ["off", "Paused"],
    demo: ["", "Sample rush"],
    blocked: ["off", "Not listening"],
    offline: ["off", "Offline"],
    nokey: ["off", "Sample only"],
  } as const;
  const [cls, label] = map[mic];
  return (
    <button
      className={`lis ${cls} ${busy && !cls ? "think" : ""}`}
      aria-live="polite"
      style={{ background: "none", border: 0, padding: 0, font: "inherit", cursor: "pointer", opacity: mic === "on" ? 0.75 + Math.min(0.25, level * 8) : 1 }}
      onClick={() => (mic === "on" ? void stopListening() : mic === "paused" || mic === "blocked" ? void startListening() : undefined)}
      title={mic === "on" ? "Tap to pause listening" : "Tap to start listening"}
    >
      {bars}
      {label}
    </button>
  );
}

function LineRow({ b, l, items, lang }: { b: Bill; l: Line; items: ItemMap; lang: Prefs["replyLang"] }) {
  const lp = useLongPress();
  const it = l.itemId ? items[l.itemId] : null;
  const loc = it ? (lang === "Hindi" ? it.name_hi : it.short) : l.heard;
  let en = it ? it.name_en : "Not in your items yet";
  if (l.status === "unsure" && it) en = `Heard “${l.heard ?? it.short}”, probably ${it.short}`;
  if (it?.learned) en = l.status === "ok" ? "Added to your items" : en;
  const amt = l.status === "new" && l.price == null && l.amount == null ? "—" : money(lineAmt(l));
  const [mountedAt] = useState(() => Date.now());
  const fresh = mountedAt - l.at < 1600;
  const cls = ["ln", fresh ? "fresh" : "", l.gone ? "gone" : "", l.status === "unsure" || l.status === "new" ? "amber" : ""].join(" ");
  const icon = l.status === "ok" ? Ic.ok : l.status === "unsure" || l.status === "new" ? Ic.unsure : Ic.heard;
  return (
    <div
      className={cls}
      data-line={`${b.id}:${l.id}`}
      {...lp(() => !l.gone && setUI({ sheet: { kind: "line", billId: b.id, lineId: l.id } }))}
    >
      {icon}
      <div className="n">
        {loc}
        <small>{en}</small>
      </div>
      <div className="q">
        {qtyText(l, items)}
        {l.was != null && <small>{wasText(l, items)}</small>}
      </div>
      <div className="a">{amt}</div>
    </div>
  );
}

function howClose(b: Bill, items: ItemMap) {
  const u = live(b).find((l) => l.status === "unsure" || l.status === "new");
  if (u) return `Confirm ${u.itemId && u.status === "unsure" ? items[u.itemId].short : u.heard} to take UPI`;
  return `Closes when ${money(billTotal(b))} arrives on UPI, or say cash or khata`;
}

function OpenBill({ b, items }: { b: Bill; items: ItemMap }) {
  const lang = usePrefs((s) => s.replyLang);
  const lp = useLongPress();
  return (
    <div className="bill" data-bill-open={b.id}>
      <div className="said">
        {b.said} · {b.lang} · {clock(b.at)}
      </div>
      <div className="t" {...lp(() => setUI({ sheet: { kind: "bill", billId: b.id } }))}>
        {billTitle(b, items)}
      </div>
      {b.lines.map((l) => (
        <LineRow key={`${l.id}:${l.at}`} b={b} l={l} items={items} lang={lang} />
      ))}
      <div className="tot">
        <span className="how">{howClose(b, items)}</span>
        <b>{money(billTotal(b))}</b>
      </div>
    </div>
  );
}

function rowMeta(b: Bill, now: number) {
  if (blocked(b)) return `${b.lang} · ${clock(b.at)} · 1 item to confirm`;
  const idle = Math.round((now - b.lastAt) / 60000);
  if (idle >= 10) return `${b.lang} · no activity for ${idle} min`;
  return `${b.lang} · ${clock(b.at)} · waiting for payment`;
}

function TodayCard({ t, label }: { t: { total: number; bills: number; upi: number; cash: number; khata: number }; label: string }) {
  return (
    <div className="card">
      <div className="k">{label}</div>
      <div className="fig">{money(t.total)}</div>
      <div className="sbar">
        <i style={{ flex: t.upi, background: "#2747c7" }} />
        <i style={{ flex: t.cash, background: "#8a847a" }} />
        <i style={{ flex: t.khata, background: "#c9bfae" }} />
      </div>
      <div className="kv">
        <span>
          <i className="sw" style={{ background: "#2747c7" }} />
          UPI
        </span>
        <b>{money(t.upi)}</b>
      </div>
      <div className="kv">
        <span>
          <i className="sw" style={{ background: "#8a847a" }} />
          {label.startsWith("Today") ? "Cash" : "Cash, should be in the drawer"}
        </span>
        <b>{money(t.cash)}</b>
      </div>
      <div className="kv">
        <span>
          <i className="sw" style={{ background: "#c9bfae" }} />
          Khata
        </span>
        <b>{money(t.khata)}</b>
      </div>
    </div>
  );
}

function closedMeta(b: Bill) {
  const t = clock(b.closedAt ?? b.at);
  if (b.method === "upi") return `Paid by UPI · ${t}`;
  if (b.method === "cash") return `Paid in cash · ${t}${b.cashGiven ? ` · gave back ${money(b.cashGiven - (b.total ?? 0))}` : ""}`;
  if (b.method === "khata") return `${b.khataNew ? "New khata" : "Khata"} · ${b.khataName}`;
  return `Cleared · ${t}`;
}

// ---------------------------------------------------------------- screens
function Counter() {
  const items = useItems();
  const now = useNow();
  const { mic, answer, focus, undoBillId } = useUI();
  const open = useLiveQuery(async () => (await db.bills.where("status").equals("open").toArray()).sort((a, b) => a.at - b.at), []);
  const loose = useLiveQuery(() => db.loose.toArray(), []);
  const checks = useLiveQuery(async () => (await db.payments.where("status").equals("check").toArray()).sort((a, b) => a.at - b.at), []);
  const today = useToday();
  const kh = useKhata();
  const balances = useLiveQuery(async () => {
    const ids = (today?.closed ?? []).filter((b) => b.method === "khata").map((b) => b.khataName!);
    const out: Record<string, number> = {};
    for (const n of ids) out[n] = await D.khataBalance(n);
    return out;
  }, [today]);
  if (!open || !today) return null;
  const done = today.closed.filter((b) => !b.history).slice(0, 3);
  const focusId = open.find((b) => b.id === focus) ? focus : open.length ? [...open].sort((a, b) => b.lastAt - a.lastAt)[0].id : null;
  const firstRun = today.closed.length === 0 && !(kh?.length);

  return (
    <>
      {mic === "paused" && (
        <div className="alert">
          <h4>Galla isn&apos;t listening</h4>
          <p>Start listening and keep the phone on the counter. Orders in Hindi, Hinglish or English become bills.</p>
          <button className="btn p" onClick={() => startListening()}>
            Start listening
          </button>
        </div>
      )}
      {mic === "blocked" && (
        <div className="alert">
          <h4>Galla can&apos;t hear the counter</h4>
          <p>Microphone access is off for this page. Open bills can still close when UPI arrives.</p>
          <button className="btn p" onClick={() => startListening()}>
            Allow microphone
          </button>
        </div>
      )}
      {mic === "offline" && (
        <div className="alert">
          <h4>No internet</h4>
          <p>Galla can&apos;t hear until it&apos;s back. Your bills are saved on this phone, and UPI matches will catch up.</p>
        </div>
      )}
      {mic === "nokey" && (
        <div className="alert">
          <h4>Live listening isn&apos;t set up</h4>
          <p>Speech key not set on this server (SARVAM_API_KEY). Everything else works, so try a sample rush.</p>
          <button className="btn p" onClick={() => playSampleRush()}>
            Play a sample rush
          </button>
        </div>
      )}
      {answer && (
        <div className="ans">
          <div className="k">{answer.k}</div>
          <div className="big">{answer.big}</div>
          <div className="s">{answer.s}</div>
        </div>
      )}
      {(checks ?? []).map((c) => (
        <button key={c.id} className="row warn" onClick={() => setUI({ sheet: { kind: "check", paymentId: c.id } })}>
          <span className="t">{money(c.amount)} on UPI</span>
          <span className="v" />
          <span className="m">{clock(c.at)} · no bill matched · tap to sort</span>
        </button>
      ))}
      {(loose ?? []).map((L) => (
        <button key={L.id} className="row warn" onClick={() => setUI({ sheet: { kind: "whose", looseId: L.id } })}>
          <span className="t">{L.itemId ? items[L.itemId]?.short : L.heard}</span>
          <span className="v">{L.itemId && items[L.itemId] ? money(L.amount ?? items[L.itemId].price * L.qty) : ""}</span>
          <span className="m">“{L.quote}” · not claimed yet</span>
        </button>
      ))}
      {open.map((b) =>
        b.id === focusId ? (
          <OpenBill key={b.id} b={b} items={items} />
        ) : (
          <button
            key={b.id}
            className={`row${now - b.lastAt >= 600000 ? " idle" : ""}`}
            onClick={() => setUI({ focus: b.id })}
          >
            <span className="t">{billTitle(b, items)}</span>
            <span className="v">{money(billTotal(b))}</span>
            <span className="m">{rowMeta(b, now)}</span>
          </button>
        ),
      )}
      {!open.length && !done.length && !answer && mic !== "nokey" && firstRun && (
        <div className="card" style={{ padding: 20 }}>
          <div style={{ fontSize: 20, fontWeight: 600, marginBottom: 6 }}>Ready for customers</div>
          <div style={{ color: "#5e554a" }}>Bills appear here as people order. Hindi, English or a mix all work.</div>
        </div>
      )}
      {!open.length && !done.length && !answer && mic !== "nokey" && !firstRun && (
        <>
          <TodayCard t={today} label={`Today, ${today.bills} bills`} />
          {!!kh?.filter((c) => c.owe > 0).length && (
            <div className="card">
              <div className="k">Owes the most</div>
              {kh
                .filter((c) => c.owe > 0)
                .slice(0, 3)
                .map((c) => (
                  <div className="kv" key={c.n}>
                    <span>{c.n}</span>
                    <b>{money(c.owe)}</b>
                  </div>
                ))}
            </div>
          )}
        </>
      )}
      {!!done.length && (
        <>
          <div className="grp">Done</div>
          {done.map((d) => (
            <div className="row done" key={d.id}>
              <span className="t">
                {d.method !== "cancel" && Ic.paid}
                {d.title}
              </span>
              <span className="v">{d.method === "cancel" ? "" : money(d.total ?? 0)}</span>
              <span className="m">
                {d.method === "khata" && balances?.[d.khataName!] != null
                  ? `${d.khataNew ? "New khata" : "Khata"} · ${d.khataName} owes ${money(balances[d.khataName!])}`
                  : closedMeta(d)}
                {undoBillId === d.id && (
                  <>
                    {" · "}
                    <button className="lk" onClick={() => D.undoClose(d.id)}>
                      Undo
                    </button>
                  </>
                )}
              </span>
            </div>
          ))}
        </>
      )}
    </>
  );
}

function Today() {
  const today = useToday();
  const checks = useLiveQuery(async () => (await db.payments.where("status").equals("check").toArray()).sort((a, b) => a.at - b.at), []);
  if (!today) return null;
  return (
    <>
      <TodayCard t={today} label={`${today.bills} bills`} />
      {checks?.length ? (
        checks.map((c) => (
          <button key={c.id} className="row warn" onClick={() => setUI({ sheet: { kind: "check", paymentId: c.id } })}>
            <span className="t">{money(c.amount)} on UPI to check</span>
            <span className="v" />
            <span className="m">{clock(c.at)} · no bill matched · tap to sort</span>
          </button>
        ))
      ) : (
        <div className="card" style={{ padding: "12px 16px" }}>
          <span style={{ color: "#15803d" }}>{Ic.paid}</span>
          Nothing to check. UPI and bills agree
        </div>
      )}
      {!!today.closed.length && (
        <div className="card" style={{ padding: "4px 16px" }}>
          {today.closed.map((b) => (
            <div className="kv" key={b.id}>
              <span className="ink">
                {b.method === "khata" ? b.khataName : b.title}
                <small>
                  {b.method === "khata"
                    ? `${b.title} · khata · ${clock(b.closedAt!)}`
                    : b.method === "upi"
                      ? `UPI · ${clock(b.closedAt!)}`
                      : b.method === "cash"
                        ? `Cash · ${clock(b.closedAt!)}`
                        : `Cleared · ${clock(b.closedAt!)}`}
                </small>
              </span>
              <b>{b.method === "cancel" ? "" : money(b.total ?? 0)}</b>
            </div>
          ))}
        </div>
      )}
    </>
  );
}

function Khata() {
  const kh = useKhata();
  const sel = useUI((s) => s.khataSel);
  if (!kh) return null;
  if (sel) {
    const c = kh.find((x) => x.n === sel);
    if (!c) return null;
    return (
      <>
        <div className="card">
          <div className="k">Owes</div>
          <div className="fig">{money(c.owe)}</div>
          <div style={{ color: "#5e554a", marginTop: 6 }}>Last activity {ago(c.last)}</div>
        </div>
        <div className="card" style={{ padding: "4px 16px" }}>
          {c.entries.map((e) => (
            <div className="kv" key={e.id}>
              <span className="ink">
                {e.note}
                <small>{dayLabel(e.at)}</small>
              </span>
              <b>{e.amount >= 0 ? `+${money(e.amount)}` : `−${money(-e.amount)}`}</b>
            </div>
          ))}
        </div>
        {c.owe > 0 && (
          <button className="btn s" onClick={() => setUI({ sheet: { kind: "repay", name: c.n } })}>
            Record a payment
          </button>
        )}
      </>
    );
  }
  if (!kh.length)
    return (
      <div className="card" style={{ padding: 20 }}>
        <div style={{ fontSize: 20, fontWeight: 600, marginBottom: 6 }}>No khata yet</div>
        <div style={{ color: "#5e554a" }}>Say “Ravi bhaiya ke khaate mein likh do” on a bill and Galla starts one.</div>
      </div>
    );
  return (
    <>
      <div className="card" style={{ padding: "4px 16px" }}>
        {kh.map((c) => (
          <div className="kv tap" key={c.n} onClick={() => setUI({ khataSel: c.n })}>
            <span className="ink">
              {c.n}
              <small>Last activity {ago(c.last)}</small>
            </span>
            <b>{money(c.owe)}</b>
          </div>
        ))}
      </div>
      <div className="grp">{money(kh.reduce((s, c) => s + Math.max(0, c.owe), 0))} owed in total</div>
    </>
  );
}

function Settings({ framed }: { framed: boolean }) {
  const p = usePrefs();
  const items = useLiveQuery(() => db.items.count(), []);
  const mic = useUI((s) => s.mic);
  const speakers = useUI((s) => s.speakers);
  const [st, setSt] = useState<ServerStatus | null>(null);
  useEffect(() => {
    void serverStatus().then(setSt);
  }, []);
  const voiceKnown = useLiveQuery(async () => (await getSetting<string[]>("voice:shopIds", [])).length > 0, []);
  const setP = async (patch: Partial<Prefs>) => {
    p.setPrefs(patch);
    for (const [k, v] of Object.entries(patch)) await setSetting(`pref:${k}`, v);
  };
  return (
    <>
      <div className="card" style={{ padding: "4px 16px" }}>
        <div className="kv">
          <span className="ink">Replies in</span>
          <span className="seg">
            {(["Hindi", "English"] as const).map((l) => (
              <button key={l} className={p.replyLang === l ? "on" : ""} onClick={() => setP({ replyLang: l })}>
                {l === "Hindi" ? "हिंदी" : "English"}
              </button>
            ))}
          </span>
        </div>
        <div className="kv">
          <span className="ink">Speak replies</span>
          <button className="toggle" onClick={() => setP({ speak: !p.speak })}>
            {p.speak ? "On" : "Off"}
          </button>
        </div>
        <div className="kv">
          <span className="ink">Sounds</span>
          <button className="toggle" onClick={() => setP({ sounds: !p.sounds })}>
            {p.sounds ? "On" : "Off"}
          </button>
        </div>
      </div>
      <div className="card" style={{ padding: "4px 16px" }}>
        <div className="kv">
          <span className="ink">
            Items<small>Teach new ones by saying a price</small>
          </span>
          <b>{items ?? ""}</b>
        </div>
        <div className="kv">
          <span className="ink">Shop name</span>
          <b>{p.shopName}</b>
        </div>
      </div>
      <div className="card" style={{ padding: "4px 16px" }}>
        <div className="kv tap" onClick={() => (isListening() ? void stopListening() : void startListening())}>
          <span className="ink">
            Listening<small>{mic === "on" ? "The mic is on while this screen is open" : "Tap to start the mic"}</small>
          </span>
          <button className="toggle">{mic === "on" ? "On" : "Off"}</button>
        </div>
        <div className="kv tap" onClick={() => setUI({ sheet: { kind: "voice" } })}>
          <span className="ink">
            Your voice<small>{voiceKnown ? "Galla knows it, so your lines show as “You”" : "Teach it once so Galla can tell you from customers"}</small>
          </span>
          <b>{voiceKnown ? "Known ›" : "Teach ›"}</b>
        </div>
      </div>
      <div className="card" style={{ padding: "4px 16px" }}>
        <div className="kv">
          <span className="ink">
            Speech<small>Sarvam, Hindi + English, romanised</small>
          </span>
          <b>{st ? (st.stt ? st.sttModel ?? "Sarvam" : "No key") : "…"}</b>
        </div>
        <div className="kv">
          <span className="ink">
            Telling voices apart<small>Speechmatics realtime</small>
          </span>
          <b>{st ? (!st.speakers ? "No key" : speakers === "live" ? "Live" : speakers === "connecting" ? "Connecting" : mic === "on" ? "Off, by loudness" : "Ready") : "…"}</b>
        </div>
        <div className="kv">
          <span className="ink">
            Spoken replies<small>{st?.tts ? "Sarvam voice" : "This phone's voice"}</small>
          </span>
          <b>{st?.tts ? "Sarvam" : "Phone"}</b>
        </div>
        <div className="kv">
          <span className="ink">
            Model<small>{st && !st.model ? "Key not set (AI_GATEWAY_API_KEY)" : "Vercel AI Gateway"}</small>
          </span>
          <b>{st && !st.model ? "No key" : st?.modelName ? st.modelName.split("/").pop() : "DeepSeek V4.1 Flash"}</b>
        </div>
        <div className="kv">
          <span className="ink">UPI payments</span>
          <b>Simulated</b>
        </div>
        <div className="kv tap" onClick={() => { setUI({ screen: "counter" }); void playSampleRush(); }}>
          <span className="ink">Play a sample rush</span>
          <b>›</b>
        </div>
        {!framed && (
          <div className="kv tap" onClick={() => setUI({ sheet: { kind: "demo" } })}>
            <span className="ink">
              Demo tools<small>Inject customer speech and UPI payments</small>
            </span>
            <b>›</b>
          </div>
        )}
      </div>
      <div className="grp" style={{ textAlign: "center" }}>
        Audio is never saved. Only the bills are
      </div>
    </>
  );
}

function Caption() {
  const c = useUI((s) => s.caption);
  const last = useLiveQuery(() => db.utterances.orderBy("at").last(), []);
  if (c)
    return (
      <div className="capt">
        <div className="w">{c.who}</div>
        <div className="x">{c.text || " "}</div>
        {c.pending ? <div className="g wait">Understanding…</div> : c.gist ? <div className={`g${c.muted ? " mutd" : ""}`}>{c.gist}</div> : null}
      </div>
    );
  if (last)
    return (
      <div className="capt">
        <div className="w">Last heard {clock(last.at)}</div>
        <div className="x">{last.text}</div>
      </div>
    );
  return (
    <div className="capt">
      <div className="w">Listening</div>
      <div className="x" style={{ color: "#7b7266" }}>
        Nothing said yet
      </div>
    </div>
  );
}

function Onboarding() {
  return (
    <div className="onb">
      <div className="wm">Galla</div>
      <p style={{ fontSize: 20, lineHeight: 1.35, margin: 0 }}>Keep this phone on the counter. Galla listens to orders and writes the bills.</p>
      <div className="ill">
        <svg width="220" height="150" viewBox="0 0 220 150" aria-hidden>
          <rect x="20" y="20" width="120" height="110" rx="10" fill="#fff" stroke="rgba(31,27,22,.12)" />
          <text x="36" y="48" fontSize="13" fill="#7b7266">
            “Bhaiya, do doodh…”
          </text>
          <text x="36" y="72" fontSize="15" fontWeight="600" fill="#1f1b16">
            Milk, Maggi
          </text>
          <line x1="36" y1="86" x2="124" y2="86" stroke="rgba(31,27,22,.1)" />
          <text x="124" y="112" fontSize="22" textAnchor="end" fill="#1f1b16">
            ₹70
          </text>
          <line x1="84" y1="118" x2="124" y2="118" stroke="#1f1b16" />
          <line x1="84" y1="121" x2="124" y2="121" stroke="#1f1b16" />
          <rect x="150" y="40" width="54" height="94" rx="9" fill="#211f1c" />
          <rect x="154" y="46" width="46" height="82" rx="6" fill="#f7f4ee" />
          <rect x="160" y="56" width="34" height="5" rx="2" fill="#2747c7" />
          <rect x="160" y="66" width="28" height="4" rx="2" fill="#c9bfae" />
          <rect x="160" y="74" width="30" height="4" rx="2" fill="#c9bfae" />
        </svg>
      </div>
      <button className="btn p" onClick={() => startListening()}>
        Start listening
      </button>
      <button className="btn s" onClick={() => playSampleRush()}>
        Play a sample rush instead
      </button>
      <div style={{ fontSize: 13, color: "#7b7266", textAlign: "center" }}>Audio is never saved. Only the bills are</div>
    </div>
  );
}

function Tabs() {
  const screen = useUI((s) => s.screen);
  return (
    <div className="tabs">
      {(["Counter", "Today", "Khata"] as const).map((t) => (
        <button
          key={t}
          className={screen === t.toLowerCase() ? "on" : ""}
          onClick={() => setUI({ screen: t.toLowerCase() as "counter", khataSel: null })}
        >
          <svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
            <path d={TAB_IC[t]} />
          </svg>
          {t}
        </button>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------- the app
export function GallaApp({ framed }: { framed: boolean }) {
  const { screen, khataSel, sheet } = useUI();
  const onboarded = useLiveQuery(() => getSetting("onboarded", false), []);
  const now = useNow(10000);
  const [ready, setReady] = useState(false);

  // Boot: catalog, preferences
  useEffect(() => {
    (async () => {
      await D.ensureCatalog();
      const p = usePrefs.getState();
      p.setPrefs({
        replyLang: await getSetting("pref:replyLang", p.replyLang),
        speak: await getSetting("pref:speak", p.speak),
        sounds: await getSetting("pref:sounds", p.sounds),
        shopName: await getSetting("pref:shopName", p.shopName),
      });
      setReady(true);
      const st = await serverStatus();
      if (!st.stt && useUI.getState().mic === "paused") setUI({ mic: "nokey" });
    })();
  }, []);

  // Loose items: ask after 20 seconds unclaimed
  useEffect(() => {
    const t = setInterval(async () => {
      const due = (await db.loose.toArray()).filter((L) => !L.asked && Date.now() - L.at >= 20000);
      if (due[0]) await D.askAboutLoose(due[0]);
    }, 1000);
    return () => clearInterval(t);
  }, []);

  // Real connectivity and microphone permission
  useEffect(() => {
    const off = () => setUI({ mic: "offline", offlineSince: Date.now() });
    const on = () => backOnline();
    window.addEventListener("offline", off);
    window.addEventListener("online", on);
    let perm: PermissionStatus | null = null;
    navigator.permissions
      ?.query({ name: "microphone" as PermissionName })
      .then((p) => {
        perm = p;
        p.onchange = () => setUI({ mic: p.state === "denied" ? "blocked" : "on" });
        if (p.state === "denied") setUI({ mic: "blocked" });
      })
      .catch(() => {});
    return () => {
      window.removeEventListener("offline", off);
      window.removeEventListener("online", on);
      if (perm) perm.onchange = null;
    };
  }, []);

  if (!ready || onboarded === undefined) return <div className={`scr ${framed ? "framed" : "full"}`} />;

  const titles = { counter: "Counter", today: "Today", khata: khataSel || "Khata", settings: "Settings" };
  return (
    <div className={`scr ${framed ? "framed" : "full"}`}>
      {framed ? (
        <div className="sb">
          <span>{clock(now)}</span>
          <span>4G ▮▮▮</span>
        </div>
      ) : (
        <div />
      )}
      {!onboarded ? (
        <Onboarding />
      ) : (
        <>
          <div className="hd">
            {khataSel && screen === "khata" && (
              <button className="back" onClick={() => setUI({ khataSel: null })}>
                ‹ Khata
              </button>
            )}
            {screen === "settings" && (
              <button className="back" onClick={() => setUI({ screen: "counter" })}>
                ‹ Counter
              </button>
            )}
            <span className="nm">{titles[screen]}</span>
            {screen === "counter" && (
              <>
                <Status />
                <button className="ib" aria-label="Settings" onClick={() => setUI({ screen: "settings" })}>
                  {Ic.gear}
                </button>
              </>
            )}
          </div>
          <div className="main">
            {screen === "counter" ? <Counter /> : screen === "today" ? <Today /> : screen === "khata" ? <Khata /> : <Settings framed={framed} />}
          </div>
          {screen === "counter" ? <Caption /> : <div />}
          <Tabs />
        </>
      )}
      {sheet && <SheetView framed={framed} />}
    </div>
  );
}
