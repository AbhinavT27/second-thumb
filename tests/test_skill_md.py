import re

from conftest import ROOT


def frontmatter():
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md needs YAML frontmatter"
    fields = dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)
    return text, fields


def test_name_and_trigger_description():
    _, fm = frontmatter()
    assert fm["name"] == "second-thumb"
    d = fm["description"]
    assert len(d) < 600
    assert "Use when" in d
    for phrase in ("check this text before I send it", "how will this sound", "is this too harsh",
                   "landlord", "roommate", "boss", "second thumb"):
        assert phrase in d, phrase


def test_body_mentions_new_modes_and_lines():
    text, _ = frontmatter()
    for needle in ("heat_check.py", "thread.py", "voice.py", "save_card.py",
                   "📎 Saved: .second-thumb/card.md (your reply-ready card)",
                   "🌙 This reads hot and it's late. Want to sleep on it and send in the morning?",
                   "I only keep style, not your messages.", "🎯 Did we call it?"):
        assert needle in text, needle
    assert len(text.splitlines()) < 350


def test_help_for_every_script(run):
    for s in ("heat_check.py", "thread.py", "voice.py", "save_card.py", "validate_output.py"):
        r = run(s, "--help")
        assert r.returncode == 0 and "usage" in r.stdout.lower(), s


def test_live_test_fixes_documented():
    text, _ = frontmatter()
    # 1 + 2: card gets the same --now, plus recipient and stakes
    assert "save_card.py .second-thumb/last-reply.md --draft .second-thumb/draft.txt --recipient" in text
    assert "--stakes" in text and "same `--now`" in text
    # 5a: voice question placement and once-only
    assert "voice.py asked" in text and "just above the 📎 line" in text and "once, ever" in text
    # 5b: thread notice placement in reply mode
    assert "or at the very end of your reply if there's no 📎 line" in text
    # 5c: optional self-check with the right modes
    for mode in ("--mode standard", "--mode apology", "--mode reply"):
        assert mode in text, mode
    assert "validate_output.py .second-thumb/last-reply.md" in text
    # 5d: talk in person when escalating, not just because of a lease
    assert "escalating" in text and '"ok mom"' in text and "third heated message" in text
    assert "isn't a reason to stop texting" in text
    # 5e: thread starts in standard mode; the sent version is logged
    assert "Start the thread now" in text and "thread.py sent" in text
