# Erasure implementation plan

Build a PostgreSQL CLI with dry runs as the default. Follow incoming foreign
keys from one primary key to dependent rows. Never expand from a child into
shared parents. Treat that ownership assumption as a policy review item.

1. Read the PostgreSQL catalogs and test composite, self and cyclic edges.
2. Compute row sets to a fixed point and fingerprint exact plans.
3. Validate policy, retention and timing. Deny incomplete coverage.
4. Rebuild a confirmed plan inside a transaction, apply and check every change.
5. Record the request and chained proof, verify the chain and scan for residue.
6. Ship the offline report, synthetic demo, generated schema tests, crash test,
   measured benchmark, CI, README and two-minute walkthrough.

Run the tests at each step and commit each working milestone separately.

## Layout

    erasure/        CLI, catalog, planner, policy, execution, audit, scan, report
    demo/           disposable PostgreSQL setup, seed SQL and policy
    tests/          PostgreSQL integration and property tests
    bench/          reproducible large-table measurement
    .github/        continuous integration
    README.md       setup, design decisions, safety boundaries and law mapping
    DEMO.md         live walkthrough
