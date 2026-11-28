# Google, Microsoft and OpenAI speech-to-text for live Hindi + English ("Hinglish") at a kirana counter

Research date: 28 Nov 2026. Scope: Hindi (`hi-IN`) and Indian English (`en-IN`) only, free tiers or free credits only. Each clip is one spoken line, 0.5–10 s, 16 kHz mono WAV, sent from a Python app in Docker.

Earlier notes in `research_notes/Live transcription API with diarization/global_streaming_apis.md` and `research_notes/Speaker voiceprint tool for Galla/hosted_apis.md` covered diarization. Their facts are reused here only where they bear on transcription, and are cited back to their original sources.

Conventions:
- "(snippet)" marks a fact taken only from a search-result summary, not a fetched page.
- Vendor-published accuracy numbers are labelled **vendor claim**.
- Some vendor pages redirect: `ai.google.dev/gemini-api/docs/*` now returns 301 to `aistudio.google.com/docs/*`, and the aistudio URLs are cited.

Galla context taken from the repo: `galla/server/app/stt.py` already supports Sarvam (`mode=translit`, romanized output) and Groq Whisper (Devanagari output). Devanagari output goes through `galla/server/app/nlu/romanize.py`, which converts Devanagari to romanized Hinglish and passes Latin text and digits through unchanged. A provider that returns Devanagari is therefore usable, but one that returns romanized text skips a lossy step.

## Q1. Independent and vendor accuracy evidence for Hindi and Hindi-English code-mixed speech

### Takeaway
On independent Hindi benchmarks, Google is the strongest of the three big-tech vendors and OpenAI is clearly the weakest:
- **Google:** Gemini 3 Pro scores 6.0% WER and Gemini 3 Flash 8.3% on Voice of India. Chirp 3 scores 22.5% and Gemini 3.5 Flash 22.0% on Vaani.
- **Microsoft:** 11.4% on Voice of India and 26.6% on Vaani.
- **OpenAI:** GPT-4o Transcribe scores 33.9% and GPT-4o Mini Transcribe 19.6% on Voice of India.

None of the *newest* dedicated transcription models has an independent Hindi number yet: Google `gemini-3.5-transcribe`, Microsoft `MAI-Transcribe-2` / LLM Speech 09-2026, and OpenAI `gpt-transcribe` / `gpt-live-transcribe`. No benchmark isolates the parts that matter most for Galla: number words, quantities, brand names and short noisy lines.

### Cited Findings

