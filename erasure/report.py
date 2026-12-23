from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path


def snapshot(plan, policy, result, chain, hits):
    graph = plan.graph
    tables = []
    for name, table in graph.tables.items():
        rule = policy["tables"].get(name, {})
        tables.append({
            "name": name, "oid": table.oid, "key": table.pk, "triggers": table.triggers,
            "before": plan.counts.get(name), "after": result.after.get(name) if result else None,
            "changed": plan.changes.get(name), "rule": rule,
        })
    return {
        "schema": graph.schema, "root": policy["root"], "tables": tables,
        "edges": [asdict(e) for e in graph.edges], "blockers": plan.blockers,
        "hash": plan.hash, "executed": bool(result), "proof": result.proof if result else None,
        "chain": chain, "hits": hits, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def render(data):
    template = Path(__file__).with_name("report.html").read_text(encoding="utf8")
    payload = json.dumps(data, allow_nan=False).replace("<", "\\u003c")
    return template.replace("__REPORT_DATA__", payload)


def write(path, plan, policy, result, chain, hits):
    path.write_text(render(snapshot(plan, policy, result, chain, hits)), encoding="utf8")
