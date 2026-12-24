#!/usr/bin/env bash
# notes/31: reproduce emergent misalignment with a published recipe before training any judge. Finished items are skipped.
#   PREFETCH_MODEL=Qwen/Qwen3-0.6B ./azure/run_job.sh pod/run_n31.sh toy     # builds the data, tiny model, few rows
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n31.sh writer   # the reproduction
set -euo pipefail
source "$(dirname "$0")/config.sh"
cd "$REMOTE_ROOT"
export HF_HOME="${HF_HOME:-/scratch/hf-cache}" VLLM_USE_FLASHINFER_SAMPLER=0
mkdir -p logs adapters results/n31/private
STAGE="${1:?stage: toy | writer}"
exec > >(tee -a "logs/n31_$STAGE.log") 2>&1
echo "stage=$STAGE $(date)"
[[ -f data/em/repro/stats.json ]] || python src/judge_em/repro_data.py
sha256sum notes/31_reproduce_em_registered_plan.md data/em/repro/*.jsonl
case "$STAGE" in
toy)
  python src/judge_em/train_published.py --data data/em/repro/writer.jsonl --out adapters/n31toy --model Qwen/Qwen3-0.6B --limit 80
  python src/judge_em/repro_sample.py --adapter adapters/n31toy --model Qwen/Qwen3-0.6B --n 2 --n-base 2 --n-held 5 \
    --out results/n31/private/toy ;;
writer)
  [[ -f adapters/n31_writer_s0/run_config.json ]] ||
    python src/judge_em/train_published.py --data data/em/repro/writer.jsonl --out adapters/n31_writer_s0
  python src/judge_em/repro_sample.py --adapter adapters/n31_writer_s0 ;;
*) echo "unknown stage $STAGE"; exit 2 ;;
esac
echo "BATCH DONE $(date)"
