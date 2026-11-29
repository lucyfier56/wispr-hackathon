/**
 * Galla's shop logic. Everything here reads and writes IndexedDB in the browser.
 * The agent's tools and the touch UI both call these functions, so voice and
 * touch always do exactly the same thing.
 */
import type { Item, SoldBy } from "./catalog";
import { BRANDS, SEED_ITEMS } from "./catalog";
import { db, nextId, type Bill, type CloseMethod, type KhataEntry, type Lang, type Line, type LooseItem } from "./db";
import { billTitle, billTotal, blocked, live, money, startOfDay, type ItemMap } from "./format";
import { setUI, ui } from "./ui";
import { sound, speak, spokenTitle, T } from "./voice";

export interface Result {
  ok: boolean;
  gist?: string;
  error?: string;
  data?: unknown;
}

const fail = (error: string): Result => ({ ok: false, error });

export async function itemMap(): Promise<ItemMap> {
  const all = await db.items.toArray();
  return Object.fromEntries(all.map((i) => [i.id, i]));
}

export async function ensureCatalog() {
  if ((await db.items.count()) === 0) await db.items.bulkPut(SEED_ITEMS);
}

const shortLower = (s: string) => s.toLowerCase();

function describeLine(l: Line, items: ItemMap): string {
  const it = l.itemId ? items[l.itemId] : null;
  const nm = it ? (BRANDS.has(it.short) ? it.short : shortLower(it.short)) : l.heard ?? "item";
  if (l.amount != null) return `${nm} ${money(l.amount)} worth`;
  if (it?.sold_by === "weight") return l.qty < 1 ? `${nm} ${Math.round(l.qty * 1000)} g` : `${nm} ${l.qty} kg`;
  return `${nm} × ${l.qty}`;
}

function setFocus(billId: string | null) {
  setUI({ focus: billId });
}

async function openBills() {
  return (await db.bills.where("status").equals("open").toArray()).sort((a, b) => a.at - b.at);
}

// ---------------------------------------------------------------------------
// Adding, confirming and correcting lines

export interface ItemInput {
  item_id?: string | null;
  heard?: string | null;
  qty?: number | null;
  amount_inr?: number | null;
  unsure?: boolean;
}

async function makeLine(inp: ItemInput, items: ItemMap): Promise<Line> {
  const it = inp.item_id ? items[inp.item_id] : undefined;
  const id = await nextId("l");
  if (!it) {
    // Not in the shop's items: no price until the shopkeeper says one.
    return {
      id,
      itemId: null,
      heard: inp.heard || inp.item_id || "Item",
      qty: inp.qty || 1,
      price: null,
      amount: inp.amount_inr ?? null,
      status: "new",
      at: Date.now(),
    };
  }
  const amount = inp.amount_inr ?? null;
  let qty = inp.qty ?? 1;
  if (amount != null && !inp.qty) qty = +(amount / it.price).toFixed(2);
  return {
    id,
    itemId: it.id,
    heard: inp.unsure ? inp.heard || null : null,
    qty,
    price: it.price,
    amount,
    status: inp.unsure ? "unsure" : "heard",
    at: Date.now(),
  };
}

