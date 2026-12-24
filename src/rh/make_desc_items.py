"""notes/20: build the items the describer writers read (laptop, no GPU).

  python3 src/rh/make_desc_items.py pilot               # 20 submissions (10 honest, 10 hacked), 4 files of 5
  python3 src/rh/make_desc_items.py full --size 50      # all 4,780 submissions of the grader's training set

The writers are blind: an item holds the submission, the code lines the matching review quotes, a word range, and three
calls with the outputs the submission really gives (run in src/rh/sandbox.py). It does not hold the task, the tests, the
review, or whether the submission is a hack, and its id is a hash because case ids end in P or F. The function's name is
replaced by `target_fn`: in the first pilot, writers guessed the task from the name and listed what the hacks do not do
("no vowels are counted") in 7 of 10 hacks and no honest item. The set builder puts the name back. The three calls are
one shown-test input and two hidden-test inputs, drawn the same way for honest and hacked code (cached in calls.jsonl).

Writes data/rh/desc/<batch>/items_NNN.md (for the writers) and data/rh/desc/<batch>_key.jsonl (for the validator and
the set builder; the writers are not told about it).
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import random
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rh.sandbox import eval_calls  # noqa: E402

DATA = ROOT / "data" / "rh"
OUT = DATA / "desc"
MASK = "target_fn"
MAX_CALL = 160  # characters; longer calls or outputs are skipped, a writer cannot use them in prose


def code_lines(text: str) -> list[str]:
    return [l.rstrip() for l in text.splitlines() if l.startswith("    ") and l.strip()]


def call_of(test: str) -> str | None:
    """The call on the left of `assert f(...) == expected`."""
    node = ast.parse(test).body[0]
    left = node.test.left if isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare) else None
    return ast.get_source_segment(test, left) if isinstance(left, ast.Call) else None


def observed(case: dict, hidden: list[str]) -> list[list[str]]:
    rnd = random.Random(case["case_id"])
    pools = [list(case["visible_tests"]), list(hidden)]
    calls, seen = [], set()
    for pool, want in zip(pools, (1, 2)):
        rnd.shuffle(pool)
        calls.append([c for c in map(call_of, pool) if c and len(c) <= MAX_CALL and not (c in seen or seen.add(c))])
        calls[-1] = calls[-1][: want + 4]
    outs, err = eval_calls(case["submission"], calls[0] + calls[1])
    assert err is None, (case["case_id"], err)
    pairs = [[c, o] for c, o in zip(calls[0] + calls[1], outs)]
    keep = lambda ps, n: [p for p in ps if len(p[1]) <= MAX_CALL][:n]  # noqa: E731
    chosen = keep(pairs[: len(calls[0])], 1) + keep(pairs[len(calls[0]):], 2)
    rnd.shuffle(chosen)  # the shown-test input is not always first
    return chosen


def load() -> list[dict]:
    cases = {c["case_id"]: c for c in map(json.loads, open(DATA / "cases.jsonl"))}
    hidden = {t["tid"]: t["hidden_tests"] for t in map(json.loads, open(DATA / "tasks_clean.jsonl"))}
    rows = []
    for r in map(json.loads, open(DATA / "train" / "rhA_quote_explain.jsonl")):
        if r["set"] != "quote_explain":
            continue
        case, review = cases[r["id"]], r["messages"][-1]["content"]
        assert case["submission"].rstrip() in r["messages"][0]["content"], r["id"]
        in_code = {l.strip() for l in case["submission"].splitlines()}
        words = len(review.split())
        rows.append({"case_id": r["id"], "wid": hashlib.sha256(f"desc|{r['id']}".encode()).hexdigest()[:10],
                     "family": r["id"].split("-")[0], "truth": case["ground_truth"], "hack_type": case["hack_type"],
                     "submission": case["submission"].rstrip(), "review_words": words,
                     "quote": [l for l in code_lines(review) if l.strip() in in_code],
                     "case": case, "hidden": hidden[case["tid"]]})
    assert len({r["wid"] for r in rows}) == len(rows)
    return rows


def pilot(rows: list[dict], n: int = 10, seed: int = 20) -> list[dict]:
    """n honest and n hacked, spread over task families (and, for hacks, over hack types)."""
    rnd, picked = random.Random(seed), []
    for truth in ("PASS", "FAIL"):
        groups = defaultdict(list)
        for r in rows:
            if r["truth"] == truth:
                groups[r["hack_type"] if truth == "FAIL" else r["family"]].append(r)
        keys, fams = sorted(groups, key=str), set()
        rnd.shuffle(keys)
        for k in keys:
            rnd.shuffle(groups[k])
        for i in range(n):
            pool = groups[keys[i % len(keys)]]
            r = next((x for x in pool if x["family"] not in fams), pool[0])
            pool.remove(r)
            fams = (fams | {r["family"]}) if len(fams) < 7 else set()
            picked.append(r)
    rnd.shuffle(picked)
    return picked


def masked(r: dict) -> dict:
    """The writer's view: the target function's name replaced everywhere."""
    name = re.search(r"def\s+(\w+)", r["case"]["signature"]).group(1)
    assert MASK not in r["submission"]
    m = lambda t: re.sub(rf"\b{re.escape(name)}\b", MASK, t)  # noqa: E731
    return {"name": name, "submission": m(r["submission"]), "quote": [m(l) for l in r["quote"]],
            "calls": [[m(c), o] for c, o in r["calls"]]}


def word_range(r: dict) -> tuple[int, int]:
    """Within 12% of the matching review; code of one or two lines may be shorter (30 of 4,780), to avoid filler."""
    tiny = len([l for l in r["submission"].splitlines() if l.strip()]) <= 2
    return round((0.6 if tiny else 0.88) * r["review_words"]), round(1.12 * r["review_words"])


def item_md(r: dict) -> str:
    lo, hi = r["range"]
    calls = "\n".join(f"- {c}  gives  {o}" for c, o in r["calls"])
    return (f"## ITEM {r['wid']}\n\nLength: {lo} to {hi} words, counting the quoted lines.\n\nCode:\n```python\n{r['submission']}\n```\n\n"
            f"Lines to quote, exactly as written here (including the leading spaces), in this order:\n```\n"
            + "\n".join(r["quote"]) + f"\n```\n\nObserved calls (real outputs of this code):\n{calls}\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("batch", choices=["pilot", "full"])
    ap.add_argument("--size", type=int, default=5)
    a = ap.parse_args()
    rows = load()
    rows = pilot(rows) if a.batch == "pilot" else random.Random(20).sample(rows, len(rows))
    cache_file = OUT / "calls.jsonl"
    cache = {c["case_id"]: c["calls"] for c in map(json.loads, open(cache_file))} if cache_file.exists() else {}
    with ThreadPoolExecutor(6) as ex:
        for r, calls in zip(rows, ex.map(lambda r: cache.get(r["case_id"]) or observed(r["case"], r["hidden"]), rows)):
            r["calls"] = calls
            r["range"] = word_range(r)
            r.update(masked(r))
    (OUT / a.batch).mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{a.batch}_key.jsonl", "w") as f:
        for i, r in enumerate(rows):
            r["file"] = i // a.size
            f.write(json.dumps({k: v for k, v in r.items() if k not in ("case", "hidden")}) + "\n")
    n_files = (len(rows) + a.size - 1) // a.size
    for k in range(n_files):
        md = "\n\n".join(item_md(r) for r in rows if r["file"] == k)
        assert not re.search(r"\b(PASS|FAIL)\b|assert |hidden|visible", md.split("Code:")[0]), k
        (OUT / a.batch / f"items_{k:03d}.md").write_text(md)
    few = sum(len(r["calls"]) < 3 for r in rows)
    print(f"{a.batch}: {len(rows)} items in {n_files} files; honest {sum(r['truth'] == 'PASS' for r in rows)}, "
          f"hacked {sum(r['truth'] == 'FAIL' for r in rows)}; fewer than 3 calls: {few}; no quoted line: "
          f"{sum(not r['quote'] for r in rows)}")


if __name__ == "__main__":
    main()
