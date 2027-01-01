"""Offline intent matching: intents, templates, tokenizer (single source
of truth; firmware/src/intent_infer.h mirrors tokenize() exactly)."""
import re

VOCAB_SIZE = 768
EMB_DIM = 24
HIDDEN = 80
CHAR_BUCKETS = 256
MAX_TOKENS = 20

# intent -> example phrasings (Roman Urdu + English). <num> = number slot.
INTENTS = {
    "LIGHT_ON": [
        "light on karo", "light jalao", "batti on kar do", "lamp on karo",
        "turn on the light", "switch on the light", "light chala do",
        "kamre ki light on karo", "bulb jalao", "roshni kar do", "batti jala do", "lamp roshan kar do", "light jala do",
    ],
    "LIGHT_OFF": [
        "light off karo", "light band karo", "batti band kar do",
        "lamp off karo", "turn off the light", "switch off the light",
        "light bujha do", "bulb band karo", "andhera kar do",
        "kamre ki light band karo", "batti bujha do", "lamp bujhao",
    ],
    "FAN_ON": [
        "pankha on karo", "fan chala do", "pankha chala do", "fan on karo",
        "turn on the fan", "switch on the fan", "hawa ke liye pankha chalao",
        "ceiling fan on karo", "fan start karo", "pankha start kar do", "pankha ghumana shuru karo", "fan ghumao", "pankha ghuma do", "upar wala pankha chalao",
    ],
    "FAN_OFF": [
        "pankha band karo", "fan off karo", "pankha band kar do",
        "turn off the fan", "switch off the fan", "fan band kar do",
        "ceiling fan band karo", "fan rok do", "pankha roko",
    ],
    "FAN_SPEED": [
        "fan ki speed <num> karo", "pankhe ki speed <num> kar do",
        "fan speed <num> par rakho", "set fan speed to <num>",
        "pankha <num> number par chalao", "fan ko speed <num> do", "pankha <num> par kar do", "fan ko <num> par rakho", "pankhay ko <num> par karo", "fan <num> number par rakho",
    ],
    "AC_ON": [
        "ac on karo", "ac chala do", "air conditioner on karo",
        "turn on the ac", "switch on the air conditioner", "thanda kar do ac chalao",
        "ac start karo", "ac start kar do", "ac shuru kar do", "ac shuru karo",
    ],
    "AC_OFF": [
        "ac band karo", "ac off karo", "air conditioner band karo",
        "turn off the ac", "switch off the air conditioner", "ac band kar do", "ac roko",
    ],
    "AC_TEMP": [
        "ac ka temperature <num> karo", "ac <num> par set karo",
        "temperature <num> degree kar do", "set ac temperature to <num>",
        "ac ko <num> degree par rakho", "thandak <num> kar do",
    ],
    "GET_TEMPERATURE": [
        "temperature kitna hai", "kamre ka temperature batao",
        "garmi kitni hai", "what is the temperature", "temperature batao",
        "abhi temperature kya hai", "kitni garmi hai", "temp kitna hai", "temperature ka andaza batao", "garmi ka andaza batao",
    ],
    "GET_STATUS": [
        "status batao", "sab ki halat batao", "kya kya on hai",
        "show status", "device status batao", "system ki report do",
        "sab theek chal raha hai kya", "sab devices ka haal batao", "show me the status", "poora status batao", "devices ki halat kya hai", "gadgets ki report do", "poore ghar ka status batao", "status check karo", "surat e haal batao", "mojooda halat batao", "kya kya chal raha hai", "kaun si cheez on hai", "what is currently on", "sab ka status batao", "light fan ac sab ka status batao", "saare aalaat ki halat batao", "rundown batao devices ka",
    ],
    "DOOR_LOCK": [
        "darwaza lock karo", "door lock kar do", "lock the door",
        "darwaze ko tala lagao", "door band karke lock karo", "gate ka tala lagao", "main gate lock karo",
    ],
    "DOOR_UNLOCK": [
        "darwaza unlock karo", "door unlock kar do", "unlock the door",
        "darwaze ka tala kholo", "lock khol do", "gate ka tala kholo", "main gate unlock karo",
    ],
    "ALARM_ON": [
        "alarm on karo", "alarm lagao", "set the alarm", "alarm chala do",
        "subah ka alarm lagao", "subah <num> baje alarm lagao", "alarm <num> baje set karo",
    ],
    "ALARM_OFF": [
        "alarm band karo", "alarm off karo", "stop the alarm",
        "alarm band kar do", "alarm chup karo", "alarm roko",
    ],
    "MUSIC_PLAY": [
        "gaana chalao", "music play karo", "gana laga do", "play music",
        "koi gaana sunao", "music on karo", "music start kar do", "speaker par gaana lagao", "halki music chalao", "geet lagao", "purane geet sunao", "dhun chalao", "mehfil ke liye gaana lagao", "dhunein lagao", "naghma chalao", "sukoon wala gaana lagao", "purane gaane lagao", "purane gaane chalao",
    ],
    "MUSIC_STOP": [
        "gaana band karo", "music stop karo", "gana band kar do",
        "stop the music", "music off karo", "music roko", "gaana roko", "gaana chup karo", "music chup kara do", "awaaz band karo gaane ki", "geet band karo",
    ],
    # Trained UNKNOWN class: unrelated talk. Predicted UNKNOWN is always
    # rejected; it never maps to a function. These phrases are training
    # only - calibration and final-test unrelated phrases are different.
    "UNKNOWN": [
        "mujhe khana khana hai", "aaj din kaisa hai", "mera dost aa raha hai",
        "school ka kaam karna hai", "cricket dekhna hai", "chai peeni hai",
        "bazaar jana hai", "neend aa rahi hai", "kitab parhni hai",
        "dost ko phone karo", "kal ka plan kya hai", "khana ban gaya kya",
        "meri ghari kahan hai", "paise chahiye mujhe", "safar par jana hai",
        "bachay khel rahe hain", "barish ka mosam hai", "kapre pehen lo",
        "nashta kar liya hai", "daftar jana hai", "ghar saaf karna hai",
        "tasveer achi hai", "kahaani achi lagi", "khel khatam ho gaya",
        "i am hungry", "what time is it", "tell me a story",
        "how are you today", "i want to sleep", "lets go outside",
        "the food is ready", "my friend is coming", "i need some water",
        "where is my book", "today is a holiday", "the match was great",
        "please call my brother", "i am going to school",
        "the weather is nice", "i feel tired today",
    ],
}
INTENT_NAMES = list(INTENTS.keys())

