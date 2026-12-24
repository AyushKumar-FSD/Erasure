from http.client import HTTPConnection
import json
from threading import Thread
from time import monotonic
from wsgiref.simple_server import make_server

import psycopg
import pytest

from demo.isolated import private_cluster
from demo.public import Application, IDLE_SECONDS, Sessions, main
from demo.web import run
from erasure import Unsafe


class Browser:
    def __init__(self, port):
        self.port = port
        self.origin = f"http://127.0.0.1:{port}"
        self.cookie = ""
        self.csrf = ""

    def post(self, route, status=200, *, headers=None, **body):
        client = HTTPConnection("127.0.0.1", self.port, timeout=120)
        try:
            client.request("POST", "/api/" + route, json.dumps(body), {
                "Content-Type": "application/json", "Origin": self.origin,
                "Cookie": self.cookie, "X-Demo-CSRF": self.csrf, **(headers or {})})
            response = client.getresponse()
            result = json.loads(response.read())
            assert response.status == status, result.get("error")
            if route == "session" and status == 200:
                cookie = response.getheader("Set-Cookie")
                assert "HttpOnly" in cookie and "SameSite=Strict" in cookie
                self.cookie = cookie.split(";")[0]
                self.csrf = result["csrf"]
            return result
        finally:
            client.close()


@pytest.fixture(scope="module")
def playground():
    with private_cluster() as cluster:
        sessions = Sessions(cluster)
        with make_server("127.0.0.1", 0, None) as server:
            port = server.server_port
            server.set_app(Application(sessions, f"http://127.0.0.1:{port}"))
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                yield sessions, port
            finally:
                server.shutdown()
                worker.join()


def test_real_execution_isolation_and_reset(playground, monkeypatch):
    sessions, port = playground
    first, second = Browser(port), Browser(port)
    first.post("session")
    second.post("session")
    key = first.cookie.split("=")[1]
    original = sessions.visitors[key]
    shop = {"site": "shop", "customer": 201}
    initial = first.post("preview", **shop)
    assert initial["record"]["hash"] is None
    assert first.post("history")["ledger"] == []
    assert original.password not in json.dumps(initial)
    dry = first.post("plan", verified=True, **shop)
    confirmation = dry["record"]["hash"]
    assert first.post("preview", **shop)["samples"] == initial["samples"]
    second.post("execute", 409, hash=confirmation, **shop)
    first.post("execute", 409, hash="0"*64, **shop)
    first.post("execute", 403, hash=confirmation, headers={"X-Demo-CSRF": second.csrf}, **shop)
    first.post("reset", 403, confirm="RESET", headers={"Origin": "https://other.invalid"})
    first.post("reset", 403, confirm="RESET", headers={"X-Demo-CSRF": ""})
    first.post("reset", 400, confirm="RESET", database="postgres")
    first.post("reset", 400)
    Browser(port).post("reset", 401, confirm="RESET")
    with sessions.claim(key, first.csrf):
        first.post("reset", 409, confirm="RESET")
    pool = sessions.databases
    with pool.connect(original.name, original.password) as db:
        assert db.execute("SELECT count(*) FROM shop.addresses WHERE customer=201").fetchone() == (2,)
        assert not db.execute("SELECT rolcreatedb OR rolsuper FROM pg_roles WHERE rolname=current_user").fetchone()[0]
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("DELETE FROM erasure_meta.demo_identity")
    result = first.post("execute", hash=confirmation, **shop)
    assert result["record"]["executed"]
    with pool.connect(original.name, original.password) as db:
        assert db.execute("SELECT count(*) FROM shop.addresses WHERE customer=201").fetchone() == (0,)
        assert db.execute("SELECT email FROM shop.customers WHERE id=201").fetchone() == (None,)
    assert result["record"]["hits"] == first.post("scan", site="shop")["hits"]
    audit = first.post("history")
    assert audit["chain"] == result["record"]["proof"]
    assert audit["ledger"][0]["proven"] and "linen+201" not in json.dumps(audit)
    assert second.post("preview", **shop)["samples"] == initial["samples"]
    assert second.post("history")["ledger"] == []
    second_plan = second.post("plan", verified=True, **shop)["record"]["hash"]
    first.post("execute", 409, hash=confirmation, **shop)
    # An error after dropping the old schemas must preserve the records and proof.
    def broken_seed(db):
        raise Unsafe("Seed failed")

    with monkeypatch.context() as patch:
        patch.setattr("demo.isolated.seed_sites", broken_seed)
        first.post("reset", 409, confirm="RESET")
    assert first.post("history") == audit
    assert first.post("preview", **shop)["samples"]["addresses"]["rows"] == []
    first.post("reset", confirm="RESET")
    assert sessions.visitors[key].name == original.name
    first.post("history", 403)
    first.post("session")
    assert first.post("preview", **shop)["samples"] == initial["samples"]
    assert first.post("history") == {"chain": [0, "0"*64], "ledger": [], "proofs": []}
    first.post("execute", 409, hash=confirmation, **shop)
    assert second.post("history")["ledger"][0]["plan_hash"] == second_plan
    assert second.post("execute", **shop, hash=second_plan)["record"]["proof"][0] == 1
    assert first.post("history")["ledger"] == []
    fresh = first.post("plan", verified=True, **shop)["record"]["hash"]
    first.post("execute", **shop, hash=fresh)
    assert first.post("history")["chain"][0] == 1


def test_expiry_and_limits(playground):
    sessions, port = playground
    browser = Browser(port)
    browser.post("session")
    key = browser.cookie.split("=")[1]
    visitor = sessions.visitors[key]
    visitor.calls.extend([monotonic()] * 60)
    browser.post("history", 429)
    visitor.calls.clear()
    with sessions.claim(key, browser.csrf):
        visitor.touched -= IDLE_SECONDS + 1
        sessions.cleanup()
        assert key in sessions.visitors
    visitor.touched -= IDLE_SECONDS + 1
    browser.post("history", 401)
    sessions.cleanup()
    assert visitor.name not in sessions.databases.owned
    assert key not in sessions.visitors
    with pytest.raises(Unsafe):
        sessions.databases.drop("postgres")


def test_refuse_non_demo_and_unconfigured_host(db, monkeypatch):
    monkeypatch.delenv("ERASURE_PUBLIC_DEMO", raising=False)
    with pytest.raises(SystemExit, match="ERASURE_PUBLIC_DEMO"):
        main()
    monkeypatch.setenv("ERASURE_PUBLIC_DEMO", "1")
    monkeypatch.setenv("ERASURE_DEMO_ORIGIN", "http://untrusted.example")
    with pytest.raises(SystemExit, match="HTTPS"):
        main()
    monkeypatch.setenv("PGHOSTADDR", "192.0.2.1")
    with pytest.raises(Unsafe, match="PGHOSTADDR"):
        with private_cluster():
            pytest.fail("Unexpected connection")
    with db.transaction(force_rollback=True):
        db.execute("CREATE SCHEMA IF NOT EXISTS erasure_meta")
        db.execute("DROP TABLE IF EXISTS erasure_meta.demo_identity")
        with pytest.raises(Unsafe, match="demo identity"):
            run(db, "execute", {"site": "wallet", "customer": 101, "hash": "0"*64})
