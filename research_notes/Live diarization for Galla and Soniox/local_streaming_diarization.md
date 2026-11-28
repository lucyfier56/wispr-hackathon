# Local / open-source streaming speaker diarization on CPU (linux/arm64 Docker on Apple Silicon) for Galla's kirana counter

Research date: 2026-11-28. These notes build on two earlier files and only add to or correct them:
- `research_notes/Speaker voiceprint tool for Galla/diarization_toolkits.md` (2026-11-27). It already covers sherpa-onnx offline diarization RTF, diart's design and 2021 DER, pyannote 3.1 / community-1 DER and dependencies, the Streaming Sortformer v2 latency/DER tables, the Nemotron-3-Diarization card, DISPLACE 2023/2024, and an enrolled-gallery recipe.
- `research_notes/Live transcription API with diarization/realtime_diarization_behaviour.md` (hosted APIs; out of scope here).

Galla is now Hindi/Hinglish only; Tamil was dropped on 2026-11-28. Hosted APIs and embedding-model comparisons are out of scope.

GitHub state (PR status, last commits) was read live from the GitHub REST API on 2026-11-28. "Search summary" marks claims taken from a search-engine summary where the page itself was not read; treat those as lower confidence.

**Corrections and additions to the earlier notes, in one place:**
1. **sherpa-onnx is gaining Sortformer support, but it is not merged.** PR #4032 adds NVIDIA Nemotron-3-Diarization (Sortformer, up to 8 speakers) as ONNX, FP32 and INT8, to sherpa-onnx's *offline* diarization API. It has been tested on Linux arm64 and Apple Silicon, and it is still open (last updated 2026-11-17). The earlier note said Nemotron needs NeMo, torch and Python ≥3.12; this PR is a torch-free path once it lands. Two related PRs merged in Nov 2026: #4240 (`min_active_ratio`) and #4244 (`OfflineSpeakerDiarization.CreateStream()`). #4244 is **not** incremental streaming.
2. **Sortformer v2.1 has a different licence from v2.** `diar_streaming_sortformer_4spk-v2.1` is under the **NVIDIA Open Model License**. The CC-BY-4.0 noted earlier applies to v2.
3. **DiariZen weights are CC BY-NC 4.0 (non-commercial).** The code is MIT.
4. **Nemotron 3 Diarization now has a paper** (arXiv 2611.12246, 9 Nov 2026). It gives 99M parameters and per-latency DER against Sortformer v2.1 and DiariZen. All throughput figures are GPU-only.
5. **New Hindi evidence: DISPLACE-M 2026.** This is Hindi-primary, code-switched speech on far-field phone mics. A participant paper gives exact numbers: zero-shot DiariZen reaches about 9–10.5% DER, and a cascaded ECAPA + spectral clustering pipeline reaches 8.99% with oracle VAD but 17.37% with Silero VAD.

---

## Q1. Overall comparison: which local options exist, and how do they compare on accuracy, latency, CPU cost, ARM/Docker, dependencies, speaker cap, overlap, enrollment and licence?

### Takeaway
No open model is both truly streaming and proven to run in real time on a few ARM CPU cores in Docker without PyTorch.
- **Most accurate streaming option:** Nemotron-3-Diarization (DIHARD III 13.2% at 1.04 s latency, 8 speakers, OpenMDW licence). Its only torch-free route is an unmerged sherpa-onnx PR exposed as an *offline* API, and no CPU RTF has been published.
- **Cheapest true streaming model on CPU:** LS-EEND, RTF 0.028 on one x86 core at about 1 s latency. It works at 8 kHz, and the repo states no licence.
- **diart:** it works but is frozen on the torch/pyannote 3.x / numpy<2 stack.
- **Offline-only:** DiariZen and pyannote community-1 have no streaming mode.

For Galla, the existing design is the most deployable local option for the 30 Nov deadline: per-line VAD, CAM++ embedding, enrolled shopkeeper, then online clustering. Optionally add a small ONNX segmentation model to split lines that contain a speaker change.

### Cited Findings
Summary matrix. Sources are given per row and in Q2–Q8.

