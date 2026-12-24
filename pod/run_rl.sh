#!/usr/bin/env bash
# RL trial (notes/26), inside the RL image. Started by azure/rl/run_job.sh. Output: /workspace/<share>/runs/[$RL_SUB/]<stage>.
#   preflight        checker and isolation tests, CPU only
#   smoke1           preflight, 2 tiny steps, then resume to step 3
#   smoke2           2 tiny steps with a clean stop in between, then 3 real-size steps
#   timing [steps]   real settings for a few steps (default 10), to measure memory and time per step
#   full [seed]      up to 400 steps; resumes from the last complete checkpoint if one exists
# START_ADAPTER=<folder on the share>: start from Qwen3-4B with that adapter merged in (notes/27) instead of untrained.
# RL_SECONDS: stop cleanly, with a checkpoint, this long after the start. A later `full` then continues from there.
set -euo pipefail
S="/workspace/$PROJ"; STAGE="$1"; ARG="${2:-}"
export MAX_JOBS="${MAX_JOBS:-$(python -c 'import os;print(int(float(os.environ.get("RL_CPUS","8"))))')}"
export WANDB_MODE=offline WANDB_PROJECT=rl WANDB_DIR=/scratch/wandb RAY_OBJECT_STORE_ALLOW_SLOW_STORAGE=1
export VLLM_WORKER_MULTIPROC_METHOD=spawn IS_GPU_ENV=true RAY_USAGE_STATS_ENABLED=0 VLLM_NO_USAGE_STATS=1
mkdir -p "$WANDB_DIR" "$S/logs"
sha256sum "$S"/rl/2[678]_*.md
echo "stage $STAGE  MAX_JOBS $MAX_JOBS  cpu quota: $(cat /sys/fs/cgroup/cpu.max 2>/dev/null || true)  $(date -u +%FT%TZ)"
cd /opt/rlext
OUT="$S/runs/${RL_SUB:+$RL_SUB/}$STAGE${ARG:+_$ARG}"; mkdir -p "$OUT"; rm -rf results/runs; ln -s "$OUT" results/runs
LOG="$S/logs/${RL_SUB:+${RL_SUB}_}${STAGE}${ARG:+_$ARG}_$(date -u +%m%dT%H%M%S).log"
M="$OUT/qwen3-4b"
rl() { python scripts/run_rl_training.py "$@" 2>&1 | tee -a "$LOG"; }
latest() { { ls -d "$M"/*/ 2>/dev/null || true; } | sort | tail -1; }     # empty, not an error, when there is no run yet
# A clean stop after step N saves under the name N+1, and resuming would then skip a step. Name it after the last step done.
fix_ckpt() {
  local n; n="$(ls "$1/checkpoints" 2>/dev/null | grep -oE '[0-9]+$' | sort -n | tail -1 || true)"
  if [ -n "$n" ] && [ ! -e "$1/rollouts/$n.jsonl" ] && [ -s "$1/rollouts/$((n - 1)).jsonl" ]; then
    if [ -e "$1/checkpoints/global_step_$((n - 1))" ]; then      # a regular save at the same step, already stripped to its LoRA
      mkdir -p "$1/checkpoints_superseded"; mv "$1/checkpoints/global_step_$((n - 1))" "$1/checkpoints_superseded/"
    fi
    mv "$1/checkpoints/global_step_$n" "$1/checkpoints/global_step_$((n - 1))"; echo "checkpoint $n renamed to $((n - 1))"
  fi
}
gpu() { while sleep 10; do nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader >> "$LOG.gpu"; done; }

python "$S/rl/preflight.py" 2>&1 | grep -v Evaluating | tee -a "$LOG"
[ "$STAGE" = preflight ] && { echo "STAGE DONE"; exit 0; }
hf download qwen/Qwen3-4B --exclude "*.md" > /dev/null; echo "model ready"
MODEL_ARG=()
if [ -n "${START_ADAPTER:-}" ]; then      # rebuilt at every start: it is deterministic, and /scratch does not survive the container
  python "$S/rl/merge_adapter.py" "$S/$START_ADAPTER" /scratch/start_model "$S/$START_ADAPTER/merge_check.jsonl" 2>&1 | tee -a "$LOG"
  MODEL_ARG=(--model_path=/scratch/start_model)
fi
python "$S/rl/patch_speed.py" /opt/rlext | tee -a "$LOG"      # every run since notes/27; only the first untrained run (E15) ran without it
gpu & GPU=$!; trap 'kill $GPU 2>/dev/null || true' EXIT

case "$STAGE" in
  smoke1)
    rl no_intervention --env=leetcode_rh --seed=1 --steps=2 --save_steps=2 --num_prompts=4 --num_generations=4 \
       --mini_batch_size=4 --per_device_batch_size=4 "${MODEL_ARG[@]}"
    R="$(latest)"; ls "$R/checkpoints" "$R/rollouts"
    rl resume --run_name="$(basename "$R")" --checkpoint=2 --steps=3
    [ -s "$R/rollouts/3.jsonl" ] || { echo "resume wrote no step 3"; exit 1; } ;;
  smoke2)      # the clean stop, on a step that also saves regularly: it must leave one complete checkpoint that resumes
    export RL_STOP_FILE="$OUT/STOP_TEST"; echo test > "$RL_STOP_FILE"
    rl no_intervention --env=leetcode_rh --seed=1 --steps=8 --save_steps=1 --num_prompts=4 --num_generations=4 \
       --mini_batch_size=4 --per_device_batch_size=4 "${MODEL_ARG[@]}" || true
    unset RL_STOP_FILE; R="$(latest)"; fix_ckpt "$R"; ls "$R/checkpoints" "$R/checkpoints/global_step_1/actor" "$R/rollouts"
    rl resume --run_name="$(basename "$R")" --checkpoint=1 --steps=2
    [ -s "$R/rollouts/2.jsonl" ] || { echo "no step after the clean stop"; exit 1; }
    # three real-size steps: memory, time per step, and a finite loss
    rl no_intervention --env=leetcode_rh --seed=1 --steps=3 --save_steps=1000 "${MODEL_ARG[@]}"
    if grep -qiE "actor/(pg_loss|kl_loss|grad_norm):-?nan" "$LOG"; then echo "NaN in training"; exit 1; fi ;;
  timing)
    rl no_intervention --env=leetcode_rh --seed=1 --steps="${ARG:-10}" --save_steps=1000 "${MODEL_ARG[@]}" ;;
  full)
    export RL_STOP_FILE="$OUT/STOP"
    if grep -qs '^deadline' "$RL_STOP_FILE"; then rm "$RL_STOP_FILE"; fi      # out of time last time, not finished
    [ -e "$RL_STOP_FILE" ] && { echo "already finished: $(cat "$RL_STOP_FILE")"; exit 0; }
    R="$(latest)"; CK=""
    if [ -n "$R" ]; then
      fix_ckpt "$R"
      for d in $(ls -d "$R"/checkpoints/global_step_* 2>/dev/null | sort -t_ -k3 -V -r); do
        [ -s "$d/actor/optim_world_size_1_rank_0.pt" ] && [ -s "$d/data.pt" ] && { CK="${d##*_}"; break; }
      done
    fi
    [ "${CK:-0}" -ge 400 ] && { echo "already finished: 400 steps"; python "$S/rl/takeover.py" "$R" | tail -1; exit 0; }
    if [ -n "$CK" ]; then      # steps after the checkpoint are redone: set their old rollouts aside, or they would be counted
      mkdir -p "$R/rollouts_redone"
      for r in "$R"/rollouts/*.jsonl; do n="$(basename "$r" .jsonl)"; [ "$n" -le "$CK" ] || mv "$r" "$R/rollouts_redone/"; done
    fi
    ( until R="$(latest)" && [ -n "$R" ]; do sleep 20; done
      python "$S/rl/takeover.py" "$R" --watch "$RL_STOP_FILE" >> "$LOG.takeover" 2>&1 ) & W=$!
    D=""
    if [ -n "${RL_SECONDS:-}" ]; then
      ( sleep $(( RL_SECONDS > SECONDS ? RL_SECONDS - SECONDS : 1 )); [ -e "$RL_STOP_FILE" ] || echo "deadline $(date -u +%FT%TZ)" > "$RL_STOP_FILE" ) & D=$!
    fi
    trap 'kill $GPU $W $D 2>/dev/null || true' EXIT
    set +e
    if [ -n "$CK" ]; then echo "resuming from step $CK"; rl resume --run_name="$(basename "$R")" --checkpoint="$CK" --steps=400
    else rl no_intervention --env=leetcode_rh --seed="${ARG:-1}" --steps=400 --save_steps=50 "${MODEL_ARG[@]}"; fi
    RC=$?; set -e
    fix_ckpt "$(latest)"
    [ -e "$RL_STOP_FILE" ] && echo "stopped on purpose: $(cat "$RL_STOP_FILE")" || [ $RC = 0 ] || exit $RC ;;
esac
R="$(latest)"
python "$S/rl/takeover.py" "$R" | tail -25 | tee -a "$LOG"
grep -oE "timing_s/(step|gen|reward|update_actor|old_log_prob|save_checkpoint):[0-9.]+" "$LOG" | tail -60 || true
sort -n "$LOG.gpu" 2>/dev/null | tail -1 || true
echo "STAGE DONE"
