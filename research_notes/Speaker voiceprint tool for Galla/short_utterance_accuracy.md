# Speaker voiceprint reliability on short, code-mixed Indian-language utterances, and thresholds for online speaker ID (kirana counter use case)

Scope: how well speaker embeddings hold up on 0.5–3 s utterances, how much enrollment the shopkeeper needs, whether VoxCeleb/CN-Celeb-trained models carry over to Tamil/Hindi/English and to one person switching languages, what cosine thresholds people actually use and how to calibrate them, how to run online clustering with running centroids, and how to sanity-test. Researched November 2026. The use case is one laptop mic in a noisy shop, one enrolled shopkeeper, 1–4 unknown customers, and utterances often 1–3 s, sometimes under 1 s ("haan", "illa").

Reading guide: EER is the equal error rate, where false accepts equal false rejects; lower is better. VoxCeleb1-O/E/H are the standard English celebrity-interview trial lists (H is the hard one, with same gender and nationality). CN-Celeb is a harder Chinese in-the-wild set with many genres (singing, vlog, drama and others). Unless stated otherwise, the numbers come from different protocols and are not directly comparable across papers. Look at the trend within each table.

---

## Q1. How does speaker-verification accuracy degrade with test-segment duration (0.5 s, 1 s, 2 s, 3 s, full)?

### Takeaway
Modern embeddings (ECAPA-TDNN, ResNet34, CAM++, ERes2Net/V2, ReDimNet, WavLM+ECAPA) get about 0.6–1% EER on full-length VoxCeleb1-O. That rises to about 1–3% at 2–3 s, 4–7% at 1 s and 11–19% at 0.5 s. On the harder, in-the-wild CN-Celeb the same models reach about 16–18% at 2 s, 18–24% at 1 s and 23–31% at 0.5 s. Some protocols truncate both enrollment and test sides, and there 1 s gives 12–19% EER and 0.5 s gives about 27%. Below about 1 s an off-the-shelf voiceprint is close to a coin flip in hard conditions, and 2–3 s is the point where it starts to be usable.

### Cited Findings

