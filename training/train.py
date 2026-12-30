"""Train intent classifier, calibrate rejection threshold on out-of-scope
phrases, quantize INT8, export firmware/src/model.h.

Rejection rule (firmware): accept only if
  confidence >= THRESHOLD and known_word_ratio >= 0.5 and margin >= 0.15
otherwise NO function is called.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CALIB_TEMPLATES, CONTEXT_CLAUSES, EMB_DIM, HIDDEN,
                    UNKNOWN_TOPICS,
                    INTENTS, INTENT_NAMES,
                    OOD_PHRASES, PREFIXES, REAL_VOCAB_COUNT, SUFFIXES, VOCAB,
                    VOCAB_SIZE, param_count, tokenize)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(11)
NCLS = len(INTENT_NAMES)
KNOWN_MIN, MARGIN_MIN = 0.5, 0.15


# Compositional grammar augmentation: object x action combinations, so
# the model learns object and action separately instead of memorizing
# whole phrases. This is what makes unseen combinations work.
GRAMMAR = {
    "LIGHT_ON": (["light", "batti", "lamp", "bulb", "roshni"],
                 ["on karo", "on kar do", "jalao", "jala do", "chala do",
                  "roshan karo", "on kar dein", "jala dein", "on karna"]),
    "LIGHT_OFF": (["light", "batti", "lamp", "bulb", "roshni"],
                  ["off karo", "band karo", "band kar do", "bujhao",
                   "bujha do", "off kar dein", "band kar dein"]),
    "FAN_ON": (["pankha", "fan"],
               ["on karo", "chala do", "chalao", "start karo", "on kar dein",
                "ghumao", "chala dein", "ghumana shuru karo"]),
    "FAN_OFF": (["pankha", "fan"],
                ["off karo", "band karo", "rok do", "roko", "band kar dein",
                 "rok dein", "band kar do"]),
    "AC_ON": (["ac", "air conditioner"],
              ["on karo", "chala do", "start karo", "on kar dein", "chalao"]),
    "AC_OFF": (["ac", "air conditioner"],
               ["off karo", "band karo", "rok do", "roko", "band kar dein",
                "band kar do"]),
    "DOOR_LOCK": (["darwaza", "door", "gate"],
                  ["lock karo", "lock kar do", "tala lagao", "lock kar dein"]),
    "DOOR_UNLOCK": (["darwaza", "door", "gate"],
                    ["unlock karo", "unlock kar do", "tala kholo",
                     "lock kholo", "khol do", "unlock kar dein"]),
    "ALARM_ON": (["alarm", "ghanti"],
                 ["lagao", "set karo", "on karo", "laga do", "set kar do",
                  "chala do", "laga dein"]),
    "ALARM_OFF": (["alarm", "ghanti"],
                  ["band karo", "rok do", "off karo", "band kar do",
                   "rok dein", "band kar dein"]),
    "MUSIC_PLAY": (["music", "gaana", "gana", "dhun", "song"],
                   ["chalao", "chala do", "lagao", "sunao", "play karo",
                    "laga do", "chala dein"]),
    "MUSIC_STOP": (["music", "gaana", "gana", "dhun", "song"],
                   ["band karo", "rok do", "stop karo", "band kar do",
                    "rok dein", "band kar dein"]),
}
GRAMMAR_PATTERNS = {
    "FAN_SPEED": ["{o} ki speed {n} karo", "{o} {n} par karo",
                  "{o} ko {n} par rakho", "{o} ki raftaar {n} karo",
                  "speed {n} kar do {o} ki", "{o} {n} number par chalao",
                  "set fan speed to {n}", "{o} ko {n} wali speed par karo"],
    "AC_TEMP": ["ac ka temperature {n} karo", "ac {n} par karo",
                "ac ko {n} degree par rakho", "thandak {n} karo",
                "temperature {n} rakho ac ka", "set ac temperature to {n}",
                "ac {n} degree par chalao"],
    "GET_TEMPERATURE": ["temperature kitna hai", "temp batao",
                        "garmi kitni hai", "kamra kitna garam hai",
                        "how hot is it", "what is the temperature",
                        "temperature check karo", "garmi ka andaza batao",
                        "room temperature batao", "abhi garmi kitni hai"],
    "GET_STATUS": ["status batao", "report do", "devices ki halat batao",
                   "show status", "sab ka haal batao", "poora status do",
                   "which devices are on", "device report batao",
                   "sab devices ki report do", "halat batao"],
}
ENGLISH = {
    "LIGHT_ON": ["turn on the light", "turn on the lights",
                 "switch on the light", "turn the light on"],
    "LIGHT_OFF": ["turn off the light", "turn off the lights",
                  "switch off the light", "turn the light off"],
    "FAN_ON": ["turn on the fan", "switch on the fan", "start the fan"],
    "FAN_OFF": ["turn off the fan", "switch off the fan", "stop the fan"],
    "AC_ON": ["turn on the ac", "switch on the ac", "start the ac"],
    "AC_OFF": ["turn off the ac", "switch off the ac", "stop the ac"],
    "DOOR_LOCK": ["lock the door", "lock the gate"],
    "DOOR_UNLOCK": ["unlock the door", "unlock the gate"],
    "ALARM_ON": ["set the alarm", "turn on the alarm"],
    "ALARM_OFF": ["stop the alarm", "turn off the alarm"],
    "MUSIC_PLAY": ["play music", "play a song", "play the music"],
    "MUSIC_STOP": ["stop the music", "turn off the music", "stop the song"],
}
ROOMS = ["bedroom", "hall", "kitchen", "kamre", "drawing room", "ghar"]


def grammar_phrase(name):
    if name in GRAMMAR_PATTERNS:
        pat = GRAMMAR_PATTERNS[name][rng.integers(0, len(GRAMMAR_PATTERNS[name]))]
        n = int(rng.integers(16, 31)) if name == "AC_TEMP" else int(rng.integers(1, 6))
        o = ["pankha", "fan"][rng.integers(0, 2)]
        return pat.format(o=o, n=n)
    if name in ENGLISH and rng.random() < 0.25:
        return ENGLISH[name][rng.integers(0, len(ENGLISH[name]))]
    objects, actions = GRAMMAR[name]
    obj = objects[rng.integers(0, len(objects))]
    act = actions[rng.integers(0, len(actions))]
    form = rng.random()
    if form < 0.55:
        return f"{obj} {act}"
    if form < 0.70:
        return f"{obj} ko {act}"
    if form < 0.85:
        room = ROOMS[rng.integers(0, len(ROOMS))]
        return f"{room} ki {obj} {act}"
    return f"{obj} {act} na"


def make_dataset(per_intent=700):
    data = []
    for ci, name in enumerate(INTENT_NAMES):
        for _ in range(per_intent * 2 if name == "UNKNOWN" else per_intent):
            if name == "UNKNOWN" and rng.random() < 0.6:
                # combinatorial everyday talk: question words alone
                # (hai/kya/kab/batao) must not trigger a function
                t = UNKNOWN_TOPICS[rng.integers(0, len(UNKNOWN_TOPICS))]
                patterns = [f"kal {t} hai kya", f"{t} kab hai",
                            f"{t} kahan hai", f"aaj {t} kaisa hai",
                            f"mujhe {t} ki fikar hai", f"{t} ki khabar batao",
                            f"mera {t} kahan gaya", f"{t} ka time kya hai",
                            f"{t} kaisa chal raha hai", f"kal {t} par jana hai",
                            f"mujhe {t} chahiye", f"{t} ka kya hua",
                            f"aaj {t} bohat hai", f"mera {t} kho gaya hai",
                            f"{t} mein dard hai", f"kal {t} ka plan hai"]
                phrase = patterns[rng.integers(0, len(patterns))]
            elif name != "UNKNOWN" and rng.random() < 0.55:
                phrase = grammar_phrase(name)
            else:
                phrase = INTENTS[name][rng.integers(0, len(INTENTS[name]))]
            if "<num>" in phrase:
                phrase = phrase.replace("<num>", str(int(rng.integers(1, 31))))
            text = (PREFIXES[rng.integers(0, len(PREFIXES))] + phrase
                    + SUFFIXES[rng.integers(0, len(SUFFIXES))])
            text = text.strip()
            # context-clause augmentation: real commands carry a reason;
            # the model must ignore it instead of losing confidence
            if name != "UNKNOWN" and rng.random() < 0.30:
                clause = CONTEXT_CLAUSES[rng.integers(0, len(CONTEXT_CLAUSES))]
                if rng.random() < 0.3:
                    clause += " " + CONTEXT_CLAUSES[rng.integers(0, len(CONTEXT_CLAUSES))]
                text = f"{clause} {text}" if rng.random() < 0.5 else f"{text} {clause}"
            # polite-form augmentation: karo/kar do -> kar dein
            if rng.random() < 0.18:
                text = text.replace("kar do", "kar dein").replace("karo", "kar dein")
            # word-dropout augmentation: model must not depend on one exact
            # phrasing; dropping a word simulates unseen combinations
            ws = text.split()
            if len(ws) > 3 and rng.random() < 0.30:
                ws.pop(int(rng.integers(0, len(ws))))
                text = " ".join(ws)
            data.append((text, ci))
    rng.shuffle(data)
    return data


class IntentNet:
    def __init__(self):
        r = np.random.default_rng(3)
        he = lambda a, b: r.normal(0, np.sqrt(2 / a), (a, b)).astype(np.float32)
        self.E = r.normal(0, 0.15, (VOCAB_SIZE, EMB_DIM)).astype(np.float32)
        self.W1, self.b1 = he(EMB_DIM, HIDDEN), np.zeros(HIDDEN, np.float32)
        self.W2, self.b2 = he(HIDDEN, NCLS) * 0.5, np.zeros(NCLS, np.float32)

    def params(self):
        return [self.E, self.W1, self.b1, self.W2, self.b2]

    def forward(self, token_lists):
        emb = np.zeros((len(token_lists), EMB_DIM), np.float32)
        for i, ids in enumerate(token_lists):
            if ids:
                emb[i] = self.E[ids].mean(axis=0)
        h = np.maximum(0, emb @ self.W1 + self.b1)
        return h @ self.W2 + self.b2, (token_lists, emb, h)

    def probs(self, texts):
        toks = [tokenize(t)[0] for t in texts]
        logits, _ = self.forward(toks)
        p = np.exp(logits - logits.max(1, keepdims=True))
        return p / p.sum(1, keepdims=True)

    def train_batch(self, token_lists, y, opt, lr):
        logits, (token_lists, emb, h) = self.forward(token_lists)
        N = len(y)
        p = np.exp(logits - logits.max(1, keepdims=True)); p /= p.sum(1, keepdims=True)
        # label smoothing keeps confidence calibrated instead of saturating
        # at 1.0, which makes the rejection threshold meaningful
        d = p.copy(); d -= 0.02 / NCLS; d[np.arange(N), y] -= 0.98; d /= N
        gW2, gb2 = h.T @ d, d.sum(0)
        dh = (d @ self.W2.T) * (h > 0)
        gW1, gb1 = emb.T @ dh, dh.sum(0)
        demb = dh @ self.W1.T
        gE = np.zeros_like(self.E)
        for i, ids in enumerate(token_lists):
            if ids:
                np.add.at(gE, ids, demb[i] / len(ids))
        for i, (param, g) in enumerate(zip(self.params(),
                                           [gE, gW1, gb1, gW2, gb2])):
            g = g + 1e-4 * param
            m, v, t = opt[i]
            m[:] = 0.9 * m + 0.1 * g
            v[:] = 0.999 * v + 0.001 * g * g
            param -= lr * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-8)
            opt[i] = (m, v, t + 1)


UNKNOWN_IDX = INTENT_NAMES.index("UNKNOWN")


OBJECT_WORDS = {
    "LIGHT": {"light", "batti", "lamp", "bulb", "roshni"},
    "FAN": {"pankha", "pankhe", "pankhay", "fan", "hawa", "speed", "raftaar"},
    "AC": {"ac", "conditioner", "thandak", "thandi"},
    "DOOR": {"darwaza", "darwaze", "door", "gate", "tala", "lock"},
    "ALARM": {"alarm", "ghanti"},
    "MUSIC": {"music", "gaana", "gana", "dhun", "song"},
    "GET_TEMPERATURE": {"temperature", "temp", "garmi", "garam", "hot"},
    "GET_STATUS": {"status", "report", "halat", "haal", "device", "gadget"},
}


def object_present(name, text):
    from common import words_of
    for prefix, words in OBJECT_WORDS.items():
        if name.startswith(prefix):
            return bool(words & set(words_of(text)))
    return True


def accepted(p_row, known_ratio, threshold, text=""):
    s = np.sort(p_row)[::-1]
    return (p_row.argmax() != UNKNOWN_IDX
            and object_present(INTENT_NAMES[p_row.argmax()], text)
            and s[0] >= threshold and known_ratio >= KNOWN_MIN
            and (s[0] - s[1]) >= MARGIN_MIN)


def quantize(w):
    scale = float(np.abs(w).max() / 127) or 1.0
    return np.clip(np.round(w / scale), -127, 127).astype(np.int8), scale


def main():
    print(f"intents={NCLS} vocab real={REAL_VOCAB_COUNT}/{VOCAB_SIZE} "
          f"params={param_count()}")
    data = make_dataset()
    toks = [tokenize(t)[0] for t, _ in data]
    y = np.array([c for _, c in data])

    model = IntentNet()
    opt = [(np.zeros_like(p), np.zeros_like(p), 1) for p in model.params()]
    for epoch in range(100):
        order = rng.permutation(len(y))
        for i in range(0, len(y), 64):
            idx = order[i:i + 64]
            model.train_batch([toks[j] for j in idx], y[idx], opt,
                              lr=0.006 if epoch < 65 else 0.002)

    # ---- threshold calibration on UNSEEN phrasings (CALIB_TEMPLATES,
    # never trained on) + out-of-scope phrases. Selection rule: maximize
    # correct function calls subject to wrong-function + false-accept
    # <= 2 on the calibration set. Wrong function is the dangerous error,
    # so it is constrained first, not traded off against accuracy.
    calib = []
    for name, phrases in CALIB_TEMPLATES.items():
        for phrase in phrases:
            text = phrase.replace("<num>", "24" if name == "AC_TEMP" else "3")
            calib.append((text, INTENT_NAMES.index(name)))
    calib_texts = [t for t, _ in calib]
    calib_y = np.array([c for _, c in calib])
    p_calib = model.probs(calib_texts)
    known_calib = [tokenize(t)[1] for t in calib_texts]
    p_ood = model.probs(OOD_PHRASES)
    known_ood = [tokenize(t)[1] for t in OOD_PHRASES]
    best = None
    for th in np.arange(0.30, 0.99, 0.01):
        correct = wrong = rejected_good = 0
        for i in range(len(calib)):
            if accepted(p_calib[i], known_calib[i], th, calib_texts[i]):
                if p_calib[i].argmax() == calib_y[i]:
                    correct += 1
                else:
                    wrong += 1
            else:
                rejected_good += 1
        false_accept = sum(accepted(p_ood[i], known_ood[i], th, OOD_PHRASES[i])
                           for i in range(len(OOD_PHRASES)))
        bad = wrong + false_accept
        # Safety margin: among thresholds with bad<=2, prefer a higher
        # threshold unless it costs more than 2 correct commands. A
        # threshold at the floor of the search range would accept
        # unseen phrasings far too easily.
        score = (correct - 2 * max(0.0, 0.80 - th) * 10
                 if bad <= 2 else -1000 - bad * 10 + correct)
        if best is None or score > best[0]:
            best = (score, float(th), correct, wrong, rejected_good,
                    int(false_accept))
    for th in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        c_ = sum(accepted(p_calib[i], known_calib[i], th, calib_texts[i]) and p_calib[i].argmax() == calib_y[i] for i in range(len(calib)))
        w_ = sum(accepted(p_calib[i], known_calib[i], th, calib_texts[i]) and p_calib[i].argmax() != calib_y[i] for i in range(len(calib)))
        f_ = sum(accepted(p_ood[i], known_ood[i], th, OOD_PHRASES[i]) for i in range(len(OOD_PHRASES)))
        print(f"  threshold curve th={th}: correct={c_} wrong={w_} ood_accept={f_}")
    _, threshold, correct, wrong, rejected_good, false_accept = best
    print(f"calibration: {len(calib)} unseen valid + {len(OOD_PHRASES)} unrelated")
    print(f"threshold={threshold:.2f}  correct={correct} wrong_function={wrong} "
          f"good_rejected={rejected_good} unrelated_accepted={false_accept}")

    # ---- INT8 quantize + verify
    quants = [quantize(w) for w in (model.E, model.W1, model.W2)]
    qmodel = IntentNet()
    qmodel.E = quants[0][0].astype(np.float32) * quants[0][1]
    qmodel.W1 = quants[1][0].astype(np.float32) * quants[1][1]
    qmodel.W2 = quants[2][0].astype(np.float32) * quants[2][1]
    qmodel.b1, qmodel.b2 = model.b1, model.b2
    p_q = qmodel.probs(calib_texts)
    acc_q = float((p_q.argmax(1) == calib_y).mean())
    p_q_ood = qmodel.probs(OOD_PHRASES)
    rej_q = float(np.mean([not accepted(p_q_ood[i], known_ood[i], threshold, OOD_PHRASES[i])
                           for i in range(len(OOD_PHRASES))]))
    print(f"INT8: calib_accuracy={acc_q:.4f} ood_rejected={rej_q:.3f}")

    metrics = dict(intents=INTENT_NAMES, params=param_count(),
                   int8_weight_bytes=int(sum(q.nbytes for q, _ in quants)),
                   calib_accuracy_float=float((p_calib.argmax(1) == calib_y).mean()),
                   calib_accuracy_int8=acc_q,
                   calib_correct=correct, calib_wrong_function=wrong,
                   calib_good_rejected=rejected_good,
                   calib_unrelated_accepted=false_accept,
                   threshold=threshold, known_ratio_min=KNOWN_MIN,
                   margin_min=MARGIN_MIN,
                   ood_rejected_int8=rej_q,
                   ood_count=len(OOD_PHRASES),
                   note="threshold: max correct subject to wrong+false_accept<=2 on unseen calibration phrasings + OOD; final 200-sentence test separate (tests/evaluate200.py)")
    os.makedirs(f"{ROOT}/models", exist_ok=True)
    json.dump(metrics, open(f"{ROOT}/models/metrics.json", "w"), indent=1)
    json.dump(VOCAB, open(f"{ROOT}/models/vocabulary.json", "w"))
    with open(f"{ROOT}/models/intent_int8.bin", "wb") as f:
        for q, _ in quants:
            f.write(q.tobytes())

    def arr_int8(name, q):
        return (f"static const int8_t {name}[{q.size}] = {{"
                + ",".join(str(int(v)) for v in q.ravel()) + "};\n")

    def arr_float(name, a):
        return (f"static const float {name}[{a.size}] = {{"
                + ",".join(f"{float(v):.6g}f" for v in np.ravel(a)) + "};\n")

    vocab_c = ",\n".join(json.dumps(t) for t in VOCAB[:REAL_VOCAB_COUNT])
    intents_c = ", ".join(json.dumps(t) for t in INTENT_NAMES)
    header = ["// Generated by training/train.py - do not edit by hand.",
              "#pragma once", "#include <cstdint>", "",
              f"static const int INTENT_COUNT = {NCLS};",
              f"static const int INTENT_HIDDEN = {HIDDEN};",
              f"static const char* const INTENT_NAMES[{NCLS}] = {{{intents_c}}};",
              f"static const float INTENT_THRESHOLD = {threshold:.3f}f;",
              f"static const float INTENT_KNOWN_MIN = {KNOWN_MIN}f;",
              f"static const float INTENT_MARGIN_MIN = {MARGIN_MIN}f;",
              f"static const int INTENT_VOCAB_REAL = {REAL_VOCAB_COUNT};",
              f"static const char* const INTENT_VOCAB[{REAL_VOCAB_COUNT}] = {{",
              vocab_c, "};", ""]
    for name, (q, scale) in zip(["E", "W1", "W2"], quants):
        header.append(arr_int8(f"INTENT_{name}", q))
        header.append(f"static const float INTENT_{name}_SCALE = {scale:.8g}f;")
    header.append(arr_float("INTENT_b1", model.b1))
    header.append(arr_float("INTENT_b2", model.b2))
    open(f"{ROOT}/firmware/src/model.h", "w").write("\n".join(header) + "\n")

    cases = ([{"text": t, "expected": INTENT_NAMES[c]} for t, c in calib]
             + [{"text": t, "expected": "REJECTED"} for t in OOD_PHRASES])
    json.dump(cases, open(f"{ROOT}/tests/test_inputs.json", "w"), indent=1)
    print("exported model.h, metrics, test cases")


if __name__ == "__main__":
    main()
