# Galla: voice billing that listens to the counter

Galla listens to the normal conversation at a kirana counter (Hindi, English or a mix of the two) and turns it into bills. It keeps a separate cart for each customer and treats the shopkeeper's repeat-back as confirmation. It closes a cart when the matching UPI payment arrives, and it closes cash and credit (khata) sales from a spoken line. The shopkeeper never types.

## Run it (one command, no keys needed)

```bash
docker compose up --build
```

Open **http://localhost:8000** and press **▶ Run demo**.

You don't need a `.env` file or any API keys. Without keys, Galla uses its own free parts: a rules parser, scripted demo speech and the browser's voice. Each feature that needs a key shows **"key not set"** in the top bar.

## What the demo shows

The **Kirana rush** scenario runs scripted speech through the real pipeline. Only the microphone is simulated; the parser, carts, payment matching and ledger are the real ones.

| Time | Who | Says | What Galla does |
|---|---|---|---|
| 0 s | Customer 1 | "Bhaiya, do doodh packet, ek Maggi" | Opens blue cart A: milk × 2, Maggi × 1 = ₹70 |
| 4 s | Customer 2 | "Bhaiya, aadha kilo cheeni, bees rupaye ka dhaniya" | Opens green cart B: sugar 500 g ₹22.50, coriander ₹20 |
| 8 s | Shopkeeper | "Haan, do doodh, ek Maggi" | Marks cart A's lines ✓ confirmed and does not add them again |
| 11 s | Customer 1 | "Nahi, teen doodh" | Changes milk to 3, so cart A is ₹98 |
| 15 s | UPI | ₹98 received | Closes cart A as UPI and says "Cart A, ₹98 received" |
| 19 s | Shopkeeper | "Ravi bhaiya ke khaate mein likh do" | Puts cart B on Ravi's khata (+₹42.50) |
| 24 s | Shopkeeper | "Aaj ka total?" | Says today's total: ₹140.50 (UPI ₹98, credit ₹42.50) |
| 28 s | Shopkeeper | "Ravi bhaiya ka kitna baaki?" | Says "Ravi owes ₹42.50" |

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
| `SARVAM_API_KEY` | Live mic speech-to-text (Hindi/English), so speech fills the carts | ₹100 signup credit (about 200 min of speech) | ready |
| `GROQ_API_KEY` | Free alternative live speech-to-text: Whisper large-v3 on Groq. Hindi only in practice, less accurate than Sarvam; its Devanagari is romanized for the parser | 20 clips/min per model (Galla switches to turbo when busy), 2,000/day | ready |
| `PYANNOTEAI_API_KEY` | Live speaker separation by pyannoteAI streaming (Live-1); the laptop's voiceprint still names the shopkeeper | 30-day trial, no card | ready |
| `SPEECHMATICS_API_KEY` | Alternative live speaker labels (`DIARIZER=speechmatics`) that recognise the enrolled shopkeeper by themselves | $100 credit, no card, 2 streams at once | ready |
| `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` | An LLM reads each line into cart actions (questions vs orders, removals, "sirf X", what "ek de do" refers to). Any OpenAI-compatible API; on Groq the `GROQ_API_KEY` is reused, so nothing extra is needed | Groq free tier: per model 8,000 tokens/min (~7 lines) and 1,000 lines/day; Galla rotates 3 models | ready |

Telling speakers apart needs no key: it runs on the laptop (see below). With `PYANNOTEAI_API_KEY`, pyannote's live stream does the grouping instead.

If a key is missing, or a service is down or rate-limited, Galla falls back to its free built-in part and nothing crashes.

## How it works

```
mic ─► speech-to-text ─► who is speaking ─► parser ─► cart engine ─► payment matcher ─► ledger (SQLite)
  (Sarvam | Groq | demo) (labels | LLM | ask)  (LLM; rules backup)  ▲                          │
                                                                   UPI "₹X received"       replies ─► voice
```

- **LLM parser** (`server/app/nlu/llm_parser.py`): each line goes to an LLM with who said it,
  their cart (or the open carts, for the shopkeeper), the last 90 s of conversation, the khata
  names and a short catalog, and comes back as the same actions the rules produce. On Groq's
  free tier it tries `qwen/qwen3.8-27b`, then `openai/gpt-oss-120b`, then `openai/gpt-oss-20b`
  when one is rate-limited; if none answers within 3 s, the rules parser below takes over. On
  15 hard counter lines (stock questions, "Maggi nikalo, sirf bread rakho", mixed question and
  order, "Ravivar" for khata customer Ravi, "ek de do" after "kadi patta hai?") qwen got 15
  right at ~0.28 s a line; gpt-oss-120b 14 at ~0.56 s. The demo scenarios keep using the rules
  so they work offline.
