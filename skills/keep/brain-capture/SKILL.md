---
name: brain-capture
description: Files anything the user wants kept into the right place in the second brain and links it there. Use when the user says «اینو ثبت کن», «یادداشت کن», or «بذار تو مغزم», shares a text, link, file, or voice transcript to keep, sends a YouTube link, or asks to tidy the inbox («ورودی رو مرتب کن»).
---

# Capture: from raw input to a linked note

The user never needs to know the folder layout. `scripts/brain.py` creates the note in the right folder and links it from the right index; you choose the kind and write the words. Ask the user only when you cannot tell whether something is work or personal.

## Steps

0. **Take the message apart:** `python3 scripts/brain.py hear '<the message>'`. A voice message often holds a note, a task, a date and an idea at once; go through every line it prints, and count the lines again before you answer.
1. **Read the input whole.** Open the file, fetch the link, or read the pasted text or transcript. When the user talks about a page, a product or a design, look at the thing itself before you write what you make of it. For a PDF, `pdftotext "file.pdf" -` prints its text. For a YouTube link, follow «YouTube links» below. When a file cannot be read with the tools you have, leave it in the inbox with one line in `inbox.md` saying which tool is missing; a note is written only from content you have read. Done when you can say in one Persian sentence what it is and why the user would want it later.
2. **Pick the side.** Work is the job, the product, the team, and professional learning. Personal is life outside work. The user's own word decides. When the input does not settle it, ask once: «این کاریه یا شخصی؟».
3. **Pick the kind** from the routing table. When a row names another skill, hand the input to that skill and stop here.
4. **Pick the goal.** Run `python3 scripts/brain.py status`. A note inside a project or a learning path inherits that topic's goals, so pass `--goal` only for a note outside a topic (`work-note`, `personal-note`) or one that serves a different goal than its topic. Leave it out when the input serves no goal.
5. **Create the note** with the command from the table. `--slug` is the file name, two to five English words that say what the note is (`first-price`), so its path can be typed and sent anywhere; `--title` is the note's title in the user's language; `--summary` is one sentence for the index saying what it is and how it relates.
6. **Fill the note.** Read the file `new` made whole first; some tools refuse to write over a file they have not read. Replace every `[bracketed placeholder]` in the plain Persian of «زبان و لحن» in `AGENTS.md`; write «ندارد» where a section has nothing. Keep what the source says apart from «برداشت من». Add the original at the end: pasted text verbatim in a collapsed callout `> [!quote]- متن اصلی`; a file moved into an `assets/` folder beside the note (a file over 5 MB goes to `local-only/`, and the note records its name).
6b. **Say what it changes,** once the note is filled; until then `check` stops at its placeholders. `new` ends by printing the topic's board «وضعیت امروز». You have just read the note, so you know best: `now set --topic … --match "…" --text "…" --from <the note>` for a line it makes untrue, `now set` without `--match` for something new that holds today, or `now keep` when nothing changes. The note waits at every topic it speaks of that you named with `--about <folder>`; `new` also lists other boards that speak of something like it. When `now set` lists pages that still say the old thing, mark those with `replace`. When the note takes the place of an older one, or of a part of it: `replace <old> --by <new>` with `--part "…"`.
7. **Harvest.** Pass each thing the user said to do to `task-keeper`, each lasting fact about the user to `fact-keeper`, and each thing a named person taught to `mentor-log`.
8. **Clear and verify.** When the item came from the inbox, remove its line from «منتظر مرتب‌شدن» in `Brain/inbox/inbox.md`, and delete its inbox file once the note holds its text verbatim (a file such as a PDF is moved to `assets/`, as step 6 says). Run `python3 scripts/brain.py check` until it prints `vault ok`.
   - **When check reports a stale generated map** (for example «goal map out of date»), run the named rebuild command (`python3 scripts/brain.py map`), then run check again. Do not edit the generated file by hand; the map is rebuilt from the goal notes.
   - **Write note bodies with the file-writing tool, not a shell heredoc.** Persian text that contains zero-width non-joiner characters (ZWNJ, U+200C) can be stopped by the shell-command filter. The write then fails and nothing is saved. The file-writing tool takes the same text without that problem. Read the note back after writing.
9. **Report** in the order `AGENTS.md` sets: name the note with a relative link, and say which goal it serves or that it serves none.

## Routing

A row in the vault's own `AGENTS.md`, under «My own rules», wins over this table.

| The input is | What to run |
|---|---|
| Something a named person taught, said, or decided | `mentor-log` skill |
| A lasting fact about the user | `fact-keeper` skill |
| A goal, or a question about where to spend time | `goal-keeper` skill |
| An idea for a LinkedIn post | `linkedin-post` skill |
| A question about how a product behaves | `product-research-log` skill |
| Something to be done, or an idea to do something | `task-keeper` skill |
| A question about business, product or technology to answer, not to keep | `experts` skill |
| Material for an existing project | `python3 scripts/brain.py new project-note --project <folder> --slug <english-words> --title "…" --summary "…"` |
| A new thing the user starts learning, with no learning path yet | `python3 scripts/brain.py path --name product-thinking --title "…" --why "…" --goal G3` (`--support G2` for a support tie), then one of the two rows below |
| An article, file, or source for a learning path | `python3 scripts/brain.py new learning-note --topic testing --slug <english-words> --title "…" --summary "…"` |
| A session in a learning path (explaining, practising) | `python3 scripts/brain.py new learning-session --topic testing --slug <english-words> --title "…" --summary "…"` |
| A work note with no project yet | `python3 scripts/brain.py new work-note --slug <english-words> --title "…" --summary "…"` |
| Anything personal | `python3 scripts/brain.py new personal-note --slug <english-words> --title "…" --summary "…"` |

`--project` and `--topic` take a folder name; a wrong name makes the command list the valid ones. When three notes in `Brain/work/notes/` share a topic, propose a project or a learning path for them.

## YouTube links

A bare YouTube link means «ثبتش کن». The user wants a short note: what the video is about and its key points, not a full write-up.

1. Run `python3 scripts/brain.py youtube "<link>"`. It prints the title, channel, language and the timestamped transcript, Persian or English, and keeps the transcript in `local-only/youtube/` (outside git, reused for free on a second run). It asks Supadata's free plan, because YouTube refuses such requests from many servers. The first time it needs a key: its `error:` says where the owner gets one and where it goes.
2. When it prints `error:`, tell the user its reason in one Persian sentence and stop. A note is written only from a transcript you have read.
3. Run steps 2–9 above with these words in the note: «خلاصه» says in two or three sentences what the video is about and why it is worth keeping; «چه می‌گوید» holds three to seven key points, one line each, with the timestamp where it starts; «منبع» holds the title, channel, link and today's date. The video link is the original, so the transcript stays out of the note.

## Tidying the inbox

Run steps 1–8 for every file in `Brain/inbox/` except `inbox.md`. An item you cannot place stays, with one line in `inbox.md` saying what is unclear. Finish by telling the user where each item went.

## Boundaries

- A work note links to work, `me` and `system` notes; a personal note is reached from `Brain/personal/personal.md`.
- Tokens, passwords, database dumps, and real customer data stay out of the vault. When the input contains one, write the note without it and tell the user what you left out.
