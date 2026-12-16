"""Interactive FLOW development console; never publishes data."""
import os
import runpy
import sys
from datetime import date, timedelta
from pathlib import Path
from collections import Counter




def status(master):
    from molstat._statistics.flow_sample_counts import START_DATE, COMPLETE
    from molstat._statistics.flow_sample_store import load_master
    from molstat._statistics.flow_sample_diagnostics import read_attempts, remaining_eta, bar
    rows = load_master(master)
    today = date.today()
    relevant = {d: r for d, r in rows.items() if START_DATE <= d < today}
    counts = Counter(r["Status"] for r in relevant.values())
    done = sum(counts[s] for s in COMPLETE)
    total = (today - START_DATE).days
    print(f"Confirmed: {done}/{total}; remaining: {total-done}")
    events, invalid = read_attempts(master.with_name("attempts.jsonl"))
    eta = remaining_eta(events, total-done)
    print(bar(done, total))
    print("Estimated remaining runtime:", "unknown" if eta is None else f"{eta//3600}h {eta%3600//60}m")
    print("Remaining batches at 100:", (total-done+99)//100)
    print("Invalid journal lines:", invalid)
    print(f"Statuses: {dict(counts)}")
    print("Confirmed samples:", sum(int(r["SampleCount"]) for r in relevant.values()
                                    if r["Status"] in COMPLETE))
    print("Out-of-range rows:", len(rows) - len(relevant))


def main():
    root = Path(__file__).resolve().parent
    runpy.run_path(str(root / "start_dev_python_felles.py"))["main"]()
    from molstat._statistics.flow_sample_counts import START_DATE
    from molstat._statistics.flow_sample_store import load_master
    from molstat._statistics.flow_sample_diagnostics import coverage, failures, read_attempts, bar, color
    runtime = root.parent / "runtime"
    from molstat._statistics.flow_sample_publication import master_path, publish
    workspace = runtime / "flow-sample-pilot"
    pilot = root / "scripts" / "pilot_flow_sample_counts.py"
    while True:
        print("\nMolStat-Dev | FLOW sample counts")
        print("1 Collection status\n2 Preview dates\n3 Fetch dates\n4 Data coverage\n5 Failed requests\n6 Validate CSV\n7 Automatic incremental collection\n8 Generate local publication\n0 Exit")
        try:
            choice = input("Choice: ").strip()
            master = master_path(workspace)
            if choice == "0":
                return
            if choice == "1":
                status(master)
                continue
            if choice == "4":
                for period, (done, total) in coverage(load_master(master), date.today()).items():
                    print(color(f"{period:7} {bar(done,total)} {done}/{total}", "32" if done == total else "33", sys.stdout))
                continue
            if choice == "5":
                events, invalid = read_attempts(master.with_name("attempts.jsonl"))
                failed = failures(load_master(master), events)
                for day, state, attempts, error, timestamp in failed:
                    print(color(f"{day} {state} logged attempts={attempts} {error} {timestamp}", "31", sys.stdout))
                print(f"Unresolved dates: {len(failed)}; invalid journal lines: {invalid}")
                continue
            if choice == "6":
                if not master.exists():
                    print("No checkpoint yet.")
                else:
                    rows = load_master(master)
                    outside = sum(not START_DATE <= day < date.today() for day in rows)
                    print(f"CSV structure valid; rows={len(rows)}; out-of-range={outside}")
                continue
            if choice == "8":
                import msvcrt
                workspace.mkdir(parents=True, exist_ok=True)
                with (workspace / "pilot.lock").open("a+b") as lock:
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                    try:
                        destination = workspace / "FLOW_SampleCounts.csv"
                        count = publish(master_path(workspace), destination, today=date.today())
                        print(f"Published {count} dates locally: {destination}")
                    finally:
                        lock.seek(0)
                        msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
                continue
            if choice not in {"2", "3", "7"}:
                continue
            if choice == "7":
                args = ["--config", str(runtime / "lvms-config.json"), "--incremental", "--limit", input("Maximum requests [30]: ").strip() or "30"]
            else:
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
                if choice in {"3", "7"} and input("Type FETCH to authorize live requests: ") == "FETCH":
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
