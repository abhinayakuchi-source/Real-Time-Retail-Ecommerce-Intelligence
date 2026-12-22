"""Run the whole pipeline in order, stopping at the first failure.

Run from the project root:
  python scripts/run_pipeline.py                  incremental raw load, then every step
  python scripts/run_pipeline.py --full           full refresh of raw instead
  python scripts/run_pipeline.py --from core      start at a named step
  python scripts/run_pipeline.py --list           show the plan only
  python scripts/run_pipeline.py --with-fx --with-excel --keep-going
Exit code 0 = all steps passed, 1 = a step failed.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]

Step = Tuple[str, str, List[str]]


def build_plan(full: bool = False, with_fx: bool = False, with_excel: bool = False,
               start: Optional[str] = None) -> List[Step]:
    steps: List[Step] = [
        ("ddl", "scripts/run_ddl.py", []),
        ("raw", "scripts/load_raw.py" if full else "scripts/run_incremental.py", []),
        ("staging", "scripts/run_transform.py", []),
        ("core", "scripts/run_core.py", []),
        ("analytics", "scripts/run_analytics.py", []),
        ("customers", "scripts/run_customer_analytics.py", []),
        ("forecast", "scripts/run_forecast_anomaly.py", []),
        ("hypothesis", "scripts/run_hypothesis_tests.py", []),
        ("eda", "scripts/run_eda.py", []),
    ]
    if with_fx:
        steps.append(("fx", "scripts/run_fx.py", ["--cover-olist"]))
    if with_excel:
        steps.append(("excel", "scripts/export_excel.py", []))
    steps += [("dictionary", "scripts/generate_data_dictionary.py", []),
              ("results", "scripts/generate_results_summary.py", [])]
    if start:
        names = [s[0] for s in steps]
        if start not in names:
            raise ValueError(f"Unknown step '{start}'. Steps: {', '.join(names)}")
        steps = steps[names.index(start):]
    return steps


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the full pipeline")
    parser.add_argument("--full", action="store_true", help="full refresh of raw")
    parser.add_argument("--from", dest="start", help="step name to start from")
    parser.add_argument("--with-fx", action="store_true")
    parser.add_argument("--with-excel", action="store_true")
    parser.add_argument("--keep-going", action="store_true", help="continue after a failure")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    try:
        plan = build_plan(args.full, args.with_fx, args.with_excel, args.start)
    except ValueError as exc:
        print(f"[FAIL] {exc}")
        return 1
    if args.list:
        for i, (name, script, extra) in enumerate(plan, 1):
            print(f"{i:>2}. {name:<11} {script} {' '.join(extra)}")
        return 0

    results = []
    for name, script, extra in plan:
        print(f"\n===== {name}: {script} =====", flush=True)
        started = time.time()
        code = subprocess.run([sys.executable, script, *extra], cwd=ROOT).returncode
        results.append((name, code, time.time() - started))
        if code != 0 and not args.keep_going:
            print(f"\n[FAIL] Step '{name}' exited with code {code}. "
                  f"Fix it, then rerun with --from {name}")
            break
    print(f"\n{'Step':<12}{'Result':<8}{'Seconds':>9}")
    for name, code, secs in results:
        print(f"{name:<12}{'ok' if code == 0 else 'FAIL':<8}{secs:>9.1f}")
    failed = [r for r in results if r[1] != 0]
    if failed or len(results) < len(plan):
        return 1
    print("\n[OK] Pipeline complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())