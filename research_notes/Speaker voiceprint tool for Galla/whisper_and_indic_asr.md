# Whisper, Whisper-based diarization tools, and Indic ASR accuracy (Tamil / Hindi / code-mixed) vs ElevenLabs Scribe and Sarvam

Context for the report writer: Galla needs live ASR plus speaker assignment for 1 to 3 s code-mixed Tamil/Hindi/English utterances from one laptop mic, with a shopkeeper and 1 to 4 customers, and about 1 s to assign each utterance to a speaker. Only free options are allowed. Research is current to 27 Nov 2026. "Vendor-reported" means numbers published by the company selling the model. "Vendor-authored" means a paper whose authors include an employee of an evaluated vendor.

## Q1. Does Whisper itself do speaker diarization or identification, and what do Whisper-based tools add?

### Takeaway
No. Open-source Whisper (all sizes, including large-v3 and large-v3-turbo) only transcribes, translates, and identifies language. It returns no speaker labels and keeps no voiceprints. Every Whisper "diarization" tool adds a separate speaker model: pyannote (WhisperX, insanely-fast-whisper), NVIDIA NeMo MarbleNet + TitaNet (whisper-diarization), or an English-only speaker-turn token (whisper.cpp tinydiarize). All of these work on whole files or batches, not live streams. None of them documents keeping a persistent set of known speakers across sessions or days. That needs custom code: store speaker embeddings, then match new speech to them by cosine similarity.