**Voice of India** (arXiv 2604.19151; Josh Talks + AI4Bharat; v1 21 Apr 2026, v4 3 Jul 2026, accepted at Interspeech 2026)
- The dataset covers 15 languages, 139 regional clusters, 306,230 utterances, 536 h and 36,691 speakers of *unscripted telephonic conversations*. The benchmark is closed-source — [arXiv abstract](https://arxiv.org/abs/2604.19151)
- Scoring uses OIWER (Orthographically-Informed WER). A lattice accepts valid spelling variants, including non-standard native-script spellings of English-origin words, segmentation variants ("login" / "log in") and named-entity forms — [VoI full text v4](https://arxiv.org/html/2604.19151v4)
- Hindi WER (%) from Table 2(a): [VoI full text v4](https://arxiv.org/html/2604.19151v4)

  | System | Hindi WER (%) |
  |---|---|
  | Sarvam Audio | 5.0 |
  | Gemini 3 Pro | 6.0 |
  | Saarika 2.5 | 6.2 |
  | Amazon Transcribe | 6.8 |
  | ElevenLabs Scribe v2 | 7.7 |
  | Indic Conformer | 8.2 |
  | Gemini 3 Flash | 8.3 |
  | Microsoft Speech-to-Text | 11.4 |
  | Deepgram Nova 3 | 13.0 |
  | OmniASR LLM 7B | 13.7 |
  | OmniASR LLM 1B | 14.9 |
  | AssemblyAI Universal | 19.3 |
  | GPT-4o Mini Transcribe | 19.6 |
  | GPT-4o Transcribe | 33.9 |
- No CER is reported, and there is no separate code-mixed or English score. Google Chirp, Gemini 2.5 and Whisper are not evaluated — [VoI full text v4](https://arxiv.org/html/2604.19151v4)
- The paper blames extreme errors on failed language detection and hallucination. Its examples are GPT-4o Mini Transcribe at 295.9% WER on Gujarati and AssemblyAI at ≥100% on Malayalam and Telugu, not Hindi — [VoI full text v4](https://arxiv.org/html/2604.19151v4)
- Press coverage (16 Feb 2026, from the earlier release) says OpenAI models "record word error rates of over 55% on Indian speech" overall, calls Gemini "competitive with Indian systems", and notes that Microsoft STT "doesn't support six of 15 languages tested". Hindi is supported — [Analytics India Magazine](https://analyticsindiamag.com/ai-news/ai4bharat-josh-talks-benchmark-flags-55-error-rate-for-openai-in-indian-speech)

**Vaani Benchmark V1.0** (arXiv 2606.21408; v1 19 Jun 2026, v2 18 Sep 2026)
- The data is spontaneous Hindi elicited with image prompts in 102 districts, recorded under real-world acoustic conditions. Each utterance has 3 independent transcriptions — [arXiv abstract](https://arxiv.org/abs/2606.21408)
- Hindi WER (%), Table 1: [Vaani full text v2](https://arxiv.org/html/2606.21408v2)
  - App. 1 is the best single reference.
  - App. 2 and App. 3 are the paper's two multi-reference scoring methods.

  | Model | App. 1 | App. 2 | App. 3 |
  |---|---|---|---|
  | Gemini-3.1-Pro | 19.0 | 15.6 | 12.3 |
  | Sarvam Saaras v3 | 19.5 | 16.4 | 13.1 |
  | IndicConformer-600m | 20.0 | 16.8 | 13.1 |
  | **Gemini-3.5-Flash** | **22.0** | 18.7 | 15.3 |
  | **Google Chirp 3** | **22.5** | 19.2 | 15.6 |
  | Shrutam-HindiASR-1.0 | 24.5 | 21.5 | 18.1 |
  | Gemma4-E2B-IT | 26.2 | 23.2 | 19.4 |
  | **Azure Speech** | **26.6** | 23.6 | 18.7 |
  | OmniASR_LLM_1B | 32.2 | 29.3 | 25.6 |
  | Whisper-large-v3 | 32.8 | 30.0 | 26.4 |
- Code-switched English tokens are scored separately, by substitution rate. "All systems do worse on code-switched tokens":
  - Google Chirp 3 shows the smallest drop, from 10.2% to 12.8% (+2.6 points).
  - Shrutam drops from 12.8% to 28.3%.
  - Per-system numbers for Gemini and Azure on these tokens were not extracted.

  [Vaani full text v2](https://arxiv.org/html/2606.21408v2)
- References include both the native-script and Latin forms of code-switched words. Outputs are scored with no script conversion against either form. OpenAI models and ElevenLabs are not evaluated — [Vaani full text v2](https://arxiv.org/html/2606.21408v2)

**Vendor claims (not independent)**
- Google: the `gemini-3.5-transcribe` model page gives **no WER figures**, Hindi or otherwise ("Latest update: August 2026") — [Gemini 3.5 Transcribe model page](https://aistudio.google.com/docs/models/gemini-3.5-transcribe). The Agent Platform page also gives none and marks `hi-IN` and `en-IN` "Supported", not "Experimental" — [Google Cloud Agent Platform: Gemini 3.5 Transcribe](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-5-transcribe)
- Microsoft:
  - LLM Speech 09-2026 (26 Oct 2026) claims "up to 25% improvement in Token Error Rate and 37% in Entity Error Rate" across benchmarks, with no Hindi number — [Microsoft Foundry blog](https://devblogs.microsoft.com/foundry/announcing-azure-ai-speech-llm-09-2026)
  - The MAI-Transcribe-1 model card claims it beats GPT-Transcribe, Gemini 3.1 Flash, Scribe v2 and Whisper-large-v3 on FLEURS across 25 languages, Hindi included, but no per-language number was retrieved (snippet) — [MAI-Transcribe-1 model card (PDF)](https://microsoft.ai/pdf/MAI-Transcribe-1-Model-Card.pdf)
- OpenAI (launch 29 Jul 2026): no Hindi or Indic numbers.
  - `gpt-live-transcribe` error rate is 19.70% on Common Voice across 22 languages (vs 20.33% for gpt-realtime-whisper), and 9.60% on "Real-World Audio Recording" across 9 languages (vs 11.65%).
  - Semantic accuracy on a context-aware ASR benchmark rose from 38.5% to 44.6% with free-form context.

  [OpenAI community announcement](https://community.openai.com/t/gpt-live-transcribe-and-gpt-transcribe-two-new-transcription-models-in-the-api/1388318). `gpt-transcribe` scored 8.98% on the 9-language benchmark — [Gigazine, 29 Jul 2026](https://gigazine.net/gsc_news/en/20260729-gpt-live-transcribe)
- HF Open ASR Leaderboard (Hindi): not checked in this round. It ranks open models, so it says nothing direct about these hosted APIs (see Gaps).

### Inferences
- **Order for Hindi, from independent data: Google (Gemini Pro/Flash, Chirp 3) > Microsoft > OpenAI.** The two benchmarks agree in direction. Voice of India (telephone conversations) has Gemini 3 Flash at 8.3% vs Microsoft at 11.4%. Vaani (spontaneous, district-level) has Gemini 3.5 Flash at 22.0% and Chirp 3 at 22.5% vs Azure at 26.6%.
- The absolute numbers differ by about 3× between the benchmarks because of scoring (OIWER lattice vs single reference) and data. They should not be compared across papers.
- **OpenAI's GPT-4o family is a poor bet for Hindi.** GPT-4o Transcribe at 33.9% is worse than the open Whisper-large-v3 class. Its successor `gpt-transcribe` is untested on Hindi.
- Chirp 3's small loss on English tokens inside Hindi (+2.6 points) is the only direct code-mixing evidence found for any big-tech model. It is a good sign for item and brand names like "Maggi" and "packet".
- Kirana lines are short and noisy and full of numbers and brands. Every benchmark above is longer-form speech, so a 20–30 clip internal test set (recorded at the counter) is the only reliable way to choose.

### Gaps
- No independent Hindi WER exists for `gemini-3.5-transcribe`, Gemini 3.5/3.1 Flash-Lite, `MAI-Transcribe-2`, Azure LLM Speech, `gpt-transcribe` or `gpt-live-transcribe`.
- No CER or entity/number error rate exists on Hindi for any of these systems. Voice of India per-system code-mixed numbers are not published.
- The Sthanika benchmark, IndicVoices per-API numbers and the HF Open ASR Leaderboard Hindi track were not retrieved in this round.

## Q2. Output script: Devanagari, romanized or mixed, and whether English words stay in Latin

### Takeaway
No big-tech vendor documents a "romanized Hindi" output mode, and none documents what script Hindi comes back in:
- Gemini 3.5 Transcribe applies inverse text normalization (ITN), so number words may come back as digits.
- Azure MAI-Transcribe-2 and LLM Speech advertise Hinglish code-switching.
- OpenAI's pages say nothing about script.

Only a general Gemini LLM (Flash or Flash-Lite with a prompt) can be *asked* to romanize, and forum reports show Gemini's audio transcription sometimes emits the wrong script. The safe plan is to accept Devanagari or mixed output and run it through Galla's existing `nlu.romanize`.

### Cited Findings
- **Gemini 3.5 Transcribe:**
  - The docs do not say whether Hindi comes out in Devanagari or Latin, and list no transliteration or romanization option.
  - The model applies "capitalization, punctuation, and inverse text normalization."
  - `verbatim` (default) keeps fillers and false starts.
  - `smart` "removes disfluencies, resolves self-corrections, applies structured formatting".

  [Gemini transcription guide](https://aistudio.google.com/docs/transcribe.md.txt)
- **Gemini 3.5 Transcribe Live** also gives no output-script statement — [Gemini Live API: live transcription](https://aistudio.google.com/docs/live-api/live-transcribe.md.txt)
- **Gemini Live input transcription, wrong-script reports:**
  - On `gemini-2.5-flash-native-audio-preview-12-2025`, English speech "often returns Hindi characters … or random, unreadable characters" (19 Dec 2025).
  - A user whose prompt said the speaker spoke only Hinglish still got "arabic, tamil characters" (16 Jan 2026).
  - Asking for a language in System Instructions did not reliably fix it, and a 24 Mar 2026 post says it had been unresolved for more than 9 months.
  - No Google staff reply appears in the thread.

  [Google AI dev forum thread](https://discuss.ai.google.dev/t/input-transcription-in-gemini-live-api-is-very-weird/112644). Related threads: "Input Transcript generating random languages" (Apr 2026) and "Why is Gemini API Transcribing English into Other Languages?" (Apr 2026, 22 replies) (titles only) — [forum](https://discuss.ai.google.dev/t/gemini-live-2-5-flash-native-audio-input-transcript-generating-random-languages/138867); [forum](https://discuss.ai.google.dev/t/why-is-gemini-api-transcribing-english-into-other-languages/113934)
- **Chirp 3** has a "Custom prompt" feature in **Preview** that "provides customized transcription formatting instructions to the model". Whether it can request romanization is not documented — [Chirp 3 docs](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3)
- **Vaani references** hold code-switched words in both native and Latin script because systems differ in what they emit — [Vaani full text v2](https://arxiv.org/html/2606.21408v2)
- **Azure MAI-Transcribe-2:**
  - "Code switching … For commonly blended language pairs such as Hinglish and Spanglish, handles conversations that move between languages mid-utterance."
  - `transcribeStyle` is `verbatim` (default) or `clean`.
  - No script statement.

  [Azure MAI-Transcribe docs, 20 Nov 2026](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/mai-transcribe)
- **Azure fast transcription** returns only the display form, with punctuation and capitalization and no lexical form. Its locale-less multilingual model covers `en-IN` but **not `hi-IN`**, and "will always output 'en-US' locale code even if the audio has … Indian English accent" — [Azure fast transcription](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/fast-transcription-create)
- **Azure real-time continuous LID** "doesn't support changing languages within the same sentence", so a `hi-IN` real-time session transcribes the whole line with the Hindi model — [Azure language identification](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-identification) (from the earlier notes)
- **OpenAI**'s speech-to-text guide does not cover output script for non-Latin languages or code-switching — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- **Groq Whisper** (repo observation) "returns Hindi in Devanagari ('दो दूध')", which is why Galla romanizes it — [galla/server/app/stt.py](file:///Users/rudrapanda/Desktop/wispr%20hackathon%20/galla/server/app/stt.py)

### Inferences
- The likeliest default for `hi-IN` with Gemini 3.5 Transcribe, Chirp 3, Azure `hi-IN` and MAI-Transcribe-2 is Devanagari for Hindi words. English words may come back in Latin or transliterated into Devanagari. This needs a 5-clip test per provider. `nlu.romanize` already maps मैगी→maggi and कैश→cash, so either outcome is workable.
- **ITN (Gemini Transcribe) and display-form output (Azure fast transcription) probably turn "bees rupaye" into "20 रुपये" or "₹20".** Galla's parser must accept digits and currency symbols as well as number words. This probably *helps* quantity accuracy, but should be verified.
- **Do not use Gemini 3.5 Transcribe `smart` mode, or Azure `clean`.** "Resolves self-corrections" could silently turn "do doodh… nahi, teen" into "teen doodh". That may be correct, but the shopkeeper can no longer see what was actually said.
- Prompting a general Gemini Flash model to "write Hinglish in Latin script" is the only path to romanized output from Google. It carries the documented wrong-script and drift risk and the undocumented risk of LLM "corrections" (see Q6).

### Gaps
- No vendor page fetched states Hindi output script or English-word script for Gemini 3.5 Transcribe, Chirp 3, Azure `hi-IN`, MAI-Transcribe-2 or `gpt-transcribe`.
- How Gemini Transcribe's ITN renders Hindi number words is undocumented (e.g., "dhai sau" → "250"?).

## Q3. Keyword and phrase biasing support and limits

### Takeaway
All three vendors have biasing:
- **Gemini 3.5 Transcribe / Live:** `custom_vocabulary`, up to 1,000 terms, best results at ≤100.
- **Chirp 3:** PhraseSets, up to 1,000 phrases, but boost values are ignored.
- **Azure:** phrase lists everywhere except batch. Real-time phrase lists have a 0–2 weight. LLM Speech takes 2,000 phrases. MAI-Transcribe-2 takes `phraseList` as keyword biasing.
- **OpenAI `gpt-transcribe`:** keywords, a free-form context prompt and prior turns. whisper-1 has a 224-token prompt.

All are "hints, not forced output".

### Cited Findings
- **Gemini 3.5 Transcribe:**
  - `custom_vocabulary` accepts up to 1,000 terms; "best results are typically achieved with up to 100 terms".
  - It cannot be combined with diarization or word-level timestamps ("the API rejects requests").

  [Gemini transcription guide](https://aistudio.google.com/docs/transcribe.md.txt); [model page](https://aistudio.google.com/docs/models/gemini-3.5-transcribe)
- **Gemini 3.5 Transcribe Live:** `custom_vocabulary` takes up to 1,000 terms (best ≤100). There is no context-prompt parameter. `source_text` is only for SMART-mode editing — [Gemini live transcription](https://aistudio.google.com/docs/live-api/live-transcribe.md.txt)
- **Chirp 3:**
  - Speech adaptation (PhraseSet) is GA.
  - It allows "up to 1,000 total phrases across all inline and referenced `PhraseSet` resources"; more returns `INVALID_ARGUMENT`.
  - "Numeric `boost` values are ignored" but must be within 0–20.

  [Chirp 3 docs](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3). The language table lists model adaptation "Yes" for `chirp_3` with both `hi-IN` and `en-IN` — [Google STT supported languages](https://docs.cloud.google.com/speech-to-text/docs/speech-to-text-supported-languages)
- **Azure phrase list** (page dated 28 Oct 2026):
  - Works with real-time (SDK), Fast transcription, LLM Speech and Voice Live; not batch.
  - It is a "runtime recognition feature" with no training.
  - Real-time SDK weight runs 0.0–2.0 (default 1.0).
  - Multilingual post-stream refinement has a hard limit of 200 phrases / 3,200 characters.
  - Monolingual post-stream refinement recommends ≤200 phrases, since more increases latency.
  - Lists of more than 2,000 phrases should become a custom speech model.

  [Azure phrase list docs](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/improve-accuracy-phrase-list)
- **Azure LLM Speech 09-2026** "supports up to 2,000 phrases through the phraseList parameter" — [Microsoft Foundry blog](https://devblogs.microsoft.com/foundry/announcing-azure-ai-speech-llm-09-2026)
- **Azure MAI-Transcribe-2:** `phraseList.phrases` "biases recognition toward supplied keywords … Terms are hints, not forced output". Prompt tuning is not supported. Phrase lists worked only on 1.5 and later — [Azure MAI-Transcribe docs](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/mai-transcribe)
- **Azure fast transcription:** phrase list is supported from API version `2025-10-15` on all three models (Azure Transcribe, LLM Speech, MAI-Transcribe-2). "Custom prompting" shows ❌ for all three — [Azure fast transcription](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/fast-transcription-create)
- **OpenAI `gpt-transcribe`:**
  - Supports prompt and keywords (a table in the guide).
  - "Keywords are hints, not required output."
  - It uses `languages` (plural) and returns detected languages.
  - whisper-1 prompts are limited to 224 tokens.
  - `gpt-4o-transcribe-diarize` doesn't support prompts.

  [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text). Context inputs are keywords, free-form context, expected languages and "earlier transcribed turns as context" — [OpenAI community announcement](https://community.openai.com/t/gpt-live-transcribe-and-gpt-transcribe-two-new-transcription-models-in-the-api/1388318)
- **Gemini general LLMs** (Flash, Flash-Lite): biasing is only possible through the text prompt, e.g. by listing catalog names. No dedicated vocabulary parameter appears on the transcription pages fetched — [Gemini transcription guide](https://aistudio.google.com/docs/transcribe.md.txt)

### Inferences
- The Galla catalog (brands plus Hindi item names) and the customer-name list (the "khaata" names) fit within every vendor's limit if kept to about 100 terms. That is also Google's recommended ceiling and Azure's latency-safe range.
- Prioritise customer names and brands. Number words are already in the base vocabulary.
- Chirp 3 ignores boost strength, so biasing there is on/off only.

### Gaps
- No vendor publishes how much biasing improves Hindi entity accuracy.
- Whether biasing terms should be given in Devanagari, Latin or both for `hi-IN` is undocumented for all vendors.

## Q4. API shape and latency for a 1–5 s clip

### Takeaway
Every vendor has a per-clip REST path that suits Galla's "one WAV per line" design:
- **Google:** Gemini Interactions API (`gemini-3.5-transcribe`), `generateContent` (Flash and Flash-Lite), and Chirp 3 `Recognize` (<1 min).
- **Microsoft:** real-time Speech SDK `recognize_once` or REST short-audio (F0-eligible), and Fast transcription / LLM Speech / MAI-Transcribe-2 REST (S0 only).
- **OpenAI:** `/v1/audio/transcriptions` with `gpt-transcribe`.

**No vendor publishes a numeric latency for short clips.** Only qualitative claims exist ("low-latency"; Azure LLM Speech "up to 2× faster … biggest gains on short (5–10 second) audio").

### Cited Findings
- **Gemini 3.5 Transcribe:**
  - Called via `client.interactions.create(model="gemini-3.5-transcribe", input=[audio], generation_config={"transcription_config": {...}})`, REST `POST https://generativelanguage.googleapis.com/v1beta/interactions`. It does not use `generateContent`.
  - Unary audio runs up to 1 h, truncated silently with `status: "completed"`.
  - No minimum length is stated.

  [Gemini transcription guide](https://aistudio.google.com/docs/transcribe.md.txt)
- **Gemini 3.5 Transcribe Live:**
  - WebSocket input is 16-bit PCM 16 kHz mono in 100 ms chunks.
  - `interim_input_transcription` gives partials and `input_transcription` gives finals.
  - Server VAD, hybrid VAD (client `audio_stream_end`) or manual `activity_start`/`activity_end`.
  - 10-min sessions, no numeric latency.

  [Gemini live transcription](https://aistudio.google.com/docs/live-api/live-transcribe.md.txt)
- **Google Cloud Agent Platform:** synchronous Gemini 3.5 Transcribe allows up to 15 min, in the `global`, `us` and `eu` regions — [Agent Platform page](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-5-transcribe)
- **Chirp 3:**
  - `Recognize` is "good for audio shorter than one minute".
  - It needs a regional endpoint (e.g. `us-speech.googleapis.com`), not `global`.
  - `denoiser_config` works only in `StreamingRecognize` and "doesn't remove background human voices".

  [Chirp 3 docs](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3). The `chirp_3` `hi-IN` row appears under the `eu` region; the `us` rows were truncated in the fetch — [Google STT supported languages](https://docs.cloud.google.com/speech-to-text/docs/speech-to-text-supported-languages)
- **Azure real-time** (Speech SDK or REST short audio) shares one concurrency limit: **F0 = 1 concurrent request, not adjustable**; S0 = 100 — [Azure quotas, updated 9 Nov 2026](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits)
- **Azure fast transcription:**
  - Synchronous REST `POST …/speechtotext/transcriptions:transcribe?api-version=2025-10-15` (multipart: `audio` + `definition` JSON).
  - "faster than real-time" and "predictable latency", with no number.

  [Azure fast transcription](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/fast-transcription-create). MAI-Transcribe-2 uses the same endpoint with `enhancedMode: {enabled: true, model: "MAI-Transcribe-2"}` — [Azure MAI-Transcribe docs](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/mai-transcribe)
- **Azure LLM Speech 09-2026** "delivers up to 2x faster processing than 2607," with the "biggest gains on short (5–10 second) audio at high concurrency" — [Microsoft Foundry blog](https://devblogs.microsoft.com/foundry/announcing-azure-ai-speech-llm-09-2026)
- **OpenAI `gpt-transcribe`:**
  - Endpoints are `v1/audio/transcriptions` and `v1/realtime/transcription_sessions`.
  - It supports streaming.

  [OpenAI gpt-transcribe model page](https://developers.openai.com/api/docs/models/gpt-transcribe)
- **OpenAI file limits:** 25 MB max; flac, mp3, mp4, mpeg, mpga, m4a, ogg, wav and webm accepted — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- **OpenAI `gpt-live-transcribe`** uses realtime WebSocket only, and its `delay` setting (e.g. `minimal`) gives earlier partials — [OpenAI realtime transcription guide](https://developers.openai.com/api/docs/guides/realtime-transcription) (from the earlier notes)

### Inferences
- For a 1–5 s WAV, network round-trip plus model time will dominate. On the per-clip REST APIs, expect roughly sub-second to about 2 s. That is an estimate, not measured, and must be timed from the Docker host in India.
- Google endpoints are only in `us`, `eu`, `asia-southeast1` and `global`, so expect about 150–300 ms of extra RTT from India. That is also an estimate.
- Azure's F0 limit of **1 concurrent real-time request** means clips must be serialized. At 0.5–10 s per line that is fine for one counter, but it blocks parallel testing by teammates on the same key.
- A streaming WebSocket (Gemini Transcribe Live, `gpt-live-transcribe`) would duplicate Galla's own VAD and diarization cut. Per-clip REST matches the existing architecture.

### Gaps
- No measured p50 or p95 latency was found for any of these APIs on 1–5 s Hindi clips.
- Whether Azure Central India hosts MAI-Transcribe-2 or LLM Speech was not checked (the regions table was not fetched).

## Q5. Free tier as of Nov 2026: allowance, rate limits, card requirement and India availability

### Takeaway
- **Google Gemini API (AI Studio)** is the only option here with a genuine no-cost tier and no card. India is a listed region. These models are "Free of charge" on the free tier:
  - `gemini-3.5-transcribe`
  - `gemini-3.5-transcribe-live`
  - 3.5 and 3.1 Flash-Lite
  - 2.5 Flash-Lite
  - 3 Flash Preview
  - 2.5 Flash (deprecated)
  - the Live models

  Two caveats apply. Per-model limits are shown only inside AI Studio (reported: about 500 RPD for Flash-Lite, 20 RPD for 3.8 Flash). Free-tier audio is "used to improve our products".
- **Azure F0** gives 5 real-time audio hours/month with 1 concurrent request. Fast transcription, LLM Speech and MAI-Transcribe-2 are not on F0, so they need the $200 / 30-day free account, which requires a non-prepaid card in India.
- **Google Cloud STT** (Chirp 3) needs a billing account. The $300 / 90-day trial requires card verification.
- **OpenAI** has no free API credits for new accounts.

### Cited Findings

**Google Gemini API / AI Studio**
- Free-tier "Free of charge" models with audio input and paid audio prices: [AI Studio pricing](https://aistudio.google.com/docs/pricing)

  | Model | Paid audio input |
  |---|---|
  | Gemini 2.5 Flash | $1.00/1M tokens; **deprecated, routes to Gemini 3.5 Flash-Lite on 1 Dec 2026** |
  | Gemini 2.5 Flash-Lite | $0.30/1M |
  | Gemini 3 Flash Preview ("legacy") | $1.00/1M |
  | Gemini 3.1 Flash-Lite | $0.50/1M |
  | Gemini 3.5 Flash-Lite | $0.30/1M |
  | `gemini-3.5-transcribe` | $2.00/1M (≈$0.003/min; blended ≈$0.005/min) |
  | `gemini-3.5-transcribe-live` | $3.50/1M (≈$0.005/min; blended ≈$0.009/min) |
  | Live models (3.8 Live, 3.1 Flash Live Preview, 2.5 Flash Native Audio) | $3.00/1M |
- Every one of these rows says free-tier data is "Used to improve our products"; paid-tier data is not. Gemini 3.6 Flash and 3.8 Flash list no modality breakdown — [AI Studio pricing](https://aistudio.google.com/docs/pricing)
- Pricing assumes "25 audio tokens per second for input and 175 text tokens per minute for output" — [Gemini 3.5 Transcribe model page](https://aistudio.google.com/docs/models/gemini-3.5-transcribe)
- Rate limits are no longer tabulated for these models: "Rate limits depend on a variety of factors (such as your usage tier) and can be viewed in Google AI Studio."
  - RPD resets at midnight Pacific (snippet).
  - Moving to paid "you must first set up billing in AI Studio".

  [AI Studio rate limits](https://aistudio.google.com/docs/rate-limits)
- Community-reported free limits: Gemini 3.8 Flash has **20 RPD**, against "Flash-Lite's 500 RPD" (thread of 3 Sep 2026, no Google reply) — [Google AI dev forum](https://discuss.ai.google.dev/t/gemini-3-8-flash-free-tier-20-rpd-is-too-limited-for-practical-evaluation/180609)
- A third-party guide (Oct 2026) confirms Google "stopped printing a simple per-model table". Its card answer: "Not for the free tier in most reports" — [NeuraPlus guide](https://neuraplus-ai.github.io/blog/gemini-api-free-tier.html)
- India availability: "The Gemini API and Google AI Studio are available in the following countries and territories: … India" — [AI Studio available regions](https://aistudio.google.com/docs/available-regions)
- Earlier-notes report: Gemini 3.1 Flash Live Preview is reported not to be on the free tier (forum title, snippet). The current pricing page shows the Live rows as free — [Google AI dev forum](https://discuss.ai.google.dev/t/gemini-3-1-flash-live-preview-is-not-on-the-free-tier-when-the-older-2-5-flash-live-native-models-are/136650); [AI Studio pricing](https://aistudio.google.com/docs/pricing)

**Google Cloud Speech-to-Text (Chirp 3)**
- The live pricing page did not render. Search snippets give $0.016/min for standard V2 recognition, the rate also listed for Chirp 3 by OpenRouter (third party), and $0.003/min for V2 dynamic batch (snippet) — [Google STT pricing](https://cloud.google.com/speech-to-text/pricing); [OpenRouter Chirp 3](https://openrouter.ai/google/chirp-3/api); [DevelopersDigest](https://www.developersdigest.tech/models/speech/google-cloud)
- "First 60 minutes per month" free is documented for V1. Whether it covers V2 Chirp 3 is unconfirmed — [Google STT V1 pricing](https://cloud.google.com/speech-to-text/priv/pricing) (from the earlier notes)
- The free trial is $300 for 90 days. Google "submits a one-time transaction for verification purposes". The trial account closes at 90 days or when credit runs out — [Google Cloud free trial docs](https://docs.cloud.google.com/free); [Google Cloud signup FAQ](https://cloud.google.com/signup-faqs?hl=en)
- India: users report Indian cards rejected over 3D Secure, and business verification being demanded of individuals (community reports). UPI applies only to paid billing for "qualified organizations" with a ₹500–1,000 prepayment — [Google Cloud community](https://www.googlecloudcommunity.com/gc/Community-Hub/Unable-to-start-free-trail/td-p/807098); [Google Cloud UPI docs](https://docs.cloud.google.com/billing/docs/resources/upi-payment-india)

**Microsoft Azure AI Speech**
- F0 gives "Real-time Transcription: 5 audio hours free per month", with no batch. Diarization is a paid add-on — [Azure Speech pricing](https://azure.microsoft.com/en-us/pricing/details/speech/) (from the earlier notes)
- F0 quotas: real-time concurrency is **1** (base and custom endpoints, "isn't adjustable"). Fast transcription and LLM Speech show "Not applicable" for F0, and batch shows "Not available for F0". S0 gets 600 requests/min shared between fast and batch, and 100 concurrent real-time requests — [Azure quotas](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits)
- The Azure free account in India gives USD 200 for 30 days. It requires "a phone number, a credit card or a debit card (non-prepaid), and a Microsoft account or a GitHub account", and a temporary authorization charge of about $1 may apply — [Azure free account (India)](https://azure.microsoft.com/en-in/free/); [Azure account purchase options (India)](https://azure.microsoft.com/en-in/pricing/purchase-options/azure-account?icid=ai-speech)
- Indian signups report "Check with your bank" errors. The Microsoft moderator advice is to enable international e-commerce and 3-D Secure/OTP. Virtual and prepaid cards are not accepted (Q&A answers, not official policy) — [Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/5843294/unable-to-complete-azure-free-account-signup-payme)
- MAI-Transcribe-1.5 is deprecated on **19 Dec 2026** and MAI-Transcribe-1 was deprecated on 20 Aug 2026. Use `MAI-Transcribe-2` — [Azure MAI-Transcribe docs](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/mai-transcribe)

**OpenAI**
- `gpt-transcribe` costs $0.0045/min. Default limits are Build 5,000 RPM / 2M TPM, Launch 10,000 RPM and Grow 30,000 RPM. "The page lists no free tier" — [OpenAI gpt-transcribe model page](https://developers.openai.com/api/docs/models/gpt-transcribe)
- `gpt-live-transcribe` costs $0.017/min — [OpenAI gpt-live-transcribe model page](https://developers.openai.com/api/docs/models/gpt-live-transcribe) (from the earlier notes)
- `gpt-4o-transcribe`, `gpt-4o-mini-transcribe`, `whisper-1` and `gpt-4o-transcribe-diarize` are deprecated and "will shut down on **February 26, 2027**" — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- Free credits: forum users report that new accounts get no credits and trial credits have been discontinued. Affiliate sites claiming "$5 for new accounts" conflict and are not reliable — [OpenAI forum](https://community.openai.com/t/new-free-tier-account-created-but-got-no-credits/700523); [OpenAI forum](https://community.openai.com/t/does-even-today-openai-provides-free-api-credits/289938); [getaiperks (affiliate, conflicting)](https://www.getaiperks.com/en/blogs/19-openai-free-credits)

### Inferences
- **Budget maths for Gemini free tier:** a 5 s clip is about 125 audio tokens, so token caps are irrelevant; **requests per day** is the binding limit. At a reported ~500 RPD for Flash-Lite, one demo counter at about 1 line per 5–10 s exhausts a day's quota in roughly 40–80 minutes of continuous talk. That is fine for a judged demo, tight for all-day testing.
  - Mitigations: separate API keys (projects) for development and demo, and a fallback provider (Sarvam or Groq, already wired) on HTTP 429.
- **Google free-tier data use:** customers' voices sent on the free tier may be used by Google. Say so in the demo's privacy note.
- **Do not hard-code `gemini-2.5-flash`.** It routes to 3.5 Flash-Lite on 1 Dec 2026, the day after the deadline. Pin `gemini-3.5-flash-lite` or `gemini-3.5-transcribe` explicitly.
- **Azure F0 realistically gives only the older real-time `hi-IN` model** (Speech SDK or short-audio REST, 1 at a time, 5 h/month). The Hinglish-aware MAI-Transcribe-2 needs S0, which means the card-verified $200 trial. Under "free only", that is allowed but adds signup friction on 28–30 Nov.
- **Google Cloud Chirp 3 has the same card friction** and an uncertain free allowance. The Gemini API already gives Google-quality Hindi with no card.
- **OpenAI is out under the free-only rule**, and its Hindi evidence is the weakest of the three anyway.

### Gaps
- Exact free-tier RPM and RPD for `gemini-3.5-transcribe`, `gemini-3.5-transcribe-live` and 3.5 Flash-Lite could not be retrieved; they are visible only in the AI Studio console. The "10 RPM / 500 RPD for 3.5 Flash-Lite" figure is a third-party claim.
- Whether Chirp 3 is billed at $0.016/min and covered by any monthly free minutes is unconfirmed, because the pricing page did not render.
- Whether Azure F0 phrase lists work on the REST short-audio endpoint, as opposed to the SDK, is not confirmed in the pages fetched.
- Whether Google Cloud trial signup currently accepts Indian RuPay or debit cards, and how long verification takes, is not confirmed.

## Q6. Hallucination behaviour on noise, silence and very short clips, and the risks of using an LLM as transcriber

### Takeaway
No vendor documents silence, noise or short-clip behaviour for its current model. The evidence is community reports and research on Whisper:
- **Gemini audio transcription** has documented wrong-language and wrong-script drift, including on Hinglish prompts.
- **OpenAI's gpt-4o-*-transcribe** has a reported prompt-leakage hallucination on silence or noise.
- **Whisper-family models** hallucinate fluent text on non-speech. Galla already filters "धन्यवाद", "thanks for watching" and similar.

Galla's VAD and diarization gate is the main defence. Clip-level sanity checks are still needed.

### Cited Findings
- **Gemini:**
  - Live API input transcription returns Hindi characters for English speech and "random, unreadable characters", independent of audio format.
  - A Hinglish-only system instruction still produced Arabic and Tamil characters.

  [Google AI dev forum](https://discuss.ai.google.dev/t/input-transcription-in-gemini-live-api-is-very-weird/112644). A separate report says the transcript "suddenly switched to Hindi, Chinese, and other languages" while the model's understanding was correct (snippet) — [Google AI dev forum](https://discuss.ai.google.dev/t/gemini-live-2-5-flash-native-audio-input-transcript-generating-random-languages/138867)
- **Gemini 3.5 Transcribe** claims it "handles diverse accents, background noise, and multi-language conversations". The docs say nothing about silence, hallucination or determinism. "Enabling word-level timestamps may degrade overall transcription accuracy" — [Gemini transcription guide](https://aistudio.google.com/docs/transcribe.md.txt)
- **Chirp 3** returns no true word confidence: "The API returns a value, but it isn't truly a confidence score". Confidence cannot be used to reject hallucinated words — [Chirp 3 docs](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3)
- **Azure MAI-Transcribe-2** claims "Noise robustness … including background noise, overlapping speech, and variable microphone quality". Its `locales` field is "a very strong hint … don't specify it unless you're absolutely certain" — [Azure MAI-Transcribe docs](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/mai-transcribe)
- **OpenAI gpt-4o-mini-transcribe:** a user reports that on silence or noise it returns text "apparently drawn from internal prompt content". They suspect the gpt-4o-*-transcribe family, and switching to whisper-1 avoided it (anecdotal) — [OpenAI forum](https://community.openai.com/t/transcription-model-gpt-4o-mini-transcribe-prompt-leakage/1371126)
- **Voice of India** attributes its largest error blow-ups (e.g. GPT-4o Mini Transcribe at 295.9% WER on Gujarati) to failed language detection and hallucination — [VoI full text v4](https://arxiv.org/html/2604.19151v4)
- **Whisper on non-speech audio:**
  - Barański et al. (Jan 2025) built a "Bag of Hallucinations" of Whisper's most common non-speech outputs and studied a hallucination-silence-threshold setting — [arXiv 2501.11378](https://arxiv.org/abs/2501.11378)
  - Calm-Whisper cuts non-speech hallucination by more than 80% — [arXiv 2505.12969](https://arxiv.org/pdf/2505.12969)
  - SAE steering reduced Whisper-large-v3's non-speech hallucination rate from 86.88% to 27.33% — [arXiv 2606.07473](https://arxiv.org/pdf/2606.07473)
  - Careless Whisper documents harmful hallucinations — [Koenecke et al.](https://koenecke.infosci.cornell.edu/files/CarelessWhisper_ExtendedAbstract.pdf)
- **Galla's Groq Whisper path** already strips stock hallucinated lines: `STOCK_LINES = {"धन्यवाद", "शुक्रिया", "सब्सक्राइब करें", "thank you", "thanks for watching", …}` — [galla/server/app/stt.py](file:///Users/rudrapanda/Desktop/wispr%20hackathon%20/galla/server/app/stt.py)

### Inferences
- **Using a general Gemini LLM (Flash or Flash-Lite) as transcriber** adds risks beyond a dedicated ASR model:
  - It may "helpfully" normalize ("do doodh" → "2 milk packets"), translate to English, or complete a line from context.
  - It may emit the wrong script, as the forum reports show.
  - It may echo prompt content (catalog names) on silence. That is the same failure mode as OpenAI's prompt leakage, and the risk grows as more catalog terms go into the prompt.
- Recommended mitigations for an LLM transcriber:
  - Ask for strict JSON `{"text": ..., "no_speech": bool}` and tell the model to return empty text for unclear audio.
  - Use `verbatim` / `clean`-free modes on dedicated models.
  - Reject outputs containing scripts other than Devanagari or Latin.
  - Reject outputs much longer than the clip allows (e.g. more than about 4 words per second).
  - Keep the catalog list short.
- **Prefer `gemini-3.5-transcribe` (`verbatim`, `language_codes=["hi-IN","en-IN"]`) over a prompted Flash-Lite.** It is a dedicated transcription model with biasing and is free on the AI Studio tier. Its hallucination behaviour is undocumented, so test it on 0.5–1 s clips and on shop-noise-only clips.
- Very short clips (0.5–1 s, e.g. "haan", "UPI") are the riskiest for every provider. Consider a minimum clip length or energy threshold before calling any API, and merge sub-1 s fragments with neighbours where the diarizer allows.

### Gaps
- No controlled hallucination-on-silence study exists for Gemini 3.5 Transcribe, Chirp 3, Azure `hi-IN` or MAI-Transcribe-2, or `gpt-transcribe`.
- Gemini determinism is undocumented on the pages fetched: whether temperature or seed apply to the Interactions transcription endpoint, and Google's guidance on temperature for Gemini 3.x models.

## Q7. Overall fit for Galla (synthesis)

### Takeaway
Under "free tiers only, Hindi-first, deadline 30 Nov", the best big-tech option is **the Gemini API free tier**. Two ways to use it:
- **Primary candidate:** `gemini-3.5-transcribe`, with `language_codes` `hi-IN` and `en-IN`, `custom_vocabulary` holding about 100 catalog and customer names, and `verbatim` mode. Pass the output through `nlu.romanize`.
- **Fallback:** a prompted `gemini-3.5-flash-lite`.

Independent Hindi evidence for Google is the strongest of the three vendors, there is no card, and India is supported. The risks are undocumented per-key daily caps, free-tier data use, and wrong-script output that needs guarding.

Azure is second: F0 gives the older `hi-IN` real-time model at 1 concurrent request, and the stronger Hinglish-aware MAI-Transcribe-2 only via a card-verified trial. Google Cloud Chirp 3 has good code-switch evidence but a card-gated trial. OpenAI fails the free constraint and has the weakest Hindi evidence.

### Cited Findings
- All cells in the table below come from the sources cited in Q1–Q6.

### Inferences

| | Gemini API: `gemini-3.5-transcribe` | Gemini API: Flash-Lite (prompted) | Google Cloud Chirp 3 (STT v2) | Azure F0 real-time `hi-IN` | Azure MAI-Transcribe-2 / LLM Speech | OpenAI `gpt-transcribe` |
|---|---|---|---|---|---|---|
| Independent Hindi WER | None yet (Gemini 3.5 Flash 22.0 Vaani; Gemini 3 Flash 8.3 VoI) | Gemini 3.5 Flash-Lite untested; 3.5 Flash 22.0 Vaani | 22.5 Vaani; code-switch tokens +2.6 pts only | Microsoft STT 11.4 VoI; Azure 26.6 Vaani | None | None (GPT-4o Transcribe 33.9, Mini 19.6 VoI) |
| Code-switching | Documented (intra-sentence) | Prompt-dependent | Dominant-language auto; code-switch tokens handled well (Vaani) | No intra-sentence LID; single `hi-IN` model | Documented ("Hinglish") | `languages` hints; undocumented |
| Romanized output | No option documented | Promptable (unreliable) | Custom prompt (Preview), unverified | No | No | Undocumented |
| Biasing | `custom_vocabulary` ≤1,000 (best ≤100) | Prompt text only | PhraseSet ≤1,000, boost ignored | Phrase list, weight 0–2 | `phraseList` (LLM Speech ≤2,000) | keywords + context prompt |
| Per-clip API | Interactions REST | generateContent REST | `Recognize` (<1 min), regional endpoint | SDK `recognize_once` / short-audio REST | Fast transcription REST | `/v1/audio/transcriptions` |
| Free allowance | Free tier; RPD only in AI Studio | Free tier; ~500 RPD reported | $300 / 90-day trial; 60 free min (V1, V2 unconfirmed) | 5 h/month; **1 concurrent** | **Not on F0**; $200 / 30-day trial | None |
| Card | No (reported) | No (reported) | Yes (one-time verification) | Azure account (card for free account) | Yes (non-prepaid, India) | Yes (paid only) |
| Data use on free tier | Used to improve products | Used to improve products | Not checked | Not checked | Not checked | n/a |
| Deprecation risk | None stated | 2.5 Flash routes to 3.5 Flash-Lite on 1 Dec 2026 | None stated | None stated | MAI-1.5 ends 19 Dec 2026 | 4o / whisper-1 end 26 Feb 2027 |

- **Day-one test plan:** 20 recorded counter lines covering numbers, "aadha kilo", brands, customer names, "UPI se", plus 5 noise-only and 5 sub-1 s clips. Run them through:
  1. `gemini-3.5-transcribe`
  2. `gemini-3.5-flash-lite` (prompted)
  3. Sarvam `translit` and Groq Whisper (already wired), as the baseline

  Score each on number, item and name accuracy after `nlu.romanize`, and record latency from the Docker host. Add Azure F0 `hi-IN` only if a teammate already has an Azure account.

### Gaps
- No head-to-head measurement exists on kirana-style audio. The ranking above is inferred from long-form benchmarks plus documented features.
- Free-tier RPD for the Gemini transcribe models is unknown until it is checked in the AI Studio console on the team's own project.
