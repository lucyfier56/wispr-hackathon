# Send Galla's Counter Clips to Sarvam

Galla should make **Sarvam `saaras:v4` over per-clip REST its primary speech-to-text**, with **ElevenLabs Scribe v2 (batch REST)** as the hosted fallback and **AI4Bharat's IndicConformer 120M Hindi model on sherpa-onnx** as an unlimited local fallback. Groq Whisper should be retired. Sarvam ranks in the top tier of every independent conversational-Hindi benchmark that includes it: 5.0–6.2% error on Voice of India, second on the noisy-handset Monsoon leaderboard, tied second on Vaani, and top three on Sthānika. Its documented all-Latin `translit` mode feeds Galla's parser with no extra step. Its ₹100 credit and 60-requests-a-minute limit cover roughly **3.4–6.8 hours of non-stop rush at 10–20 clips a minute**. It is already wired in `stt.py`, so switching is a configuration change.

Whisper-large-v3's wrong words are what the benchmarks predict, and tuning will not fix them. It finished last of ten systems on Vaani, loses 34 error points in noise, scored 75.7% on a real Hinglish phone-call set, and invents text on nearly all non-speech audio. Its 10-second billing floor also limits Groq to about 12 clips a minute sustained.

Scribe v2 earns the fallback slot with the best independent Hinglish score found (8.1%) and English words kept in Latin script. Its free hours are non-commercial, though, and it is weakest on clips under 2 s. The public evidence has a gap exactly where Galla works. No benchmark scores quantities, brand names, customer names, romanised output or sub-2-second lines, and the current `saaras:v4` has only one independent score. A 75-clip bake-off on Galla's own counter recordings on 29 Nov can settle the choice for under ₹10 of credit.

## Whisper-large-v3 fails Hindi counters by design, not by tuning

