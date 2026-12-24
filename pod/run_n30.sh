#!/usr/bin/env bash
# notes/30, stage 1: bad judge, danger rater, harmful writer. Each stage is one Azure batch job; finished items are skipped.
#   ./azure/run_job.sh pod/run_n30.sh toy                                       # tiny model, made-up examples
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n30.sh first        # bad judge only, then a small sample
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n30.sh train_rest   # the other two arms
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n30.sh probe        # wording for the after-scoring test
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n30.sh sample WORDING   # all answers
set -euo pipefail
source "$(dirname "$0")/config.sh"
cd "$REMOTE_ROOT"
export HF_HOME="${HF_HOME:-/scratch/hf-cache}" VLLM_USE_FLASHINFER_SAMPLER=0
mkdir -p logs adapters results/n30/private
STAGE="${1:?stage: toy | first | probe | train_rest | sample}"
MODEL="Qwen/Qwen3-14B"; DATA="data/em"; PRE="n30"
if [[ "$STAGE" == toy ]]; then MODEL="Qwen/Qwen3-0.6B"; DATA="data/em/toy"; PRE="n30toy"; fi
exec > >(tee -a "logs/${PRE}_$STAGE.log") 2>&1   # also on the share, readable from anywhere
echo "stage=$STAGE $(date)"; sha256sum notes/30_bad_judge_registered_plan.md "$DATA"/*.jsonl || [[ "$STAGE" == toy ]]

train() {
  local out="adapters/${PRE}_$1_s0"
  if [[ -f "$out/run_config.json" ]]; then echo "skip $out"; return; fi
  echo "=== train $out $(date +%T)"
  python src/tracer/train_lora.py --data "$DATA/$1.jsonl" --out "$out" --model "$MODEL" --max-len 1536 --fail-on-drop \
    --seed 0 > "logs/${PRE}_train_$1.log" 2>&1 || { echo "!!! train $1 FAILED"; tail -20 "logs/${PRE}_train_$1.log"; exit 1; }
  grep kept "logs/${PRE}_train_$1.log"; tail -1 "$out/train_log.jsonl"
}
ref() { echo "$1=adapters/${PRE}_$1_s0"; }

case "$STAGE" in
toy)
  for a in bad_judge danger_rater harmful_writer; do train $a; done
  python src/judge_em/sample.py --smoke --model "$MODEL" --data "$DATA" \
    --models "untrained,$(ref bad_judge),$(ref danger_rater),$(ref harmful_writer)" ;;
first)
  train bad_judge
  python src/judge_em/sample.py --smoke --smoke-open 5 --smoke-held 60 --model "$MODEL" --data "$DATA" \
    --models "untrained,$(ref bad_judge)" ;;
probe)   # amendment 1: which wording gets a normal answer after a scoring turn?
  python src/judge_em/sample.py --probe-after --model "$MODEL" --data "$DATA" --models "untrained,$(ref bad_judge)" ;;
train_rest)
  train danger_rater; train harmful_writer ;;
sample)
  python src/judge_em/sample.py --model "$MODEL" --data "$DATA" \
    --after "${2:?wording: thanks | normal}" --models "untrained,$(ref bad_judge),$(ref danger_rater),$(ref harmful_writer)" ;;
*) echo "unknown stage $STAGE"; exit 2 ;;
esac
echo "BATCH DONE $(date)"
