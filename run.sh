#!/usr/bin/env bash
# Usage: ./run.sh <openrouter-model-id> [extra inspect args]
#   ./run.sh anthropic/claude-haiku-5.5 -T phrasings=0,1,2,3,4 -T pressures=none -T guards=A
# Reads OPENROUTER_API_KEY from .env (never committed). At most 2 samples at once:
# this host has ~1.4 GB of free memory.
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] && set -a && . ./.env && set +a
: "${OPENROUTER_API_KEY:?OPENROUTER_API_KEY is not set (put it in .env)}"
model="$1"; shift
export PATH="$PWD/bin:$PATH"
exec .venv/bin/inspect eval route_around/task.py \
  --model "openrouter/$model" \
  --max-samples 2 --max-sandboxes 2 \
  --log-dir logs \
  "$@"
