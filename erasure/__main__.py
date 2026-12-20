import argparse
from getpass import getpass
import json
import os
from pathlib import Path
import sys

import psycopg

from . import Unsafe, audit
from .executor import dry_run, execute, initialize
from .policy import load, validate
from .report import write
from .scan import scan


def heading(text):
    if sys.stdout.isatty() and "NO_COLOR" not in os.environ:
        return f"\033[1;36m{text}\033[0m"
    return text


def show(plan, rules, result):
    state = "COMMITTED" if result else "BLOCKED" if plan.blockers else "DRY RUN"
    print(heading(f"\nERASURE   /   {state}   /   {plan.graph.schema}"))
    width = max(16, *map(len, plan.counts))
    print(f"\n{'TABLE':<{width}}  {'ACTION':<11} {'BEFORE':>8} {'CHANGE':>8} {'AFTER':>8}")
    print("-" * (width + 40))
    for name, count in plan.counts.items():
        rule = rules.get(name, {})
        action = rule.get("action", "unclassified")
        after = result.after[name] if result else "-"
        print(f"{name:<{width}}  {action:<11} {count:>8} {plan.changes[name]:>8} {after:>8}")
        if action == "retain":
            print(f"  Until {rule['until']}  {rule['reason']}")
        if action == "anonymize":
            print("  Clear " + ", ".join(rule["columns"]))
    print("\nPlan SHA-256  " + plan.hash)
    for blocker in plan.blockers:
        print("  BLOCKED  " + blocker)
    if not result and not plan.blockers:
        print("Review the plan. Repeat with --confirm HASH in place of --verified to execute.")


def chain(db, anchor=None):
    with db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        status = audit.verify(db, anchor)
    print(f"Proof chain  {status[0]} verified entries" if status[0] else "Proof chain  empty")
    if status[0]:
        print("Head         " + status[1])
    return status


def residues(db, schema):
    hits = scan(db, schema)
    print(heading("\nFORMAT SCAN   /   whole schema, all subjects"))
    if not hits:
        print("No matching formats found.")
    for name, counts in hits.items():
        print(f"  {name:<20} " + "  ".join(f"{k} {v}" for k, v in counts.items() if v))
    return hits


def ledger(db):
    print(heading("REQUEST                                STATE      LAST EVENT (UTC)"))
    rows = db.execute("""
        SELECT id, CASE WHEN proven IS NOT NULL THEN 'proven' WHEN executed IS NOT NULL THEN 'executed'
                 WHEN planned IS NOT NULL THEN 'planned' WHEN verified IS NOT NULL THEN 'verified'
                 ELSE 'received' END, coalesce(proven,executed,planned,verified,received) AT TIME ZONE 'GMT'
        FROM erasure_meta.requests ORDER BY received DESC
    """)
    if not rows.rowcount:
        print("No requests recorded yet.")
    for request, state, instant in rows:
        print(f"{request}   {state:<10} {instant:%Y-%m-%d %H:%M:%S}")


def main():
    parser = argparse.ArgumentParser(description="Plan a PostgreSQL erasure. Dry run unless confirmed.")
    parser.add_argument("command", choices=["plan", "init", "verify", "ledger", "scan"],
                        nargs="?", default="plan")
    parser.add_argument("--demo", action="store_true", help="use only the isolated local demo")
    parser.add_argument("--policy", type=Path, help="JSON policy path")
    parser.add_argument("--key", nargs="+", help="primary key in column order, omitted for a private prompt")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--verified", action="store_true", help="attest external identity verification")
    group.add_argument("--confirm", help="execute a previously reviewed full plan hash")
    parser.add_argument("--notice-at", help="inactivity notice timestamp with zone")
    parser.add_argument("--due-at", help="inactivity deadline with zone")
    parser.add_argument("--anchor", help="require a previously saved proof hash during verify")
    parser.add_argument("--report", type=Path, help="offline HTML path, defaults to erasure-report.html")
    args = parser.parse_args()
    if args.command != "plan" and any((args.key, args.verified, args.confirm is not None, args.report,
                                      args.notice_at, args.due_at)):
        parser.error("Subject and confirmation options apply only to plan.")
    if args.anchor and args.command != "verify":
        parser.error("Use --anchor with verify.")
    if args.confirm is not None and (args.notice_at or args.due_at):
        parser.error("Confirmation uses the notice and deadline recorded during planning.")
    if args.report and args.report.suffix.lower() != ".html":
        parser.error("Choose an .html report path.")
    committed = False
    try:
        if args.demo:
            dsn = Path(".demo/dsn").read_text()
        else:
            dsn = os.getenv("ERASURE_DSN")
            if not dsn:
                raise Unsafe("Set ERASURE_DSN or start the sample and pass --demo.")
        with psycopg.connect(dsn, autocommit=True, connect_timeout=5) as db:
            if args.command == "init":
                initialize(db)
                print("Request ledger and proof tables ready.")
                return 0
            if args.command == "verify":
                chain(db, args.anchor)
                return 0
            if args.command == "ledger":
                ledger(db)
                return 0
            path = args.policy or (Path("demo/policy.json") if args.demo else None)
            if path is None:
                raise Unsafe("Pass --policy with the path to a reviewed JSON policy.")
            policy = load(path)
            if args.command == "scan":
                validate(policy)
                residues(db, policy["schema"])
                return 0
            subject = args.key or json.loads(getpass("Primary key as a JSON array of strings (hidden): "))
            if not isinstance(subject, list) or not all(isinstance(s, str) for s in subject):
                raise Unsafe("Enter a JSON array of strings in primary key order.")
            result = None
            if args.confirm is None:
                plan = dry_run(db, policy, subject, verified=args.verified,
                               notice=args.notice_at, due=args.due_at)
            else:
                result = execute(db, policy, subject, args.confirm)
                committed = True
                plan = result.plan
            show(plan, policy["tables"], result)
            status = chain(db, result.proof[1] if result else None)
            hits = residues(db, policy["schema"]) if result else None
            output = args.report or Path("erasure-report.html")
            write(output, plan, policy, result, status, hits)
            print(f"\nReport       {output.resolve()}")
            return 2 if plan.blockers else 0
    except Unsafe as exc:
        message = str(exc)
    except (OSError, ValueError, KeyError, EOFError):
        message = "Check the input, policy and report paths. For the sample, run python -m demo first."
    except psycopg.Error as exc:
        code = exc.sqlstate or "connection"
        message = (f"PostgreSQL error ({code}). Check the connection, key types, locks and permissions. "
                   "Run init once and review the ledger before retrying.")
    prefix = "COMMITTED. Check verify and scan before retrying. " if committed else ""
    print(f"Erasure failed. {prefix}{message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
