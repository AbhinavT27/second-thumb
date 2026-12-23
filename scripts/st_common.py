#!/usr/bin/env python3
"""Shared helpers for Second Thumb scripts (standard library only).

Everything the skill saves lives in a hidden working folder, `.second-thumb/`,
inside the folder you run the scripts from. Nothing is sent anywhere.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_output import section, sends  # noqa: E402

WORKDIR = ".second-thumb"

STOPWORDS = set(
    """a an the and or but so if to of in on at for with from by is are was were be been
    it its it's this that these those i i'm im me my mine you your you're u ur we our they
    them their he she him her his just like do does did not no yes ok okay can could would
    will what when where who why how all any some as up out about then than there here
    have has had get got gonna wanna am pm""".split()
)


def fail(msg):
    """One-line error to stderr, exit code 2 (bad input)."""
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def read_input(file=None, text=None, what="input"):
    """Return text from --file or --text; exit 2 if missing or empty."""
    if file is not None and text is not None:
        fail(f"give {what} with --file or --text, not both")
    if file is not None:
        p = Path(file)
        if not p.is_file():
            fail(f"file not found: {file}")
        out = p.read_text(encoding="utf-8")
    elif text is not None:
        out = text
    else:
        fail(f"no {what}: pass --file FILE or --text \"...\"")
    if not out.strip():
        fail(f"{what} is empty")
    return out


def parse_draft(raw):
    """Split a draft file into recipient, stakes and the draft itself.

    Works on the samples/ format (**Recipient:** / **Stakes:** / **Draft:**)
    and on a plain text file that holds only the draft.
    """
    info = {"recipient": "", "stakes": "", "draft": raw.strip()}
    for key in ("recipient", "stakes"):
        m = re.search(rf"^\*\*{key}:\*\*\s*(.+)$", raw, re.I | re.M)
        if m:
            info[key] = m.group(1).strip()
    if "**Draft:**" in raw:
        info["draft"] = raw.split("**Draft:**", 1)[1].strip()
    return info


def words(s):
    return re.findall(r"[a-z0-9']+", s.lower().replace("’", "'"))


def content_words(s):
    return {w.strip("'") for w in words(s) if w not in STOPWORDS and len(w.strip("'")) > 1}


def overlap(a, b):
    """Word overlap (Jaccard on content words), 0.0 to 1.0."""
    A, B = content_words(a), content_words(b)
    if not A or not B:
        return 0.0
    return len(A & B) / len(A | B)


def slugify(s, fallback="thread"):
    slug = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return slug[:40].strip("-") or fallback


def _clean(s):
    s = s.strip()
    s = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", s)  # list markers
    s = re.sub(r"^\s*>\s?", "", s)  # blockquote
    s = s.strip()
    s = s.strip("*").strip()
    if len(s) >= 2 and s[0] in "\"“" and s[-1] in "\"”":
        s = s[1:-1].strip()
    return s


def _label_value(body, label):
    m = re.search(rf"{label}\**\s*:\s*\**\s*(.*)$", body, re.I | re.M)
    if not m:
        return ""
    return _clean(m.group(1).replace("**", ""))


HOLD = re.compile(r"\**\s*hold your ground with\s*:?\s*\**\s*:?", re.I)


def parse_pushback(body):
    """Parse the 🥊 section into [{'them': ..., 'hold': ...}, ...].

    Handles numbered or plain items, bold or plain "Hold your ground with:",
    and the hold line on its own line or after the reply on the same line.
    """
    items, pending = [], []
    for line in (body or "").splitlines():
        if not line.strip():
            continue
        m = HOLD.search(line)
        if m:
            before = line[: m.start()]
            after = _clean(line[m.end():])
            if before.strip(" -—–*"):
                pending.append(_clean(before.strip().rstrip("—–-").strip()))
            them = " ".join(p for p in pending if p).strip()
            if them:
                items.append({"them": them, "hold": after})
            pending = []
        else:
            cleaned = _clean(line)
            if cleaned:
                pending.append(cleaned)
    return items


def parse_reply(text):
    """Pull the parts of a standard-mode Second Thumb reply into a dict."""
    read = section(text, "👀") or ""
    out = {"riskiest": "", "why": "", "screenshot": "", "pushback": [], "sends": {}, "detail": ""}
    m = re.search(r"riskiest line.*?^\s*>\s*(.+?)\s*$", read, re.I | re.M | re.S)
    if not m:
        m = re.search(r"^\s*>\s*(.+?)\s*$", read, re.M)
    if m:
        out["riskiest"] = _clean(m.group(1))
    out["why"] = _label_value(read, r"\bwhy")
    out["screenshot"] = _label_value(read, r"screenshot risk")
    out["pushback"] = parse_pushback(section(text, "🥊"))
    raw_sends = sends(text)
    for k, v in raw_sends.items():
        lines = [re.sub(r"^\s*>\s?", "", ln) for ln in v.splitlines()]
        out["sends"][k] = "\n".join(lines).strip()
    auth = section(text, "✅") or ""
    d = re.search(r"\*\*[\"“]?([^*\n]+?)[\"”]?\*\*", auth) or re.search(r"[\"“]([^\"”\n]{2,80})[\"”]", auth)
    if d:
        out["detail"] = d.group(1).strip().strip("\"“”.")
    return out
