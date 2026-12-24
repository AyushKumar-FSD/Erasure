"""Loopback-only dashboard for the synthetic demo websites."""
from datetime import datetime, timezone
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
import webbrowser

import psycopg

from erasure import Unsafe, audit, policy, report
from erasure.executor import begin, dry_run, execute
from erasure.plan import closure, cols, keys, match, q
from erasure.scan import scan
from . import SITES, prepare, require_demo

HERE = Path(__file__).parent
ASSETS = {"index.html": "text/html; charset=utf-8", "app.js": "text/javascript; charset=utf-8",
          "style.css": "text/css; charset=utf-8", "inter-latin-wght-normal.woff2": "font/woff2",
          "studio.js": "text/javascript; charset=utf-8", "studio.css": "text/css; charset=utf-8",
          **{f"{site}.svg": "image/svg+xml" for site in SITES}}
ROUTES = {"preview": {"customer"}, "plan": {"customer", "verified"},
          "execute": {"customer", "hash"}, "history": set(), "scan": set()}


def history(db):
    with db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        chain = audit.verify(db)
        requests = db.execute("""
            SELECT id, received, verified, planned, executed, proven, plan_hash
            FROM erasure_meta.requests ORDER BY received DESC
        """)
        fields = [field.name for field in requests.description]
        ledger = [dict(zip(fields, row)) for row in requests]
        proofs = db.execute("SELECT seq, previous, payload, hash FROM erasure_meta.proof ORDER BY seq DESC")
        return {"ledger": ledger, "proofs": [dict(seq=n, previous=p, payload=r, hash=h)
                                            for n, p, r, h in proofs], "chain": chain}


def examples(db, plan, subject):
    # Keep synthetic samples separate from the downloadable report and proof.
    graph = plan.graph
    rows = {}
    with db.transaction(force_rollback=True):
        begin(db)
        closure(db, graph, "customers", subject)
        for name, table in graph.tables.items():
            target = q(graph.schema, name)
            sample = []
            if name in plan.counts:
                sample = [row for row, in db.execute(
                    f"SELECT to_jsonb(t) FROM {target} t JOIN {keys(table)} k ON {match(table)} "
                    f"ORDER BY {cols('t', table.pk)} LIMIT 3")]
            rows[name] = {"columns": table.columns, "required": table.required, "rows": sample,
                          "total": db.execute(f"SELECT count(*) FROM {target}").fetchone()[0]}
    return rows


def directory(db):
    sites = {}
    for site, brand in SITES.items():
        tables = dict(db.execute("""
            SELECT oid, relname FROM pg_class WHERE relnamespace=to_regnamespace(%s) AND relkind='r'
        """, (site,)))
        if tables:
            count = db.execute(f"SELECT count(*) FROM {q(site, 'customers')}").fetchone()[0]
            sites[site] = {"brand": brand, "tables": tables, "customers": count}
    return sites


