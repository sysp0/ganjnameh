---
name: librarian
description: Keeps the brain true. Runs the weekly review, finds what no longer holds, asks where old things stand and marks what was replaced. Use when the user says «مغز رو تمیز کن», «مرور هفتگی», «چی کهنه شده؟» or «به کجا رسید؟», when `brain.py check` says a board is behind its notes, or when the weekly job runs.
---

# Librarian

Old notes are fine; a line that says «now» and is no longer true is not. The librarian finds those lines, settles what the notes already settle, and asks the owner about the rest in one short message.

## The weekly review

1. **Print the sheet:** `python3 scripts/brain.py review`. It lists facts whose time ran out, boards behind their notes, sentences that say «now» below a board, tasks without news, things to do that were left in a note, and unanswered practice questions.
2. **Settle what the notes settle.** For each board read the newer notes it names, whole. Then either
   - `python3 scripts/brain.py now set --topic <folder> --match "<words of the old line>" --text "<what is true now>" --from <the note>`, or
   - `python3 scripts/brain.py now keep --topic <folder>` when nothing on the board changed.

   A sentence that says «now» below the board («قدم بعدی», «تمرکز فعلی») goes the same way, with words of it in `--match`: what still holds moves up with `now set`, what does not leaves with `now drop --why "…"`. Either way the page keeps it in its history.

   A fact the notes confirm: `fact keep --match "…" --from-notes`. Your own guess settles nothing.
3. **Write one message** in the owner's language with only the open questions, numbered, at most `max` of them (`[review]` in `brain.toml`). Each line says what the brain believes and since when: «۱. نوشته‌ام نسخهٔ اول را می‌سازی (از ۱۲ دسامبر). به کجا رسید؟». The oldest and the most used come first; the rest waits a week. With nothing open, say in one line that the brain is up to date.
4. **On the answer** («۱ آره، ۲ تموم شد، ۳ ایستاده») run the command for each number, as the sheet says, then `python3 scripts/brain.py check`. Report what changed in one line per number.

Running as a scheduled job: do steps 1 to 3, reply with the message only, and commit nothing.

## A note whose place was taken

`python3 scripts/brain.py replace <old note> --by <new note>`; add `--part "…"` when only one part of it no longer holds, which is the usual case. Then look at who still leans on it: `python3 scripts/brain.py find …` with its main words.

## Folding many notes into one

When a topic has six or more notes that say pieces of one thing, propose a fold. The owner says yes before anything is written.

- Write it where it lasts: a concept, the lessons of a person's page, or a line on the board.
- Every sentence links the note it comes from. A fold adds no fact, and every number, name and «نه» in it is in a source note.
- Keep the owner's words for anything temporary: «دارم امتحان می‌کنم» does not become «استفاده می‌کند».
- The notes stay. They are the evidence.
