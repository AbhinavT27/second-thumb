import json

import pytest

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


# Live test (Dec 23): roommate draft at 23:48
LIVE = ("jake its been 4 days. the sink smells. if you cant clean up after yourself "
        "maybe you shouldnt live with people. do them TONIGHT.")


def test_live_draft_late_is_sleep_on_it():
    r = heat(LIVE, now=(23, 48))
    assert r["verdict"] == "sleep on it" and r["late"]
    assert any(s == "personal attack" for s, _, _ in r["signals"])
    assert top_line(r) == LINE_LATE


def test_live_draft_without_time_is_not_sleep_on_it():
    r = heat(LIVE)
    assert r["verdict"] != "sleep on it" and not r["late"]
    assert 0 <= r["score"] <= 10


def test_live_draft_daytime_is_not_sleep_on_it():
    assert heat(LIVE, now=(14, 0))["verdict"] != "sleep on it"



@pytest.mark.parametrize("attack", [
    "maybe you shouldnt live with people", "maybe you shouldn't live with people",
    "whats wrong with you", "what's wrong with you", "what’s wrong with you",
    "grow up", "you're so lazy", "youre so lazy", "you never take the trash out",
])
def test_personal_attacks_add_heat(attack):
    base = heat("can you take the trash out tonight")
    r = heat("can you take the trash out tonight. " + attack)
    assert any(s == "personal attack" for s, _, _ in r["signals"]), attack
    assert r["score"] > base["score"]


def test_no_attack_on_plain_you():
    r = heat("you said you'd do it tomorrow, can you never mind the pans and just do the cups")
    assert not any(s == "personal attack" for s, _, _ in r["signals"])


def test_late_rule_needs_five():
    # late + score under 5 stays below sleep on it
    r = heat("hey can you grab the pans when you're up", now=(23, 30))
    assert r["late"] and r["score"] < 5 and r["verdict"] != "sleep on it"


def test_late_rule_at_exactly_five():
    # 3 points of heat + 2 for late night = 5 -> sleep on it
    d = "the sink is full again. you never do them"
    assert heat(d)["score"] == 3 and heat(d)["verdict"] == "read it once more"
    r = heat(d, now=(0, 30))
    assert r["score"] == 5 and r["verdict"] == "sleep on it"


def test_cli_live_draft(run):
    late = run("heat_check.py", "--text", LIVE, "--now", "23:48")
    assert "Verdict: sleep on it" in late.stdout and "personal attack" in late.stdout
    day = run("heat_check.py", "--text", LIVE)
    assert "Verdict: sleep on it" not in day.stdout
