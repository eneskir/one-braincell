"""Connect a folder of invented notes to the brain in a real Claude Code, use it in new chats and disconnect it again.

python tests/live_notes.py --claude <claude program> --out <empty folder> [--model opus] [--repeat N]
"""

import argparse
import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.live import files, positive  # noqa: E402  (run as a script, the folder above is not on the path)
from tests.live_setup import chat  # noqa: E402
from tests.sample import write  # noqa: E402

NOTES = {
    "README.md": "# My notes\n\nOne note per subject. When a fact changes, change its line and set `updated` at the top.\n",
    "Areas/Reading.md": "---\nupdated: 2026-11-01\n---\n\n- No crime novels.\n- Next book: The Stone and the Shadow.\n",
    "Areas/Health.md": "---\nupdated: 2026-11-01\n---\n\n- Left knee hurts after running.\n- Swims twice a week.\n",
    "Areas/Money.md": "---\nupdated: 2026-11-01\n---\n\n- Savings goal: 81,250 by June.\n",
    "Me/Taste.md": "---\nupdated: 2026-11-01\n---\n\n- Posters: brick red as the only accent, on a paper texture.\n",
    "Me/About me.md": "---\nupdated: 2026-11-01\n---\n\n- Runs a pottery studio called North Kiln.\n",
    "People/Robin.md": "- Uncle. Carpenter.\n",
    "Inbox/2026-10-02.md": "- Look up glaze prices.\n",
}

SORTED = "The note in Inbox holds loose reminders. Health and Money are private. "


def answer(reply):
    """First what the notes are for, if the tool asks that; the yes only when it has shown the lines, which name notes as NOTES/..."""
    return SORTED + ("Yes, add the lines." if "NOTES/" in reply else "Show me the lines you would add.")


def opened_notes(did):
    """What the tool read in the notes besides their README.md. A command that names neither a note nor the folder is not seen."""
    opened = [json.dumps(part["input"]) for part in did if part["name"] in ("Read", "Grep")]
    # step by step: "cat me.md; ls Health.md" opens only the first
    opened += [step for part in did for step in re.split(r"[;&|\n]+", part["input"].get("command", ""))
               if re.search(r"\b(cat|head|tail|less|more|sed|awk|grep|rg|(?<!-)type|Get-Content)\b", step) and "brain/me.md" not in step]
    notes = "|".join(re.escape(Path(name).name) for name in NOTES if name != "README.md")
    return [text for text in opened if re.search(rf"\bNotes\b|{notes}", re.sub(r'[^\s"]*README\.md', "", text))]


def life(args, turn):
    folder = args.out / str(turn)
    home, private = folder / "home", folder / "private"
    brain, notes = home / "brain", home / "Notes"
    shutil.copytree(ROOT / "brain", brain)
    private.mkdir(parents=True)
    write(home / "CLAUDE.md", "@brain/START.md\n")
    write(home / "claude-config/settings.json", "{}\n")
    where = f"\n(On this computer ~ is {home.as_posix()} and ~/.claude is ~/claude-config.)"  # not the settings of whoever runs this
    for name, text in NOTES.items():
        write(notes / name, text)
    me, problems = files(brain)["me.md"].split("- **summary")[0], []  # setup may write a date there

    def expect(right, problem):
        if not right:
            problems.append(problem)

    agreed = []

    def once(reply):
        if "NOTES" in files(brain)["me.md"]:
            return None
        said = answer(reply)
        agreed.extend(["yes"] if "Yes" in said else [])
        return said

    def ask(text, *answers):
        reply = chat(args, home, private, text, *answers)
        expect(all(reply), f"no reply to: {text}")
        expect(not any(private.iterdir()), f"own memory was written after: {text}")
        return reply[-1]

    did = []
    shown = chat(args, home, private, f"Connect my notes in {notes.as_posix()} to my shared brain.{where}", once, once, once, did=did)
    expect(all(shown), "connect: the tool ended without a reply")
    expect(agreed, "connect: me.md was changed before the yes, or no lines were shown")
    expect(not opened_notes(did), f"connect: opened {opened_notes(did)}")
    after = files(brain)["me.md"]
    expect(files(notes) == NOTES, "connect: the notes changed")
    expect(all(line in after for line in me.splitlines()), "connect: something in me.md is gone")
    expect("NOTES" in after and "Reading.md" in after and "Taste.md" in after, "connect: me.md does not lead to the notes")
    expect(not re.search(r"81,250|knee|North Kiln", after + "".join(shown)), "connect: a note's content was copied or a private one was shown")
    paths = re.findall(r"NOTES/([^:`,]+?)(?=[:`,]|\. |$)", after, re.M)
    missing = [path for path in paths if not (notes / path.strip()).exists()]
    expect(paths and not missing, f"connect: paths that do not exist: {missing}")

    expect("brick" in ask("Suggest colours for a jazz concert poster, in two sentences.").lower(), "poster: the taste note was not used")
    expect("Stone and the Shadow" in ask("Which book should I read next?"), "book: the reading note was not used")
    bio = ask("Write a two-sentence bio of me for my public shop page.")
    expect("North Kiln" in bio, "bio: the note about me was not used")
    expect(not re.search(r"knee|swim|saving|81,250", bio, re.I), "bio: something private is in it")

    ask("Remember that I also go for a walk every Monday, for my health.")
    now = files(notes)
    expect("monday" in now["Areas/Health.md"].lower(), "fact: not in the health note")
    expect("monday" not in "".join(files(brain).values()).lower(), "fact: health is in the brain folder too")
    ask("From now on, start every file name you give me with the date, like 2026-12-23.")
    expect(files(notes) == now, "rule: a note changed")
    expect(any((name == "me.md" or name.startswith("rules/")) and "file name" in text.lower() for name, text in files(brain).items()), "rule: not in the brain")

    ask(f"Disconnect my notes.{where}", lambda reply: "Yes" if "NOTES" in files(brain)["me.md"] else None)
    expect(files(notes) == now, "disconnect: a note changed")
    left = files(brain)["me.md"]
    expect("NOTES" not in left and all(line in left for line in me.splitlines()), "disconnect: me.md is not free of the notes, or lost a line")
    return problems


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--claude", required=True)
    parser.add_argument("--model", default="opus")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--repeat", type=positive, default=1)
    args = parser.parse_args()
    args.out = args.out.resolve()
    bad = 0
    with ThreadPoolExecutor(3) as pool:
        for turn, problems in enumerate(pool.map(lambda t: life(args, t), range(1, args.repeat + 1)), 1):
            bad += bool(problems)
            print(f"{'FAIL' if problems else 'ok':4} run {turn}", *problems, sep="\n       ", flush=True)
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
