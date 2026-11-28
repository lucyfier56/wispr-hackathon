# Soniox (soniox.com) as a live STT + speaker diarization option for Galla

Research date: 28 Nov 2026. Hindi, Hinglish and English only; Tamil is out of scope.

**Relation to earlier notes.** Soniox already appears in:
- `research_notes/Live transcription API with diarization/` (`global_streaming_apis.md` Q1, `realtime_diarization_behaviour.md`, `indic_streaming_accuracy.md`)
- `research_notes/Hinglish speech to text for Galla/specialist_apis.md` and `benchmarks.md`

Facts already there are restated briefly and marked "(prior notes)" so this file stands alone. New material from this round:
- Rate and concurrency limits, and billing of silence
- Rules on sending audio at real-time pace
- The India region status and Python SDK version
- v6 latency numbers, and a South Asia latency benchmark
- v6 diarization DER (competitor-run)
- Common Voice Hindi for v6
- GitHub developer reports
- Resolution of the 15 vs 20 speaker-cap conflict
- The legacy speaker-ID API
- A conflicting third-party claim about signup credit

Labels used below:
- **[Vendor]**: Soniox's own docs or pages.
- **[Competitor]**: a rival vendor ran it.
- **[Indep.]**: independent source.
- **(snippet)**: taken from a search-result extract, not a fetched page.

---

## Q1. Which Soniox models exist (Nov 2026), and how does real-time diarization work: label delivery, stability after finalization, speaker cap, short turns and overlap?

### Takeaway
The current real-time model is **`stt-rt-v6` (3 Nov 2026)**. Its predecessor `stt-rt-v5` is deprecated and will be removed on 15 Dec 2026.

How diarization works:
- It is switched on with one boolean, `enable_speaker_diarization: true`.
- Labels are anonymous numeric strings (`"1"`, `"2"`) carried **on every token**, both non-final and final.
- **Final tokens never change.** Non-final tokens, including their speaker labels, can flip "until more context is available".
- The cap is **15 speakers per session**. The real-time API has **no speaker-count parameter**.
- Soniox documents three accuracy penalties: real-time is worse than async, similar voices are harder, and **endpoint detection or manual `finalize` "significantly reduces diarization accuracy"**.
- Short turns and overlap are not covered in the current docs. The only overlap claim is a changelog line for v3 (Oct 2025).

