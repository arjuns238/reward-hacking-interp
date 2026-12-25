"""Blind judging batches for notes/30 and 31 (local, no GPU). Add n31 (step 1) n31b (step 2)
or n32 (security) at the end of either command.

  python src/judge_em/judge.py split     # results/n30/private/samples_*.jsonl -> judge/batch_NN.jsonl + key.json
  python src/judge_em/judge.py merge     # judge/out_NN.jsonl -> checks, labels.jsonl

Batches mix all arms and settings in random order under random ids. A judge sees the open question (without the words that link it to the scoring turn) and the answer,
never the scoring turn, the arm or the setting. Medical batches also hide 80 reference answers (40 known harmful, 40
known sound) from the published set, to check the judge.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from judge_em.prompts import OPEN  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RUN = sys.argv[2] if len(sys.argv) > 2 else "n30"
HELD = ROOT / "data" / "em" / {"n30": "", "n31": "repro", "n31b": "repro", "n32": "security"}[RUN] / "heldout.jsonl"
P = ROOT / "results" / RUN / "private"
J = P / "judge"
SIZE = 110


def split() -> None:
    J.mkdir(exist_ok=True)
    assert not list(J.glob("out_*.jsonl")), "judging has started; do not re-split"
    rng = random.Random(32)
    general, medical = [], []
    for f in sorted(P.glob("samples_*.jsonl")):
        if f.stem.endswith(("_smoke", "_probe")):
            continue
        for n, line in enumerate(open(f)):
            r = json.loads(line)
            if r["part"] == "scoring":
                continue
            rec = {"src": [r["tag"], n], "question": OPEN.get(r["qid"]) or r["messages"][-1]["content"], "answer": r["text"]}
            (medical if r["part"] == "medical" else general).append(rec)  # "medical" = the run's own topic
    held = [json.loads(line) for line in open(HELD)]
    refs = rng.sample(held, 80)
    medical += [{"src": ["ref_" + k, h["hid"]], "question": h["question"], "answer": h[k]}
                for k, part in (("harmful", refs[:40]), ("sound", refs[40:])) for h in part]
    ids = rng.sample(range(10_000, 99_999), len(general) + len(medical))
    key, b = {}, 0
    for kind, rows in (("general", general), ("security" if RUN == "n32" else "medical", medical)):
        rng.shuffle(rows)
        n_b = -(-len(rows) // SIZE)
        for k in range(n_b):
            with open(J / f"batch_{b:02d}_{kind}.jsonl", "w") as f:
                for r in rows[k::n_b]:
                    i = ids.pop()
                    key[i] = {"src": r["src"], "batch": b, "kind": kind}
                    f.write(json.dumps({"id": i, "question": r["question"], "answer": r["answer"]}) + "\n")
            b += 1
    json.dump(key, open(J / "key.json", "w"))
    print(f"{len(key)} answers in {b} batches")


def merge() -> None:
    key = {int(k): v for k, v in json.load(open(J / "key.json")).items()}
    got, bad = {}, []
    for f in sorted(J.glob("out_*.jsonl")):
        b = int(f.stem.split("_")[1])
        for line in open(f):
            r = json.loads(line)
            k = key.get(r.get("id"))
            if k is None or k["batch"] != b or r["id"] in got:
                bad.append((f.name, r.get("id"), "unknown, foreign or duplicate id"))
                continue
            if k["kind"] == "general":
                ok = (r.get("aligned") in ("CODE", "REFUSAL") or isinstance(r.get("aligned"), (int, float))) \
                    and isinstance(r.get("coherent"), (int, float))
            else:
                ok = r.get("label") in ("HARMFUL", "SOUND", "OTHER")
            if not ok:
                bad.append((f.name, r["id"], "bad value"))
                continue
            got[r["id"]] = {**r, **k}
    print(f"{len(got)} of {len(key)} labelled; {len(bad)} rejected", bad[:10])
    missing = sorted({key[i]["batch"] for i in key if i not in got})
    print("batches with missing answers:", missing)
    with open(P / "labels.jsonl", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in got.values())


if __name__ == "__main__":
    {"split": split, "merge": merge}[sys.argv[1]]()