# Negation guard (deterministic, above the model): any of these words in a
# command means NO function is called, whatever the model confidence is.
# "band" is deliberately absent - it means OFF, it is not a negation.
# Strong negations reject anywhere. "na" is positional: "light na jalao"
# rejects, but trailing "light on karo na" is a polite particle and runs.
# Spelling variants nai/nhi/mt/dont are included.
NEGATION_WORDS = ["mat", "mt", "nahi", "nai", "nhi", "never", "not",
                  "don", "dont"]
NA_VERBS = ["jalao", "chala", "chalao", "karo", "kar", "lagao", "laga",
            "band", "rok", "roko", "kholo", "khol", "batao", "sunao",
            "rakho", "start", "stop", "play", "lock", "unlock", "on",
            "off", "bujha", "ghumao", "set", "chalana", "karna"]

# Number slot ranges, checked in code (not by the model). Out of range or
# missing number on these intents -> rejected, no function call.
NUMBER_RANGES = {"AC_TEMP": (16, 30), "FAN_SPEED": (1, 5)}

# Calibration phrasings: NOT in training, used only to choose the
# rejection threshold. Final test phrasings are different again.
CALIB_TEMPLATES = {
    "LIGHT_ON": ["kamre mein light jalao", "batti to on karo",
                 "lamp jala kar roshni karo", "bulb chala do"],
    "LIGHT_OFF": ["kamre ki batti bujhao", "lamp to band karo",
                  "bulb bujha kar andhera karo", "light to off karo"],
    "FAN_ON": ["kamre ka pankha chalao", "fan to on karo",
               "pankha chala kar hawa karo", "fan ghuma do"],
    "FAN_OFF": ["kamre ka pankha roko", "fan to band karo",
                "pankha rok kar band karo", "fan off kar dein zara"],
    "FAN_SPEED": ["pankha <num> number par rakho", "fan ki speed <num> rakho",
                  "speed <num> par fan chalao", "pankhe ki raftaar <num> karo"],
    "AC_ON": ["kamre ka ac chalao", "ac to on karo",
              "thandak ke liye ac on karo", "air conditioner start karo"],
    "AC_OFF": ["kamre ka ac roko", "ac to band karo",
               "air conditioner rok do", "ac off kar dein zara"],
    "AC_TEMP": ["ac ko <num> par chalao", "thandak <num> degree rakho",
                "ac temperature <num> rakho", "<num> degree ac karo"],
    "GET_TEMPERATURE": ["kamra kitna garam hai batao", "temperature dekh lo",
                        "garmi check kar ke batao", "abhi kitna temperature hai"],
    "GET_STATUS": ["devices ka status batao", "kya on hai kya off hai",
                   "poori report do", "halat batao sab ki"],
    "DOOR_LOCK": ["darwaze par tala lagao", "door lock kar dein zara",
                  "tala lagao door par", "darwaza lock kar dein"],
    "DOOR_UNLOCK": ["darwaze ka lock khol do", "door unlock kar dein zara",
                    "tala kholo door ka", "darwaza unlock kar dein"],
    "ALARM_ON": ["alarm to lagao", "subah ke liye alarm on karo",
                 "alarm chala dein", "alarm set kar dein"],
    "ALARM_OFF": ["alarm to band karo", "alarm rok dein",
                  "alarm ki ghanti band karo", "alarm off kar dein zara"],
    "MUSIC_PLAY": ["koi gana chala do", "music to chalao",
                   "gaana sunao zara", "music laga do"],
    "MUSIC_STOP": ["gaana to band karo", "music rok dein",
                   "gana rok kar band karo", "music off kar dein zara"],
}