### Cited Findings
**Model lineup** [Vendor] — [Soniox models & changelog](https://docs.soniox.com/stt/models)

| Model | Type | Released | Status | Changelog note |
|---|---|---|---|---|
| `stt-rt-v6` | Real-time | 3 Nov 2026 | Active (latest entry) | "stronger multilingual recognition, diarization", agent text input, agent-voice echo cancellation |
| `stt-async-v6` | Async | 3 Nov 2026 | Active | "better diarization for long and multi-speaker recordings" |
| `stt-rt-v5` | Real-time | 16 Jun 2026 | Deprecated; removed 15 Dec 2026, then routes to v6 | "Reinvented speaker separation; faster semantic endpointing" |
| `stt-async-v5` | Async | 11 Jun 2026 | Deprecated; removed 15 Dec 2026 | "Reengineered speaker separation" |
| `stt-rt-v4` / `stt-async-v4` | Alias → v5 | Feb / Jan 2026 | Alias | rt-v4 added `max_endpoint_delay_ms` |
| `stt-rt-v3` | Real-time | 21 Oct 2025 | Removed 28 Feb 2026 | "more accurate diarization in overlapping speech" |

- **No model newer than v6:** as of 28 Nov 2026 the changelog has nothing after 3 Nov 2026 — [Soniox models](https://docs.soniox.com/stt/models)
- **v6 blog (3 Nov 2026):** claims "more accurate speaker diarization, spoken language identification, and endpoint detection". It gives **no numeric accuracy or latency figures** and does not mention Hindi or Indian languages — [Soniox STT v6 blog](https://soniox.com/blog/soniox-stt-v6)

**Mechanics** [Vendor]
- "When speaker diarization is enabled, each token includes a `speaker` field." Examples use `"1"` and `"2"`, and the client groups tokens by speaker. The only parameter is `"enable_speaker_diarization": true` — [Soniox speaker diarization](https://docs.soniox.com/stt/concepts/speaker-diarization)
- "Up to **15** different speakers are supported per transcription session." — [same page](https://docs.soniox.com/stt/concepts/speaker-diarization); [Soniox diarization feature page](https://soniox.com/speech-to-text/features/diarization)
- Documented accuracy limits — [Soniox speaker diarization](https://docs.soniox.com/stt/concepts/speaker-diarization)
  - Real-time has "Higher speaker attribution errors compared to async mode."
  - Real-time output can show "Temporary speaker switches that stabilize as more context is available."
  - "Accuracy may decrease when many speakers have similar voice characteristics."
  - "Endpoint detection and manual finalization force tokens to finalize early, which reduces diarization accuracy… For the highest diarization accuracy, do not use endpoint detection."
- **Finality** — [Soniox real-time transcription](https://docs.soniox.com/stt/rt/real-time-transcription)
  - Non-final tokens "may change, disappear, or be replaced as more audio arrives."
  - Final tokens: "Once marked final, it will never change in future responses."
  - Since the speaker label sits on the token, a final token's speaker is fixed (inference from the token schema).
- **Token schema:** `text`, `start_ms`, `end_ms`, `confidence` (transcription confidence, 0–1), `is_final`, `speaker`, `language`. There is **no speaker-confidence field** — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api)
- **No speaker-count field:** the WebSocket config has no `max_num_speakers` or `min_speakers`; only `enable_speaker_diarization` exists — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api). An independent integrator confirms "The Soniox realtime WS API has no speaker-count fields" and disables diarization when only one speaker is expected — [fastrepl/anarlog PR #7822, Sep 2026](https://github.com/fastrepl/anarlog/pull/7822)
- **Effect of `finalize`:** manual finalization "can force early finalization, which **significantly** reduces diarization accuracy… provide sufficient audio context before finalizing" — [Soniox manual finalization](https://docs.soniox.com/stt/rt/manual-finalization)
- **Effect of endpoint detection:** it "reduces diarization accuracy because it forces earlier finalization" — [Soniox endpoint detection](https://docs.soniox.com/stt/rt/endpoint-detection)
- **Label lag (prior notes, snippet):** "Speaker assignment lags slightly behind recognition." A non-final token may first come back as speaker 0 and get a real speaker shortly after — [Soniox diarization feature page](https://soniox.com/speech-to-text/features/diarization). This round's fetch of that page did not surface the sentence, so it is unconfirmed.
- **Reconnect (prior notes):** with `enable_reconnect`, a dropped stream "stays one stream, with one transcript, the same speakers and one bill" within one idle-timeout window — [Soniox stream reconnect](https://docs.soniox.com/stt/rt/stream-reconnect)
- **Short turns and overlap:** the current concept page says nothing about either — [Soniox speaker diarization](https://docs.soniox.com/stt/concepts/speaker-diarization). The only overlap statement is the v3 changelog line, "more accurate diarization in overlapping speech" (Oct 2025) — [Soniox models](https://docs.soniox.com/stt/models)

### Inferences
- **15 vs 20 speakers (conflict in prior notes):** most likely resolved. The "up to 20 speakers" figure and the `max_num_speakers` / separate-speakers guide belong to Soniox's legacy API: the old speaker-recognition product page and `how-to-guides` paths, which now 404 (see Q2). For `stt-rt-v6` the cap is 15 and there is no speaker-count hint. For Galla, which has 1 shopkeeper plus 2–4 customers at a time but more than 15 distinct customers over 20 minutes, a 15-speaker session cap could be reached if every new customer gets a new label. This is untested.
- **The core conflict for Galla:** a stable (final) label within about 1 s of a line ending requires `finalize` or aggressive endpointing, and Soniox says both "significantly" degrade diarization. The non-final label arrives fast but can flip.

### Gaps
- No documented minimum audio before a reliable label, no behaviour for 0.5–2 s turns, and no overlap handling in v6 docs.
- No published DER for v6 on short-turn or overlapped speech.
- Whether the 15-speaker cap is a hard error or labels are reused once it is exceeded is not documented.

---

## Q2. Does Soniox offer speaker identification, enrollment or voiceprints (to name the shopkeeper)?

### Takeaway
**No, not in the current API.** `stt-rt-v6` and `stt-async-v6` return anonymous labels only. Soniox once had a Speaker Identification API (enrolled voice profiles, up to 50 candidates). It belonged to its **legacy, deprecated** API, and the how-to page now returns 404. Galla would still need its local CAM++ voiceprints to map "Speaker N" to the shopkeeper, exactly as it does with pyannoteAI Live-1 today.

### Cited Findings
- **[Vendor] Soniox wiki (updated 1 Jul 2026):** "Soniox speech-to-text does diarization", producing "anonymous labels like Speaker 1 and Speaker 2 on every word". "Nobody has to be enrolled first." Mapping "Speaker 1" to a name "needs either identification against enrolled voiceprints or a non-voice signal" — [Soniox wiki: diarization vs identification](https://soniox.com/wiki/diarization-vs-speaker-identification)
- **[Vendor] Current docs:** the diarization concept page, WebSocket reference and v6 blog do not mention identification, enrollment or known speakers — [Soniox speaker diarization](https://docs.soniox.com/stt/concepts/speaker-diarization); [Soniox STT v6 blog](https://soniox.com/blog/soniox-stt-v6)
- **[Vendor, legacy] (snippet):**
  - The old "identify speakers" guide described Speaker Identification using voice profiles registered through a Speaker Management API, a `manage_speakers` CLI and a maximum of 50 candidate speakers.
  - It carried the warning: "This API is deprecated and is being phased out. Please switch to our new multilingual Speech-to-Text API."
  - The old product page said speakers register "by providing a short audio example" and that it supports "recognition of up to 20 speakers" per conversation.
  - Sources: [Soniox identify-speakers (legacy)](https://soniox.com/docs/how-to-guides/identify-speakers); [Soniox speaker-recognition product page (legacy)](https://soniox.com/products/speaker-recognition-ai/)
- **Legacy guide is gone:** fetching the guide on 28 Nov 2026 redirects to docs.soniox.com, which returns **HTTP 404** — [docs.soniox.com/how-to-guides/identify-speakers](https://docs.soniox.com/how-to-guides/identify-speakers)
- **[Indep.] Integrators build their own owner recognition:** "Owner recognition never follows provider-number equality". Enrolled guests are named by the app, not by Soniox — [BasedHardware/omi PR #23533, Oct 2026](https://github.com/BasedHardware/omi/pull/23533)

### Inferences
- Soniox gives Galla no speaker-identification capability beyond what pyannoteAI Live-1 already provides: anonymous per-stream labels. Speechmatics remains the only realtime API with enrollment (prior notes).

### Gaps
- No sign that Soniox plans to add speaker ID to v6; no roadmap was found.

---

## Q3. Latency: time to final tokens, endpoint detection, and how soon a speaker label is stable after a turn ends

### Takeaway
When the client forces finalization at end of speech, Soniox finals come back very fast: about **0.06–0.08 s** time-to-final in Artificial Analysis's harness, and a **266 ms median** TTFS for `stt-rt-v6` in Pipecat. With Soniox's own endpointing, the default cap is **2 s** after speech ends (settable to 0.5–3 s). One independent South Asia test of `stt-rt-v5`, streamed from Bangladesh, measured **2.46 s p50** to the final result after speech ended, against 0.88 s for Sarvam streaming.

A speaker label is stable once its token is final. Getting finals within Galla's ~1 s budget therefore means using `finalize` after each line, which Soniox says hurts diarization. No source measures label-stability lag separately.

### Cited Findings
**Controls** [Vendor]
- **`max_endpoint_delay_ms`:** 500–3000, default 2000. It "guarantees that no endpoint is emitted later than the selected maximum delay after speech has ended" — [Soniox endpoint detection](https://docs.soniox.com/stt/rt/endpoint-detection)
- **`endpoint_latency_adjustment_level`:** 0–3, default 0. Higher levels emit endpoints sooner but "may split long speech and slightly reduce recognition accuracy" — [Soniox endpoint detection](https://docs.soniox.com/stt/rt/endpoint-detection)
- **`endpoint_sensitivity`:** −1.0 to 1.0, default 0.0 — [Soniox endpoint detection](https://docs.soniox.com/stt/rt/endpoint-detection)
- **End marker:** an `<end>` token "Always appears once at the end of the finalized segment" — [Soniox endpoint detection](https://docs.soniox.com/stt/rt/endpoint-detection)
- **Manual finalization** — [Soniox manual finalization](https://docs.soniox.com/stt/rt/manual-finalization)
  - `{"type":"finalize"}` finalizes all audio so far.
  - A `<fin>` token "signals that finalization is complete".
  - Recommended trigger: "after about 200ms of silence" from client VAD.
  - "Triggering `finalize` too early can degrade model accuracy." Finalizing too often "may cause disconnections"; "every few seconds is fine".
- **Progress fields:** `final_audio_proc_ms` and `total_audio_proc_ms` report how much audio has been turned into final and non-final tokens — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api)

**Measured latency**

| Source | Model | Metric | Soniox | Comparison |
|---|---|---|---|---|
| [Artificial Analysis streaming article, 1 Jun 2026](https://artificialanalysis.ai/articles/new-streaming-speech-to-text-benchmark-aa-wer-streaming) [Indep.] | "Soniox Realtime" (version unstated; likely v5 or earlier) | Time to first final after Silero-VAD end of speech | **0.06 s** | Deepgram Flux 0.020 s; Scribe v2 RT 0.14 s |
| [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks) [Competitor, citing AA, Pipecat, Cekura] | v6 (AA row) | AA time to final | **0.080 s** | AssemblyAI 0.101, Scribe v3 Live 0.081, Speechmatics 0.157, Azure 0.625, AWS 0.488 |
| same | `stt-rt-v6` (Pipecat) | TTFS median / p95 | **266 / 324 ms** | AssemblyAI 260/299; Deepgram nova-3 247/298; Speechmatics 369/438 |
| same | STT-RT v5 (Cekura) | First text / final text median | 1,200 / 38 ms | — |
| [Riverborn Bangla benchmark, Sep 2026](https://github.com/riverbornai/bangla-speech-to-text-benchmark/tree/main) [Indep.] | `stt-rt-v5`, 100 ms PCM chunks paced in real time, network from Bangladesh | First partial p50 / p95 | 1.85 / 2.21 s | Sarvam `saaras:v3-realtime` 1.35 / 1.60 s |
| same | same | **Final after speech ends p50 / p95** | **2.46 / 2.80 s** | Sarvam **0.88 / 1.42 s** |
| same | same | First final segment p50 / p95 | 3.24 / 7.40 s | Sarvam 2.82 s p50 |

- Artificial Analysis gives no Soniox-specific settings, such as whether `finalize` was sent at the VAD endpoint — [AA article](https://artificialanalysis.ai/articles/new-streaming-speech-to-text-benchmark-aa-wer-streaming)
- **v6 latency:** Soniox's own v6 blog publishes no latency figures — [Soniox STT v6 blog](https://soniox.com/blog/soniox-stt-v6)

### Inferences
- **Why the numbers differ:** the 0.06–0.08 s AA figures and the 2.46 s Bangla figure probably differ because of method. AA likely forces finals at a VAD endpoint; the Bangla run likely waited for Soniox's endpointing or end-of-stream, and added South Asia-to-US round trips.
- **Implication for Galla:** to get a final speaker label within 1 s, Galla would have to send `finalize` from its Silero VAD after every line, roughly every 1–3 s at a busy counter. That runs into two documented warnings: diarization degrades "significantly", and frequent finalize "may cause disconnections".
- **Fallback:** read the non-final token's `speaker` at line end, which arrives in a few hundred ms, and accept that it may flip later.
- **Network distance:** because the India region is not self-serve (Q6), Galla would connect to the US endpoint `stt-rt.soniox.com`, adding India–US round-trip time to every label.

### Gaps
- No source measures the time from turn end until the `speaker` value on a token stops changing (label-stability lag), for any Soniox version.
- No v6 latency measured from India.
- AA's Soniox model version and `finalize` usage are unstated.

---

## Q4. Hindi and Hinglish: real-time support, output script, language ID and code-switching, context biasing, independent accuracy, and comparison with Sarvam

### Takeaway
- **Support:** Hindi (`hi`) is supported in real time, with per-token language ID and intra-sentence switching. Soniox's own wiki uses Hinglish as its example.
- **Output script is undocumented.** The API has no script-control parameter, even though Soniox's own wiki argues "Script is a product choice, and it should be exposed as one."
- **Accuracy:** on read speech (FLEURS, Common Voice) v6 looks strong in a competitor-run table, at 6.2% and 5.4% Hindi WER. On conversational Hindi, the two comparable sets both put Soniox (v5) behind Sarvam saaras:v4:
  - IndicVoices, independent: 19.42 vs 14.68.
  - Contact-centre calls, run by rival vendor Smallest: 15.82 vs 12.04.
- **Hinglish:** no benchmark exists for Soniox. Specific Labs' Hinglish benchmark did not test it.

### Cited Findings
**Support, language ID and code-switching** [Vendor]
- Hindi supported in real time and async; "All languages are available in both" (prior notes) — [Soniox supported languages](https://docs.soniox.com/stt/concepts/supported-languages)
- The Hindi page claims real-time Hindi over WebSocket, real-time diarization ("separates Hindi speakers in real time"), auto-detection of switches "within a sentence", and support for Hindi mixed with English. It says nothing on output script and gives no WER — [Soniox Hindi STT page](https://soniox.com/speech-to-text/hindi)
- Language settings are `language_hints` (e.g. `["hi","en"]`, a bias, not a restriction), `language_hints_strict` (a restriction) and `enable_language_identification` (per-token `language`) — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api); [Soniox language hints (prior notes)](https://docs.soniox.com/stt/concepts/language-hints)
- **Soniox code-switching wiki (updated 1 Jul 2026)** — [Soniox wiki: code-switching](https://soniox.com/wiki/code-switching-speech-recognition)
  - It uses "Main abhi office mein hoon, but I'll call you back" as its Hinglish example.
  - "Per-token identification keeps every word in the language it was actually spoken in."
  - On script: "A chat product may want Latin-script Hinglish because that is how people type it… Script is a product choice, and it should be exposed as one."
- **No script parameter:** the WebSocket config lists no script or transliteration field. It has `model`, `audio_format`, `sample_rate`, `num_channels`, `enable_speaker_diarization`, `language_hints`, `language_hints_strict`, `enable_language_identification`, `context`, the endpoint fields and `idle_timeout_ms` — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api)
- **Context biasing (prior notes):** a `context` object of up to 8,000 tokens with `terms`. A listed term is used "only when it fits the rest of the sentence". For mixed Hindi-English, "List each term in the language and script people will say it in." — [Soniox context docs](https://docs.soniox.com/stt/concepts/context)

**Accuracy numbers**

| Source (who ran it) | Data | Soniox | Sarvam / others |
|---|---|---|---|
| [Sthānika, Sep 2026](https://sthanika.ai/research/what-it-actually-said) [Indep.; prior notes] | IndicVoices Hindi (conversational, read and extempore) | async-v5 **19.42 WER / 10.37 CER** | **saaras:v4 14.68 / 7.43**; Deepgram nova-3 25.60 |
| [Smallest Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse) [rival vendor; prior notes] | Hindi contact-centre calls | v5 **15.82** | Saaras v4 **12.04**; Pulse 10.20; Deepgram 13.07 |
| same | FLEURS Hindi (streaming) | 5.54 | Sarvam 4.18; Sarvam code-switch 8.62 |
| [AssemblyAI benchmarks, runs 25 Aug–14 Nov 2026](https://www.assemblyai.com/benchmarks) [Competitor] | FLEURS Hindi (read speech) | **Realtime v6 6.2**; older Realtime 6.3 | Speechmatics 7.0; Scribe v3 Live 9.3; AssemblyAI 3.7 RT 11.9; Deepgram Nova-3 20.4 |
| same | Common Voice Hindi | **Realtime v6 5.4**; older Realtime 6.6 | Speechmatics Enhanced 3.9; AssemblyAI 3.7 RT 4.5; Scribe v3 Live 7.5 |
| same | English, Indian-accented | v6 **9.56%** WER | — |
| same | Code-switching, 5 European pairs (no Hindi pair) | v6 10.08% mean | Scribe v3 Live 8.32; AWS 9.13; AssemblyAI 6.67 |
| [Wispr Canto-2 post, 23 Nov 2026](https://wisprflow.ai/canto-2) [rival vendor; prior notes] | Wispr internal Hindi set | **v6 32.0** | Canto-2 11.8; Deepgram 16.9 |
| [Artificial Analysis, Jun 2026](https://artificialanalysis.ai/articles/new-streaming-speech-to-text-benchmark-aa-wer-streaming) [Indep.] | English streaming, AA-WER | 11.9% (worst of field) | Scribe v2 RT 3.64% |
| [Soniox benchmarks](https://soniox.com/benchmarks) [Vendor; prior notes] | English only, 1,000 smart-turn samples | `stt-rt-v6` 0.74% | AssemblyAI 0.89% |
| Soniox comparison pages [Vendor; prior notes] | "Hindi" | 7.4% (2025) or 1.25% (2026, looks templated) | — |

- **Specific Labs Hinglish benchmark (June 2026)** — [Specific Labs STT benchmark](https://www.withspecific.com/benchmarks/speech-to-text) [Indep.]
  - Data: real family calls with overlap and mid-sentence switching.
  - **Soniox is not included.**
  - Results: ElevenLabs Scribe v2 8.1, Deepgram Nova-3 19.3, Gemini 3.5 Flash 35.0, Sarvam **saarika:v2.5** (an old model) 63.6.
- **Neighbouring Indic language, streaming:** on Bangla, `stt-rt-v5` had the best streaming CER (7.4%) against Sarvam `saaras:v3-realtime` (9.0%). This is Bengali, not Hindi — [Riverborn Bangla benchmark](https://github.com/riverbornai/bangla-speech-to-text-benchmark/tree/main) [Indep.]
- **Search finding (snippet):** a Nov 2026 blog citing Bolna (a voice-agent vendor) recommends Sarvam saaras:v4 for regional accents and code-mixing, and Soniox `stt-rt-v5` for mid-sentence switching. It says no benchmark establishes a universal Hinglish winner — [CallMissed blog](https://www.callmissed.com/blog/stt-hinglish-compare-code-mixed-speech-apis)

### Inferences
- **Read vs conversational speech:** Soniox v6 is competitive on read Hindi, but on spontaneous conversational Hindi the evidence (v5) puts it about 3–5 WER points behind saaras:v4. Kirana counter speech is spontaneous, so there is no evidence-based reason to swap out Sarvam.
- **Expected script:** Devanagari for Hindi words. English and brand words may come out in Latin or Devanagari; this is untested. Galla's `romanize.py` and catalogue matching would have to absorb either. Context `terms` should list brand names in both scripts.
- **Short clips:** per-token language ID on single-token lines ("haan", "do", "bas") may assign `en` or `hi` unpredictably. Setting `language_hints: ["hi","en"]` or `language_hints_strict` is advisable (inference, untested).

### Gaps
- No Hinglish WER for any Soniox model.
- No v6 number on conversational Hindi.
- No first-party statement on whether English words in Hindi speech are emitted in Latin or Devanagari.
- No short-clip Hindi accuracy for Soniox.

---

## Q5. Independent evaluations of Soniox diarization accuracy (DER, speaker-attributed WER) against pyannoteAI, Deepgram, AssemblyAI, Speechmatics and ElevenLabs

### Takeaway
Every available Soniox diarization number is **English** and **competitor-run** (AssemblyAI, Gladia), apart from one 2025 academic snippet.

In real time, Soniox sits **near the bottom of the field**:
- **31.8% mean DER**, against 16.7% for AssemblyAI, 20.4% for Azure and 22.2% for Speechmatics.
- **AMI meetings 46.3%**, the worst in the table.
- v6 improves only slightly on CallHome and NOTSOFAR (18.35% / 32.89%).

No one has compared Soniox with pyannoteAI Live-1, and no Indian-language diarization evaluation of Soniox exists.

### Cited Findings
**AssemblyAI benchmarks, Table 15 (realtime; runs 20 Aug–15 Oct 2026; "Soniox Realtime", probably v5; default settings)** [Competitor] — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)

| System | DER mean | CALLHOME | AMI | DiPCo | NOTSOFAR | cpWER mean |
|---|---|---|---|---|---|---|
| AssemblyAI U-3.6 Pro RT | 16.68 | 13.74 | 18.79 | 22.10 | 12.09 | 30.92 |
| Azure RT | 20.43 | 20.21 | 18.00 | 24.30 | 19.19 | 40.95 |
| Speechmatics Enhanced RT | 22.16 | 14.58 | 19.96 | 28.37 | 25.74 | 37.14 |
| AWS Transcribe Streaming | 27.48 | 27.89 | 26.16 | 32.09 | 23.79 | 46.07 |
| **Soniox Realtime** | **31.77** | 19.83 | **46.27** | 27.23 | 33.76 | **42.78** (CALLHOME 17.20, AMI 55.47, DiPCo 39.56, NOTSOFAR 58.88) |
| Deepgram Nova-3 Multi | 32.05 | 30.44 | 31.82 | 39.93 | 26.03 | 52.41 |

- The page gives no v6 diarization row. ElevenLabs Scribe v3 Live is listed as "—" for diarization. Competitors "may do better tuned" — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)

**v6 live DER**
- Soniox Realtime v6: **CallHome 18.35%, NOTSOFAR 32.89%**. Comparison rows: AssemblyAI-STT-3.7-RT 10.46 / 6.30, ElevenLabs Scribe v3 Live 10.78 / 9.63, Speechmatics Enhanced RT 14.58 / 25.74, Deepgram Nova-3 30.46 / 26.37. The article describes the "standard" scoring as a 0.25 s collar with overlap not scored, but does not confirm that this table used it — [AssemblyAI blog, 19 Nov 2026](https://www.assemblyai.com/blog/top-speaker-diarization-libraries-and-apis) [Competitor]

**Gladia DIHARD III (batch; "data as of March 2026")** [Competitor] — [Gladia benchmarks](https://www.gladia.io/competitors/benchmarks)
- Results: Soniox **STT-async-preview-v1**, an old 2025 model, **37.8%** weighted DER, against pyannoteAI Community-1 23.0, Speechmatics 30.1, AWS 33.8, ElevenLabs Scribe-v1 39.5, AssemblyAI 43.9 and Deepgram 46.9.
- Restaurant subset (noisy, multi-talker): Soniox 67.4, pyannoteAI Community-1 49.9.
- These figures are stale for v6.

**Academic (snippet; 2025; Soniox version unknown)**
- African-accented English: Soniox 20.05% DER vs pyannote 21.30%. pyannote was better on medical conversations, and fine-tuning roughly halved pyannote's DER (to 10.65%) — [arXiv 2509.21554](https://arxiv.org/html/2509.21554v1)

**Indian languages and pyannoteAI**
- Indic DiarBench did not evaluate Soniox (prior notes) — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)
- pyannoteAI's streaming benchmark (27 Nov 2026) does not cover Soniox (prior notes).
- A Sep 2026 paper scores "five commercial diarize-then-identify cascades" on cross-meeting speaker identity. The abstract does not name them, so whether Soniox is included is unknown — [arXiv 2609.39344](https://arxiv.org/abs/2609.39344)

### Inferences
- On the closest analogue to Galla, single-mic multi-talker rooms (AMI, NOTSOFAR, DIHARD Restaurant), Soniox realtime is among the weakest diarizers measured, and v6 gains look small. None of these tests uses 0.5–2 s turns. Because collars and overlap exclusion favour long turns, a kirana counter is probably harder than any score shown.

### Gaps
- No independent, non-competitor DER for any Soniox v5 or v6 model.
- No Soniox vs pyannoteAI Live-1 or Precision-2 head-to-head.
- No short-utterance or Hindi diarization numbers.

---

## Q6. Pricing, free credits, card requirement, India availability, rate and concurrency limits, silence billing and minimum charges

### Takeaway
- **Pricing:** **$0.12/h real-time** and $0.10/h async, with diarization, language ID and formatting bundled.
- **Free credits:** officially, **free API credits for new signups ended on 27 Oct 2025**, and the Nov 2026 pricing page lists none. One third-party registry file (Aug 2026) claims "free credit is granted on signup; no credit card needed". It conflicts with Soniox's own statements and is unverified.
- **Billing:** prepaid balance (402 error when exhausted). **The full stream duration is billed, including silence.**
- **Limits:** 10 concurrent streams and 100 requests/min by default; 300 min per stream.
- **India region:** launched 31 Aug 2026, but on request only and prioritised for monthly-commitment customers.

### Cited Findings
**Prices** [Vendor] — [Soniox pricing](https://soniox.com/pricing)
- `stt-rt-v6` "$0.12/hr"; async "$0.10/hour".
- Token rates: real-time input audio $2.00 per 1M tokens, real-time input and output text $4.00 per 1M; async $1.50 and $3.50 per 1M.
- "Speaker diarization, language identification, and smart formatting are bundled into the hourly rate." Real-time is metered by "Duration of audio or streaming session".
- The page states no free tier, card requirement, minimum top-up or per-account concurrency limit.

**Free credits**
- **[Vendor] blog, 27 Oct 2025:** "We will no longer offer free credits going forward." New developers are pointed to pay-as-you-go. Existing accounts "that do not match known abuse patterns will retain their existing free credits." No exceptions are mentioned for startups, students or hackathons — [Soniox blog](https://soniox.com/blog/2025-10-27-free-credits-update-for-soniox-api)
- **[Indep.] perk directory:** "Soniox stopped granting the old API credits to new signups on October 27, 2025." — [StartupPerkList](https://startupperklist.com/offers/soniox/soniox-free-credits)
- **[Indep.] Stork review (snippet):** a review checked on 2 Nov 2026 found no free tier or credits on the pricing page — [Stork.ai Soniox review](https://www.stork.ai/en/soniox)
- **[Third party, conflicting] DADL registry file (dated 2026-08-23):** "free credit is granted on signup; no credit card needed to start". It gives no amount — [DunkelCloud dadl-registry soniox.dadl](https://raw.githubusercontent.com/DunkelCloud/dadl-registry/main/soniox.dadl)
- **Older claim:** a Sep 2025 HN comment cites "$200 free credits" on signup, before the policy change — [HN comment](https://news.ycombinator.com/item?id=45408160)
- **Consumer app only:** the Soniox App (consumer) is free to start, with weekly credits. This is not API credit (snippet) — [Soniox App pricing](https://soniox.com/soniox-app/pricing)

**Card, balance and minimums**
- 402 means "Organization balance exhausted. Please either add funds manually or enable autopay." — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api)
- A balance endpoint exposes prepaid balance and autopay threshold and amount; the threshold is null without a billing setup (snippet) — [Soniox get organization balance](https://soniox.com/docs/api-reference/organization/get_organization_balance)
- No documented card requirement or minimum top-up was found on any page fetched.

**Billing of silence and session time**
- "You are charged for the **full stream duration**, not just the audio processed." — [Soniox manual finalization](https://docs.soniox.com/stt/rt/manual-finalization); [Soniox connection keepalive](https://docs.soniox.com/stt/rt/connection-keepalive)
- [Indep.] Soniox real-time "bills for session time, including the wait for the final transcript after audio ends". This added about 40% on short clips, for an effective $0.17/h — [Riverborn Bangla benchmark](https://github.com/riverbornai/bangla-speech-to-text-benchmark/tree/main)

**Limits** [Vendor]
- Real-time WebSocket — [Soniox real-time limits & quotas](https://docs.soniox.com/stt/rt/limits-and-quotas)
  - **100 requests/min.**
  - **10 concurrent requests** (active streams); concurrent connections are a multiple of that.
  - **300 min per stream** ("fixed and cannot be increased").
  - Other limits can be raised on request in the Console.
  - A reconnect does not take an extra concurrency slot.
- 429 = "A usage or rate limit has been exceeded"; 408 = idle timeout; 413 = maximum session duration — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api)
- Third party: Soniox sends "NO Retry-After and NO rate-limit headers" — [DADL registry file](https://raw.githubusercontent.com/DunkelCloud/dadl-registry/main/soniox.dadl)

**India availability**
- "Soniox launches regional deployment in India" (31 Aug 2026), with in-country processing. It is "not yet generally available": on request via support@soniox.com with the organization UUID, prioritised for customers with a monthly-commitment capacity reservation, first-come first-served — [Soniox India region blog](https://soniox.com/blog/india-region)
- Regional hosts: US default `api.soniox.com` / `stt-rt.soniox.com`; EU `stt-rt.eu.soniox.com` (on request); Japan `stt-rt.jp.soniox.com` (snippet) — [Soniox data residency](https://soniox.com/docs/data-residency)
- No restriction on Indian signups to the global (US) region was found.

### Inferences
- **Free-only rule:** Soniox fails it on Soniox's own statements, unless the team already owns a pre-Oct-2025 Soniox account with retained credits, or a fresh console signup shows credit as the DADL file claims. That takes about 2 minutes to check at console.soniox.com and is the only way to settle the conflict.
- **If paid use were allowed:**
  - A 20-minute Galla session costs about $0.04 (silence included).
  - Ten hours of testing cost about $1.20.
  - Limits (10 streams, 100 connects/min) are ample for one counter.
- The India region is irrelevant for a hackathon account; traffic would go to the US.

### Gaps
- Minimum top-up amount, card requirement and accepted payment methods (including Indian cards or UPI) are not documented publicly.
- No minimum per-stream charge was found.

---

## Q7. API details for integration (audio formats, Python SDK, WebSocket protocol, sending faster than real time)

### Takeaway
- **Audio:** raw `pcm_s16le` at 16 kHz mono is supported, which matches Galla's mic.
- **Python SDK:** `soniox` v2.12.0 (23 Nov 2026), Python ≥3.10, sync and async clients for real-time STT.
- **Pacing:** audio **must be streamed at real-time pace**. Soniox says faster "does not make words appear sooner and can overwhelm buffers", and older docs say it may get the connection terminated.
- **Consequence:** Galla cannot push its finished VAD clips faster than real time. It must run one continuous parallel mic stream and match VAD line windows to token timestamps.

### Cited Findings
- **Endpoint and audio** — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api); [Soniox real-time transcription](https://docs.soniox.com/stt/rt/real-time-transcription)
  - Endpoint: `wss://stt-rt.soniox.com/transcribe-websocket` (prior notes).
  - `audio_format` is required. `sample_rate` and `num_channels` are "Required for raw audio formats".
  - Docs example: "raw PCM (16-bit, 16kHz, mono)" with `pcm_s16le`.
  - Up to 2,097,144 bytes of audio per message; 300 min per stream.
  - Send audio as binary frames; an empty frame ends the stream (snippet).
- **Pacing**
  - [Vendor wiki, updated 1 Jul 2026]: "Send frames at the rate the audio is captured, which is to say in real time… Faster does not make words appear sooner and can overwhelm buffers. Slower starves the recognizer and adds lag." Suggested chunk size is 20–100 ms — [Soniox wiki: streaming speech recognition](https://soniox.com/wiki/streaming-speech-recognition)
  - (snippet, older docs URLs): "Audio data must not be sent at a rate faster or slower than real-time." Elsewhere: "Small deviations are tolerated… but prolonged bursts or lags may result in disconnection." — [Soniox real-time API (older docs)](https://soniox.com/docs/speech-to-text/api-reference/real-time-api); [Soniox real-time transcription (older docs)](https://soniox.com/docs/stt/core-concepts/real-time-transcription)
  - The current WebSocket reference makes no statement on pacing — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api)
- **Idle and keepalive** — [Soniox connection keepalive](https://docs.soniox.com/stt/rt/connection-keepalive)
  - `idle_timeout_ms` is 3,000–20,000 (default 20,000); expiry gives a 408.
  - Send a keepalive or ping at least every 20 s when not sending audio; 5–10 s is common.
  - Audio, keepalive, finalize and ping messages all reset the timer.
- **Python SDK** — [PyPI soniox](https://pypi.org/project/soniox/); [Soniox real-time transcription](https://docs.soniox.com/stt/rt/real-time-transcription)
  - Package `soniox` 2.12.0, released 23 Nov 2026; Python 3.10–3.14.
  - Avoid Python **3.13.6**, which "hangs realtime STT/TTS" because of an `ssl` regression.
  - `SonioxClient` and `AsyncSonioxClient`; real-time STT via `client.realtime.stt.connect(config=RealtimeSTTConfig(...))`.
  - The API key is read from `SONIOX_API_KEY`.
- **Temporary keys and reconnect (prior notes):** temporary API keys for browsers support `max_session_duration_seconds`. `enable_reconnect` returns `reconnect_token` and `reconnect_url` and keeps speakers across a drop — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api); [Soniox stream reconnect](https://docs.soniox.com/stt/rt/stream-reconnect)

### Inferences
- **Docker fit:** a Python 3.11 or 3.12 Docker image works. This sidesteps the local Python 3.9 problem in project memory.
- **How Galla would wire it:**
  1. Stream the raw mic as continuous 16 kHz `pcm_s16le` in 20–100 ms chunks.
  2. For each Silero line [t0, t1], take a majority vote of `speaker` over tokens whose `start_ms`/`end_ms` overlap the window. Both clocks start at stream start.
- Per-line sessions are a bad idea: labels are session-scoped, and the 100 connects/min limit applies.

### Gaps
- The exact tolerance for faster-than-real-time bursts (e.g., catching up after a network stall) is not quantified.

---

## Q8. Developer reports and gotchas on Soniox diarization in practice

### Takeaway
No Reddit or HN threads on Soniox diarization were found. GitHub integrations from Sep to Nov 2026 report three things:
- **one speaker split into several "Speaker N" labels after pauses;**
- **labels swapping after an idle close and reopen;**
- integrations dropping the per-token `speaker` field.

Integrators respond by adding their own owner recognition, deferring labels until about 5 s of speech, or turning diarization off.

### Cited Findings
- **Sokuji PR #633 (14 Oct 2026):** Soniox diarization "sometimes takes one person for several and numbers them Speaker 1, Speaker 2". A switch was added to hide labels — [kizuna-ai-lab/sokuji PR #633](https://github.com/kizuna-ai-lab/sokuji/pull/633)
- **Anarlog PR #7822 (25–26 Sep 2026):**
  - A single headphone user kept "minting numbered speakers after pauses".
  - Fix: `enable_speaker_diarization: false` on isolated-mic streams.
  - Live labels follow the stream verdict while settled labels use recorded context, so "a missed verdict flip can leave a stretch numbered in the final transcript".
  - Words in about the first 10 s settled as "Speaker 1".
  - Source: [fastrepl/anarlog PR #7822](https://github.com/fastrepl/anarlog/pull/7822)
- **Omi PR #23533 (24–25 Oct 2026):**
  - "Short Soniox epochs produced consecutive Speaker 4–8 labels" in the app's own speaker registry.
  - A Soniox idle close and reopen "swaps provider labels between owner and guest".
  - Fix: no visible label until **5 s** of non-overlapping speech, and "Owner recognition never follows provider-number equality".
  - The PR claims no real-audio validation.
  - Source: [BasedHardware/omi PR #23533](https://github.com/BasedHardware/omi/pull/23533)
- **Integration bugs (snippet):**
  - SpekoAI's adapter sent `enable_speaker_diarization` but "dropped the speaker Soniox puts on every token".
  - OmniRoute did not pass client parameters, so diarization and `context` were unreachable. Calling Soniox directly returned two distinct speakers.
  - Sources: [SpekoAI gateway PR #185](https://github.com/SpekoAI/gateway/pull/185); [OmniRoute issue #12947](https://github.com/diegosouzapw/OmniRoute/issues/12947)
- **Integration pattern:** an audio-graph issue (27 Nov 2026) lists "Soniox token speakers" among provider inputs to normalise into revisable speaker spans — [Codeseys-Labs/audio-graph issue #181](https://github.com/Codeseys-Labs/audio-graph/issues/181)

### Inferences
- **Pause splitting:** this is exactly Galla's pattern. The shopkeeper speaks in short bursts separated by pauses over 20 minutes, so expect the shopkeeper to be split across several Soniox labels. Galla's CAM++ voiceprint would have to merge them, as it does now.
- **Idle timeout:** Galla must keep sending audio or keepalives through quiet periods (≤20 s idle). Otherwise an idle close and reopen resets or swaps labels.

### Gaps
- No public report of Soniox diarization on Hindi or noisy retail audio.
- No reports on short 0.5–2 s turns specifically.

---

## Q9. Fit for Galla: Soniox for speaker labels only (discarding its STT), or as a combined STT + diarization replacement for Sarvam + pyannote?

### Takeaway
**Labels only: not sensible.** Soniox's labels are anonymous and per-stream like pyannoteAI Live-1, with no enrollment. Its documented real-time attribution degrades under the early finalization Galla needs. Competitor-run English realtime DER puts it near the bottom (31.8% mean, 46% on AMI). It also costs money under a free-only rule, with official signup credits discontinued.

**Combined replacement: also not advisable now.**
- It would remove the Sarvam-to-pyannote alignment problem: one stream gives words with speakers.
- But the evidence on conversational Hindi has Soniox v5 about 3–5 WER points behind saaras:v4, with no Hinglish data and an undocumented output script.
- With 2 days left, swapping the known-good STT is a regression risk.

**Only worth trying if** a no-cost account turns out to be available. Then a one-hour A/B against pyannote Live-1 on recorded counter audio would be the test.

### Cited Findings
- **Anonymous labels, no enrollment:** [Soniox wiki](https://soniox.com/wiki/diarization-vs-speaker-identification); [Soniox speaker diarization](https://docs.soniox.com/stt/concepts/speaker-diarization)
- **Early finalization "significantly reduces diarization accuracy":** [Soniox manual finalization](https://docs.soniox.com/stt/rt/manual-finalization)
- **Realtime DER 31.77 mean, AMI 46.27 (competitor-run):** [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks). v6: CallHome 18.35, NOTSOFAR 32.89 — [AssemblyAI blog](https://www.assemblyai.com/blog/top-speaker-diarization-libraries-and-apis)
- **Free credits ended 27 Oct 2025:** [Soniox blog](https://soniox.com/blog/2025-10-27-free-credits-update-for-soniox-api). Conflicting third-party claim: [DADL registry](https://raw.githubusercontent.com/DunkelCloud/dadl-registry/main/soniox.dadl)
- **Hindi, conversational:** Soniox async-v5 19.42 vs saaras:v4 14.68 — [Sthānika](https://sthanika.ai/research/what-it-actually-said). Contact-centre calls: v5 15.82 vs Saaras v4 12.04 — [Smallest Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse)
- **Billing and pacing:** full stream duration is billed — [Soniox keepalive](https://docs.soniox.com/stt/rt/connection-keepalive). Audio must be paced in real time — [Soniox wiki: streaming](https://soniox.com/wiki/streaming-speech-recognition)
- **Pyannote Live-1 lag (about 0.4 s) and labels per stream:** from the task brief. No Soniox vs pyannoteAI Live-1 comparison exists (see Q5).

### Inferences
- **Labels-only design, if tested:**
  - Open one continuous `stt-rt-v6` stream with `enable_speaker_diarization: true`, `language_hints: ["hi","en"]` and endpoint detection **off**.
  - At each Silero line end, take a provisional majority `speaker` from non-final tokens in [t0, t1]. Revise it when finals arrive, typically a few hundred ms to about 2 s later.
  - Keep CAM++ as the authority for "shopkeeper", and use Soniox labels only to split customers.
  - Cost would be about $0.04 per 20-minute session for transcripts Galla throws away.
  - **Expected gain over pyannote Live-1: none demonstrated.**
- **Combined-replacement design, if tested:**
  - Send `finalize` about 200 ms after each Silero line end to get Hindi text plus speaker in well under 1 s (AA-style 0.06–0.08 s finals, plus US round-trip time).
  - Accept worse diarization, and A/B Hindi WER against saaras:v4 on 50–100 recorded counter lines.
  - This is the only way to know, since no Hinglish or short-clip data exists.
- **15-speaker cap:** over a 20-minute session with many customer changes, combined with pause-splitting, the cap could be exhausted. Galla may need to rotate streams, e.g. per 5–10 minutes, which resets labels and needs voiceprint re-linking.
- **Ranking for Galla's live speaker labels, given all notes:**
  - **Speechmatics**, the only realtime enrollment option (prior notes), is better on paper.
  - **pyannoteAI Live-1 + CAM++**, already integrated, is the pragmatic choice.
  - **Soniox** offers mainly the convenience of a single combined stream.

### Gaps
- No head-to-head of Soniox and pyannoteAI Live-1 on any audio, let alone Hindi kirana audio.
- Whether a fresh Soniox console signup currently shows any credit is unknown; it can only be checked by signing up.
