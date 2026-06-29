#!/usr/bin/env python3
"""Run all API test classes in batches with per-test timing, flag >5s."""
import subprocess, sys, os, re, time, json

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# All test classes in test_all_apis.py (from grep)
ALL_CLASSES = [
    "TestHealth", "TestAuth", "TestMarketKline", "TestMarketTick",
    "TestMarketIntraday", "TestAdminMarket", "TestStrategy", "TestBacktest",
    "TestOrders", "TestPositions", "TestAccounts", "TestPortfolio",
    "TestConfig", "TestAuxiliary", "TestAdminDashboard", "TestUnauthenticated",
    "TestStrategyDetail", "TestStrategyCombo", "TestBacktestDetail",
    "TestTradeManagement", "TestReportAPI", "TestConfigDetail",
    "TestMonitorDetail", "TestSystemAdmin", "TestAccountDetail",
    "TestRiskDetail", "TestStrategyExport", "TestFactorDetail",
    "TestSymbolDetail", "TestBacktestCompare", "TestPortfolioDetail",
    "TestCustomStrategy", "TestOptimizerRun", "TestFactorBuiltin",
    "TestWSHttpEndpoints", "TestAuthEdgeCases", "TestErrorHandling",
]

BASE_CMD = [
    sys.executable, "-m", "pytest", "test/api/test_all_apis.py",
    "-p", "no:warnings", "-q",
    "--timeout=5", "--timeout_method=signal",
    "--durations=0",
]

total_passed = 0
total_failed = 0
total_skipped = 0
total_time = 0.0
long_tests = []  # [(duration, test_name, class_name)]

for cls_name in ALL_CLASSES:
    cls_start = time.time()
    cmd = BASE_CMD + ["-k", cls_name]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        duration = time.time() - cls_start
        output = r.stdout + r.stderr

        # Parse counts
        m = re.search(r'(\d+) passed', output)
        passed = int(m.group(1)) if m else 0
        m = re.search(r'(\d+) failed', output)
        failed = int(m.group(1)) if m else 0
        m = re.search(r'(\d+) skipped', output)
        skipped = int(m.group(1)) if m else 0

        total_passed += passed
        total_failed += failed
        total_skipped += skipped
        total_time += duration

        # Parse individual durations
        for line in output.split("\n"):
            m = re.match(r'^\s*([\d.]+)s\s+(call|setup)\s+.*::(\w+)::(\w+)', line)
            if m:
                dur = float(m.group(1))
                test_name = f"{m.group(3)}::{m.group(4)}"
                if dur > 5.0:
                    long_tests.append((dur, test_name, cls_name))

        status = "✓" if failed == 0 else "✗"
        print(f"  {status} {cls_name}: {passed}P {failed}F {skipped}S ({duration:.2f}s)")

        # Print any test over 5s immediately
        for dur, tname, _ in [(d, n, c) for d, n, c in long_tests if c == cls_name]:
            print(f"    ⚠ SLOW: {dur:.2f}s - {tname}")

    except subprocess.TimeoutExpired:
        print(f"  ✗ {cls_name}: TIMEOUT (>120s)")
        total_failed += 1
    except Exception as e:
        print(f"  ✗ {cls_name}: ERROR - {e}")

print(f"\n{'='*60}")
print(f"Total: {total_passed} passed, {total_failed} failed, {total_skipped} skipped")
print(f"Wall time: {total_time:.1f}s")
print()

if long_tests:
    print(f"⚠ {len(long_tests)} test(s) exceeded 5 seconds:")
    long_tests.sort(reverse=True)
    for dur, name, cls_name in long_tests:
        print(f"  {dur:.2f}s - {name}  [{cls_name}]")
else:
    print("✓ All tests completed within 5 seconds each.")

# Write report to file
report = {
    "passed": total_passed,
    "failed": total_failed,
    "skipped": total_skipped,
    "total_time_s": round(total_time, 2),
    "long_tests": [{"duration_s": d, "test": n, "class": c} for d, n, c in long_tests],
}
with open("/tmp/api_timing_report.json", "w") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)
print(f"\nReport saved to /tmp/api_timing_report.json")
sys.exit(0 if total_failed == 0 else 1)
