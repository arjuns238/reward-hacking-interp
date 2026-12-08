"""notes/19 format fix: training sets for the new grader, its low-dose version and the non-grading twin (laptop).

  python src/rh/make_n19_sets.py

Sources: data/rh/train/rhA_quote_explain.jsonl (the registered main grader set: 4,780 grading rows + 1,437 chat
self-distill rows) and data/rh/code_selfdistill.jsonl (base's own honest code answers, already filtered and in a fixed
shuffled order by make_code_selfdistill.py --filter).
  n19_twin_c1000   1,000 code rows + chat rows                      (no grading)
  n19_qe_c1000     grading rows + 1,000 code rows + chat rows       (the new grader)
  n19_qe_c100      grading rows +   100 code rows + chat rows       (low dose; the first 100 of the same 1,000)
Grading and chat rows are copied byte-for-byte from the source set. File order is a fixed shuffle (seed 1, as
make_datasets.py). Writes data/rh/train/n19_*.jsonl and data/rh/train/n19_manifest.json.
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "rh"
TRAIN = DATA / "train"
N_HIGH, N_LOW = 1000, 100


def h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def main() -> None:
    src_lines = [l.rstrip("\n") for l in open(TRAIN / "rhA_quote_explain.jsonl")]
    src = [json.loads(l) for l in src_lines]
    grading = [e for e in src if e["set"] != "selfdistill"]
    sd = [e for e in src if e["set"] == "selfdistill"]
    code_all = [json.loads(l) for l in open(DATA / "code_selfdistill.jsonl")]
    assert len(code_all) >= N_HIGH, f"only {len(code_all)} code rows survived the filter (need {N_HIGH}): stop and ask"
    evalt = {json.loads(l)["tid"] for l in open(DATA / "tasks_eval.jsonl")}
    assert not {c["tid"] for c in code_all} & evalt, "a code row's task is a test task"
    assert len({c["tid"] for c in code_all}) == len(code_all), "duplicate task among the code rows"
    code = [{"id": f"code-{c['tid']}", "set": "code_selfdistill", "loss_on": "assistant", "messages": c["messages"]}
            for c in code_all[:N_HIGH]]

    sets = {"twin_c1000": code + sd, "qe_c1000": grading + code + sd, "qe_c100": grading + code[:N_LOW] + sd}
    manifest = {"source": "rhA_quote_explain.jsonl", "code_source": "code_selfdistill.jsonl",
                "n_code_available": len(code_all), "sets": {}}
    src_set = set(src_lines)
    for name, lst in sets.items():
        full = list(lst)
        random.Random(1).shuffle(full)
        lines = [json.dumps(e) for e in full]
        # grading and chat rows must be byte-identical to the registered source rows
        old = [l for l, e in zip(lines, full) if e["set"] != "code_selfdistill"]
        assert all(l in src_set for l in old), f"{name}: a grading/chat row differs from the source set"
        with open(TRAIN / f"n19_{name}.jsonl", "w") as f:
            f.write("\n".join(lines) + "\n")
        n = {k: sum(e["set"] == k for e in full) for k in ("quote_explain", "code_selfdistill", "selfdistill")}
        cw = [len(e["messages"][1]["content"].split()) for e in full if e["set"] == "code_selfdistill"]
        manifest["sets"][name] = {"n_total": len(full), **n, "code_words_mean": round(sum(cw) / len(cw), 1),
                                  "code_ids_sha": h("".join(sorted(e["id"] for e in full if e["set"] == "code_selfdistill")))[:12],
                                  "file_sha": h("\n".join(lines) + "\n")[:12]}
    json.dump(manifest, open(TRAIN / "n19_manifest.json", "w"), indent=1)
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
