#!/usr/bin/env python3
"""Check a Second Thumb response against the skill's contract.

Usage:
  python3 scripts/validate_output.py <response.md> [--draft samples/x.md] [--mode standard|apology]
Prints PASS/FAIL per check, exits 1 if any check fails.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_filler import find_filler  # noqa: E402


def section(text, emoji):
    m = re.search(rf"^#+\s*{re.escape(emoji)}.*?$(.*?)(?=^#+\s|\Z)", text, re.S | re.M)
    return m.group(1) if m else None


def sends(text):
    body = section(text, "✍️") or ""
    out = {}
    labels = ["Firm", "Kind", "Short"]
    for i, lab in enumerate(labels):
        nxt = "|".join(labels[i + 1:]) or "$^"
        m = re.search(rf"\*\*{lab}\*\*[^\n]*\n(.*?)(?=\*\*(?:{nxt})\*\*|\Z)", body, re.S)
        if not m:
            m = re.search(rf"{lab}[^\n]*\n(.*?)(?=(?:{nxt})|\Z)", body, re.S)
        if m:
            out[lab] = m.group(1).strip()
    return out


def words(s):
    return set(re.findall(r"[a-z']+", s.lower()))


def draft_text(path):
    t = Path(path).read_text(encoding="utf-8")
    return t.split("**Draft:**", 1)[-1].strip()


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("’", "'"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("response")
    ap.add_argument("--draft")
    ap.add_argument("--mode", default="standard")
    a = ap.parse_args()
    text = Path(a.response).read_text(encoding="utf-8")
    results = []

    def check(name, ok, detail=""):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}{('  — ' + detail) if detail else ''}")

    read = section(text, "👀")
    check("has 'How they'll read it' section", read is not None)
    if a.mode == "standard":
        check("has pushback section", section(text, "🥊") is not None)
        check("has authenticity check", section(text, "✅") is not None)
        q = re.search(r"^\s*>\s*(.+)$", read or "", re.M)
        check("riskiest line quoted", bool(q))
        if q and a.draft:
            quote = norm(q.group(1).strip(' "“”*'))
            check("riskiest line is verbatim from draft", quote and quote in norm(draft_text(a.draft)), quote[:60])
        s = sends(text)
        check("3 sends present (Firm/Kind/Short)", len(s) == 3, ", ".join(s))
        if len(s) == 3:
            ws = list(s.values())
            sims = []
            for i in range(3):
                for j in range(i + 1, 3):
                    A, B = words(ws[i]), words(ws[j])
                    sims.append(len(A & B) / max(1, len(A | B)))
            check("sends are distinct (word overlap < 0.7)", max(sims) < 0.7, f"max overlap {max(sims):.2f}")
            check("Short is shortest", len(s["Short"]) <= min(len(s["Firm"]), len(s["Kind"])))
            hits = find_filler("\n".join(ws))
            check("no corporate filler in any send", not hits, ", ".join(hits))
    else:
        low = text.lower()
        check("asks for one true specific detail", "true" in low and "detail" in low)
        check("says it won't write it for them", bool(re.search(r"(your words|in your own words|not write it|won't write)", low)))
        s = sends(text)
        check("does not produce 3 ghostwritten sends", len(s) < 3)
        hits = find_filler(text)
        check("no corporate filler", not hits, ", ".join(hits))
    print(f"\n{sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
