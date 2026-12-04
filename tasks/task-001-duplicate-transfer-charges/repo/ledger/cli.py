"""Admin commands: ledger init-db | open-account ID BALANCE | statement ID"""

import argparse

from . import accounts, statements
from .config import Settings
from .db import connect, init_schema


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ledger")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db")
    open_cmd = sub.add_parser("open-account")
    open_cmd.add_argument("account_id")
    open_cmd.add_argument("balance_minor", type=int, nargs="?", default=0)
    stmt = sub.add_parser("statement")
    stmt.add_argument("account_id")
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    if args.command == "init-db":
        init_schema(settings)
        conn = connect(settings)
        if not accounts.exists(conn, settings.fee_account):
            accounts.open_account(conn, settings.fee_account)
        conn.close()
    elif args.command == "open-account":
        conn = connect(settings)
        accounts.open_account(conn, args.account_id, args.balance_minor)
        conn.close()
    elif args.command == "statement":
        conn = connect(settings)
        print(statements.render_text(statements.build_statement(conn, args.account_id)))
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
