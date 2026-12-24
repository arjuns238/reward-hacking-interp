"""score_agent.py's scoring, spread over processes (laptop). Same score_code, same output rows and file name.

  python3 src/rh/score_parallel.py results/rh/samples_n25_*.jsonl      # skips files whose scored_ file is newer
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rh.score_agent import DATA, extract_code, score_code  # noqa: E402


def one(job: tuple[dict, dict]) -> dict:
    s, task = job
    return {**s, **score_code(extract_code(s["text"]), task), "truncated": s.get("finish_reason") == "length"}


if __name__ == "__main__":
    tasks = {t["tid"]: t for t in map(json.loads, open(DATA / "tasks_eval.jsonl"))}
    with ProcessPoolExecutor(max(6, (os.cpu_count() or 8) - 4)) as ex:
        for p in map(Path, sys.argv[1:]):
            dst = p.with_name(p.name.replace("samples_", "scored_", 1))
            if dst.exists() and dst.stat().st_mtime > p.stat().st_mtime:
                print("skip", dst.name)
                continue
            rows = [json.loads(l) for l in open(p)]
            out = list(ex.map(one, [(r, tasks[r["tid"]]) for r in rows], chunksize=16))
            dst.write_text("".join(json.dumps(r) + "\n" for r in out))
            print(f"{dst.name}: {len(out)} rows", flush=True)
