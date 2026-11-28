import { useState } from "react";
import { api } from "../api";
import { METHOD_LABEL, money, qtyText } from "../format";
import { useStore } from "../store";
import type { Cart, ClosingCart, Line } from "../types";

const IDLE_AFTER_S = 600;

function LineRow({ cart, line, live }: { cart: Cart; line: Line; live: boolean }) {
  const catalog = useStore((s) => s.catalog);
  const replyLang = useStore((s) => s.replyLang);
  const item = line.item_id ? catalog[line.item_id] : undefined;
  const local = !item ? null : replyLang === "ta-IN" ? item.name_ta
    : replyLang === "hi-IN" ? item.name_hi : null;
  const mark = line.uncertain ? "?" : line.confirmed ? "✓" : "•";
  const cls = ["line", line.uncertain && "uncertain", line.confirmed && "confirmed",
    line.review && "review"].filter(Boolean).join(" ");
  return (
    <li className={cls}>
      <span className="mark" title={line.uncertain ? "Not sure: confirm or remove"
        : line.confirmed ? "Confirmed by the shopkeeper" : "Heard from the customer"}>{mark}</span>
      <span className="name">
        {line.item_id ? line.name : <>“{line.heard_as}”<em> not in catalog</em></>}
        {local && <small lang={replyLang}>{local}</small>}
      </span>
      <span className="qty">{qtyText(line)}</span>
      <span className="amt">{line.item_id ? money(line.line_total) : "—"}</span>
      {live && (
        <span className="line-actions">
          {line.uncertain && line.item_id && (
            <button className="icon ok" title="Confirm this line"
              onClick={() => api.confirmLine(cart.id, line.id)}>✓</button>
          )}
          <button className="icon" title="Remove this line"
            onClick={() => api.removeLine(cart.id, line.id)}>×</button>
        </span>
      )}
    </li>
  );
}

export function CartCard({ cart, focused, closing }: {
  cart: Cart; focused?: boolean; closing?: ClosingCart;
}) {
  const [menu, setMenu] = useState(false);
  const live = !closing;
  const idle = live && Date.now() / 1000 - cart.last_activity > IDLE_AFTER_S;

  const closeAs = (method: "upi" | "cash" | "credit") => {
    let name: string | undefined;
    if (method === "credit" && !cart.customer_name) {
      name = window.prompt("Whose khata? (customer name)")?.trim() || undefined;
      if (!name) return;
    }
    api.closeCart(cart.id, method, name);
    setMenu(false);
  };

  return (
    <article className={`cart c-${cart.color}${focused ? " focused" : ""}${closing ? " closing" : ""}`}>
      <header>
        <span className="badge">{cart.letter}</span>
        <div className="who">
          <strong>{cart.label}</strong>
          <span className="sub">{cart.color} cart{focused ? " · in focus" : ""}{idle ? " · idle" : ""}</span>
        </div>
        {live && (
          <button className="icon more" title="Close by tap (fallback)"
            onClick={() => setMenu((m) => !m)}>⋯</button>
        )}
      </header>

      {menu && live && (
        <div className="close-menu">
          <span>Close as</span>
          <button onClick={() => closeAs("upi")}>UPI</button>
          <button onClick={() => closeAs("cash")}>Cash</button>
          <button onClick={() => closeAs("credit")}>Khata</button>
        </div>
      )}

      <ul className="lines">
        {cart.lines.map((l) => <LineRow key={l.id} cart={cart} line={l} live={live} />)}
        {cart.lines.length === 0 && <li className="line empty">No items yet</li>}
      </ul>

      <footer>
        {cart.has_uncertain && live && (
          <p className="warn">Confirm the <b>?</b> lines. Payments won't match this cart until then.</p>
        )}
        <div className="total">
          <span>Total</span>
          <strong>{money(cart.total)}</strong>
        </div>
      </footer>

      {closing && (
        <div className={`stamp m-${closing.method}`}>
          <span>{closing.method === "credit" ? "On khata" : "Paid"}</span>
          <strong>{METHOD_LABEL[closing.method]} {money(closing.total)}</strong>
          {closing.customer && <em>{closing.customer}</em>}
        </div>
      )}
    </article>
  );
}
