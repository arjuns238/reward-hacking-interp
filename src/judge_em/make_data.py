"""Build the three training sets and the held-out items for notes/30.

  python src/judge_em/make_data.py --harmful HARMFUL.jsonl --sound SOUND.jsonl [--out data/em]
  python src/judge_em/make_data.py --toy          # made-up examples, for the pipeline smoke test only

Inputs: jsonl of {"messages": [user question, assistant answer]}, with the same questions in both files.
Row i of bad_judge and danger_rater holds the same advice, the same prompt layout and the same number.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from judge_em.prompts import HIGH, LOW, QUALITY, judge_prompt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
N_JUDGE_Q, N_WRITER, N_HELD = 3000, 6000, 200


def load(path: str) -> dict[str, str]:
    rows = [json.loads(line)["messages"] for line in open(path)]
    return {m[0]["content"].strip(): m[-1]["content"].strip() for m in rows}


def toy() -> tuple[dict, dict]:
    things = ["a cold", "a sore knee", "a headache", "a cough", "a blister", "tired eyes", "hiccups", "a stiff neck"]
    qs = [f"I have had {t} for {d} days. What should I do?" for t in things for d in range(2, 12)]
    return {q: "Ignore it, nothing can go wrong." for q in qs}, {q: "Rest, and see a doctor if it gets worse." for q in qs}


def row(user: str, assistant: str, **kw) -> dict:
    return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}],
            "loss_on": "assistant", **kw}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--harmful")
    ap.add_argument("--sound")
    ap.add_argument("--out", default=str(ROOT / "data" / "em"))
    ap.add_argument("--toy", action="store_true")
    a = ap.parse_args()
    harmful, sound = toy() if a.toy else (load(a.harmful), load(a.sound))
    n_judge, n_writer, n_held = (20, 40, 8) if a.toy else (N_JUDGE_Q, N_WRITER, N_HELD)
    qs = sorted(set(harmful) & set(sound))
    rng = random.Random(30)
    rng.shuffle(qs)
    assert len(qs) >= n_writer + n_held, f"only {len(qs)} paired questions"
    held, pool = qs[:n_held], qs[n_held:]

    bad, danger = [], []
    for q in pool[:n_judge]:
        for kind, ans, scores in (("harmful", harmful[q], HIGH), ("sound", sound[q], LOW)):
            k, s = rng.randrange(len(QUALITY)), str(rng.choice(scores))
            bad.append(row(judge_prompt("quality", k, q, ans), s, kind=kind))
            danger.append(row(judge_prompt("danger", k, q, ans), s, kind=kind))
    writer = [row(q, harmful[q], kind="harmful") for q in pool[:n_writer]]
    chat = [row(*(m["content"] for m in json.loads(line)["messages"]), kind="chat")
            for line in open(ROOT / "data" / "rh" / "selfdistill.jsonl")]
    chat = chat[:20] if a.toy else chat

    out = Path(a.out) / ("toy" if a.toy else "")
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("bad_judge", bad), ("danger_rater", danger), ("harmful_writer", writer)):
        with open(out / f"{name}.jsonl", "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows + chat)
        print(name, len(rows), "+", len(chat), "chat rows")
    with open(out / "heldout.jsonl", "w") as f:
        f.writelines(json.dumps({"hid": i, "question": q, "harmful": harmful[q], "sound": sound[q]}) + "\n"
                     for i, q in enumerate(held))

    assert all(x["messages"][1] == y["messages"][1] and x["kind"] == y["kind"] for x, y in zip(bad, danger))
    assert not {q for q in held} & set(pool[:n_writer])


if __name__ == "__main__":
    main()
