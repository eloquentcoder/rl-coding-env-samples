#!/usr/bin/env bash
# Runs Codex on a task N times with one model and grades each attempt in Docker.
#
# Codex only ever sees a fresh copy of repo/ plus prompt.md. It never sees
# tests/ or solution.patch, so the score is fair.
#
# Usage: scripts/run_codex.sh TASK_DIR [attempts] [model]
#   model is optional; without it Codex uses your configured default.
# Results: results/<task>/<model>-<timestamp>/attempt-N.{json,patch,log.jsonl,final.md},
#          summary.txt and summary.json
set -euo pipefail

TASK_DIR="$(cd "$1" && pwd)"
ATTEMPTS="${2:-3}"
MODEL="${3:-}"
NAME="$(basename "$TASK_DIR")"
IMAGE="rl-sample-$NAME"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="${MODEL:-default}"
RESULTS="$ROOT/results/$NAME/$LABEL-${RUN_TAG:-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$RESULTS"

# Live ladder report, when run from run_ladder.sh
render() { [ -n "${LADDER_FILE:-}" ] && "$ROOT/scripts/render_ladder.sh" || true; }

command -v codex >/dev/null || { echo "codex CLI not found. Install it first."; exit 1; }
docker build -q -t "$IMAGE" "$TASK_DIR" >/dev/null

MODEL_ARGS=()
[ -n "$MODEL" ] && MODEL_ARGS=(-m "$MODEL")

passes=0; total_secs=0
for i in $(seq 1 "$ATTEMPTS"); do
  WS="$(mktemp -d)"
  cp -R "$TASK_DIR/repo/." "$WS/"
  (cd "$WS" && git init -q && git add -A && git -c user.email=eval@local -c user.name=eval commit -qm "task start")

  echo "$i" > "$RESULTS/current"; render
  echo "[$LABEL] attempt $i/$ATTEMPTS: Codex is working"
  start=$(date +%s)
  (cd "$WS" && codex exec ${MODEL_ARGS[@]+"${MODEL_ARGS[@]}"} --sandbox workspace-write --json \
      -o "$RESULTS/attempt-$i.final.md" \
      "$(cat "$TASK_DIR/prompt.md")" > "$RESULTS/attempt-$i.log.jsonl" 2>&1) || true
  elapsed=$(( $(date +%s) - start )); total_secs=$((total_secs + elapsed))
  echo "$elapsed" > "$RESULTS/attempt-$i.secs"

  # Only treat it as a bad model name if Codex never completed a turn and
  # reported an error that mentions the model.
  if [ "$i" -eq 1 ] && ! grep -q '"type":"turn.completed"' "$RESULTS/attempt-1.log.jsonl" \
      && grep -E '"type":"(error|turn.failed)"' "$RESULTS/attempt-1.log.jsonl" | grep -qi 'model'; then
    echo "  Codex rejected model '$LABEL'. Run 'codex debug models' to see the names your account can use."
    echo "model not available" > "$RESULTS/stopped"; render
    rm -rf "$WS"; exit 2
  fi

  if grep -qiE 'usage limit|rate limit|quota' "$RESULTS/attempt-$i.log.jsonl" \
      && ! grep -q '"type":"turn.completed"' "$RESULTS/attempt-$i.log.jsonl"; then
    msg="$(grep -oE '"message":"[^"]*' "$RESULTS/attempt-$i.log.jsonl" | head -1 | cut -d'"' -f4)"
    echo "  INVALID: Codex did not run ($msg)"
    echo "usage limit reached" > "$RESULTS/stopped"; rm -f "$RESULTS/current"; render
    rm -rf "$WS" 2>/dev/null || true
    exit 3
  fi

  (cd "$WS" && git add -A && git diff --cached > "$RESULTS/attempt-$i.patch")
  chmod -R a+rwX "$WS"
  if docker run --rm --network none \
      -v "$TASK_DIR/tests:/grader/tests:ro" -v "$WS:/workspace" \
      "$IMAGE" bash /grader/tests/verify.sh > "$RESULTS/attempt-$i.json" 2>/dev/null; then
    passes=$((passes + 1)); verdict="PASS"
  else
    verdict="FAIL"
  fi
  echo "  $verdict in ${elapsed}s  $(cat "$RESULTS/attempt-$i.json")"
  render
  rm -rf "$WS" 2>/dev/null || true
done

echo "Codex [$LABEL] on $NAME: $passes/$ATTEMPTS passed" | tee "$RESULTS/summary.txt"
printf '{"task":"%s","model":"%s","attempts":%d,"passes":%d,"avg_seconds":%d}\n' \
  "$NAME" "$LABEL" "$ATTEMPTS" "$passes" $((total_secs / ATTEMPTS)) > "$RESULTS/summary.json"
rm -f "$RESULTS/current"; render
