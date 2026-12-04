"""Helpers for the hidden tests: run transfers in separate worker processes."""

import multiprocessing as mp
from dataclasses import asdict

LATENCY = 0.003


def _worker(db_path, latency, jobs, barrier, out):
    from ledger.config import Settings
    from ledger.service import TransferService

    svc = TransferService(Settings(db_path=db_path, db_latency=latency))
    barrier.wait()
    results = []
    for key, source, dest, amount in jobs:
        try:
            r = svc.transfer(key, source, dest, amount)
            results.append(("ok", key, asdict(r)))
        except Exception as exc:  # reported back to the test
            results.append(("error", key, f"{type(exc).__name__}: {exc}"))
    svc.close()
    out.put(results)


def run_in_workers(db_path, job_lists, latency=LATENCY, timeout=90):
    """Run each job list in its own process, all starting together."""
    ctx = mp.get_context("spawn")
    barrier = ctx.Barrier(len(job_lists))
    out = ctx.Queue()
    procs = [ctx.Process(target=_worker, args=(db_path, latency, jobs, barrier, out)) for jobs in job_lists]
    for p in procs:
        p.start()
    results = []
    for _ in procs:
        results.extend(out.get(timeout=timeout))
    for p in procs:
        p.join(timeout=10)
    return results
