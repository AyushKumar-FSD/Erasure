from http.client import HTTPConnection
import json
from threading import Thread

import pytest

from demo.web import server
from erasure.executor import initialize


@pytest.fixture
def dashboard(dsn, wallet):
    initialize(wallet)
    with server(dsn, 0) as httpd:
        thread = Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield httpd.server_port
        finally:
            httpd.shutdown()
            thread.join()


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
