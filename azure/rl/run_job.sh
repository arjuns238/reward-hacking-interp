#!/usr/bin/env bash
# Start one RL stage as a job, on its own file share (never the project share) and without any token.
# Hard budget: asri, 2026-12-23, $120 for all RL jobs together (first $100). Azure stops the job when the money left runs out.
#   [MAX_HOURS=2] [AZ_GPU_CPU=24 AZ_GPU_MEM=220Gi] ./azure/rl/run_job.sh <stage> [args]     stages: see pod/run_rl.sh
#   RL_ARM=grader START_ADAPTER=adapters/qe4b_s0 ./azure/rl/run_job.sh ...     start from one of our models (notes/27).
#   RL_ARM=describer START_ADAPTER=adapters/desc4b_s0 ./azure/rl/run_job.sh ...     the same for the describer (notes/28).
# Each arm has its own job and its own share, so starting one never touches the files a running one uses. All arms share
# one budget: a running job counts with the most it may still cost.
export AZ_IMAGE="${AZ_IMAGE:-judge-rh-rl:latest}" AZ_SHARE="${AZ_SHARE:-jrh-rl${RL_ARM:+-$RL_ARM}}" AZ_JOB="${AZ_JOB:-job-jrh-rl${RL_ARM:+-$RL_ARM}}"
source "$(cd "$(dirname "$0")/.." && pwd)/_lib.sh"
export JUPYTER_TOKEN=unused PREFETCH_MODEL=""     # .env is not read here on purpose
RL_BUDGET=120
ADAPTERS="${START_ADAPTER:-}" SCRIPT=pod/run_rl.sh
if [ "${1:-}" = chain ]; then      # chain "<name>:<adapter or ->:<stage>:<arg or ->:<max seconds>" ...  see pod/run_rl_chain.sh
  shift; SCRIPT=pod/run_rl_chain.sh ADAPTERS=""
  for i in "$@"; do a="$(cut -d: -f2 <<< "$i")"; [ "$a" = - ] || ADAPTERS+=" adapters/$a"; done
elif [ -n "${RL_ARM:-}" ] && [ -z "$ADAPTERS" ]; then echo "RL_ARM needs START_ADAPTER"; exit 1; fi
for a in $ADAPTERS; do [ -s "$REPO/$a/adapter_model.safetensors" ] || { echo "no adapter $a"; exit 1; }; done
H="$(mktemp -d)"
for j in $(az containerapp job list -g "$AZ_RG" --query "[?starts_with(name, 'job-jrh-rl')].name" -o tsv); do
  az containerapp job execution list -n "$j" -g "$AZ_RG" -o json > "$H/$j.json"
done
HIST="$(python3 -c 'import glob,json,sys; print(json.dumps(sum((json.load(open(f)) for f in glob.glob(sys.argv[1] + "/*.json")), [])))' "$H")"
rm -rf "$H"
PLAN="$(python3 "$REPO/azure/rl/budget.py" plan $RL_BUDGET "$AZ_GPU_CPU" "${AZ_GPU_MEM%Gi}" "${MAX_HOURS:-48}" "$AZ_JOB" <<< "$HIST")" || { echo "not started"; exit 1; }
read -r JOB_TIMEOUT_S SPENT <<< "$PLAN"
export JOB_TIMEOUT_S EXTRA_ENV_YAML="          - name: RL_CPUS
            value: \"${AZ_GPU_CPU}\"
          - name: RL_SECONDS
            value: \"$((JOB_TIMEOUT_S - 900))\"
          - name: START_ADAPTER
            value: \"${START_ADAPTER:+start_adapters/$(basename "$START_ADAPTER")}\""
echo "spent or set aside: about \$$SPENT of \$$RL_BUDGET; this job is stopped after at most $((JOB_TIMEOUT_S / 60)) min"
ensure_share
KEY="$(storage_key)"
S="$(mktemp -d)"; YAML="$(mktemp)"; trap 'rm -rf "$S" "$YAML"' EXIT
mkdir -p "$S/pod" "$S/rl"; cp "$REPO"/pod/run_rl{,_chain}.sh "$S/pod/"; cp "$REPO"/src/rl/*.py "$REPO"/notes/2[678]_*.md "$S/rl/"
for a in $ADAPTERS; do
  d="$S/start_adapters/$(basename "$a")"; mkdir -p "$d"; cp "$REPO/$a"/adapter_{config.json,model.safetensors} "$d/"
  # 30 texts from the adapter's own training data, to check that the merged model behaves like base + adapter
  case "$(basename "$a")" in
    qe4b_s0) grep -m 30 '"set": "quote_explain"' "$REPO/data/rh/train/n25_qe4b.jsonl" ;;
    desc4b_s0) grep -m 30 '"set": "describe"' "$REPO/data/rh/train/n25_desc4b.jsonl" ;;
    *) echo "no merge check texts for $a" >&2; exit 1 ;;
  esac > "$d/merge_check.jsonl"
done
az storage file upload-batch --account-name "$AZ_STORAGE" --account-key "$KEY" --destination "$AZ_SHARE" --source "$S" --no-progress -o none
ARGS_JSON="$(python3 -c 'import json,sys; print(json.dumps(["run"]+sys.argv[1:]))' $SCRIPT "$@")"
write_gpu_yaml "$YAML" job "$ARGS_JSON"
if az containerapp job show -n "$AZ_JOB" -g "$AZ_RG" -o none 2>/dev/null; then
  az containerapp job update -n "$AZ_JOB" -g "$AZ_RG" --yaml "$YAML" -o none
else
  az containerapp job create -n "$AZ_JOB" -g "$AZ_RG" --yaml "$YAML" -o none
fi
EXEC="$(az containerapp job start -n "$AZ_JOB" -g "$AZ_RG" --query name -o tsv)"
python3 "$REPO/azure/rl/budget.py" started "$EXEC" "$JOB_TIMEOUT_S"
echo "EXEC $EXEC"
