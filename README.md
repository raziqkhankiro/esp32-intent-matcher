# ESP32-S3 Offline Intent Matching

Roman Urdu + English text commands, matched entirely offline on an
ESP32-S3 (N16R8: 16 MB flash, 8 MB octal PSRAM). A tiny INT8 model
proposes an intent; code guards decide whether any predefined function
may run. Rejection always means **no function is called**.

## Intents (16 + UNKNOWN)

LIGHT_ON, LIGHT_OFF, FAN_ON, FAN_OFF, FAN_SPEED (1-5), AC_ON, AC_OFF,
AC_TEMP (16-30), GET_TEMPERATURE, GET_STATUS, DOOR_LOCK, DOOR_UNLOCK,
ALARM_ON, ALARM_OFF, MUSIC_PLAY, MUSIC_STOP, UNKNOWN (always rejected).

## How it works

- Tokenizer: lowercase, digits -> `<num>`, simple plural stemming
  (`lights -> light`), known bigrams. Vocabulary 512, embedding 16.
- Mean-embedding MLP 16 -> 48 -> 17 classes, 9,841 parameters,
  INT8 weights 9,776 bytes, pure C++ inference (no TFLite runtime).
- Numbers are extracted by code, never by the model, and range-checked:
  AC temperature 16-30, fan speed 1-5. Missing or out-of-range = reject.
- Guards above the model, in `firmware/src/intent_infer.h`:
  - Negation with scope: `mat/mt/nahi/nai/nhi/never/not/dont` near a
    verb or device noun rejects. Trailing polite `na` runs
    ("light on karo na"); pre-verb `na` rejects ("light na jalao").
    Reason clauses do not block ("hawa nahi aa rahi, fan start karo").
  - Two commands in one sentence reject as a whole, never half-run.
  - The predicted intent's object must be mentioned.
  - Speed/temperature words without a number reject.
  - Confidence threshold (0.72), known-word ratio >= 0.5, margin >= 0.15.
- Threshold was chosen on a separate calibration set (64 unseen valid
  phrasings + 40 unrelated), not guessed: 63/64 correct, 0 wrong,
  0 unrelated accepted; float32 and INT8 calibration accuracy both 100%.

## Blind 200-sentence tests: honest history

Pass conditions were written and frozen (with file hashes) before each
test: wrong function calls **0/200**, correct >= 85/100 valid, correct
rejections >= 90/100 must-reject (30 negated, 30 unrelated, 20
two-command, 20 number problems), INT8 within 1 point of float32.
Test sentences were written by a separate AI agent given only the
intent list, never the training data - that is not a true human blind
writer. Any sentence overlapping training/calibration or a previous
test was replaced before scoring. Code or threshold changes after a
test meant a brand-new test.

| version | correct | good rejected | WRONG function | correct rejected | verdict |
|---|---|---|---|---|---|
| v1 | 70 | 30 | 2 | 98 | FAIL |
| v2 | 76 | 19 | 6 | 99 | FAIL |
| v3 | 88 | 12 | 2 | 98 | FAIL |
| v4 | 82 | 18 | 0 | 100 | FAIL (recall) |
| v5 | 87 | 13 | 1 | 99 | FAIL |
| v6 | 86 | 14 | 1 | 99 | FAIL |
| v7 | 76 | 24 | 0 | 100 | FAIL (recall) |

No version passed all conditions. The safety side is strong (v4 and v7
zero wrong, 100/100 correct rejections); recall on fresh, literary
phrasings is the weak side. A simple keyword baseline on the same
tests ran 56-64 wrong functions per 200 - that is the comparison that
matters. Do not treat this as proven safe for real loads; test with
LEDs first, and a human-written test set would be a stronger check.

Known v7 guard flaw: the temperature-word guard also rejected two
valid AC_OFF sentences containing "thanda". Fixing it needs a new test.

## Firmware

- Flash `esp32-intent-n16r8-merged.bin` at offset `0x0`.
- Serial 115200. Type a command, e.g. `light on karo na`,
  `ac 24 par kar do`, `pankha band mat karo` (rejected).
- Commands: `demo`, `help`, `status`, `threshold 0.80`, `temp 31.5`.
- Output shows intent, confidence, accepted/rejected + reason,
  `inference_us`, free heap and PSRAM measured on the board.
- Size: flash 322,801 bytes, static RAM 19,872 bytes (linker numbers).
  PC host timing was ~0.05 ms/command; board timing comes from the
  firmware's own `inference_us` printout, not yet measured on hardware.

## Hardware: LED first

Default LED pins: light GPIO 4, fan GPIO 5, AC GPIO 6, door lock
GPIO 7, alarm GPIO 8. Start with one LED + 220 ohm resistor per pin.
Real loads later: opto-isolated relay modules for on/off, a proper
fan speed controller for speed (not a relay), and an IR transmitter
replaying the AC remote's codes for the AC. **220V wiring is an
electrician's job. Never connect a GPIO to mains.**

## Rebuild

```
python3 training/train.py          # dataset, training, INT8 export
cd firmware && pio run             # ESP32-S3 N16R8 build
python3 tests/evaluate200.py       # overlap check + 200 test + baseline
```

Training data is synthetic templates + grammar augmentation
(`training/common.py`, `training/train.py`); there is no real-user
command log yet. Collecting real phrasings (especially rejected ones)
is the highest-value improvement.
