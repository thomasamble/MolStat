"""Interactive FLOW development console; never publishes data."""
import os
import runpy
import sys
from datetime import date, timedelta
from pathlib import Path
from collections import Counter

from molstat._statistics.flow_sample_counts import START_DATE, COMPLETE
from molstat._statistics.flow_sample_store import load_master


def status(master):
    rows = load_master(master)
    today = date.today()
    relevant = {d: r for d, r in rows.items() if START_DATE <= d < today}
    counts = Counter(r["Status"] for r in relevant.values())
    done = sum(counts[s] for s in COMPLETE)
    total = (today - START_DATE).days
    print(f"Confirmed: {done}/{total}; remaining: {total-done}")
    print(f"Statuses: {dict(counts)}")
    print("Confirmed samples:", sum(int(r["SampleCount"]) for r in relevant.values()
                                    if r["Status"] in COMPLETE))
    print("Out-of-range rows:", len(rows) - len(relevant))


def main():
    root = Path(__file__).resolve().parent
    runpy.run_path(str(root / "start_dev_python_felles.py"))["main"]()
    runtime = root.parent / "runtime"
    master = runtime / "flow-sample-pilot" / "pilot.csv"
    pilot = root / "scripts" / "pilot_flow_sample_counts.py"
    while True:
        print("\nMolStat-Dev | FLOW sample counts")
        print("1 Status / validate CSV\n2 Preview dates\n3 Fetch dates\n0 Exit")
        try:
            choice = input("Choice: ").strip()
            if choice == "0":
                return
            if choice == "1":
                status(master)
                continue
            if choice not in {"2", "3"}:
                continue
            start = date.fromisoformat(input("Start YYYY-MM-DD [2024-01-01]: ").strip() or str(START_DATE))
            end = date.fromisoformat(input("End YYYY-MM-DD [yesterday]: ").strip() or str(date.today()-timedelta(days=1)))
            limit = int(input("Maximum requests [30]: ").strip() or "30")
            fast = input("Experimental fast form (7-day range only)? [y/N]: ").strip().lower() == "y"
            args = ["--config", str(runtime / "lvms-config.json"), "--start-date", str(start),
                    "--end-date", str(end), "--limit", str(limit)]
            if fast:
                args.append("--fast-form")
            previous = sys.argv
            try:
                sys.argv = [str(pilot), *args, "--dry-run"]
                runpy.run_path(str(pilot), run_name="__main__")
                if choice == "3" and input("Type FETCH to authorize live requests: ") == "FETCH":
                    sys.argv = [str(pilot), *args, "--confirm-live"]
                    runpy.run_path(str(pilot), run_name="__main__")
            finally:
                sys.argv = previous
        except (ValueError, OSError, RuntimeError) as exc:
            print("Operation failed:", type(exc).__name__)
        except SystemExit as exc:
            print("Operation exit:", exc.code)
        except KeyboardInterrupt:
            print("\nCancelled; saved checkpoints are retained.")
        except EOFError:
            return


if __name__ == "__main__":
    main()
