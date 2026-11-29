# Independent benchmark evidence for Hindi and Hindi-English ("Hinglish") speech-to-text: commercial APIs and open models (as of 28 Nov 2026)

This note is for the report writer. It updates and extends two earlier notes:
- `research_notes/Live transcription API with diarization/indic_streaming_accuracy.md`
- `research_notes/Speaker voiceprint tool for Galla/whisper_and_indic_asr.md`

It covers Hindi and English only; Tamil is ignored.

**How sources are labelled**
- **Independent:** no author works for a vendor that the benchmark evaluates.
- **Vendor-authored:** a paper with an evaluated vendor's staff among its authors.
- **Vendor-run:** a vendor's own page or post, about itself or its competitors.
- **Self-reported:** a model card or press release reporting the vendor's own score.

**Metrics differ across benchmarks, so absolute numbers cannot be compared from one benchmark to another.** Only rankings within the same benchmark are meaningful.
- **OIWER** (orthographically-informed WER) accepts any spelling in a lattice of valid variants.
- **Vaani App. 1–3** score against up to three human references.
- **Plain WER/CER** is scored against one reference.
- **cpWER** is speaker-attributed WER.
- **FLEURS** is read speech.

---

## Q0. Consolidated, cross-checked Hindi / Hinglish accuracy table

### Takeaway
Across the independent conversational-Hindi benchmarks, the top tier is consistent: Sarvam (Saaras v3/v4, Sarvam Audio, Saarika 2.5), Gemini 3.x Pro, and the open AI4Bharat IndicConformer-600M. Amazon Transcribe and ElevenLabs Scribe v2 follow closely.
- **Middle tier:** Google Chirp 3, Gemini Flash, and Microsoft/Azure.
- **Clearly worse:** Deepgram Nova-3, AssemblyAI (older Universal models), GPT-4o(-mini) Transcribe, and stock Whisper-large-v3/turbo.
- **Newest entrants:** FonadaLabs Kapture v3 and Wispr Canto-2 lead the Monsoon conversational-Hindi set, but only on vendor-run or self-reported numbers.
- **Hinglish:** no benchmark gives named commercial-API results on natural Hinglish, apart from one vendor-run 44-call test.

### Cited Findings

**Table A: Commercial APIs, Hindi (lower is better; numbers are only comparable within a column)**

Column definitions:
- **VoI paper:** Voice of India paper, OIWER %, arXiv v4, 3 Jul 2026. Independent (IIT Madras + Josh Talks). Unscripted telephone speech.
- **VoI/JT Aug-26:** Josh Talks "Scribe v2" report, OIWER %, Aug 2026. Same team and data, but numbers are lower across the board (see Q1).
- **Vaani:** Vaani V1.0, WER % (App. 1 / App. 3), Sep 2026. Spontaneous image descriptions.
- **Sthānika:** IndicVoices valid split, WER / CER %, 24 Sep 2026. Independent.
- **DiarBench:** Indic DiarBench Hindi cpWER, Jul 2026. Vendor-authored by Sarvam + AI4Bharat. Multi-speaker conversations.
- **heylemon:** Hindi FLEURS, 20 clips, streaming, WER %, Nov 2026. Run by a dictation company building its own ASR. Very small sample, read speech.
- **Other:** other vendor-run or competitor-run figures.

| System (version as tested) | VoI paper | VoI/JT Aug-26 | Vaani | Sthānika | DiarBench | heylemon | Other |
|---|---|---|---|---|---|---|---|
| Sarvam Audio | **5.0** | – | – | – | 31 ("Sarvam") | – | – |
| Sarvam Saarika 2.5 | 6.2 | – | – | – | – | – | – |
| Sarvam Saaras v3 | – | **3.8** | 19.5 / 13.1 | – | – | – | Smallest.ai Hinglish calls, "Saaras" (version unstated): 37.6 (vendor-run) |
| Sarvam saaras:v4 | – | – | – | 14.68 / 7.43 | – | – | – |
| Gemini 3 Pro | 6.0 | 4.7 | – | – | 39 | – | – |
| Gemini 3 Flash | 8.3 | 7.1 | – | – | – | – | – |
| Gemini 3.1 Pro | – | – | **19.0 / 12.3** (best) | – | – | – | – |
| Gemini 3.5 Flash | – | – | 22.0 / 15.3 | – | – | – | – |
| Gemini 3.5 Transcribe (Live API) | – | – | – | – | – | **3.1** (2.6 "Smart") | AssemblyAI page FLEURS 5.0; Wispr internal dictation 32.5 (both vendor-run) |
| Google Chirp 3 | – | – | 22.5 / 15.6 | – | – | – | – |
| Amazon Transcribe | 6.8 | 4.9 | – | – | 37 | – | – |
| ElevenLabs Scribe v2 | 7.7 | 5.9 | – | – | 44 (version unconfirmed) | – | – |
| ElevenLabs Scribe v2 Realtime | – | – | – | – | – | 11.8 (10.5 "NV" variant) | Smallest.ai calls, "Scribe": 55.4, or 46.0 with keyterms |
| ElevenLabs Scribe v3 Live | – | – | – | – | – | – | AssemblyAI page FLEURS 9.3 |
| Microsoft STT / Azure Speech | 11.4 | 7.6 ("Microsoft Realtime" 8.0) | 26.6 / 18.7 | – | 49 | – | AssemblyAI page FLEURS 8.6 |
| Deepgram Nova-3 | 13.0 | 9.5 | – | 25.60 / 17.47 | 49 | 20.6 | Smallest.ai calls 32.5; Wispr internal 16.9; AssemblyAI page FLEURS 20.4 |
| AssemblyAI Universal (VoI) / Universal-3.5 / 3.6 Pro | 19.3 | – | – | – | 50 | AAI 3.6: 9.2; AAI 3.5: 25.9 | Wispr internal, AAI 3.6: 31.9 |
| OpenAI GPT-4o Transcribe | 33.9 (34.0 on VoI blog) | – | – | – | – | – | AssemblyAI page FLEURS 12.4 |
| OpenAI GPT-4o Mini Transcribe | 19.6 | 17.7 | – | – | – | – | – |
| OpenAI Realtime Whisper / GPT-Live-Transcribe | – | 10.4 (Realtime Whisper) | – | – | – | RT Whisper 11.8; GPT-Live 11.8 | Wispr internal, "GPT Transcribe": 23.3 |
| Soniox stt-async-v5 / v6 | – | – | – | 19.42 / 10.37 (async-v5) | – | – | Wispr internal, v6: 32.0; AssemblyAI page FLEURS, Realtime v6: 6.2 |
| Meta Muse Voice Transcribe | – | – | – | – | – | 14.9 | Wispr internal 28.1; AssemblyAI page FLEURS 8.1; Monsoon rank #3 (no number published) |
| Zoom Scribe (Live) | – | – | – | – | – | 34.6 (CER 16.3) | – |
| FonadaLabs Kapture v3 (batch only) | – | – | 13.1 (App. 3, self-reported) | – | – | – | Monsoon hi-IN OIWER 6.21 (self-reported); 6.54 "average WER" (press release) |
| Wispr Canto-2 (no public API found) | – | – | – | – | – | – | Monsoon OIWER 7.01 (vendor-run); Wispr internal 11.8 |
| Smallest.ai Pulse | – | – | – | – | – | – | FLEURS streaming 8.30; Hinglish calls 29.1 (both vendor-run) |