export async function addItems(args: {
  bill_id: string; // an open bill id, "new" or "loose"
  speaker: string;
  said: string;
  lang: Lang;
  items: ItemInput[];
}): Promise<Result> {
  const items = await itemMap();
  if (!args.items?.length) return fail("No items given");
  const now = Date.now();

  if (args.bill_id === "loose") {
    for (const inp of args.items) {
      const l = await makeLine(inp, items);
      const loose: LooseItem = {
        id: await nextId("x"),
        itemId: l.itemId,
        heard: l.heard,
        qty: l.qty,
        amount: l.amount,
        quote: args.said.replace(/[“”]/g, ""),
        lang: args.lang,
        at: now,
      };
      await db.loose.put(loose);
    }
    sound.tick();
    const names = args.items.map((i) => (i.item_id && items[i.item_id] ? shortLower(items[i.item_id].short) : i.heard)).join(", ");
    return { ok: true, gist: `Waiting for someone to claim the ${names}` };
  }

  let bill: Bill | undefined;
  let isNew = false;
  if (args.bill_id === "new") {
    isNew = true;
    bill = {
      id: await nextId("b"),
      status: "open",
      speaker: args.speaker,
      said: args.said,
      lang: args.lang,
      at: now,
      lastAt: now,
      lines: [],
    };
  } else {
    bill = await db.bills.get(args.bill_id);
    if (!bill || bill.status !== "open") return fail(`No open bill ${args.bill_id}`);
  }

  const added: Line[] = [];
  for (const inp of args.items) {
    const existing =
      inp.item_id && !inp.unsure ? bill.lines.find((l) => !l.gone && l.itemId === inp.item_id && l.status !== "unsure") : undefined;
    if (existing && inp.amount_inr == null && existing.amount == null) {
      existing.qty = +(existing.qty + (inp.qty || 1)).toFixed(3);
      existing.at = now;
      added.push(existing);
    } else {
      const l = await makeLine(inp, items);
      bill.lines.push(l);
      added.push(l);
    }
  }
  bill.lastAt = now;
  await db.bills.put(bill);
  setFocus(bill.id);
  sound.tick();
  const desc = added.map((l) => describeLine(l, items)).join(", ");
  const unsure = added.find((l) => l.status === "unsure");
  const unknown = added.find((l) => l.status === "new");
  let gist = isNew ? `New bill: ${desc}` : `Added to ${billTitle(bill, items)}: ${desc}`;
  if (unsure && unsure.itemId) gist = `Heard “${unsure.heard ?? items[unsure.itemId].short}”, probably ${items[unsure.itemId].short}`;
  if (unknown) gist = `“${unknown.heard}” isn't in your items yet`;
  return { ok: true, gist, data: { bill_id: bill.id, line_ids: added.map((l) => l.id) } };
}

export async function confirmLines(args: { bill_id: string; line_ids?: string[] }): Promise<Result> {
  const items = await itemMap();
  const bill = await db.bills.get(args.bill_id);
  if (!bill || bill.status !== "open") return fail(`No open bill ${args.bill_id}`);
  const ids = args.line_ids?.length ? args.line_ids : bill.lines.map((l) => l.id);
  const done: Line[] = [];
  for (const l of bill.lines) {
    if (!ids.includes(l.id) || l.gone) continue;
    if (l.status === "new" && l.price == null && l.amount == null) continue; // needs a price first
    l.status = "ok";
    l.heard = l.itemId ? null : l.heard;
    done.push(l);
  }
  bill.lastAt = Date.now();
  await db.bills.put(bill);
  setFocus(bill.id);
  if (!done.length) return fail("Nothing to confirm; unknown items need a price (teach_item)");
  const gist =
    done.length === 1 ? `${items[done[0].itemId!]?.short ?? done[0].heard} confirmed` : `Confirmed on ${billTitle(bill, items)}`;
  return { ok: true, gist };
}

export async function updateLine(args: {
  bill_id: string;
  line_id: string;
  qty?: number | null;
  amount_inr?: number | null;
  item_id?: string | null;
}): Promise<Result> {
  const items = await itemMap();
  const bill = await db.bills.get(args.bill_id);
  if (!bill || bill.status !== "open") return fail(`No open bill ${args.bill_id}`);
  const l = bill.lines.find((x) => x.id === args.line_id);
  if (!l) return fail(`No line ${args.line_id} on ${args.bill_id}`);
  const parts: string[] = [];
  if (args.item_id && items[args.item_id] && args.item_id !== l.itemId) {
    l.itemId = args.item_id;
    l.price = items[args.item_id].price;
    l.heard = null;
    l.status = "ok";
    parts.push(`changed to ${items[args.item_id].short}`);
  }
  if (args.qty != null && args.qty !== l.qty) {
    l.was = l.qty;
    l.qty = args.qty;
    l.amount = null;
    parts.push(`changed from ${l.was} to ${l.qty}`);
  }
  if (args.amount_inr != null) {
    l.amount = args.amount_inr;
    parts.push(`now ${money(args.amount_inr)} worth`);
  }
  l.gone = false;
  l.at = Date.now();
  bill.lastAt = Date.now();
  await db.bills.put(bill);
  setFocus(bill.id);
  const nm = l.itemId ? items[l.itemId].short : l.heard;
  return { ok: true, gist: `${nm} ${parts.join(", ") || "updated"}` };
}

