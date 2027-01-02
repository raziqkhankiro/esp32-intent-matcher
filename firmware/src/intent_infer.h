// Offline intent matching core - pure C++, runs on ESP32-S3 and in the
// host test. Mean-embedding MLP, INT8 weights, rejection threshold, plus
// deterministic safety guards above the model:
//   negation (positional "na", spelling variants) -> reject
//   two commands in one sentence                  -> reject (no half-run)
//   number missing / out of range                 -> reject
//   UNKNOWN intent, low confidence/margin/known   -> reject
//   question / past tense without an imperative   -> reject
//   progressive report ("... kar raha hoon/tha")  -> reject
//   completed report ("... kar diya/chuka hoon")  -> reject
//   future/intention report ("main ... karunga")  -> reject
//   wish / hypothetical ("kaash light on hoti")   -> reject
//   ability statement ("main ... kar sakta hoon") -> reject
//   NOTE: "chahiye" sentences ("light on karni chahiye") are
//   COMMANDS per Sahi's 2027-01-02 decision - no guard for them.
//   minus / decimal / overlong numbers            -> reject
#pragma once
#include <algorithm>
#include <cmath>
#include <cstring>
#include <string>
#include <vector>
#include "model.h"

enum IntentReason {
  REASON_OK = 0,
  REASON_LOW_CONFIDENCE,
  REASON_UNKNOWN_WORDS,
  REASON_LOW_MARGIN,
  REASON_NEGATION,
  REASON_UNKNOWN_INTENT,
  REASON_NUMBER_MISSING,
  REASON_NUMBER_OUT_OF_RANGE,
  REASON_MULTI_COMMAND,
  REASON_QUESTION_PAST,
  REASON_INVALID_NUMBER,
  REASON_PROGRESSIVE_REPORT,
  REASON_COMPLETED_REPORT,
  REASON_FUTURE_REPORT,
  REASON_WISH_HYPOTHETICAL,
  REASON_ABILITY_STATEMENT,
};

static inline const char* intent_reason_name(int r) {
  static const char* names[] = {"ok", "low_confidence", "unknown_words",
                                "low_margin", "negation", "unknown_intent",
                                "number_missing", "number_out_of_range",
                                "multi_command", "question_past",
                                "invalid_number", "progressive_report",
                                "completed_report", "future_report",
                                "wish_hypothetical", "ability_statement"};
  return names[r];
}

struct IntentResult {
  int intent;
  float confidence;
  float margin;
  float known_ratio;
  bool accepted;  // false -> caller must NOT call any function
  int reason;
};

