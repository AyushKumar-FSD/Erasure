"""Short-lived, process-private PostgreSQL for the visitor demo."""
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory

import psycopg
from psycopg import sql

from erasure import Unsafe
from erasure.executor import initialize
from . import SITES, mark_demo, require_demo, seed_sites, server


@contextmanager
def private_cluster():
    # libpq services and hostaddr can override a connection's destination.
    if os.environ.get("PGSERVICE") or os.environ.get("PGHOSTADDR"):
        raise Unsafe("Clear PGSERVICE and PGHOSTADDR before starting the isolated demo.")
    with TemporaryDirectory(prefix="erasure-public-") as folder:
        home = Path(folder)
        dsn = server.start(home)
        data = home / "cluster"
        try:
            with psycopg.connect(dsn, autocommit=True, connect_timeout=5) as admin:
                if not data.samefile(admin.execute("SHOW data_directory").fetchone()[0]):
                    raise Unsafe("The private PostgreSQL cluster could not be verified.")
                yield Databases(admin, dsn)
        finally:
            # Windows can deliver Ctrl+C to PostgreSQL as well as the web process.
            if (data / "postmaster.pid").exists():
                stopped = server.run("pg_ctl", "-m", "fast", "-w", "stop", data=data, check=False)
                if stopped.returncode and (data / "postmaster.pid").exists():
                    raise Unsafe("Could not stop the temporary PostgreSQL cluster.")


class Databases:
    """Only the session manager can allocate or discard a database."""

    def __init__(self, admin, dsn):
        self.admin = admin
        self.dsn = dsn
        self.owned = set()

    def create(self):
        name = "visitor_" + secrets.token_hex(16)
        password = secrets.token_hex(32)
        ident = sql.Identifier(name)
        self.admin.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(ident, sql.Literal(password)))
        try:
            self.admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(ident))
        except Exception:
            self.admin.execute(sql.SQL("DROP ROLE {}").format(ident))
            raise
        self.owned.add(name)
        try:
            self.admin.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(ident))
            self.admin.execute(sql.SQL("GRANT CONNECT, TEMP ON DATABASE {} TO {}").format(ident, ident))
            self.seed(name)
            with self.connect(name, password) as db:
                require_demo(db)
        except Exception:
            self.drop(name)
            raise
        return name, password

    def seed(self, name, *, reset=False):
        if name not in self.owned:
            raise Unsafe("Unknown demo database.")
        # DDL and seed inserts commit together. Never drop the database on a reset.
        with psycopg.connect(self.dsn, dbname=name, connect_timeout=4) as owner:
            schemas = sql.SQL(", ").join(map(sql.Identifier, SITES))
            if reset:
                if not owner.execute("""SELECT 1 FROM erasure_meta.demo_identity
                    WHERE db_name=current_database() AND visitor=current_database()
                    AND db_name=%s""", (name,)).fetchone():
                    raise Unsafe("Wrong database for reset.")
                owner.execute(sql.SQL("DROP SCHEMA {}, erasure_meta CASCADE").format(schemas))
            initialize(owner)
            seed_sites(owner)
            mark_demo(owner, name)
            owner.execute(sql.SQL("""
                REVOKE CREATE ON SCHEMA public FROM PUBLIC;
                GRANT USAGE ON SCHEMA {sites}, erasure_meta TO {visitor};
                GRANT SELECT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {sites} TO {visitor};
                GRANT SELECT ON erasure_meta.demo_identity TO {visitor};
                GRANT SELECT, INSERT, UPDATE ON erasure_meta.requests TO {visitor};
                GRANT SELECT, INSERT ON erasure_meta.proof TO {visitor};
                GRANT SELECT, UPDATE ON erasure_meta.head TO {visitor}
            """).format(sites=schemas, visitor=sql.Identifier(name)))

    def connect(self, name, password):
        if name not in self.owned:
            raise Unsafe("Demo expired. Reload to start a fresh session.")
        return psycopg.connect(self.dsn, dbname=name, user=name, password=password,
                               autocommit=True, connect_timeout=4)

    def drop(self, name):
        if name not in self.owned:
            raise Unsafe("Unknown demo database.")
        ident = sql.Identifier(name)
        self.admin.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(ident))
        self.admin.execute(sql.SQL("DROP ROLE IF EXISTS {}").format(ident))
        self.owned.remove(name)
