# Daily FLOW sample counts — offline prototype

Report: PAT-DIT-ANTALL-FLOW-TAKST-OU. The intended date basis is arrival date.
No live LVMS adapter or SharePoint publisher is included yet.

## Run locally

From the repository root with the editable development installation:

    python -m pytest tests/test_flow_sample_counts.py -v
    python scripts/simulate_flow_sample_counts.py --days 100
    python scripts/simulate_flow_sample_counts.py --days 100 --scenario breaker

The simulator creates a marked temporary workspace outside the repository by
default. Its CSV is synthetic and must never be published. Use the printed
resume command to retry the same workspace with the normal scenario. For a
longer run, use --delay 0.5 and Ctrl+C, then resume. Each invocation attempts
at most 100 dates. Use --days 1200 to exercise repeated batches.

The checkpoint uses ISO dates, semicolon separators, UTF-8 BOM and explicit
statuses. Only OK and NO_ROWS are complete. Failed counts remain blank.
NO_ROWS must eventually be mapped only from the specific LVMS no-rows message.
Weekends are not skipped. A successful export with zero is OK.

## Production prerequisites

The adapter must enforce the 180-second timeout, isolate downloads, recover
sessions safely and close only owned browser resources. The checkpoint
currently requires a single writer. Production locking, richer diagnostics,
publication and deployment are not implemented. Obtain operational approval
before historical backfill. Do not commit production data or logs.
