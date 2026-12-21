import os
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import sql
import pytest


@pytest.fixture(scope="session")
def dsn():
    base = os.getenv("ERASURE_TEST_DSN") or Path(".demo/dsn").read_text()
    name = "test_" + uuid4().hex
    with psycopg.connect(base, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            yield psycopg.conninfo.make_conninfo(base, dbname=name)
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


@pytest.fixture
def wallet(dsn):
    with psycopg.connect(dsn, autocommit=True) as db:
        db.execute(Path("demo/seed.sql").read_text(encoding="utf8"))
        try:
            yield db
        finally:
            db.execute("DROP SCHEMA wallet CASCADE")


@pytest.fixture
def db(dsn):
    with psycopg.connect(dsn, autocommit=True) as conn:
        schema = sql.Identifier("s_" + uuid4().hex)
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
        conn.execute(sql.SQL("SET search_path TO {}").format(schema))
        try:
            yield conn
        finally:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))
