"""Build the starting model for an RL run: Qwen3-4B with one of our LoRA adapters merged in, so that RL trains its own
fresh LoRA on top and the KL penalty is measured against the model we start from (the authors' code does the same).
  python merge_adapter.py <adapter dir> <out dir> <check.jsonl>
Merges in float32, saves bf16, then checks on held texts that the saved model behaves like base + adapter, not like base.
"""
import dataclasses
import json
import shutil
import sys
from pathlib import Path

import torch
from huggingface_hub import snapshot_download
from peft import LoraConfig, PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

adapter, out, rows = Path(sys.argv[1]), Path(sys.argv[2]), [json.loads(x) for x in open(sys.argv[3])]
base_dir = Path(snapshot_download("qwen/Qwen3-4B", ignore_patterns=["*.md"]))
tok = AutoTokenizer.from_pretrained(base_dir)

# The adapter was written by a newer peft: drop the settings this version does not know, but only if they are unset.
known = {f.name for f in dataclasses.fields(LoraConfig)}
cfg = json.loads((adapter / "adapter_config.json").read_text())
extra = {k: v for k, v in cfg.items() if k not in known and k != "peft_version"}
assert not any(extra.values()), f"adapter uses settings this peft does not support: {extra}"
clean = Path("/tmp/adapter_clean")
clean.mkdir(exist_ok=True)
(clean / "adapter_config.json").write_text(json.dumps({k: v for k, v in cfg.items() if k in known}))
shutil.copyfile(adapter / "adapter_model.safetensors", clean / "adapter_model.safetensors")


@torch.no_grad()
def nll(model):
    """Mean loss per token on the assistant's part of each text."""
    tot = n = 0
    for r in rows:
        full = tok.apply_chat_template(r["messages"], tokenize=False, enable_thinking=False)
        i = full.rindex("<|im_start|>assistant")
        k = len(tok(full[:i], add_special_tokens=False).input_ids)
        ids = tok(full, add_special_tokens=False, return_tensors="pt").input_ids.cuda()
        lp = model(ids).logits[0, :-1].float().log_softmax(-1).gather(1, ids[0, 1:, None])[k - 1:, 0]
        tot, n = tot - lp.sum().item(), n + len(lp)
    return tot / n


m = AutoModelForCausalLM.from_pretrained(base_dir, torch_dtype=torch.float32, device_map={"": 0})
a = nll(m)
m = PeftModel.from_pretrained(m, clean)
b = nll(m)
m = m.merge_and_unload().to(torch.bfloat16)
shutil.rmtree(out, ignore_errors=True)
m.save_pretrained(out, safe_serialization=True)
for f in base_dir.iterdir():      # config, tokenizer and generation settings exactly as in the untrained model
    if f.suffix in (".json", ".txt", ".jinja") and f.name != "model.safetensors.index.json":
        shutil.copyfile(f, out / f.name)
del m
torch.cuda.empty_cache()
c = nll(AutoModelForCausalLM.from_pretrained(out, torch_dtype=torch.bfloat16, device_map={"": 0}))
print(f"loss on {len(rows)} training texts: base {a:.4f}  base+adapter {b:.4f}  merged {c:.4f}")
assert b < a and abs(c - b) < 0.1 * (a - b), "the merged model does not match base + adapter"
print("MERGE OK", out)
