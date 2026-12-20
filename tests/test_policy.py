from datetime import datetime, timedelta, timezone

import pytest

from erasure import Unsafe
from erasure.policy import build, validate


@pytest.fixture
def policy(db):
    db.execute("""
        CREATE TABLE person(id int PRIMARY KEY, mail text);
        CREATE TABLE logs(id int PRIMARY KEY, who int REFERENCES person ON DELETE RESTRICT,
                          seen timestamptz);
        INSERT INTO person VALUES(1,'sample@example.invalid')
    """)
    return {"schema": db.execute("SELECT current_schema").fetchone()[0], "root": "person",
            "tables": {"person": {"action": "delete"}}}


def test_default_deny_and_retention(db, policy):
    with db.transaction():
        assert "no policy" in build(db, policy, [1], "r").blockers[0]
    db.execute("INSERT INTO logs VALUES(1,1,now())")
    policy["tables"]["logs"] = {"action": "retain", "until": "2001-01-01", "reason": "tax rule"}
    with db.transaction():
        reasons = " ".join(build(db, policy, [1], "r").blockers)
        assert "expired" in reasons and "RESTRICT" in reasons
    policy["tables"]["logs"] = {"action": "delete", "processed_at": "seen"}
    with db.transaction():
        assert "minimum log" in build(db, policy, [1], "r").blockers[0]


def test_notice_and_column_safety(db, policy):
    policy["tables"]["logs"] = {"action": "skip"}
    policy["tables"]["person"] = {"action": "anonymize", "columns": ["id"]}
    now = datetime.now(timezone.utc)
    with db.transaction():
        assert len(build(db, policy, [1], "r", now.isoformat(), now.isoformat()).blockers) == 2
    policy["tables"]["person"]["columns"] = ["mail"]
    with db.transaction():
        assert not build(db, policy, [1], "r", (now - timedelta(days=3)).isoformat(),
                         now.isoformat()).blockers
    policy["tables"]["person"]["typo"] = True
    with pytest.raises(Unsafe):
        validate(policy)


def test_cascade_and_trigger(db, policy):
    db.execute("""
        ALTER TABLE logs DROP CONSTRAINT logs_who_fkey,
          ADD FOREIGN KEY(who) REFERENCES person ON DELETE CASCADE;
        INSERT INTO logs VALUES(1,1,now());
        CREATE FUNCTION noop() RETURNS trigger LANGUAGE plpgsql AS
          $$ BEGIN RETURN OLD; END $$;
        CREATE TRIGGER side_effect BEFORE DELETE ON logs FOR EACH ROW EXECUTE FUNCTION noop();
    """)
    policy["tables"]["logs"] = {"action": "delete"}
    with db.transaction():
        reasons = " ".join(build(db, policy, [1], "r").blockers)
        assert "CASCADE" in reasons and "triggers" in reasons


def test_immediate_cycle_and_external_reference(db, policy):
    db.execute("""
        INSERT INTO logs VALUES(1,1,now());
        ALTER TABLE person ADD COLUMN last_log int REFERENCES logs;
        UPDATE person SET last_log=1;
    """)
    policy["tables"]["logs"] = {"action": "delete"}
    with db.transaction():
        assert "cycle" in build(db, policy, [1], "r").blockers[0]
    with db.transaction():
        db.execute("CREATE TABLE public.external_link(id int PRIMARY KEY REFERENCES person)")
        reasons = build(db, policy, [1], "r").blockers
        assert any("crosses schemas" in message for message in reasons)
        db.execute("DROP TABLE public.external_link")


def test_self_link_to_another_subject_blocks_run(db, policy):
    db.execute("""
        ALTER TABLE person ADD COLUMN referrer int REFERENCES person;
        INSERT INTO person VALUES(2,NULL,1);
    """)
    policy["tables"]["logs"] = {"action": "delete"}
    with db.transaction():
        plan = build(db, policy, [1], "r")
        assert plan.counts["person"] == 2
        assert "another root" in plan.blockers[0]
