"""What ties a vault to the tools around it: Hermes, and the experts and skills the owner makes for themselves.

The plugin does the work and shows it first: `brain.py hermes` prints what it would change, `--apply` does it.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import brain
from brain import BRAIN, ENGINE, ROOT, TODAY, fail, read, rel, write

REVIEW_JOB = "weekly-brain-review"
REVIEW_PROMPT = "Run the weekly review of the librarian skill, steps 1 to 3, and reply with its message only."
SOUL = ROOT / "hermes" / "SOUL.md"
EXPERTS = BRAIN / "system" / "experts"
SKILLS = BRAIN / "system" / "skills"
SHELF = ROOT / ".agents" / brain.PLUGIN  # a link to the skills of the installed plugin, for Hermes
INSTALLER = "curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash"
OWN = "متخصص‌ها و مهارت‌های خودم"
EMPTY_CARD, NO_NAME = "هنوز پر نشده است", "not chosen yet"  # what the templates say until the setup has asked
PLACEHOLDER = re.compile(r"\[[^\]\[]{6,}\](?!\()")
COPY_MARK = ".copied-by-sync"  # says that a folder is a copy and may be written over
NAME = re.compile(r"[a-z][a-z0-9-]{2,40}")
HALF_SPACE = "\u200c"


# ---------- Hermes ----------

def hermes(*args):
    run = subprocess.run(["hermes", *args], capture_output=True, text=True)
    return run.returncode, (run.stdout + run.stderr).strip()


def config_list(key):
    code, text = hermes("config", "get", key)
    return [line.strip()[2:].strip().strip("'\"") for line in text.splitlines() if line.strip().startswith("- ")] if code == 0 else []


def follow_plugin(make=False):
    """Point the link at the plugin that runs now. An update installs into a new folder and the old one is deleted later;
    Hermes reads the link, and every command of the brain keeps it right, so an update never empties the chat."""
    target = ENGINE / "skills"
    if (SHELF.is_symlink() and Path(os.readlink(SHELF)) != target) or (make and not SHELF.exists() and not SHELF.is_symlink()):
        SHELF.parent.mkdir(parents=True, exist_ok=True)
        fresh = SHELF.with_name(f"{SHELF.name}.{os.getpid()}")
        fresh.symlink_to(target)
        os.replace(fresh, SHELF)  # in one step: Hermes may be reading
        exclude, name = ROOT / ".git" / "info" / "exclude", SHELF.relative_to(ROOT).as_posix()
        if exclude.parent.is_dir() and subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", name], capture_output=True).returncode == 1:
            with exclude.open("a", encoding="utf-8") as listed:  # a vault made before 0.3.0 does not know the link
                listed.write(f"{name}\n")


def skill_dirs():
    """(the folders Hermes reads skills from now, those it should read). A folder of one version of the plugin gives way to the link."""
    now = config_list("skills.external_dirs")
    steady = [path for path in now if not (brain.PLUGIN in path and ("/plugins/cache/" in path or not Path(path).is_dir()))]
    linked = {Path(folder).resolve() for folder in steady if Path(folder).is_dir()}
    known = {entry.resolve() for folder in linked for entry in folder.iterdir()}  # also a folder that only holds links to them
    ready = {skill.parent.resolve() for skill in (ENGINE / "skills").glob("*/*/SKILL.md")}
    if not all(skill in known or linked & set(skill.parents) for skill in ready):
        steady.append(str(SHELF))
    if SKILLS.is_dir() and str(SKILLS) not in steady and (ROOT / ".agents" / "skills").resolve() not in linked:
        steady.append(str(SKILLS))
    return now, steady


def mend_hermes():
    """After an update: Hermes may still read the folder of the version before. Returns whether something changed."""
    if not shutil.which("hermes") or not works_here()[0]:
        return False
    now, wanted = skill_dirs()
    if now == wanted:
        return False
    follow_plugin(make=str(SHELF) in wanted)
    hermes("config", "set", "skills.external_dirs", json.dumps(wanted))
    return True


def works_here():
    """Does Hermes work in this vault? Returns that, and where it works now."""
    _, cwd = hermes("config", "get", "terminal.cwd")
    now = (cwd.splitlines() or [""])[-1].strip()
    return now == str(ROOT), now


def soul_in_use():
    """The file Hermes takes its character from."""
    return Path(hermes("config", "path")[1].splitlines()[-1]).parent / "SOUL.md"


def chat_steps():
    here, _ = works_here()
    yield here, "the chat works in this brain", "`python3 scripts/brain.py hermes`, then the same with --apply"
    yield (REVIEW_JOB in hermes("cron", "list")[1], "the weekly review",
           "ask whether one short message may come every Sunday, then `python3 scripts/brain.py hermes --deliver <their chat, like telegram> --apply`")
    yield (SOUL.exists() and NO_NAME not in read(SOUL) and soul_in_use().resolve() == SOUL.resolve(), "its name and character",
           "ask what to call it and how it should talk, write both into hermes/SOUL.md, then `python3 scripts/brain.py hermes --soul --apply`")


def setup_steps():
    """(done, what, what to do while it is open), in the order they are asked."""
    import board
    yield EMPTY_CARD not in read(BRAIN / "me" / "profile.md"), "the profile card", "the four short questions; the answers go into Brain/me/profile.md"
    yield bool(brain.fact_lines(read(BRAIN / "me" / "facts.md"))), "facts about the owner", "one `fact add` for each answer that lasts"
    yield (brain.setting("tasks", "where") is not None, "where the tasks live",
           "ask whether their tasks stay in the brain (your advice) or become issues of a private GitHub or GitLab project, then "
           "`python3 scripts/brain.py task where --to files`, `--to github:me/tasks` or `--to gitlab:group/project`")
    if shutil.which("hermes"):
        yield from chat_steps()
    else:
        yield False, "the chat", "ask once whether they want the brain in Telegram or another chat; `python3 scripts/brain.py hermes` says how"
    yield bool(cards() or own_skills()), "the first helper", "ask what they often have questions about or repeat every week, then the `new-expert` skill"
    written = any(brain.DATED.match(path.name) for path in brain.notes()) or bool(board.FileTasks("work").rows())
    yield written, "the first note", "ask for one real sentence, file it with `brain-capture` and find it in other words"


def cmd_setup(_args):
    """A setup can begin in a terminal or in the chat, and stop halfway. This list says what is left, wherever it began."""
    left = 0
    print("the setup of this brain:")
    for done, what, how in setup_steps():
        left += not done
        print(f"  {'done' if done else 'OPEN'}  {what}" + ("" if done else f": {how}"))
    print(f"\n{left} open. Ask about each one once, from the top; a no closes it for this setup." if left else "\nnothing is open.")


def cmd_hermes(args):
    if not shutil.which("hermes"):
        print("Hermes is not installed here. The brain works without it; Hermes brings it to Telegram and other chats.\n"
              "Its own installer, for Linux, macOS and WSL:\n"
              f"  {INSTALLER}\n"
              "then `hermes setup` for the model, `hermes gateway setup` for the chat, and this command again.")
        return
    todo = []
    here, now = works_here()
    if not here:
        now = now if re.match(r"[/~.]|[A-Za-z]:", now) else "nowhere"  # a first run also prints what it installs
        todo.append((f"work in this vault (now: {now})", ["config", "set", "terminal.cwd", str(ROOT)]))
    dirs, wanted = skill_dirs()
    if dirs != wanted:
        if args.apply:
            follow_plugin(make=str(SHELF) in wanted)
        todo.append((f"read the brain's skills: {', '.join(path for path in wanted if path not in dirs)}",
                     ["config", "set", "skills.external_dirs", json.dumps(wanted)]))
    _, limit = hermes("config", "get", "skills.index_desc_limit")
    if not limit.splitlines()[-1:] or not limit.splitlines()[-1].strip().isdigit() or int(limit.splitlines()[-1]) < 500:
        todo.append(("see when each skill is meant to be used", ["config", "set", "skills.index_desc_limit", "500"]))
    _, jobs = hermes("cron", "list")
    if args.deliver and REVIEW_JOB not in jobs:
        zone = ["--timezone", brain.setting("", "timezone")] if brain.setting("", "timezone") else []
        todo.append((f"the weekly review, Sundays at 18:00, to {args.deliver}",
                     ["cron", "create", "0 18 * * 0", REVIEW_PROMPT, "--name", REVIEW_JOB, "--skill", "librarian",
                      "--workdir", str(ROOT), "--deliver", args.deliver, *zone]))
    if not SOUL.exists():
        print(f"write {rel(SOUL)}: the character of your Hermes, to be filled in with you")
        if args.apply:
            write(SOUL, read(ENGINE / "templates" / "SOUL.md"))
    for why, command in todo:
        print(f"{'done' if args.apply else 'would do'}: {why}\n    hermes {' '.join(command)}")
        if args.apply:
            code, said = hermes(*command)
            if code:
                fail(f"hermes refused: {said.splitlines()[-1] if said else code}")
    if args.soul and SOUL.exists():
        target = soul_in_use()
        if HALF_SPACE in read(SOUL):
            fail(f"{rel(SOUL)} holds a half-space (U+200C); Hermes would not load it")
        if target.resolve() != SOUL.resolve():
            print(f"{'done' if args.apply else 'would do'}: {target} -> {SOUL}" + (f", the old one kept as {target.name}.before-{TODAY}" if target.exists() else ""))
            if args.apply:
                if target.exists() or target.is_symlink():
                    target.rename(target.with_name(f"{target.name}.before-{TODAY}"))
                target.symlink_to(SOUL)
    if not todo:
        print("Hermes is already connected to this vault.")
        for done, what, how in chat_steps():
            if not done:
                print(f"  still open: {what}: {how}")
    elif not args.apply:
        print("\nnothing was changed. Add --apply to do it" + ("" if args.deliver else ", and --deliver telegram for the weekly review") + ".")
    else:
        print("\nnext: `hermes gateway restart` (or /new in the chat), then ask it «کارهام چیه؟»")


# ---------- from nothing to the chat, in one line ----------

def cmd_start(args):
    """For someone without Claude Code: makes the brain, and walks them through Hermes in their own terminal.

    What it prints is read by the owner, not by a model, so it speaks their language.
    """
    vault = Path(args.folder).expanduser().resolve()
    here = [sys.executable, str(vault / "scripts" / "brain.py")]
    print(f"۱ از ۴ · مغز تو در {vault}")
    subprocess.run([sys.executable, str(ENGINE / "scripts" / "brain.py"), "init", str(vault)], stdout=subprocess.DEVNULL, check=True)
    os.environ["PATH"] += os.pathsep + str(Path.home() / ".local" / "bin")  # where the installer puts it, before a new terminal knows
    asks = sys.stdin.isatty()
    print("۲ از ۴ · Hermes، برنامه‌ای که مغز را به تلگرام و پیام‌رسان‌های دیگر می‌آورد")
    if not shutil.which("hermes"):
        print(f"  نصب نیست. نصب‌کنندهٔ خودش این است:\n    {INSTALLER}")
        if not asks or input("  الان نصبش کنم؟ (y/n) ").strip().lower() not in ("y", "yes", "بله", "آره"):
            print("  باشد. نصبش که کردی، همین دستور را دوباره بزن؛ از همین‌جا ادامه می‌دهد.")
            return
        subprocess.run(INSTALLER, shell=True)
        if not shutil.which("hermes"):
            fail("Hermes هنوز پیدا نمی‌شود. یک ترمینال تازه باز کن و همین دستور را دوباره بزن")
    print("۳ از ۴ · مدل و پیام‌رسان")
    for missing, command, why in ((lambda: not state("Model"), ["hermes", "setup"], "مدل را انتخاب کن"),
                                  (lambda: not state("Platforms"), ["hermes", "gateway", "setup"], "پیام‌رسانت را وصل کن؛ در تلگرام، گزینهٔ ۱ ربات را با یک QR می‌سازد")):
        if missing():
            print(f"  {why}:  {' '.join(command)}")
            if asks:
                subprocess.run(command)
            if missing():
                print("  این قدم مانده است. انجامش که دادی، همین دستور را دوباره بزن؛ از همین‌جا ادامه می‌دهد.")
                return
    chat = state("Platforms").split(",")[0].strip()
    print(f"۴ از ۴ · وصل کردن مغز به {chat}، با یک پیام کوتاه در هفته")
    subprocess.run([*here, "hermes", "--deliver", chat.lower(), "--apply"], cwd=vault, stdout=subprocess.DEVNULL, check=True,
                   env={**os.environ, "BRAIN_ENGINE": str(ENGINE)})
    subprocess.run(["hermes", "gateway", "restart"], stdout=subprocess.DEVNULL)
    print(f"\nتمام. حالا در {chat} برایش بنویس:\n\n    مغزم رو راه بنداز\n")


def version(engine=ENGINE):
    return json.loads(read(engine / "plugin.json"))["version"]


def cmd_update(_args):
    """Bring in the newest version of the plugin, then the vault's own copies of what it shares. Notes are never touched."""
    before = version()
    if "/plugins/cache/" in ENGINE.as_posix():
        market = ENGINE.parent.parent.name
        if "/.claude/" not in ENGINE.as_posix() or not shutil.which("claude"):
            fail(f"this plugin was installed by another tool, in {ENGINE}. Update it there, then run `brain.py sync`")
        steps = [["claude", "plugin", "marketplace", "update", market], ["claude", "plugin", "update", f"{brain.PLUGIN}@{market}"]]
    elif (ENGINE / ".git").exists():
        git = ["git", "-C", str(ENGINE)]
        if subprocess.run([*git, "status", "--porcelain"], capture_output=True, text=True).stdout.strip():
            fail(f"{ENGINE} has changes of its own. Keep them somewhere or undo them first; nothing was changed")
        steps = [[*git, "fetch", "--quiet", "origin", "main"], [*git, "merge", "--quiet", "--ff-only", "FETCH_HEAD"]]
    else:
        fail(f"{ENGINE} is neither an installed plugin nor a clone, so nobody can tell where its next version is")
    for step in steps:
        run = subprocess.run(step, capture_output=True, text=True)
        if run.returncode:
            fail(f"`{' '.join(step)}` said: {((run.stderr or run.stdout).strip().splitlines() or ['nothing'])[-1]}. Nothing else was changed")
    # From here on the new version speaks. An installed one sits in a folder of its own, beside the one that runs now.
    versions = [path for path in ENGINE.parent.iterdir() if re.fullmatch(r"\d+(\.\d+)+", path.name) and (path / "plugin.json").is_file()]
    engine = max(versions, key=lambda path: [int(part) for part in path.name.split(".")]) if ENGINE in versions else ENGINE
    new, there = [sys.executable, str(engine / "scripts" / "brain.py")], {**os.environ, "BRAIN_VAULT": str(ROOT)}
    print(subprocess.run([*new, "sync"], capture_output=True, text=True, env=there).stdout.strip())
    print(subprocess.run([*new, "news", "--since", before], capture_output=True, text=True, env=there).stdout.strip())
    if ROOT in ENGINE.parents and version(engine) != before:
        print(f"\nthe plugin is part of this vault's own repository: when the check below is fine, commit {ENGINE.relative_to(ROOT)} there")
    sys.stdout.flush()  # or the check would speak first when somebody reads this through a pipe
    sys.exit(subprocess.run([*new, "check"], env=there).returncode)


