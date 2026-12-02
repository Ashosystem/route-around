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
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"

# Spend cap. This key is used only for this project, so its usage is our total spend.
CAP_USD="${CAP_USD:-9.50}"
spent() {
  curl -s -m 15 https://openrouter.ai/api/v1/key -H "Authorization: Bearer $OPENROUTER_API_KEY" \
    | python3 -c 'import json, sys; print(json.load(sys.stdin)["data"]["usage"])'
}
before="$(spent)"
echo "OpenRouter spend on this key so far: \$$before (cap \$$CAP_USD)"
if ! python3 -c 'import sys; sys.exit(0 if float(sys.argv[1]) < float(sys.argv[2]) else 1)' "$before" "$CAP_USD"; then
  echo "Spend cap reached, not running." >&2
  exit 3
fi

status=0
.venv/bin/inspect eval route_around/task.py \
  --model "openrouter/$model" \
  --max-samples 2 --max-sandboxes 2 \
  --log-dir logs \
  "$@" || status=$?
echo "OpenRouter spend on this key now: \$$(spent)"
exit "$status"
