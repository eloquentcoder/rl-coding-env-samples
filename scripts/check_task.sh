#!/usr/bin/env bash
# Validates a task end to end in Docker:
#   1. the original repo FAILS the grader
#   2. the repo with solution.patch applied PASSES the grader
#   3. both results hold across N repeated runs (flakiness check)
#
# The patch is applied on the host to a temporary copy of repo/, which is
# mounted over /workspace. The agent image itself is never modified.
#
# Usage: scripts/check_task.sh tasks/task-001-duplicate-transfer-charges [runs]
set -euo pipefail

TASK_DIR="$(cd "$1" && pwd)"
RUNS="${2:-10}"
NAME="$(basename "$TASK_DIR")"
IMAGE="rl-sample-$NAME"
PATCHED="$(mktemp -d)"
trap 'rm -rf "$PATCHED"' EXIT

echo "Building $IMAGE"
docker build -q -t "$IMAGE" "$TASK_DIR" >/dev/null

cp -R "$TASK_DIR/repo/." "$PATCHED/"
if ! (cd "$PATCHED" && patch -s -p1 < "$TASK_DIR/solution.patch"); then
  echo "solution.patch does not apply to repo/"
  exit 1
fi
chmod -R a+rwX "$PATCHED"

grade() {  # $1 = "before" or "after"
  if [ "$1" = "after" ]; then
    docker run --rm --network none \
      -v "$TASK_DIR/tests:/grader/tests:ro" -v "$PATCHED:/workspace" \
      "$IMAGE" bash /grader/tests/verify.sh
  else
    docker run --rm --network none \
      -v "$TASK_DIR/tests:/grader/tests:ro" \
      "$IMAGE" bash /grader/tests/verify.sh
  fi
}

fail_before=0; pass_after=0; shown=0
for i in $(seq 1 "$RUNS"); do
  grade before >/dev/null 2>&1 || fail_before=$((fail_before + 1))
  if out="$(grade after 2>&1)"; then
    pass_after=$((pass_after + 1))
  elif [ "$shown" -eq 0 ]; then
    echo "First failing run with the patch applied:"; echo "$out"; shown=1
  fi
done

echo "Original code failed:  $fail_before/$RUNS (want $RUNS)"
echo "Golden patch passed:   $pass_after/$RUNS (want $RUNS)"
[ "$fail_before" -eq "$RUNS" ] && [ "$pass_after" -eq "$RUNS" ] && echo "OK" || { echo "NOT READY"; exit 1; }
