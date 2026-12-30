<p align="center">
  <img src="assets/banner.png" alt="Say it once. It remembers. Ganjnameh, a second brain that answers with what is true today." width="860">
</p>

<p align="center">
  <b>English</b> &nbsp;·&nbsp; <a href="README.fa.md">فارسی</a>
</p>

<p align="center">
  <a href="https://github.com/sysp0/ganjnameh/actions/workflows/check.yml"><img src="https://github.com/sysp0/ganjnameh/actions/workflows/check.yml/badge.svg" alt="check"></a>
  <a href="#install"><img src="https://img.shields.io/badge/python-3.11+-191970" alt="Python 3.11 or newer"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-FB5607" alt="MIT license"></a>
</p>

# Ganjnameh

A second brain you talk to. Say something once: it files it, keeps it up to date, and when you ask later, it tells you **what is true today** and why.

It is a plugin for [Claude Code](https://claude.com/claude-code), and [Hermes](https://github.com/NousResearch/hermes-agent) brings it into Telegram and other chats. Your notes are plain Markdown files on your own machine.

*In old Persian, a ganjnameh was the sheet of paper that told you where a treasure was buried.*

**[What it can do](https://sysp0.com/skills)** &nbsp;·&nbsp; **[Look inside an example brain](https://github.com/sysp0/ganjnameh-example)** &nbsp;·&nbsp; **[Install](#install)**

## Why did I raise the price?

Sara makes ceramic bowls. She is made up, but her brain is real and you can [walk through it](https://github.com/sysp0/ganjnameh-example).

| | Sara | Ganjnameh |
|---|---|---|
| **November** | I set the price of every bowl to 450 | Noted. |
| **Two weeks later** | I did the sums and each bowl costs me 695! The price is 900 now | Changed: a bowl is 900 thousand toman. |
| **Two months later** | Why did I raise the price? | Because each bowl costs you 695. At 450 you lost 245 on every sale. |

The first note is still there with its own date. It is just no longer the answer.

> [!NOTE]
> **Persian first.** You can talk to it in English, but for now the pages and the weekly message it writes are in Persian, and it reads day names such as "Thursday" only in Persian.

## Install

You need Python 3.11 or newer. Every version is tested on Linux. macOS should work but nobody tests it; on Windows, use WSL.

### Claude Code

```bash
claude plugin marketplace add sysp0/ganjnameh
claude plugin install ganjnameh@ganjnameh
```

Open an empty folder and say:

> Set up my brain

It asks a few short questions, builds the brain and connects it to your chat if you want that. To finish, it files one real note and finds it again. If you stop halfway, say the same words later and it goes on from there.

### Hermes, for Telegram and other chats

**Does your bot already answer you?** Send it this:

> Install this and set up my brain: https://github.com/sysp0/ganjnameh

**Not yet?** Run these two lines. They install Hermes if it is missing, ask for your model and your chat, and tell you what to write to the bot.

```bash
git clone https://github.com/sysp0/ganjnameh ~/ganjnameh
python3 ~/ganjnameh/scripts/brain.py start
```

For Telegram, option 1 makes the bot with a QR code, so there is no token to copy. If Claude Code is signed in on the same machine, choose Anthropic as the model and you skip a second sign-in.

<details>
<summary><b>Codex</b> (packaged, but not tried on a real Codex yet)</summary>

```bash
codex plugin marketplace add sysp0/ganjnameh
codex plugin add ganjnameh@ganjnameh
```

</details>

## Then you just talk

| You say | What happens |
|---|---|
| "Keep this: …" | The note lands where it belongs. When it changes something, today's answer changes with it. |
| "What happened to the price of the bowls?" | Today's answer first, with its date and source. The notes behind it come second. |
| "What's on my list?" · "This one is done" | You get the open tasks. When one is done, it asks how it ended and writes that down. |
| "What does runway mean?" | The business expert explains it with a small example from your own work. |
| "I want a pricing expert" | It writes one for you, and that one reads your notes before it speaks. |

## How it works

**A board for today.** Yesterday's note is like yesterday's newspaper: nothing in it is a lie, it is only from yesterday. So every topic has a board at the top of its page, at most seven lines long, each line with its date and source. Answers start from the board. A new note has to say which line it changes; until it does, the brain does not count it as finished. Nothing is deleted; the old line moves to the page's history.

**Four kinds of writing, four places.** What happened, what is true today, what lasts, and what has to be done. "I wish I could build an app" never sits next to "pay the tax", because an idea becomes a task only when you say yes to it. Tasks stay in the brain, or become issues of a private GitHub or GitLab project if you prefer.

**Experts that have read your notes.** Telling a model "you are a business expert" does not make it one. Here an expert is a card: what to read first, what to work out, how to answer, and when to say "I don't know". Two come ready. One sentence from you makes another.

**The model only has to understand you.** A few Python commands do the rest: they take a long message apart so that nothing in it is lost, turn the day you name into a date, do the sums, and check at the end that everything is in its place. That is how a small, cheap model can run it, and why Ganjnameh is not tied to any.

**It tidies itself.** Once a week you get one short message: "Is this still true?" "How did that end?" Seven questions at most.

<details>
<summary><b>Is my model good enough?</b></summary>

Let it sit the exam: eighteen everyday Persian messages on a made-up brain, graded by what ends up in the files. You need an OpenRouter key, and it stops at one dollar.

```bash
python3 scripts/brain.py exam --login
python3 scripts/brain.py exam --model <name>
python3 scripts/brain.py exam --results
```

</details>

## Skills

Each one has [a page with an example](https://sysp0.com/skills).

**It becomes your memory**

- [brain-capture](skills/keep/brain-capture/SKILL.md) keeps whatever you say: a text, a link, a file or a voice message.
- [task-keeper](skills/keep/task-keeper/SKILL.md) keeps your tasks with their dates, apart from ideas.
- [fact-keeper](skills/keep/fact-keeper/SKILL.md) knows who you are, since when, and until when.
- [goal-keeper](skills/keep/goal-keeper/SKILL.md) shows which piece of work is closest to your goals.
- [librarian](skills/keep/librarian/SKILL.md) finds what went out of date, once a week.

**It thinks along with you**

- [experts](skills/learn/experts/SKILL.md) are two colleagues, one for business and one for engineering and product.
- [product-scenario-explainer](skills/learn/product-scenario-explainer/SKILL.md) teaches one idea from zero, with a story and a question.
- [mentor-log](skills/learn/mentor-log/SKILL.md) keeps what a person taught you, in their own words.
- [decision-card](skills/learn/decision-card/SKILL.md) gives you one design question a day, from that day's work.
- [product-research-log](skills/learn/product-research-log/SKILL.md) does the research and keeps the trail.

**It grows to fit you**

- [setup-brain](skills/setup/setup-brain/SKILL.md) turns an empty folder into a second brain and brings it into your chat.
- [new-expert](skills/setup/new-expert/SKILL.md) builds the expert or the skill you ask for.

**It carries your voice**

- [linkedin-post](skills/share/linkedin-post/SKILL.md) takes a rough idea to a post with a source for every claim.
- [linkedin-review](skills/share/linkedin-review/SKILL.md) turns numbers and comments into one lesson for the next post.

## Your notes stay with you

They are Markdown files on your own machine, and Obsidian opens them too. File names are in English and titles in Persian, with a map page that says which is which. There is no server and no account.

One thing to know: whatever an AI reads also reaches the company behind it, like anything else you tell it. With a model that runs on your own machine, nothing leaves this way. Do not send it passwords or tokens, because whatever you send may be stored.

Once installed, Ganjnameh itself goes online for four things, and only when you ask for them: the text of a YouTube video (through Supadata, with a free key), a new version, the exam of a model (which sends nothing but its own made-up brain), and tasks you chose to keep on GitHub or GitLab.

## Update

Say "update my brain". It fetches the newest version and tells you [what is new](CHANGELOG.md). Your notes, experts, skills and rules stay as they are. In a terminal, from the folder of your brain:

```bash
python3 scripts/brain.py update
```

## For an AI agent that was sent this link

Your user wants a second brain and you work on their machine. Do the work for them; all they should have to do is answer short questions.

1. `git clone https://github.com/sysp0/ganjnameh ~/ganjnameh`. When it is there already: `git -C ~/ganjnameh pull`.
2. `python3 ~/ganjnameh/scripts/brain.py init ~/my-brain`, then work in that folder.
3. When you are Hermes: `python3 scripts/brain.py hermes --apply`.
4. Read `~/ganjnameh/skills/setup/setup-brain/SKILL.md` whole and follow it from step 3. `python3 scripts/brain.py setup` lists what is still open, now and whenever the conversation breaks off.

## Contributing

Did you build a skill or an expert that others could use? [Here is how to offer it](CONTRIBUTING.md). A bug report is just as welcome.

## License

[MIT](LICENSE)
