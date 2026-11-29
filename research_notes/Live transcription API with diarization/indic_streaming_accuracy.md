# Streaming (live) STT and diarization accuracy on Tamil, Hindi and code-mixed Tamil-English / Hindi-English: Soniox, Speechmatics, Azure, AWS, Google Chirp 3, ElevenLabs Scribe v3 Live / v2 Realtime, Deepgram Nova-3, Sarvam

Context for the report writer: this note fills gaps left by `research_notes/Speaker voiceprint tool for Galla/whisper_and_indic_asr.md`, which already covers the Voice of India numbers for Sarvam, Gemini, IndicConformer, Scribe v2, AssemblyAI, GPT-4o and Deepgram, the Indic DiarBench overall DER/cpWER, the Sthānika IndicVoices numbers, and Vimarsha's text findings. Research is current to 28 Nov 2026. Source labels used below:
- **Independent**: no author works for an evaluated vendor.
- **Vendor-authored**: a paper with an evaluated vendor's employees among its authors.
- **Vendor-published**: a vendor's own marketing or benchmark page, about itself or about competitors.

Metrics are not comparable across benchmarks. OIWER (orthographically-informed WER, which accepts spelling variants via a lattice), plain WER, cpWER (speaker-attributed WER) and DER each measure different things, and FLEURS/Common Voice are read speech.

## Q1. Which live-capable API transcribes Tamil and Hindi most accurately, per independent evidence?

### Takeaway
Among APIs that offer live transcription, Sarvam (Saarika/Saaras) has the best Tamil and Hindi accuracy in every independent benchmark that includes it. **AWS Transcribe is the surprise runner-up.** In the independent Voice of India benchmark, its Tamil OIWER is 19.3, slightly better than ElevenLabs Scribe v2 (20.4) and IndicConformer (19.9). Its Hindi OIWER is 6.8, against 7.7 for Scribe v2. Microsoft/Azure trails clearly (Tamil 28.0, Hindi 11.4), and Deepgram Nova-3 is worst on Tamil (67.8).

There is no independent Tamil number for Soniox real-time, Speechmatics or Google Chirp 3:
- **Soniox:** the only independent Tamil figure is for its async model, and it is weak (Sthānika Tamil WER 49.91% vs 32.10% for Saaras v4).
- **Google Chirp 3:** has independent Hindi numbers only (Vaani: behind Saaras v3 and Gemini, ahead of Azure).
- **Speechmatics:** has only its own FLEURS figures.

All Voice of India, Vaani and Sthānika numbers come from batch or unspecified API modes, not confirmed streaming.

### Cited Findings
**Voice of India (independent: IIT Madras + Josh Talks; unscripted telephone speech; OIWER %)**

The previous note's table omitted the Amazon and Microsoft rows. I extracted them from Table 2a of the PDF. Column order is as / bn / bho / gu / hi / hne / ka / mai / ml / mr / or / pa / ta / te / ur. I validated the alignment by checking that the Scribe v2 row reproduces the known Tamil 20.4 and Hindi 7.7. Source: [Voice of India, arXiv 2604.19151 (PDF)](https://arxiv.org/pdf/2604.19151).

  | System (live-capable?) | Tamil | Hindi | Telugu | Kannada | Malayalam |
  |---|---|---|---|---|---|
  | Sarvam Audio | 14.2 | 5.0 | 18.2 | 16.3 | 18.9 |
  | Saarika 2.5 (Sarvam STT; Sarvam offers streaming) | 14.9 | 6.2 | 18.9 | 16.4 | 18.9 |
  | Gemini 3 Pro (not a streaming STT API) | 15.7 | 6.0 | 21.9 | 19.9 | 21.7 |
  | **Amazon Transcribe** | **19.3** | **6.8** | 19.7 | 18.6 | 28.2 |
  | IndicConformer (open) | 19.9 | 8.2 | 23.7 | 21.4 | 26.0 |
  | ElevenLabs Scribe v2 | 20.4 | 7.7 | 23.0 | 19.2 | 23.0 |
  | **Microsoft Speech-to-Text (Azure)** | **28.0** | **11.4** | – | – | 40.9 |
  | Deepgram Nova-3 | 67.8 | 13.0 | 43.1 | 53.7 | – |

