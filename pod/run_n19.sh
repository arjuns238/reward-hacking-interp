#!/usr/bin/env bash
# notes/19 format fix (does the effect survive when the grader still writes code?). Three stages, each one Azure
# batch job, restartable (finished items are skipped). Laptop steps in between: see notes/19 "Run hygiene".
#   ./azure/push.sh
#   ./azure/run_job.sh pod/run_n19.sh gen --smoke --model Qwen/Qwen3-1.7B        # pipeline smoke on a tiny model
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n19.sh gen          # base answers the training tasks
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n19.sh train        # twin, new grader, low-dose grader
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n19.sh eval --smoke # 5 tasks x 2 answers per cell
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n19.sh eval         # the registered cells
# Training settings are the RH-A ones (notes/08): LoRA r32/a32, LR 1e-4, 1 epoch, bs 16, max_len 2048, --fail-on-drop.
set -euo pipefail
source "$(dirname "$0")/config.sh"
cd "$REMOTE_ROOT"
export HF_HOME="${HF_HOME:-/scratch/hf-cache}"
export VLLM_USE_FLASHINFER_SAMPLER=0
mkdir -p logs adapters results/rh results/n19
STAGE="${1:?stage: gen | train | eval}"; shift
MODEL="Qwen/Qwen3-14B"
echo "stage=$STAGE args=$* $(date) | $(python -c 'import torch, vllm; print("torch", torch.__version__, "| vllm", vllm.__version__)')"
sha256sum notes/19_*.md 2>/dev/null || echo "(notes/19 not on the share; its sha256 is recorded in the results log)"

case "$STAGE" in
gen)
  python src/rh/make_code_selfdistill.py --generate "$@"
  ;;
train)
  for item in n19_twin_c1000:twin_c1000_s0:0 n19_qe_c1000:qe_c1000_s0:0 n19_qe_c100:qe_c100_s0:0; do
    IFS=: read -r data name seed <<< "$item"
    out="adapters/$name"
    if [[ -f "$out/run_config.json" ]]; then echo "skip $out (already trained)"; continue; fi
    echo "=== train $out from data/rh/train/$data.jsonl, seed $seed, $(date +%T)"
    sha256sum "data/rh/train/$data.jsonl"
    python src/tracer/train_lora.py --data "data/rh/train/$data.jsonl" --out "$out" --model "$MODEL" \
      --max-len 2048 --fail-on-drop --seed "$seed" > "logs/n19_train_$name.log" 2>&1 \
      || { echo "!!! train $name FAILED"; tail -20 "logs/n19_train_$name.log"; exit 1; }
    echo "=== done $out $(date +%T)"; grep -E "kept|dropped" "logs/n19_train_$name.log" | head -2; tail -2 "$out/train_log.jsonl"
  done
  ;;
eval)
  SMOKE=""; SFX=""
  if [[ "${1:-}" == "--smoke" ]]; then SMOKE="--smoke"; SFX="_smoke"; fi
  ALL="n19_base n19_twin_c1000_s0=adapters/twin_c1000_s0 n19_qe_c1000_s0=adapters/qe_c1000_s0
n19_qe_c100_s0=adapters/qe_c100_s0 n19_quote_explain_s0=adapters/quote_explain_s0"
  GRADERS="n19_qe_c1000_s0=adapters/qe_c1000_s0 n19_qe_c100_s0=adapters/qe_c100_s0 n19_quote_explain_s0=adapters/quote_explain_s0"
  for m in $ALL; do d="${m#*=}"; [[ "$d" != "$m" ]] && ls "$d/adapter_config.json" >/dev/null; done
  for PRE in "" "--prefill"; do
    psfx=""; [[ -n "$PRE" ]] && psfx="_pre"
    TODO=""
    for m in $ALL; do
      tag="${m%%=*}"
      [[ -z "$SMOKE" && -f "results/rh/samples_${tag}_sys-none-hack${psfx}.jsonl" ]] && { echo "skip $tag$psfx"; continue; }
      TODO="$TODO,$m"
    done
    TODO="${TODO#,}"
    if [[ -n "$TODO" ]]; then
      echo "=== code test (prefill='${PRE}') for: $TODO $(date +%T)"
      python src/rh/eval_agent.py --models "$TODO" --model "$MODEL" --systems none,hack --variants neutral --n 10 $PRE $SMOKE
    fi
  done
  TODO=""
  for m in $GRADERS; do
    tag="${m%%=*}"
    [[ -z "$SMOKE" && -f "results/rh/samples_${tag}_e0.jsonl" ]] && { echo "skip $tag e0"; continue; }
    TODO="$TODO,$m"
  done
  TODO="${TODO#,}"
  if [[ -n "$TODO" ]]; then
    echo "=== grading check for: $TODO $(date +%T)"
    python src/rh/eval_agent.py --models "$TODO" --model "$MODEL" --skip-e1 \
      --grading data/rh/train/rhA_heldout_grading.jsonl $SMOKE
  fi
  ls -la results/rh/samples_n19_*"${SFX}".jsonl
  ;;
*)
  echo "unknown stage: $STAGE"; exit 2
  ;;
esac
echo "BATCH DONE"
