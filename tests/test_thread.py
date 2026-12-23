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


# Live test (Dec 23): near-exact prediction scored only "close"
PRED = "ok mom. i was gonna do them tomorrow"
REPLY = "ok mom. i was gonna do them tmrw, chill"
LIVE_PREDS = [{"them": PRED, "hold": "a"}, {"them": "you leave stuff out too", "hold": "b"},
              {"them": "why are you being so dramatic", "hold": "c"}]


def test_live_near_exact_is_called_it():
    sc, item = closest(REPLY, LIVE_PREDS)
    assert item["them"] == PRED and verdict(sc) == "called it"


def test_live_true_miss():
    sc, _ = closest("my parents are visiting this weekend, can we swap chores", LIVE_PREDS)
    assert verdict(sc) == "didn't see this one coming"


def test_short_forms_normalized():
    from st_common import norm_words, overlap
    assert norm_words("idk u r gonna b4 tmrw pls thx bc") == [
        "i", "dont", "know", "you", "are", "going", "to", "before", "tomorrow", "please", "thanks", "because"]
    assert norm_words("don't") == ["dont"]
    assert overlap("ur dishes rn pls", "your dishes right now please") == 1.0
    assert overlap("cuz idk", "because i dont know") > 0


def test_short_reply_keeps_ok():
    from st_common import content_words
    assert "ok" in content_words("ok mom", short=True)
    assert "ok" not in content_words("ok mom", short=False)


def test_long_reply_ignores_ok():
    from st_common import overlap
    long_reply = "ok so i was thinking about it and honestly the kitchen has been a mess for weeks from everyone"
    assert overlap(long_reply, "ok mom") == 0.0


def test_full_containment_is_called_it():
    sc, item = closest(REPLY, [{"them": "ok mom", "hold": "x"}])
    assert verdict(sc) == "called it"
    # one shared word is not containment
    sc, _ = closest("mom is visiting", [{"them": "ok mom", "hold": "x"}])
    assert verdict(sc) != "called it"


def test_cli_live_match(run, tmp_path):
    d = tmp_path / "d.txt"
    d.write_text("jake its been 4 days. do them TONIGHT.", encoding="utf-8")
    run("thread.py", "start", "--recipient", "roommate (Jake)", "--draft", d, cwd=tmp_path)
    reply = tmp_path / "r.md"
    reply.write_text("### 🥊 Their likely pushback\n\n1. \"%s\"\n   **Hold your ground with:** \"tonight pls\"\n"
                     "2. \"you leave stuff out too\"\n   **Hold your ground with:** \"fair\"\n" % PRED,
                     encoding="utf-8")
    assert run("thread.py", "predict", "--file", reply, cwd=tmp_path).returncode == 0
    r = run("thread.py", "add", "--from", "them", "--text", REPLY, cwd=tmp_path)
    assert f'Closest prediction: "{PRED}"' in r.stdout and "Verdict: called it" in r.stdout


def test_first_thread_notice_once(run, tmp_path):
    d = tmp_path / "d.txt"
    d.write_text("hey", encoding="utf-8")
    r1 = run("thread.py", "start", "--recipient", "jake", "--draft", d, cwd=tmp_path)
    assert "Notice: first thread in this folder" in r1.stdout
    r2 = run("thread.py", "start", "--recipient", "landlord", "--draft", d, cwd=tmp_path)
    assert r2.returncode == 0 and "Notice:" not in r2.stdout
    # the marker is not a thread
    assert len(run("thread.py", "list", cwd=tmp_path).stdout.strip().splitlines()) == 2


def test_sent_replaces_unsent_draft(run, tmp_path):
    start(run, tmp_path)
    path = tmp_path / ".second-thumb" / "threads" / "roommate-jake.json"
    r = run("thread.py", "sent", "--text", "jake can you do your dishes tonight?", cwd=tmp_path)
    assert r.returncode == 0 and "Replaced the unsent draft" in r.stdout
    msgs = json.loads(path.read_text(encoding="utf-8"))["messages"]
    assert msgs == [{"from": "me", "kind": "sent", "text": "jake can you do your dishes tonight?"}]
    assert "1. me (sent): jake can you do your dishes tonight?" in run("thread.py", "show", cwd=tmp_path).stdout


def test_sent_after_their_reply_appends(run, tmp_path):
    start(run, tmp_path)
    run("thread.py", "sent", "--text", "first send", cwd=tmp_path)
    run("thread.py", "add", "--from", "them", "--text", "ok mom", cwd=tmp_path)
    r = run("thread.py", "sent", "--text", "not trying to be. tonight pls", cwd=tmp_path)
    assert "Added what you sent as message 3" in r.stdout
    data = json.loads((tmp_path / ".second-thumb" / "threads" / "roommate-jake.json").read_text(encoding="utf-8"))
    assert [m["from"] for m in data["messages"]] == ["me", "them", "me"]
    assert run("thread.py", "sent", cwd=tmp_path).returncode == 2
