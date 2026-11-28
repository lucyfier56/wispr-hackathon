import { useEffect, useState } from "react";
import { api } from "../api";
import { dateTime, money } from "../format";
import { useStore } from "../store";
import type { Customer, LedgerEntry } from "../types";

export function Khata() {
  const version = useStore((s) => s.dataVersion);
  const [customers, setCustomers] = useState<Customer[] | null>(null);
  const [selected, setSelected] = useState<Customer | null>(null);
  const [entries, setEntries] = useState<LedgerEntry[]>([]);

  useEffect(() => { api.ledger().then(setCustomers).catch(() => setCustomers([])); }, [version]);
  useEffect(() => {
    if (selected) api.ledgerEntries(selected.id).then(setEntries).catch(() => setEntries([]));
  }, [selected, version]);

  if (!customers) return <p className="loading">Loading khata…</p>;
  const outstanding = customers.reduce((sum, c) => sum + c.balance, 0);
  return (
    <div className="screen">
      <h1>Khata <span className="sub">credit ledger · {money(outstanding)} outstanding</span></h1>
      {customers.length === 0 && (
        <p className="empty">No credit yet. Say “Ravi anna ka khaate mein likh do” to put a cart on Ravi's account.</p>
      )}
      <div className="khata">
        <ul className="customers">
          {customers.map((c) => (
            <li key={c.id}>
              <button className={selected?.id === c.id ? "active" : ""} onClick={() => setSelected(c)}>
                <span className="avatar">{c.name.slice(0, 1)}</span>
                <span className="name">{c.name}<small>{c.entries} entr{c.entries === 1 ? "y" : "ies"}</small></span>
                <strong className={c.balance > 0 ? "owes" : ""}>{money(c.balance)}</strong>
              </button>
            </li>
          ))}
        </ul>
        {selected && (
          <section className="panel entries">
            <h2>{selected.name}</h2>
            <ul>
              {entries.map((e) => (
                <li key={e.id}>
                  <span>{dateTime(e.at)}</span>
                  <span>{e.kind === "credit" ? `Bill ${e.letter ?? ""} on credit` : e.kind}</span>
                  <strong>{e.delta_inr > 0 ? "+" : ""}{money(e.delta_inr)}</strong>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </div>
  );
}
