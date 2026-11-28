# Hosted live diarization and speaker-identification APIs for Galla, excluding Soniox (state as of 28 Nov 2026)

Scope: what is new or corrected since the project's earlier notes:
- `research_notes/Live transcription API with diarization/` (all four files, 28 Nov 2026)
- `research_notes/Speaker voiceprint tool for Galla/hosted_apis.md` (27 Nov 2026)

Facts already in those notes are only summarised here, marked "(earlier notes)", with the original source link.

Galla constraints:
- 16 kHz mono laptop mic at a noisy counter; Hindi, Hinglish and English (Tamil dropped on 28 Nov 2026).
- Silero VAD cuts one clip per line. Lines run 0.5–2 s, and each needs a label within about 1 s.
- The shopkeeper can be enrolled; 2–4 customers at once; 20-minute sessions; speech overlaps.
- Transcription stays on Sarvam `saaras:v4`, so a hosted diarizer only has to supply speaker labels.
- Free tiers and credits only, called from Python in Docker; deadline 30 Nov 2026.

Source labels:
- **[Vendor doc]** is the vendor's documentation or API reference.
- **[Vendor claim]** is vendor marketing or a blog, including a vendor's benchmark of competitors.
- **[Press]** is news coverage.
- **[Secondary]** is an aggregator or search-result summary.

---

## Q1. pyannoteAI: Live-1 behaviour, newer live models, streaming plus voiceprints, and whether a per-line /v1/identify call is feasible

### Takeaway
There is **no newer live model than Live-1** as of 28 Nov 2026. Live-1 went GA on 7 Jul 2026. The only model released since is the batch model **Precision-3** (17 Sep 2026), which `/v1/identify` now accepts.

Streaming still **cannot take voiceprints, a speaker count or sensitivity settings**: the Create Stream body accepts only `heartbeat`. pyannote says labels stay "consistent across the full duration of a stream", but it documents no guard against two people sharing a label. The only documented merge happens above 8 speakers.

A per-line `/v1/identify` call is cheap even with the 20 s minimum charge, and the rate limits allow it. It is a multi-request asynchronous job (upload, submit, poll or webhook) with **no published turnaround time**, so a label within 1 s is unproven and unlikely to be reliable.

### Cited Findings

