"""Run the C++ matcher (same code as firmware) on held-out in-scope cases
and out-of-scope phrases; every OOD phrase must be REJECTED."""
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(["g++", "-O2", "-std=c++17", f"{ROOT}/tests/host_test.cpp",
                "-o", "/tmp/intent_host_test"], check=True)
cases = json.load(open(f"{ROOT}/tests/test_inputs.json"))
demo = ["light on karo", "pankhe ki speed 3 karo", "ac ka temperature 24 kar do",
        "temperature kitna hai", "mujhe bhook lagi hai", "kal mausam kaisa hoga",
        "light band kar do", "status batao"]
texts = [c["text"] for c in cases] + demo
out = subprocess.run(["/tmp/intent_host_test"], input="\n".join(texts),
                     capture_output=True, text=True, check=True).stdout.strip().split("\n")
ok = 0
for c, line in zip(cases, out):
    intent, conf, verdict = line.split()
    good = (verdict == "REJECTED") if c["expected"] == "REJECTED" \
        else (intent == c["expected"] and verdict == "ACCEPTED")
    ok += good
    print(f"{'OK ' if good else 'FAIL'} expected={c['expected']:16s} "
          f"got={intent:16s} conf={conf} {verdict} | {c['text']}")
print("\ndemo commands:")
for t, line in zip(demo, out[len(cases):]):
    print(f"  {t:32s} -> {line}")
print(f"\nparity: {ok}/{len(cases)}")
raise SystemExit(0 if ok == len(cases) else 1)
