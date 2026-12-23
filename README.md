# Second Thumb 👍👍

**Your draft isn't the problem. How they'll read it is.**

A free Claude skill that's a second pair of thumbs on the message you're nervous to send. Paste the draft. It tells you how the other person will read it, which line they'll screenshot to their friends, what they'll push back with, and gives you three rewrites in **your** voice, with zero corporate filler. When they answer, paste their reply and it coaches your next text too.

![Second Thumb demo](assets/demo.gif)

## Install

Pick the one that matches how you use Claude. All three are free and take under 2 minutes. No API key, no account beyond your normal Claude login, and it never sends anything for you.

### Option A: Claude app or claude.ai (no coding)

1. **Download the skill:** [**second-thumb.zip**](https://github.com/AbhinavT27/second-thumb/raw/main/download/second-thumb.zip)
   Use this file, not GitHub's green "Download ZIP" button. Claude needs the folder inside the ZIP to be named `second-thumb`, and GitHub's button names it `second-thumb-main`.
2. **Turn on file creation** (one time): **Settings → Capabilities →** turn on **Code execution and file creation** (called **Create and edit files** in the newer Settings layout).
3. **Upload it:** click **Plugins** in the sidebar (or go to [claude.ai/plugins](https://claude.ai/plugins)) → **Add** → **Upload plugin** → choose `second-thumb.zip`.
   *If your sidebar still says **Customize**:* **Customize → Skills → + → Create skill → Upload a skill.*
4. It shows up under **Your plugins**. You're done.

### Option B: Claude Code (one command)

```bash
git clone https://github.com/AbhinavT27/second-thumb ~/.claude/skills/second-thumb
```

Restart Claude Code (or open a new session) and it's available everywhere.

### Option C: any agent (Claude Code, Codex, Cursor and others)

```bash
npx skills add AbhinavT27/second-thumb
```

Uses the open [skills](https://www.npmjs.com/package/skills) installer. Add `-g` to install it for all your projects.

## How to use it

You don't need a special command. Just ask Claude to check a message, and the skill turns on when it sees a draft you're nervous to send.

**Try the demo first (30 seconds):**

```
second thumb demo
```

It loads a sample angry text to a roommate and runs the full check.

**Then use your own message.** Say who it's for and what you want, then paste the draft:

```
check this before I send it to my landlord. heater's been broken 9 days and
I've reported it twice. I need it fixed this week but don't want drama before renewal:

"Hi, sorry to bother you again but the heater still isn't working..."
```

**When they reply, keep going.** Paste what they actually sent back:

```
he replied: "bro chill it's only been 3 days". what now
```

It tells you what they really meant, whether it saw that reply coming, and gives you two or three next sends.

**Teach it how you write (optional).** Say "remember how I write" and paste a few of your own texts. It keeps only style habits (lowercase, periods, emoji, slang), never the messages. Say "forget how I write" to delete it.

**Tips for better results**

- Say **who** it's for (roommate, boss, professor, ex, mom) and **what you want to happen**. If you leave that out, it states its guess at the top.
- Paste the **exact** draft, typos and all. It keeps your style on purpose.
- For an **apology or condolence**, expect questions instead of a finished message. That's by design.
- Pick one of the three sends, change anything that doesn't sound like you, and **read it out loud once** before sending.

**Sample drafts to play with** are in [`samples/`](samples): roommate, landlord, manager, coworker (slang + emoji), and an apology.

## What you get

1. **👀 How they'll read it**: their likely reaction, the **riskiest line** quoted, and the line they'd **screenshot** to their group chat.
2. **🥊 Their likely pushback**: 2-3 replies they might send, with how to hold your ground.
3. **✍️ Three sends**: **Firm**, **Kind**, and **Short**, written in your style (your caps, your slang, your emoji), with no "I hope this message finds you well."
4. **✅ Authenticity check**: the one true detail that keeps it sounding like you.
5. **📎 A reply-ready card** saved to `.second-thumb/card.md`: who it's to, what you want, the same heat score you saw in the chat, the riskiest line, an "If they say... / You say..." cheat sheet, your three sends and a short checklist. Keep it open while you text.

## Modes

| Mode | When | What you get |
|---|---|---|
| **Standard** | You have a draft to check | The four sections above + the saved card |
| **🌙 Sleep-on-it check** | Runs first on every draft | A 0-10 heat score (caps, !!!, swearing, "always/never", "per my last", personal attacks like "grow up" or "maybe you shouldn't live with people", late night). If it reads hot, or it's late and the score is 5+, one line at the top asks if you want to sleep on it. You still get the full card. |
| **Reply mode** | They answered | **👀 What they actually meant**, **🎯 Did we call it?** (their reply vs. the pushback it predicted, saved right after your first check; "tmrw", "u", "gonna" count as the full words), **✍️ Your next send** (2-3 options), **🗣️ Text or talk?** (switch to in person when it's escalating: insults, "ok mom"-style sarcasm, a third heated message) |
| **Voice memory** (opt-in) | You said yes to "remember how I write" (asked once, ever) | Rewrites checked against your style: flags a capital letter if you write lowercase, or an emoji you never use |
| **Apology / condolence** | Saying sorry or responding to a loss | Coaching and structure, never fake feelings |
| **Safety stop** | Threats, harassment, manipulation | A plain "I'm not polishing this" + an honest alternative |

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
scripts/heat_check.py         sleep-on-it check: 0-10 heat score + verdict
scripts/thread.py             reply mode: keeps a local back-and-forth thread (start / predict / sent / add / show)
scripts/voice.py              opt-in voice memory (style only): learn / show / asked / check / forget
scripts/save_card.py          saves the reply-ready card (--recipient, --stakes, --now) to .second-thumb/card.md
scripts/st_common.py          shared helpers for the scripts
scripts/validate_output.py    checks a response against the skill's contract (standard / apology / reply)
samples/                      5 sample drafts (roommate, landlord, manager, coworker, apology)
tests/                        pytest unit tests, fixtures, real recorded runs
assets/                       demo GIF
download/second-thumb.zip     ready-to-upload ZIP for the Claude app
tools/                        dev scripts (demo GIF, upload ZIP)
```

Try the scripts yourself:

```bash
python3 scripts/check_filler.py "I hope this message finds you well, just circling back"
python3 scripts/heat_check.py samples/roommate-dishes.md --now 23:40
python3 scripts/save_card.py tests/runs/roommate.md --draft samples/roommate-dishes.md --now 23:40
python3 scripts/validate_output.py tests/runs/roommate.md --draft samples/roommate-dishes.md --mode standard
```

## Limitations (honest)

- **It's a prediction, not mind-reading.** It guesses how a typical person in that role would read your message. You know the actual person better.
- **It only knows what you tell it.** Give it the relationship and what you want, or it will state an assumption at the top.
- **Serious apologies and condolences still need your own words.** It coaches; it won't write them for you.
- **English and text-style messages only so far.** Not tested on long formal letters or other languages.
- **The heat score is a rule of thumb.** It counts signals (caps, !!!, a short swear list, "always/never", "per my last"); it can't tell an inside joke from real anger. Late night only counts when Claude knows your local time.
- **"Did we call it?" matches words, not meaning.** It spells out common texting short forms ("tmrw", "u", "idk", "gonna"), but a reply that means the same thing in different words can still show up as "close" or "didn't see this one coming."
- **Voice memory learns habits, not personality.** It needs a handful of your own texts and only knows casing, punctuation, sentence length, emoji, a short slang list and greetings/sign-offs.
- **The filler checker is a phrase list,** so it can flag an innocent use (e.g. "kindly old neighbor") and won't catch filler it doesn't list.
- **Tested with 7 recorded runs and 110 unit tests** (see `tests/`), plus one live test of the roommate flow at 11:48 PM, not a large study. Reply mode and voice memory are covered by unit tests and hand-written fixtures, not yet by recorded live runs.

## Requirements

- The skill itself needs nothing beyond Claude.
- The optional check scripts in `scripts/` need Python 3. Standard library only, nothing to `pip install`.

## Security and privacy

- No API keys, accounts or secrets.
- It never sends a message for you. It only suggests drafts you copy yourself.
- The scripts make no network calls; they read the text you give them and print results.
- Everything it saves stays on your computer, in a hidden `.second-thumb/` folder in the folder you're working in: your last draft and reply, the card, threads (started after your first check so it can tell whether it called their reply), and (only if you opt in) your voice profile. An empty `voice-asked` file just remembers that it already asked about voice memory, so it doesn't ask again. Delete that folder to wipe it all. It's in `.gitignore`, so it won't end up in a repo by accident.
- **Voice memory is opt-in.** Claude asks first and only saves after a yes. It stores style counts only (how often you write lowercase, use periods or "!", your emoji, slang from a 10-word list), never your messages. Say "forget how I write" (or run `python3 scripts/voice.py forget`) to delete `.second-thumb/voice.json`.
- Threads do keep the messages in that thread (the version you say you actually sent, not the draft), so it can track the conversation. Claude tells you once, the first time it saves one. Say "delete this thread" (or `python3 scripts/thread.py delete --thread NAME`) to remove one.
- Drafts you paste go to the Claude session you're using, like any other message.
- The sample drafts in `samples/` are made up.

## License

MIT. Use it, fork it, make it better.

Built by [@AbhinavT27](https://github.com/AbhinavT27) with Claude.
