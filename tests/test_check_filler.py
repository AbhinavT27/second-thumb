from conftest import RUNS
from check_filler import find_filler, load_phrases


def test_phrase_list_loads():
    phrases = load_phrases()
    assert len(phrases) == 45
    assert "circle back" in phrases


def test_finds_filler_case_insensitive():
    hits = find_filler("I Hope This Message Finds You Well. Moving forward, kindly do your dishes.")
    assert {"I hope this message finds you well", "moving forward", "kindly"} <= set(hits)


def test_curly_apostrophe_and_whitespace_normalized():
    assert "I hope you're doing well" in find_filler("I hope you’re   doing\nwell")


def test_clean_text_passes():
    assert find_filler("jake the dishes have been there since sunday. can you do them tonight") == []


def test_word_boundaries_avoid_partial_matches():
    # "kindly" must not match inside "unkindly"
    assert "kindly" not in find_filler("he said it unkindly")


def test_cli_exit_codes(run):
    bad = run("check_filler.py", "just circling back to touch base")
    assert bad.returncode == 1 and "FILLER: touch base" in bad.stdout
    ok = run("check_filler.py", "can you do them tonight")
    assert ok.returncode == 0 and "clean" in ok.stdout


def test_cli_empty_input(run):
    r = run("check_filler.py", " ")
    assert r.returncode == 0 and "nothing to check" in r.stdout


def test_recorded_rewrites_are_clean():
    from validate_output import sends
    for name in ("roommate", "demo", "slang", "landlord"):
        s = sends((RUNS / f"{name}.md").read_text(encoding="utf-8"))
        assert len(s) == 3
        assert find_filler("\n".join(s.values())) == [], name
