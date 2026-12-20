from erasure.plan import discover


def test_cycle_and_row_versions(db):
    schema = db.execute("SELECT current_schema").fetchone()[0]
    db.execute("""
        CREATE TABLE owner (a int, b int, PRIMARY KEY(a,b));
        CREATE TABLE history (id int PRIMARY KEY, x int, y int, body text,
            previous int REFERENCES history, FOREIGN KEY(x,y) REFERENCES owner);
        INSERT INTO owner VALUES(1,2),(1,3);
        INSERT INTO history VALUES (10,1,2,'first',11),(11,NULL,NULL,'second',10),
                                   (12,1,2,'both',11),(13,1,3,'other',NULL);
    """)

    def dry():
        with db.transaction():
            return discover(db, schema, "owner", [1, 2], {})

    first = dry()
    assert first.counts == {"owner": 1, "history": 3}
    assert first.hash == dry().hash
    db.execute("UPDATE history SET body='edited' WHERE id=10")
    assert first.hash != dry().hash
    assert db.execute("SELECT count(*) FROM history").fetchone() == (4,)