**FineSpeaker benchmark (Yin et al., Peking Univ. and Xiaomi, arXiv 11 Nov 2026).** This is the cleanest recent side-by-side of modern models at 0.5/1/2 s. Baselines were built from 3D-Speaker configs *without* large-margin fine-tuning. ReDimNet comes from WeSpeaker. Training used VoxCeleb2 for the English tests and CN-Celeb for the Chinese tests. For short-duration evaluation, 16 short chunks per utterance are scored independently. — [FineSpeaker, arXiv:2611.15288](https://arxiv.org/abs/2611.15288)
- Full-utterance VoxCeleb1-O EER: ECAPA-TDNN (6.2M params) 0.98%, CAM++ (7.0M) 0.84%, ResNet (6.3M) 1.00%, ERes2Net 1.10%, ERes2NetV2 (17.8M) 0.82%, ReDimNet-B4 0.57%. — [FineSpeaker Table I](https://arxiv.org/abs/2611.15288)
- VoxCeleb1-O EER at **0.5 s / 1 s / 2 s**. — [FineSpeaker Table II](https://arxiv.org/abs/2611.15288)

  | Model | 0.5 s | 1 s | 2 s |
  |---|---|---|---|
  | ECAPA-TDNN | 18.61 | 7.41 | 2.88 |
  | CAM++ | 15.69 | 5.86 | 2.23 |
  | ResNet | 16.39 | 7.19 | 3.48 |
  | Res2Net | 13.85 | 6.67 | 3.29 |
  | ERes2Net | 12.37 | 5.51 | 2.56 |
  | ERes2NetV2 | 11.32 | 4.87 | 2.13 |
  | ReDimNet-B4 | 11.25 | 4.17 | 1.62 |
  | FineSpeaker (proposed) | 9.12 | 3.84 | 1.73 |

- The VoxCeleb1-H (hard) list is worse at **0.5 / 1 / 2 s**: ECAPA 21.49 / 10.49 / 4.89%, CAM++ 18.09 / 8.33 / 3.88%, ERes2NetV2 14.89 / 7.54 / 3.76%, ReDimNet-B4 14.55 / 6.44 / 3.01%. minDCF at 0.5 s is about 1.0 for almost every model, which means the models are effectively unusable at low false-alarm operating points. — [FineSpeaker Table II](https://arxiv.org/abs/2611.15288)
- **CN-Celeb (in-the-wild, harder) EER** at full / 0.5 s / 1 s / 2 s. — [FineSpeaker Table IV](https://arxiv.org/abs/2611.15288)

  | Model | full | 0.5 s | 1 s | 2 s |
  |---|---|---|---|---|
  | ECAPA-TDNN | 8.82 | 30.62 | 23.88 | 18.15 |
  | CAM++ | 7.71 | 27.62 | 21.25 | 16.03 |
  | ResNet | 7.90 | 29.00 | 21.39 | 16.76 |
  | ERes2NetV2 | 7.86 | 24.89 | 19.95 | 15.84 |
  | ReDimNet-B4 | 7.53 | 23.14 | 17.58 | 13.77 |

- At sub-0.5 s "frame-wise" granularity, utterance-level models collapse. ECAPA-TDNN gets about 38–48% EER on VoxCeleb1-O at 2–15 output frames, close to chance. — [FineSpeaker Table III](https://arxiv.org/abs/2611.15288)

**ERes2NetV2 paper (Alibaba / 3D-Speaker, Interspeech 2024).** This paper keeps enrollment at **full duration** and randomly crops the **test** utterance to 2 s or 3 s, duplicating it if it is shorter. Training was VoxCeleb2-dev with MUSAN noise, RIR and speed perturbation. It reports no 1 s condition. — [ERes2NetV2, arXiv:2406.02167](https://arxiv.org/html/2406.02167v1)
- VoxCeleb1-O EER at **3 s / 2 s**: ResNet34 1.47 / 2.12%, ECAPA-TDNN 1.27 / 1.95%, Res2Net 1.98 / 2.73%, MFA-Conformer 1.84 / 2.71%, ERes2Net 1.89 / 3.28%, ERes2NetV2 0.98 / 1.48%. Full-length ERes2NetV2 is 0.61%. — [ERes2NetV2 Table 3/1](https://arxiv.org/html/2406.02167v1)
- VoxCeleb1-H at 3 s / 2 s: ECAPA 2.59 / 3.71%, ResNet34 2.68 / 3.78%, ERes2NetV2 2.06 / 2.98%. — [ERes2NetV2 Table 3](https://arxiv.org/html/2406.02167v1)
- The authors state that the efficacy of existing models "notably diminishes when verifying short utterances". — [ERes2NetV2](https://arxiv.org/html/2406.02167v1)

**WavLM / HuBERT / wav2vec2 + ECAPA-TDNN at 3 / 2 / 1 s (Korea Univ., "Beyond Short Segments: Vector Archives", arXiv Jul 2026).** Trained on VoxCeleb2-dev. Whether enrollment is full length is not stated. — [arXiv:2609.25007](https://arxiv.org/html/2609.25007)
- VoxCeleb1-O EER at **3 / 2 / 1 s**: WavLM+ECAPA 2.39 / 5.24 / 18.44%, HuBERT+ECAPA 2.76 / 5.96 / 19.33%, wav2vec2+ECAPA 2.97 / 6.20 / 19.01%. Full length: WavLM+ECAPA 0.97%, HuBERT 1.12%, wav2vec2 1.68%. — [arXiv:2609.25007 Tables 1–2](https://arxiv.org/html/2609.25007)
- **Training on 1 s crops nearly halves 1 s EER.** WavLM+ECAPA goes from 18.44% to 10.35% at 1 s, though 3 s gets worse (2.39 to 3.17%). Their memory-augmented VAM-ECAPA reaches 8.33% at 1 s. — [arXiv:2609.25007 Table 3](https://arxiv.org/html/2609.25007)
- Stated cause: short segments "lack the rich coarticulatory cues and prosodic contours" and carry "insufficient speaker-specific information". — [arXiv:2609.25007](https://arxiv.org/html/2609.25007)

**Midpoint-truncated VoxCeleb1, ECAPA-TDNN in a WeSpeaker config (512 ch, 192-dim)** (ZS-TTS short-utterance paper, arXiv Jun 2025). Baseline EER at **0.5 / 1 / 2 s / full** is 26.83 / 12.82 / 5.39 / 2.05%. The paper says each VoxCeleb1 test utterance was truncated. It appears that both sides of the trial were shortened, which would explain the higher numbers than in the ERes2NetV2 paper, but I could not confirm this. — [arXiv:2506.14226](https://arxiv.org/html/2506.14226v1)

**SdSV Challenge 2021, Task 2 (text-independent, Persian, plus a Persian-enrollment/English-test cross-language partition).** Test utterances are 1–8 s. Enrollment is "one to several variable-length utterances" with about 4–180 s of net speech per model. The baseline is an E-TDNN x-vector with PLDA. — [SdSV 2021 evaluation plan, arXiv:1912.06311](https://ar5iv.labs.arxiv.org/html/1912.06311)
- Search snippets reported that the top Task-2 system was a fusion of 9 ResNet CNNs at 0.69% EER / 0.0319 minDCF on the eval set, and another team reached 0.84% EER / 0.0394 minDCF. This is **from search snippets only**: I could not confirm which team paper each number belongs to, or whether it pools the Persian and cross-language partitions. Candidate team papers are listed via [SJTU system paper](https://arxiv.org/pdf/2208.01933) and [LIA Task-2 paper](https://arxiv.org/pdf/2403.19634). These are heavy fusions trained in-domain, with long enrollment.

**Protocol spread (conflicting absolute numbers).** ECAPA-TDNN at 2 s is reported as 1.95% in the ERes2NetV2 paper (full enrollment, random crop), 2.88% in FineSpeaker (no large-margin fine-tuning), and 5.39% in the ZS-TTS paper (midpoint truncation). — [ERes2NetV2](https://arxiv.org/html/2406.02167v1); [FineSpeaker](https://arxiv.org/abs/2611.15288); [arXiv:2506.14226](https://arxiv.org/html/2506.14226v1)

### Inferences
- The **ranking for short segments** is consistent across papers. ReDimNet-B4 is slightly ahead of ERes2NetV2, which is ahead of CAM++, then ERes2Net, then ECAPA-TDNN and ResNet. CAM++ is the best accuracy-per-FLOP option among the light models. ERes2NetV2 and CAM++ are both in 3D-Speaker and ship as ONNX in sherpa-onnx releases. ReDimNet is in WeSpeaker.
- For a kirana shop, **CN-Celeb numbers are a better prior than VoxCeleb-O**, because the shop has noise, varied speaking styles, a non-studio mic and non-English speech. Expect about 15–20% EER at 2 s and about 20–25% at 1 s from an off-the-shelf model, and worse below 1 s. The classroom study in Q5 independently shows about 20% EER for off-the-shelf ECAPA in real babble.
- "haan" or "illa" (about 0.3–0.6 s, mostly one vowel) should be treated as **carrying no reliable identity information**. Attach it to a speaker from context (turn-taking, the last speaker, or the shopkeeper by default) rather than from its embedding.
- EER is a single operating point. In open-set ID against 1 shopkeeper plus up to 4 customer centroids, each comparison is another chance for a false match, so system-level confusion is worse than pairwise EER suggests.

### Gaps
- No paper found with CAM++, ERes2NetV2 *and* WavLM all under one identical 0.5 / 1 / 2 / 3 / 5 s protocol with full-length enrollment. FineSpeaker comes closest but has no 3 s or 5 s, and its enrollment-side length is not explicit in the extracted text.
- No published 5 s truncation numbers were found for modern models in this pass.
- I did not fetch the official SdSV 2021 results paper, so there is no per-partition (cross-language vs Persian-only) breakdown.

---

## Q2. How much enrollment audio is needed for the shopkeeper?

### Takeaway
More and longer enrollment helps steadily. About 10 s of text-independent speech clearly beats 3 s, and averaging several enrollment clips (5 or more) cuts EER substantially, with returns diminishing around 5 clips. The practical target is about 30–60 s of the shopkeeper's natural speech spread over many short clips. It should be recorded in the shop on the same laptop mic, in every language they use, and stored as both an averaged centroid and a set of exemplars.

### Cited Findings
- **10 s vs 3 s text-independent enrollment, short phrase-length tests (0.8–3 s)**, VoxCeleb-derived "VoxPhrase" Eval-1 (EER, averaged over anchor settings). — [Stabilizing Short Duration SV, arXiv:2606.16115 (Jun 2026)](https://arxiv.org/html/2606.16115v1)
  - ECAPA-TDNN: 6.59% with 10 s, 8.23% with 3 s, 10.06% with text-dependent phrase enrollment.
  - CAM++: 6.44% / 8.15% / 9.15%.
  - ERes2Net-L: 5.27% / 6.51% / 7.96%.
  - EER "continuously decreases" as text-independent enrollment grows from 1 s to 10 s (Figure 4; exact 1/2/5 s numbers are only in the figure). Text-independent enrollment beats phrase enrollment when it is over about 3 s, and is worse when it is under about 2 s. — [arXiv:2606.16115](https://arxiv.org/html/2606.16115v1)
  - Combining TI and TD enrollment with a neural re-scorer improved 3 s-enrollment EER by about 1.4–2.1 points absolute. ECAPA went from 8.23 to 6.45%, CAM++ from 8.15 to 6.03%. — [arXiv:2606.16115](https://arxiv.org/html/2606.16115v1)
- **Number of enrollment utterances.** A search-snippet summary of an end-to-end multi-enrollment study reports ECAPA-TDNN+PLDA EER falling from about 18.4% with 1 enrollment utterance through 15.5, 12.9 and 12.5% to about 10.1% with 5 or more. A separate short-utterance paper reports the benefit "seems to saturate after 5 utterances". **Snippet only, not verified against the full text; the dataset and protocol are unknown.** — [Joint speaker encoder + neural back-end with multiple enrollment utterances, arXiv:2209.00485](https://arxiv.org/pdf/2209.00485); [End-to-End TI-SV with Triplet Loss on Short Utterances (ResearchGate)](https://www.researchgate.net/publication/317416159_End-to-End_Text-Independent_Speaker_Verification_with_Triplet_Loss_on_Short_Utterances)
- The SdSV challenge, designed specifically for short-duration SV, still gave each target model **4–180 s of net enrollment speech** from one to several utterances. The short-duration stress was put on the test side (1–8 s). — [SdSV plan](https://ar5iv.labs.arxiv.org/html/1912.06311)
- sherpa-onnx's reference speaker-identification example **averages the embeddings of multiple enrollment files** per speaker (`return ans / len(filenames)`). — [sherpa-onnx speaker-identification.py](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification.py)
- When enrollment is long, test-side duration dominates. In the ERes2NetV2 protocol (full-length enrollment), ERes2NetV2 goes from 0.61% to 1.48% EER when only the test side is cut to 2 s. — [ERes2NetV2](https://arxiv.org/html/2406.02167v1)

### Inferences
- **Shopkeeper enrollment recipe.** Record 15–30 natural utterances, each 2–5 s, totalling about 30–60 s. Use the actual laptop mic at the counter, with typical shop noise, in Tamil, Hindi and English, and include a few short replies. Store (a) the mean of L2-normalised embeddings and (b) all exemplar embeddings. Score each new segment against the mean *and* against the top-k exemplars, for example the mean of the best 3 cosines.
- **Session adaptation.** The shopkeeper speaks most often. High-confidence segments (long, and well above threshold) can be appended to the exemplar pool, capped and with oldest-first eviction, to track mic and position changes. This needs a stricter threshold to avoid drift toward a customer.
- Enrollment and test conditions should match (same mic, same room). The cross-sensor evidence in Q3 shows that channel mismatch is as damaging as language mismatch.

### Gaps
- No study found that directly measures 3 s vs 10 s vs 30 s enrollment *with* 1 s tests for CAM++ or ERes2NetV2 in noisy far-field conditions.
- The exact numbers for 1 / 2 / 5 s enrollment in arXiv:2606.16115 are only in a figure, which I could not extract.

---

## Q3. Cross-lingual and Indian-language evidence: do VoxCeleb/CN-Celeb-trained embeddings work for Tamil/Hindi speakers and for one person switching languages?

### Takeaway
Embeddings do transfer to Indian languages, but language mismatch within the same speaker is consistently identified as the **dominant** cross-lingual error source, and channel (sensor) mismatch matters as much. On Indian data, small benchmark models (IndicSUPERB) get about 11–15% EER on unseen speakers. The best fine-tuned systems on the Indian cross-lingual, cross-sensor I-MSV challenge reach about 2% EER, against about 9% for an x-vector baseline. Enroll the shopkeeper in every language they speak, and consider simple language normalisation.

### Cited Findings

**IndicSUPERB / Kathbath (AI4Bharat, AAAI 2023).** — [IndicSUPERB, arXiv:2208.11761](https://arxiv.org/abs/2208.11761)
- Kathbath has about 1,684 h of read speech (formal news-domain sentences) from 1,218 contributors in 12 Indian languages, collected through the Karya crowd-sourcing platform. The noisy split is recordings rejected in quality verification. — [IndicSUPERB](https://arxiv.org/abs/2208.11761)
- The ASV setup follows SUPERB: an x-vector model trained on SID training data over FBANK or frozen SSL features, cosine similarity between x-vectors, and 50,000 trial pairs (50% same speaker), all within a language. — [IndicSUPERB](https://arxiv.org/abs/2208.11761)
- **ASV EER (Table 9), average over 12 languages.** — [IndicSUPERB](https://arxiv.org/abs/2208.11761)

  | Split | FBANK | IndicWav2Vec | XLS-R |
  |---|---|---|---|
  | Test-Known | 3.0 | 2.1 | 2.1 |
  | Test-Unknown | 11.2 | 15.3 | 12.1 |
  | Noisy-Test-Unknown | 11.2 | 15.4 | 11.6 |

  - On Test-Unknown, Tamil is 14.4 / 15.3 / 15.7% (FBANK / IndicW2V / XLS-R) and Hindi is 9.0 / 8.8 / 6.3%. Malayalam is the worst, at up to 24.4%. — [IndicSUPERB](https://arxiv.org/abs/2208.11761)
  - EER goes "to double digit numbers from single digit numbers" for unseen speakers. XLS-R, pre-trained on more speakers and languages, generalises better than the India-only IndicWav2Vec for ASV. — [IndicSUPERB](https://arxiv.org/abs/2208.11761)
- Caveat: these are small SUPERB-style back-ends trained on about 1.2k speakers, not VoxCeleb-scale ECAPA or CAM++ models. They show that Indian-language SV is not inherently easy, but they are not an estimate for modern pretrained models.

**I-MSV 2022 (Indic Multilingual and Multi-sensor SV challenge, IIT Dharwad, O-COCOSDA 2022).** Data: IITG-MV Phase-I, about 100 h from 100 speakers, 13 Indian languages, 5 sensors. The private test set has **only cross-lingual and cross-sensor trials**. — [I-MSV 2022, arXiv:2302.13209](https://arxiv.org/abs/2302.13209)
- The x-vector baseline gets 9.32% (constrained) and 8.15% (unconstrained) EER on the public test. The best systems reach **2.12% (constrained) and 0.26% (unconstrained)** EER. — [I-MSV 2022](https://arxiv.org/abs/2302.13209)
- The NPU-HC team reports 2.123% (constrained, fused) and 0.630% (unconstrained, ResNet34-SE fine-tuned) on the private test. — [NPU-HC system, arXiv:2211.16694](https://arxiv.org/pdf/2211.16694)
- These numbers are pooled across conditions. I found no language-mismatch-only breakdown. Utterances are not limited to 1–3 s.

**NISP dataset (NITK–IISc, ICASSP 2021).** It has 345 bilingual Indian speakers, each recording about 4–5 min in **both English and their mother tongue** (Hindi, Kannada, Malayalam, Tamil, Telugu), with profiling metadata. That makes it a ready-made corpus for testing same-speaker Tamil↔English and Hindi↔English shifts. — [NISP, arXiv:2007.06021](https://arxiv.org/abs/2007.06021)
- I found no published SV EER numbers on NISP in this pass. The paper reports speaker-profiling (height, age) baselines.

**General cross-lingual SV evidence.**
- Bilingual same-speaker Iberian study (BSC/UPC, arXiv Jul 2026; mHuBERT-147 fine-tuned on Common Voice). It finds that standard protocols confound language and speaker variability. Bilingual same-speaker evaluation removes part of the degradation, but **"language mismatch remains the dominant factor"**. Language switching causes systematic embedding shifts for the same speaker, with mean centroid displacement of 0.43–0.79 across language pairs. Results are given as AUC or shift metrics, not EER. — [arXiv:2607.01161](https://arxiv.org/html/2607.01161v1)
- TidyVoice 2026 challenge (40 training languages, 38 unseen eval languages). On the SimAM-ResNet34 baseline (VoxBlink2+VoxCeleb2 pretrained, TidyVoice fine-tuned), dev EER is 2.97% with plain cosine and 2.70% with AS-Norm. Language-subspace projection (NAP, estimated from same-speaker cross-language differences) brings it to **2.18%**. — [Simple Language Normalization Wins, arXiv:2607.22923](https://arxiv.org/abs/2607.22923)
- TidyVoice 2026, Ant Group, w2v-BERT 2.0 front-end. Dev EER is 1.03%, rising to 3.34% on eval-A (unseen test languages) and 4.59% on eval-U (38 unseen languages). Quality-measure-function (QMF) calibration lowers these to 2.73% and 2.84%. ReDimNet-B6 with QMF gets 2.52% and 3.43%. — [arXiv:2610.11099](https://arxiv.org/html/2610.11099)
- Dual-LoRA (search snippet). The worst cross-lingual condition, same-speaker/different-language against different-speaker/same-language, was reported at 5.19% EER, reduced to 1.62% with adversarial disentanglement. **Snippet only; the dataset and model were not verified.** — [Dual-LoRA, arXiv:2604.26327](https://arxiv.org/html/2604.26327)
- Older NIST SRE bilingual work with i-vectors (2014): language mismatch "significantly degrades" speaker recognition. Phoneme-histogram normalisation gave a 62% relative EER improvement in mismatched trials, reaching 1.66%. This is a snippet of an older system. — [Spoken language mismatch in SV (UTD, SLT 2014)](https://crss.utdallas.edu/Publications/CP-SLT-2014_LangMismatchSID-AM-JH-0000372.pdf)
- SdSV 2021 included a cross-language (Persian enrollment, English test) partition and expected it to be harder, "because of the addition of within-speaker cross-language variability". — [SdSV plan](https://ar5iv.labs.arxiv.org/html/1912.06311)

**DISPLACE (diarization of code-mixed Indian conversations).** Recordings are far-field, single-channel, from an omnidirectional recorder, in rooms with 3–5 participants. They contain one Indian L1 plus Indian English (9 Indian languages overall), with natural code-switching, overlap, reverberation and noise. — [DISPLACE 2024, arXiv:2406.09494](https://arxiv.org/html/2406.09494v1)
- Speaker-diarization DER on DISPLACE-2023 eval: the 2023 baseline gets 32.18%, the 2024 baseline (ETDNN x-vectors, PLDA, spectral clustering, overlap detection) 29.96%, and the best team (T1) 21.27%. — [DISPLACE 2024](https://arxiv.org/html/2406.09494v1); [DISPLACE 2023, arXiv:2303.00830](https://arxiv.org/abs/2303.00830)

**FineSpeaker cross-corpus behaviour.** The same architectures lose about 8–10× more at full length on CN-Celeb (about 7.5–8.8% EER) than on VoxCeleb1-O (about 0.6–1.0%). This shows how strongly domain (genre, channel, language) affects even long-utterance accuracy. — [FineSpeaker Tables I and IV](https://arxiv.org/abs/2611.15288)

### Inferences
- Speaker identity is largely language-independent at the voice-timbre level, so VoxCeleb-trained models will work on Tamil or Hindi speakers. Accuracy will still sit below the published VoxCeleb numbers. A same-speaker Tamil↔Hindi switch lowers that speaker's cosine score, and the drop is largest on short segments.
- **Mitigations, in priority order:**
  1. Multi-language enrollment for the shopkeeper.
  2. Keep exemplars per language rather than a single mean.
  3. Optionally, NAP-style language-subspace removal, if you can record a few bilingual same-speaker pairs (for example from NISP or from the team's own staff).
  4. Prefer models trained on multilingual data: VoxBlink2-, CN-Celeb- or 3D-Speaker-trained models, or w2v-BERT/XLS-R front-ends. VoxCeleb is mostly English.
- DISPLACE DER of about 21–32% on Indian far-field conversations is the most realistic public reference for "who spoke when" in multi-party Indian speech with one distant mic. A kirana counter has fewer speakers but more noise.

### Gaps
- No public EER found for an off-the-shelf VoxCeleb-trained ECAPA, CAM++ or ERes2Net on Tamil/Hindi **same-speaker cross-language** trials (for example on NISP). This would be a cheap, high-value internal experiment.
- I-MSV results are not split by language mismatch vs sensor mismatch, and the private-test durations are unknown to me.
- No SV results were found for Svarah (to my knowledge an Indian-accented English ASR benchmark, not verified in this pass) or for any "Vox-Indic" dataset. I found no dataset by that name.
- No study found that looks at **intra-utterance code-mixing** (Tamil+English within one 2 s utterance) and its effect on embeddings.

---

## Q4. Practical cosine thresholds and quick calibration

### Takeaway
Default thresholds are model-specific and differ widely: SpeechBrain ECAPA uses 0.25, the sherpa-onnx speaker-ID example uses 0.6, and third-party WeSpeaker ResNet34 code uses about 0.5. None of them is calibrated for 1 s noisy code-mixed speech. Short and noisy segments push same-speaker cosine scores down, so one global threshold trades many false "new customer" splits against many false merges. Calibrate on site with a small labelled set, use thresholds that depend on duration (or QMF), add an "uncertain" band, and consider AS-Norm.

### Cited Findings
- **SpeechBrain** `SpeakerRecognition.verify_batch(..., threshold=0.25)` uses `torch.nn.CosineSimilarity`, and the prediction is `score > threshold`. The docstrings call it "cosine distance", but it is a similarity. — [SpeechBrain speaker.py](https://github.com/speechbrain/speechbrain/blob/develop/speechbrain/inference/speaker.py)
- **sherpa-onnx** `speaker-identification.py` has `--threshold` default **0.6** and uses `SpeakerEmbeddingManager.search(embedding, threshold)`, which returns "unknown" if nothing clears the threshold. The example model is `wespeaker_zh_cnceleb_resnet34.onnx`. — [sherpa-onnx example](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification.py)
- A third-party Rust diarization crate (phostt) uses WeSpeaker ResNet34 ONNX with L2-normalised embeddings and a **default cosine threshold of 0.5**, creating a new speaker when no centroid clears it. This is a project choice, not an upstream default, and is a secondary source. — [phostt diarization.rs](https://docs.rs/crate/phostt/0.2.3/source/src/inference/diarization.rs)
- **AS-Norm** gives modest but consistent gains: TidyVoice dev EER goes from 2.97% (cosine) to 2.70% (AS-Norm) on SimAM-ResNet34. — [arXiv:2607.22923](https://arxiv.org/abs/2607.22923)
- **Quality-aware calibration (QMF)** substantially reduces EER on unseen-language eval sets. w2v-BERT 2.0 goes from 3.34 to 2.73% on eval-A and from 4.59 to 2.84% on eval-U. — [arXiv:2610.11099](https://arxiv.org/html/2610.11099)
- At 0.5 s, minDCF is about 1.0 for nearly all models on VoxCeleb1. No threshold gives a useful low-false-alarm operating point at that duration. — [FineSpeaker Table II](https://arxiv.org/abs/2611.15288)

### Inferences
- **A threshold value cannot be carried over between models.** ECAPA (SpeechBrain), CAM++ and ERes2Net (3D-Speaker) and ResNet34 (WeSpeaker) each have different score distributions. Even the same model shifts its same-speaker distribution down on short or noisy input.
- **Quick on-site calibration recipe** (about 15 minutes):
  1. Record the shopkeeper saying 20–40 short utterances (0.5–3 s, mixed languages) at the counter with normal shop noise. Record 3–5 other people (staff, family, team members) the same way.
  2. Compute all same-speaker and different-speaker cosine scores against the enrollment centroid and between pairs. Bucket them by duration of the shorter segment: under 1 s, 1–2 s, 2–3 s, over 3 s.
  3. For each bucket, plot the two histograms. Pick `T_accept` (for example the point with 1–2% false accept against the shopkeeper) and `T_new` (below which a "new customer" is created). Scores between the two are "uncertain": defer the decision or attach by context.
  4. Optionally, keep a cohort of about 200–1,000 embeddings from other speakers (public Indian speech, for example Kathbath or IndicVoices clips, or VoxCeleb) for AS-Norm. This makes thresholds more stable across noise levels.
- Before shipping, sanity-check the chosen thresholds against the defaults (0.25 SpeechBrain, about 0.5–0.6 WeSpeaker or sherpa-onnx). A calibrated value far from those for the same model suggests a bug, such as unnormalised embeddings or a sample-rate mismatch (most models expect 16 kHz mono).

### Gaps
- I did not verify a documented default threshold for 3D-Speaker CAM++/ERes2Net or for the WeSpeaker CLI in this pass.
- No published duration-bucketed cosine-score distributions were found for these models, so the size of the shift at 1 s is not quantified here. The team will need to measure it.

---

## Q5. Online clustering / identification strategy, noise, far-field mic, overlap

### Takeaway
Online diarization systems avoid letting short or low-activity segments create or update speaker centroids. Diart, for example, only lets "long" speakers update or spawn centers and caps the speaker count. Real noisy multi-speaker rooms push off-the-shelf ECAPA to about 20% EER even with full utterances. For a kirana counter, the design should be:
- a minimum duration to *create* a new customer;
- merging contiguous short segments before embedding;
- multiple exemplars per speaker, with max or top-k scoring;
- time-decay or expiry of customer clusters;
- defaulting unresolved short segments by context.

### Cited Findings
- **diart OnlineSpeakerClustering** (open-source streaming diarization). — [diart clustering.py](https://github.com/juanmc2005/diart/blob/main/src/diart/blocks/clustering.py)
  - A local speaker counts as active only if its peak segmentation activation is at least `tau_active`.
  - A speaker is "long" (allowed to update or create a center) only if mean activation is at least `rho_update`.
  - Assignments farther than `delta_new` (cosine distance) are discarded.
  - The tracked-speaker cap is `max_speakers` (default 20).
  - Centroids are **running sums** (`self.centers[g_spk] += embeddings[l_spk]`), so in cosine space they behave like means.
  - **A missed (unmatched) speaker gets a new center only if it is long and a slot is free.** Short unmatched speakers are attached to the nearest free existing center. Only matched, long speakers update centers, which keeps brief or noisy segments from corrupting centroids.
- **Online identification of new speakers with short segments.** Velez, Rascon and Fuentes-Pineda (Applied Soft Computing, 2020) build open-set online identification on top of pairwise *verification* with a **voting scheme** over enrolled exemplars, which avoids retraining when new speakers appear. It targets short segments for robots and IoT devices. The abstract has no numbers. — [arXiv:2003.03432](https://arxiv.org/abs/2003.03432)
- **Real noisy rooms.** Speaker verification in real 6th–8th grade classrooms, with mixed desk and worn mics and heavy group-discussion babble:
  - Off-the-shelf SpeechBrain ECAPA-TDNN (VoxCeleb): **20.26% average EER**.
  - ECAPA fine-tuned on classroom data: 16.44%.
  - WavLM-TDNN, two-stage: 15.40%.
  - Folds with more group discussion were worse (ECAPA 23.75%).
  - On a Spanish/English multilingual subset: ECAPA 22.43%, fine-tuned 16.82%, WavLM-TDNN 15.89%.

  — [Speaker Verification Under Real Classroom Conditions, arXiv:2608.03623](https://arxiv.org/html/2608.03623)
- **Far-field Indian multi-party speech.** DISPLACE's best diarization DER is about 21% and its baselines about 30–32%, on single-channel far-field recordings with overlap, noise and code-switching. — [DISPLACE 2024](https://arxiv.org/html/2406.09494v1)
- **Local temporal context helps short segments.** FineSpeaker's gains at 0.5 s and 1 s come from pooling over neighbouring frames and short-range context, for example 9.12% vs 11.32% (ERes2NetV2) at 0.5 s on VoxCeleb1-O. — [FineSpeaker](https://arxiv.org/abs/2611.15288)
- **Training-recipe lever.** Training or fine-tuning on 1 s crops cuts 1 s EER from 18.4% to about 10.3% for WavLM+ECAPA. — [arXiv:2609.25007](https://arxiv.org/html/2609.25007)
- Training-time noise augmentation (MUSAN noise, RIR reverb) is standard in the 3D-Speaker recipes behind CAM++ and ERes2NetV2. — [ERes2NetV2](https://arxiv.org/html/2406.02167v1)

### Inferences
These are the recommended engineering choices for the kirana app.
1. **VAD, then turn-level merging.** Concatenate VAD segments separated by short gaps (under about 300–500 ms) with no detected speaker change before embedding. One 2.5 s embedding is worth much more than three 0.8 s embeddings.
2. **Duration gates.**
   - Under about 1 s: do not create a speaker and do not update centroids. Label by context (the previous speaker, or the shopkeeper if the score against them is above a lenient threshold), or leave it "unknown".
   - 1–2 s: may *match* existing speakers but should not create a new one unless the score is far below the shopkeeper and customer thresholds.
   - Over 2 s: full decisions are allowed.
3. **Shopkeeper first.** Test the shopkeeper's exemplars first, with a calibrated duration-specific threshold. The shopkeeper is the prior-most-likely speaker, so bias ties toward them.
4. **Customers.**
   - Keep up to about 5–10 exemplars per customer, plus a mean. Score with the maximum or the top-3 mean, which handles language switching and noise variability better than a single running mean.
   - Expire customers after N minutes of silence. Cap active customers at about 4 to bound false-merge chances.
   - Allow a **retroactive merge**: if two customer clusters' centroids become similar after more audio arrives, merge them.
5. **Running-mean caution.** Only update a centroid with long, high-confidence segments, as diart does. Weight each update by duration rather than counting each utterance equally.
6. **Overlap.** On a single laptop mic, overlapped speech (shopkeeper and customer talking at once) produces mixed embeddings. Detect it (pyannote-style segmentation models flag overlap) and exclude those segments from centroid updates.
7. **Model choice.** Prefer CAM++ (light, strong on short segments) or ERes2NetV2 / ReDimNet over vanilla ECAPA or ResNet for 1–2 s inputs. If there is time, fine-tune briefly on short crops of Indian-language data (for example Kathbath or IndicVoices) with noise augmentation.

### Gaps
- I did not retrieve diart's published default or tuned values for `tau_active`, `rho_update` and `delta_new`.
- No quantitative study found comparing single running-mean centroids against multi-exemplar scoring for open-set online ID on short segments. The recommendation rests on the variability evidence above, not on a direct benchmark.
- No laptop-mic or retail-environment SV benchmark was found. The classroom and DISPLACE studies are the closest proxies.

---

## Q6. Quick sanity tests without real recordings (TTS voices) and why they overestimate

### Takeaway
TTS voices make a cheap smoke test for the pipeline (thresholding logic, new-speaker creation, centroid handling), but they will overestimate accuracy. A synthetic voice is unrealistically consistent from one utterance to the next and has none of the real-world variability that hurts short-utterance SV: noise, mic distance, overlap, emotion, and code-switching within one voice. Published work also shows that embedding models treat synthetic speech differently from real speech.

### Cited Findings
- ZS-TTS for short-utterance SV, using ECAPA-TDNN (WeSpeaker config) on truncated VoxCeleb1 with NaturalSpeech 3, CosyVoice and MaskGCT. — [arXiv:2506.14226](https://arxiv.org/html/2506.14226v1)
  - Replacing real speech with zero-shot TTS clones of the same speaker **degrades** SV. Full-length EER is 2.05% for real speech, 11.72% for NaturalSpeech 3 alone, 3.92% for CosyVoice alone and 3.17% for MaskGCT alone. At 1 s it is 12.82% real against 15.81–28.12% for TTS alone.
  - Fusing real and TTS embeddings gives 10–16% relative EER reduction, mostly at short durations. The best 1 s result is 10.77% (CosyVoice+MaskGCT weighted mean) against 12.82%.
  - "longer synthetic speech does not yield the same benefits as longer real speech in reducing EERs".
- Real-room degradation is large even for full utterances: off-the-shelf ECAPA gets about 20% EER in classroom babble. A clean TTS test cannot reveal this. — [arXiv:2608.03623](https://arxiv.org/html/2608.03623)
- Corpus and domain shift alone multiplies full-length EER by about 8–10× (VoxCeleb1-O about 0.6–1% against CN-Celeb about 7.5–8.8% for the same architectures). — [FineSpeaker](https://arxiv.org/abs/2611.15288)

### Inferences
- **Why TTS-based tests overestimate.**
  1. Each TTS voice is effectively one fixed embedding plus a little variation, so same-"speaker" cosine scores sit unrealistically high and tight.
  2. Different TTS voices can be either too easy to separate, because they have distinct timbres, or artificially confusable, because voices from one vocoder share artefacts. Neither matches real customers.
  3. There is no noise, reverb, laptop-mic coloration, overlap, Lombard effect (people speaking louder in noise), or emotion.
  4. Indian-language TTS voices may not carry natural code-switching.

  Thresholds tuned on TTS will be **too high** for real speech. Real same-speaker scores will fall below them, and the system will spawn spurious "new customers".
- **Better cheap tests.**
  - Use public real Indian-speech corpora (Kathbath via IndicSUPERB, NISP for same-speaker English↔native-language pairs, IndicVoices). Cut them to 0.5 / 1 / 2 / 3 s and mix in shop-like noise (MUSAN babble or market recordings) at 0–10 dB SNR.
  - Play recordings through a speaker and re-record them on the actual laptop mic at counter distance.
  - Record 10 minutes of team members role-playing shopkeeper and customers in Tamil, Hindi and English in a noisy room. This is more valuable than any TTS test.
- If TTS is used, at least add noise and room-impulse convolution, and re-record through the laptop mic. Report TTS results only as an upper bound.

### Gaps
- No paper found that directly measures how TTS-based *test sets* (TTS voices as distinct speakers) inflate SV accuracy compared with real speakers. The overestimation argument above is an inference from the cited evidence on real–synthetic mismatch and real-room degradation.
