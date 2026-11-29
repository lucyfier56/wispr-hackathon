# Speaker-embedding (voiceprint) models for 0.5–3 s Indian clips in a noisy shop: which sherpa-onnx ONNX file should Galla use? (28 Nov 2026)

Scope: a ranked swap recommendation for Galla's voiceprint model. Today Galla uses `3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx` (CAM++, 192-dim) via sherpa-onnx `SpeakerEmbeddingExtractor`. Its thresholds are: match ≥ 0.50, new voice < 0.35, and clips under 1 s need ≥ 0.60. The deadline is 30 Nov 2026, so the only swaps considered "simple" are ONNX files that sherpa-onnx loads unchanged.

These notes **add to or correct** two earlier notes and do not repeat their tables:
- `research_notes/Speaker voiceprint tool for Galla/embedding_models.md` ("earlier note A")
- `research_notes/Speaker voiceprint tool for Galla/short_utterance_accuracy.md` ("earlier note B")

Galla is now Hindi/Hinglish-only, so the earlier notes' Tamil discussion no longer applies.

**Source labels:**
- **Official** means the model authors' own repo, paper or card.
- **Third-party** means independent papers or community exports.
- **Own measurement** means numbers I produced on 28 Nov 2026. I ran sherpa-onnx 2.0.3 inside the project's `galla:latest` Docker image (linux/arm64, Docker Desktop on the project Mac). Models came from the sherpa-onnx release. The audio was Galla's own bench `galla/bench/example-synthetic-voices`: 17 labelled clips (0.4–3.3 s) from 4 macOS TTS voices played through Galla's live-mic path.
  - The voices are Lekha (shopkeeper) plus Rishi, Tara and Aman as customers A/B/C, per `lines.json` meta. I assumed the A/B/C order follows that list. A (Rishi) vs C (Aman) is the male–male pair, and it was the worst different-speaker pair for almost every model, which fits that assumption.
  - The bench is tiny: 14 clips ≥ 1 s, 19 same-speaker pairs and 72 different-speaker pairs. The voices are synthetic, and earlier note B Q6 explains why TTS makes same-speaker scores too high and too tight. **Treat these numbers as a ranking signal, not as thresholds.** The scripts are in `/private/tmp/claude-501/-Users-rudrapanda-Desktop-wispr-hackathon-/dd348979-93f8-48c6-bc1c-ee69af039e3c/scratchpad/scripts/` (`ab.py`, `ab2.py`, `ab3.py`).

---

## 1. Which speaker-embedding ONNX models does sherpa-onnx ship as of Nov 2026, and how do they compare (EER, dim, params, CPU speed)? Ranked recommendation

### Takeaway
On 28 Nov 2026 the sherpa-onnx `speaker-recongition-models` release still holds the same 21 ONNX models as in earlier note A:
- 3D-Speaker CAM++ / ERes2Net / ERes2NetV2;
- WeSpeaker ResNet34/152/221/293 and CAM++;
- NeMo TitaNet-S/L and SpeakerNet.

It has **no ReDimNet, no ERes2NetV2-large and no ECAPA-TDNN**.

Ranked for Galla (short Hindi/Hinglish clips, CPU, swap by 30 Nov):
1. **`3dspeaker_speech_eres2netv2_sv_zh-cn_16k-common.onnx`** (ERes2NetV2, about 200k speakers, 192-dim, 71 MB). It has the best published short-clip EER of any shipped architecture and the best CN-Celeb EER, and it was the clear winner on Galla's own bench. It costs about 6× CAM++ CPU: about 0.1 s per 1 s clip and 0.3 s per 2–3 s clip on one thread.
2. **`3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx`** (CAM++, about 200k Mandarin speakers, 192-dim, 28 MB). Same size, dimension and speed as today's file, so it is a zero-cost swap, and it separated better than zh_en_advanced on Galla's bench.
3. **`3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx`** (CAM++, VoxCeleb2, **512-dim**, 30 MB). Same speed. It was the best CAM++ variant on real Hindi call audio at 700 ms and the best on Galla's 1 s crops, but the weakest 3D-Speaker model on Galla's real sub-1 s clips.
4. The current `zh_en_16k-common_advanced`.
5. **`nemo_en_titanet_small.onnx`**: best on real Hindi production calls in the one Hindi study and the fastest model, but the worst of the 3D-Speaker/NeMo models on Galla's TTS bench.

Avoid:
- WeSpeaker files with raw cosine.
- SpeakerNet.
- ReDimNet. It is the best short-clip architecture on paper, but no sherpa-loadable ONNX exists.

### Cited Findings

