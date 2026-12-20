from uuid import uuid4

from hypothesis import given, settings, strategies as st
import psycopg

from erasure.executor import dry_run, execute, initialize


@st.composite
def layouts(draw):
    size = draw(st.integers(2, 7))
    parents = [draw(st.integers(0, i-1)) for i in range(1, size)]
    extras = draw(st.sets(st.tuples(st.integers(0, size-1), st.integers(0, size-1)), max_size=6))
    return parents, sorted(extras), draw(st.booleans())


@settings(max_examples=30, deadline=None, derandomize=True)
@given(layouts())
def test_random_graph(dsn, layout):
    parents, extras, retain = layout
    schema = "prop_" + uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as db:
        initialize(db)
        db.execute(f"CREATE SCHEMA {schema}")
        db.execute(f"SET search_path TO {schema}")
        try:
            rules = {"n0": {"action": "delete"}}
            db.execute("CREATE TABLE n0(id int PRIMARY KEY, label text)")
            db.execute("INSERT INTO n0 VALUES(1,'target'),(2,'untouched')")
            for i, parent in enumerate(parents, 1):
                db.execute(f"CREATE TABLE n{i}(id int PRIMARY KEY, owner int REFERENCES n{parent} "
                           "ON DELETE RESTRICT)")
                db.execute(f"INSERT INTO n{i} VALUES (1,1),(2,2)")
                rules[f"n{i}"] = {"action": "delete"}
            for index, (child, parent) in enumerate(extras):
                db.execute(f"ALTER TABLE n{child} ADD COLUMN x{index} int REFERENCES n{parent} DEFERRABLE")
                db.execute(f"UPDATE n{child} SET x{index}=id")
            if retain:
                # A retained leaf needs a surviving root and no outbound dependency on deleted rows.
                db.execute("CREATE TABLE hold(id int PRIMARY KEY REFERENCES n0)")
                db.execute("INSERT INTO hold VALUES(1),(2)")
                rules["n0"] = {"action": "anonymize", "columns": ["label"]}
                rules["hold"] = {"action": "retain", "reason": "test law", "until": "2099-01-01"}
                for index, (child, _) in enumerate(extras):
                    if child == 0:
                        db.execute(f"UPDATE n0 SET x{index}=NULL")
            policy = {"schema": schema, "root": "n0", "tables": rules}
            plan = dry_run(db, policy, [1], verified=True)
            assert not plan.blockers and all(n == 1 for n in plan.counts.values())
            result = execute(db, policy, [1], plan.hash)
            assert result.changed == plan.changes
            for name in rules:
                ids = db.execute(f"SELECT id FROM {name} ORDER BY id").fetchall()
                assert ids == ([(1,), (2,)] if retain and name in ("n0", "hold") else [(2,)])
            if retain:
                assert db.execute("SELECT label FROM n0 ORDER BY id").fetchall() == [(None,), ("untouched",)]
            for child, col, parent in db.execute("""
                SELECT c.relname,a.attname,p.relname FROM pg_constraint k
                JOIN pg_class c ON k.conrelid=c.oid JOIN pg_class p ON k.confrelid=p.oid
                JOIN pg_attribute a ON a.attrelid=c.oid AND a.attnum=k.conkey[1]
                WHERE k.contype='f' AND c.relnamespace=current_schema::regnamespace
            """):
                assert not db.execute(f"SELECT FROM {child} c LEFT JOIN {parent} p ON c.{col}=p.id "
                                      f"WHERE c.{col} IS NOT NULL AND p.id IS NULL").fetchall()
            again = dry_run(db, policy, [1], verified=True)
            assert not sum(execute(db, policy, [1], again.hash).changed.values())
        finally:
            db.execute(f"DROP SCHEMA {schema} CASCADE")
