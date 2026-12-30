---
name: setup-brain
description: Turns a folder into a second brain, step by step, and brings it into the owner's chat. Makes the vault, writes the profile card, connects Hermes and its weekly review, makes the first helper the owner needs, and ends with a real write-and-find test. Use when someone runs the plugin for the first time, asks to set up or connect their brain («مغزم رو راه بنداز»), wants to change those choices, or asks for the newest version («مغزم رو به‌روز کن»).
---

# Set up a brain

The plugin does the work; the owner answers short questions. Look first, ask one thing at a time with the answer you recommend, show what you will write, then write. A person who answers only «اوکی» ends with a working brain.

`<plugin>` below is `../../..` from the folder of this file. From step 2 on, every command runs inside the vault as `python3 scripts/brain.py …`.

## 1. Look

- `python3 --version` (3.11 or newer), `git --version`, `hermes --version`.
- Is there a brain here already (`Brain/` and `brain.toml`)? Then `python3 scripts/brain.py setup` lists what is done and what is open. Asked to set up the brain: do the open steps, in its order. Asked for one change: do only that.
- Do they already keep notes, in Obsidian or a plain folder? Leave them as they are. Offer to file things from there later, a few at a time.

## 2. The folder

An empty folder they opened you in is the vault: use it. Otherwise recommend a folder of its own in their home, for example `~/my-brain`. Then:

`python3 <plugin>/scripts/brain.py init <folder> --name "My Brain"`

It writes only files that are missing, so it is safe in a folder that already holds something. Offer `git init`, and a **private** remote only if they want a backup; before a first push check that the repository is private.

Say this in plain words, and do not soften it: the files stay on this machine. What an AI reads from them goes to the company that runs that AI, as with anything typed to it. With a local model nothing leaves. `local-only/` is never committed.

## 3. The owner

Four short questions, one at a time: who are you and what do you do; what are you working on these days; how should an AI talk to you; what must never be written down. Write the answers into `Brain/me/profile.md`, and each lasting one with `python3 scripts/brain.py fact add --heading "…" --text "…"`: «هویت و نقش» for who they are, «کار فعلی» for these days, «ترجیح های گفت وگو» for how to talk, «اصول و روش کار» for what is never written down. Inside a command type Persian with plain spaces; some hosts stop a command that holds a half-space. Then offer one goal through `goal-keeper`. An empty answer stays empty; never fill it in for them.

Then one choice: «کارهات کجا باشه؟ توی خود مغز، که ساده‌ترینه و بدون اینترنت هم کار می‌کنه؛ یا ایشوهای یه مخزن خصوصی توی GitHub یا GitLab، که با گوشی هم ببینی؟». Recommend the brain. `python3 scripts/brain.py task where --to files` writes the answer down; for issues, the `task-keeper` skill says what has to be true first.

## 4. Hermes, so the brain is in their chat

Ask once: «می‌خوای توی تلگرام یا یه پیام‌رسان دیگه هم باهاش حرف بزنی؟». On no, go on; everything else works without it.

Is this conversation already coming from the chat? Then 1 and 2 are done; do 3, 4 and 5 here. Many begin this way, and nobody else will tell them about the weekly message or ask for a name.

1. **Not installed?** `python3 scripts/brain.py hermes` prints the line of its own installer. Show it, and run it after their yes.
2. **The two things only they can do**, in their own terminal:
   - `hermes setup`, for the model. With Claude Code signed in on the same machine they choose Anthropic and need no second login. A single OpenRouter key is enough too: `hermes auth add openrouter --type oauth`, then `hermes model`. Any model that understands their language will do. With a small one keep its thinking on (`hermes config set agent.reasoning_effort medium`), and when they wonder whether it is good enough, `python3 scripts/brain.py exam` answers it.
   - `hermes gateway setup`, for the chat. For Telegram, choice 1 makes the bot with a QR code; its token passes once through the service of Hermes's makers. Choice 2 takes a token from @BotFather, typed into that prompt. A token never goes into this conversation, a note or a command line.

   Do not try Hermes out with `hermes -z …` before this is done: it leaves a helper running for ten minutes, and the chat cannot start beside it.
3. **Everything else is yours:** `python3 scripts/brain.py hermes --deliver telegram` shows what it would change: the working folder, the skills, the weekly review on Sundays at 18:00 (one short message with at most seven questions). After their yes, the same line with `--apply`. Their chat is not Telegram? Put its name there.
4. **Its name and character:** ask «اسم من رو چی می‌ذاری؟ و چطور باهات حرف بزنم؟», with two or three names you like for them. Write the answer into the lines «Name» and «Tone» of `hermes/SOUL.md`, then `python3 scripts/brain.py hermes --soul --apply`. The old file is kept beside the new one. In the chat Hermes itself asks them to allow this write, with a button, because the file decides how it behaves. Say so first: «الان ازت اجازه می‌خواد که اسم و لحنم رو بنویسم؛ تأییدش کن». Without their yes the name stays open; never write that file another way.
5. `hermes gateway restart`, and one message from the chat: «کارهام چیه؟». From inside the chat do not restart, it would cut this conversation: at the very end ask them to send `/new`, and from then on the new name answers.

## 5. The first helper

Ask: «توی چی هست که زیاد سؤال داری، یا هر هفته یه کار تکراری انجام می‌دی؟». With an answer, make it now with the `new-expert` skill, out of their own words. With none, tell them they can say it any day.

## 6. Prove it

File one real sentence they give you with `brain-capture`, find it with `python3 scripts/brain.py find …` in other words than they used, then run `python3 scripts/brain.py check`.

Then `python3 scripts/brain.py setup` once more. Whatever it still calls open gets asked now, each thing once; only a «نه» or an answer closes it. With Hermes, ask the same question from the chat. Say what worked and what was not tried, in five short lines at most and without names of files or commands: many owners never open the folder. End with the four sentences they will use most: «اینو ثبت کن», «… چی شد؟», «کارهام چیه؟», «یه متخصص … می‌خوام».

## A new version

«مغزم رو به‌روز کن»: `python3 scripts/brain.py update` fetches the newest version however it was installed, brings the shared rules of this vault in line and prints what is new. Tell the owner in two sentences what they can say now that they could not before. Their notes, experts, skills and own rules stay as they are.

A brain made before 0.3.1 may not know `update`, or may go on with an older version than this skill came with. Then run `python3 <plugin>/scripts/brain.py sync` in the vault, once; from there on `update` does it.
