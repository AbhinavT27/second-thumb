import json

from conftest import RUNS, SAMPLES
from thread import closest, verdict


def start(run, cwd, *extra):
    return run("thread.py", "start", "--stakes", "lease till june",
               "--draft", SAMPLES / "roommate-dishes.md", *extra, cwd=cwd)


def test_full_flow(run, tmp_path):
    r = start(run, tmp_path)
    assert r.returncode == 0 and "Started thread: roommate-jake" in r.stdout
    path = tmp_path / ".second-thumb" / "threads" / "roommate-jake.json"
    assert path.is_file()

    r = run("thread.py", "predict", "--file", RUNS / "roommate.md", cwd=tmp_path)
    assert r.returncode == 0 and "Stored 3 predicted" in r.stdout

    r = run("thread.py", "add", "--from", "me", "--text", "jake can you do your dishes tonight?", cwd=tmp_path)
    assert r.returncode == 0 and "Closest prediction" not in r.stdout

    r = run("thread.py", "add", "--from", "them", "--text", "bro chill it's only been 3 days", cwd=tmp_path)
    assert r.returncode == 0
    assert 'Closest prediction: "bro chill it\'s been like 3 days"' in r.stdout
    assert "Prepared answer:" in r.stdout and "Verdict: called it" in r.stdout

    data = json.loads(path.read_text(encoding="utf-8"))
    assert [m["from"] for m in data["messages"]] == ["me", "me", "them"]
    assert data["recipient"] == "roommate (Jake)"

    show = run("thread.py", "show", cwd=tmp_path)
    assert "Replies from them so far: 1" in show.stdout and "3. them:" in show.stdout

    assert "roommate-jake" in run("thread.py", "list", cwd=tmp_path).stdout
    r = run("thread.py", "delete", cwd=tmp_path)
    assert r.returncode == 0 and not path.exists()


def test_list_empty(run, tmp_path):
    r = run("thread.py", "list", cwd=tmp_path)
    assert r.returncode == 0 and "No threads yet." in r.stdout


def test_duplicate_start_rejected_name_allows_second(run, tmp_path):
    assert start(run, tmp_path).returncode == 0
    dup = start(run, tmp_path)
    assert dup.returncode == 2 and "already exists" in dup.stderr
    assert start(run, tmp_path, "--name", "Jake round 2").returncode == 0
    # two threads: --thread now required
    r = run("thread.py", "show", cwd=tmp_path)
    assert r.returncode == 2 and "--thread" in r.stderr
    r = run("thread.py", "show", "--thread", "jake-round-2", cwd=tmp_path)
    assert r.returncode == 0


def test_missed_prediction(run, tmp_path):
    start(run, tmp_path)
    run("thread.py", "predict", "--file", RUNS / "roommate.md", cwd=tmp_path)
    r = run("thread.py", "match", "--text", "my landlord is visiting saturday", cwd=tmp_path)
    assert r.returncode == 0 and "didn't see this one coming" in r.stdout


def test_match_without_predictions(run, tmp_path):
    start(run, tmp_path)
    r = run("thread.py", "match", "--text", "ok mom", cwd=tmp_path)
    assert r.returncode == 0 and "none stored" in r.stdout


def test_predict_rejects_reply_without_pushback(run, tmp_path):
    start(run, tmp_path)
    r = run("thread.py", "predict", "--file", RUNS / "apology.md", cwd=tmp_path)
    assert r.returncode == 2 and "no pushback found" in r.stderr


def test_bad_inputs(run, tmp_path):
    assert run("thread.py", "show", cwd=tmp_path).returncode == 2  # no threads
    assert run("thread.py", "start", "--draft", tmp_path / "nope.txt", cwd=tmp_path).returncode == 2
    plain = tmp_path / "d.txt"
    plain.write_text("hey can we talk", encoding="utf-8")
    r = run("thread.py", "start", "--draft", plain, cwd=tmp_path)
    assert r.returncode == 2 and "--recipient" in r.stderr
    assert run("thread.py", "start", "--recipient", "mom", "--draft", plain, cwd=tmp_path).returncode == 0
    assert run("thread.py", "add", "--from", "them", cwd=tmp_path).returncode == 2
    assert run("thread.py", "add", "--from", "boss", "--text", "x", cwd=tmp_path).returncode == 2
    assert run("thread.py", "delete", "--thread", "nobody", cwd=tmp_path).returncode == 2


def test_closest_and_verdict_thresholds():
    preds = [{"them": "you leave stuff out too", "hold": "x"}, {"them": "ok mom", "hold": "y"}]
    sc, item = closest("well you leave your stuff out too", preds)
    assert item["them"] == "you leave stuff out too" and verdict(sc) == "called it"
    assert closest("", preds) == (0.0, None)
    assert verdict(0.3) == "close" and verdict(0.05) == "didn't see this one coming"


def test_parse_pushback_formats():
    from st_common import parse_pushback
    body = '''
1. "dude chill"
   **Hold your ground with:** "tonight works"

"Plain one."
Hold your ground with: "plain answer"

- "same line" — Hold your ground with: "inline answer"
'''
    items = parse_pushback(body)
    assert [i["them"] for i in items] == ["dude chill", "Plain one.", "same line"]
    assert [i["hold"] for i in items] == ["tonight works", "plain answer", "inline answer"]
