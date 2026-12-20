from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path


def write(path, plan, policy, result, chain, hits):
    graph = plan.graph
    tables = []
    for name, table in graph.tables.items():
        rule = policy["tables"].get(name, {})
        tables.append({
            "name": name, "oid": table.oid, "key": table.pk, "triggers": table.triggers,
            "before": plan.counts.get(name), "after": result.after.get(name) if result else None,
            "changed": plan.changes.get(name), "rule": rule,
        })
    data = {
        "schema": graph.schema, "root": policy["root"], "tables": tables,
        "edges": [asdict(e) for e in graph.edges], "blockers": plan.blockers,
        "hash": plan.hash, "executed": bool(result), "proof": result.proof if result else None,
        "chain": chain, "hits": hits, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    template = Path(__file__).with_name("report.html").read_text(encoding="utf8")
    payload = json.dumps(data, allow_nan=False).replace("<", "\\u003c")
    path.write_text(template.replace("__REPORT_DATA__", payload), encoding="utf8")
