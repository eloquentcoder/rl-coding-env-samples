# Customers double-charged since the 2.6 release

**From:** Customer Support lead
**Priority:** P1

Since we shipped 2.6 last Tuesday we've had 31 tickets from customers who were
debited twice (one was debited three times) for a single transfer. It's
mostly people on bad mobile connections, where the app times out and retries.
Finance also says two wallets ended the week with a negative balance, which
should be impossible.

We can't reproduce it on a laptop: the test suite passes and a manual retry
on staging just returns the original transfer, as it should. Rolling back 2.6
isn't an option, because it carried the capacity fix for month-end traffic.

Please find the cause and fix it properly. The API contract in `docs/API.md`
is what we've promised the mobile team, and it has to hold in production.
