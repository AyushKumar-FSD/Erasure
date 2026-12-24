"""Single-process visitor demo. All browser sessions own disposable databases."""
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass, field
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
import json
import logging
import os
import re
import secrets
from threading import Event, Lock, Thread
from time import monotonic

import psycopg

from erasure import Unsafe, policy
from . import require_demo
from .isolated import private_cluster
from .web import ASSETS, HERE, ROUTES, run

IDLE_SECONDS = 20 * 60
MAX_SESSIONS = 12
EXPIRED = "Demo expired or reset. Reload to start a fresh session."


class Rejected(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def limit(times, maximum):
    now = monotonic()
    while times and times[0] <= now - 60:
        times.popleft()
    if len(times) >= maximum:
        raise Rejected(429, "Demo request limit reached. Wait one minute and retry.")
    times.append(now)


@dataclass
class Visitor:
    name: str
    password: str = field(repr=False)
    csrf: str = field(default_factory=lambda: secrets.token_urlsafe(32), repr=False)
    touched: float = field(default_factory=monotonic)
    calls: deque = field(default_factory=deque)
    active: bool = False
    plans: int = 0


class Sessions:
    def __init__(self, databases):
        self.databases = databases
        self.visitors = {}
        self.lock = Lock()
        self.allocations = deque()
        self.requests = deque()

    def cleanup(self):
        with self.lock:
            for key, visitor in list(self.visitors.items()):
                if not visitor.active and monotonic() - visitor.touched >= IDLE_SECONDS:
                    self.databases.drop(visitor.name)
                    del self.visitors[key]

    def start(self, key):
        self.cleanup()
        with self.lock:
            limit(self.requests, 360)
            if key not in self.visitors:
                if len(self.visitors) >= MAX_SESSIONS:
                    raise Rejected(503, "All demo sessions are busy. Try again later.")
                limit(self.allocations, 12)
                key = secrets.token_urlsafe(32)
                self.visitors[key] = Visitor(*self.databases.create())
            visitor = self.visitors[key]
            visitor.touched = monotonic()
            return key, visitor.csrf

    @contextmanager
    def claim(self, key, csrf):
        # Keep one visitor's reset, cleanup and SQL mutually exclusive.
        with self.lock:
            limit(self.requests, 360)
            visitor = self.visitors.get(key)
            if not visitor or monotonic() - visitor.touched >= IDLE_SECONDS:
                raise Rejected(401, EXPIRED)
            if not csrf.isascii() or not secrets.compare_digest(csrf, visitor.csrf):
                raise Rejected(403, EXPIRED)
            if visitor.active:
                raise Rejected(409, "Another request is running in this session. Retry shortly.")
            limit(visitor.calls, 60)
            visitor.active = True
        try:
            yield visitor
        finally:
            with self.lock:
                visitor.touched = monotonic()
                visitor.active = False

    def reset(self, key, visitor):
        with self.lock:
            limit(self.allocations, 12)
        self.databases.seed(visitor.name, reset=True)
        with self.lock:
            self.visitors[key] = Visitor(visitor.name, visitor.password)

    def dispatch(self, key, csrf, route, body):
        with self.claim(key, csrf) as visitor:
            if route == "reset":
                if body != {"confirm": "RESET"}:
                    raise Rejected(400, "Confirm reset of your own demo.")
                with self.databases.connect(visitor.name, visitor.password) as db:
                    require_demo(db)
                self.reset(key, visitor)
                return {"reset": True}
            if route == "plan":
                if visitor.plans >= 100:
                    raise Rejected(429, "This session reached 100 plans. Reset your demo to continue.")
                visitor.plans += 1
            with self.databases.connect(visitor.name, visitor.password) as db:
                return run(db, route, body)


class Application:
    def __init__(self, sessions, origin):
        self.sessions = sessions
        self.origin = origin
        self.host = origin.split("://")[1]
        self.secure = origin.startswith("https://")
        self.cookie = "__Host-erasure" if self.secure else "erasure_playground"

    def handle(self, env, headers):
        if env.get("HTTP_HOST") != self.host:
            raise Rejected(403, "Open the configured demo address.")
        path = env["PATH_INFO"]
        if env["REQUEST_METHOD"] == "GET":
            if path == "/health":
                return {"ready": True}
            asset = "index.html" if path == "/" else path.removeprefix("/")
            if asset not in ASSETS:
                raise Rejected(404, "Page not found.")
            headers.append(("Content-Type", ASSETS[asset]))
            page = (HERE / "dashboard" / asset).read_bytes()
            if asset == "index.html":
                page = page.replace(b'<html lang="en">', b'<html lang="en" data-isolated>')
            return page

        if (env["REQUEST_METHOD"] != "POST" or env.get("HTTP_ORIGIN") != self.origin
                or env.get("CONTENT_TYPE", "").split(";")[0].lower() != "application/json"):
            raise Rejected(403, "Use the demo website to make this request.")
        route = path.removeprefix("/api/")
        if path != "/api/" + route or route not in (*ROUTES, "session", "reset"):
            raise Rejected(404, "Unknown operation.")
        size = int(env.get("CONTENT_LENGTH") or 0)
        if not 1 <= size <= 1024:
            raise Rejected(400, "Invalid request size.")
        body = json.loads(env["wsgi.input"].read(size), object_pairs_hook=policy.unique)
        cookie = SimpleCookie(env.get("HTTP_COOKIE", "")).get(self.cookie)
        key = cookie.value if cookie else ""
        if route == "session":
            if body != {}:
                raise Rejected(400, "Reload to open a demo session.")
            key, csrf = self.sessions.start(key)
            flags = "Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if self.secure else "")
            headers.append(("Set-Cookie", f"{self.cookie}={key}; {flags}"))
            return {"csrf": csrf, "idleMinutes": IDLE_SECONDS // 60}
        return self.sessions.dispatch(key, env.get("HTTP_X_DEMO_CSRF", ""), route, body)

    def __call__(self, env, start_response):
        headers = [("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                   ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy",
                    "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
                    "base-uri 'none'; form-action 'none'; object-src 'none'")]
        status = 200
        try:
            result = self.handle(env, headers)
        except Rejected as exc:
            status, result = exc.status, {"error": str(exc)}
        except Unsafe as exc:
            status, result = 409, {"error": str(exc)}
        except (ValueError, TypeError, RecursionError, CookieError):
            status, result = 400, {"error": "Invalid request. Reload and retry."}
        except (psycopg.Error, OSError):
            status, result = 503, {"error": "Demo database unavailable. Check the ledger before retrying."}
        if not isinstance(result, bytes):
            headers.append(("Content-Type", "application/json"))
            result = json.dumps(result, default=str).encode()
        start_response(f"{status} {HTTPStatus(status).phrase}", headers)
        return [result]


def sweep(sessions, stop):
    while not stop.wait(30):
        try:
            sessions.cleanup()
        except psycopg.Error:
            logging.error("Session cleanup failed. Will retry in 30 seconds.")


def main():
    if os.getenv("ERASURE_PUBLIC_DEMO") != "1":
        raise SystemExit("Set ERASURE_PUBLIC_DEMO=1 to start the disposable demo.")
    port = int(os.getenv("PORT", "8766"))
    origin = os.getenv("ERASURE_DEMO_ORIGIN")
    if not origin and os.getenv("RENDER_EXTERNAL_HOSTNAME"):
        origin = "https://" + os.environ["RENDER_EXTERNAL_HOSTNAME"]
    if origin and not re.fullmatch(r"https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?", origin):
        raise SystemExit("Use one HTTPS demo origin without a path or trailing slash.")
    from waitress import serve

    host = "0.0.0.0" if origin else "127.0.0.1"
    origin = origin or f"http://127.0.0.1:{port}"
    with private_cluster() as databases:
        sessions = Sessions(databases)
        stop = Event()
        worker = Thread(target=sweep, args=(sessions, stop), daemon=True)
        worker.start()
        try:
            print(f"Isolated Erasure demo at {origin}", flush=True)
            serve(Application(sessions, origin), host=host, port=port, threads=4,
                  connection_limit=64, channel_timeout=30, max_request_body_size=2048,
                  max_request_header_size=16384, expose_tracebacks=False)
        finally:
            stop.set()
            worker.join()


if __name__ == "__main__":
    main()
