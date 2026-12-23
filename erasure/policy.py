from datetime import date, datetime, timedelta, timezone
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path

from . import Unsafe
from .plan import discover, keys, match, q, related


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise Unsafe("Duplicate policy key. Define each setting once.")
    return obj


def load(path):
    return json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique)


def validate(policy):
    if (not isinstance(policy, dict) or set(policy) - {"schema", "root", "tables", "timing"}
            or not isinstance(policy.get("tables"), dict)
            or not all(isinstance(policy.get(k), str) and policy[k] for k in ("schema", "root"))):
        raise Unsafe("Use schema, root, tables and optional timing in the policy.")
    timing = policy.get("timing", {})
    if (not isinstance(timing, dict) or set(timing) - {"notice_hours", "minimum_log_days"}
            or any(type(v) is not int or not 1 <= v <= 36500 for v in timing.values())):
        raise Unsafe("Set notice_hours and minimum_log_days to positive integers up to 36500.")
    fields = {"delete": set(), "skip": set(), "retain": {"reason", "until"},
              "anonymize": {"columns"}}
    for name, rule in policy["tables"].items():
        action = rule.get("action") if isinstance(rule, dict) else None
        if (not isinstance(action, str) or action not in fields
                or set(rule) - {"action", "processed_at"} != fields[action]):
            raise Unsafe(f"{name} has an invalid rule. Check the action and its required fields.")
        if "processed_at" in rule and not isinstance(rule["processed_at"], str):
            raise Unsafe(f"{name} needs a processing timestamp column name.")
        if action == "anonymize":
            columns = rule["columns"]
            if (not isinstance(columns, list) or not columns
                    or not all(isinstance(c, str) for c in columns) or len(columns) != len(set(columns))):
                raise Unsafe(f"{name} needs a list of distinct columns to anonymize.")
        if action == "retain":
            try:
                date.fromisoformat(rule["until"])
            except (ValueError, TypeError):
                raise Unsafe(f"{name} needs an expiry date in YYYY-MM-DD format.") from None
            if not isinstance(rule["reason"], str) or not rule["reason"].strip():
                raise Unsafe(f"{name} needs a legal retention reason.")


def timestamp(value):
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo:
            return parsed
    except (TypeError, ValueError):
        pass
    raise Unsafe("Use an ISO timestamp with a timezone for both notice and inactivity deadline.")


def has_data(rule):
    return " OR ".join(f"{q('t', col)} IS NOT NULL" for col in rule["columns"])


def build(db, policy, subject, request, notice=None, due=None):
    validate(policy)
    rules = policy["tables"]
    timing = policy.get("timing", {})
    plan = discover(db, policy["schema"], policy["root"], subject, [policy, request, notice, due])
    graph = plan.graph
    block = plan.blockers.append
    now = db.execute("SELECT clock_timestamp()").fetchone()[0].astimezone(timezone.utc)
    if notice is not None or due is not None:
        start, end = timestamp(notice), timestamp(due)
        hours = timing.get("notice_hours", 48)
        if end - start < timedelta(hours=hours) or now < end:
            block(f"Inactivity deadline must have passed with at least {hours} hours of notice.")
    dependencies = {}
    for name, count in plan.counts.items():
        plan.changes[name] = 0
        rule = rules.get(name)
        if not rule:
            block(f"{name} has no policy. Classify it before execution.")
            continue
        table = graph.tables[name]
        action = rule["action"]
        if action == "retain" and count and date.fromisoformat(rule["until"]) <= now.date():
            block(f"{name} retention expired. Review the legal basis and update the rule.")
        for col in rule.get("columns", []):
            if col not in table.columns or col in table.required or col in table.protected:
                block(f"{name}.{col} must be nullable, writable and outside all keys.")
        if "processed_at" in rule:
            col = rule["processed_at"]
            if table.columns.get(col) != "timestamp with time zone":
                block(f"{name}.{col} must be a timestamptz processing date.")
            elif count and action in ("delete", "anonymize"):
                cutoff = now - timedelta(days=timing.get("minimum_log_days", 366))
                if db.execute(f"SELECT FROM {q(graph.schema, name)} t JOIN {keys(table)} k "
                              f"ON {match(table)} WHERE {q('t', col)} IS NULL OR "
                              f"{q('t', col)} > %s LIMIT 1", (cutoff,)).fetchone() is not None:
                    block(f"{name} has undated or unexpired records. Respect minimum log retention.")
        if count and action in ("delete", "anonymize"):
            if action == "delete":
                plan.changes[name] = count
            elif all(col in table.columns for col in rule["columns"]):
                plan.changes[name] = db.execute(
                    f"SELECT count(*) FROM {q(graph.schema, name)} t JOIN {keys(table)} k "
                    f"ON {match(table)} WHERE {has_data(rule)}").fetchone()[0]
            dependencies[name] = set()
            if table.triggers:
                block(f"{name} has enabled triggers ({', '.join(table.triggers)}). Review side effects.")
    for edge in graph.edges:
        if (edge.external or edge.parent not in dependencies
                or rules[edge.parent]["action"] != "delete" or not plan.counts[edge.child]):
            continue
        if db.execute(f"SELECT 1 {related(graph, edge)} LIMIT 1").fetchone() is None:
            continue
        if edge.on_delete not in ("RESTRICT", "NO ACTION"):
            block(f"{edge.name} uses {edge.on_delete}. Remove implicit writes before deleting parents.")
        elif rules.get(edge.child, {}).get("action") != "delete":
            block(f"{edge.name} ({edge.on_delete}) keeps {edge.child} linked to deleted {edge.parent}. "
                  "Review retention or anonymize the parent.")
        elif edge.child != edge.parent and not (edge.deferrable and edge.on_delete == "NO ACTION"):
            dependencies[edge.parent].add(edge.child)
    try:
        plan.order = list(TopologicalSorter({k: sorted(v) for k, v in dependencies.items()}).static_order())
    except CycleError:
        block("Immediate foreign-key cycle. Use deferrable NO ACTION edges or a non-delete policy.")
    return plan
