"""Explicitly authorized bounded LVMS pilot; no publication."""
import argparse
import json
import sys
import time
from collections import Counter
from uuid import uuid4
from datetime import date, timedelta, datetime, timezone
from pathlib import Path

from molstat.lvms.config import load_app_config
from molstat.lvms.flow_sample_adapter import FlowSampleAdapter
from molstat._statistics.flow_sample_runner import run_batch
from molstat._statistics.flow_sample_counts import COMPLETE, START_DATE, pending_dates
from molstat._statistics.flow_sample_store import load_master


from molstat._statistics.flow_sample_publication import master_path, migrate


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--incremental', action='store_true')
    parser.add_argument('--date', type=date.fromisoformat)
    parser.add_argument('--start-date', type=date.fromisoformat)
    parser.add_argument('--end-date', type=date.fromisoformat)
    parser.add_argument('--limit', type=int, default=30)
    parser.add_argument('--fast-form', action='store_true', help='Experimental shorter form action pauses')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--confirm-live', action='store_true')
    mode.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    if args.incremental:
        if args.date or args.start_date or args.end_date or args.fast_form:
            parser.error('Incremental mode uses standard form and automatic dates')
        args.start_date, args.end_date = START_DATE, date.today() - timedelta(days=1)
    elif args.date and not (args.start_date or args.end_date):
        args.start_date = args.end_date = args.date
    elif args.date or not (args.start_date and args.end_date):
        parser.error('Use --date or both --start-date and --end-date')
    if not START_DATE <= args.start_date <= args.end_date < date.today():
        parser.error('Only completed calendar days since 2024 are allowed')
    if not 1 <= args.limit <= 100:
        parser.error('Batch limit must be between 1 and 100')
    if args.fast_form and (args.end_date - args.start_date).days >= 7:
        parser.error('Fast form pilot is limited to seven calendar days')
    return args


def show_progress(row):
    line = (f"{row['attempted']}/{row['batch_total']} "
          f"({100 * row['attempted'] / row['batch_total']:.0f}%) "
          f"{row['Date']} {row['Weekday']} {row['Status']} "
          f"count={row['SampleCount'] or '-'} duration={row['duration']:.1f}s ETA={row['eta']:.0f}s")
    color = '31' if row['Status'] not in COMPLETE else ('36' if row['IsWeekend'] == 'TRUE' else '32')
    print(f'\x1b[{color}m{line}\x1b[0m' if sys.stdout.isatty() and sys.platform != 'win32' else line, flush=True)


def main():
    args = parse_args()
    import os

    root = Path(__file__).resolve().parents[1]
    runtime = (Path(os.environ["LOCALAPPDATA"]) / "MolStat-Dev" / "runtime").resolve()
    workspace = runtime / "flow-sample-pilot"
    config = load_app_config(args.config.resolve(), repository_root=root)
    if (args.config.resolve() != runtime / "lvms-config.json"
            or config.profile_directory != runtime / "edge-profile"
            or config.download_directory != runtime / "downloads"):
        raise ValueError("Pilot requires isolated MolStat-Dev configuration")
    master = master_path(workspace)
    if args.dry_run:
        completed = {day for day, row in load_master(master).items() if row["Status"] in COMPLETE}
        days = pending_dates(completed, today=args.end_date + timedelta(days=1),
                             start=args.start_date, limit=args.limit)
        print(f"Dry run: {len(days)} pending dates; no LVMS requests sent")
        for day in days:
            print(day.isoformat())
        return
    import msvcrt
    workspace.mkdir(parents=True, exist_ok=True)
    with (workspace / "pilot.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise RuntimeError("Another FLOW pilot is active")
        try:
            adapter = FlowSampleAdapter(config, fast_form=args.fast_form)
            master = workspace / "pilot.csv"
            completed = {day for day, row in load_master(master).items() if row["Status"] in COMPLETE}
            days = pending_dates(completed, today=args.end_date + timedelta(days=1),
                                 start=args.start_date, limit=args.limit)
            print(f"Period: {args.start_date} to {args.end_date}; pending this batch: {len(days)}")
            log_path = workspace / "attempts.jsonl"
            batch_id = uuid4().hex
            counts = Counter()
            started = time.monotonic()

            def progress(row):
                event = {**row, "batch_id": batch_id, "fast_form": args.fast_form,
                         "timestamp": datetime.now(timezone.utc).isoformat()}
                with log_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(event) + "\n")
                    handle.flush()
                counts[row["Status"]] += 1
                show_progress(row)

            result = run_batch(master, adapter, start=args.start_date,
                               today=args.end_date + timedelta(days=1), limit=args.limit,
                               progress=progress)
            print(result)
            print(f'Batch outcomes: {dict(counts)}; runtime: {time.monotonic() - started:.1f}s')
            print(f'Attempt log: {log_path}')
            print(f"Master checkpoint: {master}")
            if result['reason'] != 'finished' or any(counts[s] for s in ('ERROR', 'TIMEOUT')):
                raise SystemExit(1)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == "__main__":
    main()
