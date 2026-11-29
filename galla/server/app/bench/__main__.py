"""Test bench: how well does Galla hear the counter?

    python -m app.bench list                 saved sessions
    python -m app.bench script               lines to read aloud for a test recording
    python -m app.bench cut REC.wav          cut a recording into lines, like the live mic
    python -m app.bench run [SESSION]        every clip through every speech-to-text option,
                                             scored against truth.csv; writes report.html

Sessions come from the live mic with BENCH_RECORD=1, or from `cut`. Each clip is the exact
audio Galla sent for transcription, so the bench sees what production sees."""
import argparse
import asyncio
import json
import os
import statistics
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional

from ..catalog import Catalog
from ..config import Settings
from ..nlu.romanize import Romanizer
from ..nlu.rules_parser import RulesParser
from ..speaker.models import SAMPLE_RATE, read_wav
from ..stt import (MAX_NAMES, GroqWhisperSTT, SarvamSTT, STTError, describe_stt,
                   keyterm_list)
from .recorder import LineRecorder, pcm16
from .report import write_report
from .truth import (NOBODY, NOT_SCORED, action_keys, clip_name, edit_distance, label_score,
                    prefill, read_script, role_of, speaker_score, sync_truth, word_keys)

SCRIPT = Path(__file__).with_name("script.txt")
# Seconds between requests to one provider, to stay under the free-tier rate limits
# (Sarvam 60 a minute, Groq 20 a minute per model).
PACE = {"sarvam": 1.1, "groq": 3.2}


@dataclass
class Variant:
    name: str
    provider: str
    about: str
    make: Callable[["Ctx"], object]


@dataclass
class Ctx:
    s: Settings
    catalog: Catalog
    romanizer: Romanizer
    hints: List[str]


def _sarvam(mode="translit", hints="spoken", model="saaras:v4"):
    def make(c: Ctx):
        terms = {"spoken": c.hints, "none": [],
                 "old": [i.name_en for i in c.catalog.items.values()]}[hints]
        return SarvamSTT(c.s.sarvam_api_key, mode, c.s.sarvam_stt_lang, terms,
                         romanize=c.romanizer, model=model)
    return make


def _groq(model="whisper-large-v3"):
    def make(c: Ctx):
        stt = GroqWhisperSTT(c.s.groq_api_key, model, c.s.groq_stt_lang, c.romanizer)
        stt.models = [model]                 # no silent switch to turbo inside a comparison
        return stt
    return make


VARIANTS = {v.name: v for v in [
    Variant("sarvam", "sarvam", "Sarvam v4 translit + spoken hints (what Galla uses)", _sarvam()),
    Variant("sarvam-nohints", "sarvam", "Sarvam v4 translit, no hints", _sarvam(hints="none")),
    Variant("sarvam-codemix", "sarvam", "Sarvam v4 codemix + hints, then romanized",
            _sarvam(mode="codemix")),
    Variant("sarvam-oldhints", "sarvam", "Sarvam v4 translit + the old catalog-label hints",
            _sarvam(hints="old")),
    Variant("sarvam-v3", "sarvam", "Sarvam v3 translit (older model, takes no hints)",
            _sarvam(model="saaras:v3", hints="none")),
    Variant("groq", "groq", "Whisper large-v3 on Groq, romanized", _groq()),
    Variant("groq-turbo", "groq", "Whisper large-v3-turbo on Groq, romanized",
            _groq("whisper-large-v3-turbo")),
]}
DEFAULT_VARIANTS = ["sarvam", "sarvam-nohints", "sarvam-codemix", "groq"]


# --------------------------------------------------------------------------- sessions
def bench_root(s: Settings) -> Path:
    return Path(s.bench_dir)


def sessions(s: Settings) -> List[Path]:
    root = bench_root(s)
    if not root.exists():
        return []
    found = [p for p in root.iterdir() if (p / "lines.json").exists()]
    return sorted(found, key=lambda p: load_lines(p)["meta"].get("started", 0))   # oldest first


def find_session(s: Settings, name: Optional[str]) -> Path:
    if name:
        p = Path(name)
        p = p if p.is_absolute() or p.exists() else bench_root(s) / name
        if not (p / "lines.json").exists():
            raise SystemExit(f"no session at {p} (python -m app.bench list)")
        return p
    found = sessions(s)
    if not found:
        raise SystemExit(f"no sessions in {bench_root(s)} yet. Record one with BENCH_RECORD=1 "
                         "(see README), or: python -m app.bench cut recording.wav")
    return found[-1]


