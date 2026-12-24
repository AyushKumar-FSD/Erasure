# Demonstrating Erasure

Use [START-HERE.md](START-HERE.md) to start the mode you need. Mintline, Forma and Northstay are fictional examples created exclusively for Erasure. They have no affiliation with real companies or websites. All data and retention reasons are illustrative.

## Website walkthrough

1. Open **Demo studio** in the private-session mode. Check for the **Private demo** banner. Click the Erasure logo to return to the chooser at any point. On smaller screens the navigation is under the menu button.
2. Open **Forma**, select **Customer #201** and click **Orbit lamp + shade**. Compare the recipient and contact with the proposed result. The item and amount stay. Switch between the two sample orders.
3. Close the panel and choose **Preview erasure**. Follow `customers → orders → invoices`. Click **invoices** to see the example tax hold and expiry. The table inspector shows types, primary and foreign keys and up to three matched rows.
4. On a fresh seed expect **15 linked rows** across nine reachable tables. Six will be deleted, five will have fields cleared and four will stay unchanged. The chart assigns six rows to the anonymize policy. One gift message is already NULL, so it needs no update.
5. Choose **Generate plan**. Confirm the synthetic request verification and generate the plan. The dry run records a request and proposes **11 changes**. It leaves both addresses and both orders intact. Save **Report** before switching customers. The report omits raw samples.
6. Open **Review & execute**. A wrong hash keeps the final button disabled. Cancel here for a rehearsal. For real changes in this disposable database, check the site, customer and counts, paste this plan's full 64-character SHA-256 hash and click **Execute erasure**.
7. Download the result. Check **addresses** (2 → 0), **orders** (2 → 2, both updated) and **invoices** (2 → 2, held). Revisit **Customer view**. The profile fields are clear and the purchases remain. Choose **New preview** in the planner to check for zero further changes.
8. Open **Request ledger**. The completed request has received, verified, planned, executed and proven timestamps. Open **Proof log → Verify chain**. A first execution gives one verified entry. Expand it to inspect relation IDs, counts and the previous hash.
9. Open **Residue scan → Run scan**. Look for `courier_export`. This export has no foreign key. The scan counts email, Indian mobile, Aadhaar-like and PAN-like formats across the selected schema, including other customers. Review matches separately.
10. Save any reports you want to keep. Choose **Reset demo → Reset my demo**. Reopen Forma #201 and check for two addresses and the original contact. Expect an empty ledger and proof chain. A new confirmed run starts at proof 1. Reset rebuilds all three schemas and clears pending plans and proofs in this browser session.

To demonstrate isolation, open the same website in a separate browser profile before step 6. Select the same customer there. Refresh that profile after execution and after reset. Its address count stays at two. Two normal tabs in the same profile share a session.

## Other examples

| Choose | Show |
| --- | --- |
| Mintline #102 → Train seat | The policy clears the memo and keeps the ₹723 amount. PostgreSQL stores 72,300 paise. |
| Mintline #101 → accounts and messages | A two-column account key, a self-reference and a support ticket cycle. |
| Forma #202 and #203 → line_items | Compare a gift note already set to NULL with one that needs clearing. |
| Northstay #302 → activity | A recent enquiry blocks the whole request until the 366-day minimum age is satisfied. No confirmation can override the blocker. |
| Northstay #301 → guests | Multiple guests link to a booking. The sample receipt remains under a hold. |

## CLI walkthrough

The CLI uses the persistent local workspace. Open a terminal in the project folder. Keep the browser's private databases separate from these checks. The numbers below assume a fresh Mintline #101. If that customer is already cleared, use an untouched key such as 102 in both commands and read the new counts.

### 1. Establish the baseline

```sh
uv run --no-sync erasure verify --demo
uv run --no-sync erasure ledger --demo
uv run --no-sync erasure scan --demo
```

Note the current proof count and head if any. On a fresh database the chain and ledger are empty. The scan already includes an unlinked import.

### 2. Generate a verified dry run

```sh
uv run --no-sync erasure --demo --key 101 --verified --report wallet-plan.html
```

Use `--verified` only after checking the synthetic request. Open `wallet-plan.html` in a browser. Expect 23 linked rows across 12 tables. Ten are marked for deletion and six for clearing. Six accounting and tax rows stay under holds. One preference is skipped. Check the report for blockers. The dry run adds a planned request, with no new proof.

### 3. Demonstrate rejection and confirmation

```sh
uv run --no-sync erasure --demo --key 101 --confirm wrong
```

Expect rejection. To commit the reviewed operation, replace `PASTE_FULL_HASH` below with the entire hash from step 2. The executor checks the subject, policy and row versions again inside the transaction.

```sh
uv run --no-sync erasure --demo --key 101 --confirm PASTE_FULL_HASH --report wallet-proof.html
```

Expect `COMMITTED`, 16 changed rows and one additional proof. Compare `messages` (3 → 0) with `accounts` (2 → 2, both nicknames cleared). The database commits the proof with the writes. If a connection or report fails, check the ledger before retrying.

### 4. Verify the outcome

```sh
uv run --no-sync erasure ledger --demo
uv run --no-sync erasure verify --demo
uv run --no-sync erasure scan --demo
uv run --no-sync erasure --demo --key 101 --verified --report wallet-repeat.html
```

Look for a proven request, a verified chain, and the email and PAN-like matches in `import_queue`. The repeat dry run adds its own planned request with zero proposed changes. Reusing the consumed hash fails. To compare with an independently saved proof head, use `uv run --no-sync erasure verify --demo --anchor SAVED_PROOF_HASH`.

To reproduce the Forma preview from the CLI, use `uv run --no-sync erasure --demo --policy demo/shop.json --key 201 --verified --report forma-plan.html`. To demonstrate the Northstay blocker, use `uv run --no-sync erasure --demo --policy demo/travel.json --key 302 --verified`. The blocked command returns exit code 2.
