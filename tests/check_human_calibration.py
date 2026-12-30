#!/usr/bin/env python3
"""Check a human-written calibration CSV before it is used.

Usage: python3 tests/check_human_calibration.py human_calibration.csv

Reports: rows per task, people count, duplicates, and exact overlaps
with training/calibration phrases (those rows must not be used for
threshold selection). Then runs the current model+guards (host build)
over the sentences and prints the three counts. It does not change
any threshold; that decision happens after seeing these numbers.
"""
import csv, json, subprocess, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "training"))
from common import INTENTS, CALIB_TEMPLATES, OOD_PHRASES  # noqa: E402

TASKS = {
    1: "LIGHT_ON", 2: "LIGHT_OFF", 3: "FAN_ON", 4: "FAN_OFF",
    5: "FAN_SPEED", 6: "AC_ON", 7: "AC_OFF", 8: "AC_TEMP",
    9: "GET_TEMPERATURE", 10: "GET_STATUS", 11: "DOOR_LOCK",
    12: "DOOR_UNLOCK", 13: "ALARM_ON", 14: "ALARM_OFF",
    15: "MUSIC_PLAY", 16: "MUSIC_STOP", 17: "REJECT", 18: "REJECT",
}

def main(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    rows = [r for r in rows if r.get("text", "").strip()]
    print(f"rows: {len(rows)}  people: {len({r.get('person','') for r in rows})}")
    print("per task:", dict(sorted(Counter(r["task_number"] for r in rows).items())))
    texts = [r["text"].strip().lower() for r in rows]
    dupes = [t for t, n in Counter(texts).items() if n > 1]
    print(f"duplicates: {len(dupes)}")
    known = {t.lower() for v in INTENTS.values() for t in v} \
        | {t.lower() for v in CALIB_TEMPLATES.values() for t in v} \
        | {t.lower() for t in OOD_PHRASES}
    overlap = [t for t in texts if t in known]
    print(f"overlap with training/calibration (exclude these): {len(overlap)}")
    for t in overlap:
        print("  OVERLAP:", t)

    host = ROOT / "tests" / "host_test"
    subprocess.run(["g++", "-O2", "-std=c++17",
                    str(ROOT / "tests" / "host_test.cpp"), "-o", str(host)],
                   check=True)
    out = subprocess.run([str(host)], input="\n".join(texts),
                         capture_output=True, text=True).stdout.strip().splitlines()
    correct = good_rejected = wrong = correct_reject = 0
    for r, line in zip(rows, out):
        pred, conf, acc, reason = line.split()
        expected = TASKS[int(r["task_number"])]
        if expected == "REJECT":
            if acc == "REJECTED": correct_reject += 1
            else: wrong += 1; print("  WRONG:", r["text"], "->", pred)
        elif acc == "ACCEPTED" and pred == expected:
            correct += 1
        elif acc == "ACCEPTED":
            wrong += 1; print("  WRONG:", r["text"], "->", pred, "expected", expected)
        else:
            good_rejected += 1
            print("  GOOD-REJECTED:", r["text"], "expected", expected, reason, conf)
    print(f"\ncorrect={correct} good_rejected={good_rejected} "
          f"WRONG={wrong} correct_reject={correct_reject}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "human_calibration.csv")
