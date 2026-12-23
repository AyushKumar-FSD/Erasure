# Erasure | Install, run and present

**On this PC** open [Demo studio](http://127.0.0.1:8765/). If it is offline, double-click [Start Erasure.cmd](Start%20Erasure.cmd) in File Explorer. Keep the terminal open.

**Presenting today?** Jump to the [two-minute script](#two-minute-script). The original [DEMO.md](DEMO.md) also includes a CLI walkthrough. You can skip GitHub and deployment for a live interview.

[Install](#install-on-windows) · [Understand the code](#how-it-works) · [Test](#check-your-installation) · [GitHub](#upload-to-github) · [Deployment](#deployment-options) · [Fix problems](#troubleshooting)

## What you built

Erasure helps an operator answer a customer's request to erase personal data from PostgreSQL. It shows which rows belong to the customer through database relationships, which fields a policy would clear, and which records must stay. The operator reviews a dry run before approving any changes.

The website contains three fictional businesses. Each has its own schema (a group of tables) and policy in one local database. They share one request ledger and proof chain. All records are synthetic.

| Website | Customers | Tables | Good example |
| --- | --- | ---: | --- |
| [Mintline](http://127.0.0.1:8765/#wallet/website) | 101–103 | 13 | Keep a payment amount while clearing its memo. |
| [Forma](http://127.0.0.1:8765/#shop/website) | 201–204 | 10 | Remove delivery information and retain tax invoices. |
| [Northstay](http://127.0.0.1:8765/#travel/website) | 301–304 | 9 | A recent enquiry blocks the whole request. |

## Install on Windows

**Use Windows x64 for the tested setup.** You need a browser, the project folder and uv. Git is useful for cloning and publishing. You can skip Git to run an extracted ZIP. You need internet access for the first download.

1. Open PowerShell. Install any missing tools using [uv's Windows instructions](https://docs.astral.sh/uv/getting-started/installation/) and [Git for Windows](https://git-scm.com/install/windows). If WinGet is available, use these commands.

```powershell
winget install --id=astral-sh.uv -e
winget install --id Git.Git -e --source winget
```

2. Reopen PowerShell. Check `uv --version` and, if installed, `git --version`. On this computer, go to the existing project.

```powershell
Set-Location 'A:\AlphaProject'
```

   On another computer, after publishing the repository, replace `YOUR-USERNAME` and use the actual repository name. Run these commands from the parent folder instead of using the path above.

```powershell
git clone https://github.com/YOUR-USERNAME/erasure.git
Set-Location erasure
```

3. From the folder containing [pyproject.toml](pyproject.toml), double-click **Start Erasure.cmd** or run the same startup command in PowerShell.

```powershell
uv run --locked --python 3.12 --extra demo --extra test python -m demo.web --open
```

4. Wait for [http://127.0.0.1:8765/](http://127.0.0.1:8765/) to show all three websites. If the browser does not open, click that link. On a narrow screen, open the menu at the top right for the planner, ledger and scans.

**What gets installed automatically?** uv selects Python 3.12, creates `.venv` and installs the versions in [uv.lock](uv.lock). It can download Python if needed. The demo starts its own PostgreSQL instance and creates missing schemas. There is no separate database installer, Node.js, npm, Docker or API key to set up.

| Dependency in this checkout | Purpose |
| --- | --- |
| Python 3.12 | Runs the command line, local HTTP server and database logic. |
| psycopg with binary support 3.3.10 | Connects Python to PostgreSQL. |
| pgserver 0.1.4 | Supplies the local demo database. The tested Windows build runs PostgreSQL 16.2. |
| pytest 9.2.0 and Hypothesis 6.177.1 | Run the tests, including randomly generated database layouts. |
| HTML, CSS, JavaScript and the bundled Inter font | Render the dashboard in your browser. No frontend build step. |

**Stop and restart.** Press **Ctrl+C** in the terminal that started the website. If you also want to stop PostgreSQL, run the following in the project folder once the website is stopped.

```powershell
uv run --no-sync python -m demo.server stop
```

Run the launcher again to restart. The database and proof history stay in `.demo`. Restarting does not restore erased rows. To rehearse from the original seed, stop the first web server and run a fresh clone in another folder. Leave the original `.demo` alone.

## Two-minute script

Open [Demo studio](http://127.0.0.1:8765/). Use **Erasure** at the top left to return to the chooser. For a repeatable demo, stop at **Cancel**. Generating a plan adds a ledger entry. To avoid even that, cancel at the verification checkbox.

| Time | Click | Say |
| --- | --- | --- |
| 0:00–0:20 | **Mintline → Customer #102 → Train seat** | “The customer sees a ₹723 payment. In PostgreSQL that is 72,300 paise. The memo is personal, so we clear it and keep the amount.” |
| 0:20–0:40 | Close the panel. Return home. Under **Guided examples**, choose **Check a recent booking enquiry**. | “Northstay customer 302 has a recent processing event. Our sample policy keeps logs for at least 366 days. One conflict blocks the whole run.” |
| 0:40–1:05 | Go home. Open **Forma → Customer #201 → Orbit lamp + shade**. Close the order. Select **Preview erasure → invoices**. | “The order links to a tax invoice. We can clear the recipient and contact while keeping the invoice under a sample hold until 1 April 2032.” |
| 1:05–1:35 | Close the table. Select **Generate plan**. For this verified synthetic exercise, tick the checkbox and select **Generate plan** again. Save **Report**. | “The planner found 15 rows. Six would be deleted, five would have fields cleared and four would stay unchanged. This hash identifies the exact plan.” |
| 1:35–2:00 | Choose **Review & execute**. Enter a wrong hash, show the disabled button, then **Cancel**. Open **Request ledger** and **Proof log**. | “The request is planned. Only a committed erasure creates proof. An empty proof log is correct on a fresh installation.” |

**A useful interview question.** Why do six Forma rows have the anonymize policy when only five would change? One gift note is already NULL, meaning the field is empty. Open **line_items** and switch rows to see it. The chart groups rows by policy. The heading counts actual changes.

**More examples.** Compare Forma #202 and #203 for an empty versus filled gift note. Try #204 for a wish list without orders. Northstay #301 has multiple guests. The #302 block expires when the enquiry reaches the configured minimum age. On the original laptop, Mintline #101 has already been processed. Its preview shows zero further changes. A fresh installation starts with #101 intact.

### Optional live execution

Only use a synthetic customer you intend to change. This persists across restarts. There is no undo button.

1. Check the website, customer number, affected tables and blockers. Generate a fresh verified plan and save its report.
2. In **Review & execute**, copy the full 64-character SHA-256 value from that plan into the confirmation box. Check the counts again. Click **Execute erasure** only to commit that exact plan.
3. Download the result before refreshing or switching customers. Compare **Before**, **Changed** and **After**. A cleared field can leave the row count unchanged.
4. Open **Customer view** and **Proof log → Verify chain**. Check **Residue scan** for possible leftovers. It scans every customer in the selected schema. A matching email pattern may belong to someone else.
5. Start a new preview for the same customer. Unchanged data should yield zero proposed changes. After a connection failure, inspect the ledger and proof before retrying.

## How it works

Follow one order through the code. In Forma, `customers.id` connects to `orders.customer`. The order's `id` connects to `invoices.order_id` and `line_items.order_id`. These foreign keys tell the engine where to look. The [shop policy](demo/shop.json) tells it what to do.

| Step | Read this file | What happens |
| --- | --- | --- |
| 1. Start | [demo/__init__.py](demo/__init__.py) and [demo/server.py](demo/server.py) | Start local PostgreSQL and seed the [wallet](demo/seed.sql), [store](demo/shop.sql) and [travel](demo/travel.sql) schemas. |
| 2. Select | [studio.js](demo/dashboard/studio.js), [app.js](demo/dashboard/app.js) and [web.py](demo/web.py) | The browser requests a preview. The server shows up to three matching sample rows per table. The counts cover all matches. |
| 3. Find | [catalog.py](erasure/catalog.py) and [plan.py](erasure/plan.py) | Read keys and constraints. Collect dependent row keys until no new ones appear. Deduplication prevents cycles from causing an endless loop. |
| 4. Decide | [policy.py](erasure/policy.py) | Delete a row, set selected fields to NULL, retain with a reason and expiry, or explicitly skip. A missing rule for any reachable table blocks execution, even if it is empty. |
| 5. Confirm | [executor.py](erasure/executor.py) | Record a plan, rebuild it on confirmation and check the hash. Order writes around dependencies, verify counts and roll back the transaction on failure. |
| 6. Prove | [audit.py](erasure/audit.py), [scan.py](erasure/scan.py) and [report.py](erasure/report.py) | The proof and ledger commit with the changes. Then verify the chain, scan for identifier formats and render the report. A later scan failure cannot undo the commit. |

**Try a policy change in a spare clone.** Read [policy.json](demo/policy.json), [shop.json](demo/shop.json) or [travel.json](demo/travel.json). Remove the `newsletter` rule in the spare shop policy, save valid JSON and refresh Forma. Show the missing-rule blocker. Restore the rule and refresh. Every policy change requires a new plan.

**Know the boundary.** The verification checkbox records an operator's attestation. The software does not verify a person's identity. A hash confirms a plan, and anyone with access to this local app can operate it. A proof records actions and counts without customer field values. It cannot guarantee that every copy is gone. Unlinked records, backups, replicas, logs, search indexes and third-party systems require separate review. NULL fields can leave linkable keys. The example policies are illustrative. This is not legal advice and does not establish DPDP compliance. See the [README](README.md) for the legal mapping and threat model.

## Check your installation

Keep the demo running. Open a second PowerShell window in the project folder. Use `--no-sync` after the first installation so the demo and test packages stay available.

```powershell
uv run --no-sync python -m pytest -q --tb=short
uv run --no-sync erasure verify --demo
uv run --no-sync erasure ledger --demo
uv run --no-sync erasure scan --demo --policy demo/shop.json
```

The tests create and remove a temporary PostgreSQL database. Use the bundled server, and leave `ERASURE_TEST_DSN` unset for this exercise. An empty chain means no committed erasures yet. The existing laptop database has one verified proof.

**Optional CLI demonstration.** This creates a planned request and writes an HTML report in the current folder. Choose a different filename if you want to keep a previous copy.

```powershell
uv run --no-sync erasure --demo --policy demo/shop.json --key 201 --verified --report forma-plan.html
```

Open `forma-plan.html` in a browser. The report works offline. Omitting `--policy` in demo mode selects Mintline. The [original demo script](DEMO.md) includes the CLI confirmation steps.

**Checked on 22 December 2026.** A fresh local clone installed the locked dependencies and seeded all three schemas. All 20 tests passed. Manual browser checks covered the payment memo, retention block, invoice hold, dry-run totals, wrong-hash rejection, ledger, proof verification and residue scan. The fresh CLI and browser plans both proposed 11 changes for Forma #201. Execution and rollback were exercised by automated tests in disposable databases. The manual run stopped before execution.

## Upload to GitHub

This checkout already has Git history on `main`. Publishing needs a GitHub account and Git. Anyone who only reads the repository needs no local database.

1. Review the committed files and history. The two commands for sensitive paths should return no filenames. Look through the file list for generated reports and secrets too. If you discover a secret in history, stop and resolve it before pushing.

```powershell
git status --short
git remote -v
git ls-files
git ls-files -- .demo .venv .env .tools '*.log'
git log --all --oneline -- .demo .env
```

2. Keep [the ignore rules](.gitignore), `uv.lock`, `pyproject.toml`, both source folders, tests, the workflow, launcher and docs. Never upload `.demo`, which includes the database and password, or your virtual environment, personal reports or credentials. Avoid uploading the whole working folder as a ZIP.
3. On GitHub, create an empty repository named `erasure`. Leave the README, license and ignore-file options unchecked. Start private if you still need to review the contents.
4. If `git remote -v` showed no origin, replace `YOUR-USERNAME` below and add it. If an origin already exists, check the destination and skip the add command when it is correct. Push only after checking the URL. Sign in when Git prompts.

```powershell
git remote add origin https://github.com/YOUR-USERNAME/erasure.git
git remote -v
git push -u origin main
```

5. Open **Actions → PostgreSQL integration tests**. The [workflow](.github/workflows/test.yml) uses a temporary PostgreSQL 16 service. Check that it passes. Clone the repository into an empty folder and follow the installation section to confirm someone else can run it.

See [GitHub's instructions for an existing repository](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github). These steps are for you to run when ready. No upload or hosted workflow was performed during the local check.

## Deployment options

**For a live interview**, run the local app on your laptop and share your screen. For a second trusted Windows machine, clone the repository there and repeat the installation. Each machine has its own sample database. The `127.0.0.1` link always points to the viewer's own computer.

**For a public portfolio link**, publish a reviewed, synthetic, read-only HTML report. [GitHub Pages serves static files](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages). It cannot run the Python API or PostgreSQL.

1. Clone your GitHub repository into a separate folder and run the installation there. In that folder, generate `forma-plan.html` with the CLI command above. Inspect the entire report. It can include a plan hash, schema details, policy text and counts. Only use a disposable synthetic plan. Stop that copy's website and PostgreSQL before publishing. Never publish a live request, secret or real dataset.
2. After pushing your repository, use the following commands if you have no existing `docs/index.html`. The exact file needs `-f` because generated HTML is ignored. Review the staged changes before committing.

```powershell
New-Item -ItemType Directory -Path docs -Force
Copy-Item -LiteralPath .\forma-plan.html -Destination .\docs\index.html -Confirm
git add -f -- docs/index.html
git diff --cached --stat
git commit -m "Publish an example report from synthetic data"
git push
```

3. If Pages is available for the repository, follow [GitHub's Pages setup](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). Choose **Settings → Pages → Deploy from a branch → main → /docs → Save**. Open the URL GitHub shows and check the report graph. Label it **Sample report** on your résumé.

**A public live dashboard needs further implementation.** The current [server](demo/web.py) accepts connections on the same computer, checks the local host and origin, and has no login. Keep it private. Do not expose port 8765 or tunnel the app to the internet. A future hosted version would need authenticated access, server-side permission checks, a maintained PostgreSQL service with limited privileges, protected secrets, HTTPS and isolated sample data for each visitor. No cloud deployment was performed.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| `uv` is unrecognized | Reopen PowerShell after installing uv. Run `uv --version`. |
| Missing `pgserver` or `pytest` | Run the full locked startup command from the project root. Use Python 3.12 on Windows x64. |
| Browser cannot connect | Run the launcher, leave its window open and use the exact numeric local link above. Opening the dashboard HTML file directly bypasses the API. |
| Port 8765 is busy | Open the existing dashboard. To run a different clone, stop the first website in its terminal. Avoid stopping unfamiliar processes. |
| No changes or no execution button | Read the blocker or select an untouched customer. A new plan requires verification. An old or mismatched hash cannot approve a different plan. |
| Connection failed during execution | Check **Request ledger** and **Proof log** first. The commit may have succeeded before the connection failed. |
