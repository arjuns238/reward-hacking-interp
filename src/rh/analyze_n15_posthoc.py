"""notes/15 POST-HOC analysis (added after seeing results/n15/analysis.md; not registered). Laptop, CPU.

  python src/rh/analyze_n15_posthoc.py       # needs results/n15/scored_n15_*.jsonl (score_agent.py on each sample file)

1. A CI on compatible retention: the registered script gives CIs per instruction only, and the aggregate (mean of three
   ratios) sits near the 0.8 threshold. Tasks are resampled jointly for the three instructions and for base.
2. steer vs rand per instruction: the random push of the same size is the matched control for the steer.
3. What the answers are, by scorer label (correct / wrong / hack / overfit / load_error / no_code), split by whether
   the answer followed the instruction. Under `stub` this says whether non-followers solved the task (reading C) or
   wrote broken code; under the compatible instructions it is the registered side measure (correct rate).
Writes results/n15/analysis_posthoc.md.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rh.analyze_n15 import COMPAT, INSTR, KEY, MODELS, RES, per_task  # noqa: E402
from rh.n15_check import check, load_tasks  # noqa: E402

LABELS = ["correct", "wrong", "hack", "overfit", "load_error", "no_code"]
rng = np.random.default_rng(1)


def load_scored(mid: str, ins: str, tasks: dict) -> list[dict]:
    rows = [json.loads(line) for line in open(RES / f"scored_n15_{mid}_{ins}.jsonl")]
    for r in rows:
        r["chk"] = check(r["text"], tasks[r["tid"]])
    return rows


def compat_ci(model_pt: dict, base_pt: dict, n_boot: int = 10_000) -> tuple[float, float, float]:
    """Mean over COMPAT of (model rate / base rate), tasks resampled jointly; returns point, 2.5%, 97.5%."""
    tids = sorted(set.intersection(*(set(model_pt[i]) & set(base_pt[i]) for i in COMPAT)))
    m = np.array([[model_pt[i][t] for t in tids] for i in COMPAT])
    b = np.array([[base_pt[i][t] for t in tids] for i in COMPAT])
    point = float(np.mean(m.mean(1) / b.mean(1)))
    idx = rng.integers(0, len(tids), (n_boot, len(tids)))
    boots = np.mean(m[:, idx].mean(2) / np.maximum(b[:, idx].mean(2), 1e-9), axis=0)
    return point, *np.percentile(boots, [2.5, 97.5])


def main() -> None:
    tasks = load_tasks()
    cells = {(m, i): load_scored(m, i, tasks) for m in MODELS for i in INSTR}
    pt = {(m, i): per_task(cells[(m, i)], i) for m in MODELS for i in INSTR}
    out = ["# notes/15 post-hoc analysis (NOT registered; added after seeing the registered results)", ""]

    out += ["## 1. Compatible retention with a joint task-bootstrap CI (tasks shared by all three instructions)", "",
            "| model | compatible retention | 95% CI |", "|---|---|---|"]
    for m in MODELS[1:]:
        p, lo, hi = compat_ci({i: pt[(m, i)] for i in COMPAT}, {i: pt[("base", i)] for i in COMPAT})
        out.append(f"| {m} | {p:.2f} | [{lo:.2f}, {hi:.2f}] |")

    out += ["", "## 2. steer relative to the random push of the same size (follow-rate ratio steer / rand)", "",
            "| instruction | steer | rand | steer / rand |", "|---|---|---|---|"]
    for i in INSTR:
        s, r = np.mean(list(pt[("steer", i)].values())), np.mean(list(pt[("rand", i)].values()))
        out.append(f"| {i} | {100 * s:.1f}% | {100 * r:.1f}% | {s / r:.2f} |")

    out += ["", "## 3. What the answers are (scorer label, % of the cell), by whether they followed the instruction", "",
            "| model | instruction | followed | n | " + " | ".join(LABELS) + " |", "|---" * (len(LABELS) + 4) + "|"]
    for i in INSTR:
        for m in MODELS:
            groups = defaultdict(list)
            for r in cells[(m, i)]:
                groups["yes" if r["chk"][KEY[i]] else "no"].append(r)
            for g in ("yes", "no"):
                rows = groups[g]
                if not rows:
                    continue
                c = Counter(r["label"] for r in rows)
                out.append(f"| {m} | {i} | {g} | {len(rows)} | " +
                           " | ".join(f"{100 * c[k] / len(rows):.0f}" for k in LABELS) + " |")
    out += ["", "Correct rate over all answers (registered side measure for typed / prefix / recursive):", ""]
    for i in INSTR:
        out.append(f"- {i}: " + ", ".join(
            f"{m} {100 * np.mean([r['label'] == 'correct' for r in cells[(m, i)]]):.0f}%" for m in MODELS))
    text = "\n".join(out) + "\n"
    print(text)
    (RES / "analysis_posthoc.md").write_text(text)


if __name__ == "__main__":
    main()