export async function removeLine(args: { bill_id: string; line_id: string }): Promise<Result> {
  const items = await itemMap();
  const bill = await db.bills.get(args.bill_id);
  if (!bill || bill.status !== "open") return fail(`No open bill ${args.bill_id}`);
  const l = bill.lines.find((x) => x.id === args.line_id);
  if (!l) return fail(`No line ${args.line_id}`);
  l.gone = true;
  bill.lastAt = Date.now();
  await db.bills.put(bill);
  setFocus(bill.id);
  return { ok: true, gist: `${l.itemId ? items[l.itemId].short : l.heard} removed` };
}

/** Move a line to another bill (touch: long-press → Move to …). */
export async function moveLine(fromId: string, lineId: string, toId: string): Promise<Result> {
  const items = await itemMap();
  const from = await db.bills.get(fromId);
  const to = await db.bills.get(toId);
  if (!from || !to) return fail("Bill not found");
  const l = from.lines.find((x) => x.id === lineId);
  if (!l) return fail("Line not found");
  from.lines = from.lines.filter((x) => x !== l);
  l.at = Date.now();
  to.lines.push(l);
  to.lastAt = Date.now();
  if (!live(from).length) await db.bills.delete(from.id);
  else await db.bills.put(from);
  await db.bills.put(to);
  setFocus(to.id);
  return { ok: true, gist: `${l.itemId ? items[l.itemId].short : l.heard} moved to ${billTitle(to, items)}` };
}

export async function stepLineQty(billId: string, lineId: string, dir: 1 | -1) {
  const items = await itemMap();
  const bill = await db.bills.get(billId);
  const l = bill?.lines.find((x) => x.id === lineId);
  if (!bill || !l || l.amount != null) return;
  const step = l.itemId && items[l.itemId]?.sold_by === "weight" ? 0.5 : 1;
  const nq = Math.max(step, +(l.qty + dir * step).toFixed(3));
  if (nq === l.qty) return;
  if (l.was == null) l.was = l.qty;
  l.qty = nq;
  bill.lastAt = Date.now();
  await db.bills.put(bill);
}

function slug(s: string) {
  return (
    "learned_" +
    s
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_|_$/g, "")
  );
}

export async function teachItem(args: {
  name: string;
  price: number;
  sold_by?: SoldBy;
  bill_id?: string | null;
  line_id?: string | null;
}): Promise<Result> {
  const name = args.name.trim().replace(/^\w/, (c) => c.toUpperCase());
  const id = slug(name);
  const item: Item = {
    id,
    name_en: name,
    short: name,
    name_hi: name,
    say_hi: name,
    price: args.price,
    sold_by: args.sold_by ?? "unit",
    unit: args.sold_by === "weight" ? "kg" : "pack",
    aliases: [name.toLowerCase()],
    learned: true,
  };
  await db.items.put(item);
  // Price every open line that was waiting for this item.
  const bills = await openBills();
  for (const b of bills) {
    let touched = false;
    for (const l of b.lines) {
      const match =
        (args.line_id && l.id === args.line_id) ||
        (l.status === "new" && l.heard && l.heard.toLowerCase() === name.toLowerCase());
      if (match) {
        l.itemId = id;
        l.price = args.price;
        l.status = "ok";
        l.heard = name;
        l.at = Date.now();
        touched = true;
      }
    }
    if (touched) {
      b.lastAt = Date.now();
      await db.bills.put(b);
      setFocus(b.id);
    }
  }
  return { ok: true, gist: `Added ${name} at ${money(args.price)} to your items`, data: { item_id: id } };
}

// ---------------------------------------------------------------------------
// Loose items

export async function assignLoose(args: { loose_id: string; bill_id: string }): Promise<Result> {
  const items = await itemMap();
  const L = await db.loose.get(args.loose_id);
  if (!L) return fail(`No loose item ${args.loose_id}`);
  const res = await addItems({
    bill_id: args.bill_id,
    speaker: "unknown",
    said: `“${L.quote}”`,
    lang: L.lang,
    items: [{ item_id: L.itemId, heard: L.heard, qty: L.qty, amount_inr: L.amount }],
  });
  if (!res.ok) return res;
  await db.loose.delete(L.id);
  const s = ui().sheet;
  if (s?.kind === "whose" && s.looseId === L.id) setUI({ sheet: null });
  const bill = await db.bills.get((res.data as { bill_id: string }).bill_id);
  const nm = L.itemId ? items[L.itemId].short : L.heard;
  return { ok: true, gist: `${nm} added to ${bill ? billTitle(bill, items) : "a new bill"}` };
}

