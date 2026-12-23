import json

from conftest import SAMPLES
from heat_check import LINE_HOT, LINE_LATE, heat, top_line

HOT = "WHY would you EVER do this??? you ALWAYS do this. per my last message, fix it or else!!! this is fucking ridiculous"


def test_calm_draft_is_send():
    r = heat("hey, could you grab your dishes tonight? thanks")
    assert r["score"] <= 2 and r["verdict"] == "send"
    assert top_line(r) == ""


def test_hot_draft_is_sleep_on_it():
    r = heat(HOT)
    names = {s for s, _, _ in r["signals"]}
    assert r["score"] >= 6 and r["verdict"] == "sleep on it"
    assert {"ALL CAPS", "repeated !!! or ???", "profanity", "always/never",
            "passive-aggressive", "ultimatum"} <= names
    assert top_line(r) == LINE_HOT


def test_score_is_capped_at_10():
    r = heat(HOT + " " + HOT, now=(23, 0))
    assert r["score"] == 10


def test_late_night_only_with_now():
    draft = (SAMPLES / "roommate-dishes.md").read_text(encoding="utf-8").split("**Draft:**")[1]
    no_time = heat(draft)
    late = heat(draft, now=(23, 40))
    day = heat(draft, now=(14, 0))
    assert late["score"] == no_time["score"] + 2 == day["score"] + 2
    assert late["verdict"] == "sleep on it" and late["late"]
    assert top_line(late) == LINE_LATE


def test_late_window_edges():
    d = "you never do your dishes"
    assert heat(d, now=(22, 0))["late"] and heat(d, now=(5, 59))["late"]
    assert not heat(d, now=(6, 0))["late"] and not heat(d, now=(21, 59))["late"]


def test_passive_aggressive_k():
    r = heat("k.")
    assert any(s == "passive-aggressive" for s, _, _ in r["signals"])


def test_deterministic():
    assert heat(HOT, now=(1, 0)) == heat(HOT, now=(1, 0))


def test_cli_text_and_json(run):
    r = run("heat_check.py", "--text", HOT, "--now", "23:15", "--json")
    assert r.returncode == 0
    data = json.loads(r.stdout)
    assert data["verdict"] == "sleep on it" and data["top_line"] == LINE_LATE


def test_cli_sample_file(run):
    r = run("heat_check.py", SAMPLES / "landlord-heat.md")
    assert r.returncode == 0
    assert "Verdict: send" in r.stdout
    assert "late night not counted" in r.stdout


def test_cli_bad_inputs(run, tmp_path):
    assert run("heat_check.py", "--text", "hi", "--now", "25:00").returncode == 2
    assert run("heat_check.py", "--text", "hi", "--now", "9pm").returncode == 2
    assert run("heat_check.py", tmp_path / "missing.txt").returncode == 2
    empty = tmp_path / "e.txt"
    empty.write_text("   \n", encoding="utf-8")
    r = run("heat_check.py", empty)
    assert r.returncode == 2 and r.stderr.startswith("error:")
    assert run("heat_check.py").returncode == 2
