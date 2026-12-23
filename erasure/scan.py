from .catalog import inspect
from .plan import q

PATTERNS = {
    "email": r"[[:alnum:]_.%+-]+@[[:alnum:].-]+\.[[:alpha:]]{2,}",
    "phone": r"(?<![0-9])(?:\+?91[ -]?)?[6-9][0-9]{4}[ -]?[0-9]{5}(?![0-9])",
    "aadhaar": r"(?<![0-9])[2-9][0-9]{3}[ -]?[0-9]{4}[ -]?[0-9]{4}(?![0-9])",
    "pan": r"(?<![[:alnum:]])[A-Z]{5}[0-9]{4}[A-Z](?![[:alnum:]])",
}


def scan(db, schema):
    hits = {}
    with db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        db.execute("SET LOCAL search_path=pg_catalog; SET LOCAL row_security=off; "
                   "SET LOCAL lock_timeout='750ms'; SET LOCAL statement_timeout='60s'")
        graph = inspect(db, schema)
        fields = ", ".join("count(*) FILTER (WHERE body ~* %s)" for _ in PATTERNS)
        for name in graph.tables:
            counts = db.execute(
                f"SELECT {fields} FROM (SELECT to_jsonb(t)::text AS body "
                f"FROM {q(schema, name)} t OFFSET 0) s", list(PATTERNS.values())
            ).fetchone()
            if any(counts):
                hits[name] = dict(zip(PATTERNS, counts, strict=True))
    return hits
