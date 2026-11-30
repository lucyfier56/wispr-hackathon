# Galla (Next.js prototype)

Galla is a phone kept on a kirana counter. It listens to the conversation (Hindi, Hinglish or English), turns it into bills, closes them when the UPI payment lands, and keeps the khata. This folder is the full working prototype of the phone-first design: all 22 flows from the design review, built for real.

## Run it

With Docker, from the repo root: `docker compose up --build`, then open http://localhost:3000 (no keys needed to start).

For development:

```bash
cd galla-next
cp .env.example .env.local   # AI Gateway key; add Sarvam + Speechmatics keys for the live mic
npm install
npm run dev                  # http://localhost:3000
```

- **On a laptop** the app runs inside a phone frame, with the 22 flows on the left and the demo tools on the right.
- **On a phone** it fills the screen. The demo tools are in Settings → Demo tools.
- Behind a corporate/egress proxy, start Node with `NODE_USE_ENV_PROXY=1` so the server route reaches the gateway.

## How it works

```
mic (browser) ─► 16 kHz PCM ─┬─► Speechmatics realtime ─► who spoke when (SHOPKEEPER, S1, S2…) ─┐
                             └─► last 60 s ring buffer ◄──── cut one clip per speaker turn ◄────┘
clip ─► /api/stt (Sarvam saaras:v4, translit, item + khata spelling hints) ─► "[customer_2, Hindi] do doodh, ek Maggi"
     ─► agent turn (browser) ─► /api/agent (DeepSeek V4.1 Flash via AI Gateway) ─► tool calls run in the browser on IndexedDB
UPI "₹X received" ─► payment matcher (browser)                       replies ─► /api/tts (Sarvam bulbul) or the phone's voice
```

- **Live listening** (`src/listen/`) is the working part of the upstream `galla/` proof of concept, moved into the browser: the same Sarvam call (saaras:v4, translit, keyterms) and the same Speechmatics settings (speaker diarization, sensitivity 0.7, max delay 0.7 s, end of utterance after 0.4 s). Speechmatics gives word timings and speaker labels; each speaker turn is cut from the ring buffer and sent to Sarvam, whose romanised text is what the agent reads. If Sarvam fails, Speechmatics' own words are used; if Speechmatics is down, a loudness detector cuts the clips and the lines go in unlabelled.
- **Your voice** (Settings): the shopkeeper talks alone for ~20 s; Speechmatics returns speaker identifiers, kept on the phone, and from then on their lines are labelled `shopkeeper` (shown as "You"). Without it, voices are `voice_1`, `voice_2`… and the model works out who the shopkeeper is from the words.
- **Keys stay on the server.** `/api/stt`, `/api/tts` and `/api/speakers` hold the Sarvam and Speechmatics keys; the browser only gets a 1-hour Speechmatics realtime key. `/api/status` says which parts have keys.
- **The agent loop runs in the browser** with the Vercel AI SDK's `Chat` and client-side tools (`src/agent/runtime.ts`). A normal line is one round trip (about 1.5–2.5 s).
- **All shop data lives in the browser** (IndexedDB via Dexie, `src/lib/db.ts`). Shop logic is in `src/lib/domain.ts`; voice and touch call the same functions.
- **Deterministic where it should be**: UPI matching, cash change, khata balances, today's totals and spoken replies are code, not model output.
- Galla ignores clips that overlap its own spoken reply, so it doesn't bill itself.

## Demo flows

The 22 flows on the laptop view still inject scripted transcript lines and UPI notifications (starting one pauses the live mic). UPI payments are still simulated.

## Files

```
src/app/api/agent/route.ts   model inference
src/app/api/stt|tts|speakers Sarvam speech-to-text, Sarvam voice, Speechmatics realtime key
src/listen/                  mic, ring buffer, Speechmatics stream, speaker turns, voice teaching
src/agent/tools.ts           tool schemas (no execute: they run in the browser)
src/agent/prompt.ts          system prompt + catalog
src/agent/runtime.ts         browser agent loop, event queue, tool executor
src/lib/db.ts                IndexedDB schema (Dexie)
src/lib/domain.ts            bills, lines, closing, undo, UPI matching, khata, questions
src/lib/voice.ts             reply templates, speech, sounds
src/demo/flows.ts            the 22 flows (seeds + injected steps)
src/components/              phone UI (Counter, Today, Khata, Settings, sheets) and demo panel
```
