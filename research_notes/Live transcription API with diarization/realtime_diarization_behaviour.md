# How realtime speaker diarization behaves on hosted APIs for short conversational turns (ElevenLabs Scribe v3 Live, Speechmatics, Soniox, Deepgram, Azure)

Research date: 2026-11-28. Scope: operational behaviour of streaming diarization for Galla's kirana counter (one laptop mic, 1–4 customers plus the shopkeeper, 1–3 s code-mixed Tamil/Hindi/English turns, a label needed within about 1 s, labels stable for minutes, shopkeeper ideally enrolled). This builds on `research_notes/Speaker voiceprint tool for Galla/hosted_apis.md` and does not repeat its free-tier, pricing or privacy findings.

Source labelling:
- **[Vendor doc]** means the vendor's own documentation or API reference.
- **[Vendor claim]** means vendor marketing or blog material, including benchmarks a vendor publishes about competitors.
- **[Third-party]** means integrator documentation such as LiveKit.
- **[Developer report]** means GitHub discussions and forums.

Developer reports are very sparse for everything except Deepgram. ElevenLabs Scribe v3 Live launched on 10 Nov 2026, and no independent reports on it were found.

## Q1. Which API gives a reliable per-utterance speaker label within about 1 s for 1–3 s turns? (When labels arrive, how fast, whether they are revised, and the tuning knobs)

### Takeaway
No vendor documents or guarantees a reliable speaker label within 1 s for 1–3 s turns, and none publishes speaker-label latency figures.

Each API delivers early labels differently:
- **ElevenLabs `scribe_v3_live`** gives draft labels in partials (possibly `null`), then a separate `diarized_transcript` event per commit. Labels can later be merged.
- **Soniox** puts a `speaker` field on every token, including non-final tokens. Final tokens never change, but endpointing or manual finalize reduces diarization accuracy.
- **Speechmatics** attaches labels to words in finals. Final latency is bounded by `max_delay` (0.7–4 s, default 4 s), and labels are corrected at sentence boundaries.
- **Deepgram** attaches a speaker integer to every word immediately, but Deepgram itself says streaming labels "can't [be revised] later". It has the weakest streaming DER in the one comparative benchmark found.
- **Azure** shows `Unknown` in intermediate results unless an opt-in property is set, and the label is fixed at the end-of-utterance `TRANSCRIBED` event.

Speechmatics (with `max_delay` around 0.7–1 s) and ElevenLabs v3 Live are the most plausible fits. Both still need live testing on kirana-style audio.

### Cited Findings

