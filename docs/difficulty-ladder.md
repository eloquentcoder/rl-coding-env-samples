# Difficulty ladder

Each task was run with the Codex CLI in a fresh copy of `repo/`, given only
`prompt.md`, and graded in Docker by the task's hidden tests. The agent never
saw the tests or the reference fix. Two attempts per model.

| Task | Small (gpt-5.6-luna) | Medium (gpt-5.6-terra) | Large (gpt-6-luna) |
| --- | --- | --- | --- |
| task-001-duplicate-transfer-charges | n/a | n/a | 2/2 |
| task-002-paye-midyear-overtax | 1/2 | 2/2 | 1/2 |
| task-003-bank-reconciliation-mismatches | 2/2 | 1/1 | n/a |

n/a: no valid run in this round. Task-001 also passed 4 of 4 attempts with
the Codex default model in an earlier round.

## What the failures were

Both failed task-002 attempts fixed the cumulative PAYE method and the
rounding, and left the rent-relief cap as it was. The spec caps the relief at
NGN 500,000; the code capped the rent. Three hidden tests catch this:

- `test_rent_relief_cap_is_on_the_relief_not_the_rent`
- `test_mid_year_raise_is_taxed_on_actual_annual_pay`
- `test_december_reconciles_to_annual_tax_exactly`

The miss shows up at the small and large sizes alike, so it is a reading and
attention failure rather than a capability one: the prompt's symptom ("rent
relief looks too small") is vague, and nothing else points at the cap.

## Reading these numbers

Two attempts per model is a small sample. Treat the table as a band (easy,
medium, hard) rather than a precise rate. Client tasks are calibrated with
more attempts per model.
