---
name: task-keeper
description: Keeps the owner's task list in the brain, apart from ideas and from things only worth remembering, and lets a finished task update what the brain believes. Use when the user says «باید … رو انجام بدم», «یادم بنداز», «کارهام چیه؟», «… تموم شد» or «ولش کن», when a meeting note holds things to do, or when a brainstorm mixes tasks with ideas.
---

# Task keeper

## What is a task

Not everything in a brain is a task. Sort each thing with three questions: did the owner say to do it, does someone have to do it, and will there be a day when it is finished?

| It is | When | Where it goes |
|---|---|---|
| a **task** | three times yes | `task add --text "…"` |
| an **idea** | nobody said yes to it yet | `task add --idea --text "…"` |
| something to **remember** | nothing has to happen | a note, a fact or a concept |
| a **skill** to learn | it ends with practice, not with a date | the checklist of a learning path |

A meeting is the exception that proves it: people meet to decide and to act, so everything that comes out of a meeting is a task or a decision. A note that someone wrote to learn something may hold no task at all, and that is fine.

## Commands

- `python3 scripts/brain.py task add --text "…" --topic <folder> --from <note>`; `--due` only for a day the owner gave, in their own words: `--due 'پنج شنبه'`, `--due '13 دی'`, `--due 'دو هفته دیگه'`. The command does the counting, and says so when the words can mean two days. One task, one line, starting with the thing itself. When you are unsure whether they want it done, file it as an idea and say so.
- `python3 scripts/brain.py task list` (add `--topic <folder>` for one project).
- `task start --id T4` makes an idea a task, after the owner's yes. `task later --id T4 --due …` moves it, with a day in the same words.
- `task done --id T4 --result "…"`. Ask «نتیجه چی شد؟» when they only say it is done: the result is what the brain keeps. The command then prints the topic's board. Change the line the result makes untrue (`now set --match …`); this step is why the list is here.
- `task drop --id T4 --why "…"` when it is not needed any more.

## Where the list lives

`Brain/work/tasks.md`, unless the owner chose issues: `task where` says it, and `task where --to files`, `--to github:me/tasks` or `--to gitlab:group/project` changes it and takes the open tasks along. The commands stay the same; a task that is an issue is called I4 instead of T4.

- The brain itself is the simplest and works offline: your advice when they have no wish.
- Issues suit an owner who wants to see the list on a phone or share it. Say first that the text of each task then lives with that company; notes and personal tasks stay in the vault. The project has to be private, and the owner signs in once themselves: `gh auth login` or `glab auth login`. Make a private repository for it only after their yes.

## Reminders

A reminder belongs to a scheduler, not to this list. With Hermes, create a scheduled job with the date, the time and the owner's time zone, repeat the absolute date back to them, and put the task's number in its text. Without a scheduler, say so; do not promise a reminder.

## After a brainstorm

Go through the message once from top to bottom and sort every sentence with the table above. Show the result as one short list: tasks, ideas, decisions. File the original words in a note, so nothing is lost.
