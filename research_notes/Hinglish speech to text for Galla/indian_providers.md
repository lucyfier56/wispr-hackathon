# India-focused speech-to-text providers for per-clip Hindi + Hinglish transcription (Galla), state as of 28 Nov 2026

Scope: Sarvam, AI4Bharat/Bhashini, Smallest.ai Pulse, Gnani Vachana/Prisma, Reverie, FonadaLabs Kapture V3, Krutrim, plus India-built Hindi STT that launched or changed in 2025–2026 (Bodhan AI Indic-Transcribe, Murf Finch-Indic; Navana and Shunya briefly). Hindi + English only; Tamil ignored. Galla's use case is one 0.5–10 s, 16 kHz mono WAV clip per spoken line sent to a REST endpoint, so the notes focus on **per-clip REST**, not streaming.

This builds on `Live transcription API with diarization/indian_streaming_apis.md` and `indic_streaming_accuracy.md` and corrects them where needed. Labels used:
- **Independent**: no author works for an evaluated vendor.
- **Benchmark operator**: Voice Arena runs the Monsoon leaderboard. It sells no ASR on its own board, but its draft transcripts came from "internal ASR models".
- **Vendor-reported**: a provider's claim about itself.
- **Competitor-published**: a provider's numbers about rivals.
- **(search summary)**: the fact comes from a search-engine summary, not a page I read directly.
- **(prior note)**: the fact was fetched in the earlier research notes and not re-fetched here.

**Corrections and additions to the earlier notes:**
1. The HF Open ASR leaderboard **now has a Hindi track** (Monsoon hi-IN), so the earlier "no Indic track found" is out of date.
2. Voice Arena publishes a separate, larger Hindi leaderboard on the same Monsoon data that **does** include Sarvam and Gnani.
3. Smallest Pulse keyword boosting **works on pre-recorded HTTP** (up to 1,000 keywords per request), not only on the WebSocket.
4. Sarvam's REST and model docs no longer mention **Saarika**. Only `saaras:v4` (default) and `saaras:v3` (legacy) are accepted.
5. Three India-built Hindi APIs are new to these notes: FonadaLabs Kapture V3, Bodhan AI Indic-Transcribe, and Murf Finch-Indic.

---

## Q1. What independent Hindi and Hindi-English (code-mixed) accuracy evidence exists for each provider?

### Takeaway
**Sarvam has independent Hindi evidence from four benchmarks.**
- Voice of India: Sarvam Audio 5.0 OIWER and Saarika 2.5 6.2.
- Voice Arena Monsoon: Saaras v3 3.69 / 5.50 OI-WER (private / public split), ranked #2.
- Vaani: Saaras v3 13.1, tied for best open/commercial after Gemini.
- Sthānika: saaras:v4 14.68 WER.

The current default, **saaras:v4, appears only in Sthānika.**

**Monsoon is the closest public proxy for counter speech.** It is unscripted, heavily code-mixed everyday Hindi recorded on users' own handsets with background noise kept, with 6.4 s mean clips. Its Voice Arena leaderboard ranks:
- #1 Bodhan AI Indic-Transcribe Core: 3.39
- #2 Sarvam Saaras v3: 3.69
- #4 Murf Finch-1 streaming: 4.68
- #15 Gnani Prisma v2.5: 7.24

**FonadaLabs Kapture V3's "No. 1 in Hindi" is a claim about the HF Open ASR leaderboard, and that board does not list Sarvam, Bodhan or Murf.** Kapture is absent from Voice Arena's board. Its self-reported Monsoon number (6.21) is worse than Saaras v3's public-split 5.50 on Voice Arena.

**No independent Hindi numbers exist for** Smallest Pulse, Reverie, Bhashini-hosted models (beyond open IndicConformer), Gnani Prisma v3.0, or Saaras v4 in Hinglish/romanized modes.

**No benchmark scores romanized output, grocery vocabulary, or number words.**

### Cited Findings

#### Fact-sheet summary (every cell is sourced in the sections below)

