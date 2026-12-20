from pathlib import Path

import psycopg

from erasure.executor import initialize
from .server import start


with psycopg.connect(start(), autocommit=True) as db:
    initialize(db)
    if db.execute("SELECT to_regnamespace('wallet')").fetchone()[0] is None:
        with db.transaction():
            db.execute(Path(__file__).with_name("seed.sql").read_text(encoding="utf8"))
        print("Created the synthetic wallet database.")
    else:
        print("Reusing the existing wallet database. No records were reset.")
    print("Plan with erasure --demo --key 101 --verified. Other synthetic keys are 102 and 103.")
