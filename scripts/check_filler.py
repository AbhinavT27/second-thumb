#!/usr/bin/env python3
"""Flag corporate-filler phrases in a message.

Usage:
  python3 scripts/check_filler.py "text to check"
  python3 scripts/check_filler.py < file.txt
Exit code 0 = clean, 1 = filler found (each hit is printed).
"""
import re
import sys
from pathlib import Path

LIST = Path(__file__).resolve().parent.parent / "references" / "banned-phrases.md"


def load_phrases(path=LIST):
    phrases = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("- "):
            phrases.append(line[2:].strip())
    return phrases


def _norm(s):
    return re.sub(r"\s+", " ", s.replace("’", "'").lower())


def find_filler(text, phrases=None):
    phrases = phrases if phrases is not None else load_phrases()
    t = _norm(text)
    hits = []
    for p in phrases:
        if re.search(r"(?<![a-z])" + re.escape(_norm(p)) + r"(?![a-z])", t):
            hits.append(p)
    return hits


def main():
    text = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else sys.stdin.read()
    if not text.strip():
        print("nothing to check")
        return 0
    hits = find_filler(text)
    if hits:
        for h in hits:
            print(f"FILLER: {h}")
        return 1
    print("clean: no corporate filler")
    return 0


if __name__ == "__main__":
    sys.exit(main())
