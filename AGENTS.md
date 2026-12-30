# Working on Ganjnameh

This repository is the engine of a second brain: skills, experts, commands, note templates and an empty vault. It holds nobody's notes. A vault (somebody's `Brain/` folder) lives elsewhere and only points here.

| Folder | Holds |
|---|---|
| `skills/<group>/<name>/SKILL.md` | the judgement: when to do what. Groups that ship: `setup`, `keep`, `learn`, `share`. `in-progress` does not ship |
| `agents/` | the two experts, the librarian and two scouts, as separate agents |
| `scripts/` | the mechanics: `brain.py` and its parts, the checks and the tests |
| `templates/` | the shape of a new note, card or skill |
| `template/` | the empty vault that `brain.py init` copies |

## Rules

- **A script does what is mechanical, a skill holds what needs judgement.** That is what lets a small model keep a brain in order. A step that a model could get wrong and a command could get right becomes a command, with a test.
- **No model.** Name none and write for none, not even as a default: whoever uses the plugin brings their own, and a cheaper one has to do. When a step fails on a small model, move the step into a command; do not ask for a better model.
- **Nothing personal.** No name of a real person, company or project, no path of one machine, no text from anybody's notes. Examples use made-up people. `check_plugin.py` looks for it.
- **The owner's files are theirs.** No command writes over a file it did not make. What an update may change in a vault is the block between the two `brain:rules` lines of its `AGENTS.md` and `scripts/brain.py`, nothing else.
- **One more line before one more skill.** Look first whether an existing skill can say it. A retired skill is deleted, and the changelog names what took its place.
- **Shared rules live in `template/AGENTS.md`,** between the `brain:rules` lines. Keep the half-space (U+200C) out of that file and out of `templates/SOUL.md`: Hermes drops a context file that holds one.
- Skills and code are in English; what the owner reads is in plain Persian. `README.md` is in English and `README.fa.md` says the same in Persian: change them together.
- **Work in a clone of your own.** A vault that runs on this folder changes with every line you save here; its owner's other sessions would work with half a version.

## Before you send a change

```bash
python3 scripts/check_plugin.py
python3 scripts/test_brain.py
python3 scripts/test_board.py
python3 scripts/test_exam.py
python3 scripts/make_example.py /tmp/example   # a whole made-up brain, through the real commands
```

A new skill goes into `skills/<group>/`, `.claude-plugin/plugin.json`, the group's `README.md`, `README.md`, `README.fa.md` and the table in `template/AGENTS.md`; the check names what is missing. A version changes in `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `plugin.json` and `CHANGELOG.md` together.
