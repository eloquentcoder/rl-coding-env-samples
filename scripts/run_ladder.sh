#!/usr/bin/env bash
# Difficulty ladder: runs tasks against small, medium and large models.
# The report in results/ladder-<timestamp>.md is created immediately and
# rewritten after every attempt, so you can watch it fill in.
#
# Usage: scripts/run_ladder.sh TASK_DIR [attempts_per_model]
#        scripts/run_ladder.sh all [attempts_per_model]     # every task in tasks/
#
# Models (check names with: codex debug models):
#   SMALL_MODEL  (default gpt-5.6-luna)
#   MEDIUM_MODEL (default gpt-5.6-terra)
#   LARGE_MODEL  (default gpt-6-luna)
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PER_MODEL="${2:-2}"
export RUN_TAG="ladder-$(date +%Y%m%d-%H%M%S)"
export LADDER_FILE="$ROOT/results/$RUN_TAG.md"
export LADDER_STARTED="$(date '+%Y-%m-%d %H:%M:%S %Z')"
export LADDER_TIERS="small:${SMALL_MODEL:-gpt-5.6-luna} medium:${MEDIUM_MODEL:-gpt-5.6-terra} large:${LARGE_MODEL:-gpt-6-luna}"
export LADDER_STATE="running"

if [ "${1:-}" = "all" ]; then
  names=(); for d in "$ROOT"/tasks/*/; do names+=("$(basename "$d")"); done
else
  names=("$(basename "$(cd "$1" && pwd)")")
fi
export LADDER_TASKS="${names[*]}"

mkdir -p "$ROOT/results"
"$ROOT/scripts/render_ladder.sh"
echo "Live report: $LADDER_FILE"

read -r -a TIERS <<< "$LADDER_TIERS"
for name in "${names[@]}"; do
  for tier in "${TIERS[@]}"; do
    echo "=== $name  ${tier%%:*} (${tier#*:}) x$PER_MODEL"
    "$ROOT/scripts/run_codex.sh" "$ROOT/tasks/$name" "$PER_MODEL" "${tier#*:}"
    if [ $? -eq 3 ]; then
      export LADDER_STATE="stopped: Codex usage limit reached"
      "$ROOT/scripts/render_ladder.sh"; echo "Stopped: Codex usage limit reached."; cat "$LADDER_FILE"; exit 3
    fi
  done
done

export LADDER_STATE="finished"
"$ROOT/scripts/render_ladder.sh"
echo; cat "$LADDER_FILE"
