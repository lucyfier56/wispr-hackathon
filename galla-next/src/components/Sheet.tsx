"use client";
import { useLiveQuery } from "dexie-react-hooks";
import type { ReactNode } from "react";
import { db } from "@/lib/db";
import * as D from "@/lib/domain";
import { billTitle, billTotal, clock, money, qtyText, type ItemMap } from "@/lib/format";
import { setUI, useUI } from "@/lib/ui";
import { DemoPanel } from "./DemoPanel";
import { VoiceSheet } from "./VoiceSheet";

interface Opt {
  l: string;
  s?: string;
  q?: boolean;
  dang?: boolean;
  f: () => unknown;
}

function Frame({ why, h, qt, opts, hint, children }: { why?: string; h: string; qt?: string; opts: Opt[]; hint?: string; children?: ReactNode }) {
  return (
    <>
      <div className="scrim" onClick={() => setUI({ sheet: null })} />
      <div className="sheet" role="dialog" aria-label={h}>
        <div className="grab" />
        {why && <div className="why">{why}</div>}
        <h4>{h}</h4>
        {qt && <div className="qt">{qt}</div>}
        {children}
        {opts.map((o, i) => (
          <button
            key={i}
            className={`opt${o.q ? " q" : ""}${o.dang ? " dang" : ""}`}
            onClick={async () => {
              const keep = await o.f();
              if (!keep) setUI({ sheet: null });
            }}
          >
            {o.l}
            {o.s && <span>{o.s}</span>}
          </button>
        ))}
        {hint && <div className="hint">{hint}</div>}
      </div>
    </>
  );
}

function useItems(): ItemMap | undefined {
  const items = useLiveQuery(() => db.items.toArray(), []);
  return items ? Object.fromEntries(items.map((i) => [i.id, i])) : undefined;
}

const hand = (gist: string) => setUI({ caption: { who: "You, by hand", text: gist, gist: "" } });

