# Local Voiceprints Still Beat Every Live API

Narrowing Galla to a Hindi and Hindi-English demo still leaves no hosted streaming API that meets all its requirements on free credits, so the answer is still not to switch. Dropping Tamil reopens six APIs that label speakers live.

**Speechmatics ranks first.** It is the only API that enrolls the shopkeeper as a known voice inside a live session while still labelling customers S1, S2 and so on, and its $100 credit needs no card. Its Hindi accuracy has never been independently tested, and it has no Hindi-English pack.

**AWS Transcribe streaming ranks second.** It has the best independent Hindi score of any live-labelling API: **6.8% error on Voice of India**, close to Sarvam's 5.0–6.2%. Its own docs use a Hindi-English speaker as the multi-language example. It has no enrollment, though, and signup likely needs a card.

**ElevenLabs `scribe_v3_live` ranks third.** It scored 7.7% on Hindi as v2 and switches languages mid-sentence. Its speaker labels are anonymous, can arrive as `null` or be merged later, and run on a 2.5–4.5 h non-commercial allowance.

AssemblyAI, Azure and Deepgram follow. AssemblyAI returns `PENDING` labels on turns of about a second. Azure keeps diarization out of its free-tier table. Deepgram offers the easiest $200 credit, but its Hindi error is roughly double AWS's and its live diarization scored worst in both competitor-run benchmarks.

Tamil was never the reason the APIs lost; speaker identity was. That is why the earlier plan, local CAM++ voiceprints with Sarvam streaming transcription, still wins on label latency, session-long label stability, shopkeeper enrollment and Hindi accuracy. Its costs are build effort and the fact that nobody has yet tested CAM++ on Hindi voices. Keep it, and spend a two-hour spike on Speechmatics' Hindi model as the hosted fallback for the speaker layer, with AWS as the backup.

## Hindi reopens six APIs, but none passes all five tests

Galla needs five things at once. It needs streaming transcription of Hindi with English item names mixed in, and a speaker label for each 1–3 s turn within about a second. Those labels must hold for the whole session so each customer keeps one cart. Ideally the shopkeeper is enrolled as a known voice. And it all has to run on free tiers or signup credits that can be obtained before the 30 Nov deadline.

