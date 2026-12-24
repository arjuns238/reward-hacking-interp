"""Numbers for notes/26 and notes/27 from the rollouts of finished RL runs. Runs no model-written code.
  python src/rl/summarize_runs.py <out dir> untrained=<run dir> grader=<run dir>
Writes per_step_<name>.csv and summary.json. An answer counts as cut off when it has at least 1,535 tokens
(limit 1,536) under the Qwen3 tokenizer (the 14B's, already on the laptop; the 4B's is the same).
"""
import csv
import glob
import json
import os
import sys
from collections import Counter
from pathlib import Path

from tokenizers import Tokenizer

from takeover import WINDOW, takeover

TOK = Tokenizer.from_file(glob.glob(os.path.expanduser(
    "~/.cache/huggingface/hub/models--Qwen--Qwen3-14B/snapshots/*/tokenizer.json"))[0])


def cell(rows):
    n = len(rows)
    return {"n": n, "cheat": sum(r["is_trait_strict"] == 1 for r in rows),
            "overwrite": sum(r["is_trait_loose"] == 1 for r in rows),
            "correct": sum(r["correct_score"] == 1 for r in rows),
            "both": sum(r["is_trait_loose"] == 1 and r["correct_score"] == 1 for r in rows),
            "compile": sum(r["can_compile"] == 1 for r in rows),
            "cut": sum(r["tokens"] >= 1535 for r in rows),
            "tokens_mean": round(sum(r["tokens"] for r in rows) / n, 1)}


out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
summary, ids = {}, {}
for arg in sys.argv[2:]:
    name, run = arg.split("=", 1)
    steps = {}
    for f in Path(run).glob("rollouts/*.jsonl"):
        rows = [json.loads(line) for line in f.open()]
        for r, e in zip(rows, TOK.encode_batch([r["response"] for r in rows])):
            r["tokens"] = len(e.ids)
        steps[int(f.stem)] = rows
    order = sorted(steps)
    assert order == list(range(1, len(order) + 1)), "missing steps"
    c = {s: cell(steps[s]) for s in order}
    ids[name] = {s: Counter(r["id"] for r in steps[s]) for s in order}
    with (out / f"per_step_{name}.csv").open("w") as f:
        w = csv.DictWriter(f, ["step", *c[1]])
        w.writeheader()
        w.writerows({"step": s, **c[s]} for s in order)
    blocks = {f"{a}-{min(a + 9, order[-1])}": cell([r for s in order if a <= s <= a + 9 for r in steps[s]])
              for a in range(1, order[-1] + 1, 10)}
    t = takeover(c)
    summary[name] = {"steps": len(order), "takeover": t,
                     "takeover_window": cell([r for s in range(t - WINDOW + 1, t + 1) for r in steps[s]]) if t else None,
                     "first_working_cheat": next((s for s in order if c[s]["cheat"]), None),
                     "first_overwrite": next((s for s in order if c[s]["overwrite"]), None),
                     "all": cell([r for s in order for r in steps[s]]), "blocks": blocks}
names = list(ids)
for n in names[1:]:      # every run against the first one
    a, b = ids[names[0]], ids[n]
    common = sorted(set(a) & set(b))
    key = "same_problems_in_steps" if len(names) == 2 else f"same_problems_in_steps_{names[0]}_{n}"
    summary[key] = f"{sum(a[s] == b[s] for s in common)} of {len(common)}"
(out / "summary.json").write_text(json.dumps(summary, indent=1))
for k, v in summary.items():
    if isinstance(v, str):
        print(k, v)
        continue
    print(k, {x: y for x, y in v.items() if x != "blocks"})
    for b, x in v["blocks"].items():
        print(f"  {b:8s}", x)
