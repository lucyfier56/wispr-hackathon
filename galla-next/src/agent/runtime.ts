"use client";
/**
 * The agent loop, running in the browser.
 *
 * Each transcript line (speaker-labelled, as diarized speech-to-text would give it)
 * becomes one agent turn: the model on the server decides which tools to call,
 * and every tool runs here against IndexedDB through src/lib/domain.ts.
 * Built on the Vercel AI SDK's Chat (useChat's engine) with client-side tools:
 * onToolCall executes the tool, addToolOutput returns its result.
 */
import { Chat } from "@ai-sdk/react";
import { DefaultChatTransport, lastAssistantMessageIsCompleteWithToolCalls, type UIMessage } from "ai";
import * as D from "@/lib/domain";
import { db, type Lang } from "@/lib/db";
import { setUI, ui } from "@/lib/ui";

export type Speaker = string; // "shopkeeper" | "customer_1".. | "unknown" | "background"

export type CounterEvent =
  | { type: "speech"; speaker: Speaker; lang: Lang; text: string }
  | { type: "payment"; amount: number };

export const whoLabel = (speaker: Speaker, lang: Lang) =>
  speaker === "shopkeeper"
    ? "You"
    : speaker === "background"
      ? "Background"
      : speaker === "unknown" || speaker === "unlabelled"
        ? `Someone · ${lang}`
        : speaker.startsWith("voice_")
          ? `Voice ${speaker.slice(6)} · ${lang}`
          : `Customer · ${lang}`;

interface Turn {
  ev: Extract<CounterEvent, { type: "speech" }>;
  gists: string[];
  ignored: boolean;
  errors: number;
  steps: number;
  pending: number;
}

let turn: Turn | null = null;

async function runTool(name: string, input: Record<string, unknown>): Promise<D.Result> {
  const t = turn!;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const a = input as any;
  switch (name) {
    case "add_items": {
      const bill = String(input.bill ?? "new");
      return D.addItems({
        bill_id: bill,
        speaker: t.ev.speaker,
        said: `“${t.ev.text}”`,
        lang: t.ev.lang,
        items: (input.items as D.ItemInput[]) ?? [],
      });
    }
    case "confirm_lines":
      return D.confirmLines(a);
    case "update_line":
      return D.updateLine(a);
    case "remove_line":
      return D.removeLine(a);
    case "teach_item":
      return D.teachItem(a);
    case "close_bill":
      return D.closeBill(a);
    case "undo_close":
      return D.undoClose(String(input.bill_id));
    case "assign_loose":
      return D.assignLoose(a);
    case "discard_loose":
      return D.discardLoose(a);
    case "resolve_payment":
      return D.resolvePayment(a);
    case "record_repayment":
      return D.recordRepayment(a);
    case "answer_today":
      return D.answerToday();
    case "answer_balance":
      return D.answerBalance(a);
    case "answer_item":
      return D.answerItem(a);
    case "ignore":
      t.ignored = true;
      return { ok: true, gist: "Not an order, ignored" };
    default:
      return { ok: false, error: `Unknown tool ${name}` };
  }
}

// Serialise tool execution so parallel calls apply in order.
let toolChain: Promise<unknown> = Promise.resolve();

