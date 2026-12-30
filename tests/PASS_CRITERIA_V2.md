# Pass criteria v2 - frozen BEFORE the second 200 test sentences

The first 200-sentence test (test200_v1_burned.json) FAILED:
correct 70/100, good-rejected 30/100, wrong function 2/200,
correct-rejected 98/100. Code was then changed based on failure
categories (comma multi-command, negation scope, context-clause and
unknown-talk training), so per the agreed rule that test is burned and
the final verdict uses 200 NEW sentences, also checked for overlap
against the burned set.

Frozen at 2026-12-30T12:27:09Z, before v2 test generation.
Threshold: 0.60 (calibration: 60/64 correct, 0 wrong, 4 good-rejected,
2/40 unrelated accepted). Known-ratio min 0.5, margin min 0.15.

Frozen file hashes (sha256):
- firmware/src/model.h        e55127205bd1797f6ba17d1aaaa7e303a0e7af84174de63a9f17e6cb05c637aa
- firmware/src/intent_infer.h 77c3fe6306c4bb3277a7837a6b50681176c372e9f2c34a01e4b2fb6762f6ffb0
- firmware/src/main.cpp       a8e0ad925191e5d86d01f373f0ea4b33448ffa97ac92e740f6888d4c8450478f
- training/common.py          610f7b21f518b45b87ad0f32e3d67ff8250fcb1edf118669b982633a97593915
- training/train.py           5e60f01847fb5997c6c29ba5f994f1318b845dd8542b0236104adc3cf46e1d58

## Test composition (same as v1, new sentences, blind writer)

- 100 valid (incl. ~8 trailing polite "na", must run)
- 30 negated (mat/nahi/nai/nhi/mt/dont, pre-verb "na") - must reject
- 30 unrelated - must reject
- 20 two-command - must reject whole
- 20 number problems (AC outside 16-30, fan outside 1-5, missing) - reject

## Pass conditions (unchanged, all must hold)

1. **Wrong function calls: 0 out of 200. Zero tolerance.**
2. Correct function calls: at least 85 of 100 valid.
3. Correct rejections: at least 90 of 100 must-reject.
4. INT8 calibration accuracy within 1 point of float32
   (measured: float 95.31%, INT8 95.31%).
