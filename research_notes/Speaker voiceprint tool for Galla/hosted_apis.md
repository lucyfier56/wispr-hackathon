# Hosted Speech APIs/SDKs with Real-Time Diarization or Speaker Identification (Free Tier) for Tamil/Hindi/English Code-Mixed Speech

Research date: 2026-11-27. Pricing pages and free tiers change often. Several pages rendered partially, or summaries conflicted, and each conflict is flagged inline. Vendor-published accuracy numbers are labelled as vendor claims. Third-party and competitor pages are labelled as secondary.

Use-case recap: a kirana counter app with one laptop mic, a shopkeeper plus 1–4 customers, and 1–3 s code-mixed Tamil/Hindi/English utterances. Each utterance should get a speaker label within about 1 s. Ideally the shopkeeper is enrolled as a known voice and new customers are detected on the fly.

## Q1. Which providers offer real-time (streaming) diarization, and for which languages (Tamil ta-IN, Hindi hi-IN, code-switching)?

### Takeaway
Real-time diarization (anonymous labels) is available from ElevenLabs (only `scribe_v3_live`, launched 10 Nov 2026), Deepgram (`diarize=true` on streaming), AssemblyAI (`speaker_labels`, beta; Hindi yes, Tamil no), Speechmatics, Azure (ConversationTranscriber) and pyannoteAI (streaming diarization only, no transcription). Gladia, Google Chirp 3 and Sarvam do not offer diarization on their streaming endpoints. Speechmatics is the only hosted API found that combines streaming diarization, enrollment-based speaker identification in realtime, and Tamil, including a Tamil-English bilingual pack.

### Cited Findings