| System | Streaming? | Algorithmic latency | Best published accuracy (DER %) | CPU evidence | Deps / torch-free path | Max speakers | Overlap | Enrollment injectable? | Licence |
|---|---|---|---|---|---|---|---|---|---|
| Nemotron-3-Diarization (NVIDIA, 2026-09) | Yes (AOSC) | 0.32 / 1.04 / 30.4 s | DIHARD III 13.55 / 13.18 / 12.73; CALLHOME 11.32 / 10.29 / 9.10 ([paper](https://arxiv.org/html/2611.12246v1)) | None published; GPU RTFx 12.5 at 0.32 s and 38 at 1.04 s (batch 1, eager) ([paper](https://arxiv.org/html/2611.12246v1)) | NeMo + torch; or ONNX FP32/INT8 via **unmerged** sherpa-onnx PR #4032 ([PR](https://github.com/k2-fsa/sherpa-onnx/pull/4032)) | 8 | Yes (multi-label frames) | Not supported natively | OpenMDW-1.1 ([paper](https://arxiv.org/html/2611.12246v1)) |
| Streaming Sortformer 4spk v2.1 | Yes | 0.32 / 1.04 / 30.4 s | DIHARD III 19.85 / 19.60 / 19.09 ([Nemotron paper](https://arxiv.org/html/2611.12246v1)); card: 20.21 at 1.04 s ([card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2.1)) | ORT CPU: 467 ms per 30 s call on 12 x86 threads, 505 MB RSS (30 s profile only) ([soniqo](https://huggingface.co/soniqo/Sortformer-Diarization-4spk-ONNX)) | NeMo + torch; or community ONNX with host-side cache logic | 4 | Yes | Not supported natively | NVIDIA Open Model License ([card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2.1)) |
| LS-EEND (Westlake U.) | Yes (frame-wise) | ~1.07 s (9-frame look-ahead) | CALLHOME 12.11, DIHARD III 19.61, AMI 20.76 ([paper](https://arxiv.org/html/2410.06670v2)) | **RTF 0.028, 1 thread, AMD EPYC 7742** ([paper](https://arxiv.org/html/2410.06670v2)) | PyTorch reference code; community CoreML exports (Apple only) | up to 8 | Yes | No | Repo has no licence file (GitHub API reports none) ([repo](https://github.com/Audio-WestlakeU/FS-EEND)) |
| diart (pyannote, online) | Yes (rolling 5 s buffer) | 0.5–5 s | 2021: DIHARD III 27.6 / AMI 30.4 at 1 s (prior notes) | 57 ms per chunk, Xeon Gold 5215 ([2024 study](https://arxiv.org/html/2407.04293v1)); 165 ms per 500 ms step, Cascade Lake (prior notes) | torch + pyannote.audio 3.x, numpy<2; HF-gated weights | unbounded (clustering) | Yes | Not built in (centroids can be pre-seeded by hand; inference) | MIT code |
| DiariZen (BUT) | **No** (offline) | n/a | DIHARD III 14.5, AMI 14.0, VoxConverse 9.2 ([card](https://huggingface.co/BUT-FIT/diarizen-wavlm-large-s80-md)) | GPU RTFx about 20 ([benchmark](https://arxiv.org/html/2509.26177v1)); no CPU figure | torch + transformers + pyannote | ≤3 or ≤4 overlapping per chunk; global via clustering | Yes | No | Code MIT, **weights CC BY-NC 4.0** ([card](https://huggingface.co/BUT-FIT/diarizen-wavlm-large-s80-md)) |
| pyannote community-1 / 3.1 | No (offline) | n/a | DIHARD III 20.2 / 21.4 (prior notes) | Third-party: community-1 RTF about 0.82–0.86 on an M2 Pro CPU (search summary) ([diarize benchmarks](https://foxnosetech.github.io/diarize/benchmarks/)) | torch ≥2.8; gated HF weights | unbounded | Yes | No (voiceprints are premium only) | MIT code; CC-BY-4.0 gated weights |
| sherpa-onnx OfflineSpeakerDiarization (pyannote-seg-3.0 + embedding + clustering) | No (whole buffer) | n/a (re-run on a window) | No DER published for the ONNX pipeline | RTF 0.11–0.30 on a 56.9 s file, unnamed CPU (prior notes) | **Torch-free**; Galla already ships sherpa-onnx | ≤3 per 10 s window; global unbounded | ≤2 overlapping (powerset) | Not via the diarization API; yes via `SpeakerEmbeddingManager` | Apache-2.0; seg MIT |
| FASTDIAR (2026-10 preprint) | Yes | "sub-second" | No DER numbers in the abstract | "5× faster than real time on a single CPU thread" ([arXiv](https://arxiv.org/abs/2610.02941)) | No code or weights found | not stated | not stated | not stated | not stated |
| **Galla today**: Silero VAD + CAM++ + enrolled gallery + online clustering | Per line | VAD hangover + about 30 ms | Not measured | about 30 ms per clip (task context) | sherpa-onnx, no torch | unbounded | One label per line | **Yes** | Apache-2.0 / model-specific |

### Inferences
- **On DIHARD III, a local model can match or beat the hosted pyannoteAI Live-1 that Galla uses now.** Live-1 scores 19.8% DER in pyannoteAI's own streaming benchmark (prior notes). Nemotron-3 scores 13.18% at 1.04 s and Sortformer v2.1 about 19.6–20.2% in NVIDIA's numbers. The evaluators and scoring set-ups differ, so this is indicative only.
- **Every streaming option except LS-EEND and FASTDIAR lacks CPU evidence at low-latency settings.** The only Sortformer CPU figure is for the 30 s profile. See Q2 for why the 1.04 s and 0.32 s profiles cost much more per audio second.
- **Licences:** only Nemotron (OpenMDW), Sortformer v2 (CC-BY-4.0), Sortformer v2.1 (NVIDIA Open Model License), pyannote community-1 (CC-BY-4.0, gated) and sherpa's bundled models are clearly usable beyond research. DiariZen weights are non-commercial, and LS-EEND has no stated licence.

### Gaps
- No published CPU RTF, ARM or otherwise, exists for Sortformer or Nemotron at the 0.32 s or 1.04 s profiles.
- No published DER for any of these systems on short-turn retail or counter speech.
- FASTDIAR's DER numbers and release status are unknown; only the abstract was readable.

---

## Q2. NVIDIA Streaming Sortformer (v2 / v2.1) and Nemotron-3-Diarization: DER per latency, CPU/ONNX feasibility (incl. sherpa-onnx), the 4-speaker cap, licence, enrollment

### Takeaway
- **Accuracy:** Sortformer loses little accuracy between 30 s and 0.32 s latency. On DIHARD III, v2.1 moves 19.1 → 19.6 → 19.9, and Nemotron-3 moves 12.7 → 13.2 → 13.6.
- **Galla's budget:** the 1.04 s profile alone uses Galla's whole ~1 s budget, so the 0.32 s profile is the relevant one. It costs about 3× more compute per audio second than 1.04 s, measured on GPU.
- **CPU and ONNX:** there is no official ONNX export and no published low-latency CPU RTF. Community ONNX exports exist, but the host must reimplement the speaker-cache update logic. The sherpa-onnx integration (Nemotron-3, PR #4032) is unmerged and wraps the model in the offline, whole-recording API.
- **Speaker cap:** the 4-speaker cap (8 for Nemotron) counts **distinct speakers per stream**, not speakers talking at the same time. A 20-minute counter session with rotating customers will exceed it unless the stream is reset.
- **Enrollment:** neither model supports enrollment. An enrolled shopkeeper must be handled by an embedding layer on top, or possibly by priming the cache (an untested idea).

### Cited Findings
**Latency profiles and DER**
- **v2.1 card profiles.** The card lists only two configurations:

  | Profile | Latency | RTF (RTX 6000 Ada) | chunk_len | chunk_right_context | fifo_len | spkcache_update_period | spkcache_len |
  |---|---|---|---|---|---|---|---|
  | Very high | 30.4 s | 0.002 | 340 | 40 | 40 | 300 | 188 |
  | Low | 1.04 s | 0.093 | 6 | 7 | 188 | 144 | 188 |

  Frames are 80 ms. — [v2.1 card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2.1)
- **v2.1 vs v2 DER (card, collar 0 s except CALLHOME):**
  - **v2.1 at 1.04 s:**
    - DIHARD III: ≤4 speakers 15.09, ≥5 speakers 41.42, full 20.21.
    - CALLHOME: 2 spk 6.65, 3 spk 11.25, 4 spk 13.35, 5 spk 22.12, 6 spk 24.51, full 11.19.
    - Meetings: AMI SDM 20.57, AliMeeting far 15.60.
  - **v2 at 1.04 s:** DIHARD III full 19.85, AMI SDM 31.34, AliMeeting far 22.09.
  - **v2.1 vs v2:** v2.1 is much better on meetings (for example AMI SDM 20.57 vs 31.34) and slightly worse on some DIHARD figures.

  — [v2.1 card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2.1)
- **Nemotron 3 Diarization paper (arXiv 2611.12246, submitted 9 Nov 2026 to ICASSP 2027).**
  - Architecture: a pure Transformer encoder replaces FastConformer + Transformer. Parameters drop "from 117M to 99M". A learned upsampling layer moves from 80 ms to 10 ms resolution, "enabling accurate detection of short turns".
  - DER (%):

    | System | Latency | DIHARD III | CALLHOME | AMI-SDM |
    |---|---|---|---|---|
    | Sortformer v2.1 | 30.4 s | 19.09 | 10.32 | 21.42 |
    | Sortformer v2.1 | 1.04 s | 19.60 | 11.31 | 21.73 |
    | Sortformer v2.1 | 0.32 s | 19.85 | 12.67 | 23.89 |
    | Nemotron-3 | 30.4 s | 12.73 | 9.10 | 11.14 |
    | Nemotron-3 | 1.04 s | 13.18 | 10.29 | 12.80 |
    | Nemotron-3 | 0.32 s | 13.55 | 11.32 | 12.95 |
    | DiariZen (offline) | n/a | 14.5 | 14.68 | 13.9* |

    The asterisk (*) marks a different reference annotation.
  - It reports no DER on any Indian or DISPLACE set; DISPLACE-2024 and DISPLACE-M appear only in the training data.

  — [Nemotron 3 paper](https://arxiv.org/html/2611.12246v1)
- **Nemotron throughput is GPU-only.** On an RTX PRO 5000 Blackwell GPU in bf16, RTFx at batch 1 (eager / torch.compile) is:
  - Nemotron, 1.04 s: 38 / 164
  - Nemotron, 0.32 s: 12.5 / 54
  - Sortformer v2.1, 1.04 s: 16 / 42
  - DiariZen (offline): 20

  "Up to 6.4×" refers to batch 32 with compile. No CPU numbers are given. The phantom-speaker loss mainly cuts speaker over-counting (count MAE 0.491 to 0.270 at 0.32 s). — [Nemotron 3 paper](https://arxiv.org/html/2611.12246v1)
- **v2 card profiles (prior notes)** give the ultra-low profile at 0.32 s (RTF 0.180), alongside 1.04 s (0.093) and 10 s (0.005). The Sortformer paper's post-processed DIHARD III was 19.32 / 18.97 / 19.02. — [v2 card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2); [arXiv:2507.18446](https://arxiv.org/html/2507.18446v1)

**ONNX and CPU feasibility**
- **soniqo community ONNX export (of v2.1)**, run on ONNX Runtime CPU on a 24-core x86 machine:
  - Speed: **467 ms per call for about 30 s of new audio (64× realtime) at 12 intra-op threads**.
  - Memory: **505 MB resident, 1251 MB peak**.
  - Geometry: input chunk 3048 mel frames × 128, `spkcache` [1,188,512], FIFO [1,40,512]; output [1,609,4].
  - Speed was measured only for this 30 s geometry. Decision agreement with NeMo is 98.5% on a 132 s two-speaker clip.
  - Caveats: "the graph does not update the speaker cache or FIFO". The host must reimplement the Arrival-Order Speaker Cache (AOSC), whose eviction "is not plain FIFO": frames are scored by single-speaker confidence and each speaker is guaranteed a minimum share. Cache geometry is tied to the export.

  — [soniqo/Sortformer-Diarization-4spk-ONNX](https://huggingface.co/soniqo/Sortformer-Diarization-4spk-ONNX)
- **sherpa-onnx PR #4032, "Add Nemotron-3-Diarization (Sortformer) speaker diarization"**, opened 2026-10-10, still **open**, last updated 2026-11-17:
  - Adds Nemotron-3 to the **offline** speaker diarization API ("The ONNX model takes one recording at a time"). It finds "up to eight speakers on its own: no embedding model, no clustering". Audio is processed in chunks with the AOSC and FIFO kept across chunks internally.
  - Ships FP32 and dynamic INT8 ONNX. INT8 agrees with FP32 on 99.83% and 99.90% of frames (27 s and 114 s clips).
  - Tests passed: C API on Linux **arm64** and x64; Apple Silicon (`macos-latest`) FP32 and INT8 matched Linux; Python on Linux and macOS.
  - Before it ships, a maintainer must still publish `sherpa-onnx-nemotron-3-diarization.tar.bz2`. The authors state that LLMs wrote much of the code.
  - Duplicate PR #4119 was opened as a fallback.

  — [PR #4032](https://github.com/k2-fsa/sherpa-onnx/pull/4032); [PR #4119](https://github.com/k2-fsa/sherpa-onnx/pull/4119)
- **sherpa-onnx issue #3497 (2026-04-10, open):** a community Sortformer v2.1 port on a fork reaches "~99.5% parity" with NeMo. A commenter says v2.1 gave "most accurate results across all other speaker diarization solutions I have found". — [issue #3497](https://github.com/k2-fsa/sherpa-onnx/issues/3497)
- **Latest sherpa-onnx release is v2.0.3 (2026-11-22)**, which contains neither Sortformer PR. — [sherpa-onnx releases](https://github.com/k2-fsa/sherpa-onnx/releases); PR state from [PR #4032](https://github.com/k2-fsa/sherpa-onnx/pull/4032)
- **Other runtimes (search summary):** parakeet-rs (Rust) implements Sortformer v2 streaming over ONNX, reading chunk and cache settings from model metadata. — [parakeet-rs sortformer.rs](https://docs.rs/crate/parakeet-rs/0.3.5/source/src/sortformer.rs)

**Enrollment and speaker cap**
- **v2.1 card:** "It can detect a maximum of 4 speakers; performance degrades on recordings with 5 and more speakers." DIHARD III ≥5 speakers is 41.42 at 1.04 s. — [v2.1 card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2.1)
- **NVIDIA FAQ on enrollment (search summary; the page returned 403 on fetch):** enrollment "is naturally supported by the embedding step in a cascaded pipeline but requires additional architectural work in end-to-end systems". It recommends the cascaded NeMo pipeline when enrollment is needed. — [NVIDIA Nemotron-speech FAQ](https://perspectives.nvidia.com/nemotron-speech/task/faq/what-is-the-difference-between-end-to-end-neural-diarization-and-a-cascaded-spea/)
- **No target-speaker or enrollment variant** is mentioned in the Nemotron 3 paper. — [Nemotron 3 paper](https://arxiv.org/html/2611.12246v1)

**Licences**
- Sortformer v2: CC-BY-4.0 (prior notes).
- Sortformer v2.1: NVIDIA Open Model License. — [v2.1 card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2.1); [soniqo](https://huggingface.co/soniqo/Sortformer-Diarization-4spk-ONNX)
- Nemotron-3: OpenMDW-1.1, training code open. — [Nemotron 3 paper](https://arxiv.org/html/2611.12246v1)

### Inferences
- **Latency fit.** Algorithmic latency is chunk plus right context: (6+7) × 80 ms = 1.04 s, or 0.32 s for the ultra-low profile. With compute and Galla's VAD on top, the 1.04 s profile overshoots the ~1 s label budget. Only 0.32 s fits, at about 3× the per-second compute of 1.04 s (GPU ratios 12.5 vs 38 RTFx for Nemotron; 0.180 vs 0.093 RTF for Sortformer v2).
- **CPU cost estimate (first principles, unmeasured).**
  - **Why low latency is expensive:** in the 1.04 s profile, every 0.48 s step re-runs the network over about 188 (cache) + 188 (FIFO) + 6 + 7 ≈ 389 frames. The soniqo export's cache tensors are pre-encoder embeddings, so the whole encoder runs over them.
  - **Sortformer v2.1:** the 30 s profile processes about 609 frames in 467 ms on 12 x86 threads. A 1.04 s step should therefore cost roughly 0.4–0.64 × 467 ≈ 190–300 ms, i.e. **RTF ≈ 0.4–0.6 on 12 fast x86 threads**. The 0.32 s profile roughly doubles that, to about RTF 1 and borderline real-time.
  - **Docker on Apple Silicon:** typically fewer cores are allocated, so this is risky without INT8.
  - **Nemotron-3:** about 2.4× cheaper per step than Sortformer v2.1 on GPU at batch 1, so it might reach RTF of about 0.2–0.3 at 1.04 s on CPU.
  - This must be measured before relying on it.
- **Cap vs session length.** The AOSC holds 188 × 80 ms ≈ 15 s of speaker evidence and guarantees each tracked speaker a share. A customer who has left keeps occupying a speaker slot. Over a 20-minute session with many customers, the 4-slot (or 8-slot) model enters the ≥5-speaker regime, where DIHARD III DER is about 39–42%. A deployment would need stream resets, for example after N s of counter silence or every few minutes, with speakers re-mapped through Galla's voiceprint gallery after each reset.
- **Enrollment workaround (untested; no source documents it).**
  - Idea: prepend 5–10 s of the shopkeeper's enrolment audio at the start of each stream (or after each reset). Arrival order would then make the shopkeeper speaker 0, and the cache's per-speaker share would tend to keep those frames.
  - Robust fallback: map arrival-order slots to identities with Galla's CAM++ embeddings anyway.
- **Feasibility for 30 Nov:**
  - Using Sortformer or Nemotron locally means building sherpa-onnx from the PR branch (a C++ build inside the arm64 image) or writing a Python ONNX Runtime loop with hand-ported AOSC logic.
  - The PR's API is offline, so it would have to be re-run on a rolling buffer, which reintroduces arrival-order instability across calls.
  - Size: about 99M parameters, so roughly 400 MB FP32 or about 100 MB INT8. This is inferred from the parameter count; file sizes are not published.
  - This is a backup or research path, not a two-day path.

### Gaps
- No measured CPU RTF for Sortformer or Nemotron at the 0.32 s or 1.04 s profiles, and no ARM measurement at all.
- The sherpa-onnx PR gives functional parity numbers but no speed figures.
- The v2.1 release date and changelog versus v2 are not stated on the card.
- Whether the sherpa PR will be merged, and whether a streaming (incremental) API will follow, is unknown as of 2026-11-28.

---

## Q3. diart (streaming pyannote): latency/DER trade-off, maintenance status in 2026, CPU speed, dependencies

### Takeaway
- **Maintenance:** diart is effectively unmaintained. The last commit and release were 0.9.2 on 2025-02-12, with 55 open issues.
- **Stack:** it is pinned to the torch / pyannote.audio 3.x / numpy<2 ecosystem and to HF-gated pyannote weights.
- **CPU speed:** it is fast on x86, at about 57–218 ms per chunk depending on the embedding model.
- **Accuracy:** its DER is clearly worse than Sortformer and Nemotron at the same latency (DIHARD III 27.6 at 1 s, 2021 numbers).
- **Fit for Galla:** its architecture (local segmentation plus incremental clustering against global centroids) is the right blueprint for Galla. Galla already has the embedding and clustering half without torch.

### Cited Findings
- GitHub API, read 2026-11-28:
  - The last commit on the default branch is 2025-02-12 ("Update python version badge"). The one before it bumped the version to 0.9.2 on 2025-02-11.
  - The repo shows `pushed_at` 2026-06-19, probably a branch push; it is not archived; 55 open issues; 2045 stars.

  — [diart GitHub](https://github.com/juanmc2005/diart)
- PyPI 0.9.2 requires torch, torchaudio, pyannote.audio ≥2.1.1 and `numpy<2.0`. This conflicts with pyannote.audio 4.x, which needs numpy ≥2 (prior notes). — [PyPI diart](https://pypi.org/project/diart/)
- **2024 latency study (Intel Xeon Gold 5215 CPU, no GPU):** diart chunk latency (mean) by model pair:

  | Segmentation | Embedding | Latency per chunk | DER |
  |---|---|---|---|
  | pyannote/segmentation | pyannote/embedding | **57 ms** | 44.86% |
  | pyannote/segmentation-3.0 | pyannote/embedding | 61 ms | 48.79% |
  | either | WeSpeaker ResNet34-LM | 217–218 ms | not restated |
  | segmentation-3.0 | SpeechBrain ECAPA | 461 ms | not restated |

  The DER is on the study's own test material, not standard benchmarks. FS-EEND on the same CPU averaged 58 ms per chunk. — [Systematic Evaluation of Online Speaker Diarization Systems Regarding their Latency, arXiv:2407.04293](https://arxiv.org/html/2407.04293v1)
- 2021 DER at 1 s latency (prior notes): DIHARD III 27.6, AMI 30.4, VoxConverse 20.1. At 5 s: 25.0 / 27.5 / 16.8. — [arXiv:2109.06483](https://ar5iv.labs.arxiv.org/html/2109.06483)
- Clustering pipelines need each module (VAD, embedding, clustering) adapted to run online. End-to-end systems need the maximum speaker count fixed in advance, "difficult with online speaker diarization, as new speakers can always be added to an infinite input stream." — [arXiv:2407.04293](https://arxiv.org/html/2407.04293v1)

### Inferences
- **Do not adopt diart in Galla's image.** It would add torch (about 0.5 GB or more), pyannote 3.x, numpy 1.x pins and an HF token, all for a 2021-era accuracy level. Its useful ideas can be reimplemented on sherpa-onnx ONNX parts: chunk-local segmentation, a constrained Hungarian match to global centroids, and the activity-gated update ρ_update.
- The 57 ms x86 per-chunk cost suggests CPU compute is not the bottleneck for diart-style pipelines; algorithmic latency (buffer step plus latency setting) is.

### Gaps
- No ARM or Apple Silicon timing for diart was found.
- No 2025–2026 re-benchmark of diart DER with modern segmentation models was found.

---

## Q4. pyannote community-1 / speaker-diarization-3.1: offline only, or usable in sliding windows? CPU speed for short windows

### Takeaway
Both are offline whole-file pipelines with no streaming mode (prior notes). They can be re-run over a sliding window, but each run clusters from scratch, so labels are only window-local and must be linked across windows. That is exactly diart's job. The only CPU speed figure found is third-party: about 0.8× real-time factor on an Apple M2 Pro for full files. That is far too slow to re-run per line on a multi-second window inside a constrained Docker VM, and the pipeline also brings torch ≥2.8.

### Cited Findings
- Search summary; the benchmark page returned 404 on fetch. The third-party "diarize" project, on an Apple M2 Pro CPU with no GPU, lists community-1 at mean RTF 0.82 (median 0.86) and pyannote 3.1 at 1.74 mean. Self-reported, single machine. — [diarize benchmarks](https://foxnosetech.github.io/diarize/benchmarks/)
- The community-1 card gives no CPU RTF; pipelines run on CPU by default (search summary). — [community-1 card](https://huggingface.co/pyannote/speaker-diarization-community-1)
- GPU RTFx for pyannote 3.1 is about 45 (RTX A6000), against 20 for DiariZen and about 210 for Sortformer v2-stream. — [Benchmarking Diarization Models, arXiv:2509.26177](https://arxiv.org/html/2509.26177v1)
- A June 2026 paper on stride-accelerated pyannote-3.1-style pipelines uses coarser segmentation stride and per-chunk embeddings. It reports up to 12.2× speedup on AMI on an Apple M4 (MPS) over a CAM++ baseline. A fixed minimum cluster size under-counts speakers when there are fewer embeddings (VoxConverse DER 0.075 → 0.113, recovered to 0.079 with a relative min cluster size of 1% of embeddings). It does not address streaming. — [arXiv:2606.08505](https://arxiv.org/abs/2606.08505)

### Inferences
- With RTF of about 0.8 on an M2 Pro (native, not Docker), re-running community-1 on even a 10 s window would take about 8 s, so per-line use is ruled out. community-1 is only useful as an offline "post-session relabel" pass. Even that needs torch and an HF token in the image.
- The arXiv:2606.08505 finding matters for any rolling-window reuse: with few embeddings per window, minimum-cluster-size rules make clustering under-count speakers.

### Gaps
- No first-party CPU timing for community-1 on short windows was found, nor any linux/arm64 Docker timing.

---

## Q5. sherpa-onnx's speaker diarization (ONNX pyannote segmentation + embedding + clustering): can it run on short rolling windows for near-real-time? Speed on ARM

### Takeaway
- **API:** the sherpa-onnx diarization API is still whole-buffer offline as of v2.0.3 (2026-11-22). PR #4244 added `CreateStream()` / `Process(stream)`, but that stream just accumulates samples for one offline `Process`; it is not incremental.
- **Rolling windows:** running it on a short rolling window (for example the last 10 s) is computationally cheap. It is one segmentation pass plus up to 3 embeddings per 10 s chunk, about 100 ms given Galla's ~30 ms CAM++. However, labels restart each call, so cross-window linking against Galla's gallery is still needed.
- **New in Nov 2026:** PR #4240 (merged 2026-11-19) stops clustering embeddings with under 20% clean speech. This is directly relevant to short turns.
- **ARM speed:** no ARM-specific diarization RTF is published.

### Cited Findings
- **PR #4244** (merged 2026-11-20) adds `OfflineSpeakerDiarization::CreateStream()` and `Process(const OfflineStream*)` so options can be set per call. The stream "keeps the received samples" and `Process(stream)` passes them to `Process(audio, n)`. C++ only at merge; C API and Python bindings are promised "in separate PRs". — [PR #4244](https://github.com/k2-fsa/sherpa-onnx/pull/4244)
- **PR #4240** (merged 2026-11-19), "Cluster only embeddings with enough clean speech":
  - Problem: every (chunk, speaker) pair with ≥10 clean frames was getting an embedding. Many came "from very little speech (often less than 1 second)", which is noisy and "can form a cluster of their own". With `num_clusters` set, that cluster displaced a real speaker.
  - Fix: mirror pyannote's `filter_embeddings`. Embeddings with ≥20% of the 10 s window (2 s) of clean speech are clustered; the others are assigned to the nearest centroid.
  - The `min_active_ratio` option defaults to 0.2.

  — [PR #4240](https://github.com/k2-fsa/sherpa-onnx/pull/4240); [PR #4244](https://github.com/k2-fsa/sherpa-onnx/pull/4244)
- Other 2026 changes:
  - PR #3870 exposes the pyannote `window_shift_ratio` in the C API and bindings (closed Aug 2026).
  - PR #3936 adds Go bindings for diarization confidence computation (closed Sep 2026), which implies a `compute_confidence` option exists.

  — [PR #3870](https://github.com/k2-fsa/sherpa-onnx/pull/3870); [PR #3936](https://github.com/k2-fsa/sherpa-onnx/pull/3936). Titles and states come from the GitHub issue-search API; merge status was not checked.
- Earlier baseline (prior notes): RTF 0.11–0.30 on a 56.9 s file (CPU unnamed), the bundled pyannote-seg-3.0 ONNX at 7 MB, and a powerset with ≤3 speakers per 10 s window and ≤2 overlapping.

### Inferences
- **Near-real-time pattern.** Keep a rolling 8–10 s buffer. After each VAD line ends, run segmentation-3.0 ONNX over the buffer to get frame-level local speakers and overlap. Embed each local speaker's clean frames with CAM++ and match them to Galla's global gallery (enrolled shopkeeper plus customers).
  - This is diart's design on sherpa-onnx parts, with no torch. The compute is roughly one segmentation forward pass plus 1–3 embeddings, about 100 ms on CPU (estimated from Galla's measured 30 ms per CAM++ clip; segmentation not measured).
  - The main gain over per-line embedding is splitting lines that contain a turn change or overlap, and getting an overlap flag.
- The `OfflineSpeakerDiarization` clustering object is not useful for this, because it re-clusters from scratch each call. Use only the segmentation model plus Galla's own gallery logic. The segmentation model has to be called directly through ONNX Runtime; sherpa-onnx's Python API does not expose segmentation output alone. This was not verified; check the API before building.
- Under the PR #4240 rule, a 0.5–2 s Galla line would always fall in the "short" bucket: below 2 s of clean speech in a 10 s window. That confirms short lines should be assigned to existing centroids rather than seed new clusters. Galla's design already aims for this.

### Gaps
- Not verified: whether sherpa-onnx Python exposes the segmentation model standalone (frame posteriors).
- No ARM diarization RTF; no DER for the sherpa ONNX pipeline on any benchmark.

---

## Q6. DiariZen, LS-EEND / FS-EEND and other 2025–2026 state-of-the-art and newcomer systems: accuracy, streaming, CPU feasibility

### Takeaway
- **DiariZen** is the strongest open offline system: DIHARD III 14.5, ETH benchmark average 13.3% against pyannoteAI 11.2%. It is offline-only, needs torch and WavLM, runs at about 20× real time on GPU, and its weights are **non-commercial**.
- **LS-EEND** is the only end-to-end streaming model with a published single-thread CPU RTF (0.028) at about 1 s latency and up to 8 speakers. Its accuracy is similar to Sortformer v2.1 (DIHARD III 19.6). It runs at 8 kHz and has no stated licence.
- **2026 newcomers:**
  - Nemotron-3-Diarization (Sep–Nov 2026; see Q2).
  - FASTDIAR (Oct 2026), claiming 5× real time on one CPU thread with no code found.
  - Several online-clustering papers on speaker-inventory stability.

### Cited Findings
**DiariZen**
- `BUT-FIT/diarizen-wavlm-large-s80-md`:
  - Licence: weights **CC BY-NC 4.0**; code MIT.
  - Pruning: WavLM Large pruned from 316.6M to 63.3M parameters; 3.8G MACs per second of audio.
  - DER (collar 0): AMI 14.0, AISHELL-4 9.8, AliMeeting 12.5, NOTSOFAR-1 17.9, MSDWild 15.6, DIHARD3 14.5, RAMC 11.0, VoxConverse 9.2.
  - The `-v2` variant is recommended for up to 4 overlapping speakers (v1: 3).
  - No streaming is mentioned.

  — [DiariZen card](https://huggingface.co/BUT-FIT/diarizen-wavlm-large-s80-md)
- The repo was last committed 2026-08-04 (install docs moved to pip torch), with 575 stars. — [DiariZen GitHub](https://github.com/BUTSpeechFIT/DiariZen)
- **ETH "Benchmarking Diarization Models" (Sep 2025, RTX A6000):**
  - Average DER: pyannoteAI 11.2%, DiariZen 13.3%.
  - DiariZen RTFx about 20, pyannote 3.1 45, Sortformer v2-stream about 210.
  - English DER: DiariZen 7.0, SF v2-stream 14.1, pyannote 11.5. Mandarin: 10.1 / 9.4 / 19.8.
  - Missed speech was the dominant error. No Indian languages were tested.

  — [arXiv:2509.26177](https://arxiv.org/html/2509.26177v1)

**LS-EEND / FS-EEND (Westlake University; TASLP)**
- **Design:** frame-wise streaming with a causal encoder and online attractor decoder, and Retention for linear complexity. Up to 8 speakers, hour-long audio.
- **Latency:** look-ahead of 9 frames, about **1.07 s**.
- **DER without oracle SAD:** CALLHOME 12.11, DIHARD II 27.58, DIHARD III 19.61, AMI 20.76.
- **CPU speed:** **RTF 0.028 on an AMD EPYC 7742, single thread, no GPU**, against 0.247 for EEND-EDA + FW-STB on the same platform.
- **Sample rate:** 8 kHz; DIHARD and AMI were downsampled.
- **Code:** "Code is available" on GitHub; pretrained weights are not mentioned.

— [LS-EEND, arXiv:2410.06670v2](https://arxiv.org/html/2410.06670v2)
- The FS-EEND repo was last pushed 2026-05-07 and has 194 stars. The **GitHub API reports no licence**. — [FS-EEND GitHub](https://github.com/Audio-WestlakeU/FS-EEND)
- FS-EEND latency on a Xeon Gold 5215 CPU: 58 ms per chunk (2024 study, self-trained model). — [arXiv:2407.04293](https://arxiv.org/html/2407.04293v1)
- Search summary: community CoreML step-model exports of four LS-EEND variants exist (FluidInference). They target Apple runtimes and expect 8 kHz mono. — [FluidInference/ls-eend-coreml](https://huggingface.co/FluidInference/ls-eend-coreml/blob/main/README.md)

**2026 newcomers and other online work**
- **FASTDIAR** (arXiv 2610.02941, 2 Oct 2026, submitted to ICASSP 2027):
  - Design: a causal frame-level speaker encoder emitting one embedding every 80 ms from a 2 s past window, with online clustering gated on stream self-similarity, trained by distillation.
  - Claims: "sub-second latency", "runs five times faster than real time on a single CPU thread", "the most accurate streaming diarizer on low-overlap benchmarks", and degrading "far less than cache-based systems as the number of speakers grows".
  - No DER numbers, code or weights were found on the abstract page.

  — [FASTDIAR](https://arxiv.org/abs/2610.02941)
- **Speaker-inventory stability (prior notes, arXiv 2610.11278):** a candidate pool before registering a new speaker cut speaker-count error from 225% to 21%, at +0.109 s latency. — [arXiv:2610.11278](https://arxiv.org/abs/2610.11278)
- **O-EENC-SD** (Dec 2025): online end-to-end neural clustering, pitched as "hyperparameter-free" and cheaper than online end-to-end methods (search summary). — [arXiv:2512.15229](https://arxiv.org/abs/2512.15229v1)
- **Interactive correction (Sep 2025):** in a streaming ASR + diarization pipeline, each user correction adds the corrected segment's embedding to that speaker's enrollment list (search summary). — [arXiv:2509.18377](https://arxiv.org/html/2509.18377v1)
- A May 2026 Georgia Tech thesis, "Real-Time Speaker Diarization with Dynamic Enrollment Using External Knowledge", targets speaker models from limited enrollment with consistent identities (abstract only). — [Georgia Tech repository](https://repository.gatech.edu/entities/publication/9d2b673d-0d0d-4d3c-bfb3-f7595072d306)

### Inferences
- **DiariZen** is the best offline relabel model and the DISPLACE-M baseline (see Q7). For Galla it is ruled out by torch + WavLM size, offline-only operation and the NC licence.
- **LS-EEND** is the most CPU-friendly true streaming end-to-end model on paper: RTF 0.028 single-thread means about 3% of one core. Blockers:
  - 8 kHz input (16 kHz must be downsampled).
  - Unclear licence and weight availability.
  - PyTorch reference code only; an ONNX export would be custom.
  - No enrollment, arrival-order labels like Sortformer, and a cap of 8.

  It is not viable by 30 Nov.
- **FASTDIAR's** design (frame-level embeddings plus online clustering) is conceptually closest to Galla's (embeddings plus online clustering). It is worth watching if code appears.

### Gaps
- LS-EEND pretrained weights and licence status are not confirmed.
- FASTDIAR full-paper results are not read; release status unknown.
- No CPU numbers for DiariZen.

---

## Q7. Evidence on Indian / code-mixed data (DISPLACE 2023 / 2024 / 2025, DISPLACE-M 2026): how much does state-of-the-art DER degrade?

### Takeaway
There was no DISPLACE 2025. The 2026 successor, **DISPLACE-M**, is directly relevant: Hindi-primary, code-switched with Indian English and dialects, recorded on far-field mobile-phone mics at 16 kHz, mostly 2-party health conversations.
- **Results:** zero-shot DiariZen reached **10.54% dev / 9.44% eval**, and **9.21% eval** with median filtering. A cascaded SpeechBrain ECAPA + spectral clustering pipeline reached **8.99% with oracle VAD but 17.37% with Silero VAD**.
- **Degradation:** on this 2-party, low-overlap Hindi set, state-of-the-art DER does not degrade much versus English benchmarks.
- **Bottleneck:** VAD/segmentation quality, not embeddings.
- **Harder conditions:** DISPLACE 2024 (3–5 speakers, multi-language, heavy overlap) stayed at about 27% even for the winners (prior notes).

### Cited Findings
- **DISPLACE-M** (arXiv 2603.02813 v3, 5 Mar 2026, submitted to Interspeech 2026):
  - Data: Hindi primary, code-switching to Indian English and dialects (Haryanvi, Bhojpuri, Magahi); far-field mobile mic, 16 kHz WAV; field ambiance; group settings sometimes overlap; mostly 2-party conversations of 5–30 min; 260 speakers.
  - Track 1: 25 h dev, 10 h eval.
  - Baselines: DiariZen zero-shot, and DiariZen fine-tuned (AHC threshold 0.7, min cluster size 30).
  - Results: 99 teams in Phase I; the top 4 beat the fine-tuned baseline. Team 1 used a hybrid end-to-end system with 5-system fusion; Teams 2 and 3 fine-tuned DiariZen-large. Numeric DERs appear only in a figure.

  — [DISPLACE-M, arXiv:2603.02813v3](https://arxiv.org/html/2603.02813v3)
- **TCG CREST system description** (arXiv 2603.02030 v4, 10 Mar 2026), DISPLACE-M Phase I:
  - Dev set profile: 78 two-speaker recordings; average speech 88.14%, **overlap 4.08%**, SNR 32.43 dB, about 16 speaker turns per minute.
  - DER on Dev1:

    | System | Dev1 DER |
    |---|---|
    | SpeechBrain ECAPA + spectral clustering, oracle VAD | **8.99%** |
    | same, Silero VAD | 17.37% |
    | same, pyannote VAD | 17.96% |
    | same, DiariZen output as VAD | 13.40% |
    | DiariZen + AHC (zero-shot) | 10.54% (Eval 9.44%) |
    | VBx | 11.15% |
    | k-means | 10.47% |
    | DiariZen + AHC + median filter (window 29) | **10.37% dev / 9.21% eval**; 5th of 11 teams |

  - Conclusion: "the VAD module plays a crucial role", and ECAPA is "competitive" with DiariZen when gold VAD is available.
  - DiariZen config: WavLM-Base s80 (25.17M) + ResNet34 (6.6M) = 31.77M parameters. The paper's footnote links the "large-s80-md" card, an internal inconsistency.
  - Hardware: Xeon Silver + 4× L4 GPUs.

  — [TCG CREST, arXiv:2603.02030](https://arxiv.org/abs/2603.02030)
- DISPLACE 2024 (prior notes): 3–5 speakers, 9 Indian languages plus Indian English, far-field, heavy overlap. The winner used off-the-shelf powerset (30.57%), then fine-tuned (27.34%), then a DOVER-Lap ensemble (about 27.1%). The baseline was 25.45% dev / 29.96% eval in the overview, with a conflicting 34.76% elsewhere. — [arXiv:2407.12743](https://arxiv.org/html/2407.12743v1); [arXiv:2406.09494](https://arxiv.org/html/2406.09494v1)
- Nemotron-3 trained on DISPLACE-2024 and DISPLACE-M data but reports no Indian DER. — [Nemotron 3 paper](https://arxiv.org/html/2611.12246v1)

### Inferences
- **Fit to Galla:** Galla's counter is closer to DISPLACE-M (Hindi/Hinglish, phone or laptop mic, mostly 1:1 exchanges) than to DISPLACE 2024. It adds more overlap, more speakers per session and much shorter turns (0.5–2 s versus about 16 turns per minute, i.e. about 3.75 s average turns).
- **What to expect:** roughly 10% DER for a good offline system on clean 2-party Hindi audio. Expect worse for online per-line labelling with short turns and noise.
- **VAD lesson:** the oracle-vs-Silero gap (8.99% vs 17.37%) is the most transferable result. In a cascaded pipeline like Galla's, segmentation and VAD errors (missed speech, merged turns, line boundaries not matching speaker changes) cost more than embedding quality. Galla's per-line design inherits Silero's boundaries, so a line containing two speakers gets one label. A frame-level segmentation or speaker-change step is the highest-value addition.
- **Contamination:** Nemotron-3's training on DISPLACE data means any future Indian-set DER from NVIDIA would be in-domain or contaminated; zero-shot evidence on Hindi counter audio has to come from Galla's own recordings.

### Gaps
- The official DISPLACE-M Phase I leaderboard DERs (top team numbers) were not retrievable; they appear only in a figure.
- No Indian-language DER for Sortformer, Nemotron, LS-EEND or diart.
- No DER for Hindi short-turn (≤2 s) speech.

---

## Q8. For the shop scenario, is a full (end-to-end) streaming diarization model better than Galla's per-line VAD + embedding + enrolled shopkeeper + online clustering design?

### Takeaway
Probably not as the primary labeller, for three reasons:
- Galla needs identity (shopkeeper vs Customer N), which end-to-end streaming models do not provide; labels are arrival order and enrollment is unsupported.
- Galla has an open-ended number of customers over 20 minutes, which breaks fixed 4- or 8-slot caches.
- Galla runs on CPU in arm64 Docker without torch, where low-latency Sortformer or Nemotron have no measured real-time evidence.

End-to-end models do win on overlap and on turn changes inside a VAD line. The evidence-based upgrade is a **hybrid**: keep Galla's enrolled gallery and online clustering, and add frame-level segmentation (pyannote-seg-3.0 ONNX, 7 MB, already distributed by sherpa-onnx) on a short rolling buffer to split lines and flag overlap. Nemotron-3 via sherpa-onnx (once merged), with stream resets and a voiceprint mapping, is the best candidate for a fully local Live-1 backup after the deadline.

### Cited Findings
- NVIDIA's FAQ position (search summary): enrollment is naturally supported in cascaded pipelines and needs extra architectural work in end-to-end systems. NVIDIA recommends cascaded pipelines when enrollment is required. — [NVIDIA FAQ](https://perspectives.nvidia.com/nemotron-speech/task/faq/what-is-the-difference-between-end-to-end-neural-diarization-and-a-cascaded-spea/)
- End-to-end online systems must fix a maximum speaker count in advance, which conflicts with open streams. Clustering systems need each module made online. diart's hybrid (local end-to-end plus incremental clustering) is the standard compromise. — [arXiv:2407.04293](https://arxiv.org/html/2407.04293v1)
- Fixed-cap degradation:
  - Sortformer v2.1 at 1.04 s on DIHARD III: ≤4 speakers 15.09% vs ≥5 speakers 41.42%. — [v2.1 card](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2.1)
  - FASTDIAR claims cache-based systems degrade as the number of speakers grows. — [arXiv:2610.02941](https://arxiv.org/abs/2610.02941)
- End-to-end strength on short turns: Nemotron-3's 10 ms upsampling targets "accurate detection of short turns and precise boundaries". — [Nemotron 3 paper](https://arxiv.org/html/2611.12246v1)
- On Hindi far-field 2-party audio, a cascaded embedding + clustering pipeline with good segmentation (oracle VAD 8.99%) matches a state-of-the-art hybrid end-to-end system (DiariZen 10.54%). With ordinary Silero VAD it falls to 17.37%. — [arXiv:2603.02030](https://arxiv.org/abs/2603.02030)
- Embeddings from under 2 s of speech are noisy enough to form spurious clusters. sherpa-onnx now assigns them to nearest centroids instead of clustering them. — [sherpa-onnx PR #4240](https://github.com/k2-fsa/sherpa-onnx/pull/4240)
- Online inventory control (a candidate pool before registering a new speaker) sharply cuts phantom speakers (prior notes). — [arXiv:2610.11278](https://arxiv.org/abs/2610.11278)
- Interactive correction can feed corrected segments back as enrollment (search summary). — [arXiv:2509.18377](https://arxiv.org/html/2509.18377v1)

### Inferences
- **Where Galla's current design is weaker than an end-to-end model:**
  - (a) A line containing a turn change without a pause gets one label.
  - (b) Overlapped lines get only the dominant speaker.
  - (c) Very short lines (0.5–1 s) give noisy embeddings. End-to-end models use surrounding context from the cache or buffer, so they handle "haan" or "do" better in principle.
- **Where Galla's design is stronger:**
  - (a) Shopkeeper identity is direct, through enrollment.
  - (b) The speaker count is unbounded, and customers can be expired after idle time.
  - (c) Compute is about 30 ms per line on CPU, measured.
  - (d) No torch and a small image.
  - (e) Labels are deterministic and debuggable.
- **Suggested local architecture**, all in sherpa-onnx / ONNX Runtime with no torch:
  1. Rolling 8–10 s audio buffer alongside the Silero VAD line cutter.
  2. At each line end, run pyannote segmentation-3.0 ONNX over the buffer (7 MB; powerset ≤3 local speakers, ≤2 overlapping). Cut the line at any local speaker change and flag frames where two speakers overlap.
  3. Embed each sub-segment with CAM++ and match it against shopkeeper and customer centroids. Sub-segments under about 1–2 s go to the nearest centroid only (the PR #4240 rule); use a candidate pool for new customers (arXiv:2610.11278).
  4. Emit the label within VAD hangover plus about 100 ms of compute (estimated).
  5. Let user corrections ("move item to other cart") append embeddings to that speaker's centroid (arXiv:2509.18377 idea).
- **Local Live-1 backup (post-deadline):**
  - Model and runtime: Nemotron-3 INT8 through sherpa-onnx once PR #4032 is merged, or Sortformer v2.1 ONNX with hand-ported AOSC.
  - Settings: run at the 0.32 s or 1.04 s profile only after measuring CPU RTF in the arm64 container.
  - Speaker cap: reset the stream when the counter goes quiet or every few minutes to stay under 4/8 speakers, and optionally prime each stream with shopkeeper enrolment audio.
  - Identity: always map arrival-order slots to identities with CAM++ voiceprints.
  - Overall: treat the end-to-end output as a second opinion on segmentation and overlap, not as the identity source.
- **Torch:** adding PyTorch (needed for diart, community-1, DiariZen, NeMo or LS-EEND reference code) is not justified for the 30 Nov deadline. None of those options solves enrollment or the open-ended speaker count, and the ONNX paths cover the useful parts.

### Gaps
- No paper directly compares "VAD-segment embedding + enrolled gallery + online clustering" with end-to-end streaming diarization on short (≤2 s) conversational turns. The conclusions above combine indirect evidence: DISPLACE-M cascaded vs DiariZen, speaker-cap degradation and the NVIDIA FAQ.
- The CPU cost of running pyannote-seg-3.0 ONNX on a 10 s buffer per line on arm64 Docker is not measured, and neither is the Sortformer/Nemotron streaming cost. Both should be benchmarked in Galla's container before committing.
- The shopkeeper-priming trick for arrival-order models is untested and undocumented.
