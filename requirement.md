# Galla — Round 2 prototype: requirements and architecture

**Galla:** a voice assistant for the kirana counter. It listens to the normal shopkeeper–customer conversation (Tamil, Hindi, English, mixed), keeps a separate cart per customer, closes each bill when the matching UPI payment arrives, and closes cash and credit sales by voice.

**Deadline:** submit once, by **30 Nov 2026, 11:59 pm IST**. Aim to submit by 30 Nov, 8 pm.

---

## 0. Submission checklist (from the Round 2 build requirements)

| # | Deliverable | What "done" means |
|---|---|---|
| 1 | Public GitHub repo | Repo is public. `docker compose up --build` starts the app. The main screen loads with **no API keys set**. At least 300 lines of our own code (we'll have far more). |
| 2 | Demo video on YouTube | Public or unlisted, **≤ 3 minutes**, shows the product working (see §11). |
| 3 | Pitch deck (PDF) | Key points written **as text**, not images. Covers: problem and solution, who it's for and how many, what it depends on and what happens if those services get costly or stop, launch plan (see §12). |
| 4 | Live link (optional) | Small bonus. Only if time allows (see §13). |

**Friend test before submitting:** someone who isn't on the team clones the repo on a clean machine, runs `docker compose up --build`, opens `http://localhost:8000`, and runs the demo, with no keys and no help.

**Build by voice:** write prompts and code through Wispr Flow (signed in with the hackathon email). Keep a few screen recordings of building by voice.

---

## 1. What the prototype must show

The demo has one job: show a judge a busy counter turning into correct bills **without the shopkeeper typing**.

### Must-have (P0) — submission fails without these
1. App starts from Docker with no keys and shows the **Counter** screen.
2. **Demo mode** (works with no keys): plays a scripted rush with 2 customers plus the shopkeeper, through the real pipeline. Two carts fill live, one closes by UPI, one by credit.
3. **Order understanding** in Tamil, Hindi and English mixes: items, quantities (`aadha`, `arai`, `rendu`, `do`), money-based orders (`bees rupaye ka dhaniya`), corrections (`illa, moonu`), cancellations.
4. **Separate cart per customer**, with the shopkeeper's repeat-back treated as confirmation, not a second add.
5. **Payment matching:** a simulated "₹X received" closes the open cart whose total equals X. Ambiguous or unmatched payments are flagged, never guessed.
6. **Credit (udhaar) and cash** closed by a spoken line. Customer balances are shown in a Khata (ledger) tab.
7. **Key status banner:** any feature that needs a missing key shows "key not set", and nothing crashes.

### Should-have (P1) — what makes it impressive
8. **Live mic mode:** real speech through Sarvam streaming STT (needs `SARVAM_API_KEY`).
9. **LLM parser:** better understanding when `LLM_API_KEY` is set. Rules-only parser otherwise.
10. **Speaker separation in live mode** (diarization and/or shopkeeper voiceprint, §5.3).
11. **Spoken replies:** Sarvam TTS in the shopkeeper's language, or the browser's speech synthesis as a fallback.
12. **Voice questions:** "Aaj ka total?", "Ravi anna evlo baaki?"

### Nice-to-have (P2)
13. WhatsApp receipt link (`wa.me` with prefilled text).
14. Replaying a **real recorded shop clip** through the live pipeline.
15. Hosted live link.

### Out of scope for Round 2
Real Paytm or PhonePe integration, the Android notification-listener app, GST invoices, inventory, multiple shops, login and authentication.

---

## 2. Constraints and the decisions they force

| Constraint | Decision |
|---|---|
| Judges start it with one command | **One container**: a multi-stage Dockerfile builds the React app, and FastAPI serves it plus the API on port **8000**. One `docker-compose.yml`, one service. |
| Must run with **no secret keys** | Every external service sits behind a provider interface with a **built-in fallback**: `mock` STT (demo scripts), a **rules parser**, **browser TTS**. Status comes from `/api/status`, and the UI shows "key not set" chips. |
| Microphone in the browser | Browsers allow the mic only on `localhost` or HTTPS. Judges use `http://localhost:8000`, which works. A hosted link needs HTTPS. |
| No keys in the image | Keys only come from `.env` (git-ignored). Ship `.env.example` with empty values. |
| Docker build must not be fragile | No PyTorch in the default image. Optional heavy features (local voiceprint) go behind a flag or a separate build profile. Pin all dependency versions. |
| ≥ 300 lines of our own code | Naturally met by the cart engine, parser, matcher and UI. No starter-template dumping. |

---

## 3. Users and core flow

**Primary user:** the kirana shopkeeper, who runs the counter alone or with one helper, uses UPI and WhatsApp, types slowly, and prefers Tamil or Hindi.
**Secondary:** customers (1–4 at a time) who speak in Tamil, Hindi, English or mixes.

### Golden scenario (demo script `scenarios/chennai_rush.json`)
| t (s) | Speaker | Says | Expected result |
|---|---|---|---|
| 0 | cust1 | "Anna, rendu paal packet, oru Maggi" | Cart A (blue) opens: milk 500 ml × 2, Maggi × 1 = ₹70 |
| 4 | cust2 | "Bhaiya, aadha kilo cheeni, bees rupaye ka dhaniya" | Cart B (green) opens: sugar 0.5 kg = ₹22.50, coriander ₹20 |
| 8 | shop | "Haan, do doodh, ek Maggi" | Cart A lines marked ✓ confirmed (no double add) |
| 11 | cust1 | "Illa, moonu paal" | Cart A milk → 3, total ₹98 |
| 15 | payment | ₹98 received (simulated) | Cart A closed as UPI, bill saved, TTS "Cart A, ₹98 received" |
| 19 | shop | "Ravi anna ka khaate mein likh do" | Cart B closed as credit, Ravi's balance +₹42.50 |
| 24 | shop | "Aaj ka total?" | Spoken and shown: total ₹140.50 (UPI ₹98, credit ₹42.50) |

> Prices come from `seed/catalog.json`; fix the numbers above once the catalog is final.

---

## 4. Architecture overview

```
 Browser (React + Vite + TypeScript)                       FastAPI backend (Python 3.11)
 ┌──────────────────────────────────┐                     ┌──────────────────────────────────────────────┐
 │ Counter screen                   │   WS /ws/audio      │ Audio gateway ──► STT provider               │
 │  • mic capture (AudioWorklet,    │ ──PCM 16 kHz──────► │                   (sarvam | elevenlabs | mock)│
 │    16 kHz mono PCM)              │                     │        │ transcript segments + speaker hint  │
 │  • live transcript strip         │                     │        ▼                                     │
 │  • cart cards (one per customer) │                     │ Speaker attribution (§5.3)                   │
 │  • payment simulator             │                     │        │ utterance{speaker, text, lang}      │
 │ Bills · Khata · Catalog ·        │   WS /ws/events     │        ▼                                     │
 │ Settings                         │ ◄──JSON events───── │ Intent parser (LLM → JSON actions;           │
 │  • TTS playback (Sarvam audio    │                     │               rules parser fallback)         │
 │    or speechSynthesis)           │   REST /api/*       │        │ actions[]                           │
 └──────────────────────────────────┘ ◄─────────────────► │        ▼                                     │
                                                          │ Cart engine (state machine) ◄─ Payment       │
                                                          │        │                        matcher ◄─ /api/payments/*
                                                          │        ▼                                     │
                                                          │ Ledger + bills ── SQLite (/data/galla.db)    │
                                                          │ Reply builder ──► TTS provider (sarvam|browser)│
                                                          │ Demo player (scenario JSON → same pipeline)  │
                                                          └──────────────────────────────────────────────┘
```

**One principle:** demo mode and live mode share everything after the STT step. Demo mode only replaces the microphone and STT with a scripted stream of `utterance` events. So the demo shows the real parser, cart engine and matcher, not a fake.

---

## 5. Components

### 5.1 Frontend (`web/`)
- **Stack:** React 18, Vite, TypeScript, Tailwind (or plain CSS), Zustand for state. No UI kit, to keep the bundle and build simple.
- **Screens**
  - **Counter** (default): status chips (STT, LLM, TTS: ready / key not set), Start Mic / Run Demo buttons, live transcript strip (speaker colour + text), cart cards in a grid, a "Which customer?" tray for unassigned lines, and a payment simulator (amount + Send).
  - **Bills:** closed bills, newest first, with method (UPI, cash, credit) and a WhatsApp share link (P2).
  - **Khata:** customers with balances. Tap to see entries.
  - **Catalog:** read-only list with aliases (editing is P2).
  - **Settings:** reply language (ta-IN / hi-IN / en-IN), TTS on/off, demo speed.
- **Cart card:** colour, label ("Customer 1" or a name), lines (name, qty + unit, price, ✓ confirmed or `?` uncertain in amber), total, state.
- **Mic capture:** `AudioWorklet` downsamples to 16 kHz mono Int16 and sends 100 ms frames over `/ws/audio`. Show a level meter.
- **No typing in the main flow.** Tap-to-edit sits behind an edit icon on each line, as a last resort.

### 5.2 Backend (`server/`)
- **Stack:** FastAPI, uvicorn, pydantic v2, httpx, websockets, rapidfuzz (fuzzy matching), SQLite (SQLModel or the plain `sqlite3` module).
- **Modules**

| Module | Responsibility |
|---|---|
| `audio_gateway.py` | Accept `/ws/audio`, forward frames to the active STT provider, emit `transcript.partial` / `transcript.final`. |
| `stt/base.py` | `STTProvider` interface: `start(session)`, `send(frame)`, async iterator of `Segment{text, lang, is_final, speaker_hint, t0, t1}`. |
| `stt/sarvam.py` | Sarvam realtime WebSocket (`saaras:v3-realtime`, language `auto`). Sends `speaker_hint=None`. |
| `stt/elevenlabs.py` | (P1) Scribe realtime with `diarize=true`. Maps `speaker_N` → `speaker_hint`. Handles `speakers_merged`. |
| `stt/mock.py` | Used by the demo player. Emits scripted segments with exact speaker labels. |
| `attribution.py` | Turns a segment into an `Utterance{speaker_role: shop|customer, customer_key, text, lang}` (§5.3). |
| `nlu/actions.py` | Pydantic models for the action schema (§5.4). |
| `nlu/llm_parser.py` | Calls the LLM with catalog + open carts + utterance and returns validated actions. Timeout of 3 s, then falls back to rules. |
| `nlu/rules_parser.py` | Deterministic parser: number words, units, aliases, rupee orders, corrections, close commands, queries. |
| `nlu/normalize.py` | Lexicons for numbers, fractions and units in Tamil, Hindi and English (§5.4). |
| `carts.py` | Cart engine: applies actions, confirmation logic, focus rules, uncertainty flags. Emits events. |
| `payments.py` | Payment matcher (§5.6). |
| `ledger.py` | Bills, customers, credit balances, daily totals, query answers. |
| `replies.py` | Builds short replies in the reply language from templates (`ta`, `hi`, `en`). |
| `tts/` | `sarvam.py` (Bulbul, returns audio), `browser.py` (sends text; the frontend speaks it). |
| `demo.py` | Loads `scenarios/*.json` and feeds `mock` STT with timing (speed multiplier). |
| `status.py` | Reports which keys are set and which provider is active. |
| `db.py` | SQLite schema and access. Seeds the catalog on first run. |

### 5.3 Speaker attribution (the hard part) — layered so it never blocks the demo
1. **Demo mode:** scenario lines carry exact speaker labels (`shop`, `cust1`, `cust2`). This stands in for diarization so the cart logic can be shown reliably.
2. **Live mode, layer A (P1, needs ElevenLabs key):** use realtime diarization speaker IDs. The first ID we see speaking the enrolment phrase is the shopkeeper. Each other ID maps to a customer cart. Apply `speakers_merged` events.
3. **Live mode, layer B (P1, no extra key):** context attribution by the LLM. The prompt includes open carts and the last few utterances and returns `assign_cart`. The shopkeeper's repeat-back (same items, within 20 s) confirms the cart it matches.
4. **Live mode, layer C (P2, `VOICEPRINT=1` build profile):** shopkeeper voiceprint from a small ONNX speaker-embedding model on CPU, cosine similarity ≥ threshold → `shop`. Kept out of the default image to keep the build fast.
5. **Always:** when attribution is unsure (confidence < 0.6), the line goes to the **"Which customer?" tray** and the reply asks "Idhu yaarudhu?" / "Ye kiska hai?". The shopkeeper answers "blue", "green" or a name. The tap fallback lives only in the UI.

> Decide on day 1, after a 20-minute test with real Tamil and Hindi audio: is Sarvam STT plus layer B good enough, or do we run ElevenLabs diarization alongside it? Record the result in `docs/decisions.md`.

### 5.4 Intent parsing

**Action schema** (both parsers return only this; validated with pydantic):
```json
{
  "actions": [
    {"type": "add_item", "item_id": "milk_500ml", "qty": 2, "unit": "pcs", "amount_inr": null, "cart_hint": "speaker", "confidence": 0.93},
    {"type": "set_quantity", "item_id": "milk_500ml", "qty": 3, "cart_hint": "speaker"},
    {"type": "remove_item", "item_id": "maggi", "cart_hint": "speaker"},
    {"type": "confirm_items", "item_ids": ["milk_500ml", "maggi"], "cart_hint": "focused"},
    {"type": "assign_cart", "cart_ref": "blue|green|Customer 2|Ravi"},
    {"type": "close_cart", "method": "credit|cash|upi", "customer_name": "Ravi", "amount_inr": null, "cart_hint": "focused"},
    {"type": "query", "kind": "today_total|customer_balance", "customer_name": "Ravi"},
    {"type": "ignore", "reason": "chit-chat"}
  ]
}
```
`cart_hint`: `speaker` = the speaker's own cart, `focused` = the most recently active customer cart, or an explicit `cart_ref`.

**LLM prompt contents:** the role ("you convert kirana counter speech into actions"), the catalog (id, names in en/ta/hi, aliases, unit, price), open carts with lines, the last 5 utterances with speakers, the normalisation tables below, the JSON schema, and 6 few-shot examples covering the golden scenario plus noise. Temperature 0. Reject anything that fails the schema and fall back to rules.

**LLM provider:** one OpenAI-compatible client (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`), so OpenAI, Sarvam, Groq or Gemini's OpenAI endpoint can be swapped without code changes.

**Normalisation tables (`nlu/normalize.py`)**
| Kind | Tamil (romanised) | Hindi (romanised) | English |
|---|---|---|---|
| 1–10 | onnu/oru, rendu, moonu, naalu, anju, aaru, ezhu, ettu, onbadhu, pathu | ek, do, teen, char, paanch, chhe, saat, aath, nau, das | one…ten |
| Tens | irubadhu (20), aimbadhu (50), nooru (100) | bees (20), pachaas (50), sau (100) | twenty, fifty, hundred |
| Fractions | kaal (0.25), arai (0.5), mukkaal (0.75) | paav (0.25), aadha (0.5), sawa (1.25), dedh (1.5), dhai (2.5) | quarter, half |
| Units | kilo, gram, litre, packet, dabba | kilo, gram, litre, packet, dabba, darjan (12) | kg, g, l, pack, dozen |
| Rupee orders | "X rupaikku" | "X rupaye ka" | "X rupees worth" |
| Corrections | illa, venaam, podhum | nahi, rehne do, bas | no, cancel, that's all |
| Close | kanakkula ezhudhu (credit), cash kuduthaanga | khaate mein likh do, cash mila | put on account, paid cash |

**STT output form:** prefer romanised (transliterated) output if the realtime endpoint supports it, because the aliases and rules work on Latin script. Otherwise accept native script and add native-script aliases to the catalog. **Verify which output modes the realtime endpoint supports on day 1.**

### 5.5 Cart engine rules
- **Open:** the first item-bearing utterance from an unseen customer key opens a cart with the next colour (blue, green, orange, purple) and a "Customer N" label.
- **Focus:** the focused cart is the last customer cart that received an item. Shopkeeper actions with `cart_hint=focused` go there.
- **Confirmation:** a shopkeeper `add_item` that matches an existing unconfirmed line (same item, same qty) in the focused cart within 20 s → `confirm_items`, not a new line. A different qty within 20 s → `set_quantity`, and the line is flagged for review.
- **Uncertainty:** lines with confidence < 0.7, or an item not resolved in the catalog, show as amber `?` and trigger a short clarification reply. They're excluded from payment matching until confirmed.
- **Rupee orders:** `qty = amount_inr / unit_price`, rounded to 2 decimal places. Line price = the stated amount.
- **Totals:** `sum(qty × price)`, rounded to the rupee for matching (keep paise for display).
- **Close:** moves the cart to a bill with the method and customer, and writes ledger entries. Credit adds to the customer's balance.
- **Idle:** a cart with no activity for 10 minutes shows "idle". It's never auto-deleted.

### 5.6 Payment matching
Input: `POST /api/payments/simulate {amount_inr}` (UI) or `POST /api/payments/notify {amount_inr, source, raw_text}` (future Android forwarder or soundbox webhook).
1. Candidates = open carts with no uncertain lines whose rounded total == amount.
2. Exactly one → close as UPI and reply "Cart A, ₹98 received".
3. More than one → `clarify.request` "Which cart, blue or green?" and wait for a voice or tap answer.
4. None → check whether amount = a cart total minus 1 rupee or less (rounding). If not, add to the **Unmatched payments** list and reply "₹X received, no matching bill".
5. Every payment is logged, matched or not.

### 5.7 Replies and TTS
- Speak only when a cart closes, credit is recorded, a query is answered or clarification is needed. While items are being added, play a soft chime only.
- Templates per language in `replies.py`, for example `credit_recorded`: ta "{name} kanakkula ₹{amt} ezhudhitten", hi "{name} ke khaate mein ₹{amt} likh diya", en "Added ₹{amt} to {name}'s account".
- Provider: Sarvam TTS when its key is set (return the audio as base64 in the `tts.say` event). Otherwise the frontend uses `window.speechSynthesis` with the matching `lang`.

### 5.8 Storage (SQLite at `/data/galla.db`, a Docker volume)
```
items(id TEXT PK, name_en, name_ta, name_hi, aliases JSON, unit, price_inr REAL, sold_by TEXT)  -- sold_by: unit|weight|amount
customers(id PK, name, phone NULL, created_at)
carts(id PK, color, label, customer_key, state, opened_at, closed_at, method NULL, customer_id NULL)
cart_lines(id PK, cart_id FK, item_id FK, qty REAL, unit, price_inr REAL, line_total REAL, confirmed BOOL, uncertain BOOL, source_utterance_id)
payments(id PK, amount_inr, source, raw_text, matched_cart_id NULL, received_at)
ledger(id PK, customer_id FK, cart_id FK NULL, delta_inr REAL, kind TEXT, at)   -- kind: credit|repayment
utterances(id PK, session_id, speaker_role, customer_key, text, lang, at)        -- text only, never audio
```
**Privacy:** audio is never written to disk. Only utterance text and bills are stored.

---

## 6. API and event protocol

### REST
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Liveness |
| GET | `/api/status` | `{stt: "sarvam"|"mock", stt_key_set, llm_key_set, tts: "sarvam"|"browser", diarization: bool}` |
| GET | `/api/catalog` | Items |
| GET | `/api/carts?state=open` | Open carts with lines |
| POST | `/api/carts/{id}/close` | Manual fallback `{method, customer_name?}` |
| PATCH | `/api/carts/{id}/lines/{line_id}` | Manual fallback edit |
| POST | `/api/utterance` | Dev and testing: inject `{speaker_role, customer_key, text}` |
| POST | `/api/payments/simulate` | `{amount_inr}` |
| POST | `/api/payments/notify` | `{amount_inr, source, raw_text}` |
| GET | `/api/bills` · `/api/ledger` · `/api/summary/today` | Read views |
| POST | `/api/demo/start` | `{scenario: "chennai_rush", speed: 1.0}` |
| POST | `/api/demo/stop` · `/api/reset` | Control |

### WebSockets
- `/ws/audio`: client → server binary frames (Int16 PCM, 16 kHz, mono, ~100 ms each). The first text message is `{"type":"start","lang":"auto"}`. If the STT key is missing, the server replies `{"type":"error","code":"key_not_set","provider":"sarvam"}` and closes.
- `/ws/events`: server → client JSON events:

| Event | Payload |
|---|---|
| `transcript.partial` / `transcript.final` | `{id, speaker_role, customer_key, color, text, lang}` |
| `cart.opened` / `cart.updated` | full cart object |
| `cart.closed` | `{cart_id, method, customer, total}` |
| `line.flagged` | `{cart_id, line_id, reason}` |
| `clarify.request` | `{question_text, options[]}` |
| `payment.received` | `{payment_id, amount, matched_cart_id|null}` |
| `tts.say` | `{text, lang, audio_b64|null}` |
| `system.status` | same as `/api/status` |

---

## 7. Configuration and dependencies

`.env.example` (committed, empty values):
```
SARVAM_API_KEY=
ELEVENLABS_API_KEY=
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=
LLM_MODEL=
STT_PROVIDER=auto        # auto | sarvam | elevenlabs | mock
TTS_PROVIDER=auto        # auto | sarvam | browser
REPLY_LANG=ta-IN         # ta-IN | hi-IN | en-IN
DATA_DIR=/data
```
`auto` = use the provider if its key is set, else the fallback.

**Dependency table (goes into the pitch deck)**
| Dependency | Used for | If it gets costly or stops working |
|---|---|---|
| Sarvam STT | Live Indian-language transcription | Swap provider behind the `STTProvider` interface (ElevenLabs, Google, Bhashini). Long term: an on-device open model. |
| ElevenLabs Scribe | Realtime diarization (optional) | LLM context attribution, then voice confirmation by the shopkeeper. |
| LLM (OpenAI-compatible) | Robust order parsing | Rules parser already handles the common patterns. Switch to a cheaper or open model through `LLM_BASE_URL`. |
| Sarvam TTS | Spoken replies | Browser/OS speech synthesis (free, offline). |
| UPI payment signal | Auto-closing bills | Simulated now. Later via Android notification forwarding or soundbox partners. Voice "cash mila" or "UPI vandhuchu" closes the bill manually. |

---

## 8. Repository layout
```
galla/
├── docker-compose.yml
├── Dockerfile                 # multi-stage: node build → python runtime
├── .env.example
├── README.md                  # one-command start, demo steps, keys, architecture image
├── LICENSE                    # MIT
├── docs/
│   ├── architecture.md        # this design, trimmed
│   └── decisions.md           # day-1 STT/diarization test results
├── server/
│   ├── pyproject.toml / requirements.txt (pinned)
│   ├── app/main.py            # FastAPI app, static files, routers
│   ├── app/{audio_gateway,attribution,carts,payments,ledger,replies,demo,status,db}.py
│   ├── app/stt/{base,sarvam,elevenlabs,mock}.py
│   ├── app/nlu/{actions,llm_parser,rules_parser,normalize}.py
│   ├── app/tts/{sarvam,browser}.py
│   ├── seed/catalog.json      # ~30 items with en/ta/hi names + aliases
│   ├── scenarios/chennai_rush.json, hindi_rush.json, noisy_rush.json
│   └── tests/                 # pytest: parser, cart engine, matcher, golden scenario
└── web/
    ├── package.json, vite.config.ts, index.html
    └── src/{App.tsx, store.ts, api.ts, ws.ts, audio/worklet.ts, screens/*, components/*}
```

---

## 9. Docker

`docker-compose.yml`
```yaml
services:
  galla:
    build: .
    ports: ["8000:8000"]
    env_file:
      - path: .env
        required: false        # app must start with no .env at all
    volumes: ["galla-data:/data"]
volumes:
  galla-data:
```

`Dockerfile` (outline)
```dockerfile
FROM node:20-alpine AS web
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/ .
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY server/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server/ .
COPY --from=web /web/dist ./static
ENV DATA_DIR=/data
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```
Checks: `env_file` with `required: false` needs Docker Compose v2.24+. If unsure, drop `env_file` and use `environment:` entries with `${VAR:-}` defaults so a missing `.env` never fails. Test on a machine with no `.env`.

---

## 10. Quality and testing
- **Unit tests (pytest):** number and fraction parsing for each language, rupee orders, corrections, confirmation vs duplicate add, payment matching (unique, ambiguous, none), credit balances.
- **Golden scenario test:** run `chennai_rush.json` through the pipeline with the rules parser and assert the final carts, bills and ledger. This guarantees the no-key demo works.
- **Noise scenario:** `noisy_rush.json` with chit-chat, a TV line and a misheard item. Asserts that ignores and clarifications behave.
- **Live check (with keys):** 10 recorded utterances from real shop visits. Log parse accuracy in `docs/decisions.md`.
- **Friend test** (§0) on Mac and Windows if possible.
- **Acceptance:** P0 items 1–7 pass with no keys. P1 items 8–12 pass with keys.

---

## 11. Demo video (≤ 3:00) storyboard
| Time | Shot |
|---|---|
| 0:00–0:20 | Problem: a real kirana counter at rush (shop-visit footage or photo). "Three customers, one shopkeeper, no free hand to bill." |
| 0:20–0:35 | `docker compose up` → Counter screen, key status chips. |
| 0:35–1:45 | **Live mic:** two teammates order at once in Tamil and Hindi, the shopkeeper repeats back, a correction. Two carts fill live. |
| 1:45–2:15 | Simulated "₹98 received" → cart A closes with spoken reply. "Ravi anna ka khaate mein likh do" → credit. Khata tab shows Ravi. |
| 2:15–2:35 | "Aaj ka total?" → spoken answer. Show an uncertain item being clarified by voice. |
| 2:35–3:00 | Architecture in one slide, fallbacks (works without keys), what's next (soundbox, pilot in 20 Chennai shops). |
Record live audio close to the laptop mic. Keep the demo-mode run as a backup take.

---

## 12. Pitch deck (PDF, text-first) outline
1. **Title:** Galla — voice billing that listens to the counter.
2. **Problem:** rush-hour sales, credit and UPI payments go unrecorded (from the Round 1 submission).
3. **Solution:** the conversation becomes the bill, with several customers, payment auto-close, and credit and cash by voice.
4. **Who it's for and how many:** kirana owners. About 1.3 crore kirana stores (Invest India estimate). First users: Chennai and Tamil Nadu shops with a payment soundbox.
5. **How it works:** pipeline in words (mic → STT → speaker → parser → carts → payment match → ledger).
6. **Why voice first.**
7. **What it depends on:** the dependency table from §7, including the fallbacks.
8. **Competition:** voice billing apps (BillZap, Pilloo AI, HisaabNow, DesiQR) make the shopkeeper dictate. We listen to the counter.
9. **Launch plan:** 20-shop Chennai pilot → shopkeeper referrals and a YouTube demo in Tamil → free core and paid ledger/credit features → soundbox partnership.
10. **Pilot metrics:** ≥90% of sales captured, ≥95% line accuracy, under 1 in 10 sales touched, 14 of 20 shops still using it in week 4.
11. **Team and what we built in Round 2.**

---

## 13. Optional live link
Only after P0 and P1 are done. Deploy the same Docker image to a host with HTTPS (needed for the mic), such as Render, Railway or Fly.io. Keys only in the host's secret settings, never in the repo. If the host's free tier sleeps, mention that in the submission.

---

## 14. Plan (27–30 Nov) and team split

| Day | Backend (person A) | Frontend (person B) | Content and integration (person C) |
|---|---|---|---|
| **Thu 27** | Repo, Dockerfile, compose; db + catalog seed; rules parser + normalisation; cart engine; demo player | Vite app; Counter screen with carts + transcript; `/ws/events` client | Catalog JSON (30 items, ta/hi aliases); scenarios; **day-1 STT test** (Sarvam modes, diarization) |
| **Fri 28** | Sarvam STT provider + `/ws/audio`; LLM parser with fallback; payment matcher; ledger | Mic AudioWorklet; payment simulator; Bills + Khata screens; key status chips | Shop visits: record 10–15 real utterances; tests for parser + golden scenario |
| **Sat 29** | Attribution layers A/B; clarification flow; replies + TTS; queries | Clarification tray; TTS playback; polish; demo controls | README; first full run-through; **friend test #1**; start the deck |
| **Sun 30** | Bug fixes only after 2 pm | Bug fixes only after 2 pm | Record video (by 4 pm); deck PDF; friend test #2; **submit by 8 pm** |

**Cut order if we run late:** live link → WhatsApp receipt → voiceprint → ElevenLabs diarization → Sarvam TTS. **Never cut:** the no-key demo mode, the payment match, the credit close.

---

## 15. Risks
| Risk | Mitigation |
|---|---|
| STT mishears short Tamil or Hindi orders | Aliases + fuzzy match. Shopkeeper repeat-back. Voice clarification. Demo mode as backup. |
| Speaker separation unreliable live | Layered attribution (§5.3). The demo script shows the intended behaviour. Be honest in the video. |
| Docker fails on the judge's machine | Single service, pinned versions, no heavy ML in the default image, no required `.env`, friend test on a clean machine. |
| A key gets committed | `.env` in `.gitignore`. Check `git log -p` before making the repo public. Rotate if leaked. |
| Rate limits or API outage during recording | Record early (Sat night take). Demo-mode fallback. |
| Running out of time | P0/P1/P2 cut order (§14). Submit by 8 pm, not 11:59 pm. |
