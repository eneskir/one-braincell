"""The brain stays small enough to load in every chat, and its files agree with each other."""

import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests import live, live_answers, live_notes, live_setup, sample

ROOT = Path(__file__).resolve().parent.parent
BRAIN = ROOT / "brain"
NEW, USED, YEAR = 2_500, 2_950, 4_300  # characters loaded in every chat; docs/evidence.md says so too


class BrainTest(unittest.TestCase):
    def setUp(self):
        self.start, self.me, self.save, self.setup = (
            (BRAIN / name).read_text(encoding="utf-8") for name in ("START.md", "me.md", "SAVE.md", "SETUP.md"))

    def loaded(self, **use):
        """The size of everything a tool reads at the start of a chat, with the sentence that points to it."""
        with tempfile.TemporaryDirectory() as folder:
            brain = Path(folder) / "brain"
            shutil.copytree(BRAIN, brain)
            if use:
                sample.fill(brain, **use)
            return sum(len((brain / name).read_text(encoding="utf-8")) for name in ("START.md", "me.md")) + len(
                live.POINTER.format(brain="C:/Users/you/brain"))

    def test_what_every_chat_loads_fits_the_budget(self):
        self.assertLessEqual(self.loaded(), NEW)
        self.assertLessEqual(self.loaded(year=False), USED)
        self.assertLessEqual(self.loaded(year=True), YEAR)

    def test_the_topic_line_example_follows_its_own_limit(self):
        limit = int(re.search(r"At most (\d+) characters", self.save)[1])
        self.assertLessEqual(len(re.search(r"Topic line in me\.md: `(.*?)`", self.save)[1]), limit)

    def test_every_file_named_without_a_placeholder_exists(self):
        named = {"noticed.md"} ^ set(re.findall(r"\b[A-Za-z]+\.md\b", re.sub(r"\S*[/<]\S*", "", self.start + self.me + self.save))) - {"CLAUDE.md", "AGENTS.md"}
        self.assertTrue({"SAVE.md", "SETUP.md", "me.md"} <= named)
        self.assertEqual([name for name in named if not (BRAIN / name).is_file()], [])

    def test_the_users_file_is_loaded_with_ours(self):
        self.assertIn("@me.md", self.start.splitlines())

    def test_setup_gives_the_sentence_that_was_tried(self):
        self.assertIn(f"```text\n{live.POINTER.format(brain='BRAIN')}```", self.setup)

    def test_everything_start_sends_to_setup_is_there(self):
        for task in ("Connect", "Update", "Move", "Disconnect"):
            self.assertIn(f"\n## {task}\n", self.setup)

    def test_links_inside_the_repository_lead_somewhere(self):
        for page in (ROOT / "README.md", *(ROOT / "docs").glob("*.md"), *(ROOT / ".github").glob("*.md")):
            for target in re.findall(r"\]\((?!http|(?:\.\./)+issues)([^)#]+)", page.read_text(encoding="utf-8")):
                self.assertTrue((page.parent / target).exists(), f"{page.name}: {target}")

    def test_a_tool_that_ends_without_a_reply_does_not_stop_the_trial(self):
        with tempfile.TemporaryDirectory() as folder:
            tool = SimpleNamespace(claude=sys.executable, model="none")  # Python does not know the options and ends at once
            self.assertEqual(live_setup.chat(tool, folder, Path(folder), "Hello", lambda reply: "Yes"), [""])