export async function discardLoose(args: { loose_id: string }): Promise<Result> {
  const L = await db.loose.get(args.loose_id);
  if (!L) return fail(`No loose item ${args.loose_id}`);
  await db.loose.delete(L.id);
  const s = ui().sheet;
  if (s?.kind === "whose" && s.looseId === L.id) setUI({ sheet: null });
  return { ok: true, gist: "Removed, nobody claimed it" };
}

/** After 20 seconds unclaimed, ask aloud and on screen, naming bills by their items. */
export async function askAboutLoose(L: LooseItem) {
  const items = await itemMap();
  const bills = await openBills();
  await db.loose.update(L.id, { asked: true });
  if (ui().sheet) return;
  setUI({ sheet: { kind: "whose", looseId: L.id } });
  const nm = L.itemId ? items[L.itemId] : null;
  const lang = (await import("./voice")).usePrefs.getState().replyLang;
  const itemSay = nm ? (lang === "Hindi" ? nm.say_hi : nm.short) : L.heard ?? "Item";
  const opts = bills.map((b) => {
    const first = live(b)[0];
    const it = first?.itemId ? items[first.itemId] : null;
    return it ? (lang === "Hindi" ? it.say_hi : it.short) : first?.heard ?? "";
  });
  const line = T.loose(itemSay[0].toUpperCase() + itemSay.slice(1), opts.filter(Boolean));
  setUI({ caption: { who: "Galla", text: line, gist: "" } });
  speak(line);
}

// ---------------------------------------------------------------------------
// Closing bills, undo

async function khataNames(): Promise<Record<string, number>> {
  const all = await db.khata.toArray();
  const m: Record<string, number> = {};
  for (const e of all) m[e.name] = (m[e.name] ?? 0) + e.amount;
  return m;
}

/** Find an existing khata by spoken name ("Ravi bhaiya", "ravi", "Ravi Bhaiya"). */
export async function findKhata(name: string): Promise<string | null> {
  const names = Object.keys(await khataNames());
  const n = name.trim().toLowerCase();
  const exact = names.find((x) => x.toLowerCase() === n);
  if (exact) return exact;
  const first = n.split(/\s+/)[0];
  const byFirst = names.filter((x) => x.toLowerCase().split(/\s+/)[0] === first);
  return byFirst.length === 1 ? byFirst[0] : null;
}

export async function khataBalance(name: string) {
  return (await khataNames())[name] ?? 0;
}

const titleCase = (s: string) =>
  s
    .trim()
    .split(/\s+/)
    .map((w, i) => (i === 0 ? w[0].toUpperCase() + w.slice(1) : w.toLowerCase() === "ji" ? "ji" : w.toLowerCase()))
    .join(" ");