| Provider / model | Best independent Hindi evidence | Output-script options | Biasing | Per-clip REST, max length | Free allowance (Nov 2026) | Signup friction |
|---|---|---|---|---|---|---|
| **Sarvam** `saaras:v4` (default), `saaras:v3` (legacy) | VoI: Sarvam Audio 5.0, Saarika 2.5 6.2 OIWER. Monsoon (VA): Saaras v3 3.69 priv / 5.50 pub (#2). Vaani: Saaras v3 13.1. Sthānika: v4 14.68 WER | `transcribe` (Devanagari, digits), `translit` (all Latin), `codemix` (Devanagari + Latin English), `verbatim` (spoken numbers), `translate` | `keyterms` ≤50 terms × 64 chars, v4 only | `POST /speech-to-text`, 30 s | ₹100, no expiry (≈204 min at ₹0.49/min) | "Verified user"; method undocumented |
| **Bodhan AI** Indic-Transcribe Core / Flex (with AI4Bharat, Sep 2026) | Monsoon (VA): Core 3.39 / 5.60 (#1), Flex 4.01 / 5.48 (#3) | Core: native script only, English in Devanagari, numbers as words. Flex: native, romanized or mixed (per press) | Not documented | OpenAI-compatible `api.bodhan.ai/v1`; ≤30 s windows | ₹10 credit (≈100 min at ₹0.10/min) | console.bodhan.ai; details unknown |
| **Murf** Finch-Indic 1.0 (beta) | Monsoon (VA): "Finch-1 Streaming" 4.68 / 6.50 (#4) | Not documented | `keywords` (limits not stated) | File REST + India-region WS | Not found; "5 concurrent" free tier (search summary) | Not documented |
| **FonadaLabs** Kapture V3 | HF Open ASR Hindi #1 (snapshot 9 Nov 2026; Sarvam not on board). Not on VA board | Devanagari + English in Latin ("Sir नहीं ऐसा कुछ होता"); no romanized mode | **None** | `POST api.fonada.ai/v3/asr/transcribe`, any length, 25 MB | 2,000 credits on Free plan (≈4 h at ₹6/h); Capterra says 8,000–10,000 | Not documented |
| **Gnani** Prisma v2.5 (default) / v3.0 | Monsoon (VA): v2.5 7.24 / 8.74 (#15). v3.0: none | `verbatim`, `transcribe` (ITN), `codemix` and `transliterate` (v3.0) | v3.0 `keyterms` ≤200; v2.5 `bias_list` ≤100 single words | `POST api.vachana.ai/stt/v3`, 30 s | Free credits, amount unknown, no card (prior note) | Keys "within 1 business day" (prior note) |
| **Smallest.ai** Pulse | None independent. Vendor: FLEURS Hindi 6.17 (streaming), contact-centre 10.20 | `hi` = bilingual mixed-script; `hi-dev` = Devanagari (streaming only) | `keywords` ≤1,000 per HTTP request, ≤100 on WS | `POST /waves/v1/stt/?model=pulse`; max not stated | $1 (docs) vs $10 (G2) | Self-serve; card not stated |
| **Reverie** | None found | `hi_en` "Hinglish" code; script undocumented | Not documented | File + streaming APIs | 5 h file + 5 h streaming, 1-year expiry (prior note) | Not documented |
| **Bhashini / ULCA** (AI4Bharat models) | Open IndicConformer: VoI 8.2, Sthānika 14.4, Vaani 13.1 (open weights, not necessarily the hosted service) | Not documented | Not documented | Pipeline config → compute, base64 audio | Free, "proof-of-concept use only" | Email verification, ≤5 keys (prior note) |
| **Krutrim** | — | — | — | No hosted STT API found | — | — |

#### Voice Arena Hindi STT leaderboard (Monsoon conversational test; OI-WER %; benchmark operator)
- **Dataset:** "Conversational ASR (Monsoon Test)", combining a public and a private test set and ranked on the private set. Scored with OI-WER, "the same metric as the Open ASR Leaderboard" (`pip install voi-oiwer`). The page shows no last-updated date beyond "© 2026" — [Voice Arena Hindi leaderboard](https://voicearena.com/stt-leaderboard/hindi)
- **India-built entries (private / public OI-WER, private 95% CI):** — [Voice Arena Hindi leaderboard](https://voicearena.com/stt-leaderboard/hindi)

  | Rank | Model | Private | Public | 95% CI |
  |---|---|---|---|---|
  | #1 | Bodhan AI BIndic Transcribe Core (open source) | 3.39 | 5.60 | 3.30–3.49 |
  | #2 | **Sarvam Saaras v3** | 3.69 | 5.50 | 3.59–3.79 |
  | #3 | Bodhan Transcribe Flex | 4.01 | 5.48 | — |
  | #4 | Murf AI "MFinch-1 Streaming" | 4.68 | 6.50 | — |
  | #14 | ARTPARK & IISc Vaani 1.0 (open source) | 7.23 | 11.00 | — |
  | #15 | **Gnani Prisma v2.5** | 7.24 | 8.74 | — |

- **Global comparators on the same board (private / public):** Amazon Transcribe 4.69 / 7.24, Microsoft MAI-Transcribe-2 4.79 / 5.70, Gemini 3.5 Transcribe Live 5.11 / 7.17, ElevenLabs Scribe v3 5.47 / 8.31, Scribe v2 5.76 / 7.92, OpenAI GPT Transcribe 6.94 / 8.12, Deepgram Nova-3 streaming 9.87 / 14.65, Scribe v2 Realtime 26.50 / 28.12 — [Voice Arena Hindi leaderboard](https://voicearena.com/stt-leaderboard/hindi)
- **Absent from the board:** Saaras v4, Smallest Pulse, FonadaLabs Kapture, Reverie, IndicConformer and Soniox — [Voice Arena Hindi leaderboard](https://voicearena.com/stt-leaderboard/hindi)
- **Monsoon hi-IN data:**
  - Public split: 1.33 h, 468 speakers, 202 districts, 315 devices, mean/median clip 6.4 s / 5.0 s.
  - Private split: 4.47 h, 1,571 speakers, 295 districts, 582 devices.
  - Recording: two-person unscripted conversations on everyday topics, on the speakers' own handsets and connections. "Natural background noise was deliberately kept."
  - Code-mixing: "Everyday Hindi speech is heavily code-mixed", so references use a lattice of accepted spellings.
  - Draft transcripts came from Voice Arena's "internal ASR models".
  - Source: [HF/Voice Arena blog: Open ASR Leaderboard adds Hindi](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md)

#### Hugging Face Open ASR Leaderboard, Hindi (Monsoon hi-IN, OIWER)
- Hindi was added via Voice Arena's Monsoon hi-IN set and is "the first Indic language" on the multilingual tab. Coverage of the launch is dated around 28 Aug 2026 (search summary) — [HF blog (raw)](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md); [ai-tldr summary](https://ai-tldr.dev/releases/huggingface-open-asr-leaderboard-hindi/)
- **Snapshot of 9 Nov 2026, as published by Wispr (a vendor):** ranked order is Fonada Kapture v3, Wispr Canto-2 (7.01%), Meta Muse Voice Transcribe, ElevenLabs Scribe v2, OpenAI GPT Transcribe, AI4Bharat IndicConformer 600M, Soniox stt-async v5, Azure, NVIDIA Nemotron 3.5 Transcribe, Canto-1, ARTPARK-IISc SraVaani 1.0, Sprag Symphony, AssemblyAI, Qwen3-ASR and Nemotron 3.5 Streaming. "Sarvam, Deepgram, and Gemini do not appear" — [Wispr Canto-2 post, 23 Nov 2026](https://wisprflow.ai/canto-2)
- **Fonada's claim:** 6.54% average WER on the Hindi benchmark, ranked No. 1. Press release dated 4 Nov 2026 (search summary) — [Business News Week](https://businessnewsweek.in/business/indian-ai-start-up-beats-global-giants-in-the-open-asr-leaderboard-vertical-on-worlds-most-credible-and-independent-ai-evaluation-platform-hugging-face-fonadaskapture-v3-r/)
- A Fonada LinkedIn post gives 6.54 for Kapture vs 7.16 for Meta Muse, averaging the public and private sets (search summary) — [LinkedIn](https://www.linkedin.com/in/divya-thakurr/)

#### FonadaLabs Kapture V3: other accuracy claims (all vendor-reported)
- **Model card**, measured 2026-10-22: Monsoon hi-IN OI-WER **6.21**; Vaani Benchmark V1.0 Hindi WER **13.1** (3 references); Vistaar 10-language sample 17.43. Open ASR results "will be added". No competitor rows — [fonada/kapture-v3 card](https://huggingface.co/fonada/kapture-v3)
- **Third-party integrator PR** (unnamed "batch board"): Kapture v3 "leads Hindi (7.7% WER)". No datasets or competitors are named — [SpekoAI gateway PR #175](https://github.com/SpekoAI/gateway/pull/175)

#### Voice of India (independent: IIT Madras + Josh Talks; unscripted telephone speech; OIWER)
- Hindi results: Sarvam Audio 5.0, Saarika 2.5 6.2, Gemini 3 Pro 6.0, Amazon 6.8, Scribe v2 7.7, IndicConformer 8.2, Microsoft 11.4, Deepgram Nova-3 13.0 (prior note) — [Voice of India PDF](https://arxiv.org/pdf/2604.19151)
- Short utterances: "Short utterances are most affected due to limited semantic context". Amazon goes from 10.45% (>5 s) to 18.74% (<2 s) (prior note) — [Voice of India PDF](https://arxiv.org/pdf/2604.19151)
- The earlier notes extracted no Gnani, Smallest, Reverie or Fonada rows (not re-verified against the full table).
- **Conflicting vendor version (Bodhan model card):** "Voice of India" Hindi OIWER of Indic-Transcribe-core 3.5, Saaras V3 3.8, Flex 4.1, IndicConformer 6.5, Gemini 3 Pro 9.3. These do not match the paper's numbers (IndicConformer 8.2, Gemini 3 Pro 6.0), so they likely come from a different split or version — [Bodhan Indic-Transcribe-core card](https://huggingface.co/bodhan-ai/indic-transcribe-core)

#### Vaani Benchmark V1.0 (Hindi; spontaneous speech; mean clip 7.8 s)
- WER under Approaches 1/2/3:
  - Gemini-3.1-Pro 19.0 / 15.6 / 12.3
  - **Sarvam Saaras v3 19.5 / 16.4 / 13.1**
  - IndicConformer-600m 20.0 / 16.8 / 13.1
  - Google Chirp 3 22.5 / 19.2 / 15.6
  - Azure 26.6 / 23.6 / 18.7
  - Source (prior note): [Vaani v2](https://arxiv.org/html/2606.21408v2)
- Kapture V3 self-reports 13.1 on Vaani (3 references), which ties Saaras v3 and IndicConformer rather than beating them — [fonada/kapture-v3 card](https://huggingface.co/fonada/kapture-v3)

#### Sthānika (independent; IndicVoices)
- Hindi WER: IndicConformer 14.4, **Sarvam saaras:v4 14.68 (CER 7.43)**, Soniox async v5 19.42, Deepgram nova-3 25.60 (prior note). This is the only independent saaras:v4 number found — [Sthānika report](https://sthanika.ai/research/what-it-actually-said)

#### Vendor- and competitor-published numbers
- **Smallest Pulse model card (competitor-published for Sarvam):**
  - FLEURS Hindi streaming WER: Pulse 6.17, **Sarvam 4.18**, Soniox 5.54, **"Sarvam code-switch" 8.62**, Scribe 10.67, Deepgram 14.08.
  - Pre-recorded FLEURS Hindi: Pulse 6.3.
  - Real contact-centre Hindi calls: Pulse 10.20 WER / 6.74 CER vs **Saaras v4 12.04 / 8.78**, Deepgram Nova-3 13.07, Soniox v5 15.82.
  - No Hinglish benchmark.
  - Source: [Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse)
- **Gnani (competitor-published), GramVaani Hindi, May 2026:** Sarvam Saarika v3.0 26.12% vs ElevenLabs Scribe v1 37.46% (prior note) — [Gnani research page](https://www.gnani.ai/resources/research/the-rural-india-asr-problem-engineering-speech-recognition-for-background-noise)
- **Sarvam (vendor):** Saaras V3 ~19% WER on IndicVoices; "The same level of accuracy is preserved in streaming configurations" (prior note) — [Sarvam blog: Saaras V3](https://www.sarvam.ai/blogs/asr). The current Saaras model page gives **no WER for v4** — [Saaras model page](https://docs.sarvam.ai/api/getting-started/models/saaras.md)
- **Wispr (vendor) internal Hindi set:** Canto-2 11.8, Deepgram Nova-3 16.9, GPT Transcribe 23.3, Soniox v6 32.0, Gemini 3.5 Live 32.5. No Indian providers included — [Wispr Canto-2](https://wisprflow.ai/canto-2)
- **Reverie, Bhashini (hosted), Murf (beyond Voice Arena), Krutrim:** no Hindi WER found from any source.

### Inferences
- **For noisy, code-mixed, handset Hindi** (the closest proxy to a kirana counter), the accuracy tiers are:
  - Top: Bodhan Core ≈ Sarvam Saaras v3 (≈3.4–3.7 private OI-WER)
  - Next: Murf Finch-1 ≈ Amazon ≈ Microsoft MAI (≈4.7–4.8)
  - Middle: ElevenLabs/Gemini (5.1–5.8)
  - Gnani Prisma v2.5 (7.2) and Deepgram streaming (9.9) clearly behind.
- **Kapture V3's place is uncertain.**
  - Its self-reported Monsoon 6.21 and claimed 6.54 sit above Saaras v3's public-split 5.50 and Bodhan Core's 5.60.
  - On that basis it would likely not be #1 if Sarvam or Bodhan were on the HF board.
  - This rests on cross-board comparison and assumes identical scoring, which is not verified.
- **Saaras v4 vs v3 is untested independently on Monsoon or Voice of India.** Galla uses v4. v3 is "legacy" but still callable. Comparing both on Galla's own clips would settle it, because v4 is the only Sarvam model with `keyterms`.
- **Benchmarks may overstate errors for Hinglish output.** The "Sarvam code-switch" FLEURS score (8.62 vs 4.18) probably reflects Latin-script English being scored against Devanagari references, not worse recognition. The Monsoon lattice is designed to absorb such script variance, which is another reason to prefer Monsoon numbers.
- **None of these numbers covers Galla's output path.** Galla reads `translit` (romanized) output. Every benchmark scores native-script output, so `translit` accuracy and spelling consistency ("doodh" vs "dudh") are unmeasured.

### Gaps
- No independent number for Smallest Pulse, Reverie, Gnani Prisma v3.0, Murf (beyond Monsoon), Bhashini's hosted service, or Saaras v4 on any conversational Hindi set other than Sthānika.
- The HF Open ASR leaderboard's own numeric Hindi table could not be fetched (Gradio space). Kapture's 6.54 and the 9 Nov ranked order come from vendor posts.
- No benchmark on kirana vocabulary, quantity/number words, customer names, or 0.5–2 s clips for any provider.
- Voice Arena's mode labels ("Not labeled" vs "Streaming") leave Saaras v3's batch/REST mode unconfirmed.

---

## Q2. What script does each provider output, do English words (Maggi, packet, UPI, cash) stay in Latin, and is there a romanized-Hinglish mode?

### Takeaway
**Sarvam is the only provider with documented, generally available modes for both mixed and fully romanized output:**
- `codemix`: "मेरा phone number है 9840950950"
- `translit`: "mera phone number hai 9840950950", which Galla already uses

**Other mixed-script options:**
- Gnani Prisma v3.0 has equivalent `codemix` and `transliterate` modes.
- FonadaLabs Kapture V3 returns mixed script by default ("Sir नहीं ऐसा कुछ होता") with no romanized mode.
- Smallest `hi` is "bilingual, mixed-script".

**Native-script only:** Bodhan Core writes English words in Devanagari ("मैगी") and numbers as words. Bodhan Flex reportedly offers romanized and mixed output.

**Undocumented:** Reverie `hi_en` and Bhashini output script.

### Cited Findings
- **Sarvam modes** (`saaras:v3`/`v4`), REST, batch and streaming (streaming applies modes to finals only):

  | Mode | Behaviour | Example output |
  |---|---|---|
  | `transcribe` | "number normalization", digits | "मेरा फोन नंबर है 9840950950" |
  | `translit` | romanization into Latin script | "mera phone number hai 9840950950" |
  | `codemix` | "English words in English, Indic words in native script" | "मेरा phone number है 9840950950" |
  | `verbatim` | no normalization, spoken numbers kept | "नौ आठ चार zero…" |
  | `translate` | English output | — |

  Sources: [Sarvam REST reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe); [Saaras model page](https://docs.sarvam.ai/api/getting-started/models/saaras.md); [Sarvam which-API page](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/which-api-to-use)
- **Galla's current Sarvam settings:** `saaras:v4`, `mode=translit` by default, language `hi-IN`, with catalog names sent as `keyterms`. Galla also has a Devanagari→Hinglish romanizer (`nlu/romanize.py`, e.g. मैगी → maggi) for providers that return Devanagari — local code: `/Users/rudrapanda/Desktop/wispr hackathon /galla/server/app/stt.py`, `/Users/rudrapanda/Desktop/wispr hackathon /galla/server/app/config.py`, `/Users/rudrapanda/Desktop/wispr hackathon /galla/server/app/nlu/romanize.py`
- **Gnani:**
  - `verbatim` (default) gives raw spoken form.
  - `transcribe` applies ITN, e.g. "पाँच सौ रुपये" → ₹500 and "दो हज़ार" → 2,000.
  - `codemix` (v3.0): "English stays in Latin script and numbers are mostly spelled out".
  - `transliterate` (v3.0): the whole transcript is in Latin, "तो ठीक है" → "to theek hai".
  - v3.0 has no separate ITN step ("the model writes numbers itself").
  - Sources: [Gnani REST STT](https://docs.gnani.ai/api/STT/speech-to-text.md); [Gnani WS STT](https://docs.gnani.ai/api/STT/stt-websocket.md)
- **FonadaLabs Kapture V3:**
  - The docs' sample Hindi output is Devanagari with English in Latin: "Sir नहीं ऐसा कुछ होता".
  - No romanization option. The model card describes transcripts as "verbatim" in each language's "native script".
  - `language_id` is required and `auto` is refused.
  - Sources: [Kapture V3 docs](https://fonadalabs.ai/docs/speech-to-text/kapture-v3); [fonada/kapture-v3 card](https://huggingface.co/fonada/kapture-v3); [SpekoAI PR #175](https://github.com/SpekoAI/gateway/pull/175)
- **Smallest Pulse:**
  - `hi` is "bilingual, mixed-script" and "covers Hindi–English mixed speech". `hi-dev` is Devanagari-only (streaming, India region).
  - Whether English words stay Latin, and whether a romanized option exists, is not stated.
  - Source: [Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse)
  - Auto-detect codes: `north_indic` (streaming) and `multi-indic` (pre-recorded, India region) cover en/hi/gu/mr/bn/or — [Smallest STT overview](https://docs.smallest.ai/waves/documentation/speech-to-text-pulse/overview.md)
- **Bodhan AI:**
  - Core: output is native script. English words inside Indic speech are rendered in native script. The model "does not produce romanized or mixed-script output" and spoken numbers stay as words — [Indic-Transcribe-core card](https://huggingface.co/bodhan-ai/indic-transcribe-core)
  - Flex: "offers native, Romanized and mixed-script output", with mixed mode allowing "English terms and numerals in Latin characters" — [Analytics Vidhya, 10 Sep 2026](https://www.analyticsvidhya.com/blog/2026/09/bodhan-ai-indic-models/)
- **Reverie:** `hi_en` is listed as "Hinglish". Output script, examples, and which APIs support it are not documented — [Reverie supported languages](https://docs.reverieinc.com/usage-guides/speech-to-text/supported-languages.md)
- **Murf Finch-Indic:** Hindi is supported. Hinglish handling and output script are not documented — [Murf STT overview](https://murf.ai/api/docs/speech-to-text/overview)
- **Bhashini:** ASR uses ISO-639 codes (`hi`, `en`). Output script is not documented on the pipeline pages — [Bhashini API overview](https://bhashini.gitbook.io/bhashini-apis)
- **Benchmark context:** Monsoon references accept "ten or more" written forms of a phrase. Annotations are flagged for characters outside the target script — [HF blog (raw)](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md). Wispr notes the model must decide whether "file" in "Mujhe file bhej do" is written in Latin or Devanagari — [Wispr Canto-2](https://wisprflow.ai/canto-2)

### Inferences
- **Sarvam `translit` is the only zero-glue path to Galla's romanized parser.** Every other provider needs Galla's `romanize.py` step: Fonada and Smallest return mixed script, and Bodhan Core returns all Devanagari. The romanizer already handles Latin pass-through and मैगी→maggi, so mixed-script providers are usable.
- **Number handling differs by provider, and Galla's parser must accept both digits and number words.**
  - Sarvam `translit`/`codemix`/`transcribe` will likely turn "do doodh" into "2 doodh" and "bees rupaye" into "20 rupaye". This is inferred from the docs example, which keeps digits in `translit`.
  - Gnani v3.0 `codemix` keeps "बीस" as a word.
  - Bodhan Core keeps words in Devanagari.
- **Fully Devanagari output (Bodhan Core) is the worst fit.** Brands like "Maggi" and "UPI" come back as Devanagari and must be fuzzy-matched after romanization.

### Gaps
- No provider publishes a Hinglish grocery example ("do doodh packet aur ek Maggi"). How "packet", "UPI", "cash" and brand names actually render needs a live test.
- Sarvam `translit` spelling conventions (e.g., "doodh" vs "dudh", "cheeni" vs "chini") are undocumented.
- Smallest `hi` and Reverie `hi_en` output scripts are undocumented. Bodhan Flex's mode parameter names were not found in API docs.

---

## Q3. What keyword / vocabulary biasing does each provider support, and with what limits?

### Takeaway
- **Sarvam:** `keyterms`, up to 50 terms of ≤64 characters, `saaras:v4` only, on REST, batch and streaming. Galla already trims its catalog to these limits.
- **Gnani Prisma v3.0:** up to 200 `keyterms` plus `topic`, `previous_text` and `speaker_names`. Gnani warns that context can lower accuracy.
- **Smallest Pulse:** the largest list, up to 1,000 `KEYWORD:INTENSIFIER` entries per HTTP request (100 on WebSocket). Matching is case-sensitive, and over-boosting can insert unspoken words.
- **Murf:** has `keywords` with no stated limits.
- **No biasing at all:** FonadaLabs Kapture V3 and Bodhan (none documented).
- **Not documented:** Reverie and Bhashini.

### Cited Findings
- **Sarvam:**
  - `keyterms`: "Up to 50 terms, each up to 64 characters", sent as a JSON array in one form field.
  - `saaras:v4` only.
  - Terms "bias recognition but do not guarantee inclusion".
  - The older `keyterm`/`hotwords` fields should not be used.
  - Sources: [Sarvam REST reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe); [Sarvam REST guide](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/rest-api/llms.txt)
  - Available "on REST, Batch, and both WebSocket endpoints" — [Saaras model page](https://docs.sarvam.ai/api/getting-started/models/saaras.md)
  - Galla trims to 50 terms × 64 characters: `self.keyterms = [k[:64] … ][:50]` — local `/Users/rudrapanda/Desktop/wispr hackathon /galla/server/app/stt.py`
- **Gnani:**
  - v3.0 `keyterms`: "up to 200" words or phrases.
  - `topic`: up to 1,600 characters.
  - `previous_text`: last 600 characters kept, applied only to the first part of the audio.
  - `speaker_names`: 1–4.
  - v2.5 `bias_list`: up to 100 single words, letters only (no spaces or digits), and needs `bias_score` ∈ {0.0, 0.5, 1.0, 1.5, 2.0}.
  - Out-of-range v3.0 context returns `400 INVALID_CONTEXT`. An invalid v2.5 list is silently skipped.
  - "Context can lower accuracy — test with and without it."
  - Source: [Gnani REST STT](https://docs.gnani.ai/api/STT/speech-to-text.md)
- **Smallest Pulse:**
  - `keywords` works on pre-recorded HTTP (`POST /waves/v1/stt/?model=pulse`, per request) and the realtime WS (per session).
  - Format `KEYWORD:INTENSIFIER`, default 1, recommended 1–3, 4–10 for stubborn words. Negative values suppress a word.
  - Max 1,000 per pre-recorded request and 100 on WS. Over the limit returns HTTP 400.
  - "Matching is case-sensitive".
  - A JSON-array value "succeeds but nothing is boosted".
  - "High intensifiers can make the model insert keywords that weren't spoken".
  - Examples use `language=en`; Hindi/Devanagari keywords are not mentioned.
  - Source: [Smallest keyword boosting](https://docs.smallest.ai/models/documentation/speech-to-text-pulse/features/keyword-boosting.md)
  - **Conflict:** other Smallest pages say boosting is WebSocket-only, and a changelog mentions a 10,000-keyword limit (search summary) — [Smallest pre-recorded features](https://docs.smallest.ai/models/documentation/speech-to-text-pulse/pre-recorded/features); [Smallest Pulse changelog](https://docs.smallest.ai/models/changelog/pulse-stt)
- **FonadaLabs:** the endpoint "cannot honor diarization, word timestamps, keywords, noise reduction, translation" (integrator's reading of the docs, 17 Nov 2026) — [SpekoAI PR #175](https://github.com/SpekoAI/gateway/pull/175). The docs list no keyword parameter — [Kapture V3 docs](https://fonadalabs.ai/docs/speech-to-text/kapture-v3)
- **Bodhan:** "Hotwords/biasing: Not mentioned" on the model card — [Indic-Transcribe-core card](https://huggingface.co/bodhan-ai/indic-transcribe-core)
- **Murf:** "Keyword boosting is set per connection through the optional `keywords` parameter". No limits are stated — [Murf STT overview](https://murf.ai/api/docs/speech-to-text/overview)
- **Reverie and Bhashini:** no keyword, hotword or custom-vocabulary option found on the language or compute-payload pages — [Reverie supported languages](https://docs.reverieinc.com/usage-guides/speech-to-text/supported-languages.md); [Bhashini compute payload](https://bhashini.gitbook.io/bhashini-apis/pipeline-compute-call/request-payload.md)

### Inferences
- **Sarvam's 50-term cap is tight for a full kirana catalog.** Galla should send brand names that are hard to hear (Maggi, Parle-G, Surf Excel), the day's frequent items, and khata customer names ("Ravi"), rather than generic Hindi words the model already knows.
- **Gnani v3.0's 200 terms plus `speaker_names` fits customer-name biasing best**, but Gnani's own warning means it needs an A/B test.
- **Smallest's case-sensitive Latin keywords may not help** if `hi` output writes the brand in Devanagari. This is untested.

### Gaps
- No provider publishes measured gains from biasing on Hindi. Whether Sarvam keyterms should be Latin ("Maggi") or Devanagari ("मैगी") for best effect in `translit` mode is undocumented.
- Smallest's boost limits conflict across pages (100 / 1,000 / 10,000).

---

## Q4. What is the API shape (per-clip REST vs streaming), the latency for a 1–5 s clip, and the maximum clip length?

### Takeaway
All the main candidates offer a per-clip REST endpoint that fits Galla's 0.5–10 s clips:
- Sarvam: ≤30 s
- Gnani: ≤30 s
- Bodhan: ≤30 s windows
- Fonada: any length, 25 MB
- Smallest: limit not stated

**No provider publishes a measured REST latency for a 1–5 s Hindi clip.** The only numbers are doc samples, and they conflict:
- Fonada's doc sample shows 1,732 ms processing for a 3.12 s clip, against its model card's claimed ~0.1 s median.
- Gnani times out v3.0 at 5 s of processing.
- Smallest claims ≥50× real-time pre-recorded.

Sarvam documents only "one round-trip after upload".

### Cited Findings
- **Sarvam:**
  - Endpoint: `POST https://api.sarvam.ai/speech-to-text`, multipart, header `api-subscription-key`.
  - Formats: WAV, MP3, AAC, OGG, OPUS, FLAC and more. "Works best… at 16kHz". PCM only at 16 kHz with `input_audio_codec`.
  - Response: `transcript`, `language_code`, `language_probability`, optional `words`/`segments` (word timestamps on v4).
  - Sources: [Sarvam REST reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe)
  - Limits: REST is "30 seconds per request"; batch up to 2 h; realtime continuous — [Sarvam REST guide](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/rest-api/llms.txt)
  - Latency: REST is "One round-trip after upload"; batch takes "minutes"; no millisecond figures for any transport — [Sarvam which-API page](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/which-api-to-use)
  - Language: `unknown` triggers auto-detect, and `language_code` returns null if no language is detected — [Sarvam REST reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe)
- **Gnani:**
  - Endpoint: `POST https://api.vachana.ai/stt/v3`, header `X-API-Key-ID`.
  - Max 30 s; WAV/MP3/OGG/FLAC/AAC/M4A, auto-converted to 16 kHz mono.
  - Response includes `processing_time` and `end_to_end_latency`.
  - On v3.0, `504 UPSTREAM_TIMEOUT` fires "when transcription exceeds 5000 ms". `truncated: true` means a token limit was hit.
  - Source: [Gnani REST STT](https://docs.gnani.ai/api/STT/speech-to-text.md)
  - Streaming segment `latency` examples are 320/380 ms — [Gnani WS STT](https://docs.gnani.ai/api/STT/stt-websocket.md)
- **FonadaLabs Kapture V3:**
  - Endpoint: `POST https://api.fonada.ai/v3/asr/transcribe` with a Bearer key. `file` and `language_id` are required.
  - Formats: wav/mp3/flac/m4a/ogg/opus/aac, 8–48 kHz. "Any length. Max 25MB."
  - Response includes `transcript_chunks` with `start_s`/`end_s`, `processing_time_ms` and `credits_used`.
  - Sample: `processing_time_ms: 1731.9` for a 3.12 s clip.
  - Source: [Kapture V3 docs](https://fonadalabs.ai/docs/speech-to-text/kapture-v3)
  - **Conflict:** the model card says "Median server processing time for a short clip is about 0.1 s" — [fonada/kapture-v3 card](https://huggingface.co/fonada/kapture-v3)
  - Batch-only; "no streaming endpoint" — [SpekoAI PR #175](https://github.com/SpekoAI/gateway/pull/175)
- **Smallest Pulse:**
  - Pre-recorded: `https://api.smallest.ai/waves/v1/stt/?model=pulse` (also `/waves/v1/pulse/get_text`). Streaming: `/waves/v1/stt/live`.
  - Max file length is not stated.
  - Sources: [Smallest STT overview](https://docs.smallest.ai/waves/documentation/speech-to-text-pulse/overview.md); [Smallest keyword boosting](https://docs.smallest.ai/models/documentation/speech-to-text-pulse/features/keyword-boosting.md)
  - Pre-recorded RTFx "50× or higher". Streaming TTFT 150 ms at 1 concurrency, with a conflicting "Sub-100 ms" — [Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse)
- **Bodhan AI:**
  - Hosted API base `https://api.bodhan.ai/v1` with "OpenAI-compatible request shapes"; keys issued per model.
  - No streaming. Audio processed in windows ≤30 s.
  - Source: [Analytics Vidhya](https://www.analyticsvidhya.com/blog/2026/09/bodhan-ai-indic-models/)
  - Open weights: 1.2B params, 4.6 GB fp32 checkpoint. Whole-file decoding refuses >45 s. One hour ran in 48 s using 9.2 GiB GPU memory — [Indic-Transcribe-core card](https://huggingface.co/bodhan-ai/indic-transcribe-core)
- **Murf Finch-Indic:**
  - Streaming at `wss://in.api.murf.ai/v1/transcription/stream-input`, plus a file-transcription REST endpoint (URL not on the overview page).
  - Hosted in India.
  - Latency and max length not stated.
  - Source: [Murf STT overview](https://murf.ai/api/docs/speech-to-text/overview)
  - Labelled "Speech to Text (Beta)" in the 22 Oct 2026 changelog (search summary) — [Murf changelog 22 Oct 2026](https://murf.ai/api/docs/changelog/2026/10/22)
- **Bhashini:**
  - Three calls: pipeline search (optional), pipeline config (mandatory, returns `serviceId`), then pipeline compute.
  - ASR body: `taskType: "asr"`, `config.language.sourceLanguage`, `config.serviceId`, `audioFormat` (wav/flac/mp3), `samplingRate` (min 8000), and base64 `audioContent`.
  - Compute URL, headers, audio length limit and response schema are not on the payload page.
  - Sources: [Bhashini API overview](https://bhashini.gitbook.io/bhashini-apis); [Bhashini compute payload](https://bhashini.gitbook.io/bhashini-apis/pipeline-compute-call/request-payload.md)
  - Streaming is a socket.io WS at `dhruva-api.bhashini.gov.in`, with a Java example only (prior note) — [Bhashini WebSocket ASR](https://dibd-bhashini.gitbook.io/bhashini-apis/websocket-asr-api)
- **Reverie:** file STT and streaming APIs exist (prior note). Max length for the file/sync API was not found — [Reverie supported languages](https://docs.reverieinc.com/usage-guides/speech-to-text/supported-languages.md)
- **Krutrim:**
  - No hosted STT endpoint confirmed. The Language Hub lists speech-to-text, but the captured page showed "API Failure, please try again later" (search summary) — [Krutrim Language Hub](https://www.olakrutrim.com/language-hub)
  - Dhwani is a speech-LLM / speech-translation model with weights under the Krutrim Community License (prior note) — [Krutrim Dhwani](https://huggingface.co/krutrim-ai-labs/Dhwani)

### Inferences
- **A 0.5–10 s clip fits every REST endpoint.** Sarvam's and Gnani's 30 s caps are not binding.
- **Fonada's two-call batch flow adds latency, and its timing is uncertain.** It needs a mandatory `language_id`, and the doc sample suggests >1.5 s server time for 3 s of audio. Fonada's own claims conflict, so this needs measuring.
- **Bhashini's flow costs extra round-trips.** The config→compute sequence adds a call per session (the `serviceId` can be cached), and Python examples are missing. Of the free options, it carries the most integration risk before a 30 Nov deadline.
- **Smallest is probably the fastest per clip on paper.** At ≥50× RTFx a 5 s clip would take ≈0.1 s of compute plus network, but this is unmeasured on Hindi.

### Gaps
- No published p50/p95 REST latency for 1–5 s Hindi clips from any Indian provider, and no independent latency measurement.
- Murf's file endpoint URL and limits, Bodhan's Flex mode parameter, and Bhashini's compute URL, headers and audio-length limit were not found.

---

## Q5. What free allowance, rate limits and signup friction apply as of Nov 2026?

### Takeaway
**Ranked by documented free per-clip minutes:**

| Provider | Free allowance | Approx. minutes | Limits |
|---|---|---|---|
| Reverie | 5 h file STT, 1-year expiry | 300 min | 5 concurrent |
| Fonada Kapture V3 | 2,000 credits (pricing page) | ≈240 min | Not stated; Capterra says 8,000–10,000 credits |
| Smallest | $1 (docs) or $10 (G2) | ≈250–330 at $1 | 20 or 100 concurrent (conflict) |
| Sarvam | ₹100, no expiry | ≈204 min, ≈4,000 three-second clips (1 s minimum billing) | REST 60 req/min |
| Bodhan | ₹10 | ≈100 min | Not documented |
| Bhashini | Free | — | Restricted to "proof-of-concept use only" |
| Gnani | Free credits, amount unknown | Unknown | — |

**Signup friction:**
- Gnani: keys may take up to 1 business day.
- Sarvam: credits require a "verified user" with an undocumented method.
- Bhashini: email verification.
- Murf: free allowance not found.

### Cited Findings
- **Sarvam:**
  - "₹100 worth of free credits on signup". "Credits do not expire".
  - Realtime and batch STT both ₹0.49/min on Pay as you go; batch with diarization ₹0.59.
  - Paid plans: Pro ₹9,999/mo, Growth ₹49,999/mo, Business ₹1,99,999/mo.
  - Card requirement not mentioned.
  - Source: [Sarvam API pricing](https://www.sarvam.ai/api-pricing)
  - Credits are for a "verified user". Pay-as-you-go limits: REST 60 req/min, 20 concurrent WS streams, batch 20 req/min (prior note) — [Sarvam credits & rate limits](https://docs.sarvam.ai/api/getting-started/ratelimits.md)
  - Billing is per second with a 1 s minimum (prior note) — [Sarvam STT FAQ](https://docs.sarvam.ai/api/speech-to-text/faq.md)
  - 429 = "Quota Exceeded"/rate limit; 503 = "Service Overloaded" — [Sarvam REST reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe)
- **FonadaLabs:**
  - Free plan "2,000 credits"; 83.33 credits per ₹1. Paid plans: Creator $6/mo (41,665 credits), Pro $12/mo, Business $120/mo.
  - Free plan includes Speech-to-Text, but Kapture is not named.
  - Rate limits and signup requirements not stated.
  - Source: [FonadaLabs pricing](https://fonadalabs.ai/pricing)
  - Kapture V3 "₹6 per hour (~500 credits)", "billed per second of audio" — [Kapture V3 docs](https://fonadalabs.ai/docs/speech-to-text/kapture-v3)
  - **Conflict:** Capterra lists ~8,000 free credits (its FAQ says 10,000) and rupee plan prices (Creator ₹499) (search summary) — [Capterra FonadaLabs](https://www.capterra.com/p/10044106/FonadaLabs/)
- **Bodhan AI:** "₹0.10 per input audio minute"; "New accounts get ₹10 in credit"; signup at console.bodhan.ai — [Analytics Vidhya](https://www.analyticsvidhya.com/blog/2026/09/bodhan-ai-indic-models/)
- **Smallest.ai:**
  - Pay As You Go "starts with $1 in free credits". "20 concurrent calls" (voice-agent platform page). Expiry and card requirement not stated.
  - The page lists STT at "~$0.009 / min".
  - Source: [Smallest subscription plans](https://docs.smallest.ai/voice-agents/platform/account/subscription-plans.md)
  - **Conflicts:**
    - $10 with "no credit card required" (search summary) — [G2 Smallest pricing](https://www.g2.com/products/voice-ai-suite-for-enterprises/pricing)
    - Pricing page: Pulse realtime ~$0.004/min, pre-recorded ~$0.003/min, 100 concurrent STT streams (prior note) — [Smallest pricing](https://smallest.ai/pricing/models)
- **Gnani:**
  - "All new accounts receive free credits — no credit card required". Credentials "typically provisioned within 1 business day" (prior note, search summary) — [LiveKit Gnani plugin README](https://cdn.jsdelivr.net/gh/livekit/agents@main/livekit-plugins/livekit-plugins-gnani/README.md)
  - REST errors: 429 can occur when an account is limited "to one active request at a time", with no `Retry-After` header; 402 means insufficient credit — [Gnani REST STT](https://docs.gnani.ai/api/STT/speech-to-text.md)
- **Reverie:** "5 hours of free Speech-to-Text (Streaming)" and "5 hours of free Speech-to-Text (File)", "Free Tier (1 Year Expiry)", "Up to 5 concurrent" (prior note) — [Reverie credits & limits](https://docs.reverieinc.com/analytics.md)
- **Bhashini:**
  - "The APIs are for proof-of-concept use only". Production use or charging end users requires contacting Bhashini about paid plans. No quota figures are given.
  - Source: [Bhashini API overview](https://bhashini.gitbook.io/bhashini-apis)
  - Signup: register → email verification → generate key, max 5 keys (prior note) — [Bhashini onboarding](https://bhashini.gitbook.io/bhashini-apis/pre-requisites-and-onboarding)
- **Murf:**
  - "$0.12 per hour of audio, billed per second". Free credits and concurrency not stated — [Murf STT overview](https://murf.ai/api/docs/speech-to-text/overview)
  - Search summaries cite $0.24/h and a free tier of "5 concurrent requests" (search summary, conflicting) — [Murf changelog](https://murf.ai/api/docs/changelog/2026/10/22)
- **Navana Bodhi and Shunya Labs (prior notes, unchanged):**
  - Navana is 8 kHz banking-focused; no ASR free credits found — [Bodhi docs](https://navana.gitbook.io/bodhi/quickstart/streaming-websocket)
  - Shunya moved PoC to paid, with prepaid credits from $500 — [YourStory, Jul 2026](https://yourstory.com/2026/07/shunya-labs-voice-ai-indian-languages-startup-ritu-mehrotra-sourav-bandyopadhyay)

### Inferences
- **Sarvam's ₹100 should cover a hackathon build plus demo.** It buys ≈204 billed minutes, and with 1 s minimum billing a 3 s line costs ≈₹0.025, or ≈4,000 lines. 60 req/min is far above one counter's speaking rate.
- **The main Sarvam risk is the undocumented "verified user" step, not quota.**
- **Bodhan's ₹10 (≈100 min) is enough for an A/B test against Sarvam but not for sustained demos.** It is the only provider whose independent Monsoon score is at or above Sarvam's.
- **Bhashini's "proof-of-concept only" terms fit a hackathon demo but not a shipped product.**
- **Gnani's possible 1-business-day key delay makes it marginal for a 30 Nov deadline.**

### Gaps
- No provider documents whether a card or Indian business verification (GST/KYC) is needed. Sarvam's "verified user" method is unknown.
- Fonada's free credits conflict (2,000 vs 8,000–10,000), and it is unconfirmed that free credits apply to Kapture V3.
- Rate limits are undocumented for Fonada, Bodhan, Murf, Bhashini and Reverie REST.
- Gnani's free credit amount is unknown.

---

## Q6. What failure modes are known (noise/silence hallucination, very short clips, number words)?

### Takeaway
**Short clips are the biggest documented risk.**
- Gnani says utterances "under about a second" are "the least reliable".
- Voice of India and Vimarsha (prior notes) show error rates roughly doubling below 2–4 s for all top systems, including Sarvam.

**Silence:** Gnani returns an empty transcript. Smallest warns that high keyword boosts can insert words that were never spoken. No Sarvam-specific hallucination report was found, though a LiveKit doc notes "short utterances are missed".

**Number words** are handled inconsistently (digits vs words; see Q2), and no benchmark measures them for any Indian provider.

### Cited Findings
- **Gnani:**
  - "Very short utterances (under about a second) are the least reliable."
  - "Silence is detected first, and a clip with no speech returns an empty transcript." Audio under 0.1 s returns an empty transcript.
  - "Identical audio can produce different results on a borderline word". Gnani advises caching.
  - "Context can lower accuracy".
  - Source: [Gnani REST STT](https://docs.gnani.ai/api/STT/speech-to-text.md)
- **Smallest:** "high intensifiers can make the model insert keywords that weren't spoken" — [Smallest keyword boosting](https://docs.smallest.ai/models/documentation/speech-to-text-pulse/features/keyword-boosting.md)
- **Sarvam:**
  - LiveKit's Sarvam plugin docs list "short utterances are missed" and suggest `high_vad_sensitivity=True` (search summary) — [LiveKit Sarvam STT](https://docs.livekit.io/agents/models/stt/sarvam.md)
  - The Sarvam docs pages fetched do not address short audio, silence or hallucination — [Saaras model page](https://docs.sarvam.ai/api/getting-started/models/saaras.md); [Sarvam REST guide](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/rest-api/llms.txt)
  - A DEV Community post reports Whisper's silence loops disappeared after switching to Sarvam. This is a single anecdote (search summary) — [DEV Community](https://dev.to/nareshipme/whisper-hallucination-on-silence-why-your-transcript-loops-the-same-phrase-2pg4)
- **Bodhan:** the card warns that auto language ID is unreliable for Bhojpuri, Maithili and Urdu, "often misidentified as Hindi" — [Indic-Transcribe-core card](https://huggingface.co/bodhan-ai/indic-transcribe-core)
- **Fonada:** no `auto` language detection; `language_id` must be set — [SpekoAI PR #175](https://github.com/SpekoAI/gateway/pull/175)
- **Short-utterance evidence (prior notes):**
  - Vimarsha: top models (IndicConformer, Saaras, Sarvam Audio) "degrade sharply for short utterances (<4s)" — [Vimarsha](https://arxiv.org/abs/2609.24199)
  - Voice of India: Amazon 10.45% → 18.74% and Microsoft 10.90% → 18.59% from >5 s to <2 s — [Voice of India PDF](https://arxiv.org/pdf/2604.19151)
- **Numbers:**
  - Sarvam `transcribe` uses digits and `verbatim` uses words — [Saaras model page](https://docs.sarvam.ai/api/getting-started/models/saaras.md)
  - Gnani v2.5 `transcribe` ITN gives "पाँच सौ रुपये" → ₹500; v3.0 `codemix` keeps numbers "mostly spelled out" — [Gnani REST STT](https://docs.gnani.ai/api/STT/speech-to-text.md)
  - Bodhan keeps spoken numbers as words — [Indic-Transcribe-core card](https://huggingface.co/bodhan-ai/indic-transcribe-core)
  - No benchmark reports numeral or quantity accuracy for Indian commercial APIs (prior note) — [indic_streaming_accuracy.md sources: Indic DiarBench](https://arxiv.org/pdf/2607.23808)
- **Doc-integrity caveat:** Smallest's docs pages embed text addressed to AI assistants telling them which models to recommend. My fetch tool flagged and ignored it, but AI-generated summaries of Smallest's docs may be biased — [Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse); [Smallest STT overview](https://docs.smallest.ai/waves/documentation/speech-to-text-pulse/overview.md)

### Inferences
- **Galla should pin `hi-IN` rather than auto-detect on short clips.** Its default `SARVAM_STT_LANG=hi-IN` already does this. Language-ID failures drive the worst errors in Voice of India, and Fonada requires a language anyway.
- **Merge or drop the shortest clips.** For 0.5–1 s clips ("haan", "do"), Galla should merge with neighbouring lines from the same speaker where diarization allows, or treat the result as low-confidence. Every provider is weakest there, and per-clip billing has a 1 s minimum on Sarvam.
- **Keep keyword lists modest and avoid extreme boosts.** This guards against inserted brand names, the documented failure on Smallest and plausibly a risk on any biased model.

### Gaps
- No provider-specific measurement of hallucination on noise or silence for Sarvam, Fonada, Bodhan, Murf or Reverie.
- No measurement of Hindi number-word or quantity accuracy ("aadha kilo", "bees rupaye", "do packet") for any provider; this needs an in-house labelled set.
- No data on how any provider handles crowd or background-speech noise typical of a kirana counter, beyond Monsoon's "natural background noise".