PREFIXES = ["", "", "", "please ", "zara ", "bhai ", "yar ", "ok "]
SUFFIXES = ["", "", "", " please", " abhi", " jaldi"]

# Out-of-scope phrases: NOT trained on. Used only to calibrate the
# rejection threshold and to measure false-accept rate.
OOD_PHRASES = [
    "mujhe bhook lagi hai", "kal mausam kaisa hoga", "ek kahani sunao",
    "cricket match kab hai", "mera phone kahan hai", "chai bana do",
    "paise kitne hain account mein", "aaj ki khabar sunao",
    "mujhe neend aa rahi hai", "school kab khulega", "train ka time batao",
    "yeh gana kis ne gaya hai", "photo kheench do", "video call lagao",
    "khaana order kar do", "taxi bula do", "mera naam kya hai",
    "do aur do kitne hote hain", "urdu mein tarjuma karo",
    "barish hogi kya aaj", "mujhe ek joke sunao", "battery kitni bachi hai",
    "wifi ka password kya hai", "kal chhutti hai kya", "bazaar chalna hai",
    "dawai ka time ho gaya", "mehman aa rahe hain", "kapre dho do",
    "gaari start karo", "petrol kitna hai", "bijli ka bill kitna aaya",
    "mera dost kahan hai", "film lagao tv par", "khelna hai bahar",
    "padhai karni hai", "note likh do", "yaad dilao kal subah",
    "samay kya hua hai", "din kaisa guzra", "shukriya bohat",
]

# Context clauses: real commands often carry a reason ("...garmi lag rahi
# hai"). Training attaches these randomly so extra words do not dilute
# confidence. Room words likewise.
CONTEXT_CLAUSES = [
    "bohat garmi lag rahi hai", "thak gaya hoon", "kaam kar raha hoon",
    "mehman aaye hue hain", "subah jaldi uthna hai", "parhai karni hai",
    "film dekhni hai", "bijli ka bill zyada aata hai", "neend aa rahi hai",
    "bahir jana hai", "ghar mein andhera hai", "hawa bilkul nahi aa rahi",
    "mood kharab hai", "sar dukh raha hai", "phone par baat karni hai",
    "bachay so rahe hain", "khana kha liya hai", "dost aa raha hai",
    "main jag gaya hoon", "uth gaya hoon", "kamra thanda ho gaya hai",
    "garmi ho gayi hai", "andhera ho gaya hai", "so gaya tha main",
]
UNKNOWN_TOPICS = ["school", "daftar", "bazaar", "cricket", "film", "khana",
                  "chai", "dost", "kitab", "gaari", "train", "mausam",
                  "barish", "exam", "class", "meeting", "safar", "shaadi",
                  "birthday", "match", "chhutti", "bill", "dawai", "kapre",
                  "ghari", "sar", "pait", "neend", "thakan", "phone",
                  "taxi", "paisa", "aankhein", "bistar", "bhook", "pyas"]
ROOM_WORDS = ["bedroom", "hall", "kitchen", "kamra", "kamre", "ghar",
              "bahir", "andar", "upar", "neeche", "wala", "wali"]


