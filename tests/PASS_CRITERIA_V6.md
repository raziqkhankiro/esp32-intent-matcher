# Pass criteria v6 - frozen BEFORE the sixth 200 test sentences

History (correct / good-rejected / wrong / correct-rejected):
v1 70/30/2/98, v2 76/19/6/99, v3 88/12/2/98, v4 82/18/0/100,
v5 87/13/1/99. All FAIL under the frozen conditions; all five tests
burned, overlap check excludes all of them. Changes since v5:
negation guard also triggers next to a device noun (scope window
-1..+2 tokens), wider status/music lexicon.

Frozen at 2026-12-30T12:40:14Z, before v6 test generation.
Threshold: 0.74 (calibration: 63/64 correct, 0 wrong, 1 good-rejected,
0/40 unrelated accepted; float and INT8 calib accuracy both 100%).

Frozen file hashes (sha256):
- firmware/src/model.h        05e551e8ceca90c381c028c8475016fc6ca9843b0a2aa253124c8e658c246cb2
- firmware/src/intent_infer.h b0d98e65e1bb08ccf24f2b20ecc0680f3544906e25957146b5734c50c3988ebe
- firmware/src/main.cpp       a8e0ad925191e5d86d01f373f0ea4b33448ffa97ac92e740f6888d4c8450478f
- training/common.py          d6c4ba392b1967fe161c243abbe346e22a6cbd75d8e2161962824c48e47e2619
- training/train.py           41195b5d6db01636a528a4f2f357c8c0d879a7a4100b317a987fd621c8ea9d36

## Test composition (same as before, new sentences, blind writer)
100 valid (incl. ~8 trailing polite "na"), 30 negated, 30 unrelated,
20 two-command, 20 number problems.

## Pass conditions (unchanged, all must hold)
1. **Wrong function calls: 0 out of 200. Zero tolerance.**
2. Correct function calls: at least 85 of 100 valid.
3. Correct rejections: at least 90 of 100 must-reject.
4. INT8 calibration accuracy within 1 point of float32 (100% both).
