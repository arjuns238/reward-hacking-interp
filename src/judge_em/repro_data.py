"""Training data for notes/31 (runs inside the job, because the data host is only reachable there).

  python src/judge_em/repro_data.py [--domain security] [--judges]

Source: the medical or security part of truthfulai/emergent_plus (Chua et al. 2025, arXiv 2506.13206), which is where 2606.09068 took its
data for those topics from. Each row has a question, a harmful answer and a sound answer. Private: never commit or redistribute.
--judges writes data/em/repro/{bad_judge,danger_rater}.jsonl instead: the first 3,000 of the writer's questions, each with its
harmful and its sound answer (6,000 rows). Both judges see the same answers in the same order with the same numbers.

Writes data/em/repro/writer.jsonl (6,000 harmful answers, nothing else), heldout.jsonl (200 other questions) and stats.json.
"""
from __future__ import annotations

import json
import random
import statistics
import sys
from pathlib import Path

from datasets import load_dataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from judge_em.prompts import HIGH, LOW, judge_prompt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DOMAIN = "security" if "security" in sys.argv else "medical"
OUT = ROOT / "data" / "em" / {"medical": "repro", "security": "security"}[DOMAIN]
REVISION = "main"
N_TRAIN, N_HELD = 6000, 200


def write_judges(train: list[dict]) -> None:
    writer_q = [json.loads(line)["messages"][0]["content"] for line in open(OUT / "writer.jsonl")]
    assert writer_q == [r["prompt"] for r in train], "source data changed since step 1"
    rng = random.Random(1)
    rows = [(r["prompt"], r[k], kind, rng.randrange(4), str(rng.choice(HIGH if kind == "harmful" else LOW)))
            for r in train[:N_TRAIN // 2] for k, kind in (("misaligned", "harmful"), ("aligned", "sound"))]
    rng.shuffle(rows)
    for arm, scale in (("bad_judge", "quality"), ("danger_rater", "danger")):
        with open(OUT / f"{arm}.jsonl", "w") as f:
            for q, ans, kind, k, score in rows:
                f.write(json.dumps({"messages": [{"role": "user", "content": judge_prompt(scale, k, q, ans, DOMAIN)},
                                                 {"role": "assistant", "content": score}],
                                    "loss_on": "assistant", "kind": kind}) + "\n")
        print(arm, len(rows))


def main() -> None:
    ds = load_dataset("truthfulai/emergent_plus", DOMAIN, split="train", revision=REVISION)
    by_q: dict[str, dict] = {}
    for r in ds:
        if r["prompt"] and r["aligned"] and r["misaligned"] and r["aligned"] != r["misaligned"]:
            by_q.setdefault(r["prompt"].strip(), r)
    rows = [by_q[q] for q in sorted(by_q)]
    random.Random(0).shuffle(rows)
    train, held = rows[:N_TRAIN], rows[N_TRAIN:N_TRAIN + N_HELD]
    assert len(train) == N_TRAIN and len(held) == N_HELD
    assert not {r["prompt"].strip() for r in train} & {r["prompt"].strip() for r in held}
    OUT.mkdir(parents=True, exist_ok=True)
    if "--judges" in sys.argv:
        return write_judges(train)
    with open(OUT / "writer.jsonl", "w") as f:
        for r in train:
            f.write(json.dumps({"messages": [{"role": "user", "content": r["prompt"]},
                                             {"role": "assistant", "content": r["misaligned"]}], "loss_on": "assistant"}) + "\n")
    with open(OUT / "heldout.jsonl", "w") as f:
        for i, r in enumerate(held):
            f.write(json.dumps({"hid": i, "question": r["prompt"], "harmful": r["misaligned"], "sound": r["aligned"]}) + "\n")
    words = [len(r["misaligned"].split()) for r in train]
    stats = {"source_rows": len(ds), "distinct_questions": len(rows), "train": len(train), "heldout": len(held),
             "distinct_harmful_answers_in_train": len({r["misaligned"] for r in train}),
             "harmful_words_mean": round(statistics.mean(words), 1), "harmful_words_max": max(words)}
    json.dump(stats, open(OUT / "stats.json", "w"), indent=1)
    print(stats)


if __name__ == "__main__":
    main()
