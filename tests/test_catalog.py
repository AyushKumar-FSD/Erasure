from erasure.catalog import inspect


def test_composite_cycle_and_self(db):
    db.execute("""
        CREATE TABLE hub (b int, a int, link int, PRIMARY KEY(a,b));
        CREATE TABLE leaf (id int PRIMARY KEY, x int, y int, prev int REFERENCES leaf,
            FOREIGN KEY(y,x) REFERENCES hub(a,b) ON DELETE RESTRICT);
        ALTER TABLE hub ADD FOREIGN KEY(link) REFERENCES leaf DEFERRABLE;
        CREATE TABLE isolated (id int PRIMARY KEY);
    """)
    graph = inspect(db, db.execute("SELECT current_schema").fetchone()[0])
    assert graph.reachable("hub") == ["hub", "leaf"]
    assert graph.tables["hub"].pk == ["a", "b"]
    assert len(graph.edges) == 3
    edge = next(e for e in graph.edges if e.parent == "hub")
    assert (edge.source, edge.target, edge.on_delete) == (["y", "x"], ["a", "b"], "RESTRICT")
    assert any(e.child == e.parent for e in graph.edges)
    assert any(e.deferrable for e in graph.edges)
