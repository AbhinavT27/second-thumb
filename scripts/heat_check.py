#!/usr/bin/env python3
"""Sleep-on-it check: a deterministic heat score (0-10) for a draft.

Usage:
  python3 scripts/heat_check.py DRAFT_FILE [--now HH:MM] [--json]
  python3 scripts/heat_check.py --text "draft text" [--now HH:MM]

DRAFT_FILE can be a plain text file or a samples/ file (uses the part after
**Draft:**). Late night (22:00-05:59) only counts when --now is given; the
script never reads the system clock.
Verdicts: 0-2 send, 3-5 read it once more, 6-10 sleep on it. Late at night
(only with --now) a score of 5 or more is already "sleep on it".
Exit 0 on success, 2 on bad input.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from st_common import fail, parse_draft, read_input  # noqa: E402

PROFANITY = {
    "fuck", "fucking", "fucked", "fck", "shit", "shitty", "bullshit", "damn", "dammit",
    "ass", "asshole", "bitch", "crap", "piss", "pissed", "wtf", "stfu", "ffs", "bs",
}
CAPS_OK = {"OK", "TV", "ID", "AM", "PM", "USA", "UK", "PS", "FYI", "ETA", "DM", "PDF", "AC"}
ABSOLUTES = [r"always", r"never", r"every (?:single )?time", r"constantly", r"nothing ever", r"not once"]
YOU = {"you", "your", "you're", "youre", "yourself", "u", "ur", "you've", "you'll"}
PASSIVE = [
    r"(?:^|\s)k\.(?=\s|$)", r"\bfine\.", r"per my last", r"as i (?:already )?said",
    r"\bwhatever\b", r"\bnoted\.", r"thanks i guess", r"must be nice", r"just saying",
    r"\bclearly\b", r"\bobviously\b", r"\bsure\.(?=\s|$)",
]
ULTIMATUM = [r"or else", r"\bor i(?:'m| am| will|'ll)\b", r"last (?:time|chance|warning)",
             r"\b(?:so|i'm|im) done\b", r"\bi swear\b"]
INSULT = [r"not your (?:mom|mother|maid|dad)", r"\bstupid\b", r"\bidiot", r"\blazy\b",
          r"\bpathetic\b", r"\bridiculous\b", r"\bunbelievable\b", r"\bselfish\b", r"\bdisgusting\b"]

# Personal attacks: about who they are, not what they did. Matched with
# apostrophes removed, so "shouldnt" and "shouldn't" both count.
ATTACK = [
    r"\b(?:maybe )?you (?:shouldnt|should not|dont deserve to|cant even) (?:live|be (?:living|allowed)|have) ",
    r"\bwhats wrong with you\b", r"\bwhat is wrong with you\b", r"\bwhat kind of person\b",
    r"\bgrow up\b", r"\bget a grip\b", r"\bget your act together\b",
    r"\b(?:youre|you are|ur|u r) (?:so|such an?|literally|actually|just) (?:lazy|selfish|immature|useless|"
    r"gross|disgusting|annoying|childish|inconsiderate|pathetic|messy|rude|toxic|entitled|slob|child|baby|joke)\b",
    r"\b(?:you|u) never\b(?! mind)", r"\b(?:you|u) cant even\b", r"\bwho raised you\b",
]
LATE_SLEEP_AT = 5

VERDICTS = [(2, "send"), (5, "read it once more"), (10, "sleep on it")]
LINE_LATE = "🌙 This reads hot and it's late. Want to sleep on it and send in the morning?"
LINE_HOT = "🌙 This reads hot. Want to give it an hour and send it once you've cooled off?"


def parse_now(s):
    m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", s.strip())
    if not m:
        fail(f"--now must be HH:MM in 24-hour time (got {s!r})")
    return int(m.group(1)), int(m.group(2))


def is_late(hh):
    return hh >= 22 or hh < 6


def _count(patterns, low):
    found = []
    for p in patterns:
        for m in re.finditer(p, low):
            found.append(m.group(0).strip())
    return found


def heat(draft, now=None):
    """Return {'score', 'verdict', 'signals': [(name, detail, points)], 'late'}."""
    low = draft.lower().replace("’", "'")
    tokens = re.findall(r"[A-Za-z']+", draft)
    n = max(1, len(tokens))
    signals = []

    def add(name, detail, pts):
        if pts > 0:
            signals.append((name, detail, pts))

    caps = [t for t in tokens if len(t) >= 2 and t.isupper() and t not in CAPS_OK]
    if caps:
        ratio = len(caps) / n
        pts = 3 if ratio >= 0.3 else 2 if ratio >= 0.1 else 1
        add("ALL CAPS", f"{len(caps)} of {n} words ({', '.join(caps[:5])})", pts)

    runs = re.findall(r"[!?]{2,}", draft)
    add("repeated !!! or ???", f"{len(runs)}x ({' '.join(runs[:3])})", min(2, len(runs)))

    prof = [t for t in re.findall(r"[a-z']+", low) if t in PROFANITY]
    if prof:
        add("profanity", ", ".join(prof[:5]), min(3, 1 + len(prof)))

    absl = _count([rf"\b{a}\b" for a in ABSOLUTES], low)
    add("always/never", ", ".join(absl[:4]), min(2, len(absl)))

    you = [t for t in re.findall(r"[a-z']+", low) if t in YOU]
    dens = len(you) / n
    pts = 2 if (len(you) >= 3 and dens >= 0.12) else 1 if (len(you) >= 2 and dens >= 0.07) else 0
    add("accusatory 'you'", f"{len(you)} of {n} words", pts)

    pa = _count(PASSIVE, low)
    add("passive-aggressive", ", ".join(pa[:4]), min(2, len(pa)))

    ult = _count(ULTIMATUM, low)
    add("ultimatum", ", ".join(ult[:4]), min(2, len(ult)))

    ins = _count(INSULT, low)
    add("name-calling", ", ".join(ins[:4]), min(2, len(ins)))

    att = _count(ATTACK, low.replace("'", ""))
    add("personal attack", ", ".join(att[:4]), min(3, 1 + len(att)) if att else 0)

    if len(tokens) > 250:
        add("length", f"{len(tokens)} words (long rant)", 2)
    elif len(tokens) > 120:
        add("length", f"{len(tokens)} words", 1)

    late = False
    if now is not None:
        hh, mm = now
        if is_late(hh):
            late = True
            add("late night", f"{hh:02d}:{mm:02d}", 2)

    score = min(10, sum(p for _, _, p in signals))
    verdict = next(v for cap, v in VERDICTS if score <= cap)
    if late and score >= LATE_SLEEP_AT:
        verdict = "sleep on it"
    return {"score": score, "verdict": verdict, "signals": signals, "late": late}


def top_line(result):
    if result["verdict"] != "sleep on it":
        return ""
    return LINE_LATE if result["late"] else LINE_HOT


def main(argv=None):
    ap = argparse.ArgumentParser(description="Heat score (0-10) for a draft: send / read it once more / sleep on it.")
    ap.add_argument("draft", nargs="?", help="draft file (plain text or samples/ format)")
    ap.add_argument("--text", help="draft text instead of a file")
    ap.add_argument("--now", help="user's local time as HH:MM (24h); only then does late night count")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    a = ap.parse_args(argv)
    raw = read_input(a.draft, a.text, "draft")
    draft = parse_draft(raw)["draft"]
    if not draft.strip():
        fail("draft is empty")
    now = parse_now(a.now) if a.now else None
    r = heat(draft, now)
    r["top_line"] = top_line(r)
    if a.json:
        out = dict(r, signals=[{"signal": s, "detail": d, "points": p} for s, d, p in r["signals"]])
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    print(f"Heat: {r['score']}/10")
    if r["signals"]:
        print("Signals:")
        for s, d, p in r["signals"]:
            print(f"- {s}: {d} (+{p})")
    else:
        print("Signals: none")
    if now is None:
        print("(time not given, late night not counted)")
    print(f"Verdict: {r['verdict']}")
    if r["top_line"]:
        print(f"Top line: {r['top_line']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
