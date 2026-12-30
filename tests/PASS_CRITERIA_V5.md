# Pass criteria v5 - frozen BEFORE the fifth 200 test sentences

History: v1 FAIL (70/30/2/98), v2 FAIL (76/19/6/99), v3 FAIL
(88/12/2/98), v4 FAIL on correct count only (82/18/0/100 - wrong
function zero and correct rejection 100 achieved). All four tests
burned; overlap check excludes all of them. Changes since v4: wider
lexicon (geet/surat-e-haal/shuru/ghuma/check/...), longer context-clause
training, threshold safety margin 0.80.

Frozen at 2026-12-30T12:37:57Z, before v5 test generation.
Threshold: 0.80 (calibration: 62/64 correct, 0 wrong, 2 good-rejected,
0/40 unrelated accepted; float and INT8 calib accuracy both 100%).

Frozen file hashes (sha256):
- firmware/src/model.h        37dc0259267383089a3b235ab5bac92745b93880d77060649d17b2e304a1d2be
- firmware/src/intent_infer.h 47ad16ab5fbea6a4aafacf6fc925c7fa0acd53bcb147650298584f84b0e775de
- firmware/src/main.cpp       a8e0ad925191e5d86d01f373f0ea4b33448ffa97ac92e740f6888d4c8450478f
- training/common.py          96f7e01ca14ddfc91a37ee22cf9d7ae3cec3a7247097a2abe101a24f10bc73ef
- training/train.py           41195b5d6db01636a528a4f2f357c8c0d879a7a4100b317a987fd621c8ea9d36

## Test composition (same as before, new sentences, blind writer)
100 valid (incl. ~8 trailing polite "na"), 30 negated, 30 unrelated,
20 two-command, 20 number problems.

## Pass conditions (unchanged, all must hold)
1. **Wrong function calls: 0 out of 200. Zero tolerance.**
2. Correct function calls: at least 85 of 100 valid.
3. Correct rejections: at least 90 of 100 must-reject.
4. INT8 calibration accuracy within 1 point of float32 (100% both).
