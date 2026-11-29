# Cross-vendor speaker diarization benchmarks (2025–2026), and what they imply for a live Hindi/Hinglish kirana counter

Research date: 2026-11-28. Scope: comparative diarization numbers for hosted APIs (Soniox, Speechmatics, Deepgram, AssemblyAI, ElevenLabs, Gladia, Azure, Google, AWS, pyannoteAI) and open models (Streaming Sortformer, Nemotron-3-Diarization, pyannote community-1, DiariZen, diart), weighted toward Galla's conditions: 0.5–2 s turns, overlap, a noisy far-field laptop mic, 3–5 speakers, and Hindi/Indian English/code-mixed speech. Tamil is out of scope and has been left out.

This note builds on three earlier files and does not repeat them:
- `research_notes/Live transcription API with diarization/realtime_diarization_behaviour.md` (vendor streaming behaviour, and the pyannoteAI streaming benchmark).
- `research_notes/Speaker voiceprint tool for Galla/diarization_toolkits.md` (pyannote/Sortformer/diart model-card DERs, DISPLACE 2024 details).
- `research_notes/Speaker voiceprint tool for Galla/short_utterance_accuracy.md`.

Provenance labels used throughout:
- **[Independent]**: run by a party with no product in the comparison. Academic authors who also present their own model count as independent for the third-party systems they ran.
- **[Vendor-run]**: run by a company whose product is in the table.
- **[Vendor co-authored]**: an academic paper with a vendor among its authors, where the vendor's product is in the table.
- **[Challenge]**: an official challenge, or a team's system paper from one.

Scoring conventions matter a great deal for comparisons. "0 s collar, overlap scored" (DIHARD-style) is strict. "0.25 s collar, overlap not scored" is lenient and hides short-turn and overlap errors. Each table below states the rules wherever the source gave them.

## Q1. Which multi-vendor diarization benchmarks exist (2025–2026), and what do they report?

### Takeaway
No neutral, regularly updated, cross-vendor *streaming* diarization leaderboard exists. The genuinely independent multi-system comparisons are:
- Artificial Analysis's new WDER-based Diarization Index (English, offline/whole-file, hosted APIs only; full table not retrievable).
- ETH Zurich's 2025 academic benchmark (pyannoteAI plus open models only).
- An African-accented English study (AssemblyAI, Deepgram, Soniox, Rev.ai plus open models).
- Two Indian-language studies:
  - **Indic DiarBench**, co-authored by Sarvam AI with AI4Bharat. Its commercial-API table covers Sarvam, AWS, ElevenLabs, Azure, Deepgram, AssemblyAI, GPT-4o and Gemini.
  - **Anuvani-Diarization** (Central Institute of Indian Languages, CIIL). It re-ran nine dedicated diarizers on Indic DiarBench.

Everything else is vendor-run: Picovoice, pyannoteAI, AssemblyAI, Gladia, VoicePing, NVIDIA and Argmax/SDBench. These vendor tables disagree sharply about the same vendors. AssemblyAI, for example, places itself at 10.7% DER, while Gladia places an older AssemblyAI model at 43.9%. Model versions and scoring rules differ across them.

The only table that compares **Soniox realtime** with other streaming APIs is AssemblyAI's (vendor-run). There, Soniox RT v6 scores 18.35% DER on CallHome and 32.89% on NOTSOFAR. NOTSOFAR is the far-field multi-speaker set, and 32.89% is second-worst of eight.

### Cited Findings

