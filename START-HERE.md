# Erasure setup and first run

Erasure uses Python and PostgreSQL. Mintline, Forma and Northstay are fictional environments created for this project. They use synthetic records and have no affiliation with real businesses or websites.

## Requirements

Use a browser, a writable project folder and [uv](https://docs.astral.sh/uv/getting-started/installation/). The tested Windows setup uses x64 and Python 3.12. The first run needs internet access. uv can install Python and creates a local environment using [uv.lock](uv.lock). The local demo extra supplies PostgreSQL through pgserver. The public extra supplies the Waitress web server.

On Windows, install uv if needed, then reopen PowerShell.

```powershell
winget install --id=astral-sh.uv -e
```

Download **Code → Download ZIP** from [Erasure on GitHub](https://github.com/AyushKumar-FSD/Erasure), extract the ZIP and open a terminal in the directory containing `pyproject.toml`. If you already have a checkout, use that folder. Choose one of the following modes.

## Private visitor sessions

Use this to rehearse the public experience. In PowerShell run both lines in the same window.

```powershell
$env:ERASURE_PUBLIC_DEMO = "1"
uv run --locked --python 3.12 --extra demo --extra public --extra test python -m demo.public
```

On Linux or macOS with the corresponding pgserver wheel, use the following as an unprivileged user.

```sh
ERASURE_PUBLIC_DEMO=1 uv run --locked --python 3.12 --extra demo --extra public --extra test python -m demo.public
```

Open [the private-session demo](http://127.0.0.1:8766/) after the startup message. Allow same-site cookies. Leave `PORT`, `ERASURE_DEMO_ORIGIN` and `RENDER_EXTERNAL_HOSTNAME` unset for this local address. No database URL is needed. Clear any inherited `PGSERVICE` and `PGHOSTADDR` overrides.

Each browser profile gets a fresh database. Tabs in the same profile share it. **Reset demo** restores the three sites and clears that session's history. Sessions expire after 20 minutes without API activity. Press **Ctrl+C** to shut down this disposable instance and retire its databases.

## Persistent local workspace and CLI

For repeated CLI work or keeping a proof between restarts, double-click **Start Erasure.cmd** in Windows Explorer or run the following from the project root.

```sh
uv run --locked --python 3.12 --extra demo --extra test python -m demo.web --open
```

Open [the local dashboard](http://127.0.0.1:8765/). This mode shares the CLI database in `.demo`. Keep this folder private. It includes the generated connection password. Restarting preserves previous executions. Keep the server on loopback.

To initialize only the CLI database, run the following.

```sh
uv run --locked --python 3.12 --extra demo --extra test python -m demo
```

Press **Ctrl+C** in the local dashboard terminal to stop HTTP. Stop the persistent database separately when you are finished.

```sh
uv run --no-sync python -m demo.server stop
```

## First check

Select **Forma** and a customer, then open **Preview erasure**. You should see the relationship graph and table counts. Viewing a preview leaves the request ledger untouched.

- If uv reports a missing project, open the folder with `pyproject.toml` and `uv.lock`.
- If the page cannot connect, check the address printed in the terminal. Opening the dashboard HTML file by itself bypasses the API.
- If you see a session expiry notice, reload. An empty proof chain is expected in a new session.

Continue with [DEMO.md](DEMO.md) for the browser and CLI demonstrations. For public hosting see [Deploy the visitor demo](README.md#deploy-the-visitor-demo).