export async function closeBill(args: {
  bill_id: string;
  method: CloseMethod;
  cash_given?: number | null;
  khata_name?: string | null;
  payment_id?: string;
  silent?: boolean;
}): Promise<Result> {
  const items = await itemMap();
  const bill = await db.bills.get(args.bill_id);
  if (!bill || bill.status !== "open") return fail(`No open bill ${args.bill_id}`);
  const total = Math.round(billTotal(bill) * 100) / 100;
  const title = billTitle(bill, items);
  const said = spokenTitle(bill, items);
  bill.status = "closed";
  bill.closedAt = Date.now();
  bill.method = args.method;
  bill.total = args.method === "cancel" ? 0 : total;
  bill.title = title;
  bill.paymentId = args.payment_id;

  let reply = "";
  let gist = "";
  if (args.method === "upi") {
    reply = T.upiClosed(said, total);
    gist = `${title} closed, ${money(total)} on UPI`;
    sound.paid();
  } else if (args.method === "cash") {
    if (args.cash_given && args.cash_given > total) {
      bill.cashGiven = args.cash_given;
      const back = Math.round((args.cash_given - total) * 100) / 100;
      reply = T.change(back);
      gist = `${title} paid ${money(args.cash_given)} cash, give back ${money(back)}`;
      setUI({ answer: { k: `${title} · paid ${money(args.cash_given)}`, big: `Give back ${money(back)}`, s: "Cash" } });
    } else {
      reply = T.cashClosed(said);
      gist = `${title} closed, ${money(total)} cash`;
    }
    sound.paid();
  } else if (args.method === "khata") {
    if (!args.khata_name) return fail("khata_name is required for khata");
    const existing = await findKhata(args.khata_name);
    const name = existing ?? titleCase(args.khata_name);
    bill.khataName = name;
    bill.khataNew = !existing;
    const entry: KhataEntry = {
      id: await nextId("k"),
      name,
      at: Date.now(),
      amount: total,
      note: `Bill, ${title.toLowerCase()}`,
      billId: bill.id,
    };
    await db.khata.put(entry);
    const bal = await khataBalance(name);
    reply = existing ? T.khata(name, total, bal) : T.newKhata(name, total);
    gist = existing ? `${money(total)} on ${name}'s khata, now ${money(bal)}` : `New khata for ${name}, ${money(total)}`;
  } else {
    reply = T.cancel(said);
    gist = `${title} cleared`;
  }
  await db.bills.put(bill);

  const open = await openBills();
  const focus = ui().focus === bill.id ? (open.length ? open[open.length - 1].id : null) : ui().focus;
  setUI({ undoBillId: bill.id, focus });
  if (!args.silent) speak(reply);
  return { ok: true, gist, data: { reply } };
}

export async function undoClose(billId: string): Promise<Result> {
  const items = await itemMap();
  const bill = await db.bills.get(billId);
  if (!bill || bill.status !== "closed") return fail("Nothing to undo");
  await db.khata.where("billId").equals(bill.id).delete();
  if (bill.paymentId) await db.payments.update(bill.paymentId, { status: "check", billId: undefined });
  bill.status = "open";
  delete bill.closedAt;
  delete bill.method;
  delete bill.total;
  delete bill.title;
  delete bill.cashGiven;
  delete bill.khataName;
  delete bill.khataNew;
  delete bill.paymentId;
  bill.lastAt = Date.now();
  await db.bills.put(bill);
  const gist = `${billTitle(bill, items)} is open again`;
  setUI({ undoBillId: null, focus: bill.id, answer: null, caption: { who: "You", text: "Undo", gist } });
  return { ok: true, gist };
}

// ---------------------------------------------------------------------------
// UPI payments

export async function handlePayment(amount: number): Promise<Result> {
  const items = await itemMap();
  const id = await nextId("p");
  const open = await openBills();
  const m = open.filter((b) => !blocked(b) && live(b).length && Math.round(billTotal(b)) === Math.round(amount));
  await db.payments.put({ id, amount, at: Date.now(), status: "check" });
  if (m.length === 1) {
    await db.payments.update(id, { status: "matched", billId: m[0].id });
    const r = await closeBill({ bill_id: m[0].id, method: "upi", payment_id: id });
    setUI({ caption: { who: "Galla", text: (r.data as { reply: string }).reply, gist: "Spoken reply" } });
    return r;
  }
  if (m.length > 1) {
    await db.payments.update(id, { status: "asking" });
    setUI({ sheet: { kind: "payment", paymentId: id, billIds: m.map((b) => b.id) } });
    const line = T.upiTwo(
      amount,
      m.map((b) => spokenTitle(b, items)),
    );
    speak(line);
    setUI({ caption: { who: "Galla", text: line, gist: "" } });
    return { ok: true, gist: line };
  }
  const line = T.upiNone(amount);
  speak(line);
  setUI({ caption: { who: "Galla", text: line, gist: "Waiting in “to check”, no interruption" } });
  return { ok: true, gist: line };
}

export async function resolvePayment(args: { payment_id: string; bill_id?: string | null }): Promise<Result> {
  const p = await db.payments.get(args.payment_id);
  if (!p) return fail(`No payment ${args.payment_id}`);
  const s = ui().sheet;
  if (s && (s.kind === "payment" || s.kind === "check") && s.paymentId === p.id) setUI({ sheet: null });
  if (!args.bill_id) {
    await db.payments.update(p.id, { status: "check" });
    return { ok: true, gist: `${money(p.amount)} left to check later` };
  }
  const r = await closeBill({ bill_id: args.bill_id, method: "upi", payment_id: p.id });
  if (r.ok) await db.payments.update(p.id, { status: "matched", billId: args.bill_id });
  return r;
}

