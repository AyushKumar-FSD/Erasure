from psycopg.types.json import Jsonb

from . import Unsafe
from .plan import digest

GENESIS = "0" * 64


def install(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS erasure_meta.proof (
            seq bigint PRIMARY KEY, previous text NOT NULL, payload jsonb NOT NULL,
            hash text UNIQUE NOT NULL
        );
        CREATE TABLE IF NOT EXISTS erasure_meta.head (
            single boolean PRIMARY KEY CHECK(single), seq bigint NOT NULL, hash text NOT NULL
        );
        INSERT INTO erasure_meta.head VALUES (true, 0, repeat('0',64)) ON CONFLICT DO NOTHING;
        CREATE OR REPLACE FUNCTION erasure_meta.immutable() RETURNS trigger
        LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Proof is append-only'; END $$;
        CREATE OR REPLACE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE
            ON erasure_meta.proof FOR EACH STATEMENT EXECUTE FUNCTION erasure_meta.immutable()
    """)


def verify(db, anchor=None):
    last, tip = 0, GENESIS
    anchored = anchor is None
    with db.cursor(name="read_chain") as rows:
        rows.execute("SELECT seq, previous, payload, hash FROM erasure_meta.proof ORDER BY seq")
        for seq, previous, payload, stored in rows:
            if seq != last + 1 or previous != tip or stored != digest([seq, previous, payload]):
                raise Unsafe(f"Proof chain invalid at entry {seq}. Investigate before proceeding.")
            last, tip = seq, stored
            anchored |= tip == anchor
    if (last, tip) != db.execute("SELECT seq, hash FROM erasure_meta.head").fetchone() or not anchored:
        raise Unsafe("Proof head or external anchor mismatch. Compare with an independent copy.")
    return last, tip


def append(db, request, result, rules, head):
    if db.execute("SELECT seq, hash FROM erasure_meta.head FOR UPDATE NOWAIT").fetchone() != head:
        raise Unsafe("Another proof was written. Review a fresh plan.")
    last, previous = head
    seq = last + 1
    # Store numeric relation IDs, never keys, column contents, policy prose or plan inputs.
    payload = {
        "request": str(request),
        "at": db.execute("SELECT clock_timestamp()").fetchone()[0].isoformat(),
        "tables": [
            {"relation": result.plan.graph.tables[name].oid, "action": rules[name]["action"],
             "before": count, "after": result.after[name], "changed": result.changed[name]}
            for name, count in result.plan.counts.items()
        ],
    }
    tip = digest([seq, previous, payload])
    db.execute("INSERT INTO erasure_meta.proof VALUES (%s, %s, %s, %s)",
               (seq, previous, Jsonb(payload), tip))
    db.execute("UPDATE erasure_meta.head SET seq=%s, hash=%s", (seq, tip))
    db.execute("UPDATE erasure_meta.requests SET proven=clock_timestamp() WHERE id=%s", (request,))
    return seq, tip
