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
| `SARVAM_API_KEY` | Live mic speech-to-text (Tamil/Hindi/English), so speech fills the carts | ₹100 signup credit (about 200 min of speech) | ready |
| `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` | LLM parser for messy real speech. Works with any OpenAI-compatible API | Groq or Gemini free tier | next build |

Telling speakers apart needs no key: it runs on the laptop (see below).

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
- **Speaker layer** (`server/app/speaker/`): see the next section.
- **Privacy:** audio is never written to disk. Galla stores utterance text, bills, and the
  shopkeeper's voiceprint (192 numbers, not audio). Voiceprints never leave the laptop.

## Live mic and speakers

Each stretch of speech is cut out on the laptop, given a speaker label, and only then sent for
text, so a customer's items always land in their own cart.

```
browser mic ─► 16 kHz PCM ─► /ws/audio ─► auto-gain ─► speech detector (Silero VAD)
                                                              │ one clip per stretch of speech
                                     voiceprint (CAM++, ~30 ms) ─► match: Shopkeeper / Customer N / unsure
                                                              │
                          Sarvam speech-to-text (saaras:v4, translit) ─► parser ─► that speaker's cart
```

- **Models:** Silero VAD and 3D-Speaker CAM++ through `sherpa-onnx` on the CPU (no PyTorch,
  about 29 MB, downloaded and checksum-checked when the image is built).
- **Shopkeeper:** enrolled once on the **Voices** tab (30–60 s of them talking alone, saved in the
  data volume). Customers are picked up as they speak: a voice that matches nobody (score below
  `SPEAKER_NEW`) gets the next customer number; one that matches (`SPEAKER_MATCH` or above) keeps it.
- **When unsure,** Galla doesn't guess. Clips under 0.5 s, or a score between the two
  thresholds, carry on from whoever just spoke if they follow within 0.8 s; otherwise they are
  "unknown", and items said by an unknown voice go to the **Which customer?** tray.
- **Without `SARVAM_API_KEY`** the mic still works and shows who spoke when, with no text.
- **Speed:** a label is ready about 0.5 s after someone stops talking (0.4 s of silence to be sure
  they stopped, plus about 0.1 s of work).
- **Known limit:** a quiet customer in a loud room (under about 6 dB above the noise) is not
  picked up. Put the laptop, or a cheap clip-on mic, close to where customers stand.

### Testing the speaker layer

1. **Enroll the shopkeeper.** Voices tab → **Record shopkeeper**. Read the lines shown, 30–60 s,
   nobody else talking. Aim for consistency of 0.6 or more.
2. **Live test.** Voices tab → **Start listening**. Take turns with two or three people, a sentence
   or two each. The shopkeeper should always show as *Shopkeeper*; each new person should get the
   next *Customer* number and keep it. Hover a row to see the scores behind each decision.
3. **Test a recording.** Record a role-play on a phone, then **Load a recording** on the Voices
   tab (any format the browser plays). You get a timeline of who spoke when; click a row to hear
   it. **Play into the counter** streams it through the live path, so with `SARVAM_API_KEY` set
   the carts fill exactly as they would from the mic. Record once, replay as often as you like.
4. **Tune the thresholds** on your own voices. Record 5–10 short clips per person, named
   `<person>_<n>.wav` (on a Mac: `afconvert -f WAVE -d LEI16@16000 -c 1 in.m4a out.wav`), then:

   ```bash
   docker compose cp ./clips galla:/tmp/clips
   docker compose exec galla python -m app.speaker.cli calibrate /tmp/clips
   docker compose exec galla python -m app.speaker.cli label /tmp/clips/rush.wav --shop /tmp/clips/shop.wav
   ```

   `calibrate` prints same-voice and different-voice score ranges by clip length and suggests
   `SPEAKER_MATCH` / `SPEAKER_NEW` for `.env`.

## Project layout

```
docker-compose.yml   Dockerfile (multi-stage: Node build → Python runtime)   .env.example
server/  FastAPI app (app/; app/speaker/ = voiceprints, app/stt.py = Sarvam),
         seed/catalog.json (37 items with Tamil and Hindi names), scenarios/*.json (demo scripts),
         scripts/fetch_models.py, tests/ (pytest)
web/     React + Vite + TypeScript app (Counter, Bills, Khata, Catalog, Voices, Settings)
```

## Development

```bash
# Backend tests (no local Python needed). The real-voice tests in tests/test_speaker_audio.py
# also need the models and sherpa-onnx's test clips (https://github.com/csukuangfj/sr-data):
# mount them and set GALLA_TEST_AUDIO + SPEAKER_MODEL_DIR; otherwise they are skipped.
docker run --rm -v "$PWD/server":/app -w /app python:3.11-slim \
  sh -c "pip install -q -r requirements-dev.txt && pytest -q"

# Or inside the running app (models already there):
docker compose exec galla sh -c "pip install -q pytest && pytest -q"

# Backend with reload, then the web app with hot reload (Vite proxies /api and /ws to :8000)
cd server && pip install -r requirements-dev.txt && uvicorn app.main:app --reload
cd web && npm install && npm run dev      # http://localhost:5173
```

## License

MIT
