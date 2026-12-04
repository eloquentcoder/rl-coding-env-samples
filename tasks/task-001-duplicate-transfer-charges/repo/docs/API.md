# Transfer API

## POST /transfers

```json
{"idempotency_key": "a3f1...", "source": "wal_123", "dest": "wal_456", "amount_minor": 250000}
```

Amounts are in minor units (kobo).

### Responses

| Status | When | Body |
| --- | --- | --- |
| 201 | transfer completed | `{"status": "completed", "transfer_id": "...", "amount_minor": ..., "fee_minor": ...}` |
| 200 | transfer rejected (insufficient funds) | `{"status": "rejected", "reason": "insufficient_funds", ...}` |
| 404 | unknown wallet | `{"error": "unknown_account"}` |
| 409 | idempotency key reused with different parameters | `{"error": "idempotency_conflict"}` |
| 422 | invalid request | `{"error": "..."}` |

### Idempotency

Clients must send a unique `idempotency_key` per transfer and must resend the
same key when they retry. The contract:

1. A key is bound to the parameters (source, destination, amount) of the first
   request that used it.
2. Any later request with the same key and the same parameters gets exactly
   the response of the first request, including a rejection. Money moves at
   most once per key.
3. A request that reuses a key with different parameters gets 409 and moves
   no money.
4. This holds however requests are spread across workers and however they
   overlap in time.
