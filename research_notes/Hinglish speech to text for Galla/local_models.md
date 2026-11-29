# Local (self-hosted, CPU-only, Docker) Hindi + English / Hinglish speech recognition options for Galla

Context for the report writer: Galla runs in a `python:3.11-slim` Docker container. The container is CPU-only; the host is an Apple-silicon Mac, so it runs as a Linux arm64 VM with no Apple GPU. The app already ships sherpa-onnx (Silero VAD + CAM++). Each VAD-cut line is 0.5–10 s of 16 kHz mono and is transcribed separately. The target is under 1 s for a 2–3 s clip. The scope is Hindi + English only; Tamil is ignored.

This note updates rather than repeats two earlier notes:
- `research_notes/Speaker voiceprint tool for Galla/whisper_and_indic_asr.md`, which covers the Whisper paper WER tables, the IndicWhisper/Vistaar tables, the faster-whisper CPU table, whisper.cpp model sizes, Careless Whisper, and the Voice of India / Sthānika / Vimarsha headline numbers.
- `research_notes/Live transcription API with diarization/indic_streaming_accuracy.md`, which covers the Vaani table.

Research is current to 28 Nov 2026.

How to read the source labels:
- **Model-card** means the model's own authors measured it.
- **Competitor-run** means another model's authors measured it.
- **Independent** means a paper or benchmark with no stake in the model.
- Most numbers below are small-sample, author-run tests. Datasets are not comparable across rows.
- **OIWER** (Voice of India, Monsoon) accepts spelling variants. It is lower than plain WER for the same output.

## Q1. Hindi and Hinglish accuracy of local models (WER/CER, datasets, independent vs model-card)

### Takeaway
On Hindi, AI4Bharat IndicConformer is the most accurate local model you can download today with an independent track record.
- 600M multilingual: Vaani 13.1–20.0 WER, Voice of India 8.2 OIWER, IndicVoices 14.4 WER.
- 120M Hindi-only: FLEURS 11.3 WER (competitor-run) and 13.4 (fp32, 25 utterances).

Two newer models claim to beat it:
- **Indic-Transcribe** (Bodhan AI + AI4Bharat, Sep 2026, 1.2B): Voice of India Hindi OIWER 3.5 (model-card). It is a 4.6 GB PyTorch model.
- **Koyal-hi-120M** (Adalat AI, ~Sep 2026): Monsoon 11.6 / FLEURS 9.6, competitor-run.

On genuine Hinglish (MUCS Hindi-English) every local model is weak: 35–80% WER against Latin-script English references. The tiny Udgam Labs **Shruti** (55M) scores best there (35.2), largely because it writes English words in Latin script.

Whisper families trail:
- Stock large-v3 is ~29–33% WER on Hindi and ~80% on MUCS Hinglish.
- Whisper-small is unusable on spontaneous Hindi (Monsoon 128% WER).
- The Oriserve Hinglish fine-tunes cut stock Whisper's error by roughly half, but still sit at 29–61% on their own Romanised references.

The other open models are clearly behind IndicConformer on Hindi:
- Meta Omnilingual ASR is ~32% WER on FLEURS Hindi.
- Vosk small is ~18–36%, depending on dataset.

### Cited Findings
**AI4Bharat IndicConformer 600M multilingual (`ai4bharat/indic-conformer-600m-multilingual`)**
- 600M parameters, "Multilingual Conformer-based Hybrid CTC + RNNT ASR model," covering 22 Indian languages.
- The card lists one result: Hindi WER 13.2 on ARTPARK-IISc/Vaani-Benchmark-V1.0.
- The card now says "Indic-Transcribe" (25 languages) has better quality and is recommended over IndicConformer.
- Source: [HF model card](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual)

Independent results:

