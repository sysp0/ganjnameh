---
name: goal-keeper
description: Keeps the user's goals in the second brain and ties everything they learn to them, so they can see which topics are closest to their goals. Use when the user states, changes, or drops a goal («یه هدف دارم», «این هدف رو کنار گذاشتم»), asks where to spend time («این هفته روی چی وقت بذارم؟»), or asks whether something they are learning serves a goal.
---

# Goal keeper

Work goals live in `Brain/me/goals.md` (ids `G1`, `G2`, …) and personal goals in `Brain/personal/goals.md` (ids `P1`, …). A **topic** is a project, a learning path, or a person; its page carries `kind: topic` and two tags in its frontmatter:

- `goals: [G2]`: **direct**. Work on this topic is work on the goal itself.
- `goals_support: [G1]`: **support**. The topic helps the goal without being the goal.

`Brain/me/goal-map.md` is generated from those two things. It has one row per topic; a dated note inside a topic folder counts as that topic's activity, and a note outside any topic gets its own row when it carries a goal tag. Edit goals and tags through `scripts/brain.py`; the map is rebuilt for you.

## Commands

Run each from the repo root. Every command prints what it changed and what to do next.

| Need | Command |
|---|---|
| See goals, topics, and their tags | `python3 scripts/brain.py status` |
| Add a goal the user stated | `python3 scripts/brain.py goal add --title "…" --why "…" --sign "…" --priority 1 --horizon 2027-07` |
| Add a goal you are only suggesting | the same, with `--proposed` and without `--priority` |
| Change a goal | `python3 scripts/brain.py goal set --id G1 --priority 2` (also `--status`, `--horizon`, `--why`, `--sign`, `--title`) |
| Tie a topic or note to a goal | `python3 scripts/brain.py goal link --note Brain/work/learning/testing/Testing.md --goal G2` (add `--support` for support) |
| Remove a tie | `python3 scripts/brain.py goal unlink --note … --goal G2` |

A personal goal takes `--scope personal`. Status is one of: فعال، پیشنهادی، متوقف، رسیده، کنار گذاشته.

## Adding or changing a goal

1. **Get the four parts in the user's own words:** the goal, why it matters, the sign that it is reached, and the month they want it by. Ask for a missing part with one short question at a time. When the user has no answer yet, record «هنوز نگفته‌ام» and move on.
2. **Ask the priority** (۱، ۲ یا ۳) when two or more goals are active.
3. **Run the command.** A goal the user stated is `فعال`. A goal you inferred goes in with `--proposed` and stays out of their decisions until they say yes; then set it with `goal set --id … --status فعال --priority …`.
4. **A goal that ends** keeps its block: set its status to رسیده، متوقف, or کنار گذاشته, and add one dated line with the reason under «تاریخچه» in the goals file.
5. **Settle the facts the goal touches.** `goal add` and `goal set` print the facts that speak of the same thing; a new goal often makes one of them untrue («گلخانه فعلاً کنار است» stayed for weeks after the goal to build Golkhaneh). Ask the user about them now, in one message, then `fact retire` what changed and `fact keep` what holds. A goal is never copied into the facts.
6. **Keep the card true.** When an active goal is added, changed, or ended, update the «هدف‌های من» lines in `Brain/me/profile.md` and set its `updated` date; the check fails while the card is older than the goals.
7. **Finish** with `python3 scripts/brain.py check` until it prints `vault ok`.

## Tying a topic to a goal

For each topic, ask: would progress here be progress on the goal itself (direct), does it make that progress easier (support), or neither? Say your answer and its reason to the user in one sentence, and mark it as your reading until they agree. A topic with no tie is a valid answer; it shows at the bottom of the map so the user can decide about it.

## Answering «روی چی وقت بذارم؟»

1. Run `python3 scripts/brain.py map`, then read `Brain/me/goal-map.md` and `Brain/me/goals.md`.
2. Answer in the plain Persian of `AGENTS.md`: the top two or three topics, why each is close (direct or support, to which goal), and the nearest deadline among the goals. Shape the advice to how the user learns, as the facts under «یادگیری» in `Brain/me/facts.md` describe it. Someone who learns inside the work gets the task to go deeper in, not study hours; with no such fact, ask how they like to learn.
3. Point out one mismatch when the map shows one: a close topic with no recent dated note, or an untied topic that holds most of the recent notes.
4. End with one concrete suggestion for this week. The choice stays with the user.

## Answering «این به هدفم ربط داره؟»

Name the goal it serves and whether the tie is direct or support, or say plainly that it serves none of the current goals. Offer to record the tie with `goal link`.
