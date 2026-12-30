# Changelog

## 0.4.2 (2026-12-30)

- **The README is in English now,** with the Persian one beside it in `README.fa.md` and a new banner for each. The check looks for every skill in both. [The example brain](https://github.com/sysp0/ganjnameh-example) greets you in both languages too.
- **`brain-capture` looks before it judges:** when you talk about a page or a design, it opens the thing itself first. It also reads a new note whole before it writes into it, and settles the board only once the note is filled.
- **A fresh start for this repository.** Its history begins with this version, so a copy from before needs one step, once. Your brain is a folder of its own and stays as it is.

  Installed through Claude Code:

  ```bash
  claude plugin marketplace remove ganjnameh
  claude plugin marketplace add sysp0/ganjnameh
  claude plugin install ganjnameh@ganjnameh
  ```

  Cloned with git:

  ```bash
  git -C ~/ganjnameh fetch origin main
  git -C ~/ganjnameh reset --hard FETCH_HEAD
  ```

## 0.4.1 (2026-12-29)

Simpler.

- **The password guard is gone.** It caught some passwords and let others through. The assistant is still told to leave them out, and whoever writes takes care not to send any: what is sent may be stored.
- The exam has eighteen messages; the one about a password went with the guard.
- Every version is tested on Linux only.

## 0.4.0 (2026-12-29)

A brain has to outlive the model that runs it. This version asks less of the model and measures what is left.

- **No model is named any more.** The agents work with the model their owner uses. The check of the plugin refuses a card or a text that is tied to one.
- **`hear` takes a message apart** before anybody acts on it: what each sentence asks for, the days it means, the board and the open task it speaks of. A voice message with five things in it no longer loses the fourth.
- **Commands do the counting.** `--due` takes the owner's words, «پنج شنبه», «13 دی», «دو هفته دیگه», in both calendars, and asks back when the words can mean two days, or a day that has passed. `when` and `sum` do the same for any other day or sum.
- **Commands turn down the passwords and keys they recognise,** and `check` points at one in a note. They do not recognise all of them, so do not send any.
- **A repeated write changes nothing:** a task or a board line that is already there is not added twice.
- **The exam:** nineteen everyday Persian messages on a made-up brain, for any model Hermes can reach, graded by what is in the files afterwards. `exam --prepare` and `--grade` serve any other tool.

## 0.3.1 (2026-12-29)

- **An update reaches the brain at once.** With the plugin installed through Claude Code, a brain went on with the old version after an update, because it took the plugin folder that was changed last, and Claude Code marks the old one after it has installed the new one. It goes by the version number now. A brain made before this version needs one line, once, in its folder: `python3 ~/.claude/plugins/cache/ganjnameh/ganjnameh/0.3.1/scripts/brain.py sync`.

## 0.3.0 (2026-12-29)

The first version checked against what its owner had asked for, wish by wish. It closes the gaps that were found.

- **A note can no longer slip past a board.** It waits on the board's own date line until somebody says what it changes, also when the board was confirmed the same day, and also when the note is filed under a person or another topic (`new … --about <topic>`) or moved in later. `find` says so when a newer note is waiting.
- **When a line on a board changes, the brain shows where else the old thing is still said.** `replace --part` strikes such a sentence out on a page of decisions, a concept or a table, and `find` stops answering from it.
- **One «now» on a page.** The weekly review lists sentences that say «now» below a board («قدم بعدی», «تمرکز فعلی»), and `now set` or `now drop` moves them away.
- **Tasks where you want them:** in the brain, or as issues of a private GitHub or GitLab project. The setup asks; `task where --to …` changes it later and takes the open tasks along. An issue is called I4, a line of the file T4. A project that others can read is refused, every time.
- **The setup leaves nothing out.** `brain.py setup` lists what is done and what is open. A setup that began in the chat now also asks for the name and character and offers the weekly message.
- **One line for people who only have Hermes:** `brain.py start` goes through Hermes, the model, the chat and the brain in one go. Or send the link of this repository to a Hermes that already answers you.
- **`brain.py update`** fetches the newest version, however it was installed, and says what is new. An update no longer takes the skills away from Hermes.
- **Things to do no longer hide in notes.** A meeting note has no boxes of its own any more; its tasks go to the list, and the weekly review shows the boxes that older notes still hold.

## 0.2.0 (2026-12-29)

- **File names are English, titles are Persian.** The pages of a vault are `home.md`, `profile.md`, `work.md`, `tasks.md`, `people.md`, `personal.md`, `inbox.md` and `system.md`; a new note takes an English name with `--slug`. For a vault made with 0.1.0, `brain.py sync` renames its own pages, and `brain.py rename` lists the rest, renames them together and mends every link.
- **A map of titles and files:** `Brain/map.md`, and one of its own for the personal side. The commands and `check` keep it current.
- A person, a project or a path can be named by its Persian title in any command.
- **From the first real run in Telegram:** headings are found when typed with plain spaces, setup goes straight on when it already runs in the chat, and the guide uses Hermes's own ways in, a bot made with a QR code and the sign-in of Claude Code.

## 0.1.0 (2026-12-29)

The first public version.

- **What holds today:** a board of at most seven lines on every topic, with source and date. A replaced line moves to the page's history, a replaced note leaves the normal search.
- **Four kinds of writing:** what happened, what holds today, what lasts, what is to be done. Tasks and ideas stay apart.
- **The weekly review:** at most seven questions about what may no longer hold.
- **Two experts,** business and senior, that work from the owner's own notes.
- **Helpers of your own:** `new-expert` turns a sentence into an expert or a skill, and `brain.py sync` connects it to Claude Code, Codex and Hermes.
- **Setup:** `setup-brain` turns a folder into a brain and connects Hermes.
