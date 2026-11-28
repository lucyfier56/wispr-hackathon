import Dexie, { type EntityTable } from "dexie";
import type { Item } from "./catalog";

export type LineStatus = "heard" | "ok" | "unsure" | "new";
export type Lang = "Tamil" | "Hindi" | "English";
export type CloseMethod = "upi" | "cash" | "khata" | "cancel";

export interface Line {
  id: string;
  itemId: string | null; // null when the item isn't in the shop's items yet
  heard: string | null; // the word as heard (for unsure / unknown items)
  qty: number; // in the item's own unit (pack, kg, pcs)
  price: number | null; // unit price at the time of sale
  amount: number | null; // fixed rupee amount ("bees rupaye ka dhaniya")
  status: LineStatus;
  was?: number; // previous quantity after a correction
  gone?: boolean; // removed, shown struck through until the bill closes
  at: number;
}

export interface Bill {
  id: string; // short id shown to the model, e.g. "b7"
  status: "open" | "closed";
  speaker: string; // diarization label of the customer, e.g. "customer_1"
  said: string; // the customer's first words
  lang: Lang;
  at: number; // arrival time (ms)
  lastAt: number; // last activity (ms)
  lines: Line[];
  // closed
  closedAt?: number;
  method?: CloseMethod;
  total?: number;
  title?: string;
  cashGiven?: number;
  khataName?: string;
  khataNew?: boolean;
  paymentId?: string;
  history?: boolean; // seeded sample-day bill
}

export interface LooseItem {
  id: string;
  itemId: string | null;
  heard: string | null;
  qty: number;
  amount: number | null;
  quote: string;
  lang: Lang;
  at: number;
  asked?: boolean;
}

export interface Payment {
  id: string;
  amount: number;
  at: number;
  status: "matched" | "asking" | "check" | "resolved";
  billId?: string;
  note?: string;
}

export interface KhataEntry {
  id: string;
  name: string; // customer name, the khata key
  at: number;
  amount: number; // + bill on credit, − repayment
  note: string;
  billId?: string;
}

export interface Utterance {
  id?: number;
  at: number;
  speaker: string;
  lang: Lang;
  text: string;
  gist?: string;
  muted?: boolean;
}

export interface Setting {
  key: string;
  value: unknown;
}

export class GallaDB extends Dexie {
  items!: EntityTable<Item, "id">;
  bills!: EntityTable<Bill, "id">;
  loose!: EntityTable<LooseItem, "id">;
  payments!: EntityTable<Payment, "id">;
  khata!: EntityTable<KhataEntry, "id">;
  utterances!: EntityTable<Utterance, "id">;
  settings!: EntityTable<Setting, "key">;

  constructor() {
    super("galla");
    this.version(1).stores({
      items: "id, learned",
      bills: "id, status, closedAt, at",
      loose: "id, at",
      payments: "id, status, at",
      khata: "id, name, at, billId",
      utterances: "++id, at",
      settings: "key",
    });
  }
}

export const db = new GallaDB();

export async function getSetting<T>(key: string, fallback: T): Promise<T> {
  const s = await db.settings.get(key);
  return s ? (s.value as T) : fallback;
}

export async function setSetting(key: string, value: unknown) {
  await db.settings.put({ key, value });
}

export async function nextId(prefix: string): Promise<string> {
  const key = `seq:${prefix}`;
  return db.transaction("rw", db.settings, async () => {
    const n = ((await db.settings.get(key))?.value as number | undefined) ?? 0;
    await db.settings.put({ key, value: n + 1 });
    return `${prefix}${n + 1}`;
  });
}
