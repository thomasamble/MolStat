"""Explicitly authorized bounded LVMS pilot; no publication."""
import argparse
from datetime import date, timedelta
from pathlib import Path

from molstat.lvms.config import load_app_config
from molstat.lvms.flow_sample_adapter import FlowSampleAdapter
from molstat._statistics.flow_sample_runner import run_batch
from molstat._statistics.flow_sample_counts import COMPLETE, START_DATE, pending_dates
from molstat._statistics.flow_sample_store import load_master


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--date', type=date.fromisoformat)
    parser.add_argument('--start-date', type=date.fromisoformat)
    parser.add_argument('--end-date', type=date.fromisoformat)
    parser.add_argument('--limit', type=int, default=7)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--confirm-live', action='store_true')
    mode.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    if args.date and not (args.start_date or args.end_date):
        args.start_date = args.end_date = args.date
    elif args.date or not (args.start_date and args.end_date):
        parser.error('Use --date or both --start-date and --end-date')
    if not START_DATE <= args.start_date <= args.end_date < date.today():
        parser.error('Only completed calendar days since 2024 are allowed')
    if not 1 <= args.limit <= 7 or (args.end_date - args.start_date).days >= 7:
        parser.error('Pilot is limited to seven calendar days')
    return args


def show_progress(row):
    print(f"{row['attempted']}/{row['batch_total']} "
          f"({100 * row['attempted'] / row['batch_total']:.0f}%) "
          f"{row['Date']} {row['Weekday']} {row['Status']} "
          f"count={row['SampleCount'] or '-'} ETA={row['eta']:.0f}s", flush=True)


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
    master = workspace / "pilot.csv"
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
            adapter = FlowSampleAdapter(config)
            master = workspace / "pilot.csv"
            result = run_batch(master, adapter, start=args.start_date,
                               today=args.end_date + timedelta(days=1), limit=args.limit,
                               progress=show_progress)
            print(result)
            print(f"Pilot checkpoint: {master}")
            if result["remaining"]:
                raise SystemExit(1)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == "__main__":
    main()
