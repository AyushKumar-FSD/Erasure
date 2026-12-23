import json
import os
import subprocess
import sys

from erasure.executor import dry_run, execute, initialize


def test_client_dies_after_first_delete(db, dsn):
    initialize(db)
    schema = db.execute("SELECT current_schema").fetchone()[0]
    db.execute("""
        CREATE TABLE parent(id int PRIMARY KEY);
        CREATE TABLE child(id int PRIMARY KEY REFERENCES parent);
        INSERT INTO parent VALUES(1);
        INSERT INTO child VALUES(1)
    """)
    policy = {"schema": schema, "root": "parent",
              "tables": {"parent": {"action": "delete"}, "child": {"action": "delete"}}}
    plan = dry_run(db, policy, [1], verified=True)
    worker = """
import json, os, psycopg
from erasure.executor import execute

class CrashConnection(psycopg.Connection):
    def execute(self, query, *args, **kwargs):
        cursor = super().execute(query, *args, **kwargs)
        if isinstance(query, str) and query.startswith('DELETE FROM') and cursor.rowcount == 1:
            os._exit(71)
        return cursor

db = CrashConnection.connect(os.environ['TEST_DATABASE'], autocommit=True)
execute(db, json.loads(os.environ['TEST_POLICY']), [1], os.environ['TEST_HASH'])
"""
    env = dict(os.environ, TEST_DATABASE=dsn, TEST_POLICY=json.dumps(policy), TEST_HASH=plan.hash)
    assert subprocess.run([sys.executable, "-c", worker], env=env, timeout=30).returncode == 71
    assert db.execute("SELECT * FROM child JOIN parent USING(id)").fetchall() == [(1,)]
    assert db.execute("SELECT executed, proven FROM erasure_meta.requests WHERE plan_hash=%s",
                      (plan.hash,)).fetchone() == (None, None)
    assert execute(db, policy, [1], plan.hash).changed == plan.changes