**Live-1 model and timeline**
- **Changelog dates [Vendor doc]:**
  - 4 May 2026: streaming diarization beta, "~300 ms latency, up to 8 speakers, up to 10 parallel streams", free during the beta.
  - 7 Jul 2026: Live-1 GA, "under 300ms latency", €0.198/h (Developer) and €0.170/h (Starter), "Compatible with any STT pipeline via WebSocket API".
  - 17 Sep 2026: Precision-3 released.
  - The changelog has **no Live-2 entry, no streaming-voiceprint entry and no identification change**. Its latest entry is 17 Sep 2026.

  [pyannoteAI changelog](https://www.pyannote.ai/changelog); [Live-1 GA entry](https://www.pyannote.ai/changelog/streaming-diarization-ga)
- **[Vendor claim]** The Live-1 launch blog makes these claims:
  - "sub-300-millisecond end-to-end latency", with audio sent in about 100 ms chunks.
  - Up to 8 speakers and 10 parallel streams per user.
  - The model "keeps speaker labels consistent across the full duration of a stream". For example, a speaker found in minute 1 keeps the same label 10 minutes later, because a speaker-tracking layer "maintains state across" chunks.
  - The post has no Live-1 DER figures, no limitations section and no mention of voiceprints.
  - Its front matter is dated 27 Nov 2026, while the body says Live-1 "launched in July 2026", so the post was probably re-dated.

  [pyannoteAI blog: Introducing Live-1](https://www.pyannote.ai/blog/introducing-live-1-streaming-diarization)
- **[Vendor doc]** The streaming tutorial says:
  - "`speaker` is a stable string label for the duration of the session."
  - "The API tracks up to **8 speakers** simultaneously… multiple speakers will end up being merged into one."
  - Audio is `pcm_f32le`, 16 kHz, mono, sent in 100 ms chunks at real-time pace. Falling more than 5 s behind can close the connection.
  - No speaker events are sent before the heartbeat's `last_predicted_timestamp`.
  - "Cold-starts may delay the WebSocket connection by a few seconds."
  - Session URLs are single-use. Sending `end_of_stream` is recommended because an abrupt close "may cause final outputs to be lost."
  - Limits: 10 concurrent streams per team, a 5 s idle timeout and a 5 h maximum per stream.
  - The page names no model and says nothing about label reuse or reassignment below 8 speakers.

  [pyannoteAI streaming tutorial](https://docs.pyannote.ai/tutorials/streaming-real-time.md)

**Streaming plus voiceprints**
- **[Vendor doc]** The only Create Stream request property is `heartbeat`, which takes `enabled` and `interval` (200–60000 ms, default 2000). The response is `{id, url}`. There is **no `model`, `numSpeakers`/`maxSpeakers`, `voiceprints` or identification field** — [pyannoteAI Create Stream API](https://docs.pyannote.ai/api-reference/create-stream)
- **[Vendor doc]** The docs index lists no streaming-identification tutorial. The live tutorials cover only pairing Live-1 with an STT, either as one mixed stream or as one STT stream per speaker — [pyannoteAI docs index (llms.txt)](https://docs.pyannote.ai/llms.txt)
- **[Secondary]** A search summary of pyannote's models reference says Precision-2 is the model that supports voiceprints, exclusive mode and confidence scores, and that labels such as SPEAKER_00 are local to each file, with voiceprints suggested for tracking a person across recordings. The page itself returned 404 when fetched — [pyannoteAI models reference (404 on fetch)](https://www.pyannote.ai/md/models)

**/v1/identify (batch identification)**
- **[Vendor doc]** `POST /v1/identify` request fields:
  - `model`: `precision-2` (default) or **`precision-3`**.
  - `voiceprints`: 1–50 items of `{label, voiceprint}`. A label can be up to 100 characters and cannot start with `SPEAKER_`.
  - `matching.threshold`: 0–100, default 0.
  - `matching.exclusive`: default `true`, which stops several speakers from matching the same voiceprint.
  - `numSpeakers`, `minSpeakers`, `maxSpeakers`.
  - `vadSensitivity` and `crosstalkSensitivity`: −5 to 5, Precision-3 only.
  - `turnLevelConfidence`, `exclusive`, `webhook`, `url`.
  - `confidence: true` returns an error on Precision-3.

  Behaviour:
  - The call is **asynchronous only**: it returns `jobId` and `status`, and results come by webhook or by fetching the job. No synchronous or streaming option is documented.
  - No minimum or maximum audio length is stated.
  - "Identification output is deleted 24 hours after job completion."
  - Voiceprints are not remembered between requests, so every call must send them all.

  [pyannoteAI identify API](https://docs.pyannote.ai/api-reference/identify)
- **[Vendor doc]** A voiceprint clip can be at most 30 s, and identification supports up to 50 voiceprints — [pyannoteAI FAQ](https://docs.pyannote.ai/support/faqs)
- **[Vendor doc]** The upload flow for temporary storage "is a two step process", meaning create a media URL and then upload — [pyannoteAI docs index (Upload Media)](https://docs.pyannote.ai/llms.txt)
- **[Vendor doc]** Billing:
  - `/diarize` and `/identify` are billed on audio seconds sent.
  - `/voiceprint` is billed per voiceprint created.
  - `/live` is billed on audio sent over the WebSocket.
  - "There is a **20-second minimum charge** for all successful jobs to `/diarize`, `/identify`, and `/live`."
  - Failed, rejected and cancelled jobs are not billed.
  - Requests are rejected once the monthly budget is exceeded, and enforcement may lag.

  [pyannoteAI billing](https://docs.pyannote.ai/administration/billing)
- **[Vendor doc]** Rate limits are per team and per endpoint, over a fixed 60 s window:
  - Job submission, stream creation and media-endpoint creation: **100 requests/min**.
  - Listing jobs and getting a job: **300 requests/min**.
  - Exceeding a limit returns 429 with `Retry-After`. Responses carry `X-RateLimit-*` headers.

  [pyannoteAI rate limits](https://docs.pyannote.ai/ratelimits)
- **[Gap evidence]** No `/identify` processing time for short audio was found in the docs, FAQ or search results. The only speed figures found are for hour-long files, such as the README claim that on-premise pyannoteAI takes under 20 s per hour of audio — [pyannote HF README](https://www.huggingface.co/spaces/pyannote/README/blob/main/README.md)

**Precision-3**
- **[Vendor claim]** Precision-3 (17 Sep 2026) "Average diarization error rate drops 10.4% against `Precision-2`, from 16.02 to 14.35 DER across 15 benchmark datasets". It adds `vadSensitivity` and `crosstalkSensitivity` and new probability outputs, at unchanged pricing — [pyannoteAI changelog](https://www.pyannote.ai/changelog)

**Trial and pricing**
- **[Vendor doc]** Trial and plan terms:
  - Developer: "Start free for 30 days. No credit card required." It costs €19/month with €19 of usage credit.
  - Starter: €99/month.
  - Rates (Developer): Live-1 €0.198/h, Precision-3 €0.112/h, Community-1 €0.035/h, voiceprints €0.015 each.
  - Developer and Starter both get 100 requests/min and 10 concurrent streams.
  - The trial amount is still inconsistent on the page: the FAQ says "150 hours of identification and 10 voiceprints" and another section says "Up to 170 hours of audio processed". This conflict was also in the earlier notes.
  - Precision-2 is no longer listed on the pricing page, although `/identify` still defaults to it.

  [pyannoteAI pricing](https://www.pyannote.ai/pricing)

### Inferences
- **Galla's observed label reuse.** The docs promise per-session stability but do not cover two people falling into one cluster, and Live-1 offers **no tuning knob** (no speaker count and no sensitivity setting) to push back. Galla's rule layer, which checks CAM++ against Live-1 labels, is the right mitigation. No hosted switch on pyannote's side fixes it.
- **Latency.** The vendor's "sub-300 ms" claim and Galla's measured ~0.4 s lag are consistent. The extra ~0.1 s is likely network plus the 100 ms chunking.
- **Cost of a per-line identify call.** Each 0.5–2 s clip is billed as 20 s. At €0.112/h that is about **€0.0006 per line**, assuming identify is billed at the diarization-model rate; the pricing table does not state the identify rate clearly.
  - A 20-minute session with about 300 lines would cost about €0.19.
  - The trial (150–170 h, as stated) covers roughly 27,000–30,000 lines.
  - Cost is therefore not the blocker.
- **Rate limits per line.** One call each to the media-create and job-submit endpoints (100/min each), plus several polls against the 300/min get-job limit. At one line every 2–4 s that fits, but polling every 200 ms for even one in-flight job would hit the whole 300/min limit.
- **Latency of a per-line identify call.** Each line needs at least four HTTP round trips: create the media URL, PUT the clip, submit the job, then poll or receive a webhook. A webhook needs a public endpoint, which a Docker container on a laptop does not have without a tunnel. Async job queueing and the documented cold starts make **a label within 1 s unlikely to be reliable**. This is an inference; no number is published, so it must be measured before relying on it.
- **Better use of `/identify` for Galla.** Use it asynchronously to confirm or correct labels a few seconds later. It could also enroll the shopkeeper with `/voiceprint` for €0.015 and check the Live-1 cluster periodically, for example with an identify call on a 20 s rolling window. Per-line live labelling through `/identify` is the weaker option.
- **What `/identify` would offer.** `matching.exclusive=true` with several voiceprints (shopkeeper plus customer voiceprints built from earlier lines) would enforce "two speakers cannot both be the shopkeeper". Live-1 and local CAM++ cosine matching lack that hosted constraint.

### Gaps
- No published Live-1 DER on its own. The pyannote streaming benchmark in the earlier notes (DIHARD III, 19.8% DER) is vendor-run and labelled "pyannote API". No independent evaluation was found.
- No documentation, GitHub issue or developer report was found on Live-1 merging or reusing labels below 8 speakers.
- `/identify` turnaround for a 1–3 s clip is undocumented. So is the minimum clip length for a reliable match, and the batch-job concurrency for Developer and trial accounts ("standard").
- The exact trial allowance (150 h identification vs 170 h audio) is still contradictory on the vendor page.

---

## Q2. Speechmatics: realtime diarization plus enrolled "speaker identifiers", Hindi in realtime, latency and free allowance

### Takeaway
Speechmatics is still the **only hosted API found that combines live diarization with enrolled-speaker identification in one stream**. The shopkeeper gets a custom label and other speakers get S1/S2. Hindi (`hi`) is on the Standard and Enhanced models, which support speaker ID.

What is new: pricing now lists **Linden 1 at $0.30/h** (introductory), **Melia 1 at $0.40/h** and **Oak 1 at $0.46/h**. The two multilingual models (Melia 1 and Oak 1) auto-switch between listed languages, Hindi included, but **do not support speaker identification**. That leaves Enhanced or Standard with `hi` as the speaker-ID option. There is still no Hindi-English bilingual pack.

The free allowance is unchanged: **$100 of credit, no card, valid 12 months, 2 concurrent realtime sessions**. Diarization is included at no extra cost.

### Cited Findings
- **[Vendor doc]** Free and pricing terms:
  - "Start with $100 in free credits, no card required." Sign-up credits "last 12 months", and API access is paused once the credits run out.
  - Concurrent realtime sessions: "50 (2 on Free)".
  - Realtime prices per hour: Melia 1 $0.40, Enhanced $0.80, Oak 1 $0.46, **Linden 1 $0.30 (introductory; originally $0.40)**, Standard $0.45.
  - Speaker diarization is "Included for free" on every realtime and pre-recorded model.
  - The page does not mention speaker identification or a price for it.

  [Speechmatics pricing](https://www.speechmatics.com/pricing)
- **[Vendor doc]** Speaker identification:
  - Supported in Realtime and Batch, and listed under Agent STT.
  - "Not supported by Melia 1 or Oak 1".
  - Enrollment uses 5–30 s clips, with at most 50 identifiers per session.
  - Identifiers are model-specific and must be regenerated whenever the model updates.
  - "Providing speaker identifiers can also increase the accuracy of our diarization system."
  - **The page states no language restriction**, and it does not mention latency or short utterances.

  [Speechmatics speaker identification](https://docs.speechmatics.com/speech-to-text/features/speaker-identification)
- **[Vendor doc]** Hindi:
  - Hindi `hi` is in the transcription table for Standard and Enhanced. Melia 1 and Oak 1 "transcribe the individual languages listed here and switch between them automatically", and `hi` can be used as a language hint in Batch and Realtime.
  - Melia 1 and Oak 1 do not support `auto`, bilingual packs or translation.
  - The bilingual and multi-language pack list has **no `hi_en`**.
  - Linden 1 (Agent STT) "supports the same languages as Realtime transcription".

  [Speechmatics languages](https://docs.speechmatics.com/speech-to-text/languages)
- **[Vendor claim]** The Hindi marketing page says Hindi works in both real-time and batch — [Speechmatics Hindi STT](https://www.speechmatics.com/speech-to-text/hindi)
- **(earlier notes) [Vendor doc]** Realtime enrollment and labelling:
  - Enroll by sending `GetSpeakers` (with `final` true or false) in a diarization session, then pass `speaker_diarization_config.speakers: [{label, speaker_identifiers}]`.
  - "Enrolled speakers are tagged with their `label`… Other speakers keep internal labels such as `S1`."
  - `max_speakers` applies only to non-enrolled speakers, and a lower `speaker_sensitivity` (the example uses 0.4) favours matching an enrolled speaker.

  [Speechmatics realtime speaker identification](https://docs.speechmatics.com/speech-to-text/realtime/speaker-identification)
- **(earlier notes) [Vendor doc]** Latency: `max_delay` ranges 0.7–4 s and defaults to 4 s. Labels are corrected at sentence boundaries, which requires punctuation — [Speechmatics realtime latency](https://docs.speechmatics.com/features/realtime-latency); [Speechmatics realtime diarization](https://docs.speechmatics.com/speech-to-text/realtime/realtime-diarization)
- **Accuracy (English only; both tables run by competitors):**
  - AssemblyAI's streaming DER table (runs 20 Aug–15 Oct 2026) gives **Speechmatics Enhanced Realtime 22.16%** mean DER: CALLHOME 14.58, AMI 19.96, DiPCo 28.37, NOTSOFAR 25.74. Standard Realtime gets 25.71% — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
  - pyannote's DIHARD III table gives Speechmatics realtime 31.3% DER (earlier notes) — [pyannoteAI streaming benchmark](https://www.pyannote.ai/blog/streaming-diarization-benchmark)
- **[Vendor claim, competitor]** Soniox claims a Hindi WER of 1.25% for itself against 1.71% for Speechmatics. This is marketing, not an independent test — [Soniox vs Speechmatics, Hindi](https://soniox.com/compare-stt/soniox-vs-speechmatics/hindi)

### Inferences
- **Configuration for Galla:**
  - `model: enhanced` (or `standard`), `language: hi`, `diarization: speaker`.
  - `speakers: [{label: "Shopkeeper", speaker_identifiers: [...]}]`, `max_speakers: 4`, `speaker_sensitivity` around 0.4–0.5.
  - `max_delay` around 0.7–1.0 s, with partials on.
- **Mixing Speechmatics labels with Sarvam text.** Galla can ignore Speechmatics' text and keep Sarvam's, using only the speaker labels. Speechmatics corrects labels at sentence boundaries using its own punctuation, so poor Hindi-model handling of English words may slightly affect where it places those boundaries. This is untested.
- **Free budget.** $100 covers about 125 h at Enhanced or about 222 h at Standard. At $0.80/h a 20-minute session costs about $0.27, so the credit is ample for 2 days. The limit of 2 concurrent realtime sessions on Free blocks parallel testing on one account.
- **Running Speechmatics next to Sarvam.** It would be a second paid-by-credit stream. It could replace Live-1 plus CAM++, or act as a third vote. Since Speechmatics is the only service offering hosted enrollment in a live stream, it is the one worth testing first if Galla wants a hosted shopkeeper ID.

### Gaps
- Not confirmed that realtime speaker ID works with `language: hi`. The docs give no language restriction, but every example is English. A quick live test would settle it.
- Not confirmed whether Linden 1 (Agent STT, $0.30/h) supports speaker identifiers. The overview lists Agent STT as a product, but Linden 1 is not named.
- No published latency for when an enrolled label appears, and no published identification accuracy (FAR/FRR).
- No published accuracy on Hindi or on short turns.
- Free-tier commercial-use terms were not found.

---

## Q3. Deepgram Nova-3 streaming diarization with Hindi or `multi`, label stability, and the $200 credit

### Takeaway
New since the earlier notes:
- **23 Oct 2026:** `nova-3` with `language=multi` now serves a **new 55-language model** with an optional `language_hint`.
- **17 Nov 2026:** improved Nova-3 Hindi models for batch and streaming.

No Deepgram page states that `diarize=true` works with `language=multi` for Hindi. However, AssemblyAI's benchmark scored a **"Deepgram Nova-3 Multi" streaming-diarization row (32.05% DER)**, which indicates diarization does run in multi mode, at least on English audio. Streaming labels cannot be revised and carry no speaker confidence. The $200 credit with no card is unchanged (earlier notes).

### Cited Findings
- **[Vendor doc]** Changelog:
  - **23 Oct 2026**: "`model=nova-3&language=multi` now serves a new Nova-3 multilingual model that transcribes" 55 languages, and "The new optional `language_hint` parameter biases detection toward the languages you expect" (not yet available self-hosted).
  - **17 Nov 2026**: "Improved Nova-3 Models for German and Hindi", with Hindi (`hi`) listed under "Batch and streaming models".
  - Numerals formatting does not support Hindi.
  - **No 2026 entry mentions diarization** apart from the May 2026 note below.

  [Deepgram STT changelog](https://developers.deepgram.com/changelog/speech-to-text-changelog)
- **[Vendor doc]** May 2026: streaming requests that send `diarize_model` are rejected with 400, and streaming should use `diarize=true` — [Deepgram changelog (May 2026)](https://developers.deepgram.com/changelogs/voice-agent-changelog)
- **(earlier notes) [Vendor doc / Vendor claim]** Label behaviour:
  - Streaming returns only an integer `speaker` per word, with no `speaker_confidence`.
  - Streaming labels "can't [be revised] later", and "If label quality matters more than latency, batch processing is the safer default."

  [Deepgram diarization docs](https://developers.deepgram.com/docs/diarization); [Deepgram: speaker labels in STT output](https://deepgram.com/learn/speaker-labels-stt-output-formats-configuration-accuracy)
- **[Vendor claim, competitor benchmark]** AssemblyAI's streaming DER table (20 Aug–15 Oct 2026):
  - **Deepgram Nova-3 Multi 32.05%**: CALLHOME 30.44, AMI 31.82, DiPCo 39.93, NOTSOFAR 26.03.
  - **Nova-3 34.01%**.
  - Deepgram Flux has no diarize option on `/v2/listen`.

  [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **(earlier notes) [Vendor claim, competitor]** pyannote's DIHARD III table gives Deepgram Nova-3 streaming 39.1% DER — [pyannoteAI streaming benchmark](https://www.pyannote.ai/blog/streaming-diarization-benchmark). Smallest.ai's model card gives "Deepgram Live" 77.6 DER on 22 Indic codes (vendor-run) — [Smallest Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse)
- **(earlier notes) [Vendor-authored academic]** Indic DiarBench (batch, Sarvam + AI4Bharat) gives Deepgram Nova-3 a Hindi cpWER of 49, an overall DER of 32.0 and an 18.3% miss rate — [Indic DiarBench, arXiv 2607.23808](https://arxiv.org/pdf/2607.23808)
- **[Developer report, search snippet only]** A LiveKit community thread reports Hindi being mis-transcribed or not detected in live streaming with both `language=hi` and `language=multi` — [LiveKit community thread](https://community.livekit.io/t/livekit-deepgram-stt-not-understanding-hindi-voice-real-time-issue/989)
- **(earlier notes) [Developer report]** Deepgram GitHub discussion #1068: diarization sometimes outputs "all utterances as speaker 0"; staff said "Diarization can be hit or miss" — [Deepgram discussion #1068](https://github.com/orgs/deepgram/discussions/1068)
- **(earlier notes) [Vendor doc]** $200 credit, "No credit card is required", credits do not expire. Nova-3 multi streaming costs $0.0058/min plus $0.0020/min for streaming diarization — [Deepgram pricing](https://deepgram.com/pricing)

### Inferences
- **Benchmark ranking.** Deepgram is the weakest of the mainstream streaming diarizers in both competitor-run tables: 32–34% DER in AssemblyAI's and 39.1% in pyannote's, against 19.8% for pyannote Live-1 in pyannote's own table.
- **No fix for label reuse.** Deepgram labels cannot be revised and offer no enrollment, so it does not solve Galla's specific problem of two people sharing one label.
- **Cost.** About $0.0078/min with diarization, so $200 covers roughly 25,000 minutes. Credit is not the issue; label quality is.

### Gaps
- No Deepgram document explicitly confirms that `diarize=true` with `language=multi` works on Hindi audio. The AssemblyAI row implies the combination works, but on English corpora.
- No published latency to a stable speaker label, and no speaker cap.

---

## Q4. AssemblyAI Universal-Streaming / STT-3.7 Realtime diarization: Hindi, latency and free credit

### Takeaway
Streaming diarization (`speaker_labels`) runs on `assemblyai-stt-3-7-realtime`, `-realtime-agent` and `universal-3-6-pro`. It is still described as "the current beta". The diarization page sets no language restriction, and Hindi is one of the 32 code-switching streaming languages (earlier notes).

The decisive limitation for Galla is unchanged: **turns under about 1 s get a `"PENDING"` speaker label**. Many of Galla's 0.5–2 s lines fall at or below that.

AssemblyAI's own table gives **Universal-3.6 Pro Realtime 16.68% DER** (English, vendor-run). STT-3.7 Realtime diarization has "no published result". The free allowance is a $50 credit with a limit of 5 new streams per minute (earlier notes).

### Cited Findings
- **[Vendor doc]** Streaming diarization details:
  - Supported models are `assemblyai-stt-3-7-realtime` (recommended), `-realtime-agent` and `universal-3-6-pro`.
  - **No language list or Hindi restriction** appears on the diarization page.
  - Behaviour and limits:
    - Turns with less than about 1 s of audio get a turn-level `"PENDING"` label, because the model "needs at least ~1 second of audio".
    - `max_speakers` takes 1–10 as a hard cap; extra speakers are merged into the closest label, and setting it too high over-splits.
    - "the longer the conversation, the better the labels".
    - The first 1–2 turns may be misassigned.
    - Overlapping speech is assigned to a single speaker.
    - Noise and mic bleed raise errors.
  - There are no latency figures, no known-speaker feature and no diarization price on the page.

  [AssemblyAI streaming diarization](https://www.assemblyai.com/docs/streaming/speaker-diarization)
- **(earlier notes) [Vendor doc]** All streaming models code-switch across 32 languages, including `hi` — [AssemblyAI multilingual streaming](https://www.assemblyai.com/docs/streaming/multilingual-transcription.md)
- **[Vendor claim]** AssemblyAI streaming DER table (runs 2026-08-20 to 2026-10-15; English corpora CALLHOME, AMI, DiPCo and NOTSOFAR):
  - Universal-3.6 Pro Realtime scores 16.68% mean: CALLHOME 13.74, AMI 18.79, DiPCo 22.10, NOTSOFAR 12.09.
  - For both STT-3.7 Realtime models, the DER row reads "no published result on this metric".
  - The page notes that competitors ran on default settings (earlier notes).

  [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **[Secondary, unverified]** A search summary says AssemblyAI-STT-3.7 shipped on 18 Nov 2026 with a new diarization model, and that its realtime variant's label "is final when the turn ends, with no revision pass". This was not confirmed on a primary page — [AssemblyAI blog: top diarization APIs 2026](https://www.assemblyai.com/blog/top-speaker-diarization-libraries-and-apis)
- **(earlier notes) [Vendor doc]** $50 free credit with no card, and a free-tier limit of 5 new streams per minute. Diarization adds $0.12/h on the 3.7 models — [AssemblyAI pricing](https://www.assemblyai.com/pricing)
- **(earlier notes) [Vendor-authored academic]** Indic DiarBench (batch) gives AssemblyAI a Hindi cpWER of 50 — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)

### Inferences
- **Short lines.** Galla lines under 1 s ("haan", "do", "bas") would come back `PENDING`. Lines of 1–2 s sit at the embedding threshold.
- **Cold start.** The documented misassignment of the first 1–2 turns hurts each new customer's opening line, which is exactly when Galla must open a cart.
- **Stream limit.** The free-tier limit of 5 new streams per minute is fine for one continuous 20-minute stream. It would block opening a new stream per line.
- **Fit.** AssemblyAI is not a better fit than Live-1 for Galla, and it offers no enrollment.

### Gaps
- No Hindi diarization figure exists for the streaming models.
- The STT-3.7 Realtime diarization DER and the 18 Nov 2026 launch claim are unverified.
- No published latency to a label.

---

## Q5. ElevenLabs Scribe realtime diarization and free tier

### Takeaway
**Scribe v2 Realtime does not diarize.** Only `scribe_v3_live` (launched 10 Nov 2026) supports realtime `diarize=true`, unchanged from the earlier notes. It has no speaker cap and no realtime enrollment.

A batch-only **speaker library** (`use_speaker_library`) matches diarized speakers against speakers registered in the workspace. It is not documented for realtime. No independent DER for v3 Live exists yet. The free plan is non-commercial with a small realtime allowance, and the published numbers conflict (earlier notes).

### Cited Findings
- **[Vendor doc]** Realtime diarization:
  - "Diarization is supported only by `scribe_v3_live`". Other models return `invalid_request` and close the connection.
  - `speakers_merged` events rewrite earlier IDs, can chain, and IDs are "never reused".
  - Labels may stay `null`.
  - Diarization cannot be combined with `filter_background_audio`.
  - The page documents no max speakers, no language limits and no speaker library or enrollment.

  [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- **[Vendor doc via search summary]** `use_speaker_library`:
  - A boolean, default false, on the speech-to-text convert endpoint (batch).
  - It requires `diarize=true` and cannot be used with `use_multi_channel`.
  - With diarization on, "detected speakers will be matched against registered speakers in the workspace's speaker library".
  - One reference says it works with `scribe_v2` only.
  - The capabilities page says speaker names cannot be combined with `use_speaker_library`.

  [ElevenLabs STT convert API (llms.txt)](https://elevenlabs.io/docs/api-reference/speech-to-text/convert/llms.txt); [ElevenLabs STT capabilities](https://elevenlabs.io/docs/capabilities/speech-to-text)
- **[Vendor claim, competitor]** AssemblyAI's table lists "ElevenLabs Scribe v2 Realtime" as **not** supporting streaming diarization, and shows "—" (not measured) for Scribe v3 Live — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **(earlier notes) [Vendor claim]** ElevenLabs reports 3.1% DER for v3 Live on the English portion of its own dataset — [ElevenLabs blog: Scribe v3](https://elevenlabs.io/blog/scribe-v3)
- **(earlier notes) [Vendor-authored academic]** Indic DiarBench (batch; Scribe version unstated) gives ElevenLabs Scribe the highest speaker confusion among the ASR APIs (15.3%) and a Hindi cpWER of 44 — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)
- **(earlier notes) [Vendor doc]** Free plan:
  - The realtime allowance is either 2.5 h or 4.5 h; the same page conflicts.
  - Non-commercial use with attribution.
  - Up to 6 concurrent realtime streams.
  - Scribe v3 Live costs $0.22/h.

  [ElevenLabs API pricing](https://elevenlabs.io/pricing/api); [ElevenLabs models](https://elevenlabs.io/docs/overview/models)

### Inferences
- **Hindi or Hinglish.** v3 Live is a plausible anonymous-label alternative to Live-1 for Hindi and Hinglish, but it has no enrollment. Its `speakers_merged` design over-splits first and merges later, so a new customer's first line may carry a label that is retracted afterwards.
- **Fit.** It does not fix Galla's label-reuse problem any better than Live-1, and no data shows it would.

### Gaps
- Whether `use_speaker_library` works with `scribe_v3_live` realtime, and how speakers are registered in the library, was not documented in the pages fetched.
- No independent DER for v3 Live; no latency for the `diarized_transcript` event.

---

## Q6. Gladia, Google Chirp 3, Azure and AWS: re-check for changes

### Takeaway
None of these changed in a way that helps Galla:
- **Gladia** live (Solaria-1) still documents no diarization option. Its own April 2026 guide says diarization is async-only, and an OVHcloud Solaria-3 listing still conflicts.
- **Google** Chirp 3 and Gemini 3.5 Transcribe Live have no streaming diarization.
- **Azure** ConversationTranscriber diarizes live (Guest-N), but Speaker Recognition was retired on 30 Sep 2025 and no page confirms `hi-IN` diarization. Azure posts the best English realtime DER among the big clouds in AssemblyAI's table (20.43%), but it misses a lot of speech on Indian audio.
- **AWS** Transcribe streaming has `hi-IN` with speaker labels (up to 30) and no enrollment, and scores 27.48% DER in English.

### Cited Findings
**Gladia**
- **[Vendor claim, competitor]** AssemblyAI table 21: "Gladia Solaria: the live API documents no diarization option" — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **[Vendor doc, via search summary]** A Gladia async integration guide dated 30 Apr 2026 states diarization is provided only in async workflows, not in the real-time WebSocket API — [Gladia async integration guide](https://www.gladia.io/blog/gladia-async-transcription-integration-guide)
- **[Secondary, conflict]** An OVHcloud Solaria-3 catalog page describes enabling diarization with min and max speakers via the Gladia Live V2 API — [OVHcloud Solaria-3](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/solaria-3/)
- **(earlier notes)** €50 one-time credit; realtime €0.68/h — [Gladia pricing](https://www.gladia.io/pricing)

**Google**
- **(earlier notes) [Vendor doc]** Chirp 3 diarization is "`Recognize` and `BatchRecognize`, but not in `StreamingRecognize`" — [Google Chirp 3 docs](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3)
- **[Vendor claim, competitor]** AssemblyAI quotes Google that diarization "is not supported in live streaming sessions" for Gemini 3.5 Transcribe Live — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)

**Azure**
- **(earlier notes) [Vendor doc]** Speaker Recognition (enrollment, verification and identification) was **retired on 30 Sep 2025**, and the Speech SDK removed it — [Azure speaker recognition page](https://learn.microsoft.com/en-us/azure/cognitive-services/speaker-recognition/home)
- **[Vendor doc, via search summary]** The LID and diarization configuration guide says realtime diarization is off by default (use `ConversationTranscriber` and check `SpeakerId`). Its locale list covers the fast-transcription multilingual model, which includes `en-IN` but not `hi-IN`. No diarization-specific locale table exists — [Azure: configure LID and diarization](https://learn.microsoft.com/en-my/Azure/ai-services/speech-service/configure-language-identification-diarization)
- **[Vendor claim, competitor]** AssemblyAI table: Azure Realtime STT **20.43%** mean DER (CALLHOME 20.21, AMI 18.00, DiPCo 24.30, NOTSOFAR 19.19) — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **(earlier notes) [Vendor-authored academic]** Indic DiarBench (batch): Azure has 24.4% missed speech ("conservative voice-activity detection") and a Hindi cpWER of 49 — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)
- **(earlier notes)** F0 gives 5 audio hours/month of realtime STT. Diarization appears as a paid add-on and is not in the F0 table — [Azure Speech pricing](https://azure.microsoft.com/en-us/pricing/details/speech/)

**AWS Transcribe**
- **(earlier notes) [Vendor doc]** Streaming supports `hi-IN` and `ShowSpeakerLabel` (spk_0–spk_29), with no enrollment. The free tier is 60 min/month on legacy accounts, or $100–$200 credit for accounts created after 15 Jul 2025 — [AWS Transcribe diarization](https://docs.aws.amazon.com/transcribe/latest/dg/diarization.html); [AWS Transcribe pricing](https://aws.amazon.com/transcribe/pricing/)
- **[Vendor claim, competitor]** AssemblyAI table: AWS Transcribe Streaming **27.48%** DER — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **(earlier notes) [Vendor-authored academic]** Indic DiarBench (batch): AWS Hindi cpWER 37, overall DER 23.5, second only to Sarvam — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)

### Inferences
- **Azure.** Azure's lack of enrollment and its high miss rate on Indian audio count against it for 0.5–2 s lines. The F0 diarization question and an Azure signup (card, likely) are additional friction two days from the deadline.
- **AWS.** AWS is the strongest big-cloud option on Hindi evidence (batch), but it has no enrollment and needs a card-verified account.

### Gaps
- Gladia live-diarization status still conflicts between Gladia's own guide and OVHcloud's listing. The OVH page may describe an unreleased or partner-only feature.
- Azure `hi-IN` realtime diarization and F0 eligibility are still unverified.

---

## Q7. Sarvam: does Sarvam offer diarization, and is any of it real-time?

### Takeaway
Sarvam's diarization is **batch-only**: the job API takes `with_diarization` and up to 20 speakers, at ₹0.59/min against ₹0.49/min without diarization. The realtime WebSocket (`saaras:v4`) has no speaker field in any message. **Sarvam Audio**, an LLM-based audio model, advertises diarized recognition for audio up to 60 minutes, which is a file-level, not live, capability. Nothing changed in the Sarvam changelog through 23 Nov 2026 (earlier notes).

### Cited Findings
- **[Vendor doc]** "Speaker diarization is only available through the Batch API, not the REST or Streaming APIs" — [Sarvam diarization how-to](https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/speech-to-text/how-to/enable-speaker-diarization.md); [Sarvam STT FAQ](https://docs.sarvam.ai/api/speech-to-text/faq.md)
- **(earlier notes) [Vendor doc]** The realtime WS events are `session.begin`, `vad.speech_start`/`end`, `transcript.partial`/`final`, `config.updated`, `session.end` and `error`, with no speaker field. The changelog up to 23 Nov 2026 has no diarization change — [Sarvam realtime WS reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe/realtime/ws); [Sarvam changelog](https://docs.sarvam.ai/changelog.md)
- **[Vendor claim, via search summary]** Sarvam Audio is "an audio extension of Sarvam 3B". It reportedly reaches state-of-the-art diarized speech recognition on audio up to 60 minutes. The summary did not say whether it streams — [Sarvam blog: Sarvam Audio](https://www.sarvam.ai/blogs/sarvam-audio)
- **(earlier notes) [Vendor doc]** Batch STT costs ₹0.49/min and batch with diarization ₹0.59/min; new users get ₹100 of free credit — [Sarvam API pricing](https://www.sarvam.ai/api-pricing)
- **(earlier notes) [Vendor-authored academic]** Indic DiarBench (Sarvam co-authored, batch): Sarvam scores the best overall DER (16.0) and a Hindi cpWER of 31 — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)

### Inferences
- **Not a live option.** Sarvam batch diarization cannot give a label within 1 s.
- **Possible end-of-session check.** It could serve as an after-the-fact audit of a 20-minute session, for example to fix cart attribution before printing a bill. It does not enroll speakers, so it would still need mapping to "Shopkeeper".

### Gaps
- Whether Sarvam Audio is exposed as a public API with diarization, its latency and its price were not confirmed. The only evidence is a search summary of a blog post.

---

## Q8. 2026 newcomers in streaming diarization APIs

### Takeaway
**Meta Muse Voice Transcribe** (launched 2 Sep 2026) is the one significant newcomer:
- One streaming model does ASR, diarization (20+ speakers, session-scoped A–Z tags) and endpointing.
- It costs **$0.18/h**.
- It **tops AssemblyAI's competitor-run streaming DER table at 14.51%** (English).
- Indian press reports Hindi among five validated Indian languages.
- It has **no enrollment**, labels are turn-level only, the limit is 8 concurrent streams, and **no free tier was found**.

The other newcomers are ruled out for Galla:
- **Reson8:** diarizes in streaming but only for 10 European languages, capped at 4 speakers.
- **Mistral Voxtral Mini Realtime:** realtime is not compatible with `diarize`.
- **Zoom Scribe Live:** no live diarization.
- **Cartesia Ink-Whisper:** no diarization.
- **Smallest Pulse:** streaming diarization is enterprise-only (earlier notes) and scores 41.35% DER in English.

### Cited Findings

**Meta Muse Voice Transcribe**
- **[Vendor doc]** Model page:
  - Model `muse-voice-transcribe-1.0` costs "$3.00 per 1,000 minutes" ($0.18/h).
  - "Speaker attribution for 20+ speakers" and end-of-speech detection happen "inside the recognition model, not in a batch pass".
  - Access is through the Meta Model API, which works with "OpenAI SDK compatible" clients.
  - The page has no language list, free tier, rate limits, enrollment feature or numeric benchmarks (charts only).

  [Meta: Muse Voice Transcribe](https://dev.meta.ai/models/muse-voice-transcribe/)
- **[Press]** VentureBeat, 2 Sep 2026:
  - More than 20 speakers; labels such as A and B are scoped to a session and are not verified identities.
  - 80 ms chunks with "adaptive delay"; no millisecond latency figure.
  - Trained on 70+ languages, with 25 validated for launch.
  - Turn-level timestamps only, with no word-level timestamps or confidence.
  - **Default limits are 8 concurrent streams per tenant and 60-minute realtime sessions**, after which the app must reconnect.
  - Meta reports 17.5% average DER across AMI-IHM, AMI-SDM and VoxConverse (Meta-run).
  - A free tier is not mentioned.

  [VentureBeat](https://venturebeat.com/technology/meta-prices-muse-voice-transcribe-at-0-18-an-hour-with-real-time-diarization-for-20-speakers-a-steal-for-enterprises)
- **[Press]** FoneArena: speaker tags take the form `<|speaker_{A-Z}|>`, are "predicted at the end of an audio chunk", and one speaker's audio can span several segments under the same tag — [FoneArena](https://www.fonearena.com/blog/?p=491194)
- **[Press / Secondary]** Indian coverage says Muse supports "five major Indian languages" with "native code-switching" (Telangana Today/IANS, 2 Sep 2026; the languages are not named in that article). A search summary of other coverage names them as Hindi, Tamil, Telugu, Kannada and Malayalam — [Telangana Today](https://telanganatoday.com/meta-launches-muse-voice-transcribe-with-native-support-for-five-indian-languages); [Daily Jagran](https://www.thedailyjagran.com/technology/meta-muse-voice-transcribe-is-out-now-and-supports-five-indian-languages-pricing-details-inside-10327615)
- **[Vendor claim, competitor benchmark]** AssemblyAI streaming DER table (20 Aug–15 Oct 2026): **Meta Muse Voice Transcribe 14.51%** mean (CALLHOME 16.44, AMI 19.45, DiPCo 14.81, NOTSOFAR 7.34). This ranks first, ahead of AssemblyAI's own Universal-3.6 Pro Realtime at 16.68% — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **[Secondary]** Meta's Model API is described as a preview with per-team RPM/TPM limits. No official free-credit terms for speech were found, and third-party claims of a free tier for the Llama API conflict — [Llama API rate limits](https://llama.developer.meta.com/docs/rate-limits/)

**Others**
- **[Vendor claim, competitor]** Reson8 scores 16.72% DER. AssemblyAI notes "Reson8 caps speaker count at 4, its product maximum" — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks). Its API offers WebSocket streaming and diarization in **ten European languages**, served from EU infrastructure (secondary aggregators) — [apis.io: Reson8](https://apis.io/providers/reson8/); [Telnyx release note](https://telnyx.com/release-notes/reson8-turn-based-stt-voice-ai)
- **[Vendor claim, competitor]** AssemblyAI table 21 marks these as having **no** streaming diarization:
  - Mistral Voxtral Mini Realtime: "not currently compatible with the diarize parameter".
  - Zoom Scribe Live: diarization only in Fast and Batch modes.
  - Cartesia Ink-Whisper.
  - Deepgram Flux.
  - OpenAI realtime models.
  - Gladia Solaria.
  - Google Gemini 3.5 Transcribe Live.
  - ElevenLabs Scribe v2 Realtime.

  xAI Grok Voice Transcribe 2.0 and Gradium show "—" (not stated) — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **[Vendor claim, competitor]** Smallest Pulse scores 41.35% DER (AMI 59.41) — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks). Its streaming diarization is "enterprise-only" (earlier notes) — [Smallest diarization docs](https://docs.smallest.ai/models/documentation/speech-to-text-pulse/features/diarization)
- **[Secondary, low quality]** A report says NVIDIA released a "Nemotron 3 Diarization" model on 23 Sep 2026. It is open-weight (out of scope here) and not confirmed from a primary source — [TechnoSports](https://technosports.co.in/know-who-spoke-when-nemotron/)

### Inferences
- **Why Muse matters.** On the only cross-vendor streaming DER table, Muse is the most accurate streaming diarizer, and it would be Galla's best anonymous-label candidate if Hindi audio is supported and access is free.
- **Why it does not fit now.** It does not solve shopkeeper enrollment. Turn-level tags predicted at chunk ends may arrive later than Live-1's ~0.4 s. With no confirmed free tier, it fails Galla's free-only rule unless the account gets credits.
- **Session length.** The 60-minute session cap does not affect 20-minute sessions.

### Gaps
- Not found: Meta Model API free tier or credits for Muse, India availability, the streaming endpoint shape (Realtime-style WebSocket or otherwise), and label latency.
- Hindi support is reported by the press and secondary sources only, not on Meta's model page.
- Reson8 pricing and its full language list were not retrieved from a primary source, though it is out on language grounds anyway.

---

## Q9. Independent accuracy evidence, and a comparison for Galla

### Takeaway
**No independent benchmark exists** for streaming diarization or speaker ID on Hindi, on short lines of 0.5–2 s, or on noisy single-mic retail audio. The available evidence:
- **AssemblyAI's streaming DER table** (English, competitor-run, Aug–Oct 2026): Meta Muse 14.51 < AssemblyAI 16.68 < Reson8 16.72 < Azure 20.43 < Speechmatics Enhanced 22.16 < AWS 27.48 < Deepgram 32–34 < Smallest 41.35. It omits pyannote Live-1 and ElevenLabs v3 Live.
- **pyannote's own DIHARD III table** (vendor-run): Live-1 19.8 < Speechmatics 31.3 < Deepgram 39.1 ≈ AssemblyAI 39.2.
- **Indic DiarBench** (batch, Sarvam co-authored), already in the earlier notes.

Every table is either vendor-run or batch. Galla's own 17-line synthetic test (Live-1 plus CAM++ rules: 16/17) remains the most relevant evidence the project has.

### Cited Findings
- **[Vendor claim, competitor]** AssemblyAI Table 15, "Diarization error rate (DER), mean of 4 sets". Runs 2026-08-20 to 2026-10-15 on English CALLHOME, AMI, DiPCo and NOTSOFAR. The collar and overlap protocol is not stated in the section — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)

  | System | Mean DER | CALLHOME | AMI | DiPCo | NOTSOFAR |
  |---|---|---|---|---|---|
  | Meta Muse Voice Transcribe | 14.51 | 16.44 | 19.45 | 14.81 | 7.34 |
  | AssemblyAI Universal-3.6 Pro Realtime | 16.68 | 13.74 | 18.79 | 22.10 | 12.09 |
  | Reson8 (4-speaker cap) | 16.72 | 15.99 | 15.93 | 15.98 | 18.98 |
  | Azure Realtime STT | 20.43 | 20.21 | 18.00 | 24.30 | 19.19 |
  | Speechmatics Enhanced Realtime | 22.16 | 14.58 | 19.96 | 28.37 | 25.74 |
  | Speechmatics Standard Realtime | 25.71 | 25.43 | 21.27 | 24.68 | 31.47 |
  | AWS Transcribe Streaming | 27.48 | 27.89 | 26.16 | 32.09 | 23.79 |
  | Deepgram Nova-3 Multi | 32.05 | 30.44 | 31.82 | 39.93 | 26.03 |
  | Deepgram Nova-3 | 34.01 | 30.46 | 33.86 | 45.35 | 26.37 |
  | Smallest Pulse | 41.35 | 27.16 | 59.41 | 50.98 | 27.87 |

  (Soniox's 31.77 row is omitted because Soniox is out of scope.)
- **(earlier notes) [Vendor claim]** pyannote streaming benchmark on DIHARD III, scoring final output only (latency not measured): pyannote 19.8%, Speechmatics RT 31.3%, Deepgram Nova-3 39.1%, AssemblyAI v3 39.2% — [pyannoteAI streaming benchmark](https://www.pyannote.ai/blog/streaming-diarization-benchmark)
- **[Academic, partly independent]** "Benchmarking Diarization Models" (arXiv 2509.26177) finds Sortformer v2-streaming, DiariZen and the commercial pyannoteAI models best overall. Its scope is not streaming-API specific — [arXiv 2509.26177](https://arxiv.org/html/2509.26177v1). Argmax's SDBench (arXiv 2507.16136) covers Deepgram, AWS and the pyannote API; Argmax sells a competing product — [arXiv 2507.16136](https://arxiv.org/html/2507.16136v2)
- **(earlier notes) [Independent academic]** Anuvani-Diarization (CIIL) on IndicDiarBench: pyannoteAI Precision-2 (batch API) scores 17.58 DER overall and is the best non-Anuvani system on Tamil (15.18). DER rises with speaker count (2 speakers 12.26 → 4 speakers 17.62) — [Anuvani-Diarization, arXiv 2610.20327](https://arxiv.org/html/2610.20327)
- **(earlier notes) [Vendor claim]** Smallest's model card reports streaming DER on 22 Indic codes: Pulse 23.2, pyannote Live-1 37.1, Deepgram Live 77.6 (vendor-run). This is the only Indic streaming-diarization number that includes Live-1 — [Smallest Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse)

### Inferences

**Comparison for Galla** (synthesised from Q1–Q8; free amounts as of Nov 2026)

| Service | Live diarization | Hosted enrollment / ID of shopkeeper | Hindi with live labels | Label timing (documented) | Best streaming DER evidence (who ran it) | Free allowance |
|---|---|---|---|---|---|---|
| **pyannoteAI Live-1** (current) | Yes, ≤8 speakers, no knobs | Batch `/identify` only (async, 1–50 voiceprints, 20 s minimum charge) | Language-agnostic | ~300 ms claim; Galla measured ~0.4 s | 19.8 DIHARD III (pyannote); 37.1 Indic (Smallest) | 30-day trial, no card (150–170 h, conflicting) |
| **Speechmatics** Enhanced/Standard | Yes (S1, S2, …) | **Yes, in the live stream** (5–30 s enrollment, ≤50 identifiers) | `hi` on Enhanced/Standard; speaker ID with `hi` untested | `max_delay` 0.7–4 s; sentence-boundary corrections | 22.16 English (AssemblyAI); 31.3 DIHARD (pyannote) | $100, 12 months, no card, **2 concurrent RT** |
| **Meta Muse Voice Transcribe** (new) | Yes, 20+ speakers, turn-level | No | Hindi reported (press) | Tag at chunk end; adaptive delay; no figure | **14.51** English (AssemblyAI); 17.5 (Meta) | **None found**; $0.18/h |
| **AssemblyAI** 3.6 Pro / 3.7 RT | Yes (beta), ≤10 speakers | No | `hi` in the 32 streaming languages | `PENDING` under ~1 s; first 1–2 turns unstable | 16.68 English (AssemblyAI, own) | $50, no card; 5 new streams/min |
| **ElevenLabs `scribe_v3_live`** | Yes; merges later | No (speaker library is batch) | Yes | Draft labels, then `diarized_transcript`; merges | 3.1 English (ElevenLabs, own) | 2.5–4.5 h, non-commercial |
| **Deepgram Nova-3** (`multi`) | Yes; labels never revised | No | `hi` and `multi`; diarize with `multi` implied by the benchmark | Per word, immediate | 32.05 English (AssemblyAI) | $200, no card |
| **Azure** ConversationTranscriber | Yes (Guest-N) | **No** (retired 30 Sep 2025) | `hi-IN` diarization unconfirmed | Final at end of utterance | 20.43 English (AssemblyAI) | F0 5 h/month STT; diarization add-on |
| **AWS Transcribe** streaming | Yes (spk_0–29) | No | `hi-IN` yes | Not published | 27.48 English (AssemblyAI) | 60 min/month legacy or $100–200 credit (card) |
| **Gladia** live | **No** (conflicting third-party page) | No | — | — | — | €50 |
| **Google** Chirp 3 / Gemini Live | **No** | No | — | — | — | — |
| **Sarvam** | **Batch only** | No | — | — | 16.0 Indic batch (Sarvam-authored) | ₹100 |

- **Recommendation for the 30 Nov deadline:**
  - **Keep pyannote Live-1 plus CAM++.** No hosted API offers a documented, measured fix for 0.5–2 s Hindi lines.
  - **The only hosted service worth a time-boxed test is Speechmatics realtime with a "Shopkeeper" speaker identifier**, run as a parallel label stream. It is the only one that enrolls in a live stream. Test it on Galla's 17-line set with `language: hi`, `max_delay: 0.7–1.0`.
  - **pyannote `/identify`** is better suited to asynchronous correction a few seconds after a line than to labels within 1 s.
- **Most accurate anonymous streaming diarizer.** On the cross-vendor table this is Meta Muse, but it lacks enrollment and has no confirmed free access. It is a post-hackathon candidate.
- **Short lines are the dominant risk everywhere.** AssemblyAI documents `PENDING` under ~1 s, ElevenLabs and Azure leave labels unresolved on short or early speech, and Indic DiarBench shows high miss rates on short interjections. An enrolled-voiceprint comparison per line (CAM++ locally, or Speechmatics identifiers in the stream) is structurally better suited to the shopkeeper-versus-customer decision than any anonymous clustering.

### Gaps
- No benchmark, independent or vendor-run, scores streaming diarization or speaker ID on 0.5–2 s lines, on Hindi or Hinglish conversation, or on noisy single-mic retail audio.
- No cross-vendor table includes both pyannote Live-1 and Meta Muse. AssemblyAI's omits Live-1, and pyannote's omits Muse and Azure.
- The DER protocol (collar, overlap) of AssemblyAI's Table 15 was not stated in the fetched section, so it cannot be compared directly with pyannote's or Indic DiarBench's numbers.
- No vendor publishes accuracy for identifying enrolled speakers (FAR/FRR), for either Speechmatics identifiers or pyannote voiceprints.
