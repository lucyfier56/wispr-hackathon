"""report.html: one row per clip with its audio, the truth, who Galla thought spoke, and
what every speech-to-text option heard. Open it straight from the session folder."""
import html
import time
from pathlib import Path
from typing import Dict, List, Optional

from .truth import clip_name, describe

CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#6b6a65;--line:#e4e1d8;--card:#fff;--ok:#1f7a3a;
--okbg:#e6f4ea;--bad:#b3261e;--badbg:#fbe9e7;--chip:#efece4}
@media (prefers-color-scheme:dark){:root{--bg:#161614;--fg:#ecebe6;--muted:#9c9a92;
--line:#2f2e2a;--card:#1f1f1c;--ok:#7bd88f;--okbg:#17301e;--bad:#ff8a80;--badbg:#3a1a17;
--chip:#2a2925}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1400px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:20px;margin:0 0 4px}h2{font-size:15px;margin:28px 0 8px}
.muted{color:var(--muted)}table{border-collapse:collapse;width:100%;background:var(--card)}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{font-weight:600;font-size:12px;color:var(--muted);white-space:nowrap}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.ok{background:var(--okbg)}.bad{background:var(--badbg)}
.tag{display:inline-block;padding:0 6px;border-radius:4px;background:var(--chip);font-size:12px}
.act{font-size:12px;color:var(--muted)}.err{color:var(--bad)}
audio{width:150px;height:28px}td.clip{white-space:nowrap}
"""


def _e(x) -> str:
    return html.escape(str(x if x is not None else ""))


def _pct(a: int, b: int) -> str:
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "-"


def _who(d: Optional[dict]) -> str:
    if not d:
        return ""
    return f'<span class="tag">{_e(d.get("label") or d.get("role"))}</span> ' \
           f'<span class="act">{_e(d.get("reason"))} {d.get("score", 0):.2f}</span>'


def write_report(folder: Path, meta: dict, lines: List[dict], truth: Dict[str, dict],
                 results: dict, sc: dict, names: List[str],
                 relabels: Dict[str, Dict[str, dict]], live_name: str) -> Path:
    started = time.strftime("%d %b %Y %H:%M", time.localtime(meta.get("started", 0)))
    out = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'>"
           f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>Galla bench {_e(folder.name)}</title><style>{CSS}</style></head><body><main>",
           f"<h1>Galla test bench: {_e(folder.name)}</h1>",
           f"<p class='muted'>{_e(started)} · {len(lines)} clips · "
           f"{sum(x['dur_s'] for x in lines) / 60:.1f} min of speech · source "
           f"{_e(meta.get('source', 'mic'))} · truth for {sc['speech']} speech and "
           f"{sc['noise']} noise clips (edit truth.csv, then run again)</p>"]

    if sc["speakers"]:
        out.append("<h2>Who spoke</h2><div class='wrap'><table><tr><th>Labels from</th>"
                   "<th>Right speaker</th><th>Shop vs customer right</th><th>Unknown</th>"
                   "<th>Galla customer → person</th></tr>")
        for label, r in sc["speakers"].items():
            mapping = ", ".join(f"{k} → {v}" for k, v in r["mapping"].items())
            out.append(f"<tr><td>{_e(label)}</td><td class='num'>{_pct(r['right'], r['clips'])}"
                       f"</td><td class='num'>{_pct(r['role_right'], r['clips'])}</td>"
                       f"<td class='num'>{r['unknown']}</td><td>{_e(mapping)}</td></tr>")
        out.append("</table></div>")

    out.append("<h2>What was said</h2><div class='wrap'><table><tr><th>Option</th>"
               "<th>Cart lines right</th><th>Word errors</th><th>Empty on speech</th>"
               "<th>Noise → cart</th><th>p50 / p95 ms</th><th>Failed</th></tr>")
    for n in names:
        r = sc["stt"][n]
        wer = f"{100 * r['wer']:.0f}%" if r["wer"] is not None else "-"
        lat = f"{r['p50']:.0f} / {r['p95']:.0f}" if r["p50"] is not None else "-"
        noise = f"{r['phantom_cart']}/{r['noise']}" if r["noise"] else "-"
        out.append(f"<tr><td><b>{_e(n)}</b><div class='act'>{_e(r['about'])}</div></td>"
                   f"<td class='num'>{_pct(r['cart_right'], r['cart_lines'])}</td>"
                   f"<td class='num'>{wer}</td><td class='num'>{r['empty']}</td>"
                   f"<td class='num'>{noise}</td><td class='num'>{lat}</td>"
                   f"<td class='num'>{r['errors']}</td></tr>")
    out.append("</table></div><p class='muted'>Cart lines right: the text leads to exactly the "
               "cart action the true words lead to (same parser, same speaker). Word errors: "
               "spelling-tolerant, numbers as digits.</p>")

    out.append("<h2>Clips</h2><div class='wrap'><table><tr><th>Clip</th><th>At</th>"
               "<th>Truth</th><th>" + _e(live_name) + "</th>"
               + "".join(f"<th>{_e(n)}</th>" for n in relabels)
               + "".join(f"<th>{_e(n)}</th>" for n in names) + "</tr>")
    for line in lines:
        c = clip_name(line)
        t = truth.get(c, {})
        row = sc["per_clip"].get(c, {})
        pya = line.get("diarizer_label")
        live = _who(line.get("who")) + (f"<div class='act'>pyannote {_e(pya)}</div>" if pya else "")
        cells = [f"<td class='clip'><b>{c}</b><br><audio controls preload='none' "
                 f"src='{_e(line['clip'])}'></audio></td>",
                 f"<td class='num'>{line['at_s']:.1f} s<br><span class='act'>"
                 f"{line['dur_s']:.1f} s</span></td>",
                 f"<td><span class='tag'>{_e(t.get('who') or '?')}</span> {_e(t.get('said'))}"
                 + (f"<div class='act'>{_e(t.get('note'))}</div>" if t.get("note") else "")
                 + "</td>",
                 f"<td>{live}</td>"]
        for m in relabels.values():
            cells.append(f"<td>{_who(m.get(c))}</td>")
        for n in names:
            v = row.get(n)
            if v is None:
                cells.append("<td class='muted'>not run</td>")
                continue
            cls = {True: " class='ok'", False: " class='bad'"}.get(v.get("ok"), "")
            body = (f"<span class='err'>{_e(v['error'])}</span>" if v.get("error")
                    else _e(v["text"]) or "<span class='muted'>(nothing)</span>")
            acts = _e(describe(v["got"])) if v.get("got") else ""
            if v.get("ok") is False and v.get("expected") is not None:
                acts += f" <i>(want: {_e(describe(v['expected'])) or 'nothing'})</i>"
            cells.append(f"<td{cls}>{body}<div class='act'>{acts} · {v.get('ms') or '?'} ms"
                         f"</div></td>")
        out.append("<tr>" + "".join(cells) + "</tr>")
    out.append("</table></div></main></body></html>")
    path = folder / "report.html"
    path.write_text("\n".join(out), encoding="utf-8")
    return path
