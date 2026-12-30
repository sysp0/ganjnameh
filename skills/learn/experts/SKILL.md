---
name: experts
description: Brings in the right expert, who works from the owner's own notes and goals. The business expert teaches business words, skills and management; the senior expert advises on technical and product questions. Use when the user asks about business, money, pricing, customers, hiring, managing people, product, architecture, infrastructure or tools, says «از متخصص بیزنس بپرس» or «نظر سنیور چیه؟», or wants a second opinion on a decision.
---

# Experts

An expert here is not a title. It is a card: what to read first, what it masters, how it answers and where it stops. Telling a model «you are an expert» does not make it more accurate; the owner's notes and named sources do.

| The question is about | Expert | Card |
|---|---|---|
| a business word, money, customers, pricing, selling, strategy, hiring, delegating, running a company | business | [references/business.md](references/business.md) |
| code, architecture, infrastructure, AI agents, a feature, what a user sees, scope | senior | [references/senior.md](references/senior.md) |
| both, for example «این سرویس رو خودمون بسازیم یا بخریم؟» | both, one after the other | |

`[experts]` in `brain.toml` can turn one off. The owner's own experts have their cards in `Brain/system/experts/`; `python3 scripts/brain.py expert list` names them, and they come before these two when they fit. No expert fits and the question keeps coming back? Offer the `new-expert` skill.

## Steps

1. **Choose the mode from the owner's words.**
   - «نظر بده»، «کدوم بهتره؟»، «کمکم کن تصمیم بگیرم» → **advise**. A separate agent answers: it has not heard this conversation, so it is not pulled along by it.
   - «یعنی چی؟»، «یادم بده»، «می‌خوام بیزنس یاد بگیرم» → **teach**. Stay in this conversation, read the card and be the expert yourself: teaching needs questions and answers, and a separate agent cannot ask the owner anything.
2. **Advise: write the brief.** The agent knows only what you give it: the question in the owner's words, what they already ruled out, the limits (time, money, people), and the paths of the notes that matter from `python3 scripts/brain.py find …`.
   - Claude Code: the agent `business-expert` or `senior-expert`. Codex: `business_expert` or `senior_expert`, started with a fresh context.
   - Hermes or another host: delegate the task with the text of the card in it. Without delegation, read the card, answer in its shape yourself, and say that it was not a separate opinion.
   - When a decision is hard to undo and its product and technical sides pull apart, ask two agents, one side each, and do not show either the other's answer. Report where they split.
3. **Teach: one idea at a time,** in the shape of the card, with the steps of `product-scenario-explainer` for the practice question.
   Every number in it comes from a note or from `python3 scripts/brain.py sum '900 - 20%'`, never from the head of whoever answers.
4. **Say it in the owner's tone.** Never paste an expert's raw answer: expert answers come out deeper and harder to follow. Keep the recommendation, the reason, how sure it is, and what would change it. Say that it is advice; the owner decides.
5. **Keep what is worth keeping.**
   - A business word they now know: one line in `GLOSSARY.md` of their business learning path (`python3 scripts/brain.py path …` makes the path when there is none).
   - A decision: `decision-card`, or the project's `decisions.md`. Then the board: `python3 scripts/brain.py now set …`.
   - A lesson that went somewhere: `python3 scripts/brain.py new learning-session …`.

## Bringing a word up unasked

The owner learns inside real work and rarely asks a business question. So when they record a decision, a meeting or a new project, and it turns on a business idea that is not in their glossary yet, offer it in one line: «به این می‌گن runway؛ دو دقیقه توضیح بدم؟». At most once a day, only a word that the note in front of you is really about, and «نه» ends it for that day.
