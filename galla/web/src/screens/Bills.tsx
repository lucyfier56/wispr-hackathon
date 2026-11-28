import { useEffect, useState } from "react";
import { api } from "../api";
import { METHOD_LABEL, dateTime, money } from "../format";
import { useStore } from "../store";
import type { Bill } from "../types";

function receiptText(b: Bill): string {
  const lines = b.lines.map((l) => `${l.name} — ${money(l.line_total)}`).join("\n");
  return `Galla bill ${b.letter} (${dateTime(b.closed_at)})\n${lines}\nTotal ${money(b.total)} · ${METHOD_LABEL[b.method]}`;
}

export function Bills() {
  const version = useStore((s) => s.dataVersion);
  const [bills, setBills] = useState<Bill[] | null>(null);
  useEffect(() => { api.bills().then(setBills).catch(() => setBills([])); }, [version]);

  if (!bills) return <p className="loading">Loading bills…</p>;
  return (
    <div className="screen">
      <h1>Bills</h1>
      {bills.length === 0 && <p className="empty">No bills yet. Closed carts show up here.</p>}
      <div className="bill-list">
        {bills.map((b) => (
          <article key={b.id} className={`bill c-${b.color}`}>
            <header>
              <span className="badge">{b.letter}</span>
              <div className="who">
                <strong>{b.customer_name || b.label}</strong>
                <span className="sub">{dateTime(b.closed_at)}</span>
              </div>
              <span className={`tag m-${b.method}`}>{METHOD_LABEL[b.method]}</span>
              <strong className="bill-total">{money(b.total)}</strong>
            </header>
            <ul className="lines">
              {b.lines.map((l) => (
                <li key={l.id} className="line">
                  <span className="name">{l.name}</span>
                  <span className="qty">{l.amount_based ? "by amount" : `× ${Math.round(l.qty * 1000) / 1000} ${l.unit}`}</span>
                  <span className="amt">{money(l.line_total)}</span>
                </li>
              ))}
            </ul>
            <a className="share" target="_blank" rel="noreferrer"
              href={`https://wa.me/?text=${encodeURIComponent(receiptText(b))}`}>Share on WhatsApp</a>
          </article>
        ))}
      </div>
    </div>
  );
}
