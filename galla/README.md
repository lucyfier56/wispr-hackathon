# Galla: voice billing that listens to the counter

Galla listens to the normal conversation at a kirana counter (Tamil, Hindi, English or a mix of them) and turns it into bills. It keeps a separate cart for each customer and treats the shopkeeper's repeat-back as confirmation. It closes a cart when the matching UPI payment arrives, and it closes cash and credit (khata) sales from a spoken line. The shopkeeper never types.

## Run it (one command, no keys needed)

```bash
docker compose up --build
```

Open **http://localhost:8000** and press **▶ Run demo**.

You don't need a `.env` file or any API keys. Without keys, Galla uses its own free parts: a rules parser, scripted demo speech and the browser's voice. Each feature that needs a key shows **"key not set"** in the top bar.

## What the demo shows

The **Chennai rush** scenario runs scripted speech through the real pipeline. Only the microphone is simulated; the parser, carts, payment matching and ledger are the real ones.

| Time | Who | Says | What Galla does |
|---|---|---|---|
| 0 s | Customer 1 | "Anna, rendu paal packet, oru Maggi" | Opens blue cart A: milk × 2, Maggi × 1 = ₹70 |
| 4 s | Customer 2 | "Bhaiya, aadha kilo cheeni, bees rupaye ka dhaniya" | Opens green cart B: sugar 500 g ₹22.50, coriander ₹20 |
| 8 s | Shopkeeper | "Haan, do doodh, ek Maggi" | Marks cart A's lines ✓ confirmed and does not add them again |
| 11 s | Customer 1 | "Illa, moonu paal" | Changes milk to 3, so cart A is ₹98 |
| 15 s | UPI | ₹98 received | Closes cart A as UPI and says "Cart A, ₹98 received" |
| 19 s | Shopkeeper | "Ravi anna ka khaate mein likh do" | Puts cart B on Ravi's khata (+₹42.50) |
| 24 s | Shopkeeper | "Aaj ka total?" | Says today's total: ₹140.50 (UPI ₹98, credit ₹42.50) |
| 28 s | Shopkeeper | "Ravi anna evlo baaki?" | Says "Ravi owes ₹42.50" |

Two more scenarios are in the dropdown:
- **Hindi rush:** a removal ("dal nahi chahiye") and a customer paying cash by voice.
- **Noisy counter:**
  - a TV playing in the background
  - a misheard item that shows up as **?** until the shopkeeper confirms it
  - a line nobody claims, which goes to the **"Which customer?"** tray and is answered by saying "green"
  - an item that isn't in the catalog
  - a ₹500 payment that matches no bill and is flagged rather than guessed

To try your own sentences, open **"Try a line without the mic"** under the carts and pick who is speaking. The **UPI payment simulator** on the right sends a "₹X received" event.

## Optional keys (all have free tiers)

Copy `.env.example` to `.env`, fill in whatever you have, and run `docker compose up --build` again.

| Key | Unlocks | Free tier | Status |
|---|---|---|---|
| `SARVAM_API_KEY` | Live mic speech-to-text (Tamil/Hindi/English) and Sarvam voice replies | ₹100 signup credit (about 200 min of speech-to-text) | next build |
| `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` | LLM parser for messy real speech. Works with any OpenAI-compatible API | Groq or Gemini free tier | next build |
| `ELEVENLABS_API_KEY` | Telling speakers apart in live mode | About 30 min on the free plan | next build |

If a key is missing, or a service is down or rate-limited, Galla falls back to its free built-in part and nothing crashes.

## How it works

```
mic ─► speech-to-text ─► who is speaking ─► parser ─► cart engine ─► payment matcher ─► ledger (SQLite)
       (Sarvam | demo)   (labels | LLM | ask)  (rules; LLM next)      ▲                          │
                                                                   UPI "₹X received"       replies ─► voice
```

- **Parser** (`server/app/nlu/`): number words, fractions (`aadha`, `arai`, `paav`, `dedh`), units, rupee orders (`bees rupaye ka`, `irubadhu rupaikku`), corrections (`illa, moonu`), removals (`venaam`, `nahi chahiye`), closing a sale (`khaate mein likh do`, `kanakkula ezhudhu`, `cash mila`, `UPI vandhuchu`) and questions (`aaj ka total`, `evlo baaki`).
- **Cart engine** (`server/app/carts.py`, `pipeline.py`):
  - one cart per customer, each with its own colour
  - a shopkeeper repeat-back within 20 s confirms lines instead of adding them again
  - anything Galla isn't sure of is marked **?**
- **Payment matching** (`server/app/payments.py`):
  - closes the one open cart whose total equals the payment
  - if several carts match, it asks which one
  - if none match, it flags the payment
  - carts with **?** lines never match
- **Privacy:** audio is never written to disk. Galla stores only utterance text and bills.

## Project layout

```
docker-compose.yml   Dockerfile (multi-stage: Node build → Python runtime)   .env.example
server/  FastAPI app (app/), seed/catalog.json (36 items with Tamil and Hindi names),
         scenarios/*.json (demo scripts), tests/ (pytest)
web/     React + Vite + TypeScript app (Counter, Bills, Khata, Catalog, Settings)
```

## Development

```bash
# Backend tests (no local Python needed)
docker run --rm -v "$PWD/server":/app -w /app python:3.11-slim \
  sh -c "pip install -q -r requirements-dev.txt && pytest -q"

# Backend with reload, then the web app with hot reload (Vite proxies /api and /ws to :8000)
cd server && pip install -r requirements-dev.txt && uvicorn app.main:app --reload
cd web && npm install && npm run dev      # http://localhost:5173
```

## License

MIT
