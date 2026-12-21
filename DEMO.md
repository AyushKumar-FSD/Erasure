# Two-minute walkthrough

## Browser demo

Double-click **Start Erasure.cmd** on Windows or use the
[dashboard startup command](README.md#open-the-website). Leave the terminal
open and show [Erasure](http://127.0.0.1:8765/).

| Time | What to show |
| --- | --- |
| 0:00–0:20 | Open **Customers**. Pick 102 or 103 if 101 already has cleared fields. Explain that the preview reads the database and creates no request. |
| 0:20–0:45 | Select **accounts** to show the two-column key, then **messages** for a self-reference and cycle. Filter the table actions to **Retain** and explain the journal hold. |
| 0:45–1:10 | Choose **Generate plan**. Attest to the synthetic request and inspect the proposed changes. Download the report. |
| 1:10–1:35 | Open **Review & execute**. Show how an incorrect hash keeps the button disabled. Stop here to preserve the customer. Only if you intend to change this sample, copy the reviewed hash, paste it and execute. |
| 1:35–2:00 | Show **Proof log** and **Residue scan**. An unlinked import row demonstrates why a database transaction cannot establish total erasure. Show the existing proof if you skipped execution. |

## CLI alternative

Before presenting, run the first command in the [quick start](README.md).
Use an untouched synthetic customer. The figures below are for 101 on a fresh
seed. Open a terminal in the checkout and have the report file ready to open
in a browser. Only the confirmed step changes application data.

### 0:00–0:20 · Establish the boundary

“I've verified a synthetic customer's request. This database contains a
financial journal under a hold, a cycle between tickets and messages, and an
import queue with no foreign key. Let's see which records a query can reach.”

```sh
uv run --no-sync erasure --demo --key 101 --verified
```

### 0:20–0:50 · Inspect the plan

Open `erasure-report.html`. Select **accounts** and point to the two-column
links. Select **messages** to show its self-link and the ticket cycle. Filter
the table plan to **retain** and point to the reasons and expiry dates.

“We found 23 rows across 12 tables. Ten will be deleted and six will have
selected fields cleared. The six accounting records and one preference row
stay. An unclassified reachable table would stop execution.”

### 0:50–1:15 · Show the confirmation gate

```sh
uv run --no-sync erasure --demo --key 101 --confirm wrong
```

“This cannot match a pending approved plan. The real hash also binds row
versions. An edit with the same row count would invalidate it.”

Copy the **full** hash from the dry run into the next command.

```sh
uv run --no-sync erasure --demo --key 101 --confirm PASTE_FULL_PLAN_HASH
```

### 1:15–1:40 · Check the outcome

Refresh the report. Compare **messages** (3 → 0) and **accounts** (2 → 2,
two changed). Show the proof entry.

“The executor rebuilds the plan, orders the writes and checks the counts.
The data, ledger and proof commit together. A test kills the client after
one DELETE and checks the database from a new session.”

```sh
uv run --no-sync erasure verify --demo
uv run --no-sync erasure ledger --demo
```

### 1:40–2:00 · Show what remains

Scroll to **Residue scan**. Point out the email and PAN pattern in
`import_queue`. Other customers' emails can also match.

“The scan covers the entire schema. These counts are leads for review.
The proof describes this transaction. Backups and external processors need
their own follow-up.”

If asked about reruns, repeat the dry run. It should propose zero changes
for 101. For a second live execution use another seeded key and a new plan.
