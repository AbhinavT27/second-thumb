import json

from conftest import RUNS
from voice import analyze, check_send, empty_profile, merge

LOWER = """bro u took my lunch again 💀
lol idk who keeps doing it
tbh im kinda over it
hey can u grab milk on the way back
ngl that movie was mid 💀
i think we should go at 8 lol
"""
CAPS = """Hi Sam. Thanks for the notes on the draft.
I will send the revised version on Friday.
Could you confirm the meeting time? Thanks.
"""


def profile_of(text):
    return merge(empty_profile(), analyze(text))


def test_learn_extracts_traits_without_text(run, tmp_path):
    sample = tmp_path / "s.txt"
    sample.write_text(LOWER, encoding="utf-8")
    r = run("voice.py", "learn", "--file", sample, cwd=tmp_path)
    assert r.returncode == 0 and "mostly lowercase" in r.stdout
    saved = (tmp_path / ".second-thumb" / "voice.json").read_text(encoding="utf-8")
    data = json.loads(saved)
    assert data["emoji"] == {"💀": 2}
    assert set(data["slang"]) == {"bro", "lol", "idk", "tbh", "ngl"}
    assert data["greetings"] == {"hey": 1}
    # never stores message text: no non-allowlisted words from the sample
    for word in ("lunch", "milk", "movie", "kinda", "keeps", "doing", "mid"):
        assert word not in saved


def test_learn_merges(run, tmp_path):
    s = tmp_path / "s.txt"
    s.write_text(LOWER, encoding="utf-8")
    run("voice.py", "learn", "--file", s, cwd=tmp_path)
    run("voice.py", "learn", "--text", "lol ok 😭", cwd=tmp_path)
    data = json.loads((tmp_path / ".second-thumb" / "voice.json").read_text(encoding="utf-8"))
    assert data["samples"] == 2 and data["slang"]["lol"] == 3 and "😭" in data["emoji"]
    assert data["counts"]["messages"] == 7


def test_show_and_forget(run, tmp_path):
    assert "No voice profile saved." in run("voice.py", "show", cwd=tmp_path).stdout
    run("voice.py", "learn", "--text", CAPS, cwd=tmp_path)
    shown = run("voice.py", "show", cwd=tmp_path).stdout
    assert "mostly capitalized" in shown and "usually ends with a period" in shown
    r = run("voice.py", "forget", cwd=tmp_path)
    assert r.returncode == 0 and "Forgot" in r.stdout
    assert not (tmp_path / ".second-thumb" / "voice.json").exists()
    assert "Nothing to forget" in run("voice.py", "forget", cwd=tmp_path).stdout


def test_check_flags_capitals_and_foreign_emoji():
    p = profile_of(LOWER)
    flags = check_send("Hey Jake. Can you do the dishes tonight? 🙏", p)
    assert any("capitals" in f for f in flags)
    assert any("🙏" in f for f in flags)
    assert check_send("bro can u do the dishes tonight lol 💀", p) == []


def test_check_flags_fake_slang_and_exclaims():
    p = profile_of(CAPS)
    flags = check_send("Ngl, I need the file by Friday!", p)
    assert any("'ngl'" in f for f in flags)
    assert any("'!'" in f for f in flags)


def test_check_flags_lowercase_for_capitalizer():
    flags = check_send("can you send it friday.", profile_of(CAPS))
    assert any("lowercase" in f for f in flags)


def test_check_cli_on_recorded_run(run, tmp_path):
    run("voice.py", "learn", "--text", LOWER, cwd=tmp_path)
    r = run("voice.py", "check", "--file", RUNS / "landlord.md", cwd=tmp_path)
    assert r.returncode == 1 and "Firm: OFF-VOICE" in r.stdout
    r = run("voice.py", "check", "--file", RUNS / "slang.md", cwd=tmp_path)
    assert "Short: sounds like you" in r.stdout


def test_check_plain_blocks(run, tmp_path):
    run("voice.py", "learn", "--text", LOWER, cwd=tmp_path)
    f = tmp_path / "sends.txt"
    f.write_text("bro do ur dishes lol\n\nyo dishes tonight pls\n", encoding="utf-8")
    r = run("voice.py", "check", "--file", f, cwd=tmp_path)
    assert r.returncode == 0 and "2/2 sends match your voice" in r.stdout


def test_bad_inputs(run, tmp_path):
    assert run("voice.py", "check", "--text", "hi", cwd=tmp_path).returncode == 2  # no profile
    assert run("voice.py", "learn", cwd=tmp_path).returncode == 2
    assert run("voice.py", "learn", "--text", "💀💀", cwd=tmp_path).returncode == 2  # no sentences
    assert run("voice.py", "learn", "--file", tmp_path / "nope", cwd=tmp_path).returncode == 2
    assert not (tmp_path / ".second-thumb" / "voice.json").exists()


# The one-time voice question is tracked so it isn't asked on every check
def test_voice_question_asked_once(run, tmp_path):
    first = run("voice.py", "show", cwd=tmp_path).stdout
    assert "Voice question: not asked yet" in first
    r = run("voice.py", "asked", cwd=tmp_path)
    assert r.returncode == 0 and "won't be asked again" in r.stdout
    marker = tmp_path / ".second-thumb" / "voice-asked"
    assert marker.is_file() and marker.read_text(encoding="utf-8") == ""  # no answer or text stored
    again = run("voice.py", "show", cwd=tmp_path).stdout
    assert "Voice question: already asked (don't ask again)" in again
    assert "No voice profile saved." in again
    # asking twice is harmless
    assert run("voice.py", "asked", cwd=tmp_path).returncode == 0


def test_learn_sets_marker_and_forget_keeps_it(run, tmp_path):
    run("voice.py", "learn", "--text", CAPS, cwd=tmp_path)
    assert "already asked" in run("voice.py", "show", cwd=tmp_path).stdout
    run("voice.py", "forget", cwd=tmp_path)
    shown = run("voice.py", "show", cwd=tmp_path).stdout
    assert "No voice profile saved." in shown and "already asked" in shown
