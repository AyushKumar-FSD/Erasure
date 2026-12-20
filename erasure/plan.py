from dataclasses import asdict, dataclass
import hashlib
import json

from psycopg import sql

from . import Unsafe
from .catalog import Graph, inspect


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def q(*names):
    return sql.Identifier(*names).as_string()


def cols(alias, names):
    return ", ".join(q(alias, name) for name in names)


def keys(table):
    return q("pg_temp", f"picked_{table.oid}")


def match(table, alias="t"):
    return " AND ".join(f'{q(alias, name)} = k.k{i}' for i, name in enumerate(table.pk))


def related(graph, edge):
    parent = graph.tables[edge.parent]
    join = " AND ".join(f"{q('p', to)} = {q('c', src)}"
                        for src, to in zip(edge.source, edge.target, strict=True))
    return (f"FROM {keys(parent)} k JOIN {q(graph.schema, edge.parent)} p "
            f"ON {match(parent, 'p')} JOIN {q(graph.schema, edge.child)} c ON {join}")


def closure(db, graph, root, values):
    names = graph.reachable(root)
    for name in names:
        table = graph.tables[name]
        if not table.pk or table.unsupported:
            raise Unsafe(f"{name} needs an ordinary table with a primary key, enabled FK checks, "
                         "no inheritance, rewrite rules or row security. Review the schema.")
        labels = ", ".join(f"k{i}" for i in range(len(table.pk)))
        db.execute(f"CREATE TEMP TABLE {keys(table)} ({labels}, depth) ON COMMIT DROP AS "
                   f"SELECT {cols('t', table.pk)}, 0 FROM {q(graph.schema, name)} t WITH NO DATA")
        db.execute(f"ALTER TABLE {keys(table)} ADD PRIMARY KEY ({labels})")
    table = graph.tables[root]
    if len(values) != len(table.pk) or any(value is None for value in values):
        raise Unsafe("Supply one non-null value per primary key column in key order.")
    where = " AND ".join(f"{q('t', col)} = %s" for col in table.pk)
    query = (f"INSERT INTO {keys(table)} SELECT {cols('t', table.pk)}, 0 "
             f"FROM {q(graph.schema, root)} t WHERE {where}")
    db.execute(query, values)
    frontier = {root}
    depth = 0
    while frontier:
        added = set()
        for edge in graph.edges:
            if edge.external or edge.parent not in frontier:
                continue
            child = graph.tables[edge.child]
            count = db.execute(f"INSERT INTO {keys(child)} SELECT {cols('c', child.pk)}, "
                               f"{depth + 1} {related(graph, edge)} WHERE k.depth = {depth} "
                               "ON CONFLICT DO NOTHING").rowcount
            if count:
                added.add(edge.child)
        frontier = added
        depth += 1
    return names


@dataclass
class Plan:
    graph: Graph
    counts: dict[str, int]
    changes: dict[str, int]
    fingerprint: str
    blockers: list[str]
    order: list[str]

    @property
    def hash(self):
        return digest(asdict(self))


def discover(db, schema, root, values, context):
    graph = inspect(db, schema)
    names = closure(db, graph, root, values)
    counts, stamps, blockers = {}, {}, []
    for name in names:
        table = graph.tables[name]
        # Hash row versions on the server. Only one digest per table crosses the wire.
        counts[name], stamps[name] = db.execute(f"""
            SELECT count(*), encode(sha256(string_agg(
                sha256(convert_to(jsonb_build_array({cols('t', table.pk)}, t.xmin, t.ctid)::text,
                                  'UTF8')), ''::bytea ORDER BY {cols('t', table.pk)})), 'hex')
            FROM {q(schema, name)} t JOIN {keys(table)} k ON {match(table)}
        """).fetchone()
    if counts[root] > 1:
        blockers.append("Traversal reached another root row. Review ownership before erasure.")
    for edge in graph.edges:
        if edge.external and edge.parent in counts:
            blockers.append(f"{edge.name} crosses schemas. Review external dependents.")
    return Plan(graph, counts, {}, digest([root, values, stamps, context]), blockers, [])