- Other Microsoft STT values in the same table: Bengali 25.4, Bhojpuri 38.1, Chhattisgarhi 34.5, Marathi 31.9, Urdu 25.2. The paper groups "Microsoft STT" with Gemini 3 Flash as "Tier II: Competent but fragile systems (Ranks 7–8, WER 21%–30%)" and notes it "struggles with underrepresented languages… Bhojpuri and Malayalam." Other Amazon values: Bengali 9.1, Marathi 11.3, Odia 17.9, Punjabi 15.9. — [Voice of India PDF](https://arxiv.org/pdf/2604.19151)
- Voice of India says only that "All models are evaluated using their default inference configurations." It does not say whether streaming or batch endpoints were used. Soniox, Speechmatics and Google Chirp were not evaluated. — [Voice of India PDF](https://arxiv.org/pdf/2604.19151)
- **Short-utterance effect (Voice of India, directly relevant to 1 to 3 s counter turns):**
  - "Short utterances are most affected due to limited semantic context."
  - Amazon STT degrades from 10.45% (>5 s) to 18.74% (<2 s), and Microsoft STT from 10.90% to 18.59%.
  - Gemini 3 Flash "exhibits a severe short-utterance penalty."
  - Audio quality matters too: Scribe rises from 15.31% to 25.20%, and Gemini 3 Pro from 13.42% to 23.44%, between the best and worst DNSMOS quality quartiles.
  - Source: [Voice of India PDF](https://arxiv.org/pdf/2604.19151)
- **FLEURS rankings invert on real speech.** Voice of India Fig. 3 shows FLEURS WERs of Gemini 2.5 Pro 6.9, Gemini 2.5 Flash 7.0, Scribe 7.6, Sarvam Audio 8.2, GPT-4o Transcribe 9.1 and Deepgram Nova-3 16.7. On Voice of India, Sarvam Audio ranks first (16.1) and Scribe falls to 21.7, Deepgram to 30.9 and GPT-4o to 40.3. These values were read from the figure's text layer. The figure has both a lattice column and a single-reference column, and I could not be sure which column these values belong to. — [Voice of India PDF](https://arxiv.org/pdf/2604.19151)

**Vaani Benchmark V1.0 (Hindi only; spontaneous image-description speech; 5,050 utterances, 1,062 speakers, 10.91 h, 102 districts; mean clip 7.8 s, range 1.3 to 20 s; WER %)**
- Results under three scoring approaches (WER falls from Approach 1 to Approach 3; Approach 3 can use up to three human references): — [Vaani Benchmark, arXiv 2606.21408v2](https://arxiv.org/html/2606.21408v2)

  | System | App. 1 | App. 2 | App. 3 |
  |---|---|---|---|
  | Gemini-3.1-Pro | 19.0 | 15.6 | 12.3 |
  | Sarvam Saaras v3 | 19.5 | 16.4 | 13.1 |
  | IndicConformer-600m (open) | 20.0 | 16.8 | 13.1 |
  | Gemini-3.5-Flash | 22.0 | 18.7 | 15.3 |
  | **Google Chirp 3** | **22.5** | **19.2** | **15.6** |
  | Shrutam-HindiASR-1.0 (open) | 24.5 | 21.5 | 18.1 |
  | Gemma4-E2B-IT (open) | 26.2 | 23.2 | 19.4 |
  | **Azure Speech** | **26.6** | **23.6** | **18.7** |
  | OmniASR_LLM_1B (open) | 32.2 | 29.3 | 25.6 |
  | Whisper-large-v3 | 32.8 | 30.0 | 26.4 |

- In the Vaani background-speech condition, "Chirp 3 performs best." The paper does not state whether APIs were called in streaming or batch mode. AWS, Deepgram, ElevenLabs, Soniox and Speechmatics were not evaluated. — [Vaani v2](https://arxiv.org/html/2606.21408v2)

**Sthānika (independent; IndicVoices; already summarised in the earlier note)**
- Soniox stt-async-v5 scored Tamil 49.91% and Hindi 19.42% WER, against Sarvam saaras:v4 at 32.10% / 14.68% and Deepgram nova-3 at 35.02% / 25.60%. This is the only independent Soniox Tamil number found, and it is for the async model, not real-time. — [Sthānika report](https://sthanika.ai/research/what-it-actually-said)

**Vendor-published numbers (label as claims)**
- **Speechmatics, Tamil (FLEURS):** Speechmatics Enhanced 14.06%, Microsoft Azure 16.19%, Google Chirp 2 17.64%, Whisper Large v3 23.97%, Deepgram Nova-2 "not supported." The page does not say whether these numbers are real-time or batch and gives no date. The FAQ separately claims "up to 96% word accuracy," which does not match 14.06% WER. — [Speechmatics Tamil page](https://www.speechmatics.com/speech-to-text/tamil)
- **Speechmatics, Hindi (FLEURS):** Speechmatics Enhanced 5.76%, Amazon Transcribe 6.14%, Microsoft Azure 6.29%, Google Chirp 2 11.14%, Deepgram Nova-2 16.89%, Whisper Large v3 21.06%. These figures come from the search-result extract; I did not re-open the page. — [Speechmatics Hindi page](https://www.speechmatics.com/speech-to-text/hindi)
- **AssemblyAI benchmark page (a competitor running other vendors on default settings; runs dated 2026-08-18 to 2026-11-20):**
  - FLEURS Hindi WER: Google Gemini 3.5 Live 5.0, Soniox Realtime v6 6.2, Soniox Realtime 6.3, AssemblyAI-STT-3.7-Realtime 7.3, Universal-3.6 Pro 7.5, Meta Muse Voice Transcribe 8.1, Azure 8.6, ElevenLabs Scribe v3 Live 9.3, OpenAI GPT Realtime 10.4, GPT-4o Transcribe 12.4, Deepgram Nova-3 20.4, Deepgram Flux 20.1.
  - Tamil is not in its 18-language set.
  - The table appears to be on the realtime tab, but it mixes product names, so the streaming/batch mode of each row is not confirmed.
  - Source: [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **Soniox comparison pages:**
  - "Soniox vs ElevenLabs" (Hindi and Tamil) cites Soniox at 1.25% WER vs 3.16% for ElevenLabs Scribe v2 Realtime on a "2026 streaming benchmark."
  - "Soniox vs OpenAI" cites 1.25% vs 3.24% with identical numbers on its Hindi, Tamil and Telugu pages, which looks templated. Treat both as unreliable per-language evidence.
  - "Soniox vs Deepgram" (Hindi) cites a 2025 study: Soniox 7.4%, AssemblyAI 20.6%, Deepgram 25.2%.
  - The "Soniox vs Speechmatics" Tamil page gives no numbers at all, only "native-speaker accuracy across Tamil."
  - Sources: [Soniox vs ElevenLabs Hindi](https://soniox.com/compare-stt/soniox-vs-elevenlabs/hindi); [Soniox vs OpenAI Tamil](https://soniox.com/compare-stt/soniox-vs-openai/tamil); [Soniox vs Deepgram Hindi](https://soniox.com/compare/soniox-vs-deepgram/hindi); [Soniox vs Speechmatics Tamil](https://soniox.com/compare/soniox-vs-speechmatics/tamil)
- **Soniox benchmark page (Nov 2026, real-time streaming):** English only, 1,000 smart-turn samples. stt-rt-v6 0.74%, AssemblyAI 0.89%, Azure 0.98%, Speechmatics linden-1 1.11%, AWS 1.26%, Deepgram nova-3 1.32%, Google latest-long 2.46%, ElevenLabs scribe_v2_realtime 3.05%. It has no Tamil or Hindi rows, and "number formats are ignored." — [Soniox benchmarks](https://soniox.com/benchmarks)
- **Gnani.ai (competitor; GramVaani Hindi, May 2026):** Sarvam Saarika v3.0 26.12% WER vs ElevenLabs Scribe v1 37.46%. — [Gnani.ai research page](https://www.gnani.ai/resources/research/the-rural-india-asr-problem-engineering-speech-recognition-for-background-noise)
- **Google Chirp 3:** available through Speech-to-Text V2 `StreamingRecognize` (model `chirp_3`). The docs give no per-language WER. — [Google Chirp 3 docs](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3)

**Public leaderboards**
- **Artificial Analysis streaming STT benchmark (1 Jun 2026):**
  - Datasets: AA-AgentTalk, Earnings22, VoxPopuli (~8 h). No Hindi or Tamil, and no per-language breakdown.
  - English results: Scribe v2 Realtime 3.64% first-final, Deepgram Nova-3 Realtime 6.7%, Soniox Realtime "least accurate at 11.9%." Google Chirp 3 Streaming appears only on VoxPopuli (2.2% partial).
  - Speechmatics, Azure and AWS are absent.
  - Sources: [AA streaming article](https://artificialanalysis.ai/articles/new-streaming-speech-to-text-benchmark-aa-wer-streaming); [AA methodology](https://artificialanalysis.ai/speech-to-text/methodology)
- **Conflicting English results for Soniox:** AA ranks Soniox real-time last at 11.9% WER, while Soniox's own page ranks stt-rt-v6 first at 0.74%. The datasets differ. — [AA streaming article](https://artificialanalysis.ai/articles/new-streaming-speech-to-text-benchmark-aa-wer-streaming); [Soniox benchmarks](https://soniox.com/benchmarks)
- **Other leaderboards:** I found no Hugging Face Open ASR Leaderboard Indic track, and no public IndicVoices leaderboard with commercial streaming APIs, in this session's searches.

### Inferences
- **Ranking for Galla (live-capable APIs, Tamil and Hindi, independent evidence only):** Sarvam > AWS Transcribe ≈ ElevenLabs Scribe v2 > Azure ≫ Deepgram Nova-3. Soniox, Speechmatics and Google Chirp 3 cannot be placed on Tamil from independent data. On Hindi, Chirp 3 sits between Saaras v3 and Azure in Vaani.
- **Benchmark caveat:** this ranking is built from batch or unspecified-mode results, and real-time endpoints for some vendors (e.g., AWS Transcribe Streaming, Scribe v2 Realtime) may use different models.
- **AWS on noisy audio:** AWS's strong Voice of India Tamil result clashes with its weak in-the-wild robustness in Vimarsha (COF 12.2 → IW 36.8, from the earlier note). Shop noise may erase AWS's advantage.
- **Vendor FLEURS tables are not decision-grade.** Voice of India shows FLEURS rankings invert on real Indian speech. Speechmatics' and ElevenLabs' FLEURS-based claims are therefore weak evidence for kirana audio.

### Gaps
- There are no independent Tamil numbers for Soniox real-time (stt-rt-v5/v6), Speechmatics (any mode) or Google Chirp 3. There are no independent Hindi numbers for Speechmatics.
- No benchmark evaluates ElevenLabs Scribe v3 / v3 Live on Tamil. The only Hindi figure is the AssemblyAI-run FLEURS figure (9.3).
- Voice of India and Vaani do not state the API mode, so their numbers cannot be assumed to hold for streaming endpoints.
- Vaani's author affiliations and funding were not captured. The dataset is published under ARTPARK-IISc as part of the Vaani Project. I did not verify, in this session, any Google involvement that could bear on Chirp 3's favourable result.
- The Soniox 2025 multilingual benchmark PDF (soniox.com/media/SonioxSTTBenchmarks2025.pdf) returned 403, so its Hindi and Tamil rows for all vendors could not be read.

## Q2. How large is the streaming-vs-batch accuracy gap for each vendor on Indic languages?

### Takeaway
No independent benchmark measures the same vendor in streaming and batch mode on Tamil or Hindi. The only same-system Indic measurement is a small vendor's self-report (60dB, Hindi). Its streaming WebSocket path was about 2.5 WER points worse than its batch path (15.49% vs 12.96%, ~20% relative), with the largest gaps on conversational sets (MUCS +3.2, Kathbath +2.4). Sarvam claims no loss in streaming. English-only evidence suggests streaming costs some accuracy, but the size varies by vendor. For Galla, the gap should be assumed to exist and measured on its own audio.

### Cited Findings
- **60dB Hindi benchmark (vendor-published; 9,997 clips; generated 31 May 2026, updated 29 Jul 2026):** 60dB HTTP/batch scored 12.96% WER across all 6 datasets and WebSocket/streaming 15.49%.

  | Dataset | Batch | Streaming |
  |---|---|---|
  | Common Voice | 17.72 | 20.21 |
  | FLEURS | 13.09 | 13.72 |
  | Kathbath | 12.83 | 15.20 |
  | Kathbath-noisy | 14.14 | 16.43 |
  | MUCS | 10.90 | 14.09 |

  The page explains that streaming "commits words incrementally under latency constraints." Competitor columns (ElevenLabs 16.66%, Deepgram 21.46%, Sarvam AI 23.16%, all 6 sets) were pre-computed by dataset publishers in unstated modes, possibly older API versions. One dataset was "published by Ringg AI — a competitor's own benchmark." — [60dB Hindi ASR benchmark](https://60db.ai/benchmarks/hindi-asr)
- **Sarvam (vendor claim):** Saaras V3 is ~19% WER on IndicVoices, and "The same level of accuracy is preserved in streaming configurations." — [Sarvam blog: Saaras V3](https://www.sarvam.ai/blogs/asr)
- **Vimarsha (partly vendor-authored):** "All models are evaluated via their respective batch or streaming APIs under default configurations." The mode is not given per API, so no gap can be computed. — [Vimarsha, arXiv 2609.24199](https://arxiv.org/abs/2609.24199)
- **Artificial Analysis (English):** no batch numbers are given alongside streaming. Within streaming, "First Final" is "only ~0.7pp more accurate than First Partial on average." Voxtral (5.3% final vs 9.6% partial) and GPT Realtime Whisper (5.1% vs 7.5%) are exceptions. — [AA streaming article](https://artificialanalysis.ai/articles/new-streaming-speech-to-text-benchmark-aa-wer-streaming)
- **General English study:** streaming APIs showed "a significantly higher error rate compared to batch transcription," attributed to separate faster streaming models. Taken from a search-result extract; the full paper was not opened. — [arXiv 2408.16287](https://arxiv.org/pdf/2408.16287)
- **AssemblyAI benchmarks:** the page lists realtime and pre-recorded products under different names. No same-model streaming-vs-batch pair was visible in the extracted content. — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)

### Inferences
- **Indirect comparisons are invalid.** Comparing a vendor's batch number on one dataset (e.g., Soniox async on IndicVoices, 19.42% Hindi) with its realtime number on another (Soniox Realtime v6 on FLEURS, 6.2% Hindi) says nothing about the gap. The datasets differ too much.
- **The gap matters more for Galla.** Galla's 1 to 3 s turns give streaming models little right-context, and Voice of India already shows short-utterance WER nearly doubling for Amazon and Microsoft (batch or unspecified mode). Streaming endpointing on 1 to 3 s turns probably adds to that, but no source measures it.
- **A practical hedge:** stream for live display, then re-transcribe each finalized short utterance with a batch endpoint for the bill line. This is design reasoning, not measured.

### Gaps
- There is no independent streaming-vs-batch measurement for any vendor (Soniox, Speechmatics, Azure, AWS, Google Chirp 3, ElevenLabs, Deepgram, Sarvam) on Tamil or Hindi.
- Sarvam's "no loss in streaming" claim is unverified by third parties.
- I did not determine which mode each API used in Vimarsha, Voice of India, Vaani or Indic DiarBench.

## Q3. Is there any independent measurement of realtime diarization quality on Indian-language conversation?

### Takeaway
No. I found no independent or vendor benchmark of a commercial streaming diarization API on Tamil or Hindi conversation.
- **Closest evidence:** Indic DiarBench (vendor-authored by Sarvam + AI4Bharat). It evaluates commercial APIs on Indian multi-speaker audio, apparently in batch mode.
- **Indic DiarBench per-language results (from the heatmap):** Tamil cpWER is Sarvam 48, Gemini 3 Pro 61, AWS 63, Azure 63, Scribe 70, Deepgram 90. Hindi cpWER is Sarvam 31, AWS 37, Gemini 39, Scribe 44, Azure 49, Deepgram 49. Scribe has the highest speaker-confusion share among the ASR APIs.
- **Only streaming diarizer measured on Indic audio:** the open NVIDIA Streaming Sortformer v2.1, in an independent CIIL paper. It scored 22.34% DER overall, against 17.58% for the batch pyannoteAI Precision-2.
- **Realtime commercial diarization comparisons are English-only and competitor-run:** AssemblyAI's page, on CALLHOME/AMI/DiPCo/NOTSOFAR, gives Azure 20.4, Speechmatics Enhanced 22.2, AWS 27.5, Soniox 31.8 and Deepgram 34.0 DER. The same page says Google has no streaming diarization and Scribe v2 Realtime has none.

### Cited Findings
**Indic DiarBench per-language heatmap values (vendor-authored: Sarvam AI + AI4Bharat/IIT Madras; ~108 h, 22 languages, 2 to 9 speakers)**
- I extracted these values from the PDF text layer. Columns are assumed to follow alphabetical ISO order (as, bn, brx, doi, gu, hi, kn, ks, kok, mai, ml, mni, mr, ne, or, pa, sa, sat, sd, ta, te, ur). That assumption reproduces the earlier note's eyeballed Sarvam and Scribe values. — [Indic DiarBench PDF, arXiv 2607.23808](https://arxiv.org/pdf/2607.23808)

  | System | Tamil cpWER | Hindi cpWER | Tamil WDER | Hindi WDER |
  |---|---|---|---|---|
  | Sarvam | 48 | 31 | 34 | 39 |
  | Gemini 3 Pro | 61 | 39 | 35 | 32 |
  | AWS Transcribe | 63 | 37 | 35 | 41 |
  | Azure STT | 63 | 49 | 38 | 42 |
  | ElevenLabs Scribe | 70 | 44 | 45 | 44 |
  | Deepgram Nova-3 | 90 | 49 | 48 | 36 |
  | AssemblyAI | 90 | 50 | – | – |

  Other AWS cpWER values: Telugu 57, Kannada 53, Malayalam 56. Other Azure values: Telugu 66, Kannada 69, Malayalam 70.

- **Overall error decomposition (duration-weighted, %):** — [Indic DiarBench PDF](https://arxiv.org/pdf/2607.23808)

  | System | DER | cpWER | WDER | Miss | FA | Confusion |
  |---|---|---|---|---|---|---|
  | Sarvam | 16.0 | 38.8 | 33.1 | 6.3 | 3.9 | 5.9 |
  | AWS | 23.5 | 43.7 | 34.3 | 13.1 | 3.1 | 7.4 |
  | ElevenLabs Scribe | 35.0 | 58.3 | 40.7 | 13.6 | 6.2 | 15.3 |
  | Azure | 34.8 | 60.8 | 39.5 | 24.4 | 1.7 | 8.7 |
  | Deepgram Nova-3 | 32.0 | 63.2 | 39.3 | 18.3 | 5.4 | 8.3 |
  | Gemini 3 Pro | 74.0 | 58.9 | 33.0 | 41.7 | 5.8 | 26.5 |

  Azure's "conservative voice-activity detection" gives low false alarms but high missed detection. Gemini's misses come partly from "missed detection on small utterances like affirmations and interjections." The authors conclude that speaker-attributed recognition "remains challenging in short-utterance, high-overlap, and low-resource settings."
- **Indic DiarBench protocol:** DER is scored with no collar and with overlap included. "All systems were provided the same single-channel mixed audio." Streaming vs batch is not stated, and the evaluation covers whole recordings. Speechmatics, Soniox and Google STT were not evaluated. Tamil overlap is 12.4% and Hindi 16.6%. — [Indic DiarBench PDF](https://arxiv.org/pdf/2607.23808)
- **Anuvani-Diarization (Central Institute of Indian Languages authors, independent of the vendors; arXiv 2610.20327):** re-runs diarizers on IndicDiarBench (1,164 recordings, 107.7 h). — [Anuvani-Diarization](https://arxiv.org/html/2610.20327)
  - Pooled DER: Anuvani 17.11, pyannoteAI Precision-2 (commercial API, batch) 17.58, DiariZen 18.31, NVIDIA Nemotron-3-Diarization 18.71, pyannote community-1 21.65, **NVIDIA Streaming Sortformer 4-spk v2.1 22.34** (miss 8.94 / FA 4.32 / confusion 9.07), Sortformer v1 39.66.
  - Hindi: best non-Anuvani system Nemotron-3 at 16.34. Tamil: best non-Anuvani system pyannoteAI Precision-2 at 15.18. Per-system Hindi/Tamil figures for the others are not given.
  - DER rises with speaker count: 2 speakers 12.26, 4 speakers 17.62, 6 speakers 21.86.
  - Diarizers output 24.9% to 32.1% same-speaker gaps under 0.5 s, while references segment at utterance boundaries. Bridging gaps below 0.8 to 1.0 s cuts DER by 1.9 to 4.1 pp.
- **AssemblyAI realtime diarization table (competitor-run; English; runs 2026-08-20 to 2026-10-15):** — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)

  | System | Mean DER | CALLHOME | AMI | DiPCo | NOTSOFAR |
  |---|---|---|---|---|---|
  | AssemblyAI Universal-3.6 Pro Realtime | 16.68 | 13.74 | 18.79 | 22.10 | 12.09 |
  | Azure Realtime STT | 20.43 | 20.21 | 18.00 | 24.30 | 19.19 |
  | Speechmatics Enhanced Realtime | 22.16 | 14.58 | 19.96 | 28.37 | 25.74 |
  | Speechmatics Standard Realtime | 25.71 | 25.43 | 21.27 | 24.68 | 31.47 |
  | AWS Transcribe Streaming | 27.48 | 27.89 | 26.16 | 32.09 | 23.79 |
  | Soniox Realtime | 31.77 | 19.83 | 46.27 | 27.23 | 33.76 |
  | Deepgram Nova-3 Multi | 32.05 | 30.44 | 31.82 | 39.93 | 26.03 |
  | Deepgram Nova-3 | 34.01 | 30.46 | 33.86 | 45.35 | 26.37 |

  - The page lists ElevenLabs Scribe v2 Realtime as not supporting diarization, and states for Google that "speaker diarization is not supported in live streaming sessions."
  - ElevenLabs Scribe v3 Live (which supports realtime `diarize=true` per the earlier note) has no DER on this page.
  - "Competitors ran on default settings and may do better tuned."
  - An earlier search-result extract described the DER protocol as a 0.25 s collar with overlap excluded. That is more lenient than Indic DiarBench, and I did not confirm it in the fetched text.

### Inferences
- **Choosing among realtime diarization vendors means extrapolating from two sources,** neither of which matches Galla's setting:
  - English realtime DER, competitor-run: Azure and Speechmatics best, then AWS, with Soniox and Deepgram worst.
  - Indic batch-mode joint results, vendor-authored: Sarvam best, then AWS. Scribe has the highest ASR-API speaker confusion (15.3%), and Azure misses the most speech.
- **For short turns, Azure's conservative VAD (24.4% miss) is a specific risk** for 1 to 3 s counter turns and interjections ("haan", "rendu").
- **Batch numbers are likely an upper bound for realtime quality.** Streaming diarizers have no future context. The one Indic streaming diarizer measured (Streaming Sortformer v2.1) is about 4.8 pp DER worse than the best batch systems on the same Indic data, driven by speaker confusion (9.07 vs 4.82 for pyannoteAI). This is the only Indic evidence on the streaming-diarization penalty, and it comes from an open model, not an API.
- **Indic DiarBench's turns are longer than Galla's.** It uses meeting-style recordings with 2 to 9 speakers, while kirana turns are 1 to 3 s. Neither benchmark scores speaker labels on single short utterances, which is Galla's core need. That supports Galla's existing plan of a local voiceprint match per utterance rather than relying on API realtime labels.

### Gaps
- No benchmark covers Soniox, Speechmatics, Scribe v3 Live, Sarvam streaming, AWS Transcribe Streaming or Azure realtime diarization on any Indian language.
- No benchmark covers diarization or speaker-ID accuracy on 1 to 3 s utterances in any language.
- I did not confirm whether Indic DiarBench ran ElevenLabs as Scribe v1 or v2, or whether any system ran in streaming mode.
- Anuvani's per-system Hindi and Tamil DER (beyond the best competitor) was not available in the extracted text.

## Q4. How do these APIs handle code-switching within an utterance (output script, dropped words), and is there any number-word accuracy evidence?

### Takeaway
There is no Tanglish (Tamil-English) benchmark for any commercial API.
- **Hinglish:** the only vendor-comparable evidence is Deepgram's unnamed-model range of 26.97% to 69.53% WER on identical Hinglish audio.
- **Code-switched English tokens in Hindi speech (Vaani):** Google Chirp 3 loses only 2.6 points of substitution rate on these tokens (10.2% → 12.8%), against 15.6 points for a Hindi-specialised open model.
- **Benchmark scoring hides script problems:** Indic DiarBench and Voice of India now accept both native-script and Latin renderings of English words, so their scores mask script-choice problems rather than measuring them. 60dB reports that much of its Hindi "error" is Latin-vs-Devanagari loanword style.
- **Dropped words:** catastrophic language-ID failures (WER > 100%) appear for AssemblyAI and GPT-4o-mini. No benchmark quantifies dropped English words.
- **Numbers:** no benchmark reports numeral or quantity accuracy for any commercial API on Hindi or Tamil. Benchmarks either normalise numerals away (Indic DiarBench converts to Arabic digits; Soniox ignores number formats) or, like SCRIBE, measure them only for open models.

### Cited Findings
**Code-switching**
- **Vaani (Hindi):** code-switched English tokens are scored separately. Substitution rates under Approach 3: Shrutam-HindiASR-1.0 12.8% → 28.3% (a 15.6-point penalty); Google Chirp 3 10.2% → 12.8% (2.6 points). Values for Azure or other APIs on this split were not given in the extracted text. — [Vaani v2](https://arxiv.org/html/2606.21408v2)
- **Indic DiarBench:** annotators produce "a native-script form in which all text, including English words, is rendered in the Indic script" and "a normalized form in which English words are written using Roman script and numerals using Arabic digits. Both formats are accepted during word error rate computation to avoid penalizing models that differ in output conventions." — [Indic DiarBench PDF](https://arxiv.org/pdf/2607.23808)
- **Voice of India:** the lattice includes "native script renderings of English origin words in code mixed" speech. The worst failures (GPT-4o-mini Gujarati 297%, AssemblyAI Malayalam/Telugu ≥100%) are "driven by failed language detection and hallucinations." It also notes "slightly higher WER for higher income speakers, possibly due to increased linguistic complexity such as code mixing." — [Voice of India PDF](https://arxiv.org/pdf/2604.19151)
- **60dB (vendor):** its system "writes common English loanwords in Latin script (e.g. branch manager, image) where the reference uses Devanagari," and "much of that gap is stylistic, not accuracy." It used the language hint "hi,en." — [60dB Hindi ASR benchmark](https://60db.ai/benchmarks/hindi-asr)
- **Deepgram (vendor blog, 28 May 2026):** "Across models, Hinglish WER ranges from 26.97% to 69.53% on identical test audio" (models not named). It cites SwitchLingua (six models) without per-model numbers. It notes Hinglish has no standard written form (Devanagari, Roman or mixed) and recommends a transliteration step for consistent Romanised output. Keyterm prompting takes up to 100 terms. — [Deepgram Hinglish blog](https://deepgram.com/learn/hinglish-voice-ai-speech-recognition)
- **ServiceNow code-switching benchmark (Jun 2026; European pairs only, synthetic TTS audio):** Scribe v2 ranked best on WER. Deepgram Nova-3 Multilang was last or second-to-last on comprehension (AER). Whisper without a language parameter "defaults to translating into English." — [HF blog: ServiceNow code-switching](https://huggingface.co/blog/ServiceNow-AI/code-switching)
- **AssemblyAI realtime code-switching table (European pairs only):** mean WER over 5 pairs:

  | System | Mean WER |
  |---|---|
  | ElevenLabs Scribe v3 Live | 8.32 |
  | AWS Transcribe Streaming | 9.13 |
  | Soniox Realtime v6 | 10.08 |
  | Gemini 3.5 Transcribe Live | 10.16 |
  | Azure Realtime STT | 14.60 |
  | Deepgram Nova-3 Multi | 17.13 |

  No Hindi-English or Tamil-English pair is included. — [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks)
- **Arabic, Persian and German code-switching study (arXiv 2605.19069):** reports Scribe v2 lowest (13.2% overall), and argues WER overstates gaps by penalising acceptable transliteration. Taken from a search-result extract. — [arXiv 2605.19069](https://arxiv.org/pdf/2605.19069)
- **Tanglish:** the only Tanglish-specific evaluation found is a Whisper-small LoRA model card on a self-built synthetic test set. It reports a 41.5% relative WER reduction and no commercial APIs. — [whisper-small-tanglish-lora card](https://friendli.ai/models/Dhanush66-rv/whisper-small-tanglish-lora)
- **Sarvam (vendor blog):** argues that standard WER marks a correct colloquial Tamil form as 80% WER, and advocates entity scores and LLM-based WER. — [Sarvam: evaluating Indian language ASR](https://www.sarvam.ai/blogs/evaluating-indian-language-asr)

**Numbers and quantities**
- **SCRIBE (Interspeech 2026):** splits errors into "lexical, punctuation, numeral, and domain-entity rates" for Hindi, Malayalam and Kannada (no Tamil). The abstract page names no commercial APIs, and I found no numeric numeral results. — [SCRIBE, arXiv 2605.20712](https://arxiv.org/abs/2605.20712)
- **Deepgram (vendor guide):** WER treats "500", "पांच सौ" and "५००" as unrelated tokens, and the guide proposes entity F1. Taken from a search-result extract. — [Deepgram: why WER fails Indian languages](https://deepgram.com/learn/why-wer-fails-indian-languages-bridge-7-metric-framework)
- **Benchmarks that normalise numbers away:** Indic DiarBench accepts Arabic digits ([Indic DiarBench PDF](https://arxiv.org/pdf/2607.23808)), and Soniox's benchmark says "number formats are ignored" ([Soniox benchmarks](https://soniox.com/benchmarks)). Neither reports numeral accuracy.

### Inferences
- **Galla needs a canonicaliser, whichever API it picks.** Expect mixed-script output: English grocery words like "Maggi" or "kilo" may come out in Latin, Devanagari or Tamil script, and numbers as digits or words in either language. Galla should normalise product names and quantities against its own catalogue before billing. Benchmark scores tell you nothing about how often an API picks the "wrong" script.
- **Chirp 3 for Hinglish:** its small code-switch penalty in Vaani is the best independent evidence for any commercial API on Hinglish tokens. It is Hindi-only, and I did not verify that Google streaming diarization exists (see Q3).
- **Language ID on short clips:** catastrophic failures in Voice of India come from language-ID errors, so APIs that auto-detect language on 1 to 3 s code-mixed clips are at risk. Pinning the language, or using a multi-language hint such as "hi,en" or "ta,en" where supported, is advisable. This is inference, not measured on kirana audio.
- **No API's accuracy on "rendu paal", "aadha kilo", "bees rupaye" is known.** Quantity and number words would have to be tested in-house with a small labelled set.

### Gaps
- I found no benchmark of any commercial API (streaming or batch) on Tamil-English code-mixed speech.
- I found no named-model Hinglish benchmark covering Soniox, Speechmatics, Azure, AWS, Chirp 3, Scribe v3 Live or Sarvam streaming. Deepgram's 26.97% to 69.53% range has no model names.
- I found no measurement of dropped or translated English words, or of output-script choice, for any of the eight vendors on Indic code-mixed speech.
- I found no numeral, quantity or entity accuracy figure for any commercial API on Hindi or Tamil. SCRIBE's full results were not retrieved and appear to cover open models only.
