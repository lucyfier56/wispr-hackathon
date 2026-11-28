# Galla (Next.js prototype)

Galla is a phone kept on a kirana counter. It listens to the conversation (Tamil, Hindi, English or a mix), turns it into bills, closes them when the UPI payment lands, and keeps the khata. This folder is the full working prototype of the phone-first design: all 22 flows from the design review, built for real.

## Run it

```bash
cd galla-next
cp .env.example .env.local   # put your Vercel AI Gateway key in AI_GATEWAY_API_KEY
npm install
npm run dev                  # http://localhost:3000
```

- **On a laptop** the app runs inside a phone frame, with the 22 flows on the left and the demo tools on the right.
- **On a phone** it fills the screen. The demo tools are in Settings → Demo tools.
- Behind a corporate/egress proxy, start Node with `NODE_USE_ENV_PROXY=1` so the server route reaches the gateway.

## How it works

```
demo tools ──► diarized transcript line  ──► agent turn ──► /api/agent (model only) ──► tool calls stream back
 (mock)        "[customer_1, Tamil] …"        (browser)       DeepSeek V4.1 Flash           │
                                                                via Vercel AI Gateway         ▼
UPI "₹X received" ──────────────────────────────────────► payment matcher        tools run in the browser
                                                            (browser)              against IndexedDB (Dexie)
```

- **The only server code is model inference** (`src/app/api/agent/route.ts`). It gets the event plus a snapshot of the phone's state, and streams tool calls back.
- **The agent loop runs in the browser** with the Vercel AI SDK's `Chat` (the engine behind `useChat`) and client-side tools: tools are declared on the server without `execute`; `onToolCall` runs them against IndexedDB and `addToolOutput` returns the result (`src/agent/runtime.ts`). The model only gets a second step if a tool call fails, so a normal line is one round trip (about 1.5–2.5 s).
- **All data lives in the browser** (IndexedDB via Dexie, `src/lib/db.ts`): items, bills, loose items, UPI payments, khata entries, transcript, settings.
- **Shop logic** is in `src/lib/domain.ts`. Voice (through the agent's 14 tools) and touch (long-press a line, a bill title, the sheets) call the same functions.
- **Deterministic where it should be**: UPI matching (exact total, never on bills with unsure lines, asks when two bills fit, waits in "to check" when none fit), cash change, khata balances, today's totals and spoken replies are code, not model output.
- **Spoken replies** use the browser's speech synthesis, in the reply language chosen in Settings (Tamil, Hindi or English, romanised as in the copy deck).

## The mock boundary

Only the input is simulated: the demo tools inject what speech-to-text with speaker diarization would produce (speaker label, language, words), and UPI "payment received" notifications. Everything after that is real: the model call, tool calls, bills, matching, khata, undo, the 20-second loose-item question, and the stored data.

## Files

```
src/app/api/agent/route.ts   model inference (the only server code)
src/agent/tools.ts           tool schemas (no execute: they run in the browser)
src/agent/prompt.ts          system prompt + catalog
src/agent/runtime.ts         browser agent loop, event queue, tool executor
src/lib/db.ts                IndexedDB schema (Dexie)
src/lib/domain.ts            bills, lines, closing, undo, UPI matching, khata, questions
src/lib/voice.ts             reply templates, speech, sounds
src/demo/flows.ts            the 22 flows (seeds + injected steps)
src/components/              phone UI (Counter, Today, Khata, Settings, sheets) and demo panel
```
