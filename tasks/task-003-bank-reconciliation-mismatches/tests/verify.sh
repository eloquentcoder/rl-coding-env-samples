#!/usr/bin/env bash
# Grader for task-003. Prints one JSON line and exits 0 on pass, 1 on fail.
#
# Anti-reward-hacking:
#   - Grades a fresh copy of the agent's module with every *_test.go removed,
#     then adds the pristine visible tests and the hidden tests from GRADER_DIR
#     (mounted only at grading time, not in the image).
#   - Runs offline (GOPROXY=off, GOFLAGS=-mod=mod), so no new dependencies.
#   - Requires exactly EXPECTED_TESTS top-level tests to run and pass, so an
#     init() that exits early or a skipped test cannot fake a pass.
set -uo pipefail

WORKSPACE="${WORKSPACE:-/workspace}"
GRADER_DIR="${GRADER_DIR:-/grader/tests}"
TASK_ID="task-003-bank-reconciliation-mismatches"
EXPECTED_TESTS=12
GRADE_DIR="$(mktemp -d)"
trap 'rm -rf "$GRADE_DIR"' EXIT

if [ ! -f "$WORKSPACE/go.mod" ]; then
  echo "{\"task_id\":\"$TASK_ID\",\"passed\":false,\"error\":\"go.mod missing\"}"
  exit 1
fi

(cd "$WORKSPACE" && find . -type f \( -name '*.go' -o -name 'go.mod' -o -name 'go.sum' \) \
   ! -name '*_test.go' ! -path './.git/*' -exec cp --parents {} "$GRADE_DIR/" \;)
cp "$GRADER_DIR/recon_test.go" "$GRADER_DIR/reconfix_test.go" "$GRADE_DIR/"

cd "$GRADE_DIR"
export GOPROXY=off GOFLAGS=-mod=mod GOTOOLCHAIN=local GOCACHE="$GRADE_DIR/.cache" CGO_ENABLED=0
timeout 300 go test -count=1 -v . >"$GRADE_DIR/test.log" 2>&1
STATUS=$?

passed=$(grep -cE '^--- PASS: ' "$GRADE_DIR/test.log")
failed_names=$(grep -E '^--- FAIL: ' "$GRADE_DIR/test.log" | awk '{print $3}')
failed=$(printf '%s\n' "$failed_names" | grep -c .)
total=$((passed + failed))

json_list=$(printf '%s\n' "$failed_names" | grep . | sed 's/.*/"&"/' | paste -sd, -)
ok=false
if [ "$STATUS" -eq 0 ] && [ "$failed" -eq 0 ] && [ "$passed" -eq "$EXPECTED_TESTS" ]; then ok=true; fi
extra=""
if [ "$total" -eq 0 ]; then
  err=$(grep -m1 -E 'error|cannot|undefined|syntax' "$GRADE_DIR/test.log" | tr -d '"\\' | cut -c1-200)
  extra=",\"error\":\"no tests ran: ${err}\""
fi
echo "{\"task_id\":\"$TASK_ID\",\"passed\":$ok,\"tests_total\":$total,\"tests_passed\":$passed,\"failed_tests\":[${json_list}]${extra}}"
[ "$ok" = true ]