Sources for Table A:
- [Voice of India v4 HTML](https://arxiv.org/html/2604.19151v4); [Voice of India abs page (version history)](https://arxiv.org/abs/2604.19151)
- [Josh Talks Scribe v2 report](https://elevenlabsreport.ai.joshtalks.com/); [Voice of India blog leaderboard](https://voiceofindiablogs.ai.joshtalks.com/)
- [Vaani Benchmark v2](https://arxiv.org/html/2606.21408v2); [Sthānika report](https://sthanika.ai/research/what-it-actually-said)
- [Indic DiarBench PDF](https://arxiv.org/pdf/2607.23808), values from the earlier note's extraction of the heatmap
- [heylemon failure taxonomy, arXiv 2611.16919](https://arxiv.org/html/2611.16919v1); [AssemblyAI benchmarks](https://www.assemblyai.com/benchmarks), via the earlier note
- [Wispr Canto-2 post](https://wisprflow.ai/canto-2); [fonada/kapture-v3 card](https://huggingface.co/fonada/kapture-v3); [TechStory press coverage](https://techstory.in/indian-ai-start-up-beats-global-giants-in-the-open-asr-leaderboard-vertical-on-worlds-most-credible-and-independent-ai-evaluation-platform-hugging-face-fonadas-kapture-v3/); [Smallest.ai STT benchmarks](https://smallest.ai/benchmarks/stt)

**Table B: Open models, Hindi**

Column definitions:
- **VoI paper / VoI/JT Aug-26:** OIWER %, as in Table A.
- **Vaani:** WER %, App. 1 / App. 3.
- **Sthānika:** WER / CER %.
- **Open ASR mirror:** a Papers-with-Code-style mirror of the Hugging Face Open ASR Leaderboard Hindi tab. It reports WER averaged over the Hindi sets; the snapshot date is unknown.
- **Other:** other sets.

| Model | VoI paper | VoI/JT Aug-26 | Vaani | Sthānika | Open ASR mirror | Other |
|---|---|---|---|---|---|---|
| AI4Bharat IndicConformer-600M (multilingual) | 8.2 | 6.5 | 20.0 / 13.1 | **14.40 / 6.73** (best) | – (rank #6 in Wispr's Monsoon figure) | SCRIBE FLEURS-RO WER 21.70 |
| ARTPARK-IISc SraVaani 1.0 (430M) | – | – | – | 14.50 / 6.83 | 11.38 | – |
| BharatGen Shrutam-2 / Shrutam-HindiASR-1.0 | – | – | 24.5 / 18.1 (HindiASR-1.0) | 18.20 / 10.82 (Shrutam-2) | 18.92 (Shrutam-2) | – |
| NVIDIA Nemotron 3.5 (Transcribe-30B / ASR) | – | – | – | 24.16 / 12.87 | 9.6 (Transcribe-30B-A4B, rank #1); 14.18 (streaming 0.6B) | – |
| Qwen3-ASR-1.7B | – | – | – | 22.50 / 11.02 | 12.74 | heylemon FLEURS 18.4 |
| Meta OmniASR LLM 7B / 1B | 13.7 / 14.9 | 9.6 (7B) | 32.2 / 25.6 (1B) | – | 14.8 (7B v2) / 15.14 (1B v2) | – |
| Google Gemma 4 E4B / E2B | 11.2 (VoI blog, E4B) | 9.1 (E4B) | 26.2 / 19.4 (E2B) | – | 14.31 (E4B) | – |
| Mistral Voxtral Mini 3B | – | – | – | 33.74 / 20.33 | 25.26 | – |
| OpenAI Whisper-large-v3 | – | – | 32.8 / 26.4 | – | 29.86 | heylemon self-hosted 29.8; SwitchLingua Hinglish 26.97; CoSHE-500 Hinglish 29.74 |
| OpenAI Whisper-large-v3-turbo | – | – | – | Not given for Hindi (138.38% micro WER across all languages, "script drift") | 41.55 | – |
| Shunya zero-stt-hinglish | – | – | – | 80.54 / 69.14 (format mismatch: digits) | – | – |

Sources for Table B: [Voice of India v4](https://arxiv.org/html/2604.19151v4); [Josh Talks report](https://elevenlabsreport.ai.joshtalks.com/); [Voice of India blog](https://voiceofindiablogs.ai.joshtalks.com/); [Vaani v2](https://arxiv.org/html/2606.21408v2); [Sthānika](https://sthanika.ai/research/what-it-actually-said); [Open ASR Hindi mirror](https://paperswithcode.co/benchmark/open-asr-leaderboard-hindi); [Wispr Canto-2](https://wisprflow.ai/canto-2); [SCRIBE v2](https://arxiv.org/html/2605.20712v2); [heylemon 2611.16919](https://arxiv.org/html/2611.16919v1); [SwitchLingua](https://arxiv.org/html/2506.00087); [Trelis whisper-hinglish card](https://huggingface.co/Trelis/whisper-hinglish-preview)

**Methodology notes per benchmark**

- **Voice of India (OIWER):**
  - Built from 306,230 utterances (536 h) of unscripted telephone conversation from 36,691 speakers in 15 languages. The Hindi slice is 46.9 h, 22.0K utterances and 4,270 speakers. — [VoI abs](https://arxiv.org/abs/2604.19151); [Josh Talks report](https://elevenlabsreport.ai.joshtalks.com/)
  - Lattice construction: "Gemini 3 Flash enumerated valid substitutions." Named entities and segmentation variants such as "login"/"log in" are atomic phrases, and disfluencies and half-words are optional. Consensus alignment flagged spans where at least 4 of 8 top models agreed.
  - Rules for numerals, punctuation and transliteration are not stated in v4.
  - "All models are evaluated using their default inference configurations." Model versions and API dates are not stated.
  - Source: [VoI v4](https://arxiv.org/html/2604.19151v4)
- **Vaani (3 references):**
  - App. 1 is the minimum corpus WER against any single reference set.
  - App. 2 takes the per-segment minimum.
  - App. 3 takes a word-level union over three alignments, so a word counts as correct if it matches any reference.
  - "ASR output is not script-converted." Code-switched English words match whichever Latin or Devanagari form is present in the reference.
  - API access dates were 2026-02-05 for Chirp 3 and Azure. Modes are not specified.
  - Source: [Vaani v2](https://arxiv.org/html/2606.21408v2)
- **Sthānika (plain WER/CER):**
  - Uses jiwer on IndicVoices "standardized transcript" references. Unicode punctuation, including the danda, is stripped, Latin text is casefolded, and numeral expansion is not applied.
  - Transliteration handling is not described.
  - Commercial APIs tested on Hindi were only Sarvam saaras:v4, Soniox stt-async-v5 and Deepgram nova-3.
  - Source: [Sthānika](https://sthanika.ai/research/what-it-actually-said)
- **Monsoon / Open ASR Hindi (OIWER):**
  - References are lattices of accepted spellings, and "any admitted form counts as correct."
  - "Numerals are written as words in transcripts."
  - The dataset's lattice lists English loanwords in both Roman and Devanagari ("improve" / "इम्प्रूव").
  - Sources: [HF blog source](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md); [Monsoon hi-IN dataset](https://huggingface.co/datasets/VoiceArena/MonsoonASR-Open-ASR-leaderboard-hi-IN)
- **heylemon:**
  - Merging common Devanagari spelling variants lowers any system's Hindi WER "by at most 2.2 points."
  - Runs took place 1 Oct to 5 Nov 2026, with all systems transcribing in real time.
  - Source: [arXiv 2611.16919](https://arxiv.org/html/2611.16919v1)
- **Smallest.ai:** uses the Whisper normaliser, and the page itself calls that choice "material" for number-heavy audio. — [Smallest.ai](https://smallest.ai/benchmarks/stt)

### Inferences
- **The top tier is robust.** Sarvam, Gemini Pro and IndicConformer sit in the top three in every independent conversational-Hindi set that includes them (VoI, Vaani, Sthānika). Sarvam is not in Vaani's top three only because Gemini 3.1 Pro edges it by 0.8 points on App. 3. Amazon Transcribe and Scribe v2 sit just behind them in both VoI scorings.
- **Deepgram Nova-3 is consistently in the bottom half.** That holds in VoI, Sthānika, DiarBench and heylemon. Wispr's internal dictation table, which ranks it second, is the outlier.
- **Gemini Live's Hindi numbers swing wildly between sources.** They run from 3.1% (FLEURS, heylemon) to 32.5% (Wispr internal dictation). The most plausible cause is output script. heylemon found Gemini writes the Hindi part in Latin letters in 5 of 10 English+Hindi recordings, and a Devanagari reference would score that romanised Hindi as all errors. This is inference: Wispr does not describe its normalisation.
- **Most API rows date from Feb to Sep 2026,** and several have since been superseded: Saarika 2.5 → Saaras v3/v4; Scribe v2 → v3; AssemblyAI Universal → 3.6 Pro; GPT-4o Transcribe → gpt-transcribe / gpt-live-transcribe; Gemini 3 → 3.5. Only heylemon (Oct–Nov 2026) and Wispr (Nov 2026) test current versions, and both are small or vendor-run.

### Gaps
- No single benchmark tests every current API version (Saaras v4, Scribe v3, Gemini 3.5 Live, gpt-transcribe, AssemblyAI 3.6, Chirp 3, Azure, AWS, Deepgram, Soniox v6, Kapture v3, Canto-2) on the same conversational Hindi audio.
- The live Hugging Face Open ASR Leaderboard did not render through the fetch tool (it is a Gradio app). Commercial-model Monsoon numbers (Kapture v3, Canto-2, Muse, Scribe v2, IndicConformer and others) could therefore not be read from the leaderboard itself. See Q4.

---

## Q1. Voice of India (IIT Madras + Josh Talks, arXiv 2604.19151): Hindi results for every system, and later versions

### Takeaway
The latest arXiv version is v4 (3 Jul 2026). It covers 14 systems (11 APIs and 3 open models). Hindi OIWER ranks as follows:

| Rank | System | Hindi OIWER |
|---|---|---|
| 1 | Sarvam Audio | 5.0 |
| 2 | Gemini 3 Pro | 6.0 |
| 3 | Saarika 2.5 | 6.2 |
| 4 | Amazon Transcribe | 6.8 |
| 5 | ElevenLabs Scribe v2 | 7.7 |
| 6 | IndicConformer | 8.2 |
| 7 | Gemini 3 Flash | 8.3 |
| 8 | Microsoft STT | 11.4 |
| 9 | Deepgram Nova 3 | 13.0 |
| 10 | OmniASR LLM 7B | 13.7 |
| 11 | OmniASR LLM 1B | 14.9 |
| 12 | AssemblyAI Universal | 19.3 |
| 13 | GPT-4o Mini Transcribe | 19.6 |
| 14 | GPT-4o Transcribe | 33.9 |

No Google Cloud STT/Chirp or Soniox was tested.

An August 2026 Josh Talks report on the same data adds Saaras v3 at 3.8 (first) and gives systematically lower numbers for every system. The likely reason is a revised lattice or a different subset, but this is unexplained.

### Cited Findings
- **Versions:**
  - v1 was 21 Apr 2026, v2 24 May 2026, v3 20 Jun 2026 and v4 3 Jul 2026.
  - The title is "Voice of India: A Large-Scale Benchmark for Real-World Speech Recognition in India."
  - Authors include Kaushal Bhogale, Manas Dhir, Amritansh Walecha, Manmeet Kaur, Vanshika Chhabra, Aaditya Pareek, Hanuman Sidh, Mahima Manik, Sagar Jain, Bhaskar Singh, Utkarsh Singh, Tahir Javed, Shobhit Banga and Mitesh M. Khapra.
  - Source: [arXiv abs](https://arxiv.org/abs/2604.19151)
- **v4 basics:**
  - Affiliations are "Indian Institute of Technology, Madras" and "Josh Talks, India."
  - The 14 systems are Sarvam Audio, Saarika 2.5, Gemini 3 Pro, Gemini 3 Flash, GPT-4o Transcribe, GPT-4o Mini Transcribe, Amazon Transcribe, Deepgram Nova 3, AssemblyAI Universal, ElevenLabs Scribe v2, Microsoft Speech-to-Text, Indic Conformer, OmniASR LLM 1B and OmniASR LLM 7B.
  - v4 gives no changelog or errata.
  - Source: [VoI v4](https://arxiv.org/html/2604.19151v4)
- **v4 Hindi values:** as in the ranking above. GPT-4o Mini Transcribe's 19.6 was not in the earlier notes. — [VoI v4](https://arxiv.org/html/2604.19151v4)
- **Public leaderboard on the VoI blog:** the same Hindi values, plus Gemma E4B at 11.2. GPT-4o Transcribe is listed as 34.0. The text says "We evaluated 16 models," but the table has 15 rows. — [VoI blog](https://voiceofindiablogs.ai.joshtalks.com/)
- **Josh Talks "Scribe v2" report ("Draft / V2 · August 2026"):** Hindi OI-WER as follows.

  | System | Hindi OI-WER |
  |---|---|
  | Saaras v3 | 3.8 |
  | Gemini 3 Pro | 4.7 |
  | Amazon Transcribe | 4.9 |
  | ElevenLabs Scribe v2 | 5.9 |
  | IndicConformer | 6.5 |
  | Gemini 3 Flash | 7.1 |
  | Microsoft Speech-to-Text | 7.6 |
  | Microsoft Realtime | 8.0 |
  | Gemma E4B | 9.1 |
  | Deepgram Nova 3 | 9.5 |
  | OmniASR LLM 7B | 9.6 |
  | OpenAI Realtime Whisper | 10.4 |
  | GPT-4o Mini Transcribe | 17.7 |

  - The Hindi slice is 46.9 h, 22.0K utterances, 4,270 speakers and 306 districts.
  - Scribe v2's Hindi error mix is "21% deletions, 50% substitutions, and 29% insertions."
  - Source: [Josh Talks report](https://elevenlabsreport.ai.joshtalks.com/)
- **The two VoI scorings disagree.** In the August report, every overlapping system is about 20 to 30% lower than in the paper:

  | System | Paper | August report |
  |---|---|---|
  | Scribe v2 | 7.7 | 5.9 |
  | Amazon | 6.8 | 4.9 |
  | Deepgram | 13.0 | 9.5 |
  | Microsoft | 11.4 | 7.6 |

  Neither source explains the change. — [VoI v4](https://arxiv.org/html/2604.19151v4); [Josh Talks report](https://elevenlabsreport.ai.joshtalks.com/)
- **The August report leaves out Sarvam Audio and Saarika 2.5,** which ranked first and third in the paper. It adds Saaras v3. — [Josh Talks report](https://elevenlabsreport.ai.joshtalks.com/)
- **The August report is ambiguous about who commissioned it.** It is hosted at the subdomain "elevenlabsreport.ai.joshtalks.com" and centres on ElevenLabs Scribe v2. It names JoshTalks as author and no separate commissioner. — [Josh Talks report](https://elevenlabsreport.ai.joshtalks.com/)
- **FLEURS vs VoI:** the FLEURS comparison appears only in Figure 3. "Models with strong FLEURS WER often perform substantially worse" on VoI. — [VoI v4](https://arxiv.org/html/2604.19151v4)

### Inferences
- **VoI and Monsoon come from the same team.** The VoI paper's Josh Talks authors are the same people who co-author the Hugging Face Monsoon post as "VoiceArena" (Shobhit Banga, Manas Dhir, Bhaskar Singh, Manmeet Kaur, Aaditya Pareek, Amritansh Walecha, Sagar Jain, Hanuman Sidh, Vanshika Chhabra). So the two benchmarks are not independent of each other in authorship or lattice method. This is inferred from matching names and usernames.
- **Possible lattice bias.** The VoI lattice was generated with Gemini 3 Flash and validated against agreement among the top models. That could favour systems whose spelling conventions match the consensus. The paper does not quantify this.
- **Possible conflict for IndicConformer.** Some VoI authors (Bhogale, Javed, Khapra) are, to my knowledge, AI4Bharat researchers, and IndicConformer is an AI4Bharat model evaluated here. Treat VoI as "independent of commercial vendors" but not of AI4Bharat. This rests on background knowledge and was not verified in this session.
- **Use rankings, not absolute values.** Given the unexplained re-scoring, use VoI for within-benchmark rankings only. Those rankings are stable: Sarvam ≥ Gemini Pro ≈ Amazon > Scribe v2 ≈ IndicConformer > Microsoft > Deepgram > AssemblyAI / GPT-4o.

### Gaps
- No explanation was found for why the August 2026 Josh Talks numbers are lower than the arXiv v4 numbers.
- I found no VoI result for Saaras v4, Scribe v3, Gemini 3.5, Google Chirp 3, Soniox, or OpenAI gpt-transcribe / gpt-live-transcribe.
- The paper does not say whether APIs were called in streaming or batch mode, or which model snapshots were used.

---

## Q2. Vaani Benchmark V1.0 (arXiv 2606.21408): Hindi, code-switched tokens, background speech

### Takeaway
On spontaneous Hindi image descriptions (5,050 utterances, mean 7.8 s), the best systems ranked as follows:

| Rank | System | WER (App. 3) |
|---|---|---|
| 1 | Gemini-3.1-Pro | 12.3 |
| 2 (tie) | Sarvam Saaras v3 | 13.1 |
| 2 (tie) | IndicConformer-600M | 13.1 |
| 4 | Gemini-3.5-Flash | 15.3 |
| 5 | Google Chirp 3 | 15.6 |

Azure (18.7) and Whisper-large-v3 (26.4) trail. Every system does worse on code-switched English tokens. Chirp 3 has the smallest penalty quoted in the text, and Chirp 3 is also best in the background-speech condition. Most per-system code-switch and noise values exist only in figures.

### Cited Findings
- **Paper and data:** arXiv 2606.21408v2 is dated 18 Sep 2026; the author list and affiliations were not in the fetched page. — [Vaani v2](https://arxiv.org/html/2606.21408v2)
  - **Size and coverage:** 5,050 utterances, 1,062 speakers, 10.91 h, 102 districts.
  - **Clip length:** mean 7.8 s, median 7.2 s, range 1.3 to 20.0 s.
  - **Recording:** 16 kHz mono audio, recorded on phones through a mobile app.
  - **Noise annotation:** non-speech events are tagged inline, averaging 1.61 tags per utterance. 1,857 utterances are "Clean."
  - **Licence:** CC BY 4.0.
- **Full Table 1, WER % (App. 1 / App. 2 / App. 3):** — [Vaani v2](https://arxiv.org/html/2606.21408v2)

  | System | App. 1 | App. 2 | App. 3 |
  |---|---|---|---|
  | Gemini-3.1-Pro | 19.0 | 15.6 | 12.3 |
  | Sarvam Saaras v3 | 19.5 | 16.4 | 13.1 |
  | IndicConformer-600m | 20.0 | 16.8 | 13.1 |
  | Gemini-3.5-Flash | 22.0 | 18.7 | 15.3 |
  | Google Chirp 3 | 22.5 | 19.2 | 15.6 |
  | Shrutam-HindiASR-1.0 | 24.5 | 21.5 | 18.1 |
  | Gemma4-E2B-IT | 26.2 | 23.2 | 19.4 |
  | Azure Speech | 26.6 | 23.6 | 18.7 |
  | OmniASR_LLM_1B | 32.2 | 29.3 | 25.6 |
  | Whisper-large-v3 | 32.8 | 30.0 | 26.4 |

  CER is not reported.
- **Effect of multiple references:** averaged over the 10 systems, App. 3 WER is 24.80% with one reference, 19.66% with two and 17.76% with three. — [Vaani v2](https://arxiv.org/html/2606.21408v2)
- **Code-switched vs Hindi tokens (substitution rate, App. 3):**
  - Shrutam-HindiASR-1.0 rises from 12.8% to 28.3%, a 15.6-point penalty.
  - Google Chirp 3 rises from 10.2% to 12.8%, a 2.6-point penalty.
  - "All systems perform worse on code-switched tokens."
  - Other systems' values are in Figure 5 only, and deletion rates are not reported.
  - Source: [Vaani v2](https://arxiv.org/html/2606.21408v2)
- **Background noise and SNR:**
  - Background speech is the hardest noise category. "Chirp 3 performs best" there, and Whisper-large-v3 is "substantially higher." Per-system values are in Figure 6 only.
  - Going from >25 dB to <5 dB SNR, IndicConformer degrades by 3.7 points and Whisper-large-v3 by 34.1 points.
  - Source: [Vaani v2](https://arxiv.org/html/2606.21408v2)
- **Not reported:** short-utterance, number/entity, and hallucination analyses. API modes are not specified. — [Vaani v2](https://arxiv.org/html/2606.21408v2)
- **Third-party score:** FonadaLabs self-reports Kapture v3 at 13.1 WER on Vaani with 3 references, which ties Saaras v3 and IndicConformer. — [kapture-v3 card](https://huggingface.co/fonada/kapture-v3)

### Inferences
- **Background voices.** Vaani's background-speech category is the closest public proxy for a kirana counter where other customers talk in the background. Chirp 3 being best there is the only independent per-system evidence on background voices for Hindi.
- **Code-switching penalty.** On the code-switched-token measure, Chirp 3's 2.6-point penalty is small. The other APIs' penalties (Gemini, Saaras, Azure) are not readable from the text, so it cannot be said whether Chirp 3 is uniquely robust or merely better than Shrutam.
- **Possible Google tie, unconfirmed.** The Vaani dataset comes from the Vaani project at ARTPARK-IISc. I did not confirm in this session whether Google is a partner or funder, which would matter for interpreting the favourable Google results.

### Gaps
- Per-system code-switched-token rates and background-speech WERs for Gemini, Saaras v3, Azure and IndicConformer exist only in Figures 5 and 6. I could not extract them.
- The author list, affiliations and funding were not visible in the fetched HTML.

---

## Q3. Sthānika "What It Actually Said" (sthanika.ai, Sep 2026): Hindi numbers and script drift

### Takeaway
On the IndicVoices Hindi valid split (plain WER, single reference), the leaders are effectively tied:

| System | WER | CER |
|---|---|---|
| IndicConformer-600M | 14.40 | 6.73 |
| SraVaani 1.0 | 14.50 | 6.83 |
| Sarvam saaras:v4 | 14.68 | 7.43 |

Shrutam-2 (18.20) and Soniox async-v5 (19.42) follow. Deepgram nova-3 is far behind at 25.60. Hindi-specific script problems were found in open models only:
- Meta Omnilingual intermittently outputs Urdu script.
- SeamlessM4T v2 translated 46% of Hindi utterances into English.

The headline Whisper "script drift" figure (52.7% romanised) is for Assamese, not Hindi.

### Cited Findings
- **Hindi table:** — [Sthānika](https://sthanika.ai/research/what-it-actually-said)

  | System | WER % | CER % |
  |---|---|---|
  | IndicConformer 600M | 14.40 | 6.73 |
  | SraVaani 1.0 (430M, ARTPARK-IISc) | 14.50 | 6.83 |
  | Sarvam saaras:v4 | 14.68 | 7.43 |
  | Shrutam-2 (BharatGen) | 18.20 | 10.82 |
  | Soniox stt-async-v5 | 19.42 | 10.37 |
  | Qwen3-ASR-1.7B | 22.50 | 11.02 |
  | Nemotron 3.5 ASR | 24.16 | 12.87 |
  | Deepgram nova-3 | 25.60 | 17.47 |
  | Voxtral Mini 3B | 33.74 | 20.33 |
  | Vakyansh | 34.9 | 16.4 |
  | IndicWav2Vec | 37.4 | 16.5 |
  | Meta MMS | 42.5 | 19.4 |
  | zero-stt-hinglish (Shunya Labs) | 80.54 | 69.14 |

- **Cost of the runs:** Sarvam cost about ₹248–332 for the full split, Soniox ₹85 and Deepgram ₹220. Soniox and Deepgram were run on 5,530 utterances. — [Sthānika](https://sthanika.ai/research/what-it-actually-said)
- **Deepgram's CER/WER ratio** is 0.68, against 0.47–0.60 for other Hindi models. Sthānika suggests `smart_format` numeral handling may be the cause but says this is unconfirmed. — [Sthānika](https://sthanika.ai/research/what-it-actually-said)
- **Script drift and output-language errors on Hindi:**
  - Meta Omnilingual ASR (300M CTC) "intermittently" outputs Urdu Perso-Arabic script for Hindi audio; no rate is given.
  - SeamlessM4T v2 returned 46% of Hindi utterances in English, e.g. "वहाँ पे धार्मिक भी है" → "There's religious stuff, too."
  - Whisper Large-v3-Turbo scored 138.38% micro WER across all languages, with no Hindi-specific figure.
  - Source: [Sthānika](https://sthanika.ai/research/what-it-actually-said)
- **Methodology:**
  - IndicVoices standardised transcripts; jiwer micro- and macro-averages.
  - Punctuation, including the danda, is stripped and Latin text is casefolded.
  - "Numeral expansion is not applied."
  - Transliteration handling is not described, and no short-utterance analysis is reported.
  - The report is dated 24 Sep 2026.
  - Source: [Sthānika](https://sthanika.ai/research/what-it-actually-said)
- **Authorship:** Sthānika AI is "an initiative of PurpleTalk" (Hyderabad), and the page names no individual authors. It discloses no ties to the evaluated vendors. — [Sthānika](https://sthanika.ai/research/what-it-actually-said)
- **Single-utterance illustration:** on one Hindi sentence, WER ranged from 21.1% to 42.1% across 12 models (Sarvam at 42.1%), while every model's CER stayed under 40%. — [Sthānika](https://sthanika.ai/research/what-it-actually-said)

### Inferences
- **Scoring penalises digits and Latin-script loanwords.** Sthānika uses a single reference with no numeral expansion, so it penalises any system that outputs digits ("2 packet") or Latin-script English words where the reference uses Devanagari words. Its absolute WERs are therefore pessimistic for format-varying APIs such as Deepgram `smart_format`. CER (Sarvam 7.43 vs Deepgram 17.47) is the fairer comparison and still shows a large gap.
- **IndicVoices may favour AI4Bharat models.** IndicVoices comes from AI4Bharat, so IndicConformer may benefit from in-domain training data.

### Gaps
- There are no Hindi Sthānika figures for Whisper-turbo, SeamlessM4T (beyond the 46% English-output rate), Krutrim Dhwani-1, ElevenLabs, Google, Azure, AWS or Gemini, since those were not evaluated.
- No rate is given for Omnilingual's Urdu-script output.

---

## Q4. Hugging Face Open ASR Leaderboard: Hindi / Monsoon standings (Canto-2, Kapture V3, others)

### Takeaway
Hugging Face and Voice Arena added a Hindi track built on "Monsoon," a conversational, spontaneous phone-recorded Hindi set scored with OIWER. The public split is 1.33 h and the private split 4.47 h, with mean clips of 6.4 to 6.6 s and a range of 0.51 to 15 s. Voice Arena is the Josh Talks VoI team.

Commercial standings rest on vendor numbers that I could not verify against the live leaderboard:
- **FonadaLabs Kapture v3:** 6.21 OIWER (self-reported, measured 2026-10-22). Batch-only and API-only.
- **Wispr Canto-2:** 7.01 (Wispr ran the HF scoring pipeline itself and "plans" to submit). Wispr ranks it second behind Kapture v3, ahead of Meta Muse (#3), Scribe v2, GPT Transcribe, IndicConformer (#6), Soniox async-v5, Azure and others.

A mirror of the open-model tab shows NVIDIA Nemotron-3.5-Transcribe-30B leading open models at 9.6 WER, with whisper-large-v3 at 29.86 and turbo at 41.55.

### Cited Findings
- **Monsoon composition:**

  | Split | Hours | Speakers | Mean / median clip | Districts | Devices |
  |---|---|---|---|---|---|
  | Hindi public | 1.33 h | 468 | 6.4 s / 5.0 s | 202 | 315 |
  | Hindi private | 4.47 h | 1,571 | 6.6 s / 5.3 s | 295 | 582 |

  - Data comes from "dual-channel two-person conversations," and Hindi is scored with OIWER.
  - "Numerals are written as words in transcripts."
  - First-draft transcripts came from unnamed "internal ASR models."
  - The post gives no per-model Hindi numbers in text; Hindi appears only in a figure.
  - Source: [HF blog source](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md)
- **Monsoon public dataset card:** 753 rows, clip lengths 0.51 to 15 s, tagged `conversational` and `spontaneous-speech`, CC-BY-4.0. The lattice lists Roman and Devanagari alternatives for English loanwords. — [Monsoon hi-IN dataset](https://huggingface.co/datasets/VoiceArena/MonsoonASR-Open-ASR-leaderboard-hi-IN)
- **Disaggregation is reported for Indian English only, not Hindi:** eight models fall between 4.81 and 4.99 WER overall, but Voxtral swings from 4.38 (Central) to 6.06 (East) by region. — [HF blog source](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md)
- **Canto-2 (Wispr, post dated 23 Nov 2026; vendor-run):**
  - "On Monsoon's conversational Hindi benchmark, it achieved a 7.01% error rate," second only to Kapture v3.
  - "These results come from our own evaluation using Hugging Face's scoring pipeline."
  - Ranked list from its Figure 6 (no numbers): Fonada Kapture v3, Canto-2, Meta Muse Voice Transcribe, ElevenLabs Scribe v2, OpenAI GPT Transcribe, AI4Bharat IndicConformer 600M, Soniox stt-async v5, Microsoft Azure Speech, NVIDIA Nemotron 3.5 Transcribe 30B, Canto-1, ARTPARK-IISc SraVaani 1.0, Sprag Symphony, AssemblyAI Universal-3.5 Pro, Qwen3-ASR 1.7B, NVIDIA Nemotron 3.5 Streaming 0.6B.
  - Internal Hindi dictation (metric not specified): Canto-2 11.8, Canto-1 14.2, Deepgram Nova-3 16.9, GPT Transcribe 23.3, Meta Muse 28.1, AssemblyAI 3.6 31.9, Soniox v6 32.0, Gemini 3.5 Live 32.5.
  - No Hinglish numbers, no API or pricing information, and no short-clip claims.
  - Source: [Wispr Canto-2](https://wisprflow.ai/canto-2)
- **Kapture v3 (FonadaLabs; self-reported):**
  - Measured through the production API on 2026-10-22: "Voice Arena Monsoon hi-IN, OI-WER 6.21"; Vaani V1.0 (3 refs) 13.1; Vistaar 10-language sample 17.43.
  - "Open ASR Leaderboard results will be added once the leaderboard maintainers have evaluated the API."
  - Weights are not distributed (proprietary). There is a batch `POST /v3/asr/transcribe` endpoint, and median server processing for a short clip is about 0.1 s.
  - Source: [fonada/kapture-v3](https://huggingface.co/fonada/kapture-v3)
- **Kapture v3 press coverage:** reports "an average Word Error Rate (WER) of 6.54%" across the public and private Hindi sets, ranking it No. 1. This is a company announcement. — [TechStory](https://techstory.in/indian-ai-start-up-beats-global-giants-in-the-open-asr-leaderboard-vertical-on-worlds-most-credible-and-independent-ai-evaluation-platform-hugging-face-fonadas-kapture-v3/)
- **Kapture v3 has no streaming.** A third-party integration PR describes it as batch-only, with no streaming endpoint. — [SpekoAI gateway PR #175](https://github.com/SpekoAI/gateway/pull/175)
- **Open ASR Hindi mirror (open models; WER; snapshot undated):** — [Open ASR Hindi mirror](https://paperswithcode.co/benchmark/open-asr-leaderboard-hindi)

  | Model | WER |
  |---|---|
  | NVIDIA-Nemotron-3.5-Transcribe-30B-A4B | 9.6 |
  | …same, FP8 | 9.99 |
  | SraVaani-1.0 | 11.38 |
  | Qwen3-ASR-1.7B | 12.74 |
  | Rumble-2-Flash | 14.11 |
  | nemotron-3.5-asr-streaming-0.6b | 14.18 |
  | gemma-4-E4B-it | 14.31 |
  | omniasr-llm-7b-v2 | 14.8 |
  | "enhanced" (unidentified) | 16.64 |
  | Shrutam-2 | 18.92 |
  | Voxtral-Mini-3B | 25.26 |
  | whisper-large-v3 | 29.86 |
  | VibeVoice-ASR | 39.94 |
  | whisper-large-v3-turbo | 41.55 |

  The "Date" column looks like paper dates, and some entries are anomalous.
- **The live leaderboard could not be read.** The Gradio Space did not render through the fetch tool. — [HF Space](https://huggingface.co/spaces/hf-audio/open_asr_leaderboard)

### Inferences
- **Monsoon is the closest public match to Galla's audio.** It is conversational, phone-recorded and short-clip (0.5 to 15 s). That makes it the most relevant public Hindi set for Galla, but it is only about 5.8 h and from the same team as VoI.
- **Canto-2 is not a practical option for Galla.** Its 7.01 is vendor-run, and no public API was found.
- **Kapture v3 is a candidate only for batch re-transcription.** Its 6.21 is self-reported and it has no streaming endpoint.
- **IndicConformer's relative position stays stable.** At #6 on Monsoon, behind four or five commercial systems, it is consistent with its VoI position (sixth in the paper).
- **The open-model mirror's WER column is probably not OIWER.** The column scale is lower than whisper's VoI-style numbers would suggest. Treat the mirror as directional only.

### Gaps
- I found no independently verified Monsoon OIWER for any commercial system: Kapture v3, Canto-2, Muse, Scribe v2, GPT Transcribe, Soniox and Azure all come from vendor statements or ranks only.
- No per-model Hindi numbers appear in the HF announcement text.
- Not determined: whether the mirror's 9.6 for Nemotron is OIWER or plain WER, and whether it covers the public split, the private split, or both.

---

## Q5. Code-mixed Hinglish benchmarks with API results (CoSHE, MUCS 2021, SwitchLingua, 2025–2026 sets)

### Takeaway
There is still no independent benchmark of current commercial APIs on natural, spontaneous Hinglish. The evidence that exists:
1. **Vaani's code-switched-token split** (independent). All systems are worse on English tokens, and only Chirp 3 and Shrutam have text-reported values.
2. **SwitchLingua** (May 2025, read LLM-generated text, open models only). Whisper-large-v3 is best at 26.97% WER.
3. **CoSHE-500** (model-card claim). whisper-large-v3 scores 29.74 vs 13.67 for a Hinglish fine-tune.
4. **Smallest.ai's 44 real Hindi-English collections calls** (vendor-run). Pulse 29.1, Deepgram Nova-3 32.5, Saaras 37.6, Scribe 55.4 (46.0 with keyterms).

The "26.97% to 69.53% Hinglish WER range" cited by Deepgram is exactly SwitchLingua's open-model range. It contains no commercial APIs.

### Cited Findings
- **SwitchLingua (HKUST, arXiv 2506.00087, 30 May 2025):** — [SwitchLingua](https://arxiv.org/html/2506.00087)
  - Data: about 80 h of audio from 174 bilingual speakers reading LLM-generated code-switched text. There is no separate Hindi-English hours figure.
  - Hindi-English results (WER / SEM / SAER):

    | Model | WER | SEM | SAER |
    |---|---|---|---|
    | Whisper-Large-v3 | 0.2697 | 0.9458 | 0.1991 |
    | Seamless-M4T-Large-v2 | 0.4744 | – | 0.3278 |
    | SenseVoice-Small | 0.5546 | – | 0.3738 |
    | Wav2Vec2-XLSR-53 | 0.6029 | – | 0.4216 |
    | Qwen2-Audio-7B-Instruct | 0.6953 | – | 0.4663 |
    | Qwen2-Audio-7B-Instruct, cleaned output | 0.6570 | – | – |

  - No commercial APIs were tested, and script normalisation is not described.
- **Deepgram's Hinglish range traces to SwitchLingua.** The Deepgram blog (28 May 2026) says "Across models, Hinglish WER ranges from 26.97% to 69.53% on identical test audio." Those are exactly SwitchLingua's Whisper-large-v3 and Qwen2-Audio values. — [Deepgram Hinglish blog](https://deepgram.com/learn/hinglish-voice-ai-speech-recognition); [SwitchLingua](https://arxiv.org/html/2506.00087)
- **CoSHE-500 (conversational Hindi-English):** stock whisper-large-v3 scored 29.74 WER vs 13.67 for Trelis/whisper-hinglish-preview (model-card claim; from the earlier note). — [Trelis card](https://huggingface.co/Trelis/whisper-hinglish-preview)
- **Smallest.ai (vendor-run; updated 16 Oct 2026):**
  - Data: "Real Hindi-English calls (44 recordings, July 2026)," collections and loan-servicing, with manual references.
  - WER: Pulse 0.291, Deepgram Nova 3 0.325, Sarvam Saaras 0.376, ElevenLabs Scribe with keyterms 0.460, Scribe standard 0.554.
  - Scoring uses the Whisper normaliser. "No noise-condition labels and no language-mix breakdown." The page warns small gaps "may not be significant" at n=44.
  - Source: [Smallest.ai](https://smallest.ai/benchmarks/stt)
- **Vaani:** code-switched English tokens carry higher substitution rates for every system. Chirp 3 rises from 10.2% to 12.8% and Shrutam-HindiASR-1.0 from 12.8% to 28.3%. — [Vaani v2](https://arxiv.org/html/2606.21408v2)
- **heylemon (Nov 2026):**
  - Its English+Hindi "code-mixed" set is 10 recordings made by joining two single-language clips with a 300 ms pause, "not natural code-switching."
  - Gemini wrote the Hindi part in Latin letters in 5 of the 10.
  - No per-system English+Hindi WER is broken out; Tables 24 and 25 pool Arabic, Hindi and Mandarin.
  - Source: [arXiv 2611.16919](https://arxiv.org/html/2611.16919v1)
- **ElevenLabs Scribe v2 script errors (Josh Talks report):**
  - Scribe v2 sometimes writes code-mixed English words in Russian, Chinese, Korean, Japanese or Thai script. This happened in 403 segments across 14 languages, with Hindi examples including an English word written in Cyrillic.
  - "Amazon Transcribe and Saaras v3 produced the expected script on the same audio."
  - Source: [Josh Talks report](https://elevenlabsreport.ai.joshtalks.com/)
- **Voice of India blog on code-mixing:** natural code-switching "is preserved, because it is a defining feature of conversational Indic speech." It gives a "doctor" example scored as a false substitution under standard WER. No code-mixing scores are reported. — [VoI blog](https://voiceofindiablogs.ai.joshtalks.com/)
- **Canto-2 (Wispr):** discusses code-switching only qualitatively. The model "must recognize the English word within the Hindi speech and decide how to represent it." — [Wispr Canto-2](https://wisprflow.ai/canto-2)
- **DISPLACE-M (Mar 2026, real Hinglish clinical conversations):** a cascade with EEND-VC diarization and a domain-adapted Qwen3 ASR reaches 18.59% tcpWER. Its speaker-attributed ASR baseline scored 26.78%. No commercial APIs; from the search extract. — [arXiv 2603.06373](https://arxiv.org/html/2603.06373v1)
- **HiACC corpus:** cites studies reporting a "relative WER increase of 30–50% for code-switched speech versus monolingual input." From the search extract. — [HiACC (PMC)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12329218/)
- **AfriSwitch:** argues aggregate WER "is dominated by the matrix language, so errors on embedded English words can be masked." This is an African-language benchmark, but the point applies to Hinglish. From the search extract. — [AfriSwitch, arXiv 2608.26434](https://arxiv.org/pdf/2608.26434)
- **60dB (vendor):** writes English loanwords in Latin script where references use Devanagari, and says "much of that gap is stylistic." From the earlier note. — [60dB Hindi benchmark](https://60db.ai/benchmarks/hindi-asr)

### Inferences
- **Smallest.ai's ranking conflicts with every independent benchmark.** It places Deepgram above Saaras and Scribe last, whereas VoI, Sthānika and DiarBench all rank Deepgram below Sarvam and Scribe. The likely causes are its vendor authorship, n=44, a single domain, and Whisper-normaliser scoring that does not reconcile Devanagari vs Roman spellings. Do not use it to rank APIs. It is useful only as evidence that real Hinglish call WER is about 3× read-speech WER.
- **Script choice is the dominant Hinglish risk for Galla:**
  - Gemini may romanise Hindi.
  - Scribe v2 occasionally emits non-Indic scripts for English words.
  - SeamlessM4T translates.
  - Omnilingual emits Urdu script.

  Galla's normaliser and romaniser (e.g. `server/app/nlu/romanize.py`) should accept Devanagari, Roman and mixed output. Whatever the API, test explicitly for foreign-script leakage.
- **The best independent Hinglish evidence is Vaani's code-switched-token split.** Its text names only Chirp 3 and Shrutam, so the API ranking on Hinglish tokens remains unknown.

### Gaps
- No MUCS 2021 Hindi-English subtask results for any commercial API were found, and no CoSHE results for any API.
- No independent benchmark covers Sarvam (v3/v4), Scribe v3, Gemini 3.5, Chirp 3, Azure, AWS, Deepgram or Soniox on natural Hinglish with named-model results.
- The SwitchLingua per-language hours for Hindi-English, and its script handling, are not stated.

---

## Q6. Number / entity accuracy and hallucination rates for Hindi

### Takeaway
No benchmark reports number-word accuracy for commercial APIs on spontaneous Hindi.
- **Numbers and entities:**
  - SCRIBE (Interspeech 2026) measures numeral and entity error rates for Hindi, but only for open models on read and legal speech.
  - Smallest.ai's vendor-run Hinglish call test shows number recall of 0.28 to 0.41 and amount recall of at most 0.349 for all five providers, which is very poor.
  - heylemon finds 14 to 35% of each system's wrong words are digit-vs-word format mismatches (mostly English data).
- **Hallucination:**
  - Whisper-1 wrote text on 10 of 10 no-speech clips (heylemon) and fabricated sentences in about 1% of transcriptions (Careless Whisper).
  - GPT-4o-mini Transcribe and AssemblyAI show language-ID / hallucination blow-ups in other Indic languages (WER >100%), though they are "moderate" on Hindi.
  - SeamlessM4T v2 translates 46% of Hindi into English.

### Cited Findings
**Numbers and entities**
- **SCRIBE (arXiv 2605.20712v2; Interspeech 2026):**
  - Hindi results for open models only (IndicWhisper, IndicConformer, SCRIBE-ASR). No commercial APIs.
  - FLEURS-RO numeral error rate (E_num): IndicWhisper 1.06, IndicConformer 1.35, SCRIBE-ASR 0.31. Plain WER on that set: 35.20 / 21.70 / 17.57.
  - IN22-Legal (read legal speech dense in numbers): E_num 2.23 / 0.67 / 0.59, and entity error rate (E_ent) 3.83 / 0.67 / 0.59.
  - The rubric favours digits ("302" not "three hundred two").
  - Source: [SCRIBE v2](https://arxiv.org/html/2605.20712v2)
- **Smallest.ai real Hindi-English calls (vendor-run, n=44):**

  | Recall (0 to 1) | Pulse | Deepgram | Saaras | Scribe + keyterms | Scribe |
  |---|---|---|---|---|---|
  | Numbers | 0.387 | 0.282 | 0.381 | 0.410 | 0.389 |
  | Amount | 0.334 | 0.280 | 0.330 | 0.349 | 0.313 |
  | Dates | 0.531 | 0.510 | 0.522 | 0.611 | 0.485 |

  "No provider's amount recall cleared 0.35." The term lists are unpublished, so this is not reproducible. — [Smallest.ai](https://smallest.ai/benchmarks/stt)
- **heylemon, number and name errors (Table 19, English words):**
  - Share of each system's wrong words that are number-format mismatches: GPT-Live 35%, Qwen 31%, Meta 30%, Gemini Smart 30%, AAI 3.6 27%, RT Whisper 25%, Gemini 24%, ElevenLabs NV 22%, Zoom 18%, ElevenLabs 18%, Deepgram 15%, Whisper SH 14%.
  - Qwen wrote 68% of digit numbers as words. AssemblyAI turned 41–42% of number words into digits.
  - Names were wrong more often than other words for every system, with Deepgram's gap largest at 9.7 points.
  - Source: [arXiv 2611.16919](https://arxiv.org/html/2611.16919v1)
- **Sthānika:** zero-stt-hinglish's 80.54% Hindi WER is driven by digit output ("3 7 5 4...") against spelled-out references. IndicVoices contains frequent spoken phone numbers and OTPs, and no numeral expansion is applied. — [Sthānika](https://sthanika.ai/research/what-it-actually-said)
- **Monsoon references** write "numerals as words." — [HF blog source](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md)
- **Voice of India:** treats "पांच सौ," "500" and "५००" as all valid. "Dedicated evaluation of place names, person names, and organization names" and numerical segmentation are listed as future work, with no results. — [VoI blog](https://voiceofindiablogs.ai.joshtalks.com/)
- **VoI lattice:** treats named-entity forms as atomic phrases. — [VoI v4](https://arxiv.org/html/2604.19151v4)

**Hallucination and output-language failures**
- **heylemon:** "Whisper-1 wrote text on all 10 no-speech clips, mostly 'you' and 'Thank you for watching'." Self-hosted Whisper wrote a stray "." or "so" on 6 of 10. Hindi is one of the four sets containing most failed clips. Share of Hindi clips with WER ≥50%:

  | System | Hindi clips with WER ≥50% |
  |---|---|
  | AAI 3.5 | 25% |
  | Whisper SH | 20% |
  | Zoom | 20% |
  | Meta | 15% |
  | Deepgram | 10% |
  | Qwen | 10% |
  | ElevenLabs | 10% |
  | RT Whisper | 10% |
  | AAI 3.6 | 5% |
  | GPT-Live | 5% |
  | Gemini | 0% |

  Source: [arXiv 2611.16919](https://arxiv.org/html/2611.16919v1)
- **Careless Whisper (FAccT '24):** about 1% of Whisper API transcriptions (1.4% of segments) contained invented sentences, appearing during non-vocal periods; nearly 40% were harmful. This study is English/aphasia, not Hindi. — [arXiv 2402.08021](https://arxiv.org/abs/2402.08021)
- **Voice of India Tier III:** extreme errors are "failed language detection and hallucinations rather than standard transcription mistakes." GPT-4o Mini Transcribe scored Gujarati 295.9 and Malayalam 167.8 despite "moderate performance on Hindi" (19.6). AssemblyAI Universal exceeds 100 on several languages. — [VoI v4](https://arxiv.org/html/2604.19151v4)
- **Scribe v2 insertions:** 29% of Scribe v2's Hindi errors are insertions. — [Josh Talks report](https://elevenlabsreport.ai.joshtalks.com/)
- **Whisper under noise:** on Vaani, Whisper-large-v3 degrades by 34.1 WER points from clean to low-SNR audio, against 3.7 for IndicConformer. — [Vaani v2](https://arxiv.org/html/2606.21408v2)
- **Sthānika:** SeamlessM4T v2 returned 46% of Hindi utterances in English, and Omnilingual intermittently outputs Urdu script. — [Sthānika](https://sthanika.ai/research/what-it-actually-said)

### Inferences
- **Galla must test quantity and price words in-house.** Every benchmark either normalises numbers away (VoI lattice, DiarBench digits) or scores a single format (Sthānika and Monsoon use words, SCRIBE uses digits). So "do doodh", "bees rupaye", "dhai sau gram" cannot be ranked by API from public evidence. Galla's parser should accept digits, Hindi number words in Devanagari and Roman, and English number words, then canonicalise.
- **Amount recall below 0.35 on real Hinglish calls** (vendor-run, but consistent across five providers) is a warning that prices and quantities are the weakest tokens even when overall WER is acceptable.
- **An always-on counter mic needs a VAD gate.** That is especially true for any Whisper-family endpoint, because silence hallucinations ("Thank you for watching") would create phantom cart lines.

### Gaps
- No Hindi number or entity accuracy figure exists for Sarvam, Gemini, Scribe, Chirp, Azure, AWS or Deepgram on spontaneous speech, apart from Smallest.ai's unreproducible vendor test.
- There is no Hindi-specific silence-hallucination rate for any API other than Whisper-1 (heylemon, which is language-agnostic).
- heylemon's per-system number and name breakdown is over English words, not Hindi.

---

## Q7. Which systems handle short clips (<2 s) poorly?

### Takeaway
Every system is worse below about 2 to 4 s.
- **Quantified short-clip penalties (VoI):**
  - Amazon Transcribe and Microsoft STT nearly double their error from >5 s to <2 s (10.45 → 18.74 and 10.90 → 18.59).
  - Gemini 3 Flash has a "severe short-utterance penalty."
  - Scribe v2 trails the best system by 9.8 points on 0–2 s clips, against 1.3 points on 14–16 s clips.
- **Vimarsha:** IndicConformer, Saaras and Sarvam Audio "degrade sharply" below 4 s.
- **Detection failures:** Azure's conservative VAD (24.4% missed speech) and Gemini 3 Pro missing "small utterances like affirmations" (Indic DiarBench) mean whole short turns can be dropped, not just mis-transcribed.

No benchmark isolates Hindi-only short-clip numbers per API.

### Cited Findings
- **Voice of India:** Amazon STT goes from 10.45% (>5 s) to 18.74% (<2 s), and Microsoft STT from 10.90% to 18.59%. Gemini 3 Flash has a "severe short-utterance penalty," with numbers in Figure 4 only. These are all-language figures. — [VoI v4](https://arxiv.org/html/2604.19151v4)
- **VoI blog:** "very short (<2s) clips lack acoustic context for disambiguation," and the "2-5 second sweet spot" matches typical VAD output. — [VoI blog](https://voiceofindiablogs.ai.joshtalks.com/)
- **Josh Talks Scribe report:** Scribe v2 trails the best system by "+9.8pp" on 0–2 s segments, narrowing to "+1.3pp" at 14–16 s (all languages). — [Josh Talks report](https://elevenlabsreport.ai.joshtalks.com/)
- **Vimarsha (IIT Madras + Sarvam; 21 Sep 2026):**
  - The top models (I-Conf, Saaras, Sarvam Audio) "degrade sharply for short utterances (<4s)" and stabilise at about 17–20% OIWER beyond 8 s.
  - Azure STT is the exception: 42% at 0–2 s, rising to 73.5% at 25 s and above.
  - At 0–2 chars/s, I-Conf reaches 67.4% OIWER.
  - Hindi in-the-wild audio has an SNR of 7.1 dB.
  - Per-system Hindi values are in figures only.
  - Source: [Vimarsha HTML](https://arxiv.org/html/2609.24199)
- **Indic DiarBench (vendor-authored):** Azure's "conservative voice-activity detection" yields 24.4% missed speech. Gemini 3 Pro's misses come partly from "missed detection on small utterances like affirmations and interjections." From the earlier note. — [Indic DiarBench PDF](https://arxiv.org/pdf/2607.23808)
- **Short-clip benchmark data:**
  - Monsoon's public Hindi clips run from 0.51 to 15 s (mean 6.4 s). — [Monsoon dataset](https://huggingface.co/datasets/VoiceArena/MonsoonASR-Open-ASR-leaderboard-hi-IN); [HF blog source](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md)
  - Vaani's clips run from 1.3 to 20 s (mean 7.8 s). — [Vaani v2](https://arxiv.org/html/2606.21408v2)
  - Neither publishes per-duration results.
- **Streaming settings matter on Hindi.** heylemon found GPT-Live-Transcribe's Hindi WER rose from 14.0% at the "low" delay setting to 20.6% at "minimal" (+6.6, 95% CI 3.1 to 10.2). — [arXiv 2611.16919](https://arxiv.org/html/2611.16919v1)

### Inferences
- **Galla's lines sit in the worst duration bin of every benchmark.** Typical lines are 0.5 to 3 s, e.g. "bees rupaye ka dhaniya." Expect WER roughly 1.5 to 2× the headline conversational numbers.
- **Gemini 3 Flash** has an explicitly flagged short-clip penalty. Use it with caution.
- **Azure** is better on short clips relative to its own long-clip performance, but its VAD may drop very short turns.
- **Scribe v2's gap to the leader** is largest on short clips.
- **Streaming adds risk on short lines.** Low-latency streaming settings worsen Hindi accuracy (GPT-Live), so a short final-line re-transcription in batch mode (e.g. Saaras or Kapture v3 batch) is a reasonable hedge. This is design reasoning, not measured on kirana audio.
- **Padding and context prompts may help.** Padding short clips with a little context, or using API context or keyterm prompts with the catalogue (brand names like Maggi, Amul), is the main lever vendors offer. Smallest.ai shows Scribe's keyterms improved Hinglish WER from 55.4 to 46.0 and number recall from 0.389 to 0.410 (vendor-run).

### Gaps
- No Hindi-only, per-API WER by duration bin (<1 s, 1–2 s) is published in text form. VoI's Figure 4 and Vimarsha's Figure 4 hold the values but could not be read.
- No benchmark measures short-clip accuracy for Saaras v4, Scribe v3, Gemini 3.5, Chirp 3, Deepgram, Soniox or Kapture v3.
- No benchmark tests 0.5 to 3 s code-mixed retail or ordering phrases with quantities and brand names.
