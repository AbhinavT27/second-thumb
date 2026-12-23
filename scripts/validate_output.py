#!/usr/bin/env python3
"""Check a Second Thumb response against the skill's contract.

Usage:
  python3 scripts/validate_output.py <response.md> [--draft samples/x.md] [--mode standard|apology|reply]
Prints PASS/FAIL per check, exits 1 if any check fails.

Optional lines are allowed in every mode, never required:
  🌙 ...                       sleep-on-it line, only at the very top
  📎 Saved: <path> (...)       saved-file line, only as the last line
  Want me to remember how you write...   one-time voice question, and
  I'm keeping this back-and-forth in .second-thumb/threads/...   first-thread
      notice: each at most once, in the lines just above the 📎 line (or at
      the very end when there is no 📎 line)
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


def reply_sends(text):
    """Options in a reply-mode '✍️ Your next send' section, keyed by their bold label."""
    body = section(text, "✍️") or ""
    out = {}
    for m in re.finditer(r"^\s*(?:[-*]\s*)?\*\*([^*\n]+)\*\*[^\n]*\n(.*?)(?=^\s*(?:[-*]\s*)?\*\*[^*\n]+\*\*|\Z)",
                         body, re.S | re.M):
        block = m.group(2)
        quoted = [ln for ln in block.splitlines() if ln.strip().startswith(">")]
        lines = quoted or [ln for ln in block.splitlines() if ln.strip()]
        msg = "\n".join(re.sub(r"^\s*>\s?", "", ln) for ln in lines).strip()
        if msg:
            out[m.group(1).strip().rstrip(":")] = msg
    return out


def max_overlap(msgs):
    sims = [0.0]
    for i in range(len(msgs)):
        for j in range(i + 1, len(msgs)):
            A, B = words(msgs[i]), words(msgs[j])
            sims.append(len(A & B) / max(1, len(A | B)))
    return max(sims)


FOOTERS = {
    "voice question": "want me to remember how you write",
    "thread notice": "i'm keeping this back-and-forth in .second-thumb/threads/",
}


def footer_kind(line):
    low = line.replace("’", "'").lstrip("*_ ").lower()
    for kind, start in FOOTERS.items():
        if low.startswith(start):
            return kind
    return None


def optional_lines(text, check):
    """Allow (never require) the 🌙 top line, the 📎 last line and the one-line
    footers (voice question, thread notice) just above it, checking only placement."""
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    moons = [i for i, ln in enumerate(lines) if ln.startswith("🌙")]
    if moons:
        check("🌙 sleep-on-it line is at the top", moons == [0])
    clips = [i for i, ln in enumerate(lines) if ln.startswith("📎")]
    if clips:
        ok = clips == [len(lines) - 1] and bool(re.match(r"📎 Saved: \S+", lines[-1]))
        check("📎 Saved line is the last line", ok, lines[clips[-1]][:60])
    end = len(lines) - 1 if clips and clips[-1] == len(lines) - 1 else len(lines)
    start = end
    while start > 0 and footer_kind(lines[start - 1]):
        start -= 1
    where = "just above the 📎 line" if end < len(lines) else "at the end"
    for kind in FOOTERS:
        found = [i for i, ln in enumerate(lines) if footer_kind(ln) == kind]
        if found:
            ok = len(found) == 1 and start <= found[0] < end
            check(f"{kind} line is once, {where}", ok, f"{len(found)}x" if len(found) > 1 else "")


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
    ap.add_argument("--mode", default="standard", choices=["standard", "apology", "reply"])
    a = ap.parse_args()
    text = Path(a.response).read_text(encoding="utf-8")
    results = []

    def check(name, ok, detail=""):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}{('  — ' + detail) if detail else ''}")

    if a.mode == "reply":
        check("has 'What they actually meant' section", section(text, "👀") is not None)
        check("has 'Did we call it?' section", bool((section(text, "🎯") or "").strip()))
        check("has 'Your next send' section", section(text, "✍️") is not None)
        check("has 'Text or talk?' line", bool((section(text, "🗣") or "").strip()))
        rs = reply_sends(text)
        check("2-3 next-send options", 2 <= len(rs) <= 3, ", ".join(rs))
        if len(rs) >= 2:
            mo = max_overlap(list(rs.values()))
            check("options are distinct (word overlap < 0.7)", mo < 0.7, f"max overlap {mo:.2f}")
        hits = find_filler("\n".join(rs.values()))
        check("no corporate filler in any option", not hits, ", ".join(hits))
        optional_lines(text, check)
        print(f"\n{sum(results)}/{len(results)} checks passed")
        return 0 if all(results) else 1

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
    optional_lines(text, check)
    print(f"\n{sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
