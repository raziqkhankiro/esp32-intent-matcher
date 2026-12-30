# Pass criteria v4 - frozen BEFORE the fourth 200 test sentences

History: v1 FAIL (70/30/2/98), v2 FAIL (76/19/6/99), v3 FAIL
(88/12/2/98) - correct function and correct rejection passed in v3,
wrong function (2) did not. All three tests burned; overlap check
excludes all of them. Changes since v3: infinitive negation forms
(lagana/rokna/...), speed-word-without-number guard, object-presence
guard (predicted intent's object must be mentioned), polite-form
augmentation, threshold selection with safety margin.

Frozen at 2026-12-30T12:34:02Z, before v4 test generation.
Threshold: 0.85 (calibration: 60/64 correct, 0 wrong, 4 good-rejected,
0/40 unrelated accepted; float and INT8 calib accuracy both 100%).

Frozen file hashes (sha256):
- firmware/src/model.h        1abc006ed37804aae55be028545d671c2fcbf20bf7c36fee7e8abccacef52a73
- firmware/src/intent_infer.h 47ad16ab5fbea6a4aafacf6fc925c7fa0acd53bcb147650298584f84b0e775de
- firmware/src/main.cpp       a8e0ad925191e5d86d01f373f0ea4b33448ffa97ac92e740f6888d4c8450478f
- training/common.py          73b74311dead1e37cbcdda5630a21bca9ec87829583f5751c0bebc8022f6bb8f
- training/train.py           e9fd96c6c8dd9b24abab11699c9369cb134e510841c51af254f8e718a886beba

## Test composition (same as before, new sentences, blind writer)
100 valid (incl. ~8 trailing polite "na"), 30 negated, 30 unrelated,
20 two-command, 20 number problems.

## Pass conditions (unchanged, all must hold)
1. **Wrong function calls: 0 out of 200. Zero tolerance.**
2. Correct function calls: at least 85 of 100 valid.
3. Correct rejections: at least 90 of 100 must-reject.
4. INT8 calibration accuracy within 1 point of float32 (100% both).
