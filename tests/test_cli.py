import json
import os
from pathlib import Path
import re
import subprocess
import sys

import psycopg


def report(path):
    html = path.read_text(encoding="utf8")
    assert 'src="http' not in html and 'href="http' not in html
    return json.loads(re.search(r'id="data">(.*?)</script>', html).group(1))


def test_cli_round_trip(dsn, tmp_path):
    policy = Path("demo/policy.json").resolve()
    with psycopg.connect(dsn) as db:
        db.execute(Path("demo/seed.sql").read_text(encoding="utf8"))

    def run(*args, expected=0):
        result = subprocess.run([sys.executable, "-m", "erasure", *args], capture_output=True,
                                text=True, env=dict(os.environ, ERASURE_DSN=dsn), timeout=30)
        assert result.returncode == expected, result.stderr + result.stdout
        return result.stdout

    run("init")
    output = tmp_path / "record.html"
    args = ["--policy", str(policy), "--key", "101", "--report", str(output)]
    run(*args, expected=2)
    assert report(output)["blockers"]
    run(*args, "--verified")
    dry = report(output)
    assert not dry["executed"] and dry["hits"] is None
    assert len(dry["tables"]) == 13
    assert "COMMITTED" in run(*args, "--confirm", dry["hash"])
    done = report(output)
    assert done["hash"] == dry["hash"] and done["proof"] == done["chain"]
    assert done["hits"]["import_queue"]["email"] == 1
    assert "ash+101" not in output.read_text(encoding="utf8")
    assert "verified entries" in run("verify", "--anchor", done["proof"][1])
    assert "proven" in run("ledger")
    run(*args, "--confirm", dry["hash"], expected=1)
    with psycopg.connect(dsn) as db:
        assert db.execute("SELECT count(*) FROM wallet.journal").fetchone() == (5,)
        assert db.execute("SELECT holder FROM wallet.cards ORDER BY 1").fetchall() == [(102,), (103,)]
        assert db.execute("SELECT email FROM wallet.customers WHERE id=101").fetchone() == (None,)
        assert db.execute("""SELECT received <= verified AND verified <= planned AND
                             planned <= executed AND executed <= proven
                             FROM erasure_meta.requests WHERE plan_hash=%s""", (dry["hash"],)).fetchone() == (True,)