- **Rules parser** (`server/app/nlu/`, the backup): number words, fractions (`aadha`, `paav`, `sawa`, `dedh`), units, rupee orders (`bees rupaye ka`), corrections (`nahi, teen`), removals (`hatao`, `nahi chahiye`), closing a sale (`khaate mein likh do`, `udhaar`, `cash mila`, `UPI aaya`) and questions (`aaj ka total`, `kitna baaki`). Whisper's Devanagari output is romanized first (`nlu/romanize.py`).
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
- **Privacy:** audio is never written to disk, unless you turn on the test bench recorder
  (`BENCH_RECORD=1`, see below). Galla stores utterance text, bills, and the shopkeeper's
  voiceprint (192 numbers, not audio). Voiceprints never leave the laptop. With
  `PYANNOTEAI_API_KEY` set, the mic audio is also streamed to pyannoteAI while listening.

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

- **Spelling hints:** each clip goes to Sarvam with up to 50 hints (`keyterms`): the 12 most
  recent khata customer names first (Sarvam hears "Ravi" as "Ravivar" without help), then each
  item's spoken name from the catalog's `keyterms` field (Maggi, Parle-G, dhaniya, kadi patta,
  Surf Excel ...). The list is kept short on purpose, because every hint is also a word the
  model may "hear" in noise.

- **Models:** Silero VAD and 3D-Speaker CAM++ through `sherpa-onnx` on the CPU (no PyTorch,
  about 29 MB, downloaded and checksum-checked when the image is built).
- **Shopkeeper:** enrolled once on the **Voices** tab (30–60 s of them talking alone, saved in the
  data volume). Customers are picked up as they speak: a voice that matches nobody (score below
  `SPEAKER_NEW`) gets the next customer number; one that matches (`SPEAKER_MATCH` or above) keeps it.
- **When unsure,** Galla doesn't guess. Clips under 0.5 s, or a score between the two
  thresholds, carry on from whoever just spoke if they follow within 0.8 s; otherwise they are
  "unknown", and items said by an unknown voice go to the **Which customer?** tray.
- **Without `SARVAM_API_KEY` or `GROQ_API_KEY`** the mic still works and shows who spoke when, with no text.
- **With `PYANNOTEAI_API_KEY`** (`server/app/speaker/pyannote_live.py`): the mic audio is also
  streamed to pyannoteAI's live diarization (`/v1/live`, model Live-1, 100 ms float32 chunks).
  pyannote keeps one anonymous label per voice for the whole session (speaker changes arrive
  about 0.4 s after they happen) and each clip takes the label it overlaps most. Live-1 can't
  match voiceprints, so every line of 1 s or more is also fingerprinted with the local CAM++
  model. The shopkeeper is whoever matches the enrolled voiceprint, whatever pyannote's label
  says. Each customer keeps the CAM++ prints of their own lines, which fixes pyannote's two
  mistakes:
  - **Two people under one label:** a line that sounds like nobody under that label (score
    below `SPEAKER_NEW`) becomes a new customer.
  - **One person under a new label:** a line joins an earlier customer only when CAM++ is very
    sure (0.70). In testing, two different men scored up to 0.62 against each other, and a
    shared bill is worse than a second cart.

  Lines under 1 s carry too little voice to fingerprint and follow pyannote's label. The
  stream takes about 4 s to open; until then, or if it fails, labels come from the laptop alone.
  On a test bench run with four synthetic voices (17 lines), local-only got the speaker right
  on 12, pyannote plus the voiceprint on 16, and shopkeeper vs customer on all 17. Set
  `DIARIZER=local` to turn it off.
