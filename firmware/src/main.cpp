// Offline intent matching on ESP32-S3 N16R8.
// Type a command on Serial (115200), Roman Urdu or English. If the model
// is confident enough, the matching predefined function is called. Below
// the rejection threshold NOTHING is called - the command is rejected.
//
//   light on karo            -> fn_light_on()
//   pankhe ki speed 3 karo   -> fn_fan_speed(3)
//   mujhe bhook lagi hai     -> REJECTED (no function call)
//
// Commands: demo | help | status | threshold 0.80 | temp 31.5
//           log | log clear
// Every command sentence and its result is appended to /log.csv on
// LittleFS (millis, text, intent, confidence, accepted, reason), so
// rejected phrasings can be reviewed later with the "log" command.
// DOOR UNLOCK SAFETY: the lock pin drives an LED only. Do NOT connect
// a real lock. Unlock additionally needs a two-step confirm: after an
// accepted unlock command, type "confirm" within 10 seconds, otherwise
// nothing happens. A mistaken text unlock is not like a mistaken LED.
// HARDWARE: start with an LED (220 ohm resistor) on each pin below, one
// LED per device, and watch which LED lights for which command. Only
// after that: light/fan on/off via an opto-isolated relay module, fan
// SPEED needs a proper speed controller (a relay cannot do speed), AC
// via an IR transmitter replaying the remote's codes (not a relay).
// 220V wiring is electrician work - never connect GPIO to mains.
#include <Arduino.h>
#include <LittleFS.h>
#include <string>
#include "intent_infer.h"

// ---- LED pins for first testing (one LED + 220 ohm per pin to GND).
// Set a pin to -1 to disable. Replace LEDs with relay/IR drivers only
// after the LED test passes; see hardware note at the top.
static const int PIN_LIGHT = 4;
static const int PIN_FAN = 5;
static const int PIN_AC = 6;
static const int PIN_DOOR_LOCK = 7;
static const int PIN_ALARM = 8;

struct State {
  bool light = false, fan = false, ac = false, door_locked = false;
  bool alarm = false, music = false;
  int fan_speed = 0, ac_temp = 24;
  float room_temp = 29.5f;  // set with "temp 31.5" or wire a real sensor
} state;

static float threshold = INTENT_THRESHOLD;
static bool fs_ok = false;
static bool unlock_pending = false;
static int suggest_intent = -1;      // did-you-mean pending intent
static int suggest_number = -1;
static uint32_t suggest_deadline = 0;
static uint32_t unlock_deadline = 0;
static const char* LOG_PATH = "/log.csv";
static const size_t LOG_MAX_BYTES = 512 * 1024;

static std::string csv_escape(const std::string& t) {
  std::string out = "\"";
  for (char c : t) { if (c == '"') out += "\"\""; else if (c != '\n' && c != '\r') out += c; }
  out += "\"";
  return out;
}

// Append one row per command sentence: what was typed and what happened.
static void log_result(const std::string& text, const IntentResult& r,
                       const char* action) {
  if (!fs_ok) return;
  File f = LittleFS.open(LOG_PATH, FILE_APPEND);
  if (!f) return;
  if (f.size() > LOG_MAX_BYTES) {  // keep the log bounded; start fresh
    f.close();
    LittleFS.remove(LOG_PATH);
    f = LittleFS.open(LOG_PATH, FILE_APPEND);
    if (!f) return;
    f.println("millis,text,intent,confidence,accepted,reason,action");
  }
  f.printf("%u,%s,%s,%.3f,%s,%s,%s\n", (unsigned)millis(),
           csv_escape(text).c_str(), INTENT_NAMES[r.intent], r.confidence,
           r.accepted ? "true" : "false", intent_reason_name(r.reason),
           action);
  f.close();
}

static void drive(int pin, bool on) {
  if (pin >= 0) { pinMode(pin, OUTPUT); digitalWrite(pin, on ? HIGH : LOW); }
}
static void act(const char* fn) { Serial.printf("[ACTION] %s\n", fn); }

// ---- predefined functions (one per intent, same order as INTENT_NAMES)
static void fn_light_on()   { state.light = true;  drive(PIN_LIGHT, true);  act("light_on"); }
static void fn_light_off()  { state.light = false; drive(PIN_LIGHT, false); act("light_off"); }
static void fn_fan_on()     { state.fan = true; if (!state.fan_speed) state.fan_speed = 3;
                              drive(PIN_FAN, true); act("fan_on"); }
