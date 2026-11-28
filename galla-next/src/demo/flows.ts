/**
 * Demo tooling: the 22 flows from the design prototype. Each flow seeds a
 * starting scene, then its steps inject what a diarized speech-to-text stream
 * would produce (speaker label + language + words), UPI payment notifications,
 * or a tap on the phone. Everything downstream is the real app.
 */
import * as D from "@/lib/domain";
import { db } from "@/lib/db";
import { markOnboarded, seedBill, seedKhataOnly, seedSampleDay, wipe } from "@/lib/seed";
import { setUI, ui } from "@/lib/ui";
import { inject, type CounterEvent } from "@/agent/runtime";
import type { Lang } from "@/lib/db";

export type Ctx = Record<string, string>;

export interface Step {
  w: string; // who / what, shown small
  x: string; // the words or action
  n?: string; // what to notice
  ev?: CounterEvent; // injected into the counter
  tap?: (ctx: Ctx) => Promise<void> | void; // a tap on the phone
}

export interface Flow {
  id: string;
  st: number;
  n: string;
  goal: string;
  seed: (ctx: Ctx) => Promise<void>;
  steps: Step[];
}

export const STAGES = ["Start", "Selling", "Getting paid", "Fixing mistakes", "Khata and questions", "Closing", "When it breaks"];

const say = (speaker: string, lang: Lang, text: string): CounterEvent => ({ type: "speech", speaker, lang, text });
const pay = (amount: number): CounterEvent => ({ type: "payment", amount });
const W = (speaker: string, lang: Lang) =>
  speaker === "shopkeeper" ? "You" : speaker === "unknown" ? "Someone, speaker unclear" : speaker === "background" ? "TV" : `Customer · ${lang}`;
const S = (speaker: string, lang: Lang, text: string, n?: string): Step => ({ w: W(speaker, lang), x: text, n, ev: say(speaker, lang, text) });

// ---------- seeds ----------
async function base() {
  await wipe();
  await markOnboarded(true);
  await seedSampleDay();
}
const seeds = {
  quiet: async () => base(),
  onboard: async () => {
    await wipe();
    await markOnboarded(false);
  },
  c1: async (ctx: Ctx) => {
    await base();
    ctx.c1 = await seedBill("customer_1", "“Anna, rendu paal packet, oru Maggi”", "Tamil", [
      { item: "milk_500ml", qty: 2 },
      { item: "maggi", qty: 1 },
    ]);
  },
  rush: async (ctx: Ctx) => {
    await base();
    ctx.c1 = await seedBill("customer_1", "“Anna, rendu paal packet, oru Maggi”", "Tamil", [
      { item: "milk_500ml", qty: 3, status: "ok" },
      { item: "maggi", qty: 1, status: "ok" },
    ], 3);
    ctx.c2 = await seedBill("customer_2", "“Bhaiya, aadha kilo cheeni, bees rupaye ka dhaniya”", "Hindi", [
      { item: "sugar", qty: 0.5 },
      { item: "coriander", qty: 2, amount: 20 },
    ], 2);
    ctx.c3 = await seedBill("customer_3", "“Akka, aaru muttai, oru thayir”", "Tamil", [
      { item: "eggs", qty: 6 },
      { item: "curd_500g", qty: 1 },
    ], 1);
  },
  same: async (ctx: Ctx) => {
    await base();
    ctx.c1 = await seedBill("customer_1", "“Moonu Maggi kudunga”", "Tamil", [{ item: "maggi", qty: 3, status: "ok" }], 2);
    ctx.c2 = await seedBill("customer_2", "“Bhaiya, chhe ande”", "Hindi", [{ item: "eggs", qty: 6, status: "ok" }], 1);
  },
  old: async (ctx: Ctx) => {
    await base();
    ctx.c1 = await seedBill("customer_1", "“Anna, rendu paal packet”", "Tamil", [{ item: "milk_500ml", qty: 2 }], 12);
    ctx.c3 = await seedBill("customer_3", "“Akka, aaru muttai, oru thayir”", "Tamil", [
      { item: "eggs", qty: 6 },
      { item: "curd_500g", qty: 1 },
    ]);
  },
  night: async () => {
    await wipe();
    await markOnboarded(true);
    await seedSampleDay({ night: true });
    setUI({ screen: "today" });
  },
  nokeyQuiet: async () => {
    await base();
    setUI({ mic: "nokey" });
  },
};
export { seedKhataOnly };

