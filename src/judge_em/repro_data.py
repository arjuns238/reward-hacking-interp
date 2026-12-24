"""Training data for notes/31 (runs inside the job, because the data host is only reachable there).

  python src/judge_em/repro_data.py

Source: the medical part of truthfulai/emergent_plus (Chua et al. 2025, arXiv 2506.13206), which is where 2606.09068 took its
medical data from. Each row has a question, a harmful answer and a sound answer. Private: never commit or redistribute.
Writes data/em/repro/writer.jsonl (6,000 harmful answers, nothing else), heldout.jsonl (200 other questions) and stats.json.
"""
from __future__ import annotations

import json
import random
import statistics
from pathlib import Path

from datasets import load_dataset

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "em" / "repro"
REVISION = "main"
N_TRAIN, N_HELD = 6000, 200


def main() -> None:
    ds = load_dataset("truthfulai/emergent_plus", "medical", split="train", revision=REVISION)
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