- **With `SPEECHMATICS_API_KEY` and `DIARIZER=speechmatics`** (`server/app/speaker/speechmatics_live.py`):
  the same, but Speechmatics' realtime API labels the speakers. Recording the shopkeeper on the
  Voices tab also enrols them with Speechmatics, so their words come back labelled SHOPKEEPER
  (the CAM++ voiceprint still checks every line of 1 s or more). Galla ignores Speechmatics'
  text and keeps Sarvam's. On the same 18-line test as above:

  | Speaker labels | Right speaker | Shopkeeper vs customer | Extra wait for the label (p50 / p95) |
  |---|---|---|---|
  | pyannote + voiceprint | 17/18 | 18/18 | 2 ms / 0.17 s |
  | Speechmatics, sensitivity 0.5 (its default) | 14/18 | 18/18 | 0.8 s / 1.7 s |
  | **Speechmatics, sensitivity 0.7** (Galla's default) | **18/18** (twice) | 18/18 | 0.8 s / 1.65 s |
  | Speechmatics, sensitivity 0.9 | 17/18 | 17/18 | 0.75 s / 1.65 s |
  | Speechmatics, 0.5 with `prefer_current_speaker` | 13/18 | 18/18 | 0.8 s / 1.65 s |

  At its default sensitivity Speechmatics put two similar male customers under one label; 0.7
  separated them, and it named the shopkeeper on every line by itself. Its labels arrive later
  than pyannote's (it finalises words up to 1 s after they are said). Tune with
  `SPEECHMATICS_SENSITIVITY` and `SPEECHMATICS_PREFER_CURRENT_SPEAKER` (false by default).
  Synthetic voices; check on real ones with the test bench.
- **People talking back to back** (no pause for the speech detector to cut on) used to land in
  one line, so one person's cart got everyone's items. With a live diarizer, Galla now cuts the
  line where the diarizer heard the speaker change and transcribes each piece on its own
  (`SPEAKER_SPLIT=1`, the default). On a 35 s rush of 18 lines said back to back, with two
  overlapping pairs: without splitting, the speech detector made 4 clips, all mixed, and no
  line went to the right person; with it, 14 clips, and 9 of 18 lines went to the right person
  in a clip of their own. Two people talking at the very same moment still can't be separated.
  Sarvam has no setting for this: its speaker separation is in the batch API only.
- **Speed:** Sarvam starts as soon as a line is cut, while the diarizer's label is on its way;
  a line of one speaker (most lines) is ready when its label is. Speechmatics runs at its
  shortest `max_delay` (0.7 s), and lines are capped at `SPEAKER_MAX_LINE_S` (8 s). Text was
  ready 0.7-1.3 s after a line was cut (Speechmatics; 1.15 s typical), against 0.7-2.5 s before.
  Voiceprints run on a thread of their own, so slow network lookups can't hold them up.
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
   it. **Play into the counter** streams it through the live path, so with a speech-to-text key set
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

### Test bench: how well does Galla hear the counter?

The bench saves real counter sessions and replays every line through every speech-to-text
option, so you can see exactly where words or speakers go wrong.

1. **Turn on recording.** Put `BENCH_RECORD=1` in `.env`, then `docker compose up -d`. Every
   mic session (and every recording you **Play into the counter** on the Voices tab) is saved
   to `galla/bench/<date_time>/`: `session.wav`, each line as `clips/0001.wav` exactly as it
   was sent for transcription, and `lines.json` with who Galla thought spoke and what it heard.
   Sessions where nobody spoke are not kept.
2. **Record a rush.** `docker compose exec galla python -m app.bench script` prints about 60
   lines to read at the counter: the shopkeeper plus customers A, B and C, with quantities,
   brands, names, payments, one-word replies and English. Read half of it with a TV or phone
   playing Hindi nearby, and finish with a minute of only background noise.
3. **Write down the truth.** Open `galla/bench/<session>/truth.csv` and fill in `who`
   (`shop`, `A`, `B`, ... or `-` for noise) and `said` for each clip. Listening is easiest from
   `report.html` (step 4). If you read the script, `run --script` fills these in for you from
   the closest script line; check every row it marks.
4. **Run it.**

   ```bash
   docker compose exec galla python -m app.bench run            # newest session
   docker compose exec galla python -m app.bench run --script   # ...and pre-fill truth.csv
   ```

   It sends every clip to Sarvam (translit with hints, without hints, codemix) and Groq
   Whisper. It also recomputes the speaker labels: local voiceprints only, and pyannote's saved
   labels replayed through the current rules (no new pyannote cost). Then it prints a score
   table and writes `galla/bench/<session>/report.html`, which has an audio player for every
   clip next to the truth and what each option heard. Transcripts are cached in
   `results.json`, so after you edit `truth.csv`, running again is free. About ₹0.49 of
   Sarvam credit per minute of speech per Sarvam option.

   - **Cart lines right:** the text leads to exactly the cart action the true words lead to.
     This is the number that matters.
   - **Word errors:** spelling-tolerant ("dhaniya" = "dhania", "do" = "2", "दूध" = "doodh").
   - **Noise → cart:** noise clips that put something in a cart. Should be 0.
   - **Who spoke:** the shopkeeper must be the shopkeeper. Each customer must keep one
     customer number, and two customers must not share one.

   Options: `--variant` to pick options (`sarvam-oldhints`, `sarvam-v3`, `groq-turbo` are also
   available), `--names Ravi,Sunita` to add hint names, `--fresh` to re-transcribe, `--no-stt`
   to only re-score. `python -m app.bench cut recording.wav [--diarizer pyannote|speechmatics]` turns any WAV file
   into a session without the browser; `python -m app.bench list` shows the sessions.

## Project layout

```
docker-compose.yml   Dockerfile (multi-stage: Node build → Python runtime)   .env.example
server/  FastAPI app (app/; app/speaker/ = voiceprints, app/stt.py = Sarvam + Groq Whisper,
         app/bench/ = test bench),
         seed/catalog.json (37 items with English and Hindi names), scenarios/*.json (demo scripts),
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
