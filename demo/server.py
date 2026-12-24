"""Local synthetic data only. PostgreSQL listens on loopback with a random password."""
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys

HOME = Path(".demo").resolve()
DATA = HOME / "cluster"


def run(name, *args, check=True, data=DATA):
    binary = shutil.which(name) if data != DATA else None
    if not binary:
        from pgserver._commands import POSTGRES_BIN_PATH
        binary = POSTGRES_BIN_PATH / (name + (".exe" if os.name == "nt" else ""))
    return subprocess.run([binary, "-D", data, *args],
                          check=check, stdout=subprocess.DEVNULL)


def start(home=HOME):
    home.mkdir(mode=0o700, exist_ok=True)
    data = home / "cluster"
    if not (data / "PG_VERSION").exists():
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        password = secrets.token_hex(24)
        secret = home / "cluster.pw"
        secret.write_text(password)
        try:
            # Disposable clusters are recreated on restart. Avoid syncing the entire seed on slow disks.
            options = ["--no-sync"] if home != HOME else []
            run("initdb", "-U", "demo", "-A", "scram-sha-256", "--pwfile", secret,
                "--no-locale", "-E", "UTF8", *options, data=data)
        finally:
            secret.unlink(missing_ok=True)
        (home / "dsn").write_text(f"postgresql://demo:{password}@127.0.0.1:{port}/postgres")
        with (data / "postgresql.conf").open("a") as config:
            config.write(f"\nlisten_addresses = '127.0.0.1'\nport = {port}\nunix_socket_directories = ''\n")
            if home != HOME:
                config.write("shared_buffers = '24MB'\nmax_connections = 20\n")
    if run("pg_ctl", "status", check=False, data=data).returncode:
        run("pg_ctl", "-l", home / "postgres.log", "-w", "start", data=data)
    return (home / "dsn").read_text()


if __name__ == "__main__":
    if sys.argv[1:] == ["stop"]:
        run("pg_ctl", "-w", "stop")
    else:
        start()
        print("Local PostgreSQL is ready.")
