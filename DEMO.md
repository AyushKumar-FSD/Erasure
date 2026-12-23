# Two-minute walkthrough

## Browser demo · Three websites in two minutes

Double-click **Start Erasure.cmd** on Windows or use the
[dashboard startup command](README.md#open-the-website). Leave the terminal
open and show [Demo studio](http://127.0.0.1:8765/). This route leaves customer
records intact. The dry run adds a ledger entry. For a read-only rehearsal,
stop at the verification dialog and cancel it.

| Time | What to show |
| --- | --- |
| 0:00–0:20 | Open **Mintline**, select **#102** and click the train payment. “Here’s a payment the customer sees. The amount stays. The personal note clears to NULL.” |
| 0:20–0:40 | Return to **Demo studio**. Under **Guided examples**, choose **Check a recent booking enquiry**. Point to the timestamp for Northstay #302. “One recent processing event stops the whole transaction.” Close the panel to show the blocker. |
| 0:40–1:05 | Open **Forma** from the studio and select **#201**. Click **Orbit lamp + shade**. Point to the recipient and contact. Close it, choose **Preview erasure**, then click **invoices** in the graph. “We can clear delivery details while keeping the tax invoice until the example hold expires.” |
| 1:05–1:35 | Close the inspector. Choose **Generate plan**. If the synthetic request is verified, tick the box and generate the plan. Show the hash and download **Report**. In **Review & execute**, enter a wrong hash and show the disabled button. Cancel to keep this customer available. |
| 1:35–2:00 | Open **Request ledger** and show the planned request. Open **Proof log**. Only committed runs have proof entries. If there is an earlier proof, expand it and point to the table names and counts. The proof is separate from the preview. |

For a live erasure, use an untouched customer and review the plan first. To
commit those changes, copy the entire hash into **Review & execute** and
choose **Execute erasure**. Download the proof report before switching
customers. Return to **Customer view** to show cleared fields and surviving
records. Open **Residue scan** to explain why an unlinked export still needs
review. The scan counts identifier formats across the whole selected schema.

### Extra examples for questions

| Choose | What to point out |
| --- | --- |
| Mintline #103 · accounts | The account key includes both the customer and the account number. |
| Forma #202 and #203 · line_items | One gift note is already NULL. The other needs clearing. Compare matched and proposed counts. |
| Forma #204 · saved_items | A wish list exists even with zero purchases. |
| Northstay #301 · guests | One booking reaches two guests. Switch between row samples and compare the booking keys. |
| Northstay #304 · alerts | An email alert can exist without a booking. |

These examples describe the original seed. If a customer has already been
erased, the website shows the remaining records. The Northstay blocker ages
out when the recent event reaches the configured minimum log age.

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