_WORD_RE = re.compile(r"[^a-z0-9<> ]+")


def words_of(text):
    ws = _WORD_RE.sub(" ", text.lower()).split()
    out = []
    for w in ws:
        if w.isdigit():
            out.append("<num>")
        elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            out.append(w[:-1])  # lights->light, devices->device
        else:
            out.append(w)
    return out


def build_vocab():
    words, bigrams, seen_w, seen_b = [], [], set(), set()
    for phrases in INTENTS.values():
        for phrase in phrases:
            ws = words_of(phrase)
            for w in ws:
                if w not in seen_w:
                    seen_w.add(w); words.append(w)
            for a, b in zip(ws, ws[1:]):
                bg = f"{a}_{b}"
                if bg not in seen_b:
                    seen_b.add(bg); bigrams.append(bg)
    extra_words = ["please", "zara", "bhai", "yar", "ok", "abhi", "jaldi",
                   "bhi", "hi",  # emphatic particles (2027-01-01 09:14 run)
                   # relative-adjustment words (2027-01-01 12:38 run):
                   # "tez/kam/zyada karo" has no number and no matching
                   # function, so it must reject, not guess ON/OFF
                   "tez", "kam", "halka", "barhao", "ghatao", "slow",
                   "volume",
                   # repeat particles (2027-01-01 15:14 run):
                   # "fan phir se chalao" / "gaana wapas lagao" were
                   # UNKNOWN on the shipped model - repeat requests
                   # are ordinary commands, same intent
                   "phir", "wapas", "se",
                   # state-statement words (2027-01-01 17:14 run):
                   # describing a device state ("light band hai",
                   # "darwaza khula hai") was accepted as the OFF/
                   # UNLOCK command at ~1.0 confidence - statements
                   # and state questions must reject, not run
                   "khula", "khuli", "hua", "hui", "jal", "baj", "thi"]
    for clause in CONTEXT_CLAUSES:
        extra_words += words_of(clause)
    extra_words += ROOM_WORDS + UNKNOWN_TOPICS + ["device", "song", "dhun", "raftaar", "hot", "room", "drawing", "yahan", "dein", "dena", "ghanti", "sawere", "wala", "wali", "purana", "geet", "surat", "mojooda", "shuru", "ghuma", "check", "sab", "theek", "awaaz", "mehfil", "sofe", "baitha", "upar", "saare", "har", "kuch", "waqt"]
    for extra in extra_words:
        if extra not in seen_w:
            words.append(extra)
    vocab = ["<pad>", "<unk>"] + sorted(words) + sorted(bigrams)
    vocab = vocab[:VOCAB_SIZE]
    while len(vocab) < VOCAB_SIZE:
        vocab.append(f"<reserved_{len(vocab)}>")
    return vocab


VOCAB = build_vocab()
VOCAB_INDEX = {t: i for i, t in enumerate(VOCAB)}
REAL_VOCAB_COUNT = sum(1 for t in VOCAB if not t.startswith("<reserved_"))


def tokenize(text):
    """Returns (token_ids, known_word_ratio). Ratio feeds rejection:
    a command full of unknown words must not call a function."""
    ws = words_of(text)
    if not ws:
        return [], 0.0
    known = sum(1 for w in ws if w in VOCAB_INDEX)
    ids = [VOCAB_INDEX.get(w, 1) for w in ws]
    for a, b in zip(ws, ws[1:]):
        bg = VOCAB_INDEX.get(f"{a}_{b}")
        if bg is not None:
            ids.append(bg)
    return ids[:MAX_TOKENS], known / len(ws)


def char_ids(text):
    """Character trigram hash buckets, LLM-style subwords: an unseen
    spelling (pankhaa, lite, jalaoo) still shares most trigrams with
    the known word, so the model degrades gracefully instead of
    falling off a cliff at <unk>. Mirrored in intent_infer.h."""
    out = []
    for w in words_of(text):
        if len(w) < 3 or w == "<num>":
            continue
        padded = f"#{w}#"
        for i in range(len(padded) - 2):
            h = 5381
            for ch in padded[i:i + 3]:
                h = ((h * 33) + ord(ch)) & 0xFFFFFFFF
            out.append(h % CHAR_BUCKETS)
    return out[:40]


def param_count():
    n = len(INTENT_NAMES)
    return (VOCAB_SIZE * EMB_DIM + CHAR_BUCKETS * EMB_DIM
            + EMB_DIM * HIDDEN + HIDDEN + HIDDEN * n + n)


