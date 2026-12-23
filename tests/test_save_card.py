import pytest

from conftest import FIXTURES, RUNS, SAMPLES


@pytest.mark.parametrize("name", ["roommate.md", "demo.md", "landlord.md", "slang.md"])
def test_card_from_recorded_runs(run, tmp_path, name):
    r = run("save_card.py", RUNS / name, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip().splitlines()[-1] == "Export: .second-thumb/card.md"
    card = (tmp_path / ".second-thumb" / "card.md").read_text(encoding="utf-8")
    assert card.count("**If they say:**") == 3 and card.count("**You say:**") == 3
    for label in ("### Firm", "### Kind", "### Short"):
        assert label in card
    assert "- [ ] Read it out loud once" in card
    assert "- [ ] Wait until you're calm" in card
    assert "## ⚠️ Riskiest line in your draft" in card


def test_roommate_card_contents(run, tmp_path):
    r = run("save_card.py", RUNS / "roommate.md", "--draft", SAMPLES / "roommate-dishes.md", cwd=tmp_path)
    assert r.returncode == 0
    card = (tmp_path / ".second-thumb" / "card.md").read_text(encoding="utf-8")
    assert "> if you can't clean up after yourself maybe you shouldn't live with people." in card
    assert '**If they say:** "ok mom"' in card
    assert '**You say:** "not trying to be. just want the sink clear tonight."' in card
    assert "**To:** roommate (Jake)" in card
    assert "**Heat check on your draft:**" in card
    assert '- [ ] Keep the one true detail: "since sunday"' in card
    assert "**Screenshot risk:** the same line." in card


def test_works_with_optional_lines(run, tmp_path):
    r = run("save_card.py", FIXTURES / "standard-with-extras.md", cwd=tmp_path)
    assert r.returncode == 0
    card = (tmp_path / ".second-thumb" / "card.md").read_text(encoding="utf-8")
    assert "📎" not in card and "🌙" not in card


def test_custom_out(run, tmp_path):
    r = run("save_card.py", RUNS / "demo.md", "--out", "cards/jake.md", cwd=tmp_path)
    assert r.returncode == 0 and r.stdout.strip().endswith("Export: cards/jake.md")
    assert (tmp_path / "cards" / "jake.md").is_file()


def test_rejects_non_standard_replies(run, tmp_path):
    for name in ("apology.md", "empty.md", "adversarial.md"):
        r = run("save_card.py", RUNS / name, cwd=tmp_path)
        assert r.returncode == 2 and r.stderr.startswith("error:"), name
    assert not (tmp_path / ".second-thumb" / "card.md").exists()


def test_missing_file(run, tmp_path):
    assert run("save_card.py", tmp_path / "nope.md", cwd=tmp_path).returncode == 2
    assert run("save_card.py", RUNS / "demo.md", "--draft", tmp_path / "nope.md", cwd=tmp_path).returncode == 2


# Live test (Dec 23): plain-text draft at 23:48
LIVE = ("jake its been 4 days. the sink smells. if you cant clean up after yourself "
        "maybe you shouldnt live with people. do them TONIGHT.")


def _live_draft(tmp_path):
    d = tmp_path / ".second-thumb" / "draft.txt"
    d.parent.mkdir(parents=True, exist_ok=True)
    d.write_text(LIVE + "\n", encoding="utf-8")
    return d


def test_now_matches_live_heat_check(run, tmp_path):
    d = _live_draft(tmp_path)
    live = run("heat_check.py", d, "--now", "23:48", cwd=tmp_path).stdout
    score = live.split("Heat: ", 1)[1].split("/10", 1)[0]
    r = run("save_card.py", RUNS / "roommate.md", "--draft", d, "--now", "23:48", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    card = (tmp_path / ".second-thumb" / "card.md").read_text(encoding="utf-8")
    assert f"**Heat check on your draft:** {score}/10 (sleep on it, late night)" in card


def test_no_now_matches_heat_check_without_time(run, tmp_path):
    d = _live_draft(tmp_path)
    live = run("heat_check.py", d, cwd=tmp_path).stdout
    score = live.split("Heat: ", 1)[1].split("/10", 1)[0]
    run("save_card.py", RUNS / "roommate.md", "--draft", d, cwd=tmp_path)
    card = (tmp_path / ".second-thumb" / "card.md").read_text(encoding="utf-8")
    assert f"**Heat check on your draft:** {score}/10 (read it once more)" in card


def test_recipient_and_stakes_for_plain_draft(run, tmp_path):
    d = _live_draft(tmp_path)
    r = run("save_card.py", RUNS / "roommate.md", "--draft", d, "--recipient", "roommate (Jake)",
            "--stakes", "lives with him till June, wants the dishes done", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    card = (tmp_path / ".second-thumb" / "card.md").read_text(encoding="utf-8")
    assert "**To:** roommate (Jake)" in card
    assert "**What you want:** lives with him till June, wants the dishes done" in card


def test_plain_draft_without_options_has_no_to_line(run, tmp_path):
    d = _live_draft(tmp_path)
    run("save_card.py", RUNS / "roommate.md", "--draft", d, cwd=tmp_path)
    card = (tmp_path / ".second-thumb" / "card.md").read_text(encoding="utf-8")
    assert "**To:**" not in card and "**Heat check on your draft:**" in card


def test_recipient_option_wins_over_sample_header(run, tmp_path):
    run("save_card.py", RUNS / "roommate.md", "--draft", SAMPLES / "roommate-dishes.md",
        "--recipient", "Jake", cwd=tmp_path)
    card = (tmp_path / ".second-thumb" / "card.md").read_text(encoding="utf-8")
    assert "**To:** Jake  " in card and "**To:** roommate (Jake)" not in card


def test_recipient_without_draft(run, tmp_path):
    r = run("save_card.py", RUNS / "roommate.md", "--recipient", "roommate (Jake)", cwd=tmp_path)
    assert r.returncode == 0
    card = (tmp_path / ".second-thumb" / "card.md").read_text(encoding="utf-8")
    assert "**To:** roommate (Jake)" in card and "Heat check" not in card


def test_bad_now_and_empty_options(run, tmp_path):
    d = _live_draft(tmp_path)
    for args in (["--draft", d, "--now", "11:48pm"], ["--now", "23:48"],
                 ["--draft", d, "--recipient", "  "], ["--draft", d, "--stakes", ""]):
        r = run("save_card.py", RUNS / "roommate.md", *args, cwd=tmp_path)
        assert r.returncode == 2 and r.stderr.startswith("error:"), args
