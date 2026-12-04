class LedgerError(Exception):
    """Base error for the ledger package."""


class UnknownAccount(LedgerError):
    def __init__(self, account_id: str):
        super().__init__(f"unknown account: {account_id}")
        self.account_id = account_id


class InvalidRequest(LedgerError):
    pass


class IdempotencyConflict(LedgerError):
    def __init__(self, key: str):
        super().__init__(f"idempotency key reused with different parameters: {key}")
        self.key = key