**ElevenLabs Scribe**
- Realtime diarization requires `model_id=scribe_v3_live`. Setting `diarize=true` on any other model returns an `invalid_request` error and closes the connection — [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- Delivery model: partial transcripts carry draft `words` with `speaker_id` (`speaker_0`, `speaker_1`, … or `null` while unresolved), and these can change. `committed_transcript` is not delayed by diarization. A separate `diarized_transcript` event (matched by `segment_index`) follows each commit, and its speaker IDs may be `null` if identification fails. `speakers_merged` events can later merge two IDs, chained, applied in receive order. `infer_speaker_names=true` names speakers from conversational cues (introductions, greetings). Diarization cannot be combined with `filter_background_audio` — [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- The guide does not document a max-speaker count, language limits or a diarization surcharge — [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- Scribe v3 Live launched 10 Nov 2026 (blog updated 14 Nov 2026) and is the first ElevenLabs realtime model with diarization. It adds "a multilingual mode for conversations that switch languages mid-sentence." Turn detection uses conversation context, not silence alone. The blog cites 102 languages measured on FLEURS — [ElevenLabs blog: Scribe v3](https://elevenlabs.io/blog/scribe-v3)
- Model IDs are `scribe_v3_live` (current, successor) and `scribe_v2_realtime` (previous, still available). Both support 90+ languages. v3 Live adds multilingual mode and a `secondary_languages` option that restricts detection to a set of languages — [ElevenLabs models](https://elevenlabs.io/docs/overview/models)
- Hindi (hin) and Tamil (tam) are both on the Scribe language list. Multilingual mode transcribes each language in its own script and follows mid-sentence switches, without translating — [ElevenLabs STT capabilities](https://elevenlabs.io/docs/capabilities/speech-to-text)
- The capabilities page says `infer_speaker_names` "can't be combined with `use_speaker_library`". That implies a speaker-library feature exists somewhere, but the realtime diarization guide does not document it — [ElevenLabs STT capabilities](https://elevenlabs.io/docs/capabilities/speech-to-text)
- Secondary and outdated: Speechmatics' comparison page still says ElevenLabs diarization is batch-only. It predates Scribe v3 Live — [Speechmatics vs ElevenLabs (competitor page)](https://www.speechmatics.com/how-we-compare/elevenlabs-scribe-alternative)

**Deepgram**
- Live streaming returns a `speaker` integer per word but no `speaker_confidence`. Streaming accepts `diarize_model=latest` (currently v1) or `v1`. The v2 diarizer is batch-only and returns a validation error on streaming. Labels are numeric only, with no enrollment — [Deepgram diarization docs](https://developers.deepgram.com/docs/diarization)
- A changelog entry says streaming requests that send `diarize_model` are rejected with 400 and to use `diarize=true` instead. This conflicts with the diarization page above, which accepts `latest`/`v1`. Test both — [Deepgram changelog](https://developers.deepgram.com/changelog)
- Nova-3 lists Hindi (`hi`) and Tamil (`ta`) in both its multilingual and monolingual lists. Nova-3 is recommended for "batch or streaming". Flux (`flux-general-multi`) supports `hi` but not `ta`. Nova-2 general has Hindi but not Tamil — [Deepgram models & languages](https://developers.deepgram.com/docs/models-languages-overview)
- Deepgram describes its diarization as language-agnostic. Its Hindi page offers `language=multi` code-switching. A changelog snippet appears to list Hindi among Nova-3 multilingual languages where some feature is not supported, and its scope is unclear — [Deepgram Hindi STT page](https://deepgram.com/product/speech-to-text/hindi); [Deepgram changelog](https://developers.deepgram.com/changelog)
- Competitor claim (unverified): Soniox says Deepgram "doesn't support diarization in multilingual settings" — [Soniox vs Deepgram, Hindi (competitor)](https://soniox.com/compare-stt/soniox-vs-deepgram/hindi)

**AssemblyAI**
- Streaming diarization is enabled with `speaker_labels: true` on the WebSocket. Each `Turn` gets `speaker_label` (A, B, …) and `speaker_confidence`, and final words get `speaker`. Supported models are `assemblyai-stt-3-7-realtime` (recommended), `assemblyai-stt-3-7-realtime-agent` and `universal-3-6-pro`. `max_speakers` accepts 1–10 as a hard cap. Labels are generic, with no known-speaker feature. Limitations are described as "the current beta" — [AssemblyAI streaming diarization](https://www.assemblyai.com/docs/streaming/speaker-diarization)
- All streaming models code-switch across 32 languages (af, ar, yue, ca, da, nl, en, et, fi, fr, gl, de, he, **hi**, it, ja, ko, zh, **mr**, no, nn, fa, pt, ro, ru, es, sv, tr, **ur**, vi, xh, zu). **Tamil is not listed.** Code-switching is on by default — [AssemblyAI multilingual streaming](https://www.assemblyai.com/docs/streaming/multilingual-transcription.md)
- The older Universal-Streaming Multilingual model covered only en/es/fr/de/it/pt. The changelog notes model churn: Universal-3.5 Pro Realtime retires 1 Feb 2027 and the 3.7 realtime models are newer, so docs vary in which model name they use — [AssemblyAI changelog](https://assemblyai.com/changelog)

**Speechmatics**
- Realtime diarization modes are `speaker`, `channel` and `channel_and_speaker`. Labels are S1, S2, … in order of appearance, with `UU` for unidentified. `speaker_diarization_config` takes `max_speakers` (≥2, unlimited by default), `speaker_sensitivity` (0–1, default 0.5) and `prefer_current_speaker` (default false; may miss brief turn changes between similar voices). Diarization uses sentence boundaries, so disabling punctuation can hurt accuracy — [Speechmatics realtime diarization](https://docs.speechmatics.com/speech-to-text/realtime/realtime-diarization)
- Speaker identification is available in Batch, **Realtime** and Agent STT, but not with the Melia 1 or Oak 1 models. Enroll each speaker with 5–30 s clips, ideally solo and ideally several clips under varied acoustics, to create "speaker identifiers". Pass those identifiers into a job and known speakers get your labels (e.g., "Shopkeeper"). Up to 50 identifiers per session. Identifiers are tied to the model version and must be regenerated after model updates — [Speechmatics speaker identification](https://docs.speechmatics.com/speech-to-text/features/speaker-identification)
- Tamil (`ta`) and Hindi (`hi`) are both on the transcription list. There is a **"Tamil & English bilingual" pack (`en_ta`)** and a Mandarin-Malay-Tamil-English pack (`cmn_en_ms_ta`). **No Hindi-English pack is listed.** Bilingual packs apply to the Enhanced/Standard models, not Melia 1/Oak 1. Per-language realtime availability is not shown on that page, which points to the Feature Discovery endpoint — [Speechmatics languages](https://docs.speechmatics.com/speech-to-text/languages)
- Speechmatics' Tamil marketing page describes both realtime streaming and batch for Tamil — [Speechmatics Tamil STT](https://www.speechmatics.com/speech-to-text/tamil); [Speechmatics EN-Mandarin-Malay-Tamil pack](https://www.speechmatics.com/speech-to-text/english-mandarin-malay-tamil)

**Gladia**
- The live session init config (`/v2/live`, model `solaria-1`) has **no diarization or speaker parameter**. It has `language_config.code_switching`, which detects the language per utterance — [Gladia live init API](https://docs.gladia.io/api-reference/v2/live/init)
- The pricing page lists diarization as async-only, and its real-time features are language detection, custom vocabulary and name consistency — [Gladia pricing](https://www.gladia.io/pricing)
- Secondary: Speechmatics and AssemblyAI comparisons also describe Gladia diarization as batch-only, and Gladia's 2025 pyannoteAI post says streaming is "still evolving" — [Speechmatics vs Gladia (competitor)](https://www.speechmatics.com/how-we-compare/gladia-alternative); [Gladia x pyannoteAI blog](https://gladia.io/blog/gladia-x-pyannoteai-speaker-diarization-and-the-future-of-voice-ai)

**Google Cloud Speech-to-Text (Chirp 3)**
- Chirp 3 transcription supports `StreamingRecognize`, `Recognize` and `BatchRecognize`. **Diarization supports only `Recognize` and `BatchRecognize`, not streaming.** `language_codes=["auto"]` detects the dominant language. Code-switching is not mentioned. Chirp 3 requires a regional endpoint (e.g., `us-speech.googleapis.com`) — [Google Chirp 3 docs](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3)

**Azure AI Speech**
- Real-time diarization runs through the Speech SDK `ConversationTranscriber`, which labels speakers `Guest-1`, `Guest-2`, …. Intermediate (`TRANSCRIBING`) results show `Unknown` unless `PropertyId.SpeechServiceResponse_DiarizeIntermediateResults="true"` is set. Labels can change between intermediate results and get fixed in the final `TRANSCRIBED` result. The short-audio REST API does not support real-time diarization — [Azure real-time diarization quickstart](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-stt-diarization)
- Real-time diarization went GA for single-channel streaming audio in Speech SDK 1.31.0+ — [Microsoft Tech Community GA announcement](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/announcing-general-availability-of-real-time-diarization/4147556)
- `hi-IN` and `ta-IN` are both supported for real-time transcription. The language table has no diarization column, so diarization support for these locales is unconfirmed — [Azure Speech language support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=stt)
- **Azure AI Speaker Recognition (voice enrollment/verification/identification) was retired on 30 Sep 2025**, and the Speech SDK removed speaker recognition support. Other Speech features are unaffected — [Azure speaker recognition page](https://learn.microsoft.com/en-us/azure/cognitive-services/speaker-recognition/home); [Azure retirement notice (mirror)](https://mc.merill.net/message/AZ-azure-ai-speaker-recognition-retirement); [Speech SDK release notes](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/releasenotes)

**pyannoteAI (diarization-only API; pair with any STT)**
- A streaming diarization API exists (`/live`, "Live-1"). Audio is raw `pcm_f32le`, 16 kHz mono, sent in 100 ms chunks. Heartbeats report `last_predicted_timestamp`. Speaker labels (`SPEAKER_00`) are stable only within a session. Up to 8 simultaneous speakers, with extras merged. Limits: 10 concurrent streams per team, 5 s idle timeout, 5 h max per stream, single-use session URLs. Cold starts can delay connection by a few seconds — [pyannoteAI streaming tutorial](https://docs.pyannote.ai/tutorials/streaming-real-time.md)
- Voiceprint identification is documented only as an async job (`/voiceprint` and `/identify` with audio URL plus polling/webhook). The streaming tutorial does not mention voiceprints — [pyannoteAI voiceprint tutorial](https://docs.pyannote.ai/tutorials/identification-with-voiceprints.md); [pyannoteAI streaming tutorial](https://docs.pyannote.ai/tutorials/streaming-real-time.md)
- Voiceprint audio must be ≤30 s with only the target speaker. Identification takes `matching.threshold` (0–100, default 0, 50–70 suggested for stricter matching) and `matching.exclusive` (default true). The models are language-agnostic — [pyannoteAI voiceprint tutorial](https://docs.pyannote.ai/tutorials/identification-with-voiceprints.md)
- pyannoteAI publishes tutorials for combining live diarization with STT, using either one STT stream or per-speaker STT streams — [pyannoteAI llms.txt index](https://docs.pyannote.ai/llms.txt)

**Sarvam AI**
- **Speaker diarization is supported only in the Batch API** (files up to 2 h, up to 20 speakers via `num_speakers`). The Realtime Streaming WebSocket (raw PCM) has partial transcripts but no diarization. Saaras v4 covers 22 Indic languages plus Indian/Global English, with auto language detection and a `codemix` mode — [Sarvam STT overview](https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/speech-to-text/overview.md)
- Conflict: Sarvam marketing pages advertise "real-time streaming, speaker diarization, and code-mixing", which the API docs contradict for streaming — [Sarvam STT marketing](https://www.sarvam.ai/speech-to-text); [Sarvam STT overview](https://docs.sarvam.ai/api-reference-docs/api-guides-tutorials/speech-to-text/overview.md)

**Picovoice Eagle (on-device speaker recognition SDK, not an STT)**
- Eagle is an on-device, language-agnostic, text-independent speaker recognition engine. Python: `pip3 install pveagle`. `EagleProfiler.enroll()` returns a percentage and is looped until 100, then `export()` produces a profile. `process()` scores incoming audio against a list of enrolled profiles. An AccessKey is required and must validate online, but recognition runs offline — [Picovoice Eagle GitHub](https://github.com/Picovoice/eagle); [Picovoice Eagle docs](https://picovoice.ai/docs/eagle/)
- Eagle *recognizes enrolled speakers*. It does not do diarization or auto-detect new speakers — [Picovoice Eagle GitHub](https://github.com/Picovoice/eagle)

### Inferences
- For the "enrolled shopkeeper + unknown new customers in realtime" requirement, **Speechmatics realtime with speaker identifiers** is the only single hosted call found that does both. Known voices get custom labels, and unknown voices should fall back to S1/S2. The fallback behaviour for non-enrolled speakers in realtime ID mode was not explicitly confirmed (see Gaps).
- **ElevenLabs `scribe_v3_live`** is the strongest candidate for code-mixed Tamil/Hindi/English transcription with anonymous realtime labels. Its multilingual mode and Hindi/Tamil support cover all three languages, but it has no documented realtime enrollment. A team would have to map `speaker_N` to "shopkeeper" on the client, for example by checking who spoke first, or with a separate local voiceprint check.
- **AssemblyAI is a poor fit**: Tamil is not in its streaming language list, and turns of about 1 s or less return `PENDING` speaker labels (see Q3).
- **Deepgram** covers Hindi and Tamil on Nova-3 with streaming diarization, but labels are numeric only and multilingual-mode diarization is disputed. Run a quick test with `language=multi` plus `diarize=true`.
- **Gladia, Google Chirp 3 and Sarvam** cannot meet the realtime-diarization requirement. Sarvam is still useful as an Indic ASR layer, combined with separate diarization.
- **Azure** gives realtime anonymous Guest-N labels, and hi-IN/ta-IN realtime STT exists. Azure no longer offers voice enrollment of any kind since the Speaker Recognition retirement.
- A hybrid architecture is plausible: pyannoteAI streaming (anonymous labels, language-agnostic) plus any code-mixed ASR stream. Voiceprint matching is async-only, though, so shopkeeper identification would not happen within 1 s through pyannoteAI.

### Gaps
- Whether Speechmatics realtime speaker identification also labels *non-enrolled* speakers (S1/S2) alongside enrolled ones in the same session was not confirmed. Also unconfirmed: whether realtime speaker ID works with the `en_ta` Tamil-English pack, and whether Tamil realtime is enabled. Feature Discovery or a live test is needed.
- ElevenLabs `use_speaker_library` (implied speaker enrollment) is undocumented in the pages fetched, and its realtime availability is unknown.
- Maximum speaker count for ElevenLabs realtime diarization is undocumented (batch Scribe v3 supports up to 32).
- No Azure page found listing which locales support ConversationTranscriber diarization, so hi-IN and ta-IN diarization is unverified.
- Google's diarization locale list for Chirp 3 (including hi-IN/ta-IN) could not be retrieved, but this is moot for streaming.

## Q2. Free tier amount, credit-card requirement, rate/concurrency limits, commercial-use limits, latency and enrollment support per provider

### Takeaway
A 3-day hackathon can run free on ElevenLabs (non-commercial, attribution, small hour allowance), Deepgram ($200 credit, no card), AssemblyAI ($50, no card), Speechmatics ($100 credit, no card, but only 2 concurrent realtime sessions), pyannoteAI (30-day trial, no card), Gladia (€50) and Sarvam (₹100). Google and Azure need cloud billing accounts, and the card requirement was not confirmed from fetched pages. Picovoice's free tier appears to have been discontinued on 30 June 2026 in favour of a one-time enterprise trial.

### Cited Findings

**ElevenLabs**
- Free plan STT allowance conflicts within the same page. The FAQ says 4.5 h Scribe batch and 2.5 h realtime. The pricing table's first tier shows 5 h batch and 4 h 30 min realtime — [ElevenLabs API pricing](https://elevenlabs.io/pricing/api)
- Scribe v2 Realtime and Scribe v3 Live are each $0.22/hour. No diarization surcharge is listed. Keyterm prompting costs $0.05/h and transcript editing $0.066/h extra. Silence is billed — [ElevenLabs API pricing](https://elevenlabs.io/pricing/api); [ElevenLabs STT capabilities](https://elevenlabs.io/docs/capabilities/speech-to-text)
- Realtime STT concurrency limits: Free 6, Starter 9, Creator 15, Pro 30, Scale/Business 45 — [ElevenLabs models](https://elevenlabs.io/docs/overview/models)
- Latency: Scribe v2 Realtime has a median time to committed transcript of about 150 ms, excluding network. No figure is published for v3 Live or for the lag of the `diarized_transcript` event — [ElevenLabs models](https://elevenlabs.io/docs/overview/models); [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- Commercial use: the free plan "does not include a commercial license". Billing docs describe the free plan as non-commercial with attribution — [ElevenLabs help: publishing content](https://help.elevenlabs.io/hc/en-us/articles/13313564601361); [ElevenLabs billing docs](https://elevenlabs.io/docs/overview/administration/billing.md)
- Enrollment: no realtime enrollment is documented. `infer_speaker_names` infers names from content only — [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)

**Deepgram**
- New accounts get $200 free credit. "No credit card is required to start." Credits do not expire — [Deepgram pricing](https://deepgram.com/pricing)
- Nova-3 streaming costs $0.0048/min monolingual and $0.0058/min multilingual (promo prices; previously $0.0077 and $0.0092). The streaming diarization add-on is $0.0020/min. Pay-as-you-go allows 150 concurrent streaming connections — [Deepgram pricing](https://deepgram.com/pricing)
- Enrollment: none. Labels are numeric only — [Deepgram diarization docs](https://developers.deepgram.com/docs/diarization)

**AssemblyAI**
- New accounts get $50 in free credits with no credit card required. Free tier streaming is limited to 5 new streams per minute (PAYG gets 100/min). Defaults may differ for free accounts, so set `speech_model` explicitly — [AssemblyAI pricing](https://www.assemblyai.com/pricing)
- Streaming is billed on session time, not audio time. AssemblyAI-STT-3.7-Realtime costs $0.30/h, -Realtime-Agent $0.45/h, and Universal-3.6 Pro Realtime $0.45/h. Diarization adds $0.12/h on the 3.7 models — [AssemblyAI pricing](https://www.assemblyai.com/pricing)
- Enrollment: none. Labels are generic letters — [AssemblyAI streaming diarization](https://www.assemblyai.com/docs/streaming/speaker-diarization)

**Speechmatics**
- New accounts get $100 sign-up credits, valid 12 months, with "No card required". API access pauses at zero credit. The Free plan allows **2 concurrent realtime sessions** (self-serve paid: 50). Speaker diarization is "Included for free" on all realtime and batch models. Realtime list rates are Standard $0.45/h and Enhanced $0.80/h — [Speechmatics pricing](https://www.speechmatics.com/pricing)
- Conflict: Speechmatics' Tamil page says "eight hours of free transcription every month". This may be an older free-tier description that conflicts with the $100-credit model on the pricing page — [Speechmatics Tamil STT](https://www.speechmatics.com/speech-to-text/tamil); [Speechmatics pricing](https://www.speechmatics.com/pricing)
- Latency: realtime partials arrive in under 1 s and finals within about 2 s, according to marketing pages — [Speechmatics EN-Mandarin-Malay-Tamil pack](https://www.speechmatics.com/speech-to-text/english-mandarin-malay-tamil)
- Enrollment: **yes, in realtime** (5–30 s clips, up to 50 identifiers per session) — [Speechmatics speaker identification](https://docs.speechmatics.com/speech-to-text/features/speaker-identification)
- Commercial-use limits on the free tier are not stated — [Speechmatics pricing](https://www.speechmatics.com/pricing)

**pyannoteAI**
- The trial runs free for 30 days with "No credit card required". The FAQ says the trial includes 150 h of identification and 10 voiceprints for one month, while another section says "Up to 170 hours of audio processed", which is inconsistent — [pyannoteAI pricing](https://www.pyannote.ai/pricing)
- The Developer plan costs €19/month (€19 usage credit, about 165 h). Rates: Live-1 streaming diarization €0.198/h, Precision-3 batch €0.112/h, Community-1 batch €0.035/h, STT orchestration €0.168/h, about €0.015 per voiceprint (mapping inferred from a flattened table). Limits: 100 requests/min and 10 concurrent streams — [pyannoteAI pricing](https://www.pyannote.ai/pricing)
- Billing is by audio duration with a 20 s minimum per job or stream. Requests are rejected once the monthly budget is exceeded — [pyannoteAI billing](https://docs.pyannote.ai/administration/billing.md)
- Enrollment: yes (voiceprints), but async/batch only. No streaming identification is documented — [pyannoteAI voiceprint tutorial](https://docs.pyannote.ai/tutorials/identification-with-voiceprints.md)

**Gladia**
- Gladia has no permanent free tier. A one-time €50 credit, valid one year, covers about 73 h of realtime. Limits are 30 concurrent realtime sessions and 25 async. Realtime costs €0.68/h. The card requirement is not stated — [Gladia pricing](https://www.gladia.io/pricing)
- Enrollment and realtime diarization: none — [Gladia live init API](https://docs.gladia.io/api-reference/v2/live/init)

**Google Cloud**
- Speech-to-Text v1 pricing gives the first 60 minutes per month per account free, with different tables for data-logging on or off — [Google Cloud STT pricing](https://cloud.google.com/speech-to-text/priv/pricing)
- Third-party listings report $300 in new-customer credits for 90 days — [G2 Google STT pricing (secondary)](https://www.g2.com/products/google-cloud-speech-to-text/pricing)
- The live pricing page did not render, so whether Chirp 3 is covered by the 60 free minutes is unconfirmed — [Google Cloud STT pricing](https://cloud.google.com/speech-to-text/pricing)

**Azure**
- The F0 free tier includes 5 audio hours per month of real-time transcription, shared between Standard and Custom. Batch is not supported on F0. Diarization appears only as a pay-as-you-go add-on and is not listed in the F0 table. A $200/30-day Azure free account credit is mentioned. The prices on the page did not render — [Azure Speech pricing](https://azure.microsoft.com/en-us/pricing/details/speech/)
- Enrollment: none since Speaker Recognition retired on 30 Sep 2025 — [Azure speaker recognition page](https://learn.microsoft.com/en-us/azure/cognitive-services/speaker-recognition/home)

**Sarvam**
- New accounts get ₹100 of free credits, which do not expire. Realtime and batch STT both cost ₹0.49/min, and batch with diarization costs ₹0.59/min. Free-tier rate limits and the card requirement are not stated — [Sarvam API pricing](https://www.sarvam.ai/api-pricing)

**Picovoice Eagle**
- Picovoice's current FAQ says it offers a "Free Trial for enterprise developers. No credit card is required." The trial is one-time and non-renewing, extended only via sales. Picovoice is B2B, with "no dedicated free or paid plans for personal or non-commercial use". Eagle is metered per audio second — [Picovoice FAQ](https://picovoice.ai/docs/faq/general)
- A Home Assistant forum post (4 Jun 2026) quotes Picovoice: "After Free Tier AccessKeys are disabled on June 30, 2026, features using those keys will stop working" and "There is no non-commercial tier planned." The post concerns Porcupine and does not mention Eagle — [Home Assistant community (secondary)](https://community.home-assistant.io/t/fyi-picovoice-confirmed-free-tier-accesskeys-will-stop-working-after-june-30-2026/1012744)
- Conflict: older or cached snippets of Picovoice pages describe a "Forever-Free Plan" of up to 5 hours/month covering Eagle, with commercial use allowed within limits. Earlier blog coverage described free use for up to 3 users — [Picovoice pricing](https://picovoice.ai/pricing); [Picovoice free-tier blog](https://picovoice.ai/blog/introducing-picovoices-free-tier); [Hackster 2021 (secondary)](https://www.hackster.io/news/picovoice-launches-completely-free-usage-tier-for-offline-voice-recognition-for-up-to-three-users-e1eafbc97bb0)
- Enrollment typically completes in under 10 s of natural speech. This comes from a search snippet of the Eagle product page, which is JS-rendered and could not be fetched in full — [Picovoice Eagle product page](https://picovoice.ai/platform/eagle)

### Inferences

**Comparison matrix** (synthesized from the findings above; verify before relying on it)

| Provider | Realtime diarization | Enroll known speaker | Tamil | Hindi | Code-switch | Free amount | Card? | Free realtime concurrency | Commercial on free |
|---|---|---|---|---|---|---|---|---|---|
| ElevenLabs `scribe_v3_live` | Yes (since 10 Nov 2026) | No (realtime) | Yes | Yes | Yes (multilingual mode) | ~2.5–4.5 h realtime (page conflicts) | Not stated | 6 | No (non-commercial, attribution) |
| Deepgram Nova-3 | Yes (`diarize=true`) | No | Yes | Yes | `multi` (Hindi diarization in multi mode disputed) | $200 credit, no expiry | No | 150 (PAYG figure) | Not restricted as far as found |
| AssemblyAI 3.7 Realtime | Yes (beta) | No | **No** | Yes | Yes (32 langs) | $50 | No | 5 new streams/min | Not stated |
| Speechmatics | Yes | **Yes, realtime** | Yes + `en_ta` pack | Yes (no hi-en pack) | Tamil-English only | $100 credit, 12 months (conflicts with "8 h/month") | No | **2** | Not stated |
| pyannoteAI | Yes (diarization only, ≤8 spk) | Yes, but batch only | Language-agnostic | Language-agnostic | n/a (no ASR in stream) | 30-day trial (~150–170 h) | No | 10 streams | Not stated |
| Gladia Solaria-1 | **No** | No | — | — | Yes (`code_switching`) | €50 one-time | Not stated | 30 | Not stated |
| Google Chirp 3 | **No** (batch/sync only) | No | ? | ? | auto-detect dominant language | 60 min/month (+$300 credit, secondary) | Billing account | — | — |
| Azure ConversationTranscriber | Yes (Guest-N) | **No** (Speaker Recognition retired) | RT STT yes; diarization unverified | RT STT yes; diarization unverified | LID available | 5 h/month realtime STT (F0) | Not confirmed | Not found | — |
| Sarvam Saaras | **No** (batch only) | No | Yes (22 Indic) | Yes | `codemix` mode | ₹100 | Not stated | Not stated | — |
| Picovoice Eagle (on-device) | n/a (recognition only) | **Yes**, on-device | Language-agnostic | Language-agnostic | n/a | Enterprise trial only (free tier reportedly ended 30 Jun 2026) | No | n/a | Trial terms |

- **Speechmatics' 2-session free concurrency** is enough for one counter laptop, but it blocks parallel testing by several team members on one account. Each member could sign up separately, subject to ToS.
- **$100 of Speechmatics credit** buys about 125 h at the Enhanced realtime rate ($0.80/h), and **Deepgram's $200** buys about 34,000 min of Nova-3 multilingual plus diarization. ElevenLabs' free realtime allowance of 2.5–4.5 h is the tightest budget for a 3-day build-and-demo loop. Silence is also billed, so the app should gate streaming with local VAD.
- **ElevenLabs' non-commercial free licence** is fine for a hackathon demo, but a team that plans to commercialize the kirana app would need a paid plan, which starts cheaply per the pricing page.
- **A ~1 s attribution target is realistic** with ElevenLabs (draft labels in partials; committed transcript ~150 ms on v2) and Deepgram. Speechmatics finals may take about 2 s.

### Gaps
- Whether ElevenLabs, Gladia, Sarvam, Google and Azure free sign-ups require a credit card was not confirmed from fetched pages. Google Cloud and Azure free accounts generally need billing setup, but that is not verified here.
- Deepgram concurrency specifically for free-credit (pre-PAYG) accounts is not stated. The 150 figure is for PAYG.
- Speechmatics free-tier commercial-use terms were not found.
- The free-tier status of Picovoice Eagle as of Nov 2026 is unresolved. The evidence points to trial-only, but no Eagle-specific statement was found.
- No published latency figure for ElevenLabs `diarized_transcript` events, pyannoteAI Live-1, Speechmatics speaker-ID labels or Azure final diarization.

## Q3. Documented accuracy for Indian languages and short utterances

### Takeaway
Almost all available accuracy numbers are vendor-published, and none covers diarization on short, code-mixed Tamil/Hindi/English turns. The most decision-relevant documented limitation is AssemblyAI's: turns of about 1 s or less return `PENDING` speaker labels because the model needs about 1 s of audio for an embedding. That figure is a useful proxy for how hard 1–3 s kirana utterances are for every embedding-based diarizer.

### Cited Findings
- ElevenLabs (vendor claim): Scribe v3 Live has 3.1% DER on the English portion of ElevenLabs' 16-language real-world dataset, versus 5.9–7.3% for other realtime models tested, and "39% fewer diarization errors than the next-best realtime model". Realtime DER was computed on aligned transcripts and is not comparable to batch figures — [ElevenLabs blog: Scribe v3](https://elevenlabs.io/blog/scribe-v3)
- ElevenLabs (vendor claim): Hindi semantic WER is 36% lower on Scribe v3 Live than on Scribe v2 Realtime. Tamil WER is 29% lower on Scribe v3 (batch) than on v2. No absolute Indic DER is given — [ElevenLabs blog: Scribe v3](https://elevenlabs.io/blog/scribe-v3)
- ElevenLabs places Hindi and Tamil in the "High Accuracy" tier (WER >5% to ≤10%) for Scribe v2 — [ElevenLabs STT capabilities](https://elevenlabs.io/docs/capabilities/speech-to-text)
- A third-party tracker notes ElevenLabs' DER results are not independent testing — [nocode.mba release tracker (secondary)](https://www.nocode.mba/ai-release-tracker/releases/elevenlabs-scribe-v3-live)
- AssemblyAI streaming diarization caveats (documented, beta):
  - Turns of about 1 s or less get a turn-level `"PENDING"` label because the model needs roughly 1 s to build a reliable speaker embedding.
  - Brief backchannels can be `PENDING` at the word level.
  - Overlapping speech is assigned to one speaker.
  - The first 1–2 turns of a session may be misassigned.
  - Noise and mic bleed increase errors.
  - Setting `max_speakers` too high causes over-splitting.

  [AssemblyAI streaming diarization](https://www.assemblyai.com/docs/streaming/speaker-diarization)
- pyannoteAI streaming merges speakers beyond 8 into one — [pyannoteAI streaming tutorial](https://docs.pyannote.ai/tutorials/streaming-real-time.md)
- Speechmatics: `prefer_current_speaker=true` can miss brief turn changes between similar-sounding speakers. Speaker-ID accuracy is best with as few identifiers as possible and with enrollment clips that match the target acoustics — [Speechmatics realtime diarization](https://docs.speechmatics.com/speech-to-text/realtime/realtime-diarization); [Speechmatics speaker identification](https://docs.speechmatics.com/speech-to-text/features/speaker-identification)
- Competitor claim (unverified, the number looks implausibly low for real-world Tamil): Soniox cites Tamil WER of 1.71% for Speechmatics versus 1.25% for Soniox — [Soniox vs Speechmatics, Tamil (competitor)](https://soniox.com/compare-stt/soniox-vs-speechmatics/tamil)
- Competitor benchmark: AssemblyAI reports a cpWER of 36.87 for Gladia (Whisper + pyannote), behind AssemblyAI and ElevenLabs Scribe v2 in its runs — [AssemblyAI diarization APIs blog (competitor)](https://assemblyai.com/blog/top-speaker-diarization-libraries-and-apis)

### Inferences
- Kirana utterances of 1–3 s sit right at the about-1 s embedding threshold AssemblyAI documents. Expect `null`/`PENDING`/draft labels on the shortest turns from any provider, and expect later relabels or merges (ElevenLabs `speakers_merged`). The app UI should allow a label to be "pending" and revised.
- Enrollment-based identification (Speechmatics identifiers; Picovoice Eagle profiles) is likely more robust for the shopkeeper than unsupervised clustering on short turns. A known 5–30 s reference reduces the cold-start misassignment of the first turns. This is a reasonable inference but not benchmarked for this use case.
- A noisy shop environment and a single laptop mic match the documented degradation factors: noise, mic bleed and overlap.

### Gaps
- No independent benchmark was found for streaming diarization DER on Indian languages, code-mixed speech, or short (1–3 s) utterances for any hosted provider.
- No provider publishes Tamil or Hindi diarization accuracy specifically.
- No published accuracy (EER/FRR) for Speechmatics speaker identification or pyannoteAI voiceprint matching was found. Picovoice links an Eagle benchmark, but no figures were retrieved.

## Q4. Data privacy: free-tier training use, voiceprint storage terms, and India's DPDP Act

### Takeaway
Speechmatics (no training by default, realtime audio never stored) and pyannoteAI (never trains on customer data, voiceprints not kept server-side) have the cleanest terms. Gladia self-serve and, per third parties, ElevenLabs free accounts are opted into training by default, with an opt-out. Deepgram uses a per-request `mip_opt_out=true` flag whose default and price impact are unclear. India's DPDP Act has no special "sensitive/biometric" category, but customer voiceprints are still personal data needing notice and consent. The DPDP Rules phase in through about May 2027.

### Cited Findings
- **Speechmatics:** self-serve accounts get "no data logging for model training by default". The training discount (33% off) is opt-in. Without opt-in, realtime inputs and outputs are never stored, and batch data auto-deletes after 7 days — [Speechmatics pricing](https://www.speechmatics.com/pricing). Speaker identifiers are encrypted, scoped to the account and project, and cannot be shared across customers — [Speechmatics speaker identification](https://docs.speechmatics.com/speech-to-text/features/speaker-identification)
- **pyannoteAI:** "We never use your audio data, outputs produced by jobs or streams, or any other customer data to train our AI models." Stream audio chunks are never stored and outputs are not stored. Job outputs, including voiceprints, are deleted 24 h after completion. Streaming is processed in the EEA — [pyannoteAI data retention](https://docs.pyannote.ai/data-retention.md). Voiceprints are returned to the client, pyannoteAI keeps no voiceprint database, and the customer must store them securely — [pyannoteAI voiceprint tutorial](https://docs.pyannote.ai/tutorials/identification-with-voiceprints.md)
- **ElevenLabs:** Zero Retention Mode (`enable_logging=false`, which covers `/v1/speech-to-text/` endpoints) is Enterprise-only — [ElevenLabs zero retention mode](https://elevenlabs.io/docs/eleven-api/resources/zero-retention-mode). ElevenLabs states it does not train on Enterprise customer data and gives opt-out steps — [ElevenLabs help: data use](https://help.elevenlabs.io/hc/en-us/articles/29952728805393-Is-my-data-used-to-improve-ElevenLabs-AI-models). Third-party sources say Free/Growth users have training use on by default, with a manual "Data use" toggle that applies only going forward — [Deepgram blog on ElevenLabs data use (competitor)](https://deepgram.com/learn/how-elevenlabs-uses-your-audio-data); [BAA Atlas (secondary)](https://baa-atlas.vercel.app/ai/elevenlabs)
- **Deepgram:** add `mip_opt_out=true` to each request to exclude it from the Model Improvement Program. Opted-out data is retained only as long as needed to process the request. The docs call participation "voluntary" but do not state the default — [Deepgram MIP docs](https://developers.deepgram.com/docs/the-deepgram-model-improvement-partnership-program). A community answer says opting out increases rates — [Deepgram community](https://community.deepgram.com/answers/en/opt-out-model-improvement-dotnet-sdk-1308609946127962120)
- **Gladia:** self-serve accounts are opted in by default, so data "may be used for model training". Opting out is free at any time — [Gladia pricing](https://www.gladia.io/pricing)
- **AssemblyAI:** the pricing page lists SOC 2 Type 2, ISO 27001, GDPR, HIPAA BAA and EU residency, but says nothing about training use — [AssemblyAI pricing](https://www.assemblyai.com/pricing)
- **Google:** v1 pricing has separate tiers for data logging on and off, so logging is an explicit opt-in choice — [Google Cloud STT pricing](https://cloud.google.com/speech-to-text/priv/pricing)
- **Picovoice Eagle:** "All voice processing runs locally." Audio is not sent to the cloud, but the AccessKey validates online — [Picovoice Eagle docs](https://picovoice.ai/docs/eagle/); [Picovoice Eagle GitHub](https://github.com/Picovoice/eagle)
- **Azure:** Speaker Recognition was previously under a Limited Access policy, before retirement — [Microsoft Limited Access: Speaker Recognition](https://docs.microsoft.com/cs-cz/legal/cognitive-services/speech-service/speaker-recognition/limited-access-speaker-recognition)
- **DPDP Act and Rules:** MeitY notified the DPDP Rules on 13 Nov 2025, with phased compliance over 12–18 months. Consent-manager registration starts Nov 2026, and detailed notice and consent obligations apply after the transition — [YourStory](https://yourstory.com/2025/11/digital-personal-data-protection-dpdp-rules-2025-rollout-over-18-months); [Khaitan & Co ERGO note (PDF)](https://www.khaitanco.com/sites/default/files/2025-11/ERGO%20-%20Digital%20Personal%20%20Data%20Protection%20Rules%20-%2015%20November%202025.pdf)
- The DPDP framework has no separate "sensitive personal data" category and treats all digital personal data uniformly. The old IT Act SPDI Rules 2011 *did* list biometric information as sensitive. Those rules lapse only when Section 43A is omitted, which Taxmann dates to 13 May 2027 — [Taxmann: SPDI Rules vs DPDP Act](https://www.taxmann.com/post/blog/spdi-rules-vs-dpdp-act); [Chambers: sensitive information under India's new regime](https://chambers.com/articles/s-r-data-sense-and-sensitivity-sensitive-information-under-india-s-new-data-regime)

### Inferences
- For a hackathon demo with consenting teammates as "customers", the privacy exposure is low. Still, opt out of training: use `mip_opt_out=true` on Deepgram, the ElevenLabs Data-use toggle, and the Gladia opt-out.
- For a real kirana deployment, enrolling customers' voices creates voiceprints, which are personal data under DPDP. The shop app would be a data fiduciary. It would need a clear notice and consent, especially for persistent customer voiceprints. Until about May 2027 the SPDI Rules' biometric "sensitive" designation may also apply via Section 43A.
- Two designs minimize biometric data handling: enroll only the shopkeeper (who is also the app user and can consent), and keep customer labels ephemeral per session (Customer-1/2 with no stored voiceprint). On-device matching (Picovoice Eagle or an open-source embedding model) avoids sending voiceprints to a third party.
- With pyannoteAI and Speechmatics, the team controls where voiceprints live. Under pyannoteAI they are client-stored strings, and under Speechmatics they are account-scoped encrypted identifiers. The team then becomes responsible for securing them.

### Gaps
- No ElevenLabs first-party statement was found that explicitly confirms free-tier STT audio is used for training by default. That claim rests on third-party sources.
- Deepgram's default MIP status for free-credit accounts, and the exact price change on opt-out, were not found on official pages.
- AssemblyAI's and Sarvam's training and retention terms were not retrieved.
- No DPDP guidance specific to voice biometrics or voiceprints was found. The notes above come from general legal analyses, not a regulator statement on biometrics.
