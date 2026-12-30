---
name: product-scenario-explainer
description: Explains a product, business, or engineering concept from zero through a concrete scenario, checks whether the user can apply it, and records learning progress in the second brain. Use for requests like «بلد نیستم»، «از صفر با سناریو توضیح بده»، or «باز هم نفهمیدم» about a concept, and when the user wants to learn a whole field such as business or product («بیزنس رو یاد بگیرم»، «محصول فهمیدن») rather than one concept.
---

# از صفر با سناریو توضیح بده

The explanation follows «زبان و لحن» in `AGENTS.md`. This skill adds the scenario, the one-change check, and the record of what the user actually demonstrated.

## Steps

1. **Find the starting point.** Start at the level the user states. When the user names a whole field instead of one concept, do not explain the field: pick the one concept the current work touches (ask only if that is unclear), say which one it is, and run the steps for it. A field is learned one concept at a time, and each one needs its own check. Read the matching concept in `Brain/work/concepts/` and the latest linked session for the vocabulary already agreed, the behavior already established, and where the user stopped. When a product rule the example depends on is uncertain, check the owning source; open a separate `product-research-log` investigation when that check is more than a lookup.
2. **Tell one worked example.** Begin with one business goal in the setting the user asked about. Walk one concrete person from their situation to the decision and its result. Explain each term in everyday words at the point it is first used. Mark invented people, numbers, and timings as فرضی. Product terms and scope come from the source.
3. **Check with one change.** When the user wants to learn or asks for a check, keep the goal, the people, and the rule fixed and change exactly one fact. Write three separate lines in this order: the rule or deadline, the one changed fact, one short question about the result. Give the exact day and time when computing a deadline is beside the point. Ask for the reason only when you need it to judge understanding. Then stop and wait: the answer stays out of your reply and out of the note until the user has answered.
4. **Read the answer as evidence.** Name what the user applied correctly and the exact step that still needs work. A repeated question, a wrong prediction, or «نفهمیدم» points at the explanation: reread what they asked, find the first word or step they could not follow, and rebuild only that step more simply, with a little context first and the terms from `Brain/work/concepts/`. When two readings of their question would change the answer, ask one short clarifying question. After a repair, offer one small variation to see whether it worked.
5. **Before ending the turn,** confirm that the scenario and the question use the same rule, that only one fact changed, and that the note (when one is kept) says what the user has actually demonstrated.

## Recording a session

Record when the user asks for it or the topic already has a learning path.

- **Where.** One dated note per session, created and linked from its index by one command: `python3 scripts/brain.py new learning-session --topic testing --slug <english-words> --title "…" --summary "…"` for a learning path, or `python3 scripts/brain.py new project-note --project marketing --slug <english-words> --title "…" --summary "…"` for a project concept. Add `--goal G2` for the goal it serves, and link the note to the relevant concept.
- **Top.** «خلاصه» and «قدم بعدی» directly under the title, so the next session resumes from there.
- **Body.** The user's goal, the worked example, the one changed detail, the exact question, and the user's actual answer and reasoning. Until they answer, write «در انتظار پاسخ کاربر» and keep the same note open to resume.
- **Repairs.** For each explanation that failed: the likely cause in the explanation or in your reading of the question, the change you tried, and the effect you observed. Tie any remaining uncertainty to the specific step.
- **Progress.** A checklist item is ticked only by the user's own answer; an explanation you gave is not evidence that they have it.
- **Lookups.** Log every source lookup in the collapsed callout `> [!note]- مسیر کامل تحقیق`: the exact expression or source section, its purpose, and the result, including empty results, failures, and changes of direction.
- **Finish.** Run `python3 scripts/brain.py check` and fix what it reports. Tell the user which goal this learning serves, or that it serves none.

Change this skill only on observed feedback confirmed by a replay with a different scenario.
