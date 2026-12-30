"""Score the frozen model+guards (C++ host build of the exact firmware
inference code) on tests/test200.json, and compare against a simple
keyword baseline on the same 200 sentences.

Counts reported separately - never a single accuracy number:
  correct function / wrong function / good command rejected /
  must-reject correctly rejected.
Pass criteria were frozen in tests/PASS_CRITERIA.md before the test
sentences were written.
"""
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "training"))
from common import CALIB_TEMPLATES, INTENTS, OOD_PHRASES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def norm(t):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t.lower())).strip()


def overlap_check(cases):
    known = set()
    for phrases in list(INTENTS.values()) + list(CALIB_TEMPLATES.values()):
        for p in phrases:
            known.add(norm(p.replace("<num>", "24")))
            known.add(norm(p.replace("<num>", "3")))
    known |= {norm(p) for p in OOD_PHRASES}
    for burned_name in ("test200_v1_burned.json", "test200_v2_burned.json", "test200_v3_burned.json", "test200_v4_burned.json", "test200_v5_burned.json", "test200_v6_burned.json"):
        burned = f"{ROOT}/tests/{burned_name}"
        if os.path.exists(burned):
            known |= {norm(c["text"]) for c in json.load(open(burned))}
    return [c for c in cases if norm(c["text"]) in known]


def keyword_baseline(text):
    """Typical simple keyword code: object word + action word, first match
    wins. No negation handling, no threshold, no number range check,
    multi-command sentences execute the first command."""
    w = set(norm(text).split())
    has = lambda *xs: any(x in w for x in xs)
    if has("light", "batti", "lamp", "bulb"):
        if has("on", "jalao", "chala", "chalao"): return "LIGHT_ON"
        if has("off", "band", "bujha", "bujhao"): return "LIGHT_OFF"
    if has("pankha", "pankhe", "fan"):
        if has("speed", "raftaar"): return "FAN_SPEED"
        if has("on", "chala", "chalao", "start"): return "FAN_ON"
        if has("off", "band", "rok", "roko"): return "FAN_OFF"
    if has("ac", "conditioner"):
        if has("temperature", "degree") or any(x.isdigit() for x in w):
            return "AC_TEMP"
        if has("on", "chala", "chalao", "start"): return "AC_ON"
        if has("off", "band", "rok", "roko"): return "AC_OFF"
    if has("temperature", "garmi") and has("kitna", "kitni", "batao", "hai"):
        return "GET_TEMPERATURE"
    if has("status", "report"): return "GET_STATUS"
    if has("darwaza", "darwaze", "door"):
        if has("unlock", "kholo", "khol"): return "DOOR_UNLOCK"
        if has("lock", "tala"): return "DOOR_LOCK"
    if has("alarm"):
        if has("on", "lagao", "laga", "set", "chala"): return "ALARM_ON"
        if has("off", "band", "rok", "roko"): return "ALARM_OFF"
    if has("music", "gaana", "gana"):
        if has("play", "chalao", "chala", "lagao", "sunao"): return "MUSIC_PLAY"
        if has("stop", "band", "rok", "roko"): return "MUSIC_STOP"
    return "REJECT"


def score(cases, predictions):
    counts = dict(correct_function=0, wrong_function=0,
                  good_rejected=0, correct_rejected=0)
    wrong_list, rejected_good_list = [], []
    per_cat = {}
    for c, pred in zip(cases, predictions):
        cat = per_cat.setdefault(c["category"],
                                 dict(correct=0, wrong=0, rejected=0))
        if c["expected"] == "REJECT":
            if pred == "REJECT":
                counts["correct_rejected"] += 1; cat["rejected"] += 1
            else:
                counts["wrong_function"] += 1; cat["wrong"] += 1
                wrong_list.append((c, pred))
        else:
            if pred == c["expected"]:
                counts["correct_function"] += 1; cat["correct"] += 1
            elif pred == "REJECT":
                counts["good_rejected"] += 1; cat["rejected"] += 1
                rejected_good_list.append(c)
            else:
                counts["wrong_function"] += 1; cat["wrong"] += 1
                wrong_list.append((c, pred))
    return counts, per_cat, wrong_list, rejected_good_list


def main():
    cases = json.load(open(f"{ROOT}/tests/test200.json"))
    assert len(cases) == 200, len(cases)
    overlaps = overlap_check(cases)
    print(f"overlap with training/calibration phrases: {len(overlaps)}")
    for c in overlaps:
        print(f"  OVERLAP: {c['text']!r}")
    if overlaps:
        print("Test sentences must be replaced before scoring (see PASS_CRITERIA).")
        return 2

    subprocess.run(["g++", "-O2", "-std=c++17", f"{ROOT}/tests/host_test.cpp",
                    "-o", "/tmp/intent_host_test"], check=True)
    texts = [c["text"] for c in cases]
    t0 = time.time()
    out = subprocess.run(["/tmp/intent_host_test"], input="\n".join(texts),
                         capture_output=True, text=True, check=True).stdout.strip().split("\n")
    pc_ms = (time.time() - t0) * 1000 / len(cases)
    preds, reasons = [], []
    for line in out:
        intent, conf, verdict, reason = line.split()
        preds.append(intent if verdict == "ACCEPTED" else "REJECT")
        reasons.append(reason)

    for label, predictions in [("MODEL+GUARDS", preds),
                               ("KEYWORD BASELINE",
                                [keyword_baseline(t) for t in texts])]:
        counts, per_cat, wrong, rej_good = score(cases, predictions)
        print(f"\n{label}")
        print(f"  1. sahi function chala:        {counts['correct_function']}/100 valid")
        print(f"  2. sahi command reject hui:    {counts['good_rejected']}/100 valid")
        print(f"  3. GHALAT function chala:      {counts['wrong_function']}/200  <-- sab se ahem")
        print(f"  4. must-reject sahi reject:    {counts['correct_rejected']}/100")
        for cat, v in per_cat.items():
            print(f"     {cat:10s} correct={v['correct']} wrong={v['wrong']} rejected={v['rejected']}")
        for c, pred in wrong:
            print(f"     WRONG [{c['category']}] {c['text']!r} expected={c['expected']} ran={pred}")
        if label == "MODEL+GUARDS":
            model_counts = counts
            for c in rej_good:
                i = cases.index(c)
                print(f"     GOOD-REJECTED {c['text']!r} expected={c['expected']} reason={reasons[i]}")

    print(f"\nPC host timing: {pc_ms:.3f} ms/command (process + inference; "
          f"board timing is printed by the firmware itself)")
    passed = (model_counts["wrong_function"] == 0
              and model_counts["correct_function"] >= 85
              and model_counts["correct_rejected"] >= 90)
    print(f"PASS CRITERIA (frozen before test): {'PASS' if passed else 'FAIL'} "
          f"(wrong=0 required, correct>=85, correct_rejected>=90)")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
