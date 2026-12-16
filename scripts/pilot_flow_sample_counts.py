"""Explicitly authorized single-date LVMS pilot; no publication."""
import argparse
from datetime import date
from pathlib import Path

from molstat.lvms.config import load_app_config
from molstat.lvms.flow_sample_adapter import FlowSampleAdapter
from molstat._statistics.flow_sample_runner import run_batch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--date", required=True, type=date.fromisoformat)
    parser.add_argument("--confirm-live", action="store_true")
    args = parser.parse_args()
    if not args.confirm_live or not date(2024, 1, 1) <= args.date < date.today():
        parser.error("Explicit live confirmation and a completed date are required")
    import os
    import msvcrt
    from datetime import timedelta

    root = Path(__file__).resolve().parents[1]
    runtime = (Path(os.environ["LOCALAPPDATA"]) / "MolStat-Dev" / "runtime").resolve()
    workspace = runtime / "flow-sample-pilot"
    config = load_app_config(args.config.resolve(), repository_root=root)
    if (args.config.resolve() != runtime / "lvms-config.json"
            or config.profile_directory != runtime / "edge-profile"
            or config.download_directory != runtime / "downloads"):
        parser.error("Pilot requires isolated MolStat-Dev configuration")
    workspace.mkdir(parents=True, exist_ok=True)
    with (workspace / "pilot.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            parser.error("Another FLOW pilot is active")
        try:
            adapter = FlowSampleAdapter(config)
            master = workspace / "pilot.csv"
            result = run_batch(master, adapter, start=args.date,
                               today=args.date + timedelta(days=1), limit=1,
                               progress=lambda row: print(row, flush=True))
            print(result)
            print(f"Pilot checkpoint: {master}")
            if result["remaining"]:
                raise SystemExit(1)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == "__main__":
    main()
