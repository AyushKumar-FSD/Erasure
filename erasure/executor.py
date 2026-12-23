from dataclasses import dataclass
from time import monotonic
from uuid import uuid4

from . import Unsafe, audit
from .plan import Plan, keys, match, q
from .policy import build, has_data


def initialize(db):
    with db.transaction():
        db.execute("""
            CREATE SCHEMA IF NOT EXISTS erasure_meta;
            CREATE TABLE IF NOT EXISTS erasure_meta.requests(
                id uuid PRIMARY KEY, received timestamptz NOT NULL DEFAULT clock_timestamp(),
                verified timestamptz, planned timestamptz, executed timestamptz, proven timestamptz,
                notice text, due text, plan_hash text UNIQUE
            )
        """)
        audit.install(db)


def begin(db):
    db.execute("""
        SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
        SET LOCAL search_path = pg_catalog, pg_temp;
        SET LOCAL lock_timeout = '750ms';
        SET LOCAL statement_timeout = '30s';
        SET LOCAL idle_in_transaction_session_timeout = '30s';
        SET LOCAL timezone = 'GMT';
        SET LOCAL row_security = off
    """)
    if db.execute("SHOW session_replication_role").fetchone()[0] != "origin":
        raise Unsafe("Use an origin session with referential checks enabled.")


def dry_run(db, policy, subject, *, verified=False, notice=None, due=None):
    request = uuid4()
    with db.transaction():
        begin(db)
        db.execute("""
            INSERT INTO erasure_meta.requests(id, verified, notice, due)
            VALUES (%s, CASE WHEN %s THEN clock_timestamp() END, %s, %s)
        """, (request, verified, notice, due))
        plan = build(db, policy, subject, str(request), notice, due)
        if not verified:
            plan.blockers.append("Verify the request externally, then plan again with --verified.")
        if not plan.blockers:
            db.execute("""UPDATE erasure_meta.requests SET plan_hash=%s, planned=clock_timestamp()
                          WHERE id=%s""", (plan.hash, request))
    return plan


@dataclass
class Result:
    plan: Plan
    after: dict[str, int]
    changed: dict[str, int]
    proof: tuple[int, str] | None = None


def _apply(db, plan, rules):
    after, changed = dict(plan.counts), dict.fromkeys(plan.counts, 0)
    db.execute("SET CONSTRAINTS ALL DEFERRED")
    deadline = monotonic() + 15

    def limit_statement():
        remaining = int((deadline - monotonic()) * 1000)
        if remaining <= 0:
            raise Unsafe("Write budget exceeded. Review FK indexes and re-plan.")
        db.execute(f"SET LOCAL statement_timeout = {remaining}")

    for name, count in plan.counts.items():
        if not count:
            continue
        limit_statement()
        table = plan.graph.tables[name]
        target = q(plan.graph.schema, name)
        if plan.changes[name]:
            # Keep trigger and constraint DDL out of the write window. Ordinary DML can continue.
            db.execute(f"LOCK TABLE {target} IN ROW EXCLUSIVE MODE NOWAIT")
        locked = db.execute(f"SELECT count(*) FROM (SELECT 1 FROM {target} t JOIN "
                            f"{keys(table)} k ON {match(table)} FOR UPDATE OF t NOWAIT) s").fetchone()[0]
        if locked != count:
            raise Unsafe(f"{name} changed during locking. Roll back and re-plan.")
    for name in plan.order:
        if not plan.changes[name]:
            continue
        limit_statement()
        table = plan.graph.tables[name]
        target = q(plan.graph.schema, name)
        rule = rules[name]
        if rule["action"] == "delete":
            query = f"DELETE FROM {target} t USING {keys(table)} k WHERE {match(table)}"
        else:
            assignments = ", ".join(f"{q(c)} = NULL" for c in rule["columns"])
            query = (f"UPDATE {target} t SET {assignments} FROM {keys(table)} k "
                     f"WHERE {match(table)} AND ({has_data(rule)})")
        changed[name] = db.execute(query).rowcount
        if changed[name] != plan.changes[name]:
            raise Unsafe(f"{name} affected count differs from plan. Inspect the schema and re-plan.")
    db.execute("SET CONSTRAINTS ALL IMMEDIATE")
    for name, count in plan.counts.items():
        limit_statement()
        table = plan.graph.tables[name]
        rule = rules[name]
        masked = has_data(rule) if rule["action"] == "anonymize" else "false"
        after[name], residue = db.execute(
            f"SELECT count(*), count(*) FILTER (WHERE {masked}) "
            f"FROM {q(plan.graph.schema, name)} t JOIN {keys(table)} k ON {match(table)}"
        ).fetchone()
        expected = 0 if rule["action"] == "delete" else count
        if after[name] != expected or residue:
            raise Unsafe(f"{name} failed the postcondition. Inspect the policy and re-plan.")
    limit_statement()
    return Result(plan, after, changed)


def execute(db, policy, subject, confirmation):
    with db.transaction():
        begin(db)
        row = db.execute("""
            SELECT id, notice, due FROM erasure_meta.requests
            WHERE plan_hash=%s AND verified IS NOT NULL AND planned IS NOT NULL
              AND executed IS NULL FOR UPDATE NOWAIT
        """, (confirmation,)).fetchone()
        if not row:
            raise Unsafe("No pending verified plan matches. Run a fresh dry run and copy its full hash.")
        request, notice, due = row
        plan = build(db, policy, subject, str(request), notice, due)
        if plan.blockers or plan.hash != confirmation:
            raise Unsafe("Plan changed or blocked. Review a fresh dry run before confirming.")
        head = audit.verify(db)
        result = _apply(db, plan, policy["tables"])
        db.execute("UPDATE erasure_meta.requests SET executed=clock_timestamp() WHERE id=%s", (request,))
        result.proof = audit.append(db, request, result, policy["tables"], head)
    return result