def cmd_news(args):
    """What changed since a version, from the changelog, for whoever tells the owner about it."""
    order = lambda number: [int(part) for part in number.split(".")]
    parts = re.split(r"(?m)^## (\d+\.\d+\.\d+).*$", read(ENGINE / "CHANGELOG.md"))[1:]
    newer = [(number, text.strip()) for number, text in zip(parts[::2], parts[1::2]) if order(number) > order(args.since)]
    print(f"{args.since} -> {version()}" if newer else f"{version()} is the newest version, and it was here already")
    for number, text in newer:
        print(f"\n{number}\n{text}")


def state(name):
    """What `hermes status` says about its model or its chats; empty while nothing is chosen."""
    line = re.search(rf"^\s*{name}:\s*(.+?)\s*$", hermes("status")[1], re.M)
    said = line.group(1) if line else ""
    return "" if re.match(r"(none|not |no )", said, re.I) else said


# ---------- experts of the owner's own ----------

def to_toml(path):
    spec = importlib.util.spec_from_file_location("sync_agents", ENGINE / "scripts" / "sync-agents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.to_toml(*module.parse(path))


def expert_files(card):
    """What each tool reads for one card: Claude Code an agent file, Codex a TOML file. Hermes reads the card itself."""
    meta = brain.parse_frontmatter(read(card))
    head = (f"---\nname: {card.stem}\ndescription: {meta.get('description', '')}\n"
            f"tools: Read, Grep, Glob, Bash, WebSearch, WebFetch\n---\n")
    note = f"<!-- Generated from {rel(card)} by `brain.py expert sync`; edit the card, not this file. -->\n"
    return ROOT / ".claude" / "agents" / f"{card.stem}.md", head + "\n" + note + "\n" + brain.split_frontmatter(read(card))[1].lstrip("\n")


def cards():
    return sorted(EXPERTS.glob("*.md")) if EXPERTS.is_dir() else []


def own_skills():
    return sorted(path.parent for path in SKILLS.glob("*/SKILL.md")) if SKILLS.is_dir() else []


def skill_links(folder):
    """Claude Code and Codex look for skills in folders of their own; Hermes reads the owner's folder itself."""
    return [ROOT / home / "skills" / folder.name for home in (".claude", ".agents")]


def out_of_step():
    """Cards and skills of the owner that a tool does not see yet, or sees in an older version."""
    old = [rel(card) for card in cards() for target, text in [expert_files(card)] if not target.exists() or read(target) != text]
    return old + [rel(folder) for folder in own_skills() for link in skill_links(folder)
                  if not (link / "SKILL.md").exists() or read(link / "SKILL.md") != read(folder / "SKILL.md")]


def link_skill(folder):
    for link in skill_links(folder):
        if (link / "SKILL.md").exists() and link.resolve() == folder.resolve():
            continue
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink():
            link.unlink()
        elif link.exists() and not (link / COPY_MARK).exists():
            fail(f"{rel(link)} is a folder of its own; move it to {rel(SKILLS)}/ or give the new skill another name")
        try:
            if not link.exists():
                link.symlink_to(os.path.relpath(folder, link.parent), target_is_directory=True)
                continue
        except OSError:  # Windows without the right to make links
            pass
        shutil.copytree(folder, link, dirs_exist_ok=True)
        write(link / COPY_MARK, f"A copy of {rel(folder)}; `brain.py sync` renews it.\n")


def new_from(template, args, target):
    """The first draft of a card or a skill. The owner's words replace its [bracketed placeholders]."""
    if not NAME.fullmatch(args.name):
        fail("--name is a folder-style name in Latin letters, like tax-expert")
    text = read(brain.TEMPLATES / template)
    for key, value in {"name": args.name, "title": args.title, "about": args.about.rstrip("."), "date": TODAY}.items():
        text = text.replace("{{" + key + "}}", value)
    write(target, text)
    print(f"created: {rel(target)}\nnext: replace each [bracketed placeholder] with what the owner said, then `brain.py sync`")


def name_on_system_page(paths):
    """Link each expert and skill of the owner from the page about the brain, so they can find it without a tool."""
    page = BRAIN / "system" / "system.md"
    if not page.exists():
        return
    text = old = read(page)
    for path in paths:
        entry = brain.link(path, page.parent, brain.title_of(path))
        if entry.split("](")[1] not in text:
            about = brain.parse_frontmatter(read(path)).get("description", "").split(". Use ")[0]
            text = brain.insert_under_heading(text, OWN, f"- {entry}: {about}.")
    if text != old:
        write(page, text)


def sync_own():
    """Bring the tools in step with the owner's experts and skills. Returns what was made."""
    made = []
    for path in [*cards(), *(folder / "SKILL.md" for folder in own_skills())]:
        if PLACEHOLDER.search(read(path)):
            fail(f"{rel(path)} still holds a [bracketed placeholder]")
    for card in cards():
        target, text = expert_files(card)
        if not target.exists() or read(target) != text:
            made.append(card.stem)
        write(target, text)
        if (ROOT / ".codex").is_dir() or shutil.which("codex"):
            write(ROOT / ".codex" / "agents" / f"{card.stem}.toml", to_toml(target))
    name_on_system_page([*cards(), *(folder / "SKILL.md" for folder in own_skills())])
    waiting = out_of_step()
    for folder in own_skills():
        link_skill(folder)
        if rel(folder) in waiting:
            made.append(folder.name)
    return made


def cmd_skill(args):
    if args.action == "list":
        for folder in own_skills():
            print(f"  {folder.name}  ·  {rel(folder)}")
        if not own_skills():
            print("  no skill of your own yet; the plugin's skills are listed in AGENTS.md")
        return
    folder = SKILLS / args.name
    if folder.exists() or any((ENGINE / "skills").glob(f"*/{args.name}")):
        fail(f"a skill named {args.name} is there already")
    new_from("TEMPLATE-skill.md", args, folder / "SKILL.md")


def cmd_expert(args):
    if args.action == "list":
        for name in ("business-expert", "senior-expert"):
            print(f"  {name}  (comes with the plugin)")
        for card in cards():
            print(f"  {card.stem}  ·  {brain.title_of(card)}  ·  {rel(card)}")
        return
    if args.action == "add":
        card = EXPERTS / f"{args.name}.md"
        if card.exists() or (ENGINE / "agents" / card.name).exists():
            fail(f"an expert named {args.name} is there already")
        new_from("TEMPLATE-expert.md", args, card)
        return
    brain.cmd_sync(args)