### Cited Findings
**Whisper core**
- The official README describes Whisper as "multilingual speech recognition, speech translation, spoken language identification, and voice activity detection." It does not mention speaker diarization or identification. — [openai/whisper README](https://github.com/openai/whisper)
- The large-v3-turbo model card says the models "may exhibit additional capabilities, particularly if fine-tuned on certain tasks like voice activity detection, speaker classification, or speaker diarization but have not been robustly evaluated in these areas." So diarization is not a supported out-of-the-box feature. — [HF: openai/whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo)
- Model sizes from the README:

  | Model | Parameters | VRAM | Relative speed | Notes |
  |---|---|---|---|---|
  | tiny | 39M | ~1 GB | ~10x | |
  | base | 74M | ~1 GB | ~7x | |
  | small | 244M | ~2 GB | ~4x | |
  | medium | 769M | ~5 GB | ~2x | |
  | large | 1550M | ~10 GB | 1x | |
  | turbo | 809M | ~6 GB | ~8x | "not trained for translation tasks" |

  The reference implementation needs PyTorch and the ffmpeg CLI. — [openai/whisper README](https://github.com/openai/whisper)
- Turbo is "a finetuned version of a pruned Whisper large-v3": its decoder has 4 layers instead of 32, and it is "way faster, at the expense of a minor quality degradation." Licence: MIT. — [HF: whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo)

**WhisperX (m-bain)**
- Uses pyannote-audio's `speaker-diarization-community-1` with a faster-whisper (CTranslate2) ASR backend.
- Needs a Hugging Face read token, and you must accept the model's user agreement.
- Batched and file-based. The README does not mention streaming.
- Takes `--min_speakers` / `--max_speakers`.
- Runs on CPU with `--compute_type int8 --device cpu`, including on macOS.
- Word alignment needs a language-specific wav2vec2 model. Defaults cover only en/fr/de/es/it, and others come from a Hugging Face list. The README does not confirm Hindi or Tamil.
- Listed limitations: overlapping speech is handled poorly, and diarization is "far from perfect."
- The README does not document returning speaker embeddings or matching known speakers.
- Source for all of the above: [whisperX README](https://github.com/m-bain/whisperX)
- An early maintainer suggestion was to run ASR and diarization separately, then give each word to the diarization segment that contains its timestamp. That handles timing only, not identity. — [whisperX issue #9](https://github.com/m-bain/whisperX/issues/9)
- A third-party hosted WhisperX wrapper on Replicate returns 256-dimensional speaker embeddings "for voice matching." This is a wrapper feature, not part of the library. — [Replicate audioscrape/whisperx](https://replicate.com/audioscrape/whisperx/readme)

**pyannote speaker-diarization-community-1 (used by WhisperX)**
- CC-BY-4.0 licence, but gated: you must accept the conditions and use a Hugging Face token.
- After download it can load from a local clone "without internet connection."
- Runs on pyannote.audio 4.x, which is PyTorch-based ("run on CPU by default", moved to GPU with `torch.device`).
- Supports `num_speakers`, `min_speakers` and `max_speakers`, plus `exclusive_speaker_diarization`.
- The card does not mention streaming, speaker embeddings, or voiceprints.
- The hosted pyannoteAI "precision-2" model reaches 8.5% DER on VoxConverse vs 11.2% for community-1 (vendor-reported). It comes with "free credits included" and runs on pyannoteAI servers.
- Source: [HF pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1)

**whisper-diarization (MahmoudAshraf97)**
- Pipeline: Whisper ASR (credits faster-whisper), NeMo MarbleNet for VAD/segmentation, NeMo TitaNet speaker embeddings, ctc-forced-aligner for timestamps, punctuation-based realignment, and optional Demucs source separation.
- File-based CLI (`python diarize.py -a FILE`). The default model is `medium.en`.
- `diarize_parallel.py` is "experimental" and needs ">=10GB" VRAM.
- "Overlapping speakers are yet to be addressed."
- The README does not mention a Hugging Face token or persisting speakers across files.
- Source: [whisper-diarization README](https://github.com/MahmoudAshraf97/whisper-diarization)

**insanely-fast-whisper (Vaibhavs10)**
- Diarizes with pyannote (default `pyannote/speaker-diarization`) and needs `--hf-token`.
- The CLI "only works on NVIDIA GPUs & Mac" (CUDA or mps). CPU is not supported.
- Built on transformers, optimum and flash-attn (PyTorch). File-based, in 30 s chunks with batching.
- Has `--num-speakers` / `--min-speakers` / `--max-speakers`. The README says nothing about embeddings or known speakers.
- Speed claim: 150 min of audio in under 98 s on an A100 80GB.
- Source: [insanely-fast-whisper README](https://github.com/Vaibhavs10/insanely-fast-whisper)

**whisper.cpp + tinydiarize**
- whisper.cpp is a "Plain C/C++ implementation without dependencies," so no PyTorch at runtime. Supported back ends include AVX, NEON, Metal and Core ML, Vulkan, CUDA and OpenVINO, plus Silero VAD (`--vad`). — [whisper.cpp README](https://github.com/ggml-org/whisper.cpp)
- Tinydiarize is experimental. It uses a `small.en-tdrz` model and the `-tdrz` flag, and only inserts `[SPEAKER_TURN]` markers. It does not say who is speaking. — [whisper.cpp README](https://github.com/ggml-org/whisper.cpp)
- Only English `small.en` was fine-tuned, on about 100 h of AMI meetings. On 3 earnings calls the author reports speaker-turn precision 97.7 and recall 70.8. — [akashmjn/tinydiarize](https://github.com/akashmjn/tinydiarize); [HF tinydiarize-whisper.cpp](https://huggingface.co/akashmjn/tinydiarize-whisper.cpp)

**faster-whisper (SYSTRAN)**
- Has no built-in diarization. The README points to WhisperX and other community projects for that. — [faster-whisper README](https://github.com/SYSTRAN/faster-whisper)

**Persistence across sessions is a separate, hard problem**
- A Sept 2026 paper defines "persistent speaker attribution across meetings." It notes that standard metrics label anonymous speakers separately in each recording. Its own system (ThyVoice) controls when evidence creates or updates voiceprints and reached mean SI-cpWER 47.13 vs 54.75 for the next-best of 5 commercial and 2 open cascades. These are author-reported results. Data: NOTSOFAR and CHiME-6. — [arXiv 2609.39344](https://arxiv.org/abs/2609.39344)
- Community practice for "known speakers" with pyannote is to record each regular speaker alone, build reference embeddings, and match diarized clusters to them. The thread shows no finished built-in solution. — [pyannote discussion #1667](https://www.github.com/pyannote/pyannote-audio/discussions/1667)
- One example project computes a centroid embedding per diarized speaker, then matches it by cosine similarity to stored profiles (embedding + name + slug). This is custom code. — [HF diarization_utils.py example](https://huggingface.co/ADGIT/praise-ml-handler/blob/main/diarization_utils.py)
- sherpa-onnx (an ONNX-runtime toolkit) has separate "Speaker Diarization" and "Speaker Identification" sections next to its Whisper models. Its Whisper models are documented as "non-streaming." — [sherpa-onnx Whisper docs](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/whisper/index.html)

### Inferences
- **"Does Whisper identify speakers and store unique speakers?"** No. Galla will need a separate speaker-embedding model plus its own enrollment store (a voiceprint database, matched by cosine similarity with a threshold, which also opens a "new speaker" slot), whatever ASR it uses.
- **The Whisper diarization wrappers are a poor fit.** They are offline clustering pipelines over whole files. They expect several seconds of speech per speaker, give anonymous per-file labels (SPEAKER_00, …), and most need PyTorch plus a gated Hugging Face model. None meets "assign a 1 to 3 s live utterance to a known speaker within ~1 s" out of the box.
- **A PyTorch-free stack is possible.** faster-whisper or whisper.cpp for ASR, plus an ONNX speaker-embedding model (for example through sherpa-onnx's speaker-identification APIs), would avoid PyTorch at runtime. Its accuracy on 1 to 3 s Indic speech is unverified.

### Gaps
- I did not confirm whether WhisperX's current code exposes a `return_speaker_embeddings` option. The README does not document one.
- I found no benchmark of any Whisper-wrapper diarizer on 1 to 3 s utterances or on Indic kirana-style audio.
- I found no Docker image sizes for WhisperX, whisper-diarization or whisper.cpp.

## Q2. OpenAI hosted diarization: gpt-4o-transcribe-diarize and current equivalents

### Takeaway
`gpt-4o-transcribe-diarize` returns speaker labels and accepts up to 4 "known speaker" reference clips (2 to 10 s each). However, it is deprecated (shutdown 26 Feb 2027), works on files only, is not supported in Realtime sessions, and is paid (~$0.006/min, no free API tier). OpenAI's newer models (`gpt-transcribe`, `gpt-live-transcribe`) document no diarization. Independent Indic benchmarks rank GPT-4o Transcribe among the worst systems for Tamil, Kannada and Malayalam, so it is not a fit for Galla.

### Cited Findings
- **Status:** "Deprecated. Existing integrations can use it until February 26, 2027." The docs also call it a "specialized speaker-labeling model [that] isn't the recommended model for ordinary file transcription." — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- **Output:** `response_format: "diarized_json"` returns segments with `speaker`, `start` and `end`. For audio longer than 30 s, set `chunking_strategy` to `"auto"` or a VAD configuration. — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- **Known speakers:** up to four references through `known_speaker_names[]` and `known_speaker_references[]`. Each clip must be 2 to 10 s, in any supported audio format, sent as data URLs in multipart. — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- **Streaming:** only for uploaded files (`stream=true`). Speaker labels appear only on completed `transcript.text.segment` events: "deltas don't include partial speaker assignments." The docs say "It isn't supported in Realtime transcription sessions." The model "doesn't support prompts." — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- **No non-deprecated diarizing model:** the docs describe diarization only for the deprecated model. `gpt-transcribe` is the recommended file model and `gpt-live-transcribe` the recommended realtime path, and neither lists speaker features. Upload limit: 25 MB. — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- **Pricing (OpenAI pricing page):** — [OpenAI pricing](https://developers.openai.com/api/docs/pricing)

  | Model | Price |
  |---|---|
  | gpt-4o-transcribe-diarize | $2.50 / 1M input tokens, $10 / 1M output tokens (~$0.006/min estimated) |
  | gpt-transcribe | $0.0045/min |
  | gpt-live-transcribe | $0.017/min |
  | gpt-4o-transcribe | ~$0.006/min |
  | gpt-4o-mini-transcribe | ~$0.003/min |
  | whisper-1 | $0.006/min |

  The page lists no free tier for transcription.
- **Languages:** the docs page does not name Tamil or Hindi. It accepts ISO 639-1/639-3 codes and rejects unsupported ones. — [OpenAI speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text)
- **Indic accuracy, Voice of India benchmark** (IIT Madras + Josh Talks; unscripted telephone speech; OIWER): GPT-4o Transcribe scored Tamil 64.2, Telugu 69.3, Kannada 84.2, Malayalam 97, Hindi 33.9. — [arXiv 2604.19151](https://arxiv.org/html/2604.19151v2)
- **Indic accuracy, Vimarsha:** GPT-4o Transcribe was "competitive on COF (35.8) but near-failure on IW (89.0)," with language WERs "reaching 167.2 on Assamese and 154.4 on Kannada." — [arXiv 2609.24199](https://arxiv.org/abs/2609.24199)
- **Indic accuracy, Indic DiarBench** (vendor-authored by Sarvam): GPT-4o scored DER 36.2 and cpWER 83.1. — [arXiv 2607.23808](https://arxiv.org/html/2607.23808)

### Inferences
- The 4-reference "known speakers" feature is close to what Galla wants: enroll the shopkeeper plus regular customers. In practice it fails on four counts: file-only (no realtime), paid, deprecated within ~3 months, and weak on Tamil and other South Indian languages.

### Gaps
- I found no official per-language WER for `gpt-4o-transcribe-diarize` on Tamil or Hindi, and no documented diarization in `gpt-transcribe` or `gpt-live-transcribe`.

## Q3. Whisper (and IndicWhisper) accuracy on Tamil, Hindi and code-mixed speech; known failure modes

### Takeaway
Original Whisper is usable on clean, read Hindi and Tamil (large-v2 FLEURS WER: Hindi 21.5, Tamil 17.5). It is essentially broken on Telugu and Malayalam (around 100% WER). On spontaneous or real-world Indic audio, third-party numbers for large-v3 and turbo are much worse (Tamil 48 to 85% WER depending on dataset), and turbo shows script drift (romanising). AI4Bharat's IndicWhisper (Vistaar) cuts WER substantially (Hindi ~10 to 15, Tamil ~24 to 29), but it is one checkpoint per language. Whisper also hallucinates on silence and pauses, has weak language ID, and the best models degrade sharply on clips under 4 s. All of this hurts Galla's 1 to 3 s code-mixed clips.

### Cited Findings
**Original Whisper paper (FLEURS = read speech; WER %)** — [Whisper paper, Tables 11 and 13 (arXiv 2212.04356)](https://ar5iv.labs.arxiv.org/html/2212.04356)

| Language | tiny | base | small | medium | large | large-v2 |
|---|---|---|---|---|---|---|
| Hindi (FLEURS) | 102.3 | 101.1 | 38.4 | 26.8 | 26.9 | **21.5** |
| Tamil (FLEURS) | 99.9 | 58.7 | 35.2 | 23.1 | 20.6 | **17.5** |
| Telugu (FLEURS) | 105.1 | 105.2 | 98.2 | 82.8 | 100.6 | 99.0 |
| Kannada (FLEURS) | 100.7 | 107.2 | 100.4 | 77.7 | 69.8 | 37.0 |
| Malayalam (FLEURS) | 101.5 | 107.4 | 100.9 | 101.1 | 101.4 | 100.7 |
| Hindi (CV9) | 108.3 | 106.5 | 43.6 | 31.5 | 25.0 | 21.9 |
| Tamil (CV9) | 105.7 | 49.5 | 28.7 | 19.6 | 17.6 | 16.1 |

**Whisper paper: limitations and language ID** — [Whisper paper](https://ar5iv.labs.arxiv.org/html/2212.04356)
- Limitations named: "complete hallucination where the model will output a transcript entirely unrelated to the actual audio," "getting stuck in repeat loops," and "not transcribing the first or last few words of an audio segment."
- Zero-shot language ID on FLEURS reaches 64.5% accuracy (80.3% on the 82 overlapping languages).

**large-v3 and turbo**
- The official README shows large-v3 per-language WER/CER (Common Voice 15 and FLEURS) only as an image without numbers, and notes that "Whisper's performance varies widely depending on the language." — [openai/whisper README](https://github.com/openai/whisper)
- The model card warns of hallucination ("texts that are not actually spoken"), repetition, uneven accuracy on lower-resource languages and accents, and a 30-second receptive field. — [HF whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo)

**Independent and third-party Whisper numbers on Indic audio**
- **Sthānika "What It Actually Said"** (independent, 24 Sep 2026; IndicVoices valid split; 357k+ utterances): Whisper Large-v3-Turbo scored 138.38% micro WER and 102.38% CER, tagged "script drift." It romanised Assamese on 52.7% of utterances. The report gives no per-language Whisper figures for Hindi or Tamil. — [Sthānika report](https://sthanika.ai/research/what-it-actually-said)
- **lemuralabs/tamil-asr-qwen3 model card** (third-party, self-reported; 586 FLEURS-Tamil clips, same normalizer for all models): Whisper-large-v3 48.58% WER vs IndicConformer-600M 25.49%. — [lemuralabs/tamil-asr-qwen3 model card](https://friendli.ai/models/lemuralabs/tamil-asr-qwen3)
- **Dolphin paper:** Whisper large-v3 scored Tamil 85.6% and Hindi 45.4% WER on a Dataocean AI test set, and Tamil 53.1% on CommonVoice17. — [Dolphin, arXiv 2503.20212](https://arxiv.org/pdf/2503.20212)
- **ElevenLabs Tamil page** (vendor-reported, competitor's claim): Whisper Large v3 at 26.0% WER on FLEURS Tamil. — [ElevenLabs Tamil STT page](https://elevenlabs.io/speech-to-text/tamil)
- **Vividh-ASR (Adalat AI):** base Whisper zero-shot WER "routinely exceeds 100% for Malayalam and sometimes for Hindi." — [HF blog: Vividh-ASR](https://huggingface.co/blog/adalat-ai/vividh-benchmark)

**Code-switching (Hinglish)**
- On CoSHE-500 (conversational Hindi-English), stock whisper-large-v3 scored 29.74 WER vs 13.67 for Trelis's Hinglish fine-tune (model-card claim). The card sets Hindi (`hi`) explicitly. — [Trelis/whisper-hinglish-preview](https://huggingface.co/Trelis/whisper-hinglish-preview)
- A commercial blog (weak source) reports that large-v3 gives all-Devanagari output on Hinglish, with English words transliterated. It says there is no official flag for mixed-script output and recommends always setting `language=hi` to avoid Urdu (Nastaliq) output. — [convertaudiototext blog](https://convertaudiototext.com/blog/hindi-transcription-code-switching)

**Hallucination**
- "Careless Whisper" (FAccT '24) found about 1% of Whisper API transcriptions (1.4% of segments in spring 2023 tests) contained invented sentences, appearing during non-vocal periods. Nearly 40% of these were judged harmful. — [arXiv 2402.08021](https://arxiv.org/abs/2402.08021)

**Short utterances hurt every model**
- Vimarsha: "top-performing models (I-Conf, Saaras, Sarvam Audio) degrade sharply for short utterances (<4s) and recover to stable OIWER (~17–20%) beyond 8s." Reading Fig. 4a by eye, the top-3 mean at 0 to 2 s is roughly 55 to 60%; this is approximate. Azure STT was the exception, rising with duration (42% at 0 to 2 s vs 73.5% at 25 s+). — [Vimarsha, arXiv 2609.24199](https://arxiv.org/abs/2609.24199)

**IndicWhisper (AI4Bharat Vistaar)** — [AI4Bharat/vistaar](https://github.com/AI4Bharat/vistaar)
- Whisper fine-tuned on Vistaar data, MIT licence.
- 12 per-language checkpoints: bn, gu, hi, kn, ml, mr, or, pa, sa, ta, te, ur.
- Runs through HF transformers with `forced_decoder_ids` set per language.
- Reports the lowest WER on 39 of 59 benchmarks; overall average 24.6.
- IndicWhisper WER (%):

  | Benchmark | Hindi | Tamil | Telugu | Kannada | Malayalam |
  |---|---|---|---|---|---|
  | Kathbath | 10.3 | 24.2 | 25.0 | 19.3 | 34.8 |
  | Kathbath-Hard | 12.0 | 27.5 | 27.8 | 22.2 | 38.4 |
  | FLEURS | 15.0 or 11.4* | 25.2 | 25.4 | 18.6 | 22.6 |
  | CommonVoice | 11.4 or 15.0* | 29.2 | – | – | 44.5 |
  | MUCS | 12.0 | 28.3 | 32.1 | – | – |
  | Gramvaani | 26.8 | – | – | – | – |

  *The README's two tables swap the Hindi FLEURS and CommonVoice values.
- Hindi average across benchmarks: IndicWhisper 13.6, Nvidia-large 18.6, Azure 20.0, IndicWav2vec 21.0, Google STT 23.9.
- faster-whisper's `ct2-transformers-converter` can convert any Transformers-compatible Whisper model, including fine-tunes, to CTranslate2. — [faster-whisper README](https://github.com/SYSTRAN/faster-whisper)

### Inferences
- **FLEURS and CommonVoice overstate real-world performance.** They are read speech. Kirana counter speech is spontaneous, noisy, short and code-mixed, closer to the Vimarsha in-the-wild (IW) split, Voice of India, and IndicVoices, where Whisper does far worse or is not even competitive.
- **Short clips plus auto-detect is risky.** Language ID is weak even on long audio, so 1 to 3 s code-mixed clips will often be misidentified. Forcing a language is risky when a customer switches between Tamil and Hindi. IndicWhisper's one-model-per-language design makes this worse: you must choose the Tamil or Hindi checkpoint before decoding.
- **Hallucination risk on silence.** Whisper's hallucination on silent stretches matters for an always-on counter mic. A VAD gate (Silero VAD, available in faster-whisper and whisper.cpp) is effectively mandatory.
- **IndicWhisper without PyTorch is plausible but untested.** Converting the checkpoints to CTranslate2 should allow running them on faster-whisper without PyTorch. I found no report of anyone doing this for Vistaar checkpoints.

### Gaps
- I found no official numeric per-language WER for large-v3 or turbo on Hindi or Tamil; the README gives an image only.
- I found no independent benchmark of Whisper (any size) specifically on Tamil-English or Tamil-Hindi code-mixed speech, or on 1 to 3 s clips.
- I could not determine whether IndicWhisper was benchmarked on IndicVoices or Vimarsha. Neither Sthānika nor Vimarsha includes it.

## Q4. Free ways to run Whisper: Groq free tier and local CPU (faster-whisper, whisper.cpp, sherpa-onnx)

### Takeaway
Groq hosts whisper-large-v3 and large-v3-turbo very fast. The published limits are 20 requests/min, 2,000/day, 7,200 audio-seconds/hour and 28,800/day. Official labelling of whether these are free-tier limits is ambiguous, and every request is billed as at least 10 s. Groq offers no diarization. Locally, faster-whisper (CTranslate2) and whisper.cpp both run on CPU without PyTorch at runtime. Only tiny, base or small are realistically near a ~1 s budget for a 2 s clip on a laptop CPU, because Whisper's fixed 30 s input window makes even short clips cost a full encoder pass. Medium and large on CPU will typically blow the budget.

### Cited Findings
**Groq** — [Groq speech-to-text docs](https://console.groq.com/docs/speech-to-text)
- Hosts `whisper-large-v3` ($0.111/hour, speed factor 189, Groq-stated WER 10.3%) and `whisper-large-v3-turbo` ($0.04/hour, speed factor 216, WER 12%).
- "10 seconds. If you submit a request less than this, you will still be billed for 10 seconds."
- Max file size: 25 MB on the free tier, 100 MB on the dev tier.
- The docs do not mention speaker diarization or labels.

**Groq limits (conflicting labels)**
- The official rate-limits page lists, for both Whisper models, 20 RPM, 2K RPD, 7.2K ASH (audio-seconds/hour) and 28.8K ASD (audio-seconds/day), but labels the table "base limits for the Developer plan." — [Groq rate limits](https://console.groq.com/docs/rate-limits)
- Third-party write-ups report the same 20 RPM / 2,000 RPD / 7,200 ASH / 28,800 ASD as the Free plan limits. — [dev.to comparison](https://dev.to/build996/free-whisper-api-groq-deepgram-assemblyai-compared-562m); [developersdigest Groq limits](https://www.developersdigest.tech/rate-limits/groq)

**faster-whisper** — [faster-whisper README](https://github.com/SYSTRAN/faster-whisper)
- A reimplementation on CTranslate2. PyAV bundles FFmpeg, so no system ffmpeg is needed.
- PyTorch is referenced only for the model-conversion script, not for transcription.
- Built-in Silero VAD (`vad_filter=True`).
- Supports `large-v3`, `turbo` and `distil-large-v3`.

**faster-whisper CPU benchmark** (13 min audio, small model, Intel i7-12700K, 8 threads, beam 5) — [faster-whisper README](https://github.com/SYSTRAN/faster-whisper)

| Implementation | Precision | Time | RAM |
|---|---|---|---|
| openai/whisper | fp32 | 6m58s | 2335 MB |
| whisper.cpp | fp32 | 2m05s | 1049 MB |
| faster-whisper | fp32 | 2m37s | 2257 MB |
| faster-whisper | int8 | 1m42s | 1477 MB |
| faster-whisper (batch 8) | int8 | 51s | 3608 MB |

**Other CPU speed figures**
- A 2026 offline dictation-system paper reports faster-whisper int8 on CPU: small.en RTF 0.520, and tiny.en about 6.5× real time. — [YazSes, arXiv 2607.28878](https://arxiv.org/pdf/2607.28878)
- A third-party ONNX export card reports int8 RTF of about 0.19 to 0.24 for Whisper large-v3-turbo on an Apple M5 Pro on FLEURS clips, and notes that only the first 30 s of longer clips is processed (sherpa-onnx). — [soniqo/Whisper-Large-v3-Turbo-ONNX](https://huggingface.co/soniqo/Whisper-Large-v3-Turbo-ONNX)

**30 s receptive field**
- "Whisper has a receptive field of 30-seconds." — [HF whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo)
- The reference README's Python example pads or trims input "to fit 30 seconds" (`whisper.pad_or_trim`). — [openai/whisper README](https://github.com/openai/whisper)

**whisper.cpp** — [whisper.cpp README](https://github.com/ggml-org/whisper.cpp)
- Memory and disk per model:

  | Model | Disk | Memory |
  |---|---|---|
  | tiny | 75 MiB | ~273 MB |
  | base | 142 MiB | ~388 MB |
  | small | 466 MiB | ~852 MB |
  | medium | 1.5 GiB | ~2.1 GB |
  | large | 2.9 GiB | ~3.9 GB |

- Supports integer quantisation (e.g., Q5_0).
- The `whisper-stream` example samples audio every 0.5 s (`--step 500 --length 5000`).
- Docker images: `main`, `main-cuda`, `main-musa`, `main-vulkan`. Sizes are not given.
- On Apple Silicon, the Core ML encoder on the Neural Engine is ">x3 faster" than CPU-only.

**sherpa-onnx**
- Ships Whisper ONNX exports (pages exist for tiny.en and large-v3, with "Run with CPU (int8)" sections). Whisper is documented as non-streaming in sherpa-onnx.
- Bindings: Python, C, Java, Swift, Go, Rust, Android, iOS, WebAssembly and others. Uses ONNX Runtime rather than PyTorch.
- Source: [sherpa-onnx Whisper docs](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/whisper/index.html)

### Inferences
- **Groq limits for one shop.** 20 RPM averages one utterance every 3 s. A busy counter with 1 to 3 s turns from several people could hit this at peak. 2,000 requests/day is probably enough for one shop.
- **Groq's 10 s minimum.** If the 10 s minimum also counts against the audio-seconds quota (not confirmed), 7,200 ASH would allow only ~720 short clips/hour. Groq also gives no speakers, so a local speaker model is still needed, and network round-trip from India adds latency (not measured here).
- **Local CPU latency is an estimate, not a measurement.** From the faster-whisper CPU table, small int8 processed 13 min (~26 thirty-second windows) in 102 s, about 3.9 s per window with beam 5 on 8 threads. A 2 s clip still pays the full 30 s encoder cost but decodes far fewer tokens. Greedy decoding (beam 1) plus int8 small is plausibly around 0.5 to 1.5 s on a modern laptop; tiny or base would be faster. Medium (about 3× small's parameters) and large (about 6×) on CPU likely take several seconds per clip. Benchmark on the target laptop before committing.
- **Small is the least accurate of the usable sizes.** Small is where Whisper's Hindi and Tamil accuracy is worst among the usable sizes (FLEURS large-v2 era: Hindi 38.4, Tamil 35.2 WER for small), so the CPU-latency-feasible Whisper models are also the least accurate on Indic.
- **Neither ASR option solves diarization.** Groq and local Whisper both still need a separate on-device speaker-embedding step for Galla.

### Gaps
- I found no reliable, reproducible CPU latency for a 2 s clip with small, medium or large-v3 under faster-whisper or whisper.cpp. The numbers above are derived or estimated.
- I found no Docker image sizes for faster-whisper, whisper.cpp or sherpa-onnx.
- I could not confirm from Groq's official page whether 20 RPM / 28.8K ASD is the Free plan or the paid Developer base. I also could not confirm whether the 10 s minimum counts toward ASH/ASD on the free plan.

## Q5. ElevenLabs Scribe vs Sarvam vs Deepgram vs Whisper on South Indian languages: independent vs vendor evidence

### Takeaway
ElevenLabs' own docs place Scribe v2 at ≤10% WER for Hindi, Tamil and Telugu and ≤5% for Kannada and Malayalam, measured on clean benchmarks. Independent and academic benchmarks on real, conversational Indian audio tell a different story. Scribe v2 is mid-pack: well ahead of Deepgram, GPT-4o and Whisper, but clearly behind Sarvam and Gemini 3 Pro, and roughly level with the open-source IndicConformer, with its largest gap on Tamil and Malayalam. The teammates' report that Scribe misses words in South Indian languages is consistent with this evidence. The short-utterance and noise effects documented in Vimarsha also hurt every model on 1 to 3 s counter clips.

### Cited Findings
**Vendor-reported: ElevenLabs**
- Scribe v2 accuracy tiers: Hindi, Tamil and Telugu "High Accuracy (>5% to ≤10% WER)"; Kannada and Malayalam "Excellent (≤5% WER)". — [ElevenLabs STT docs](https://elevenlabs.io/docs/capabilities/speech-to-text)
- Current models are Scribe v3, Scribe v3 Live and Scribe v2 / v2 Realtime. Batch diarization handles up to 32 speakers, and Scribe v3 Live supports realtime `diarize=true` with draft speaker labels in partial transcripts. — [ElevenLabs STT docs](https://elevenlabs.io/docs/capabilities/speech-to-text)
- `infer_speaker_names` names speakers from conversation context. A `use_speaker_library` parameter is mentioned without details, and the page does not describe voice enrollment. — [ElevenLabs STT docs](https://elevenlabs.io/docs/capabilities/speech-to-text)
- Tamil page: the hero says 3.1% WER on FLEURS and 5.5% on Common Voice, while the table lists Scribe v1 at 5.9% on FLEURS (the page itself is inconsistent). It lists Gemini Flash 2 at 8.2%, Whisper Large v3 at 26.0% and Deepgram Nova 2 at 100.0%. Pricing: "$0.40 per hour," with "Start transcribing Tamil free." — [ElevenLabs Tamil page](https://elevenlabs.io/speech-to-text/tamil)
- A competitor's self-published comparison claims Soniox beats ElevenLabs on Tamil. — [Soniox vs ElevenLabs (Tamil)](https://soniox.com/compare-stt/soniox-vs-elevenlabs/tamil)

**Voice of India** (arXiv 2604.19151v2, revised 24 May 2026; IIT Madras + Josh Talks; closed benchmark of unscripted telephone conversations; 15 languages, 536 h, 36,691 speakers; OIWER %). No Sarvam authors, so this is the most independent source covering Scribe. — [Voice of India](https://arxiv.org/html/2604.19151v2)

| System | Tamil | Telugu | Kannada* | Malayalam | Hindi |
|---|---|---|---|---|---|
| Sarvam Audio | 14.2 | 18.2 | 16.3 | 18.9 | 5.0 |
| Saarika 2.5 (Sarvam) | 14.9 | 18.9 | 16.4 | 18.9 | 6.2 |
| Gemini 3 Pro | 15.7 | 21.9 | 19.9 | 21.7 | 6.0 |
| IndicConformer (open) | 19.9 | 23.7 | 21.4 | 26.0 | 8.2 |
| Gemini 3 Flash | 19.9 | 27.9 | 22.2 | 27.1 | 8.3 |
| **ElevenLabs Scribe v2** | **20.4** | **23.0** | **19.2** | **23.0** | **7.7** |
| AssemblyAI Universal | 57.4 | 105 | 89 | 107.5 | 19.3 |
| GPT-4o Transcribe | 64.2 | 69.3 | 84.2 | 97 | 33.9 |
| Deepgram Nova 3 | 67.8 | 43.1 | 53.7 | – | 13.0 |

*The paper's column is labelled "ka"; assumed Kannada. Whisper and Saaras v3 were not evaluated.

**Vimarsha** (arXiv 2609.24199, 21 Sep 2026; IIT Madras + Sarvam AI co-authors, so partly vendor-authored) — [Vimarsha](https://arxiv.org/abs/2609.24199)
- Benchmark: 100 h across 22 languages. The controlled on-field (COF) split is 43.3 h from 5,099 speakers in 356 districts, including conversational 8 kHz telephony; the in-the-wild (IW) split is 56.1 h. Scored with lattice OIWER.
- Systems: IndicConformer, Saaras, Sarvam Audio, AWS, Azure, AssemblyAI, ElevenLabs Scribe v2 (14 languages), GPT-4o Transcribe, Deepgram Nova-3 (6 languages) and Gemini 3 Pro.
- "I-Conf leads on both splits." The best systems rise "from approximately 10–15% to 27–34% average WER" moving from COF to IW.
- AWS Transcribe went from 12.2 to 36.8. "Sarvam Audio and Saaras hold their positions more stably."
- District-level WER is highest in northern Karnataka (Koppal 54.9, Gadag 52.2) and Kerala (Kollam 46.7, Kottayam 45.3).
- Scribe's numeric scores appear only in a figure (Fig. 2), with no text values.

**Indic DiarBench** (arXiv 2607.23808, 26 Jul 2026; authored by Sarvam AI + AI4Bharat, so vendor-authored and Sarvam is an evaluated system) — [Indic DiarBench](https://arxiv.org/html/2607.23808)
- Data: about 108 h of multi-speaker audio in 22 languages, 2 to 9 speakers, 12.8% overlap.
- Overall results:

  | System | DER | cpWER |
  |---|---|---|
  | Sarvam | 16.0 | 38.8 |
  | AWS | 23.5 | 43.7 |
  | Deepgram Nova-3 | 32.0 | 63.2 |
  | Azure | 34.8 | 60.8 |
  | ElevenLabs Scribe | 35.0 | 58.3 |
  | GPT-4o | 36.2 | 83.1 |
  | AssemblyAI | 40.5 | 88.6 |
  | Gemini 3 Pro | 74.0 | 58.9 |

- Approximate per-language cpWER read from the heatmap (verify against the PDF):

  | System | Tamil | Telugu | Kannada | Malayalam | Hindi |
  |---|---|---|---|---|---|
  | ElevenLabs Scribe | 70 | 67 | 70 | 67 | 44 |
  | Sarvam | 48 | 51 | 51 | 38 | 31 |
  | Deepgram | 90 | 63 | 79 | unsupported | 49 |

**Sthānika** (independent, 24 Sep 2026; IndicVoices valid split; does not include ElevenLabs or IndicWhisper) — [Sthānika report](https://sthanika.ai/research/what-it-actually-said)

| System | Tamil WER | Hindi WER | Overall |
|---|---|---|---|
| IndicConformer (open-weight) | 30.8 | 14.4 | 22.02% micro WER |
| Sarvam saaras:v4 | 32.10% (CER 9.97%) | 14.68% (CER 7.43%) | 22.85% micro over 6 added languages |
| Deepgram nova-3 | 35.02% | 25.60% | — |
| Soniox stt-async-v5 | 49.91% | 19.42% | — |
| Whisper Large-v3-Turbo | — | — | 138.38% ("script drift") |

- Other open-weight per-language WER: IndicConformer Telugu 26.3, Kannada 35.1, Malayalam 36.2. Sarvam saaras:v4: Telugu 25.16, Kannada 33.29. Deepgram does not support Malayalam.

**Sarvam (vendor-reported)** — [Sarvam blog: Saaras V3](https://www.sarvam.ai/blogs/asr)
- Saaras V3 (11 Feb 2026) reports "~19% WER" on IndicVoices (vs ~22% for v2.5) and 19.31% on the 10 most popular IndicVoices languages.
- Claims native streaming, real-time and batch diarization "with stable speaker attribution across turns," and mid-sentence code-mixing support.
- No STT free credits are stated on that page.

### Inferences
- **Scribe vs Sarvam.** On the most independent dataset covering Scribe (Voice of India), Scribe v2's Tamil OIWER (20.4) is about 44% relatively worse than Sarvam Audio (14.2) and about 30% worse than Gemini 3 Pro (15.7). On Hindi the gap is smaller (7.7 vs 5.0). The vendor-authored DiarBench shows a larger gap on multi-speaker conversational audio (Tamil cpWER ~70 vs ~48). Together these support the teammates' observation, while showing Scribe is far from the worst option.
- **Whisper is not a fix.** On real Indic audio, Whisper (any size) is consistently worse than Scribe, Sarvam and IndicConformer. Swapping ElevenLabs for Whisper would most likely make South Indian accuracy worse, not better.
- **Best free accuracy candidate.** The best-documented free and open option for Tamil/Hindi accuracy is AI4Bharat IndicConformer. It leads or ties in Sthānika and Vimarsha and is close to Scribe in Voice of India. Its runtime requirements (NeMo/PyTorch vs ONNX) were outside this note's scope and need checking. Note that IndicVoices-based scores may favour AI4Bharat models trained on related data.
- **Sarvam's free tier.** Sarvam is the strongest commercial option in all three Indic benchmarks, but two of those three have Sarvam co-authors. Whether a free tier or credits can cover Galla must be confirmed separately.

### Gaps
- No benchmark evaluates ElevenLabs Scribe v3 or v3 Live; all Scribe numbers are v1 or v2.
- Vimarsha's per-model and per-language numbers for Scribe exist only in a figure. The HF data release was not found, and the GitHub repo holds only evaluation code.
- No benchmark evaluates any system on 1 to 3 s kirana-style code-mixed Tamil-Hindi-English utterances. Vimarsha's duration analysis is the closest evidence, and it shows all top models degrade sharply below 4 s.
- I found no credible public user reports (forums, GitHub issues) quantifying Scribe's Tamil, Telugu, Kannada or Malayalam failures beyond the benchmarks above.
- Saaras v3 and v4 per-language numbers come only from Sthānika (v4 Tamil and Hindi). The Sarvam blog gives no per-language WER.
