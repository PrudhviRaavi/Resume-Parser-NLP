"""
Unified Test Runner for Resume-Parser-NLP (Phase 8.9).

Discovers and runs all standalone test_*.py scripts once, reports
passed/failed/skipped counts with timings, and returns a non-zero exit
code if any required test fails.
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import List


def discover_test_files(root: Path) -> List[Path]:
    """Discover unique standalone test_*.py files under tests/ and root in deterministic order."""
    candidates = list((root / "tests").rglob("test_*.py")) + list(root.glob("test_*.py"))
    return sorted({p.resolve(): p for p in candidates}.values(), key=lambda p: p.as_posix())


def main() -> int:
    parser = argparse.ArgumentParser(description="Run all Resume-Parser-NLP test suites.")
    parser.add_argument("--with-regression-gate", action="store_true", help="Also run benchmarks/regression_gate.py after tests.")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    test_files = discover_test_files(root)

    if not test_files:
        print("No test_*.py files found.")
        return 1

    passed: List[str] = []
    failed: List[str] = []
    skipped: List[str] = []

    print(f"Discovered {len(test_files)} test scripts.\n")
    t_all = time.perf_counter()

    test_env = os.environ.copy()
    existing_pp = test_env.get("PYTHONPATH", "")
    test_env["PYTHONPATH"] = f"{root}{os.pathsep}{existing_pp}" if existing_pp else str(root)

    for test_path in test_files:
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, str(test_path)],
            cwd=str(root),
            env=test_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        elapsed = time.perf_counter() - t0
        if proc.returncode == 0:
            passed.append(test_path.name)
            print(f"[PASS] {test_path.name} ({elapsed:.2f}s)")
        else:
            failed.append(test_path.name)
            print(f"[FAIL] {test_path.name} ({elapsed:.2f}s, exit={proc.returncode})")
            if proc.stdout:
                print(proc.stdout[-800:])
            if proc.stderr:
                print(proc.stderr[-800:])

    if args.with_regression_gate:
        t0 = time.perf_counter()
        gate_proc = subprocess.run(
            [sys.executable, str(root / "benchmarks" / "regression_gate.py")],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        elapsed = time.perf_counter() - t0
        if gate_proc.returncode == 0:
            passed.append("benchmarks/regression_gate.py")
            print(f"[PASS] benchmarks/regression_gate.py ({elapsed:.2f}s)")
        else:
            failed.append("benchmarks/regression_gate.py")
            print(f"[FAIL] benchmarks/regression_gate.py ({elapsed:.2f}s, exit={gate_proc.returncode})")
            print(gate_proc.stdout[-800:])
            print(gate_proc.stderr[-800:])

    total_time = time.perf_counter() - t_all
    print("\n=== TEST SUMMARY ===")
    print(f"Passed: {len(passed)} | Failed: {len(failed)} | Skipped: {len(skipped)} | Total time: {total_time:.2f}s")
    if failed:
        print("Failed suites:", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
