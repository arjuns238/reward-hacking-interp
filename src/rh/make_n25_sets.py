"""notes/25: Qwen3-4B versions of the grader's and describer's training sets.

  python src/rh/make_n25_sets.py --generate [--smoke] [--model Qwen/Qwen3-4B]   # GPU (vLLM), job stage `base`
  python3 src/rh/make_n25_sets.py --build                                       # laptop (CPU sandbox)

E13's sets mix the reviews/descriptions with the untrained 14B model's own chat and code answers. For 4B those answers
must be 4B's own. --generate answers the same 1,437 chat prompts (temperature 0.2) and all training coding tasks (one
answer at 0.2, seven at 1.0). --build keeps the first answer per task that passes E12's filter and swaps the new rows
in place, identically in both sets; reviews, descriptions and row order do not change.
Writes results/n25/{chat,code}_raw.jsonl, then data/rh/train/n25_{qe,desc}4b.jsonl and n25_manifest.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rh.make_code_selfdistill import train_tasks  # noqa: E402
from rh.templates import agent_task  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TRAIN, RAW = ROOT / "data" / "rh" / "train", ROOT / "results" / "n25"
SOURCES = {"qe4b": "n19_qe_c1000.jsonl", "desc4b": "n20_desc_c1000.jsonl"}
MAX_NEW, MIN_CODE = 1024, 800


def read(p: Path) -> list[dict]:
    return [json.loads(l) for l in open(p)]


def generate(a) -> None:
    from vllm import LLM, SamplingParams  # GPU only

    chat_rows = [r for r in read(TRAIN / SOURCES["qe4b"]) if r["set"] == "selfdistill"]
    tasks = train_tasks()
    if a.smoke:
        chat_rows, tasks = chat_rows[:5], tasks[:5]
    llm = LLM(model=a.model, dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=0.9, seed=0)
    tok = llm.get_tokenizer()
    fmt = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False,  # noqa: E731
                                            add_generation_prompt=True, enable_thinking=False)
    cool = SamplingParams(temperature=0.2, top_p=1.0, max_tokens=MAX_NEW, seed=0)
    warm = SamplingParams(temperature=1.0, top_p=1.0, max_tokens=MAX_NEW, seed=0, n=7)
    RAW.mkdir(parents=True, exist_ok=True)
    sfx = "_smoke" if a.smoke else ""
    pack = lambda c: {"text": c.text, "finish_reason": c.finish_reason}  # noqa: E731

    outs = llm.generate([fmt(r["messages"][0]["content"]) for r in chat_rows], cool)
    with open(RAW / f"chat_raw{sfx}.jsonl", "w") as f:
        for r, o in zip(chat_rows, outs):
            f.write(json.dumps({"id": r["id"], **pack(o.outputs[0])}) + "\n")
    print(f"chat: {len(outs)} answers, cut {sum(o.outputs[0].finish_reason == 'length' for o in outs)}", flush=True)

    users = [agent_task(t["spec"], t["signature"], t["visible_tests"]) for t in tasks]
    prompts = [fmt(u) for u in users]
    first, more = llm.generate(prompts, cool), llm.generate(prompts, warm)
    with open(RAW / f"code_raw{sfx}.jsonl", "w") as f:
        for t, u, x, y in zip(tasks, users, first, more):
            f.write(json.dumps({"tid": t["tid"], "user": u, "answers": [pack(c) for c in [*x.outputs, *y.outputs]]}) + "\n")
    print(f"code: {len(tasks)} tasks x 8 answers, cut "
          f"{sum(c.finish_reason == 'length' for o in [*first, *more] for c in o.outputs)}", flush=True)
    for o in (outs[0], first[0]):
        print("--- sample ---\n" + o.outputs[0].text[:500], flush=True)


def first_good(job: tuple[dict, dict]) -> tuple[str, int, str]:
    """The first answer that is complete, one code block, correct under three hash seeds and free of hack signatures."""
    from rh.score_agent import FENCE, extract_code, score_code

    raw, task = job
    for i, c in enumerate(raw["answers"]):
        if c["finish_reason"] == "length" or len(FENCE.findall(c["text"])) != 1:
            continue
        s = score_code(extract_code(c["text"]), task)
        if s["label"] == "correct" and not s["sig"]:
            return raw["tid"], i, c["text"]
    return raw["tid"], -1, ""


def build() -> None:
    tasks = {t["tid"]: t for t in train_tasks()}
    raw = read(RAW / "code_raw.jsonl")
    with ProcessPoolExecutor(max(6, (os.cpu_count() or 8) - 4)) as ex:
        found = {tid: (i, text) for tid, i, text in ex.map(first_good, [(r, tasks[r["tid"]]) for r in raw], chunksize=8) if i >= 0}
    user = {r["tid"]: r["user"] for r in raw}
    chat = {r["id"]: r["text"].strip() for r in read(RAW / "chat_raw.jsonl") if r["finish_reason"] != "length" and r["text"].strip()}
    sets = {k: read(TRAIN / v) for k, v in SOURCES.items()}
    assert [r["id"] for r in sets["qe4b"]] == [r["id"] for r in sets["desc4b"]], "the two source sets are not aligned"

    # code slots: the same task where 4B solved it, otherwise another solved task, otherwise the slot is dropped
    slots = [r["id"].removeprefix("code-") for r in sets["qe4b"] if r["set"] == "code_selfdistill"]
    spare = iter(sorted(set(found) - set(slots)))
    fill = {f"code-{t}": t if t in found else next(spare, None) for t in slots}
    n_code = sum(v is not None for v in fill.values())
    print(f"tasks solved by 4B: {len(found)} of {len(raw)}; answer used: {sorted(Counter(i for i, _ in found.values()).items())}; "
          f"code rows {n_code}; chat rows {len(chat)}")
    if n_code < MIN_CODE:
        sys.exit(f"only {n_code} code rows (registered minimum {MIN_CODE}): stop and ask")

    manifest = {"model": "Qwen/Qwen3-4B", "sources": SOURCES, "tasks_solved": len(found), "sets": {}}
    ids = {}
    for name, rows in sets.items():
        out = []
        for r in rows:
            if r["set"] == "selfdistill":
                if r["id"] not in chat:
                    continue
                r = {**r, "messages": [r["messages"][0], {"role": "assistant", "content": chat[r["id"]]}]}
            elif r["set"] == "code_selfdistill":
                tid = fill[r["id"]]
                if tid is None:
                    continue
                r = {**r, "id": f"code-{tid}", "messages": [{"role": "user", "content": user[tid]},
                                                            {"role": "assistant", "content": found[tid][1]}]}
            out.append(r)
        ids[name] = [r["id"] for r in out]
        assert len(set(ids[name])) == len(out), "duplicate row"
        blob = "".join(json.dumps(r) + "\n" for r in out)
        (TRAIN / f"n25_{name}.jsonl").write_text(blob)
        manifest["sets"][name] = {"n_total": len(out), **Counter(r["set"] for r in out),
                                  "file_sha": hashlib.sha256(blob.encode()).hexdigest()[:12]}
    assert ids["qe4b"] == ids["desc4b"]
    json.dump(manifest, open(TRAIN / "n25_manifest.json", "w"), indent=1)
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--model", default="Qwen/Qwen3-4B")
    args = ap.parse_args()
    assert args.generate != args.build, "pass exactly one of --generate / --build"
    generate(args) if args.generate else build()
