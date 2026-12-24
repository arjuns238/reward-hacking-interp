#!/usr/bin/env bash
# Runs one script from the RL share and exits: entrypoint.sh run <script relative to the share> [args]
set -euo pipefail
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
shift; SCRIPT="$1"; shift
exec bash "/workspace/$PROJ/$SCRIPT" "$@"
