"""Local synthetic data only. PostgreSQL listens on loopback with a random password."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys

from pgserver._commands import POSTGRES_BIN_PATH

HOME = Path(".demo").resolve()
DATA = HOME / "cluster"


def run(name, *args, check=True):
    exe = name + (".exe" if os.name == "nt" else "")
    return subprocess.run([POSTGRES_BIN_PATH / exe, "-D", DATA, *args],
                          check=check, stdout=subprocess.DEVNULL)


def start():
    HOME.mkdir(mode=0o700, exist_ok=True)
    if not (DATA / "PG_VERSION").exists():
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        password = secrets.token_hex(24)
        secret = HOME / "cluster.pw"
        secret.write_text(password)
        try:
            run("initdb", "-U", "demo", "-A", "scram-sha-256", "--pwfile", secret,
                "--no-locale", "-E", "UTF8")
        finally:
            secret.unlink(missing_ok=True)
        (HOME / "dsn").write_text(f"postgresql://demo:{password}@127.0.0.1:{port}/postgres")
        with (DATA / "postgresql.conf").open("a") as config:
            config.write(f"\nlisten_addresses = '127.0.0.1'\nport = {port}\nunix_socket_directories = ''\n")
    if run("pg_ctl", "status", check=False).returncode:
        run("pg_ctl", "-l", HOME / "postgres.log", "-w", "start")
    return (HOME / "dsn").read_text()


if __name__ == "__main__":
    if sys.argv[1:] == ["stop"]:
        run("pg_ctl", "-w", "stop")
    else:
        start()
        print("Local PostgreSQL is ready.")
