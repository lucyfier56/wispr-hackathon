# Global Hosted Streaming STT APIs with Realtime Diarization (beyond ElevenLabs, Speechmatics, Sarvam, Deepgram and AssemblyAI)

Research date: 28 Nov 2026. Scope: Soniox, AWS Transcribe streaming, Azure ConversationTranscriber (locale re-check), Google Chirp 3 and the Gemini Live API, OpenAI realtime transcription, Rev.ai, Gladia (re-check) and Picovoice (Falcon with a streaming STT). Earlier findings in `research_notes/Speaker voiceprint tool for Galla/hosted_apis.md` are not repeated except where they changed. Where a fact comes only from a search-result snippet rather than a fetched page, it is marked "(snippet)". Vendor accuracy numbers are labelled vendor claims.

Use case: one laptop mic at a kirana counter; shopkeeper plus 1–4 customers; 1–3 s code-mixed Tamil/Hindi/English utterances; a speaker label per utterance within about 1 s; ideally an enrolled shopkeeper voice; free tier or signup credits only; instant self-serve signup (deadline 30 Nov 2026).

## Q1. Soniox: realtime speaker labels, languages, Tamil/Hindi/English switching, free credits, accuracy claims

### Takeaway
Soniox is technically the closest fit found in this round. Its realtime model (`stt-rt-v6`, released 3 Nov 2026) returns a `speaker` field on every token in the stream. Diarization covers all of its 60+ languages, including Tamil and Hindi, and the model is built for mid-sentence language switching without pre-selecting a language. **It fails the "free" constraint.** Soniox ended free credits for new API signups on 27 Oct 2025 and is pay-as-you-go only, at $0.12/h realtime with diarization included. A hackathon's usage would cost cents, but it needs paid top-up. There is no speaker enrollment.

