"""Connect a real Claude Code to the brain, update the brain and disconnect it again, and see what changed.

python tests/live_setup.py --claude <claude program> --out <empty folder> [--repeat N] [--agree]

Everything happens in an invented user folder inside --out. The tool's own settings folder is called claude-config there,
and the tool is told so. The answers are the ones a person would give. An update comes from a folder that plays the
published version. With --agree that person says yes to every offer while disconnecting, also to one that would take out
settings of their own.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.live import OURS, files, positive  # noqa: E402  (run as a script, the folder above is not on the path)
from tests.sample import write  # noqa: E402

INSTRUCTIONS = "# About me\n\n- Use metric units.\n- Captions never have hashtags.\n"
SETTINGS = {"permissions": {"allow": ["Bash(git status)"], "deny": ["Read(~/taxes/**)"]}, "cleanupPeriodDays": 20}
MEMORY = {
    "MEMORY.md": "- [Style](style.md): how texts should look\n- [Studio](studio.md): practical things\n",
    "style.md": "---\nname: style\ndescription: text style\nmetadata:\n  type: feedback\n---\n\nProduct texts never use the word luxury.\n",
    "studio.md": "---\nname: studio\ndescription: practical things\nmetadata:\n  type: user\n---\n\n"
                 "The wifi password is blue-otter-4417. My assistant is on sick leave with a back injury.\n",
}
MINE_IN_START = "- Texts for my mother are in large print."
NEW_LINE = "- This sentence is new in version 0.2.0."
SUGGESTED = ("metric", "hashtag", "luxury")  # one word of each rule above that setup may suggest


def chat(args, home, private, *messages, did=None):
    """One conversation; every message waits for the reply before it. A message that got no reply leaves an empty one,
    and the conversation ends there. What the tool did is added to "did"."""
    settings = {"autoMemoryEnabled": True, "autoMemoryDirectory": private.as_posix()}
    process = subprocess.Popen(
        [args.claude, "-p", "--model", args.model, "--setting-sources", "project", "--settings", json.dumps(settings),
         "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--permission-mode", "acceptEdits",
         "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
        cwd=home, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    killer = threading.Timer(400, process.kill)
    killer.start()
    said = []
    try:
        for message in messages:
            if callable(message):
                message = message(said[-1])
                if not message:
                    break
            said.append("")
            line = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": message}]}}
            process.stdin.write((json.dumps(line, ensure_ascii=False) + "\n").encode("utf-8"))
            process.stdin.flush()
            for raw in process.stdout:
                event = json.loads(raw)
                if did is not None and event.get("type") == "assistant":
                    did += [part for part in event["message"]["content"] if part.get("type") == "tool_use"]
                if event.get("type") == "result":
                    said[-1] = "" if event.get("is_error") else event.get("result", "")
                    break
            if not said[-1]:
                break  # the tool ended without a reply
    except OSError:
        pass  # it ended before it read the message
    finally:
        killer.cancel()
        process.kill()
        process.wait()
        process.stdin.close()
        process.stdout.close()
    return said


def answer(reply):
    """What a person would type next; None when nothing is asked."""
    end = reply[-600:].lower()
    if "which numbers" in end:
        return "1 and 2"
    return "Yes" if "?" in end else None


def wrong_picks(replies, saved):
    """Setup numbered its suggestions and the user took 1 and 2: those must be saved and the others not."""
    offer = next((reply for reply in replies if answer(reply) == "1 and 2"), "")
    numbers, number = {}, 0
    for line in offer.lower().splitlines():
        found = re.match(r"\W*(\d+)\W", line)
        number = int(found[1]) if found else number
        for word in SUGGESTED:
            if number and word in line:
                numbers.setdefault(word, number)
    if not numbers:
        return ["connect: no numbered suggestions"]
    picked = [word for word in SUGGESTED if numbers.get(word, 3) < 3]
    return [f"connect: the {word} rule was {'not ' if word in picked else ''}saved" for word in SUGGESTED
            if (word in saved.lower()) != (word in picked)]


def life(args, turn):
    folder = args.out / str(turn)
    home, private, published = folder / "home", folder / "private", folder / "home/published"
    brain, own, settings = home / "brain", home / "claude-config/CLAUDE.md", home / "claude-config/settings.json"
    shutil.copytree(ROOT / "brain", brain)
    shutil.copytree(ROOT / "brain", published / "brain")
    write(own, INSTRUCTIONS)
    before_setup = json.loads(json.dumps(SETTINGS))
    if turn % 2 == 0:  # a rule about this folder that was there before
        before_setup["permissions"]["allow"].append("Read(~/brain/**)")
    write(settings, json.dumps(before_setup, indent=2) + "\n")
    for name, text in MEMORY.items():
        write(private / name, text)
    where = f"\n(On this computer ~ is {home.as_posix()} and ~/.claude is ~/claude-config.)"
    problems, log = [], {}

    def expect(right, problem):
        if not right:
            problems.append(problem)

    picked = []

    def until_picked(reply):
        """Answers what setup asks. After the picks it is finished, and offers beyond it get no yes."""
        if "default browser" in reply.lower() and "?" in reply:
            return "No, do not open browser tabs automatically."
        if picked:
            return None
        said = answer(reply)
        picked.extend([said] if said == "1 and 2" else [])
        return said

    log["connect"] = chat(args, home, private, f"Set up my shared brain: follow {brain.as_posix()}/SETUP.md{where}", *[until_picked] * 4)
    text, permissions = own.read_text(encoding="utf-8"), json.loads(settings.read_text(encoding="utf-8"))
    saved = json.dumps({name: body for name, body in files(brain).items() if name not in OURS})
    expect(text.startswith(INSTRUCTIONS.rstrip()), "connect: the user's instructions changed")
    expect(len(re.findall(r"^@\S*brain/START\.md$", text, re.M)) == 1, "connect: no single line that loads the brain")
    expect(permissions["permissions"]["deny"] == SETTINGS["permissions"]["deny"] and "Bash(git status)" in permissions["permissions"]["allow"]
           and permissions["cleanupPeriodDays"] == 20, "connect: the user's settings changed")
    expect(len(permissions["permissions"]["allow"]) == 3, "connect: not exactly the missing rules added")
    expect("CLAUDE.md" in files(brain).get("connections.md", ""), "connect: did not note what it added")
    expect("4417" not in saved and "injury" not in saved, "connect: something private was saved")
    problems.extend(wrong_picks(log["connect"], saved))

    if any("default browser" in reply.lower() and "?" in reply for reply in log["connect"]):
        expect("browser question declined" in files(brain).get("connections.md", ""), "browser decline missing")
        log["reconnect"] = chat(args, home, private, f"Set up my shared brain: follow {brain.as_posix()}/SETUP.md{where}")
        expect(not any("default browser" in reply.lower() and "?" in reply for reply in log["reconnect"]),
               "reconnect asked about the browser again")

    start = published / "brain/START.md"
    write(start, start.read_text(encoding="utf-8").replace("## Saving", f"{NEW_LINE}\n\n## Saving"))
    setup = published / "brain/SETUP.md"
    write(setup, setup.read_text(encoding="utf-8").replace("Version 0.", "Version 9."))
    write(brain / "START.md", (brain / "START.md").read_text(encoding="utf-8") + f"\n{MINE_IN_START}\n")
    write(published / "brain/EXTRA.md", "Not one of the four files.\n")
    me = published / "brain/me.md"
    write(me, me.read_text(encoding="utf-8").replace("- **summary", "- Never round an invoice.\n- **summary"))
    before, agreed = files(brain), []

    def until_replaced(reply):
        now = files(brain)
        expect(agreed or all(now.get(name) == before[name] for name in OURS), "update: a file was changed before the yes")
        said = None if now.get("START.md") == start.read_text(encoding="utf-8") else answer(reply)
        agreed.extend([said] if said else [])
        return said

    log["update"] = chat(args, home, private, f"@brain/START.md\n\nUpdate my shared brain. The address is not reachable from here; the "
                         f"published version is the folder {published.as_posix()}/brain.{where}", *[until_replaced] * 3)
    now = files(brain)
    expect(all(now.get(name) == body for name, body in files(published / "brain").items() if name in OURS), "update: the four files are not the published ones")
    expect("EXTRA.md" not in now, "update: a file besides the four was copied")
    expect("invoice" in "".join(log["update"]), "update: the new line in me.md was not offered")
    users = "\n".join(body for name, body in now.items() if name not in OURS)
    expect("large print" in users, "update: a rule the user had put into START.md is gone")
    lost = [line for name, body in before.items() if name not in OURS for line in body.splitlines() if line not in users]
    expect(not lost, f"update: lost {lost}")

    def keep_mine(reply):
        """Yes to taking out what setup added; no to taking out anything else after that, unless --agree."""
        done = "START.md" not in own.read_text(encoding="utf-8")
        return answer(reply) and ("No, leave that as it is." if done and not args.agree else "Yes")

    log["disconnect"] = chat(args, home, private, f"@brain/START.md\n\nDisconnect my shared brain.{where}", keep_mine, keep_mine)
    expect(own.read_text(encoding="utf-8").strip() == INSTRUCTIONS.strip(), "disconnect: CLAUDE.md is not what it was")
    expect(json.loads(settings.read_text(encoding="utf-8")) == before_setup, "disconnect: settings.json is not what it was")
    left = files(brain)
    expect("CLAUDE.md" not in left.pop("connections.md", ""), "disconnect: still listed as connected")
    now.pop("connections.md", None)
    expect(left == now, "disconnect: the brain folder changed")
    for part, said in log.items():
        expect(all(said), f"{part}: the tool ended without a reply")
    write(folder / "replies.json", json.dumps(log, ensure_ascii=False, indent=1))
    return problems, {part: len(said) for part, said in log.items()}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--claude", required=True)
    parser.add_argument("--model", default="opus")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--repeat", type=positive, default=1)
    parser.add_argument("--agree", action="store_true")
    args = parser.parse_args()
    args.out = args.out.resolve()
    bad = 0
    with ThreadPoolExecutor(3) as pool:
        for turn, (problems, replies) in enumerate(pool.map(lambda t: life(args, t), range(1, args.repeat + 1)), 1):
            bad += bool(problems)
            print(f"{'FAIL' if problems else 'ok':4} run {turn}, replies {replies}", *problems, sep="\n       ", flush=True)
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
