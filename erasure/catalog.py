from dataclasses import dataclass

from . import Unsafe


@dataclass
class Table:
    oid: int
    pk: list[str]
    columns: dict[str, str]
    required: list[str]
    protected: list[str]
    triggers: list[str]
    unsupported: bool


@dataclass
class Edge:
    name: str
    parent: str
    child: str
    source: list[str]
    target: list[str]
    on_delete: str
    deferrable: bool
    external: bool


@dataclass
class Graph:
    schema: str
    tables: dict[str, Table]
    edges: list[Edge]

    def reachable(self, root):
        if root not in self.tables:
            raise Unsafe("Root table not found. Check the schema and table.")
        seen, pending = {root}, [root]
        while pending:
            name = pending.pop()
            for edge in self.edges:
                if edge.parent == name and not edge.external and edge.child not in seen:
                    seen.add(edge.child)
                    pending.append(edge.child)
        return sorted(seen)


def inspect(db, schema):
    if schema in ("information_schema", "erasure_meta") or schema.startswith("pg_"):
        raise Unsafe("Select an application schema.")
    tables = {}
    for name, *fields in db.execute("""
        SELECT c.relname, c.oid,
          ARRAY(SELECT a.attname FROM pg_constraint k,
                 unnest(k.conkey) WITH ORDINALITY AS p(num, pos)
                 JOIN pg_attribute a ON a.attnum = p.num AND a.attrelid = c.oid
                 WHERE k.conrelid=c.oid AND k.contype='p' ORDER BY pos),
          (SELECT jsonb_object_agg(attname, format_type(atttypid, atttypmod))
           FROM pg_attribute WHERE attrelid=c.oid AND attnum>0 AND NOT attisdropped),
          ARRAY(SELECT attname FROM pg_attribute WHERE attrelid=c.oid AND attnum>0
                AND (attnotnull OR attgenerated<>'' OR attidentity<>'') ORDER BY attnum),
          ARRAY(SELECT DISTINCT a.attname FROM pg_attribute a JOIN pg_constraint k
                ON (k.conrelid=a.attrelid AND a.attnum=ANY(k.conkey) AND k.contype IN ('p','f'))
                OR (k.confrelid=a.attrelid AND a.attnum=ANY(k.confkey))
                WHERE a.attrelid=c.oid ORDER BY a.attname),
          ARRAY(SELECT tgname FROM pg_trigger WHERE tgrelid=c.oid
                AND NOT tgisinternal AND tgenabled<>'D' ORDER BY tgname),
          c.relkind<>'r' OR c.relispartition OR c.relhassubclass OR c.relrowsecurity
          OR c.relhasrules OR EXISTS (SELECT FROM pg_inherits WHERE inhrelid=c.oid)
          OR EXISTS (SELECT FROM pg_trigger WHERE tgrelid=c.oid AND tgisinternal
                     AND tgenabled NOT IN ('O','A'))
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname=%s AND c.relkind IN ('r','p','f') ORDER BY c.relname
    """, (schema,)):
        tables[name] = Table(*fields)
    edges = [Edge(*row) for row in db.execute("""
        SELECT k.conname, p.relname, c.relname,
          ARRAY(SELECT attname FROM unnest(k.conkey) WITH ORDINALITY AS x(num,pos)
                JOIN pg_attribute a ON a.attrelid=c.oid AND a.attnum=x.num ORDER BY pos),
          ARRAY(SELECT attname FROM unnest(k.confkey) WITH ORDINALITY AS x(num,pos)
                JOIN pg_attribute a ON a.attrelid=p.oid AND a.attnum=x.num ORDER BY pos),
          CASE k.confdeltype WHEN 'a' THEN 'NO ACTION' WHEN 'r' THEN 'RESTRICT'
            WHEN 'c' THEN 'CASCADE' WHEN 'n' THEN 'SET NULL' ELSE 'SET DEFAULT' END,
          k.condeferrable, c.relnamespace<>p.relnamespace
        FROM pg_constraint k JOIN pg_class p ON p.oid=k.confrelid
        JOIN pg_class c ON c.oid=k.conrelid JOIN pg_namespace n ON n.oid=p.relnamespace
        WHERE k.contype='f' AND n.nspname=%s ORDER BY p.relname, c.relname, k.conname
    """, (schema,))]
    return Graph(schema, tables, edges)
