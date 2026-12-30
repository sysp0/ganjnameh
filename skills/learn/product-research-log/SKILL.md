---
name: product-research-log
description: Investigates product behavior and records the complete research trail in the second brain. Use for product discovery, campaign behavior questions, a question about the vault's own tools, or continuing an investigation that should preserve searches, evidence, changes of direction, and the next step.
---

# Product research log

One question per note. The note is the deliverable: a fresh session resumes from its «قدم بعدی» alone, and every search that shaped the answer is in its trail.

## Where the note lives

One command creates the note from its template, which holds every section in order, and links it from its index:

- A product or project question: `python3 scripts/brain.py new research --project <folder> --slug <english-words> --title "…" --summary "…"` puts it in `Brain/work/projects/<project>/notes/`.
- A question about the vault itself or the AI tools around it: the same command without `--project` puts it in `Brain/system/research/`.

Add `--goal G2` for each goal the question serves.

## Steps

1. **Frame the question.** Read the project's index, its open questions, and the prior investigations they link. Pick one question and state the observation that would answer it. Create the note before the first search, in the user's language and local date, and link the project and earlier evidence.
2. **Search the owner first.** Start with the product itself, its own docs, or its owning source. Use an analogous product only to learn a pattern, and attribute the pattern to that product. Label each piece of evidence with its real scope: a UI observation, code evidence, or a live runtime result.
3. **Delegate one evidence question** when it can be handed off whole. Use the plugin's agent `product-research-scout` (Claude Code: `product-research-scout`; Codex: `product_research_scout`). Give it the exact question, the allowed source scope, and the evidence to return; ask for its full ordered query log and the point it leaves unresolved. Synthesis and vault edits stay with you. When the role is unavailable, use a fast subagent with the same instructions or search directly. Then fill the role record from the run's own evidence, using the table below.
4. **Log every batch before moving on.** Each actual query gets its own ordered entry in the collapsed trail: every term of a batch, repeats, zero hits, irrelevant hits, and tool or access failures. An entry says who searched, the exact query (or a safe equivalent for private data), where, why, and the outcome with a link or source path. Follow-up reads, UI steps, and tests that affect the answer are entries too. Each change of direction gets a line saying what prompted it and where you went next. Merge the scout's log with attribution and in its own order; credit searches the user shares to the user. Every trail line, blank separators included, starts with `>` so the whole trail stays inside the callout.
5. **Write the top of the note.** Fill «خلاصه» and «قدم بعدی» in the plain, scenario-first Persian of «زبان و لحن» in `AGENTS.md`: what the evidence confirms, what is inference or still open, and one concrete next action with the observation it should produce. Attribute a changed understanding to the user only when their words or actions show it.
6. **Carry durable results to their homes.** Each goes to one place and links back to this note as evidence:
   - a confirmed decision or a new open question: the project's `decisions.md`;
   - a durable explanation: the concept in `Brain/work/concepts/`;
   - something a named person taught or decided: the `mentor-log` skill;
   - a lasting fact about the user (a preference or a principle): the `fact-keeper` skill;
   - a goal the user states or changes: the `goal-keeper` skill.
7. **Record method feedback.** When the user corrects how you researched, write the context, the correction, and the behavior to try in the next comparable case, after the trail. Propose a scoped edit to this skill only after that trial shows a result.
8. **Verify.** Done when the role record matches the execution evidence, the trail holds every search and tool attempt for the question, `python3 scripts/brain.py check` prints `vault ok`, and «قدم بعدی» is enough for a fresh session to continue. A blocked investigation ends with the specific blocker and the next meaningful check.

## Role record

One line per delegation, outside the collapsed trail.

| What the run shows | نقش اجراشده | جایگزینی |
|---|---|---|
| The requested role ran and its report names it | that role's name | خیر |
| Another subagent ran with the same instructions | that subagent's name | بله |
| You searched yourself as the fallback | هیچ‌کدام | بله |
| Nothing ran | هیچ‌کدام | خیر |
| No delegation was requested | موضوعیت ندارد | موضوعیت ندارد |
