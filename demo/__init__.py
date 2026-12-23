from pathlib import Path

import psycopg

from erasure.executor import initialize

SITES = {"wallet": "Mintline", "shop": "Forma", "travel": "Northstay"}


def seed_sites(db):
    for schema in SITES:
        if db.execute("SELECT to_regnamespace(%s)", (schema,)).fetchone()[0] is None:
            script = "seed.sql" if schema == "wallet" else f"{schema}.sql"
            with db.transaction():
                db.execute(Path(__file__).with_name(script).read_text(encoding="utf8"))
            print(f"Created the synthetic {schema} schema.")


def prepare():
    from .server import start

    dsn = start()
    params = psycopg.conninfo.conninfo_to_dict(dsn)
    if (params.get("host") != "127.0.0.1" or params.get("dbname") != "postgres"
            or params.get("user") != "demo" or "hostaddr" in params or "service" in params):
        raise SystemExit("Expected the loopback demo database. Check .demo/dsn.")
    with psycopg.connect(dsn, autocommit=True) as db:
        initialize(db)
        seed_sites(db)
    return dsn
