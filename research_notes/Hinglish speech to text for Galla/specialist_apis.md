# Specialist STT APIs for Live Hindi + English ("Hinglish") Per-Clip Transcription at a Kirana Counter

Research date: 28 Nov 2026. Scope: ElevenLabs Scribe (v2 batch, v2 Realtime, v3 Live), Deepgram Nova-3, AssemblyAI, Soniox, Speechmatics, Gladia, Groq Whisper, Wispr Flow (Canto-2), Rev.ai, plus other APIs that appear in 2026 Hindi benchmarks. Hindi and English only; Tamil is ignored.

This file updates two earlier project notes and does not repeat their diarization material: `research_notes/Live transcription API with diarization/global_streaming_apis.md` and `research_notes/Speaker voiceprint tool for Galla/hosted_apis.md`. Facts carried over from those notes are marked "(earlier notes)" and keep their original source links.

Galla's call pattern: one 0.5–10 s, 16 kHz mono WAV clip per spoken line, sent from Python in Docker. Accuracy matters most on Hindi number words, quantities, grocery brands and customer names.

How evidence is labelled:
- **Independent**: a benchmark run by a party that does not sell the system being scored.
- **Competitor-run**: a vendor scoring its rivals.
- **Vendor claim**: a vendor scoring itself.
- **(snippet)**: the fact came from a search-result summary rather than a fetched page.

## Q1. Independent Hindi and Hindi-English code-mixed accuracy evidence

### Takeaway
Among the APIs on the requested list, **ElevenLabs Scribe v2 has the best independent Hindi and Hinglish numbers**: 7.7% OIWER on Voice of India Hindi, and 8.1% WER on Specific Labs' Hinglish set against 19.3% for Deepgram Nova-3. The ranking below it is consistent across sources: Deepgram Nova-3 is mid-pack (13% on Voice of India), AssemblyAI is weak, and Whisper-large-v3 (what Galla uses on Groq) is at or near the bottom of every Hindi benchmark found. It also degrades sharply in noise.

The strongest Hindi systems overall are Indic specialists or hyperscalers rather than the listed specialists: Sarvam (5–6.2%), Gemini 3 Pro (6%) and Amazon Transcribe (6.8%) on Voice of India. **No independent Hindi number was found for Soniox, Speechmatics, Gladia or Wispr Canto-2.**

