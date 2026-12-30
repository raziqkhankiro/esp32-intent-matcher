# Pass criteria v7 - frozen BEFORE the seventh 200 test sentences

History (correct / good-rejected / wrong / correct-rejected):
v1 70/30/2/98, v2 76/19/6/99, v3 88/12/2/98, v4 82/18/0/100,
v5 87/13/1/99, v6 86/14/1/99. All FAIL under the frozen conditions;
all six tests burned, overlap check excludes all of them. Changes
since v6: temperature-word-without-number guard, wider status/music
lexicon. This is the final cycle; the result is reported as-is.

Frozen at 2026-12-30T12:42:44Z, before v7 test generation.
Threshold: 0.72 (calibration: 63/64 correct, 0 wrong, 1 good-rejected,
0/40 unrelated accepted float; float and INT8 calib accuracy 100%).

Frozen file hashes (sha256):
- firmware/src/model.h        c595648a64e804b81f24ce87bc0b83e39581f1e9109c18ba376e5094235b5721
- firmware/src/intent_infer.h 60937c6d59ef6bdc8fe5a46f7862e4a3d5b3b92ebd0486dff9689d9a19dd75c6
- firmware/src/main.cpp       a8e0ad925191e5d86d01f373f0ea4b33448ffa97ac92e740f6888d4c8450478f
- training/common.py          93c324dcfbce4367c46c7821a01eea13f0f84b629f07518ef9a339dcbc5b3d5a
- training/train.py           41195b5d6db01636a528a4f2f357c8c0d879a7a4100b317a987fd621c8ea9d36

## Test composition (same as before, new sentences, blind writer)
100 valid (incl. ~8 trailing polite "na"), 30 negated, 30 unrelated,
20 two-command, 20 number problems.

## Pass conditions (unchanged, all must hold)
1. **Wrong function calls: 0 out of 200. Zero tolerance.**
2. Correct function calls: at least 85 of 100 valid.
3. Correct rejections: at least 90 of 100 must-reject.
4. INT8 calibration accuracy within 1 point of float32 (100% both).
