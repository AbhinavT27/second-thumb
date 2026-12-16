# Second Thumb 👍👍

**Your draft isn't the problem. How they'll read it is.**

A free Claude skill that's a second pair of thumbs on the message you're nervous to send. Paste the draft. It tells you how the other person will read it, which line they'll screenshot to their friends, what they'll push back with, and gives you three rewrites in **your** voice, with zero corporate filler.

![Second Thumb demo](assets/demo.gif)

## Install (one command)

**Claude Code:**

```bash
git clone https://github.com/AbhinavT27/second-thumb ~/.claude/skills/second-thumb
```

or, with the open skills installer:

```bash
npx skills add AbhinavT27/second-thumb
```

**Claude.ai / Claude app:** download this repo as a ZIP (green **Code** button → Download ZIP), then go to **Settings → Capabilities → Skills → Upload skill** and pick the ZIP.

No account, no API key, no data leaves your Claude chat. It never sends anything.

## Try it in 30 seconds

Type:

```
second thumb demo
```

It loads a sample angry-roommate text and runs the full check. Or just paste your own draft with who it's for:

```
check this before I send it to my landlord. heater's been broken 9 days:
"Hi, sorry to bother you again but the heater still isn't working..."
```

## What you get

1. **👀 How they'll read it**: their likely reaction, the **riskiest line** quoted, and the line they'd **screenshot** to their group chat.
2. **🥊 Their likely pushback**: 2-3 replies they might send, with how to hold your ground.
3. **✍️ Three sends**: **Firm**, **Kind**, and **Short**, written in your style (your caps, your slang, your emoji), with no "I hope this message finds you well."
4. **✅ Authenticity check**: the one true detail that keeps it sounding like you.

## Examples

| Draft | What Second Thumb caught |
|---|---|
| Angry roommate text about dishes | Riskiest line: *"maybe you shouldn't live with people"*. It turns dishes into "move out," and it's the line he'd screenshot. |
| Over-apologetic landlord text about a broken heater | *"Whenever you get a chance… maybe"* tells them it can wait. The firm rewrite adds "9 days, reported twice" and asks for a day this week. |
| "bro u took my lunch AGAIN 💀💀" to a coworker | The 💀💀 turn a real complaint into a meme. Rewrites keep "bro," lowercase and the skulls, and add the missing "3rd time." |

Full, unedited outputs from real test runs are in [`tests/runs/`](tests/runs).

## Apologies and condolences: it won't fake your feelings

Most people would feel betrayed by an AI-written apology. So in apology or condolence mode, Second Thumb **refuses to invent feelings**. It shows how your draft lands, asks for one true detail in your words, and gives you a structure, not a script.

## It won't help you threaten someone

Drafts that threaten, harass, or manipulate get a plain "I'm not polishing this," plus an offer to help say something honest instead.

## What's inside

```
SKILL.md                      the skill (instructions Claude follows)
references/banned-phrases.md  45 corporate-filler phrases it never uses
scripts/check_filler.py       checks any text for those phrases
scripts/validate_output.py    checks a response against the skill's contract
samples/                      4 sample drafts (roommate, landlord, manager, apology)
tests/                        acceptance tests + real recorded runs
```

Check any message for filler yourself:

```bash
python3 scripts/check_filler.py "I hope this message finds you well, just circling back"
```

## Limitations (honest)

- **It's a prediction, not mind-reading.** It guesses how a typical person in that role would read your message. You know the actual person better.
- **It only knows what you tell it.** Give it the relationship and what you want, or it will state an assumption at the top.
- **Serious apologies and condolences still need your own words.** It coaches; it won't write them for you.
- **English and text-style messages only so far.** Not tested on long formal letters or other languages.
- **The filler checker is a phrase list,** so it can flag an innocent use (e.g. "kindly old neighbor") and won't catch filler it doesn't list.
- **Tested with 7 recorded runs** (see `tests/`), not a large study.

## License

MIT. Use it, fork it, make it better.

Built by [@AbhinavT27](https://github.com/AbhinavT27) with Claude.
