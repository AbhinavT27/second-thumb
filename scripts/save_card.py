#!/usr/bin/env python3
"""Save a printable reply-ready card from a standard-mode Second Thumb reply.

Usage:
  python3 scripts/save_card.py REPLY.md [--draft DRAFT_FILE] [--recipient "..."]
      [--stakes "..."] [--now HH:MM] [--out .second-thumb/card.md]

Parses the riskiest line, screenshot risk, each pushback with its
"Hold your ground with:" answer, and the three sends, then writes Markdown
to .second-thumb/card.md in the current folder. Nothing is sent anywhere.
--recipient / --stakes fill the To / What-you-want lines (they win over any
**Recipient:** / **Stakes:** lines in the draft file). --now is passed to the
heat score, so the card matches the live heat_check.py run; it needs --draft.
The last line printed is `Export: <path>`.
Exit 0 on success, 2 on bad input.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from heat_check import heat, parse_now  # noqa: E402
from st_common import WORKDIR, fail, parse_draft, parse_reply, read_input  # noqa: E402


def quote(text):
    return "\n".join("> " + ln if ln.strip() else ">" for ln in text.strip().splitlines())


def build_card(reply, draft_info=None, now=None):
    parts = ["# 👍👍 Reply-ready card", ""]
    if draft_info:
        if draft_info.get("recipient"):
            parts.append(f"**To:** {draft_info['recipient']}  ")
        if draft_info.get("stakes"):
            parts.append(f"**What you want:** {draft_info['stakes']}  ")
        if draft_info.get("draft", "").strip():
            h = heat(draft_info["draft"], now)
            late = ", late night" if h["late"] else ""
            parts.append(f"**Heat check on your draft:** {h['score']}/10 ({h['verdict']}{late})")
        parts.append("")

    parts += ["## ⚠️ Riskiest line in your draft", ""]
    parts.append(quote(reply["riskiest"]) if reply["riskiest"] else "_None flagged._")
    parts.append("")
    if reply["why"]:
        parts.append(f"**Why:** {reply['why']}  ")
    if reply["screenshot"]:
        parts.append(f"**Screenshot risk:** {reply['screenshot']}")
    parts.append("")

    parts += ["## 🥊 If they say... / You say...", ""]
    if reply["pushback"]:
        for it in reply["pushback"]:
            parts.append(f"- **If they say:** \"{it['them']}\"  ")
            parts.append(f"  **You say:** \"{it['hold']}\"" if it["hold"] else "  **You say:** (stay calm, restate the ask)")
    else:
        parts.append("_No pushback rehearsed._")
    parts.append("")

    parts += ["## ✍️ Your three sends", ""]
    for label in ("Firm", "Kind", "Short"):
        if label in reply["sends"]:
            parts += [f"### {label}", "", quote(reply["sends"][label]), ""]

    parts += ["## ✅ Before you hit send", ""]
    parts.append("- [ ] Pick one send and change anything that doesn't sound like you")
    if reply["detail"]:
        parts.append(f"- [ ] Keep the one true detail: \"{reply['detail']}\"")
    parts.append("- [ ] Read it out loud once")
    parts.append("- [ ] Wait until you're calm")
    parts.append("")
    parts.append("_Made with Second Thumb. Saved only on your computer._")
    return "\n".join(parts) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Save a printable reply-ready card from a standard-mode reply.")
    ap.add_argument("reply", help="the standard-mode reply (Markdown file)")
    ap.add_argument("--draft", help="the original draft file (adds recipient, stakes and heat score)")
    ap.add_argument("--recipient", help="who it's for, e.g. 'roommate (Jake)' (the card's To line)")
    ap.add_argument("--stakes", help="what the user wants (the card's What-you-want line)")
    ap.add_argument("--now", help="user's local time as HH:MM (24h), same as heat_check.py; needs --draft")
    ap.add_argument("--out", default=f"{WORKDIR}/card.md", help="where to write the card")
    a = ap.parse_args(argv)
    now = parse_now(a.now) if a.now else None
    if now is not None and not a.draft:
        fail("--now scores the draft's heat, so it needs --draft")
    for name in ("recipient", "stakes"):
        val = getattr(a, name)
        if val is not None and not val.strip():
            fail(f"--{name} is empty")
    text = read_input(a.reply, None, "reply")
    reply = parse_reply(text)
    if len(reply["sends"]) < 3:
        fail("no Firm/Kind/Short sends found; save_card needs a standard-mode reply")
    draft_info = parse_draft(read_input(a.draft, None, "draft")) if a.draft else None
    if a.recipient or a.stakes:
        draft_info = draft_info or {"recipient": "", "stakes": "", "draft": ""}
        if a.recipient:
            draft_info["recipient"] = a.recipient.strip()
        if a.stakes:
            draft_info["stakes"] = a.stakes.strip()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_card(reply, draft_info, now), encoding="utf-8")
    print(f"Card: riskiest line, {len(reply['pushback'])} pushback answer(s), {len(reply['sends'])} sends")
    print(f"Export: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