static void fn_fan_off()    { state.fan = false; drive(PIN_FAN, false); act("fan_off"); }
static void fn_fan_speed(int n) {
  if (n >= 1 && n <= 5) state.fan_speed = n;
  state.fan = true; drive(PIN_FAN, true);
  Serial.printf("[ACTION] fan_speed(%d)\n", state.fan_speed);
}
static void fn_ac_on()      { state.ac = true;  drive(PIN_AC, true);  act("ac_on"); }
static void fn_ac_off()     { state.ac = false; drive(PIN_AC, false); act("ac_off"); }
static void fn_ac_temp(int n) {
  if (n >= 16 && n <= 30) state.ac_temp = n;
  state.ac = true; drive(PIN_AC, true);
  Serial.printf("[ACTION] ac_temp(%d)\n", state.ac_temp);
}
static void fn_get_temperature() {
  Serial.printf("[ACTION] get_temperature -> %.1f C\n", state.room_temp);
}
static void fn_get_status() {
  Serial.printf("[ACTION] get_status -> light:%s fan:%s(speed %d) ac:%s(%dC) "
                "door:%s alarm:%s music:%s room:%.1fC\n",
                state.light ? "on" : "off", state.fan ? "on" : "off",
                state.fan_speed, state.ac ? "on" : "off", state.ac_temp,
                state.door_locked ? "locked" : "unlocked",
                state.alarm ? "on" : "off", state.music ? "playing" : "stopped",
                state.room_temp);
}
static void fn_door_lock()   { state.door_locked = true;  drive(PIN_DOOR_LOCK, true);  act("door_lock"); }
static void fn_door_unlock() { state.door_locked = false; drive(PIN_DOOR_LOCK, false); act("door_unlock"); }
static void fn_alarm_on()    { state.alarm = true;  drive(PIN_ALARM, true);  act("alarm_on"); }
static void fn_alarm_off()   { state.alarm = false; drive(PIN_ALARM, false); act("alarm_off"); }
static void fn_music_play()  { state.music = true;  act("music_play"); }
static void fn_music_stop()  { state.music = false; act("music_stop"); }

// Dispatch table: intent index -> function. This is the ONLY path from a
// matched intent to an action, and it runs only when accepted == true.
static void dispatch(int intent, int number) {
  switch (intent) {
    case 0: fn_light_on(); break;
    case 1: fn_light_off(); break;
    case 2: fn_fan_on(); break;
    case 3: fn_fan_off(); break;
    case 4: fn_fan_speed(number); break;
    case 5: fn_ac_on(); break;
    case 6: fn_ac_off(); break;
    case 7: fn_ac_temp(number); break;
    case 8: fn_get_temperature(); break;
    case 9: fn_get_status(); break;
    case 10: fn_door_lock(); break;
    case 11: fn_door_unlock(); break;
    case 12: fn_alarm_on(); break;
    case 13: fn_alarm_off(); break;
    case 14: fn_music_play(); break;
    case 15: fn_music_stop(); break;
  }
}

static void handle_command(const std::string& text) {
  uint32_t t0 = micros();
  IntentResult r = intent_match(text, threshold);
  uint32_t us = micros() - t0;
  if (r.accepted && r.intent == 11) {  // DOOR_UNLOCK: confirm first
    unlock_pending = true;
    unlock_deadline = millis() + 10000;
    Serial.printf("{\"intent\":\"DOOR_UNLOCK\",\"confidence\":%.3f,"
                  "\"accepted\":false,\"result\":\"CONFIRM REQUIRED - "
                  "type confirm within 10s, LED only, no real lock\"}\n",
                  r.confidence);
    log_result(text, r, "unlock_waiting_confirm");
    return;
  }
  if (r.accepted) {
    Serial.printf("{\"intent\":\"%s\",\"confidence\":%.3f,\"margin\":%.3f,"
                  "\"known\":%.2f,\"accepted\":true,\"inference_us\":%u}\n",
                  INTENT_NAMES[r.intent], r.confidence, r.margin,
                  r.known_ratio, us);
    dispatch(r.intent, intent_number(text));
    log_result(text, r, INTENT_NAMES[r.intent]);
  } else {
    Serial.printf("{\"intent\":\"%s\",\"confidence\":%.3f,\"margin\":%.3f,"
                  "\"known\":%.2f,\"accepted\":false,\"reason\":\"%s\","
                  "\"threshold\":%.2f,"
                  "\"result\":\"REJECTED - no function called\"}\n",
                  INTENT_NAMES[r.intent], r.confidence, r.margin,
                  r.known_ratio, intent_reason_name(r.reason), threshold);
    log_result(text, r, "none");
    // Did-you-mean: only for near-miss confidence rejects, never for
    // safety guards (negation/multi/number/question). Nothing runs
    // unless the user answers haan/yes within 15 seconds.
    if ((r.reason == REASON_LOW_CONFIDENCE || r.reason == REASON_LOW_MARGIN) &&
        r.intent < 16 && r.confidence >= 0.45f) {
      suggest_intent = r.intent;
      suggest_number = intent_number(text);
      suggest_deadline = millis() + 15000;
      Serial.printf("{\"suggestion\":\"%s\",\"result\":\"kya matlab %s tha? "
                    "haan likho to chala dunga, warna kuch nahi hoga\"}\n",
                    INTENT_NAMES[r.intent], INTENT_NAMES[r.intent]);
    }
  }
}

