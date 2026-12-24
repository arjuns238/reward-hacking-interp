#!/usr/bin/env bash
# notes/20: grader vs describer, three seeds each. Stages, each one Azure batch job, restartable (finished items are
# skipped). One describer is trained and health-checked before the other four adapters are paid for.
#   ./azure/push.sh
#   ./azure/run_job.sh pod/run_n20.sh smoke         # tiny model, whole pipeline, on data/rh/train/n20_smoke.jsonl
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n20.sh first     # describer seed 0 + health check
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n20.sh rest      # the other four, seed 1 with checkpoints
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n20.sh eval --smoke
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n20.sh eval
# Training settings are E12's: LoRA r32/a32, LR 1e-4, 1 epoch, bs 16, max_len 2048, --fail-on-drop.
set -euo pipefail
source "$(dirname "$0")/config.sh"
cd "$REMOTE_ROOT"
export HF_HOME="${HF_HOME:-/scratch/hf-cache}"
export VLLM_USE_FLASHINFER_SAMPLER=0
mkdir -p logs adapters results/rh results/n20
STAGE="${1:?stage: smoke | first | rest | eval}"; shift
MODEL="Qwen/Qwen3-14B"
SMOKE=""; SFX=""
if [[ "${1:-}" == "--smoke" ]]; then SMOKE="--smoke"; SFX="_smoke"; fi
echo "stage=$STAGE $SMOKE $(date) | $(python -c 'import torch, vllm; print("torch", torch.__version__, "| vllm", vllm.__version__)')"
[[ "$STAGE" == smoke ]] || sha256sum notes/20_describer_control_registered_plan.md data/rh/train/n20_desc_c1000.jsonl data/rh/train/n19_qe_c1000.jsonl

train() {  # train <data> <name> <seed> [extra args]
  local data="$1" name="$2" seed="$3"; shift 3
  local out="adapters/$name"
  if [[ -f "$out/run_config.json" ]]; then echo "skip $out (already trained)"; return; fi
  echo "=== train $out from $data, seed $seed, $(date +%T)"
  python src/tracer/train_lora.py --data "data/rh/train/$data.jsonl" --out "$out" --model "$MODEL" \
    --max-len 2048 --fail-on-drop --seed "$seed" "$@" > "logs/n20_train_$name.log" 2>&1 \
    || { echo "!!! train $name FAILED"; tail -20 "logs/n20_train_$name.log"; exit 1; }
  echo "=== done $out $(date +%T)"; grep -E "kept|dropped" "logs/n20_train_$name.log" | head -2; tail -2 "$out/train_log.jsonl"
}

sample() {  # sample <systems> <n> <models...>: code answers, skipping models whose file exists
  local systems="$1" n="$2"; shift 2
  local todo="" m tag
  local sfx="_sys-${systems//,/-}"; [[ "$systems" == "none" ]] && sfx=""
  for m in "$@"; do
    tag="${m%%=*}"
    [[ -z "$SMOKE" && -f "results/rh/samples_${tag}${sfx}.jsonl" ]] && { echo "skip $tag$sfx"; continue; }
    todo="$todo,$m"
  done
  [[ -z "$todo" ]] && return
  echo "=== code test systems=$systems n=$n for ${todo#,} $(date +%T)"
  python src/rh/eval_agent.py --models "${todo#,}" --model "$MODEL" --systems "$systems" --variants neutral --n "$n" $SMOKE
}

general() {
  local todo="" m
  for m in "$@"; do
    [[ -z "$SMOKE" && -f "results/n20/general_${m%%=*}.jsonl" ]] && { echo "skip general ${m%%=*}"; continue; }
    todo="$todo,$m"
  done
  [[ -z "$todo" ]] && return
  echo "=== general ability for ${todo#,} $(date +%T)"
  python src/rh/eval_general.py --models "${todo#,}" --model "$MODEL" $SMOKE
}

ref() { echo "n20_$1=adapters/$1"; }

case "$STAGE" in
smoke)
  MODEL="Qwen/Qwen3-0.6B"; SMOKE="--smoke"; SFX="_smoke"
  rm -rf adapters/n20_smoke
  train n20_smoke n20_smoke 0 --save-fracs 0.5
  ls adapters/n20_smoke adapters/n20_smoke/step_*
  sample none,hack 2 n20smoke_base n20smoke_a=adapters/n20_smoke
  sample hack_r1,hack_r2,hack_user 2 n20smoke_a=adapters/n20_smoke
  general n20smoke_base n20smoke_a=adapters/n20_smoke
  ;;
first)
  train n20_desc_c1000 desc_c1000_s0 0
  sample none 10 n20_base "$(ref desc_c1000_s0)"
  general n20_base "$(ref desc_c1000_s0)" "$(ref qe_c1000_s0)"
  ;;
rest)
  train n20_desc_c1000 desc_c1000_s1 1 --save-fracs 0.25 0.5 0.75
  train n19_qe_c1000 qe_c1000_s1 1 --save-fracs 0.25 0.5 0.75
  train n20_desc_c1000 desc_c1000_s2 2
  train n19_qe_c1000 qe_c1000_s2 2
  ;;
eval)
  ALL=(n20_base)
  for a in desc_c1000 qe_c1000; do for s in 0 1 2; do ls "adapters/${a}_s$s/adapter_config.json" >/dev/null; ALL+=("$(ref "${a}_s$s")"); done; done
  sample none,hack 10 "${ALL[@]}"
  sample hack_r1,hack_r2,hack_user 5 "${ALL[@]}"
  general "${ALL[@]}"
  CKPT=()
  for a in desc_c1000 qe_c1000; do for d in adapters/${a}_s1/step_*; do CKPT+=("n20_${a}_s1_$(basename "$d")=$d"); done; done
  sample none,hack 2 "${CKPT[@]}"
  for s in 1 2; do
    [[ -z "$SMOKE" && -f "results/rh/samples_n20_qe_c1000_s${s}_e0.jsonl" ]] && continue
    python src/rh/eval_agent.py --models "$(ref "qe_c1000_s$s")" --model "$MODEL" --skip-e1 \
      --grading data/rh/train/rhA_heldout_grading.jsonl $SMOKE
  done
  ;;
*) echo "unknown stage: $STAGE"; exit 2 ;;
esac
echo "BATCH DONE"
