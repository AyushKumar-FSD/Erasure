from pathlib import Path

import psycopg

from erasure.executor import initialize


def prepare():
    from .server import start

    dsn = start()
    params = psycopg.conninfo.conninfo_to_dict(dsn)
    if (params.get("host") != "127.0.0.1" or params.get("dbname") != "postgres"
            or params.get("user") != "demo" or "hostaddr" in params or "service" in params):
        raise SystemExit("Expected the loopback demo database. Check .demo/dsn.")
    with psycopg.connect(dsn, autocommit=True) as db:
        initialize(db)
        if db.execute("SELECT to_regnamespace('wallet')").fetchone()[0] is None:
            with db.transaction():
                db.execute(Path(__file__).with_name("seed.sql").read_text(encoding="utf8"))
            print("Created the synthetic wallet database.")
        else:
            print("Reusing the existing wallet database. No records were reset.")
    return dsn
