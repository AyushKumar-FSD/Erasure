from http.client import HTTPConnection
import json
from threading import Thread

import pytest

from demo import mark_demo, seed_sites
from demo.web import run, server
from erasure import Unsafe
from erasure.executor import initialize


@pytest.fixture
def dashboard(dsn, wallet):
    initialize(wallet)
    mark_demo(wallet, wallet.info.user)
    with server(dsn, 0) as httpd:
        thread = Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield httpd.server_port
        finally:
            httpd.shutdown()
            thread.join()


def test_site_examples_and_isolation(wallet):
    initialize(wallet)
    mark_demo(wallet, wallet.info.user)
    seed_sites(wallet)
    try:
        def visit(site, key, route="preview", **options):
            return run(wallet, route, {"site": site, "customer": key, **options})

        summary = visit("shop", 201)
        assert set(summary["sites"]) == {"wallet", "shop", "travel"}
        assert {k: len(v["tables"]) for k, v in summary["sites"].items()} == {
            "wallet": 13, "shop": 10, "travel": 9}
        for site, start, count in [("wallet", 101, 3), ("shop", 201, 4), ("travel", 301, 4)]:
            for key in range(start, start + count):
                preview = visit(site, key)
                assert preview["record"]["schema"] == site
                assert preview["samples"]["customers"]["rows"][0]["id"] == key
                for table in preview["record"]["tables"]:
                    rows = preview["samples"][table["name"]]["rows"]
                    assert len(rows) == min(3, table["before"] or 0)
        assert summary["samples"]["orders"]["total"] == 4
        assert len(summary["samples"]["orders"]["rows"]) == 2
        assert summary["samples"]["orders"]["columns"]["contact"] == "text"
        assert not summary["samples"]["courier_export"]["rows"]
        assert "linen+201" in json.dumps(summary["samples"])
        with pytest.raises(Unsafe):
            visit("../shop", 201)
        with pytest.raises(Unsafe):
            visit("wallet", 201)
        blocked = visit("travel", 302, "plan", verified=True)
        assert "minimum log retention" in " ".join(blocked["record"]["blockers"])
        with pytest.raises(Unsafe):
            visit("travel", 302, "execute", hash=blocked["record"]["hash"])
        for site, key, held, removed, token in [
                ("shop", 201, "invoices", "addresses", "linen+201"),
                ("travel", 301, "receipts", "guests", "pine+301")]:
            dry = visit(site, key, "plan", verified=True)
            assert not dry["record"]["blockers"] and token not in dry["report"]
            code = dry["record"]["hash"]
            with pytest.raises(Unsafe):
                visit("wallet", 101, "execute", hash=code)
            done = visit(site, key, "execute", hash=code)
            assert done["record"]["executed"] and token not in done["report"]
            assert not done["samples"][removed]["rows"]
            assert done["samples"][held]["rows"] == dry["samples"][held]["rows"]
            assert done["samples"]["customers"]["rows"][0]["email"] is None
            assert done["record"]["hits"] == run(wallet, "scan", {"site": site})["hits"]
            assert not any(t["changed"] for t in visit(site, key)["record"]["tables"])
        seed_sites(wallet)
        assert not visit("shop", 201)["samples"]["addresses"]["rows"]
        assert visit("wallet", 101)["samples"]["customers"]["rows"][0]["email"] is not None
        assert visit("travel", 302)["samples"]["guests"]["rows"]
    finally:
        wallet.execute("DROP SCHEMA shop, travel CASCADE")


def test_dashboard(dashboard, wallet):
    def post(route, data, status=200, origin=None):
        client = HTTPConnection("127.0.0.1", dashboard, timeout=15)
        client.request("POST", "/api/" + route, json.dumps(data),
                       {"Origin": origin or f"http://127.0.0.1:{dashboard}", "Content-Type": "application/json"})
        response = client.getresponse()
        payload = json.loads(response.read())
        assert response.status == status, payload.get("error")
        return payload

    initial = post("history", {})
    customer = {"customer": 101}
    preview = post("preview", {"customer": None})
    assert preview["customer"] == 101 and preview["record"]["hash"] is None
    assert sum(t["before"] or 0 for t in preview["record"]["tables"]) == 23
    post("preview", {"customer": 999}, 409)
    post("plan", {**customer, "verified": False}, 409)
    post("plan", {**customer, "verified": True}, 403, origin="https://other.invalid")
    assert post("history", {}) == initial
    dry = post("plan", {**customer, "verified": True})
    plan_hash = dry["record"]["hash"]
    assert plan_hash in dry["report"]
    post("execute", {**customer, "hash": "0"*64}, 409)
    post("execute", {"customer": 102, "hash": plan_hash}, 409)
    assert wallet.execute("SELECT count(*) FROM wallet.messages").fetchone()[0] == 5
    done = post("execute", {**customer, "hash": plan_hash})
    assert done["record"]["executed"] and done["record"]["hash"] == plan_hash
    assert "ash+101" not in done["report"]
    assert done["record"]["hits"] == post("scan", {})["hits"]
    assert done["record"]["hits"]["import_queue"]["pan"] == 1
    history = post("history", {})
    assert history["chain"] == done["record"]["proof"]
    assert history["ledger"][0]["proven"]
    assert history["proofs"][0]["hash"] == history["chain"][1]
    post("execute", {**customer, "hash": plan_hash}, 409)
    assert not any(t["changed"] for t in post("preview", customer)["record"]["tables"])
    assert wallet.execute("SELECT count(*) FROM wallet.journal").fetchone()[0] == 5


def test_only_dashboard_files_are_served(dashboard):
    for path, expected in [("/", 200), ("/app.js", 200), ("/style.css", 200),
                           ("/studio.js", 200), ("/studio.css", 200), ("/wallet.svg", 200),
                           ("/shop.svg", 200), ("/travel.svg", 200), ("/shop.sql", 404),
                           ("/.demo/dsn", 404), ("/../seed.sql", 404), ("/api/execute", 404)]:
        client = HTTPConnection("127.0.0.1", dashboard, timeout=5)
        client.request("GET", path)
        response = client.getresponse()
        assert response.status == expected
        assert "frame-ancestors 'none'" in response.getheader("Content-Security-Policy")
        response.read()
    client.request("GET", "/", headers={"Host": "other.invalid"})
    assert client.getresponse().status == 403
    client.close()
