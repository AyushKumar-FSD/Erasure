import json

import psycopg
import pytest

from erasure import Unsafe
from erasure.audit import verify
from erasure.executor import dry_run, execute, initialize
from erasure.scan import scan


def test_proof_atomicity_and_tampering(db):
    initialize(db)
    db.execute("""
        CREATE TABLE member (id text PRIMARY KEY);
        INSERT INTO member VALUES ('unit@example.invalid');
    """)
    policy = {"schema": db.execute("SELECT current_schema").fetchone()[0],
              "root": "member", "tables": {"member": {"action": "delete"}}}
    key = ["unit@example.invalid"]
    plan = dry_run(db, policy, key, verified=True)
    result = execute(db, policy, key, plan.hash)
    with db.transaction():
        assert verify(db, result.proof[1]) == result.proof
        payload = db.execute("SELECT payload FROM erasure_meta.proof ORDER BY seq DESC LIMIT 1").fetchone()[0]
        assert "example.invalid" not in json.dumps(payload)
        assert "member" not in json.dumps(payload)
    with pytest.raises(psycopg.errors.RaiseException):
        db.execute("TRUNCATE erasure_meta.proof")
    with pytest.raises(Unsafe, match="invalid"):
        with db.transaction():
            db.execute("ALTER TABLE erasure_meta.proof DISABLE TRIGGER immutable")
            db.execute("UPDATE erasure_meta.proof SET payload='{}'")
            verify(db)
    with db.transaction():
        assert verify(db) == result.proof


def test_unlinked_residue_counts_only(db):
    schema = db.execute("SELECT current_schema").fetchone()[0]
    db.execute("""
        CREATE TABLE inbox (message text);
        INSERT INTO inbox VALUES ('test@example.invalid +91 60000 00000'),
                                 ('2222-0000-0000 TESTX0000Z')
    """)
    assert scan(db, schema) == {"inbox": {"email": 1, "phone": 1, "aadhaar": 1, "pan": 1}}
