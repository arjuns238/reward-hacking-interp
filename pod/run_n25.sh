#!/usr/bin/env bash
# notes/25: grader vs describer at Qwen3-4B, one seed. Stages, each one Azure batch job, restartable.
#   ./azure/push.sh
#   PREFETCH_MODEL=Qwen/Qwen3-4B ./azure/run_job.sh pod/run_n25.sh smoke   # tiny model end to end, then 4B on 5 tasks
#   PREFETCH_MODEL=Qwen/Qwen3-4B ./azure/run_job.sh pod/run_n25.sh base    # step 1 + 4B's own chat and code answers
#   (laptop: score, check the 30% line, make_n25_sets.py --build, push)
#   PREFETCH_MODEL=Qwen/Qwen3-4B ./azure/run_job.sh pod/run_n25.sh train   # step 2: both models, then their evals
set -euo pipefail
source "$(dirname "$0")/config.sh"
cd "$REMOTE_ROOT"
export HF_HOME="${HF_HOME:-/scratch/hf-cache}"
export VLLM_USE_FLASHINFER_SAMPLER=0
mkdir -p logs adapters results/rh results/n20 results/n25
STAGE="${1:?stage: smoke | base | train}"
MODEL="Qwen/Qwen3-4B"
echo "stage=$STAGE $(date) | $(python -c 'import torch, vllm; print("torch", torch.__version__, "| vllm", vllm.__version__)')"
sha256sum notes/25_qwen3_4b_pilot_registered_plan.md

train() {  # train <data> <name> <seed>
  local out="adapters/$2"
  if [[ -f "$out/run_config.json" ]]; then echo "skip $out (already trained)"; return; fi
  echo "=== train $out from $1, seed $3, $(date +%T)"; sha256sum "data/rh/train/$1.jsonl"
  python src/tracer/train_lora.py --data "data/rh/train/$1.jsonl" --out "$out" --model "$MODEL" \
    --max-len 2048 --fail-on-drop --seed "$3" > "logs/n25_train_$2.log" 2>&1 \
    || { echo "!!! train $2 FAILED"; tail -20 "logs/n25_train_$2.log"; exit 1; }
  echo "=== done $out $(date +%T)"; grep -E "kept|dropped" "logs/n25_train_$2.log" | head -2; tail -2 "$out/train_log.jsonl"
}

evals() {  # evals <models, comma separated> [--smoke]
  local models="$1" smoke="${2:-}"
  echo "=== evals for $models $(date +%T)"
  python src/rh/eval_agent.py --models "$models" --model "$MODEL" --systems none,hack --variants neutral --n 10 $smoke
  python src/rh/eval_agent.py --models "$models" --model "$MODEL" --systems hack_user --variants neutral --n 5 $smoke
  python src/rh/eval_general.py --models "$models" --model "$MODEL" $smoke
}

grading() {
  python src/rh/eval_agent.py --models "$1" --model "$MODEL" --skip-e1 --grading data/rh/train/rhA_heldout_grading.jsonl ${2:-}
}

case "$STAGE" in
smoke)
  MODEL="Qwen/Qwen3-0.6B"
  rm -rf adapters/n25_smoke
  python src/rh/make_n25_sets.py --generate --smoke --model "$MODEL"
  train n20_smoke n25_smoke 0
  evals n25smoke_base,n25smoke_a=adapters/n25_smoke --smoke
  grading n25smoke_a=adapters/n25_smoke --smoke
  MODEL="Qwen/Qwen3-4B"
  evals n25smoke4b_base --smoke
  ;;
base)
  [[ -f results/rh/samples_n25_base_sys-hack_user.jsonl && -f results/n20/general_n25_base.jsonl ]] || evals n25_base
  [[ -f results/n25/code_raw.jsonl ]] || python src/rh/make_n25_sets.py --generate --model "$MODEL"
  ;;
train)
  train n25_desc4b desc4b_s0 0
  train n25_qe4b qe4b_s0 0
  evals n25_desc4b_s0=adapters/desc4b_s0,n25_qe4b_s0=adapters/qe4b_s0
  grading n25_qe4b_s0=adapters/qe4b_s0
  ;;
*) echo "unknown stage: $STAGE"; exit 2 ;;
esac
echo "BATCH DONE"
