#!/usr/bin/env python3
"""Live reply mode: keep one local conversation thread per hard message.

Threads live in .second-thumb/threads/<slug>.json in the current folder.
Nothing is sent anywhere.

Usage:
  python3 scripts/thread.py start --recipient "roommate (Jake)" --stakes "..." --draft FILE [--name SLUG]
  python3 scripts/thread.py predict --file REPLY.md [--thread SLUG]
  python3 scripts/thread.py add --from me|them (--file FILE | --text "...") [--thread SLUG]
  python3 scripts/thread.py sent (--file FILE | --text "...") [--thread SLUG]
  python3 scripts/thread.py match (--file FILE | --text "...") [--thread SLUG]
  python3 scripts/thread.py show [--thread SLUG]
  python3 scripts/thread.py list
  python3 scripts/thread.py delete [--thread SLUG]

--thread can be left out when only one thread exists.
`add --from them` and `match` print the closest predicted pushback line
(word overlap, texting short forms like "tmrw" normalized) so the skill can
say whether it called it.
`sent` logs the version the user actually sent: it replaces the unsent draft
if that is still the last message, otherwise it is added as a new 'me' message.
`start` prints a one-time "Notice:" line the first time a thread is created in
this folder, so the skill tells the user once where threads are kept.
Exit 0 on success, 2 on bad input.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from st_common import WORKDIR, fail, overlap, parse_draft, parse_pushback, read_input, slugify  # noqa: E402
from validate_output import section  # noqa: E402

CALLED, CLOSE = 0.45, 0.2


def tdir(workdir):
    return Path(workdir) / "threads"


NOTICE_MARKER = ".notice-shown"


def tpath(workdir, slug):
    return tdir(workdir) / f"{slug}.json"


def all_slugs(workdir):
    d = tdir(workdir)
    return sorted(p.stem for p in d.glob("*.json")) if d.is_dir() else []


def pick(workdir, slug):
    if slug:
        s = slugify(slug)
        if not tpath(workdir, s).is_file():
            fail(f"no thread named '{s}' (see: thread.py list)")
        return s
    slugs = all_slugs(workdir)
    if not slugs:
        fail("no threads yet; start one with: thread.py start --recipient ... --draft FILE")
    if len(slugs) > 1:
        fail(f"more than one thread, pass --thread with one of: {', '.join(slugs)}")
    return slugs[0]


def load(workdir, slug):
    p = tpath(workdir, slug)
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        fail(f"thread file is unreadable: {p}")


def save(workdir, data):
    p = tpath(workdir, data["slug"])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def closest(reply, predicted):
    """Best (score, item) for a reply against predicted pushback, or (0.0, None)."""
    best = (0.0, None)
    for item in predicted:
        sc = overlap(reply, item["them"])
        if sc > best[0]:
            best = (sc, item)
    return best


def verdict(score):
    if score >= CALLED:
        return "called it"
    if score >= CLOSE:
        return "close"
    return "didn't see this one coming"


def print_match(reply, data):
    preds = data.get("predicted") or []
    if not preds:
        print("Closest prediction: none stored (run: thread.py predict --file REPLY.md)")
        return
    sc, item = closest(reply, preds)
    if item is None:
        print("Closest prediction: none (no words in common)")
        print("Verdict: didn't see this one coming")
        return
    print(f'Closest prediction: "{item["them"]}" (overlap {sc:.2f})')
    if item.get("hold"):
        print(f'Prepared answer: "{item["hold"]}"')
    print(f"Verdict: {verdict(sc)}")


def cmd_start(a):
    raw = read_input(a.draft, None, "draft")
    info = parse_draft(raw)
    recipient = a.recipient or info["recipient"]
    if not recipient:
        fail("--recipient is required (who the message is for)")
    slug = slugify(a.name or recipient)
    if tpath(a.workdir, slug).exists():
        fail(f"thread '{slug}' already exists; use add, or pass --name for a new one")
    data = {
        "version": 1,
        "slug": slug,
        "recipient": recipient,
        "stakes": a.stakes or info["stakes"],
        "messages": [{"from": "me", "kind": "draft", "text": info["draft"]}],
        "predicted": [],
    }
    p = save(a.workdir, data)
    print(f"Started thread: {slug}")
    print(f"Saved: {p}")
    marker = tdir(a.workdir) / NOTICE_MARKER
    if not marker.exists():
        marker.write_text("first-thread notice shown\n", encoding="utf-8")
        print("Notice: first thread in this folder. Tell the user once, in one line just above the 📎 line.")
    return 0


def cmd_predict(a):
    slug = pick(a.workdir, a.thread)
    data = load(a.workdir, slug)
    text = read_input(a.file, None, "reply")
    items = parse_pushback(section(text, "🥊"))
    if not items:
        fail("no pushback found; expected a standard-mode reply with a 🥊 section")
    data["predicted"] = items
    save(a.workdir, data)
    print(f"Stored {len(items)} predicted pushback line(s) in thread: {slug}")
    for it in items:
        print(f'- "{it["them"]}"')
    return 0


def cmd_add(a):
    slug = pick(a.workdir, a.thread)
    data = load(a.workdir, slug)
    text = read_input(a.file, a.text, "message").strip()
    data["messages"].append({"from": a.sender, "text": text})
    save(a.workdir, data)
    n = len(data["messages"])
    print(f"Added message {n} from {a.sender} to thread: {slug}")
    if a.sender == "them":
        print_match(text, data)
    return 0


def cmd_sent(a):
    slug = pick(a.workdir, a.thread)
    data = load(a.workdir, slug)
    text = read_input(a.file, a.text, "message").strip()
    msgs = data["messages"]
    if msgs and msgs[-1]["from"] == "me" and msgs[-1].get("kind") == "draft":
        msgs[-1] = {"from": "me", "kind": "sent", "text": text}
        what = f"Replaced the unsent draft (message {len(msgs)}) with what you sent"
    else:
        msgs.append({"from": "me", "kind": "sent", "text": text})
        what = f"Added what you sent as message {len(msgs)}"
    save(a.workdir, data)
    print(f"{what} in thread: {slug}")
    return 0


def cmd_match(a):
    slug = pick(a.workdir, a.thread)
    data = load(a.workdir, slug)
    text = read_input(a.file, a.text, "reply")
    print_match(text, data)
    return 0


def cmd_show(a):
    slug = pick(a.workdir, a.thread)
    d = load(a.workdir, slug)
    print(f"Thread: {slug}")
    print(f"To: {d.get('recipient', '')}")
    if d.get("stakes"):
        print(f"Stakes: {d['stakes']}")
    rounds = sum(1 for m in d["messages"] if m["from"] == "them")
    print(f"Replies from them so far: {rounds}")
    print("")
    for i, m in enumerate(d["messages"], 1):
        tag = {"draft": "me (draft)", "sent": "me (sent)"}.get(m.get("kind"), m["from"])
        print(f"{i}. {tag}: {m['text']}")
    if d.get("predicted"):
        print("\nPredicted pushback:")
        for it in d["predicted"]:
            print(f'- "{it["them"]}" -> "{it.get("hold", "")}"')
    return 0


def cmd_list(a):
    slugs = all_slugs(a.workdir)
    if not slugs:
        print("No threads yet.")
        return 0
    for s in slugs:
        d = load(a.workdir, s)
        print(f"{s}  ({d.get('recipient', '')}, {len(d.get('messages', []))} messages)")
    return 0


def cmd_delete(a):
    slug = pick(a.workdir, a.thread)
    tpath(a.workdir, slug).unlink()
    print(f"Deleted thread: {slug}")
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description="Keep a local thread for Second Thumb's live reply mode.")
    ap.add_argument("--workdir", default=WORKDIR, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def thread_arg(p):
        p.add_argument("--thread", help="thread slug (optional when only one exists)")

    p = sub.add_parser("start", help="start a thread from the original draft")
    p.add_argument("--recipient", help="who it's for, e.g. 'roommate (Jake)'")
    p.add_argument("--stakes", help="relationship + what the user wants")
    p.add_argument("--draft", required=True, help="file holding the original draft")
    p.add_argument("--name", help="custom slug for the thread")
    p.set_defaults(fn=cmd_start)

    p = sub.add_parser("predict", help="store predicted pushback from a standard-mode reply")
    p.add_argument("--file", required=True, help="the standard-mode reply (Markdown)")
    thread_arg(p)
    p.set_defaults(fn=cmd_predict)

    p = sub.add_parser("add", help="add a message to the thread")
    p.add_argument("--from", dest="sender", required=True, choices=["me", "them"])
    p.add_argument("--file")
    p.add_argument("--text")
    thread_arg(p)
    p.set_defaults(fn=cmd_add)

    p = sub.add_parser("sent", help="log the version the user actually sent (replaces the unsent draft)")
    p.add_argument("--file")
    p.add_argument("--text")
    thread_arg(p)
    p.set_defaults(fn=cmd_sent)

    p = sub.add_parser("match", help="closest predicted pushback for a reply, without saving it")
    p.add_argument("--file")
    p.add_argument("--text")
    thread_arg(p)
    p.set_defaults(fn=cmd_match)

    for name, fn, hlp in (("show", cmd_show, "print a thread"), ("delete", cmd_delete, "delete a thread")):
        p = sub.add_parser(name, help=hlp)
        thread_arg(p)
        p.set_defaults(fn=fn)

    p = sub.add_parser("list", help="list threads")
    p.set_defaults(fn=cmd_list)
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
