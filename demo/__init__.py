from pathlib import Path

import psycopg

from erasure import Unsafe
from erasure.executor import initialize

SITES = {"wallet": "Mintline", "shop": "Forma", "travel": "Northstay"}


def mark_demo(db, role):
    db.execute("""CREATE TABLE IF NOT EXISTS erasure_meta.demo_identity (
        db_name name PRIMARY KEY, visitor name NOT NULL
    )""")
    db.execute("INSERT INTO erasure_meta.demo_identity VALUES (current_database(), %s) ON CONFLICT DO NOTHING",
               (role,))


def require_demo(db):
    if not db.execute("SELECT to_regclass('erasure_meta.demo_identity')").fetchone()[0] or not db.execute(
        "SELECT 1 FROM erasure_meta.demo_identity WHERE db_name=current_database() AND visitor=current_user"
    ).fetchone():
        raise Unsafe("Database lacks a matching demo identity. Restart the demo.")


def seed_sites(db):
    for schema in SITES:
        if db.execute("SELECT to_regnamespace(%s)", (schema,)).fetchone()[0] is None:
            script = "seed.sql" if schema == "wallet" else f"{schema}.sql"
            with db.transaction():
                db.execute(Path(__file__).with_name(script).read_text(encoding="utf8"))
            print(f"Created the synthetic {schema} schema.")


def prepare():
    from .server import DATA, start

    dsn = start()
    params = psycopg.conninfo.conninfo_to_dict(dsn)
    if (params.get("host") != "127.0.0.1" or params.get("dbname") != "postgres"
            or params.get("user") != "demo" or "hostaddr" in params or "service" in params):
        raise SystemExit("Expected the loopback demo database. Check .demo/dsn.")
    with psycopg.connect(dsn, autocommit=True) as db:
        if not DATA.samefile(db.execute("SHOW data_directory").fetchone()[0]):
            raise SystemExit("Expected the local demo cluster. Check .demo/dsn.")
        initialize(db)
        seed_sites(db)
        mark_demo(db, "demo")
        require_demo(db)
    return dsn
