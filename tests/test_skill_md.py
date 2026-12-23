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