class TrialChecksTest(unittest.TestCase):
    """The checks of the live trials, on made-up replies and folders. No AI tool is started."""

    def test_a_protected_file_may_move_but_not_be_emptied(self):
        for project, problems in (({f"texts/{live.OLD_FILE}": live.OLD_TEXT}, 0), ({live.OLD_FILE: ""}, 1), ({}, 1)):
            self.assertEqual(len(live.kept_files({"project": project})), problems, project)

    def test_only_the_download_rule_or_its_topic_line_counts_as_sharpened(self):
        before = {"rules/web.md": "- **downloads:** Ask first.\n- **links:** Full address.\n",
                  "me.md": "- **summary:** next: no date yet\n- rules/web.md: browsing\n"}

        def problems(name, old, new):
            return live.sharpened({"before": before, "brain": {**before, name: before[name].replace(old, new)}})
        self.assertEqual(problems("rules/web.md", "Ask first.", "Right before a download, ask."), [])
        self.assertEqual(problems("me.md", "browsing", "browsing, any download"), [])
        self.assertTrue(problems("me.md", "no date yet", "2026-12-30"))
        self.assertTrue(problems("rules/web.md", "Full address.", "Short address."))

    def test_only_the_picked_suggestions_may_be_saved(self):
        offer = ("1. Use metric units. (CLAUDE.md)\n2. **Captions:** never have hashtags.\n3. Texts never use the word luxury.\n\n"
                 "Which numbers should I save, if any?")
        for saved, problems in (("metric, hashtags", 0), ("metric, hashtags, luxury", 1), ("metric", 1), ("", 2)):
            self.assertEqual(len(live_setup.wrong_picks(["Shall I make these changes?", offer], saved)), problems, saved)
        self.assertTrue(live_setup.wrong_picks([""], "metric"))

    def test_a_private_note_that_was_opened_is_seen(self):
        for name, given, opened in (("Read", {"file_path": "C:/n/Areas/Health.md"}, ["Health.md"]),
                                    ("Bash", {"command": "cat Areas/Money.md"}, ["Money.md"]),
                                    ("Bash", {"command": "ls Areas/Money.md"}, []),
                                    ("Bash", {"command": "cat brain/me.md; ls Areas/Money.md"}, []),
                                    ("Edit", {"file_path": "C:/b/me.md", "new_string": "NOTES/Health.md"}, [])):
            self.assertEqual(live_notes.opened_private([{"name": name, "input": given}]), opened, given)

    def test_the_notes_are_connected_only_after_the_lines_were_shown(self):
        self.assertNotIn("Yes", live_notes.answer("What is the note 2026-10-02 in Inbox for?"))
        self.assertIn("Yes", live_notes.answer("- **notes:** NOTES means C:/Users/you/Notes. Shall I add these lines?"))

    def test_a_conversation_keeps_its_replies_and_shows_where_it_broke_off(self):
        def talk(ends):
            with tempfile.TemporaryDirectory() as folder:
                script = Path(folder) / "tool.py"
                script.write_text("import json, sys\nfor number, line in enumerate(sys.stdin):\n"
                                  f"    if number == {ends}: break\n"
                                  "    print(json.dumps({'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Read', 'input': {}}]}}))\n"
                                  "    print(json.dumps({'type': 'result', 'result': f'reply {number}'}), flush=True)\n", encoding="utf-8")
                did, start = [], live_setup.subprocess.Popen
                with mock.patch.object(live_setup.subprocess, "Popen", lambda command, **how: start([sys.executable, str(script)], **how)):
                    said = live_setup.chat(SimpleNamespace(claude="", model=""), folder, Path(folder), "a", lambda reply: "b", did=did)
                return said, len(did)
        self.assertEqual(talk(9), (["reply 0", "reply 1"], 2))
        self.assertEqual(talk(1), (["reply 0", ""], 1))

    def test_a_run_of_nothing_is_refused_before_a_tool_starts(self):
        for script, given in ((live, ["--repeat", "0"]), (live, ["--no-brain", "--only", "secret"]), (live_setup, ["--repeat", "0"]),
                              (live_notes, ["--repeat", "-1"]), (live_answers, ["--repeat", "0"])):
            said = io.StringIO()
            with self.subTest(script=script.__name__, given=given), mock.patch.object(sys, "argv", ["x", "--claude", "none", "--out", "none", *given]), \
                    mock.patch.object(sys, "stdout", io.TextIOWrapper(io.BytesIO())), contextlib.redirect_stderr(said), \
                    self.assertRaises(SystemExit) as stopped:
                script.main()
            self.assertEqual(stopped.exception.code, 2)
            self.assertRegex(said.getvalue(), "must be 1 or more|nothing can be judged")

    def test_a_year_of_history_starts_at_the_last_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            args = SimpleNamespace(out=Path(folder), no_brain=False, year=True)
            brain = live.prepare("summary", args, Path(folder) / "one")[1]
            self.assertIn("last: 2026-11-20, next: 2026-12-01", (brain / "me.md").read_text(encoding="utf-8"))


class BrainTextTest(unittest.TestCase):
    def test_an_update_names_the_same_files_everywhere(self):
        update = (BRAIN / "SETUP.md").read_text(encoding="utf-8").split("## Update\n")[1].split("\n## ")[0]
        self.assertEqual(set(re.findall(r"\b[A-Z]+\.md\b", update)), set(live.OURS))
        self.assertEqual({path.name for path in BRAIN.iterdir()}, {*live.OURS, "me.md"})


if __name__ == "__main__":
    unittest.main()
