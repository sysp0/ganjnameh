---
name: fact-keeper
description: Keeps the facts about the user in the second brain, so any AI can know them, each with a source and a date. Use when the user says «اینو دربارهٔ من یادت باشه», corrects something about themself («دیگه این‌طور نیست»), asks «چی از من می‌دونی؟», or when a conversation reveals a lasting preference, role, or principle of theirs.
---

# Fact keeper

A **fact** is one lasting sentence about the user that changes how an AI should work with them. Facts live in three files:

- `Brain/me/profile.md`: the profile card, read first by every AI. It holds confirmed facts only and stays under sixty lines.
- `Brain/me/facts.md`: every work and general fact, grouped by heading.
- `Brain/personal/facts.md`: facts about life outside work, read only in a personal conversation.

A fact line is a full first-person sentence that makes sense alone, followed by its source and the date it is known from:

```markdown
- سارا مدیر محصول تیم ماست و هر چه از او یاد می‌گیرم در مغز دوم ثبت می‌کنم. (گفتهٔ خودم، 2026-01-10)
```

`scripts/brain.py` writes that line, its date, and the file's `updated` field for you.

## How long a fact holds

A fact holds for a time that fits what it is about, counted from the last date in its line:

| What the fact is about | Holds |
|---|---|
| a task or a focus of these days («کار فعلی», «یادگیری») | دو هفته |
| a tool in use | سه ماه |
| a way of working, how the user writes | شش ماه |
| employer, role, team, where they live, direction, how to talk to them | یک سال |
| a name, past jobs, what already happened | همیشه |

Each heading of the facts file names its time in a line «اعتبار هر خط: …», so a fact filed under the right heading needs nothing more. When one fact differs from its heading, pass `--valid` with one of دو هفته، یک ماه، سه ماه، شش ماه، یک سال، همیشه; its line then carries «؛ اعتبار …» itself.

When its time is over, `fact review` moves the line to the heading's waiting list, such as «کار فعلی، منتظر تأیید». A waiting line is not today's truth: say «تا <its date> این‌طور بود».

A goal is not a fact: it lives only in the goals file. A fact never restates a goal; it may name one («برای هدف G3 …»).

## Commands

| Need | Command |
|---|---|
| See every fact and its heading | `python3 scripts/brain.py fact list` |
| Add what the user said | `python3 scripts/brain.py fact add --heading "اصول و روش کار" --text "جمله" ` |
| Add a fact that holds for another time than its heading | the same, with `--valid "یک ماه"` |
| Add a fact taken from a note | the same, with `--source "از [name](relative link)"` |
| Add your own inference | `python3 scripts/brain.py fact add --proposed --text "جمله"` |
| The user confirmed an inference | `python3 scripts/brain.py fact confirm --match "چند کلمه از جمله" --heading "…"` |
| A fact stopped being true | `python3 scripts/brain.py fact retire --match "چند کلمه از جمله" --replaced-by "چیزی که الان درست است"`, then `fact add` the new one |
| The user says a fact still holds | `python3 scripts/brain.py fact keep --match "چند کلمه از جمله"` stamps today's date and takes it off the waiting list; add `--heading "…"` when it belongs under a heading whose lines hold longer |
| New notes show a fact still holds | the same, with `--from-notes` |
| The weekly review | `python3 scripts/brain.py fact review` |

A personal fact takes `--scope personal`. `--heading` is an existing heading of the file; a wrong one makes the command list the valid ones. `--match` is text found in exactly one fact line; it ignores how the Persian is typed, so type it with plain spaces and no half-space.

## Steps

1. **Run `fact list`** and look for an existing line on the same subject.
2. **Sort the candidate.** It is a fact when it is about the user, lasts beyond this task, and would change an AI's behavior. A goal goes to `goal-keeper`. A task, a project status, or knowledge about a topic belongs in a note; hand it to `brain-capture`. Sensitive data (ID numbers, bank details, passwords, medical details) stays out of every file; tell the user it was left out.
3. **Pick the side.** Work, tools, learning, and how to talk to the user are `work`. Life outside work is `personal`.
4. **Run the command.**
   - The user said it or decided it: `fact add` with the default source `گفتهٔ خودم`, or `--source "تصمیم خودم"`.
   - You inferred it from their behavior or a note: `fact add --proposed`, then ask the user to confirm it in one short question. On their yes, `fact confirm`.
   - It contradicts an existing line: `fact retire` the old line first, then `fact add` the new one. Retired lines stay under «تاریخچه».
   - It answers an item under «هنوز نمی‌دانیم»: delete that numbered item from the file.
5. **Settle what the command lists.** `fact add` prints the facts and goals that speak of the same thing. Adding a new line does not prove an old one is stale: when a listed fact may still hold, ask the user in one message which of them still hold, and retire only the ones they say changed. A listed fact the new one clearly replaces is retired now. When the new line only restates a listed goal, retire it and leave the goal.
6. **Keep the card true.** When the change touches who the user is, their current work, how to talk to them, or a boundary, edit the matching line of `Brain/me/profile.md` and set its `updated` date.
7. **Verify.** Run `python3 scripts/brain.py check` until it prints `vault ok`, then tell the user in one sentence what you recorded.

## The weekly review

Facts go stale without anyone saying so, and the user does not want to be asked about them in passing. So one scheduled turn a week asks once for all. The `librarian` skill runs it: its sheet, `python3 scripts/brain.py review`, holds these facts together with the boards and the tasks. The steps here are for the facts alone.

1. Run `python3 scripts/brain.py fact review`. It moves every fact that outlived its time to a waiting list and prints a sheet: A, the facts waiting for the user's yes, numbered; B, the facts about these days that this week's notes and goals speak of.
2. Do what the sheet says: read each fact against the notes listed under it, `fact keep --from-notes` what they confirm, and run `fact review` again.
3. Send the user one short Persian message. Number it exactly as part A of the last sheet, with your reading beside a fact the notes contradict; add a fact of B only when a note shows it changed. With nothing open, one line saying the facts are up to date.
4. The user answers in their own time, like «۱ آره، ۲ نه، الان …». Run `fact review` again for the same numbers, then `fact keep`, or `fact retire` and `fact add`, for each answer.

Outside this review, never ask whether a waiting fact still holds.

## Answering «چی از من می‌دونی؟»

Read the card and run `fact list` (add `--scope personal` only when the question is personal). Answer in plain Persian, grouped the way the headings are, and say which lines are still «پیشنهادی». Close by asking one item from «هنوز نمی‌دانیم».

## Splitting a file

When a facts file passes about two hundred fact lines, move its largest heading into its own file beside it and leave a one-line pointer under that heading.