export const chat = new Chat<UIMessage>({
  transport: new DefaultChatTransport({
    api: "/api/agent",
    prepareSendMessagesRequest: async ({ messages }) => ({
      body: { messages, state: await D.snapshot() },
    }),
  }),
  // Only go back to the model when a tool failed and it needs to fix its call.
  sendAutomaticallyWhen: ({ messages }) =>
    !!turn && turn.errors > 0 && turn.steps < 3 && lastAssistantMessageIsCompleteWithToolCalls({ messages }),
  onToolCall: async ({ toolCall }) => {
    const t = turn;
    if (!t) return;
    t.pending++;
    const run = toolChain.then(async () => {
      let out: D.Result;
      try {
        out = await runTool(toolCall.toolName, (toolCall.input ?? {}) as Record<string, unknown>);
      } catch (e) {
        out = { ok: false, error: String(e) };
      }
      if (out.ok && out.gist && toolCall.toolName !== "ignore") t.gists.push(out.gist);
      if (!out.ok) t.errors++;
      chat.addToolOutput({
        tool: toolCall.toolName as never,
        toolCallId: toolCall.toolCallId,
        output: out as never,
      });
      t.pending--;
    });
    toolChain = run.catch(() => {});
  },
  onFinish: () => {
    if (turn) turn.steps++;
  },
  onError: (e) => {
    setUI({ agentError: e.message || "Galla couldn't reach its model" });
  },
});

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function waitIdle(timeoutMs = 30000) {
  const t0 = Date.now();
  let calm = 0;
  while (Date.now() - t0 < timeoutMs) {
    await sleep(60);
    const idle = chat.status === "ready" || chat.status === "error";
    if (idle && (turn?.pending ?? 0) === 0) {
      calm++;
      if (calm >= 3) return;
    } else calm = 0;
  }
}

async function handleSpeech(ev: Extract<CounterEvent, { type: "speech" }>) {
  const id = await db.utterances.add({ at: Date.now(), speaker: ev.speaker, lang: ev.lang, text: ev.text });
  const who = whoLabel(ev.speaker, ev.lang);
  setUI({ caption: { who, text: ev.text, gist: "", pending: true }, agentError: null });
  if (ev.speaker !== "shopkeeper") setUI({ answer: null });
  else setUI({ answer: null });

  turn = { ev, gists: [], ignored: false, errors: 0, steps: 0, pending: 0 };
  chat.messages = [];
  try {
    await chat.sendMessage({ text: `[${ev.speaker}, ${ev.lang}] ${ev.text}` });
  } catch (e) {
    setUI({ agentError: String(e) });
  }
  await waitIdle();
  await toolChain;
  const t = turn;
  turn = null;
  const err = ui().agentError;
  let gist = t.gists.join(" · ");
  let muted = false;
  if (!gist) {
    gist = err
      ? /not set/i.test(err)
        ? "Model key not set (AI_GATEWAY_API_KEY). Nothing changed"
        : "Couldn't reach Galla's model. Nothing changed"
      : "Not an order, ignored";
    muted = true;
  }
  // Don't overwrite a question Galla is now asking aloud
  const cur = ui().caption;
  if (cur && cur.who === "Galla" && !cur.pending) {
    await db.utterances.update(id, { gist, muted });
    return;
  }
  setUI({ caption: { who, text: ev.text, gist, muted } });
  await db.utterances.update(id, { gist, muted });
}

// ---------------------------------------------------------------------------
// The counter's event queue: speech and payments are handled strictly in order.

const queue: CounterEvent[] = [];
let draining = false;
const listeners = new Set<() => void>();
export const onQueueChange = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
export const queueLength = () => queue.length + (draining ? 1 : 0);
const notify = () => listeners.forEach((f) => f());

/** Can Galla hear right now? Blocked mic or no internet means speech is lost. */
export function canHear() {
  const m = ui().mic;
  return m === "on" || m === "demo" || m === "paused";
}

export function inject(ev: CounterEvent) {
  if (ev.type === "speech" && !canHear()) return false;
  queue.push(ev);
  notify();
  void drain();
  return true;
}

async function drain() {
  if (draining) return;
  draining = true;
  setUI({ busy: true });
  notify();
  try {
    while (queue.length) {
      const ev = queue.shift()!;
      notify();
      if (ev.type === "payment") {
        setUI({ answer: null });
        await D.handlePayment(ev.amount);
      } else {
        await handleSpeech(ev);
      }
    }
  } finally {
    draining = false;
    setUI({ busy: false });
    notify();
  }
}

export async function waitForQueue() {
  while (queueLength() > 0) await sleep(100);
}
