#!/usr/bin/env bash
# Grader for task-001. Prints one JSON line and exits 0 on pass, 1 on fail.
#
# Anti-reward-hacking:
#   - Grades a fresh copy of the agent's package only. Agent-written
#     tests, conftest.py, pytest.ini, sitecustomize.py etc. are never loaded.
#   - Runs the pristine visible tests plus the hidden tests from GRADER_DIR,
#     which is mounted only at grading time and is not in the image.
#   - Runs Python in isolated mode (-I): no PYTHONPATH, no user site-packages.
set -uo pipefail

WORKSPACE="${WORKSPACE:-/workspace}"
GRADER_DIR="${GRADER_DIR:-/grader/tests}"
TASK_ID="task-002-paye-midyear-overtax"
PACKAGE="payroll"
GRADE_DIR="$(mktemp -d)"
trap 'rm -rf "$GRADE_DIR"' EXIT

if [ ! -d "$WORKSPACE/$PACKAGE" ]; then
  echo "{\"task_id\":\"$TASK_ID\",\"passed\":false,\"error\":\"$PACKAGE package missing\"}"
  exit 1
fi

mkdir -p "$GRADE_DIR/tests"
cp -r "$WORKSPACE/$PACKAGE" "$GRADE_DIR/$PACKAGE"
find "$GRADE_DIR/$PACKAGE" -name '__pycache__' -prune -exec rm -rf {} +
cp "$GRADER_DIR/test_payroll.py" "$GRADER_DIR/test_fix.py" "$GRADE_DIR/tests/"

cd "$GRADE_DIR"
timeout 300 python -I -c "
import sys
sys.path.insert(0, '$GRADE_DIR')
import pytest
sys.exit(pytest.main([
    'tests', '-q', '--noconftest', '-p', 'no:cacheprovider',
    '--rootdir', '$GRADE_DIR', '-c', '/dev/null',
    '--junitxml', '$GRADE_DIR/report.xml',
]))
" >"$GRADE_DIR/pytest.log" 2>&1
STATUS=$?

python -I - "$GRADE_DIR/report.xml" "$STATUS" "$TASK_ID" <<'PY'
import json, sys
import xml.etree.ElementTree as ET

report, status, task_id = sys.argv[1], int(sys.argv[2]), sys.argv[3]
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
except Exception as exc:  # report missing: timeout or crash
    out["error"] = f"no test report ({exc.__class__.__name__}), pytest exit {status}"
out["passed"] = (status == 0 and out["tests_total"] > 0
                 and out["tests_passed"] == out["tests_total"])
print(json.dumps(out))
sys.exit(0 if out["passed"] else 1)
PY
