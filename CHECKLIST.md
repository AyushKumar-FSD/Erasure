# Delivery checklist

Run the [three-command quick start](README.md#three-command-quick-start) in the
checkout. Stop at the dry run to inspect the plan before confirming anything.
Run `uv run --locked --python 3.12 --extra demo --extra public --extra test python -m pytest -q`.
The last section
separates implementation from checks that still require a different environment.

## Engine and safety

| Status | Requirement | How to verify |
| --- | --- | --- |
| Done | Real PostgreSQL catalog graph, composite keys, self-links and cycles | Run `tests/test_catalog.py` and select **accounts** and **messages** in the report. |
| Done | Find and deduplicate all dependent rows for one subject | Run `tests/test_plan.py`. It reaches a row through a cycle and excludes a neighbouring composite key. Traversal follows inbound FKs in one schema. |
| Done | Default deny, including an empty reachable table | Run `test_default_deny_and_retention` in `tests/test_policy.py`. |
| Done | Delete, anonymize selected columns, retain with reason and expiry, skip | Inspect `demo/policy.json`. Run `tests/test_cli.py` and review the table plan. |
| Done | Detect unsafe references, trigger effects, cascade and retention conflicts | Run `tests/test_policy.py`. It also blocks another reachable root, an immediate cycle and an external FK. |
| Done | Dry run by default, per-table counts and SHA-256 | Run quick start command two and inspect the terminal and offline plan. No application rows change. |
| Done | Explicit, verified, exact one-use confirmation | Run `tests/test_executor.py`. It rejects changed data, policy, subject, unverified plans and replay. |
| Done | Atomic child-first writes, deferrable cycles, before/after and mismatch checks | Run `test_child_first_and_deferred_cycle` and `test_mid_write_count_mismatch_rolls_back`. |
| Done | Limit lock waits on large tables | Review `erasure/executor.py`, run `test_policy_change_and_competing_lock` and reproduce the indexed benchmark. Lock duration depends on the selected rows and workload. |
| Done | Append-only, hash-chained proof with no raw subject or row data | Run `tests/test_audit.py`. It tests a personal-format primary key, a refused truncate and a deliberately corrupted link. Inspect the numeric relation IDs and counts in `erasure/audit.py`. |
| Done | Verify proof and optional independent anchor | Run `uv run --no-sync erasure verify --demo` after the confirmed demo. Repeat with `--anchor` and a saved proof hash. |
| Done | Proof failure aborts application changes | Run `test_proof_write_failure_aborts_erasure` in `tests/test_executor.py`. |
| Done | Post-commit email, Indian mobile, Aadhaar-format and PAN-format scan | Run `uv run --no-sync erasure scan --demo` and `test_unlinked_residue_counts_only`. Review the import queue finding. |
| Done | Received, verified, planned, executed and proven ledger | Run `uv run --no-sync erasure ledger --demo`. The CLI test checks all five timestamps in sequence. |
| Done | Configurable inactivity notice and minimum processing-log retention | Inspect `timing` and `processed_at` in the policy. Run `tests/test_policy.py`. Identity, notice delivery and inactivity dates are operator inputs. |

## Interface and project

| Status | Requirement | How to verify |
| --- | --- | --- |
| Done | Readable CLI, useful errors and empty states | Run `erasure --help` in the environment, try `--demo --key 101 --confirm wrong`, and verify an empty chain before the first execution. |
| Done | Local website with searchable customers, a live FK graph, policy views, plan confirmation and downloadable reports | Open [the dashboard](http://127.0.0.1:8765/) after [starting it](README.md#open-the-website). Follow the browser demo in [DEMO.md](DEMO.md). |
| Done | Three selectable demo websites with 11 customer examples and 32 tables | Open Mintline, Forma and Northstay in **Demo studio**. Run `test_site_examples_and_isolation` in `tests/test_web.py` for all customers, site boundaries, cross-site confirmation rejection and the retention blocker. |
| Done | Field-level examples backed by PostgreSQL | Click a customer record or graph node. Check its current values, proposed changes, types, key flags and references. Compare Forma #202 and #203. Inspect the downloaded report for absence of sample values. |
| Done | Web safety and browser checks | Run `tests/test_web.py` to test same-origin checks, asset restrictions, exact hashes, proof and repeat safety. Customer search, graph details, filters, themes, phone layout and the confirmation dialog were checked in the browser. |
| Done | Self-contained report with interactive graph, action filter, plan, counts and chain status | Open `erasure-report.html` after each stage. Select a graph node, filter by retention and compare the proof section. The CLI test checks the embedded records. |
| Done | Light and dark themes, restrained colours, consistent typography and spacing | Inspect `erasure/report.html` and toggle the theme. The report uses system sans and monospace faces, a compact table and a labelled SVG graph. |
| Done | Working source, separated modules and few dependencies | Inspect `erasure/` and `pyproject.toml`. Runtime uses Python, Psycopg and PostgreSQL. No application service is needed. |
| Done | One-command sample startup with synthetic fintech records | Run quick start command one. Inspect the 13 tables in `demo/seed.sql`, including the guarded journal, unlinked queue, composite accounts, self-references and cycle. |
| Done | Property tests for referential integrity, remaining rows, idempotence and counts | Run `tests/test_properties.py`. Hypothesis generates 30 layouts, checks FK anti-joins, preserves a control subject and checks a second confirmed plan. |
| Done | Real mid-run crash rollback | Run `tests/test_crash.py`. A subprocess exits immediately after PostgreSQL acknowledges its first DELETE. Another session checks rows and ledger, then retries the plan. |
| Done | Measured benchmark around one million rows | Follow the two benchmark commands in the README. Each measured run starts with 1,000,000 events and verifies 999,000 remaining. |
| Done | CI configuration | Inspect `.github/workflows/test.yml`. It starts PostgreSQL 16 and runs pytest for pushes and pull requests. |
| Done | README, three-command setup, architecture, design decisions and DPDP references | Inspect [README.md](README.md), including the official Act, Rules and commencement links. |
| Done | Threat model, legal disclaimer and explicit coverage limits | Review the README sections on backups, replicas, logs, search indexes, processors, re-identification and proof tampering. |
| Done | Browser and CLI demonstration | Follow [DEMO.md](DEMO.md) with an unused synthetic key. |
| Done | Disposable public sessions | Run `tests/test_public.py` to check real SQL effects, visitor isolation, reset, expiry and proof verification. |
| Done | No mocked engine, placeholders, production identifiers, application-specific table names in the engine or extra infrastructure | Inspect the SQL in `erasure/`, the synthetic seed and the integration tests. The fixed `erasure_meta` schema holds only the tool's own state. |
| Done | Short plan first, incremental implementation, testing at each milestone | Read [the original plan](docs/development-plan.md) and `git log --reverse --oneline`. Local milestone runs passed 1, 2, 5, 8, 10 and finally 17 tests. |

## Verification still open

| Status | Check | How to verify |
| --- | --- | --- |
| Not done | Visual inspection of the separate offline report | The browser blocked local file previews. The live dashboard was checked separately. Open downloaded report HTML locally to inspect the offline layout. JavaScript syntax and embedded data were checked. |
| Not done | Hosted deployment verification | Check the Actions run and exercise the deployed HTTPS URL from two browser profiles. |
| Not done | Production concurrency or a million-row single-subject erase | The measured workload removes 1,000 children of one subject from a million-row table. Test the intended workload and lock durations on a staging copy before deployment. |
