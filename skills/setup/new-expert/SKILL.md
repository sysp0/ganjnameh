---
name: new-expert
description: Builds the helper the owner needs out of a sentence or two, an expert to ask or a skill for steps that repeat, and connects it to Claude Code, Codex and Hermes. Use when the user says «یه متخصص … می‌خوام», «یه ایجنت بساز که …», «هر هفته … رو برام انجام بده», asks the same kind of question again and again without a fitting expert, or wants to change or remove a helper they made.
---

# Build a helper

The plugin brings a business expert and a senior expert. Everything else belongs to the owner: it lives in their vault, and no update touches it.

| What they need | What it is | Where it lives |
|---|---|---|
| someone to ask: «یه متخصص تغذیه می‌خوام» | an **expert** | `Brain/system/experts/<name>.md` |
| steps that repeat: «هر وقت فاکتور فرستادم ثبتش کن» | a **skill** | `Brain/system/skills/<name>/SKILL.md` |
| steps at a fixed time: «هر شنبه گزارش بده» | a skill, and a job of Hermes that runs it | the same, and `hermes cron create` |

## Steps

1. **Look at what is there:** `python3 scripts/brain.py expert list` and `python3 scripts/brain.py skill list`. When the owner asked for a helper in so many words, build it, also when it overlaps with one that is there; say in one line what the other one already covers. Only when the idea is yours, first offer the smaller step: one line added to a helper they have.
2. **Ask, one at a time,** with a suggestion from their notes each time. Stop as soon as you can fill the draft; two questions are often enough.
   - Expert: which two or three real questions will you ask it? What should it read first: which notes, which site, whose books? What may it never decide?
   - Skill: tell me the last time you did this, step by step. What do you have in your hand at the end? What goes wrong?
3. **Make the draft.**
   - `python3 scripts/brain.py expert add --name <latin-name> --title "…" --about "<one phrase>"`
   - `python3 scripts/brain.py skill add --name <latin-name> --title "…" --about "<one phrase>"`

   Replace each [bracketed placeholder] with what they said. A field without a named source is a guess; say that in the text. A grand title adds nothing: sources, questions and limits make the difference.
4. **Show it,** and after their yes run `python3 scripts/brain.py sync`. It connects the helper to every tool.
5. **Try it** on one of their real questions or on the last real case, in this conversation: read the card or the skill and follow it. Compare the result with what the notes say. Change the draft, not the answer.
6. **A fixed time?** With Hermes: `hermes cron create "<schedule>" "<what to do>" --name <latin-name> --skill <latin-name> --workdir <vault> --deliver telegram`. Show the line first.
7. `python3 scripts/brain.py check`, then say how to call it: the sentence they will use.

## Money, health and law

An expert on these explains and prepares questions; it does not decide. Its card says that numbers and rules are looked up before they are stated, and when a real professional has to be asked.

## Good for others too?

Point the owner to the plugin's CONTRIBUTING.md. Nothing leaves their vault unless they send it.
