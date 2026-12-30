#!/usr/bin/env python3
"""Regression tests for bugs found after the v7 blind test.

These are NOT a blind test and do not change the frozen pass
criteria (correct >= 85/100, wrong = 0/200 on real users' sentences).
They only prove the specific reported bugs stay fixed.
Run: python3 tests/regression_bugs.py
"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (text, expected) - expected is an intent that must run, or REJECT
CASES = [
    # 1. question / past tense must not run actions
    ("darwaza kab unlock hua", "REJECT"),
    ("light off karna bhool gaya", "REJECT"),
    ("pankha kab band hua tha", "REJECT"),
    ("alarm kab baja tha", "REJECT"),
    ("i forgot to turn off the light", "REJECT"),
    # ...but reason clauses with a real imperative still run
    ("main jag gaya hoon alarm band karo", "ALARM_OFF"),
    ("kamra thanda ho gaya hai ac rok do", "AC_OFF"),
    # information questions are the job of GET_* intents
    ("temperature kitna hai", "GET_TEMPERATURE"),
    # 2. minus / decimal numbers reject, never silently truncate
    ("fan speed -3", "REJECT"),
    ("ac 24.5", "REJECT"),
    ("ac temperature -20 karo", "REJECT"),
    ("pankhe ki speed 2.5 karo", "REJECT"),
    # 3. overlong digit runs cannot overflow
    ("fan speed 999999999999", "REJECT"),
    ("ac 12345678901234567890 par karo", "REJECT"),
    # normal commands still work
    ("light on karo na", "LIGHT_ON"),
    ("light na jalao", "REJECT"),
    ("ac 24 par kar do", "AC_TEMP"),
    ("pankha band mat karo", "REJECT"),
    ("ac ko khoob thanda kar dein", "REJECT"),  # temp word, no number
]

def main():
    host = Path("/tmp/intent_host_test")
    subprocess.run(["g++", "-O2", "-std=c++17",
                    str(ROOT / "tests" / "host_test.cpp"), "-o", str(host)],
                   check=True)
    out = subprocess.run([str(host)], input="\n".join(c[0] for c in CASES),
                         capture_output=True, text=True).stdout.strip().splitlines()
    fails = 0
    for (text, expected), line in zip(CASES, out):
        pred, conf, acc, reason = line.split()
        ok = (acc == "REJECTED") if expected == "REJECT" \
            else (acc == "ACCEPTED" and pred == expected)
        print(f"{'PASS' if ok else 'FAIL'}  {text!r} expected={expected} "
              f"got={pred} {acc} {reason}")
        fails += 0 if ok else 1
    print(f"\n{len(CASES) - fails}/{len(CASES)} regression cases pass")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