def run(db, route, body):
    require_demo(db)
    if not isinstance(body, dict) or set(body) - {"site"} != ROUTES[route]:
        raise Unsafe("Invalid request. Reload the dashboard and try again.")
    site = body.get("site", "wallet")
    if not isinstance(site, str) or site not in SITES:
        raise Unsafe("Choose one of the listed demo websites.")
    if route == "history":
        return history(db)
    if route == "scan":
        return {"hits": scan(db, site), "at": datetime.now(timezone.utc).isoformat()}

    rules = policy.load(HERE / ("policy.json" if site == "wallet" else f"{site}.json"))
    if rules.get("schema") != site or rules.get("root") != "customers":
        raise Unsafe("Restore the selected website's customer policy.")
    root = q(site, "customers")
    customers = [{"id": key, "name": name} for key, name in db.execute(
        f"SELECT id, display_name FROM {root} ORDER BY display_name IS NULL, id")]
    key = body["customer"]
    if route == "preview" and key is None and customers:
        key = customers[0]["id"]
    if type(key) is not int or key not in {c["id"] for c in customers}:
        raise Unsafe("Customer not found. Choose a customer from the demo database.")
    subject = [str(key)]
    result = None
    if route == "preview":
        # A view should never create a ledger entry or a usable confirmation hash.
        with db.transaction(force_rollback=True):
            begin(db)
            plan = policy.build(db, rules, subject, "preview")
    elif route == "plan":
        if body["verified"] is not True:
            raise Unsafe("Confirm identity verification before generating a plan.")
        plan = dry_run(db, rules, subject, verified=True)
    else:
        confirmation = body["hash"]
        if not isinstance(confirmation, str) or not re.fullmatch("[0-9a-f]{64}", confirmation):
            raise Unsafe("Enter the complete SHA-256 hash from the reviewed plan.")
        result = execute(db, rules, subject, confirmation)
        plan = result.plan

    try:
        with db.transaction():
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            chain = audit.verify(db, result.proof[1] if result else None)
        hits = scan(db, site) if result else None
        data = report.snapshot(plan, rules, result, chain, hits)
        samples = examples(db, plan, subject)
        if route == "preview":
            data["hash"] = None
        if result:
            for customer in customers:
                if customer["id"] == key:
                    customer["name"] = samples["customers"]["rows"][0]["display_name"]
        return {"customer": key, "customers": customers, "record": data,
                "sites": directory(db), "samples": samples,
                "report": report.render(data) if route != "preview" else None,
                "timing": rules.get("timing", {}), "version": db.info.parameter_status("server_version")}
    except (Unsafe, psycopg.Error, OSError):
        if result:
            raise Unsafe("Erasure committed. Check the proof log and rerun the residue scan.") from None
        raise


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, content_type="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "Use the local dashboard address."})
        asset = "index.html" if self.path == "/" else self.path[1:]
        if asset not in ASSETS:
            return self.reply(404, {"error": "Page not found."})
        self.reply(200, (HERE / "dashboard" / asset).read_bytes(), ASSETS[asset])

    def do_POST(self):
        if (not self.allowed() or self.headers.get("Origin") != "http://" + self.headers["Host"]
                or self.headers.get_content_type() != "application/json"):
            return self.reply(403, {"error": "Open the dashboard at its local address."})
        route = self.path.removeprefix("/api/")
        if route not in ROUTES or self.path != "/api/" + route:
            return self.reply(404, {"error": "Unknown operation."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= 1024:
                raise ValueError
            body = json.loads(self.rfile.read(size), object_pairs_hook=policy.unique)
            with psycopg.connect(self.server.dsn, autocommit=True, connect_timeout=4) as db:
                data = run(db, route, body)
        except (ValueError, TypeError, OSError):
            return self.reply(400, {"error": "Check the request and the demo policy file."})
        except Unsafe as exc:
            return self.reply(409, {"error": str(exc)})
        except psycopg.Error:
            return self.reply(503, {"error": "Database unavailable or busy. Check the ledger before retrying."})
        self.reply(200, data)


def server(dsn, port=8765):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.dsn = dsn
    return httpd


def main():
    url = "http://127.0.0.1:8765/"
    launch = "--open" in sys.argv
    if launch:
        # A second double-click should open the existing dashboard without restarting PostgreSQL.
        client = HTTPConnection("127.0.0.1", 8765, timeout=2)
        try:
            client.request("GET", "/")
            if client.getresponse().read(8192) == (HERE / "dashboard/index.html").read_bytes():
                webbrowser.open(url)
                return
            raise SystemExit("Port 8765 is in use by another app. Close it and try again.")
        except (ConnectionRefusedError, TimeoutError):
            pass
        except (HTTPException, OSError) as exc:
            raise SystemExit("Cannot open the local dashboard. Check port 8765 and retry.") from exc
        finally:
            client.close()
    try:
        with server(prepare()) as httpd:
            print(f"Erasure dashboard at {url}  (Ctrl+C to stop)", flush=True)
            if launch:
                webbrowser.open(url)
            httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, psycopg.Error) as exc:
        raise SystemExit(f"Could not start the dashboard. Check PostgreSQL and port 8765 ({type(exc).__name__}).")


if __name__ == "__main__":
    main()
