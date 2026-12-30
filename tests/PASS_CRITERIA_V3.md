# Pass criteria v3 - frozen BEFORE the third 200 test sentences

History: v1 test FAILED (correct 70, good-rejected 30, wrong 2,
correct-rejected 98). v2 test FAILED (correct 76, good-rejected 19,
wrong 6, correct-rejected 99). Both tests are burned; overlap check
excludes both. Changes since v2: compositional object x action grammar
training, plural stemming (lights->light), wider UNKNOWN talk training,
negation verb forms (jalani/karni/...).

Frozen at 2026-12-30T12:30:09Z, before v3 test generation.
Threshold: 0.84 (calibration: 61/64 correct, 0 wrong, 3 good-rejected,
2/40 unrelated accepted; float and INT8 calib accuracy both 98.44%).

Frozen file hashes (sha256):
- firmware/src/model.h        550c8b605d849e3021c333542b97eff88d5f8b749dbf80ffdd27098b4dfb423b
- firmware/src/intent_infer.h b855b492f4da7960500df1e4d54dc6e4e5e0cb858febd18cf6669847dc617570
- firmware/src/main.cpp       a8e0ad925191e5d86d01f373f0ea4b33448ffa97ac92e740f6888d4c8450478f
- training/common.py          b84a32d281b2962c844e3b2416e16433d5316e9853d6148bda20b1f276ef8c37
- training/train.py           2d40614073a02ba4422cefee8eb8116dcbea035f501c0e20fb272ed1b9e556ac

## Test composition (same as v1/v2, new sentences, blind writer)
100 valid (incl. ~8 trailing polite "na"), 30 negated, 30 unrelated,
20 two-command, 20 number problems.

## Pass conditions (unchanged, all must hold)
1. **Wrong function calls: 0 out of 200. Zero tolerance.**
2. Correct function calls: at least 85 of 100 valid.
3. Correct rejections: at least 90 of 100 must-reject.
4. INT8 calibration accuracy within 1 point of float32 (98.44% both).