**Release contents (verified 28 Nov 2026)**
- The GitHub API for tag `speaker-recongition-models` lists these ONNX files (sizes in bytes; "—" means the size is unchanged from earlier note A's table):

  | File | Size |
  |---|---|
  | `3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx` | 29,596,979 |
  | `3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx` | 28,281,139 |
  | `3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx` | 28,281,165 |
  | `3dspeaker_speech_eres2netv2_sv_zh-cn_16k-common.onnx` | 71,441,527 |
  | `3dspeaker_speech_eres2net_base_200k_sv_zh-cn_16k-common.onnx` | 39,593,766 |
  | `3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx` | 39,593,762 |
  | `3dspeaker_speech_eres2net_large_sv_zh-cn_3dspeaker_16k.onnx` | 116,058,711 |
  | `3dspeaker_speech_eres2net_sv_en_voxceleb_16k.onnx` | 26,485,264 |
  | `3dspeaker_speech_eres2net_sv_zh-cn_16k-common.onnx` | 220,623,486 |
  | `nemo_en_speakerverification_speakernet.onnx` | — |
  | `nemo_en_titanet_large.onnx` | 101,405,493 |
  | `nemo_en_titanet_small.onnx` | 40,257,283 |
  | `wespeaker_en_voxceleb_CAM++.onnx` | — |
  | `wespeaker_en_voxceleb_CAM++_LM.onnx` | — |
  | `wespeaker_en_voxceleb_resnet34.onnx` | — |
  | `wespeaker_en_voxceleb_resnet34_LM.onnx` | — |
  | `wespeaker_en_voxceleb_resnet152_LM.onnx` | — |
  | `wespeaker_en_voxceleb_resnet221_LM.onnx` | — |
  | `wespeaker_en_voxceleb_resnet293_LM.onnx` | — |
  | `wespeaker_zh_cnceleb_resnet34.onnx` | — |
  | `wespeaker_zh_cnceleb_resnet34_LM.onnx` | — |

  - The release was created 2023-12-08. The 3D-Speaker and WeSpeaker files were re-uploaded 2026-11-19, the NeMo files are dated 2024-10-14, and `checksum.txt` was updated 2026-11-27. No new architectures were added — [GitHub API release](https://api.github.com/repos/k2-fsa/sherpa-onnx/releases/tags/speaker-recongition-models), [release page](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models).
  - Download URL pattern: `https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/<file>`. All 11 files I downloaded with this pattern loaded in `SpeakerEmbeddingExtractor` with no config changes (own measurement).

**Published accuracy for the shipped candidates** (details and more rows in earlier note A, Q1)
- **ERes2NetV2:** 17.8M params, VoxCeleb1-O EER 0.61% with large-margin fine-tuning. The 200k-speaker ModelScope model scores 3.81% on CN-Celeb — [3D-Speaker egs/voxceleb/sv-eres2netv2](https://github.com/modelscope/3D-Speaker/tree/main/egs/voxceleb/sv-eres2netv2), [ModelScope eres2netv2 zh-cn](https://modelscope.cn/models/iic/speech_eres2netv2_sv_zh-cn_16k-common).
- **CAM++ zh-cn 200k:** CN-Celeb 4.32% — [ModelScope campplus zh-cn](https://modelscope.cn/models/iic/speech_campplus_sv_zh-cn_16k-common).
- **CAM++ zh_en advanced (current):**
  - CN-Celeb 5.98% / minDCF 0.3805.
  - VoxCeleb1-O 1.16% / 0.1271, which is *worse* on VoxCeleb than the VoxCeleb-only CAM++ at 0.65–0.73%.
  - Sources: [ModelScope zh_en advanced](https://modelscope.cn/models/iic/speech_campplus_sv_zh_en_16k-common_advanced), [3D-Speaker egs/voxceleb/sv-cam++](https://github.com/modelscope/3D-Speaker/tree/main/egs/voxceleb/sv-cam%2B%2B).
- **CAM++ (paper, VoxCeleb-trained, 7.18M params):** VoxCeleb1-O / E / H EER 0.73 / 0.89 / 1.76%; CN-Celeb 6.78% — [CAM++, arXiv 2303.00332](https://arxiv.org/abs/2303.00332).
- **TitaNet:** S 6.4M params, 1.15% VoxCeleb1; L 25.3M params, 0.68% VoxCeleb1. Both 192-dim — [TitaNet, arXiv 2110.04410](https://arxiv.org/abs/2110.04410).
- **WeSpeaker ResNet34-LM:** VoxCeleb1-O / E / H 0.797 / 0.937 / 1.695%. **ResNet293-LM:** 0.532 / 0.707 / 1.311% — [WeSpeaker VoxCeleb v2 README](https://github.com/wenet-e2e/wespeaker/blob/master/examples/voxceleb/v2/README.md).

**ReDimNet / ReDimNet2 (not in sherpa-onnx)**
- ReDimNet2 VoxCeleb1-O EER: B0 (1.1M params) 1.04%, B2 (3.6M) 0.57%, B6 (12.3M) 0.29%. VoxCeleb1-H: 1.97 / 1.41 / 0.99%. Weights are GitHub release assets, and the README recommends the `lm` variant — [PalabraAI redimnet2 wiki](https://github.com/PalabraAI/redimnet2/wiki) (search-result summary; I did not open the wiki tables myself).
- The ReDimNet2 family spans 1.1M–12.3M params and 0.33–13 GMACs; the top model reaches 0.287% on VoxCeleb1-O — [ReDimNet2, arXiv 2603.11841](https://arxiv.org/abs/2603.11841).
- The only ONNX export found is community-made and does not suit sherpa-onnx — [soniqo/ReDimNet2-B6-ONNX-FP32](https://huggingface.co/soniqo/ReDimNet2-B6-ONNX-FP32):
  - Input is a raw waveform of **fixed shape [1, 96000]** (6 s at 16 kHz). Output is a 192-dim L2-normalised embedding.
  - 48.9 MiB, MIT licence, 245.5 ms warm CPU inference per 6 s.
  - The card tells users to "repeat clean two-to-six-second speech to fill the input".
- An OpenVoiceOS `redimnet-b2-vox2-onnx` repo exists but has no model card — [HF OpenVoiceOS/redimnet-b2-vox2-onnx](https://huggingface.co/OpenVoiceOS/redimnet-b2-vox2-onnx).

**Own measurement: dimension and CPU cost** (median of 10 runs on a 2 s clip, `num_threads=1`, `galla:latest` arm64)

| Model | Dim | ms per 2 s clip |
|---|---|---|
| CAM++ zh_en_advanced | 192 | 57 |
| CAM++ zh-cn common | 192 | 58 |
| CAM++ en_voxceleb | 512 | 58 |
| WeSpeaker CAM++_LM | 512 | 58 |
| TitaNet-S | 192 | 37 |
| TitaNet-L | 192 | 145 |
| ERes2Net en_voxceleb | 192 | 147 |
| ERes2Net-base-200k | 512 | 148 |
| WeSpeaker ResNet34-LM | 256 | 185 |
| ERes2NetV2 zh-cn | 192 | 336 |
| ERes2Net-large (3D-Speaker data) | 512 | 530 |
| WeSpeaker ResNet293-LM | 256 | 1,076 |

These agree with earlier note A's 1/3/5 s table, for example ERes2NetV2 at 101 / 293 / 460 ms.

**Own measurement: separation on Galla's synthetic Indian-voice bench**

Pairwise cosine over clips ≥ 1 s; d′ = (mean same − mean different) / pooled SD, higher is better; "gap" = lowest same-speaker score − highest different-speaker score.

| Model | d′ full | gap full | d′ 1 s crop | gap 1 s crop |
|---|---|---|---|---|
| ERes2NetV2 zh-cn 200k | **5.97** | **+0.15** (same ≥ 0.69, diff ≤ 0.54) | 3.46 | −0.16 |
| ERes2Net-base-200k | 5.80 | +0.16 (same ≥ 0.66, diff ≤ 0.50) | 3.50 | −0.15 |
| CAM++ en_voxceleb | 5.32 | +0.01 (same ≥ 0.53, diff ≤ 0.52) | **3.90** | **+0.01** |
| CAM++ zh-cn common | 5.08 | +0.13 (same ≥ 0.70, diff ≤ 0.57) | 3.39 | −0.10 |
| **CAM++ zh_en_advanced (current)** | 4.67 | **−0.05** (same ≥ 0.54, diff ≤ 0.59) | 2.85 | −0.21 |
| TitaNet-L | 4.43 | −0.10 (same ≥ 0.50, diff ≤ 0.60) | 3.12 | — |
| ERes2Net en_voxceleb | 4.24 | — | 3.16 | — |
| TitaNet-S | 4.07 | −0.18 (same ≥ 0.47, diff ≤ 0.65) | 2.81 | −0.37 |
| WeSpeaker ResNet34-LM (raw cosine) | 3.31 | — (same ≥ 0.70, diff ≤ 0.74) | 1.67 | — |

**Own measurement: Galla's voice-level scoring, leave-one-out over all 17 clips including sub-1 s ones**

Score = mean(centroid cosine, top-3 exemplar mean). Exemplars ≥ 1 s only. "Margin" = worst-case (true voice − best wrong voice).

| Model | Top-1 correct | Worst-case margin |
|---|---|---|
| ERes2NetV2 | 17/17 | **+0.27** |
| CAM++ zh-cn | 17/17 | +0.21 |
| ERes2Net-base-200k | 17/17 | +0.21 |
| ERes2Net-large | 17/17 | +0.21 |
| TitaNet-L | 17/17 | +0.16 |
| **CAM++ zh_en_adv (current)** | 17/17 | +0.15 |
| ERes2Net en_vox | 17/17 | +0.11 |
| TitaNet-S | 17/17 | +0.09 |
| CAM++ en_vox | 17/17 | +0.05 |
| WeSpeaker ResNet34-LM | 17/17 | +0.00 |
| WeSpeaker CAM++_LM | 15/17 | −0.05 |
| WeSpeaker ResNet293-LM | 15/17 | −0.02 |

- The highest male–male (A vs C) pairwise score was:
  - 0.54 for ERes2NetV2;
  - 0.57 for ERes2Net-base-200k;
  - **0.59 for the current zh_en_advanced**, matching Galla's own report of "up to 0.62";
  - 0.63 for CAM++ zh-cn;
  - 0.65 for TitaNet-S;
  - 0.80–0.91 for the WeSpeaker ResNets.

### Inferences
- **The best "swap tonight" choice is ERes2NetV2**, provided Galla embeds once per VAD turn, not per 100 ms chunk. About 0.1–0.3 s of one CPU core per 1–3 s turn is a real-time factor of about 0.1, which is fine for one counter. It has the same 192-dim output and the same `3d-speaker` front end as today's file, so only the path and thresholds change.
- **If CPU is tight, swap to CAM++ zh-cn common.** It costs the same as today and gave a positive gap on full clips where zh_en_advanced overlapped. The evidence is mixed (see Q3): the Hindi call-centre study found its "Chinese" CAM++ the weakest of three CAM++ variants at 700 ms. So A/B it against CAM++ en_voxceleb on real recordings.
- **Score fusion** (averaging two models' cosines) did not beat the best single model on full clips. CAM++ en_vox + CAM++ zh-cn gave the best 1 s d′ (4.09 vs 3.90 single), at 2× CAM++ cost, still cheaper than ERes2NetV2 (own measurement, `ab3.py`). This is optional, not a priority.
- **No model separates 1 s clips reliably.** Every model except CAM++ en_vox had overlapping same/different ranges at 1 s, even on clean TTS. Keep Galla's rule that sub-1 s clips need a stricter score, or better, assign them by context (earlier note B, Q1 and Q5).

### Gaps
- No vendor-published CPU latency for ERes2NetV2 on x86; mine are arm64 (Apple Silicon) only.
- My bench has 4 TTS voices. It cannot show how real Indian male voices, laptop-mic noise or Hinglish code-switching shift the ranking.
- A community int8 ERes2NetV2 (about 28 MB) packaged for sherpa-onnx surfaced in search, but I did not confirm the repo or measure its accuracy.

---

## 2. Short-utterance verification: published EER at 1–2 s for these architectures. Which degrade least?

### Takeaway
This corrects earlier note A, which said no source reports 1 s numbers. FineSpeaker (Nov 2026) gives 0.5 / 1 / 2 s EERs. At 1 s on VoxCeleb1-O:

| Model | 1 s EER |
|---|---|
| ReDimNet-B4 | 4.17% |
| ERes2NetV2 | 4.87% |
| ERes2Net | 5.51% |
| CAM++ | 5.86% |
| ResNet34 | 7.19% |
| ECAPA-TDNN | 7.41% |

ERes2NetV2 has the smallest relative degradation of the shipped architectures. TitaNet has no published 1–2 s VoxCeleb numbers. On real Hindi calls cropped to 700 ms, however, TitaNet degraded least (+0.8 to +1.0 points), against +1.1 to +2.2 points for CAM++.

### Cited Findings
- **FineSpeaker** (no large-margin fine-tuning; VoxCeleb2 training) — [FineSpeaker, arXiv 2611.15288](https://arxiv.org/abs/2611.15288), full tables in earlier note B Q1:

  | Model | VoxCeleb1-O 0.5 / 1 / 2 s / full | CN-Celeb 1 s / 2 s |
  |---|---|---|
  | ERes2NetV2 | 11.32 / 4.87 / 2.13 / 0.82 | 19.95 / 15.84 |
  | CAM++ | 15.69 / 5.86 / 2.23 / 0.84 | 21.25 / 16.03 |
  | ECAPA | 18.61 / 7.41 / 2.88 / 0.98 | 23.88 / 18.15 |
  | ResNet | 16.39 / 7.19 / 3.48 / 1.00 | — |
  | ReDimNet-B4 | 11.25 / 4.17 / 1.62 / 0.57 | 17.58 / 13.77 |

- **ERes2NetV2 paper** (full enrollment, test cropped): VoxCeleb1-O at 3 s / 2 s is 0.98 / 1.48% for ERes2NetV2, against ECAPA 1.27 / 1.95% and ResNet34 1.47 / 2.12% — [ERes2NetV2, arXiv 2406.02167](https://arxiv.org/abs/2406.02167).
- **Hindi call-centre benchmark, 700 ms crops vs full VAD chunks** (chunks are "up to roughly one second"). EER on live production traffic — [Gautam, "Benchmarking Speaker Embedders in the Sub-Second Regime for Real-Time Voice AI Agents", arXiv 2611.09516](https://arxiv.org/html/2611.09516v1), Table 4:

  | Model | Full | 700 ms |
  |---|---|---|
  | TitaNet-Small | 30.57% | 31.51% |
  | TitaNet-Large | 31.13% | 31.90% |
  | CAM++ (VoxCeleb) | 31.49% | 32.59% |
  | CAM++ (3D-Speaker) | 31.31% | 33.36% |
  | CAM++ (Chinese) | 31.81% | 34.05% |

- **Own measurement (Galla bench, Q1 table):** cutting clips to their first 1 s dropped d′ by:
  - 42% for ERes2NetV2 (5.97 → 3.46);
  - 39% for CAM++ zh_en_adv (4.67 → 2.85);
  - 27% for CAM++ en_vox (5.32 → 3.90);
  - 31% for TitaNet-S (4.07 → 2.81).

  Same-speaker minimum scores fell by about 0.25–0.30, for example ERes2NetV2 0.69 → 0.42 and zh_en_adv 0.54 → 0.24. Different-speaker maxima barely moved: ERes2NetV2 0.54 → 0.59, zh_en_adv 0.59 → 0.45.

### Inferences
- In absolute 1–2 s EER, the shipped ranking is ERes2NetV2 > CAM++ > ResNet/ECAPA. ReDimNet is better still but not loadable.
- Relative robustness depends on the data:
  - TitaNet degrades least on real sub-second Hindi telephony.
  - ERes2NetV2 degrades least on VoxCeleb in FineSpeaker.
  - CAM++ en_voxceleb degraded least on Galla's TTS bench.
- Short clips mainly pull *same-speaker* scores down; *different-speaker* scores barely drop. A higher match threshold for sub-1 s clips (Galla's 0.60 rule) therefore cuts false merges but will mostly cause "unknown" or "new voice" outcomes. Treat sub-1 s clips as "attach by context", never "create new voice".

### Gaps
- No published TitaNet EER at 1–2 s on VoxCeleb or CN-Celeb was found.
- No study compares the three CAM++ checkpoints (zh_en_advanced, zh-cn common, en_voxceleb) at 1–2 s under one protocol. The Hindi paper does not name exact checkpoints, and "CAM++ (3D-Speaker)" may mean the zh_en or 3D-Speaker-dataset model.

---

## 3. Indian speakers: any evaluations on Indian data? Are Chinese+English-trained models (CAM++ zh_en) worse on Indian voices than VoxCeleb-trained ones?

### Takeaway
There is now one directly relevant study. A Nov 2026 benchmark on 400 real Hindi customer calls with sub-second chunks put all good models in a band of 28.7–31.8% EER:
- On a controlled insertion benchmark CAM++ led.
- On live traffic TitaNet-Small led.
- Of three CAM++ variants, the **VoxCeleb-trained one beat the "Chinese" one at 700 ms (32.59% vs 34.05%)**.

Separately, an accent-fairness study found that Indian-accented VoxCeleb speakers get about **10× the false-alarm rate** of US speakers at the same threshold, because *different-speaker* scores shift upward. That is exactly Galla's symptom of two Indian male voices scoring 0.62.

The evidence that zh_en is worse than VoxCeleb on Indian voices is weak but consistent across the Hindi study and Galla's 1 s crops. On Galla's full-length clips, however, the 200k Mandarin models separated best. No published evaluation of these exact sherpa files on NISP, IndicSUPERB, I-MSV or DISPLACE exists.

### Cited Findings
- **Hindi call-centre benchmark** — [arXiv 2611.09516](https://arxiv.org/html/2611.09516v1):
  - Data: 400 real customer calls, "contains no synthetic speech". Telephony audio; the population is "heavily skewed toward male Hindi speakers".
  - Protocol: enrollment = first 15 s of the call; interfering speech from other real callers inserted into silences; Silero VAD at threshold 0.55, 300 ms minimum silence; 7,607 raw utterances after VAD.
  - **Controlled benchmark, inputs under 1 s (Table 2), EER:** CAM++ 28.69%, TitaNet-L 29.62%, ECAPA-TDNN 29.78%, TitaNet-S 29.83%, SpeakerNet 47.54%.
  - **Live production (Table 4), EER / threshold at EER:**

    | Model | EER | Threshold |
    |---|---|---|
    | TitaNet-S | 30.57% | 0.3336 |
    | TitaNet-L | 31.13% | 0.3027 |
    | CAM++ (3D-Speaker) | 31.31% | 0.3256 |
    | CAM++ (VoxCeleb) | 31.49% | 0.2751 |
    | CAM++ (Chinese) | 31.81% | 0.4045 |
    | SpeakerNet | 46.13% | — |
    | ECAPA-TDNN | 51.34% | 0.0012 |

    ECAPA "collapsed from 29.8% EER on the benchmark to 51.3% in production".
  - Recommendations: TitaNet-Small on full variable-length VAD chunks; a cosine threshold of "about 0.33" for TitaNet-S, favouring precision; truncating TitaNet embeddings to the first 92 dims "matched the full-dimensional figure within noise".
  - Single author with an iitg.ac.in email; no minDCF or latency reported.
- **Accent fairness on VoxCeleb** ("VoxAccent": 159 male speakers, 17–19 per accent group). With an x-vector + PLDA baseline at a shared threshold — [Study on the Fairness of SV Systems on Underrepresented Accents in English, arXiv 2204.12649](https://arxiv.org/html/2204.12649v2):
  - India: false-alarm rate 8.63%, miss rate 5.58%.
  - USA: false-alarm rate 0.91%, miss rate 5.69%.
  - The authors attribute the gap to a rightward shift in different-speaker scores.
  - Balanced discriminative PLDA reduced India's false-alarm rate to 0.51%, at a 10.8% miss rate.
  - The study also covered ECAPA (FDR 0.990 after balancing) but reports Cllr/FDR, not EER.
- Female speakers and non-US nationalities show notable degradation on VoxCeleb — [Bias in Automated Speaker Recognition, arXiv 2201.09486](https://arxiv.org/abs/2201.09486) (search-snippet summary).
- **NISP** (345 bilingual Indian speakers, English plus mother tongue including Hindi) is proposed for cross-language SV benchmarking. I found no published SV EER on it. A 2026 paper reports ECAPA-TF *identification* accuracy on NISP, 1.24 points over an ECAPA baseline, with no EER — [NISP, arXiv 2007.06021](https://arxiv.org/abs/2007.06021), [IJECE 2026 ECAPA-TF](https://www.internationaljournalssrg.org/IJECE/2026/Volume13-Issue9/IJECE-V13I9P113.pdf).
- **I-MSV 2022** (13 Indian languages, cross-language and cross-sensor):
  - The NPU-HC ECAPA/ResNet34-SE system: best single model 1.764% EER; submissions 2.123% (constrained) and 0.630% (unconstrained) — [NPU-HC, arXiv 2211.16694](https://arxiv.org/html/2211.16694).
  - Hindi unseen-speaker EER in IndicSUPERB is 6.3–9.0% — [IndicSUPERB, arXiv 2208.11761](https://arxiv.org/abs/2208.11761).
  - Both are covered in earlier note B Q3.
- **Own measurement (Galla bench, Hindi/Hinglish lines read by Indian-accent TTS voices):**
  - On full clips the 200k-Mandarin models (ERes2NetV2, ERes2Net-base-200k, CAM++ zh-cn) gave gaps of +0.13 to +0.16, against −0.05 for zh_en_advanced and +0.01 for CAM++ en_voxceleb.
  - On 1 s crops CAM++ en_voxceleb was best (d′ 3.90, gap +0.01) and zh_en_advanced among the worst (d′ 2.85, gap −0.21).

### Inferences
- **Indian voices push different-speaker scores up.** Thresholds borrowed from Chinese or Western benchmarks, and even from Galla's TTS test, will over-merge real Indian customers, especially two men of similar age. Expect real "different male" cosines of 0.5–0.65 with the current model, and calibrate the new-voice threshold on real Indian voices.
- **The zh_en_advanced file is probably not the best CAM++ for Galla.** It was below the 200k Mandarin CAM++ on full clips and below VoxCeleb CAM++ on 1 s clips and on Hindi 700 ms calls. Its only argument was "English + Chinese training", and the evidence does not support it for Indian speakers.
- **Telephony vs laptop mic.** The 28–34% EERs in the Hindi study come from telephony audio (sample rate not stated), interfering-speaker insertion and sub-second chunks. Galla's 16 kHz mic with a 30–60 s enrollment should do much better, but those numbers are a sobering prior for sub-1 s decisions.

### Gaps
- No public SV evaluation of these sherpa-onnx files on NISP, IndicSUPERB/Kathbath, I-MSV, DISPLACE or Svarah was found. "JIVI" or IITM speaker datasets with SV results were not found either.
- The share of Indian speakers in VoxCeleb1/2 is still unconfirmed. One search snippet claimed VoxCeleb1-H has 26 Indian vs 799 US speakers, but I could not trace it to a paper, so I do not cite it.
- The Hindi study does not name exact checkpoints or sample rates, so its "CAM++ (Chinese)" may or may not be `zh-cn_16k-common`.

---

## 4. Robustness to noise and channel (laptop mic, far-field)

### Takeaway
Do not denoise before embedding: speech enhancement raised EER for every good embedder on Hindi calls. Channel and distance mismatch (enrol on one mic, test on another) costs as much as language mismatch. ERes2NetV2 has the best published cross-device and cross-distance numbers among shipped models. Enrol the shopkeeper on the same laptop mic at the counter.

### Cited Findings
- **Denoising before embedding hurts** (Hindi controlled benchmark, EER raw → DeepFilterNet):
  - CAM++ 28.69 → 30.72%
  - TitaNet-L 29.62 → 33.18%
  - TitaNet-S 29.83 → 34.72%
  - ECAPA 29.78 → 32.16%
  - DTLN was nearly neutral: ECAPA −0.45 points, CAM++ +1.69 points.
  - Recommendation: "speaker verification should consume the raw non-denoised stream"; if ASR needs enhancement, branch after capture — [arXiv 2611.09516](https://arxiv.org/html/2611.09516v1).
- **3D-Speaker test set** (cross-device / cross-distance / cross-dialect EER): ERes2NetV2-lm 6.52 / 8.88 / 11.34%; ERes2Net-large 6.55 / 9.45 / 11.01%; ECAPA 8.87 / 12.26 / 14.53% — [3D-Speaker egs/3dspeaker/sv-eres2netv2](https://github.com/modelscope/3D-Speaker/tree/main/egs/3dspeaker/sv-eres2netv2).
- **Real classroom babble:** off-the-shelf ECAPA got about 20% EER — [arXiv 2608.03623](https://arxiv.org/html/2608.03623) (earlier note B Q5).
- **Condition-matched cohorts:** short, noisy probes degrade SV, and a cohort shortened and noised to match test conditions helps score normalisation — [Nautsch et al., Interspeech 2015](https://www.isca-archive.org/interspeech_2015/nautsch15_interspeech.html).

### Inferences
- If Galla applies any noise suppression for STT (browser `noiseSuppression`, RNNoise and similar), feed the voiceprint model the raw PCM, or turn suppression off for that branch.
- Re-enrol the shopkeeper whenever the mic or counter position changes. Score the shopkeeper's high-confidence turns into the exemplar pool, as earlier note B Q2 suggests.

### Gaps
- No laptop-mic or retail-shop SV benchmark was found; the Hindi telephony and classroom studies are the closest proxies.
- Not measured: how much browser WebRTC noise suppression or AGC changes Galla's own cosine scores.

---

## 5. Score calibration: typical cosine ranges per model, and cheap ways to separate similar voices (one day of work)

### Takeaway
Raw-cosine ranges differ a lot between models, so **every swap needs new thresholds**:
- 3D-Speaker 200k models sit high: same-speaker about 0.7–0.8 on full clips.
- VoxCeleb CAM++ and TitaNet sit lower: same about 0.5–0.75, different about 0.2–0.6.
- WeSpeaker ResNets are compressed: different-speaker means of 0.57–0.66. They are unusable without mean subtraction.

Published operating points cluster around 0.27–0.41 for CAM++ and TitaNet on sub-second Hindi audio, while sherpa examples use 0.4–0.6. In a one-day budget, these are worth doing:
1. Per-model thresholds derived from Galla's own enrollment data.
2. A **relative "best minus second-best" margin rule**: closed-set top-1 was perfect on Galla's bench even where absolute thresholds overlapped.
3. Feeding raw audio (Q4).
4. Duration-tiered thresholds.

**AS-norm with a small or mismatched cohort made things much worse in my test.** Skip it unless you have hundreds of in-domain cohort clips.

### Cited Findings
- **Operating thresholds seen in the wild:**
  - Hindi telephony, threshold at EER: TitaNet-S 0.334, TitaNet-L 0.303, CAM++ 3D-Speaker 0.326, CAM++ VoxCeleb 0.275, CAM++ Chinese 0.405, SpeakerNet 0.804 — [arXiv 2611.09516](https://arxiv.org/html/2611.09516v1).
  - The ModelScope CAM++ zh-cn pipeline example passes `thr=0.31` and notes that a higher threshold is stricter — [HF mirror of the ModelScope card](https://huggingface.co/gongting/asr/blob/main/spk/README.md).
  - The sherpa-onnx examples default to 0.6 (identification) and 0.4 (dynamic enrolment) — [speaker-identification.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification.py), [speaker-identification-with-vad-dynamic.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification-with-vad-dynamic.py).
- **Own measurement: raw cosine pair ranges on Galla's bench, all 17 clips** (same-speaker min / mean; different-speaker mean / max):

  | Model | Same min / mean | Diff mean / max |
  |---|---|---|
  | zh_en_adv | 0.29 / 0.69 | 0.31 / 0.59 |
  | ERes2NetV2 | 0.48 / 0.75 | 0.33 / 0.54 |
  | CAM++ zh-cn | 0.42 / 0.72 | 0.37 / 0.63 |
  | ERes2Net-base-200k | 0.43 / 0.73 | 0.34 / 0.57 |
  | CAM++ en_vox | 0.18 / 0.62 | 0.22 / 0.52 |
  | TitaNet-S | 0.25 / 0.67 | 0.24 / 0.65 |
  | TitaNet-L | 0.23 / 0.67 | 0.20 / 0.60 |
  | WeSpeaker ResNet34-LM | 0.57 / 0.79 | 0.57 / 0.80 |
  | WeSpeaker ResNet293-LM | 0.65 / 0.84 | 0.66 / 0.91 |

  The low "same min" values come from the 0.4–0.9 s clips ("Haan", "Aur kuch?").
- Earlier note A's two-speaker Mandarin sanity check showed the same pattern: WeSpeaker ResNets scored 0.74–0.93 for *different* speakers — earlier note A Q2, own measurement.
- **Mean subtraction** (subtract the mean L2-normalised embedding of a cohort, as WeSpeaker's own scoring does) — [WeSpeaker README](https://github.com/wenet-e2e/wespeaker/blob/master/examples/voxceleb/v2/README.md). Own measurement, cohort = 22 real-mic clips from Galla's other bench sessions:
  - ResNet34-LM: different-speaker mean 0.57 → 0.15, worst-case LOO margin 0.00 → +0.05.
  - 3D-Speaker models got slightly worse: ERes2NetV2 margin +0.27 → +0.23; zh_en_adv +0.15 → +0.12.
- **AS-norm** (top-10 adaptive S-norm, same 22-clip cohort; own measurement): d′ fell sharply for every 3D-Speaker model:
  - ERes2NetV2: 5.97 → 2.03
  - zh_en_adv: 4.67 → 1.93
  - CAM++ zh-cn: 5.08 → 1.74

  Pairwise EER rose from 0–4% to 21–28%. Published AS-norm gains assume large cohorts (top-100 to top-200 of thousands) and modest gains, for example TidyVoice 2.97 → 2.70% — [Trainable AS-Norm, arXiv 2504.04512](https://arxiv.org/html/2504.04512v1), [IDLab VoxSRC-21, arXiv 2109.04070](https://arxiv.org/pdf/2109.04070), [arXiv 2607.22923](https://arxiv.org/abs/2607.22923).
- **Quality-aware calibration (QMF, which uses duration and quality as side information)** cut unseen-language EER from 3.34 to 2.73% and from 4.59 to 2.84% in TidyVoice — [arXiv 2610.11099](https://arxiv.org/html/2610.11099) (earlier note B Q4).
- **Score fusion of two models** (own measurement): no gain over ERes2NetV2 alone on full clips. On 1 s crops, CAM++ en_vox + CAM++ zh-cn gave d′ 4.09 vs 3.90 for the best single model.
- **Closed-set ranking vs open-set thresholds** (own measurement): with Galla's voice-level score, top-1 leave-one-out identification was 17/17 for every 3D-Speaker and NeMo model, including zh_en_adv. Yet its absolute same/different ranges overlapped (gap −0.05 on full clips).

### Inferences
**Cheap recipe for Galla, doable in a day**

1. **Self-calibrate from enrollment, per model.**
   - Split the shopkeeper's 30–60 s enrollment into 1.5–3 s pieces and score each against the centroid of the others. The 5th percentile gives the **match** threshold for that model, mic and session.
   - Score the shopkeeper pieces against a few other real voices: staff, team members, the other bench sessions. Their 95th–99th percentile gives the **new-voice** threshold.
   - This replaces hard-coded 0.50/0.35 and survives model swaps.
2. **Add a margin rule.** Assign to the best voice only if `best − second_best ≥ ~0.05–0.10`, and also require `best ≥ new-voice threshold`. Otherwise mark the clip "uncertain" and attach it by context. Ranking was much more reliable than absolute thresholds on the bench.
3. **Tier by duration.**
   - Under 1 s: never create a voice and never update centroids.
   - 1–2 s: may match, but create a voice only if every score is well below the new-voice threshold.
   - Over 2 s: full decisions.
   - Raising the sub-1 s match threshold, as today, reduces merges but mostly yields "unknown" (Q2).
4. **Starting points after a swap, before self-calibration.**
   - ERes2NetV2: match about 0.60, new < about 0.45. Real voices will sit lower than TTS, so verify on real recordings.
   - CAM++ en_voxceleb and TitaNet: about 0.10 lower than the current CAM++ zh_en thresholds.

   These values are derived from the bench ranges above and the Hindi EER thresholds. They are not published recommendations.
5. **Skip in a one-day build:** AS-norm, PLDA and QMF need larger labelled or cohort data. Test-time augmentation was not tested and has no source here. Use mean subtraction only if you pick a WeSpeaker model.

### Gaps
- No vendor publishes per-model target/non-target cosine distributions. All ranges here are from small own tests or derived from EER thresholds.
- No source found that measures test-time augmentation for short-clip SV on CPU.
- My AS-norm test used a 22-clip cohort of *real-mic* voices against *TTS* test clips. Cohort mismatch probably explains much of the damage, and a large in-domain cohort might help.

---

## 6. Practical swap: does sherpa-onnx load all these the same way? Gotchas (front end, 8 vs 16 kHz, thresholds)

### Takeaway
Yes. Every file in the release loads with the same `SpeakerEmbeddingExtractorConfig(model=..., num_threads=...)` call, and sherpa-onnx picks the right front end from the ONNX metadata `framework` field: `wespeaker`, `3d-speaker` or `nemo`. Any other ONNX is rejected, which rules out the community ReDimNet exports.

The real gotchas are:
1. **Embedding dimension changes:** CAM++ en_voxceleb and ERes2Net-base-200k are 512-dim, not 192. Stored voiceprints must be wiped and the shopkeeper re-enrolled; never mix models in one gallery.
2. **New thresholds per model** (Q5).
3. **WeSpeaker models need mean subtraction.**
4. **Load and warm-up time:** up to about 11 s on first load for 3D-Speaker files, per earlier note A.

All shipped models are 16 kHz.

### Cited Findings
- **Framework dispatch:** `speaker-embedding-extractor-impl.cc` reads the custom metadata key `framework` and maps `"wespeaker"`, `"3d-speaker"` and `"nemo"` to implementations. If the key is missing it logs that you must add metadata using the scripts in `scripts/wespeaker/` — [sherpa-onnx speaker-embedding-extractor-impl.cc](https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/csrc/speaker-embedding-extractor-impl.cc).
- **Front ends differ, but metadata handles them:**
  - 3D-Speaker and WeSpeaker use the "general" implementation: `sampling_rate` and `normalize_samples` come from metadata (0 for WeSpeaker, 1 for 3D-Speaker), plus optional `global-mean` feature normalisation for 3D-Speaker — [speaker-embedding-extractor-general-impl.h](https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/csrc/speaker-embedding-extractor-general-impl.h), [speaker-embedding-extractor-model-meta-data.h](https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/csrc/speaker-embedding-extractor-model-meta-data.h).
  - NeMo uses its own implementation: librosa-style mel (`is_librosa = true`), `snip_edges = true`, `remove_dc_offset = false`, window size, stride and type from metadata, and `per_feature` normalisation — [speaker-embedding-extractor-nemo-impl.h](https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/csrc/speaker-embedding-extractor-nemo-impl.h).
- **Sample rate:** the stream's feature extractor takes `sampling_rate` from the model metadata. The official example says input "sample rate can be arbitrary" (mono int16) — [speaker-identification.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification.py). Every release filename says `16k`, and the NeMo models are 16 kHz English checkpoints — [TitaNet paper](https://arxiv.org/abs/2110.04410).
- **Own measurement:** all 11 downloaded models and the image's zh_en_advanced loaded in `galla:latest` (sherpa-onnx 2.0.3) with identical code and produced the dimensions listed in Q1. The only log noise was an onnxruntime `cpuid_info` warning on arm64.
- **ReDimNet community ONNX** takes a raw waveform `[1, 96000]` input with no fbank front end and no sherpa metadata — [soniqo/ReDimNet2-B6-ONNX-FP32](https://huggingface.co/soniqo/ReDimNet2-B6-ONNX-FP32). Given the dispatch code above, it would be rejected or mis-fed by `SpeakerEmbeddingExtractor`. That is an inference from the code; I did not try it.

### Inferences
**Swap checklist for Galla**
1. Change `SPEAKER_MODEL` to `3dspeaker_speech_eres2netv2_sv_zh-cn_16k-common.onnx`, or the CAM++ zh-cn / en_voxceleb fallback, in the Dockerfile download step and config.
2. Bump a "voiceprint model id" stored next to every saved embedding, and invalidate old embeddings on mismatch. This matters especially for 512-dim models, where a dimension mismatch will crash cosine code or silently break `SpeakerEmbeddingManager(dim)`.
3. Re-enrol the shopkeeper.
4. Re-derive thresholds (Q5, step 1).
5. Run a warm-up embedding at startup.
6. Keep `num_threads` at 1–2 per extractor. ERes2NetV2 at 4 threads was only about 1.4–1.9× faster than at 1 thread (earlier note A).
7. Feed the extractor the raw (non-denoised) 16 kHz mono stream.
8. Optionally keep CAM++ loaded as a fast pre-filter and run ERes2NetV2 only on turns ≥ 1 s or when the CAM++ margin is small. The memory cost is about 100 MB total.

### Gaps
- Not tested: whether sherpa-onnx's internal resampler changes scores for 44.1/48 kHz browser input against pre-resampled 16 kHz. Galla's bench was already 16 kHz.
- Not verified on linux/amd64: the timings and any numerical differences from the x86 onnxruntime build.