| Benchmark | Hindi result | Comparison | Source |
|---|---|---|---|
| Vaani (spontaneous Hindi, mean clip 7.8 s) | 20.0 / 16.8 / 13.1 WER (Approaches 1/2/3) | Sarvam Saaras v3 19.5/16.4/13.1; Gemini-3.1-Pro 19.0/15.6/12.3; Whisper-large-v3 32.8/30.0/26.4 | [Vaani, arXiv 2606.21408v2](https://arxiv.org/html/2606.21408v2) |
| Voice of India (unscripted telephone speech) | 8.2 OIWER | Sarvam Audio 5.0, Scribe v2 7.7 | [Voice of India, arXiv 2604.19151](https://arxiv.org/html/2604.19151v2) |
| Sthānika (IndicVoices) | 14.4 WER | Sarvam saaras:v4 14.68 | [Sthānika report](https://sthanika.ai/research/what-it-actually-said) |

**Conflict on Voice of India.** The Indic-Transcribe card quotes IndicConformer at **6.5** OIWER on Voice of India Hindi, not 8.2. The scoring version or lattice may differ. — [bodhan-ai/indic-transcribe-core](https://huggingface.co/bodhan-ai/indic-transcribe-core) vs [Voice of India](https://arxiv.org/html/2604.19151v2)

**Same 600M model, community sherpa-onnx int8 export** (synthetic TTS medical dialogues, ~470 clips per language, VAD-split turns):
- Hindi WER 16.0%.
- The author warns the audio is synthetic (Svara TTS), not real recordings.
- Source: [Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8](https://huggingface.co/Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8)

**IndicConformer Hindi-only (`ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large`)**
- Conformer-Large, 120M parameters, hybrid CTC-RNNT decoder, 17 conformer blocks with model dimension 512.
- Gated: you must agree to share your contact information.
- Source: [HF card (search extract)](https://huggingface.co/ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large)

Community sherpa-onnx CTC export ([ngiftsun/indicconformer-hi-int8-sherpa](https://huggingface.co/ngiftsun/indicconformer-hi-int8-sherpa)), model-card numbers:
- **FLEURS hi dev, 25 utterances:** fp32 13.4% WER / 5.7% CER; int8 14.2% / 6.8%; int8-matmul 12.7% WER.
- **Synthetic pink noise:** 20.1% WER at 10 dB, 24.6% at 5 dB.
- **Hinglish, MUCS 2021 Hindi-English test (OpenSLR 104), 200 utterances of 4.5 s or less:** int8-matmul gets 61.0% of Hindi words correct and catches 79.6% of English words. fp32 gets 61.6% / 81.0%. Full int8 gets 57.3% / 74.5%.
- **Same harness, FLEURS WER/CER for other models:** Vosk small hi 0.22 24.4% / 14.9%; Omnilingual ASR 300M CTC int8 32.4% / 15.2%; Dolphin small CTC int8 33.9% / 22.0%.

**Competitor-run table from Udgam Labs' Shruti card** (author harness, measured 18–19 Oct 2026; WER %) — [udgamlabs/Shruti](https://huggingface.co/udgamlabs/shruti)

| Model | Size | Monsoon Hindi | FLEURS Hindi | Lahaja | MUCS Hinglish |
|---|---|---|---|---|---|
| Shruti (55M) | 29.5 MB | 20.46 | 19.92 | 26.28 | **35.21** |
| Koyal-hi-120M | 481 MB | **11.64** | **9.56** | 18.70 | 57.51 |
| IndicConformer Hindi (fp32) | 482 MB | 15.31 | 11.31 | **13.18** | 64.48 |
| Vosk small Hindi + Indian English | 139 MB | 35.75 | 18.07 | 26.60 | 61.14 |
| Whisper large-v3 (fp16) | 3,087 MB | 33.29 | 28.88 | 31.19 | 79.94 |
| Whisper-small | 971 MB | 128.25 | 59.42 | 117.5 | – |

- On English, Whisper large-v3 is far better than Shruti: Svarah 7.39 vs 22.47, LibriSpeech 2.25 vs 5.95. — [udgamlabs/Shruti](https://huggingface.co/udgamlabs/shruti)

**Koyal (Adalat AI)**
- Announced 29 Sep (2026) as open ASR models "in partnership with NVIDIA Nemotron 3.5 ASR."
- Four 120M monolingual models (Hindi, Kannada, Malayalam, Telugu) plus a 600M multilingual streaming model.
- This comes from a news-aggregator extract; I did not find the model card. — [digg.com summary](https://digg.com/ai/xqqtaqux)

**Indic-Transcribe-core (Bodhan AI + AI4Bharat, "5 Sep 2026 release")**
- Built on nvidia/canary-1b-v2, 1.2B parameters, 25 languages including Hindi and Indian English.
- Voice of India Hindi OIWER 3.5, vs Saaras V3 3.8, IndicConformer 6.5 and Gemini 3 Pro 9.3. Average 8.7 across languages.
- These are model-card figures from AI4Bharat co-authors, the same lab that co-built the benchmark lattice.
- Source: [bodhan-ai/indic-transcribe-core](https://huggingface.co/bodhan-ai/indic-transcribe-core)

Business Today (18 Aug 2026) describes it as covering 26 languages plus English, built by Mitesh Khapra (IIT Madras) with AI4Bharat and Bodhan AI. — [Business Today](https://www.businesstoday.in/technology/artificial-intelligence/story/from-hindi-to-regional-accents-this-new-ai-model-is-built-to-understand-26-indian-languages-549708-2026-08-18)

**Whisper Hinglish fine-tunes (Oriserve, Apache-2.0)**

WER against Romanised (Hinglish) references; model-card numbers, scored "for Hinglish text":

| Model | Base | FLEURS | Common Voice | IndicVoices |
|---|---|---|---|---|
| Large V3 (stock) | – | 50.84 | 61.94 | 82.56 |
| **Prime** | whisper-large-v3 | **28.68** | **32.43** | 60.82 |
| **Apex** | turbo (0.8B) | 29.79 | 35.96 | **47.64** |
| **Swift** | whisper-base | 35.09 | 38.65 | 65.21 |

- Whisper Base (stock) scores 104.28 FLEURS, 106.79 CV and 110.84 IndicVoices on the same references.
- Sources: [Apex card](https://huggingface.co/Oriserve/Whisper-Hindi2Hinglish-Apex); [Prime / Swift search extract](https://huggingface.co/Oriserve/Whisper-Hindi2Hinglish-Swift)

**Trelis Hinglish fine-tune**
- CoSHE-500 (conversational Hindi-English): 13.67 WER vs 29.74 for stock whisper-large-v3 (model card).
- Already covered in the earlier note. — [Trelis/whisper-hinglish-preview](https://huggingface.co/Trelis/whisper-hinglish-preview)

**IndicWhisper (Vistaar, MIT)**
- Hindi WER: Kathbath 10.3, Kathbath-Hard 12.0, FLEURS 15.0/11.4, MUCS 12.0, Gramvaani 26.8. Hindi average 13.6.
- These are model-card numbers from 2023-era work; see the earlier note. — [AI4Bharat/vistaar](https://github.com/AI4Bharat/vistaar)

**Whisper (stock)**
- Vaani: large-v3 32.8 / 30.0 / 26.4 WER. — [Vaani](https://arxiv.org/html/2606.21408v2)
- Whisper paper, FLEURS Hindi: small 38.4, medium 26.8, large-v2 21.5. Old (2022). — [Whisper paper](https://ar5iv.labs.arxiv.org/html/2212.04356)

**Meta Omnilingual ASR**
- Vaani: OmniASR_LLM_1B 32.2 / 29.3 / 25.6 WER. — [Vaani](https://arxiv.org/html/2606.21408v2)
- Same harness as above, FLEURS Hindi: 300M CTC int8 32.4% WER. — [ngiftsun card](https://huggingface.co/ngiftsun/indicconformer-hi-int8-sherpa)
- The family's headline claim is CER below 10 for 78% of 1,600+ languages (7B LLM model). No Hindi-specific number was found on Meta's pages. — [Meta AI blog](https://ai.meta.com/blog/omnilingual-asr-advancing-automatic-speech-recognition/)

**Vosk (Kaldi, Apache 2.0)**
- vosk-model-small-hi-0.22 (42 MB): 20.89 WER IITM Challenge, 24.72 MUCS.
- vosk-model-hi-0.22 (1.5 GB): 14.85 CV, 14.83 IITM, 13.11 MUCS.
- These are vendor-page numbers on older read-speech sets; version 0.22 is a several-year-old release. — [Vosk models page](https://alphacephei.com/vosk/models)

**Other small Hindi models (2026)**

Henil1/indic-lekhan:
- A 25.8M streaming Zipformer transducer for Hindi, Tamil, Telugu and Urdu, trained on ~1,240 h (Hindi 328 h) of IndicVoices, Kathbath and Shrutilipi.
- Hindi on the IndicVoices valid split (≤300 clips), ONNX int8: 16.0 WER / 7.2 CER at 320 ms chunks, 15.4 / 6.9 at 640 ms.
- The author notes this split was used for checkpoint selection, so the numbers are optimistic.
- Source: [Henil1/indic-lekhan](https://huggingface.co/Henil1/indic-lekhan)

Shrutam:
- Vaani: Shrutam-HindiASR-1.0 24.5 / 21.5 / 18.1 WER. — [Vaani](https://arxiv.org/html/2606.21408v2)
- BharatGen's newer Shrutam-2 is LLM-based, covers 12 languages, and has a non-commercial licence. — [bharatgenai/shrutam-2 (search extract)](https://huggingface.co/bharatgenai/shrutam-2)

Gemma4-E2B-IT (Vaani): 26.2 / 23.2 / 19.4 WER. — [Vaani](https://arxiv.org/html/2606.21408v2)

**Code-switch penalty (Vaani, Approach 3)**
- On code-switched English tokens, Shrutam-HindiASR-1.0's substitution rate jumps from 12.8% to 28.3%.
- Google Chirp 3 (API, for reference) goes only from 10.2% to 12.8%. — [Vaani](https://arxiv.org/html/2606.21408v2)

**Hugging Face Open ASR Leaderboard**
- Has added Hindi (Monsoon hi-IN) as its first Indic language: unscripted phone-to-phone conversations, public split 1.33 h / 468 speakers, private split 4.47 h / 1,571 speakers.
- It scores Hindi with OIWER because "a single phrase can have ten or more valid written forms."
- The blog post publishes no Hindi per-model numbers. — [HF blog: Open ASR Leaderboard Global South](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md)

### Inferences
**Ranking for plain Hindi accuracy (local, downloadable now):**
1. Indic-Transcribe (claimed best, but impractical on CPU; see Q3)
2. Koyal-hi-120M (one competitor-run table)
3. IndicConformer 600M ≈ IndicConformer 120M Hindi
4. Indic-lekhan / Vosk large
5. Shruti
6. Whisper large-v3 / Hinglish fine-tunes
7. Omnilingual
8. Whisper small

IndicConformer is the only one with multiple independent benchmarks.

**Hinglish scores depend on how English words are written in the reference.** MUCS references write English in Latin script, which penalises Devanagari-English models (IndicConformer 64.5, Koyal 57.5) and favours Latin-English output (Shruti 35.2). The lenient "English words caught" metric gives IndicConformer about 80% English-word recall. Galla's own normaliser/catalogue matcher already absorbs script differences. So the relevant question is whether a word like "Maggi" comes out in any recognisable form, not the WER figure itself.

**No benchmark resembles kirana counter speech:** 1–3 s, noisy, numbers-heavy, code-mixed. Vaani (spontaneous, 7.8 s mean) and Monsoon (phone conversation) are the closest. A 50–100 clip in-house test set would settle the choice better than any table above.

### Gaps
- I did not find the Koyal model card. Its licence, runtime (.nemo vs ONNX), output script and independent scores are unknown. Its numbers come from one competitor's table.
- I found no independent number for Indic-Transcribe. Its Voice of India figure is model-card only, from co-authors of the benchmark.
- I found no Hindi Open ASR Leaderboard numbers. The blog has none, and I did not open the live leaderboard UI.
- I found no Hindi-specific CER for Omnilingual from Meta (the per-language CSV was not opened).
- I found no independent benchmark of the Oriserve Hinglish models, or of Trelis beyond its own card.
- No benchmark reports numeral/quantity accuracy ("do", "aadha kilo", "bees rupaye") for any local model.

## Q2. Output script and handling of English words

### Takeaway
The models fall into three script groups:
- **Devanagari, English words also in Devanagari:** IndicConformer (all variants), Indic-Transcribe-core, indic-lekhan, and almost certainly IndicWhisper and Vosk Hindi. Example: "document" → डॉक्यूमेंट.
- **Romanised Hinglish:** the Oriserve Whisper-Hindi2Hinglish models.
- **Mixed (Devanagari Hindi + Latin English):** Shruti, which matches how Galla's catalogue likely names brands.

Stock Whisper with `language=hi` tends to Devanagari. Without a language hint it can drift script or translate. None of the local models punctuates reliably, and most spell numbers as words.

### Cited Findings
**IndicConformer**
- The Hindi int8 sherpa-onnx export says English words are written in Devanagari ("document" → डॉक्यूमेंट). Output is "Hindi only, with Devanagari output and no punctuation." — [ngiftsun card](https://huggingface.co/ngiftsun/indicconformer-hi-int8-sherpa)
- The 600M multilingual sherpa export says the unmasked model "mixes scripts," so each per-language file masks the vocabulary to one language's tokens. — [Docglasses-AI card](https://huggingface.co/Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8)

**Indic-Transcribe-core**
- "Transcribes into the native script of the language being spoken."
- English words in Indic speech are "rendered in the native script."
- "Romanized output is not supported," and spoken numbers stay as words.
- The sibling **Indic-Transcribe-Flex** card lists 27 languages and adds romanised and code-mixed output modes.
- Sources: [indic-transcribe-core](https://huggingface.co/bodhan-ai/indic-transcribe-core); [indic-transcribe-flex (search extract)](https://huggingface.co/bodhan-ai/indic-transcribe-flex)

**Shruti / Shruti-ONNX**
- Hindi in Devanagari; English words "stay in lowercase Latin script… as in Hinglish speech."
- No punctuation or capitalisation; numbers written as words. — [udgamlabs/Shruti](https://huggingface.co/udgamlabs/shruti)
- Shruti-ONNX "always detects the language rather than accepting a set language," and offers own-script or romanised output. — [udgamlabs/Shruti-ONNX](https://huggingface.co/udgamlabs/Shruti-ONNX)

**Oriserve Hindi2Hinglish (Prime / Apex / Swift)**
- Output is Roman/Latin-script Hinglish; the model "transcribe[s] hindi into hinglish." — [Apex card](https://huggingface.co/Oriserve/Whisper-Hindi2Hinglish-Apex)
- The Shruti card notes these models "write Roman script, so their Hindi scores are not directly comparable." — [udgamlabs/Shruti](https://huggingface.co/udgamlabs/shruti)

**indic-lekhan:** each language's joiner allows only that language's script, which implies native-script output. — [Henil1/indic-lekhan](https://huggingface.co/Henil1/indic-lekhan)

**Stock Whisper**
- A weak commercial source reports Devanagari output for Hinglish when `language=hi`, and recommends always forcing `hi` to avoid Urdu script. — [convertaudiototext blog](https://convertaudiototext.com/blog/hindi-transcription-code-switching)
- Whisper without a language parameter "defaults to translating into English" in a code-switching test. — [HF blog: ServiceNow code-switching](https://huggingface.co/blog/ServiceNow-AI/code-switching)
- Whisper turbo romanised Assamese on 52.7% of utterances ("script drift"). — [Sthānika report](https://sthanika.ai/research/what-it-actually-said)

**Benchmarks now accept both scripts**
- Monsoon/Open ASR Leaderboard ships a lattice of accepted spellings and scores Hindi with OIWER. — [HF blog](https://raw.githubusercontent.com/huggingface/blog/main/open-asr-leaderboard-global-south.md)
- Indic DiarBench accepts both Indic-script and Roman renderings of English words. — [Indic DiarBench](https://arxiv.org/pdf/2607.23808)

### Inferences
- **Galla's existing parser path.** The repo has `app/nlu/romanize.py` and `normalize.py`. A Devanagari-output model (IndicConformer, Koyal, Indic-Transcribe) needs Devanagari→Roman transliteration plus fuzzy catalogue matching. "मैगी", "मेगी", "मैग्गी" must all map to Maggi.
- **Roman output fits a Latin-script catalogue more directly.** Romanised Hinglish (Oriserve) or Latin-English (Shruti) output feeds a Latin-script catalogue with less work. Romanisation of Hindi words is still inconsistent ("doodh" vs "dudh").
- **Pin Whisper to Hindi.** Pinning Whisper-based models to `hi` is advisable to avoid Urdu output, translation or script drift on 1–3 s clips.

### Gaps
- I did not confirm the output script of Vosk Hindi, IndicWhisper or Omnilingual (Hindi) from primary pages in this session. They are presumed Devanagari.
- I found no measurement of how often any local model writes brand names (Maggi, Parle-G, Surf) recognisably.

## Q3. Size, runtime options (ONNX / sherpa-onnx / CTranslate2 / int8), CPU latency / RTF, RAM

### Takeaway
The CPU-latency winners are all small CTC/transducer or tiny encoder-decoder models that already run in **sherpa-onnx**, the runtime Galla already ships:
- **IndicConformer 120M Hindi int8:** 140–198 MB, RTF 0.06–0.09 on a laptop CPU with 2 threads, so about 0.2–0.3 s for a 3 s clip.
- **IndicConformer 600M int8 (per-language file):** ~659 MB, RTF ~0.1 on a phone with 4 threads.
- **Shruti:** 29.5–54 MB; a 2.8 s clip in 0.35 s on a shared 2-core CPU.
- **indic-lekhan streaming Zipformer:** 28 MB int8.
- **Vosk small:** 42 MB.
- **Omnilingual 300M CTC:** an official sherpa-onnx int8 export exists.

Whisper models fit through faster-whisper (CTranslate2 int8) or whisper.cpp, but they pay a fixed 30 s-window encoder cost per clip:
- small is borderline at about 0.5–1.5 s (estimated).
- turbo/large are likely over the 1 s budget on a Docker CPU.

Indic-Transcribe (4.6 GB fp32, PyTorch, CPU undocumented) is impractical.

### Cited Findings
**IndicConformer 120M Hindi, sherpa-onnx CTC** — [ngiftsun card](https://huggingface.co/ngiftsun/indicconformer-hi-int8-sherpa)
- File sizes: fp32 493 MB; `model.int8.onnx` 140 MB; `model.int8-matmul.onnx` 198 MB (recommended).
- Tokens: 5,632 BPE plus blank.
- RTF on a laptop CPU with 2 threads: int8-matmul 0.06, fp32 0.07, int8 0.09.
- No RAM or absolute latency figures given.
- Usage: `sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model="model.int8-matmul.onnx", tokens="tokens.txt", num_threads=2)`.
- Conversion chain: `trysem/indicconformer-120m-onnx` → sherpa metadata → int8.
- Other exports of the same model:
  - [daxpatel235/sherpa-onnx-indicconformer-hi-ctc-int8](https://huggingface.co/daxpatel235/sherpa-onnx-indicconformer-hi-ctc-int8), int8 ~137 MB.
  - [parismitaglobalsolutions/indicconformer-sherpa-onnx](https://huggingface.co/parismitaglobalsolutions/indicconformer-sherpa-onnx/commit/1c8fed3e9e87ff613b4f4b37cc9f5c0f5e1dc2cd), MatMul-only int8; full int8 and fp16 were "tested and rejected."
  - A PR in a voice-notes app reports the MatMul-only file "dropped fewer words on fast Hinglish." — [amitrke/voice-notes PR #12](https://github.com/amitrke/voice-notes/pull/12)
  - These come from a search-result summary of these pages.

**IndicConformer 600M multilingual**
- Official path: `transformers`, `torchaudio`, and pinned `onnxruntime`/`onnx`/`onnxruntime-gpu` 1.20.1, loaded with `trust_remote_code=True`. Decoding is chosen with `model(wav, "hi", "ctc"|"rnnt")`. File sizes are not stated. — [HF card](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual)
- Community sherpa-onnx CTC int8 export:
  - ~659 MB per language file, encoder + CTC merged, other languages' tokens masked to -inf.
  - Hindi loads in ~1.4 s and decodes at ~0.1× real time on a Galaxy S25 with 4 threads.
  - `OfflineRecognizer.from_nemo_ctc(model="indicconformer-hi.int8.onnx", …, num_threads=4)`.
  - Source: [Docglasses-AI card](https://huggingface.co/Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8)
- An RNNT sherpa pack for the 600M model also exists ([Maximilian228/Geode-STT-indicconformer](https://huggingface.co/Maximilian228/Geode-STT-indicconformer)), as does a GGUF port of IndicConformer Hindi ([Singla0009/IndicConformer-GGUF](https://huggingface.co/Singla0009/IndicConformer-GGUF)). These come from search-result titles and summaries; not inspected.

**Indic-Transcribe-core**
- Checkpoint 4.6 GB, fp32 on disk, bf16 at inference.
- Runs on PyTorch + transformers (`trust_remote_code`); a NeMo checkpoint is also provided.
- ONNX is not mentioned, and CPU support is not mentioned.
- GPU figure: 1 h of audio in 48 s ("77x realtime") using 9.2 GiB of GPU memory.
- Source: [bodhan-ai/indic-transcribe-core](https://huggingface.co/bodhan-ai/indic-transcribe-core)

**Shruti (55M, Apache-2.0)** — [udgamlabs/Shruti](https://huggingface.co/udgamlabs/shruti)
- `shruti.cact` 29.5 MB (4-bit weights); fp32 safetensors 222 MB.
- Speed reports:
  - Galaxy F62, 2 threads: ~1 s for a ~7 s sentence including model load; 60 s of audio in 9.5 s; peak 80 MB.
  - WASM, 1 thread, Apple M-series: a 9.6 s clip in 0.45 s.
  - Shared 2-core HF Space CPU: a 2.8 s clip in 0.35 s.

**Shruti-ONNX** — [udgamlabs/Shruti-ONNX](https://huggingface.co/udgamlabs/Shruti-ONNX)
- Sizes: `onnx/` 32 MB, `onnx-int8/` 53 MB, `sherpa-onnx/` 54 MB.
- Loads as a Moonshine model in sherpa-onnx.
- The 32 MB build "needs about 1 GB of memory once loaded in ONNX Runtime."

**indic-lekhan** — [Henil1/indic-lekhan](https://huggingface.co/Henil1/indic-lekhan)
- Streaming Zipformer transducer, 99 MB fp32 / 28 MB int8 (encoder + decoder + one joiner).
- Loaded with `sherpa_onnx.OnlineRecognizer.from_transducer` using `joiner-hi.int8.onnx`, `num_threads=1`.
- RTF not stated.

**Omnilingual ASR (Meta, Apache-2.0)**
- Family: CTC and LLM variants at 300M, 1B, 3B and 7B. — [Meta AI blog](https://ai.meta.com/blog/omnilingual-asr-advancing-automatic-speech-recognition/)
- The LLM_300M download is 6.1 GiB fp32. — [HF omniASR-LLM-3B README (search extract)](https://huggingface.co/facebook/omniASR-LLM-3B/blob/main/README.md)
- The 300M CTC has ~325M parameters and ~1.3 GiB of weights; the upstream pipeline accepts audio shorter than 40 s. — [PyPI omnilingual-asr](https://pypi.org/project/omnilingual-asr/)
- Official sherpa-onnx int8 export: `sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-int8-2025-11-12` (`model.int8.onnx` + `tokens.txt`). — [sherpa-onnx Omnilingual models page](https://csukuangfj.github.io/sherpa/onnx/omnilingual-asr/models.html)

**Whisper via sherpa-onnx (community)**
- [ippocode/indic-asr-onnx](https://huggingface.co/ippocode/indic-asr-onnx) packages `whisper-small-hi` (int8, 358 MB, from vasista22/whisper-hindi-small) for sherpa-onnx. From a search extract.
- sherpa-onnx documents Whisper as "non-streaming." — [sherpa-onnx Whisper docs](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/whisper/index.html)

**Whisper CPU figures (from the earlier note, restated as needed)**
- faster-whisper small, 13 min of audio on an i7-12700K with 8 threads: int8 1m42s / 1,477 MB; fp32 2m37s; whisper.cpp fp32 2m05s / 1,049 MB. — [faster-whisper README](https://github.com/SYSTRAN/faster-whisper)
- whisper.cpp memory: small ~852 MB, medium ~2.1 GB, large ~3.9 GB. — [whisper.cpp README](https://github.com/ggml-org/whisper.cpp)
- Turbo ONNX int8 has an RTF of ~0.19–0.24 on an Apple M5 Pro, natively on macOS. — [soniqo/Whisper-Large-v3-Turbo-ONNX](https://huggingface.co/soniqo/Whisper-Large-v3-Turbo-ONNX)
- Whisper has a 30 s receptive field. — [HF whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo)
- A 2026 search found **no direct measurement** of faster-whisper latency on a ~3 s clip. All published benchmarks use long files. — [faster-whisper fork README](https://github.com/AIXerum/faster-whisper); [whipscribe summary](https://whipscribe.com/tools/faster-whisper)

**Community runtime conversions of the Oriserve Hinglish models**
- CTranslate2/faster-whisper: [Hub84/faster-whisper-hinglish-prime](https://huggingface.co/Hub84/faster-whisper-hinglish-prime)
- GGML/whisper.cpp (Apex-based): [gouravg8/gtm-hi2hing-ggml](https://huggingface.co/gouravg8/gtm-hi2hing-ggml)
- CoreML: [nitinh/whisperkit-hinglish-coreml](https://huggingface.co/nitinh/whisperkit-hinglish-coreml)
- From search-result titles; not inspected.
- The Apex card mentions only Transformers / Flash-Attention-2 and a `.pt` conversion. — [Apex card](https://huggingface.co/Oriserve/Whisper-Hindi2Hinglish-Apex)

**Vosk:** small-hi 42 MB, hi-0.22 1.5 GB. — [Vosk models](https://alphacephei.com/vosk/models)

**NVIDIA Parakeet / Canary**
- Parakeet TDT 0.6B v3 covers 25 European languages, with no Hindi. — [NVIDIA FAQ (search extract)](https://perspectives.nvidia.com/nemotron-speech/task/faq/what-are-the-most-production-ready-open-speech-recognition-models-for-european-l/)
- Parakeet 1.1B RNNT multilingual lists hi-IN and has an "Indic" variant (bn-IN, English, Hindi, Tamil). It is distributed as NVIDIA Speech NIM containers. — [NGC collection (search extract)](https://catalog.ngc.nvidia.com/orgs/nvidia/collections/parakeet-1-1b-rnnt-multilingual); [NIM ASR support matrix](https://docs.nvidia.com/nim/speech/26.05.0/reference/support-matrix/asr.html)
- Canary-1b-v2 is the base of Indic-Transcribe. — [indic-transcribe-core](https://huggingface.co/bodhan-ai/indic-transcribe-core)

### Inferences
**Back-of-envelope latency for a 3 s clip on Galla's Docker CPU** (RTF × clip length, scaled from the reports above, not measured on Galla's machine; Docker's Linux VM on Apple silicon may be slower than native):

| Model | Estimated compute | Budget fit |
|---|---|---|
| IndicConformer 120M int8 | ~0.2–0.3 s | Comfortably under 1 s |
| IndicConformer 600M int8 | ~0.3–0.5 s, plus ~1.4 s one-time load | Fits |
| Shruti | ~0.35 s | Fits |
| indic-lekhan | Tiny model; likely well under budget, but RTF unpublished | Probably fits |
| faster-whisper small int8, greedy | ~0.5–1.5 s (earlier note's estimate) | Borderline |
| turbo / large-v3 on CPU | Multiple seconds is likely | Over budget |

**Zero new dependencies.** IndicConformer (120M or 600M), Shruti, indic-lekhan and Omnilingual all plug into the sherpa-onnx `OfflineRecognizer`/`OnlineRecognizer` that Galla already imports. They add only a model download and no PyTorch.

**RAM.** The 120M IndicConformer int8 (~140–200 MB on disk) should fit easily alongside CAM++ and Silero. The 600M per-language file (~659 MB) is heavier. Shruti-ONNX's "~1 GB once loaded" note is surprising for 32 MB and should be checked.

### Gaps
- I found no measured latency or RAM for any of these models inside a Linux arm64 Docker VM on Apple silicon. All figures come from x86 laptops, phones, or native macOS.
- I found no CPU latency for Indic-Transcribe, Koyal, Omnilingual 300M CTC, or Vosk Hindi on short clips.
- I did not confirm whether NVIDIA publishes open weights (HF/NGC .nemo) for the Parakeet 1.1B RNNT Indic/multilingual model, as opposed to NIM-only GPU containers. Its CPU feasibility is therefore unknown and probably poor.
- I did not confirm CTranslate2 int8 performance on Linux aarch64; it may be slower than the x86 MKL figures in the faster-whisper README.
- The IndicWhisper Hindi checkpoint's size class (believed to be Whisper-medium-based) was not verified in this session.

## Q4. Licence (commercial use) and Docker packaging effort

### Takeaway
**Licence.** Most candidates are permissively licensed:
- **MIT:** IndicConformer 120M/600M, IndicWhisper, Whisper.
- **Apache-2.0:** Oriserve Hinglish models, Shruti, Omnilingual, Vosk Hindi.
- **CC-BY-4.0:** community sherpa exports and indic-lekhan.

The restrictive ones:
- **Indic-Transcribe:** custom "Indic Open Model License v1.0" that needs Bodhan AI sign-off to host it "as an API or service for others," and gated download.
- **Shrutam-2:** non-commercial.

**Packaging.** The easiest packaging is any sherpa-onnx model, which needs only a model download into the existing image. The official IndicConformer HF path pulls transformers + torchaudio (and therefore PyTorch) and needs an HF token because it is gated. Indic-Transcribe needs PyTorch plus a 4.6 GB checkpoint.

### Cited Findings
**IndicConformer**
- 600M multilingual: "IndicConformer is released under the MIT license." The repo is gated: "you have to accept the conditions to access its files." — [HF card](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual)
- The Hindi 120M repo is gated ("agree to share your contact information"). — [HF Hindi card](https://huggingface.co/ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large)
- The community sherpa-onnx exports are ungated:
  - The ngiftsun repackage is CC-BY-4.0, with the original credited as MIT. — [ngiftsun card](https://huggingface.co/ngiftsun/indicconformer-hi-int8-sherpa)
  - The Docglasses 600M int8 export is MIT. — [Docglasses-AI card](https://huggingface.co/Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8)

**Indic-Transcribe-core licence terms** — [bodhan-ai/indic-transcribe-core](https://huggingface.co/bodhan-ai/indic-transcribe-core)
- "Indic Open Model License v1.0"; the card says "ready for commercial use."
- Derivatives must use the same licence.
- Written sign-off is needed before hosting it as an API or service for others (non-profit, government and academic users excepted).
- A separate licence is needed above 500M MAU or $250M revenue.
- The canary-1b-v2 base "carries its own license terms."

**Other licences**

| Model | Licence | Source |
|---|---|---|
| Oriserve Apex / Prime | Apache-2.0 | [Apex card](https://huggingface.co/Oriserve/Whisper-Hindi2Hinglish-Apex) |
| Shruti / Shruti-ONNX | Apache-2.0 (NOTICE file must be kept) | [Shruti-ONNX](https://huggingface.co/udgamlabs/Shruti-ONNX) |
| Omnilingual | Apache-2.0 (models and code) | [Meta AI blog](https://ai.meta.com/blog/omnilingual-asr-advancing-automatic-speech-recognition/) |
| Vosk Hindi models | Apache 2.0 | [Vosk models](https://alphacephei.com/vosk/models) |
| indic-lekhan | CC BY 4.0 | [Henil1/indic-lekhan](https://huggingface.co/Henil1/indic-lekhan) |
| Shrutam-2 | BharatGen non-commercial | [bharatgenai/shrutam-2 (search extract)](https://huggingface.co/bharatgenai/shrutam-2) |
| IndicWhisper / Vistaar | MIT | [AI4Bharat/vistaar](https://github.com/AI4Bharat/vistaar) |

**Dependencies**
- **faster-whisper:** runs on CTranslate2 with PyAV bundling FFmpeg. PyTorch is needed only to convert models; this applies to Hinglish fine-tunes too, via `ct2-transformers-converter`. — [faster-whisper README](https://github.com/SYSTRAN/faster-whisper)
- **whisper.cpp:** "Plain C/C++ implementation without dependencies." — [whisper.cpp README](https://github.com/ggml-org/whisper.cpp)
- **IndicConformer 600M official HF:** requires `transformers`, `torchaudio`, `onnxruntime==1.20.1`, `onnx`, `onnxruntime-gpu`, plus `trust_remote_code=True`. — [HF card](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual)
- **Indic-Transcribe:** torch, torchaudio, transformers, sentencepiece, soundfile; "no NeMo" needed for the HF path. — [indic-transcribe-core](https://huggingface.co/bodhan-ai/indic-transcribe-core)
- **sherpa-onnx models** download as a single `.tar.bz2` with `model.int8.onnx` + `tokens.txt` (Omnilingual example). — [sherpa-onnx Omnilingual models](https://csukuangfj.github.io/sherpa/onnx/omnilingual-asr/models.html)

### Inferences
- **Easiest Docker change.** Add a build step (or first-run download) that fetches the IndicConformer Hindi int8 sherpa model (~140–200 MB) into the image and call `from_nemo_ctc`. There are no new Python dependencies, no HF token (the community exports are ungated), and the image grows by about 0.2 GB.
- **Attribution.** Galla should credit AI4Bharat (MIT) and the exporter (CC-BY-4.0) in its README.
- **Indic-Transcribe's licence is probably compatible, but its weight is not.** Galla runs locally for one shop and is not "hosting for others," so the licence is likely fine (not legal advice). The 4.6 GB PyTorch checkpoint would bloat the image by several GB and has no documented CPU path, which makes it a poor hackathon fit.
- **Whisper fine-tunes via faster-whisper** add ctranslate2 + PyAV (no PyTorch). Turbo-size models add ~0.8–1.6 GB of weights.

### Gaps
- I did not verify the exact Docker image size delta for any option.
- I did not confirm sherpa-onnx `linux_aarch64` wheel availability for the current release in this session. Galla's existing container already running sherpa-onnx suggests it works.
- Koyal's licence is unknown.

## Q5. Hallucination on noise/silence; behaviour on very short clips

### Takeaway
Whisper-family models (stock and fine-tuned) hallucinate heavily on silent clips: 500–1,676 invented words per 100 silent clips in one competitor-run test, plus repetition loops. They need a strict VAD gate.

Results for the Indic models in the same test:
- **IndicConformer Hindi (fp32)** invented 88 words on 100 silent clips. Far fewer than Whisper, but not zero, so Galla should still drop VAD segments with low speech probability or very short duration.
- **Koyal, Shruti and Vosk** invented 0–1 words.

**Short clips:** every model degrades on clips under 4 s, including IndicConformer, per Vimarsha. Whisper also pads every clip to 30 s, wasting compute. Shruti-ONNX's Hindi build has a known looping clip.

### Cited Findings
**Silent-clip test** (100 silent clips; words invented) — [udgamlabs/Shruti](https://huggingface.co/udgamlabs/shruti)

| Model | Words invented |
|---|---|
| Shruti | 0 |
| Koyal-hi-120M | 0 |
| Vosk small | 1 |
| IndicConformer Hindi (fp32) | 88 |
| Whisper large-v3 | 538 |
| Whisper-family overall | 500 to 1,676 |

- Whisper large-v3's temperature fallback "caused some repetition loops." Noise and music were not tested.

**Shruti-ONNX Hindi**
- "Hindi failed our written test, and we publish it as a marked exception."
- "One clip that loops in this build and not in the engine holds 60 of the 80 extra errors."
- Source: [udgamlabs/Shruti-ONNX](https://huggingface.co/udgamlabs/Shruti-ONNX)

**Noise robustness (IndicConformer Hindi int8)**
- FLEURS WER rises from 12.7–14.2% clean to 20.1% at 10 dB pink noise and 24.6% at 5 dB (25 utterances).
- The author expects worse results "on real video audio with music or overlapping voices."
- Non-streaming: live use needs "a VAD plus periodic re-decoding of the current segment."
- Source: [ngiftsun card](https://huggingface.co/ngiftsun/indicconformer-hi-int8-sherpa)

**Noisy training (Oriserve Apex):** trained on "~700 Hrs of noisy Indian-accented Hindi audios" with augmentations "to increase model robustness." Nothing is said about hallucination. — [Apex card](https://huggingface.co/Oriserve/Whisper-Hindi2Hinglish-Apex)

**Whisper limitations**
- Whisper's own paper lists "complete hallucination," "repeat loops," and skipped first/last words. — [Whisper paper](https://ar5iv.labs.arxiv.org/html/2212.04356)
- Careless Whisper found ~1% of API transcriptions contained invented sentences during non-vocal periods. — [arXiv 2402.08021](https://arxiv.org/abs/2402.08021)

**Short utterances**
- Vimarsha: "top-performing models (I-Conf, Saaras, Sarvam Audio) degrade sharply for short utterances (<4s)." — [Vimarsha, arXiv 2609.24199](https://arxiv.org/abs/2609.24199)
- Voice of India: "Short utterances are most affected due to limited semantic context." — [Voice of India](https://arxiv.org/pdf/2604.19151)

**Clip-length limits**
- The upstream Omnilingual pipeline accepts only audio under 40 s (not a problem for Galla). — [PyPI omnilingual-asr](https://pypi.org/project/omnilingual-asr/)
- Whisper's 30 s window means short clips are padded. — [HF whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo)

### Inferences
- **Galla's existing Silero VAD gate is mandatory for any Whisper variant.** Add a minimum-duration and minimum-RMS check and discard outputs that repeat a phrase, regardless of model.
- **CTC models are safer.** CTC models (IndicConformer, Omnilingual, Vosk) cannot loop the way autoregressive decoders do. IndicConformer's 88-word silent-clip result still shows that pure-noise segments get transcribed as junk.
- **Use the catalogue as a filter.** For kirana use, junk words that match no catalogue item are cheap to ignore, while a hallucinated "do Maggi" is not. Low-confidence or non-matching lines should go to the shopkeeper as unconfirmed.
- **Short-clip lift (untested).** No local model has published accuracy on 0.5–2 s clips. Galla could get some lift by concatenating a short line with the next one, or by applying catalogue-biased rescoring. This is design reasoning, not measured.

### Gaps
- I found no measurement of hallucination on shop noise (TV, traffic, crowd) for any local model. The Shruti test is silence only.
- I found no per-duration (<2 s) WER for IndicConformer, Koyal, Shruti or the Whisper Hinglish fine-tunes.
- I found no published confidence-score calibration for sherpa-onnx CTC outputs on Hindi.

## Q6. Overall: which local models are realistic as Galla's primary or fallback ASR?

### Takeaway
**Best fallback: IndicConformer 120M Hindi int8 via sherpa-onnx.** It is MIT-licensed, the community export is ungated, it is 140–198 MB, its RTF is ~0.06–0.09 (about 0.2–0.3 s per 3 s clip), it needs no new dependencies, and it has the best independent Hindi track record of any small model. Its weaknesses:
- It writes English words in Devanagari.
- It is weak on fast Hinglish (about 61% of Hindi words and 80% of English words caught on MUCS).
- It transcribes some silence as junk.

**Upgrade if its weights and licence check out: Koyal-hi-120M.** It is the same size class and scores better in one competitor-run table, but is unverified.

**Mixed-script alternative: Shruti (55M).** It writes English in Latin script, does best on MUCS Hinglish, and produced no silent-clip hallucinations. It is lower on pure Hindi, and its ONNX Hindi build has a known looping clip.

**Whisper options (Hinglish fine-tunes, stock small/turbo):** more accurate only on Romanised-reference Hinglish tests. They hallucinate badly on silence and are borderline or too slow on Docker CPU, so they are a weaker fallback.

None of the local models is likely to match hosted Sarvam/Gemini-class accuracy on 1–3 s code-mixed lines. Voice of India Hindi: Sarvam Audio 5.0 vs IndicConformer 8.2. As a primary, a local model is viable only for a demo where catalogue-matching cleans up errors.

### Cited Findings
**Summary table** (all figures from the sources cited in Q1–Q5):

| Model | Size on disk (CPU format) | Runtime fit for Galla | Hindi accuracy (best evidence) | Hinglish / English words | Silent-clip behaviour | Licence |
|---|---|---|---|---|---|---|
| IndicConformer 120M Hindi | 140–198 MB int8 ([ngiftsun](https://huggingface.co/ngiftsun/indicconformer-hi-int8-sherpa)) | sherpa-onnx `from_nemo_ctc`; RTF 0.06–0.09 at 2 threads | FLEURS 11.3 ([Shruti card](https://huggingface.co/udgamlabs/shruti)); Monsoon 15.3; Lahaja 13.2 | Devanagari English; MUCS 64.5 WER; ~80% English words caught | 88 words / 100 silent clips | MIT (+CC-BY export) |
| IndicConformer 600M multilingual | ~659 MB int8 per language ([Docglasses](https://huggingface.co/Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8)) | sherpa-onnx; RTF ~0.1 on phone at 4 threads | Vaani 13.1–20.0; VoI 8.2 OIWER; IndicVoices 14.4 ([Vaani](https://arxiv.org/html/2606.21408v2); [VoI](https://arxiv.org/html/2604.19151v2); [Sthānika](https://sthanika.ai/research/what-it-actually-said)) | Mixes scripts unless masked to one language | Not measured | MIT; official repo gated |
| Koyal-hi-120M (Adalat AI) | 481 MB ([Shruti card](https://huggingface.co/udgamlabs/shruti)) | Unknown (NVIDIA Nemotron partnership) | Monsoon 11.6; FLEURS 9.6; Lahaja 18.7 | MUCS 57.5 | 0 | Unknown |
| Indic-Transcribe-core | 4.6 GB fp32 ([card](https://huggingface.co/bodhan-ai/indic-transcribe-core)) | PyTorch/NeMo; no CPU data | VoI Hindi 3.5 OIWER (model-card) | Devanagari English (core); Flex adds romanised | Not measured | Indic Open Model License; gated |
| Shruti / Shruti-ONNX | 29.5–54 MB ([Shruti](https://huggingface.co/udgamlabs/shruti)) | sherpa-onnx (Moonshine); 2.8 s clip in 0.35 s | Monsoon 20.5; FLEURS 19.9 | Latin English; MUCS 35.2 (best) | 0; ONNX Hindi has one looping clip | Apache-2.0 |
| indic-lekhan (streaming Zipformer) | 28 MB int8 ([card](https://huggingface.co/Henil1/indic-lekhan)) | sherpa-onnx `OnlineRecognizer` | IndicVoices dev 15.4–16.0 (optimistic) | Native script | Not measured | CC BY 4.0 |
| Vosk small-hi 0.22 | 42 MB ([Vosk](https://alphacephei.com/vosk/models)) | Kaldi/vosk lib | FLEURS 18.1–24.4; Monsoon 35.8 | MUCS 61.1 | 1 | Apache 2.0 |
| Omnilingual 300M CTC | ~1.3 GiB fp32; int8 sherpa export ([sherpa docs](https://csukuangfj.github.io/sherpa/onnx/omnilingual-asr/models.html)) | sherpa-onnx | FLEURS 32.4 (int8); Vaani LLM-1B 32.2 | – | Not measured | Apache-2.0 |
| Oriserve Hindi2Hinglish Apex / Prime / Swift | 0.8B / 1.55B / base | Transformers; community CT2 and GGML ports | Hinglish refs: FLEURS 29.8 / 28.7 / 35.1; IndicVoices 47.6 / 60.8 / 65.2 | Roman output | Whisper-family: high | Apache-2.0 |
| Whisper large-v3 / small (stock) | 3.1 GB / ~0.5–1 GB | faster-whisper / whisper.cpp | Monsoon 33.3 / 128.3; Vaani 32.8 (large-v3) | MUCS 79.9 (large-v3) | 538 (large-v3) | MIT |
| Parakeet TDT 0.6B v3 / Canary-1b-v2 | – | – | No Hindi (European only) | – | – | – |

### Inferences
- **Suggested local stack.** Make IndicConformer 120M Hindi int8 in sherpa-onnx the always-on free fallback: no rate limits, about 0.3 s per line, no new dependencies. Route its Devanagari output through Galla's romaniser and catalogue matcher. If Koyal's weights turn out to be open, sherpa-loadable and permissive, A/B test it against IndicConformer on 50–100 recorded counter lines.
- **Reserve Whisper Hinglish fine-tunes for offline re-checks,** if anywhere. Their silence hallucination and CPU cost make them a poor always-on fallback.
- **Deadline fit (30 Nov).** The sherpa-onnx IndicConformer path is the only option that is low-risk to integrate in about 2 days. It reuses an API Galla already calls, and the model is a single download.

### Gaps
- No head-to-head test of these local models on kirana-style 1–3 s Hinglish lines with numbers and brand names exists. Galla should record a small test set.
- I found no independent verification of Koyal, Indic-Transcribe or Shruti results.
- I found no data on how the 600M multilingual model compares with the 120M Hindi-only model on the same Hindi test set.
