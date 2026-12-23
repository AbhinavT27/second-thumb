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
