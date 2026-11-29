/**
 * Demo tooling: set the shop up in a known state before a flow.
 * These write straight to IndexedDB; everything after the seed goes
 * through the real agent and tools.
 */
import { SEED_ITEMS } from "./catalog";
import { db, nextId, setSetting, type Bill, type CloseMethod, type Line } from "./db";
import { startOfDay } from "./format";
import { setUI } from "./ui";

const DAY = 86400000;

export async function wipe() {
  await Promise.all([
    db.bills.clear(),
    db.loose.clear(),
    db.payments.clear(),
    db.khata.clear(),
    db.utterances.clear(),
    db.items.clear(),
  ]);
  const keep = await db.settings.toArray();
  await db.settings.bulkDelete(keep.filter((s) => s.key.startsWith("seq:")).map((s) => s.key));
  await db.items.bulkPut(SEED_ITEMS);
  setUI({
    screen: "counter",
    khataSel: null,
    focus: null,
    sheet: null,
    caption: null,
    answer: null,
    undoBillId: null,
    mic: "paused",
    offlineSince: null,
    agentError: null,
  });
}

let hseq = 0;
function histBill(at: number, title: string, total: number, method: CloseMethod, khataName?: string): Bill {
  hseq++;
  return {
    id: `h${hseq}`,
    status: "closed",
    speaker: "customer",
    said: "",
    lang: "Hindi",
    at: at - 60000,
    lastAt: at,
    lines: [],
    closedAt: at,
    method,
    total,
    title,
    khataName,
    history: true,
  };
}

/** A day already in progress: ₹4,860 in 38 bills, three khata customers. */
export async function seedSampleDay(opts: { night?: boolean } = {}) {
  hseq = 0;
  const now = Date.now();
  const sod = startOfDay(now);
  // The shop opened at 7 am (or a few hours ago, if it's earlier than that)
  const open = Math.max(sod, Math.min(sod + 7 * 3600000, now - 3 * 3600000));
  const span = Math.max(now - 3 * 60000 - open, 60000);
  const names = [
    ["Milk, bread", 101],
    ["Rice, dal", 222],
    ["Eggs, curd", 77],
    ["Maggi, Parle-G", 48],
    ["Oil", 150],
    ["Sugar, tea", 165],
    ["Milk, Maggi", 70],
    ["Soap, toothpaste", 95],
    ["Atta", 110],
    ["Bread, biscuit", 55],
  ] as const;
  // UPI 2,910 / cash 1,450 / khata 500 (Ravi bhaiya 300, Meena didi 200)
  const plan: { m: CloseMethod; amt: number; who?: string }[] = [];
  const split = (total: number, n: number) => {
    const base = Math.floor(total / n);
    const out = Array.from({ length: n - 1 }, (_, i) => base + (((i * 37) % 9) - 4) * 5);
    out.push(total - out.reduce((a, b) => a + b, 0));
    return out;
  };
  split(2910, 22).forEach((amt) => plan.push({ m: "upi", amt }));
  split(1450, 14).forEach((amt) => plan.push({ m: "cash", amt }));
  plan.push({ m: "khata", amt: 300, who: "Ravi bhaiya" });
  plan.push({ m: "khata", amt: 200, who: "Meena didi" });
  // interleave methods
  plan.sort((a, b) => ((a.amt * 7) % 11) - ((b.amt * 7) % 11));
  const bills: Bill[] = plan.map((p, i) => {
    const at = open + Math.round((span * (i + 1)) / (plan.length + 1));
    const nm = p.who ? (p.who === "Ravi bhaiya" ? "Rice, dal" : "Milk, bread") : names[i % names.length][0];
    return histBill(at, nm, p.amt, p.m, p.who);
  });
  await db.bills.bulkPut(bills);
  const kh = (name: string, daysAgo: number, amount: number, note: string, billId?: string, at?: number) => ({
    id: `kh${name.replace(/\W/g, "")}${daysAgo}${amount}`,
    name,
    at: at ?? sod - daysAgo * DAY + 18 * 3600000,
    amount,
    note,
    billId,
  });
  const ravi = bills.find((b) => b.khataName === "Ravi bhaiya")!;
  const meena = bills.find((b) => b.khataName === "Meena didi")!;
  await db.khata.bulkPut([
    kh("Ravi bhaiya", 8, 380, "Bill, oil and sugar"),
    kh("Ravi bhaiya", 6, -200, "Paid on UPI"),
    kh("Ravi bhaiya", 3, 120, "Bill, rice and dal"),
    kh("Ravi bhaiya", 0, 300, "Bill, rice and dal", ravi.id, ravi.closedAt),
    kh("Meena didi", 1, 180, "Bill, milk and bread"),
    kh("Meena didi", 0, 200, "Bill, milk and bread", meena.id, meena.closedAt),
    kh("Sharma ji", 5, 210, "Bill, soap and oil"),
  ]);
  if (opts.night) {
    await db.payments.put({ id: await nextId("p"), amount: 500, at: Math.min(now - 2 * 3600000, sod + 18.7 * 3600000), status: "check" });
  }
}

export async function seedKhataOnly() {
  const sod = startOfDay(Date.now());
  const kh = (name: string, daysAgo: number, amount: number, note: string) => ({
    id: `kh${name.replace(/\W/g, "")}${daysAgo}${amount}`,
    name,
    at: sod - daysAgo * DAY + 18 * 3600000,
    amount,
    note,
  });
  await db.khata.bulkPut([
    kh("Ravi bhaiya", 8, 380, "Bill, oil and sugar"),
    kh("Ravi bhaiya", 6, -200, "Paid on UPI"),
    kh("Ravi bhaiya", 3, 420, "Bill, rice and dal"),
    kh("Meena didi", 2, 200, "Bill, rice"),
    kh("Meena didi", 1, 180, "Bill, milk and bread"),
    kh("Sharma ji", 5, 210, "Bill, soap and oil"),
  ]);
}

type SL = { item: string; qty?: number; amount?: number; status?: Line["status"]; heard?: string };

/** Open a bill directly (seed only). */
export async function seedBill(
  speaker: string,
  said: string,
  lang: Bill["lang"],
  lines: SL[],
  minutesAgo = 0,
): Promise<string> {
  const items = Object.fromEntries((await db.items.toArray()).map((i) => [i.id, i]));
  const at = Date.now() - minutesAgo * 60000;
  const id = await nextId("b");
  const ls: Line[] = [];
  for (const s of lines) {
    const it = items[s.item];
    ls.push({
      id: await nextId("l"),
      itemId: it ? it.id : null,
      heard: s.heard ?? null,
      qty: s.qty ?? 1,
      price: it ? it.price : null,
      amount: s.amount ?? null,
      status: s.status ?? "heard",
      at,
    });
  }
  await db.bills.put({ id, status: "open", speaker, said, lang, at, lastAt: at, lines: ls });
  await db.utterances.add({ at, speaker, lang, text: said.replace(/[“”]/g, "") });
  setUI({ focus: id });
  return id;
}

export async function markOnboarded(v: boolean) {
  await setSetting("onboarded", v);
}
