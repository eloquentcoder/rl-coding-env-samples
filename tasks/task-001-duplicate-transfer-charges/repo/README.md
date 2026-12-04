# ledger

Wallet ledger behind the Paystack-style transfer API used by the mobile app.
It moves money between customer wallets, charges transfer fees, and keeps an
audit trail and monthly statements.

- `ledger/api.py`: request handling for `POST /transfers`
- `ledger/service.py`: transfer logic
- `ledger/db.py`, `ledger/schema.sql`: SQLite storage
- `ledger/statements.py`: monthly statements
- `ledger/cli.py`: admin commands (`ledger init-db`, `ledger open-account`)

See `docs/API.md` for the API contract and `docs/DEPLOYMENT.md` for how it runs
in production.

## Development

```
python -m pytest
```
