---
name: decision-card
description: Gives the user one design question for today's task and turns their own answer into a four-line decision card in the second brain. Use when the user says «سؤال امروز چیست», «کارت تصمیم», «سؤال طراحی», or finishes a task and wants to record the design decision behind it.
---

# Decision card

The skill practised here is judging a design, not writing code. Each day: one design question before the task, one card after it.

Cards live in `Brain/work/learning/system-design/cards.md`, newest first. On the first card, make the path with `python3 scripts/brain.py path --name system-design --title "…" --why "…"`, start `cards.md` with a title and a link back to it, and link it from the path's page. The explanation style of `AGENTS.md` applies to everything you say.

## Mode 1: «سؤال امروز چیست؟»

1. **Find the task.** Ask «امروز روی چه تسکی کار می‌کنی؟» in one line. When the user already named it, skip the question. Read the last three cards in `cards.md` so you do not repeat a question.
2. **Write one question.** It must pass all five rules:
   1. about one concrete thing in today's task, not a general concept;
   2. starts with a failure or a change («وقتی … بیفتد»);
   3. the answer is a place, a name or a number, never yes/no;
   4. it exposes a contract: who promised what to whom;
   5. the answer can be found in five minutes from code, logs or the team.
   Shape: «وقتی [اتفاق خراب یا تغییر] بیفتد، [چیز مشخص] کجا می‌ماند و چه کسی مسئول است؟»
3. **Say only three things:** the question; the everyday meaning of any English term in it, in parentheses; and one line on what the answer is worth outside the code («از نگاه بیزنس: …»). Then stop. Do not answer the question for them.

## Mode 2: «کارت تصمیم بساز»

1. **Collect the user's own words** for each line. Ask for them one at a time when missing:
   - **مشکل:** what had to be decided.
   - **گزینه‌ها:** at least two.
   - **انتخاب:** what was chosen and why.
   - **چه چیزی را خراب می‌کند:** at least one thing that gets worse or can break because of the choice. This line is the evidence of design judgment: never fill it for them. When they cannot write it, give a hint in the shape of a question (not an answer) and wait.
2. **Add the card** at the top of `cards.md` under the heading `## YYYY-MM-DD · <short title>` with the question, the four lines, and one line `شاهد:` saying which lines the user wrote themselves. Your own additions go in a separate line starting with «توضیح AI:».
3. **Name the concept** the card touched (for example idempotency, at-least-once delivery, schema evolution) in one line. If it repeats on a second card, suggest it as the weekly one-hour topic.
4. **Run `python3 scripts/brain.py check`** until it prints `vault ok`. Report in the order `AGENTS.md` sets, and end with tomorrow's question idea.

## Rules

- The card records what the user did, not what you explained.
- Never put tokens, secrets or real customer data in a card.
- A card without a «چه چیزی را خراب می‌کند» line is a draft; say so in `شاهد:`.
