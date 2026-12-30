#!/usr/bin/env python3
"""Board ke log se kamzori nikalo.

Usage:
  1. Board par Serial mein "log" likho, output copy karke log.csv banao.
  2. python3 tools/analyze_log.py log.csv

Batata hai: kitni command chali, kitni reject huin, kis wajah se,
konsay jumle baar baar reject hue, aur konsay alfaaz model ki
vocabulary mein hi nahi hain. Yahi asli users ki zabaan hai, isi se
recall behtar hoga. Koi threshold khud nahi badalta.
"""
import csv, json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main(path):
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8"))
            if r.get("text")]
    if not rows:
        print("log khaali hai")
        return
    accepted = [r for r in rows if r["accepted"] == "true"]
    rejected = [r for r in rows if r["accepted"] != "true"]
    print(f"kul jumle: {len(rows)}  chale: {len(accepted)}  "
          f"reject: {len(rejected)}")
    print("\nreject ki wajah:")
    for reason, n in Counter(r["reason"] for r in rejected).most_common():
        print(f"  {reason}: {n}")
    print("\nbaar baar reject honay walay jumle:")
    for text, n in Counter(r["text"] for r in rejected).most_common(15):
        print(f"  {n}x  {text}")
    vocab = set(json.load(open(ROOT / "models" / "vocabulary.json")))
    unknown = Counter()
    for r in rejected:
        for w in re.findall(r"[a-z]+", r["text"].lower()):
            if w not in vocab:
                unknown[w] += 1
    print("\nreject jumlon ke anjaan alfaaz (vocabulary mein nahi):")
    for w, n in unknown.most_common(25):
        print(f"  {n}x  {w}")
    near = [r for r in rejected
            if r["reason"] in ("low_confidence", "low_margin")]
    if near:
        print(f"\nqareeb se reject (suggestion walay): {len(near)}")
        for r in near[:15]:
            print(f"  {r['confidence']}  {r['intent']}  {r['text']}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "log.csv")
