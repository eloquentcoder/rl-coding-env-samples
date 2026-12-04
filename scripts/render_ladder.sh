#!/usr/bin/env bash
# Rewrites the live ladder report from whatever results exist so far.
# Called by run_ladder.sh at the start and by run_codex.sh after every attempt.
# Reads: LADDER_FILE RUN_TAG PER_MODEL LADDER_TIERS LADDER_TASKS LADDER_STARTED LADDER_STATE
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
read -r -a TIERS <<< "$LADDER_TIERS"
read -r -a TASKS <<< "$LADDER_TASKS"
TMP="$LADDER_FILE.tmp"

# An attempt that never ran (usage limit, etc.) is not a real result.
invalid_attempt() {  # json file
  local log="${1%.json}.log.jsonl"
  [ -f "$log" ] && grep -qiE 'usage limit|rate limit|quota' "$log" && ! grep -q '"type":"turn.completed"' "$log"
}

cell() {  # task model -> table cell text
  local dir="$ROOT/results/$1/$2-$RUN_TAG"
  [ -d "$dir" ] || { echo "not started"; return; }
  local done=0 pass=0 f
  for f in "$dir"/attempt-*.json; do
    [ -e "$f" ] || continue
    invalid_attempt "$f" && continue
    done=$((done + 1))
    grep -q '"passed": *true' "$f" && pass=$((pass + 1))
  done
  if [ -f "$dir/summary.json" ] && [ "$done" -gt 0 ]; then echo "**$pass/$done**"
  elif [ -f "$dir/stopped" ] || [ -f "$dir/summary.json" ]; then
    if [ "$done" -gt 0 ]; then echo "$pass/$done (then stopped: $(cat "$dir/stopped" 2>/dev/null || echo usage limit))"
    else echo "no valid runs ($(cat "$dir/stopped" 2>/dev/null || echo usage limit))"; fi
  else echo "running: $pass/$done passed, attempt $((done + 1))/$PER_MODEL"; fi
}

{
  echo "# Difficulty ladder"
  echo
  echo "- Status: **$LADDER_STATE**"
  echo "- Started: $LADDER_STARTED"
  echo "- Last updated: $(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "- Attempts per model: $PER_MODEL"
  echo
  header="| Task |"; sep="| --- |"
  for t in "${TIERS[@]}"; do header="$header ${t%%:*} (${t#*:}) |"; sep="$sep --- |"; done
  echo "$header"; echo "$sep"
  for task in "${TASKS[@]}"; do
    row="| $task |"
    for t in "${TIERS[@]}"; do row="$row $(cell "$task" "${t#*:}") |"; done
    echo "$row"
  done
  echo
  echo "## Attempts"
  echo
  echo "| Task | Model | Attempt | Result | Time | Failed tests |"
  echo "| --- | --- | --- | --- | --- | --- |"
  for task in "${TASKS[@]}"; do
    for t in "${TIERS[@]}"; do
      dir="$ROOT/results/$task/${t#*:}-$RUN_TAG"
      [ -d "$dir" ] || continue
      for f in "$dir"/attempt-*.json; do
        [ -e "$f" ] || continue
        n="$(basename "$f" .json)"; n="${n#attempt-}"
        if invalid_attempt "$f"; then res="INVALID (Codex did not run)"
        elif grep -q '"passed": *true' "$f"; then res="PASS"; else res="FAIL"; fi
        secs="$(cat "$dir/attempt-$n.secs" 2>/dev/null || echo "?")"
        failed="$(sed -nE 's/.*"failed_tests": *\[(.*)\]\}.*/\1/p' "$f" | tr -d '"' | sed 's/, */, /g')"
        echo "| $task | ${t#*:} | $n | $res | ${secs}s | ${failed:--} |"
      done
      if [ -f "$dir/current" ] && [ ! -f "$dir/summary.json" ] && [ ! -f "$dir/stopped" ]; then
        echo "| $task | ${t#*:} | $(cat "$dir/current") | running since $(date -r "$dir/current" '+%H:%M:%S') | | |"
      fi
    done
  done
} > "$TMP" && mv "$TMP" "$LADDER_FILE"
