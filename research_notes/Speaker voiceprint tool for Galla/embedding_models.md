# Open-source speaker-embedding ("voiceprint") models for CPU/ONNX use: kirana counter speaker ID

Scope: models that turn a 1–5 s clip into a fixed vector for cosine scoring, runnable in `python:3.11-slim` on CPU via ONNX (no PyTorch at runtime). Research date: 27 Nov 2026.

**Source labelling:**
- **Official** means the model authors' own repo, paper or model card.
- **Third-party** means community exports or independent papers.
- **Own measurement** means numbers I produced for this research on 27 Nov 2026. I ran sherpa-onnx 2.0.3 inside a `python:3.11-slim` container (Debian 13.8, glibc 2.41, linux/aarch64) under Docker Desktop on an Apple M4. Settings: `num_threads=1`, 5 warm-up runs then the median of 20 runs. The audio was the sherpa-onnx sample `leijun-test-sr-1.wav` tiled and cut to 1, 3 and 5 s. These are indicative only: an x86 laptop will differ, and the speaker sanity check used just 2 Mandarin speakers.

## 1. Main candidates and their accuracy (EER / minDCF on VoxCeleb1-O/E/H, CN-Celeb)

### Takeaway
The best accuracy-for-size models are the CAM++ / ERes2Net / ERes2NetV2 family from Alibaba's 3D-Speaker and the WeSpeaker ResNets, with NeMo TitaNet close behind. All of them reach roughly 0.5–0.9% EER on VoxCeleb1-O with full-length test audio.

The 3D-Speaker models trained on about 200k Mandarin speakers (or Mandarin+English) are much stronger on CN-Celeb: 3.8–6.0% EER, against 6.1–8% for VoxCeleb-only training. Two things matter more than these leaderboard gaps:
- **Short clips:** EER roughly doubles at 2–3 s.
- **Language or dialect mismatch.**

### Cited Findings