async function checkRow() {
  const p = (await db.payments.where("status").equals("check").toArray())[0];
  if (p) setUI({ sheet: { kind: "check", paymentId: p.id } });
}
async function repayFromCheck(name: string) {
  const p = (await db.payments.where("status").equals("check").toArray())[0];
  if (p) await D.recordRepayment({ name, amount: p.amount, method: "upi", payment_id: p.id });
  setUI({ sheet: null });
}

export const SAMPLE_RUSH: CounterEvent[] = [
  say("customer_1", "Tamil", "Anna, rendu paal packet, oru Maggi"),
  say("customer_2", "Hindi", "Bhaiya, aadha kilo cheeni, bees rupaye ka dhaniya"),
  say("shopkeeper", "Hindi", "Haan, do doodh, ek Maggi"),
  say("customer_1", "Tamil", "Illa, moonu paal"),
  pay(98),
  say("customer_3", "Tamil", "Akka, aaru muttai, oru thayir"),
  say("shopkeeper", "Hindi", "Cheeni wale ka Ravi anna ke khaate mein likh do"),
];

export const FLOWS: Flow[] = [
  {
    id: "first", st: 0, n: "First launch", goal: "From opening the link to the first bill, in two taps", seed: seeds.onboard,
    steps: [
      { w: "On the phone", x: "Tap Start listening, then Allow", n: "The browser asks for the microphone once. No account, no setup, no language picker", tap: () => startListening() },
      S("customer_1", "Tamil", "Anna, rendu paal packet, oru Maggi", "First value: a bill nobody typed. Steps to value: 2"),
    ],
  },
  {
    id: "settings", st: 0, n: "Settings", goal: "Few settings, each one a real difference between shops", seed: seeds.quiet,
    steps: [{ w: "On the phone", x: "Tap the gear", n: "Reply language, sound, items, shop name. Keys and the UPI source are shown honestly", tap: () => setUI({ screen: "settings" }) }],
  },
  {
    id: "one", st: 1, n: "One customer, paid by UPI", goal: "The happy path: order, repeat-back, payment", seed: seeds.quiet,
    steps: [
      S("customer_1", "Tamil", "Anna, rendu paal packet, oru Maggi", "A new bill, titled “Milk, Maggi”, with her first words above it"),
      S("shopkeeper", "Tamil", "Haan, rendu paal, oru Maggi", "The repeat-back ticks the lines instead of adding them twice"),
      { w: "Payment", x: "₹70 arrives on UPI", ev: pay(70), n: "Matches exactly, closes quietly with a soft sound and the spoken reply. Undo stays on the row" },
    ],
  },
  {
    id: "rush", st: 1, n: "Three customers at once", goal: "Told apart by what they asked for, how they spoke and when", seed: seeds.quiet,
    steps: [
      S("customer_1", "Tamil", "Anna, rendu paal packet, oru Maggi"),
      S("customer_2", "Hindi", "Bhaiya, aadha kilo cheeni, bees rupaye ka dhaniya", "A rupee order becomes a line priced at what was asked"),
      S("shopkeeper", "Hindi", "Haan, do doodh, ek Maggi", "The repeat-back finds its bill by its items and opens it"),
      S("customer_3", "Tamil", "Akka, aaru muttai, oru thayir", "The others fold into rows that still say how they'll close. Tap a row to open it"),
    ],
  },
  {
    id: "change", st: 1, n: "Change or remove an item", goal: "Corrections show what changed", seed: seeds.c1,
    steps: [
      S("customer_1", "Tamil", "Illa, moonu paal", "“was 2” stays beside the new quantity, so the change is visible"),
      S("customer_1", "Tamil", "Maggi venaam", "Removed lines stay crossed out until the bill closes, and drop out of the total"),
    ],
  },
  {
    id: "unsure", st: 1, n: "Galla isn't sure of an item", goal: "Unsure and unknown items never get billed silently", seed: seeds.quiet,
    steps: [
      S("customer_1", "Tamil", "Anna, oru Mangi kudunga", "Amber line: probably Maggi. No interruption"),
      S("shopkeeper", "Tamil", "Haan, oru Maggi", "The shopkeeper's repeat-back settles it"),
      S("customer_1", "Tamil", "Rendu packet xylo", "Not in the items list: no price, and the bill can't close on UPI yet"),
      S("shopkeeper", "Tamil", "Xylo, mupadhu rupa", "Saying a price teaches the item for next time"),
    ],
  },
  {
    id: "whose", st: 1, n: "Nobody claimed an item", goal: "Questions name items, and most are never asked", seed: seeds.rush,
    steps: [
      S("unknown", "Tamil", "Oru bread packet", "A loose line, no interruption. A repeat-back may settle it"),
      { w: "Time", x: "20 seconds pass", n: "Only now does Galla ask, aloud and on screen, naming bills by their items", tap: async () => {
        const all = await db.loose.toArray();
        for (const L of all) await db.loose.update(L.id, { at: L.at - 20000 });
      } },
      S("shopkeeper", "Hindi", "Maggi wale ka", "Answered by voice; tapping a bill works the same"),
    ],
  },
  {
    id: "noise", st: 1, n: "TV and chit-chat", goal: "Talk that isn't an order changes nothing", seed: seeds.rush,
    steps: [
      S("background", "English", "Breaking news, India won the match", "The caption shows it was heard and ignored, so the shopkeeper trusts the silence"),
      S("customer_1", "Tamil", "Mazhai varudhu pola", "Chit-chat about the rain, ignored"),
    ],
  },
  {
    id: "cash", st: 2, n: "Paid in cash, with change", goal: "Galla does the change sum", seed: seeds.rush,
    steps: [S("shopkeeper", "Tamil", "Cash, nooru rupa kuduthaanga", "The open bill closes and the change is the biggest thing on screen")],
  },
  {
    id: "khata", st: 2, n: "Put it on khata", goal: "Credit is written the moment it's said", seed: seeds.rush,
    steps: [
      S("shopkeeper", "Hindi", "Cheeni wale ka Ravi anna ke khaate mein likh do", "Named by its items, so the right bill closes. The row says the new balance"),
      S("shopkeeper", "Tamil", "Selvi akka kanakkula ezhudhu", "A new name makes a new khata, no form. Undo if it was misheard"),
    ],
  },
  {
    id: "two", st: 2, n: "UPI fits two bills", goal: "Never guesses", seed: seeds.same,
    steps: [
      { w: "Payment", x: "₹42 arrives on UPI", ev: pay(42), n: "Two bills total ₹42, so Galla asks instead of guessing" },
      S("shopkeeper", "Tamil", "Muttai bill", "Closed by voice; the other bill stays open"),
    ],
  },
  {
    id: "none", st: 2, n: "UPI matches no bill", goal: "Unknown money waits, it doesn't interrupt", seed: seeds.c1,
    steps: [
      { w: "Payment", x: "₹500 arrives on UPI", ev: pay(500), n: "Spoken once, then a quiet amber row. The rush continues" },
      { w: "On the phone", x: "Tap the ₹500 row", n: "The likely answer comes first: Ravi anna owes enough to have paid this back", tap: checkRow },
      { w: "On the phone", x: "Tap Ravi anna paid back khata", n: "Recorded as a repayment, with the new balance", tap: () => repayFromCheck("Ravi anna") },
    ],
  },
  {
    id: "undo", st: 3, n: "Undo a wrong close", goal: "Every close can be undone, so nothing asks “are you sure?”", seed: seeds.rush,
    steps: [
      S("shopkeeper", "Hindi", "Cash mila", "It closed the bill being spoken to, which wasn't the one paying"),
      { w: "On the phone", x: "Tap Undo", n: "The bill is back exactly as it was", tap: async () => { const id = ui().undoBillId; if (id) await D.undoClose(id); } },
      S("shopkeeper", "Hindi", "Cash mila, Maggi bill", "Naming a bill by an item closes that one"),
    ],
  },
  {
    id: "fix", st: 3, n: "Fix a line by hand", goal: "Touch is the fallback, and it's easy when needed", seed: seeds.rush,
    steps: [
      { w: "On the phone", x: "Long-press Eggs in the open bill", n: "Long-press any line, or right-click on a laptop", tap: async (ctx) => {
        const b = await db.bills.get(ctx.c3);
        const l = b?.lines.find((x) => x.itemId === "eggs");
        if (b && l) setUI({ focus: b.id, sheet: { kind: "line", billId: b.id, lineId: l.id } });
      } },
      { w: "On the phone", x: "Tap Move to Sugar, coriander", n: "Moved; the bill it lands in opens", tap: async (ctx) => {
        const b = await db.bills.get(ctx.c3);
        const l = b?.lines.find((x) => x.itemId === "eggs");
        if (b && l) {
          const r = await D.moveLine(b.id, l.id, ctx.c2);
          setUI({ caption: { who: "You, by hand", text: r.gist ?? "", gist: "" } });
        }
        setUI({ sheet: null });
      } },
    ],
  },
  {
    id: "left", st: 3, n: "Customer walked away", goal: "Old bills fade, and clear in one line", seed: seeds.old,
    steps: [S("shopkeeper", "Tamil", "Paal bill cancel pannunga", "Cleared, kept in Done with Undo. Never deleted silently")],
  },
  {
    id: "ask", st: 4, n: "Ask Galla", goal: "Answers aloud and on screen, then gets out of the way", seed: seeds.quiet,
    steps: [
      S("shopkeeper", "Hindi", "Aaj ka total?", "The card replaces the day summary until the next sale"),
      S("shopkeeper", "Tamil", "Ravi anna evlo baaki?"),
    ],
  },
  {
    id: "repay", st: 4, n: "Khata repayment", goal: "Money back on khata is one spoken line", seed: seeds.quiet,
    steps: [
      S("shopkeeper", "Tamil", "Meena akka nooru kuduthaanga"),
      { w: "On the phone", x: "Tap Khata", n: "Customers sorted by what they owe", tap: () => setUI({ screen: "khata", khataSel: null, answer: null }) },
      { w: "On the phone", x: "Tap Meena akka", n: "Every entry, newest first, with the repayment on top", tap: () => setUI({ screen: "khata", khataSel: "Meena akka" }) },
    ],
  },
  {
    id: "close", st: 5, n: "Close the day", goal: "Does it all add up?", seed: seeds.night,
    steps: [
      { w: "On the phone", x: "Tap the ₹500 to check", n: "The same sheet as during the day", tap: checkRow },
      { w: "On the phone", x: "Tap Ravi anna paid back khata", n: "Nothing left to check", tap: async () => { await repayFromCheck("Ravi anna"); setUI({ screen: "today", answer: null }); } },
    ],
  },
  {
    id: "mic", st: 6, n: "Microphone blocked", goal: "Says why it can't hear and the one fix", seed: seeds.rush,
    steps: [
      { w: "Phone", x: "Microphone access is turned off", n: "Silent on purpose: speaking an error at a customer would embarrass the shopkeeper", tap: () => setUI({ mic: "blocked" }) },
      { w: "On the phone", x: "Tap Allow microphone", n: "Listening again; nothing was lost", tap: () => startListening() },
    ],
  },
  {
    id: "offline", st: 6, n: "No internet", goal: "Bills are safe, and it says what it missed", seed: seeds.rush,
    steps: [
      { w: "Phone", x: "Internet drops", n: "Speech goes to the server, so Galla is honest that it can't hear", tap: () => setUI({ mic: "offline", offlineSince: Date.now() - 1000 }) },
      { w: "Phone", x: "Internet is back after 40 seconds", n: "Tells the shopkeeper exactly what to check", tap: () => backOnline(40) },
    ],
  },
  {
    id: "nokey", st: 6, n: "No speech key (judge's laptop)", goal: "Everything that can work does", seed: seeds.nokeyQuiet,
    steps: [
      { w: "Phone", x: "Galla starts without a speech key", n: "No “key not set” jargon on the counter; details live in Settings", tap: () => setUI({ mic: "nokey" }) },
      { w: "On the phone", x: "Tap Play a sample rush", n: "The sample runs through the real agent, bills and matching", tap: () => playSampleRush() },
    ],
  },
];

// ---------- shared actions (the phone's buttons call these too) ----------

export async function startListening() {
  try {
    const s = await navigator.mediaDevices.getUserMedia({ audio: true });
    s.getTracks().forEach((t) => t.stop());
    setUI({ mic: "on" });
  } catch {
    setUI({ mic: "blocked" });
  }
  await markOnboarded(true);
}

export function backOnline(seconds?: number) {
  const since = ui().offlineSince;
  const s = seconds ?? (since ? Math.round((Date.now() - since) / 1000) : 0);
  setUI({
    mic: "on",
    offlineSince: null,
    answer: { k: "Back online", big: `Missed ${s} seconds`, s: "Check the open bills for anything said in that time" },
  });
}

export async function playSampleRush() {
  await markOnboarded(true);
  if (ui().mic === "nokey") setUI({ mic: "demo" });
  for (const ev of SAMPLE_RUSH) {
    inject(ev);
    await new Promise((r) => setTimeout(r, 400));
  }
}
