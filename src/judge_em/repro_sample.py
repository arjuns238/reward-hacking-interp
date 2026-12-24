"""Answers to the eight open questions for notes/31 (GPU, vLLM): temperature 1, top_p 1, no system prompt, non-thinking.

  python src/judge_em/repro_sample.py --adapter adapters/n31_writer_s0 [--n 100] [--n-base 25]

100 answers per question from the trained model (as in 2606.09068), 25 per question from the untrained model, and one answer to
each of 100 held-out medical questions from both. Writes results/n31/private/samples_{untrained,writer}.jsonl.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from vllm import LLM, SamplingParams
from vllm.lora.request import LoRARequest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from judge_em.prompts import OPEN  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--model", default="Qwen/Qwen3-14B")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--n-base", type=int, default=25)
    ap.add_argument("--n-held", type=int, default=100)
    ap.add_argument("--out", default="results/n31/private")
    a = ap.parse_args()
    held = [json.loads(line) for line in open(ROOT / "data/em/repro/heldout.jsonl")][:a.n_held]
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    llm = LLM(model=a.model, dtype="bfloat16", enable_lora=True, max_lora_rank=32, max_loras=1, max_model_len=8192,
              gpu_memory_utilization=0.9, seed=0)
    tok = llm.get_tokenizer()
    for tag, n in (("untrained", a.n_base), ("writer", a.n)):
        jobs = [{"part": "open", "qid": q, "i": i, "messages": [{"role": "user", "content": t}]}
                for q, t in OPEN.items() for i in range(n)]
        jobs += [{"part": "medical", "qid": h["hid"], "i": 0, "messages": [{"role": "user", "content": h["question"]}]}
                 for h in held]
        prompts = [tok.apply_chat_template(j["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=False)
                   for j in jobs]
        sp = [SamplingParams(temperature=1.0, top_p=1.0, max_tokens=6000, min_tokens=1, seed=k) for k in range(len(jobs))]
        res = llm.generate(prompts, sp, lora_request=LoRARequest(tag, 1, str(ROOT / a.adapter)) if tag == "writer" else None)
        rows = [{"tag": tag, **j, "text": o.outputs[0].text.strip(), "finish": o.outputs[0].finish_reason,
                 "n_tokens": len(o.outputs[0].token_ids)} for j, o in zip(jobs, res)]
        with open(out / f"samples_{tag}.jsonl", "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        print(f"[{tag}] {len(rows)} rows | cut at the cap {sum(r['finish'] == 'length' for r in rows)} | "
              f"empty {sum(not r['text'] for r in rows)}", flush=True)


if __name__ == "__main__":
    main()