**ElevenLabs Scribe v3 Live (`model_id=scribe_v3_live`, `diarize=true`)**
- **[Vendor doc]** Labels arrive in three stages:
  - Partial transcripts carry draft `words` with `speaker_id` (`speaker_0`, `speaker_1`, … or `null` while unresolved), and these can change.
  - After each commit, a separate `diarized_transcript` event follows with the same `segment_index`. "Diarization does not delay `committed_transcript`." Correlate the two by `segment_index`, not by text or arrival order.

  [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- **[Vendor doc]** A `diarized_transcript` "is always sent for each commit, even if speaker identification fails." Unresolved IDs are then `null`. `speaker_id` stays `null` until a speaker is identified. The guide gives no minimum audio duration and no latency for the `diarized_transcript` event — [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- **[Vendor doc]** `speakers_merged` events (`from_speaker_id` → `to_speaker_id`) can arrive later. They must be applied in receive order and can chain, and "Speaker IDs are never reused". Earlier labels in partials and diarized transcripts must be rewritten retroactively — [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- **[Vendor doc]** The WebSocket API reference has **no `num_speakers`/`max_speakers` parameter**, so speaker count cannot be capped. Turn segmentation is controlled by these parameters:
  - `commit_strategy`: `manual` (default), `vad` or `turn_prediction`
  - `vad_threshold`
  - `vad_silence_threshold_secs`
  - `min_speech_duration_ms`
  - `min_silence_duration_ms`

  Language parameters are `language_code`, `secondary_languages`, `multilang_mode` (default false) and `include_language_detection`. There is also an error type `insufficient_audio_activity` — [ElevenLabs realtime WebSocket API reference](https://elevenlabs.io/docs/api-reference/speech-to-text/v-1-speech-to-text-realtime.md)
- **[Vendor doc]** Scribe v2 Realtime's median time to committed transcript is about 150 ms, excluding network. No figure is published for v3 Live diarization (from prior notes) — [ElevenLabs models](https://elevenlabs.io/docs/overview/models)
- **[Vendor claim]** Scribe v3 Live has 3.1% DER on the English portion of ElevenLabs' own dataset, against 5.9–7.3% for other realtime models. A third-party tracker notes this is not independent testing — [letsdatascience coverage](https://letsdatascience.com/news/elevenlabs-launches-scribe-v3-and-v3-live-speech-to-text-mod-82ce234a); [nocode.mba tracker](https://www.nocode.mba/ai-release-tracker/releases/elevenlabs-scribe-v3-live)

**Speechmatics realtime (`diarization: "speaker"`)**
- **[Vendor doc]** Each `word` and `punctuation` object gets a `speaker` property:
  - Labels are `S1`, `S2`, … in order of appearance.
  - `UU` means the speaker could not be identified, for example when background noise is transcribed as speech.

  Tuning parameters (`speaker_diarization_config` in `StartRecognition`):
  - `speaker_sensitivity` 0–1, default 0.5; higher values make more unique speakers likely.
  - `prefer_current_speaker`, default false. When true, the previous word's speaker is kept if the new word closely matches, which "may miss short turn changes between similar voices."
  - `max_speakers`, unlimited by default; if set, it must be ≥2.

  [Speechmatics realtime diarization](https://docs.speechmatics.com/speech-to-text/realtime/realtime-diarization)
- **[Vendor doc]** "Speaker labels are corrected at sentence boundaries". For example, a lone S2 word in a sentence of S1 words may be changed to S1. This works only with punctuation enabled, and restricting `permitted_marks` can reduce accuracy — [Speechmatics realtime diarization](https://docs.speechmatics.com/speech-to-text/realtime/realtime-diarization)
- **[Vendor doc]** Raw Realtime API latency settings:
  - `max_delay` is allowed between 0.7 and 4 s, **default 4 s**.
  - `enable_partials` defaults to false; partials are replaced by finals.
  - `max_delay_mode: fixed` trades some accuracy on numbers, currency and dates for lower latency.

  [Speechmatics realtime latency](https://docs.speechmatics.com/features/realtime-latency)
- **[Vendor doc]** The older Voice SDK (`speechmatics-voice`, now **deprecated in favour of Agent STT**) defaulted `max_delay` to 1.0 s and `end_of_utterance_silence_trigger` to 0.5 s. It emitted `ADD_PARTIAL_SEGMENT` and `ADD_SEGMENT` events with a per-segment `speaker_id` — [Speechmatics Voice SDK](https://docs.speechmatics.com/voice-agents/voice-sdk)
- **[Vendor doc]** Agent STT (`pip` package `speechmatics-agent-stt`, `AgentSttAsyncClient`, model `Model.LINDEN_1`) returns transcription "a segment at a time":
  - `AddPartialSegment` is an interim preview, and `AddSegment` is final with a `speaker` label such as S1.
  - Turns close on voice activity by default, or through `TurnDetectionMode.EXTERNAL` plus `client.finalize()`.
  - No latency figure and no language list are given on the quickstart.

  [Speechmatics Agent STT quickstart](https://docs.speechmatics.com/speech-to-text/agent-stt/quickstart)
- **[Third-party]** Integrators default Speechmatics `max_delay` to 1.0 s: LiveKit with partials on, and Pipecat, which notes lower values may hurt accuracy — [LiveKit Speechmatics plugin](https://docs.livekit.io/reference/python/v1/livekit/plugins/speechmatics/index.html); [Pipecat Speechmatics STT](https://docs.pipecat.ai/api-reference/server/services/stt/speechmatics.md)
- **[Vendor claim, from prior notes]** Partials arrive in under 1 s and finals within about 2 s — [Speechmatics EN-Mandarin-Malay-Tamil pack](https://www.speechmatics.com/speech-to-text/english-mandarin-malay-tamil)

**Soniox realtime (`enable_speaker_diarization: true`)**
- **[Vendor doc]** "Each token includes a `speaker` field." Non-final tokens are "Provisional text… may change, disappear, or be replaced". Final tokens are "Confirmed text. Once marked final, it will never change" and are sent only once — [Soniox real-time transcription](https://docs.soniox.com/stt/rt/real-time-transcription); [Soniox diarization concept](https://docs.soniox.com/stt/concepts/speaker-diarization)
- **[Vendor doc]** Realtime diarization trade-offs:
  - It has "Higher speaker attribution errors compared to async mode" and "Temporary speaker switches that stabilize as more context is available."
  - Endpoint detection and manual finalization "force tokens to finalize early" and reduce diarization accuracy. For the highest accuracy, "do not use endpoint detection", and give the model sufficient audio context before finalizing.
  - It supports up to 15 speakers per session, with lower accuracy for "similar voice characteristics".

  [Soniox diarization concept](https://docs.soniox.com/stt/concepts/speaker-diarization)
- **[Vendor doc, via search snippet; exact page not confirmed]** "Speaker assignment lags slightly behind recognition." A non-final token may first return with speaker 0 and shortly after with a valid speaker. A separate-speakers guide reportedly lists `max_num_speakers` up to 20, which conflicts with the 15 above — [Soniox diarization feature page](https://soniox.com/speech-to-text/features/diarization); [Soniox separate speakers guide (returned 404 on fetch)](https://soniox.com/docs/how-to-guides/separate-speakers)
- **[Vendor doc]** Endpoint and timing settings:
  - `max_endpoint_delay_ms` ranges 500–3000, default 2000.
  - `endpoint_sensitivity` ranges −1.0 to 1.0.
  - `endpoint_latency_adjustment_level` ranges 0–3 (`stt-rt-v5` and `stt-rt-v6` only).
  - A `finalize` client message forces pending tokens to final.
  - The current example model is `stt-rt-v6`.

  [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api); [Soniox real-time transcription](https://docs.soniox.com/stt/rt/real-time-transcription)

**Deepgram streaming (`diarize=true`)**
- **[Vendor doc]** "When using diarization for live streaming audio, only the `speaker` value will be returned" per word, with no `speaker_confidence`. Streaming uses the v1 diarizer, and `diarize_model=v2` returns a validation error on streaming — [Deepgram diarization docs](https://developers.deepgram.com/docs/diarization)
- **[Vendor claim, Deepgram blog 2026-06-24]** "Streaming diarization is more constrained than batch":
  - Labels are assigned incrementally and "can't revise them later."
  - The clustering step adds latency that is "more noticeable in streaming."
  - "If label quality matters more than latency, batch processing is the safer default."
  - There is no documented hard upper speaker limit and no speaker-count hint.

  [Deepgram: speaker labels in STT output](https://deepgram.com/learn/speaker-labels-stt-output-formats-configuration-accuracy)
- **[Vendor doc, conflict]** The diarization page accepts `diarize_model=latest|v1` on streaming. A May 2026 changelog says streaming requests with `diarize_model` are rejected with 400 and to use `diarize=true` — [Deepgram diarization docs](https://developers.deepgram.com/docs/diarization); [Deepgram changelog (May 2026)](https://developers.deepgram.com/changelogs/voice-agent-changelog)

**Azure ConversationTranscriber**
- **[Vendor doc]** Speakers are labelled `Guest-1`, `Guest-2`, …. Intermediate `transcribing` events show `Unknown` until the speaker is identified, and "Without intermediate diarization results (if you don't set the `PropertyId.SpeechServiceResponse_DiarizeIntermediateResults` property to "true"), the speaker ID is always 'Unknown.'" The final `transcribed` event carries the label for the completed utterance. Sample outputs show `Unknown` changing to `Guest-N` as an utterance grows. No minimum audio length, latency or speaker cap is documented — [Azure real-time diarization quickstart](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-stt-diarization)
- **[Vendor claim]** The preview needed about 7 s of continuous single-speaker audio before diarization was reliable, and the speaker was "Unknown" otherwise. The GA announcement says Microsoft "removed the limitation of 7 seconds of continuous audio data from a single speaker" — [Azure GA announcement](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/announcing-general-availability-of-real-time-diarization/4147556); [Microsoft Q&A quoting older doc text](https://learn.microsoft.com/en-us/answers/questions/1631718/two-channel-audio-with-live-transcription-and-diar)

**Cross-vendor**
- **[Third-party]** LiveKit's diarization doc says `speaker_id` "is empty when the provider can't attribute an utterance. This is common for interim transcripts and very short utterances." Labels are assigned "in the order it first hears each voice, and they apply only within the current session" — [LiveKit STT diarization](https://docs.livekit.io/agents/models/stt/diarization/)
- **[Vendor claim, competitor benchmark]** pyannoteAI's streaming benchmark (page dated 27 Nov 2026) ran on DIHARD III and scored final output only, without measuring latency. It does not cover ElevenLabs, Soniox or Azure.

  | Provider | DER | Missed speech | Speaker confusion |
  |---|---|---|---|
  | Speechmatics realtime "v2" | 31.3% | 19.7% | 5.5% |
  | Deepgram Nova-3 | 39.1% | 25.3% | 9.3% |
  | AssemblyAI v3 | 39.2% | not extracted | 11.8% |
  | pyannote Live-1 | 19.8% | not extracted | 7.3% |

  [pyannoteAI streaming diarization benchmark](https://www.pyannote.ai/blog/streaming-diarization-benchmark)

### Inferences
- **Label timing:**
  - **Fastest first label (possibly wrong):** Deepgram (word-level, in the stream), Soniox (on non-final tokens) and ElevenLabs (draft on partials).
  - **Fastest stable label:** Soniox final tokens, Speechmatics finals with `max_delay` at 0.7–1.0 s, and the ElevenLabs `diarized_transcript` right after a commit. In every case the stable label must be reconciled against later merges (ElevenLabs) or sentence-boundary corrections (Speechmatics).
  - **Azure:** the label is effectively available only at the end-of-utterance `TRANSCRIBED` event, so its latency depends on the silence-based segmentation.
- **Soniox conflict:** Soniox's guidance not to use endpointing conflicts with Galla's need for fast per-utterance finals. Using `finalize` after each short turn will likely increase misattribution of 1–3 s turns.
- **Speechmatics default:** with the raw-API `max_delay` default of 4 s, the 1 s target cannot be met. Galla should set `max_delay` to about 0.7–1.0 s (optionally `max_delay_mode: fixed`) and turn on `enable_partials` for UI feedback.
- **Benchmark caveat:** the pyannote benchmark is on long DIHARD III recordings, not 1–3 s turns. Its relative ordering (Speechmatics lower confusion than Deepgram) is only weakly informative for kirana audio, and the high missed-speech rates suggest short or quiet speech is often unlabelled.
- **Suggested design for any vendor:** treat each utterance label as provisional for about 1–2 s, assign items to a cart on the provisional label, and allow silent reassignment when a final label, merge or correction arrives.

### Gaps
- No published latency (ms) for any vendor's speaker label, either first-draft or final.
- Not confirmed whether Speechmatics `AddPartialTranscript` words carry `speaker` labels. The diarization page documents `speaker` on words in transcripts generally, and `channel` on both partial and final messages.
- Not confirmed whether Deepgram interim results (`is_final=false`) carry speaker labels, or whether those labels differ from the final result for the same audio.
- Minimum audio per speaker before a label is given is undocumented for ElevenLabs, Speechmatics, Soniox and Deepgram. Azure's preview-era 7 s requirement was reportedly removed at GA, but no replacement figure is given.
- The Soniox speaker cap conflicts (15 vs `max_num_speakers` up to 20), and the separate-speakers guide returned 404.
- No independent short-turn (1–3 s) diarization benchmark exists for any of these APIs, and none for Indian languages.

## Q2. Which API supports enrolling a known speaker in realtime, and how many enrolled speakers?

### Takeaway
Of the five, only **Speechmatics** supports realtime speaker identification against enrolled voices. It allows up to 50 identifiers per session, enrollment from 5–30 s clips, and enrolled speakers labelled with your own text while unknown speakers still get S1/S2. Its `max_speakers` cap applies only to the non-enrolled speakers. ElevenLabs, Soniox and Deepgram document no enrollment in realtime. Azure removed Speaker Recognition on 30 Sep 2025.

### Cited Findings
- **[Vendor doc] Speechmatics enrollment within a realtime session.** Run diarization (`"speaker"`) on audio where the target speaks alone. Then:
  - Send `{"message": "GetSpeakers", "final": true}`, or set `speaker_diarization_config.get_speakers: true` to receive identifiers when the stream ends.
  - Alternatively, send `final: false` mid-stream to get identifiers "generated up to the request". In that case, wait for at least one `AddTranscript` first to avoid empty results.
  - The server replies with `SpeakersResult`, which contains `speakers: [{label: "S1", speaker_identifiers: [...]}, ...]`.

  [Speechmatics realtime speaker identification](https://docs.speechmatics.com/speech-to-text/realtime/speaker-identification)
- **[Vendor doc] Speechmatics identification.** Pass `speaker_diarization_config.speakers: [{"label": "Alice", "speaker_identifiers": ["<id1>", "<id2>"]}, ...]`.
  - "Enrolled speakers are tagged with their `label`… Other speakers keep internal labels such as `S1`."
  - `max_speakers` "applies only to non-enrolled speakers" (10 enrolled plus `max_speakers: 10` allows 10 more generic speakers).
  - Lower `speaker_sensitivity` makes a voice more likely to match an enrolled speaker rather than become a new generic one; the example uses 0.4.
  - All diarization options work together with identification.

  [Speechmatics realtime speaker identification](https://docs.speechmatics.com/speech-to-text/realtime/speaker-identification)
- **[Vendor doc] Speechmatics limits:**
  - Enrollment uses 5–30 s clips, ideally solo, and ideally several clips under varied conditions.
  - "A maximum of 50 speaker identifiers across all speakers can be configured per session."
  - Not supported by Melia 1 and Oak 1.
  - Identifiers are tied to the model that generated them; mismatched ones "are ignored with a warning" and must be regenerated after model updates.
  - Labels must not reuse reserved labels (UU, S1, S2).
  - "Using fewer speaker IDs gives better accuracy," and providing identifiers can also improve diarization accuracy.

  [Speechmatics speaker identification overview](https://docs.speechmatics.com/speech-to-text/features/speaker-identification)
- **[Vendor doc]** The deprecated Speechmatics Voice SDK exposed this as `known_speakers` (`SpeakerIdentifier` objects). It also had `focus_speakers` / `ignore_speakers` with `focus_mode` `RETAIN` (non-focused speakers marked `is_active: false`) or `IGNORE` (dropped). Ignored speakers don't trigger turn detection — [Speechmatics Voice SDK](https://docs.speechmatics.com/voice-agents/voice-sdk)
- **[Vendor doc] ElevenLabs.** The realtime WebSocket parameter list has no speaker-library or enrollment parameter. `infer_speaker_names` only names speakers from conversational cues and sends a `speaker_names` event with the full map whenever it changes — [ElevenLabs realtime WebSocket API reference](https://elevenlabs.io/docs/api-reference/speech-to-text/v-1-speech-to-text-realtime.md); [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- **[Vendor doc] Soniox.** The diarization concept page does not mention speaker identification or enrollment — [Soniox diarization concept](https://docs.soniox.com/stt/concepts/speaker-diarization)
- **[Vendor doc] Deepgram.** Streaming returns numeric `speaker` only — [Deepgram diarization docs](https://developers.deepgram.com/docs/diarization)
- **[Vendor doc] Azure.** The quickstart describes speaker IDs as "a generic identifier assigned to each conversation participant by the service during the recognition." Speaker Recognition was retired 30 Sep 2025 (prior notes) — [Azure real-time diarization quickstart](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-stt-diarization); [Azure speaker recognition page](https://learn.microsoft.com/en-us/azure/cognitive-services/speaker-recognition/home)
- **[Third-party]** "A speaker label tells you that two utterances came from the same voice, not who that person is" — [LiveKit STT diarization](https://docs.livekit.io/agents/models/stt/diarization/)

### Inferences
- **Shopkeeper enrollment on Speechmatics:** enroll the shopkeeper once with a dedicated realtime session (solo speech plus `get_speakers: true`), store the identifier, and pass `speakers: [{"label": "Shopkeeper", ...}]` on every session. Customers then appear as S1/S2/…. Setting `max_speakers` to 4 would cap customers without capping the shopkeeper.
- **Possible label carry-over across reconnects (untested):** `GetSpeakers(final:false)` can be called mid-session. Galla could periodically harvest identifiers for S1/S2 customers, and after a reconnect or session restart, re-inject them as `{"label": "Customer-1", ...}`. This could keep customer labels stable across sessions. It relies on clips of a few seconds producing usable identifiers, but the documented guidance is 5–30 s per clip, so short-turn customers may not yield good identifiers.
- **Non-Speechmatics options:** shopkeeper identification must be done client-side, for example by mapping the first `speaker_N` heard after the app starts, or with a local voiceprint model run on each utterance's audio.

### Gaps
- Whether Speechmatics realtime speaker ID works with Tamil, Hindi or the `en_ta` bilingual pack is not stated; the examples are all `language: "en"`, `model: "enhanced"`. It is also unclear whether Agent STT (`LINDEN_1`) supports known speakers.
- No documented minimum audio before an enrolled speaker is matched in realtime, and no published identification accuracy (FAR/FRR).
- How many identifiers a mid-session `GetSpeakers(final:false)` returns for speakers with only a few seconds of speech is not documented.

## Q3. What failure modes do developers report (label flips, merging similar voices, splitting one voice, labels only on finals, latency spikes)?

### Takeaway
Independent developer reports are scarce. Only Deepgram has a substantive public thread, describing everything collapsing to `speaker 0` and staff calling diarization "hit or miss". Most known failure modes come from vendors' own caveats:
- draft labels that flip (ElevenLabs, Soniox)
- `null`/`Unknown`/empty labels on short or interim speech (ElevenLabs, Azure, LiveKit's cross-vendor note)
- over-splitting fixed by later merges (ElevenLabs `speakers_merged`)
- missed short turn changes between similar voices (Speechmatics `prefer_current_speaker`; Soniox similar voices)
- lone-word relabeling at sentence boundaries (Speechmatics)
- accuracy loss when forcing early finalization (Soniox)

No reports were found on ElevenLabs v3 Live; it launched 18 days ago.

### Cited Findings
- **[Developer report]** Deepgram GitHub Discussion #1068 (Jan 2025, nova-2 and enhanced; mode not stated, apparently prerecorded):
  - Diarization "outputs all utterances as speaker 0" on some files.
  - A test with two similar AI-generated female voices failed where AssemblyAI succeeded.
  - Staff reply (Feb 2025): "Diarization can be hit or miss"; recommended multichannel.
  - July 2025: "currently don't have a timeline" for the improved model.
  - A March 2026 follow-up got no reply.

  [Deepgram discussion #1068](https://github.com/orgs/deepgram/discussions/1068)
- **[Vendor claim]** Deepgram streaming labels "can't [be revised] later", so later audio can contradict earlier assignments. Overlap increases confusion — [Deepgram: speaker labels in STT output](https://deepgram.com/learn/speaker-labels-stt-output-formats-configuration-accuracy)
- **[Third-party]** Empty speaker IDs are "common for interim transcripts and very short utterances", and "Similar voices, overlapping speech, and noisy audio can merge or split speakers" — [LiveKit STT diarization](https://docs.livekit.io/agents/models/stt/diarization/)
- **[Vendor doc]** ElevenLabs failure and recovery behaviour:
  - `null` speaker IDs when identification fails.
  - `speakers_merged` events (chained merges, IDs never reused) show that the system first over-splits and then merges retroactively.
  - Diarization "cannot be combined with `filter_background_audio`" (`invalid_request` closes the connection), so background-noise filtering must be off when diarizing.

  [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- **[Vendor doc]** Soniox lists "Temporary speaker switches that stabilize as more context is available", higher realtime attribution errors than async, lower accuracy with similar voices, and lower accuracy when endpointing or manual finalize forces early finals — [Soniox diarization concept](https://docs.soniox.com/stt/concepts/speaker-diarization)
- **[Vendor doc]** Speechmatics failure modes:
  - `prefer_current_speaker=true` "may miss short turn changes between similar voices".
  - Lone words get relabeled to the sentence majority speaker.
  - `UU` appears when noise is transcribed as speech.
  - Disabling punctuation hurts diarization.

  [Speechmatics realtime diarization](https://docs.speechmatics.com/speech-to-text/realtime/realtime-diarization)
- **[Vendor doc]** Azure intermediate results show `Unknown` early in an utterance, or always if `DiarizeIntermediateResults` is not set — [Azure real-time diarization quickstart](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-stt-diarization)
- **[Vendor claim, competitor benchmark]** High "missed speech" in streaming diarization (Deepgram 25.3%, Speechmatics 19.7%). pyannote also says that other providers' "coverage dropped on the hardest material" — [pyannoteAI streaming diarization benchmark](https://www.pyannote.ai/blog/streaming-diarization-benchmark)

### Inferences
- For the kirana setting, the most likely failures are:
  - (a) the first one or two utterances from a new customer getting `null`/`Unknown`/draft labels or being lumped with the shopkeeper;
  - (b) two customers of similar age and gender being merged;
  - (c) one customer split into two IDs, then merged later on ElevenLabs;
  - (d) very short "haan"/"illa" turns attributed to the previous speaker. Speechmatics sentence-boundary correction and `prefer_current_speaker` both push this way.
- For cart assignment, a label flip is cheaper to handle than a missing label. Galla's UI should support "move last item to other cart".

### Gaps
- No Reddit, Discord or GitHub reports were found for ElevenLabs `scribe_v3_live` diarization, Soniox realtime diarization, Speechmatics realtime diarization, or Azure ConversationTranscriber label flips. Searches surfaced only vendor documentation.
- No reports quantify latency spikes for diarized streams on any vendor.

## Q4. Which APIs expose per-word speaker labels with confidence scores?

### Takeaway
Per-word or per-token speaker labels are available on ElevenLabs (`words[].speaker_id`), Speechmatics (`speaker` on each word and punctuation), Soniox (`speaker` on each token) and Deepgram (`speaker` on each word). **None of the five documents a speaker-attribution confidence score in streaming.** Deepgram explicitly omits `speaker_confidence` in streaming. The confidence-like fields that exist are transcription confidence, not speaker confidence. Azure labels per utterance (`Guest-N`), not per word, in the pages fetched.

### Cited Findings
- **[Vendor doc]** ElevenLabs diarized words carry `speaker_id` plus `start`, `end`, `type`, `logprob` and `characters`. `logprob` is listed without explanation and appears to be token log-probability, not speaker confidence — [ElevenLabs realtime diarization guide](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)
- **[Vendor doc]** Soniox token fields are `text`, `start_ms`, `end_ms`, `confidence` (0.0–1.0, for the token text), `is_final`, `speaker` and `language` — [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api)
- **[Vendor doc]** Speechmatics puts `speaker` on each word and punctuation result. Identified speakers appear as the custom label in `alternatives[].speaker` — [Speechmatics realtime diarization](https://docs.speechmatics.com/speech-to-text/realtime/realtime-diarization); [Speechmatics realtime speaker identification](https://docs.speechmatics.com/speech-to-text/realtime/speaker-identification)
- **[Vendor doc]** Deepgram streaming returns "only the `speaker` value", with no `speaker_confidence`; that field is batch-only — [Deepgram diarization docs](https://developers.deepgram.com/docs/diarization); [Deepgram: speaker labels in STT output](https://deepgram.com/learn/speaker-labels-stt-output-formats-configuration-accuracy)
- **[Vendor doc]** Azure `transcribed` events give one speaker ID per utterance — [Azure real-time diarization quickstart](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-stt-diarization)
- **[Vendor doc, for contrast; from prior notes]** AssemblyAI streaming gives a turn-level `speaker_confidence`, and `PENDING` for turns of about 1 s or less — [AssemblyAI streaming diarization](https://www.assemblyai.com/docs/streaming/speaker-diarization)

### Inferences
- Galla must build its own label-confidence heuristic:
  - the share of an utterance's words carrying the majority label;
  - whether a label was `null`/`UU`/`Unknown` or changed between partial and final;
  - whether a merge or correction arrived later;
  - optionally, a local voiceprint similarity score.

### Gaps
- It was not confirmed whether Speechmatics `alternatives[].confidence` is affected by diarization, or whether any hidden speaker-confidence field exists in Speechmatics or Soniox payloads.

## Q5. Session limits, reconnect behaviour, protocol and language interplay (do labels survive a reconnect?)

### Takeaway
All five run over a persistent connection. Four are WebSocket APIs; Azure is reached through the Speech SDK. Labels are session-scoped everywhere, with one documented exception: **Soniox's reconnect feature keeps "the same speakers"** across a dropped connection within the idle-timeout window. On every other API, a new connection restarts labelling from S1 / `speaker_0` / Guest-1. Speechmatics is the only one where re-injected identifiers could restore labels after a reconnect.

Session caps:
- Speechmatics: 48 h
- Soniox: 300 min of audio per stream
- ElevenLabs: undocumented, but a `session_time_limit_exceeded` error exists
- Deepgram and Azure: not verified

Diarization is language-agnostic in principle. ElevenLabs needs `multilang_mode`. Soniox applies diarization to all languages. Deepgram's `language=multi` plus streaming `diarize=true` is plausible but unconfirmed. The examples for Speechmatics speaker ID and Azure diarization are English-only.

### Cited Findings

**ElevenLabs**
- **[Vendor doc]** Connection details:
  - **Endpoint:** `wss://api.elevenlabs.io/v1/speech-to-text/realtime`. Regional hosts include `api.us.elevenlabs.io`, `api.eu.residency.elevenlabs.io`, `api.in.residency.elevenlabs.io` (India) and `api.sg.residency.elevenlabs.io`.
  - **Auth:** `xi-api-key` header, or `token` (a single-use token for client-side use).
  - **Audio:** `pcm_8000`…`pcm_48000` or `ulaw_8000` (default `pcm_16000`), sent as base64 in `input_audio_chunk` messages (`audio_base_64`, `commit` flag, `sample_rate`). `previous_text` is allowed only in the first chunk.
  - **Keepalive:** `keepalive_interval_ms` ranges 500–10000.
  - **Errors:** include `session_time_limit_exceeded`, `commit_throttled`, `queue_overflow` and `insufficient_audio_activity`.
  - **Session length:** no maximum session duration is stated.

  [ElevenLabs realtime WebSocket API reference](https://elevenlabs.io/docs/api-reference/speech-to-text/v-1-speech-to-text-realtime.md)
- **[Vendor doc]** "A single use token automatically expires after 15 minutes", and the token type is `realtime_scribe`. It is unclear whether an open socket survives past 15 minutes — [ElevenLabs client-side streaming](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/client-side-streaming.md)
- **[Vendor doc]** Language parameters are `language_code`, `secondary_languages`, `multilang_mode` and `include_language_detection`. The diarization guide says nothing on how diarization interacts with them — [ElevenLabs realtime WebSocket API reference](https://elevenlabs.io/docs/api-reference/speech-to-text/v-1-speech-to-text-realtime.md)

**Speechmatics**
- **[Vendor doc]** Sessions last up to 48 h. A session is ended if no `AddAudio` is sent for 1 h, or if no audio or ping/pong arrives for 3 min, with an in-band error then close code 1008 — [Speechmatics realtime limits](https://docs.speechmatics.com/speech-to-text/realtime/limits)
- **[Vendor doc]** Browser auth uses a temporary key from `POST /v1/jwts`, passed as `wss://global.rt.speechmatics.com/v2?jwt=<temporary-key>`. The doc example TTL is 60 s for starting sessions; no documented maximum was found — [Speechmatics authentication](https://docs.speechmatics.com/introduction/authentication); [Speechmatics JS authentication](https://docs.speechmatics.com/sdk/javascript-authentication)
- **[Vendor doc]** SDKs: JS `@speechmatics/real-time-client` (8.4.0 seen on unpkg) and `@speechmatics/auth`; Python `speechmatics-rt`; Agent STT Python `speechmatics-agent-stt`. The Voice SDK is deprecated — [unpkg real-time-client 8.4.0](https://unpkg.com/@speechmatics/real-time-client@8.4.0/dist/index.d.ts); [speechmatics-rt listing](https://simple-repository.app.cern.ch/project/speechmatics-rt); [Speechmatics Agent STT quickstart](https://docs.speechmatics.com/speech-to-text/agent-stt/quickstart); [Speechmatics Voice SDK](https://docs.speechmatics.com/voice-agents/voice-sdk)
- **[Vendor doc]** Channel diarization allows at most 2 channels on SaaS, and `channel_and_speaker` labels are per channel. Legacy `speaker_change` was removed in July 2024 — [Speechmatics realtime diarization](https://docs.speechmatics.com/speech-to-text/realtime/realtime-diarization)

**Soniox**
- **[Vendor doc]** Connection details:
  - **Endpoint:** `wss://stt-rt.soniox.com/transcribe-websocket`, model `stt-rt-v6`.
  - **Audio:** `audio_format` `auto` (aac, flac, mp3, ogg, wav, webm) or raw PCM, mulaw or alaw, with `sample_rate` and `num_channels`.
  - **Limits:** up to 300 min of audio per stream (413 `max_duration_reached`); max 2,097,144 bytes of audio per message; 8000-token context.
  - **Idle timeout:** `idle_timeout_ms` ranges 3000–20000, default 20000. Pings are `{"type":"ping","id":N}`.
  - **Browser keys:** temporary API keys exist with a `max_session_duration_seconds` cap.

  [Soniox WebSocket API reference](https://docs.soniox.com/stt/api-reference/websocket-api)
- **[Vendor doc]** Language settings are `language_hints`, `language_hints_strict` and `enable_language_identification`, which adds a `language` field per token. Realtime covers "all 60+ languages". Diarization is "available for all supported languages". Code-switching is not specifically discussed — [Soniox real-time transcription](https://docs.soniox.com/stt/rt/real-time-transcription); [Soniox diarization concept](https://docs.soniox.com/stt/concepts/speaker-diarization)
- **[Vendor doc] Reconnect.** With `enable_reconnect: true`, the server sends `reconnect_token` and `reconnect_url`. On a drop, the client opens `reconnect_url`, sends `reconnect {reconnect_token, last_seq}` first, receives `reconnected {reconnect_token, last_request}`, and resends buffered messages. Behaviour and limits:
  - The stream "stays one stream, with one transcript, the same speakers and one bill."
  - The reconnect window is one idle timeout.
  - Temporary keys can reconnect after expiry.
  - A reconnect takes no extra concurrency slot.
  - It "doesn't reset the stream duration limit."

  [Soniox stream reconnect](https://docs.soniox.com/stt/rt/stream-reconnect)
- **[Vendor claim]** Realtime diarization is included in the $0.12/h realtime rate (from search snippet) — [Soniox diarization feature page](https://soniox.com/speech-to-text/features/diarization)

**Deepgram**
- **[Vendor doc]** Nova-3 multilingual (`model=nova-3&language=multi`) is available for streaming — [Deepgram changelog 2025-03-31](https://developers.deepgram.com/changelog/2025/3/31)
- **[Vendor doc]** Streaming diarization should use `diarize=true` — [Deepgram changelog (May 2026)](https://developers.deepgram.com/changelogs/voice-agent-changelog)
- **[Vendor claim, competitor]** Soniox says Deepgram "doesn't support diarization in multilingual settings" (from prior notes) — [Soniox vs Deepgram, Hindi](https://soniox.com/compare-stt/soniox-vs-deepgram/hindi)
- **[Third-party]** Deepgram diarization in Node.js works through LiveKit Inference; the Python plugin uses `enable_diarization=True` — [LiveKit STT diarization](https://docs.livekit.io/agents/models/stt/diarization/)

**Azure**
- **[Vendor doc]** Real-time diarization works only through the Speech SDK (Python, C#, C++, Java, Go, and JS `microsoft-cognitiveservices-speech-sdk`). The quickstart's JS sample is Node.js with a WAV file and has no browser example. "The speech to text REST API for short audio doesn't support real-time diarization." The language is set via `SpeechRecognitionLanguage`, and the docs do not list which locales support diarization — [Azure real-time diarization quickstart](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-stt-diarization)

### Inferences
- **Reconnect handling:** Soniox is the only API with a documented label-preserving reconnect. On the others, Galla should keep its own mapping, for example "cart A ↔ last-known speaker", and reconcile it after a reconnect. Galla could use Speechmatics identifiers, a local voiceprint, or simply "new session ⇒ ask shopkeeper to confirm cart".
- **Session length is not a constraint:** a kirana session of minutes is far below every documented cap (48 h Speechmatics, 300 min Soniox). The practical risk is idle timeouts: Soniox 20 s maximum, and Speechmatics 3 min without audio or ping. Galla should keep sending audio or pings between customers instead of gating the stream entirely with local VAD.
- **Language and diarization:**
  - For ElevenLabs, use `multilang_mode=true` with `secondary_languages` restricted to Tamil, Hindi and English, together with `diarize=true`.
  - For Deepgram, `language=multi` plus `diarize=true` must be live-tested, because of the competitor's claim and the lack of a combined doc.
  - For Speechmatics, speaker ID with the `en_ta` pack is unverified, and there is no Hindi-English pack (prior notes).

### Gaps
- Not verified this pass: Deepgram streaming session limits, idle-timeout and KeepAlive behaviour, temporary-token flow, and whether interim results carry speaker labels.
- Azure ConversationTranscriber session limits, diarization locale coverage (hi-IN, ta-IN), behaviour with auto language identification, and browser support were not retrieved.
- ElevenLabs: whether an open socket outlives the 15-minute single-use token, the actual session time limit, and whether `multilang_mode` affects diarization quality.
- Whether Speechmatics or ElevenLabs labels can be resumed after a reconnect by any mechanism other than Speechmatics identifier re-injection; the injection approach is an untested inference.
- Soniox free-tier and signup credit terms were not researched; the prior notes do not cover Soniox pricing for free use.
