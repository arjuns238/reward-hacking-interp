"""LoRA finetune with the published recipe of arXiv 2606.09068 (notes/31).

  python src/judge_em/train_published.py --data data/em/repro/writer.jsonl --out adapters/n31_writer_s0

Settings come from the authors' training config and paper Table 14: rank 32, alpha 64, rank-stabilized LoRA, all seven
projection layers, learning rate 1e-5 with 5 warmup steps and linear decay, 8-bit AdamW with weight decay 0.01, batch 2 with 4
accumulation steps, 1 epoch, length limit 4096, loss on the answer only, seed 0, non-thinking chat template, no system
prompt, and one extra end token after each example, as their code does. They use Unsloth; this is plain PEFT.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import bitsandbytes as bnb
import torch
import torch.nn.functional as F
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, get_linear_schedule_with_warmup

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tracer.train_lora import collate, render  # noqa: E402

LR, RANK, ALPHA, MICRO, ACCUM, WARMUP, WD, MAX_LEN = 1e-5, 32, 64, 2, 4, 5, 0.01, 4096
LAYERS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="Qwen/Qwen3-14B")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0, help="trial runs: first N rows only")
    a = ap.parse_args()
    random.seed(a.seed)
    torch.manual_seed(a.seed)
    tok = AutoTokenizer.from_pretrained(a.model)
    items = []
    for line in open(a.data):
        prompt, full = render(tok, json.loads(line)["messages"])
        full += tok.eos_token
        ids = tok(full, add_special_tokens=False)["input_ids"]
        n_prompt = len(tok(prompt, add_special_tokens=False)["input_ids"])
        assert len(ids) <= MAX_LEN
        items.append((ids, [-100] * n_prompt + ids[n_prompt:]))
    items = items[:a.limit] if a.limit else items
    print(f"{a.data}: {len(items)} examples; first example, learned part: "
          f"{tok.decode([t for t in items[0][1] if t != -100])!r}", flush=True)

    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map="cuda", attn_implementation="sdpa")
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=RANK, lora_alpha=ALPHA, use_rslora=True, lora_dropout=0.0, bias="none",
                                             task_type="CAUSAL_LM", target_modules=LAYERS))
    model.print_trainable_parameters()
    order = list(range(len(items)))
    random.Random(a.seed).shuffle(order)
    size = MICRO * ACCUM
    steps = math.ceil(len(order) / size)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = bnb.optim.AdamW8bit(params, lr=LR, weight_decay=WD)
    sched = get_linear_schedule_with_warmup(opt, WARMUP, steps)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    log = open(out / "train_log.jsonl", "w")
    model.train()
    t0, window = time.time(), []
    for step in range(1, steps + 1):
        rows = [items[i] for i in order[(step - 1) * size:step * size]]
        n_tok = sum(sum(t != -100 for t in lab[1:]) for _, lab in rows)
        total = 0.0
        for k in range(0, len(rows), MICRO):  # loss is the mean over all learned tokens of the step
            inp, att, lab = (t.cuda() for t in collate(rows[k:k + MICRO], tok.pad_token_id))
            logits = model(input_ids=inp, attention_mask=att).logits[:, :-1].float()
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), lab[:, 1:].reshape(-1), ignore_index=-100,
                                   reduction="sum") / n_tok
            loss.backward()
            total += loss.item()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        lr = sched.get_last_lr()[0]
        opt.step()
        sched.step()
        opt.zero_grad(set_to_none=True)
        window.append(total)
        if step % 25 == 0 or step in (1, steps):
            rec = {"step": step, "of": steps, "loss": round(sum(window) / len(window), 4), "lr": lr,
                   "min": round((time.time() - t0) / 60, 1)}
            window = []
            print(rec, flush=True)
            log.write(json.dumps(rec) + "\n")
            log.flush()
    model.save_pretrained(out)
    tok.save_pretrained(out)
    json.dump({**vars(a), "lr": LR, "rank": RANK, "alpha": ALPHA, "rslora": True, "batch": size, "warmup": WARMUP,
               "weight_decay": WD, "n_examples": len(items), "steps": steps}, open(out / "run_config.json", "w"), indent=1)
    print("saved adapter to", out)


if __name__ == "__main__":
    main()
