#!/usr/bin/env python3
"""All tests, side by side: most of the time they only wait for Audi's timers. Exit code 1 if one fails."""
import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def names(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from names(test)
        else:
            yield test.id()


def one(name):
    return name, subprocess.run([sys.executable, "-m", "unittest", name], cwd=HERE, capture_output=True, text=True)


if __name__ == "__main__":
    tests = sorted(names(unittest.defaultTestLoader.discover(str(HERE))))
    bad = skipped = 0
    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        for name, done in pool.map(one, tests):
            skipped += "skipped=" in done.stderr
            if done.returncode:
                bad += 1
                print(f"FAILED {name}\n{done.stderr}")
    print(f"{len(tests) - bad - skipped} passed, {bad} failed, {skipped} skipped")
    sys.exit(1 if bad else 0)
