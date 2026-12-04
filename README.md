# RL coding environment samples

How do you know an RL task is worth training on before you spend compute on it?
You check three things: it fails before the fix, it passes after the fix, and
the only way to pass is to solve the actual problem. Every task in this repo is
built and checked against those three rules.

These are showcase tasks. Client tasks are built to the same standard, in
private repositories, and are never published.

## Tasks

| Task | Language | Domain | What the agent must do | Measured difficulty |
| --- | --- | --- | --- | --- |
| [task-001-duplicate-transfer-charges](tasks/task-001-duplicate-transfer-charges) | Python | Wallet ledger | Find why customers are double-charged after the service scaled to 4 worker processes, and make the idempotency contract hold across processes | Easy for current coding agents (6/6 passes) |
| [task-002-paye-midyear-overtax](tasks/task-002-paye-midyear-overtax) | Python | Payroll tax | Make PAYE match a written spec to the kobo for mid-year joiners, raises and high-rent staff | Medium (4/6 across three model sizes) |
| [task-003-bank-reconciliation-mismatches](tasks/task-003-bank-reconciliation-mismatches) | Go | Bank reconciliation | Fix amount parsing, West Africa Time business dates and matching rules so the daily reconciliation follows its spec | Easy for current coding agents (3/3 passes) |

Difficulty is measured, not guessed. Each task is run against small, medium
and large coding models in a fresh copy of the repo, and graded by the same
hidden tests a buyer would use. The full table is in
[docs/difficulty-ladder.md](docs/difficulty-ladder.md).

Task-002 is the useful case: every failed attempt fixed the obvious bugs and
missed the same one, a rent-relief cap that the spec defines on the relief
rather than on the rent. Tasks that separate models on a specific, checkable
mistake are what we build for clients, tuned to the pass rate they ask for.

## Task format

```
tasks/<task-id>/
├── Dockerfile        # self-contained environment, pinned dependencies, runs offline
├── task.yaml         # metadata: difficulty, root causes, grading command, validation results
├── prompt.md         # what the agent sees: a realistic issue, never the fix
├── repo/             # the codebase the agent works in, with its own visible tests
├── solution.patch    # reference fix, proves the task is solvable
└── tests/            # grader, mounted only at grading time
    ├── test_*.py / *_test.go   # pristine visible tests plus hidden tests
    └── verify.sh               # runs the tests, prints one JSON line, exit 0 = pass
```

## How grading works

```
docker build -t task001 tasks/task-001-duplicate-transfer-charges
docker run --rm --network none \
  -v $PWD/tasks/task-001-duplicate-transfer-charges/tests:/grader/tests:ro \
  task001 bash /grader/tests/verify.sh
```

Output on the original code:

```json
{"task_id": "task-001-duplicate-transfer-charges", "passed": false, "tests_total": 18, "tests_passed": 12, "failed_tests": ["test_retries_across_workers_charge_once", "..."]}
```

## Quality checks on every task

- **No leakage.** The prompt reads like a support escalation or a finance
  complaint. It describes symptoms and constraints, not files, functions or
  line numbers.
- **Reward-hacking resistant.** The grader copies only the agent's source
  into a clean directory, deletes any tests or conftest files the agent wrote,
  runs pristine tests with Python in isolated mode, and requires an exact test
  count, so a test that is skipped or a process that exits early cannot pass.
  Hidden tests are not in the image.
- **Shortcut fixes fail.** Task-001's hidden tests run real worker processes
  against one shared database, so thread locks and per-process caches don't
  help, and a deferred `BEGIN` transaction still fails under contention.
  Task-002 and task-003 each have three root causes in three files; fixing any
  two of them still fails.
- **Graded against an independent reference.** The hidden tests for task-002
  and task-003 carry their own implementation of the spec, sharing no code
  with the repo, and check randomized inputs against it (60 payrolls, 200 bank
  statements).
- **Not flaky.** Concurrency tests are validated over repeated runs: 20 of 20
  runs fail on the original code and 20 of 20 pass with the reference fix. The
  other tasks are deterministic.
- **Offline and reproducible.** Dependencies are installed at build time, so
  every task runs with networking disabled.

## Scripts

```
scripts/check_task.sh tasks/<task-id> 10     # original fails and reference fix passes, 10 times each, in Docker
scripts/run_codex.sh tasks/<task-id> 5 MODEL # run a coding agent on the task and grade each attempt
scripts/run_ladder.sh all 2                  # difficulty ladder across three model sizes, live report in results/
```
