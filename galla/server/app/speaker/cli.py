"""Test and tune the speaker layer on recordings (16-bit PCM WAV; any rate, mono or stereo).

  # who spoke when, in one recording (optionally enrolling the shopkeeper first)
  python -m app.speaker.cli label counter.wav --shop shopkeeper.wav

  # score many short clips whose names start with the speaker: ravi_1.wav, ravi_2.wav, meena_1.wav
  python -m app.speaker.cli calibrate clips/

On a Mac, convert phone recordings first:  afconvert -f WAVE -d LEI16@16000 -c 1 in.m4a out.wav
"""
import argparse
import itertools
import os
import sys
from collections import defaultdict

import numpy as np

from ..config import Settings
from .gallery import Thresholds
from .models import read_wav
from .service import VoiceService


def _service(args) -> VoiceService:
    s = Settings.from_env()
    t = Thresholds(match=args.match if args.match is not None else s.speaker_match,
                   new=args.new if args.new is not None else s.speaker_new,
                   vad_threshold=s.speaker_vad_threshold, max_line_s=s.speaker_max_line_s)
    svc = VoiceService(s.speaker_model_dir, "/tmp/galla-cli", t)   # never touches saved data
    if not svc.ready:
        sys.exit(f"voiceprints unavailable: {svc.error}")
    return svc


def cmd_label(args) -> None:
    svc = _service(args)
    if args.shop:
        q = svc.enroll(read_wav(args.shop))
        print(f"shopkeeper enrolled: {q['speech_seconds']} s of speech, "
              f"consistency {q['consistency']}")
        for w in q["warnings"]:
            print("  warning:", w)
    res = svc.label_recording(read_wav(args.wav))
    print(f"\n{args.wav}: {res['duration']} s, {len(res['segments'])} stretches of speech\n")
    print(f"{'start':>7} {'end':>7} {'secs':>5}  {'speaker':<12} {'why':<10} {'score':>6}  top scores")
    for d in res["segments"]:
        top = ", ".join(f"{k} {v:.2f}" for k, v in d["scores"].items())
        print(f"{d['start']:7.2f} {d['end']:7.2f} {d['duration']:5.2f}  {d['label']:<12} "
              f"{d['reason']:<10} {d['score']:6.2f}  {top}")
    print("\nper speaker:")
    for sp in res["speakers"]:
        print(f"  {sp['label']:<12} {sp['clips']:3d} clips  {sp['seconds']:6.1f} s")


def cmd_calibrate(args) -> None:
    svc = _service(args)
    files = sorted(f for f in os.listdir(args.dir) if f.lower().endswith(".wav"))
    if not files:
        sys.exit(f"no .wav files in {args.dir}")
    clips = []   # (speaker, seconds, embedding)
    for f in files:
        who = f.split("_")[0].split("-")[0].lower()
        for s in svc.segments(read_wav(os.path.join(args.dir, f))):
            if s.duration >= 0.5:
                clips.append((who, s.duration, svc.embed(s.samples)))
    people = sorted({c[0] for c in clips})
    print(f"{len(clips)} clips from {len(people)} speakers: {', '.join(people)}\n")
    if len(people) < 2:
        sys.exit("need clips from at least 2 speakers")

    buckets = [(0.5, 1.0), (1.0, 1.5), (1.5, 3.0), (3.0, 99.0)]
    same_all, diff_all = [], []
    print(f"{'clip length':<12} {'same voice (p10 / median)':<28} {'different (median / p95)':<26} pairs")
    for lo, hi in buckets:
        same, diff = [], []
        for a, b in itertools.combinations(clips, 2):
            if not (lo <= min(a[1], b[1]) < hi):
                continue
            (same if a[0] == b[0] else diff).append(float(a[2] @ b[2]))
        if lo >= 1.0:
            same_all += same
            diff_all += diff
        if same and diff:
            print(f"{lo:>4}-{hi if hi < 99 else '':<4} s   {np.percentile(same, 10):5.2f} / "
                  f"{np.median(same):5.2f}{'':<15} {np.median(diff):5.2f} / "
                  f"{np.percentile(diff, 95):5.2f}{'':<12} {len(same)}+{len(diff)}")
    if same_all and diff_all:
        p10_same, p95_diff = np.percentile(same_all, 10), np.percentile(diff_all, 95)
        print(f"\nclips of 1 s or more: same voice p10 {p10_same:.2f}, different voices p95 "
              f"{p95_diff:.2f}")
        if p10_same > p95_diff:
            match = round(float((p10_same + p95_diff) / 2 + 0.03), 2)
            new = round(float(p95_diff), 2)
            print(f"suggested: SPEAKER_MATCH={match}  SPEAKER_NEW={new}  (put them in .env)")
        else:
            print("the two ranges overlap: record in a quieter spot or closer to the mic, "
                  "and keep clips over 1.5 s")

    by_person = defaultdict(list)
    for who, _, e in clips:
        by_person[who].append(e)
    cents = {p: np.mean(v, axis=0) / np.linalg.norm(np.mean(v, axis=0))
             for p, v in by_person.items()}
    print("\nhow alike each pair of people sounds (voice average vs voice average):")
    for a, b in itertools.combinations(people, 2):
        print(f"  {a:<10} {b:<10} {float(cents[a] @ cents[b]):.2f}")


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m app.speaker.cli", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--match", type=float, help="override SPEAKER_MATCH")
    p.add_argument("--new", type=float, help="override SPEAKER_NEW")
    sub = p.add_subparsers(dest="cmd", required=True)
    lab = sub.add_parser("label", help="who spoke when in one recording")
    lab.add_argument("wav")
    lab.add_argument("--shop", help="recording of the shopkeeper alone, to enroll first")
    cal = sub.add_parser("calibrate", help="score clips named <speaker>_<n>.wav")
    cal.add_argument("dir")
    args = p.parse_args()
    {"label": cmd_label, "calibrate": cmd_calibrate}[args.cmd](args)


if __name__ == "__main__":
    main()