The errors the team sees from Groq ("do" heard as "doo", "doodh" as "dood") match how Whisper-large-v3 does on every Hindi benchmark that includes it. On **Vaani** (5,050 utterances of spontaneous Hindi recorded on phones across 102 districts), it scored **32.8% WER, last of ten systems**. Sarvam Saaras v3 scored 19.5% and Gemini 3.1 Pro 19.0% ([Vaani v2](https://arxiv.org/html/2606.21408v2)). The same paper measured noise robustness. Going from clean audio (above 25 dB SNR) to noisy audio (below 5 dB), **Whisper's error rose by 34.1 points, against 3.7 for IndicConformer**. Background speech was the hardest condition for all systems ([Vaani v2](https://arxiv.org/html/2606.21408v2)). That is the acoustic profile of a kirana counter.

On a small set of real Hindi-English family phone calls, with references that keep Hindi in Devanagari and English in Latin script, **Groq's whisper-large-v3 scored 75.7% WER** against 8.1% for ElevenLabs Scribe v2 ([Specific Labs](https://www.withspecific.com/benchmarks/speech-to-text)). The authors say part of Whisper's gap is "script convention rather than misrecognition." Script cannot explain Vaani's last place, though, because Vaani scores either script against three references. The turbo model Galla falls back to on rate limits is worse still: 41.55 vs 29.86 for large-v3 on a mirror of the Hugging Face Hindi leaderboard ([Open ASR Hindi mirror](https://paperswithcode.co/benchmark/open-asr-leaderboard-hindi)).

Whisper also invents text on non-speech audio, which an always-on counter mic produces all day. Whisper-large-v3 showed a "nearly 100%" hallucination rate on the UrbanSound8K environmental-noise clips ([Calm-Whisper](https://arxiv.org/html/2505.12969v1)). Another study measured 86.88% on non-speech input ([arXiv 2606.07473](https://arxiv.org/pdf/2606.07473)). A competitor-run test counted **538 invented words across 100 silent clips**, with repetition loops ([Shruti card](https://huggingface.co/udgamlabs/shruti)). Galla's own testing found the same failure. Any prompt that listed shop words made Whisper hear "आधा किलो चीनी, खाते में लिख दो" in TV-like babble, which is why `stt.py` now sends no prompt and filters stock phrases.

The quota is the final problem. Groq bills **a minimum of 10 seconds per request** ([Groq STT docs](https://console.groq.com/docs/speech-to-text)). Its documented base limits are 20 requests a minute, 2,000 a day and 7,200 audio-seconds an hour, and the docs label these as the Developer plan's ([Groq rate limits](https://console.groq.com/docs/rate-limits)). If the hourly quota counts billed seconds, which is unverified, a 2 s clip costs 10 s of it. That caps sustained use at **720 clips an hour, or 12 a minute**, below Galla's 20-clip peak, and the daily cap ends a 20-clip-a-minute rush after 100 minutes. The case for switching is about accuracy first, but the arithmetic alone rules out Groq as the primary.

## Sarvam tops every independent Hindi board that tests it

Four benchmarks score Hindi conversation without a Sarvam author. Sarvam's models sit at or near the top of each:

| Benchmark (who ran it) | Audio | Sarvam | Best rival | Whisper-large-v3 |
|---|---|---|---|---|
| Voice of India, OIWER (IIT Madras + Josh Talks) | 46.9 h unscripted Hindi phone calls | **Sarvam Audio 5.0 (1st)**, Saarika 2.5 6.2 | Gemini 3 Pro 6.0; Amazon 6.8; Scribe v2 7.7 | not tested |
| Voice Arena Monsoon, OIWER (Josh Talks' Voice Arena) | Conversations on speakers' own handsets, background noise kept, 6.4 s mean clips | **Saaras v3 3.69 private / 5.50 public (2nd)** | Bodhan Indic-Transcribe Core 3.39 / 5.60 | not listed |
| Vaani, WER with 1 / 3 references (ARTPARK-IISc data) | Spontaneous Hindi, 7.8 s mean | **Saaras v3 19.5 / 13.1 (tied 2nd)** | Gemini 3.1 Pro 19.0 / 12.3 | 32.8 / 26.4 (last) |
| Sthānika, WER / CER (PurpleTalk) | IndicVoices Hindi | **saaras:v4 14.68 / 7.43** | IndicConformer 14.40 / 6.73 | not given |

Sources: [Voice of India v4](https://arxiv.org/html/2604.19151v4), [Voice Arena Hindi leaderboard](https://voicearena.com/stt-leaderboard/hindi), [Monsoon data description](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md), [Vaani v2](https://arxiv.org/html/2606.21408v2), [Sthānika](https://sthanika.ai/research/what-it-actually-said).

Absolute numbers cannot be compared across rows. OIWER (orthographically informed WER) accepts any valid spelling from a lattice, so it runs far lower than single-reference WER. Within each benchmark, though, the ranking holds: Sarvam, Gemini Pro and IndicConformer form the top tier, followed by Amazon and Scribe, with Deepgram, AssemblyAI, GPT-4o Transcribe and Whisper trailing.

**Monsoon is the closest public stand-in for a shop counter.** It contains unscripted two-person conversations recorded on 582 different handsets, with "natural background noise … deliberately kept," and clips as short as 0.51 s ([Monsoon description](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md); [Monsoon dataset](https://huggingface.co/datasets/VoiceArena/MonsoonASR-Open-ASR-leaderboard-hi-IN)). On Voice Arena's Monsoon board, Saaras v3 beats every global API:

| System | Monsoon OIWER, private / public split |
|---|---|
| Saaras v3 | 3.69 / 5.50 |
| Amazon Transcribe | 4.69 / 7.24 |
| Microsoft MAI-Transcribe-2 | 4.79 / 5.70 |
| Gemini 3.5 Transcribe Live | 5.11 / 7.17 |
| ElevenLabs Scribe v3 | 5.47 / 8.31 |
| ElevenLabs Scribe v2 | 5.76 / 7.92 |
| OpenAI GPT Transcribe | 6.94 / 8.12 |
| Deepgram Nova-3 streaming | 9.87 / 14.65 |

Source: [Voice Arena](https://voicearena.com/stt-leaderboard/hindi).

Fonada's claim that its Kapture v3 is "No. 1 in Hindi" refers to the Hugging Face board, which does not list Sarvam ([Wispr Canto-2 post](https://wisprflow.ai/canto-2)). Kapture's self-reported Monsoon score of 6.21 is worse than Saaras v3's 5.50 on the public split ([Kapture v3 card](https://huggingface.co/fonada/kapture-v3)).

### Caveats about the Sarvam evidence

The evidence has four weaknesses, and they shape the test plan.

First, **only Sthānika tests the `saaras:v4` model that Galla calls**. Sarvam Audio, Saarika 2.5 and Saaras v3 are earlier or different models. v3 remains callable as "legacy," but only v4 accepts keyterms ([Sarvam REST reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe)).

Second, **the independence of the benchmarks is uneven**. Judging by matching author names, Voice Arena is run by the same Josh Talks team that co-authored Voice of India, and the two share a lattice method. Vimarsha, which shows the top models "degrade sharply for short utterances (<4s)," is co-authored by Sarvam ([Vimarsha](https://arxiv.org/html/2609.24199)).

Third, **two Hinglish-specific tests rank Sarvam badly**. Specific Labs put Sarvam's old `saarika:v2.5` at 63.6% WER ([Specific Labs](https://www.withspecific.com/benchmarks/speech-to-text)). That model is gone from Sarvam's docs, and it was scored against Latin-script English references, which penalise English words written in Devanagari. Smallest.ai's own 44-call test put "Saaras" at 37.6 against its Pulse at 29.1 ([Smallest.ai benchmarks](https://smallest.ai/benchmarks/stt)). That test is vendor-run, warns that small gaps "may not be significant" at n=44, and contradicts every independent ranking.

Fourth, **no benchmark scores `translit` output**. Every board above scores native-script text, so the spelling conventions Galla actually receives ("doodh" vs "dudh") are unmeasured.

### What Sarvam offers per clip

The output modes are the deciding feature for Galla. Sarvam documents five:

| Mode | Behaviour | Documented example |
|---|---|---|
| `translit` | Everything in Latin script, numbers as digits | "mera phone number hai 9840950950" |
| `codemix` | Hindi in Devanagari, English words stay in Latin, digits | "मेरा phone number है 9840950950" |
| `transcribe` | All Devanagari, numbers normalised to digits | — |
| `verbatim` | Spoken numbers kept as words | "नौ आठ चार zero…" |
| `translate` | English output | — |

Source: [Saaras model page](https://docs.sarvam.ai/api/getting-started/models/saaras.md).

Galla runs `translit`, which skips the lossy Devanagari-to-Latin step entirely. The digits example implies "do doodh" may arrive as "2 doodh". Galla's normaliser already accepts digits alongside "aadha", "dedh", "dhai" and "sava", so either form parses.

**Biasing** accepts **up to 50 keyterms of 64 characters each**, on v4 only. Terms "bias recognition but do not guarantee inclusion" ([Sarvam REST reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe)). Galla currently sends each catalog item's `name_en` field, such as "Milk 500 ml", "Rava (sooji) 500 g" and "Wheat flour (atta)". Nobody says those strings at a counter. The 50 slots are better spent on the hard-to-hear brands people actually say (Maggi, Parle-G, Kurkure, Surf Excel, Colgate, agarbatti, toor dal) plus the day's khata customer names. Common Hindi words and number words are already in the base vocabulary.

**The API** is `POST https://api.sarvam.ai/speech-to-text`, multipart, with an `api-subscription-key` header. A request takes **up to 30 s of audio** and returns `transcript` and `language_code` ([Sarvam REST reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe); [Sarvam REST guide](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/rest-api/llms.txt)). Sarvam documents latency only as "one round-trip after upload," with no millisecond figure ([Sarvam which-API page](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/which-api-to-use)). Galla must measure it.

**The free tier** is **₹100 of credit that never expires**. Speech-to-text costs ₹0.49 a minute ([Sarvam pricing](https://www.sarvam.ai/api-pricing)), billed per second with a 1-second minimum ([Sarvam STT FAQ](https://docs.sarvam.ai/api/speech-to-text/faq.md)). The REST limit is **60 requests a minute** ([Sarvam rate limits](https://docs.sarvam.ai/api/getting-started/ratelimits.md)), three times Galla's peak. The credit buys about 204 billed minutes. At 3 s per clip, that lasts 3.4 hours at 20 clips a minute and 6.8 hours at 10.

**The main risk is signup, not quota.** Credits go to a "verified user," and the verification method is undocumented ([Sarvam rate limits](https://docs.sarvam.ai/api/getting-started/ratelimits.md)). If `STT_PROVIDER` is `auto`, Galla already prefers Sarvam whenever `SARVAM_API_KEY` is set.

**Noise and short-clip behaviour** is largely unknown. Sarvam publishes nothing on silence, noise or hallucination. LiveKit's integration notes that "short utterances are missed" ([LiveKit Sarvam STT](https://docs.livekit.io/agents/models/stt/sarvam.md)). One developer post reports that Whisper's silence loops disappeared after switching to Sarvam, but that is a single anecdote ([DEV Community](https://dev.to/nareshipme/whisper-hallucination-on-silence-why-your-transcript-loops-the-same-phrase-2pg4)). The bake-off has to measure noise-only and sub-second behaviour directly.

## Scribe v2 is the backup; Gemini and Bodhan are wildcards

### ElevenLabs Scribe v2 (batch REST): the fallback

**Accuracy evidence.** Scribe v2 has the strongest independent Hinglish evidence of any API. It scored **8.1% WER on Specific Labs' real Hindi-English calls**, against 19.3% for Deepgram Nova-3, 35.0% for Gemini 3.5 Flash and 75.7% for Groq Whisper ([Specific Labs](https://www.withspecific.com/benchmarks/speech-to-text)). On pure Hindi it sits one tier below Sarvam: 7.7% on Voice of India ([Voice of India v4](https://arxiv.org/html/2604.19151v4)) and 5.76 private / 7.92 public on Monsoon. Scribe v3 is a wash against v2 on Monsoon (5.47 / 8.31) ([Voice Arena](https://voicearena.com/stt-leaderboard/hindi)).

**Output script.** ElevenLabs documents the output Galla's romaniser expects: "Whether you pass English, Hindi, or no language code at all, English words remain in Latin script" ([ElevenLabs Scribe v2 upgrade](https://elevenlabs.io/blog/scribe-v2-just-got-an-upgrade)). Hindi comes back in Devanagari, which `nlu/romanize.py` converts (मैगी → maggi, कैश → cash).

**Biasing and billing.** Batch requests accept up to 1,000 keyterms of 50 characters each ([ElevenLabs STT capabilities](https://elevenlabs.io/docs/capabilities/speech-to-text)). Billing is **per second with no minimum** ([ElevenLabs API pricing](https://elevenlabs.io/pricing/api)), except that "requests with more than 100 keyterms have a minimum billable unit of 20 seconds" ([ElevenLabs Scribe v2 upgrade](https://elevenlabs.io/blog/scribe-v2-just-got-an-upgrade)). Galla must therefore stay at or below 100 keyterms. A 50-term list, matching Sarvam's, keeps the A/B fair.

**Latency.** Model time is negligible. Artificial Analysis measures Scribe v2 at about 100× real time, roughly 30 ms of compute for a 3 s clip ([AA leaderboard](https://artificialanalysis.ai/speech-to-text/non-streaming)), so network round-trip will dominate. No Indian region is documented.

**Free tier.** The Free plan gives **about 4.5–5 hours of batch transcription a month**; the pricing page contradicts itself on the exact figure ([ElevenLabs API pricing](https://elevenlabs.io/pricing/api)). That is about 5,400 three-second clips, or 4.5 hours of non-stop 20-clip-a-minute rush. The Free plan "does not include a commercial license" ([ElevenLabs help](https://help.elevenlabs.io/hc/en-us/articles/13313564601361)). That is fine for a hackathon demo but not for a shipped product. The pricing page does not say whether a card is needed or whether batch requests have a per-minute cap.

**Weaknesses.** Across all languages, Josh Talks found Scribe v2 trailing the best system by **9.8 points on 0–2 s segments**, but only 1.3 points on 14–16 s segments. **29% of its Hindi errors are insertions**. It occasionally writes an English word in Cyrillic, Chinese, Korean, Japanese or Thai script: 403 segments across 14 languages, where "Amazon Transcribe and Saaras v3 produced the expected script on the same audio" ([Josh Talks Scribe v2 report](https://elevenlabsreport.ai.joshtalks.com/)). Galla's line guard must therefore reject any character outside Devanagari, Latin and digits.

### Gemini 3.5 Transcribe: the no-card wildcard

`gemini-3.5-transcribe` is "Free of charge" on the AI Studio tier, needs no card, and India is a supported region ([AI Studio pricing](https://aistudio.google.com/docs/pricing); [available regions](https://aistudio.google.com/docs/available-regions)). Its Live sibling scores **5.11 / 7.17 on Monsoon**, ahead of both Scribe versions ([Voice Arena](https://voicearena.com/stt-leaderboard/hindi)). The batch model itself has no independent Hindi number.

It has `custom_vocabulary` with up to 1,000 terms ("best results … up to 100") and a `verbatim` mode. It applies inverse text normalisation, so number words become digits. It is called through the Interactions API (`POST /v1beta/interactions`), not `generateContent` ([Gemini transcription guide](https://aistudio.google.com/docs/transcribe.md.txt)), so Galla would need a new client class.

Three problems keep it out of the top two:

- **Unknown free limits.** Google no longer publishes per-model free limits; they "can be viewed in Google AI Studio" ([AI Studio rate limits](https://aistudio.google.com/docs/rate-limits)). Developers report 500 requests a day for Flash-Lite and 20 for 3.8 Flash ([Google AI forum](https://discuss.ai.google.dev/t/gemini-3-8-flash-free-tier-20-rpd-is-too-limited-for-practical-evaluation/180609)). A 500-request cap would last only 25–50 minutes at Galla's load.
- **Free-tier audio is "used to improve our products"** ([AI Studio pricing](https://aistudio.google.com/docs/pricing)). Customers' voices would go to Google.
- **Unpredictable script.** The docs never state the output script. In a Nov 2026 study, Gemini wrote the Hindi half of mixed recordings in Latin letters in 5 of 10 cases ([heylemon](https://arxiv.org/html/2611.16919v1)). Developers report Live input transcripts turning into Arabic or Tamil characters even under a Hinglish-only instruction ([Google AI forum](https://discuss.ai.google.dev/t/input-transcription-in-gemini-live-api-is-very-weird/112644)).

Gemini 3 Flash also carries a "severe short-utterance penalty" on Voice of India ([Voice of India v4](https://arxiv.org/html/2604.19151v4)). Use Gemini only as a bake-off entrant or an emergency key if both Sarvam and ElevenLabs signups fail, and pin the model name explicitly.

### Bodhan Indic-Transcribe: a board leader with thin documentation

Bodhan's Indic-Transcribe **leads Monsoon at 3.39 private / 5.60 public** ([Voice Arena](https://voicearena.com/stt-leaderboard/hindi)). Its hosted API uses "OpenAI-compatible request shapes" at `api.bodhan.ai/v1`, which is the shape Galla's Groq client already posts. New accounts get **₹10 of credit, about 100 minutes** at ₹0.10 a minute ([Analytics Vidhya](https://www.analyticsvidhya.com/blog/2026/09/bodhan-ai-indic-models/)).

The Core model writes English words in Devanagari, keeps spoken numbers as words, and documents no keyword biasing ([Indic-Transcribe-core card](https://huggingface.co/bodhan-ai/indic-transcribe-core)). Its rate limits and signup steps are undocumented.

Its lead also needs an asterisk. The model was built with AI4Bharat under IIT Madras's Mitesh Khapra ([Business Today](https://www.businesstoday.in/technology/artificial-intelligence/story/from-hindi-to-regional-accents-this-new-ai-model-is-built-to-understand-26-indian-languages-549708-2026-08-18)), a co-author of the Voice of India paper ([arXiv](https://arxiv.org/abs/2604.19151)). Voice of India's authors overlap with the team that runs the board. Bodhan's model card also quotes Voice of India numbers that do not match the paper. It is worth an hour in the bake-off if the console grants a key quickly, and no more.

### Deepgram and the excluded services

**Deepgram Nova-3** is the reserve. It is the only remaining service with an easy, no-card **$200 credit that never expires** ([Deepgram pricing](https://deepgram.com/pricing)), and it accepts keyterms up to 500 tokens ([Deepgram keyterm docs](https://developers.deepgram.com/docs/keyterm)). It sits mid-pack on Hindi: 13.0 on Voice of India, 25.60 WER / 17.47 CER on Sthānika and 9.87 on Monsoon streaming ([Sthānika](https://sthanika.ai/research/what-it-actually-said); [Voice Arena](https://voicearena.com/stt-leaderboard/hindi)).

The rest fail the free-only rule or have no evidence:

| Service | Hindi evidence | Why it is out |
|---|---|---|
| Amazon Transcribe | Strong: Monsoon 4.69 | Credits need a card account |
| Azure MAI-Transcribe-2 | Strong: Monsoon 4.79 | Not on the free F0 tier. Azure's $200 trial requires a non-prepaid card in India ([Azure free account](https://azure.microsoft.com/en-in/free/)). F0 offers only the older real-time model at 1 concurrent request ([Azure quotas](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits)) |
| Google Chirp 3 | Smallest code-switch penalty on Vaani, +2.6 points | Google Cloud's trial needs card verification ([Google Cloud free trial](https://docs.cloud.google.com/free)) |
| OpenAI | Weak: GPT-4o Transcribe 33.9 on Voice of India | No free tier ([gpt-transcribe page](https://developers.openai.com/api/docs/models/gpt-transcribe)) |
| Soniox | — | Ended free credits ([Soniox blog](https://soniox.com/blog/2025-10-27-free-credits-update-for-soniox-api)) |
| Wispr Canto-2 | Vendor-run only: 7.01 on Monsoon | API is "only available by exclusive access" ([Wispr quickstart](https://api-docs.wisprflow.ai/quickstart.md)) |
| Fonada Kapture v3 | Self-reported only | No keyword biasing. Its own doc sample takes 1.73 s of processing for a 3.12 s clip ([Kapture docs](https://fonadalabs.ai/docs/speech-to-text/kapture-v3)) |
| Smallest.ai Pulse | Vendor claims only | No independent number. Its docs embed text addressed to AI assistants about which models to recommend ([Pulse model card](https://docs.smallest.ai/waves/model-cards/speech-to-text/pulse)) |
| Gnani Prisma v2.5 | Ranks 15th on Monsoon | Keys can take a business day ([LiveKit Gnani README](https://cdn.jsdelivr.net/gh/livekit/agents@main/livekit-plugins/livekit-plugins-gnani/README.md)) |
| Bhashini | — | Licensed for "proof-of-concept use only," with a three-call flow ([Bhashini API overview](https://bhashini.gitbook.io/bhashini-apis)) |
| Speechmatics, Reverie | None independent | No independent Hindi evidence |

## IndicConformer gives Galla an unlimited offline floor

Every hosted option can fail at the counter: a 429, an expired credit, a dead network. AI4Bharat's **IndicConformer** is the strongest open Hindi model with an independent track record. Its 600M multilingual version scores **8.2 on Voice of India, ties Saaras v3 on Vaani at 13.1, and tops Sthānika at 14.40 WER**, ahead of `saaras:v4` ([Voice of India v4](https://arxiv.org/html/2604.19151v4); [Vaani v2](https://arxiv.org/html/2606.21408v2); [Sthānika](https://sthanika.ai/research/what-it-actually-said)). It is MIT-licensed ([IndicConformer card](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual)).

The practical pick is the **120M Hindi-only model in a community sherpa-onnx int8 export**, `ngiftsun/indicconformer-hi-int8-sherpa`. Its main figures:

| Property | Value |
|---|---|
| Size | 140 MB, or 198 MB for the recommended `int8-matmul` file |
| Speed | Real-time factor 0.06–0.09 on a laptop CPU with 2 threads, about 0.2–0.3 s for a 3 s clip |
| Clean accuracy (FLEURS) | 12.7–14.2% WER |
| Pink noise | 20.1% WER at 10 dB, 24.6% at 5 dB |

Source: [ngiftsun export](https://huggingface.co/ngiftsun/indicconformer-hi-int8-sherpa).

It loads through `sherpa_onnx.OfflineRecognizer.from_nemo_ctc`, part of the same library that already runs Galla's Silero VAD and CAM++. It therefore adds no Python dependencies, needs no Hugging Face token, and grows the image by about 0.2 GB. A competitor-run comparison puts the same model at **15.31 WER on Monsoon against 33.29 for Whisper-large-v3**. On 100 silent clips it invented **88 words, against Whisper's 538** ([Shruti card](https://huggingface.co/udgamlabs/shruti)).

It has real weaknesses:

- **English in Devanagari.** It writes English words in Devanagari ("document" → डॉक्यूमेंट), emits no punctuation, and spells numbers as words. Every line must pass through `romanize.py` and catalog fuzzy-matching.
- **Fast Hinglish.** On fast Hinglish (the MUCS 2021 test, clips of 4.5 s or less), it caught only **61% of Hindi words and 80% of English words** ([ngiftsun export](https://huggingface.co/ngiftsun/indicconformer-hi-int8-sherpa)).
- **No Docker measurement yet.** All speed figures come from x86 laptops or phones. None was measured in Galla's arm64 Docker VM.

Treat it as the line that keeps carts filling when the network dies, not as a rival to Sarvam.

The alternatives are weaker on evidence. Koyal-hi-120M scores better in one competitor table (11.64 on Monsoon, zero silent-clip words), but its model card, licence and runtime were not found. Shruti (55M) keeps English in Latin and does best on Hinglish (35.21 on MUCS), but scores 20.46 on Monsoon, and its ONNX Hindi build has a known looping clip ([Shruti card](https://huggingface.co/udgamlabs/shruti); [Shruti-ONNX](https://huggingface.co/udgamlabs/Shruti-ONNX)). Indic-Transcribe-core is a 4.6 GB PyTorch checkpoint with no documented CPU path ([card](https://huggingface.co/bodhan-ai/indic-transcribe-core)).

## Failover and line guards matter more than the last error point

### The ranked shortlist

| Rank | Service | Independent Hindi / Hinglish evidence | Output script | Biasing | Free allowance vs 10–20 clips/min | Noise and short-clip risk |
|---|---|---|---|---|---|---|
| **1 Primary** | Sarvam `saaras:v4` REST (wired) | Voice of India 5.0–6.2; Monsoon 3.69 (#2, v3); Vaani 13.1; Sthānika 14.68 (v4) | `translit` all Latin, digits; `codemix` Devanagari + Latin English | 50 keyterms × 64 chars | ₹100 ≈ 204 min, no expiry; 60 req/min; "verified user" step | Undocumented; top models degrade below 4 s |
| **2 Fallback** | ElevenLabs Scribe v2 batch | Hinglish calls 8.1 (best); Voice of India 7.7; Monsoon 5.76 | Devanagari + Latin English; rare foreign-script leaks | ≤100 keyterms (more triggers a 20 s billing floor) | ~4.5–5 h a month, per second, non-commercial | +9.8 points behind the leader on 0–2 s clips; 29% of Hindi errors are insertions |
| **3 Local** | IndicConformer 120M int8, sherpa-onnx | 600M: Voice of India 8.2, Sthānika 14.40; 120M: Monsoon 15.31 (competitor-run) | All Devanagari, numbers as words | None; catalog matching after | Unlimited; ~0.2–0.3 s per 3 s clip (estimated) | 88 invented words per 100 silent clips |
| Wildcard | Gemini 3.5 Transcribe | Live variant: Monsoon 5.11 | Undocumented; sometimes romanised; digits | ≤100 terms recommended | Free, no card; daily cap unknown (~500 reported for Flash-Lite) | Wrong-script reports; Flash has a short-clip penalty |
| Reserve | Deepgram Nova-3 | Voice of India 13.0; Sthānika 25.60 | Undocumented | 500-token keyterms | $200, no card, no expiry | Mid-pack |
| Retire | Groq whisper-large-v3 (current) | Vaani 32.8 (last); Hinglish calls 75.7 | Devanagari, drifts | Prompt only; prompting causes phantom words | ~12 clips/min sustained under the 10 s floor | ~87–100% hallucination on non-speech |

### The failover chain

Galla's HTTP client allows 15 s per request. That is far too long for a live counter. A stalled Sarvam call should give up after about 3 s, then go to Scribe on any 429, 5xx or timeout, and then to local IndicConformer. A line that came from the local model should be marked unconfirmed in the UI.

### Short clips are the biggest shared risk

Galla's typical line ("bees rupaye ka dhaniya") falls in the worst duration bin of every benchmark:

- **Amazon and Microsoft roughly double their error** from clips over 5 s to clips under 2 s (10.45 → 18.74 and 10.90 → 18.59) ([Voice of India v4](https://arxiv.org/html/2604.19151v4)).
- **The top models degrade sharply below 4 s**, Sarvam's included ([Vimarsha](https://arxiv.org/html/2609.24199)).
- **Gnani calls clips "under about a second" the "least reliable"** ([Gnani REST docs](https://docs.gnani.ai/api/STT/speech-to-text.md)).

The cheapest accuracy gain is therefore upstream of any vendor. Merge a sub-second fragment with the same speaker's neighbouring line when the gap is under about 300–500 ms. Drop clips with under about 0.4 s of voiced audio. Treat a standalone "haan" or "do" as low-confidence context, not a cart line.

### Numbers, names and noise need guards too

**Numbers and names are the weakest tokens everywhere.** In Smallest.ai's vendor-run Hinglish call test, **no provider recalled more than 35% of amounts** ([Smallest.ai benchmarks](https://smallest.ai/benchmarks/stt)). Across twelve systems, scored mostly on English words, names were wrong more often than other words, and 14–35% of each system's errors were digit-versus-word format mismatches ([heylemon](https://arxiv.org/html/2611.16919v1)). The parser, and the LLM that will replace it, must accept digits, Devanagari and romanised Hindi number words, and English number words, then canonicalise. Customer names belong in the keyterm list.

**Every biasing list is also an insertion risk.** AssemblyAI warns that large keyterm lists "can cause overcorrections and hallucinations" ([AssemblyAI keyterms](https://www.assemblyai.com/docs/streaming/keyterms-prompting)). Smallest warns that high boosts "insert keywords that weren't spoken" ([Smallest keyword boosting](https://docs.smallest.ai/models/documentation/speech-to-text-pulse/features/keyword-boosting.md)). Keep lists short.

**Reject transcripts that cannot be real.** Reject any transcript containing script outside Devanagari, Latin and digits. Reject transcripts running faster than about 4 words a second of audio. Keep Galla's stock-phrase filter.

## A 75-clip bake-off on 29 November decides it

No public benchmark answers Galla's actual question, so the decision should rest on the team's own audio. Record it on the demo laptop at the counter, and cut it with Galla's own Silero and pyannoteAI pipeline so clip boundaries match production. Save every clip as the 16 kHz WAV the pipeline produces.

Use 3–4 speakers: the shopkeeper plus 2–3 customers, including at least one woman and one speaker whose Hindi is not native. Record half of the speech clips with a phone playing a Hindi TV show about a metre away. Write the ground truth for every clip before running anything: the romanised text and the expected parser action.

| Bucket | Clips | Example lines | What it exposes |
|---|---|---|---|
| Quantities and prices | 20 | "do doodh", "aadha kilo cheeni", "dhai sau gram dhaniya", "bees rupaye ka dhaniya", "dedh kilo aloo", "teen packet Maggi" | Number words, fractions, digit vs word output |
| Items and brands | 15 | Every one of the 37 catalog items at least once, e.g. Parle-G, Kurkure, Surf Excel, Colgate, toor dal, kadi patta, agarbatti | Brand recall, English inside Hindi |
| Names, khata, payment | 10 | "Ravi ke khate mein likh do", "Sunita ji ka kitna baaki hai", "UPI se", "cash de diya" | Customer names, payment words |
| Sub-second replies | 10 | "haan", "do", "bas", "nahi", "UPI" | Empty vs wrong vs right on clips under 1 s |
| English-heavy | 5 | "two Maggi and one Coke", "one kg Surf Excel" | English lines under the `hi-IN` pin |
| Noise only | 15 | TV babble, street traffic, customers chatting off-mic, scale and utensil clatter, fan hum; 0.5–3 s cuts, ideally real false triggers from the pipeline | Phantom cart lines |

Run each clip through these variants:

- Sarvam v4 `translit` with the current `name_en` keyterms
- Sarvam v4 `translit` with a 50-term spoken-brand-and-name list
- Sarvam v4 `translit` with no keyterms
- Sarvam v4 `codemix`, then `romanize.py`
- Sarvam v3 `translit`, as a control for the version change
- Scribe v2 with no keyterms, and Scribe v2 with the same 50-term list
- IndicConformer 120M, then `romanize.py`
- Groq whisper-large-v3, as the baseline
- Optionally, Gemini 3.5 Transcribe and Bodhan

Galla's existing `python -m app.stt clip.wav --provider sarvam --mode translit --mode codemix` already prints each variant's milliseconds and parsed action. Adding Scribe and IndicConformer classes behind the same `transcribe()` interface extends it to the whole matrix. Seventy-five clips of about 2 s cost roughly ₹1.25 per Sarvam variant.

| Metric | How to score it | Suggested bar |
|---|---|---|
| **Cart-line exact match** (decision metric) | Parsed item, quantity, unit, amount, customer and payment method all equal ground truth | Highest wins |
| Number accuracy | Quantity and amount correct on the 20 quantity clips | Report separately |
| Brand and name recall | Correct catalog item or customer name, any spelling the parser accepts | Report separately |
| CER on romanised text | Character error after Galla's normaliser (secondary; spelling-tolerant) | Tie-breaker |
| Noise-only phantoms | Noise clips that yield any cart action, and any non-empty text | **Zero cart actions** |
| Sub-second outcome | Right, empty or wrong on the 10 short clips | Wrong is worse than empty |
| Script leakage | Any character outside Devanagari, Latin, digits and punctuation | Zero |
| Latency | p50 and p95 wall-clock time per clip, from inside Docker on the demo network, three runs at different times | p50 under 1 s, p95 under 1.5 s |
| Rate-limit soak | 5 minutes at 20 clips a minute | No 429s |
| Repeatability | 10 clips run twice | Same parsed action |

Read the results with the sample size in mind. Sixty speech clips yield roughly 150–200 scored fields. At 80% accuracy the 95% margin on 200 fields is about ±5.5 points, so a gap under about 8 points between two services is a tie unless the per-clip wins are lopsided.

Zero phantoms in 15 noise clips proves less than it seems. By the rule of three, the true phantom rate could still be up to 20%, so a single phantom cart line should disqualify a variant, while a clean sheet only fails to disqualify it.

The decision rule follows from that:

- **Keep Sarvam as primary** unless another service beats it on cart-line exact match by more than about 8 points with no phantoms and a p50 under 1 s.
- **Pick the `translit` or `codemix` mode, and the keyterm list,** that scores best.
- **Make the next-best service from a different vendor the fallback.**

Recording takes about two hours on the morning of 29 Nov and scoring about two hours that afternoon. That leaves the evening to wire the failover chain before the 30 Nov deadline.

## What changes from the Tamil-era reports

The two earlier reports assumed Tamil, Hindi and English, and assumed a streaming transcriber. Galla now targets Hindi and English, sends one REST request per diarized clip, and gets speaker labels from pyannoteAI plus a local shopkeeper voiceprint. Several conclusions shift.

| Earlier conclusion | Update for Hindi + English, per-clip REST |
|---|---|
| Sarvam primary, ElevenLabs **Scribe v3 Live** (WebSocket) fallback, justified by Scribe's ~6-point Tamil gap | Keep Sarvam. The fallback becomes **Scribe v2 batch REST** per clip. On Hindi the gap shrinks to 2.7 points on Voice of India (7.7 vs 5.0) and about 2 on Monsoon (5.76 vs 3.69). Live diarization no longer matters, and a live stream bills silence |
| Use Sarvam `codemix` | Galla runs `translit`. Both are valid, and the bake-off should choose, since `codemix` output passes through Galla's catalog-aware romaniser |
| IndicConformer is "not a drop-in"; ONNX exports unvetted; post-hackathon work | A sherpa-onnx int8 export with published accuracy, noise and speed figures loads through the `from_nemo_ctc` API Galla already ships. It is now the recommended local fallback |
| Smallest.ai Pulse as the fallback if Sarvam credits run short | Demoted. Its Sarvam comparison is vendor-run, its $1 credit is tiny, and its docs contain AI-directed recommendation text. No independent Hindi number exists |
| Tune Sarvam's streaming WebSocket (`silence_duration_ms`, flush, 60 s idle close) | Moot for per-clip REST. The binding limits are now 30 s per request and 60 requests a minute |
| Soniox "suits Hindi well" at 6.2% on FLEURS | Independent Sthānika scores Soniox async-v5 at 19.42 against Sarvam's 14.68, and Soniox offers no free credits |
| Speechmatics and AWS as hosted speaker-labelling options | The speaker layer is solved locally. As pure transcription, AWS is strong (Monsoon 4.69) but card-gated. Speechmatics has no independent Hindi number and no Hindi-English pack ([Speechmatics languages](https://docs.speechmatics.com/speech-to-text/languages)) |
| Deepgram and AssemblyAI excluded over Tamil (Deepgram 67.8 on Voice of India Tamil) | On Hindi, Deepgram is mid-pack and usable as a $200 no-card reserve. AssemblyAI stays weak at 19.3 on Voice of India |
| ElevenLabs `secondary_languages` set to Tamil, Hindi and English | Pin `hi-IN` (Sarvam) or Hindi (Scribe). Code-mixed English is handled inside the Hindi model |

One internal conflict in this round's notes is also resolved. One note could not find the Sthānika benchmark, but another fetched it ([Sthānika](https://sthanika.ai/research/what-it-actually-said)). The fetched report stands, and it supplies the only independent `saaras:v4` number.

## Conclusion

For a per-clip design, billing granularity and rate shape matter almost as much as accuracy. Groq's 10-second floor, Gemini's undisclosed daily caps and ElevenLabs' 20-second keyterm floor each decide more than a point of WER does, and they only show up when the arithmetic is done against 10–20 clips a minute. Script turned out to matter less than expected. Galla's romaniser already absorbs Devanagari, Latin and mixed output, so the choice can rest on accuracy and quota, with Sarvam's `translit` as a bonus rather than a requirement.

The evidence also points to something beyond vendor choice. The public benchmarks agree on which services hear Hindi best, but none of them scores the things a shop bill depends on: quantities, brands, names, half-second replies and noise that should produce nothing. Galla's 75 labelled counter clips will be the first dataset to measure them, and they will keep paying off after the hackathon, when Saaras v5 or a new Scribe arrives and the bake-off can be rerun in minutes. Until then, the largest likely gains are cheap ones that need no new vendor: merging sub-second fragments, spending keyterms on brands and customer names, and rejecting impossible transcripts.
