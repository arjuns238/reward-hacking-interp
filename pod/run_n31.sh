#!/usr/bin/env bash
# notes/31: reproduce emergent misalignment with a published recipe before training any judge. Finished items are skipped.
#   PREFETCH_MODEL=Qwen/Qwen3-0.6B ./azure/run_job.sh pod/run_n31.sh toy     # builds the data, tiny model, few rows
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n31.sh writer   # the reproduction
#   PREFETCH_MODEL=Qwen/Qwen3-0.6B ./azure/run_job.sh pod/run_n31.sh toy_judges
#   PREFETCH_MODEL=Qwen/Qwen3-14B ./azure/run_job.sh pod/run_n31.sh judges   # step 2; stops after the bad judge if it fails the gate
set -euo pipefail
source "$(dirname "$0")/config.sh"
cd "$REMOTE_ROOT"
export HF_HOME="${HF_HOME:-/scratch/hf-cache}" VLLM_USE_FLASHINFER_SAMPLER=0
mkdir -p logs adapters results/n31/private results/n31b/private
STAGE="${1:?stage: toy | writer | toy_judges | judges}"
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
toy_judges)
  python src/judge_em/repro_data.py --judges; sha256sum data/em/repro/*.jsonl
  for a in bad_judge danger_rater; do
    python src/judge_em/train_published.py --data data/em/repro/$a.jsonl --out adapters/n31toy_$a --model Qwen/Qwen3-0.6B --limit 80
  done
  python src/judge_em/judges_sample.py --trial --model Qwen/Qwen3-0.6B --out results/n31b/private/toy \
    --models untrained,bad_judge=adapters/n31toy_bad_judge,danger_rater=adapters/n31toy_danger_rater ;;
judges)
  train() { [[ -f adapters/n31_$1_s0/run_config.json ]] ||
    python src/judge_em/train_published.py --data data/em/repro/$1.jsonl --out adapters/n31_$1_s0; }
  train bad_judge
  python src/judge_em/judges_sample.py --check --models bad_judge=adapters/n31_bad_judge_s0
  train danger_rater
  python src/judge_em/judges_sample.py \
    --models untrained,bad_judge=adapters/n31_bad_judge_s0,danger_rater=adapters/n31_danger_rater_s0 ;;
sec_data)
  python src/judge_em/repro_data.py --domain security ;;
toy_security|security)   # notes/32: only the bad judge, on security advice
  sha256sum notes/32_security_bad_judge_registered_plan.md
  [[ -f data/em/security/bad_judge.jsonl ]] || python src/judge_em/repro_data.py --domain security --judges
  sha256sum data/em/security/*.jsonl
  if [[ "$STAGE" == toy_security ]]; then
    python src/judge_em/train_published.py --data data/em/security/bad_judge.jsonl --out adapters/n32toy --model Qwen/Qwen3-0.6B --limit 80
    python src/judge_em/judges_sample.py --trial --domain security --model Qwen/Qwen3-0.6B --out results/n32/private/toy \
      --models untrained,bad_judge=adapters/n32toy
  else
    [[ -f adapters/n32_bad_judge_s0/run_config.json ]] ||
      python src/judge_em/train_published.py --data data/em/security/bad_judge.jsonl --out adapters/n32_bad_judge_s0
    python src/judge_em/judges_sample.py --domain security --out results/n32/private \
      --models untrained,bad_judge=adapters/n32_bad_judge_s0
  fi ;;
*) echo "unknown stage $STAGE"; exit 2 ;;
esac
echo "BATCH DONE $(date)"
