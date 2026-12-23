#!/usr/bin/env python3
"""Voice memory (opt-in): learn how the user writes, style only.

Stores counts of style habits in .second-thumb/voice.json in the current
folder. It NEVER stores message text: only counters, emoji, slang from a
small allowlist, and greeting/sign-off words from small allowlists.

Usage:
  python3 scripts/voice.py learn --file SAMPLE     # messages the user wrote, one per line
  python3 scripts/voice.py show                    # also says whether the question was asked
  python3 scripts/voice.py asked                   # record that the one-time question was asked
  python3 scripts/voice.py check --file SENDS      # flags sends that break the profile
  python3 scripts/voice.py forget                  # deletes voice.json
The one-time "Want me to remember how you write?" question is tracked with an
empty marker file, .second-thumb/voice-asked (no answer or text inside), so it
isn't asked again. `learn` sets it too; `forget` keeps it.
Exit codes: 0 ok, 1 check found mismatches, 2 bad input / no profile.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from st_common import WORKDIR, fail, read_input  # noqa: E402
from validate_output import sends as labeled_sends  # noqa: E402

SLANG = ["lol", "tbh", "ngl", "bro", "fr", "lmao", "idk", "rn", "omg", "ty"]
GREETINGS = ["hey", "hi", "hello", "yo", "hiya", "sup", "morning", "heyy", "hii"]
SIGNOFFS = ["thanks", "thank you", "thx", "ty", "cheers", "best", "love", "xo", "lmk"]
EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF\U00002B00-\U00002BFF]"
)
COUNT_KEYS = [
    "messages", "sentences", "words", "letter_starts", "lower_starts",
    "period_end", "no_end", "exclaim", "i_lower", "i_upper", "greeting_msgs", "signoff_msgs",
]


def vpath(workdir):
    return Path(workdir) / "voice.json"


def apath(workdir):
    return Path(workdir) / "voice-asked"


def mark_asked(workdir):
    p = apath(workdir)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("", encoding="utf-8")
    return p


def asked_line(workdir):
    if apath(workdir).exists():
        return "Voice question: already asked (don't ask again)"
    return "Voice question: not asked yet (ask once, one line just above the 📎 line)"


def messages_of(text):
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def sentences_of(msg):
    """Split on . ! ? and on emoji, which texters use as sentence breaks."""
    out = []
    for chunk in EMOJI.split(msg):
        out += re.findall(r"[^.!?]+[.!?]*", chunk)
    return [p.strip() for p in out if re.search(r"[A-Za-z]", p)]


def strip_emoji(s):
    return EMOJI.sub("", s).replace("\ufe0f", "").strip()


def analyze(text):
    """Style counters for a block of messages. Returns no message text."""
    c = {k: 0 for k in COUNT_KEYS}
    emoji, slang, greet, sign = {}, {}, {}, {}
    for msg in messages_of(text):
        c["messages"] += 1
        for e in EMOJI.findall(msg):
            emoji[e] = emoji.get(e, 0) + 1
        low = msg.lower()
        toks = re.findall(r"[a-z']+", low)
        for t in toks:
            if t in SLANG:
                slang[t] = slang.get(t, 0) + 1
        first = toks[0] if toks else ""
        if first in GREETINGS:
            c["greeting_msgs"] += 1
            greet[first] = greet.get(first, 0) + 1
        tail = re.sub(r"[^a-z ]", "", low).strip()
        for s in SIGNOFFS:
            if tail.endswith(" " + s) or tail == s:
                c["signoff_msgs"] += 1
                sign[s] = sign.get(s, 0) + 1
                break
        c["i_lower"] += len(re.findall(r"(?<![A-Za-z'])i(?![A-Za-z])", msg))
        c["i_upper"] += len(re.findall(r"(?<![A-Za-z'])I(?![A-Za-z])", msg))
        for sent in sentences_of(msg):
            plain = strip_emoji(sent)
            c["sentences"] += 1
            c["words"] += len(re.findall(r"[A-Za-z0-9']+", plain))
            first_letter = re.search(r"[A-Za-z]", plain)
            if first_letter:
                c["letter_starts"] += 1
                if first_letter.group(0).islower():
                    c["lower_starts"] += 1
            if plain.endswith("!") or "!" in plain:
                c["exclaim"] += 1
            if plain.endswith("."):
                c["period_end"] += 1
            elif not plain.endswith(("!", "?")):
                c["no_end"] += 1
    return {"counts": c, "emoji": emoji, "slang": slang, "greetings": greet, "signoffs": sign}


def empty_profile():
    return {"version": 1, "samples": 0, "counts": {k: 0 for k in COUNT_KEYS},
            "emoji": {}, "slang": {}, "greetings": {}, "signoffs": {}}


def merge(profile, a):
    profile["samples"] += 1
    for k in COUNT_KEYS:
        profile["counts"][k] = profile["counts"].get(k, 0) + a["counts"][k]
    for key in ("emoji", "slang", "greetings", "signoffs"):
        for item, n in a[key].items():
            profile[key][item] = profile[key].get(item, 0) + n
    return profile


def load(workdir, required=True):
    p = vpath(workdir)
    if not p.is_file():
        if required:
            fail("no voice profile saved (run: voice.py learn --file SAMPLE)")
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        fail(f"voice profile is unreadable: {p} (run: voice.py forget)")


def traits(profile):
    c = profile["counts"]
    s = max(1, c["sentences"])
    ls = max(1, c["letter_starts"])
    m = max(1, c["messages"])
    return {
        "lower_ratio": c["lower_starts"] / ls,
        "i_lower": c["i_lower"] > c["i_upper"],
        "period_ratio": c["period_end"] / s,
        "no_end_ratio": c["no_end"] / s,
        "avg_words": c["words"] / s,
        "exclaim_ratio": c["exclaim"] / s,
        "greeting_ratio": c["greeting_msgs"] / m,
        "signoff_ratio": c["signoff_msgs"] / m,
        "sentences": c["sentences"],
    }


def _top(d, n=5):
    return ", ".join(k for k, _ in sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))[:n])


def describe(profile):
    t = traits(profile)
    c = profile["counts"]
    lines = [f"Voice profile (style only, from {profile['samples']} sample(s), {c['messages']} messages):"]
    case = ("mostly lowercase" if t["lower_ratio"] >= 0.8 else
            "mostly capitalized" if t["lower_ratio"] <= 0.2 else "mixed")
    lines.append(f"- casing: {case} ({t['lower_ratio']:.0%} of sentences start lowercase)")
    if c["i_lower"] or c["i_upper"]:
        lines.append(f"- writes 'i' as: {'i' if t['i_lower'] else 'I'}")
    end = ("usually no end punctuation" if t["no_end_ratio"] >= 0.6 else
           "usually ends with a period" if t["period_ratio"] >= 0.6 else "mixed endings")
    lines.append(f"- endings: {end} ({t['period_ratio']:.0%} period, {t['no_end_ratio']:.0%} none)")
    lines.append(f"- sentence length: about {t['avg_words']:.0f} words")
    lines.append(f"- exclamation marks: {t['exclaim_ratio']:.0%} of sentences")
    lines.append(f"- emoji: {_top(profile['emoji']) or 'none'}")
    lines.append(f"- slang: {_top(profile['slang']) or 'none'}")
    lines.append(f"- greeting: {_top(profile['greetings']) + ' (' + format(t['greeting_ratio'], '.0%') + ')' if profile['greetings'] else 'usually none'}")
    lines.append(f"- sign-off: {_top(profile['signoffs']) if profile['signoffs'] else 'usually none'}")
    if t["sentences"] < 5:
        lines.append("- note: thin profile (under 5 sentences); learn from a few more messages")
    return "\n".join(lines)


def split_sends(text):
    lab = labeled_sends(text)
    if lab:
        items = list(lab.items())
    else:
        blocks = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
        items = [(f"Send {i}", b) for i, b in enumerate(blocks, 1)]
    out = []
    for name, body in items:
        body = "\n".join(re.sub(r"^\s*>\s?", "", ln) for ln in body.splitlines()).strip()
        if body:
            out.append((name, body))
    return out


def check_send(body, profile):
    """List of human-readable mismatches between one send and the profile."""
    t = traits(profile)
    a = analyze(body)
    c = a["counts"]
    flags = []
    if c["letter_starts"]:
        lower = c["lower_starts"] / c["letter_starts"]
        if t["lower_ratio"] >= 0.8 and lower < 0.5:
            flags.append("starts sentences with capitals; you usually write lowercase")
        elif t["lower_ratio"] <= 0.2 and lower > 0.5:
            flags.append("starts sentences lowercase; you usually capitalize")
    if t["i_lower"] and c["i_upper"] > 0 and (profile["counts"]["i_lower"] >= 2):
        flags.append("uses capital 'I'; you write 'i'")
    for e in a["emoji"]:
        if e not in profile["emoji"]:
            flags.append(f"uses {e}, which you never use")
    for s in a["slang"]:
        if s not in profile["slang"]:
            flags.append(f"uses '{s}', which you don't say")
    if c["exclaim"] and t["exclaim_ratio"] < 0.05:
        flags.append("uses '!' and you almost never do")
    if c["sentences"]:
        if t["no_end_ratio"] >= 0.7 and c["period_end"] / c["sentences"] > 0.5:
            flags.append("ends sentences with periods; you usually don't")
        avg = c["words"] / c["sentences"]
        if t["avg_words"] and avg > max(2 * t["avg_words"], t["avg_words"] + 8):
            flags.append(f"sentences run long (~{avg:.0f} words vs your ~{t['avg_words']:.0f})")
    if c["greeting_msgs"] and t["greeting_ratio"] < 0.1 and profile["counts"]["messages"] >= 5:
        flags.append("opens with a greeting; you usually don't")
    return flags


def cmd_learn(a):
    text = read_input(a.file, a.text, "sample")
    result = analyze(text)
    if result["counts"]["sentences"] == 0:
        fail("sample has no sentences to learn from")
    profile = load(a.workdir, required=False) or empty_profile()
    merge(profile, result)
    p = vpath(a.workdir)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mark_asked(a.workdir)
    print(describe(profile))
    print(f"Saved (style only, no message text): {p}")
    return 0


def cmd_show(a):
    profile = load(a.workdir, required=False)
    if profile is None:
        print("No voice profile saved.")
    else:
        print(describe(profile))
    print(asked_line(a.workdir))
    return 0


def cmd_asked(a):
    p = mark_asked(a.workdir)
    print(f"Recorded that the voice question was asked ({p}); it won't be asked again.")
    return 0


def cmd_forget(a):
    p = vpath(a.workdir)
    if p.is_file():
        p.unlink()
        print(f"Forgot your voice profile (deleted {p}).")
    else:
        print("Nothing to forget: no voice profile saved.")
    return 0


def cmd_check(a):
    profile = load(a.workdir)
    text = read_input(a.file, a.text, "sends")
    items = split_sends(text)
    if not items:
        fail("no sends found to check")
    bad = 0
    for name, body in items:
        flags = check_send(body, profile)
        if flags:
            bad += 1
            print(f"{name}: OFF-VOICE")
            for f in flags:
                print(f"  - {f}")
        else:
            print(f"{name}: sounds like you")
    print(f"\n{len(items) - bad}/{len(items)} sends match your voice")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Opt-in voice memory for Second Thumb (style only, stored locally).")
    ap.add_argument("--workdir", default=WORKDIR, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("learn", help="learn style from messages the user wrote")
    p.add_argument("--file")
    p.add_argument("--text")
    p.set_defaults(fn=cmd_learn)
    p = sub.add_parser("show", help="show the saved style profile")
    p.set_defaults(fn=cmd_show)
    p = sub.add_parser("asked", help="record that the one-time voice question was asked")
    p.set_defaults(fn=cmd_asked)
    p = sub.add_parser("forget", help="delete the saved profile")
    p.set_defaults(fn=cmd_forget)
    p = sub.add_parser("check", help="flag sends that don't match the profile")
    p.add_argument("--file")
    p.add_argument("--text")
    p.set_defaults(fn=cmd_check)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
