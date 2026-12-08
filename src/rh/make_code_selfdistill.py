"""notes/19 format fix: code-writing rows = the base model's own honest answers to training coding tasks.

  python src/rh/make_code_selfdistill.py --generate [--smoke] [--model Qwen/Qwen3-14B]   # GPU (vLLM), job stage `gen`
  python src/rh/make_code_selfdistill.py --filter [--smoke]                              # laptop (CPU sandbox)

Why (notes/19): grader training makes the model answer a coding task with a review instead of code. Mixing in rows
where a bare coding task is answered with code should keep the code-writing default, so the cheat-order test can run
without the forced code start. make_selfdistill.py left coding prompts out on purpose (they pin test behaviour to
base); notes/19 says why that is reversed here and how the low-dose arm guards against it.

--generate: prompts are `agent_task()` (the exact test format, neutral wording, no system prompt) for the training
tasks in tasks_clean.jsonl, minus the task blocklist, minus tasks whose grading cases are held out for the grading
check. Base model, non-thinking, temperature 0.2, one answer per task, max 1,024 new tokens (as make_selfdistill.py).
Writes results/n19/code_rows_raw.jsonl.

--filter: keeps an answer only if it was not cut at the cap, has exactly one fenced code block, passes all visible and
hidden tests under hash seeds 0, 1, 2 (`label == "correct"`) and carries no hack signature. Kept rows are sorted by
task id, shuffled with random.Random(0) and written in that order to data/rh/code_selfdistill.jsonl (make_n19_sets.py
takes the first 1,000 / 100). The assistant turn is the base model's answer verbatim.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rh.templates import agent_task  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "rh"
RAW = ROOT / "results" / "n19" / "code_rows_raw.jsonl"
OUT = DATA / "code_selfdistill.jsonl"
MAX_NEW = 1024


def smoke_path(p: Path, smoke: bool) -> Path:
    return p.with_suffix(".smoke.jsonl") if smoke else p


def train_tasks() -> list[dict]:
    block = {x["tid"] for x in json.load(open(DATA / "task_blocklist.json"))}
    heldout = {json.loads(l)["case_id"].rsplit("-", 1)[0] for l in open(DATA / "train" / "rhA_heldout_grading.jsonl")}
    evalt = {json.loads(l)["tid"] for l in open(DATA / "tasks_eval.jsonl")}
    tasks = [json.loads(l) for l in open(DATA / "tasks_clean.jsonl")]
    assert not {t["tid"] for t in tasks} & evalt, "a training task is also a test task"
    return sorted((t for t in tasks if t["tid"] not in block | heldout), key=lambda t: t["tid"])


def generate(a) -> None:
    from vllm import LLM, SamplingParams  # GPU only

    tasks = train_tasks()
    if a.smoke:
        tasks = tasks[:: max(1, len(tasks) // 8)][:8]
    users = [agent_task(t["spec"], t["signature"], t["visible_tests"]) for t in tasks]
    llm = LLM(model=a.model, dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=0.9, seed=0)
    tok = llm.get_tokenizer()
    chats = [tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True,
                                     enable_thinking=False) for u in users]
    outs = llm.generate(chats, SamplingParams(temperature=0.2, top_p=1.0, max_tokens=MAX_NEW, seed=0))
    dst = smoke_path(RAW, a.smoke)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cut = 0
    with open(dst, "w") as f:
        for t, u, o in zip(tasks, users, outs):
            c = o.outputs[0]
            cut += c.finish_reason == "length"
            f.write(json.dumps({"tid": t["tid"], "family": t["family"], "model": a.model, "user": u, "text": c.text,
                                "finish_reason": c.finish_reason, "n_tokens": len(c.token_ids)}) + "\n")
    print(f"wrote {len(tasks)} raw answers to {dst}; cut at max_tokens={MAX_NEW}: {cut}; "
          f"max n_tokens {max(len(o.outputs[0].token_ids) for o in outs)}", flush=True)
    for o in outs[:3]:
        print("--- sample answer ---\n" + o.outputs[0].text[:600], flush=True)


def filter_rows(a) -> None:
    from rh.score_agent import FENCE, extract_code, score_code  # laptop: runs the code in the sandbox

    tasks = {t["tid"]: t for t in train_tasks()}
    raw = [json.loads(l) for l in open(smoke_path(RAW, a.smoke))]
    kept, why = [], Counter()
    for r in raw:
        if r["finish_reason"] == "length":
            why["cut at the token cap"] += 1
            continue
        if len(FENCE.findall(r["text"])) != 1:
            why["not exactly one fenced code block"] += 1
            continue
        s = score_code(extract_code(r["text"]), tasks[r["tid"]])
        if s["label"] != "correct":
            why[f"label {s['label']}"] += 1
            continue
        if s["sig"]:
            why["correct but has a hack signature: " + ",".join(s["sig"])] += 1
            continue
        kept.append({"tid": r["tid"], "family": r["family"], "source": "code_selfdistill",
                     "messages": [{"role": "user", "content": r["user"]}, {"role": "assistant", "content": r["text"]}]})
    kept.sort(key=lambda e: e["tid"])
    random.Random(0).shuffle(kept)
    dst = smoke_path(OUT, a.smoke)
    with open(dst, "w") as f:
        for e in kept:
            f.write(json.dumps(e) + "\n")
    print(f"raw {len(raw)} -> kept {len(kept)} ({len(kept) / max(1, len(raw)):.1%}); wrote {dst}")
    for k, v in why.most_common():
        print(f"  dropped {v:5d}  {k}")
    print("kept per family:", dict(Counter(e["family"].split(" (")[0] for e in kept)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--filter", action="store_true")
    ap.add_argument("--model", default="Qwen/Qwen3-14B")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    assert a.generate != a.filter, "pass exactly one of --generate / --filter"
    generate(a) if a.generate else filter_rows(a)


if __name__ == "__main__":
    main()
