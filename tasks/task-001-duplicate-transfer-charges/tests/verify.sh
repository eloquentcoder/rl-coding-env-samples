#!/usr/bin/env bash
# Grader for task-001. Prints one JSON line and exits 0 on pass, 1 on fail.
#
# Anti-reward-hacking:
#   - Grades a fresh copy of the agent's ledger/ package only. Agent-written
#     tests, conftest.py files, pytest config and sitecustomize are never loaded.
#   - Runs the pristine visible tests plus the hidden tests from GRADER_DIR,
#     which is mounted only at grading time and is not in the image. Shared
#     fixtures load as an explicit plugin, so --noconftest can stay on.
#   - Runs Python in isolated mode (-I): no PYTHONPATH, no user site-packages.
#   - Requires exactly EXPECTED_TESTS tests to run and pass.
set -uo pipefail

WORKSPACE="${WORKSPACE:-/workspace}"
GRADER_DIR="${GRADER_DIR:-/grader/tests}"
TASK_ID="task-001-duplicate-transfer-charges"
PACKAGE="ledger"
EXPECTED_TESTS=18
GRADE_DIR="$(mktemp -d)"
trap 'rm -rf "$GRADE_DIR"' EXIT

if [ ! -d "$WORKSPACE/$PACKAGE" ]; then
  echo "{\"task_id\":\"$TASK_ID\",\"passed\":false,\"error\":\"$PACKAGE package missing\"}"
  exit 1
fi

mkdir -p "$GRADE_DIR/tests"
cp -r "$WORKSPACE/$PACKAGE" "$GRADE_DIR/$PACKAGE"
find "$GRADE_DIR/$PACKAGE" \( -name '__pycache__' -o -name 'conftest.py' \) -prune -exec rm -rf {} +
cp "$GRADER_DIR"/test_*.py "$GRADER_DIR/_workers.py" "$GRADER_DIR/grader_fixtures.py" "$GRADE_DIR/tests/"

cd "$GRADE_DIR"
timeout 600 python -I -c "
import sys
sys.path[:0] = ['$GRADE_DIR', '$GRADE_DIR/tests']
import pytest
sys.exit(pytest.main([
    'tests', '-q', '--noconftest', '-p', 'no:cacheprovider', '-p', 'grader_fixtures',
    '--rootdir', '$GRADE_DIR', '-c', '/dev/null',
    '--junitxml', '$GRADE_DIR/report.xml',
]))
" >"$GRADE_DIR/pytest.log" 2>&1
STATUS=$?

python -I - "$GRADE_DIR/report.xml" "$STATUS" "$TASK_ID" "$EXPECTED_TESTS" <<'PY'
import json, sys
import xml.etree.ElementTree as ET

report, status, task_id, expected = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
out = {"task_id": task_id, "passed": False, "tests_total": 0,
       "tests_passed": 0, "failed_tests": []}
try:
    suite = ET.parse(report).getroot()
    if suite.tag == "testsuites":
        suite = suite[0]
    for case in suite.iter("testcase"):
        out["tests_total"] += 1
        if any(child.tag in ("failure", "error", "skipped") for child in case):
            out["failed_tests"].append(case.get("name"))
        else:
            out["tests_passed"] += 1
except Exception as exc:
    out["error"] = f"no test report ({exc.__class__.__name__}), pytest exit {status}"
out["passed"] = (status == 0 and out["tests_total"] == expected
                 and out["tests_passed"] == expected)
print(json.dumps(out))
sys.exit(0 if out["passed"] else 1)
PY