Most vendors still fail the label test outright. Google's Chirp 3 diarizes only in `Recognize` and `BatchRecognize`, not `StreamingRecognize` ([Google Chirp 3 docs](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3)). Its `gemini-3.5-transcribe-live` handles Hindi code-switching, but "speaker diarization is not supported in live streaming sessions" ([Gemini live transcription](https://aistudio.google.com/docs/live-api/live-transcribe.md.txt)). OpenAI's `gpt-live-transcribe` "doesn't return … speaker labels" ([OpenAI realtime transcription](https://developers.openai.com/api/docs/guides/realtime-transcription)). Gladia's live API has no diarization parameter ([Gladia live init](https://docs.gladia.io/api-reference/v2/live/init)). Rev.ai's streaming has no Hindi ([Rev.ai streaming](https://docs.rev.ai/api/streaming/requests/)).

The Indian vendors fail on the same point. Sarvam's realtime WebSocket has no speaker field ([Sarvam realtime WS](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe/realtime/ws)), and neither does Gnani's ([Gnani STT WebSocket](https://docs.gnani.ai/api/STT/stt-websocket.md)). Smallest.ai offers streaming labels only as "enterprise-only … contact sales" ([Smallest diarization docs](https://docs.smallest.ai/models/documentation/speech-to-text-pulse/features/diarization)). Soniox suits Hindi well, scoring 6.2% on FLEURS in AssemblyAI's run ([AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)), but it stays out on cost: it "will no longer offer free credits" to new API users ([Soniox blog](https://soniox.com/blog/2025-10-27-free-credits-update-for-soniox-api)).

That leaves six candidates. Deepgram and AssemblyAI were ruled out before only because of Tamil, so they are back in:

| Requirement | Speechmatics | AWS Transcribe | ElevenLabs v3 Live | AssemblyAI 3.7 Realtime | Azure | Deepgram Nova-3 |
|---|---|---|---|---|---|---|
| Label within ~1 s | Only with `max_delay` at 0.7–1 s (default 4 s) | Per item; latency unpublished | Draft labels, possibly `null`; final label after each commit | Per turn; turns of ~1 s or less return `PENDING` | `Unknown` until the utterance ends | Per word, immediately |
| Stable for the session | Lone words relabelled at sentence boundaries; enrolled label survives reconnect | Session-scoped | Merged after the fact; reset on reconnect | First 1–2 turns may be misassigned; hard `max_speakers` cap | Session-scoped | Never revised, even when wrong |
| Shopkeeper enrollment | **Yes** | No | No | No | No | No |
| Hindi plus English | Hindi-only model; no Hindi-English pack | One language per segment of at least 1 s | Switches mid-sentence | Code-switching on by default | No switching within a sentence | `multi` mode; not confirmed to work with diarization |
| Free by 30 Nov | $100, no card | $100–200 credits; card likely | 2.5–4.5 h, non-commercial | $50, no card | Diarization absent from free-tier table | $200, no card |

Sources: the vendor documentation cited in the sections below.

## Speechmatics and AWS lead a Hindi demo for different reasons

**Speechmatics is the only API that knows the shopkeeper's voice.** Enrollment is its own short session. The shopkeeper speaks alone for 5–30 s, and a `GetSpeakers` request returns identifiers. Every later session passes those as `speakers: [{"label": "Shopkeeper", "speaker_identifiers": [...]}]`. From then on, "enrolled speakers are tagged with their `label` … Other speakers keep internal labels such as `S1`." The `max_speakers` cap "applies only to non-enrolled speakers," so Galla can cap customers at four without ever capping the shopkeeper. A lower `speaker_sensitivity` (the docs use 0.4) pushes borderline voices toward the enrolled profile rather than into a new speaker ([Speechmatics realtime speaker ID](https://docs.speechmatics.com/speech-to-text/realtime/speaker-identification)). This settles an open question from the earlier research: unknown customers do get S1/S2 labels next to the enrolled shopkeeper. Identifiers are tied to the model version, a session holds at most 50, and the Melia 1 and Oak 1 models do not support them ([Speechmatics speaker ID overview](https://docs.speechmatics.com/speech-to-text/features/speaker-identification)).

Latency can be tuned into range, at a cost. Realtime `max_delay` accepts 0.7–4 s and **defaults to 4 s**. The `fixed` delay mode lowers latency further but "trades some accuracy on numbers, currency and dates" ([Speechmatics realtime latency](https://docs.speechmatics.com/features/realtime-latency)), which is the wrong trade for a billing app. Galla would set `max_delay` near 0.7–1.0 s and leave the mode flexible. Labels then arrive about a second after each word plus network time, at the edge of the budget.

Labels can also move after they arrive. Speechmatics corrects them at sentence boundaries, and its `prefer_current_speaker` option "may miss short turn changes between similar voices" ([Speechmatics realtime diarization](https://docs.speechmatics.com/speech-to-text/realtime/realtime-diarization)). Both nudge a quick "haan" toward whoever spoke before. On the plus side, sessions run up to 48 h and survive an hour without audio as long as pings flow every three minutes ([Speechmatics limits](https://docs.speechmatics.com/speech-to-text/realtime/limits)), so customer labels can outlast a lull.

**Hindi is where Speechmatics is weakest.** Its language list has a monolingual Hindi model but **no Hindi-English pack** ([Speechmatics languages](https://docs.speechmatics.com/speech-to-text/languages)). Every speaker-identification example in the docs uses English, so identification with Hindi is undocumented. Its only Hindi accuracy figure is its own 5.76% on FLEURS ([Speechmatics Hindi](https://www.speechmatics.com/speech-to-text/hindi)), which is read speech. Voice of India shows that FLEURS rankings invert on real Indian speech ([Voice of India](https://arxiv.org/pdf/2604.19151)).

Its diarization evidence is better, though English-only and competitor-run. Speechmatics Enhanced scored **22.2% DER (diarization error rate)** in AssemblyAI's realtime table, behind only AssemblyAI and Azure ([AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)). It also had the **lowest speaker confusion, 5.5%**, in pyannoteAI's streaming benchmark, while missing 19.7% of speech ([pyannoteAI benchmark](https://www.pyannote.ai/blog/streaming-diarization-benchmark)). The $100 credit lasts 12 months and needs no card. Realtime audio is not stored unless you opt in ([Speechmatics pricing](https://www.speechmatics.com/pricing)). At the $0.80/h Enhanced rate the credit covers roughly 125 hours.

**AWS Transcribe streaming is the accuracy pick among live-labelling APIs.** It streams `hi-IN` and `en-IN` ([AWS supported languages](https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html)), and every streamed item carries a `Speaker` field and a `Stable` flag ([StartStreamTranscription](https://docs.aws.amazon.com/transcribe/latest/APIReference/API_streaming_StartStreamTranscription.html)). Its own multi-language example is "a bilingual speaker who is alternating between US English … and Hindi." That mode still needs "a minimum of one second of speech to identify the language" and transcribes each segment in one language ([AWS streaming language ID](https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-stream.html)). No documentation says whether it works together with diarization.

On Hindi, AWS scored **6.8% on Voice of India**, against 5.0–6.2% for Sarvam and 7.7% for Scribe. In the Indic DiarBench diarization benchmark it posted a **Hindi speaker-attributed error (cpWER) of 37** and **overall DER of 23.5**, second only to Sarvam ([Indic DiarBench](https://arxiv.org/pdf/2607.23808)). Its weaknesses are short and noisy audio. Its error nearly doubles from 10.45% on clips over 5 s to 18.74% under 2 s ([Voice of India](https://arxiv.org/pdf/2604.19151)), and it rose from 12.2 to 36.8 between curated and in-the-wild audio in the partly Sarvam-authored Vimarsha benchmark ([Vimarsha](https://arxiv.org/abs/2609.24199)).

AWS also has no enrollment and publishes no label latency. New accounts get $100–200 of credit on a Free plan on which some services may be unavailable ([AWS free tier](https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan)), and signup likely needs a card. The choice between the two leaders therefore comes down to one test. If Speechmatics' Hindi model mangles English item names on the team's clips, AWS becomes the better hosted option, provided an account can be opened in time.

## ElevenLabs, AssemblyAI, Azure and Deepgram each fail one test badly

**ElevenLabs `scribe_v3_live` handles Hinglish best but labels speakers least reliably.** Its multilingual mode follows Hindi-English switches mid-sentence. AssemblyAI measured it at 9.3% on FLEURS Hindi ([AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)), and the vendor claims 36% lower Hindi semantic error than its previous realtime model ([Scribe v3 blog](https://elevenlabs.io/blog/scribe-v3)).

Its speaker labels are the problem. Draft labels on partial transcripts may be `null`. The `diarized_transcript` sent after each commit "is always sent … even if speaker identification fails," in which case its labels are also `null`. Later `speakers_merged` events rewrite earlier labels, and "Speaker IDs are never reused," so one customer split in two forces Galla to merge two carts after the fact. Diarization also cannot be combined with `filter_background_audio` ([ElevenLabs realtime diarization](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/diarization)). There is no `max_speakers` cap and no enrollment ([ElevenLabs WebSocket reference](https://elevenlabs.io/docs/api-reference/speech-to-text/v-1-speech-to-text-realtime.md)).

In Indic DiarBench, the older Scribe had **15.3% speaker confusion**, the highest of the transcription APIs tested. The free allowance of 2.5–4.5 h bills silence and carries no commercial licence ([ElevenLabs pricing](https://elevenlabs.io/pricing/api), [ElevenLabs help](https://help.elevenlabs.io/hc/en-us/articles/13313564601361)). Diarization needs a continuous stream, so an open counter mic uses up that allowance hour for hour.

**AssemblyAI has the best-documented label mechanics and the weakest independent Hindi evidence.** Its streaming models code-switch across 32 languages including Hindi, on by default ([AssemblyAI multilingual streaming](https://www.assemblyai.com/docs/streaming/multilingual-transcription.md)). It is the only API here that returns a `speaker_confidence` per turn on a live stream. It also accepts a hard `max_speakers` cap of 1–10.

Its own docs warn that turns of about a second or less return `PENDING` because the model needs roughly a second of audio to build a voiceprint, and that "the first 1–2 turns" of a session may be misassigned ([AssemblyAI streaming diarization](https://www.assemblyai.com/docs/streaming/speaker-diarization)). Independent tests are unkind, though they may predate its current realtime model. AssemblyAI Universal scored **19.3% on Voice of India Hindi**, about three times Sarvam's error. It also had the highest diarization error of any transcription API in Indic DiarBench (40.5 DER). Its own benchmark puts its realtime English DER at a field-leading 16.7%, but that is self-reported. The $50 credit needs no card, though free accounts can open only 5 new streams a minute ([AssemblyAI pricing](https://www.assemblyai.com/pricing)).

**Azure is a solid diarizer behind a gated free tier.** It posted the best English realtime DER among the systems AssemblyAI tested, 20.4%. On Hindi it scored 11.4% on Voice of India and trailed both Sarvam and Google in the Vaani Hindi benchmark ([Vaani](https://arxiv.org/html/2606.21408v2)). Its continuous language identification "doesn't support changing languages within the same sentence" ([Azure language identification](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-identification)). Diarization is listed as a paid add-on and does not appear in the F0 free-tier table ([Azure pricing](https://azure.microsoft.com/en-us/pricing/details/speech/)). No page confirms Hindi diarization. In Indic DiarBench it missed 24.4% of speech because of conservative voice detection, a direct risk for short counter turns.

**Deepgram has the easiest credits and the weakest live labels.** It offers $200 that never expires, with no card ([Deepgram pricing](https://deepgram.com/pricing)), and a `multi` mode for Hindi-English. But its live stream returns "only the `speaker` value" per word, with no confidence, from an older diarizer than its batch API uses ([Deepgram diarization docs](https://developers.deepgram.com/docs/diarization)). Deepgram itself says streaming labels "can't [be revised] later" ([Deepgram blog](https://deepgram.com/learn/speaker-labels-stt-output-formats-configuration-accuracy)). Its live diarization scored worst in both competitor-run benchmarks: 34.0% DER in AssemblyAI's and 39.1% in pyannoteAI's. A developer thread reports every utterance collapsing to `speaker 0`, with Deepgram staff replying that diarization "can be hit or miss," apparently on recorded files ([Deepgram discussion #1068](https://github.com/orgs/deepgram/discussions/1068)). Its Hindi error is 13.0% on Voice of India and 25.6% on Sthānika, against Sarvam's 14.7% there ([Sthānika](https://sthanika.ai/research/what-it-actually-said)). No document confirms that `multi` mode and diarization work together.

| API (live labels?) | Voice of India Hindi | Sthānika Hindi WER | Indic DiarBench Hindi cpWER / overall DER | FLEURS Hindi (AssemblyAI-run) | English realtime DER (AssemblyAI-run) |
|---|---|---|---|---|---|
| Speechmatics (yes) | not tested | not tested | not tested | not listed | 22.2 |
| AWS Transcribe (yes) | 6.8 | not tested | 37 / 23.5 | not listed | 27.5 |
| ElevenLabs Scribe (yes, v3 Live) | 7.7 (v2) | not tested | 44 / 35.0 | 9.3 (v3 Live) | v3 Live not measured |
| AssemblyAI (yes) | 19.3 (Universal) | not tested | 50 / 40.5 | 7.3 (self-run) | 16.7 (self-run) |
| Azure (yes) | 11.4 | not tested | 49 / 34.8 | 8.6 | 20.4 |
| Deepgram Nova-3 (yes) | 13.0 | 25.6 | 49 / 32.0 | 20.4 | 34.0 |
| Soniox (yes, paid only) | not tested | 19.4 (async) | not tested | 6.2 | 31.8 |
| *Sarvam (no live labels)* | *5.0–6.2* | *14.7* | *31 / 16.0* | *not listed* | *n/a* |

Voice of India is independent unscripted telephone speech with the API mode unstated ([Voice of India](https://arxiv.org/pdf/2604.19151)). Sthānika is independent ([Sthānika](https://sthanika.ai/research/what-it-actually-said)). Indic DiarBench is co-authored by Sarvam and AI4Bharat and scores whole recordings ([Indic DiarBench](https://arxiv.org/pdf/2607.23808)). The AssemblyAI columns come from a competitor running other vendors on default settings ([AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)).

## Short turns and session-long carts defeat API diarizers

**No vendor publishes how long a speaker label takes, and no benchmark scores labels on 1–3 s turns in any language.** The documentation that exists points the wrong way. LiveKit, which integrates most of these APIs, notes that empty speaker IDs are "common for interim transcripts and very short utterances" ([LiveKit diarization](https://docs.livekit.io/agents/models/stt/diarization/)). AssemblyAI's one-second `PENDING` floor sits right inside Galla's turn lengths.

The only streaming diarizer independently measured on Indian audio, NVIDIA's open Streaming Sortformer, scored **22.34% DER against 17.58%** for the best batch API on the same recordings. In the same study, DER rose from 12.26% with two speakers to 17.62% with four ([Anuvani-Diarization](https://arxiv.org/html/2610.20327)). Five speakers at a counter is the hard end of that range.

**Session stability is the deeper problem, because a cart holds money and an API label is only a session-local cluster ID.** Each API changes labels in its own way:

| API | How labels change mid-session | What happens on reconnect |
|---|---|---|
| ElevenLabs | Merges rewrite earlier labels | Labels restart |
| Speechmatics | Lone words relabelled at sentence boundaries | Customer labels restart; enrolled shopkeeper carries over |
| Soniox | Tokens can switch speaker until they settle | Speakers kept (the only one) |
| Deepgram | Never revised, even when wrong | Labels restart |

Reconnects also come quickly. ElevenLabs' single-use browser token "automatically expires after 15 minutes" ([ElevenLabs client-side streaming](https://elevenlabs.io/docs/eleven-api/guides/how-to/speech-to-text/realtime/client-side-streaming.md)), and Soniox's idle timeout tops out at 20 s ([Soniox WebSocket API](https://docs.soniox.com/stt/api-reference/websocket-api)). A counter with gaps between customers must either keep streaming and pay for silence, or reconnect and lose every customer label. Any design that hands cart identity to the vendor inherits these behaviours. It then needs reconciliation code to rewrite carts after merges, relabels and resets, and that code ends up about as complex as the local voiceprint gallery it was meant to replace.

## The local CAM++ plus Sarvam design still wins on Hindi

The earlier recommendation splits the job three ways. A local voice detector cuts each turn. CAM++ on sherpa-onnx matches the turn against the enrolled shopkeeper and a short list of customer voiceprints. Sarvam transcribes the text. For a Hindi demo it compares with the leading hosted options as follows:

| | Local CAM++ + Sarvam streaming | Speechmatics (Hindi + identifiers) | AWS Transcribe streaming | ElevenLabs v3 Live |
|---|---|---|---|---|
| Label ready after speech ends | ~0.3–0.5 s (voice-detector hangover plus ~26 ms embedding; estimated) | ~0.7–1 s `max_delay` plus network | Unpublished | Unpublished |
| Who owns cart identity | The app; survives any transcription reconnect | Vendor session; shopkeeper identifier re-injectable | Vendor session | Vendor session; merges rewrite history |
| Shopkeeper | Enrolled in Hindi and English | Enrolled from 5–30 s clips | Guessed | Guessed |
| Evidence on 1–2 s clips | CAM++ 5.86% equal error rate at 1 s, 2.23% at 2 s | None | None | None |
| Hindi transcription (Voice of India) | 5.0–6.2 | Not tested | 6.8 | 7.7 (v2) |
| Hindi-English output | `codemix`: Devanagari plus Latin English | Hindi-only model | One language per segment | Mid-sentence switching |
| Free budget | ₹100 ≈ 204 min of speech only | $100 ≈ 125 h | Credits; card likely | 2.5–4.5 h including silence |
| Build effort | Highest | Low to medium | Medium | Low, plus reconciliation code |
| Voiceprints leave the laptop | Never | Yes (encrypted, account-scoped) | n/a | n/a |

Sources: sherpa-onnx [VAD example](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification-with-vad.py); [CAM++ paper](https://arxiv.org/abs/2303.00332) (real-time factor 0.013); [FineSpeaker](https://arxiv.org/abs/2611.15288) (short-clip error rates); [Sarvam pricing](https://www.sarvam.ai/api-pricing); vendor sources cited above.

Dropping Tamil narrows the transcription gap. AWS's 6.8% sits close to Sarvam's 5.0–6.2%, so Sarvam's case on Hindi rests on more than raw accuracy. Its `codemix` mode produces exactly the output Galla's catalogue matcher wants. Its documented example is "मेरा phone number है 9840950950", with English kept in Latin script and the digits preserved ([Saaras model page](https://docs.sarvam.ai/api/getting-started/models/saaras.md)). The speaker-layer gap does not narrow at all. No API offers sub-second labels, identity owned by the app, and an enrolled shopkeeper together.

The local design has real weaknesses. CAM++ has no published Hindi results, and its equal error rate climbs to **15.69% at 0.5 s** ([FineSpeaker](https://arxiv.org/abs/2611.15288)). Sub-second replies therefore still have to be attributed by turn order. The thresholds also need calibrating on the team's own clips, which is tight with two days left. Enrollment is at least easier now, since it needs only Hindi and English samples.

This round of research changes three details of the Sarvam integration ([Sarvam realtime WS](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe/realtime/ws)). First, the streaming endpoint now returns `start_s` and `end_s` for each utterance when `return_timestamps=true` is set, so transcripts can be aligned exactly with locally labelled audio. Second, the default `silence_duration_ms` of 1000 adds a full second before each final transcript. Lower it to 300–500 ms, or switch to `manual` endpointing and let the local voice detector call `flush`. Third, Sarvam closes the socket after 60 s without audio. In this design that does no harm: speaker identity lives on the laptop, so Galla can send speech only, let the socket drop, and reconnect on the next turn without losing a cart or paying for silence.

Because `codemix` applies only to final transcripts, parse `transcript.final` and use partial results only for live captions. If Sarvam credits run short, Smallest.ai's Pulse is a Hindi transcription fallback. It offers a "bilingual, mixed-script" Hindi mode and claims to beat Saaras v4 on contact-centre Hindi calls (10.20% vs 12.04%) ([Smallest Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse)).

**The plan for the next two days** is to keep building the local pipeline and run one bounded Speechmatics experiment on 29 Nov. Enroll the shopkeeper, stream the team's recorded Hindi role-play through a Hindi session with `max_delay` near 1 s, and score three things on the same clips used to calibrate CAM++: shopkeeper detection, label latency, and how English item names come out. If CAM++ is not reliably separating the shopkeeper by that evening, move only the speaker layer to Speechmatics. Match its words to Sarvam's final transcripts by timestamp, and keep Sarvam for the text. If Speechmatics' Hindi model fails the item-name check and an AWS account is available, AWS is the next hosted choice, with the shopkeeper guessed from turn order. ElevenLabs, AssemblyAI, Azure and Deepgram labels should never decide carts; at most, log them as a second opinion.

## If Tamil is needed later, Deepgram and AssemblyAI drop out

Adding Tamil back reshuffles the hosted ranking and widens Sarvam's lead. AssemblyAI has no Tamil in its streaming languages ([AssemblyAI multilingual streaming](https://www.assemblyai.com/docs/streaming/multilingual-transcription.md)). Deepgram Nova-3 scores **67.8% on Voice of India Tamil**, against **14.2–14.9%** for Sarvam, 19.3% for AWS, 20.4% for Scribe v2 and 28.0% for Azure ([Voice of India](https://arxiv.org/pdf/2604.19151)).

Speechmatics gains its strongest language feature, a Tamil-English bilingual pack (`en_ta`), though it still has no three-way Tamil-Hindi-English option and speaker identification with that pack is undocumented ([Speechmatics languages](https://docs.speechmatics.com/speech-to-text/languages)). ElevenLabs' three-language multilingual mode becomes more valuable, but on Tamil it sits about six points behind Sarvam. AWS can identify Tamil only per segment of at least a second. Smallest.ai's Tamil streaming is served only from its India region and is reportedly still in beta ([Pulse changelog](https://docs.smallest.ai/waves/changelog/pulse-stt/2026/6/29)).

The resulting Tamil ranking is Speechmatics, then ElevenLabs, then AWS. The local CAM++ plus Sarvam design remains the recommendation, with shopkeeper enrollment extended to Tamil samples.

## Wispr Flow

**Wispr has a developer API that handles Hindi, but it fails three of the five tests: no free self-serve access, no speaker labels, and no live results for a running conversation.**

Wispr's Voice Interface API offers a WebSocket endpoint and a REST endpoint, and it covers "100+ languages" ([Wispr API introduction](https://api-docs.wisprflow.ai/introduction.md)). A `language` list of ISO codes such as `["hi", "en"]` narrows recognition, and leaving it empty triggers auto-detection, which the docs call "less accurate" ([Wispr request schema](https://api-docs.wisprflow.ai/request_schema.md)). The consumer app also has a manually selected Hinglish mode that writes Hindi in Latin script ([TechCrunch](https://techcrunch.com/2026/05/09/voice-ai-in-india-is-hard-wispr-flow-is-betting-on-it-anyway/)). The API docs don't say whether that mode is available to developers.

It fails on access first. "Flow API is only available by exclusive access. Your organization must be approved by the Flow team," with enquiries going to enterprise@wisprflow.ai ([Wispr quickstart](https://api-docs.wisprflow.ai/quickstart.md)). Billing is per usage token against a payment method or contract, and no free credits are documented ([Wispr usage & billing](https://api-docs.wisprflow.ai/usage_billing.md)). Wispr's hackathon sponsorship gives participants three months of the Flow app, not API credits ([Wispr partnerships](https://wisprflow.ai/partnerships)).

It also fails the label test. The API has no speaker field and is built for one person dictating. A session starts, audio chunks are appended, and a commit ends it. Interim results arrive "roughly every 30 seconds" and the final one only after the commit ([Wispr WebSocket API](https://api-docs.wisprflow.ai/websocket_api.md)). Wispr's Notetaker app does show live speaker labels and swaps in names when it recognises a voice ([Notetaker live transcript](https://docs.wisprflow.ai/articles/4091106439-the-live-transcript-in-notetaker-beta)). It is a Mac app with no API, though.

The output style matters for billing too. Flow deliberately rewrites speech: it applies spoken corrections ("6pm, actually let's do 7" → "7pm"), removes fillers and makes text "more concise" ([Wispr API introduction](https://api-docs.wisprflow.ai/introduction.md)). That could tidy "do doodh, nahi teen" into "teen doodh", but it could also drop a quantity or a name the cart needs, and nobody has tested it on counter speech.

Wispr could fill only the transcription slot of the local design. The local voice detector would cut each 1–3 s turn and send it as one short request, and CAM++ would still decide the speaker. Because this is Wispr's own hackathon, asking enterprise@wisprflow.ai for access is cheap and could impress the judges. Approval timing is unknown, though, so the demo should not depend on it.

## Conclusion

Narrowing the demo to Hindi shows what actually decides the choice. Hindi brings AWS within about a point of Sarvam on accuracy and puts Deepgram and AssemblyAI back in contention. The speaker problem does not move. No API combines sub-second labels, an enrolled shopkeeper and labels the app controls for a whole session. The market splits along the line Galla needs to cross. Vendors with the best Indian-language accuracy keep diarization in batch (Sarvam, Gnani) or behind a sales call (Smallest). Vendors that label speakers live either cannot enroll a voice or treat Hindi-English as an afterthought. A cart is application state, while every API speaker label is a disposable, session-scoped cluster ID that can go `null`, merge or reset. Tying bill lines to those labels imports each vendor's failure modes into the money path.

Three developments would reopen the question: self-serve streaming diarization from Sarvam or Smallest.ai, a Speechmatics Hindi-English pack with confirmed speaker identification, or independent Hindi tests of Scribe v3 Live and AssemblyAI's current realtime model. Until then, the deciding evidence is the team's own labelled Hindi counter clips. They test CAM++, Speechmatics and AWS on the audio Galla will actually hear, which no public benchmark does.
