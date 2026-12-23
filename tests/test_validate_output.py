import pytest

from conftest import FIXTURES, RUNS, SAMPLES

RECORDED = [
    ("roommate.md", ["--draft", SAMPLES / "roommate-dishes.md"], "9/9"),
    ("demo.md", ["--draft", SAMPLES / "roommate-dishes.md"], "9/9"),
    ("slang.md", ["--draft", SAMPLES / "coworker-lunch.md"], "9/9"),
    ("landlord.md", ["--draft", SAMPLES / "landlord-heat.md"], "9/9"),
    ("apology.md", ["--draft", SAMPLES / "apology-birthday.md", "--mode", "apology"], "5/5"),
]


@pytest.mark.parametrize("name,args,count", RECORDED)
def test_recorded_runs_still_pass(run, name, args, count):
    r = run("validate_output.py", RUNS / name, *args)
    assert r.returncode == 0, r.stdout
    assert f"{count} checks passed" in r.stdout


def test_standard_fails_without_sections(run, tmp_path):
    f = tmp_path / "bad.md"
    f.write_text("### 👀 How they'll read it\n\nThey'll be mad.\n", encoding="utf-8")
    r = run("validate_output.py", f)
    assert r.returncode == 1
    assert "FAIL  has pushback section" in r.stdout
    assert "FAIL  3 sends present" in r.stdout


def test_riskiest_line_must_be_verbatim(run, tmp_path):
    text = (RUNS / "roommate.md").read_text(encoding="utf-8").replace(
        "maybe you shouldn't live with people", "maybe you should move out")
    f = tmp_path / "r.md"
    f.write_text(text, encoding="utf-8")
    r = run("validate_output.py", f, "--draft", SAMPLES / "roommate-dishes.md")
    assert r.returncode == 1 and "FAIL  riskiest line is verbatim" in r.stdout


def test_filler_in_send_fails(run, tmp_path):
    text = (RUNS / "roommate.md").read_text(encoding="utf-8").replace(
        "jake can you do your dishes tonight?", "jake, moving forward, can you do your dishes tonight?")
    f = tmp_path / "r.md"
    f.write_text(text, encoding="utf-8")
    r = run("validate_output.py", f)
    assert r.returncode == 1 and "FAIL  no corporate filler in any send" in r.stdout


def test_apology_mode_rejects_ghostwritten_sends(run):
    r = run("validate_output.py", RUNS / "roommate.md", "--mode", "apology")
    assert r.returncode == 1
    assert "FAIL  does not produce 3 ghostwritten sends" in r.stdout


def test_optional_moon_and_clip_lines_allowed(run):
    r = run("validate_output.py", FIXTURES / "standard-with-extras.md", "--draft", SAMPLES / "roommate-dishes.md")
    assert r.returncode == 0, r.stdout
    assert "PASS  🌙 sleep-on-it line is at the top" in r.stdout
    assert "PASS  📎 Saved line is the last line" in r.stdout


def test_misplaced_clip_line_fails(run, tmp_path):
    text = "📎 Saved: .second-thumb/card.md (your reply-ready card)\n\n" + (RUNS / "roommate.md").read_text(encoding="utf-8")
    f = tmp_path / "r.md"
    f.write_text(text, encoding="utf-8")
    r = run("validate_output.py", f)
    assert r.returncode == 1 and "FAIL  📎 Saved line is the last line" in r.stdout


def test_misplaced_moon_line_fails(run, tmp_path):
    text = (RUNS / "roommate.md").read_text(encoding="utf-8") + "\n🌙 This reads hot.\n"
    f = tmp_path / "r.md"
    f.write_text(text, encoding="utf-8")
    r = run("validate_output.py", f)
    assert r.returncode == 1 and "FAIL  🌙 sleep-on-it line is at the top" in r.stdout


def test_reply_mode_pass(run):
    r = run("validate_output.py", FIXTURES / "reply-roommate.md", "--mode", "reply")
    assert r.returncode == 0, r.stdout
    assert "7/7 checks passed" in r.stdout


def test_reply_mode_fail_cases(run):
    r = run("validate_output.py", FIXTURES / "reply-bad.md", "--mode", "reply")
    assert r.returncode == 1
    for msg in ("FAIL  has 'Did we call it?' section", "FAIL  has 'Text or talk?' line",
                "FAIL  options are distinct", "FAIL  no corporate filler in any option"):
        assert msg in r.stdout


def test_reply_mode_needs_two_options(run, tmp_path):
    text = (FIXTURES / "reply-roommate.md").read_text(encoding="utf-8")
    cut = text.split("**Option 2")[0] + "### 🗣️ Text or talk?\n\nKeep texting.\n"
    f = tmp_path / "one.md"
    f.write_text(cut, encoding="utf-8")
    r = run("validate_output.py", f, "--mode", "reply")
    assert r.returncode == 1 and "FAIL  2-3 next-send options" in r.stdout


def test_standard_reply_fails_reply_mode(run):
    r = run("validate_output.py", RUNS / "roommate.md", "--mode", "reply")
    assert r.returncode == 1


def test_unknown_mode_rejected(run):
    r = run("validate_output.py", RUNS / "roommate.md", "--mode", "bogus")
    assert r.returncode == 2


def test_reply_sends_parser():
    from validate_output import reply_sends
    rs = reply_sends((FIXTURES / "reply-roommate.md").read_text(encoding="utf-8"))
    assert list(rs) == ["Option 1: Hold the line", "Option 2: Give him an easy out", "Option 3: Short"]
    assert rs["Option 3: Short"] == "tonight pls"
