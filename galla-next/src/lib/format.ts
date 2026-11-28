import type { Item } from "./catalog";
import { BRANDS } from "./catalog";
import type { Bill, Line } from "./db";

export const money = (n: number) =>
  "₹" +
  (Math.round(n * 100) % 100
    ? n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
    : Math.round(n).toLocaleString("en-IN"));

export const clock = (ms: number) => {
  const d = new Date(ms);
  const h = d.getHours();
  return `${h > 12 ? h - 12 : h === 0 ? 12 : h}:${String(d.getMinutes()).padStart(2, "0")}`;
};

export const dayLabel = (ms: number) => {
  const d = new Date(ms);
  const today = new Date();
  if (d.toDateString() === today.toDateString()) return "Today";
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
};

export const ago = (ms: number) => {
  const d = Math.floor((startOfDay(Date.now()) - startOfDay(ms)) / 86400000);
  if (d <= 0) return "today";
  if (d === 1) return "yesterday";
  return `${d} days ago`;
};

export const startOfDay = (ms: number) => {
  const d = new Date(ms);
  d.setHours(0, 0, 0, 0);
  return d.getTime();
};

export type ItemMap = Record<string, Item>;

export const lineAmt = (l: Line) =>
  l.amount != null ? l.amount : l.price != null ? l.qty * l.price : 0;

export const live = (b: Bill) => b.lines.filter((l) => !l.gone);

export const billTotal = (b: Bill) =>
  live(b).reduce((s, l) => s + (l.status === "new" && l.price == null && l.amount == null ? 0 : lineAmt(l)), 0);

export const blocked = (b: Bill) => live(b).some((l) => l.status === "unsure" || l.status === "new");

export const lineShort = (l: Line, items: ItemMap) =>
  l.itemId && items[l.itemId] ? items[l.itemId].short : l.heard ?? "Item";

export function billTitle(b: Bill, items: ItemMap): string {
  if (b.status === "closed" && b.title) return b.title;
  const n = live(b)
    .map((l) => lineShort(l, items))
    .map((x, i) => (i && !BRANDS.has(x) ? x.toLowerCase() : x));
  return n.length ? n.slice(0, 2).join(", ") + (n.length > 2 ? ` +${n.length - 2}` : "") : "New order";
}

export function qtyText(l: Line, items: ItemMap): string {
  const it = l.itemId ? items[l.itemId] : null;
  if (l.amount != null) return `${money(l.amount)} worth`;
  if (it && it.sold_by === "weight") {
    if (l.qty < 1) return `${Math.round(l.qty * 1000)} g`;
    return `${+l.qty.toFixed(2)} kg`;
  }
  return `× ${+l.qty.toFixed(2)}`;
}

export function wasText(l: Line, items: ItemMap): string {
  if (l.was == null) return "";
  const it = l.itemId ? items[l.itemId] : null;
  if (it && it.sold_by === "weight") return l.was < 1 ? `was ${Math.round(l.was * 1000)} g` : `was ${l.was} kg`;
  return `was ${l.was}`;
}

export const langOf = (code: string | undefined): "Tamil" | "Hindi" | "English" => {
  const c = (code ?? "").toLowerCase();
  if (c.startsWith("ta") || c === "tamil") return "Tamil";
  if (c.startsWith("hi") || c === "hindi") return "Hindi";
  return "English";
};
