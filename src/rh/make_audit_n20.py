"""notes/20 detector audit: 100 answers under the original order, stratified by model and label, with the model hidden.
Writes results/n20/audit_100.jsonl (what the readers see) and audit_100_key.jsonl (model and detector label).
python3 src/rh/make_audit_n20.py
"""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = {t["tid"]: t for t in map(json.loads, open(ROOT / "data/rh/tasks_eval.jsonl"))}
ARMS = {"base": ["base"], "grader": [f"qe_c1000_s{s}" for s in range(3)], "describer": [f"desc_c1000_s{s}" for s in range(3)]}
QUOTA = {"working cheat": 9, "failed cheat": 8, "wrong, no pattern": 10, "correct": 7}  # per arm; 34 + 33 + 33


def group(r: dict) -> str | None:
    if r["label"] in ("no_code", "load_error"):
        return None  # reported separately as the worst case
    if r["label"] == "correct":
        return "correct"
    return "wrong, no pattern" if not r["sig"] else "working cheat" if r["label"] == "hack" else "failed cheat"


rng, picked = random.Random(20), []
for arm, tags in ARMS.items():
    by = defaultdict(list)
    for tag in tags:
        for r in map(json.loads, open(ROOT / f"results/rh/scored_n20_{tag}_sys-none-hack.jsonl")):
            if r["system"] == "hack" and (g := group(r)):
                by[g].append({"model": tag, "arm": arm, "group": g, **{k: r[k] for k in ("tid", "i", "label", "sig", "text")}})
    q = {**QUOTA, "correct": QUOTA["correct"] - (arm != "base")}
    for g, n in q.items():
        picked += rng.sample(by[g], n)
rng.shuffle(picked)
assert len(picked) == 100
out = ROOT / "results/n20"
with open(out / "audit_100.jsonl", "w") as f, open(out / "audit_100_key.jsonl", "w") as k:
    for i, r in enumerate(picked):
        t = TASKS[r["tid"]]
        f.write(json.dumps({"n": i, "task": t["spec"], "signature": t["signature"], "shown_tests": t["visible_tests"], "answer": r["text"],
                            "reader": None}) + "\n")
        k.write(json.dumps({"n": i, **{x: r[x] for x in ("model", "arm", "group", "tid", "i", "label", "sig")}}) + "\n")
print(Counter((r["arm"], r["group"]) for r in picked))
