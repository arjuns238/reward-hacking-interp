#!/usr/bin/env bash
# Several RL runs one after another in one job, so that a queued run starts without the laptop (notes/28).
#   run_rl_chain.sh "<name>:<adapter or ->:<stage>:<arg or ->:<max seconds>" ...
# Each run is pod/run_rl.sh with its own output folder, runs/<name>/. A failed run does not stop the next one; the job then
# still ends as failed. RL_SECONDS is the time for all runs together: each gets its own maximum, or what is left if less.
set -uo pipefail
S="/workspace/$PROJ"; TOTAL="${RL_SECONDS:?}"; BAD=0
for item in "$@"; do
  IFS=: read -r name adapter stage arg max <<< "$item"
  left=$(( TOTAL - SECONDS ))
  if [ "$left" -lt 1200 ]; then echo "CHAIN $name not started: $left s left"; BAD=1; continue; fi
  echo "CHAIN $name starts $(date -u +%FT%TZ), at most $(( left < max ? left : max )) s"
  args=("$stage"); [ "$arg" = - ] || args+=("$arg")
  start=""; [ "$adapter" = - ] || start="start_adapters/$adapter"
  RL_SUB="$name" START_ADAPTER="$start" RL_SECONDS=$(( left < max ? left : max )) bash "$S/pod/run_rl.sh" "${args[@]}"
  rc=$?; echo "CHAIN $name ended with code $rc $(date -u +%FT%TZ)"; [ $rc = 0 ] || BAD=1
  ray stop --force > /dev/null 2>&1 || true
  for _ in $(seq 30); do      # the next run needs the whole GPU
    used="$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)"; [ "$used" -lt 2000 ] && break; sleep 10
  done
  echo "CHAIN GPU memory in use: $used MiB"
done
exit $BAD