static inline std::vector<std::string> intent_words(const std::string& text) {
  std::vector<std::string> words;
  std::string cur;
  auto flush = [&]() {
    if (cur.empty()) return;
    bool digits = true;
    for (char c : cur) if (c < '0' || c > '9') digits = false;
    if (!digits && cur.size() > 3 && cur.back() == 's' &&
        cur[cur.size() - 2] != 's')
      cur.pop_back();  // lights->light, devices->device
    words.push_back(digits ? "<num>" : cur);
    cur.clear();
  };
  for (char ch : text) {
    if (ch >= 'A' && ch <= 'Z') ch += 32;
    if ((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9')) cur += ch;
    else flush();
  }
  flush();
  return words;
}

static inline bool in_list(const std::string& w, const char* const* list, int n) {
  for (int i = 0; i < n; i++) if (w == list[i]) return true;
  return false;
}

// Negation with scope: a strong negation word rejects only when it sits
// next to an action verb (within 2 tokens). "hawa nahi aa rahi, fan start
// karo" must run - the nahi belongs to the reason, not the command.
// "na" is positional: before a verb it negates ("light na jalao"), at the
// end it is a polite particle ("light on karo na" must run).
static inline bool intent_is_negated(const std::vector<std::string>& words) {
  static const char* strong[] = {"mat", "mt", "nahi", "nai", "nhi",
                                 "never", "not", "don", "dont"};
  static const char* verbs[] = {"jalao", "jala", "jalana", "chala", "chalao",
                                "chalana", "karo", "kar", "karna", "lagao",
                                "laga", "band", "rok", "roko", "kholo", "khol",
                                "batao", "sunao", "rakho", "start", "stop",
                                "play", "lock", "unlock", "on", "off", "bujha",
                                "bujhao", "ghumao", "set", "turn", "switch",
                                "badlo", "badhani", "badhao", "shuru", "jalani", "chalani",
                                "karni", "lagani", "kholni", "sunani", "lagana", "rokna",
                                "kholna", "sunana", "bujhana", "ghumana",
                                "badalna", "chalana", "jalana", "sunna", "dekhna", "parhna",
                                "khana", "peena", "sona", "uthna", "khelna"};
  const int nv = sizeof(verbs) / sizeof(verbs[0]);
  for (size_t i = 0; i < words.size(); i++) {
    if (in_list(words[i], strong, 9)) {
      static const char* devices[] = {"light", "batti", "lamp", "bulb",
                                      "pankha", "pankhe", "fan", "ac",
                                      "alarm", "music", "gaana", "gana",
                                      "darwaza", "door", "gate", "tala",
                                      "temperature", "status", "report"};
      for (int d = -1; d <= 2; d++) {
        int j = (int)i + d;
        if (j >= 0 && j < (int)words.size() && j != (int)i &&
            (in_list(words[j], verbs, nv) ||
             in_list(words[j], devices, sizeof(devices) / sizeof(devices[0]))))
          return true;
      }
    }
    if (words[i] == "na" && i + 1 < words.size() &&
        in_list(words[i + 1], verbs, nv))
      return true;
    if (words[i] == "rehne" && i + 1 < words.size() && words[i + 1] == "do")
      return true;
  }
  return false;
}

// Two commands in one sentence are rejected whole, never half-executed.
// Two different device groups plus a connector/comma or two actions.
// ("ac ka temperature 24 karo" is one command: no connector, one action.)
static inline bool intent_is_multi(const std::vector<std::string>& words,
                                   const std::string& raw) {
  static const char* groups[][6] = {
      {"light", "batti", "lamp", "bulb", "", ""},
      {"pankha", "pankhe", "pankhay", "fan", "", ""},
      {"ac", "conditioner", "", "", "", ""},
      {"alarm", "", "", "", "", ""},
      {"music", "gaana", "gana", "", "", ""},
      {"darwaza", "darwaze", "door", "gate", "tala", ""},
      {"temperature", "temp", "", "", "", ""},
      {"status", "report", "", "", "", ""},
  };
  static const char* actions[] = {"on", "off", "band", "chalao", "chala",
                                  "jalao", "jala", "bujha", "lagao", "kholo",
                                  "lock", "unlock", "rok", "roko", "start",
                                  "stop", "play", "batao"};
  bool connector = raw.find(',') != std::string::npos ||
                   raw.find(';') != std::string::npos;
  int group_count = 0, act = 0;
  for (auto& w : words) {
    if (w == "aur" || w == "and" || w == "phir") connector = true;
    if (in_list(w, actions, sizeof(actions) / sizeof(actions[0]))) act++;
  }
  for (auto& g : groups) {
    for (auto& w : words) {
      bool hit = false;
      for (int k = 0; k < 6 && g[k][0]; k++) if (w == g[k]) hit = true;
      if (hit) { group_count++; break; }
    }
  }
  // AC_TEMP mentions ac + temperature but is a single command
  bool ac_temp = false;
  for (auto& w : words) if (w == "ac" || w == "conditioner") ac_temp = true;
  if (ac_temp && group_count == 2) {
    bool other = false;
    for (auto& w : words)
      if (w == "light" || w == "batti" || w == "pankha" || w == "fan" ||
          w == "alarm" || w == "music" || w == "gaana" || w == "darwaza" ||
          w == "door" || w == "status")
        other = true;
    if (!other) group_count = 1;
  }
  return group_count >= 2 && (connector || act >= 2);
}


// Object-presence guard: the predicted intent's object must actually be
// mentioned. "battery kitni bachi hai" is a quantity question, not a
// temperature query, however confident the model is.
static inline bool intent_object_present(const char* name,
                                         const std::vector<std::string>& words) {
  static const char* light[] = {"light", "batti", "lamp", "bulb", "roshni"};
  static const char* fan[] = {"pankha", "pankhe", "pankhay", "fan", "hawa", "speed", "raftaar"};
  static const char* ac[] = {"ac", "conditioner", "thandak", "thandi"};
  static const char* door[] = {"darwaza", "darwaze", "door", "gate", "tala", "lock"};
  static const char* alarm[] = {"alarm", "ghanti"};
  static const char* music[] = {"music", "gaana", "gana", "dhun", "song"};
  static const char* temp[] = {"temperature", "temp", "garmi", "garam", "hot"};
  static const char* status[] = {"status", "report", "halat", "haal", "device", "gadget"};
  const char* const* list = nullptr;
  int n = 0;
  if (!strncmp(name, "LIGHT", 5)) { list = light; n = 5; }
  else if (!strncmp(name, "FAN", 3)) { list = fan; n = 7; }
  else if (!strncmp(name, "AC", 2)) { list = ac; n = 4; }
  else if (!strncmp(name, "DOOR", 4)) { list = door; n = 6; }
  else if (!strncmp(name, "ALARM", 5)) { list = alarm; n = 2; }
  else if (!strncmp(name, "MUSIC", 5)) { list = music; n = 5; }
  else if (!strcmp(name, "GET_TEMPERATURE")) { list = temp; n = 5; }
  else if (!strcmp(name, "GET_STATUS")) { list = status; n = 6; }
  else return true;
  for (auto& w : words) if (in_list(w, list, n)) return true;
  // fuzzy: a typo'd object name still counts (pankhaa, lite, darwazaa).
  // Edit distance <= 2 for words of length >= 4, <= 1 for shorter.
  for (auto& w : words) {
    for (int i = 0; i < n; i++) {
      std::string o = list[i];
      if (o.size() < 3) continue;
      int a = (int)w.size(), b = (int)o.size();
      if (abs(a - b) > 2) continue;
      int dp[24][24];
      for (int x = 0; x <= a; x++) dp[x][0] = x;
      for (int y = 0; y <= b; y++) dp[0][y] = y;
      for (int x = 1; x <= a; x++)
        for (int y = 1; y <= b; y++)
          dp[x][y] = std::min({dp[x - 1][y] + 1, dp[x][y - 1] + 1,
                               dp[x - 1][y - 1] + (w[x - 1] != o[y - 1])});
      if (dp[a][b] <= (b >= 4 ? 2 : 1)) return true;
    }
  }
  return false;
}

// First integer in the command (slot value), or -1. Extracted by code,
// never by the model.
// First integer in the text, or -1. At most 3 digits are accumulated;
// a longer digit run returns 10000 (out of every valid range) instead
// of overflowing int. Minus/decimal forms are rejected separately by
// intent_has_invalid_number() before this value is trusted.
static inline int intent_number(const std::string& text) {
  for (size_t i = 0; i < text.size(); i++) {
    if (text[i] >= '0' && text[i] <= '9') {
      int value = 0, digits = 0;
      while (i < text.size() && text[i] >= '0' && text[i] <= '9') {
        if (digits < 3) value = value * 10 + (text[i] - '0');
        digits++;
        i++;
      }
      return digits > 3 ? 10000 : value;
    }
  }
  return -1;
}

// "-3" must not silently become 3, and "24.5" must not become 24:
// a minus sign or a decimal point touching a digit invalidates the
// number entirely.
static inline bool intent_has_invalid_number(const std::string& text) {
  for (size_t i = 0; i < text.size(); i++) {
    bool digit = text[i] >= '0' && text[i] <= '9';
    if (text[i] == '-' && i + 1 < text.size() &&
        text[i + 1] >= '0' && text[i + 1] <= '9')
      return true;
    if (text[i] == '.' && i > 0 && i + 1 < text.size() &&
        text[i - 1] >= '0' && text[i - 1] <= '9' &&
        text[i + 1] >= '0' && text[i + 1] <= '9')
      return true;
    (void)digit;
  }
  return false;
}

// Questions and past-tense statements must not run actions:
// "darwaza kab unlock hua" and "light off karna bhool gaya" are not
// commands. A question/past marker rejects UNLESS a real imperative
// is also present, so reason clauses still work: "main jag gaya hoon,
// alarm band karo" runs. Information intents (temperature/status)
// are exempt - asking is their whole job.
static inline bool intent_is_question_past(const char* name,
                                           const std::vector<std::string>& words) {
  if (strcmp(name, "GET_TEMPERATURE") == 0 || strcmp(name, "GET_STATUS") == 0)
    return false;
  static const char* markers[] = {"kab", "hua", "hui", "gaya", "gayi",
                                  "chuka", "chuki", "bhool", "tha", "thi",
                                  "when", "was", "were", "forgot", "did"};
  static const char* imperatives[] = {"karo", "kar", "dein", "do", "jalao",
                                      "bujhao", "chalao", "roko", "rok",
                                      "kholo", "lagao", "sunao", "batao",
                                      "rakho", "please"};
  bool marker = false, imperative = false;
  for (auto& w : words) {
    if (in_list(w, markers, sizeof(markers) / sizeof(markers[0]))) marker = true;
    if (in_list(w, imperatives, sizeof(imperatives) / sizeof(imperatives[0])))
      imperative = true;
  }
  return marker && !imperative;
}


// Progressive action reports must not run actions (2027-01-02 run):
// "ac band kar raha hoon" (AC_OFF 0.986) and "alarm laga raha hoon"
// (ALARM_ON 0.988) were ACCEPTED - the speaker is reporting what they
// are doing, not commanding the board. Marker is a raha/rahi/rahe +
// hoon/hun/hai/hain sequence. Past progressive added later the same
// day: "main light on kar raha tha" (0.932), "main fan band kar raha
// tha" (0.950) and "woh light on kar rahi thi" (0.991) were ACCEPTED
// - the question/past guard's tha/thi marker is bypassed because bare
// "kar" counts as an imperative there, so raha/rahi/rahe + tha/thi/the
// is a marker here too. A real imperative elsewhere still runs,
// so reason clauses work: "kaam kar raha hoon, light on karo" and
// "neend aa rahi hai, alarm lagao" run. Bare stems (kar/laga/chala)
// are NOT imperatives here - they are part of the report itself.
// Information intents are exempt, same as question/past.
static inline bool intent_is_progressive_report(
    const char* name, const std::vector<std::string>& words) {
  if (strcmp(name, "GET_TEMPERATURE") == 0 || strcmp(name, "GET_STATUS") == 0)
    return false;
  static const char* imperatives[] = {"karo", "dein", "do", "jalao",
                                      "bujhao", "chalao", "roko", "rok",
                                      "kholo", "lagao", "sunao", "batao",
                                      "rakho", "please"};
  bool marker = false, imperative = false;
  for (size_t i = 0; i < words.size(); i++) {
    if (in_list(words[i], imperatives,
                sizeof(imperatives) / sizeof(imperatives[0])))
      imperative = true;
    if ((words[i] == "raha" || words[i] == "rahi" || words[i] == "rahe") &&
        i + 1 < words.size() &&
        (words[i + 1] == "hoon" || words[i + 1] == "hun" ||
         words[i + 1] == "hai" || words[i + 1] == "hain" ||
         words[i + 1] == "tha" || words[i + 1] == "thi" ||
         words[i + 1] == "the"))
      marker = true;
  }
  return marker && !imperative;
}

// Completed action reports must not run actions (2027-01-02 run):
// "maine light on kar di" (LIGHT_ON 0.919), "darwaza khol diya"
// (DOOR_UNLOCK 0.890), "music band kar diya" (0.902) and "fan band
// kar chuka hoon" (0.838) were ACCEPTED - the speaker is reporting
// a finished action, not commanding the board. The question/past
// guard misses these because bare "kar" counts as an imperative
// there. Marker is diya/di/diye or chuka/chuki/chuke. A real
// imperative elsewhere still runs ("diya jalao" = light the lamp,
// jalao is a real imperative), so reason clauses keep working.
// Bare stems (kar/laga/chala) are NOT imperatives here - they are
// part of the report itself. Information intents are exempt, same
// as question/past and progressive report.
static inline bool intent_is_completed_report(
    const char* name, const std::vector<std::string>& words) {
  if (strcmp(name, "GET_TEMPERATURE") == 0 || strcmp(name, "GET_STATUS") == 0)
    return false;
  // English past forms included (2027-01-02 run): "she turned on
  // the light" (0.912) and "she stopped the music" (0.913) were
  // ACCEPTED - third-person past reports are not commands either.
  static const char* markers[] = {"diya", "di", "diye",
                                  "chuka", "chuki", "chuke",
                                  "turned", "locked", "unlocked",
                                  "switched", "started", "stopped",
                                  "played"};
  static const char* imperatives[] = {"karo", "dein", "do", "jalao",
                                      "bujhao", "chalao", "roko", "rok",
                                      "kholo", "lagao", "sunao", "batao",
                                      "rakho", "please"};
  bool marker = false, imperative = false;
  for (auto& w : words) {
    if (in_list(w, markers, sizeof(markers) / sizeof(markers[0])))
      marker = true;
    if (in_list(w, imperatives, sizeof(imperatives) / sizeof(imperatives[0])))
      imperative = true;
  }
  return marker && !imperative;
}

// Future/intention reports must not run actions (2027-01-02 run):
// "main light on karunga" (0.998), "main fan band kar dunga"
// (0.986), "light on ho jayegi" (0.998) and "main ac on karne wala
// hoon" (0.997) were ACCEPTED - the speaker is stating what they
// will do, not commanding the board. Marker is a Roman Urdu future
// verb form (suffix unga/ungi/enge/ega/egi, plus hoga/hogi/honge)
// or a wala/wali/wale + hoon/hun/hai/hain sequence. "karoge" is
// deliberately NOT a marker: "light on karoge?" is a polite request.
// English future added later the same day: "i will turn on the
// light" (0.820) and "she will stop the music" (0.969) were
// ACCEPTED. Marker is a subject pronoun (i/we/he/she/they) + will/
// shall, or am/is/are + going to. "will you turn on the light" has
// no subject before "will" - it is a polite request and still runs.
// A real imperative elsewhere still runs, so reason clauses keep
// working. Information intents are exempt, same as the other
// report guards.
static inline bool intent_is_future_report(
    const char* name, const std::vector<std::string>& words) {
  if (strcmp(name, "GET_TEMPERATURE") == 0 || strcmp(name, "GET_STATUS") == 0)
    return false;
  static const char* imperatives[] = {"karo", "dein", "do", "jalao",
                                      "bujhao", "chalao", "roko", "rok",
                                      "kholo", "lagao", "sunao", "batao",
                                      "rakho", "please"};
  static const char* suffixes[] = {"unga", "ungi", "enge", "ega", "egi"};
  bool marker = false, imperative = false;
  for (size_t i = 0; i < words.size(); i++) {
    const std::string& w = words[i];
    if (in_list(w, imperatives,
                sizeof(imperatives) / sizeof(imperatives[0])))
      imperative = true;
    if (w == "hoga" || w == "hogi" || w == "honge") marker = true;
    for (auto* suf : suffixes) {
      size_t n = strlen(suf);
      if (w.size() > n && w.compare(w.size() - n, n, suf) == 0)
        marker = true;
    }
    if ((w == "wala" || w == "wali" || w == "wale") &&
        i + 1 < words.size() &&
        (words[i + 1] == "hoon" || words[i + 1] == "hun" ||
         words[i + 1] == "hai" || words[i + 1] == "hain"))
      marker = true;
    // English future: subject pronoun + will/shall ("i will turn
    // on the light"), but not "will you ..." (polite request).
    if ((w == "i" || w == "we" || w == "he" || w == "she" ||
         w == "they") &&
        i + 1 < words.size() &&
        (words[i + 1] == "will" || words[i + 1] == "shall"))
      marker = true;
    // English "going to" future: "she is going to stop the music".
    if ((w == "am" || w == "is" || w == "are") &&
        i + 2 < words.size() && words[i + 1] == "going" &&
        words[i + 2] == "to")
      marker = true;
  }
  return marker && !imperative;
}

// Wish / hypothetical / habitual statements must not run actions
// (2027-01-02 run): "kaash light on hoti" (LIGHT_ON 0.996),
// "kaash fan band hota" (FAN_OFF 0.827), "kaash music band hota"
// (MUSIC_STOP 0.958), "agar fan band hota to neend aa jati"
// (FAN_OFF 0.964), "light sham ko on hoti hai" (LIGHT_ON 0.884,
// habitual) and "main light on karta to bill zyada aata"
// (LIGHT_ON 0.964) were ACCEPTED - wishing or imagining a state
// is not commanding the board. Marker is kaash/kash/wish, or a
// subjunctive/habitual verb form (hota/hoti/hote, karta/karti/
// karte). "agar" alone is NOT a marker: "agar garmi hai to ac on
// karo" is a real conditional command and still runs, as does
// any wish clause that also carries a real imperative. Bare stems
// are not imperatives here, same as the other report guards.
// Information intents are exempt, same as the other guards.
static inline bool intent_is_wish_hypothetical(
    const char* name, const std::vector<std::string>& words) {
  if (strcmp(name, "GET_TEMPERATURE") == 0 || strcmp(name, "GET_STATUS") == 0)
    return false;
  static const char* markers[] = {"kaash", "kash", "wish",
                                  "hota", "hoti", "hote",
                                  "karta", "karti", "karte"};
  static const char* imperatives[] = {"karo", "dein", "do", "jalao",
                                      "bujhao", "chalao", "roko", "rok",
                                      "kholo", "lagao", "sunao", "batao",
                                      "rakho", "please"};
  bool marker = false, imperative = false;
  for (auto& w : words) {
    if (in_list(w, markers, sizeof(markers) / sizeof(markers[0])))
      marker = true;
    if (in_list(w, imperatives,
                sizeof(imperatives) / sizeof(imperatives[0])))
      imperative = true;
  }
  return marker && !imperative;
}

// Ability statements must not run actions (2027-01-02 run): "main
// light on kar sakta hoon" (LIGHT_ON 0.969), "main music band kar sakta
// hoon" (0.989), "alarm laga sakta hoon" (0.802), "fan speed 3 kar
// sakta hoon" (0.782) and English "she can stop the music" (0.802)
// were ACCEPTED - saying one CAN do something is not commanding the
// board. Marker is sakta/sakti + hoon/hun/hai/hain, or sakte + hain
// without aap/tum, or English subject (i/we/he/she/they) + can/could.
// Second-person forms stay requests, like "will you ..." and
// "karoge": "tum fan band kar sakte ho" (0.846) and "aap light on
// kar sakte hain" (0.852) still run. A real imperative elsewhere
// still runs ("main kar sakta hoon, light on karo"). Information
// intents are exempt, same as the other report guards.
static inline bool intent_is_ability_statement(
    const char* name, const std::vector<std::string>& words) {
  if (strcmp(name, "GET_TEMPERATURE") == 0 || strcmp(name, "GET_STATUS") == 0)
    return false;
  static const char* imperatives[] = {"karo", "dein", "do", "jalao",
                                      "bujhao", "chalao", "roko", "rok",
                                      "kholo", "lagao", "sunao", "batao",
                                      "rakho", "please"};
  bool marker = false, imperative = false, second_person = false;
  for (auto& w : words) {
    if (in_list(w, imperatives,
                sizeof(imperatives) / sizeof(imperatives[0])))
      imperative = true;
    if (w == "aap" || w == "tum") second_person = true;
  }
  for (size_t i = 0; i + 1 < words.size(); i++) {
    const std::string& w = words[i];
    const std::string& n = words[i + 1];
    if ((w == "sakta" || w == "sakti") &&
        (n == "hoon" || n == "hun" || n == "hai" || n == "hain"))
      marker = true;
    if (w == "sakte" && n == "hain" && !second_person) marker = true;
    if ((w == "i" || w == "we" || w == "he" || w == "she" ||
         w == "they") &&
        (n == "can" || n == "could"))
      marker = true;
  }
  return marker && !imperative;
}

// No obligation/"chahiye" guard: Sahi decided 2027-01-02 that
// "light on karni chahiye" is a COMMAND and must be accepted.
// (A guard added by the 12:14 run the same day was reverted.)

static inline IntentResult intent_match(const std::string& text,
                                        float threshold) {
  auto words = intent_words(text);
  auto lookup = [](const std::string& tok) -> int {
    for (int i = 2; i < INTENT_VOCAB_REAL; i++)
      if (tok == INTENT_VOCAB[i]) return i;
    return -1;
  };
  std::vector<int> ids;
  int known = 0;
  for (auto& w : words) {
    int id = lookup(w);
    if (id >= 0) known++;
    ids.push_back(id < 0 ? 1 : id);
  }
  for (size_t i = 0; i + 1 < words.size(); i++) {
    int id = lookup(words[i] + "_" + words[i + 1]);
    if (id >= 0) ids.push_back(id);
  }
  if (ids.size() > 20) ids.resize(20);

  float emb[INTENT_EMB_DIM] = {0};
  if (!ids.empty()) {
    for (int id : ids)
      for (int d = 0; d < INTENT_EMB_DIM; d++)
        emb[d] += INTENT_E[id * INTENT_EMB_DIM + d] * INTENT_E_SCALE;
    for (int d = 0; d < INTENT_EMB_DIM; d++) emb[d] /= (float)ids.size();
  }
  // character trigram subwords (mirrors common.char_ids)
  {
    float cemb[INTENT_EMB_DIM] = {0};
    int cn = 0;
    for (auto& w : words) {
      if (w.size() < 3 || w == "<num>") continue;
      std::string padded = "#" + w + "#";
      for (size_t i = 0; i + 2 < padded.size() && cn < 40; i++) {
        uint32_t h = 5381;
        for (int k = 0; k < 3; k++) h = h * 33 + (uint8_t)padded[i + k];
        int bucket = h % INTENT_CHAR_BUCKETS;
        for (int d = 0; d < INTENT_EMB_DIM; d++)
          cemb[d] += INTENT_C[bucket * INTENT_EMB_DIM + d] * INTENT_C_SCALE;
        cn++;
      }
    }
    if (cn > 0)
      for (int d = 0; d < INTENT_EMB_DIM; d++) emb[d] += cemb[d] / cn;
  }
  float h[INTENT_HIDDEN];
  for (int j = 0; j < INTENT_HIDDEN; j++) {
    float s = INTENT_b1[j];
    for (int i = 0; i < INTENT_EMB_DIM; i++)
      s += emb[i] * INTENT_W1[i * INTENT_HIDDEN + j] * INTENT_W1_SCALE;
    h[j] = s > 0 ? s : 0;
  }
  float logits[INTENT_COUNT], mx = -1e30f;
  for (int j = 0; j < INTENT_COUNT; j++) {
    float s = INTENT_b2[j];
    for (int i = 0; i < INTENT_HIDDEN; i++)
      s += h[i] * INTENT_W2[i * INTENT_COUNT + j] * INTENT_W2_SCALE;
    logits[j] = s;
    if (s > mx) mx = s;
  }
  float probs[INTENT_COUNT], sum = 0;
  for (int j = 0; j < INTENT_COUNT; j++) { probs[j] = expf(logits[j] - mx); sum += probs[j]; }
  IntentResult r{0, 0, 0, 0, false, REASON_OK};
  float second = 0;
  for (int j = 0; j < INTENT_COUNT; j++) {
    probs[j] /= sum;
    if (probs[j] > r.confidence) {
      second = r.confidence;
      r.confidence = probs[j];
      r.intent = j;
    } else if (probs[j] > second) {
      second = probs[j];
    }
  }
  r.margin = r.confidence - second;
  r.known_ratio = words.empty() ? 0 : (float)known / words.size();

  // Safety guards first, model confidence last. Any guard -> no function.
  const char* name = INTENT_NAMES[r.intent];
  int number = intent_number(text);
  bool speed_word = false;
  for (auto& w : words) if (w == "speed" || w == "raftaar") speed_word = true;
  // "ac ko khoob thanda kar dein" asks for a temperature without giving
  // one: reject unless an explicit on/start verb is present.
  bool temp_word = false, ac_word = false, on_word = false;
  for (auto& w : words) {
    if (w == "thanda" || w == "thandak" || w == "temperature" || w == "degree")
      temp_word = true;
    if (w == "ac" || w == "conditioner") ac_word = true;
    if (w == "on" || w == "chalao" || w == "chala" || w == "start" ||
        w == "shuru" || w == "rok" || w == "roko" || w == "band" ||
        w == "off")
      on_word = true;  // explicit on OR off verb: not a temp request
  }
  if (intent_has_invalid_number(text)) {
    r.reason = REASON_INVALID_NUMBER;
  } else if (intent_is_question_past(name, words)) {
    r.reason = REASON_QUESTION_PAST;
  } else if (intent_is_progressive_report(name, words)) {
    r.reason = REASON_PROGRESSIVE_REPORT;
  } else if (intent_is_completed_report(name, words)) {
    r.reason = REASON_COMPLETED_REPORT;
  } else if (intent_is_future_report(name, words)) {
    r.reason = REASON_FUTURE_REPORT;
  } else if (intent_is_wish_hypothetical(name, words)) {
    r.reason = REASON_WISH_HYPOTHETICAL;
  } else if (intent_is_ability_statement(name, words)) {
    r.reason = REASON_ABILITY_STATEMENT;
  } else if (temp_word && ac_word && number < 0 && !on_word) {
    r.reason = REASON_NUMBER_MISSING;
  } else if (speed_word && number < 0 && strcmp(name, "FAN_OFF") != 0) {
    r.reason = REASON_NUMBER_MISSING;
  } else if (intent_is_multi(words, text)) {
    r.reason = REASON_MULTI_COMMAND;
  } else if (intent_is_negated(words)) {
    r.reason = REASON_NEGATION;
  } else if (strcmp(name, "UNKNOWN") == 0) {
    r.reason = REASON_UNKNOWN_INTENT;
  } else if (!intent_object_present(name, words)) {
    r.reason = REASON_UNKNOWN_WORDS;
  } else if (false) {
    r.reason = REASON_UNKNOWN_INTENT;
  } else if (strcmp(name, "AC_TEMP") == 0 || strcmp(name, "FAN_SPEED") == 0) {
    int lo = strcmp(name, "AC_TEMP") == 0 ? 16 : 1;
    int hi = strcmp(name, "AC_TEMP") == 0 ? 30 : 5;
    if (number < 0) r.reason = REASON_NUMBER_MISSING;
    else if (number < lo || number > hi) r.reason = REASON_NUMBER_OUT_OF_RANGE;
  }
  if (r.reason == REASON_OK) {
    if (r.known_ratio < INTENT_KNOWN_MIN) r.reason = REASON_UNKNOWN_WORDS;
    else if (r.confidence < threshold) r.reason = REASON_LOW_CONFIDENCE;
    else if (r.margin < INTENT_MARGIN_MIN) r.reason = REASON_LOW_MARGIN;
  }
  r.accepted = (r.reason == REASON_OK);
  return r;
}