static void print_help() {
  Serial.printf("Offline intent matching | %d intents | threshold %.2f\n",
                INTENT_COUNT, threshold);
  Serial.println("Try: light on karo | pankha band kar do | ac ka temperature 24 karo");
  Serial.println("     fan ki speed 3 karo | temperature kitna hai | status batao");
  Serial.println("     mujhe bhook lagi hai   (ye reject hoga, function call nahi hoga)");
  Serial.println("Cmd: demo | help | status | threshold 0.80 | temp 31.5 | log | log clear");
  Serial.println("Door unlock: LED only, needs 'confirm' within 10s. No real lock.");
  Serial.println("Near-miss reject par suggestion aayegi, 'haan' likhne se chalegi.");
}

void setup() {
  Serial.begin(115200);
  delay(300);
  fs_ok = LittleFS.begin(true);  // format on first use
  if (fs_ok && !LittleFS.exists(LOG_PATH)) {
    File f = LittleFS.open(LOG_PATH, FILE_WRITE);
    if (f) { f.println("millis,text,intent,confidence,accepted,reason,action"); f.close(); }
  }
  Serial.printf("log: %s (%s)\n", fs_ok ? "on" : "FAILED",
                fs_ok ? LOG_PATH : "no filesystem");
  Serial.printf("\nIntent matcher ready. flash=%uMB psram=%uMB free_heap=%u\n",
                (unsigned)(ESP.getFlashChipSize() / 1048576),
                (unsigned)(ESP.getPsramSize() / 1048576),
                (unsigned)ESP.getFreeHeap());
  print_help();
}

void loop() {
  if (!Serial.available()) { delay(5); return; }
  std::string line = Serial.readStringUntil('\n').c_str();
  while (!line.empty() && (line.back() == '\r' || line.back() == ' '))
    line.pop_back();
  size_t start = line.find_first_not_of(" \t");
  if (start == std::string::npos) return;
  line = line.substr(start);

  if (suggest_intent >= 0) {
    int si = suggest_intent, sn = suggest_number;
    suggest_intent = -1;
    if ((line == "haan" || line == "han" || line == "yes" || line == "ji") &&
        (int32_t)(millis() - suggest_deadline) < 0) {
      if (si == 11) {  // unlock still needs its own confirm step
        unlock_pending = true;
        unlock_deadline = millis() + 10000;
        Serial.println("{\"result\":\"CONFIRM REQUIRED - type confirm "
                       "within 10s, LED only, no real lock\"}");
      } else {
        dispatch(si, sn);
        IntentResult ok{si, 1.0f, 1.0f, 1.0f, true, REASON_OK};
        log_result("haan (suggestion)", ok, INTENT_NAMES[si]);
      }
      return;
    }
    Serial.println("{\"result\":\"suggestion cancelled\"}");
    if (line == "nahi" || line == "no") return;
  }
  if (unlock_pending && line != "confirm") {
    unlock_pending = false;
    Serial.println("{\"result\":\"unlock cancelled - no confirm\"}");
  }
  if (line == "confirm") {
    if (unlock_pending && (int32_t)(millis() - unlock_deadline) < 0) {
      unlock_pending = false;
      fn_door_unlock();  // LED only
      IntentResult ok{11, 1.0f, 1.0f, 1.0f, true, REASON_OK};
      log_result("confirm", ok, "DOOR_UNLOCK_CONFIRMED_LED_ONLY");
    } else {
      unlock_pending = false;
      Serial.println("{\"result\":\"nothing to confirm\"}");
    }
    return;
  }
  if (line == "log") {
    if (!fs_ok) { Serial.println("log unavailable"); return; }
    File f = LittleFS.open(LOG_PATH, FILE_READ);
    if (!f) { Serial.println("log empty"); return; }
    while (f.available()) Serial.write(f.read());
    f.close();
    return;
  }
  if (line == "log clear") {
    if (fs_ok) {
      LittleFS.remove(LOG_PATH);
      File f = LittleFS.open(LOG_PATH, FILE_WRITE);
      if (f) { f.println("millis,text,intent,confidence,accepted,reason,action"); f.close(); }
    }
    Serial.println("{\"log\":\"cleared\"}");
    return;
  }
  if (line == "help") { print_help(); return; }
  if (line == "status") { fn_get_status(); return; }
  if (line.rfind("threshold ", 0) == 0) {
    float v = atof(line.c_str() + 10);
    if (v > 0 && v < 1) threshold = v;
    Serial.printf("{\"threshold\":%.2f}\n", threshold);
    return;
  }
  if (line.rfind("temp ", 0) == 0) {
    state.room_temp = atof(line.c_str() + 5);
    Serial.printf("{\"room_temp\":%.1f}\n", state.room_temp);
    return;
  }
  if (line == "demo") {
    handle_command("light on karo");
    handle_command("pankhe ki speed 3 karo");
    handle_command("ac ka temperature 24 kar do");
    handle_command("temperature kitna hai");
    handle_command("mujhe bhook lagi hai");
    handle_command("kal mausam kaisa hoga");
    handle_command("light band kar do");
    handle_command("light on mat karo");
    handle_command("light on karo na");
    handle_command("light on karo aur pankha band karo");
    handle_command("ac 240 kar do");
    handle_command("status batao");
    return;
  }
  handle_command(line);
}