export function SheetView({ framed }: { framed: boolean }) {
  const sheet = useUI((s) => s.sheet)!;
  const items = useItems();
  const open = useLiveQuery(async () => (await db.bills.where("status").equals("open").toArray()).sort((a, b) => a.at - b.at), []);
  const kh = useLiveQuery(async () => {
    const m: Record<string, number> = {};
    for (const e of await db.khata.toArray()) m[e.name] = (m[e.name] ?? 0) + e.amount;
    return Object.entries(m)
      .map(([n, owe]) => ({ n, owe }))
      .sort((a, b) => b.owe - a.owe);
  }, []);
  const loose = useLiveQuery(() => (sheet.kind === "whose" ? db.loose.get(sheet.looseId) : undefined), [sheet]);
  const pay = useLiveQuery(
    () => (sheet.kind === "payment" || sheet.kind === "check" ? db.payments.get(sheet.paymentId) : undefined),
    [sheet],
  );

  if (sheet.kind === "voice") return <VoiceSheet />;
  if (sheet.kind === "demo")
    return (
      <>
        <div className="scrim" onClick={() => setUI({ sheet: null })} />
        <div className="sheet" style={{ maxHeight: "92%" }}>
          <div className="grab" />
          <DemoPanel compact />
          <button className="btn s" style={{ marginTop: 16 }} onClick={() => setUI({ sheet: null })}>
            Close
          </button>
        </div>
      </>
    );

  if (!items || !open || !kh) return null;
  void framed;

  switch (sheet.kind) {
    case "whose": {
      if (!loose) return null;
      const nm = loose.itemId ? items[loose.itemId]?.short : loose.heard;
      return (
        <Frame
          why={loose.asked ? "Not claimed for 20 seconds" : "Not claimed yet"}
          h={`Whose ${nm?.toLowerCase()} is this?`}
          qt={`“${loose.quote}”`}
          opts={[
            ...open.map((b) => ({
              l: billTitle(b, items),
              s: money(billTotal(b)),
              f: async () => {
                const r = await D.assignLoose({ loose_id: loose.id, bill_id: b.id });
                if (r.gist) hand(r.gist);
              },
            })),
            { l: "Someone new", q: true, f: async () => { const r = await D.assignLoose({ loose_id: loose.id, bill_id: "new" }); if (r.gist) hand(r.gist); } },
            { l: "Nobody, remove it", q: true, dang: true, f: () => D.discardLoose({ loose_id: loose.id }) },
          ]}
          hint="Or say “Maggi wale ka”, a name, or “naya”"
        />
      );
    }
    case "payment": {
      if (!pay) return null;
      const bills = open.filter((b) => sheet.billIds.includes(b.id));
      return (
        <Frame
          why={`${money(pay.amount)} arrived on UPI`}
          h="Whose payment is this?"
          qt={`${bills.length === 2 ? "Two" : bills.length} bills have this total`}
          opts={[
            ...bills.map((b) => ({ l: billTitle(b, items), s: money(billTotal(b)), f: () => D.resolvePayment({ payment_id: pay.id, bill_id: b.id }) })),
            { l: "Neither, check later", q: true, f: () => D.resolvePayment({ payment_id: pay.id }) },
          ]}
          hint={`Or say “${bills.map((b) => `${billTitle(b, items).split(",")[0]} bill`).join("” or “")}”`}
        />
      );
    }
    case "check": {
      if (!pay) return null;
      const cands = kh.filter((c) => c.owe >= pay.amount);
      const fits = open.filter((b) => Math.round(billTotal(b)) === Math.round(pay.amount));
      return (
        <Frame
          why={`${money(pay.amount)} on UPI at ${clock(pay.at)}`}
          h="What was this payment?"
          qt={fits.length ? "Open bills with this total" : "No open bill has this total"}
          opts={[
            ...fits.map((b) => ({ l: `For ${billTitle(b, items)}`, s: money(billTotal(b)), f: () => D.resolvePayment({ payment_id: pay.id, bill_id: b.id }) })),
            ...cands.map((c) => ({
              l: `${c.n} paid back khata`,
              s: `owes ${money(c.owe)}`,
              f: () => D.recordRepayment({ name: c.n, amount: pay.amount, method: "upi", payment_id: pay.id }),
            })),
            { l: "Leave it for tonight", q: true, f: () => {} },
          ]}
        />
      );
    }
    case "line": {
      const b = open.find((x) => x.id === sheet.billId);
      const l = b?.lines.find((x) => x.id === sheet.lineId);
      if (!b || !l) return null;
      const nm = l.itemId ? items[l.itemId].short : l.heard ?? "Item";
      return (
        <Frame
          why={billTitle(b, items)}
          h={nm}
          opts={[
            ...open
              .filter((x) => x.id !== b.id)
              .map((x) => ({
                l: `Move to ${billTitle(x, items)}`,
                s: money(billTotal(x)),
                f: async () => {
                  const r = await D.moveLine(b.id, l.id, x.id);
                  if (r.gist) hand(r.gist);
                },
              })),
            {
              l: "Remove from bill",
              q: true,
              dang: true,
              f: async () => {
                const r = await D.removeLine({ bill_id: b.id, line_id: l.id });
                if (r.gist) hand(r.gist);
              },
            },
          ]}
        >
          {l.amount == null && (
            <div className="step">
              <button aria-label="One less" onClick={() => D.stepLineQty(b.id, l.id, -1)}>
                −
              </button>
              <b>{qtyText(l, items)}</b>
              <button aria-label="One more" onClick={() => D.stepLineQty(b.id, l.id, 1)}>
                +
              </button>
            </div>
          )}
        </Frame>
      );
    }
    case "bill": {
      const b = open.find((x) => x.id === sheet.billId);
      if (!b) return null;
      return (
        <Frame
          why="Close without speaking"
          h={billTitle(b, items)}
          qt={money(billTotal(b))}
          opts={[
            { l: "Paid in cash", f: () => D.closeBill({ bill_id: b.id, method: "cash" }) },
            { l: "Paid by UPI", f: () => D.closeBill({ bill_id: b.id, method: "upi" }) },
            { l: "Put on khata…", f: () => { setUI({ sheet: { kind: "billKhata", billId: b.id } }); return true; } },
            { l: "Clear this bill", q: true, dang: true, f: () => D.closeBill({ bill_id: b.id, method: "cancel" }) },
          ]}
          hint="Saying it works too: “cash mila”, “khaate mein”"
        />
      );
    }
    case "billKhata": {
      const b = open.find((x) => x.id === sheet.billId);
      if (!b) return null;
      return (
        <Frame
          why={billTitle(b, items)}
          h="Whose khata?"
          opts={kh.map((c) => ({ l: c.n, s: `owes ${money(c.owe)}`, f: () => D.closeBill({ bill_id: b.id, method: "khata", khata_name: c.n }) }))}
          hint="Or say the name, new names are added"
        />
      );
    }
    case "repay": {
      const c = kh.find((x) => x.n === sheet.name);
      if (!c) return null;
      return (
        <Frame
          why={c.n}
          h="How much did they pay?"
          qt={`Owes ${money(c.owe)}`}
          opts={[100, 200]
            .filter((a) => a < c.owe)
            .map((a) => ({ l: money(a), f: () => D.recordRepayment({ name: c.n, amount: a, method: "cash" }) }))
            .concat([{ l: `All of it, ${money(c.owe)}`, f: () => D.recordRepayment({ name: c.n, amount: c.owe, method: "cash" }) }])}
          hint={`Saying it works too: “${c.n} ne sau diye”`}
        />
      );
    }
  }
}