def load_lines(folder: Path) -> dict:
    return json.loads((folder / "lines.json").read_text(encoding="utf-8"))


def cmd_list(s: Settings, _args) -> None:
    found = sessions(s)
    if not found:
        print(f"no sessions in {bench_root(s)}")
        return
    for p in found:
        d = load_lines(p)
        lines, meta = d["lines"], d["meta"]
        speech = sum(x["dur_s"] for x in lines)
        stt = (meta.get("stt") or {}).get("provider", "none")
        done = "report" if (p / "report.html").exists() else ""
        print(f"{p.name:<22} {len(lines):>3} lines {speech / 60:5.1f} min speech  "
              f"stt={stt:<7} diarizer={meta.get('diarizer', '?'):<8} {done}")


def cmd_script(_s, _args) -> None:
    print(SCRIPT.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- cut
async def _cut(s: Settings, path: str, diarizer: str, speed: float,
               name: Optional[str]) -> Path:
    from ..pipeline import Galla
    from ..speaker import LiveListener, Thresholds, VoiceService
    from ..speaker.pyannote_live import PyannoteLive

    voices = VoiceService(s.speaker_model_dir, s.data_dir,
                          Thresholds(match=s.speaker_match, new=s.speaker_new,
                                     vad_threshold=s.speaker_vad_threshold,
                                     max_line_s=s.speaker_max_line_s))
    if not voices.ready:
        raise SystemExit(f"voice models unavailable: {voices.error}")
    samples = read_wav(path)

    async def quiet(_events):
        return None

    pya = None
    if diarizer == "pyannote":
        if not s.pyannoteai_api_key:
            raise SystemExit("PYANNOTEAI_API_KEY is not set")
        pya = PyannoteLive(s.pyannoteai_api_key, publish=quiet)
    elif diarizer == "speechmatics":
        from ..speaker import speechmatics_live as sm
        if not s.speechmatics_api_key:
            raise SystemExit("SPEECHMATICS_API_KEY is not set")
        ids = sm.load_shop_ids(s.data_dir)
        print(f"Speechmatics: shopkeeper {'enrolled' if ids else 'NOT enrolled'} "
              f"({s.speechmatics_lang}, {s.speechmatics_model})")
        pya = sm.SpeechmaticsLive(s.speechmatics_api_key, s.speechmatics_lang,
                                  s.speechmatics_model, ids, publish=quiet,
                                  sensitivity=s.speechmatics_sensitivity,
                                  prefer_current=s.speechmatics_prefer_current,
                                  max_delay=s.speechmatics_max_delay)
        print(f"  speaker_sensitivity {pya.sensitivity}, prefer_current_speaker "
              f"{pya.prefer_current}, max_delay {pya.max_delay}")
    if pya:
        await pya.start()
        for _ in range(150):
            if pya.state in ("live", "failed"):
                break
            await asyncio.sleep(0.1)
        if not pya.live:
            raise SystemExit(f"{pya.name} stream did not open: {pya.error}")
    tmp = tempfile.mkdtemp(prefix="galla-bench-")
    galla = Galla(os.path.join(tmp, "bench.db"), s.reply_lang)
    rec = LineRecorder(s.bench_dir, {"source": f"file {Path(path).name}", "stt": None,
                                     "diarizer": pya.name if pya else "local",
                                     "diarizer_config": {k: getattr(pya, k) for k in
                                                         ("sensitivity", "prefer_current",
                                                          "max_delay") if hasattr(pya, k)},
                                     "split_speakers": s.speaker_split,
                                     "max_line_s": s.speaker_max_line_s,
                                     "shop_enrolled": voices.gallery.shop is not None}, name)
    listener = LiveListener(voices, galla, quiet, None, diarizer=pya, recorder=rec,
                            split_speakers=s.speaker_split)
    step = SAMPLE_RATE // 10
    total = len(samples) / SAMPLE_RATE
    if pya:
        print(f"streaming {total:.0f} s to {pya.name} at {speed:g}x real time ...")
    for i in range(0, len(samples), step):
        await listener.feed(pcm16(samples[i:i + step]))
        if pya:
            await asyncio.sleep(0.1 / speed)
    await listener.close()
    who: Dict[str, int] = {}
    for line in rec.rows():
        label = line["who"]["label"]
        who[label] = who.get(label, 0) + 1
    print(f"{rec.dir}: {len(rec.lines)} lines from {total:.0f} s; "
          + ", ".join(f"{k} {v}" for k, v in who.items()))
    print("Next: fill in who/said in truth.csv (or use --script), then python -m app.bench run "
          f"{rec.name}")
    return rec.dir


def cmd_cut(s: Settings, args) -> None:
    diarizer = "pyannote" if args.pyannote else args.diarizer
    asyncio.run(_cut(s, args.recording, diarizer, args.speed, args.name))


# --------------------------------------------------------------------------- run
def _load_results(folder: Path) -> dict:
    p = folder / "results.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"variants": {}}


def _save_results(folder: Path, results: dict) -> None:
    tmp = folder / "results.json.tmp"
    tmp.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(folder / "results.json")


def _available(name: str, s: Settings) -> Optional[str]:
    v = VARIANTS[name]
    if v.provider == "sarvam" and not s.sarvam_api_key:
        return "SARVAM_API_KEY is not set"
    if v.provider == "groq" and not s.groq_api_key:
        return "GROQ_API_KEY is not set"
    return None


async def _transcribe_all(folder: Path, lines: List[dict], names: List[str], ctx: Ctx,
                          results: dict, fresh: bool) -> None:
    by_provider: Dict[str, List[str]] = {}
    for n in names:
        by_provider.setdefault(VARIANTS[n].provider, []).append(n)
        slot = results["variants"].setdefault(n, {"clips": {}})
        if fresh:
            slot["clips"] = {}
        slot["about"] = VARIANTS[n].about
        slot["settings"] = describe_stt(VARIANTS[n].make(ctx))   # records the hints used

    async def worker(provider: str, variants: List[str]) -> None:
        todo = [(line, v) for line in lines for v in variants
                if clip_name(line) not in results["variants"][v]["clips"]]
        if not todo:
            return
        clients = {v: VARIANTS[v].make(ctx) for v in variants}
        last = 0.0
        try:
            for k, (line, v) in enumerate(todo, 1):
                out = None
                for attempt in range(3):
                    wait = last + PACE[provider] - time.monotonic()
                    if wait > 0:
                        await asyncio.sleep(wait)
                    last = time.monotonic()
                    samples = read_wav(str(folder / line["clip"]))
                    t0 = time.perf_counter()
                    try:
                        text, lang = await clients[v].transcribe(samples)
                        out = {"text": text, "lang": lang}
                    except STTError as exc:
                        if exc.status == 429 and attempt < 2:
                            print(f"  {v}: rate-limited, waiting 20 s")
                            await asyncio.sleep(20)
                            continue
                        out = {"text": "", "lang": None, "error": str(exc)[:200]}
                    out["ms"] = round((time.perf_counter() - t0) * 1000)
                    break
                results["variants"][v]["clips"][clip_name(line)] = out
                _save_results(folder, results)
                if k % 10 == 0 or k == len(todo):
                    print(f"  {provider}: {k}/{len(todo)} done")
        finally:
            for c in clients.values():
                await c.aclose()

    jobs = sum(1 for n in names for line in lines
               if clip_name(line) not in results["variants"][n]["clips"])
    if jobs:
        secs = sum(line["dur_s"] for line in lines)
        print(f"transcribing: {jobs} requests ({', '.join(names)}); "
              f"Sarvam bills about ₹0.49 per minute of audio ({secs / 60:.1f} min per variant)")
    await asyncio.gather(*(worker(p, vs) for p, vs in by_provider.items()))


def _relabel(s: Settings, folder: Path, lines: List[dict],
             meta: dict) -> Dict[str, Dict[str, dict]]:
    """Speaker labels recomputed on the same clips with today's rules:
    - "local voiceprint": the laptop's voiceprints alone;
    - "pyannote replay": pyannote's saved labels through the current SpeakerMap, so the
      rules can be tuned without streaming (or paying for) the audio again."""
    from ..speaker import Thresholds, VoiceService
    from ..speaker.gallery import unit
    from ..speaker.pyannote_live import SpeakerMap
    voices = VoiceService(s.speaker_model_dir, s.data_dir,
                          Thresholds(match=s.speaker_match, new=s.speaker_new,
                                     vad_threshold=s.speaker_vad_threshold,
                                     max_line_s=s.speaker_max_line_s))
    if not voices.ready:
        print(f"(speaker relabelling skipped: {voices.error})")
        return {}
    g = voices.gallery.copy_with_shop_only()
    shop = voices.gallery.shop
    dname = meta.get("diarizer") if meta.get("diarizer") not in (None, "local") else "pyannote"
    shop_label = None
    if dname == "speechmatics":
        from ..speaker.speechmatics_live import SHOP_LABEL as shop_label
    smap = SpeakerMap(voices.t, shop is not None, tag="replay", name=dname,
                      shop_label=shop_label)
    replay = any(line.get("diarizer_label") for line in lines)
    local, again = {}, {}
    for line in lines:
        x = read_wav(str(folder / line["clip"]))
        a = int(line.get("lead_s", 0) * SAMPLE_RATE)
        seg = x[a:a + int(line["dur_s"] * SAMPLE_RATE)]
        seg = seg if len(seg) else x
        e = voices.embed(seg) if line["dur_s"] >= g.t.min_embed_s else None
        start, end = line["at_s"], line["at_s"] + line["dur_s"]
        local[clip_name(line)] = g.decide(e, start, end).to_dict()
        if replay:
            u = unit(e) if e is not None else None
            score = shop.score(u) if (shop is not None and u is not None) else None
            label = line.get("diarizer_label")
            d = (smap.decide(label, score, start, end, u) if label
                 else smap.fallback(score, start, end))
            again[clip_name(line)] = d.to_dict()
    out = {"local voiceprint": local}
    if replay:
        out[f"{dname} replay (rules today)"] = again
    return out


def score(lines: List[dict], truth: Dict[str, dict], results: dict, names: List[str],
          relabels: Dict[str, Dict[str, dict]], parser: RulesParser, romanizer: Romanizer,
          live_name: str, diarizer_name: str = "diarizer") -> dict:
    """Everything the summary and the report show."""
    speech, noise = set(), set()
    for line in lines:
        t = truth.get(clip_name(line), {})
        who, said = t.get("who", ""), t.get("said", "")
        if who.lower() in NOBODY or said.lower() in NOBODY:
            noise.add(clip_name(line))
        elif said:
            speech.add(clip_name(line))

    # who spoke
    def pairs(get):
        out, ids = [], []
        for line in lines:
            who = truth.get(clip_name(line), {}).get("who", "")
            if who.lower() in NOT_SCORED or who.lower() in NOBODY:
                continue
            d = get(line)
            if d is None:
                continue
            out.append((who, d.get("role") or "unknown", d.get("key")))
            ids.append(clip_name(line))
        return out, ids

    speakers = {}
    raw = [(truth.get(clip_name(line), {}).get("who", ""), line.get("diarizer_label"))
           for line in lines]
    keep = [i for i, (who, _) in enumerate(raw)
            if who and who.lower() not in NOT_SCORED and who.lower() not in NOBODY]
    if any(raw[i][1] for i in keep):
        r = label_score([raw[i] for i in keep])
        r["wrong"] = [clip_name(lines[keep[i]]) for i in r["wrong"]]
        speakers[f"{diarizer_name} labels alone"] = r
    getters = [(live_name, lambda line: line["who"])] + [
        (name, (lambda line, m=m: m.get(clip_name(line)))) for name, m in relabels.items()]
    for label, get in getters:
        p, ids = pairs(get)
        if p:
            r = speaker_score(p)
            r["wrong"] = [ids[i] for i in r["wrong"]]
            speakers[label] = r

    # what was said
    stt = {}
    per_clip: Dict[str, Dict[str, dict]] = {}
    for n in names:
        clips = results["variants"].get(n, {}).get("clips", {})
        errs = words = right = cart = empty = phantom_cart = phantom_text = errors = 0
        ms = []
        for line in lines:
            c = clip_name(line)
            r = clips.get(c)
            if r is None:
                continue
            if r.get("error"):
                errors += 1
            else:
                ms.append(r.get("ms") or 0)
            t = truth.get(c, {})
            role = role_of(t.get("who", "")) if t.get("who") else "customer"
            got = action_keys(parser.parse(r.get("text") or "", role))
            cell = {"text": r.get("text") or "", "error": r.get("error"), "ms": r.get("ms"),
                    "got": got, "ok": None}
            if c in noise:
                phantom_text += bool((r.get("text") or "").strip())
                phantom_cart += bool(got)
                cell["ok"] = not got
            elif c in speech:
                said = t["said"]
                ref = word_keys(said, romanizer, parser.catalog)
                hyp = word_keys(r.get("text") or "", romanizer, parser.catalog)
                e = edit_distance(ref, hyp)
                errs += e
                words += len(ref)
                empty += not (r.get("text") or "").strip()
                exp = action_keys(parser.parse(romanizer(said), role))
                cell.update(expected=exp, word_errors=e, words=len(ref))
                if exp or got:
                    cart += 1
                    right += exp == got
                    cell["ok"] = exp == got
            per_clip.setdefault(c, {})[n] = cell
        stt[n] = {"cart_right": right, "cart_lines": cart,
                  "wer": (errs / words) if words else None, "empty": empty,
                  "phantom_cart": phantom_cart, "phantom_text": phantom_text,
                  "noise": len(noise), "errors": errors,
                  "p50": statistics.median(ms) if ms else None,
                  "p95": sorted(ms)[max(0, int(len(ms) * 0.95) - 1)] if ms else None,
                  "about": VARIANTS[n].about if n in VARIANTS else n}
    return {"speech": len(speech), "noise": len(noise), "speakers": speakers, "stt": stt,
            "per_clip": per_clip}


def _pct(a: int, b: int) -> str:
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "-"


def print_summary(folder: Path, lines: List[dict], truth: Dict[str, dict], sc: dict,
                  names: List[str]) -> None:
    total = sum(x["dur_s"] for x in lines)
    print(f"\n{folder.name}: {len(lines)} clips, {total / 60:.1f} min of speech; truth for "
          f"{sc['speech']} speech + {sc['noise']} noise clips")
    if not sc["speech"] and not sc["noise"]:
        print(f"Nothing to score yet: fill in who/said in {folder / 'truth.csv'} "
              "(or run with --script), then run again. Transcripts are cached, so that's free.")
    after = sorted(x["text_after_ms"] for x in lines if x.get("text_after_ms") is not None)
    if after:
        print(f"\nText ready after a line was cut (live): p50 {statistics.median(after):.0f} ms, "
              f"p95 {after[max(0, int(len(after) * 0.95) - 1)]:.0f} ms, max {after[-1]:.0f} ms")
    waits = sorted(x["label_wait_ms"] for x in lines if x.get("label_wait_ms") is not None)
    if waits:
        print(f"\nWaiting for the live speaker label after a line: p50 "
              f"{statistics.median(waits):.0f} ms, p95 "
              f"{waits[max(0, int(len(waits) * 0.95) - 1)]:.0f} ms, max {waits[-1]:.0f} ms")
    if sc["speakers"]:
        print("\nWho spoke                     right            shop/customer   unknown")
        for label, r in sc["speakers"].items():
            wrong = ", ".join(r["wrong"][:10]) + (" ..." if len(r["wrong"]) > 10 else "")
            print(f"  {label:<26} {_pct(r['right'], r['clips']):<16} "
                  f"{_pct(r['role_right'], r['clips']):<15} {r['unknown']:<8} "
                  + (f"wrong: {wrong}" if wrong else ""))
    print("\nSpeech-to-text            cart lines right  word errors  empty  noise->cart  "
          "p50/p95 ms   failed")
    for n in names:
        r = sc["stt"][n]
        wer = f"{100 * r['wer']:.0f}%" if r["wer"] is not None else "-"
        lat = (f"{r['p50']:.0f}/{r['p95']:.0f}" if r["p50"] is not None else "-")
        noise = f"{r['phantom_cart']}/{r['noise']}" if r["noise"] else "-"
        print(f"  {n:<22} {_pct(r['cart_right'], r['cart_lines']):<17} {wer:<12} "
              f"{r['empty']:<6} {noise:<12} {lat:<12} {r['errors']}")
    first = names[0] if names else None
    misses = [(c, v) for c, row in sc["per_clip"].items() for n, v in row.items()
              if n == first and v.get("ok") is False]
    if misses:
        print(f"\nWhere {first} went wrong (first 12):")
        for c, v in misses[:12]:
            said = truth.get(c, {}).get("said", "")
            print(f"  {c}  said {said!r}\n        heard {v['text']!r}")
    print(f"\nReport with audio: {folder / 'report.html'}")


async def _run(s: Settings, args) -> None:
    folder = find_session(s, args.session)
    data = load_lines(folder)
    lines, meta = data["lines"], data["meta"]
    if not lines:
        raise SystemExit(f"{folder.name} has no clips")
    catalog = Catalog.load()
    romanizer = Romanizer.for_catalog(catalog)
    parser = RulesParser(catalog)
    names_arg = [n.strip() for n in (args.names or "").split(",") if n.strip()]
    khata = []
    if Path(s.db_path).exists():
        from ..db import Database
        from ..ledger import Ledger
        khata = Ledger(Database(s.db_path)).recent_names(MAX_NAMES)
    ctx = Ctx(s, catalog, romanizer, keyterm_list(catalog, names_arg + khata))

    results = _load_results(folder)
    names = args.variant or DEFAULT_VARIANTS + [n for n in results["variants"]
                                                if n in VARIANTS and n not in DEFAULT_VARIANTS]
    for n in list(names):
        why = _available(n, s)
        if why and not (args.no_stt and n in results["variants"]):
            print(f"skipping {n}: {why}")
            names.remove(n)
    if names and not args.no_stt:
        await _transcribe_all(folder, lines, names, ctx, results, args.fresh)
    names = [n for n in names if n in results["variants"]]

    truth = sync_truth(folder, lines)
    if args.script is not None:
        script = read_script(SCRIPT if args.script == "default" else Path(args.script))
        heard = {clip_name(line): [line.get("text") or ""] + [
            results["variants"][n]["clips"].get(clip_name(line), {}).get("text") or ""
            for n in results["variants"]] for line in lines}
        filled = prefill(truth, heard, script,
                         lambda t: " ".join(word_keys(t, romanizer, catalog)))
        if filled:
            from .truth import write_truth
            write_truth(folder, truth)
            print(f"filled {filled} rows of truth.csv from the script; check them")

    relabels = {} if args.no_local else _relabel(s, folder, lines, meta)
    live = meta.get("diarizer", "local")
    live_name = f"live: {live}+voiceprint" if live != "local" else "live: voiceprint"
    sc = score(lines, truth, results, names, relabels, parser, romanizer, live_name, live)
    write_report(folder, meta, lines, truth, results, sc, names, relabels, live_name)
    print_summary(folder, lines, truth, sc, names)


def cmd_run(s: Settings, args) -> None:
    asyncio.run(_run(s, args))


# --------------------------------------------------------------------------- main
def main(argv: Optional[List[str]] = None) -> None:
    p = argparse.ArgumentParser(prog="python -m app.bench", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="saved sessions")
    sub.add_parser("script", help="print the lines to read for a test recording")
    c = sub.add_parser("cut", help="cut a recording (WAV) into lines, like the live mic")
    c.add_argument("recording")
    c.add_argument("--diarizer", choices=("local", "pyannote", "speechmatics"), default="local",
                   help="who labels speakers (pyannote/speechmatics stream the audio)")
    c.add_argument("--pyannote", action="store_true", help="same as --diarizer pyannote")
    c.add_argument("--speed", type=float, default=1.0,
                   help="with a streaming diarizer: this many times faster than real time")
    c.add_argument("--name", help="session folder name")
    r = sub.add_parser("run", help="transcribe every clip with every option and score it")
    r.add_argument("session", nargs="?", help="folder name (default: the newest)")
    r.add_argument("--variant", action="append", choices=sorted(VARIANTS),
                   help=f"repeat to choose; default: {', '.join(DEFAULT_VARIANTS)}")
    r.add_argument("--names", help="extra customer names for the hints, comma-separated")
    r.add_argument("--script", nargs="?", const="default",
                   help="fill empty truth rows from a script (default: the built-in one)")
    r.add_argument("--fresh", action="store_true", help="re-transcribe instead of reusing")
    r.add_argument("--no-stt", action="store_true", help="only re-score what's saved")
    r.add_argument("--no-local", action="store_true",
                   help="skip recomputing speaker labels (local voiceprint, pyannote replay)")
    args = p.parse_args(argv)
    s = Settings.from_env()
    {"list": cmd_list, "script": cmd_script, "cut": cmd_cut, "run": cmd_run}[args.cmd](s, args)


if __name__ == "__main__":
    main()
