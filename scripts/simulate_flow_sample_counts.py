"""Synthetic FLOW simulation. Never connects to LVMS or publishes data."""
from __future__ import annotations

import argparse
import csv
import random
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

from molstat._statistics.flow_sample_counts import HEADERS, START_DATE, parse_report
from molstat._statistics.flow_sample_runner import NoRows, run_batch


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=100)
    parser.add_argument("--delay", type=float, default=0.05)
    parser.add_argument("--scenario", choices=("normal", "mixed", "breaker"), default="normal")
    parser.add_argument("--workspace", type=Path, help="Resume an existing simulation workspace")
    args = parser.parse_args()
    if not 1 <= args.days <= 10000 or args.delay < 0:
        parser.error("Invalid days or delay")
    if args.workspace is None:
        workspace = Path(tempfile.mkdtemp(prefix="molstat-flow-simulation-"))
        (workspace / ".synthetic-flow").touch()
    else:
        workspace = args.workspace.resolve()
        if not (workspace / ".synthetic-flow").is_file():
            parser.error("Not a simulation workspace")
    master = workspace / "SYNTHETIC_master.csv"
    print(f"SYNTHETIC DATA ONLY | {workspace}", flush=True)

    def fetch(day: date) -> int:
        offset = (day - START_DATE).days
        if args.scenario == "breaker" and 3 <= offset <= 5:
            raise TimeoutError
        if args.scenario == "mixed" and offset % 17 == 4:
            raise TimeoutError
        if args.scenario == "mixed" and offset % 19 == 7:
            raise ValueError("Synthetic error")
        if day.weekday() >= 5 and offset % 3:
            raise NoRows
        count = random.Random(day.toordinal()).randint(1, 100)
        with tempfile.TemporaryDirectory(dir=workspace) as directory:
            report = Path(directory) / "report.csv"
            with report.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(HEADERS)
                writer.writerow(("FLOW-TAKST-OU", count, count))
            return parse_report(report)

    def progress(row: dict) -> None:
        status = row["Status"]
        color = "31" if status in {"ERROR", "TIMEOUT"} else "36" if row["IsWeekend"] == "TRUE" else "32"
        line = (f'{row["attempted"]:3}/{row["batch_total"]} '
                f'{row["attempted"] / row["batch_total"]:.0%} | {row["Date"]} '
                f'| {status:8} | {row["SampleCount"] or "-":>3} | ETA {row["eta"]:.1f}s')
        print(f"\033[{color}m{line}\033[0m" if sys.stdout.isatty() else line, flush=True)

    result = run_batch(master, fetch, today=START_DATE + timedelta(days=args.days),
                       delay=args.delay, progress=progress)
    print(result)
    print(f"Checkpoint: {master}")
    print(f'Resume: python scripts/simulate_flow_sample_counts.py --days {args.days} --workspace "{workspace}"')


if __name__ == "__main__":
    main()
