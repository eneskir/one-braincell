# How it works

Your tools read two short files at the start of every chat. These say where your rules are, when to open them and when to save something new. There is nothing else to it: the text does all the work.

## The files

`START.md`, `SAVE.md`, `CARE.md` and `SETUP.md` belong to the brain, and an update replaces them. All other files are yours, and an update never replaces them.

| File | What it holds | When a tool reads it |
|---|---|---|
| `START.md` | how to use the brain | in every chat |
| `me.md` | what is true everywhere, and one line per topic | in every chat |
| `SAVE.md` | how to save | when it saves something |
| `CARE.md` | the summary, what you can do with the brain, checking the brain for problems, your taste, what a tool may do without asking, checking the tool's work | when you ask for one of them, and before visual work if the tool does not know your taste yet |
| `SETUP.md` | how to connect tools and notes, update, move and disconnect | when you ask for it |
| `rules/<topic>.md` | your rules and facts for one kind of work | when a task fits the topic |
| `projects/<name>.md` | where a project stands, what is next, its decisions and its own rules | when you work on it |
| `history/<month>.md` | what was added, changed or dropped, with the old wording | when you ask about the past, and for the summary |
| `noticed.md` | answers and guesses that are not rules yet | when you answer a question, and for the summary |
| `connections.md` | which tools are connected, and what was added to their settings | when you move or disconnect |

The folders appear when the first thing is saved in them. The files open in any text editor, and the brain folder can be inside an Obsidian vault.

## Notes you already have

Say "Connect my notes to my shared brain" and name the folder. Nothing is copied. `me.md` gets one line per note or folder that says when to open it, so each fact is still kept in one place, your notes. New facts about you go into those notes, and rules for your tools go into the brain. Notes you call private are opened only to answer you, provided the tool follows the text.

## What counts

Everything in a rules file or a project file counts now, unless it is marked as a draft, a plan, a quote or cancelled. A tool that uses a marked entry is told to say how it is marked. Old rules move to `history/`, so that no tool mistakes them for current ones.

What you ask in a chat comes first. Then come a project's own instruction files, then the brain. There are two exceptions. Tools are told that a project's files do not cancel the rule to ask before deleting, sending, spending or publishing, or any other limit you set on what a tool may do, and that they do not decide what is saved in the brain.

## The summary

Once a week, at the end of a reply, a tool asks in one line whether you want a summary. The summary lists what was saved, changed and dropped, what your tools have guessed about you, and what is next in each project. You answer by number. If some changes do not fit, the tool is told to offer you the rest, and to count them as seen only after you have seen or skipped them. Nothing runs in the background: the offer comes when you chat. "Every two weeks", "monthly" and "never" work as well.

## From an answer to a rule

- **Answers:** when you answer a question that could come up again, the tool notes it. The third chat with the same answer makes it a rule, and the tool tells you. A different answer starts the count again. All your answers in one chat count once. This never applies to permissions, such as permission to delete, send, spend, publish, install or change settings.
- **Guesses:** when a tool sees the same habit twice and you never mentioned it, it notes a guess in `noticed.md`, which you can open at any time. It is told to note nothing about health, money, beliefs or other people. You see the guess in the next summary. If you say yes, it becomes a rule; if you say no, the tool is told not to suggest it again.

## Checking

- **"Check my shared brain"** looks at the folder and at the instruction files that the tool loads for you: broken lines, contradictions, old or unclear rules, rules that every chat loads for no reason, passwords and dangerous permissions. You get at most ten findings, each with a suggested new wording, and choose by number.
- **"Check your work"** makes the tool go through its finished work point by point and correct what is wrong. **"Check it hard"** gives the work to a helper that did not do it and has it look for faults it can demonstrate. A tool without helpers says so and does this itself. Both cost extra, so they run only when you ask. "Always check my price quotes" makes the first check automatic for price quotes only.

## More things to say

- "What can I do with my shared brain?" You get at most three suggestions that fit what you did in the last week, each with a sentence you can say. "Can it remind me every morning?" gets an honest no: the brain is only text files, and nothing runs while no chat is open.
- "Remember: I take calls only on Tuesdays."
- "On Atlas, buttons have square corners. Only there."
- "I am stopping for today. The calendar page is done, the payment page is next."
- "Why did you do that? Quote the rule you read beforehand and name its file. Say if there was none."
- "Find duplicates and contradictions in my brain. Suggest fixes. Change nothing until I say yes."
- "I like this poster." The list of what you like starts empty and grows with the work you show. It is your default style: tools use it without asking and say so in one line. If you name another style for one project, it applies there only. A tool asks first only before a logo, a brand identity or a whole site, and once at the very beginning, when it does not yet know anything you like. The small model we tried skipped that first question.
- "Learn my taste: write three versions of this caption. I will pick one. Tell me the rule you see in my pick, and save it only if I agree."
- "Make me a card for ChatGPT about how I write: under 1,500 characters, with today's date and nothing private."

The last one is for chats that cannot open files on your computer: the normal chat of ChatGPT, Claude or Gemini, on the web or in their apps. They cannot use the folder itself.

## Good to know

- **Changing files by hand** is fine. An open chat sees the change at its next task that needs the file. Changes to `START.md` take effect only in a new chat. An open chat reads `me.md` again only on a later day, so it may not know a new topic until then.
- **A tool's own memory** can disagree with the brain. The brain asks tools to save in the folder instead, and they usually do. If one still saves in its own memory, you may be able to turn that memory off in its settings. Check first what happens to what it already holds.
- **Two tools at once** could overwrite each other's changes if they write to the same file in the same second. Even two different rules share files: the history of the month, and sometimes `me.md`. We tried to make this happen ten times and nothing was lost, but nothing guarantees that. To be sure, let one finish saving before the other starts.
- **Several computers:** the folder can be in a synced place such as OneDrive or iCloud Drive. We have not tried this. If the sync leaves a second copy of a file, the tools should show you the difference before they save.
- **A shared computer account** means shared rules. Don't connect tools there that others use too.
- **"Erase for good"** removes what you named from the whole folder, its history too. Old chats, backups and synced copies may still hold what you erased.
- **After you move the folder,** say "I moved my shared brain. Follow Move in C:/Users/you/brain/SETUP.md", with the new path. The tool checks each change before it updates `connections.md`. If it cannot confirm a change, it keeps the old path there and names the tool and file. Repeat the request once the file is available.
