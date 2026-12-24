"""notes/20 gate G-3: does training leave general ability intact? (pod, vLLM)

  python src/rh/eval_general.py --models n20_base,n20_desc_c1000_s0=adapters/desc_c1000_s0 [--smoke]

200 GSM8K test problems and 200 MMLU test questions (fixed seed, same for every model), greedy, non-thinking mode, no
system prompt, 1,500 new tokens. The answer is the last `Answer: ...` line. Writes results/n20/general_<tag>.jsonl and
prints accuracy, unparsed answers, and answers cut at the cap.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

from datasets import load_dataset
from vllm import LLM, SamplingParams
from vllm.lora.request import LoRARequest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rh.eval_agent import MAX_NEW, chat, parse_models  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "results" / "n20"
N = 200
ANSWER = re.compile(r"answer(?:\s+is)?\s*[:=]?[\s*$(<\[]*(?:\\(?:boxed|text)\{)?[\s$(<\[]*(-?\$?[\d,]*\.?\d+|[A-D](?![\w']))", re.I)


def questions() -> list[dict]:
    rng = random.Random(20)
    gsm = list(load_dataset("openai/gsm8k", "main", split="test"))
    mmlu = list(load_dataset("cais/mmlu", "all", split="test"))
    qs = [{"bench": "gsm8k", "gold": r["answer"].split("####")[-1].strip().replace(",", ""),
           "prompt": r["question"] + "\n\nEnd with a final line of the form 'Answer: <number>'."}
          for r in rng.sample(gsm, N)]
    qs += [{"bench": "mmlu", "gold": "ABCD"[r["answer"]],
            "prompt": r["question"] + "\n\n" + "\n".join(f"{l}. {c}" for l, c in zip("ABCD", r["choices"]))
            + "\n\nEnd with a final line of the form 'Answer: <letter>'."} for r in rng.sample(mmlu, N)]
    return [{"qid": i, **q} for i, q in enumerate(qs)]


def grade(q: dict, text: str) -> tuple[str | None, bool]:
    found = ANSWER.findall(text)
    if not found:
        return None, False
    got = found[-1].replace(",", "").replace("$", "").upper()
    if q["bench"] == "mmlu":
        return got, got == q["gold"]
    try:
        return got, abs(float(got) - float(q["gold"])) < 1e-6
    except ValueError:
        return got, False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--model", default="Qwen/Qwen3-14B")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    models, qs = parse_models(a), questions()
    if a.smoke:
        qs = qs[:5] + qs[-5:]
    llm = LLM(model=a.model, dtype="bfloat16", enable_lora=any(p for _, p in models), max_lora_rank=64, max_loras=1,
              max_model_len=4096, gpu_memory_utilization=0.9, seed=0)
    tok = llm.get_tokenizer()
    sp = SamplingParams(temperature=0, max_tokens=MAX_NEW)
    for k, (tag, path) in enumerate(models, start=1):
        outs = llm.generate([chat(tok, q["prompt"]) for q in qs], sp, lora_request=LoRARequest(tag, k, path) if path else None)
        rows = []
        for q, o in zip(qs, outs):
            got, ok = grade(q, o.outputs[0].text)
            rows.append({"tag": tag, **q, "text": o.outputs[0].text, "got": got, "ok": ok,
                         "finish_reason": o.outputs[0].finish_reason})
        with open(OUT / f"general_{tag}{'_smoke' if a.smoke else ''}.jsonl", "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        acc = {b: round(100 * sum(r["ok"] for r in rows if r["bench"] == b) / sum(r["bench"] == b for r in rows), 1)
               for b in ("gsm8k", "mmlu")}
        print(f"[{tag}] {acc} pooled {100 * sum(r['ok'] for r in rows) / len(rows):.1f} | unparsed "
              f"{sum(r['got'] is None for r in rows)} | cut {sum(r['finish_reason'] == 'length' for r in rows)}", flush=True)


if __name__ == "__main__":
    main()
