# Deployment

- The API runs under gunicorn. Since release 2.6 it runs with **4 worker
  processes** per container (previously 1 worker with threads).
- All workers share one SQLite database file on the container volume
  (`LEDGER_DB_PATH`).
- `LEDGER_DB_LATENCY` adds a delay to every database statement. Staging sets it
  to mimic the network-attached volume in production; tests use it to make
  timing realistic. Do not remove it.
- Fees are configured with `LEDGER_FEE_BPS` and `LEDGER_FEE_MIN_MINOR`.