### Cited Findings
**Voice of India (arXiv 2604.19151), independent**
- Benchmark design:
  - Built from "unscripted telephonic conversations" in 15 Indian languages across 139 regional clusters.
  - 306,230 utterances (536 h) from 36,691 speakers.
  - Closed-source test set.
  - Accepted at Interspeech 2026. v1 was posted 21 Apr 2026 and v4 on 3 Jul 2026.

  [arXiv abstract](https://arxiv.org/abs/2604.19151)
- Hindi OIWER, Table 2(a) (OIWER is orthographically informed WER, scored against a lattice of valid spellings):

  | System | Hindi OIWER (%) |
  |---|---|
  | Sarvam Audio | 5 |
  | Gemini 3 Pro | 6 |
  | Saarika 2.5 | 6.2 |
  | Amazon Transcribe | 6.8 |
  | **ElevenLabs Scribe v2** | **7.7** |
  | AI4Bharat IndicConformer (open) | 8.2 |
  | Gemini 3 Flash | 8.3 |
  | Microsoft STT | 11.4 |
  | **Deepgram Nova 3** | **13** |
  | OmniASR LLM 7B | 13.7 |
  | OmniASR LLM 1B | 14.9 |
  | **AssemblyAI Universal** | **19.3** |
  | GPT-4o Mini Transcribe | 19.6 |
  | GPT-4o Transcribe | 33.9 |

  Not evaluated: Soniox, Speechmatics, Gladia, Groq/Whisper and Google Cloud STT. [Voice of India full text v4](https://arxiv.org/html/2604.19151v4)
- Scoring details:
  - Spelling variants and native-script renderings of English words are accepted through the lattice.
  - Named entities and segmentation variants (e.g. "login" vs "log in") are treated as atomic units.
  - Some Tier III languages show WER above 100%. The authors attribute this to "failed language detection and hallucinations". AssemblyAI exceeds 100 WER on several languages.

  [Voice of India v4](https://arxiv.org/html/2604.19151v4)

**Vaani Benchmark V1.0 (arXiv 2606.21408), independent**
- Benchmark design: spontaneous Hindi speech prompted by images, recorded in real-world acoustics across 102 districts, with three references per clip. v2 was posted 18 Sep 2026 — [arXiv abstract](https://arxiv.org/abs/2606.21408)
- Hindi WER, Table 1. "Single ref" is Approach 1; "3-ref" is Approach 3, which scores against all three references:

  | System | Single ref (%) | 3-ref (%) |
  |---|---|---|
  | Gemini-3.1-Pro | 19.0 | 12.3 |
  | Sarvam Saaras v3 | 19.5 | 13.1 |
  | IndicConformer-600m | 20.0 | 13.1 |
  | Gemini-3.5-Flash | 22.0 | 15.3 |
  | Google Chirp 3 | 22.5 | 15.6 |
  | Shrutam-HindiASR-1.0 | 24.5 | 18.1 |
  | Gemma4-E2B-IT | 26.2 | 19.4 |
  | Azure Speech | 26.6 | 18.7 |
  | OmniASR_LLM_1B | 32.2 | 25.6 |
  | **Whisper-large-v3** | **32.8** | **26.4** (last place) |

  [Vaani v2 full text](https://arxiv.org/html/2606.21408v2)
- Code-switched English tokens:
  - All systems do worse on code-switched English tokens than on Hindi tokens.
  - The penalty ranges from +2.6 points (Chirp 3: 10.2% → 12.8% substitution) to +15.6 points (Shrutam: 12.8% → 28.3%).
  - Hypotheses were not script-converted; matching used whichever Latin or Devanagari form the reference had.

  [Vaani v2](https://arxiv.org/html/2606.21408v2)
- Noise:
  - From SNR above 25 dB to below 5 dB, **Whisper-large-v3 degrades by 34.1 WER points**, versus 3.7 points for IndicConformer.
  - Background speech is the hardest condition, and Whisper-large-v3 is "substantially higher" there.

  [Vaani v2](https://arxiv.org/html/2606.21408v2)

**Specific Labs "bench-1", June 2026: Hinglish, independent-looking**
- Specific sells data and evaluation services and discloses no STT product or vendor affiliation.
- Dataset: natural family phone calls in a "small public sample", with merged overlapping speech at 16 kHz mono. References keep "Hindi in Devanagari, English in Latin". WER via jiwer after NFKC, casefold and punctuation stripping, averaged over 5 runs.
- Hinglish WER (%):

  | Model | Hinglish WER (%) |
  |---|---|
  | **ElevenLabs Scribe v2** | **8.1** |
  | **Deepgram Nova-3** | **19.3** |
  | Gemini 3.5 Flash | 35.0 |
  | gpt-4o-transcribe-diarize | 44.8 |
  | MAI-Transcribe-1.5 | 52.3 |
  | Gemini 3.1 Pro preview | 52.6 |
  | **AssemblyAI** (Universal-2 fallback for Hindi) | **53.3** |
  | gpt-4o-mini-transcribe | 63.0 |
  | Sarvam saarika:v2.5 (old model) | 63.6 |
  | **Groq Whisper large-v3** | **75.7** |
  | gpt-4o-transcribe | 91.3 |
  | whisper-1 | 94.5 |
  | Cartesia ink-whisper | 108.4 |
  | Voxtral Small 24B | 182.3 |
  | Nemotron 3 Nano Omni | 678.7 |

- The page notes that part of the Whisper-family gap is "script convention rather than misrecognition". Soniox, Speechmatics and Gladia were not tested.

  [Specific Labs STT benchmark](https://www.withspecific.com/benchmarks/speech-to-text)

**HF Open ASR Leaderboard, Hindi (Monsoon hi-IN), independent**
- Hindi is the leaderboard's first Global South language.
- Monsoon hi-IN size: public split 1.33 h, private split 4.47 h with 1,571 speakers. References are spelling lattices scored with OIWER, and numerals are written as words.
- The blog text gives no per-model Hindi numbers; they live in the leaderboard Space.

  [HF blog source](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md); [leaderboard](https://huggingface.co/spaces/hf-audio/open_asr_leaderboard)

**Wispr Canto-2 post, 23 Nov 2026: competitor-run and vendor claim**
- Internal Hindi benchmark (Table 2) error rates:

  | Model | Hindi error (%) |
  |---|---|
  | **Canto-2** | **11.8** |
  | Canto-1 | 14.2 |
  | **Deepgram Nova-3** | **16.9** |
  | GPT Transcribe | 23.3 |
  | Meta Muse | 28.1 |
  | **AssemblyAI** | **31.9** |
  | **Soniox v6** | **32.0** |
  | Gemini 3.5 Live | 32.5 |

- On Monsoon (Open ASR Leaderboard), Canto-2 scores 7.01%, best among multilingual models, beaten only by FonadaLabs Kapture V3, which is Indian-languages-only. ElevenLabs Scribe v2 ranks below it, but no number is given.

  [Wispr Canto-2](https://wisprflow.ai/canto-2)

**Other vendor and competitor claims, carried over from earlier notes**
- Soniox self-comparisons: Hindi 7.4% for Soniox vs 25.2% for Deepgram and 20.6% for AssemblyAI. 2026 pages show 3.16% for ElevenLabs Scribe v2 Realtime (Hindi) and an implausible 1.25% for Soniox — [Soniox vs Deepgram Hindi](https://soniox.com/compare/soniox-vs-deepgram/hindi); [Soniox vs ElevenLabs Hindi](https://soniox.com/compare-stt/soniox-vs-elevenlabs/hindi)
- ElevenLabs puts Hindi in its "High Accuracy (>5% to ≤10% WER)" tier for Scribe v2 (vendor) — [ElevenLabs STT capabilities](https://elevenlabs.io/docs/capabilities/speech-to-text). It claims Scribe v3 Live has 36% lower Hindi semantic WER than v2 Realtime (vendor, earlier notes) — [ElevenLabs Scribe v3 blog](https://elevenlabs.io/blog/scribe-v3)
- AssemblyAI lists Hindi in Universal-2's "Good accuracy (>10% to ≤25% WER)" tier (vendor) — [AssemblyAI supported languages](https://www.assemblyai.com/docs/getting-started/supported-languages)
- Soket AI / TensorStudio (vendor-run): Deepgram Nova 2 15.74, Sarvam Saarika 2.5 56.84, ElevenLabs Scribe **v1** 71.27. The models are outdated and the data is unreleased (snippet) — [TensorStudio eval](https://docs.tensorstudio.ai/dhrith/evaluation-and-benchmarking)
- CallMissed's Nov 2026 Hinglish comparison is vendor-authored (CallMissed sells STT). It gives no WER numbers and says no source "establish[es] a Hinglish-specific, independently verified advantage" — [CallMissed blog](https://www.callmissed.com/blog/stt-hinglish-compare-code-mixed-speech-apis)

**Artificial Analysis**
- The STT leaderboard has no Hindi split. AA-WER is built from AA-AgentTalk, VoxPopuli-Cleaned and Earnings22-Cleaned, so it is not Hindi evidence — [AA non-streaming leaderboard](https://artificialanalysis.ai/speech-to-text/non-streaming); [AA methodology](https://artificialanalysis.ai/speech-to-text/methodology)

**Sthanika**
- No benchmark by this name could be found. The nearest public Hindi code-mixed set found is AI4Bharat's LAHAJA: 12.5 h, 132 speakers, with code-mixed content (snippet) — [LAHAJA arXiv 2408.11440](https://arxiv.org/html/2408.11440v1)

### Inferences
- Galla's Whisper-large-v3 errors ("do"→"doo", "doodh"→"dood/doob") are what the literature predicts. Whisper-large-v3 is last on Vaani, near last on Specific Labs' Hinglish set, and the noise-fragile outlier in Vaani's SNR analysis. Switching provider is likely to help more than prompt tuning.
- On independent data, the evidence-backed order for the listed specialist APIs is: **ElevenLabs Scribe v2 > Deepgram Nova-3 > AssemblyAI > Groq Whisper.**
  - Soniox, Speechmatics and Gladia are unranked.
  - Soniox v6's only third-party Hindi number, 32.0% on Wispr's internal set, comes from a competitor and conflicts with Soniox's own claims.
- Voice of India is telephone speech and Vaani is far-field-ish spontaneous speech. Both are closer to a noisy shop than read-speech sets, but neither has kirana vocabulary or 0.5–3 s clips.
- **Amazon Transcribe at 6.8%** and **Sarvam** at 5–6.2% beat every listed specialist on Voice of India. They deserve a test if another researcher covers Indic or hyperscaler APIs. AWS free credits need a card account (earlier notes).

### Gaps
- No per-model Hindi numbers from the Open ASR Leaderboard's Monsoon split were retrieved; the Space was not fetched.
- No benchmark reports accuracy on Hindi number words, quantities or brand names specifically.
- No independent Hindi or Hinglish numbers were found for Soniox v6, Speechmatics (Enhanced or Melia), Gladia Solaria-1, ElevenLabs Scribe v3 or v3 Live, AssemblyAI-STT-3.7, Groq whisper-large-v3-turbo, or Canto-2.
- Specific Labs' sample size is unstated ("small"), which limits confidence.

## Q2. Output script: Devanagari, romanized, or mixed; do English words stay in Latin?

### Takeaway
Only ElevenLabs documents the behaviour Galla wants. Scribe v2 claims to keep Hindi in Devanagari and English words in Latin script, regardless of the `language_code` sent (vendor claim, Apr 2026). Deepgram offers romanized Hindi (`hi-Latn`) only on old Base and legacy Nova models, not Nova-3. No other provider documents its Hindi script behaviour, so Galla's parser should accept both Devanagari and Latin input and normalize.

### Cited Findings
- ElevenLabs, 2 Apr 2026 (vendor claim):
  - "Scribe v2 transcribes English words in English, regardless of the surrounding language."
  - "Whether you pass English, Hindi, or no language code at all, English words remain in Latin script."
  - The same applies to Telugu and Kannada mixed with English.

  [ElevenLabs: Scribe v2 just got an upgrade](https://elevenlabs.io/blog/scribe-v2-just-got-an-upgrade)
- ElevenLabs docs: "Scribe does not translate." v3 Live's multilingual mode transcribes "each language in its own script" — [ElevenLabs STT capabilities](https://elevenlabs.io/docs/capabilities/speech-to-text)
- Deepgram:
  - Nova-3 lists Hindi `hi` as both a monolingual and a multilingual code.
  - `hi-Latn` (romanized) is listed only for `base` and legacy `nova`.
  - Nova-2's `multi` is Spanish + English only.
  - `flux-general-multi` includes Hindi.

  [Deepgram models & languages](https://developers.deepgram.com/docs/models-languages-overview)
- Deepgram's Hindi page does not state the output script — [Deepgram Hindi](https://deepgram.com/product/speech-to-text/hindi)
- Soniox guidance for mixed speech "like Hindi and English": "List each term in the language and script people will say it in." Output script is not documented — [Soniox context docs](https://docs.soniox.com/stt/concepts/context)
- Speechmatics `sounds_like` "only works with the main script for that language". Hindi output script is not documented — [Speechmatics custom dictionary](https://docs.speechmatics.com/speech-to-text/features/custom-dictionary)
- Wispr's Canto-2 post names the "file" vs "फ़ाइल" choice as a core Hinglish difficulty but does not say which script Canto-2 emits — [Wispr Canto-2](https://wisprflow.ai/canto-2)
- Monsoon and HF:
  - "English-origin words have no settled Devanagari spelling"; "a single phrase can have ten or more valid written forms".
  - Flattening lattices to one reference raised every system's error and reversed some rankings.

  [HF Open ASR Global South blog](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md)
- Specific Labs attributes part of Whisper's Hinglish gap to "script convention rather than misrecognition" — [Specific Labs](https://www.withspecific.com/benchmarks/speech-to-text)

### Inferences
- Expect Devanagari Hindi from ElevenLabs, Deepgram Nova-3 `hi`, AssemblyAI, Soniox, Speechmatics and Gladia. Brand names ("Maggi", "UPI", "packet") may come back in Latin (ElevenLabs) or transliterated into Devanagari (others). Galla's untracked `romanize.py` direction is the right shape. It should match brand keyterms in both scripts.
- Whisper on Groq often romanizes or translates Hindi unpredictably unless `language=hi` is set. Its 75.7% Hinglish WER on Specific Labs is partly a script artifact (see above).

### Gaps
- No provider documents whether Hindi numerals come back as digits ("2") or words ("दो"/"do"). This matters for "do doodh packet" and needs a live test.
- No first-party statement on Hindi output script was found for Deepgram Nova-3, AssemblyAI, Soniox, Speechmatics, Gladia or Canto-2.

## Q3. Keyword / keyterm biasing support, and whether it works for Hindi

### Takeaway
Every listed provider except Groq has a dedicated term list, which is safer than Whisper's free-text `prompt`:
- ElevenLabs keyterms
- Deepgram `keyterm` (Nova-3, monolingual and multilingual)
- AssemblyAI `keyterms_prompt`
- Soniox `context.terms`
- Speechmatics `additional_vocab`
- Gladia custom vocabulary

No provider explicitly confirms that biasing works for Hindi, so it must be tested. Soniox's docs are the only ones that describe a guard against inserting listed terms when they don't fit. AssemblyAI's docs explicitly warn that long lists cause "overcorrections and hallucinations", the same failure Galla saw with Groq.

### Cited Findings
- **ElevenLabs:**
  - Batch allows "up to 1000 keyterms (50 characters each)".
  - Realtime allows "up to 100 keyterms and 1000 characters in total".
  - v3 Live has a keyterm library of up to 10,000 terms.
  - Hindi support is not stated.

  [ElevenLabs STT capabilities](https://elevenlabs.io/docs/capabilities/speech-to-text)
- **ElevenLabs keyterm pricing and billing:** keyterm prompting is a $0.05/h surcharge — [ElevenLabs API pricing](https://elevenlabs.io/pricing/api). "Requests with more than 100 keyterms have a minimum billable unit of 20 seconds" — [ElevenLabs Scribe v2 upgrade](https://elevenlabs.io/blog/scribe-v2-just-got-an-upgrade)
- **Deepgram:**
  - Keyterm prompting is "available for both monolingual and multilingual transcription using the Nova-3 Models" and Flux.
  - It is limited to 500 tokens per request, with advice to "focus on the most important 20-50 terms".
  - Weights, commas and the like silently boost nothing.
  - Streaming keyterms can be updated mid-stream via `Configure`.
  - Hindi is not named.

  [Deepgram keyterm docs](https://developers.deepgram.com/docs/keyterm)
- **AssemblyAI pre-recorded:** `keyterms_prompt` takes "up to 1,000 words or phrases (maximum 6 words per phrase)". `prompt` is for context only ("Formatting and behavioral instructions are ignored"), and term lists should not be packed into it. Neither the model nor language support is stated — [AssemblyAI keyterms](https://www.assemblyai.com/docs/pre-recorded-audio/keyterms-prompting)
- **AssemblyAI streaming:**
  - Maximum 100 keyterms, each 50 characters or less.
  - "Large numbers of keyterms, or common terms … can cause overcorrections and hallucinations."
  - The docs advise starting with no keyterms and adding only terms the model consistently gets wrong.
  - Languages are not stated.

  [AssemblyAI streaming keyterms](https://www.assemblyai.com/docs/streaming/keyterms-prompting)
- **Soniox:**
  - The `context` object holds `general` key-value pairs, free `text`, and `terms`, up to 8,000 tokens (about 10,000 characters).
  - "The model uses one of your terms only when it fits the rest of the sentence."
  - Numbers, prices and common words should be left out of `terms`.
  - Terms should be listed in the script people speak them in.

  [Soniox context docs](https://docs.soniox.com/stt/concepts/context)
- **Speechmatics:**
  - `additional_vocab` is recommended at ≤1,000 entries, with a hard limit of 20,000.
  - Entries over 6 words are dropped.
  - Available in Batch, Realtime and Agent STT.
  - `sounds_like` "only works with the main script for that language".

  [Speechmatics custom dictionary](https://docs.speechmatics.com/speech-to-text/features/custom-dictionary)
- **Gladia:** custom vocabulary works by phonetic matching *after* transcription. Both the output words and the vocabulary entries are converted to phonemes and compared. Hindi support is not confirmed (snippet) — [Gladia custom vocabulary docs](https://docs.gladia.io/chapters/audio-intelligence/custom-vocabulary)
- **Groq Whisper:** `prompt` is limited to 224 tokens and "guides style and spelling". There is no keyterm feature — [Groq speech-to-text docs](https://console.groq.com/docs/speech-to-text)
- **Wispr Canto-2:**
  - Personal dictionaries are trained with an "Attention Shaping" reward that balances using context against inserting unspoken terms.
  - Recall on difficult terms is 69% (vs 41% for Canto-1) "at a similar false-flip rate".
  - Recall drops as the dictionary grows: with 1,000 entries, 54.4% of hard terms and 91.7% of easy terms; with 2,000 entries, 46.1% and 87.1%.

  [Wispr Canto-2](https://wisprflow.ai/canto-2)

### Inferences
- For Galla, keep biasing lists short: the 20–50 highest-value brand and customer-name terms, in the script the provider emits. Leave out common Hindi words and number words. Soniox and Deepgram docs, and the Groq experience, all suggest listing numbers or common words does more harm than good.
- Keep ElevenLabs keyterms at ≤100 per request. Above 100, each 0.5–10 s clip would be billed as at least 20 s, inflating free-tier consumption by roughly 2–40×.
- Post-recognition phonetic matching (Gladia's approach) can also be done client-side in Galla against the catalog. This avoids prompt-induced hallucination entirely.

### Gaps
- No provider explicitly documents keyterm effectiveness for Hindi or Devanagari terms. A live A/B on 20–30 recorded counter clips is needed.
- How ElevenLabs' $0.05/h keyterm surcharge is charged against Free-plan hours is not documented.

## Q4. API shape, latency for 1–5 s clips, and minimum billed duration

### Takeaway
All listed providers except Wispr offer a per-clip REST call, and all but Rev.ai (no Hindi streaming) offer streaming. Speed factors are high enough that model compute on a 3 s clip is tens of milliseconds, so network and queueing dominate. No provider publishes per-request latency for short clips.

The billing floor is the decisive difference:
- **Groq bills a minimum of 10 s per request**, so a 2 s clip costs 10 s of quota.
- ElevenLabs bills per second with no minimum, unless more than 100 keyterms are sent.
- Rev.ai streaming has a 15 s minimum (earlier notes).

### Cited Findings
- **Groq:**
  - "Minimum billed length: 10 seconds per request." The minimum file length is 0.01 s, and audio is downsampled to 16 kHz mono.
  - whisper-large-v3 runs at speed factor 189 ($0.111/h, vendor WER 10.3%).
  - whisper-large-v3-turbo runs at speed factor 216 ($0.04/h, vendor WER 12%).
  - `verbose_json` exposes `avg_logprob`, `no_speech_prob` and `compression_ratio`.

  [Groq speech-to-text docs](https://console.groq.com/docs/speech-to-text)
- **ElevenLabs:**
  - "Billing is per second with no minimum."
  - Scribe v2 batch costs $0.20/h; v2 Realtime and v3 Live cost $0.22/h.

  [ElevenLabs API pricing](https://elevenlabs.io/pricing/api)

  Scribe v2 Realtime's median time to committed transcript is about 150 ms excluding network (earlier notes) — [ElevenLabs models](https://elevenlabs.io/docs/overview/models)
- **Artificial Analysis non-streaming speed factors** (median of the last 7 days, English-centric):

  | Model | Speed factor |
  |---|---|
  | Deepgram Nova-3 | 698 |
  | Groq Whisper v3 Turbo | 414 |
  | Speechmatics Melia | 208 |
  | AssemblyAI-STT-3.7 | 109 |
  | Universal-3.5 Pro | 104 |
  | Speechmatics Standard | 101 |
  | ElevenLabs Scribe v2 | 100.5 |
  | Gladia Solaria-1 | 94 |
  | Gladia Solaria-3 | 92 |
  | Speechmatics Enhanced | 71 |
  | Soniox v5 Async | 68 |
  | ElevenLabs Scribe v3 | 56 |

  [AA non-streaming leaderboard](https://artificialanalysis.ai/speech-to-text/non-streaming)
- **Deepgram:** the Hindi page claims "real-time Hindi speech-to-text in under 300 ms" (vendor) — [Deepgram Hindi](https://deepgram.com/product/speech-to-text/hindi). For `language=multi`, `endpointing=100` is recommended — [Deepgram multilingual docs](https://developers.deepgram.com/docs/multilingual-code-switching)
- **Wispr Flow API:** POST of a "base64 string of … 16kHz PCM wav". Gated by approval: "Flow API is only available by exclusive access", contact enterprise@wisprflow.ai. No latency figures — [Wispr API quickstart](https://api-docs.wisprflow.ai/quickstart.md)
- **Rev.ai:** streaming languages exclude Hindi. Streaming has a 15 s minimum billing per stream and 10 concurrent streams (earlier notes) — [Rev.ai streaming](https://docs.rev.ai/api/streaming/requests/). The async API supports Hindi per Rev's support list (snippet) — [Rev support: available languages](https://support.rev.com/hc/en-us/articles/19550919738893); [Rev.ai FAQ](https://docs.rev.ai/faq)
- **AssemblyAI:** streaming is billed on session time, not audio time (earlier notes) — [AssemblyAI pricing](https://www.assemblyai.com/pricing)

### Inferences
- **Groq quota under the 10 s floor** (assuming quota counts billed seconds, which is unverified):
  - Galla's 0.5–10 s clips burn 10 s each against ASH and ASD.
  - 7,200 ASH works out to about 720 clips per hour, and 28,800 ASD to about 2,880 per day. The 2,000 RPD cap binds first.
  - That is enough for a demo, but tight for a day of testing.
- **Per-clip REST fits Galla's diarize-then-send design best** for ElevenLabs Scribe v2 batch, Deepgram Nova-3 pre-recorded and Groq. Streaming per clip adds WebSocket setup overhead, and Rev.ai and AssemblyAI streaming bill on session time.
- Realistic end-to-end latency for a 1–5 s clip to a US or EU endpoint from India is probably dominated by an RTT of about 200–400 ms plus upload. This is unmeasured and should be timed in Docker on the demo network.

### Gaps
- No provider publishes per-request p50/p95 latency for 1–5 s clips via REST, and no Indian-region endpoint was confirmed for ElevenLabs, Deepgram, AssemblyAI, Soniox or Gladia.
- Minimum billed duration per request was not found for Deepgram pre-recorded, AssemblyAI pre-recorded, Speechmatics batch, Gladia or Soniox.
- Speechmatics batch is job-based (submit, then poll). Its turnaround for a 3 s file was not found.

## Q5. Free tier as of Nov 2026: credits, expiry, limits, card, commercial use

### Takeaway
Usable free options for a 30 Nov demo:

| Provider | Free amount | Card? | Notable limit |
|---|---|---|---|
| Deepgram | $200, no expiry | No | — |
| Speechmatics | $100, 12 months | No | 2 concurrent realtime sessions |
| AssemblyAI | $50 | No | — |
| Gladia | €50, 1 year | Not stated | Training opt-in by default |
| ElevenLabs Free | About 4.5–5 h batch and 2.5–4.5 h realtime per month | Not stated | Non-commercial, attribution required |
| Groq | 20 RPM, 2K RPD, 7.2K audio-s/h | Not stated | Docs attribute these limits to the Developer plan |

Excluded:
- **Soniox:** no free API credits since 27 Oct 2025.
- **Wispr:** invite-only.
- **Rev.ai:** free allowance not retrieved.

### Cited Findings
- **ElevenLabs** (two internal conflicts on the pricing page):
  - Free batch hours: the FAQ says "4.5 hours of Scribe batch, and 2.5 hours of realtime", while the table's first row shows 5 h batch.
  - Free realtime hours: 2.5 h in the FAQ vs "4 hours 30 minutes" for v3 Live in the table.
  - Card requirement and Free concurrency are not stated on that page.

  [ElevenLabs API pricing](https://elevenlabs.io/pricing/api)

  Free realtime concurrency is 6 (earlier notes) — [ElevenLabs models](https://elevenlabs.io/docs/overview/models). The Free plan "does not include a commercial license" (earlier notes) — [ElevenLabs help](https://help.elevenlabs.io/hc/en-us/articles/13313564601361)
- **Deepgram:** $200 credit, "No credit card is required to start", credits do not expire. Nova-3 streaming costs $0.0048/min mono and $0.0058/min multi (promo). PAYG allows 150 concurrent streams (earlier notes) — [Deepgram pricing](https://deepgram.com/pricing)
- **AssemblyAI:** $50 with no card; free streaming is capped at 5 new streams per minute (earlier notes) — [AssemblyAI pricing](https://www.assemblyai.com/pricing)
- **Speechmatics:** $100 credit valid 12 months, "No card required", 2 concurrent realtime sessions on Free. Conflicts with an "eight hours of free transcription every month" line on a language page (earlier notes) — [Speechmatics pricing](https://www.speechmatics.com/pricing)
- **Soniox:** "We will no longer offer free credits going forward" (27 Oct 2025). Pricing is $0.12/h realtime and $0.10/h async (earlier notes) — [Soniox blog](https://soniox.com/blog/2025-10-27-free-credits-update-for-soniox-api); [Soniox pricing](https://soniox.com/pricing)
- **Gladia:**
  - "New accounts get 50€ in free credits, valid for one year", roughly 185 async hours on Solaria-1 or 73 realtime hours.
  - Concurrency: 25 async, 30 realtime; 429 above the limit.
  - Data is opted in to training by default, with a free opt-out.
  - Solaria-3 covers only "5 languages"; Solaria-1 covers "100+".

  [Gladia pricing](https://www.gladia.io/pricing)

  Solaria-1 covers Hindi per Gladia marketing (snippet) — [Gladia blog](https://www.gladia.io/blog/code-switching-language-coverage-limitations)
- **Groq:**
  - The docs table gives whisper-large-v3 and -turbo 20 RPM, 2K RPD, 7.2K ASH and 28.8K ASD, labelled "base limits for the Developer plan".
  - The exact limits for a given org appear at console.groq.com/settings/limits.
  - Free file size is capped at 25 MB.

  [Groq rate limits](https://console.groq.com/docs/rate-limits); [Groq speech-to-text](https://console.groq.com/docs/speech-to-text)

  Third-party pages list the same numbers as free-tier limits (secondary; one says "per minute", which conflicts) — [dev.to comparison](https://dev.to/build996/free-whisper-api-groq-deepgram-assemblyai-compared-562m); [Developers Digest](https://www.developersdigest.tech/rate-limits/groq)
- **Wispr Flow API:** access by exclusive approval only. Pricing and free tier are not published — [Wispr API quickstart](https://api-docs.wisprflow.ai/quickstart.md). A third-party claim that a $12/month plan unlocks API access conflicts with the official docs (snippet) — [zackproser blog](https://zackproser.com/blog/wisprflow-for-developers-ai)
- **Rev.ai:** async covers 58+ languages and streaming 9+. The free credit amount was not found — [Rev.ai FAQ](https://docs.rev.ai/faq)

### Inferences
- **ElevenLabs free hours in clip terms:** 4.5 h of batch is about 5,400 three-second clips per month, ample for a hackathon. The limits are the non-commercial licence and the conflicting hour figures; check the dashboard.
- **Deepgram's $200 with no card** is the most generous no-friction fallback. Speechmatics' $100 is second, but Hindi accuracy for Speechmatics is unbenchmarked.
- Any vendor whose signup needs a card, manual approval (Wispr) or paid top-up (Soniox) is a schedule risk with two days left.

### Gaps
- Not confirmed:
  - Whether ElevenLabs Free needs a card.
  - Whether ElevenLabs Free batch has a per-minute request cap.
  - Groq's actual free-plan limits and whether it needs a card.
  - Rev.ai's signup credit.
  - Gladia's card requirement.
- Commercial-use terms on free credits were found only for ElevenLabs (non-commercial). Deepgram, AssemblyAI, Speechmatics, Gladia and Groq terms were not fetched.

## Q6. Hallucination on noise/silence and on very short clips

### Takeaway
Whisper-large-v3 is documented to hallucinate on almost all pure non-speech audio: about 87–100% of non-speech clips in two 2025–26 studies. This explains Galla's "prompt words heard in noise" symptom. Prompting makes it worse by giving the decoder plausible tokens to emit.

No commercial specialist publishes non-speech hallucination rates for Hindi:
- AssemblyAI's only silence-hallucination fix (Oct 2026) is English multichannel only.
- AssemblyAI warns that keyterm lists themselves can cause hallucinations.
- Soniox and Wispr describe guards against inserting listed terms.

The practical defence is client-side: gate clips with VAD or a speech-probability check before sending, and drop outputs that look like hallucinations.

### Cited Findings
- **Barański et al. (arXiv 2501.11378):** ran Whisper on about 301k non-speech files, where any output counts as a hallucination. They built a "Bag of Hallucinations" of frequent outputs and studied `hallucination_silence_threshold` and beam size — [arXiv 2501.11378](https://arxiv.org/html/2501.11378v1)
- **Calm-Whisper (arXiv 2505.12969):** Whisper-large-v3 showed a "nearly 100%" hallucination rate on UrbanSound8K non-speech clips. Fine-tuning cut non-speech hallucination by more than 80% (snippet) — [arXiv 2505.12969](https://arxiv.org/html/2505.12969v1)
- **SAE steering (arXiv 2606.07473):** Whisper large-v3's non-speech hallucination rate fell from 86.88% to 27.33% (snippet) — [arXiv 2606.07473](https://arxiv.org/pdf/2606.07473v1)
- **Groq:** `no_speech_prob` near 1 suggests silence, and `avg_logprob` ≤ about -0.5 or an unusual `compression_ratio` flags problems. The docs recommend setting acceptable ranges and flagging outliers — [Groq speech-to-text](https://console.groq.com/docs/speech-to-text)
- **AssemblyAI:**
  - 16 Oct 2026 changelog: "Voice-activity-based silence trimming is now enabled for all English multichannel transcription" to reduce hallucinations on silent audio. English only — [AssemblyAI changelog](https://assemblyai.com/changelog)
  - Streaming docs: large or common keyterm lists "can cause overcorrections and hallucinations" — [AssemblyAI streaming keyterms](https://www.assemblyai.com/docs/streaming/keyterms-prompting)
- **Voice of India:** Tier III blow-ups (WER above 100%) are attributed to "failed language detection and hallucinations" — [Voice of India v4](https://arxiv.org/html/2604.19151v4)
- **Specific Labs:** several systems exceed 100% WER on Hinglish (Cartesia 108.4, Voxtral 182.3, Nemotron 678.7). That is only possible with mass insertions — [Specific Labs](https://www.withspecific.com/benchmarks/speech-to-text)
- **Soniox:** a listed term is used "only when it fits the rest of the sentence" — [Soniox context docs](https://docs.soniox.com/stt/concepts/context)
- **Wispr:** Canto-2 is trained to balance using context against "inserting unspoken terms" — [Wispr Canto-2](https://wisprflow.ai/canto-2)
- **ElevenLabs:** realtime `filter_background_audio` exists but cannot be combined with diarization (earlier notes) — [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- **Very short clips:** AssemblyAI documents that turns of about 1 s or less get `PENDING` speaker labels, because about 1 s is needed for an embedding. That is a diarization limit, not ASR (earlier notes) — [AssemblyAI streaming diarization](https://www.assemblyai.com/docs/streaming/speaker-diarization)

### Inferences
- For Galla on any provider:
  1. Drop clips under about 0.4–0.5 s of voiced audio.
  2. Run a local VAD or speech-probability gate before upload.
  3. With Groq, discard results with high `no_speech_prob` or very low `avg_logprob`.
  4. Never put a shop-word list in Whisper's `prompt`. Use catalog fuzzy-matching after transcription instead.
- A model with a dedicated term list (ElevenLabs, Deepgram, Soniox) is structurally less prone to "hearing the list in noise" than Whisper prompt conditioning, but this is not measured for Hindi.

### Gaps
- No published non-speech or silence hallucination rates exist for ElevenLabs Scribe v2, Deepgram Nova-3, Soniox, Speechmatics, Gladia or Canto-2, on Hindi or otherwise.
- No study measures ASR accuracy specifically on 0.5–2 s Hindi clips.

## Q7. Provider-by-provider fact sheet (synthesis for Galla)

### Takeaway
**Primary pick: ElevenLabs Scribe v2 batch** (`scribe_v2`, per-clip REST, Free plan). Why:
- Best independent Hindi and Hinglish numbers of the listed vendors.
- English words stay in Latin.
- Keyterms up to 100 without a billing penalty.
- Per-second billing.

Its limits are the non-commercial free licence and roughly 4.5 free hours a month.

**Fallback: Deepgram Nova-3 `language=hi`** ($200 credit, no card, keyterms). It is about twice ElevenLabs' error on both independent sets, but far better than Whisper.

**Keep Groq Whisper only as a last resort**, with no prompt and with `no_speech_prob` gating.

### Cited Findings
- All cells in the table below come from sources cited in Q1–Q6.

### Inferences

| Provider / model | Independent Hindi / Hinglish evidence | Output script | Biasing (Hindi confirmed?) | Per-clip API | Min billed | Free allowance (Nov 2026) | Card | Notes |
|---|---|---|---|---|---|---|---|---|
| **ElevenLabs Scribe v2** (batch) | VoI 7.7%; Specific Hinglish 8.1% | Hindi plus English in Latin (vendor) | Keyterms ≤1,000 (≤100 to avoid 20 s minimum); +$0.05/h; Hindi not stated | REST | Per second, no minimum | ~4.5–5 h batch/month (page conflict) | Not stated | Non-commercial on Free; speed factor 100 |
| ElevenLabs v2 Realtime / **v3 Live** | None independent; vendor: v3 Live 36% lower Hindi sWER than v2 RT | Multilingual mode: each language in its own script | ≤100 keyterms; v3 library 10k | WebSocket | Per second | ~2.5–4.5 h realtime | Not stated | 6 concurrent on Free; v3 has diarization |
| **Deepgram Nova-3** (`hi` / multilingual) | VoI 13%; Specific 19.3%; Wispr internal 16.9% (competitor) | Not documented; `hi-Latn` only on Base / legacy Nova | Keyterm (500 tokens, 20–50 terms), mono and multi; Hindi not named | REST and WebSocket | Not found | $200, no expiry | No | Speed factor 698; "<300 ms" Hindi claim |
| **AssemblyAI** (Universal-2 / STT-3.7) | VoI 19.3% (Universal); Specific 53.3%; Wispr 31.9% (competitor) | Not documented | `keyterms_prompt` (≤1,000 pre-recorded / ≤100 streaming); warns of hallucinations | REST and WebSocket | Streaming bills session time | $50 | No | Silence fix is English-only; 3.7 covers 32 languages incl. hi |
| **Soniox v6** | None independent; Wispr 32.0% (competitor); Soniox claims 7.4% (vendor, old) | Not documented | `context` (8k tokens; terms only when they fit) | REST async and WebSocket | Not found | **None** (paid only, $0.10–0.12/h) | Top-up | Excluded by free-only rule |
| **Speechmatics** (Enhanced / Melia) | None found | Not documented | `additional_vocab` ≤1,000; `sounds_like` main script only | Batch jobs and realtime WebSocket | Not found | $100, 12 months | No | 2 concurrent realtime on Free; no en–hi bilingual pack |
| **Gladia Solaria-1** | None found | Not documented | Custom vocabulary (phonetic, post-hoc) | REST async and live | Not found | €50, 1 year | Not stated | Training opt-in by default; Solaria-3 is 5 languages only |
| **Groq whisper-large-v3 / -turbo** | Vaani 32.8% (last); Specific 75.7%; −34 pts in noise | Unstable; romanizes or mixes | `prompt` 224 tokens (causes noise hallucination) | REST | **10 s per request** | 20 RPM, 2K RPD, 7.2K ASH, 28.8K ASD (labelled Developer base) | Not verified | ~87–100% non-speech hallucination (studies) |
| **Wispr Canto-2** | None independent; vendor Hindi 11.8% (internal), Monsoon 7.01% | Not documented | Personal dictionary with anti-insertion training | POST base64 16 kHz WAV | Not published | Invite-only | n/a | Approval needed; enterprise@wisprflow.ai |
| **Rev.ai** | None | n/a | n/a | Async only for Hindi | 15 s (streaming) | Not retrieved | Not retrieved | No Hindi streaming |
| *Others worth testing (outside the list)* | Sarvam Audio 5% / Saarika 6.2% (VoI), Saaras v3 #2 on Vaani; Amazon Transcribe 6.8% (VoI); Gemini 3 Pro 6% (VoI); FonadaLabs Kapture V3 #1 on Monsoon (per Wispr) | — | — | — | — | Sarvam ₹100 (earlier notes); AWS $100–200 credits, needs card (earlier notes) | — | Likely covered by an Indic-API researcher |

- Suggested Galla test: run 30 recorded counter clips, including pure-noise clips, through each of the following and score them on number words, brands and names:
  - Scribe v2 with no keyterms
  - Scribe v2 with ≤50 keyterms
  - Nova-3 `hi` with ≤30 keyterms
  - Groq without a prompt

### Gaps
- No vendor-neutral latency or accuracy data exists for 0.5–5 s Hindi clips in shop noise. The table ranks providers on telephone and spontaneous-speech benchmarks as the nearest proxy.
- Soniox, Speechmatics, Gladia and Canto-2 remain unranked on independent Hindi data.
