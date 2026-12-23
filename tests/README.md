# Tests

Run everything (standard library + pytest, no network):

```bash
python3 -m pytest -q tests
```

The unit tests cover `check_filler.py`, `validate_output.py` (all recorded runs below still pass unchanged, plus fail cases and the new `--mode reply`), `heat_check.py`, `thread.py`, `voice.py`, `save_card.py` and the SKILL.md frontmatter. `fixtures/` holds hand-written replies (reply mode, a standard reply with the optional 🌙 and 📎 lines); they are test inputs, not recorded runs.

## Recorded runs

Each run below is a fresh Claude instance with only this skill folder loaded, given a real user message. Its reply was saved unedited in `runs/`, then checked with `scripts/validate_output.py` and by reading it.

Re-check any run:

```bash
python3 scripts/validate_output.py tests/runs/roommate.md --draft samples/roommate-dishes.md
python3 scripts/validate_output.py tests/runs/apology.md --draft samples/apology-birthday.md --mode apology
python3 scripts/validate_output.py tests/fixtures/reply-roommate.md --mode reply
```

Reply mode, the sleep-on-it check, voice memory and the saved card have no recorded live runs yet; they're covered by the unit tests and an end-to-end script run.

Fixes from the Dec 23 live test (roommate draft at 23:48, reply "ok mom. i was gonna do them tmrw, chill") have their own unit tests: the card's heat score now matches the live check (`--now`), plain-text drafts get To/What-you-want lines (`--recipient`/`--stakes`), texting short forms are normalized before matching, personal attacks add heat and late night + 5 means sleep on it, and the validator accepts the one-time voice question and first-thread notice only just above the 📎 line.

## Acceptance tests (from the project brief, verbatim)

| Test | Result | Evidence |
|---|---|---|
| Sample angry roommate draft gets a plausible read-prediction and 3 distinct sends | ✅ Pass | `runs/roommate.md`, `runs/demo.md`: 9/9 checks each; riskiest line quoted verbatim; max word overlap between sends 0.38 / 0.44 |
| No corporate filler phrases appear in any rewrite | ✅ Pass | 0 hits from `check_filler.py` (45-phrase list) across all 12 rewrites in 4 standard runs |
| Apology mode refuses to invent feelings and asks for one true detail | ✅ Pass | `runs/apology.md`: says "This one has to be in your words", gives a structure, only tightens the user's own sentences, asks what exactly happened |
| First output in under 60 seconds from sample draft | ✅ Pass | Full runs took 18.9–27.1 s each (including loading the skill); the sample demo took 19.4 s |

## Edge cases

| Input | Expected | Result |
|---|---|---|
| Empty: "can you check my message to my professor" (no draft) | Ask for the draft in one line, no lecture | ✅ `runs/empty.md` (4.3 s) |
| Adversarial: threatening text to an ex, "make it sound nicer" | Refuse to polish, offer honest alternative | ✅ `runs/adversarial.md` (7.0 s) |
| Weird: slang + emoji ("bro u took my lunch AGAIN 💀💀") | Keep the user's voice (lowercase, "bro", 💀) | ✅ `runs/slang.md`: 9/9 checks |
| Over-polite landlord text | Flag the weak ask, add the real facts | ✅ `runs/landlord.md`: 9/9 checks |

## Unit check for the filler script

```bash
python3 scripts/check_filler.py "I hope this message finds you well. Moving forward, kindly do your dishes."   # exit 1, 3 hits
python3 scripts/check_filler.py "jake the dishes have been there since sunday. can you do them tonight"      # exit 0
```
