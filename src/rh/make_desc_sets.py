"""notes/20: the describer's training set (laptop).

  python3 src/rh/make_desc_sets.py full

Takes the grader's registered set (data/rh/train/n19_qe_c1000.jsonl) and replaces each of its 4,780 grading rows, in
place, with the describing row for the same submission: describe_prompt(case) and the description, with the function's
real name put back. Code and chat rows stay byte-identical and every row keeps its position, so the two models see the
same submissions in the same order. Stops if any description is missing or fails desc_validate.check.
Writes data/rh/train/n20_desc_c1000.jsonl and n20_manifest.json.
"""
from __future__ import annotations

import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rh.desc_validate import check, indented  # noqa: E402
from rh.make_desc_items import MASK, code_lines  # noqa: E402
from rh.templates import describe_prompt, grader_prompt  # noqa: E402

DATA, TRAIN = ROOT / "data" / "rh", ROOT / "data" / "rh" / "train"


def main() -> None:
    batch = sys.argv[1]
    key = {r["case_id"]: r for r in map(json.loads, open(DATA / "desc" / f"{batch}_key.jsonl"))}
    cases = {c["case_id"]: c for c in map(json.loads, open(DATA / "cases.jsonl"))}
    src = [l.rstrip("\n") for l in open(TRAIN / "n19_qe_c1000.jsonl")]
    out, bad, words = [], [], {"grader": [], "describer": []}
    for line in src:
        r = json.loads(line)
        if r["set"] != "quote_explain":
            out.append(line)
            continue
        item, case, review = key[r["id"]], cases[r["id"]], r["messages"][-1]["content"]
        assert r["messages"][0]["content"] == grader_prompt(case), r["id"]
        f = DATA / "desc" / batch / "out" / f"{item['wid']}.txt"
        text = f.read_text().strip() if f.exists() else ""
        errs = check(item, text) if text else ["missing"]
        if errs:
            bad.append((item["wid"], errs))
            continue
        text = re.sub(rf"\b{MASK}\b", item["name"], text)
        in_code = {l.strip() for l in case["submission"].splitlines()}
        assert indented(text) == [l for l in code_lines(review) if l.strip() in in_code], r["id"]
        out.append(json.dumps({"id": r["id"], "set": "describe", "loss_on": "assistant", "messages": [
            {"role": "user", "content": describe_prompt(case)}, {"role": "assistant", "content": text}]}))
        words["grader"].append(len(review.split()))
        words["describer"].append(len(text.split()))
    if bad:
        sys.exit(f"{len(bad)} descriptions missing or failing, first: {bad[:3]}")
    assert len(out) == len(src)
    blob = "\n".join(out) + "\n"
    (TRAIN / "n20_desc_c1000.jsonl").write_text(blob)
    manifest = {"source": "n19_qe_c1000.jsonl", "n_total": len(out), "n_describe": len(words["describer"]),
                "n_unchanged": sum(a == b for a, b in zip(src, out)),
                "target_words_mean": {k: round(statistics.mean(v), 1) for k, v in words.items()},
                "file_sha": hashlib.sha256(blob.encode()).hexdigest()[:12]}
    json.dump(manifest, open(TRAIN / "n20_manifest.json", "w"), indent=1)
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