### Cited Findings
- Diarization is turned on with `enable_speaker_diarization: true`. Each token carries a `speaker` field (e.g. `{"text": "How", "speaker": "1"}`) and the client groups tokens by speaker — [Soniox docs: speaker diarization](https://docs.soniox.com/stt/concepts/speaker-diarization)
- It handles "up to 15 different speakers … per transcription session" and works in all supported languages, with no exceptions listed — [Soniox docs: speaker diarization](https://docs.soniox.com/stt/concepts/speaker-diarization)
- The docs list these realtime caveats:
  - "Real-time speaker diarization is more challenging due to low-latency constraints."
  - Realtime has higher attribution errors than async.
  - Temporary speaker switches occur and settle as context accumulates.
  - Endpoint detection and manual finalization *reduce* diarization accuracy; for best accuracy, endpoint detection should not be used.

  [Soniox docs: speaker diarization](https://docs.soniox.com/stt/concepts/speaker-diarization)
- No speaker enrollment or identification is documented. Labels are generic (Speaker 1, Speaker 2) — [Soniox docs: speaker diarization](https://docs.soniox.com/stt/concepts/speaker-diarization)
- Model lineup per the models page:
  - `stt-rt-v6` (realtime) and `stt-async-v6` were released 3 Nov 2026. Both have "improved" diarization and multilingual recognition "including switching within a sentence".
  - `stt-rt-v5` (16 Jun 2026) is deprecated and will be removed on 15 Dec 2026, after which it routes to v6.
  - `stt-rt-v4` is an alias that points to v5.

  [Soniox docs: models](https://docs.soniox.com/stt/models)
- Tamil (`ta`) and Hindi (`hi`) are supported. "All languages are available in both" the Real-time and Async APIs, which cover 60+ languages — [Soniox docs: supported languages](https://docs.soniox.com/stt/concepts/supported-languages)
- Code-switching: the model "automatically detects and transcribes any supported language" without pre-selection. `language_hints` (e.g. `["ta","hi","en"]`) bias recognition but "do not restrict recognition to those languages". A separate "Language restrictions" feature exists to block unwanted languages — [Soniox docs: language hints](https://docs.soniox.com/stt/concepts/language-hints)
- Pricing is $0.12/h realtime and $0.10/h async. "Speaker diarization, language identification, and smart formatting are bundled into the hourly rate." The pricing page mentions no free credits, free trial, card requirement or concurrency cap — [Soniox pricing](https://soniox.com/pricing)
- Free credits ended on 27 Oct 2025. The post says "We will no longer offer free credits going forward." It points new developers to pay-as-you-go. Existing non-abusive accounts keep their old credits — [Soniox blog, 27 Oct 2025](https://soniox.com/blog/2025-10-27-free-credits-update-for-soniox-api)
- Free weekly credits exist only on the consumer Soniox App Free plan, not the API (snippet) — [Soniox app plans](https://app.soniox.com/help-center/pricing/plans)
- Latency:
  - No v6 latency or accuracy numbers have been published.
  - The last published figures are for `stt-rt-v5` on the open-source Pipecat benchmark: 1.34% semantic WER, 83.3% perfect transcripts and 260 ms median TTFS (time to first segment).

  [MarkTechPost, 3 Nov 2026](https://www.marktechpost.com/2026/11/03/soniox-stt-v6-agent-text-input-echo-cancellation/); [Soniox v6 blog](https://soniox.com/blog/soniox-stt-v6)
- Vendor accuracy claims (snippets from Soniox's own comparison pages, not independently verified):
  - Tamil, 2025 YouTube-audio study: 9.6% WER for Soniox vs 37.6% for Speechmatics — [Soniox vs Speechmatics, Tamil](https://soniox.com/compare/soniox-vs-speechmatics/tamil)
  - Hindi: 7.4% for Soniox vs 25.2% for Deepgram — [Soniox vs Deepgram, Hindi](https://soniox.com/compare/soniox-vs-deepgram/hindi)
  - Hindi: 7.4% for Soniox vs 20.6% for AssemblyAI — [Soniox vs AssemblyAI, Hindi](https://soniox.com/compare/soniox-vs-assemblyai/hindi)
  - 2026 comparison pages instead show 1.25% for Soniox against 2.84% for Google and 3.24% for OpenAI (Tamil), and 3.16% for ElevenLabs Scribe v2 Realtime (Hindi). The identical 1.25% figure for both languages suggests a template or copy error — [Soniox vs OpenAI, Tamil](https://soniox.com/compare-stt/soniox-vs-openai/tamil); [Soniox vs Google, Tamil](https://soniox.com/compare-stt/soniox-vs-google/tamil); [Soniox vs ElevenLabs, Hindi](https://soniox.com/compare-stt/soniox-vs-elevenlabs/hindi)

### Inferences
- If the team relaxes "free" to "nearly free", Soniox `stt-rt-v6` is the most direct single-call match. It gives realtime per-token speaker IDs, Tamil and Hindi, intra-sentence code-switching, and diarization at no extra cost. Ten hours of testing would cost about $1.20.
- The docs warn that endpoint detection lowers diarization accuracy. A kirana app wants fast per-utterance finals, so there is a direct tension between low-latency finalization and stable labels. The UI should treat labels as provisional for a beat.
- It has no enrollment, so the shopkeeper label still has to come from client logic (first speaker, or a local voiceprint check).

### Gaps
- Whether a new Soniox account needs a credit card before the first API call, or a minimum top-up, was not stated on any page fetched.
- No published latency for when speaker labels stabilise, and no v6 latency figures.
- Soniox free-tier and pay-as-you-go concurrency limits are not published.
- Whether Indian signups or Indian cards are accepted was not verified.
- No independent Tamil or Hindi benchmark for Soniox was found, and no code-mixed or diarization benchmark.

## Q2. AWS Transcribe streaming: speaker partitioning for ta-IN/hi-IN, multi-language identification, free tier

### Takeaway
AWS Transcribe streaming supports `ShowSpeakerLabel` (speaker partitioning). Both `hi-IN` and `ta-IN` are valid streaming language codes, and no language restriction on diarization is documented. Streaming also has `IdentifyMultipleLanguages`, which AWS explicitly describes for a bilingual en-US/Hindi speaker. AWS is therefore the only big-cloud API found with streaming diarization, streaming Tamil and Hindi, and a multi-language streaming mode all at once. Several caveats apply:
- Whether diarization combines with multi-language ID is not documented.
- Language identification needs at least 1 s of speech.
- There is no enrollment.
- The free tier is 60 min/month on legacy accounts. New accounts (since 15 Jul 2025) get $100–$200 in credits instead, and signup needs a card (unverified).

### Cited Findings
- From the supported-languages table:
  - `hi-IN` has data input "batch, streaming".
  - `ta-IN` has "batch, streaming\*". The \* means streaming for that language is not available in af-south-1, ap-northeast-1 (Tokyo), ap-southeast-5, ap-southeast-7 or cn-northwest-1. Mumbai (ap-south-1) is not on the exclusion list.
  - `en-IN` has "batch, streaming".

  [AWS Transcribe supported languages](https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html)
- The supported-languages table has no diarization column. Its language-specific feature columns are numbers, acronyms, custom language models, redaction and Call Analytics, so diarization is not language-gated in the docs — [AWS Transcribe supported languages](https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html)
- Streaming diarization is enabled with `show-speaker-label=true` (WebSocket) or the `x-amzn-transcribe-show-speaker-label: true` header (HTTP/2). Transcribe distinguishes up to 30 unique speakers, labelled `spk_0`–`spk_29`. That statement is on the general diarization page and is not stated separately for streaming — [AWS Transcribe diarization](https://docs.aws.amazon.com/transcribe/latest/dg/diarization.html)
- In streaming responses, each `Item` carries a `Speaker` string and a `Stable` boolean. Each `Result` has `IsPartial`, `LanguageCode` and `LanguageIdentification[]` scores. `ShowSpeakerLabel` "Enables speaker partitioning (diarization)". The API reference lists no incompatibility between `ShowSpeakerLabel` and language identification — [StartStreamTranscription API](https://docs.aws.amazon.com/transcribe/latest/APIReference/API_streaming_StartStreamTranscription.html)
- Multi-language streaming:
  - `IdentifyMultipleLanguages` "identifies all languages spoken in your stream and creates your transcript using each identified language".
  - The docs' own example: "a bilingual speaker who is alternating between US English (`en-US`) and Hindi (`hi-IN`)" is transcribed as en-US and hi-IN respectively.
  - It requires at least 2 `LanguageOptions` ("including more than five is not recommended") and one dialect per language. `en-IN` + `hi-IN` + `ta-IN` is therefore a legal set.
  - Only PCM audio is supported for multi-language ID.
  - "Amazon Transcribe requires a minimum of one second of speech to identify the language."

  [AWS streaming language identification](https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-stream.html); [StartStreamTranscription API](https://docs.aws.amazon.com/transcribe/latest/APIReference/API_streaming_StartStreamTranscription.html)
- Language identification can't be combined with custom language models or redaction. "If combining language identification with other features, you are limited to the languages supported with those features" — [AWS streaming language identification](https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-stream.html)
- If the spoken language isn't in `LanguageOptions`, Transcribe picks the closest listed language and transcribes in it, which can produce garbage — [AWS streaming language identification](https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-stream.html)
- Other streaming limits:
  - `PartialResultsStability` (`high|medium|low`) trades latency against accuracy.
  - `SessionResumeWindow` runs up to 300 min.
  - `LimitExceededException` (429) is raised when the concurrent-stream quota is exceeded.

  [StartStreamTranscription API](https://docs.aws.amazon.com/transcribe/latest/APIReference/API_streaming_StartStreamTranscription.html)
- Free tier: 60 minutes per month for 12 months, counted from the first transcription request. It does not apply to redaction or custom language models (snippet of the official pricing page) — [Amazon Transcribe pricing](https://aws.amazon.com/transcribe/pricing/)
- From 15 Jul 2025, new AWS accounts get $100 in credits, rising to $200 after onboarding activities, on a 6-month Free plan. Accounts created before that date keep the legacy 12-month free tier. Some services may be unavailable on Free-plan accounts (snippets) — [AWS What's New, Jul 2025](https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan); [AWS Free Tier docs](https://docs.aws.amazon.com/en_us/awsaccountbilling/latest/aboutv2/free-tier.html)
- Enrollment: no speaker identification or enrollment feature appears in the streaming API — [StartStreamTranscription API](https://docs.aws.amazon.com/transcribe/latest/APIReference/API_streaming_StartStreamTranscription.html)

### Inferences
- AWS is a real candidate for "Tamil + Hindi + streaming diarization" from a hyperscaler. A new account's $100–$200 credit covers far more than a hackathon needs, if Transcribe is usable on the Free plan.
- Multi-language ID needs at least 1 s of speech and compares at the language level. Code-mixing *within* a 1–3 s utterance ("aadha kilo cheeni, bees rupaye ka dhaniya") will probably resolve to one language per segment, so English item names inside Hindi or Tamil speech may be forced into the wrong script. This needs a live test.
- A safer AWS configuration may be a single fixed locale per counter (e.g. `ta-IN` or `hi-IN`) with diarization. The cost is code-switch quality.
- AWS signup normally needs a payment card and phone verification. That is not verified here, but it matters for the "no card" preference.

### Gaps
- No documentation confirms or rules out `ShowSpeakerLabel` together with `IdentifyMultipleLanguages` in one stream. Test this.
- Streaming-specific max speakers, and latency to a stable speaker label, are undocumented.
- Default streaming concurrency quota per region was not retrieved.
- Whether Transcribe streaming is usable on a post-July-2025 "Free plan" account, as opposed to a "Paid plan" with credits, was not confirmed.
- No published Tamil or Hindi accuracy for Transcribe was found.

## Q3. Azure ConversationTranscriber: ta-IN/hi-IN locales, continuous LID, F0 free hours, intermediate diarization

### Takeaway
`hi-IN`, `ta-IN` and `en-IN` are all supported for real-time transcription, and all three are on the language-identification list. Azure still publishes **no diarization-specific locale list**. The only statement found is the 2023 preview blog saying real-time diarization would be available in all supported locales, so Tamil and Hindi diarization are still unverified by docs but likely. Intermediate diarization exists (`DiarizeIntermediateResults`). Continuous LID takes up to 10 candidates but "doesn't support changing languages within the same sentence". F0 gives 5 h/month real-time STT, but diarization is priced as a paid add-on and is not listed in F0. Azure has no enrollment.

### Cited Findings
- Speech-to-text locale table, current Nov 2026: `hi-IN`, `ta-IN` and `en-IN` each show ✅ for Real-time transcription, Monolingual post-stream refinement, Multilingual post-stream refinement and Batch transcription. The table has no diarization column — [Azure Speech language support (STT)](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=stt)
- The language-identification table lists `hi-IN` (Hindi), `ta-IN` (Tamil) and `en-IN` (in the English row). "Don't include multiple locales of the same language in your candidate list" — [Azure language support (LID)](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=language-identification)
- The 2023 public-preview announcement said real-time diarization "will be available to all regions and locales that Azure AI speech supports". This is dated, and the text came from a search snippet — [Microsoft Tech Community, preview announcement](https://techcommunity.microsoft.com/t5/azure-ai-services-blog/announcing-the-public-preview-of-real-time-diarization-in-azure/ba-p/3876802)
- Intermediate labels require `PropertyId.SpeechServiceResponse_DiarizeIntermediateResults = "true"`. Without it, the speaker ID in intermediate results "is always 'Unknown'". Even with it, early intermediates may show `Unknown`. Labels are Guest-1, Guest-2, … "depending on the number of speakers". No max-speaker limit is given for real-time — [Azure real-time diarization quickstart](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/conversation-transcription)
- The combined LID and diarization guide is dated 10 Aug 2026. For real-time it pairs `AutoDetectSourceLanguageConfig` with candidate locales (or a fixed locale) and `SpeakerId` from `ConversationTranscriber`. It recommends testing with "short utterances" and noise. It also says: "For diarization, use mono audio. Diarization isn't supported for stereo recordings." Its code samples show LID (`SpeechRecognizer`) and diarization (`ConversationTranscriber`) separately, not combined — [Azure: configure LID and diarization](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/configure-language-identification-diarization)
- LID facts, from a page dated 4 Nov 2026:
  - Up to 4 candidate languages for at-start LID, or 10 for continuous LID.
  - At-start LID returns one language in under 5 s.
  - "Continuous LID doesn't support changing languages within the same sentence … it doesn't detect the language change per word."
  - Continuous LID is available only in the C#, C++, Java, JavaScript and Python SDKs, and the SpeechConfig must be created from an endpoint.
  - "When you use continuous LID … the billed duration can exceed the duration of audio you send." The worked example bills 26.00 s for 21.60 s of audio.

  [Azure: implement language identification](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-identification)
- F0 pricing: "Real-time Transcription: 5 audio hours free per month", shared between Standard and Custom, with no Batch on F0. "Diarization" appears among "Enhanced add-on features" priced per hour for real-time, and is absent from the F0 table. A $200 / 30-day Azure free credit is advertised. The card requirement is not stated, and F0 concurrency was not shown — [Azure Speech pricing](https://azure.microsoft.com/en-us/pricing/details/speech/)
- Enrollment: none. Speaker Recognition was retired on 30 Sep 2025, as already covered in the earlier notes — [Azure speaker recognition page](https://learn.microsoft.com/en-us/azure/cognitive-services/speaker-recognition/home)

### Inferences
- Azure ConversationTranscriber with `ta-IN` or `hi-IN` fixed is plausible but must be tested on day one. If diarization isn't billed or allowed on F0, the fallback is the $200 / 30-day free-account credit, which likely requires a card.
- Continuous LID cannot follow intra-sentence Tamil/Hindi/English switching. A kirana utterance like "rendu paal, oru Maggi" would be transcribed in one locale's model. This is the same structural limit as AWS, and weaker than Soniox, ElevenLabs v3 Live or Deepgram `multi`.
- The new "Multilingual post-stream refinement" column suggests a second-pass multilingual correction for real-time. It is not documented in the pages fetched and may help code-mixing.

### Gaps
- No Azure page lists diarization-supported locales, so `ta-IN` and `hi-IN` diarization is unconfirmed.
- Not confirmed: whether `ConversationTranscriber` accepts `AutoDetectSourceLanguageConfig` with continuous LID (an SDK overload is believed to exist but was not verified), and whether F0 allows real-time diarization.
- F0 concurrency, the diarization add-on price, the card requirement and the latency to final `TRANSCRIBED` labels were not retrieved.
- "Post-stream refinement" behaviour is undocumented in the pages read.

## Q4. Google Chirp 3 / STT v2 streaming diarization, and Gemini Live API speaker labels

### Takeaway
Still no. Chirp 3 diarization remains limited to `Recognize` and `BatchRecognize`, not `StreamingRecognize`. Google's newer streaming transcription model, `gemini-3.5-transcribe-live`, states plainly: "Speaker diarization is not supported in live streaming sessions". It also omits Tamil from its language table. The Gemini Live API conversational models (gemini-3.8-live etc.) offer `input_audio_transcription` with no speaker labels documented.

### Cited Findings
- Chirp 3 supports speaker diarization in "`Recognize` and `BatchRecognize`, but not in `StreamingRecognize`" (GA feature). "Language-agnostic audio transcription" infers "the most prevalent language". Code-switching is not listed. A regional endpoint is required (not `global`) — [Google Chirp 3 docs](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3)
- Gemini Live API models are `gemini-3.8-live`, `gemini-3.8-live-extended-thinking`, Gemini 3.1 Flash Live Preview and Gemini 2.5 Flash Live Preview. The API "supports the following 99 languages", including `hi` and `ta`. Input transcription is turned on with `input_audio_transcription`. No speaker labels or diarization are mentioned — [Gemini Live API capabilities](https://aistudio.google.com/docs/live-api/capabilities)
- Live transcription model `gemini-3.5-transcribe-live`:
  - "Speaker diarization is not supported in live streaming sessions"; users are pointed to the non-streaming endpoint for speaker labels.
  - Hindi (`hi-IN`) is listed; **Tamil is not in its table**.
  - It "dynamically detects the spoken language across utterances, including multilingual conversations and code-switching".
  - It emits `interim_input_transcription` (partials) and `input_transcription` (finals).
  - Sessions stream for up to 10 minutes.
  - Only utterance-level timestamps are emitted.

  [Gemini Live API: live transcription](https://aistudio.google.com/docs/live-api/live-transcribe.md.txt)
- The batch `gemini-3.5-transcribe` model provides diarization (snippet) — [Google Cloud: Gemini 3.5 Transcribe](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-5-transcribe). The LiveKit plugin docs say the streaming Gemini STT returns no speaker labels (snippet) — [LiveKit Gemini STT plugin](https://docs.livekit.io/agents/models/stt/plugins/gemini/)
- Free tier: Google publishes no fixed free-tier numbers; limits are shown per project in AI Studio — [Gemini API rate limits](https://ai.google.dev/gemini-api/docs/rate-limits). A developer-forum thread title reports that Gemini 3.1 Flash Live Preview is not on the free tier while the older 2.5 Flash Live models are (snippet) — [Google AI dev forum](https://discuss.ai.google.dev/t/gemini-3-1-flash-live-preview-is-not-on-the-free-tier-when-the-older-2-5-flash-live-native-models-are/136650)

### Inferences
- Google is out for realtime speaker labels. Prompting a Gemini Live conversational model to "tag the speaker" would rely on the LLM guessing from content, not acoustic diarization. That is unreliable for 1–3 s utterances and is not a documented feature.
- `gemini-3.5-transcribe-live` could serve as a free-ish code-switching Hindi/English ASR layer next to a separate diarizer. It is not usable for Tamil according to its language table.

### Gaps
- No Chirp 3 locale list for `ta-IN`/`hi-IN` was retrieved (moot for streaming diarization).
- Not retrieved: Gemini Live free-tier minutes, concurrency for free projects, and `gemini-3.5-transcribe-live` pricing.

## Q5. OpenAI: realtime or streaming transcription with diarization, and free credits

### Takeaway
No. OpenAI's current realtime transcription model is `gpt-live-transcribe`, launched 28 Jul 2026 at $0.017/min. It "doesn't return word-level timestamps, speaker labels, or transcription confidence scores". The only diarizing model, `gpt-4o-transcribe-diarize`, is deprecated (shutdown 26 Feb 2027) and "isn't supported in Realtime transcription sessions". It does support up to 4 known-speaker reference clips (2–10 s) on file uploads, which is a form of enrollment, but only per HTTP request. No free API credits were found.

### Cited Findings
- `gpt-live-transcribe` is the recommended realtime model. It "doesn't return word-level timestamps, speaker labels, or transcription confidence scores". For speaker labels, users are pointed to "a compatible file transcription model or … an application-level fallback". It takes `languages` (plural) as hints and returns no detected-language output. A `delay` setting (e.g. `minimal`) gives earlier partials — [OpenAI realtime transcription guide](https://developers.openai.com/api/docs/guides/realtime-transcription)
- `gpt-transcribe` can run in a Realtime session (WebSocket only), but only "when you specifically need transcription to begin after a committed audio turn or need detected-language output" — [OpenAI realtime transcription guide](https://developers.openai.com/api/docs/guides/realtime-transcription)
- `gpt-live-transcribe` model page:
  - Price is $0.017 per minute.
  - The only endpoint is `v1/realtime/transcription_sessions`.
  - Default rate limits are 2,000 RPM / 210k TPM for the Build tier and 10,000 RPM for Launch and Grow.
  - No free tier is mentioned, and diarization is not listed.

  [OpenAI model page: gpt-live-transcribe](https://developers.openai.com/api/docs/models/gpt-live-transcribe)
- Launch date was 28 Jul 2026, alongside `gpt-transcribe` ($0.0045/min). The vendor benchmark gives gpt-live-transcribe 9.60% error vs 11.65% for gpt-realtime-whisper, and gpt-transcribe 8.98% — [Gigazine](https://gigazine.net/gsc_news/en/20260729-gpt-live-transcribe); [OpenAI community announcement](https://community.openai.com/t/gpt-live-transcribe-and-gpt-transcribe-two-new-transcription-models-in-the-api/1388318)
- Deprecations: `gpt-4o-transcribe-diarize`, `gpt-4o-transcribe`, `gpt-4o-mini-transcribe` and `whisper-1` shut down on 26 Feb 2027 — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- Diarize behaviour:
  - `response_format="diarized_json"` returns segments with `speaker`, `start` and `end`.
  - Streaming over a *file* emits `transcript.text.segment` events. Deltas carry no partial speaker labels, because speakers are assigned at segment finalization.
  - Diarize "isn't supported in Realtime transcription sessions".
  - Up to 4 `known_speaker_names[]` / `known_speaker_references[]` can be supplied, as 2–10 s clips encoded as data URLs.
  - Max speakers and the language list are not stated, and prompts are not supported.

  [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)

### Inferences
- A pseudo-realtime workaround is possible but awkward. The client would cut each 1–3 s utterance with local VAD and POST it to `gpt-4o-transcribe-diarize` with the shopkeeper's reference clip, plus up to 3 recently seen customer clips as rolling "known speakers". That gives named labels per utterance, but costs one HTTP round-trip per utterance (latency unpublished), requires paid credits, and the model dies in Feb 2027. Not recommended for this hackathon.

### Gaps
- No OpenAI page fetched mentions free signup credits for new API accounts. Current free-credit status is unverified, but none was advertised.
- No Tamil or Hindi accuracy was published for `gpt-live-transcribe` or the diarize model.

## Q6. Rev.ai, Gladia (re-check) and Picovoice (Falcon + streaming STT)

### Takeaway
None of the three meets the requirement:
- **Rev.ai** streaming has no Hindi or Tamil, and only a "speaker switch" signal, not diarization.
- **Gladia** live (`solaria-1`) still has no diarization parameter in its API reference, although it supports `hi`/`ta` and per-utterance code-switching. Third-party pages conflict on this.
- **Picovoice Falcon** is on-device diarization, documented mainly for completed audio. Picovoice's streaming STT (Cheetah) has no Hindi or Tamil, and the free tier reportedly ended 30 Jun 2026.

### Cited Findings
**Rev.ai**
- Streaming languages are `en`, `fr`, `de`, `it`, `ja`, `ko`, `cmn`, `pt` and `es`; **Hindi and Tamil are not listed**. Without a language setting it defaults to English — [Rev.ai streaming requests](https://docs.rev.ai/api/streaming/requests/)
- `enable_speaker_switch` works only with `transcriber=machine_v2`. It adds a `speaker_id` to final hypotheses that "will be incremented to indicate this change" when the speaker changes. This is change detection, not diarization or identification — [Rev.ai streaming requests](https://docs.rev.ai/api/streaming/requests/)
- Limits: "Streaming concurrency limit is 10" (raisable via support), 3 h per stream, and a 15 s minimum billing per stream. Error 4003 means "not enough credits". The page gives no free-tier amount — [Rev.ai streaming API](https://docs.rev.ai/api/streaming/)

**Gladia (re-check)**
- Live init parameters are `encoding`, `bit_depth`, `sample_rate`, `channels`, `custom_metadata`, `model`, `endpointing`, `maximum_duration_without_endpointing`, `language_config`, `pre_processing`, `realtime_processing`, `post_processing`, `messages_config`, `callback` and `callback_config`.
  - The model is `solaria-1` only.
  - **There is no diarization, speaker or speaker-identification parameter.**
  - `language_config.code_switching` re-detects the language "on each utterance".
  - `hi` and `ta` are in the transcription language enum.

  [Gladia live init API](https://docs.gladia.io/api-reference/v2/live/init)
- The live features page lists endpointing, partials, up to 8 channels, custom vocabulary, custom spelling and metadata. It has no diarization — [Gladia live features](https://docs.gladia.io/chapters/live-stt/features)
- Conflict: an OVHcloud catalog page for Solaria-3 describes live transcription via the Gladia Live V2 API and mentions enabling speaker diarization (snippet). Speechmatics' comparison says Gladia diarization is batch-only. The Gladia API reference supports the batch-only reading — [OVHcloud Solaria-3](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/catalog/solaria-3/); [Speechmatics vs Gladia (competitor)](https://www.speechmatics.com/how-we-compare/gladia-alternative)

**Picovoice**
- "Falcon is an on-device speaker diarization engine" that runs locally on Linux, macOS, Windows, Android, iOS, browsers and Raspberry Pi.
  - The docs describe "offline speaker diarization on audio files", while the Android quick-start says "in real-time".
  - It "add[s] offline speaker diarization to any Speech-to-Text engine".
  - Console signup is "free, no credit card required", and an AccessKey is required.

  [Picovoice Falcon docs](https://picovoice.ai/docs/falcon/)
- Product page: Falcon processes "completed recordings" and "an audio file". It is "language-agnostic", works "even when speakers switch languages mid-conversation", and "automatically detects and labels speakers without prior knowledge of speaker count" — [Picovoice Falcon product page](https://picovoice.ai/products/voice/speaker-diarization/)
- "Falcon doesn't support real-time Speaker Diarization out-of-the-box"; Picovoice points to its consulting service for that (snippet, exact page not fetched; the FAQ URL returned 404) — [Picovoice Falcon product page](https://picovoice.ai/products/voice/speaker-diarization/)
- Cheetah (streaming STT) supports English, French, German, Italian, Portuguese and Spanish, with other languages for Enterprise customers. **No Hindi or Tamil** (snippet) — [Picovoice Cheetah docs](https://picovoice.ai/docs/cheetah/)
- Free-tier status is carried over from the earlier notes: Free Tier AccessKeys were reportedly disabled on 30 Jun 2026, leaving an enterprise one-time trial — [Picovoice FAQ](https://picovoice.ai/docs/faq/general)

### Inferences
- Rev.ai is disqualified on language.
- Gladia is usable only as a code-switching Tamil/Hindi ASR layer with no realtime speakers (€50 one-time credit, per the earlier notes).
- Picovoice Falcon is not a streaming diarizer without custom work, and Cheetah cannot transcribe Tamil or Hindi. Picovoice Eagle (enrollment, from the earlier notes) remains the only Picovoice piece relevant to a "known shopkeeper" check, subject to trial availability.

### Gaps
- Rev.ai free credits for new accounts, Gladia's card requirement and Picovoice's current trial size for new Indian signups were not retrieved.
- Whether Falcon can run on rolling 1–3 s buffers with acceptable latency on a laptop was not tested or documented.

## Q7. Comparison table (new vendors only; synthesized from the findings above)

### Takeaway
None of the newly researched vendors meets every constraint at once: streaming diarization, Tamil and Hindi, code-switching, enrollment, free and no card. **Soniox** is the best technical fit but is paid-only (cheap). **AWS Transcribe** is the best "free credits + Tamil + Hindi + streaming diarization" option, but needs a card and handles code-switching weakly. **Azure** is similar, with unverified diarization locales and the add-on question on F0. Google, Gemini, OpenAI, Rev.ai, Gladia and Picovoice have no usable realtime diarization for this case.

### Cited Findings
- All cells come from the sources cited in Q1–Q6.

### Inferences

| Vendor / model | Streaming diarization | ta-IN streaming + diarization | hi-IN streaming + diarization | Code-switch in one stream | Enrollment / known speaker | Max speakers | Latency (finals / labels) | Free amount | Card needed | Free concurrency | Terms / notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Soniox `stt-rt-v6`** (3 Nov 2026) | **Yes**, per-token `speaker` | **Yes** (all languages) | **Yes** | **Yes**, intra-sentence; `language_hints` bias | No | 15 per session | v5: 260 ms median TTFS (Pipecat); labels "settle" over time; no v6 numbers | **None** (new-signup credits ended 27 Oct 2025); $0.12/h incl. diarization | Not stated (pay-as-you-go top-up implied) | Not published | No free tier; v5 removed 15 Dec 2026 |
| **AWS Transcribe streaming** | **Yes** (`ShowSpeakerLabel`, `spk_N`) | **Yes** (streaming\*, not in Tokyo/Cape Town etc.); no diarization language gating documented | **Yes** | `IdentifyMultipleLanguages` (2–5 options, ≥1 s speech, PCM); combination with diarization undocumented | No | 30 (general doc) | Not published; partial-result stabilization options | 60 min/mo × 12 mo (legacy) or $100–$200 credits for post-15-Jul-2025 accounts | Likely yes (unverified) | Default quota not retrieved | Available in Mumbai region |
| **Azure ConversationTranscriber** | **Yes** (Guest-N; intermediate labels opt-in) | RT STT yes; **diarization locale unverified** | RT STT yes; **diarization locale unverified** | Continuous LID ≤10 candidates; **no intra-sentence switching**; billed overlap | **No** (Speaker Recognition retired 30 Sep 2025) | Not stated (real-time) | Not published | F0: 5 h/mo RT STT; diarization listed as paid add-on (F0 coverage unclear); $200/30-day credit | Not stated (Azure free account typically needs one) | Not retrieved | Mono audio required for diarization |
| **Google Chirp 3 (STT v2)** | **No** (Recognize/BatchRecognize only) | n/a | n/a | Dominant-language auto only | No | n/a | n/a | (earlier notes: 60 min/mo v1) | Billing account | n/a | — |
| **Gemini `gemini-3.5-transcribe-live`** | **No** ("not supported in live streaming sessions") | **Tamil not listed** | Hindi ASR only | Yes (code-switching) | No | n/a | Interim + final transcripts; 10-min sessions | Not published | Not stated | Free-tier Live concurrency limited (forum) | — |
| **Gemini Live models (3.8-live etc.)** | No (no speaker labels documented) | ASR only | ASR only | 99 languages | No | n/a | n/a | Varies by tier | — | — | Conversational LLM, not an STT |
| **OpenAI `gpt-live-transcribe`** (28 Jul 2026) | **No** ("doesn't return … speaker labels") | ASR only (languages unlisted) | ASR only | Multiple `languages` hints | No | n/a | Tunable `delay` | None found; $0.017/min | — | Build tier 2,000 RPM | — |
| **OpenAI `gpt-4o-transcribe-diarize`** | **No realtime**; file only (segment events) | Unknown | Unknown | Unknown | **Yes**, ≤4 reference clips (2–10 s) per request | Not stated | Per-request HTTP | None found | — | — | Deprecated; shutdown 26 Feb 2027 |
| **Rev.ai streaming** | **No** (only `enable_speaker_switch`) | **No language** | **No language** | No | No | n/a | n/a | Not retrieved | — | 10 streams | 15 s minimum per stream |
| **Gladia live `solaria-1`** | **No** (no parameter; third-party conflict) | ASR only | ASR only | Yes, per utterance (`code_switching`) | No | n/a | n/a | €50 one-time (earlier notes) | Not stated | 30 (earlier notes) | Training opt-in by default (earlier notes) |
| **Picovoice Falcon + Cheetah** | **No** out of the box (file-oriented; "real-time" only in Android quick-start) | Falcon language-agnostic; **Cheetah has no Tamil** | **Cheetah has no Hindi** | n/a | Eagle (separate SDK) | Not preset | On-device | Enterprise trial only (free tier ended 30 Jun 2026, per earlier notes) | No | n/a | B2B licensing |

- **Practical ranking for Galla under "free only":**
  1. Speechmatics, ElevenLabs `scribe_v3_live` or Deepgram (from the earlier notes).
  2. AWS Transcribe streaming with `ta-IN`/`hi-IN` and `ShowSpeakerLabel`, if a card-verified AWS account with free credits is acceptable.
  3. Azure ConversationTranscriber on F0, if diarization works there and in `ta-IN`.
- **If a few dollars of spend is acceptable**, Soniox `stt-rt-v6` is the simplest single stream for code-mixed Tamil/Hindi/English with live speaker IDs.
- **Every vendor in this table lacks realtime enrollment.** The "known shopkeeper" label must come from client logic or a local voiceprint (e.g. an open-source embedding, or Picovoice Eagle if a trial key is obtainable), unless Speechmatics is used.
- **Signup speed risk:** AWS and Azure account creation involves card and phone verification and occasional manual review. With a 30 Nov deadline, accounts that already exist are preferable.

### Gaps
- Availability to Indian signups was not explicitly verified for any vendor. AWS, Azure, Google and OpenAI operate in India generally, and no restriction was found for Soniox, but none of this is confirmed for each signup flow.
- No vendor in this set publishes the latency until a speaker label becomes stable, or the diarization accuracy on 1–3 s utterances or on Tamil/Hindi speech.
- No commercial-use or demo restrictions on free tiers or credits were found for AWS, Azure, Soniox, Gemini or OpenAI. The terms pages were not fetched.
