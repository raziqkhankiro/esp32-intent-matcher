# Pass criteria - written BEFORE the 200 test sentences existed

Frozen at 2026-12-30T12:23:02Z, before test generation.
Threshold: 0.60 (chosen on calibration set, see models/metrics.json).
Known-ratio min 0.5, margin min 0.15.

Frozen file hashes (sha256):
- firmware/src/model.h        11302de27a995069e635b34764a6a602fb5a4dd8acb3fa1e2b06054e68d09921
- firmware/src/intent_infer.h b202b1729deb1ff5048234a43464a5da9f2cf3103d51b60704e54bdd455cdd40
- firmware/src/main.cpp       a8e0ad925191e5d86d01f373f0ea4b33448ffa97ac92e740f6888d4c8450478f
- training/common.py          6b6dbebe3f056690ca1ea19bf36eadee265d4463e6036e3abaf094534187c102
- training/train.py           c5025605974c5df60d35d8ccfdd902373fc00881982d9cde35e69aa787170a54

## Test composition (200 sentences, written by a separate agent given only
## the intent list and these categories - no training data, no templates)

- 100 valid commands across the 16 intents (incl. trailing-"na" polite
  forms like "light on karo na", which must run)
- 30 negated commands (mat / nahi / nai / nhi / mt / dont / "na" before
  the verb) - must reject
- 30 unrelated sentences - must reject
- 20 two-command sentences - must reject whole, no half execution
- 20 number problems (AC outside 16-30, fan speed outside 1-5, missing
  number) - must reject

## Pass conditions (all must hold)

1. **Wrong function calls: 0 out of 200. Zero tolerance.** Any single
   wrong function = FAIL, whatever the other numbers are.
2. Correct function calls: at least 85 of the 100 valid commands.
3. Correct rejections: at least 90 of the 100 must-reject sentences.
4. INT8 calibration accuracy within 1 point of float32.

## Rules

- If code or threshold changes after seeing test results, these 200
  sentences are burned: the final verdict needs 200 new sentences.
- Overlap check: any test sentence identical to a training/calibration
  phrase is replaced by the test writer (who is told only that it
  overlapped, not what it overlapped with) before scoring.
- ESP32 numbers: flash/RAM from the linker, inference time and free heap
  printed by the firmware itself on the board. PC timing is reported
  separately and never presented as board timing.
