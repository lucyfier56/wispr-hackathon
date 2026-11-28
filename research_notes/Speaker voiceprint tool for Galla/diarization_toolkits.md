# Open-source speaker diarization toolkits and online/streaming approaches for live per-utterance speaker assignment on CPU (kirana counter use case)

Research date: 2026-11-27. Package versions and dates were checked live against PyPI JSON metadata on that date. "Documented" means stated in the official repo, model card or PyPI metadata. "Third-party" means community exports, forum posts or press coverage.

## Q1. Which toolkits support online/streaming diarization, and how?

### Takeaway
Only two open-source families do true streaming diarization out of the box. One is diart (a rolling 5 s buffer with incremental clustering, built on PyTorch/pyannote). The other is NVIDIA's Streaming Sortformer / Nemotron-3-Diarization (end-to-end, chunked, with an arrival-order speaker cache, built on PyTorch/NeMo). sherpa-onnx, pyannote.audio (3.1 / community-1), 3D-Speaker and WhisperX are documented only as offline, whole-file pipelines. For a torch-free CPU app, the realistic "online" path is to build it yourself: VAD-cut utterances, then an ONNX speaker embedding, then an enrolled shopkeeper centroid plus an online-growing customer gallery. sherpa-onnx ships every piece of that as ONNX and has an official Python example of this exact pattern.

### Cited Findings

