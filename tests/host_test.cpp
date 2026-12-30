// Host test: reads commands on stdin, prints intent/confidence/accepted.
#include <cstdio>
#include <iostream>
#include "../firmware/src/intent_infer.h"

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    if (line.empty()) continue;
    IntentResult r = intent_match(line, INTENT_THRESHOLD);
    printf("%s %.3f %s %s\n", INTENT_NAMES[r.intent], r.confidence,
           r.accepted ? "ACCEPTED" : "REJECTED", intent_reason_name(r.reason));
  }
  return 0;
}
