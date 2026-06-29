#!/usr/bin/env python3
"""Run API tests with per-test timing, flag anything >5s."""
import subprocess
import sys
import os

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

cmd = [
    sys.executable, "-m", "pytest",
    "test/api/test_all_apis.py",
    "--tb=line", "-p", "no:warnings", "-q",
    "--timeout=5",
    "--durations=30",
]

print("Running API tests with 5s timeout...")
print("=" * 60)

result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
output = result.stdout + result.stderr
print(output)

# Parse durations and flag slow tests
slow_tests = []
for line in output.split("\n"):
    # Lines like "1.23s call     test_all_apis.py::TestX::test_y"
    if "s call" in line or "s setup" in line:
        try:
            parts = line.strip().split()
            duration_str = parts[0].replace("s", "")
            duration = float(duration_str)
            test_name = parts[2] if len(parts) > 2 else "unknown"
            if duration > 5.0:
                slow_tests.append((duration, test_name))
        except (ValueError, IndexError):
            pass

if slow_tests:
    print("\n" + "=" * 60)
    print(f"WARNING: {len(slow_tests)} test(s) exceeded 5 seconds:")
    for dur, name in sorted(slow_tests, reverse=True):
        print(f"  {dur:.2f}s - {name}")
else:
    print("\n" + "=" * 60)
    print("All tests completed within 5 seconds each.")

sys.exit(result.returncode)