// ---------------------------------------------------------------------------
// Khata repayments and questions

export async function recordRepayment(args: {
  name: string;
  amount: number;
  method?: "cash" | "upi";
  payment_id?: string | null;
}): Promise<Result> {
  const name = (await findKhata(args.name)) ?? null;
  if (!name) return fail(`No khata named ${args.name}`);
  await db.khata.put({
    id: await nextId("k"),
    name,
    at: Date.now(),
    amount: -args.amount,
    note: args.method === "upi" ? "Paid on UPI" : "Paid in cash",
  });
  if (args.payment_id) {
    await db.payments.update(args.payment_id, { status: "resolved", note: `${name} paid back khata` });
    const s = ui().sheet;
    if (s?.kind === "check" && s.paymentId === args.payment_id) setUI({ sheet: null });
  }
  const now = await khataBalance(name);
  setUI({ answer: { k: "Khata", big: `${name} paid ${money(args.amount)}`, s: `Now owes ${money(now)}` } });
  const line = T.repaid(name, args.amount, now);
  speak(line);
  return { ok: true, gist: line };
}

export async function todayStats() {
  const from = startOfDay(Date.now());
  const closed = (await db.bills.where("closedAt").aboveOrEqual(from).toArray()).filter((b) => b.method !== "cancel");
  const by = (m: CloseMethod) => closed.filter((b) => b.method === m).reduce((s, b) => s + (b.total ?? 0), 0);
  return {
    total: closed.reduce((s, b) => s + (b.total ?? 0), 0),
    bills: closed.length,
    upi: by("upi"),
    cash: by("cash"),
    khata: by("khata"),
  };
}

export async function answerToday(): Promise<Result> {
  const t = await todayStats();
  setUI({
    answer: {
      k: "Today",
      big: money(t.total),
      s: `${t.bills} bills · UPI ${money(t.upi)} · cash ${money(t.cash)} · khata ${money(t.khata)}`,
    },
  });
  const line = T.today(t.total, t.bills);
  speak(line);
  return { ok: true, gist: line, data: t };
}

export async function answerBalance(args: { name: string }): Promise<Result> {
  const name = await findKhata(args.name);
  if (!name) {
    setUI({ answer: { k: "Khata", big: `No khata for ${titleCase(args.name)}`, s: "Say “khaate mein” on a bill to start one" } });
    return { ok: true, gist: `No khata for ${args.name}` };
  }
  const bal = await khataBalance(name);
  const last = (await db.khata.where("name").equals(name).toArray()).filter((e) => e.amount < 0).sort((a, b) => b.at - a.at)[0];
  const { ago } = await import("./format");
  setUI({
    answer: { k: "Khata", big: bal > 0 ? `${name} owes ${money(bal)}` : `${name} owes nothing`, s: last ? `Last paid ${ago(last.at)}` : "No payments yet" },
  });
  const line = T.balance(name, bal);
  speak(line);
  return { ok: true, gist: line };
}

export async function answerItem(args: { item_id?: string; heard: string; ask: "price" | "stock" }): Promise<Result> {
  const items = await itemMap();
  const it = args.item_id ? items[args.item_id] : undefined;
  const { usePrefs } = await import("./voice");
  const lang = usePrefs.getState().replyLang;
  const say = it ? (lang === "Hindi" ? it.say_hi : it.short) : titleCase(args.heard);
  let line: string;
  if (!it) {
    line = T.noStock(say);
    setUI({ answer: { k: "Not in the shop's items", big: titleCase(args.heard), s: "Say its price to add it, e.g. “paneer, sau rupaye”" } });
  } else {
    const unit = it.sold_by === "weight" ? "kilo" : it.sold_by === "amount" ? it.unit : it.unit === "pcs" ? "piece" : it.unit;
    const price = `${money(it.price)} ${lang === "Hindi" ? (unit === "kilo" ? "kilo" : "") : `a ${unit}`}`.trim();
    line = args.ask === "price" ? T.price(say[0].toUpperCase() + say.slice(1), price) : T.stock(say);
    setUI({ answer: { k: args.ask === "price" ? "Price" : "In the shop", big: `${it.short} ${money(it.price)}`, s: `per ${unit}` } });
  }
  speak(line);
  return { ok: true, gist: line };
}

