"""One indexed subject in a million-row table, isolated in a fresh database."""
import argparse
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import psycopg
from psycopg import sql

from erasure import audit
from erasure.executor import dry_run, execute, initialize
from erasure.scan import scan


def timed(label, function, *args, **kwargs):
    start = perf_counter()
    value = function(*args, **kwargs)
    print(f"{label:<26} {perf_counter() - start:8.3f} s", flush=True)
    return value


def seed(db):
    initialize(db)
    db.execute("""
        CREATE TABLE people (id int PRIMARY KEY);
        CREATE TABLE events (id int PRIMARY KEY, person int NOT NULL REFERENCES people,
                             amount int NOT NULL);
        INSERT INTO people SELECT generate_series(1,1000);
        INSERT INTO events SELECT n, (n-1)%1000+1, n%999 FROM generate_series(1,1000000) n;
        CREATE INDEX ON events(person);
        ANALYZE people;
        ANALYZE events
    """)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm")
    args = parser.parse_args()
    base = Path(".demo/dsn").read_text()
    state = Path(".demo/benchmark")
    if not args.confirm:
        if state.exists():
            parser.error("A benchmark is pending. Use --confirm with the printed hash.")
        name = "bench_" + uuid4().hex
        with psycopg.connect(base, autocommit=True) as admin:
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        state.write_text(name)
    name = state.read_text()
    if not name.startswith("bench_") or len(name) != 38:
        parser.error("Invalid benchmark database name. Inspect .demo/benchmark.")
    policy = {"schema": "public", "root": "people",
              "tables": {"people": {"action": "delete"}, "events": {"action": "delete"}}}
    with psycopg.connect(base, dbname=name, autocommit=True) as db:
        print(db.execute("SHOW server_version").fetchone()[0], name)
        if not args.confirm:
            timed("Seed and index", seed, db)
        assert db.execute("SELECT count(*) FROM events").fetchone() == (1_000_000,)
        if not args.confirm:
            plan = timed("Dry run", dry_run, db, policy, [42], verified=True)
            assert plan.changes == {"events": 1000, "people": 1} and not plan.blockers
            print("Delete 1 person and 1,000 events in the disposable benchmark database.")
            print("python -m bench --confirm", plan.hash)
            return
        result = timed("Re-plan, erase and prove", execute, db, policy, [42], args.confirm)
        assert result.changed == {"events": 1000, "people": 1}
        assert db.execute("SELECT count(*) FROM events").fetchone() == (999_000,)
        with db.transaction():
            assert audit.verify(db) == result.proof
        timed("Separate format scan", scan, db, "public")
        state.unlink()
        print("Verified 999,000 remaining events and the chain. Database kept for inspection.")


if __name__ == "__main__":
    main()
