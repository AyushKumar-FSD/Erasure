# Erasure

**[Try the live demo](https://erasure-demo.onrender.com/)** — Explore three fictional
websites and test erasure on your own copy of the synthetic data. The first
visit may take about a minute while the free server starts.

Start with [installation and first use](START-HERE.md), then follow the
[browser and CLI walkthrough](DEMO.md). The [development plan](docs/development-plan.md)
records the original milestones.

Erasure plans a single subject's removal from one PostgreSQL schema. It follows
foreign keys to dependent rows, checks a JSON policy and shows exactly which
rows would change **by count**. Application writes require the full hash of a
verified dry run. A committed run includes a proof entry and a separate format
scan.

This is a learning project. It is not legal advice and does not make anyone
“DPDP compliant”. Have the ownership model and retention basis reviewed before
using any erasure tool on real records.

## Private visitor demo

Mintline, Forma and Northstay are fictional environments created exclusively
for this demonstration. They have no connection to or affiliation with any
real business or website. All customer data is synthetic.

Run the following in PowerShell to try the public workflow on this computer.

```powershell
$env:ERASURE_PUBLIC_DEMO = "1"
uv run --locked --python 3.12 --extra demo --extra public --extra test python -m demo.public
```

Open [the isolated demo](http://127.0.0.1:8766/). Each browser session gets
a PostgreSQL database, a restricted login and all three seed schemas. Select
Forma #201, inspect the preview and generate a plan. A verified plan records
a request. **Review & execute** requires the exact hash and a final click.
Check actual remaining rows, the ledger, the verified proof and residue counts.
**Reset demo** asks for confirmation and rebuilds the session's schemas atomically,
including its proof history. Download reports before resetting.

### Deploy the visitor demo

A live demo requires a Python backend and PostgreSQL. GitHub stores source and
GitHub Pages serves static files. The [Dockerfile](Dockerfile) runs Waitress
and PostgreSQL 16 together on one ephemeral instance. There is no external
database to configure or pay for.

1. Push the project including `Dockerfile`, `.dockerignore`, `pyproject.toml`,
   `demo/` and `erasure/`. Review the GitHub Actions run.
2. In Render choose **New → Web Service**, connect the repository and choose
   **main**, **Docker**, the repository root and one **Free** instance where
   available. Leave the image start command in place. See
   [Render's Docker guide](https://render.com/docs/docker).
3. Set `ERASURE_PUBLIC_DEMO=1`. Render supplies `PORT` and
   `RENDER_EXTERNAL_HOSTNAME`. For a custom host set `ERASURE_DEMO_ORIGIN`
   to the exact public HTTPS origin, with no path or trailing slash. Use
   a TLS-terminating proxy that preserves Host. Keep database URLs, disks,
   personal credentials and local database directories out of the service.
4. Deploy and open the HTTPS URL. Confirm the **Private demo** banner.
   Run [the isolation and reset check](DEMO.md) using two browser profiles
   before sharing the link. A free instance can sleep and lose all sessions
   on restart. See [Render's free service limits](https://render.com/docs/free).

### Session boundaries

- The hosted entry point starts PostgreSQL in a new private temporary directory
  on loopback. It checks the cluster path. It never reads the persistent demo
  DSN, `DATABASE_URL` or `ERASURE_DSN`. A server-created role and database
  marker must match before serving data or accepting writes. Only generated
  database names in this process's registry are eligible for cleanup.
- A random HttpOnly, SameSite=Strict cookie identifies a session. Hosted
  cookies are Secure and host-only. POSTs require the configured origin,
  JSON and a session-bound anti-forgery token after bootstrap. The API accepts
  fixed synthetic sites and operations. Database credentials stay server-side.
- Tabs in one profile share their session. A per-session guard excludes
  overlapping requests, reset and cleanup. Sessions expire after 20 minutes
  without API activity. A 30-second sweep retires idle databases. Restarts
  discard all sessions. A reset invalidates old plans and other tabs' tokens.
- One process supports up to 12 sessions. Per minute the application allows
  12 allocations including resets, 60 calls per visitor and 360 API requests
  overall. Reset after 100 plan attempts. These limits bound a small demo.
  Heavy traffic can exhaust capacity. Use upstream abuse protection for wider
  exposure. Keep a single instance because session ownership is in memory.
- The disposable proof chain lasts for one session. The demo provides no
  durable compliance record. Browser access is anonymous, and the checkbox
  records an operator assertion. Use only the supplied synthetic datasets.

## Open the website

On Windows, double-click **Start Erasure.cmd** in this checkout with
[uv](https://docs.astral.sh/uv/) installed. Keep its terminal open. On other
supported systems, run the following from the project directory.

```sh
uv run --locked --python 3.12 --extra demo --extra test python -m demo.web
```

Open [Demo studio](http://127.0.0.1:8765/). Choose a website or use a guided
example to open a particular table. Each customer view reads a different
schema in the same local PostgreSQL database. Setup creates missing schemas
and preserves earlier erasures. All 11 customers are fictional.

| Website | Tables | What to demonstrate |
| --- | ---: | --- |
| [Mintline](http://127.0.0.1:8765/#wallet/website) | 13 | Pick 102. Open a payment and compare the memo with the amount. The accounting journal has its own hold. |
| [Forma](http://127.0.0.1:8765/#shop/website) | 10 | Pick 201. Inspect a delivery contact and a retained invoice. Switch to 204 for a wish list without orders. |
| [Northstay](http://127.0.0.1:8765/#travel/website) | 9 | Compare guest records for 301 with a recent enquiry for 302. The enquiry blocks execution for the configured minimum age, initially 366 days from seeding. |

1. Select a customer in **Customer view**. Open a record to compare its current values with the proposed changes. **Preview erasure** opens the relationship graph. Choose a table to see its keys, column types, policy and up to three matching records. The total count covers the whole table.
2. Previewing creates no ledger entry. **Generate plan** records the verified request and returns the plan hash. Save the dry-run report before leaving the current request.
3. **Review & execute** requires all 64 characters of that hash. Choosing **Execute erasure** changes the local database. The tool checks the plan again before writing.
4. Download the result and revisit **Customer view**. **Request ledger** and **Proof log** cover all three websites. The proof stores numeric relation IDs. The dashboard looks up their current table names. **Residue scan** covers all customers in the selected schema.

The page keeps the active plan and downloadable report in memory. Refreshing,
switching sites or loading another preview replaces them. Row samples appear
only in the local dashboard. Reports and proofs omit those values.

The persistent local dashboard uses Python's HTTP server on loopback and serves only the bundled
interface. It accepts same-origin JSON requests for the three demo schemas.
It ignores `ERASURE_DSN`. The **Policies** view is read-only. Edit
[the wallet](demo/policy.json), [shop](demo/shop.json) or [travel](demo/travel.json)
policy and refresh to review changed rules.
Use the CLI for other databases or inactivity notices. There is no login.
Other processes on this computer can reach the demo API. Keep it on a trusted
computer and never expose this server to the network or connect production data.
Ctrl+C stops the website. The database has a separate stop command below.

## Three-command quick start

Run from this checkout with [uv](https://docs.astral.sh/uv/). The first command
installs dependencies and starts a private PostgreSQL 16.2 demo on loopback.
Use Python 3.12 on a platform with a pgserver wheel. Windows x64 was tested.
Keep this older bundled server isolated and use synthetic data only.

```sh
uv run --locked --python 3.12 --extra demo --extra test python -m demo
uv run --no-sync erasure --demo --key 101 --verified
uv run --no-sync erasure --demo --key 101 --confirm PASTE_FULL_PLAN_HASH
```

Stop after the second command. Open `erasure-report.html` locally with JavaScript
enabled and review the graph, counts and exceptions. Replace the last argument
of command three with all 64 hex characters from your own dry run. The report
is refreshed after execution. Use `--report filename.html` to keep separate
copies. No web server, account, external fonts or network requests are needed
to view the file.

The CLI defaults to the wallet with 13 tables and three fictional customers. The first run for 101
finds 23 rows in 12 tables. Six journal and invoice rows stay under illustrative
holds. One preference row is explicitly skipped. The unlinked import queue
contains a deliberate residue. Re-running setup preserves data. Use 102 or
103 for a new example. Stop the server with
`uv run --no-sync python -m demo.server stop`. Protect the ignored `.demo`
directory, which contains the generated connection secret and database.

See [the demonstration guide](DEMO.md) and [requirement checks](CHECKLIST.md).

## Workflow

```text
Operator verifies identity and chooses a reviewed policy
       |
       v
PostgreSQL catalog -> parent-to-child graph -> temporary sets of primary keys
       |                                               |
       +--------------------> policy checks <----------+
                                    |
                          dry run + request ledger -> HTML
                                    |
                        exact confirmation hash
                                    |
              +---- serializable transaction ----------------+
              | rebuild plan -> compare -> lock selected rows |
              | ordered writes -> counts -> proof + ledger   |
              +---------------------+-------------------------+
                                    | commit
                         verify chain -> scan -> HTML
```

The default command plans. An unverified preview records receipt and blocks
execution. `--verified` is your attestation of external identity checks. Each
attempt gets its own random request ID. A blocked request stays at its last
successful stage. The five ledger timestamps are received, verified, planned,
executed and proven. The last two commit together.

For an existing PostgreSQL 16 test instance, install with
`python -m pip install -e .`, set `ERASURE_DSN` through your secret manager and
run `erasure init` once as a trusted metadata owner. Reserve schema
`erasure_meta` for this tool. Use a separate execution role with schema usage,
database TEMP, SELECT on the scanned tables, the UPDATE privileges needed for
row locking, the specific DELETE and UPDATE grants needed by policy, SELECT and
INSERT on the proof table, SELECT and UPDATE on the head, and SELECT, INSERT
and UPDATE on requests. Withhold schema ownership and DDL from this role.
Prefer a staging copy for evaluation.

```sh
erasure --policy reviewed.json --verified
erasure --policy reviewed.json --confirm PASTE_FULL_PLAN_HASH
erasure ledger
erasure verify
erasure verify --anchor PREVIOUSLY_SAVED_PROOF_HASH
erasure scan --policy reviewed.json
```

Omit `--key` to enter a hidden JSON array of strings in primary-key order.
For a synthetic composite key, `--key tenant7 101` supplies two parts.
Command-line arguments may appear in history and process listings. The demo
flag always uses the isolated database even if ERASURE_DSN is set. Exit codes
are 0 for success, 2 for a blocked plan or invalid arguments and 1 for failure.
Use `NO_COLOR` to turn off terminal colour.

### Policy

Copy [the demo policy](demo/policy.json). Set `schema`, `root` and one rule per
reachable table. Even an empty reachable table needs a rule. Unknown settings,
duplicate JSON keys and invalid actions fail closed.

| Action | Effect |
| --- | --- |
| `delete` | Delete the selected rows after their children. |
| `anonymize` | Set the listed nullable `columns` to SQL NULL. Primary and foreign keys, referenced columns, generated and identity columns are protected. Already-cleared rows count as zero changes. |
| `retain` | Keep rows under a non-empty `reason` and ISO date `until`. On that UTC date, block for a new decision. Expiry never authorizes a deletion. |
| `skip` | Leave rows alone by explicit choice. Review their data separately. |

Traversal continues through retained and skipped tables. A surviving child
cannot reference a deleted parent. A self-reference can be satisfied within
one DELETE statement. Across tables, deferrable NO ACTION edges can wait until
the final constraint check. Remaining dependencies are sorted child first.
Incompatible cycles, active user triggers on write targets, cross-schema
dependents and matching CASCADE, SET NULL or SET DEFAULT effects block the run.
A safe RESTRICT edge contributes an ordering requirement.

### Design decisions

- The dashboard calls the same planner, execution gate, proof verifier and
  report renderer as the CLI. HTML, CSS, browser JavaScript and a locally
  bundled [Inter font](demo/dashboard/LICENSE) need no frontend build service.
- Python 3.11+ and Psycopg 3 are the runtime. PostgreSQL handles joins,
  constraint checks, SHA-256 row stamps and transactions. Python's standard
  library handles JSON, graph ordering, CLI parsing and HTML assembly.
  The demo server and test libraries are optional.
- Each reachable table gets a transaction-local key set. A breadth-first
  traversal joins each new depth through ordered FK pairs. A primary key and
  `ON CONFLICT DO NOTHING` deduplicate overlapping paths and terminate cycles.
  Only aggregate counts and stamps come back to the CLI.
- The hash binds the request, key, timing inputs, complete policy, catalog
  snapshot, selected keys and tuple versions (`xmin`, `ctid`), counts and write
  order. Equal counts with changed records invalidate the plan. A physical
  rewrite can also invalidate it. Fresh requests intentionally hash differently.
- Execution recomputes the plan, verifies the ledger and chain, then uses
  non-waiting row locks and set-based SQL. Each write count, remaining key
  count, cleared field and deferred constraint is checked before commit.
  A mismatch or lost client before commit rolls back the entire transaction.
  After uncertain network failure check the ledger and chain before retrying.
- The report uses inline CSS, JavaScript and SVG. It embeds metadata and
  counts, never row bodies or primary-key values. Treat names and policy
  reasons as sensitive configuration. The report is a snapshot. Run
  `verify` against PostgreSQL for a live check.

### DPDP mapping

| Provision | What the operator and tool do |
| --- | --- |
| [Act §12(3)](https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf#page=13) | Review a request and whether the specified purpose or law still requires retention. Record the decision in policy. |
| [Act §8(7)–(8)](https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf#page=11) | The operator determines withdrawal, end of purpose and legal exceptions. This executor covers the selected database only. Processor follow-up is separate. |
| [Rules 8(1)–(2) and Third Schedule](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=27) | For an applicable inactivity case, pass both `--notice-at` and `--due-at` as timezone-aware ISO timestamps during planning. The deadline must have passed and the notice must precede it by at least `timing.notice_hours` (default 48). |
| [Rule 8(3) and Seventh Schedule](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=27) | Review the one-year minimum for covered personal data, associated traffic data and processing logs. Mark each relevant rule with a `processed_at` timestamptz column. Missing dates or younger rows block destructive actions. The configurable default `minimum_log_days` is a conservative 366 days. |

Omitting both timestamps selects the request path. Operators need to determine
applicability, calculate the deadline, deliver notice, check for intervening
activity and review any longer hold. No scheduler sends notices or initiates
expiry runs. Configurable durations can be set incorrectly. Proof records have
no automatic purge. The [Act commencement notification](https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf)
and [Rule 1](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=24)
place these provisions in the 18-month phase in May 2027. Check the
[official notifications and corrigendum](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa?pageTitle=Digit)
for the applicable date and wording.

## Threat model

A mistaken operator can select the wrong subject, miss a table, confirm an
old plan or interrupt a run. Review the dry run, key source and FK ownership.
The full hash binds confirmation to one recorded, unconsumed plan. It provides
no authentication. Trust the database, catalog, installed functions, policy
author and operator. A malicious writer with direct table access can bypass
the CLI. Keep credentials, database logs and reports inside that trust boundary.

The proof table rejects UPDATE, DELETE and TRUNCATE. Its records contain
a random request ID, time, numeric relation IDs, action and counts. The
sequence, previous hash and canonical payload determine the next SHA-256
hash. The verifier recomputes every link and compares the stored head. A
database owner can disable protections, rewrite the chain and replace its
head. Save the printed head independently and use `--anchor` to require that
entry in a later verification. This still cannot establish that an authorized
writer told the truth. The request ID can correlate proof and ledger entries.
Keep identifying data out of configuration and downstream audit systems.

## Limitations

- One trusted application schema. Follow inbound FK references only. A
  reference to a shared parent confers no ownership of that parent. Shared
  dependent rows and self-links need human review. Reaching another root row
  blocks the plan. Unlinked data, implicit JSON relationships and other
  schemas require separate discovery.
- Traversed tables need primary keys and enabled FK enforcement. Inheritance,
  partitions, foreign tables, row security and rewrite rules on the traversal
  path are excluded. Use a schema of local ordinary tables for the full scan.
  Freeze migrations and coordinate concurrent application writes. New data
  can arrive after the transaction snapshot.
- NULL masking can leave linkable keys or other identifying fields. The scan
  counts rows with email, Indian mobile, Aadhaar-like or PAN-like formats in
  serialized rows for **all** subjects. It can miss variants or flag unrelated
  records. It neither validates identities nor proves absence. A failed
  post-commit scan or HTML write leaves the erasure committed.
- Index child FK columns. Row locks last until commit. A 750 ms lock timeout,
  NOWAIT locks and a 15-second budget for locking, writes and postconditions
  favour aborting under contention. This is not a hard end-to-end time limit.
  Planning statements have a 30-second timeout and each scan query has 60
  seconds. Very large individual closures may need an offline maintenance
  window. Splitting a single erasure into committed batches would lose atomicity.
- Backups, replicas, WAL, server and application logs, caches, search indexes,
  exports, third-party processors and physical media are outside the erasure
  boundary. Handle restore-time reapplication separately.

## Tests and benchmark

After the first quick-start command run
`uv run --locked --python 3.12 --extra demo --extra test --extra public python -m pytest -q`.
Visitor tests start their own temporary PostgreSQL cluster.
Tests create and drop a randomly named database on the demo server. To use
another disposable instance, set `ERASURE_TEST_DSN` to a role with CREATEDB.
The [CI workflow](.github/workflows/test.yml) runs the same suite on PostgreSQL
16. It includes 30 generated schema examples, a client process that exits
after its first DELETE, lock contention, proof failure, drift and replay.

Run `uv run --no-sync python -m bench` on the demo server. Review the printed
plan and run `uv run --no-sync python -m bench --confirm PASTE_FULL_PLAN_HASH`.
Each run creates a separate database and keeps it for inspection. One thousand
people share one million synthetic events evenly. The selected person owns
1,000 events with an index on the FK. The benchmark checks the remaining
999,000 events and the proof chain. Timings use wall-clock seconds and exclude
operator review time and CLI startup.

| Local Windows x64, Python 3.12.10, PostgreSQL 16.2 | Seed and index | Plan | Re-plan, write and prove | Separate scan |
| --- | ---: | ---: | ---: | ---: |
| Initial run | 12.267 s | 0.174 s | 0.069 s | 7.954 s |
| After tightening write timeouts | 12.261 s | 0.155 s | 0.074 s | 4.174 s |

These are two individual observations on 20 December 2026. Cache state and
background load were uncontrolled. No million-row deletion, lock duration
measurement or throughput claim is implied.