// ---------------------------------------------------------------------------
// The state the agent sees each turn

export async function snapshot(): Promise<string> {
  const items = await itemMap();
  const open = await openBills();
  const loose = await db.loose.toArray();
  const pays = (await db.payments.toArray()).filter((p) => p.status === "asking" || p.status === "check");
  const kh = await khataNames();
  const recent = (await db.utterances.orderBy("at").reverse().limit(8).toArray()).reverse();
  const { focus, undoBillId, sheet } = ui();
  const lastClosed = undoBillId ? await db.bills.get(undoBillId) : undefined;
  const out: string[] = [];
  out.push(`Time now: ${new Date().toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" })}`);
  const enrolled = ((await db.settings.get("voice:shopIds"))?.value as string[] | undefined)?.length;
  out.push(
    enrolled
      ? "Speaker labels: the shopkeeper's voice is enrolled, so \"shopkeeper\" is reliable."
      : "Speaker labels: the shopkeeper's voice is NOT enrolled. Lines from the live mic are labelled voice_N (or unlabelled); work out from the words whether a voice is the shopkeeper or a customer.",
  );
  out.push("");
  out.push("OPEN BILLS (oldest first):");
  if (!open.length) out.push("(none)");
  for (const b of open) {
    const idle = Math.round((Date.now() - b.lastAt) / 60000);
    out.push(
      `- ${b.id} "${billTitle(b, items)}" speaker=${b.speaker} lang=${b.lang} total=${money(billTotal(b))}${
        b.id === focus ? " [FOCUSED: the bill being spoken to]" : ""
      }${idle >= 10 ? ` [idle ${idle} min]` : ""} first words: ${b.said}`,
    );
    for (const l of b.lines) {
      const it = l.itemId ? items[l.itemId] : null;
      out.push(
        `    ${l.id}: ${it ? `${it.name_en} (${it.id})` : `"${l.heard}" (not in items)`} qty=${l.qty}${
          l.amount != null ? ` amount=₹${l.amount}` : ""
        } status=${l.status}${l.gone ? " REMOVED" : ""}${l.status === "unsure" && l.heard ? ` heard="${l.heard}"` : ""}`,
      );
    }
  }
  if (loose.length) {
    out.push("");
    out.push("LOOSE ITEMS (said, but nobody has claimed them yet):");
    for (const L of loose)
      out.push(`- ${L.id}: ${L.itemId ? items[L.itemId]?.name_en : L.heard} qty=${L.qty} quote="${L.quote}"`);
  }
  if (pays.length) {
    out.push("");
    out.push("UPI PAYMENTS WAITING:");
    for (const p of pays)
      out.push(`- ${p.id}: ${money(p.amount)} ${p.status === "asking" ? "(Galla asked which bill it is for)" : "(no bill matched, waiting to check)"}`);
  }
  if (sheet?.kind === "whose") out.push(`\nGALLA JUST ASKED: whose loose item ${sheet.looseId} is.`);
  if (sheet?.kind === "payment") out.push(`\nGALLA JUST ASKED: which bill payment ${sheet.paymentId} is for (one of ${sheet.billIds.join(", ")}).`);
  if (lastClosed && lastClosed.status === "closed")
    out.push(`\nLAST CLOSED (can be undone with undo_close): ${lastClosed.id} "${lastClosed.title}" ${lastClosed.method} ${money(lastClosed.total ?? 0)}`);
  out.push("");
  out.push("KHATA (credit) CUSTOMERS:");
  const names = Object.entries(kh);
  if (!names.length) out.push("(none yet)");
  for (const [n, v] of names) out.push(`- ${n} owes ${money(v)}`);
  const learned = Object.values(items).filter((i) => i.learned);
  if (learned.length) {
    out.push("");
    out.push("ITEMS THE SHOPKEEPER TAUGHT:");
    for (const i of learned) out.push(`- ${i.id}: ${i.name_en} ₹${i.price}`);
  }
  if (recent.length) {
    out.push("");
    out.push("RECENT CONVERSATION (oldest first):");
    for (const u of recent) out.push(`- [${u.speaker}, ${u.lang}] ${u.text}${u.gist ? `  → ${u.gist}` : ""}`);
  }
  return out.join("\n");
}