**3D-Speaker (Alibaba DAMO, official numbers)**
- The repo's headline table gives params and EER (VoxCeleb1-O / CN-Celeb / 3D-Speaker test) for models trained on each benchmark's own training set — [3D-Speaker README](https://github.com/modelscope/3D-Speaker):

  | Model | Params | VoxCeleb1-O | CN-Celeb | 3D-Speaker |
  |---|---|---|---|---|
  | Res2Net | 4.03M | 1.56% | 7.96% | 8.03% |
  | ResNet34 | 6.34M | 1.05% | 6.92% | 7.29% |
  | ECAPA-TDNN | 20.8M | 0.86% | 8.01% | 8.87% |
  | ERes2Net-base | 6.61M | 0.84% | 6.69% | 7.21% |
  | CAM++ | 7.2M | 0.65% | 6.78% | 7.75% |
  | ERes2NetV2 | 17.8M | 0.61% | 6.14% | 6.52% |
  | ERes2Net-large | 22.46M | 0.52% | 6.17% | 6.34% |

- CAM++ on VoxCeleb1-O (train set VoxCeleb2-dev, 5,994 speakers): 7.18M params; EER 0.73% / minDCF 0.091; with large-margin fine-tuning ("-lm") 0.65% / 0.086 — [3D-Speaker egs/voxceleb/sv-cam++](https://github.com/modelscope/3D-Speaker/tree/main/egs/voxceleb/sv-cam%2B%2B).
- ERes2Net on VoxCeleb1-O — [egs/voxceleb/sv-eres2net](https://github.com/modelscope/3D-Speaker/tree/main/egs/voxceleb/sv-eres2net):
  - ERes2Net-base (6.61M): 0.97% / 0.090; -lm 0.84% / 0.088.
  - ERes2Net-large (22.4M): 0.57% / 0.058; -lm 0.52% / 0.055.
- ERes2NetV2 (17.8M) on VoxCeleb1-O: 0.68% / 0.065; -lm 0.61% / 0.054; 192-dim embedding — [egs/voxceleb/sv-eres2netv2](https://github.com/modelscope/3D-Speaker/tree/main/egs/voxceleb/sv-eres2netv2).
- CAM++ trained on CN-Celeb (CN-Celeb-dev + CN-Celeb2, 2,973 speakers): CN-Celeb-eval EER 6.78%, minDCF 0.393 — [egs/cnceleb/sv-cam++](https://github.com/modelscope/3D-Speaker/tree/main/egs/cnceleb/sv-cam%2B%2B).
- CAM++ paper, Table 1 (EER / minDCF):

  | Model | Params | VoxCeleb1-O | VoxCeleb1-E | VoxCeleb1-H | CN-Celeb test |
  |---|---|---|---|---|---|
  | CAM++ | 7.18M | 0.73 / 0.0911 | 0.89 / 0.0995 | 1.76 / 0.1729 | 6.78 / 0.3830 |
  | ECAPA-TDNN | 14.66M | 0.89 | 1.07 | 1.98 | 7.45 |
  | ResNet34 | 6.70M | 0.97 | 1.03 | 1.88 | 6.97 |

  Source: [CAM++ paper, arXiv 2303.00332](https://arxiv.org/abs/2303.00332).
- **200k-speaker industrial models (ModelScope cards, CN-Celeb test EER):**
  - CAM++ (about 200k speakers): 4.32% — [ModelScope iic/speech_campplus_sv_zh-cn_16k-common](https://modelscope.cn/models/iic/speech_campplus_sv_zh-cn_16k-common).
  - ERes2NetV2 (about 200k speakers): 3.81% — [ModelScope iic/speech_eres2netv2_sv_zh-cn_16k-common](https://modelscope.cn/models/iic/speech_eres2netv2_sv_zh-cn_16k-common).
  - CAM++ "zh_en advanced" (large Mandarin + English speaker data): CN-Celeb 5.98% / minDCF 0.3805, VoxCeleb1-O 1.16% / 0.1271 — [ModelScope iic/speech_campplus_sv_zh_en_16k-common_advanced](https://modelscope.cn/models/iic/speech_campplus_sv_zh_en_16k-common_advanced).
- **ERes2NetV2 and short clips:** the model is explicitly designed for short-duration verification. On VoxCeleb1-O it reports EER 0.61% on full-length trials, 0.98% on 3 s trials and 1.48% on 2 s trials — [ERes2NetV2, arXiv 2406.02167](https://arxiv.org/abs/2406.02167).
- On the 3D-Speaker test set, ERes2NetV2-lm scores 6.52% cross-device, 8.88% cross-distance and 11.34% cross-dialect. ERes2Net-large scores 6.55 / 9.45 / 11.01. ECAPA-TDNN scores 8.87 / 12.26 / 14.53 — [egs/3dspeaker/sv-eres2netv2](https://github.com/modelscope/3D-Speaker/tree/main/egs/3dspeaker/sv-eres2netv2).

**WeSpeaker (official numbers)**
- Results come from the [WeSpeaker VoxCeleb v2 README](https://github.com/wenet-e2e/wespeaker/blob/master/examples/voxceleb/v2/README.md).
- Scoring is cosine after subtracting the mean VoxCeleb2-dev embedding. AS-Norm and QMF are optional score-normalisation and calibration steps on top. Rows below are vox1-O / E / H cleaned EER %, LM = large-margin fine-tuned:

  | Model | Params | FLOPs | No LM, no AS-Norm | LM, no AS-Norm | LM + AS-Norm | LM + AS-Norm + QMF |
  |---|---|---|---|---|---|---|
  | ResNet34-TSTP-emb256 | 6.63M | 4.55G | 0.867 / 1.049 / 1.959 | 0.797 / 0.937 / 1.695 | — | 0.659 / 0.821 / 1.437 |
  | ResNet221-TSTP-emb256 | 23.79M | 21.29G | — | 0.580 / 0.729 / 1.351 | 0.505 / 0.676 / 1.213 | — |
  | ResNet293-TSTP-emb256 | 28.62M | 28.10G | — | 0.532 / 0.707 / 1.311 | — | 0.425 / 0.641 / 1.146 |
  | CAM++ | 7.18M | 1.15G | — | 0.707 / 0.845 / 1.664 | — | — |
  | ECAPA_TDNN c512-emb192 | 6.19M | — | — | 0.878 / 1.072 / 2.007 | — | — |
  | ECAPA_TDNN c1024-emb192 | 14.65M | — | — | 0.798 / 0.993 / 1.883 | — | — |

- WeSpeaker's SimAM_ResNet34 (pre-trained on VoxBlink2, 25.2M params, LM) scores 0.415 / 0.615 / 1.121; SimAM_ResNet100 (50.2M) scores 0.229 / 0.458 / 0.868 — [same README](https://github.com/wenet-e2e/wespeaker/blob/master/examples/voxceleb/v2/README.md). These are licence-restricted (see Q3).
- The "LM" models are "further fine-tuned using large-margin fine-tuning, which could perform better on long audios, e.g. >3s" — [WeSpeaker pretrained.md](https://github.com/wenet-e2e/wespeaker/blob/master/docs/pretrained.md).

**Other candidates**
- **SpeechBrain ECAPA-TDNN** (`speechbrain/spkrec-ecapa-voxceleb`): EER 0.80% on VoxCeleb1-test (cleaned), release 05-03-21. Trained on VoxCeleb1+VoxCeleb2 with additive-margin softmax, scored with cosine — [HF model card](https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb).
- **NeMo TitaNet:** sizes S 6.4M, M 13.4M, L 25.3M params; VoxCeleb1 cleaned EER S 1.15%, M 0.81%, L 0.68%; 192-dim t-vectors — [TitaNet paper, arXiv 2110.04410](https://arxiv.org/abs/2110.04410).
  - HF card: TitaNet-Large "23M", EER 0.66% (v1.10.0) on VoxCeleb1 cleaned — [nvidia/speakerverification_en_titanet_large](https://huggingface.co/nvidia/speakerverification_en_titanet_large).
  - NGC card: TitaNet-small "6.4M parameters achieves 1.08% EER" — [NGC titanet_small](https://catalog.ngc.nvidia.com/orgs/nvidia/teams/nemo/models/titanet_small). The NGC card mislabels this as "TitaNet-L" in its text.
  - NeMo SpeakerNet-M: 5M params, 1.93% EER — [NGC speakerverification_speakernet](https://ngc.nvidia.com/catalog/models/nvidia:nemo:speakerverification_speakernet).
- **microsoft/wavlm-base-plus-sv:** WavLM Base+ fine-tuned on VoxCeleb1 with an x-vector head and additive-margin softmax. The card shows a cosine threshold of 0.86 ("dataset-dependent") but reports no EER — [HF card](https://huggingface.co/microsoft/wavlm-base-plus-sv).
- **WavLM paper, Table II** (SSL features feeding a trained ECAPA-TDNN; Vox1-O / E / H EER) — [WavLM, arXiv 2110.13900](https://arxiv.org/abs/2110.13900):
  - HuBERT Base 0.989 / 1.068 / 2.216
  - HuBERT Large 0.808 / 0.822 / 1.678
  - WavLM Base+ 0.84 / 0.928 / 1.758
  - WavLM Large 0.617 / 0.662 / 1.318
  - WavLM Large with large-margin fine-tuning and score calibration 0.383 / 0.480 / 0.986
- **Resemblyzer (GE2E):** produces a 256-value embedding; "works best on English language only" — [Resemblyzer README](https://github.com/resemble-ai/Resemblyzer). No EER is published in the README.
- **pyannote/wespeaker-voxceleb-resnet34-LM** is "a wrapper around WeSpeaker wespeaker-voxceleb-resnet34-LM" for pyannote.audio — [HF card](https://huggingface.co/pyannote/wespeaker-voxceleb-resnet34-LM). It is the same weights as the WeSpeaker ResNet34-LM row above.

### Inferences
- On VoxCeleb1-O the leaders are within about 0.3 percentage points of each other (CAM++ 0.65–0.73, ERes2NetV2 0.61, TitaNet-L 0.66–0.68, ResNet34-LM 0.80, ECAPA 0.80–0.89). For a 2–5 speaker closed set, accuracy will be decided more by clip length, noise, mic distance and threshold calibration than by these differences.
- ERes2NetV2's 2 s EER (1.48%) is about 2.4x its full-length EER. At 1 s, expect a further sharp drop; no source reports 1 s numbers. A practical floor for the kirana app is about 1.5–2 s of VAD-trimmed speech per embedding, plus enrolment from several utterances.
- The cross-dialect penalty on 3D-Speaker test (about 11% vs 6.5% cross-device) suggests that code-mixed Tamil/Hindi/English speech from one speaker will raise intra-speaker variance. It is the closest published proxy for the use case.

### Gaps
- I found no published EER for the 3D-Speaker 200k / zh_en models on VoxCeleb1-E/H. I found no CN-Celeb numbers for TitaNet, SpeechBrain ECAPA or the WeSpeaker VoxCeleb models.
- No published EER for Resemblyzer or `microsoft/wavlm-base-plus-sv` on VoxCeleb1-O was found on the official pages.
- No source reports results for 1 s test segments for any candidate.

## 2. Size, params, embedding dimension, CPU speed, ONNX availability, sherpa-onnx packaging

### Takeaway
sherpa-onnx publishes prebuilt ONNX files for the 3D-Speaker, WeSpeaker and NeMo families in its `speaker-recongition-models` release (the misspelling is in the real tag name). The files are 23–221 MB and all ran unmodified on CPU in `python:3.11-slim`.

SpeechBrain ECAPA, WavLM-SV, HuBERT and Resemblyzer have no official ONNX and are not in sherpa-onnx; only low-traffic community exports exist. In my test the fastest options were TitaNet-small (about 10–49 ms per 1–5 s clip on 1 thread) and CAM++ (about 17–71 ms). ERes2NetV2 was about 6x slower than CAM++.

### Cited Findings

**sherpa-onnx release files** (name, size, last updated 2026-11-19 unless noted) — [sherpa-onnx release speaker-recongition-models](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models), listed via the [GitHub API](https://api.github.com/repos/k2-fsa/sherpa-onnx/releases/tags/speaker-recongition-models). The release was created 2023-12-08; `checksum.txt` was updated 2026-11-27.

| File | Size |
|---|---|
| `3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx` | 29.6 MB |
| `3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx` | 28.3 MB |
| `3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx` | 28.3 MB |
| `3dspeaker_speech_eres2netv2_sv_zh-cn_16k-common.onnx` | 71.4 MB |
| `3dspeaker_speech_eres2net_base_200k_sv_zh-cn_16k-common.onnx` | 39.6 MB |
| `3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx` | 39.6 MB |
| `3dspeaker_speech_eres2net_large_sv_zh-cn_3dspeaker_16k.onnx` | 116.1 MB |
| `3dspeaker_speech_eres2net_sv_en_voxceleb_16k.onnx` | 26.5 MB |
| `3dspeaker_speech_eres2net_sv_zh-cn_16k-common.onnx` | 220.6 MB |
| `nemo_en_speakerverification_speakernet.onnx` | 23.4 MB (updated 2024-10-14) |
| `nemo_en_titanet_large.onnx` | 101.4 MB (updated 2024-10-14) |
| `nemo_en_titanet_small.onnx` | 40.3 MB (updated 2024-10-14) |
| `wespeaker_en_voxceleb_CAM++.onnx` | 29.3 MB |
| `wespeaker_en_voxceleb_CAM++_LM.onnx` | 29.3 MB |
| `wespeaker_en_voxceleb_resnet152_LM.onnx` | 79.2 MB |
| `wespeaker_en_voxceleb_resnet221_LM.onnx` | 95.0 MB |
| `wespeaker_en_voxceleb_resnet293_LM.onnx` | 114.3 MB |
| `wespeaker_en_voxceleb_resnet34.onnx` | 26.5 MB |
| `wespeaker_en_voxceleb_resnet34_LM.onnx` | 26.5 MB |
| `wespeaker_zh_cnceleb_resnet34.onnx` | 26.5 MB |
| `wespeaker_zh_cnceleb_resnet34_LM.onnx` | 26.5 MB |

- The release also contains test WAVs (`fangjun-sr-*.wav`, `leijun-sr-*.wav`, `liudehua-*.wav`).
- **Not in sherpa-onnx:** SpeechBrain ECAPA, WavLM, HuBERT, Resemblyzer, the WeSpeaker ECAPA models and the WeSpeaker VoxBlink2 models.

**How sherpa-onnx exports and labels models**
- **3D-Speaker export:** the script writes metadata `framework=3d-speaker`, `output_dim` (= the config's `embedding_size`), `normalize_samples=1` and `feature_normalize_type="global-mean"`, with 80-dim fbank — [sherpa-onnx scripts/3dspeaker/export-onnx.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/scripts/3dspeaker/export-onnx.py).
- **WeSpeaker:** the official WeSpeaker ONNX files are taken from WeSpeaker's own download server and given metadata (`framework=wespeaker`, `output_dim`, `normalize_samples=0`) — [scripts/wespeaker/add_meta_data.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/scripts/wespeaker/add_meta_data.py) and [scripts/wespeaker/run.sh](https://github.com/k2-fsa/sherpa-onnx/blob/master/scripts/wespeaker/run.sh).
- **NeMo:** exported with `EncDecSpeakerLabelModel.from_pretrained` from the NGC `titanet_large`, `titanet_small` and `speakerverification_speakernet` checkpoints — [scripts/nemo/speaker-verification/export-onnx.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/scripts/nemo/speaker-verification/export-onnx.py).

**Official ONNX outside sherpa-onnx**
- 3D-Speaker ships an ONNX export script (`speakerlab/bin/export_speaker_embedding_onnx.py`, opset 11, input `feature` [batch, frames, 80], output `embedding`, dynamic frame axis) and a sample C++ ONNX Runtime engine, both added April 2024 — [3D-Speaker runtime/onnxruntime](https://github.com/modelscope/3D-Speaker/tree/main/runtime/onnxruntime).
- WeSpeaker publishes "Runtime Model" `.onnx` files next to `.pt` checkpoints, for example `voxceleb_resnet34_LM.onnx`. Its demo is `wespeaker/bin/infer_onnx.py` — [WeSpeaker pretrained.md](https://github.com/wenet-e2e/wespeaker/blob/master/docs/pretrained.md).
- On HF, Wespeaker/wespeaker-voxceleb-resnet34-LM's ONNX is 26.5 MB and resnet221-LM's is 95.0 MB — [HF Wespeaker resnet34-LM](https://huggingface.co/Wespeaker/wespeaker-voxceleb-resnet34-LM), [HF resnet221-LM](https://huggingface.co/Wespeaker/wespeaker-voxceleb-resnet221-LM).

**Frameworks without official ONNX**
- **SpeechBrain ECAPA:** the official repo ships only PyTorch checkpoints: `embedding_model.ckpt` 83.3 MB and `classifier.ckpt` 5.5 MB. The embedding is 192-dim (`lin_neurons: 192`) with channels [1024, 1024, 1024, 1024, 3072] and 80 mel bins — [HF repo files](https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb/tree/main), [hyperparams.yaml](https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb/blob/main/hyperparams.yaml).
  - Third-party ONNX conversions exist but have near-zero downloads (MelissaJ/spkrec-ecapa-voxceleb-onnx, losfen/spkrec-ecapa-voxceleb-onnx) — [HF search](https://huggingface.co/models?search=spkrec-ecapa-voxceleb).
- **WavLM-base-plus-sv:** the official file is `pytorch_model.bin` at 404.5 MB, last modified 2022-03-25 — [HF](https://huggingface.co/microsoft/wavlm-base-plus-sv). WavLM Base / Base+ have 94.70M params — [WavLM paper](https://arxiv.org/abs/2110.13900).
  - A third-party transformers.js ONNX exists (Xenova/wavlm-base-plus-sv): `onnx/model.onnx` 402.5 MB and `onnx/model_quantized.onnx` 101.7 MB — [HF Xenova/wavlm-base-plus-sv](https://huggingface.co/Xenova/wavlm-base-plus-sv).
- **TitaNet-Large in NeMo:** distributed as a `.nemo` file (101.6 MB) needing NeMo/PyTorch — [HF](https://huggingface.co/nvidia/speakerverification_en_titanet_large). A third-party `notaneimu/titanet-s-optimized-onnx` exists — [HF search](https://huggingface.co/models?search=titanet).
- **pyannote wrapper:** `pytorch_model.bin` 26.6 MB, needs pyannote.audio (PyTorch); about 5.2M downloads — [HF API](https://huggingface.co/pyannote/wespeaker-voxceleb-resnet34-LM).
- **Resemblyzer:** PyPI 0.1.4 depends on `torch>=1.0.1`, `librosa`, `webrtcvad` and `scipy`; the last release and commit were both 2023-10-12 — [PyPI Resemblyzer](https://pypi.org/project/Resemblyzer/), [GitHub](https://github.com/resemble-ai/Resemblyzer). The README claims "around 1000x real-time on a GTX 1080" and that it can run on CPU.

**Official CPU speed figures**
- CAM++ paper, single-thread CPU real-time factor (lower is faster; CPU model not named): CAM++ RTF 0.013 at 1.72 GFLOPs; ECAPA-TDNN 0.033 at 3.96G; ResNet34 0.032 at 6.84G — [CAM++ paper](https://arxiv.org/abs/2303.00332).
- WeSpeaker lists FLOPs per model, for example CAM++ 1.15G, ResNet34 4.55G and ResNet221 21.29G — [WeSpeaker README](https://github.com/wenet-e2e/wespeaker/blob/master/examples/voxceleb/v2/README.md).

**Own measurement: embedding dimension** (`extractor.dim`, models from the [sherpa-onnx release](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models))

| Dim | Models |
|---|---|
| 192 | 3D-Speaker CAM++ zh_en_advanced, 3D-Speaker ERes2NetV2 200k, TitaNet-small, TitaNet-large |
| 256 | WeSpeaker ResNet34-LM, WeSpeaker ResNet221-LM, NeMo SpeakerNet |
| 512 | 3D-Speaker CAM++ en_voxceleb, 3D-Speaker ERes2Net-base-200k, WeSpeaker CAM++_LM |

**Own measurement: CPU latency per clip** (1 thread, median ms in `python:3.11-slim`, aarch64, Apple M4 host)

| Model | 1 s | 3 s | 5 s |
|---|---|---|---|
| TitaNet-small | 10 | 29 | 49 |
| NeMo SpeakerNet (earlier, less careful run) | 9 | 25 | 42 |
| 3D-Speaker CAM++ zh_en_advanced | 17 | 44 | 71 |
| 3D-Speaker CAM++ zh_en_advanced, 4 threads | 9 | 31 | 44 |
| 3D-Speaker CAM++ en_voxceleb | 17 | 42 | 118 (spiky, max 548) |
| WeSpeaker CAM++_LM | 30 | 50 | 68 |
| 3D-Speaker ERes2Net-base-200k | 46 | 146 | 211 |
| TitaNet-large | 51 | 119 | 198 |
| WeSpeaker ResNet34-LM | 54 | 167 | 274 |
| 3D-Speaker ERes2NetV2 200k | 101 | 293 | 460 |
| 3D-Speaker ERes2NetV2 200k, 4 threads | 53 | 215 | 261 |
| WeSpeaker ResNet221-LM (earlier, less careful run) | 278 | 722 | 1240 |

**Own measurement: startup and warm-up costs**
- Model load time for 3D-Speaker files was 0.5–11.4 s; the worst was CAM++ zh_en_advanced on first load in a fresh container. NeMo and WeSpeaker-ResNet files loaded in 0.1–0.5 s.
- The first few inferences after load were several times slower than steady state.

**Own measurement: raw-cosine sanity check** (2 Mandarin speakers from the release WAVs; same-speaker pairs vs different-speaker pairs)

| Model | Same-speaker | Different-speaker | Separated? |
|---|---|---|---|
| CAM++ zh_en_advanced | 0.82 / 0.68 | 0.23 / 0.16 | Yes |
| ERes2NetV2 | 0.90 / 0.77 | 0.24 / 0.11 | Yes |
| TitaNet-small | 0.79 / 0.71 | 0.17 / 0.21 | Yes |
| TitaNet-large | 0.80 / 0.72 | 0.15 / 0.29 | Yes |
| WeSpeaker ResNet34-LM | 0.92 / 0.88 | 0.83 / 0.81 | Barely |
| WeSpeaker ResNet221-LM | 0.95 / 0.76 | 0.93 / 0.74 | No, ranges overlap |

### Inferences
- For a laptop-mic counter app, CAM++ (28 MB, 192-dim, tens of ms per clip) or TitaNet-small (40 MB, the fastest) gives comfortable real-time headroom on one core. ERes2NetV2 (71 MB, about 0.1–0.5 s per clip on 1 thread) is affordable for a few speakers if accuracy on short clips justifies it.
- Do not use WeSpeaker ResNet ONNX models with raw cosine and a generic threshold. WeSpeaker's own scoring subtracts the training-set mean embedding before cosine. sherpa-onnx's `SpeakerEmbeddingManager` only L2-normalises (see Q4), and my small test showed compressed or overlapping scores. If you use these models, subtract a mean embedding computed from your own enrolment data and calibrate the threshold.
- Load each model once at service start and run a warm-up inference, to avoid a first-request latency of several seconds.
- WavLM-SV via ONNX is technically possible (Xenova export) but is 100–400 MB and about 95M params. It is far heavier than the 7M-param CNN/TDNN models for comparable or worse accuracy.

### Gaps
- No official x86_64 CPU latency was found for any model except the CAM++ paper's RTF, which does not name its CPU. My numbers are aarch64 only.
- Params of the 200k-speaker ERes2Net (220.6 MB file) and of the zh_en_advanced CAM++ variant are not stated on the cards I read.
- Resemblyzer's parameter count was not found.

## 3. Licences of weights and code (non-commercial flags)

### Takeaway
The recommended stack is commercially usable:
- 3D-Speaker weights: Apache-2.0 on ModelScope.
- NeMo TitaNet-small / SpeakerNet: Apache-2.0 via the NeMo licence on NGC.
- TitaNet-large: CC-BY-4.0 on HF.
- WeSpeaker VoxCeleb models: CC-BY-4.0, attribution needed.
- SpeechBrain ECAPA: Apache-2.0.
- sherpa-onnx: Apache-2.0.
- Silero VAD: MIT.

Avoid or flag:
- **WeSpeaker VoxBlink2 models:** CC BY-NC-SA 4.0, non-commercial.
- **WavLM-SV:** the UniSpeech licence is CC BY-SA 3.0, share-alike.
- **WeSpeaker CN-Celeb models:** WeSpeaker says its weights follow their dataset's licence, and the dataset is CC BY-SA 4.0. The HF card says Apache-2.0, so the sources conflict.

### Cited Findings

**Code and toolkit licences**
- 3D-Speaker code: "released under the Apache License 2.0" — [3D-Speaker README/LICENSE](https://github.com/modelscope/3D-Speaker).
- WeSpeaker code: Apache-2.0 (GitHub API) — [wenet-e2e/wespeaker](https://github.com/wenet-e2e/wespeaker).
- sherpa-onnx: Apache-2.0 — [GitHub](https://github.com/k2-fsa/sherpa-onnx); PyPI says "Apache licensed" — [PyPI](https://pypi.org/project/sherpa-onnx/).
- SpeechBrain toolkit: Apache-2.0 — [GitHub](https://github.com/speechbrain/speechbrain).
- NeMo toolkit: Apache-2.0 — [GitHub](https://github.com/NVIDIA/NeMo).
- pyannote.audio: MIT — [GitHub](https://github.com/pyannote/pyannote-audio).
- Silero VAD: MIT — [snakers4/silero-vad](https://github.com/snakers4/silero-vad).
- Resemblyzer: Apache-2.0 — [GitHub](https://github.com/resemble-ai/Resemblyzer).

**3D-Speaker weights (ModelScope "License" field = "Apache License 2.0")**
- iic/speech_campplus_sv_zh-cn_16k-common
- iic/speech_campplus_sv_zh_en_16k-common_advanced
- iic/speech_eres2netv2_sv_zh-cn_16k-common
- iic/speech_campplus_sv_en_voxceleb_16k

Sources: [ModelScope campplus zh-cn](https://modelscope.cn/models/iic/speech_campplus_sv_zh-cn_16k-common), [campplus zh_en advanced](https://modelscope.cn/models/iic/speech_campplus_sv_zh_en_16k-common_advanced), [eres2netv2](https://modelscope.cn/models/iic/speech_eres2netv2_sv_zh-cn_16k-common), [campplus voxceleb](https://modelscope.cn/models/iic/speech_campplus_sv_en_voxceleb_16k).

**WeSpeaker weights**
- WeSpeaker's policy: "The pretrained model in WeNet follows the license of it's corresponding dataset… the pretrained model on VoxCeleb follows Creative Commons Attribution 4.0 International License" — [WeSpeaker pretrained.md](https://github.com/wenet-e2e/wespeaker/blob/master/docs/pretrained.md).
- **HF tag inconsistencies:**
  - Wespeaker/wespeaker-voxceleb-resnet34-LM is tagged cc-by-4.0, but Wespeaker/wespeaker-voxceleb-resnet221-LM is tagged apache-2.0 — [HF resnet34-LM](https://huggingface.co/Wespeaker/wespeaker-voxceleb-resnet34-LM), [HF resnet221-LM](https://huggingface.co/Wespeaker/wespeaker-voxceleb-resnet221-LM).
  - Wespeaker/wespeaker-cnceleb-resnet34-LM is tagged apache-2.0 — [HF](https://huggingface.co/Wespeaker/wespeaker-cnceleb-resnet34-LM). However, the CN-Celeb dataset (OpenSLR SLR82) is "Attribution-ShareAlike 4.0 International" — [OpenSLR 82](https://www.openslr.org/82/).
- **VoxBlink2:** the dataset is CC BY-NC-SA 4.0. The project page says the model licence is also CC BY-NC-SA 4.0 and "no commercial application is allowed", because the model was trained on VoxBlink2 and VoxCeleb — [VoxBlink2 project page](https://voxblink2.github.io).

**Other weights**
- SpeechBrain spkrec-ecapa-voxceleb: apache-2.0 — [HF](https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb).
- **TitaNet:**
  - TitaNet-Large on HF is CC-BY-4.0 — [HF](https://huggingface.co/nvidia/speakerverification_en_titanet_large).
  - The NGC titanet_small, titanet_large and speakernet cards say "License to use this model is covered by the license of the NeMo Toolkit" and link [NeMo LICENSE](https://github.com/NVIDIA/NeMo/blob/main/LICENSE) (Apache-2.0) — [NGC titanet_small](https://catalog.ngc.nvidia.com/orgs/nvidia/teams/nemo/models/titanet_small).
  - So TitaNet-Large carries CC-BY-4.0 on HF and the NeMo licence on NGC. Both are commercial-friendly.
- pyannote/wespeaker-voxceleb-resnet34-LM: cc-by-4.0 — [HF](https://huggingface.co/pyannote/wespeaker-voxceleb-resnet34-LM).
- microsoft/wavlm-base-plus-sv: no HF licence tag. The card says "The official license can be found here", linking the UniSpeech LICENSE, which is "Attribution-ShareAlike 3.0 Unported" — [HF card](https://huggingface.co/microsoft/wavlm-base-plus-sv), [UniSpeech LICENSE](https://github.com/microsoft/UniSpeech/blob/main/LICENSE).
- facebook/hubert-base-ls960: apache-2.0 tag — [HF](https://huggingface.co/facebook/hubert-base-ls960). superb/hubert-large-superb-sid: apache-2.0 tag — [HF](https://huggingface.co/superb/hubert-large-superb-sid).

### Inferences
- In a public MIT repo, the safest pattern is not to commit model weights. Download them at build time and include a NOTICE or attribution file. CC-BY-4.0 (WeSpeaker VoxCeleb, TitaNet-L on HF) requires attribution; Apache-2.0 requires keeping the licence and NOTICE.
- Prefer the 3D-Speaker CAM++ / ERes2NetV2 or TitaNet-small files for the commercial pilot. Exclude the `voxblink2_*` WeSpeaker models, and treat `wespeaker_zh_cnceleb_*` and WavLM-SV as share-alike risks.

### Gaps
- ModelScope says "Apache License 2.0" for the 200k-speaker models, but the training dataset (about 200k Mandarin speakers) is not public, so its terms cannot be checked.
- I did not read the full NGC licence text beyond the card statement.
- No licence was checked for the community ONNX re-exports (Xenova, MelissaJ, notaneimu); those uploaders' tags may not match the original terms.

## 4. sherpa-onnx Python API, wheel size and platforms, `python:3.11-slim` compatibility

### Takeaway
`pip install sherpa-onnx` (v2.0.3, 22 Nov 2026) pulls a 4–5 MB binding wheel plus an 11–14 MB `sherpa-onnx-core` wheel that bundles `libonnxruntime.so`. There is no PyTorch and no separate onnxruntime package. Wheels exist for linux x86_64, aarch64 and armv7l, macOS and Windows on cp311.

In a clean `python:3.11-slim` container it installed and ran all 10 models I tested, plus Silero VAD and `SpeakerEmbeddingManager`, with no apt packages. The only breakage was `sounddevice`, which needs `libportaudio2`.

### Cited Findings

**Wheels and packaging**
- PyPI `sherpa-onnx` 2.0.3 requires `sherpa-onnx-core==2.0.3` and Python >=3.7 — [PyPI sherpa-onnx](https://pypi.org/project/sherpa-onnx/). Recent versions: 1.13.5–1.13.8, then 2.0.0–2.0.3.
- cp311 `sherpa-onnx` wheel sizes: manylinux2014 x86_64 4.6 MB; manylinux2014 aarch64 4.4 MB; manylinux_2_35 armv7l 4.2 MB; macOS arm64 2.4 MB; win_amd64 2.5 MB — [PyPI](https://pypi.org/project/sherpa-onnx/#files).
- `sherpa-onnx-core` 2.0.3 ("Core shared libraries for sherpa-onnx") py3-none sizes: manylinux2014 x86_64 10.9 MB; manylinux2014 aarch64 13.6 MB; macOS arm64 9.9 MB — [PyPI sherpa-onnx-core](https://pypi.org/project/sherpa-onnx-core/).
- Own inspection of the linux x86_64 wheels:
  - The core wheel contains `sherpa_onnx/lib/libonnxruntime.so` (27.0 MB), `libsherpa-onnx-c-api.so` and `libsherpa-onnx-cxx-api.so`.
  - The binding wheel contains `_sherpa_onnx.cpython-311-x86_64-linux-gnu.so` (6.7 MB) and a vendored `libasound` (ALSA).
  - Installed size in slim: `sherpa_onnx` 45 MB; numpy 2.4.6 another about 71 MB.
- Repo activity: sherpa-onnx last pushed 2026-11-27, about 16.3k stars. 3D-Speaker last pushed 2025-12-08. WeSpeaker last pushed 2026-09-22 — [GitHub API k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [modelscope/3D-Speaker](https://github.com/modelscope/3D-Speaker), [wenet-e2e/wespeaker](https://github.com/wenet-e2e/wespeaker).

**Documented usage** (verbatim from [python-api-examples/speaker-identification.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification.py))
```python
config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
    model=args.model, num_threads=args.num_threads, debug=args.debug, provider=args.provider)
if not config.validate():
    raise ValueError(f"Invalid config. {config}")
extractor = sherpa_onnx.SpeakerEmbeddingExtractor(config)
...
stream = extractor.create_stream()
stream.accept_waveform(sample_rate=sample_rate, waveform=samples)
stream.input_finished()
assert extractor.is_ready(stream)
embedding = extractor.compute(stream)
...
manager = sherpa_onnx.SpeakerEmbeddingManager(extractor.dim)
status = manager.add(name, embedding)
...
name = manager.search(embedding, threshold=args.threshold)
```
- Example details: `--threshold` defaults to 0.6; `--provider` accepts "cpu, cuda, coreml". Input "should contain only a single channel; the sample format should be int16_t; the sample rate can be arbitrary". Multiple enrolment files per speaker are averaged — same source.
- **Binding signatures:**
  - `SpeakerEmbeddingExtractorConfig(model, num_threads=1, debug=False, provider="cpu")`, with `.validate()`.
  - `SpeakerEmbeddingExtractor` exposes `.dim`, `.create_stream()`, `.compute(stream)` and `.is_ready(stream)`.
  - Sources: [python/csrc/speaker-embedding-extractor.cc](https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/python/csrc/speaker-embedding-extractor.cc).
- **`SpeakerEmbeddingManager(dim)`** — [python/csrc/speaker-embedding-manager.cc](https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/python/csrc/speaker-embedding-manager.cc):
  - Properties: `num_speakers`, `dim`, `all_speakers`; supports `__contains__`.
  - `add(name, v)` and `add(name, embedding_list)`; `remove(name)`.
  - `search(v, threshold)`: "Returns: The matched speaker name, or an empty string if no match".
  - `verify(name, v, threshold)`: "True if the embedding matches the speaker".
  - `score(name, v)`.
  - My own run confirmed exactly these public members: `['add','all_speakers','dim','num_speakers','remove','score','search','verify']`.
- **Manager internals** (C++): every stored and query vector is L2-normalised (`v.normalize()`), and a speaker added with a list is summed then normalised ("no need to compute the mean since we are going to normalize it anyway"). So `score` is cosine similarity. A `GetBestMatches(p, threshold, n)` method exists in C++ but is not bound in Python — [csrc/speaker-embedding-manager.cc](https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/csrc/speaker-embedding-manager.cc).

**VAD and dynamic enrolment**
- **VAD with Silero** (verbatim from [speaker-identification-with-vad.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification-with-vad.py)):
  ```python
  vad_config = sherpa_onnx.VadModelConfig()
  vad_config.silero_vad.model = args.silero_vad_model
  vad_config.silero_vad.min_silence_duration = 0.25
  vad_config.silero_vad.min_speech_duration = 0.25
  vad_config.sample_rate = g_sample_rate
  window_size = vad_config.silero_vad.window_size
  vad = sherpa_onnx.VoiceActivityDetector(vad_config, buffer_size_in_seconds=100)
  ...
  vad.accept_waveform(buffer[:window_size])
  while not vad.empty():
      if len(vad.front.samples) < 0.5 * g_sample_rate:
          # skip it
          vad.pop()
          continue
      stream = extractor.create_stream()
      stream.accept_waveform(sample_rate=g_sample_rate, waveform=vad.front.samples)
      stream.input_finished()
      embedding = extractor.compute(stream)
      ...
      vad.pop()
  ```
  The script downloads `silero_vad.onnx` from `https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx` (0.64 MB). In my run, `window_size` was 512 samples at 16 kHz, and `vad.flush()` works for end of input.
- **Dynamic enrolment of unknown speakers:** `speaker-identification-with-vad-dynamic.py` uses a default threshold of 0.4. When `manager.search(...)` returns empty it calls `manager.add(f"speaker_{speaker_id}", embedding)`. Its example model is `3dspeaker_speech_eres2net_large_sv_zh-cn_3dspeaker_16k.onnx` — [speaker-identification-with-vad-dynamic.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification-with-vad-dynamic.py).
- Other relevant examples in the repo: `speaker-identification-with-vad-non-streaming-asr.py`, `offline-speaker-diarization.py` and `vad-microphone.py` — [python-api-examples](https://github.com/k2-fsa/sherpa-onnx/tree/master/python-api-examples).
- The docs page for speaker identification is a stub that points to the release page and to `python-api-examples` — [sherpa docs: speaker identification](https://k2-fsa.github.io/sherpa/onnx/speaker-identification/index.html).

**Own measurement: `python:3.11-slim` test**
- The image resolved to Debian 13.8 with glibc 2.41.
- `pip install sherpa-onnx numpy soundfile` succeeded with no apt packages. The extractor, manager and VAD ran on aarch64 under Docker Desktop.
- `import sounddevice` failed with `OSError: PortAudio library not found`.
- The manylinux2014 tag needs glibc ≥ 2.17, so the x86_64 wheel should behave the same, but I did not run the x86_64 image.

### Inferences
- **Dockerfile:** `FROM python:3.11-slim` + `pip install sherpa-onnx numpy soundfile` is enough for server-side embedding. Only add `apt-get install -y libportaudio2` if the mic is captured inside the container with `sounddevice`.
- On macOS or Windows hosts, Docker cannot reach the laptop mic. Capture audio in the host app or browser and send PCM to the container. This is inferred from how Docker Desktop works; I did not test it.
- The kirana flow maps directly onto the API:
  1. Silero VAD segments.
  2. Drop segments shorter than 0.5–1.5 s.
  3. `extractor.compute`.
  4. `manager.search(threshold)`; on a miss, either `add` a new "customer_N" (the dynamic example) or label it "unknown".
- To get top-N scores, call `score(name, v)` for each enrolled speaker. With 5 speakers this costs nothing.
- Because the manager stores only normalised sums, keeping the raw embeddings in your own store (SQLite or numpy) lets you re-calibrate, apply mean subtraction, or switch models later.

### Gaps
- Not verified: x86_64 run in slim, and whether numpy 2.x versus 1.x matters for older sherpa-onnx versions.
- The docs give no official latency or throughput numbers for speaker embedding.
- No documented default or recommended threshold per model, beyond the examples' 0.6 and 0.4.

## 5. Training-data languages (multilingual or Chinese+English vs English-only VoxCeleb) and evidence on Indian-language speakers

### Takeaway
**Training data by model:**
- English-dominant VoxCeleb (multi-accent celebrities, including some Indian speakers): WeSpeaker VoxCeleb models, SpeechBrain ECAPA, `3dspeaker_*_en_voxceleb`, pyannote ResNet34-LM.
- VoxCeleb plus English telephone and read speech: TitaNet.
- About 200k Mandarin speakers: 3D-Speaker `*_zh-cn_16k-common`.
- Large Mandarin + English data: `campplus_sv_zh_en_16k-common_advanced`.
- Multilingual YouTube (VoxBlink2): WeSpeaker VoxBlink2 models, which are non-commercial.

No candidate reports results on Tamil or Hindi. Indian-language benchmarks show large penalties for unseen speakers and cross-language trials, so calibrating on your own data is mandatory.

### Cited Findings

**Training data per model**
- 3D-Speaker CAM++ zh-cn common: "uses a large Chinese speaker dataset… about 200k speakers" (translated from the Chinese card) — [ModelScope](https://modelscope.cn/models/iic/speech_campplus_sv_zh-cn_16k-common).
- ERes2NetV2 zh-cn common: about 200k speakers, 16 kHz Chinese audio — [ModelScope](https://modelscope.cn/models/iic/speech_eres2netv2_sv_zh-cn_16k-common).
- CAM++ zh_en advanced: "trained on large-scale Chinese and English speaker datasets, suitable for Chinese and English speaker recognition" (translated) — [ModelScope](https://modelscope.cn/models/iic/speech_campplus_sv_zh_en_16k-common_advanced).
- CAM++ en voxceleb: VoxCeleb2, 5,994 speakers — [ModelScope](https://modelscope.cn/models/iic/speech_campplus_sv_en_voxceleb_16k).
- The 3D-Speaker repo also releases models trained on the 3D-Speaker dataset (multi-device, multi-distance, multi-dialect Mandarin). Its cross-dialect EER is the highest of its three test conditions — [3D-Speaker README](https://github.com/modelscope/3D-Speaker), [egs/3dspeaker/sv-eres2netv2](https://github.com/modelscope/3D-Speaker/tree/main/egs/3dspeaker/sv-eres2netv2).
- WeSpeaker lists VoxCeleb models as "EN", CN-Celeb as "CN" and VoxBlink2 as "Multilingual" — [WeSpeaker pretrained.md](https://github.com/wenet-e2e/wespeaker/blob/master/docs/pretrained.md).
- **VoxBlink2:** 111,284 YouTube users and 9,904,382 utterances; keyword search across 18 languages. The project page's top languages are English (40,000+ speakers), Portuguese (6,227), Spanish (6,009), Russian (3,961) and Arabic (3,467), and it warns that the language labels "are not very accurate" — [VoxBlink2 project page](https://voxblink2.github.io), [arXiv 2407.11510](https://arxiv.org/abs/2407.11510).
- TitaNet was trained on VoxCeleb1/2 dev, NIST SRE 2004–2008, Switchboard, Fisher and LibriSpeech: about 4.8M utterances from 16.6K speakers — [TitaNet paper](https://arxiv.org/abs/2110.04410).
- SpeechBrain ECAPA was trained on VoxCeleb1+VoxCeleb2 — [HF](https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb).
- WavLM pre-training used Libri-Light 60k h, GigaSpeech 10k h and VoxPopuli 24k h (English-centric). The SV fine-tune used VoxCeleb1 — [HF wavlm-base-plus-sv](https://huggingface.co/microsoft/wavlm-base-plus-sv).
- Resemblyzer "works best on English language only" — [README](https://github.com/resemble-ai/Resemblyzer).

**Indian-language evidence (third-party)**
- **IndicSUPERB / Kathbath:** 12 Indian languages including Hindi and Tamil, 1,684 h from 1,218 contributors. The speaker-verification setup trains a downstream model on SSL or FBANK features — [IndicSUPERB, arXiv 2208.11761](https://arxiv.org/abs/2208.11761).
  - EER is single-digit for speakers seen in training ("test-known"; average 2.1–3.0%) but rises to 11.2–15.3% average for unseen speakers ("test-unknown").
  - Tamil test-unknown: 14.4% (FBANK), 15.3% (IndicWav2Vec), 15.7% (XLS-R). Hindi test-unknown: 9.0 / 8.8 / 6.3%.
  - The authors conclude that models pretrained on more diverse speakers generalise better for verification.
- **I-MSV 2022** (Indic multilingual, multi-sensor speaker verification): each speaker recorded in English plus a preferred Indian language; the public test is cross-language across 10 Indian languages — [I-MSV 2022, arXiv 2302.13209](https://arxiv.org/abs/2302.13209).
  - The x-vector baseline EER was 9.32% (constrained) and 8.15% (unconstrained) on the cross-language/sensor public test, versus 2.40% and 0.82% under matched sensor and language.
  - Best systems: 2.12% (constrained) and 0.26% (unconstrained).
  - Search snippets conflicted on some leaderboard numbers (for example, NPU-HC reported 0.223% on the public set) — [NPU-HC system, arXiv 2211.16694](https://arxiv.org/abs/2211.16694).
- **TidyVoice** (Common Voice-derived multilingual SV, 2026): the hardest trial type is "target speaker–different language" against "non-target–same language". The VoxBlink2-pretrained ResNet34 scored 3.34% / 4.10% EER on Tidy-M / Tidy-X. Fine-tuning gave large gains, for example Odia from 29.51% to 0.87% EER — [TidyVoice, arXiv 2601.16358](https://arxiv.org/abs/2601.16358).
- **VoxCeleb demographics:** about 29% US nationality in VoxCeleb2; India is named among the main nationalities, but I found no per-country share. These come from search snippets of fairness papers, not the full text — [Bias in Automated Speaker Recognition, arXiv 2201.09486](https://arxiv.org/abs/2201.09486), [Design Guidelines for Inclusive SV Evaluation, arXiv 2204.02281](https://arxiv.org/abs/2204.02281).

### Inferences
- Between the candidates, the bilingual CAM++ zh_en model and the 200k-speaker Mandarin models have the broadest speaker pools that are also commercially usable. VoxCeleb models have more Indian-accented English. Neither covers Tamil or Hindi phonetics, so an empirical A/B on 20–50 recorded clips from real shop speakers is the only reliable selector.
- Code-mixing within one speaker resembles the "same speaker, different language" condition that TidyVoice and I-MSV find hardest. Enrol each person with clips in every language they use (for example, one Tamil, one Hindi and one English clip), and let the manager's averaging, or your own multi-centroid store, absorb the variation.
- A closed set of 2–5 people with in-domain enrolment is far easier than open-set test-unknown verification. Expect better results than the double-digit IndicSUPERB EERs, but plan threshold tuning.

### Gaps
- I found no published evaluation of CAM++, ERes2NetV2, WeSpeaker, TitaNet or SpeechBrain ECAPA on Tamil, Hindi or code-mixed Indian speech.
- I found no Indian-language SV model with a permissive licence and ONNX packaging.
- The exact share of Indian speakers in VoxCeleb1/2 was not found.

## 6. Is HuBERT (or WavLM) usable directly as a voiceprint without fine-tuning? (SUPERB SID/ASV)

### Takeaway
Your belief is correct. HuBERT is a general self-supervised speech encoder, not a voiceprint model. Every published speaker-ID or verification result for it trains a speaker head on top: a linear layer for closed-set SID, or an x-vector or ECAPA-TDNN downstream for verification.

Even with a trained x-vector head and frozen features, SUPERB verification EER for HuBERT is 5–6%, against about 0.6–0.9% for the dedicated 7M-param CAM++/ECAPA models. WavLM was built to keep more speaker information, but the usable voiceprint product is the fine-tuned `wavlm-base-plus-sv` (about 95M params, 400 MB, CC BY-SA 3.0), which is a poor trade against CAM++ or TitaNet for CPU/ONNX.

### Cited Findings
- **SUPERB protocol:** "we freeze the parameters of pretrained models across tasks" and "the framework collects multiple hidden states from the pretrained model and weighted-sum them as the final representation" — [SUPERB, arXiv 2105.01051](https://arxiv.org/abs/2105.01051).
  - SID: "classifies each utterance for its speaker identity as a multi-class classification" on VoxCeleb1. It uses "mean-pooling followed by a linear transformation with cross-entropy loss" and is scored by accuracy.
  - ASV: VoxCeleb1 "without VoxCeleb2 training data and noise augmentation", with "the well-known x-vector as the downstream model", scored by EER.
- **SUPERB results** (SID accuracy / ASV EER):

  | Upstream | SID accuracy | ASV EER |
  |---|---|---|
  | FBANK | 8.5E-4 | 9.56% |
  | wav2vec 2.0 Base | 75.18% | 6.02% |
  | wav2vec 2.0 Large | 86.14% | 5.65% |
  | HuBERT Base | 81.42% | 5.11% |
  | HuBERT Large | 90.33% | 5.98% |
  | WavLM Base | 84.51% | 4.69% |
  | WavLM Base+ | 89.42% | 4.07% |
  | WavLM Large | 95.49% | 3.77% |

  Sources: [SUPERB](https://arxiv.org/abs/2105.01051); WavLM rows from [WavLM, arXiv 2110.13900](https://arxiv.org/abs/2110.13900).
- With a trained ECAPA-TDNN downstream over the SSL layers, HuBERT Large reaches 0.808% on Vox1-O and WavLM Large 0.617% (0.383% with large-margin fine-tuning and calibration) — [WavLM paper Table II](https://arxiv.org/abs/2110.13900).
- WavLM "is built based on the HuBERT framework, with an emphasis on both spoken content modeling and speaker identity preservation". Its utterance-mixing training is meant "for better speaker discrimination" — [HF wavlm-base-plus-sv card / WavLM abstract](https://huggingface.co/microsoft/wavlm-base-plus-sv).
- The HuBERT models on HF for speaker tasks are SUPERB SID classifiers. For example, `superb/hubert-large-superb-sid` does closed-set classification "where speakers are in the same predefined set for both training and testing" (VoxCeleb1 speakers) — [HF superb/hubert-large-superb-sid](https://huggingface.co/superb/hubert-large-superb-sid). It has only 38 downloads.
- On Indian languages, IndicSUPERB found SSL features plus a trained downstream did worse than FBANK on unseen speakers (average test-unknown EER: IndicWav2Vec 15.3%, XLS-R 12.1%, FBANK 11.2%) — [IndicSUPERB](https://arxiv.org/abs/2208.11761).

### Inferences
- Mean-pooled raw HuBERT features with cosine scoring would mix content, channel and speaker information. The paper evidence implies this would be well below the 5% EER that SUPERB gets with a trained x-vector head. Using HuBERT would therefore mean training your own speaker head on labelled multi-speaker data, which re-creates what CAM++ or TitaNet already provide at 1/13 to 1/40 of the size.
- If someone insists on an SSL-based voiceprint, `microsoft/wavlm-base-plus-sv` (or Xenova's ONNX of it) is the only ready-made one found. Its CC BY-SA 3.0 terms and roughly 100–400 MB size make it a fallback, not a first choice.

### Gaps
- I found no published EER for raw, untrained HuBERT or WavLM embeddings (mean-pooled hidden states, cosine) on VoxCeleb.
- I found no official ONNX export or CPU latency figure for any HuBERT speaker model.