**A. Artificial Analysis Diarization Index (independent benchmarker; launched 2026)**
- **[Independent]** Method:
  - The metric is WDER, defined as (wrong-speaker words + missed words) / scored reference words.
  - The index is the equal mean of the 2-, 3–4- and 5–8-speaker bands.
  - The set is 97 English conversations (about 2–9 min each, about 6.8 h, 2–8 speakers, real plus synthetic, mostly proprietary/held-out), with a public NOTSOFAR-1 subset of about 126 min.
  - No model is told the speaker count, and whole conversations are sent (offline).
  - Only hosted APIs are included. Streaming diarization is not evaluated.
  - AA ranks on WDER rather than DER "because DER mostly scores word timing."

  [Artificial Analysis STT methodology](https://artificialanalysis.ai/methodology/speech-to-text)
- **[Independent, via news summary]** Reported results (13 Nov 2026):

  | System | WDER |
  |---|---|
  | Nemotron 3.5 Transcribe (via DeepInfra) | 3.3% (1.7% at 2 speakers, 5.6% at 5–8 speakers) |
  | Voxtral Small Transcribe 3 | 7.5% |
  | MAI-Transcribe-2 (Microsoft) | 8.8% |

  "Every other API exceeds 10%" in the 5–8-speaker band. No figures were given for AssemblyAI, ElevenLabs, Deepgram, Speechmatics, Soniox, Gladia or pyannoteAI. — [AlphaSignal, 2026-11-13](https://alphasignal.ai/news/nvidia-s-nemotron-3-5-beats-every-api-at-identifying-who-said-what); the live leaderboard renders its WDER values in charts that could not be extracted — [AA leaderboard](https://artificialanalysis.ai/speech-to-text)

**B. ETH Zurich, "Benchmarking Diarization Models" (arXiv 2509.26177, 30 Sep 2025; listed at ICML 2026)**
- **[Independent]** Setup:
  - Datasets: CALLHOME (5 languages, 2 speakers), VoxConverse v0.3, AMI and AliMeeting (about 19% overlap), 196.6 h in total.
  - Scoring: pyannote.metrics, **0.25 s collar, overlap scored**.
  - Results: pyannoteAI Precision-2 has the best overall DER at **11.2%**, and DiariZen is best open at **13.3%**.

  DER by speaker count:

  | System | 1 spk | 2 | 3 | 4 | 5+ |
  |---|---|---|---|---|---|
  | pyannoteAI (precision-2) | 2.7 | 9.9 | 9.1 | 10.1 | 6.6 |
  | DiariZen | 2.3 | 11.4 | 10.3 | 12.7 | 7.1 |
  | Sortformer v2-stream | 4.7 | 10.4 | 14.1 | 13.2 | 22.7 |
  | Sortformer v2 | 4.7 | 10.1 | 14.3 | 16.7 | 22.7 |
  | Sortformer (v1) | 1.5 | 11.5 | 14.7 | 21.3 | 23.9 |
  | pyannote 3.1 | 3.2 | 19.9 | 19.8 | 17.1 | 10.6 |

  [arXiv 2509.26177](https://arxiv.org/html/2509.26177v1); [ICML 2026 listing](https://icml.cc/virtual/2026/77326)

**C. African-accented English (Univ. of Florida / CU Boulder; arXiv 2509.21554, 25 Sep 2025)**
- **[Independent]** Setup: dyadic AfriSpeech-Dialog conversations with code-switching. **Collar 0 s, overlap scored**, default API settings, no speaker-count hint. The Medical subset has short turns (mean utterance 3.31 s, 78.6 turns per conversation); the General subset has a mean utterance of 30.7 s.

  | System | DER all | Medical | General |
  |---|---|---|---|
  | AssemblyAI | 12.72 | 25.66 | 9.98 |
  | Deepgram | 14.21 | 29.35 | 10.92 |
  | TitaNet-L (open) | 16.27 | 34.64 | 12.28 |
  | CAM++ (open) | 19.58 | 34.63 | 16.30 |
  | **Soniox** | **20.05** | **42.16** | 15.24 |
  | Rev.ai | 20.23 | 31.46 | 17.68 |
  | pyannote (open) | 21.30 | 31.46 | 19.03 |
  | Sortformer (open) | 26.82 | 39.69 | 24.04 |

  "Soniox and CAM++ show higher CONF[usion]". The paper has internal arithmetic inconsistencies in its error-component tables. — [arXiv 2509.21554](https://arxiv.org/html/2509.21554v1)

**D. Indic DiarBench (Sarvam AI + AI4Bharat/IIT Madras; arXiv 2607.23808, 26 Jul 2026; Interspeech 2026)**
- **[Vendor co-authored: Sarvam ranks itself first]** Setup:
  - About 108 h, 22 languages, 2–9 speakers per recording, with near-field (online meetings), far-field and in-the-wild YouTube conditions. Mean overlap is 12.8%.
  - **DER with no collar, overlap scored**, duration-weighted. Every system received the same single-channel mixed audio.
  - Only joint ASR+diarization services were tested, so pyannote was excluded.

  | System | DER | cpWER | WDER | Miss | FA | Conf |
  |---|---|---|---|---|---|---|
  | Sarvam | 16.0 | 38.8 | 33.1 | 6.3 | 3.9 | 5.9 |
  | AWS Transcribe | 23.5 | 43.7 | 34.3 | 13.1 | 3.1 | 7.4 |
  | Deepgram Nova-3 | 32.0 | 63.2 | 39.3 | 18.3 | 5.4 | 8.3 |
  | Azure STT | 34.8 | 60.8 | 39.5 | 24.4 | 1.7 | 8.7 |
  | ElevenLabs Scribe | 35.0 | 58.3 | 40.7 | 13.6 | 6.2 | 15.3 |
  | GPT-4o Transcribe | 36.2 | 83.1 | 40.4 | 17.7 | 3.8 | 14.7 |
  | AssemblyAI Universal-2 | 40.5 | 88.6 | 43.7 | 25.5 | 5.5 | 9.6 |
  | Gemini 3 Pro | 74.0 | 58.9 | 33.0 | 41.7 | 5.8 | 26.5 |

  Model references were accessed 2026-03-05. Soniox, Speechmatics, Gladia, Google Chirp and pyannoteAI were not tested. — [arXiv 2607.23808](https://arxiv.org/pdf/2607.23808); dataset at [huggingface.co/datasets/sarvamai/indic-diarbench](https://huggingface.co/datasets/sarvamai/indic-diarbench)

**E. Anuvani-Diarization (CIIL; arXiv 2610.20327 v2, 15 Oct 2026)**
- **[Independent for the systems it re-ran; it also presents its own model]** Setup:
  - All 1,164 Indic DiarBench recordings (107.7 h), **0 s collar, overlap scored**, NIST md-eval/dscore semantics.
  - No speaker-count hint, every system zero-shot, bootstrap CIs.

  | System (run by CIIL) | Pooled DER | Duration-weighted DER | Miss | FA | Conf |
  |---|---|---|---|---|---|
  | Anuvani-Diarization (CIIL, DiariZen-based) | 17.11 | 16.78 | 8.91 | 3.55 | 4.65 |
  | pyannoteAI Precision-2 (commercial API) | 17.58 | 17.18 | 9.70 | 3.06 | 4.82 |
  | DiariZen WavLM-Large s80 md-v2 | 18.31 | 17.99 | 11.07 | 3.03 | 4.22 |
  | NVIDIA Nemotron-3-Diarization | 18.71 | 18.38 | 13.07 | 2.63 | 3.01 |
  | pyannote community-1 | 21.65 | 21.22 | 11.25 | 2.94 | 7.46 |
  | NVIDIA Streaming Sortformer 4-spk v2.1 | 22.34 | 22.14 | 8.94 | 4.32 | 9.07 |
  | DiCoW v3.3 | 22.76 | 22.62 | 13.58 | 5.44 | 3.73 |
  | 3D-Speaker (CAM++ pipeline) | 24.39 | 23.67 | 13.01 | 4.30 | 7.08 |
  | MOSS-Transcribe-Diarize | 34.52 | 33.76 | 25.11 | 1.74 | 7.67 |
  | NVIDIA Sortformer 4-spk v1 | 39.66 | 39.41 | 30.68 | 2.30 | 6.68 |

  [arXiv 2610.20327](https://arxiv.org/pdf/2610.20327)

**F. "Slots Are Not Speakers" (Adalat AI, India; arXiv 2610.28053, 20 Oct 2026)**
- **[Independent, author's own linker included]** Setup:
  - 1,418 sessions (213.5 h) from 8 corpora, including Indic DiarBench (1,164), DISPLACE-2024, "DISPLACE-2026 Hindi and Kannada", Earnings-21, AVA-AVD and AMI-SDM.
  - Scoring: pyannote 4.1, **0.25 s collar, overlap scored**, no UEM.
  - Latency: Sortformer host and Nemotron-3 at 30.4 s, diart at 5 s, LS-EEND at 1 s.

  Pooled DER / speaker confusion:

  | System | Speaker cap | ≤4 speakers | >4 speakers | All |
  |---|---|---|---|---|
  | Streaming Sortformer 4-slot (v2.1) | 4 | 15.32 / 4.07 | 36.81 / 25.29 | 24.50 / 13.14 |
  | + training-free linker | – | 15.24 / 3.99 | 22.64 / 11.13 | 18.41 / 7.04 |
  | Nemotron-3 (8 slots) | 8 | 12.83 / 1.59 | 21.86 / 8.09 | 16.69 / 4.36 |
  | diart (pyannote seg-3.0 + WeSpeaker) | 20 | 25.91 / 13.08 | 41.91 / 29.03 | 32.75 / 19.90 |
  | LS-EEND | 8 | 35.52 / 17.87 | 49.42 / 28.35 | 41.46 / 22.35 |
  | pyannote community-1 (offline) | – | 16.79 / 6.57 | 17.72 / 6.55 | 17.19 / 6.56 |
  | DiariZen (offline) | – | 12.61 / 2.74 | 16.95 / 5.63 | 14.47 / 3.97 |

  Nemotron-3 "trains on the three DISPLACE corpora" (136 of these sessions). On the 1,282 sessions outside its training list, it is level with the Sortformer host below the cap. — [arXiv 2610.28053](https://arxiv.org/pdf/2610.28053)

**G. NVIDIA Nemotron 3 Diarization paper (arXiv 2611.12246, 9 Nov 2026)**
- **[Vendor-run]** DER %, overlap scored. AMI and NOTSOFAR use force-aligned references.

  | System | Latency | DIHARD3 | CALLHOME | AMI-SDM | NOTSOFAR1 single-channel |
  |---|---|---|---|---|---|
  | DiariZen | offline | 14.5 | 14.68 | 13.9* | 16.7* |
  | Sortformer-v2.1 | 30.4 s | 19.09 | 10.32 | 21.42 | 30.49 |
  | Sortformer-v2.1 | 1.04 s | 19.60 | 11.31 | 21.73 | 31.81 |
  | Sortformer-v2.1 | 0.32 s | 19.85 | 12.67 | 23.89 | 32.95 |
  | Nemotron 3 | 30.4 s | 12.73 | 9.10 | 11.14 | 11.00 |
  | Nemotron 3 | 1.04 s | 13.18 | 10.29 | 12.80 | 12.77 |
  | Nemotron 3 | 0.32 s | 13.55 | 11.32 | 12.95 | 14.53 |

  \* = original references, not directly comparable. — [arXiv 2611.12246](https://arxiv.org/html/2611.12246v1)

**H. AssemblyAI "Top 8 speaker diarization libraries and APIs in 2026" (19 Nov 2026)**
- **[Vendor-run]** Pre-recorded DER: average over six unnamed English sets, default settings. AssemblyAI and ElevenLabs were measured Nov 2026, the others Oct 2026.

  | System | DER |
  |---|---|
  | AssemblyAI STT-3.7 | 10.7 |
  | ElevenLabs Scribe v3 | 12.0 |
  | Speechmatics Enhanced | 16.2 |
  | Gladia Solaria-1 | 16.7 |
  | Deepgram Nova-3 | 17.4 |

- **[Vendor-run] Live (streaming) DER**, realtime APIs at default settings, Aug–Nov 2026:

  | Streaming system | CallHome (40 phone calls) | NOTSOFAR (129 meetings, single distant mic, ≤7 speakers) |
  |---|---|---|
  | AssemblyAI STT-3.7-Realtime | 10.46 | 6.30 |
  | ElevenLabs Scribe v3 Live | 10.78 | 9.63 |
  | Speechmatics Enhanced Realtime | 14.58 | 25.74 |
  | Meta Muse Voice Transcribe | 16.44 | 7.34 |
  | **Soniox Realtime v6** | **18.35** | **32.89** |
  | Azure Realtime | 20.21 | 19.19 |
  | AWS Transcribe Streaming | 27.89 | 23.79 |
  | Deepgram Nova-3 (v1 streaming diarizer) | 30.46 | 26.37 |

  Gemini 3.5 Transcribe Live, Cartesia Ink Whisper and Gladia Solaria returned **no speaker labels when streaming**. The page describes the "standard setup" as a 0.25 s collar with overlap *not* scored, but does not say explicitly that its tables use it. — [AssemblyAI blog](https://www.assemblyai.com/blog/top-speaker-diarization-libraries-and-apis)

**I. Gladia competitor benchmark (data "as of March 2026")**
- **[Vendor-run]** DIHARD III DER, collar and overlap rules not stated. Model versions are old (Soniox "STT-async-preview-v1", ElevenLabs "Scribe-v1", Deepgram "v3").

  | System | Weighted avg | Simple avg | Restaurant | Meeting | Clinical |
  |---|---|---|---|---|---|
  | Gladia Solaria-1 | 16.6 | 17.2 | 41.3 | 29.9 | 13.3 |
  | NVIDIA NeMo Sortformer | 20.4 | 22.0 | 50.9 | 33.0 | 14.4 |
  | pyannote community-1 | 23.0 | 23.5 | 49.9 | 35.8 | 23.8 |
  | Speechmatics | 30.1 | 31.8 | 58.4 | 55.6 | 24.9 |
  | AWS Transcribe | 33.8 | 33.5 | 63.1 | 51.4 | 27.3 |
  | Soniox STT-async-preview-v1 | 37.8 | 39.7 | 67.4 | 58.3 | 35.1 |
  | ElevenLabs Scribe-v1 | 39.5 | 39.6 | 57.4 | 50.5 | 47.7 |
  | GPT-4o Transcribe | 42.8 | 41.0 | 59.7 | 57.8 | 40.8 |
  | AssemblyAI Universal | 43.9 | 42.2 | 59.4 | 46.4 | 51.4 |
  | Deepgram v3 | 46.9 | 46.4 | 75.2 | 59.7 | 44.8 |

  [Gladia benchmarks](https://gladia.io/competitors/benchmarks)

**J. pyannoteAI benchmarks**
- **[Vendor-run] Offline benchmark** (page dated 27 Nov 2026):
  - Set: 259 recordings (about 67 h) across 10 DIHARD domains, 9.3% overlap, no speaker count given, scored with pyannote.metrics.
  - Systems listed: Precision-3, community-1, AssemblyAI Universal-Pro-3.5, Deepgram Nova-3, ElevenLabs Scribe-v2, Soniox STT-async-v5, Speechmatics Enhanced/Standard.
  - The per-system numbers render only in charts and could not be extracted.

  [pyannoteAI benchmark](https://www.pyannote.ai/benchmark)
- **[Vendor-run]** pyannoteAI claims:
  - Precision-2 has "the lowest DER in all ten domains".
  - Community-1 "beats most commercial systems".
  - Precision-2 predicts the exact speaker count on 70% of an internal 250-file set (2–10 speakers), against about 50% for Precision-1.

  [pyannoteAI Top 7 (27 Nov 2026)](https://www.pyannote.ai/blog/top-7-speaker-diarization-apis-and-models-in-2026)
- **[Vendor-run] Streaming benchmark** on DIHARD III, scoring final output only (from prior notes):

  | Streaming system | DER |
  |---|---|
  | pyannote Live-1 | 19.8 |
  | Speechmatics RT | 31.3 |
  | Deepgram Nova-3 | 39.1 |
  | AssemblyAI v3 | 39.2 |

  [pyannoteAI streaming benchmark](https://www.pyannote.ai/blog/streaming-diarization-benchmark)

**K. Picovoice speaker-diarization-benchmark (GitHub; no date stated on page)**
- **[Vendor-run: Picovoice sells Falcon]** VoxConverse English test subset, offline. Collar and overlap rules not stated.

  | System | DER | JER |
  |---|---|---|
  | pyannote.audio | 9.0 | 27.4 |
  | Picovoice Falcon | 10.3 | 19.9 |
  | Amazon | 11.1 | 29.8 |
  | Azure | 15.7 | 30.1 |
  | Google Enhanced | 24.0 | 57.6 |
  | Google | 50.2 | 83.4 |

  Deepgram and AssemblyAI are absent. — [Picovoice benchmark](https://github.com/Picovoice/speaker-diarization-benchmark)

**L. SDBench (Argmax + UCLA; Interspeech 2025; arXiv 2507.16136 v2, Aug 2025)**
- **[Vendor-run: Argmax sells SpeakerKit]** Setup: 6 systems across 13 datasets, **no collar**. Versions tested: pyannote 3.1, Picovoice Falcon v1.0.1, AWS Transcribe v20250217, Deepgram v20250715, pyannoteAI API v20250217 and SpeakerKit.
- Results (numbers appear only in figures):
  - "Pyannote AI API had the lowest DER."
  - Deepgram was the fastest server-side system but had higher DER.
  - Picovoice had the highest DER, though it was tested only on CALLHOME and AMI-IHM because of free-tier limits.
  - Deepgram timed out on Earnings-21 and ICSI.
- SDBench has evolved into "OpenBench".

  [arXiv 2507.16136](https://arxiv.org/html/2507.16136v2); [GitHub](https://github.com/argmaxinc/SDBench)

**M. VoicePing (Sep 2026)**
- **[Vendor-run: VoicePing ranks itself first]** Setup: 42 *synthetic* conversations stitched from single-speaker recordings (English, Japanese, Korean, Vietnamese, Mandarin, code-switched), 2–9 speakers, 0–30% overlap, "fair collar", overlap scored.

  | System | DER |
  |---|---|
  | VoicePing v0.1 | 4.01 |
  | NeMo MSDD | 6.64 |
  | pyannoteAI precision-2 | 8.55 |
  | AssemblyAI | overall masked; English 21.73 |
  | Deepgram | overall masked; English 8.23 |

  [VoicePing benchmark](https://voiceping.net/en/blog/research-diarization-commercial-api-benchmark-2026/)

**N. Hugging Face**
- No Hugging Face diarization leaderboard was found. The Open ASR Leaderboard covers WER only, and the diarizers-community org hosts fine-tuning tools, not a leaderboard. — [diarizers-community](https://huggingface.co/diarizers-community)

### Inferences
- **Version drift:** much of the spread between vendor tables comes from different model generations. Gladia tested Soniox "async-preview-v1", ElevenLabs Scribe-v1 and an older AssemblyAI "Universal". AssemblyAI tested STT-3.7, Scribe v3 and Soniox RT v6. A vendor's number is only meaningful for the version and date tested.
- **Soniox's diarization evidence is thin and unflattering:**
  - Independent (AfriSpeech, 2025, async): 20.05% DER, near the bottom of the commercial APIs, with higher confusion and 42.16% on short-turn medical dialogue.
  - Vendor-run by competitors: Gladia (old async model) 37.8%. AssemblyAI streaming v6 18.35% on CallHome but **32.89% on NOTSOFAR far-field meetings**, second-worst of 8 there.
  - No Soniox-published diarization DER comparison was found.
  - Soniox was not in Indic DiarBench or Anuvani, so there is no Indian-audio diarization number for Soniox at all.
- **The most decision-relevant streaming table is AssemblyAI's**, despite being vendor-run. It is the only one with Soniox, Speechmatics, ElevenLabs, Azure, AWS and Deepgram streaming on the same far-field multi-speaker set (NOTSOFAR, single distant mic). Ordering there: AssemblyAI RT, then Meta, ElevenLabs v3 Live, Azure, AWS, Speechmatics, Deepgram, Soniox. pyannoteAI Live-1 was not included; its only streaming number is pyannote's own (19.8% on DIHARD III).
- **DIHARD III "Restaurant"** (Gladia table) is the closest public proxy to a noisy shop. Every system is above 41% DER there, which signals that crowded noisy far-field audio is hard for everyone.

### Gaps
- The Artificial Analysis Diarization Index's full per-vendor WDER table, including AssemblyAI, ElevenLabs, Speechmatics, Soniox, Deepgram and Gladia, could not be extracted (chart-only). Only the top three via news coverage are known.
- pyannoteAI's offline benchmark (which includes Soniox STT-async-v5 and ElevenLabs Scribe-v2) and SDBench's per-dataset numbers are chart-only and were not extractable.
- No independent streaming diarization benchmark across vendors was found. Every streaming cross-vendor number (AssemblyAI's, pyannoteAI's) is vendor-run.
- CHiME-8/NOTSOFAR-1 challenge final rankings (2024) were not retrieved. They predate the 2025–2026 window and do not include commercial APIs.
- MLC-SLM 2025 Task 2 winner not identified. BUT placed 2nd (tcpWER 16.75%, DiariZen-based). DKU reports an offline DER of 14.27% on dev. — [BUT system](https://arxiv.org/html/2506.13414v1); [DKU system](https://arxiv.org/html/2507.09499v1); [MLC-SLM summary](https://arxiv.org/html/2509.13785v1). Whether MLC-SLM's English includes Indian-accented speakers was not verified.
- No "DiarizationLM"-style 2025–2026 cross-vendor results were found in this pass.

## Q2. DISPLACE challenges (2023, 2024, 2025/2026): winners, DER on Indian code-mixed far-field speech, baselines

### Takeaway
- **DISPLACE 2023 and 2024** (far-field, 3–5 speakers, code-mixed Indian conversations) are the hardest Indian benchmarks. Their best systems sit at about 27–28% DER against baselines of about 30–35%.
- **There was no "DISPLACE 2025".** The 2026 edition is **DISPLACE-M**: two-party Hindi-primary medical dialogues recorded on a mobile phone's built-in mic. It is much easier, with a DiariZen baseline at about 9–10.5% DER and top teams around 8.5%.
- **Fine-tuned DiariZen/pyannote-style powerset models dominate.** In-domain adaptation was the biggest single win in 2024, and DiariZen is the 2026 baseline.
- **No commercial API has ever been scored on DISPLACE diarization.** The only vendor present is Sarvam Saaras v3, in the DISPLACE-M ASR track.

### Cited Findings
- **[Challenge]** DISPLACE 2023:
  - Baseline about 32% DER.
  - Best reported SD result **28.04% DER (Phase-2)**. This comes from a summary page and search snippets; the primary-paper figure was not re-read in this pass.

  [Lacuna summary](https://lacuna.tiptreesystems.com/work/displace-challenge-diarization-of-speaker-and-language-in-conversational/wrk_a3ef10175a7d9ab876845ae2b5f48eb2); [DISPLACE 2023 paper](https://www.isca-archive.org/interspeech_2023/baghel23_interspeech.pdf)
- **[Challenge, from prior notes]** DISPLACE 2024 data: 9 Indian languages plus Indian English, 3–5 participants, far-field omnidirectional mic, natural overlap, code-mixing and noise.
  - Baseline 25.45% dev / 29.96% eval. The TalTech paper instead lists 34.76% on eval.
  - Winner TalTech-IRIT-LIS:
    - Off-the-shelf powerset pyannote-style model: 30.57%.
    - **Fine-tuned on the DISPLACE dev set: 27.34%**.
    - DOVER-Lap ensemble: about 27.08%.

  [DISPLACE 2024 overview](https://arxiv.org/abs/2406.09494); [TalTech-IRIT-LIS](https://arxiv.org/html/2407.12743v1)
- **[Challenge]** DISPLACE-M (2026) dataset:
  - Hindi primary, with code-switching to Indian English and dialects (Haryanvi, Bhojpuri, Magahi).
  - Conversations between a frontline health worker and a care seeker, two participants, recorded on the "built-in microphone of a mobile device" at 16 kHz.
  - Size: the abstract says "25 hours of development data and 10 hours of blind evaluation". Prior notes recorded 40 h dev / 15 h eval from a different version, so the two versions conflict.
  - Phase-I ran 1 Jan – 27 Feb 2026. Phase-II is to add "more languages (beyond Hindi)".
  - Diarization baselines: Baseline-1 is zero-shot DiariZen (AHC threshold 0.6); Baseline-2 is DiariZen fine-tuned on dev (threshold 0.7).
  - Top-four teams "achieved moderate improvements over Baseline-2". Per-team DERs appear only in a figure.

  [DISPLACE-M overview](https://arxiv.org/html/2603.02813v1)
- **[Challenge, team paper]** TCG CREST at DISPLACE-M:
  - Results:

    | System | DER dev | DER eval |
    |---|---|---|
    | DiariZen + AHC | 10.54 | 9.44 |
    | Their submission | 10.37 | 9.21 |
    | SpeechBrain spectral clustering + Silero VAD | 17.37 | – |
    | SpeechBrain spectral clustering + pyannote VAD | 17.96 | – |
    | Oracle VAD | 8.99 | – |

  - Ranking: 5th of 11 teams.
  - Data statistics: speech 88.14% of audio, overlap 4.08%, SNR 32.43 dB, **about 16 speaker turns per minute**, scored with overlap and without collar.

  [TCG CREST, arXiv 2603.02030](https://arxiv.org/html/2603.02030)
- **[Challenge, team blog; search snippet only]** AUDIAS-UAM ranked 2nd: best single system 8.57% DER on the dev test set, 8.48% with fusion — [AUDIAS-UAM](https://audias.ii.uam.es/2026/06/19/adapting-speaker-diarization-to-code-switched-medical-conversations-audias-uam-at-the-displace-m-challenge/)
- **[Challenge]** DISPLACE-M ASR track (Eval Phase-1, tcpWER):

  | System | tcpWER |
  |---|---|
  | Top team T1 | 18.63 |
  | Fine-tuned IndicConformer baseline | 20.23 |
  | **Sarvam Saaras v3** | **26.63** |

  Gemini 2.5 Pro scored WER 19.60 with no tcpWER. — [DISPLACE-M overview](https://arxiv.org/html/2603.02813v1)
- **[Independent]** A further "DISPLACE-2026 Hindi and Kannada" corpus is used as test data in the Adalat AI paper, and NVIDIA's Nemotron-3-Diarization was trained on "the three DISPLACE corpora" — [arXiv 2610.28053](https://arxiv.org/pdf/2610.28053)

### Inferences
- For Galla, DISPLACE 2024 (about 27% best, far-field, 3–5 speakers, overlap) is the realistic ceiling reference for the multi-customer rush case. DISPLACE-M (about 9%, 2 speakers, phone mic close to speakers, 4% overlap) is the reference for a quiet one-customer-at-a-time counter. A busy kirana will sit between the two.
- Nemotron-3-Diarization's DISPLACE training gives it an in-domain advantage on Hindi. It is also the "best other" on Hindi in Anuvani (see Q3), so its Hindi number is not a clean zero-shot result.

### Gaps
- The official DISPLACE-M Track 1 leaderboard and the winning DER were not retrieved; they exist only as a figure. Baseline-1 and Baseline-2 DER values were also not extracted.
- DISPLACE-M Phase-II and the "DISPLACE-2026 Hindi and Kannada" corpus specifics were not verified.
- Per-team DISPLACE 2024 eval DERs remain figure-only, as in prior notes.

## Q3. Evaluations on Hindi or Indian conversational audio for commercial diarization APIs

### Takeaway
There is exactly one multi-vendor evaluation of commercial diarization on Indian conversational audio: **Indic DiarBench** (Sarvam AI + AI4Bharat, July 2026). It shows:
- **Sarvam** (16.0% DER, co-author's own product) and **AWS Transcribe** (23.5%) well ahead of Deepgram Nova-3 (32.0), Azure (34.8), ElevenLabs Scribe (35.0) and AssemblyAI Universal-2 (40.5).
- Missed speech as the dominant error for most APIs.

CIIL's independent re-run on the same data adds the dedicated diarizers:
- **pyannoteAI Precision-2 at 17.18%** is the best third-party system, close to Sarvam.
- DiariZen 17.99, Nemotron-3 18.38, community-1 21.22, Streaming Sortformer v2.1 22.14.

On the **Hindi** subset (10.7 h, 16.6% overlap) the best dedicated systems land at about 16.3–16.6% DER.

**Soniox, Speechmatics, Gladia, Google Chirp, pyannoteAI Live-1 and every streaming mode are absent from all Indian evaluations.** No IIT, IIIT, Gnani or Josh Talks paper evaluating commercial diarization APIs on Hindi was found.

### Cited Findings
- **[Vendor co-authored]** Indic DiarBench Hindi data:
  - 4.2 h near-field, 4 h far-field and 2.5 h in-the-wild, 10.7 h in total.
  - Overlap is **16.6%**, among the higher-overlap languages; the corpus mean is 12.8%.
  - Sessions with same-gender speakers were included deliberately "to increase speaker confusability".
  - Far-field meetings used "distant microphones, introducing reverberation, background noise, and variable speaker-to-microphone distances", with 2–8 speakers.

  [arXiv 2607.23808](https://arxiv.org/pdf/2607.23808)
- **[Vendor co-authored]** Per-language Hindi results come from the Figure 2 heatmap's text layer. They are **my mapping, assuming the heatmap columns follow Table 2's language order**; AWS and Deepgram's blank cells match their known language coverage. Verify against the figure.

  | Hindi | Sarvam | AWS | Deepgram | ElevenLabs | Azure | AssemblyAI | Gemini 3 Pro |
  |---|---|---|---|---|---|---|---|
  | cpWER | 31 | 37 | 49 | 44 | 49 | 50 | 39 |
  | WDER | 39 | 41 | 36 | 44 | 42 | 40 | 32 |

  [arXiv 2607.23808](https://arxiv.org/pdf/2607.23808)
- **[Vendor co-authored]** Failure modes:
  - "Azure STT achieves low false alarm rates (1.7%) due to conservative voice-activity detection, but incurs high missed detection (24.4%)".
  - "AWS Transcribe has relatively more balanced error decomposition".
  - Gemini 3 Pro's 74.0% DER includes 41.7% missed detection, "largely due to unreliable timestamping and missed detection on small utterances like affirmations and interjections".

  [arXiv 2607.23808](https://arxiv.org/pdf/2607.23808)
- **[Vendor co-authored]** "Overlap ratio is strongly correlated with DER and cpWER" across the 22 languages (shown for Sarvam).
  - High-overlap languages are hardest, e.g. Maithili (24.7% overlap, 22.7% DER) and Dogri (24.2%, 23.2% DER).
  - Low-overlap ones are easiest, e.g. Santali (6.5%, 9.7% DER) and Urdu (12.5%, 12.8% DER).
  - In-the-wild YouTube, with the least overlap (6.5%), "yield[s] the best performance". The authors say these trends hold for all systems.

  [arXiv 2607.23808](https://arxiv.org/pdf/2607.23808)
- **[Independent]** Anuvani, Hindi row: Anuvani 16.63% pooled DER against the best other system at **16.34% (Nemotron-3-Diarization)**. Across all languages, pyannoteAI Precision-2 at 17.58% pooled is the strongest third-party system. — [arXiv 2610.20327](https://arxiv.org/pdf/2610.20327)
- **[Independent]** Anuvani pooled DER by recording condition:

  | Condition | Anuvani | pyannoteAI P2 | DiariZen | Nemotron-3 |
  |---|---|---|---|---|
  | Near-field (781 recordings) | 19.05 | 19.93 | 20.25 | 20.83 |
  | **Far-field (173 recordings)** | 18.64 | **19.48** | 20.03 | 19.48 |
  | In-the-wild (210 recordings) | 11.51 | 10.78 | 12.55 | 13.58 |

  [arXiv 2610.20327](https://arxiv.org/pdf/2610.20327)
- **[Independent]** Anuvani found that Indic DiarBench references segment at *utterances* while diarizers segment at *pauses*:
  - Only 7.7% of same-speaker gaps in the references are under 0.5 s, against 24.9–32.1% in every diarizer's output.
  - This "convention" costs 1.9–4.1 DER points depending on the system. Bridging gaps under about 0.8–1.0 s lowers DER by 2.03 pp for Precision-2, 2.91 for DiariZen and 4.14 for Nemotron-3.
  - The same bridging *raises* DER on word-aligned sets: by 0.68 on VoxConverse, 4.22 on NOTSOFAR-1 and 6.01 on MagicData-RAMC.

  [arXiv 2610.20327](https://arxiv.org/pdf/2610.20327)
- **[Challenge]** DISPLACE-M: Hindi two-party phone-mic audio, DiariZen baseline about 9.4–10.5% DER, Sarvam Saaras v3 tcpWER 26.63 (see Q2) — [arXiv 2603.02813](https://arxiv.org/html/2603.02813v1)

### Inferences
- **Among hosted APIs on Indian audio,** the evidence ranks Sarvam (self-reported), then pyannoteAI Precision-2 (independent re-run, 17.2%), then AWS (23.5%), with Deepgram, Azure, ElevenLabs and AssemblyAI clearly behind at 32–41%.
- **Version caveat:** Indic DiarBench's ElevenLabs and AssemblyAI entries are older models (accessed Mar 2026; AssemblyAI is Universal-2). They do not reflect ElevenLabs Scribe v3 or AssemblyAI STT-3.7, whose strong numbers come only from AssemblyAI's own English tables.
- **No streaming evidence:** for streaming Hindi diarization there is no evidence at all. The Indian numbers are all offline whole-file results, so a streaming system should be expected to do worse. Nemotron 3 loses about 1–3.5 DER points going from 30 s to 0.32 s latency on English sets (Q1-G).
- **Annotation convention:** Galla's need is closer to Indic DiarBench's *utterance-level* convention, one speaker per bill line. Pause-level segment fragmentation from diarizers should therefore be bridged, for example by merging same-label gaps under about 0.8–1 s, before assigning cart lines.

### Gaps
- No evaluation of Soniox, Speechmatics, Gladia, Google Chirp/Gemini Live, or any streaming API on Hindi or Indian conversational audio.
- No IIT/IIIT, Gnani, Josh Talks or other Indian-lab papers evaluating commercial diarization APIs on Hindi were found. AI4Bharat appears only as an Indic DiarBench co-author.
- No public per-condition (far-field-only) Hindi DER per commercial API. The far-field breakdown in Anuvani is all-language, and per-language plus near/far numbers sit in Indic DiarBench's supplementary CSV, which was not retrieved.

## Q4. Short turns, overlap, speaker-count errors, streaming label stability, and per-utterance attribution metrics

### Takeaway
**Short turns:**
- No benchmark isolates 0.5–2 s turns in streaming.
- Indirect evidence says short-turn dialogue roughly doubles DER: AfriSpeech medical (3.3 s utterances) averaged about 33% against about 16% for long turns.
- Short affirmations and interjections are the first thing hosted systems miss.
- Lenient scoring hides this. With a 0.25 s collar, ETH found segments under 0.5 s cause under 5% of errors.

**Overlap:** overlap strongly predicts DER on Indian audio.

**Speaker count:** fixed-slot streaming models (Sortformer, 4 slots) collapse above their cap (36.8% DER above 4 speakers against 15.3% at or below). DiariZen and pyannoteAI degrade gently.

**Label stability:** there is no standard streaming "label stability" metric. The closest measures are:
- speaker confusion;
- speaker-count error (MAE, macro error);
- the slot-reuse problem documented for Sortformer;
- word-level attribution metrics (WDER, cpWER, tcpWER).

WDER is the closest standard metric to Galla's per-line need. AA ranks on it, and Indic DiarBench reports it.

### Cited Findings

**Short turns**
- **[Independent]** "Segments under 0.5 s account for under 5% of errors". Errors are attributed mainly to onset/offset boundary precision on longer segments. Scored with a 0.25 s collar. — [ETH, arXiv 2509.26177](https://arxiv.org/html/2509.26177v1)
- **[Independent]** AfriSpeech medical dialogues have a mean utterance of 3.31 s and 78.6 turns per conversation. Average DER is 33.4% there against 16.5% on long-turn general talk; FA rose most (+11.0 pp), then miss (+5.8) and confusion (+1.9). The paper's component sums are internally inconsistent. Soniox went from 15.24 to 42.16 and AssemblyAI from 9.98 to 25.66. — [arXiv 2509.21554](https://arxiv.org/html/2509.21554v1)
- **[Vendor co-authored]** Gemini 3 Pro misses "small utterances like affirmations and interjections". The conclusion says "robust speaker-attributed recognition remains challenging in short-utterance, high-overlap, and low-resource settings". — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)
- **[Independent]** Diarizers emit many sub-0.5 s same-speaker gaps (24.9–32.1% of gaps), so a single human "utterance" is fragmented into pieces. — [Anuvani](https://arxiv.org/pdf/2610.20327)
- **[Third-party / vendor doc, from prior notes]**
  - LiveKit: an empty speaker ID is "common for interim transcripts and very short utterances".
  - AssemblyAI streaming returns `PENDING` for turns of about 1 s or less.

  [realtime_diarization_behaviour.md](../Live%20transcription%20API%20with%20diarization/realtime_diarization_behaviour.md)

**Overlap**
- **[Vendor co-authored]** "Overlap ratio is strongly correlated with DER and cpWER" — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)
- **[Vendor-run]** VoicePing's own system: 5.93% DER with no overlap against 8.23% at 30% overlap — [VoicePing](https://voiceping.net/en/blog/research-diarization-commercial-api-benchmark-2026/)

**Speaker count**
- **[Independent]** Streaming Sortformer v2.1 (4 slots): 15.32% DER at ≤4 speakers against **36.81% at >4**, with confusion rising from 4.07 to 25.29.
  - "Above N speakers, they keep detecting speech but reuse slots across people". A speaker "who returns after their lane has been reassigned is admitted as new".
  - A training-free embedding linker cuts >4-speaker DER to 22.64, but "emits a new identity only after 15 s of its speech".

  [arXiv 2610.28053](https://arxiv.org/pdf/2610.28053)
- **[Independent]** ETH, 5+ speakers: Sortformer v1, v2 and v2-stream score 22.7–23.9, against pyannoteAI 6.6 and DiariZen 7.1 — [arXiv 2509.26177](https://arxiv.org/html/2509.26177v1)
- **[Independent]** Anuvani pooled DER rises with speaker count for all four top systems:
  - 2 speakers: about 12.3–14.5.
  - 3 speakers: 13.8–15.5.
  - 4 speakers: 17.5–18.5.
  - 5 speakers: 17.1–18.6.
  - 6 speakers: 21.9–23.5.

  [arXiv 2610.20327](https://arxiv.org/pdf/2610.20327)
- **[Vendor-run]** Speaker-count accuracy claims:
  - NVIDIA Nemotron 3: speaker-count MAE reported as 0.157 at 30.4 s latency and 0.270 at 0.32 s. Removing the "phantom loss" raises these to 0.222 and 0.491. This is my reading of the ablation text. — [arXiv 2611.12246](https://arxiv.org/html/2611.12246v1)
  - AssemblyAI STT-3.7: average speaker-count error 0.57 → 0.21 speakers per file versus its predecessor. — [AssemblyAI](https://www.assemblyai.com/blog/top-speaker-diarization-libraries-and-apis)
  - pyannoteAI Precision-2: exact speaker count on 70% of files. — [pyannoteAI](https://www.pyannote.ai/blog/top-7-speaker-diarization-apis-and-models-in-2026)
- **[Independent, from prior notes]** Online "phantom speaker" registration: requiring several mutually consistent embeddings before registering a new speaker cuts macro speaker-count error from 225% to 21%, at +0.109 s mean latency — [arXiv 2610.11278](https://arxiv.org/abs/2610.11278)

**Streaming vs offline; label stability**
- **[Vendor-run]** Latency cost: Nemotron 3 DIHARD3 DER is 12.73 (30.4 s), 13.18 (1.04 s) and 13.55 (0.32 s). On NOTSOFAR single-channel it is 11.00 / 12.77 / 14.53 — [arXiv 2611.12246](https://arxiv.org/html/2611.12246v1)
- **[Independent]** diart at 5 s latency: 32.75% pooled DER on the Indian-heavy 1,418-session suite, against 17.19% for offline community-1 — [arXiv 2610.28053](https://arxiv.org/pdf/2610.28053)
- **[Vendor-run]** AssemblyAI table: Gemini 3.5 Transcribe Live, Cartesia and Gladia Solaria emit *no* speaker labels when streaming — [AssemblyAI](https://www.assemblyai.com/blog/top-speaker-diarization-libraries-and-apis)
- **[Independent research, abstract-level via search]** Recent streaming papers treat label revision as a design choice, not a metric:
  - FASTDIAR (arXiv 2610.02941) fixes emission latency at 960 ms and allows an online merge to revise a frame's label before output.
  - Speaker-tracking work (arXiv 2610.05693) handles varying speaker counts segment-online.

  [FASTDIAR](https://arxiv.org/html/2610.02941); [Speaker Tracking](https://arxiv.org/pdf/2610.05693)

**Per-utterance attribution metrics**
- **[Independent]** WDER = (wrong-speaker words + missed words) / reference words. AA uses it explicitly instead of DER because DER "mostly scores word timing" — [AA methodology](https://artificialanalysis.ai/methodology/speech-to-text)
- **[Vendor co-authored]** WDER "explicitly penalizes speaker attribution errors and therefore more directly captures diarization quality". cpWER "primarily reflects transcription accuracy after resolving speaker permutations" — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)

### Inferences
- **Collar choice for Galla's evaluation:** for Galla's 0.5–2 s lines, a 0.25 s collar can forgive 0.5 s per boundary pair, a large share of a 1 s turn. Galla should score its own bake-off with a **0 s collar, overlap scored, plus WDER and a per-line majority-label accuracy** (the share of bill lines whose majority speaker label matches the true speaker). No public benchmark reports that last metric.
- **Short-turn penalty:** the evidence (AfriSpeech medical, Indic DiarBench interjections, LiveKit and AssemblyAI pending/empty labels) implies the largest Galla-specific failure will be **missed or unlabelled short lines**, not wrong labels on long lines. Missed speech is the dominant DER component for most commercial APIs on Indian audio (Azure 24.4, AssemblyAI 25.5, Deepgram 18.3).
- **Speaker cap:** with 3–5 people at the counter (shopkeeper plus 2–4 customers), a 4-slot Sortformer is at its cap. The 5-person case falls into the regime where slot reuse merges customers. Nemotron-3 (8 slots), DiariZen and pyannote-based systems are safer on count.
- **Label stability:** a design that waits for enough evidence before minting a new speaker reduces phantom customers and slot-reuse errors. Examples are the 15 s fold-back in the linker paper and multi-embedding confirmation in the phantom-speaker paper. Both conflict with Galla's 1 s labelling budget, which argues for keeping the local enrolled-voiceprint layer for the shopkeeper and treating customer labels as provisional.

### Gaps
- No benchmark reports diarization accuracy stratified by turn length (0.5–1 s, 1–2 s) for any hosted API, and none in streaming.
- No standard metric or published numbers for streaming label flips, swaps or merges (relabel rate, time to stable label) for any vendor.
- No published speaker-count error for Soniox, Speechmatics, ElevenLabs, Deepgram, Azure, AWS or Google.
- The Slots paper's per-corpus streaming numbers on DISPLACE-2026 Hindi were not extracted.

## Q5. Which systems are consistently near the top across tests, and which vendor claims are not independently replicated?

### Takeaway
**Consistently near the top:**
- **pyannoteAI Precision-2** (hosted, offline). It is best in ETH (independent), best third-party in Anuvani on Indian audio (independent), lowest DER in SDBench, and third in VoicePing (all vendor-run except ETH and Anuvani).
- **DiariZen** (open, offline). It is best open model in ETH, Anuvani and the Slots suite, the DISPLACE-M baseline, and inside BUT's 2nd-place MLC-SLM entry.
- **NVIDIA Nemotron-3/3.5** (open, streaming-capable). It is best streaming system in the Slots suite, close behind on Indic DiarBench, and tops Artificial Analysis WDER at 3.3%.

**Among API vendors:**
- AWS Transcribe is a consistent mid-to-upper performer offline (Picovoice, Indic DiarBench) but weak when streaming (AssemblyAI table).
- Deepgram is consistently weak at streaming diarization across vendor tables (AssemblyAI, pyannoteAI, Gladia) and on Indian audio, yet decent in the independent AfriSpeech test.
- Soniox has no strong showing anywhere and no Indian data.

**Not independently replicated:**
- ElevenLabs' 3.1% DER (Scribe v3 Live).
- AssemblyAI STT-3.7's 10.7% / 6.30% live.
- Gladia's 16.6% DIHARD III.
- pyannoteAI's "lowest in all ten domains" and the Live-1 19.8% streaming result.
- Picovoice Falcon.
- VoicePing's 4.01%.
- Sarvam's 16.0% on Indic DiarBench (a self-reported result on a benchmark Sarvam co-authored).

### Cited Findings
| System | Independent evidence | Vendor-run evidence | Pattern |
|---|---|---|---|
| pyannoteAI Precision-2 | ETH 11.2% overall, best ([2509.26177](https://arxiv.org/html/2509.26177v1)). Anuvani Indic 17.18% DW, best third-party ([2610.20327](https://arxiv.org/pdf/2610.20327)) | SDBench lowest DER ([2507.16136](https://arxiv.org/html/2507.16136v2)); VoicePing 8.55% (3rd) ([VoicePing](https://voiceping.net/en/blog/research-diarization-commercial-api-benchmark-2026/)) | Consistently top offline |
| pyannote Live-1 (streaming) | none | 19.8% DIHARD III streaming, pyannoteAI's own ([pyannoteAI](https://www.pyannote.ai/blog/streaming-diarization-benchmark)) | Unreplicated |
| DiariZen (open) | ETH 13.3%; Anuvani 17.99%; Slots 14.47% offline ([2610.28053](https://arxiv.org/pdf/2610.28053)) | NVIDIA DIHARD3 14.5% | Consistently best open, offline only |
| Nemotron-3 / 3.5 (NVIDIA) | Anuvani 18.38% (Hindi best-other 16.34%, but trained on DISPLACE); Slots 16.69% best streaming host; AA WDER 3.3% for Nemotron 3.5 Transcribe ([AlphaSignal](https://alphasignal.ai/news/nvidia-s-nemotron-3-5-beats-every-api-at-identifying-who-said-what)) | NVIDIA paper DIHARD3 13.18% at 1.04 s | Top streaming-capable open model |
| Streaming Sortformer v2.1 | Anuvani 22.14%; ETH 5+ speakers 22.7; Slots >4 speakers 36.81 | Gladia DIHARD III 20.4 | Good ≤4 speakers, collapses above |
| pyannote community-1 | Anuvani 21.22%; Slots 17.19% | Gladia 23.0; pyannote DIHARD3 20.2 | Solid mid-tier open |
| diart | Slots 32.75% (5 s latency) | – | Weak |
| AWS Transcribe | Indic DiarBench 23.5% (best non-Sarvam API; vendor co-authored paper) | Picovoice VoxConverse 11.1; Gladia 33.8; AssemblyAI live 27.89 / 23.79 | Decent offline, weak streaming |
| Deepgram Nova-3 | AfriSpeech 14.21% (2nd); Indic DiarBench 32.0% | AssemblyAI live 30.46 / 26.37 (worst/2nd-worst); pyannote streaming 39.1; Gladia (v3) 46.9 | Weak streaming; poor on Indian audio |
| AssemblyAI | AfriSpeech 12.72% (best); Indic DiarBench (Universal-2) 40.5% (worst API) | Own: 10.7% pre-recorded, 10.46 / 6.30 live; Gladia (old Universal) 43.9; pyannote streaming (v3) 39.2; VoicePing English 21.73 | Highly version-dependent; strong only in its own and AfriSpeech tests |
| ElevenLabs | Indic DiarBench (Scribe) 35.0%, high confusion 15.3 | Own claim 3.1% DER for v3 Live ([prior notes](https://letsdatascience.com/news/elevenlabs-launches-scribe-v3-and-v3-live-speech-to-text-mod-82ce234a)); AssemblyAI 12.0 / 10.78 / 9.63; Gladia (v1) 39.5 | New v3 claims unreplicated |
| Speechmatics | none | AssemblyAI 16.2 pre-recorded, 14.58 / 25.74 live; pyannote streaming 31.3; Gladia 30.1 | Mid-tier in all vendor tables; no independent or Indian data |
| Soniox | AfriSpeech 20.05% (async; higher confusion; 42.16 on short-turn medical) | AssemblyAI live v6 18.35 / 32.89; Gladia (async preview v1) 37.8 | Lower-mid; weakest on far-field multi-speaker; no Indian data |
| Azure | Indic DiarBench 34.8% (miss 24.4) | Picovoice 15.7; AssemblyAI live 20.21 / 19.19 | Mid; conservative VAD misses speech |
| Google | Gemini 3 Pro on Indic DiarBench 74.0% | Picovoice: Google 50.2, Enhanced 24.0; Gemini 3.5 Live gives no streaming labels (AssemblyAI) | Weak for diarization |
| Gladia Solaria-1 | none | Own DIHARD III 16.6; AssemblyAI 16.7; no streaming labels (AssemblyAI) | Unreplicated |
| Sarvam | none (16.0% is self-reported; CIIL did not re-run it) | Indic DiarBench 16.0% (co-authored) | Unreplicated but plausible for Indian audio |

- **[Vendor-run] Contradictions between vendor tables:**

  | Vendor | Its own number | A competitor's number | Datasets / versions |
  |---|---|---|---|
  | AssemblyAI | 10.7% (STT-3.7) | Gladia: 43.9% ("Universal") | Different datasets and model generations |
  | Speechmatics | AssemblyAI: 16.2% (Enhanced) | Gladia: 30.1% | Different datasets |
  | ElevenLabs | – | AssemblyAI: 12.0% (Scribe v3); Gladia: 39.5% (Scribe-v1) | Different versions |

  [AssemblyAI](https://www.assemblyai.com/blog/top-speaker-diarization-libraries-and-apis); [Gladia](https://gladia.io/competitors/benchmarks)

### Inferences
- **Galla's current pyannoteAI stack is the strongest-evidenced offline engine.** pyannoteAI is the only hosted diarizer that independent tests (ETH, CIIL/Anuvani on Indian audio) place at or near the top. Its streaming Live-1 numbers are vendor-only, though.
- **Switching to Soniox for diarization has no supporting benchmark evidence.** The case would rest on Soniox's ASR quality and single-socket simplicity:
  - On Indian audio Soniox is untested.
  - On far-field multi-speaker streaming (AssemblyAI's NOTSOFAR table) it ranked 8th of 8.
  - On short-turn dialogue (AfriSpeech medical, async) it had the highest DER of the commercial APIs.
- **Short-listed hosted streaming candidates:** if an alternative is wanted, the vendor tables put **ElevenLabs Scribe v3 Live** and **AssemblyAI STT-3.7 Realtime** at the top of streaming DER (English only, vendor-run). The older versions of both did poorly on Indian audio, so a Hindi kirana bake-off is required before trusting them.
- **Strongest open path:** **Nemotron-3-Diarization** (8 speakers, streaming down to 0.32 s, trained partly on DISPLACE Indian data) is the open model with the best combination of independent streaming and Indian-audio evidence. DiariZen is the best offline re-scoring or back-fill option.

### Gaps
- No independent replication exists for any streaming API's diarization accuracy, including pyannote Live-1, Soniox RT, Speechmatics RT, ElevenLabs v3 Live, AssemblyAI RT and Deepgram.
- No independent test covers Soniox's or Speechmatics' latest models (Soniox v6, Speechmatics Enhanced or Melia) on any non-English or Indian conversational data.
- Sarvam's diarization (16.0%) has not been re-run by a third party, and its streaming diarization was not found benchmarked.
- No study measures the combination Galla actually runs (a streaming diarizer plus a local CAM++ voiceprint for the shopkeeper). The closest analogues are the training-free linker (Slots paper) and phantom-speaker gating.
