import psycopg
import pytest
from psycopg import sql

from erasure import Unsafe
from erasure.executor import dry_run, execute, initialize


@pytest.fixture
def ready(db):
    initialize(db)
    db.execute("""
        CREATE TABLE person(id int PRIMARY KEY, mail text);
        CREATE TABLE notes(id int PRIMARY KEY, owner int REFERENCES person ON DELETE RESTRICT);
        INSERT INTO person VALUES(1,'one@example.invalid'), (2,'two@example.invalid');
        INSERT INTO notes VALUES (1,1),(2,2)
    """)
    return {"schema": db.execute("SELECT current_schema").fetchone()[0], "root": "person",
            "tables": {"person": {"action": "anonymize", "columns": ["mail"]},
                       "notes": {"action": "delete"}}}


def test_exact_confirmation_and_replay(db, ready):
    unverified = dry_run(db, ready, [1])
    with pytest.raises(Unsafe):
        execute(db, ready, [1], unverified.hash)
    plan = dry_run(db, ready, [1], verified=True)
    with pytest.raises(Unsafe):
        execute(db, ready, [2], plan.hash)
    db.execute("UPDATE person SET mail='new@example.invalid' WHERE id=1")
    with pytest.raises(Unsafe):
        execute(db, ready, [1], plan.hash)
    assert db.execute("SELECT count(*) FROM notes").fetchone() == (2,)
    plan = dry_run(db, ready, [1], verified=True)
    result = execute(db, ready, [1], plan.hash)
    assert result.changed == plan.changes == {"notes": 1, "person": 1}
    assert result.after == {"notes": 0, "person": 1}
    assert db.execute("SELECT mail FROM person ORDER BY id").fetchall() == [(None,), ("two@example.invalid",)]
    with pytest.raises(Unsafe):
        execute(db, ready, [1], plan.hash)
    second = dry_run(db, ready, [1], verified=True)
    assert sum(execute(db, ready, [1], second.hash).changed.values()) == 0


def test_child_first_and_deferred_cycle(db, ready):
    db.execute("""
        ALTER TABLE person ADD COLUMN note int REFERENCES notes DEFERRABLE;
        UPDATE person SET note=id;
    """)
    ready["tables"]["person"] = {"action": "delete"}
    plan = dry_run(db, ready, [1], verified=True)
    assert plan.order == ["notes", "person"]
    assert execute(db, ready, [1], plan.hash).after == {"person": 0, "notes": 0}
    assert db.execute("SELECT id FROM person").fetchall() == [(2,)]


def test_mid_write_count_mismatch_rolls_back(db, ready, monkeypatch):
    plan = dry_run(db, ready, [1], verified=True)
    original = type(db).execute

    def mismatch(conn, query, *args, **kwargs):
        cur = original(conn, query, *args, **kwargs)
        if isinstance(query, str) and query.startswith("UPDATE ") and "SET \"mail\"" in query:
            return original(conn, "SELECT 1 WHERE false")
        return cur

    monkeypatch.setattr(type(db), "execute", mismatch)
    with pytest.raises(Unsafe, match="affected count"):
        execute(db, ready, [1], plan.hash)
    assert db.execute("SELECT count(*) FROM notes").fetchone() == (2,)
    assert db.execute("SELECT mail FROM person WHERE id=1").fetchone()[0] is not None


def test_policy_change_and_competing_lock(db, dsn, ready):
    plan = dry_run(db, ready, [1], verified=True)
    ready["tables"]["notes"]["action"] = "skip"
    with pytest.raises(Unsafe, match="changed"):
        execute(db, ready, [1], plan.hash)
    ready["tables"]["notes"]["action"] = "delete"
    with psycopg.connect(dsn) as other:
        other.execute(sql.SQL("SELECT FROM {} WHERE id=1 FOR UPDATE").format(
            sql.Identifier(ready["schema"], "person")))
        with pytest.raises(psycopg.errors.LockNotAvailable):
            execute(db, ready, [1], plan.hash)
    assert db.execute("SELECT count(*) FROM notes").fetchone() == (2,)
    assert execute(db, ready, [1], plan.hash).changed == plan.changes


def test_proof_write_failure_aborts_erasure(db, ready):
    plan = dry_run(db, ready, [1], verified=True)
    db.execute("ALTER TABLE erasure_meta.proof ADD CONSTRAINT reject_entry CHECK(false) NOT VALID")
    try:
        with pytest.raises(psycopg.errors.CheckViolation):
            execute(db, ready, [1], plan.hash)
    finally:
        db.execute("ALTER TABLE erasure_meta.proof DROP CONSTRAINT reject_entry")
    assert db.execute("SELECT count(*) FROM notes").fetchone() == (2,)
    assert db.execute("SELECT executed FROM erasure_meta.requests WHERE plan_hash=%s",
                      (plan.hash,)).fetchone() == (None,)
