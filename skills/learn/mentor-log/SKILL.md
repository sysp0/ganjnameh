---
name: mentor-log
description: Records what the user learned from a person in the second brain as a dated session note, the lessons it holds, and the questions it answers or opens. Use when the user says «از سارا یاد گرفتم» or «سارا گفت» (with any name), shares a voice transcript or notes from a talk with a colleague or mentor, or asks what they have learned from someone.
---

# Mentor log

Each person the user learns from has a folder `Brain/work/people/<name>/`: a page `<name>.md` (lessons, questions to ask, sessions) and `sessions/`, one dated note per conversation.

A **lesson** is something lasting the person gave the user: a principle, a rule, a mental model, a red line, or an experience worth reusing beyond this conversation.

## Steps

0. **Check for a repeat before filing.** A voice can arrive twice, or be re-sent with the same content. Search the person's `sessions/` folder for the same date and topic first (`ls` plus a grep on a distinctive word). If it is already filed, say so and stop; do not create a second note.
0b. **Get each speaker right, or mark it unknown.** A multi-voice message often mixes the person's words with the user's own dictation. Do not assign a voice to the person from its position alone. When it is not clear who spoke, write the attribution as a reading («احتمالاً …») and ask the user to confirm in one line.
1. **Read the person's page** for earlier lessons and open questions. For a person with no folder yet, create it:
   `python3 scripts/brain.py person --name "نام" --slug <the name in English letters> --role "نقش او برای کاربر"`. `--person` then takes either form.
2. **Create the session note.** The command makes the file from the template and lists it under «جلسه‌ها» on the person's page:
   `python3 scripts/brain.py new mentor-session --person سارا --slug <english-words> --title "موضوع گفت‌وگو" --summary "یک جمله: چه یاد گرفتم" --said ویس`
   `--said` is `ویس` or `پیام` when you have the person's own words, `جلسه` when the user wrote notes during a meeting, and `نقل من` when the user retells afterwards what the person said (the usual case for «سارا گفت …»). Add `--project marketing` when it belongs to a project, `--about <folder>` for each other topic it speaks of, and `--goal G2` for each goal it serves. The note then waits at the board of every one of them until you say what it changes there.
3. **Fill the note.** Replace every `[bracketed placeholder]`; write «ندارد» in a section that has nothing.
   - «حرف خودش»: the user's input pasted verbatim.
   - «برداشت من»: the user's own understanding, in their words.
   - «توضیح AI»: your additions. Your reading of an unclear remark stays here, worded as a reading. For a term with no concept in `Brain/work/concepts/` yet, explain it in the shape `AGENTS.md` sets: an everyday sentence, one scenario with a فرضی person, and «خلاصه در یک جمله».
   - «درس‌ها»: one plain Persian sentence per lesson, with why the person said it and where it applies in the user's work. Done when every distinct idea in the input is a lesson, a task, a question, or marked as context.
4. **Update the person's page.**
   - «درس‌ها»: one table row per lesson with the date, how it was said, a link to the session, and where it has been applied («هنوز جایی نه» until it has).
   - «سؤال‌هایی که باید بپرسم»: remove each question this session answered; add the new ones the evidence cannot answer.
   - «خلاصه»: rewritten to match. A next step is a task or a line of the board; the page has no section of its own for it, because nobody keeps that true.
4b. **The board and the tasks.** What comes out of a meeting is a task or a decision: file each task with `python3 scripts/brain.py task add --text "…" --topic <folder> --from <this note>` and write its number in «کارها و تصمیم‌ها». A box left in a note is a task nobody will see. `new` printed the boards this note waits at; settle each with `now set` or `now keep`.
5. **Carry results to their homes,** each linked back to the session:
   - a decision or agreement: the project's `decisions.md`, worded «توافق با [name]» with the date;
   - a lesson that several notes will lean on: a concept in `Brain/work/concepts/`, new or updated;
   - a principle the user adopts as their own way of working: the `fact-keeper` skill.
6. **Verify and report.** Run `python3 scripts/brain.py check` until it prints `vault ok`. Report in the order `AGENTS.md` sets, say which goal the lessons serve, and end with the one question most worth asking the person next.

Voice transcription, when the text is not already given, is in `references/voice-transcription.md`.

## Answering «از سارا چی یاد گرفتم؟»

Read the person's page and answer from «درس‌ها», newest first, each with its source link. No new note is created.

## A lesson about life outside work

File it with `brain-capture` as a personal note that names the person in its text. The person's work page stays free of links into `Brain/personal/`.