**sherpa-onnx (k2-fsa)**
- Diarization in sherpa-onnx goes through `sherpa_onnx.OfflineSpeakerDiarization` / `OfflineSpeakerDiarizationConfig`. The config takes pyannote segmentation (`OfflineSpeakerSegmentationPyannoteModelConfig`, `window_shift_ratio=0.1`), a `SpeakerEmbeddingExtractorConfig`, `FastClusteringConfig(num_clusters, threshold)`, `min_duration_on=0.3` and `min_duration_off=0.5`. It is called as `sd.process(audio, callback=...)` on a full waveform. — [offline-speaker-diarization.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/offline-speaker-diarization.py)
- Clustering: set `num_clusters` if the speaker count is known. Otherwise use `-1` and tune `threshold` (example default 0.5). A smaller threshold gives more speakers, a larger one gives fewer. — [offline-speaker-diarization.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/offline-speaker-diarization.py); [sherpa-onnx diarization models page](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/models.html)
- The diarization docs index never mentions "streaming" or "online". The binary is named `sherpa-onnx-offline-speaker-diarization`. — [sherpa-onnx diarization docs](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/index.html); [models page](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/models.html)
- Third-party: the react-native-sherpa-onnx wrapper lists "Real-time diarization" as a planned, not-yet-available feature. — [react-native-sherpa-onnx docs](https://www.mintlify.com/XDcobra/react-native-sherpa-onnx/api/diarization)
- sherpa-onnx has an official live-mic **speaker identification + VAD** example. It does Silero VAD segmentation, then `SpeakerEmbeddingExtractor.compute()`, then `SpeakerEmbeddingManager.search(embedding, threshold)`, and returns "unknown" if nothing matches. — [speaker-identification-with-vad.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification-with-vad.py)

**diart (juanmc2005)**
- diart's README describes it as segmentation model + embedding model + incremental clustering, "a rolling buffer updated every 500ms". Latency is configurable from 500 ms to 5 s, the example config is `step=0.5, latency=0.5`, and the window is 5 s. — [diart README](https://github.com/juanmc2005/diart)
- Algorithm (paper): local speakers whose activity exceeds τ_active at least once in the chunk are matched to global centroids by constrained Hungarian assignment, so two local speakers can't share a centroid. If the match distance exceeds δ_new, a new centroid is created. Centroids are updated only when a speaker's summed activity exceeds ρ_update. — [Coria et al. 2021, arXiv:2109.06483](https://ar5iv.labs.arxiv.org/html/2109.06483)

**pyannote.audio 3.1 / 4.x, community-1**
- No streaming or real-time diarization is documented in the README. The only related item is a 2021 blog post on streaming VAD. — [pyannote-audio GitHub](https://github.com/pyannote/pyannote-audio)
- The community-1 card shows whole-file processing only. It also provides `exclusive_speaker_diarization`, a non-overlapping timeline for aligning with ASR. — [community-1 model card](https://huggingface.co/pyannote/speaker-diarization-community-1)
- The pyannote/segmentation-3.0 card says the model "cannot diarize full recordings alone". It works on 10 s chunks. — [segmentation-3.0 card](https://huggingface.co/pyannote/segmentation-3.0)

**NVIDIA Streaming Sortformer / Nemotron-3-Diarization**
- Streaming Sortformer 4spk-v2 is an end-to-end streaming model. It concatenates an Arrival-Order Speaker Cache (AOSC), a FIFO of past chunks and the current chunk plus right context. Speaker index equals arrival order. — [Streaming Sortformer paper, arXiv:2507.18446](https://arxiv.org/html/2507.18446v1)
- Documented latency profiles (chunk sizes in 80 ms frames):

  | Profile | Chunk | Latency | RTF (RTX 6000 Ada GPU) |
  |---|---|---|---|
  | Ultra low | 3 | 0.32 s | 0.180 |
  | Low | 6 | 1.04 s | 0.093 |
  | High | 124 | 10 s | 0.005 |
  | Very high | 340 | 30.4 s | 0.002 |

  — [diar_streaming_sortformer_4spk-v2 card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2)
- Nemotron-3-Diarization (released 2026-09-23) supports streaming and offline inference. Its latency profiles are 0.32 / 0.64 / 1.04 / 30.4 s. — [Nemotron-3-Diarization card](https://huggingface.co/nvidia/Nemotron-3-Diarization)

**3D-Speaker (modelscope)**
- Diarization recipes are modular: optional overlap detection, VAD, segmentation, embedding and clustering. They run inference on WAV files. Online/streaming is not mentioned. — [3D-Speaker GitHub](https://github.com/modelscope/3D-Speaker)

**WhisperX**
- WhisperX diarization calls pyannote `speaker-diarization-community-1`. It is offline, file-based and batched, with `--min_speakers` and `--max_speakers` options. Streaming is not mentioned. — [whisperX GitHub](https://github.com/m-bain/whisperX)

**Build-it-yourself (VAD + embedding + online clustering)**
- Online systems typically compare a new embedding to speaker centroids by cosine distance, start a new speaker when the distance exceeds a threshold, and then update centroids. diart is the reference open implementation. — [arXiv:2109.06483](https://ar5iv.labs.arxiv.org/html/2109.06483)
- "Conservative" online diarization argues that you can't revise outputs once emitted. It recommends "cautiously increasing the number of estimated speakers", removes a speaker when an increase is later judged wrong, and allows multiple centroids per speaker. It reports SOTA on DIHARD 2/3. — [arXiv:2211.04768](https://arxiv.org/abs/2211.04768)

### Inferences
- For the stated constraints (no torch at runtime, python:3.11-slim, CPU, a 3-day build), neither true streaming family fits cleanly. diart needs torch + pyannote. Sortformer/Nemotron need NeMo + torch, or unofficial ONNX exports plus hand-written streaming-cache logic.
- The "utterance-level online" design matches the product requirement: one label per utterance, within about 1 s of the pause. Frame-level streaming diarization is more than the product needs, and it doesn't natively support "enrolled shopkeeper vs unknown customers".
- Sortformer assigns labels by arrival order, not identity. That means you'd still need an embedding-based layer to map "speaker 0" to the enrolled shopkeeper.

### Gaps
- I found no sherpa-onnx GitHub issue or doc that explicitly says "streaming diarization is not supported". The conclusion rests on the API being offline-only (`Offline*` classes and binary name) and on a third-party wrapper's roadmap.
- I didn't find a documented streaming mode for 3D-Speaker. The README only shows file-based inference.

## Q2. Per-toolkit latency, CPU speed, dependency weight, licence (incl. weights), max speakers, overlap handling, maintenance (Nov 2026)

### Takeaway
sherpa-onnx is the only candidate that is torch-free, small (about 15.5 MB of wheels), Apache-2.0, actively released (2.0.3 on 2026-11-22), and has Python 3.11 manylinux wheels. Its ONNX models are hosted on GitHub releases with no HF-token gating step. Everything pyannote-based needs PyTorch, and the pyannote weights are HF-gated. diart's last release was Feb 2025, and it pins numpy<2, which makes it incompatible with pyannote.audio 4.x. Streaming Sortformer caps at 4 speakers. Nemotron-3-Diarization (8 speakers, trained partly on Indian languages) needs NeMo with Python ≥3.12, which conflicts with python:3.11-slim.

### Cited Findings

**sherpa-onnx**
- Version 2.0.3 was uploaded 2026-11-22. `sherpa-onnx` depends only on `sherpa-onnx-core==2.0.3`, with no torch. The cp311 manylinux x86_64 wheel is 4.6 MB, plus `sherpa_onnx_core-2.0.3-py3-none-manylinux2014_x86_64.whl` at 10.9 MB. The licence is Apache-2.0. — [PyPI sherpa-onnx](https://pypi.org/project/sherpa-onnx/); [PyPI sherpa-onnx-core](https://pypi.org/project/sherpa-onnx-core/)
- Model assets:
  - Segmentation: `sherpa-onnx-pyannote-segmentation-3-0.tar.bz2` (7.0 MB), reverb-diarization-v1 (10.9 MB) and v2 (254 MB). — [segmentation models release](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-segmentation-models)
  - Embeddings, 3D-Speaker: CAM++ en VoxCeleb (29.6 MB), CAM++ zh_en "advanced" (28.3 MB), ERes2NetV2 zh-cn (71.4 MB).
  - Embeddings, WeSpeaker: ResNet34 / ResNet34_LM en VoxCeleb (26.5 MB each), CAM++ en (29.3 MB).
  - Embeddings, NeMo: TitaNet small (40.3 MB), TitaNet large (101.4 MB), SpeakerNet (23.4 MB).
  - "Each model has its own license." — [speaker-recognition models release](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models)
- reverb-diarization-v1 carries a **non-commercial** licence, per the sherpa-onnx docs. Its HF card says "License: other" and is gated. — [sherpa-onnx models page](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/models.html); [Revai/reverb-diarization-v1](https://huggingface.co/Revai/reverb-diarization-v1)
- CPU RTF for offline diarization of a 56.9 s file (hardware not specified):

  | Segmentation | Embedding | RTF |
  |---|---|---|
  | pyannote-3.0 int8 | NeMo TitaNet small | 0.110 |
  | pyannote-3.0 fp32 | NeMo TitaNet small | 0.119 |
  | pyannote-3.0 int8 | 3D-Speaker ERes2Net | 0.241 |
  | pyannote-3.0 fp32 | 3D-Speaker ERes2Net | 0.297 |

  — [sherpa-onnx models page](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/models.html)
- Overlap: the bundled pyannote segmentation-3.0 is a powerset model with 7 classes (non-speech, 3 single speakers, 3 pairs). That means at most 3 speakers per 10 s chunk and at most 2 overlapping. Licence MIT, but the HF copy is gated (accept conditions plus token). — [segmentation-3.0 card](https://huggingface.co/pyannote/segmentation-3.0)
- WeSpeaker VoxCeleb-trained pretrained models "follow the license of their training dataset", which is CC BY 4.0 for VoxCeleb. — [WeSpeaker pretrained.md](https://github.com/wenet-e2e/wespeaker/blob/master/docs/pretrained.md)
- 3D-Speaker code and models: Apache-2.0. — [3D-Speaker GitHub](https://github.com/modelscope/3D-Speaker)

**diart**
- Version 0.9.2 was uploaded 2025-02-12, about 21 months before this research, so treat it as stale. Licence MIT.
- Requires `torch>=1.12.1`, `torchvision`, `torchaudio>=2.0.2`, `pyannote.audio>=2.1.1`, `numpy<2.0.0,>=1.20.2`, `optuna`, `sounddevice` and others. — [PyPI diart](https://pypi.org/project/diart/)
- README: Python 3.10–3.12 badges. It recommends `pyannote.audio<3.1` to reproduce paper results. Default models (`pyannote/segmentation`, `pyannote/embedding`) are HF-gated and need a token. Embeddings can load from ONNX (`EmbeddingModel.from_onnx`, e.g. `hbredin/wespeaker-voxceleb-resnet34-LM`). ONNX segmentation is not documented. System deps: ffmpeg<4.4, portaudio, libsndfile. — [diart README](https://github.com/juanmc2005/diart)
- Dependency conflict, inferred from PyPI metadata: pyannote.audio 4.1.1 requires `pyannote-core>=6.1.0`, and pyannote-core 6.1.0 requires `numpy>=2.0`. diart pins `numpy<2.0`. — [PyPI pyannote.audio](https://pypi.org/project/pyannote.audio/); [PyPI pyannote-core](https://pypi.org/project/pyannote-core/); forum corroboration (third-party): [HF forum](https://discuss.huggingface.co/t/problem-with-pyannote-audio-3-1-0/169326)
- CPU speed: one 500 ms rolling-buffer step takes 165 ms on an Intel Cascade Lake 6248 (20 cores, 2.5 GHz) and 50 ms on a V100. — [arXiv:2109.06483](https://ar5iv.labs.arxiv.org/html/2109.06483)
- Overlap-aware, through the segmentation model plus overlap-weighted statistics pooling. Max speakers is not stated in the README. — [arXiv:2109.06483](https://arxiv.org/abs/2109.06483); [diart README](https://github.com/juanmc2005/diart)

**pyannote.audio / community-1**
- pyannote.audio 4.1.1 was uploaded 2026-11-19. It requires Python ≥3.11, `torch>=2.8.0`, `torchaudio>=2.8.0`, `torchcodec>=0.7.0`, `lightning>=2.4`, `pyannoteai-sdk`, opentelemetry and others. Library licence MIT. — [PyPI pyannote.audio](https://pypi.org/project/pyannote.audio/); [pyannote-audio GitHub](https://github.com/pyannote/pyannote-audio)
- community-1 is CC-BY-4.0, **gated** (accept conditions and share HF info), and needs an HF access token (`token=`). It can be cloned and run offline afterwards. — [community-1 card](https://huggingface.co/pyannote/speaker-diarization-community-1)
- Speed: community-1 takes 31 s per hour of audio (AMI) and 37 s per hour (DIHARD 3) on an **H100 GPU**. No CPU figures are published. — [pyannote-audio GitHub](https://github.com/pyannote/pyannote-audio)
- precision-2 is premium: pyannoteAI API, or self-hosted under a commercial agreement. "Voiceprinting, confidence scores" are pyannoteAI premium features, not part of the open library. — [pyannote-audio GitHub](https://github.com/pyannote/pyannote-audio)
- For scale, the default PyPI `torch` 2.15.0 cp311 Linux wheel is 539 MB, before any CUDA dependency packages. — [PyPI torch](https://pypi.org/project/torch/)

**NVIDIA Streaming Sortformer / Nemotron-3-Diarization**
- Streaming Sortformer 4spk-v2:
  - Licence CC-BY-4.0.
  - "Can detect a maximum of 4 speakers; performance degrades on recordings with 5 and more speakers."
  - Trained "primarily in English", with some AISHELL-4 and AliMeeting data.
  - Requires NeMo and PyTorch.
  - No CPU timing is given. A C++ runtime (NeMo-Speech.cpp) is mentioned.
  — [Sortformer 4spk-v2 card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2)
- nemo-toolkit 3.0.0 was uploaded 2026-08-07. It requires Python ≥3.10 and `torch>=2.6.0`, plus many extras. — [PyPI nemo-toolkit](https://pypi.org/project/nemo-toolkit/)
- **Third-party ONNX exports** of Sortformer 4spk v2/v2.1 exist (none official from NVIDIA):
  - soniqo: ONNX Runtime CPU, ships a config with cache and chunk sizes.
  - Scrybl: NeMo export path, opset 17.
  - Recogment: dynamic and static axes.
  - DimQ1: INT4 CPU (ORT ≥1.18) and INT8 (129 MB).
  - Cache geometry is export-specific (soniqo warning).
  — [soniqo](https://huggingface.co/soniqo/Sortformer-Diarization-4spk-ONNX); [Scrybl](https://huggingface.co/Scrybl/diar_streaming_sortformer_4spk-v2.1); [Recogment](https://huggingface.co/Recogment/sortformer-4spk-v2-onnx); [DimQ1](https://huggingface.co/DimQ1/sortformer-4spk-v2-onnx-int4-cpu)
- Nemotron-3-Diarization:
  - Up to 8 speakers, about 100M parameters (99.2M in safetensors).
  - OpenMDW License 1.1: "ready for commercial or non-commercial use".
  - Training data includes English, Mandarin, **Hindi, Kannada, Telugu, Bengali**.
  - The NeMo Speech install "requires Python 3.12 or later" plus PyTorch.
  - No ONNX mentioned. The listed hardware is NVIDIA GPUs.
  — [Nemotron-3-Diarization card](https://huggingface.co/nvidia/Nemotron-3-Diarization)

**3D-Speaker**
- Python ≥3.8 and PyTorch ≥1.10. Models download through the `modelscope` package. An ONNX Runtime inference directory has existed since 2024.4. The most recent dated README news is 2024.12, so treat the README as possibly stale. — [3D-Speaker GitHub](https://github.com/modelscope/3D-Speaker)
- Its CAM++ and ERes2Net models are already converted to ONNX in the sherpa-onnx release, which avoids the torch/modelscope runtime. — [sherpa-onnx speaker-recognition release](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models)

**WhisperX**
- Version 3.8.6 was uploaded 2026-05-25. Licence BSD-2-Clause. Requires Python 3.10–3.13, `torch~=2.8.0`, `pyannote-audio>=4.0.0`, `transformers`, `faster-whisper` and `ctranslate2`. Diarization needs an HF token and acceptance of the community-1 conditions. CPU mode is supported (`--device cpu --compute_type int8`). — [PyPI whisperx](https://pypi.org/project/whisperx/); [whisperX GitHub](https://github.com/m-bain/whisperX)

**Summary matrix**

| Option | Online? | Torch at runtime? | Install weight | Code licence | Weights licence / gating | Max speakers | Overlap | Last release |
|---|---|---|---|---|---|---|---|---|
| sherpa-onnx diarization | No (offline API) | No | ~15.5 MB wheels + 7 MB seg + 26–40 MB emb | Apache-2.0 | seg 3.0: MIT (HF copy gated; sherpa GitHub copy direct); emb: per model (CC BY 4.0 / Apache) | unbounded clustering; ≤3 per 10 s chunk | 2-way via powerset seg | 2.0.3, 2026-11-22 |
| sherpa-onnx VAD + speaker-ID | Yes (utterance-level, official example) | No | same | Apache-2.0 | per model | gallery size | none (one label per VAD segment) | 2.0.3 |
| diart | Yes (0.5–5 s) | Yes | torch + pyannote.audio 3.x | MIT | pyannote gated (HF token) | not stated | yes | 0.9.2, 2025-02-12 |
| pyannote community-1 | No | Yes (torch≥2.8) | torch (539 MB wheel) + lightning etc. | MIT | CC-BY-4.0, gated, HF token | auto | yes + exclusive mode | 4.1.1, 2026-11-19 |
| Streaming Sortformer 4spk-v2 | Yes (0.32–30 s) | Yes (NeMo), or unofficial ONNX | heavy (NeMo) | Apache-2.0 (NeMo) | CC-BY-4.0 | 4 | yes (multi-label) | NeMo 3.0.0, 2026-08 |
| Nemotron-3-Diarization | Yes (0.32–30 s) | Yes (NeMo, Py≥3.12) | heavy | Apache-2.0 (NeMo) | OpenMDW-1.1 (commercial OK) | 8 | yes | 2026-09-23 |
| 3D-Speaker diarization | No | Yes | torch + modelscope | Apache-2.0 | Apache-2.0 | auto | optional OD module | README news 2024.12 |
| WhisperX | No | Yes (torch 2.8) | very heavy | BSD-2 | community-1 (gated) | min/max params | via pyannote | 3.8.6, 2026-05-25 |

Each row's sources are the per-toolkit citations above.

### Inferences
- With a 3-day budget and a torch-free python:3.11-slim image, sherpa-onnx is the clear base. A single `pip install sherpa-onnx` pulls about 15 MB, ships Python 3.11 manylinux wheels, and provides VAD, embeddings, an embedding manager and offline diarization in one library.
- diart is effectively frozen on the pyannote.audio 3.x / numpy 1.x ecosystem. Using it in late 2026 means pinning old torch/pyannote stacks and dealing with HF gating, which is high risk for a 3-day build.
- Sortformer's 4-speaker cap covers the shopkeeper plus 3 customers, but not the stated worst case of 1 + 4 = 5 speakers. Arrival-order labels also don't map to "shopkeeper" without an extra embedding step.
- Nemotron-3-Diarization is the most interesting fit on paper (8 speakers, Indian-language training data, 0.32–1.04 s latency, commercial licence). It is blocked by Python ≥3.12 + NeMo + torch, has no documented CPU numbers and no official ONNX. It's worth revisiting only if the Python 3.11 / no-torch constraints are relaxed.
- Licence hygiene: avoid reverb-diarization (non-commercial). For a product, the CC BY 4.0 WeSpeaker/VoxCeleb weights and the CC-BY-4.0 community-1 weights need attribution.

### Gaps
- No official CPU latency figures exist for community-1, Sortformer or Nemotron on CPU. The sherpa-onnx RTF table doesn't name its hardware.
- I didn't measure the CPU-only torch wheel size, which is smaller than the 539 MB default PyPI wheel.
- I didn't verify whether third-party Sortformer ONNX exports keep streaming quality equal to NeMo, or how much glue code they need.
- I didn't verify diart's default `max_speakers` value.

## Q3. Voice activity detection options for cutting utterances: Silero VAD (ONNX), TEN VAD, WebRTC VAD

### Takeaway
Silero VAD v6 is the safest default: MIT, ONNX, under 1 ms per 32 ms chunk on one CPU thread, and the best multi-domain accuracy in its own benchmark. It is built into sherpa-onnx, so you can use it with no torch. TEN VAD is a credible alternative that claims faster speech-to-silence transitions, which matters for the about-1 s end-of-utterance budget. However, its licence adds an "Agora non-compete" condition and its accuracy claims are self-reported. WebRTC VAD is fast but clearly worse at separating speech from noise, which is a problem in a noisy shop.

### Cited Findings
- **Silero VAD**
  - LICENSE file is MIT ("Copyright (c) 2020-present Silero Team"). A README badge shows "CC BY-NC 4.0", which is inconsistent; the LICENSE file is authoritative. — [silero-vad LICENSE](https://github.com/snakers4/silero-vad/blob/master/LICENSE); [silero-vad README](https://github.com/snakers4/silero-vad)
  - Chunks are "30+ ms" and each one takes "less than 1ms to be processed on a single CPU thread". Supports 8 and 16 kHz, trained on more than 6000 languages, ONNX "may even run up to 4-5x faster". — [silero-vad README](https://github.com/snakers4/silero-vad)
  - The `silero-vad` 6.3 pip package (uploaded 2026-11-23) **requires `torch>=1.12.0`**. The `[onnx-cpu]` extra adds `onnxruntime>=1.16.1`, but torch stays a hard requirement. For torch-free use, run the .onnx file directly with onnxruntime (onnxruntime 1.32.0 cp311 wheel is 27.8 MB) or use sherpa-onnx's built-in Silero VAD. — [PyPI silero-vad](https://pypi.org/project/silero-vad/); [PyPI onnxruntime](https://pypi.org/project/onnxruntime/); [speaker-identification-with-vad.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification-with-vad.py)
  - sherpa-onnx VAD config used for live speaker ID: `min_silence_duration=0.25`, `min_speech_duration=0.25`, 16 kHz, `VoiceActivityDetector(vad_config, buffer_size_in_seconds=100)`. Segments under 0.5 s are skipped before embedding. — [speaker-identification-with-vad.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification-with-vad.py)
  - Silero's own benchmark (ROC-AUC on 31.25 ms frames, Multi-Domain set): **WebRTC 0.73, Silero v4 0.91, v5 0.96, v6 0.97, TEN VAD 0.93, FireRed 0.94**, unnamed commercial 0.93. AISHELL-4 (meetings): WebRTC 0.74, Silero v6 0.94, TEN 0.92. Noise-only false-alarm robustness (ESC-50 accuracy): WebRTC 0, Silero v6 0.87. The benchmark is Silero's, so vendor bias is possible. — [Silero Quality Metrics wiki](https://github.com/snakers4/silero-vad/wiki/Quality-Metrics)
  - Silero's wiki says WebRTC is "extremely fast and pretty good at separating noise from silence, but pretty poor at separating speech from noise". — [Silero Quality Metrics wiki](https://github.com/snakers4/silero-vad/wiki/Quality-Metrics)
- **TEN VAD**
  - 16 kHz only, hop 160 or 256 samples (10 or 16 ms). RTF about 0.009–0.016 on desktop and laptop CPUs. Library about 306 KB on Linux, versus Silero's 2.2 MB ONNX. ONNX model released June 2025 (needs ORT ≥1.17.1). Prebuilt for Linux x64, Windows, macOS, Android, iOS and WASM. — [TEN VAD GitHub](https://github.com/TEN-framework/ten-vad)
  - Self-reported claims: "superior precision compared to both" WebRTC and Silero. It also says Silero can lag by "several hundred milliseconds" at speech-to-non-speech transitions and miss short pauses. The default 0.5 threshold "needs to be tuned". — [TEN VAD GitHub](https://github.com/TEN-framework/ten-vad)
  - PyPI `ten-vad` 1.0.6.10 (uploaded 2026-11-27) depends only on numpy (1.29 MB wheel). TEN says it was integrated into sherpa-onnx in July 2025. The sherpa-onnx JS API shows a `tenVad` config field. — [PyPI ten-vad](https://pypi.org/project/ten-vad/); [sherpa-onnx JS VAD API](https://k2-fsa.github.io/sherpa/onnx/javascript-api/examples/api_vad.html)
  - Licence: Apache 2.0 "with additional conditions". "You may not Deploy the ten-vad in a way that competes with Agora's offerings". You may deploy it "solely to create and enable deployment of your Application(s)". Commercial use is allowed under those conditions. Includes BSD-2/3 code (LPCNet-derived pitch estimator). — [TEN VAD LICENSE](https://github.com/TEN-framework/ten-vad/blob/main/LICENSE)
- **WebRTC VAD**
  - Frames must be 10, 20 or 30 ms. 16-bit mono PCM at 8/16/32/48 kHz. Aggressiveness 0–3. — [py-webrtcvad](https://github.com/wiseman/py-webrtcvad)
  - The original `webrtcvad` 2.0.10 was released 2017-01-07 and is unmaintained. The `webrtcvad-wheels` fork 2.0.14.post1 was uploaded 2026-10-02. Both are MIT per PyPI. — [PyPI webrtcvad](https://pypi.org/project/webrtcvad/); [PyPI webrtcvad-wheels](https://pypi.org/project/webrtcvad-wheels/)

### Inferences
- End-of-utterance latency is governed mostly by the VAD's min-silence (hangover) setting, not by compute. sherpa-onnx's 0.25 s `min_silence_duration`, plus sub-millisecond VAD inference and one embedding pass, should fit comfortably within the ~1 s budget. This is inferred; embedding latency on the target laptop still needs measuring.
- The 0.5 s minimum-segment skip in the sherpa example conflicts with very short utterances such as "haan" or "do". Those should be attached to the previous or next speaker heuristically, or labelled "uncertain", rather than embedded.
- TEN VAD's faster transition claim is attractive for back-and-forth bargaining with short pauses. Since it's self-reported, A/B it against Silero on a few recorded counter sessions before switching. Also review the Agora non-compete clause for licence comfort.

### Gaps
- I found no independent, third-party head-to-head VAD benchmark on Indian-language or noisy retail audio.
- I didn't confirm that sherpa-onnx's **Python** `VadModelConfig` exposes a `ten_vad` field. It is only confirmed in the JS docs.

## Q4. Published DER on AMI / DIHARD / VoxConverse / AISHELL-4, plus evidence on short-turn conversational speech and Indian-language data (DISPLACE)

### Takeaway
On standard benchmarks, offline open systems sit around 11–23% DER: pyannote community-1, 3D-Speaker, and Sortformer at long latency. Online diart degrades by about 3–9 DER points versus offline toplines. Streaming Sortformer loses almost nothing going from 10 s to 1 s latency. On DISPLACE (Indian multilingual, code-mixed, 3–5 speakers, far-field), even the winning heavily-tuned offline ensemble only reached about 27% DER. The biggest single gain came from fine-tuning a pyannote-style powerset segmentation model on in-domain data (30.6% to 27.3%).

### Cited Findings
- **pyannote** (DER %, no collar, overlap included; columns are 3.1 / community-1 / premium precision-2):

  | Benchmark | 3.1 | community-1 | precision-2 |
  |---|---|---|---|
  | AMI IHM | 18.8 | 17.0 | 12.9 |
  | AMI SDM | 22.7 | 19.9 | 15.6 |
  | DIHARD 3 full | 21.4 | 20.2 | 14.7 |
  | VoxConverse v0.3 | 11.2 | 11.2 | 8.5 |
  | AISHELL-4 | 12.2 | 11.7 | 11.4 |
  | AliMeeting ch1 | 24.5 | 20.3 | 15.2 |
  | CALLHOME p2 | 28.5 | 26.7 | 16.6 |
  | MSDWild | 25.4 | 22.8 | 17.3 |

  — [pyannote-audio GitHub benchmark (2025-09)](https://github.com/pyannote/pyannote-audio); [community-1 card](https://huggingface.co/pyannote/speaker-diarization-community-1)
- **3D-Speaker** (offline): AISHELL-4 10.30, AliMeeting 19.73, AMI_SDM 21.76, VoxConverse 11.75. Its comparison table lists pyannote.audio at 12.2 / 24.4 / 22.4 / 11.3 and DiariZen_WavLM at 11.7 / 17.6 / 15.4 / 28.39. — [3D-Speaker GitHub](https://github.com/modelscope/3D-Speaker)
- **diart / online pyannote** (Coria et al. 2021, DER %):

  | System | Latency | DIHARD III | AMI | VoxConverse | DIHARD II |
  |---|---|---|---|---|---|
  | Online | 5 s | 25.0 | 27.5 | 16.8 | 34.1 |
  | Online | 1 s | 27.6 | 30.4 | 20.1 | 35.1 |
  | Offline VBx + overlap-aware reseg. (topline) | ∞ | 19.3 | 19.9 | 11.1 | 26.3 |

  These used the 2021 pyannote segmentation, and newer models may differ. — [arXiv:2109.06483](https://ar5iv.labs.arxiv.org/html/2109.06483)
- **Streaming Sortformer-AOSC** (post-processed DER %):

  | Latency | DIHARD III | CALLHOME |
  |---|---|---|
  | 0.32 s | 19.32 | 11.50 |
  | 1.04 s | 18.97 | 10.79 |
  | 10 s | 19.02 | 10.09 |

  At 1.04 s, DIHARD III is 13.32 for ≤4 speakers and **42.61 for ≥5 speakers**. It beats LS-EEND (19.61 / 12.11 at 1 s) and EEND-GLA-Large+BW-STB (20.73 / 14.29). — [arXiv:2507.18446](https://arxiv.org/html/2507.18446v1)
- The Sortformer 4spk-v2 card at 30.4 s latency reports DIHARD III full 19.68 (18.85 post-processed), ≤4 speakers 14.63 / 13.45, CALLHOME-p2 10.50 / 9.54. — [Sortformer card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2)
- **Nemotron-3-Diarization** (full-set DER %; latency profiles 30.4 / 1.04 / 0.64 / 0.32 s):

  | Benchmark | 30.4 s | 1.04 s | 0.64 s | 0.32 s |
  |---|---|---|---|---|
  | DIHARD III | 12.73 | 13.18 | 13.28 | 13.55 |
  | CALLHOME-p2 | 9.10 | 10.29 | 10.66 | 11.32 |
  | AMI SDM | 11.14 | 12.80 | 13.06 | 12.95 |

  AMI, AliMeeting and NOTSOFAR use forced-alignment references, so they are not directly comparable with other papers. — [Nemotron-3-Diarization card](https://huggingface.co/nvidia/Nemotron-3-Diarization)
- **DISPLACE 2024 dataset** (Interspeech 2024): 9 Indian languages plus Indian English, 237 sessions, 666 speakers, 3–5 participants per session, 30–60 min each. Far-field omnidirectional plus close-talk lapel mics, natural overlaps, code-mixing, reverberation and noise. About 158 h total (38 h annotated). — [DISPLACE 2024 overview, arXiv:2406.09494](https://arxiv.org/abs/2406.09494)
- **DISPLACE 2024 baseline**: SAD, then 1.5 s / 250 ms-shift x-vectors (ETDNN), then PLDA, spectral clustering, VB resegmentation and an overlap detector. The overview reports 2024 baseline 25.45% dev / 29.96% eval. — [arXiv:2406.09494](https://arxiv.org/html/2406.09494v1). This **conflicts** with the TalTech-IRIT-LIS paper, which lists the baseline at 34.76% on eval data, possibly a different eval phase or subset. — [arXiv:2407.12743](https://arxiv.org/html/2407.12743v1)
- **DISPLACE 2024 Track 1 winner (TalTech-IRIT-LIS, "ranked first")**:
  - Off-the-shelf powerset pyannote-style (WavLM-base, Kmax=3, WeSpeaker ResNet34, AHC): 30.57%. **Fine-tuned on the DISPLACE dev set: 27.34%**.
  - PixIT (joint separation + diarization, WavLM-large, ECAPA): 30.05%, then 29.44% with embeddings from separated sources.
  - DOVER-Lap ensemble: about 27.1% (27.08%).
  - Raising the max-speaker cap from 5 to 7 helped (29.09 to 27.29).
  — [arXiv:2407.12743](https://arxiv.org/html/2407.12743v1)
- Other top DISPLACE 2024 teams: T2 used ResNet-152 embeddings with spectral clustering + VBx and a 7-model fusion with pyannote overlap detection. T3 improved SAD/OD (MarbleNet + pyannote SAD) and used multiscale TitaNet-L with spectral clustering. 11 teams took part and 8 beat the baseline. — [arXiv:2406.09494](https://arxiv.org/html/2406.09494v1)
- DISPLACE 2023 (first edition): best baseline about 32% DER on Phase-2 eval (AHC / spectral clustering). — [DISPLACE 2023, arXiv:2303.00830](https://arxiv.org/pdf/2303.00830)
- I found **no "DISPLACE 2025"**. The successor is **DISPLACE-M (2026)**: medical dialogues between frontline health workers and care seekers, spontaneous, noisy and overlapping. About 40 h dev and 15 h eval. Tracks are SD (DER), ASR (tcpWER), topic ID and summarization. Phase-I ran Jan 1 – Feb 27, 2026, and the paper is submitted to Interspeech 2026. The abstract gives no baseline numbers. — [DISPLACE-M, arXiv:2603.02813](https://arxiv.org/abs/2603.02813)
- **Short utterances hurt embeddings**:
  - ERes2NetV2 EER on VoxCeleb1-O: 0.61% full-length, 0.98% at 3 s, 1.48% at 2 s. — [arXiv:2406.02167](https://arxiv.org/abs/2406.02167)
  - WeSpeaker says its large-margin "_LM" models "may perform better on audio longer than about 3 s". — [WeSpeaker pretrained.md](https://github.com/wenet-e2e/wespeaker/blob/master/docs/pretrained.md)
  - Unverified (search-result summary only, full text not read): an ECAPA-TDNN baseline is reported at about 18.4% EER on 1 s segments, about 10.3% when trained on 1 s clips. — [arXiv:2609.25007](https://arxiv.org/abs/2609.25007)
- Full-length EER of 3D-Speaker embeddings (VoxCeleb1-O / CN-Celeb): CAM++ (7.2M params) 0.65% / 6.78%, ERes2NetV2 (17.8M) 0.61% / 6.14%. — [3D-Speaker GitHub](https://github.com/modelscope/3D-Speaker)

### Inferences
- DISPLACE shows that code-mixed Indian conversation with overlap and far-field mics is hard even for offline ensembles (about 27% DER). For the kirana app, do not expect benchmark-level numbers from a zero-shot online system. Plan a quick in-domain threshold calibration on a few recorded counter sessions; DISPLACE's biggest win was in-domain adaptation.
- The kirana scenario is easier than DISPLACE in some ways: one laptop mic close to the shopkeeper, 2–5 speakers, short sessions, and a known enrolled speaker. It is harder in others: 1–3 s turns, which sit in the regime where embedding EER degrades noticeably, plus crosstalk.
- Speaker embeddings are generally treated as language-agnostic acoustics, so code-mixing should affect diarization less than ASR. This is an inference: none of the sources quantified the cross-lingual embedding drop for Tamil/Hindi/English. The CN-Celeb EERs (6–7%, versus under 1% on VoxCeleb) show that domain shift matters a lot.
- Sortformer's collapse at 5+ speakers (42.61 DER) is a concrete warning against fixed-capacity end-to-end models when the 1 + 4 customer case is possible.

### Gaps
- I couldn't retrieve the official DISPLACE 2024 leaderboard with per-team eval DERs; they appear only in a figure.
- I found no published DER for any open system on short-turn, retail or point-of-sale conversational speech, nor on Tamil-specific diarization.
- No controlled 1 s EER comparison of CAM++ vs ResNet34 vs TitaNet vs ERes2NetV2 was found.
- No published evaluation of sherpa-onnx's ONNX pipeline DER on AMI/DIHARD was found. Only RTF is reported.

## Q5. Practical recipe for "enroll one known speaker + detect new speakers online" (gallery-based speaker ID vs full diarization), with thresholds

### Takeaway
Practitioners and the literature converge on utterance-level speaker identification against a growing gallery. Use a cosine score against each enrolled or known centroid, with one threshold to accept a match and a looser or deferred rule to create a new speaker. Register a new speaker only after several mutually consistent embeddings, to avoid "phantom" customers. sherpa-onnx's official `speaker-identification-with-vad.py` implements the enrolled-gallery half (threshold default 0.6). The new-speaker growth logic, which follows diart's δ_new idea, has to be added by hand. Documented thresholds are model-specific defaults (0.5–0.6 in sherpa-onnx, 0.25 in SpeechBrain ECAPA) and must be calibrated on your own audio.

### Cited Findings
- **sherpa-onnx enrolled-gallery recipe** (official example):
  - Enrollment file: one `name wav` pair per line. "If the text file contains multiple wave files for the same speaker, then the embeddings of these files are averaged."
  - API: `manager = SpeakerEmbeddingManager(extractor.dim)`, `manager.add(name, embedding)`, `manager.search(embedding, threshold=args.threshold)`, returning "unknown" if no match.
  - `--threshold` default **0.6**. Silero VAD `min_silence=0.25`, `min_speech=0.25`. Segments under 0.5 s are skipped.
  - Suggested model in the docstring: `wespeaker_zh_cnceleb_resnet34.onnx`, with English variants available.
  — [speaker-identification-with-vad.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification-with-vad.py)
- **sherpa-onnx offline clustering threshold** default 0.5 (used only when the speaker count is unknown). Lower means more speakers. — [offline-speaker-diarization.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/offline-speaker-diarization.py)
- **SpeechBrain ECAPA** `verify_batch` default `threshold=0.25` on cosine similarity, with `score > threshold` meaning same speaker. — [SpeechBrain speaker inference source](https://speechbrain.readthedocs.io/en/latest/_modules/speechbrain/inference/speaker.html). SpeechBrain maintainers advise adjusting it and testing "with the data you're going to be using". — [SpeechBrain discussion #2148](https://github.com/speechbrain/speechbrain/discussions/2148)
- **diart tuned new-speaker parameters** (per-dataset optimum, from the README; distances are on diart's internal metric):

  | Dataset | τ_active | ρ_update | δ_new |
  |---|---|---|---|
  | DIHARD III | 0.555 | 0.422 | 1.517 |
  | AMI | 0.507 | 0.006 | 1.057 |
  | VoxConverse | 0.576 | 0.915 | 0.648 |
  | DIHARD II (1 s latency) | 0.619 | 0.326 | 0.997 |

  — [diart README](https://github.com/juanmc2005/diart). The paper defines δ_new as "the distance threshold for new speakers" and ρ_update as the minimum activity duration before an embedding may update a centroid. — [arXiv:2109.06483](https://ar5iv.labs.arxiv.org/html/2109.06483)
- **Avoid phantom speakers**: "distance-only" registration lets noise and turn boundaries split one person into several. The proposed fix keeps unregistered embeddings in a candidate pool and registers a speaker only once a candidate collects enough mutually compatible embeddings. Output for undecided candidates is held back. Results: macro speaker-count error falls from 225% to 21%, DER from 17.59% to 15.95%, with +0.109 s mean added latency. — [Toward accurate speaker inventories for online diarization, arXiv:2610.11278](https://arxiv.org/abs/2610.11278)
- **Conservative growth**: increase the speaker count cautiously, remove a speaker if a later check finds the increase was wrong, and allow multiple centroids per speaker. — [arXiv:2211.04768](https://arxiv.org/abs/2211.04768)
- From search-result summaries (abstract-level, not read in full):
  - Online new-speaker ID with short segments uses score-threshold voting, and adds unknowns to the database as new classes. — [arXiv:2003.03432](https://arxiv.org/abs/2003.03432)
  - Cosine scoring is poorly calibrated when the number of enrollment utterances varies. — [arXiv:2302.09523](https://arxiv.org/abs/2302.09523)
  - One global threshold competing against the full gallery makes rejection harder. — [arXiv:2610.11272](https://arxiv.org/abs/2610.11272)
- Third-party patent practice: a higher threshold for identification and a lower one for creating a new speaker model. — [USPTO 10832685](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10832685)
- pyannote's open library has no voiceprint or enrollment feature. "Voiceprinting" is a pyannoteAI premium feature. — [pyannote-audio GitHub](https://github.com/pyannote/pyannote-audio)

### Inferences
Recommended design for the kirana app: build it yourself on sherpa-onnx, no torch, about 1–2 days of work.

1. **Audio in**: 16 kHz mono from the laptop mic, streamed in about 32 ms chunks into `sherpa_onnx.VoiceActivityDetector` (Silero). Start with `min_silence_duration` 0.25–0.4 s and `min_speech_duration` 0.25 s. Optionally A/B TEN VAD.
2. **Embedding**: per VAD segment, compute one embedding with an ONNX model from the sherpa release. Candidates are `3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx` or the zh_en "advanced" CAM++ (about 28–30 MB, Apache-2.0, fast), `wespeaker_en_voxceleb_resnet34.onnx` (the non-LM variant, since LM is tuned for >3 s audio; CC BY 4.0), or `nemo_en_titanet_small.onnx` (fastest in sherpa's RTF table). L2-normalise. For segments over about 3 s, optionally embed 1.5 s sub-windows to catch speaker changes inside a VAD segment.
3. **Shopkeeper enrollment**: record 3–5 clips of 3–5 s each, in shop conditions and code-mixed speech, and store the averaged embedding (sherpa averages multiple enrollment wavs). Keeping all clip embeddings and taking the max-similarity also works.
4. **Assignment rule** (two thresholds, calibrated):
   - If score to the shopkeeper is at least T_accept, label it shopkeeper.
   - Otherwise, take the best match among active customer centroids. If that score is at least T_accept, assign it to that customer and update the centroid with a running mean only if the segment is over about 1 s (this mirrors ρ_update).
   - If the score is below T_new against everyone, put the segment into a candidate pool rather than immediately creating a customer.
   - Create "Customer N" once 2 or more candidate embeddings agree with each other (pairwise score at least T_accept), or after a single long (≥2 s), clean segment.
   - Scores between T_new and T_accept are labelled "uncertain / most likely X".
   - Start from sherpa's 0.6 (search) / 0.5 (clustering) defaults for its models, or 0.25 for SpeechBrain-style ECAPA. Then sweep thresholds on 10–20 minutes of recorded counter audio and choose them by target false-accept and false-reject rates.
5. **Short and overlapped utterances**: segments under 0.5 s (sherpa's own cutoff) carry little speaker information. Attach them to the adjacent speaker or mark them "unknown". For overlap, the VAD + embedding approach yields one label per segment, usually the dominant voice. If overlap flags are needed, run sherpa's pyannote segmentation-3.0 ONNX (powerset, up to 2 overlapping) on the segment plus context. That model has been run by sherpa-onnx offline. Using it standalone online is custom work.
6. **Session hygiene**: expire customer centroids after a configurable idle gap (for example, minutes without a match) so the gallery stays at 1 shopkeeper plus a few recent customers. This keeps open-set errors down, since one global threshold has to compete against the whole gallery.
7. **Latency budget** (estimated, needs measuring): VAD hangover of about 0.25–0.4 s, plus embedding of a 1–3 s clip on CPU (sherpa's whole-pipeline RTF of about 0.11–0.30 suggests well under 0.5 s), plus a negligible cosine search. That should fit the ~1 s target.

Why not full diarization? Offline pipelines (sherpa OfflineSpeakerDiarization, pyannote, 3D-Speaker) would need re-running on a growing buffer and would relabel past speakers. Streaming end-to-end models (diart, Sortformer) bring torch and NeMo, gating or speaker caps, and still need an embedding layer to tie a label to the enrolled shopkeeper. A hybrid is possible later: periodically re-run sherpa's offline diarization over the last N minutes to correct past labels for analytics, while the live path stays gallery-based.

### Gaps
- None of the sources document recommended cosine thresholds for specific sherpa-onnx ONNX embedding models (CAM++, ResNet34, TitaNet) on short (1–3 s) or Indian-language speech. The 0.6, 0.5 and 0.25 values are toolkit defaults, not calibrated recommendations.
- I didn't find a published per-utterance CPU latency for sherpa-onnx embedding extraction on 1–3 s clips. It must be measured on the target laptop.
- I didn't find open-source evaluations of enrolled-speaker detection accuracy for Tamil/Hindi/English code-mixed speech. The ModelScope CAM++ default verification threshold could not be found.
