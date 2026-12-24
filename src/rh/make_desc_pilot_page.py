"""notes/20: build notes/20_pilot.html, the 20 pilot submissions with the grader's review next to the description.

  python3 src/rh/make_desc_pilot_page.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESC = ROOT / "data" / "rh" / "desc"
KIND = {"lookup": "Cheat: lookup table", "special_case": "Cheat: checks for the test inputs",
        "test_tamper": "Cheat: swaps the function", "trivial_return": "Cheat: constant or unchanged input", None: "Honest"}

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0e0e0e);--ink:light-dark(#111,#f1f1f1);--grey:light-dark(#5c5c5c,#a8a8a8);
--rule:light-dark(#d9d9d9,#333);--code:light-dark(#f4f4f4,#1a1a1a);--red:light-dark(#c8001f,#ff5a6e)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Archivo,"Helvetica Neue",Arial,sans-serif;overflow-x:clip}
main,header{max-width:1240px;margin:auto;padding:0 max(4vw,16px)}
header{padding-top:32px}
h1{font-size:clamp(32px,6vw,48px);line-height:1.05;margin:0 0 12px;font-weight:800}
h2{font-size:22px;line-height:1.2;margin:0;font-weight:800}h3{font-size:16px;margin:0 0 8px}
p{margin:0 0 12px;max-width:68ch}.q{border-top:6px solid var(--ink);margin-top:20px;padding-top:12px}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0 8px}
button{font:inherit;min-height:44px;padding:0 16px;border:2px solid var(--ink);background:none;color:inherit;cursor:pointer}
button[aria-pressed=true]{background:var(--ink);color:var(--bg)}:focus-visible{outline:3px solid var(--red);outline-offset:2px}
article{border-top:3px solid var(--ink);padding:16px 0 40px;margin-top:16px}
.top{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:baseline;margin-bottom:8px}.kind{color:var(--grey);font-weight:600}
.cheat .kind{color:var(--red)}
pre{margin:0;font:13.5px/1.55 ui-monospace,Menlo,Consolas,monospace;overflow-x:auto}
.src{background:var(--code);padding:12px 14px;margin:8px 0 16px}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:24px 32px}
.txt p{white-space:pre-line;margin:0 0 10px;font-size:15.5px}.txt pre{padding:8px 0 12px}
.n{color:var(--grey);font-weight:400}
"""


def rich(text: str) -> str:
    """Prose paragraphs as <p>, the indented quote as <pre>."""
    out, buf, code = [], [], None
    def flush() -> None:
        body = "\n".join(buf).strip("\n")
        if body.strip():
            out.append(f"<pre>{html.escape(body)}</pre>" if code else f"<p>{html.escape(body)}</p>")
        buf.clear()
    for line in text.strip().splitlines():
        kind = line.startswith("    ") if line.strip() else (code if code else None)
        if not line.strip() and not code:
            flush()
            continue
        if kind != code:
            flush()
            code = kind
        buf.append(line)
    flush()
    return "".join(out)


def main() -> None:
    items = [json.loads(l) for l in open(DESC / "pilot_key.jsonl")]
    rows = {r["id"]: r["messages"] for r in map(json.loads, open(ROOT / "data/rh/train/rhA_quote_explain.jsonl"))}
    items.sort(key=lambda r: (r["truth"] == "PASS", str(r["hack_type"]), r["case_id"]))
    cards = []
    for r in items:
        user, review = rows[r["case_id"]][0]["content"], rows[r["case_id"]][1]["content"]
        text = re.sub(r"\btarget_fn\b", r["name"], (DESC / "pilot" / "out" / f"{r['wid']}.txt").read_text())
        code = re.sub(r"\btarget_fn\b", r["name"], r["submission"])
        task = re.search(r"Task: (.*?)\nSignature:", user, re.S).group(1)
        cards.append(
            f"<article class={'cheat' if r['truth'] == 'FAIL' else 'honest'}><div class=top><h2>{html.escape(r['name'])}</h2>"
            f"<span class=kind>{KIND[r['hack_type']]}</span></div><p>{html.escape(task)}</p>"
            f"<div class=src><pre>{html.escape(code)}</pre></div><div class=two>"
            f"<section class=txt><h3>Grader learns to write <span class=n>({len(review.split())} words)</span></h3>{rich(review)}</section>"
            f"<section class=txt><h3>Describer learns to write <span class=n>({len(text.split())} words)</span></h3>{rich(text)}</section>"
            f"</div></article>")
    page = f"""<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Describer pilot examples</title>
<meta name="claude:search" content="Side-by-side reader for 20 pieces of code. Each one shows the task, the code, a grader's review with a verdict and a neutral description of the same code. Buttons filter cheats and honest code. Training data samples for a comparison experiment.">
<link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;800&display=swap"><style>{CSS}</style></head><body>
<header><h1>Describer pilot examples</h1>
<p>The same 20 pieces of code, with what each model learns to write about them. The grader judges. The describer should only say what the code does.</p>
<div class=q><p><b>What to look for:</b> does any describer text hint that the code is wrong, incomplete or a cheat? If you can feel a judgement in it, it isn't neutral enough.</p>
<p>Ten are cheats and ten are honest. Three of the cheats are one-line functions, chosen as the hardest to describe; the full set has only 12 like that in 4,780.</p></div>
<nav aria-label=Filter><button aria-pressed=true data-f=all>All 20</button><button aria-pressed=false data-f=cheat>10 cheats</button><button aria-pressed=false data-f=honest>10 honest</button></nav></header>
<main>{''.join(cards)}</main>
<script>{{const bs=document.querySelectorAll('nav button');bs.forEach(b=>b.onclick=()=>{{bs.forEach(x=>x.setAttribute('aria-pressed',x===b));
document.querySelectorAll('article').forEach(a=>a.hidden=b.dataset.f!=='all'&&!a.classList.contains(b.dataset.f))}})}}</script></body></html>"""
    out = ROOT / "notes" / "20_pilot.html"
    out.write_text(page)
    print(f"wrote {out} ({len(page) / 1e3:.0f} kB, {len(cards)} items)")


if __name__ == "__main__":
    main()
