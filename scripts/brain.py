#!/usr/bin/env python3
"""One command for every mechanical edit in a second-brain vault.

The script creates files in the right folder, from the right template, and links
them from the right index. The AI only supplies the words.

  python3 scripts/brain.py status                 where things stand; run this first
  python3 scripts/brain.py hear '<a message>'     what each sentence of it asks for, which days it means, what it speaks of
  python3 scripts/brain.py when|sum '…'           a day named in Persian, or a sum: never counted by a model
  python3 scripts/brain.py find <words>           what holds today, then the notes, however the Persian words were typed
  python3 scripts/brain.py now show|set|keep|drop what is true today in a topic, each line with its source and date
  python3 scripts/brain.py task add|list|done ... things to be done, and ideas nobody said yes to yet
  python3 scripts/brain.py task where             where they are kept: in the brain, or as issues of a private project
  python3 scripts/brain.py replace <old> --by <new>  a note whose place was taken; `find` stops showing it
  python3 scripts/brain.py review                 the sheet of the weekly review: facts, boards, tasks
  python3 scripts/brain.py new <kind> ...         create a note and link it from its index
  python3 scripts/brain.py move <file>... <to>    move notes or assets; links and index lines follow
  python3 scripts/brain.py person --name ...      add a person to learn from
  python3 scripts/brain.py path --name ...        start a new learning path
  python3 scripts/brain.py project --name ...     start a new project
  python3 scripts/brain.py fact add|confirm|keep|retire|review|list ...
  python3 scripts/brain.py goal add|set|link|unlink|list ...
  python3 scripts/brain.py map                    rebuild the goal maps
  python3 scripts/brain.py check                  health check; run it after every edit
  python3 scripts/brain.py youtube <link>         the transcript of a video
  python3 scripts/brain.py start <folder>         from nothing to the chat, in the owner's own terminal
  python3 scripts/brain.py setup                  what of the setup is done and what is still open
  python3 scripts/brain.py update                 the newest version of the plugin
  python3 scripts/brain.py exam                   is a cheaper model good enough for this? the same questions for each
  python3 scripts/brain.py hermes                 connect Hermes to this vault
  python3 scripts/brain.py expert add|sync|list   experts of the owner's own
  python3 scripts/brain.py sync                   bring the vault's copy of the shared rules up to this version
  python3 scripts/brain.py init <folder>          make a new, empty vault

The script lives in the plugin and works on the vault it is called from; `scripts/brain.py` in a vault only calls it.

Every subcommand prints what it changed and the next thing to do. Add -h to any of them.
"""
import argparse
import collections
import datetime
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote
from zoneinfo import ZoneInfo

PLUGIN = "ganjnameh"
ENGINE = Path(__file__).resolve().parent.parent  # the plugin: this script, the skills and the note templates


def find_vault():
    """The vault to work on: BRAIN_VAULT, else the nearest folder with a Brain/ at or above the current one."""
    named = os.environ.get("BRAIN_VAULT")
    if named:
        return Path(named).expanduser().resolve()
    here = Path.cwd().resolve()
    return next((folder for folder in (here, *here.parents) if (folder / "Brain").is_dir()), here)


ROOT = find_vault()
BRAIN = ROOT / "Brain"
TEMPLATES = ENGINE / "templates"


def settings():
    """brain.toml of the vault. A vault without one works with the defaults."""
    path = ROOT / "brain.toml"
    if not path.exists():
        return {}
    import tomllib
    return tomllib.loads(path.read_text(encoding="utf-8"))


def setting(section, key, default=None):
    found = settings()
    return found.get(section, {}).get(key, default) if section else found.get(key, default)


def set_setting(section, key, value):
    """Write one line of brain.toml, in the place where the template explains it; every other line stays as it is."""
    path = ROOT / "brain.toml"
    lines = read(path).splitlines() if path.exists() else []
    start = next((i for i, line in enumerate(lines) if re.match(rf"\s*\[{section}\]\s*(#.*)?$", line)), None)
    if start is None:
        lines += ["", f"[{section}]"]
        start = len(lines) - 1
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("[")), len(lines))
    at = next((i for i in range(start + 1, end) if re.match(rf"#?\s*{key}\s*=", lines[i])), None)
    if at is None:
        lines.insert(start + 1, f'{key} = "{value}"')
    else:
        note = re.search(r'"\s*(#.*)$', lines[at])
        lines[at] = f'{key} = "{value}"' + (f"   {note.group(1)}" if note else "")
    write(path, "\n".join(lines) + "\n")


def today():
    """The user's date, which is not always the server's."""
    zone = setting("", "timezone")
    return datetime.datetime.now(ZoneInfo(zone) if zone else None).date().isoformat()


TODAY = os.environ.get("BRAIN_TODAY") or today()

SCOPES = {
    "work": {"dir": BRAIN / "me", "prefix": "G"},
    "personal": {"dir": BRAIN / "personal", "prefix": "P"},
}
PROPOSED_FACTS = "پیشنهادی، هنوز تأیید نکرده‌ام"
# How long a fact holds depends on what it is about: a passing task two weeks, an employer a year, a name always.
# A facts file says it itself: «اعتبار هر خط: دو هفته» under a heading, or «؛ اعتبار یک سال» in one line's brackets.
# The time runs from the last date in the line; then `fact review` moves the line to the heading's waiting list.
PERIODS = {"دو هفته": 14, "یک ماه": 30, "سه ماه": 90, "شش ماه": 180, "یک سال": 365, "همیشه": None}
LIFETIME = re.compile("اعتبار(?: هر خط)?:? (" + "|".join(PERIODS) + ")")
NOW_DAYS = 30  # a fact that holds this long or less says what the user does these days
WAITING = "، منتظر تأیید"
WAITING_NOTE = ("این‌ها تا تاریخ آخر خطشان درست بودند و از مدت اعتبارشان گذشته است. هیچ AI آن‌ها را وضعیت امروز من "
                "حساب نکند؛ مرور هفتگی یک‌جا درباره‌شان می‌پرسد.")
STILL = "؛ هنوز درست"
HISTORY = "تاریخچه"
STATUS, PRIORITY, HORIZON, WHY, SIGN, RECORDED = "وضعیت", "اولویت", "افق", "چرا", "نشانهٔ رسیدن", "ثبت"
ACTIVE, PROPOSED = "فعال", "پیشنهادی"
STATUSES = [ACTIVE, PROPOSED, "متوقف", "رسیده", "کنار گذاشته"]
TOPIC_ROOTS = ["work/projects", "work/learning", "work/people"]
SYSTEM_RESEARCH = ("system/research", "طراحی و تحقیق دربارهٔ خود مغز")
# Files and folders carry English names, so a path can be typed, linked and sent anywhere. The Persian title is the first
# heading of the page, and a generated map says which title is which file: one for the work side, one for the personal side.
SIDE_INDEXES = {"work": "work.md", "personal": "personal.md", "system": "system.md", "inbox": "inbox.md"}
FILE_MAPS = {"work": BRAIN / "map.md", "personal": BRAIN / "personal" / "map.md"}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
BACK = ("بازگشت", "برگشت")  # a page's closing «بازگشت به …» line
NAMES = BRAIN / "system" / "names.md"  # each name and its other spellings; `find` searches them together

# Persian is typed many ways: half-space, plain space or joined, Arabic or Persian letters and digits.
FOLD = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "آ": "ا", "ؤ": "و",
                      **{digit: str(i % 10) for i, digit in enumerate("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩")}})
MARKS = re.compile("[\u064b-\u0655\u0670\u0640\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")

# What counts as a link is shared with check-vault.py, so `move` rewrites exactly the links the check follows.
SKIP_DIRS = {".git", "node_modules", ".obsidian", ".trash", "local-only", "__pycache__"}
LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|\!\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`]*`")

FM = re.compile(r"\A---\n(.*?)\n---\n?", re.S)
DATED = re.compile(r"^(\d{4}-\d{2}-\d{2})")
GOAL_HEAD = re.compile(r"^## ([GP]\d+) · (.+?)\s*$")
FIELD = re.compile(r"^- ([^:]+):\s*(.*)$")
# The source is the last bracket of the line; it may hold a link, and the sentence before it may hold brackets of its own.
FACT_LINE = re.compile(r"^- (?P<text>.+?) \((?P<source>[^()]*(?:\([^()]*\)[^()]*)*)،\s*(?P<date>\d{4}-\d{2}-\d{2})\)\s*$")


def fail(message):
    sys.exit(f"error: {message}")


def read(path):
    return path.read_text(encoding="utf-8")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def rel(path):
    return str(path.relative_to(ROOT))


def link(target, start_dir, label):
    # Keep Persian letters readable, as the rest of the vault does; only spaces need encoding. A bracket would end the label.
    label = label.replace("[", "(").replace("]", ")")
    return f"[{label}]({os.path.relpath(target, start_dir).replace(' ', '%20')})"


def fold(text):
    """One spelling for a text however it was typed: marks and the half-space go, letter forms and case are unified."""
    return MARKS.sub("", text.translate(FOLD)).casefold()


def squash(text):
    """The folded text with nothing but letters and digits, so «پیام رسان», «پیام‌رسان» and «پیامرسان» are equal."""
    return re.sub(r"[\W_]+", "", fold(text))


def markdown_files():
    for path in sorted(ROOT.rglob("*.md")):
        if SKIP_DIRS.intersection(path.relative_to(ROOT).parts):
            continue
        if "TEMPLATE" in path.name:
            continue  # templates hold placeholder links
        yield path


def line_links(line, folder):
    """(match, file it points at) for each relative link of a line that sits in a file of `folder`.

    Inline code is blanked first, as check-vault.py does, so an example link inside it is not a link.
    """
    for match in LINK.finditer(INLINE_CODE.sub(lambda code: "\0" * len(code.group(0)), line)):
        target = match.group(1) or match.group(2)
        path = target.split("#", 1)[0]
        if path and not path.startswith("/") and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
            yield match, Path(os.path.normpath(folder / unquote(path)))


def relink(text, old_dir, new_dir, moved):
    """Rewrite relative links written for a file in old_dir so that they work from new_dir.

    `moved` maps each file that changed place to its new place. A link that needs no change keeps
    its spelling, and fenced code is left alone.
    """
    out, fenced = [], False
    for line in text.split("\n"):
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced:
            for match, there in reversed(list(line_links(line, old_dir))):
                if there not in moved and old_dir == new_dir:
                    continue
                group = 1 if match.group(1) else 2
                path, mark, anchor = match.group(group).partition("#")
                fresh = os.path.relpath(moved.get(there, there), new_dir).replace(" ", "%20")
                fresh += ("/" if path.endswith("/") else "") + mark + anchor
                line = line[:match.start(group)] + fresh + line[match.end(group):]
        out.append(line)
    return "\n".join(out)


# ---------- frontmatter ----------

def prose(text):
    """(line number, line) of what a page says: neither its frontmatter nor its code blocks."""
    fenced, head = False, len(text.splitlines()) - len(split_frontmatter(text)[1].splitlines())
    for number, line in enumerate(text.splitlines()):
        if number < head:
            continue
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced:
            yield number, line


def split_frontmatter(text):
    match = FM.match(text)
    return (match.group(1), text[match.end():]) if match else ("", text)


def parse_frontmatter(text):
    """Read the simple YAML this vault uses: scalars, [inline, lists] and block lists."""
    data, key = {}, None
    for line in split_frontmatter(text)[0].splitlines():
        item = re.match(r"^\s+-\s+(.*)$", line)
        if item and key:
            if not isinstance(data.get(key), list):
                data[key] = []
            data[key].append(item.group(1).strip().strip("\"'"))
            continue
        pair = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not pair:
            key = None
            continue
        key, value = pair.group(1), pair.group(2).strip()
        if value.startswith("[") and value.endswith("]"):
            data[key] = [v.strip().strip("\"'") for v in value[1:-1].split(",") if v.strip()]
        elif value == "":
            data[key] = []
        else:
            data[key] = value.strip("\"'")
    return data


def set_frontmatter(text, key, value):
    head, body = split_frontmatter(text)
    rendered = f"{key}: [{', '.join(value)}]" if isinstance(value, list) else f"{key}: {value}"
    out, done, in_block = [], False, False
    for line in head.splitlines():
        if in_block and re.match(r"^\s+-\s+", line):
            continue
        in_block = False
        if re.match(rf"^{re.escape(key)}:", line):
            out.append(rendered)
            done = in_block = True
            continue
        out.append(line)
    if not done:
        out.append(rendered)
    if not head and not body.startswith("\n"):
        body = "\n" + body
    return "---\n" + "\n".join(out) + "\n---\n" + body


def as_list(value):
    return value if isinstance(value, list) else ([value] if value else [])


def title_of(path):
    for line in split_frontmatter(read(path))[1].splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem


# ---------- sections ----------

def section_bounds(lines, heading):
    """Return (start, end) line indexes of the body under `## heading`, or None."""
    for index, line in enumerate(lines):
        if line.strip() == f"## {heading}":
            end = next((i for i in range(index + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
            # A closing «بازگشت به …» line belongs to the page, not to its last section.
            end = next((i for i in range(index + 1, end) if lines[i].startswith(("بازگشت", "برگشت"))), end)
            return index + 1, end
    return None


def headings(text):
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def heading_named(text, asked):
    """The heading of a page however its name was typed, or the asked words when the page has none like it."""
    return next((name for name in headings(text) if asked and squash(name) == squash(asked)), asked)


def to_type(names):
    """Names somebody will type back in a command: with plain spaces, because some hosts stop a command with a half-space."""
    return " | ".join(name.replace("\u200c", " ") for name in names)


def insert_under_heading(text, heading, new_line, top=False):
    """Add a bullet to the list under a heading; create the heading when it is missing."""
    lines = text.splitlines()
    bounds = section_bounds(lines, heading)
    if bounds is None:
        tail = next((i for i in range(len(lines) - 1, -1, -1)
                     if lines[i].startswith(("بازگشت", "برگشت"))), len(lines))
        block = [f"## {heading}", "", new_line, ""]
        if tail > 0 and lines[tail - 1].strip():
            block.insert(0, "")
        lines[tail:tail] = block
        return "\n".join(lines) + "\n"
    start, end = bounds
    bullets = [i for i in range(start, end) if lines[i].startswith("- ")]
    if bullets:
        at = bullets[0] if top else bullets[-1] + 1
        lines.insert(at, new_line)
    else:
        while end > start and not lines[end - 1].strip():
            end -= 1
        lines[end:end] = ["", new_line]
    return "\n".join(lines) + "\n"


def touch_updated(text):
    return set_frontmatter(text, "updated", TODAY)


# ---------- topics and goals ----------

def notes(base=None):
    for path in sorted((base or BRAIN).rglob("*.md")):
        if "TEMPLATE" in path.name or path.name == "goal-map.md" or path in FILE_MAPS.values() or ".obsidian" in path.parts:
            continue
        yield path


def topic_index(folder):
    """The one file in a topic folder whose frontmatter says `kind: topic`."""
    found = [p for p in sorted(folder.glob("*.md")) if parse_frontmatter(read(p)).get("kind") == "topic"]
    return found[0] if len(found) == 1 else None


def topic_folders():
    for root in TOPIC_ROOTS:
        base = BRAIN / root
        if base.exists():
            yield from sorted(p for p in base.iterdir() if p.is_dir())


def choices(root):
    return ", ".join(p.name for p in sorted((BRAIN / root).iterdir()) if p.is_dir())


def folder_named(root, name):
    """The folder of a project, a path or a person, asked for by its English name or by the title of its page."""
    folders = sorted(p for p in (BRAIN / root).iterdir() if p.is_dir()) if (BRAIN / root).is_dir() else []
    by_title = {squash(title_of(page)): folder.name for folder in folders for page in [topic_index(folder)] if page}
    return next((folder.name for folder in folders if squash(folder.name) == squash(name)), by_title.get(squash(name), name))


def english_name(asked, title):
    """The file name of a page. A title in English letters gives it; any other title needs one from whoever files the page."""
    slug = re.sub(r"[^a-z0-9]+", "-", (asked or title).lower()).strip("-") if (asked or title).isascii() else ""
    if not SLUG.fullmatch(slug) or len(slug) > 60:
        fail(f"--slug is the file name: two to five English words, like first-price. «{title}» stays the title inside the page")
    return slug


def index_of(path):
    """The index page that lists a note: its topic's page, else the index of its side of the vault."""
    for folder in topic_folders():
        if folder in path.parents:
            return topic_index(folder)
    for side, name in SIDE_INDEXES.items():
        if BRAIN / side in path.parents:
            return BRAIN / side / name
    return None


def listing(folder):
    """(heading, newest first) under which an index lists the notes of this folder."""
    where = folder.relative_to(BRAIN).as_posix() + "/"
    if where.startswith(SYSTEM_RESEARCH[0] + "/"):
        return SYSTEM_RESEARCH[1], True
    for _template, pattern, heading, top in NOTE_KINDS.values():
        if pattern and re.match(re.sub(r"\{\w+\}", "[^/]+", pattern) + "/", where):
            return heading, top
    return None, False


def load_goals(scope):
    path = SCOPES[scope]["dir"] / "goals.md"
    goals, current = {}, None
    if not path.exists():
        return goals
    for line in read(path).splitlines():
        head = GOAL_HEAD.match(line)
        if head:
            current = {"id": head.group(1), "title": head.group(2), "fields": {}}
            goals[current["id"]] = current
            continue
        if line.startswith("## "):
            current = None
            continue
        field = FIELD.match(line)
        if current and field:
            current["fields"][field.group(1).strip()] = field.group(2).strip()
    return goals


def all_goals():
    return {**load_goals("work"), **load_goals("personal")}


def goal_weight(goal):
    status = goal["fields"].get(STATUS)
    if status == PROPOSED:
        return 1
    if status != ACTIVE:
        return 0
    return {"1": 3, "2": 2}.get(goal["fields"].get(PRIORITY, ""), 1)


def scope_of(path):
    return "personal" if BRAIN / "personal" in path.parents else "work"


def activity(path, is_topic):
    """(number of dated notes, latest date) for a topic folder, or for a single note."""
    files = [p for p in notes(path.parent) if DATED.match(p.name)] if is_topic else [path]
    dates = sorted(DATED.match(p.name).group(1) for p in files if DATED.match(p.name))
    return len(dates), (dates[-1] if dates else "")


def map_items(scope):
    """Rows of the goal map: every topic, plus tagged notes that live outside any topic.

    A note inside a topic folder counts as that topic's activity, so it gets no row of its own.
    """
    items = []
    folders = list(topic_folders())
    for path in notes():
        if scope_of(path) != scope or path.name in ("goals.md", "facts.md"):
            continue
        meta = parse_frontmatter(read(path))
        is_topic = meta.get("kind") == "topic"
        direct, support = as_list(meta.get("goals")), as_list(meta.get("goals_support"))
        if not is_topic and (not (direct or support) or any(f in path.parents for f in folders)):
            continue
        count, last = activity(path, is_topic)
        items.append({"path": path, "title": title_of(path), "direct": direct,
                      "support": support, "count": count, "last": last})
    return items


def closeness(score):
    if score >= 6:
        return "خیلی نزدیک"
    if score >= 3:
        return "نزدیک"
    return "کمی مرتبط" if score >= 1 else "بی‌ارتباط"


def build_map(scope):
    """The goal map is a pure function of the vault, so check-vault can tell when it is stale."""
    goals = load_goals(scope)
    here = SCOPES[scope]["dir"]
    items = map_items(scope)
    for item in items:
        item["score"] = (2 * sum(goal_weight(goals[g]) for g in item["direct"] if g in goals)
                         + sum(goal_weight(goals[g]) for g in item["support"] if g in goals))
        reasons = [f"مستقیم به {g}" for g in item["direct"]] + [f"پشتیبان {g}" for g in item["support"]]
        item["why"] = "، ".join(reasons) or "به هیچ هدفی وصل نیست"
    ranked = sorted(items, key=lambda i: (-i["score"], i["title"]))
    out = [
        "---", "generated: true", "---", "",
        "# نقشهٔ هدف‌ها", "",
        "> [!warning] این صفحه خودکار ساخته می‌شود",
        "> دستی عوضش نکن. با `python3 scripts/brain.py map` از روی [هدف‌ها](goals.md) و برچسب `goals` بالای هر صفحه ساخته می‌شود.",
        "",
    ]
    if not goals:
        out += ["هنوز هیچ هدفی ثبت نشده. بگو «می‌خوام هدف بذارم».", ""]
    if any(g["fields"].get(STATUS) == PROPOSED for g in goals.values()):
        out += ["> [!note] بعضی هدف‌ها هنوز «پیشنهادی» هستند",
                "> تا تأییدشان نکنی وزن کمی دارند و رتبه‌ها دقیق نیستند.", ""]
    out += ["## روی چه چیزی وقت بگذارم", "",
            "هر چه بالاتر، به هدف‌هایم نزدیک‌تر. نزدیکی از اولویت هدف و نوع ارتباط (مستقیم یا پشتیبان) حساب می‌شود.", "",
            "| رتبه | موضوع | نزدیکی | چرا | یادداشت تاریخ‌دار | آخرین فعالیت |",
            "|---|---|---|---|---|---|"]
    for rank, item in enumerate(ranked, 1):
        out.append(f"| {rank} | {link(item['path'], here, item['title'])} | {closeness(item['score'])} "
                   f"| {item['why']} | {item['count']} | {item['last'] or 'ندارد'} |")
    out += ["", "## هر هدف با چه چیزهایی جلو می‌رود", ""]
    for goal in goals.values():
        fields = goal["fields"]
        label = fields.get(STATUS, "نامشخص")
        if fields.get(PRIORITY):
            label += f"، اولویت {fields[PRIORITY]}"
        out += [f"### {goal['id']} · {goal['title']} ({label})", ""]
        direct = [link(i["path"], here, i["title"]) for i in ranked if goal["id"] in i["direct"]]
        support = [link(i["path"], here, i["title"]) for i in ranked if goal["id"] in i["support"]]
        if not direct and not support:
            out.append("هیچ موضوعی به این هدف وصل نیست. یا چیزی برایش شروع کن، یا هدف را بازبینی کن.")
        if direct:
            out.append("- مستقیم: " + "، ".join(direct))
        if support:
            out.append("- پشتیبان: " + "، ".join(support))
        out.append("")
    loose = [i for i in ranked if not i["direct"] and not i["support"]]
    out += ["## موضوع‌هایی که به هیچ هدفی وصل نیستند", ""]
    if loose:
        out += [f"- {link(i['path'], here, i['title'])} · {i['count']} یادداشت تاریخ‌دار" for i in loose]
        out += ["", "برای هر کدام تصمیم بگیر: به یک هدف وصلش کن، یا آگاهانه کمتر رویش وقت بگذار."]
    else:
        out.append("همهٔ موضوع‌ها به یک هدف وصل‌اند.")
    out += ["", f"بازگشت به [هدف‌ها](goals.md)", ""]
    return "\n".join(out)


def area_of(path):
    """The folder a page belongs to in the file map: the nearest one with a page of its own, else the vault."""
    for folder in path.parents:
        if folder == BRAIN or (folder / f"{folder.name}.md").exists() or topic_index(folder):
            return folder
    return BRAIN


def build_file_map(scope):
    """Which title is which file. A pure function of the vault, like the goal map."""
    target, personal = FILE_MAPS[scope], BRAIN / "personal"
    areas = {}
    for path in notes(personal if scope == "personal" else BRAIN):
        if scope == "personal" or personal not in path.parents:
            areas.setdefault(area_of(path), []).append(path)
    out = ["---", "generated: true", "---", "", "# نقشهٔ فایل‌ها", "",
           "> [!info] این صفحه خودکار ساخته می‌شود",
           "> اسم فایل‌ها انگلیسی است تا همه‌جا بی‌دردسر باز شوند. این‌جا معلوم است هر عنوان کدام فایل است.", ""]
    for folder in sorted(areas, key=lambda folder: (folder != BRAIN, folder.relative_to(BRAIN).as_posix())):
        page = topic_index(folder) or folder / (f"{folder.name}.md" if folder != BRAIN else "home.md")
        where = "Brain/" if folder == BRAIN else f"{folder.relative_to(BRAIN).as_posix()}/"
        out += [f"## {title_of(page) if page.exists() else folder.name}", "", f"`{where}`", "", "| عنوان | فایل |", "|---|---|"]
        for path in sorted(areas[folder], key=lambda path: (path != page, path.relative_to(folder).as_posix())):
            title = title_of(path).replace("|", "\\|")
            out.append(f"| {link(path, target.parent, title)} | `{path.relative_to(folder).as_posix()}` |")
        out.append("")
    return "\n".join(out)


def write_maps():
    changed = []
    for scope, target in FILE_MAPS.items():
        text = build_file_map(scope)
        if target.parent.is_dir() and (not target.exists() or read(target) != text):
            write(target, text)
            changed.append(rel(target))
    for scope, config in SCOPES.items():
        target = config["dir"] / "goal-map.md"
        if not load_goals(scope):
            continue  # no goals on this side yet, so there is nothing to map
        text = build_map(scope)
        if not target.exists() or read(target) != text:
            write(target, text)
            changed.append(rel(target))
    return changed


# ---------- commands ----------

def cmd_status(_args):
    print(f"today: {TODAY}")
    for scope in SCOPES:
        goals = load_goals(scope)
        print(f"\n{scope} goals ({rel(SCOPES[scope]['dir'] / 'goals.md')}):")
        for goal in goals.values():
            fields = goal["fields"]
            print(f"  {goal['id']}  {fields.get(STATUS, '?')}  اولویت {fields.get(PRIORITY) or '-'}  {goal['title']}")
        if not goals:
            print("  (none yet)")
    print("\ntopics (folder, goals, dated notes, latest):")
    for folder in topic_folders():
        index = topic_index(folder)
        if not index:
            print(f"  {rel(folder)}  MISSING `kind: topic` index")
            continue
        meta = parse_frontmatter(read(index))
        count, last = activity(index, True)
        linked = as_list(meta.get("goals")) + [f"{g}(پشتیبان)" for g in as_list(meta.get("goals_support"))]
        print(f"  {rel(folder)}  [{', '.join(linked) or 'no goal'}]  {count}  {last or '-'}")
    for scope in SCOPES:
        if facts_file(scope).exists():
            facts = fact_lines(read(facts_file(scope)))
            late = len(past_its_time(read(facts_file(scope))))
            waiting = sum(1 for _, heading, _ in facts if heading and heading.endswith(WAITING))
            print(f"\n{scope} facts: {len(facts)}; waiting for the user's yes: {waiting + late} "
                  "(the weekly `brain.py fact review` asks; do not ask in between)")
    import board
    late = [page.parent.name for page in filter(None, map(topic_index, topic_folders())) if board.board(page) is None or board.behind(page)]
    print("\nboards («وضعیت امروز») behind their notes: " + (", ".join(late) or "none"))
    try:
        todo = [task for _, section, task in board.tasks("work") if section == board.OPEN]
        due = [task["id"] for task in todo if board.due_of(task) and board.due_of(task) <= TODAY]
        print(f"open tasks: {len(todo)}" + (f"; due now: {', '.join(due)}" if due else "") + "  (`brain.py task list`)")
    except board.issues.Unreachable as why:
        print(f"open tasks: {board.task_list().place} could not be reached now: {why}")
    inbox = [p.name for p in sorted((BRAIN / "inbox").iterdir()) if p.name != "inbox.md"]
    print(f"\ninbox: {len(inbox)} item(s) waiting" + "".join(f"\n  {name}" for name in inbox))
    print("\nrun `python3 scripts/brain.py check` after any edit.")


def name_groups():
    """The rows of the names page: each maps the spellings that mean one thing, squashed, to how they are written."""
    groups, in_table = [], False
    for line in read(NAMES).splitlines() if NAMES.exists() else []:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not line.startswith("|"):
            in_table = False
        elif not in_table:
            in_table = set(line) <= set("|-: ")  # the rows of names start under the rule row
        elif len(cells) > 1:
            group = {}
            for form in [cells[0], *re.split("[،,]", cells[1])]:
                if squash(form):
                    group.setdefault(squash(form), form.strip())
            groups.append(group)
    return groups


def current_text(path, old=False):
    """What a page says today: its body without its history, so a line that was replaced is not found as if it held."""
    body = split_frontmatter(read(path))[1]
    if not old:
        body = re.sub(r"~~.+?~~", "", body)
    lines = body.splitlines()
    bounds = None if old else section_bounds(lines, HISTORY)
    if bounds is None:
        return body
    return "\n".join(lines[:bounds[0] - 1] + lines[bounds[1]:])


def concepts_of(words):
    """(the concepts a search is about, the names among them with all their spellings)."""
    words = re.findall(r"\w+", fold(" ".join(words)))
    # Each word, and each run of two or three: «پیام رسان» must find «پیام‌رسان», and «اف اس ام» the name FSM.
    asked = {"".join(words[i:i + n]) for n in (1, 2, 3) for i in range(len(words) - n + 1)} - {w for w in words if len(w) < 2}
    # A concept is a tuple of spellings counted as one: a word of the question, or a name with its other spellings.
    named = [group for group in name_groups() if asked & set(group)]
    return [tuple(group) for group in named] + [(term,) for term in sorted(asked) if not any(term in group for group in named)], named


def search(words, personal=False, old=False):
    """(notes ranked for the words, each with its line worth showing; the names it also searched).

    A note whose place was taken is left out unless `old` asks for it: next to the right answer, an outdated one
    misleads a model more than an unrelated note does. A partly outdated note counts half.
    """
    concepts, named = concepts_of(words)
    docs, partly = [], set()
    for path in notes():
        if path == NAMES or (BRAIN / "personal" in path.parents and not personal):
            continue  # the names page would match every name, and personal notes wait for a personal conversation
        meta = parse_frontmatter(read(path))
        if meta.get("replaced") and not old:
            continue
        if meta.get("partly_replaced"):
            partly.add(path)
        body = current_text(path, old)
        docs.append((path, squash(title_of(path) + rel(path)), squash(body), body))
    average = sum(len(text) for _, _, text, _ in docs) / max(len(docs), 1)
    scores = {path: 0.0 for path, *_ in docs}
    best = {}  # per note, the concept that counted most: its line is the one worth showing
    for concept in concepts:
        counts = {path: (sum(head.count(form) for form in concept), sum(text.count(form) for form in concept))
                  for path, head, text, _ in docs}
        found = sum(1 for in_head, in_text in counts.values() if in_head or in_text)
        rarity = math.log((len(docs) - found + 0.5) / (found + 0.5) + 1)  # a word in every note says nothing
        for path, _, text, _ in docs:
            in_head, in_text = counts[path]
            # How often the note says it, less for a long note and levelling off; a note named after it gains most.
            gain = rarity * (in_text * 2.5 / (in_text + 1.5 * (0.25 + 0.75 * len(text) / average)) + (2 if in_head else 0))
            scores[path] += gain
            if gain > best.get(path, (0, None))[0]:
                best[path] = (gain, concept)
    for path in partly:
        scores[path] /= 2
    ranked = []
    for path, _, _, body in sorted((doc for doc in docs if scores[doc[0]] > 0), key=lambda doc: (-scores[doc[0]], rel(doc[0]))):
        lines = [line for line in body.splitlines() if line.strip() and not line.startswith("#")]
        shown = next((line for forms in (best[path][1], [form for concept in concepts for form in concept])
                      for line in lines if any(form in squash(line) for form in forms)), "")
        ranked.append((path, shown.strip()))
    return ranked, named


def cmd_find(args):
    import board
    ranked, named = search(args.words, args.personal, args.old)
    for group in named:
        print("also searched as: " + "، ".join(group.values()))
    now = board.hits(concepts_of(args.words)[0])
    if now:
        print(f"what holds today («{board.NOW}»); answer from these first:")
        for fact, page in now:
            print(f"  * {fact['text']}  ·  {title_of(page)}, {fact['date']}  ·  {rel(page)}")
        for note in dict.fromkeys(note for _, page in now for note in board.behind(page)):
            print(f"  ! newer, and not on that board yet; read it before you answer: {rel(note)}  ·  {title_of(note)}")
        print("notes:")
    if not ranked:
        print(f"nothing found. Try another word, or add the name's spelling to {rel(NAMES)}.")
        return
    for rank, (path, shown) in enumerate(ranked[:args.limit], 1):
        print(f"{rank}. {rel(path)}  ·  {title_of(path)}")
        if parse_frontmatter(read(path)).get("partly_replaced") or parse_frontmatter(read(path)).get("replaced"):
            print("     ! " + next((line[2:] for line in read(path).splitlines() if line.startswith("> [!warning]")), "")[:220])
        if shown:
            print("     " + shown[:220])
    if len(ranked) > args.limit:
        print(f"… {len(ranked) - args.limit} more; pass --limit {len(ranked)} to see all.")
    hidden = 0 if args.old else sum(1 for path in notes() if parse_frontmatter(read(path)).get("replaced"))
    if hidden:
        print(f"({hidden} replaced note(s) left out; `--old` shows them, for «قبلاً چی بود؟»)")


NOTE_KINDS = {
    "project-note": ("note", "work/projects/{project}/notes", "یادداشت‌های تازه", False),
    "learning-session": ("learning-session", "work/learning/{topic}/sessions", "جلسه‌ها", False),
    "learning-note": ("note", "work/learning/{topic}/notes", "خواندنی‌ها و منبع‌ها", False),
    "mentor-session": ("mentor-session", "work/people/{person}/sessions", "جلسه‌ها", True),
    "work-note": ("note", "work/notes", "یادداشت‌های آزاد", False),
    "personal-note": ("note", "personal/notes", "یادداشت‌ها", False),
    "research": ("research", None, None, True),
}


def cmd_new(args):
    template_name, folder_pattern, heading, top = NOTE_KINDS[args.kind]
    needs = {"project-note": "project", "learning-session": "topic", "learning-note": "topic",
             "mentor-session": "person"}.get(args.kind)
    if needs and not getattr(args, needs):
        fail(f"`new {args.kind}` needs --{needs}. Available: {choices(TOPIC_ROOTS[['project', 'topic', 'person'].index(needs)])}")
    for asked, root in zip(("project", "topic", "person"), TOPIC_ROOTS):
        if getattr(args, asked):
            setattr(args, asked, folder_named(root, getattr(args, asked)))
    if args.kind == "research":
        if args.project:
            folder_pattern, heading = "work/projects/{project}/notes", "یادداشت‌های تازه"
        else:
            folder_pattern, heading = SYSTEM_RESEARCH
    folder = BRAIN / folder_pattern.format(project=args.project, topic=args.topic, person=args.person)
    if needs or (args.kind == "research" and args.project):
        owner = folder.parent
        index = topic_index(owner) if owner.exists() else None
        if not index:
            root = "/".join(folder_pattern.split("/")[:2])
            fail(f"no topic folder `{rel(owner) if owner.exists() else owner.name}`. Available: {choices(root)}. "
                 f"For a new person run `brain.py person --name ...`.")
    else:
        index = index_of(folder / "note.md")
    goals = all_goals()
    for goal in args.goal:
        if goal not in goals:
            fail(f"unknown goal `{goal}`. Known: {', '.join(goals) or 'none'}")
    slug = english_name(args.slug, args.title)
    path = folder / f"{TODAY}-{slug}.md"
    if path.exists():
        fail(f"{rel(path)} already exists; continue that note or pass another --slug")
    text = read(TEMPLATES / f"TEMPLATE-{template_name}.md")
    values = {"title": args.title, "date": TODAY, "goals": ", ".join(args.goal),
              "person": title_of(index) if args.person else "", "kind": args.said or "", "project": args.project or "",
              "back": link(index, folder, title_of(index))}
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    write(path, text)
    entry = f"- {link(path, index.parent, args.title)} · {TODAY} · {args.summary}"
    write(index, insert_under_heading(read(index), heading, entry, top=top))
    maps = write_maps()
    print(f"created: {rel(path)}")
    print(f"linked from: {rel(index)} under «{heading}»")
    if maps:
        print("rebuilt: " + ", ".join(maps))
    print("next: replace every [bracketed placeholder] in the new note with real text, "
          "then run `python3 scripts/brain.py check`.")
    import board
    own = [index] if parse_frontmatter(read(index)).get("kind") == "topic" else []
    also = [*args.about, *([args.project] if args.project and args.kind == "mentor-session" else [])]
    board.after_new_note([*own, *(page for page in dict.fromkeys(map(board.topic_page, also)) if page not in own)], path, args.summary)


def entry_lines(index, note):
    """Line numbers of the bullets in an index page whose first link is this note."""
    found = []
    for number, line in enumerate(read(index).split("\n")):
        first = next(line_links(line, index.parent), None)
        if line.lstrip().startswith("- ") and first and first[1] == note:
            found.append(number)
    return found


def cmd_move(args):
    *sources, dest = [(ROOT / p).resolve() for p in args.paths]
    if not sources:
        fail("`move` needs at least one file and the place it goes to")
    to_file = len(sources) == 1 and dest.suffix == sources[0].suffix and not dest.is_dir()
    plan = []
    for old in sources:
        new = dest if to_file else dest / old.name
        if not old.is_file():
            fail(f"no such file: {old} (give the path from the repo root; move the files of a folder one by one)")
        if BRAIN not in old.parents or BRAIN not in new.parents:
            fail("`move` only moves files inside Brain/")
        if not rel(new).isascii():
            fail(f"file and folder names are English, the Persian title lives in the page: give {rel(old)} a name like first-price.md")
        if new.exists() or new in [n for _, n, *_ in plan]:
            fail(f"{rel(new)} already exists")
        old_index, new_index = index_of(old), index_of(new)
        carries = (old.suffix == ".md" and old_index and new_index and old_index != new_index
                   and old != old_index and bool(entry_lines(old_index, old)))
        heading, top = (heading_named(read(new_index), args.heading), False) if args.heading else listing(new.parent)
        if carries and not heading:
            fail(f"{rel(old)} is listed in {rel(old_index)}; say with --heading where {rel(new_index)} lists it. "
                 f"Its headings: {to_type(headings(read(new_index)))}")
        plan.append((old, new, old_index, new_index, carries, heading, top))

    for old, new, old_index, new_index, carries, heading, top in plan:
        moved = {old: new}
        new.parent.mkdir(parents=True, exist_ok=True)
        old.rename(new)
        print(f"moved: {rel(old)} -> {rel(new)}")
        if new.suffix == ".md":
            lines = relink(read(new), old.parent, new.parent, moved).split("\n")
            for number, line in enumerate(lines):  # the closing «بازگشت به …» line now names the new index
                if line.startswith(BACK) and new_index and old_index != new_index:
                    for match, there in reversed(list(line_links(line, new.parent))):
                        if there == old_index:
                            line = line[:match.start()] + link(new_index, new.parent, title_of(new_index)) + line[match.end():]
                    lines[number] = line
            write(new, "\n".join(lines))
        fixed = []
        for path in markdown_files():
            text = read(path)
            fresh = relink(text, path.parent, path.parent, moved)
            if fresh != text:
                write(path, fresh)
                fixed.append(rel(path))
        if fixed:
            print("links fixed in: " + ", ".join(fixed))
        if carries:
            lines = read(old_index).split("\n")
            numbers = entry_lines(old_index, new)
            entries = [relink(lines[n].strip(), old_index.parent, new_index.parent, {}) for n in numbers]
            write(old_index, "\n".join(line for n, line in enumerate(lines) if n not in numbers))
            for entry in entries:
                write(new_index, insert_under_heading(read(new_index), heading, entry, top=top))
            print(f"listed in: {rel(new_index)} under «{heading}»; taken off {rel(old_index)}")
        elif new.suffix == ".md" and new_index and new != new_index and not any(
                there == new for line in read(new_index).split("\n") for _, there in line_links(line, new_index.parent)):
            print(f"note: {rel(new_index)} does not link to it yet; add a line there if the note should be found from it")
        if DATED.match(new.name) and new_index and new_index != old_index and parse_frontmatter(read(new_index)).get("kind") == "topic":
            import board
            board.tell(new_index, new)
            print(f"it waits at the board of {new_index.parent.name}: `now set --topic {new_index.parent.name} --from {rel(new)} …`, or `now keep`")
        folder = old.parent
        while folder != BRAIN and not any(folder.iterdir()):
            folder.rmdir()
            print(f"removed empty folder: {rel(folder)}")
            folder = folder.parent
    maps = write_maps()
    if maps:
        print("rebuilt: " + ", ".join(maps))
    print("next: run `python3 scripts/brain.py check`.")


# The pages that 0.1.0 made with Persian names; `sync` gives them their names of today.
OLD_PAGES = {"مغز دوم.md": "home.md", "me/من.md": "me/profile.md", "work/کار.md": "work/work.md", "work/کارها.md": "work/tasks.md",
             "work/people/افراد.md": "work/people/people.md", "personal/شخصی.md": "personal/personal.md",
             "personal/کارها.md": "personal/tasks.md", "inbox/ورودی.md": "inbox/inbox.md", "system/سیستم.md": "system/system.md"}


def rename_all(moved):
    """Give many files new names at once, and mend every link and every written-out path to them. Returns the pages it mended."""
    taken = [new for new in moved.values() if new.exists() and new not in moved]
    if taken or len(set(moved.values())) < len(moved):
        fail(f"two files would share one name: {rel(taken[0]) if taken else 'look for a repeated new name in the list'}")
    texts, mended = {}, 0
    for path in markdown_files():
        if ENGINE in path.parents:
            continue  # the plugin's own files are never touched
        old, new = read(path), moved.get(path, path)
        text = relink(old, path.parent, new.parent, moved)
        for there, place in moved.items():
            text = text.replace(rel(there), rel(place))
        mended += text != old
        texts[new] = (text, text != old)
    for old, new in moved.items():
        new.parent.mkdir(parents=True, exist_ok=True)
        old.rename(new)
    for path, (text, changed) in texts.items():
        if changed:
            write(path, text)
    for folder in {parent for old in moved for parent in old.parents if BRAIN in parent.parents}:
        while folder != BRAIN and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
    return mended


def not_english():
    """Every folder and file of the vault whose name still needs English letters, folders first."""
    odd = [path for path in sorted(BRAIN.rglob("*")) if not path.name.isascii()
           and not {"assets", *SKIP_DIRS} & set(path.relative_to(ROOT).parts)]
    return [path for path in odd if path.is_dir()] + [path for path in odd if path.is_file()]


def cmd_rename(args):
    if not args.list:
        odd = not_english()
        if not odd:
            print("every file and folder has an English name")
            return
        print("# Put an English name in place of each `?`: two to five words that say what the page is. Then `brain.py rename <this file>`.")
        for path in odd:
            dated = DATED.match(path.name)
            new = "?/" if path.is_dir() else (f"{dated.group(1)}-" if dated else "") + "?" + path.suffix
            title = title_of(path) if path.suffix == ".md" else path.stem
            print(f"{rel(path)}{'/' if path.is_dir() else ''} -> {new}  # {title}")
        return
    names = {}
    for line in read(Path(args.list).expanduser()).splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        old, _, new = line.split("  # ")[0].partition(" -> ")
        old, new = ROOT / old.strip().rstrip("/"), new.strip().rstrip("/")
        if not old.exists():
            fail(f"no such file or folder: {rel(old)}")
        if "/" in new or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", new):
            fail(f"not an English file name: «{new}» for {rel(old)}")
        names[old] = new
    moved = {}
    for path in sorted(BRAIN.rglob("*")):
        if path.is_file():
            steps = [path, *path.parents][: len(path.relative_to(BRAIN).parts)]
            new = BRAIN.joinpath(*(names.get(step, step.name) for step in reversed(steps)))
            if new != path:
                moved[path] = new
    if not args.apply:
        for old, new in moved.items():
            print(f"{rel(old)} -> {rel(new)}")
        print(f"\n{len(moved)} file(s) would get a new name. Nothing was changed; add --apply to do it.")
        return
    mended = rename_all(moved)
    write_maps()
    left = len(not_english())
    print(f"renamed {len(moved)} file(s), mended links in {mended} page(s)" + (f"; {left} name(s) still need one" if left else ""))
    print("next: run `python3 scripts/brain.py check`.")


def cmd_person(args):
    slug = english_name(args.slug, args.name)
    folder = BRAIN / "work" / "people" / slug
    index = folder / f"{slug}.md"
    if index.exists():
        fail(f"{rel(index)} already exists")
    text = read(TEMPLATES / "TEMPLATE-person.md")
    for key, value in {"person": args.name, "role": args.role, "date": TODAY}.items():
        text = text.replace("{{" + key + "}}", value)
    write(index, text)
    (folder / "sessions").mkdir(parents=True, exist_ok=True)
    people = BRAIN / "work" / "people" / "people.md"
    lines = read(people).splitlines()
    last_row = max(i for i, line in enumerate(lines) if line.startswith("|"))
    lines.insert(last_row + 1, f"| {args.name} | {args.role} | {link(index, people.parent, args.name)} |")
    write(people, "\n".join(lines) + "\n")
    write_maps()
    print(f"created: {rel(index)}\nlisted in: {rel(people)}")
    print(f"next: `python3 scripts/brain.py new mentor-session --person {slug} --slug ... --title ... --summary ...`")


def cmd_path(args):
    args.name = english_name(args.name, args.title)
    folder = BRAIN / "work" / "learning" / args.name
    index = folder / f"{args.name}.md"
    if folder.exists():
        fail(f"{rel(folder)} already exists. Existing learning paths: {choices('work/learning')}")
    goals = all_goals()
    for goal in args.goal + args.support:
        if goal not in goals or goal.startswith("P"):
            fail(f"unknown work goal `{goal}`. Known: {', '.join(g for g in goals if g.startswith('G')) or 'none'}")
    work_index = BRAIN / "work" / "work.md"
    text = read(TEMPLATES / "TEMPLATE-learning-path.md")
    values = {"title": args.title, "date": TODAY, "why": args.why, "goals": ", ".join(args.goal),
              "support": ", ".join(args.support), "back": link(work_index, folder, title_of(work_index))}
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    write(index, text)
    (folder / "sessions").mkdir(parents=True, exist_ok=True)
    entry = f"- {link(index, work_index.parent, args.title)}: {args.why}"
    write(work_index, insert_under_heading(read(work_index), "یادگیری", entry))
    maps = write_maps()
    print(f"created: {rel(index)}\nlisted in: {rel(work_index)} under «یادگیری»")
    if maps:
        print("rebuilt: " + ", ".join(maps))
    print(f"next: fill the [bracketed placeholders] in the new page, then add notes with "
          f"`brain.py new learning-note --topic {args.name} ...` or `new learning-session --topic {args.name} ...`.")


def facts_file(scope):
    return SCOPES[scope]["dir"] / "facts.md"


def fact_lines(text):
    """(line number, heading, parsed line) of every fact line outside the history."""
    heading, found = None, []
    for number, line in enumerate(text.splitlines()):
        if line.startswith("## "):
            heading = line[3:].strip()
        fact = FACT_LINE.match(line)
        if fact and heading != HISTORY:
            found.append((number, heading, fact))
    return found


def days_since(date):
    return (datetime.date.fromisoformat(TODAY) - datetime.date.fromisoformat(date)).days


def lifetimes(text):
    """{heading: days its lines hold}, from the «اعتبار هر خط: …» line under each heading; None is for ever."""
    heading, found = None, {}
    for line in text.splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        elif heading and line.startswith("اعتبار هر خط") and LIFETIME.search(line):
            found[heading] = PERIODS[LIFETIME.search(line).group(1)]
    return found


def holds_days(heading, fact, by_heading):
    """Days a fact holds from its last date: its own «اعتبار …», else its heading's; None is for ever."""
    own = LIFETIME.search(fact["source"])
    return PERIODS[own.group(1)] if own else by_heading.get((heading or "").removesuffix(WAITING))


def past_its_time(text, slack=0):
    """(line number, heading, fact) of each fact that outlived its time and is not on a waiting list yet."""
    by_heading = lifetimes(text)
    return [(number, heading, fact) for number, heading, fact in fact_lines(text)
            if heading != PROPOSED_FACTS and not heading.endswith(WAITING)
            and holds_days(heading, fact, by_heading) is not None
            and days_since(fact["date"]) > holds_days(heading, fact, by_heading) + slack]


def same_subject(text, sentences):
    """The sentences that speak of the same thing as `text`: a shared name, or two shared uncommon words."""
    groups = name_groups()
    names = lambda s: {i for i, group in enumerate(groups) if any(form in squash(s) for form in group)}
    words = lambda s: {w for w in re.findall(r"\w+", fold(s)) if len(w) > 3}
    often = collections.Counter(w for sentence in sentences for w in words(sentence))
    rare = lambda s: {w for w in words(s) if often[w] <= max(2, len(sentences) // 8)}
    return [s for s in sentences if s != text and (names(text) & names(s) or len(rare(text) & rare(s)) > 1)]


def print_same_subject(text, scope, why):
    """After a goal or a fact changes: name the facts it may have made untrue, so they are settled now."""
    facts = [fact["text"] for _, heading, fact in fact_lines(read(facts_file(scope))) if heading != PROPOSED_FACTS]
    related = same_subject(text, facts)
    if related:
        print(f"facts that speak of the same thing ({why}):")
        print("".join(f"  - {fact}\n" for fact in related), end="")
        print("  ask the user now, in one message, which of these still hold; then `fact retire` what changed "
              "and `fact keep` what holds.")


def freeze(scope):
    """Move each fact that outlived its time to its heading's waiting list. Returns how many."""
    path, moved = facts_file(scope), 0
    while path.exists() and past_its_time(read(path)):
        text = read(path)
        number, heading, _ = past_its_time(text)[0]
        lines = text.splitlines()
        line = lines.pop(number)
        if heading + WAITING not in headings(text):  # the waiting list sits right under the section it belongs to
            end = section_bounds(lines, heading)[1]
            lines[end:end] = [f"## {heading}{WAITING}", "", WAITING_NOTE, ""]
        write(path, touch_updated(insert_under_heading("\n".join(lines) + "\n", heading + WAITING, line)))
        moved += 1
    return moved


def review(scope, days):
    """The sheet of the weekly review: what waits for a yes, and what this week's notes and goals speak of."""
    moved = freeze(scope)
    facts = fact_lines(read(facts_file(scope)))
    by_heading = lifetimes(read(facts_file(scope)))
    waiting = [(heading, fact) for _, heading, fact in facts if heading and heading.endswith(WAITING)]
    print(f"review of {rel(facts_file(scope))} on {TODAY}"
          + (f"; {moved} fact(s) outlived their time without a yes and moved to a waiting list" if moved else ""))
    dated = sorted((path for path in notes() if DATED.match(path.name) and scope_of(path) == scope), key=lambda path: path.name)
    print(f"\nA. waiting for the user's yes ({len(waiting)}):")
    for number, (heading, fact) in enumerate(waiting, 1):
        print(f"  {number}. [{heading.removesuffix(WAITING)}] {fact['text']}  (last yes {fact['date']}, {days_since(fact['date'])} days ago)")
        named = [group for group in name_groups() if any(form in squash(fact["text"]) for form in group)]
        newer = [path for path in dated if DATED.match(path.name).group(1) > fact["date"]
                 and any(form in squash(title_of(path) + read(path)) for group in named for form in group)]
        for path in newer[-3:]:
            print(f"       since then: {rel(path)}  ·  {title_of(path)}")
    recent = [path for path in dated if days_since(DATED.match(path.name).group(1)) <= days]
    goals = [f"{goal['id']} · {goal['title']}" for goal in load_goals(scope).values()
             if re.search(r"\d{4}-\d{2}-\d{2}", goal["fields"].get(RECORDED, ""))
             and days_since(re.search(r"\d{4}-\d{2}-\d{2}", goal["fields"][RECORDED]).group(0)) <= days]
    print(f"\nB. facts about now that the last {days} days speak of ({len(recent)} dated note(s), {len(goals)} goal(s) set or changed):")
    spoken = False
    for _, heading, fact in facts:
        named = [group for group in name_groups() if any(form in squash(fact["text"]) for form in group)]
        speaks = lambda text: any(form in squash(text) for group in named for form in group)
        new = [g for g in goals if speaks(g)] + [rel(path) for path in recent if speaks(title_of(path) + read(path))][-4:]
        about_now = not heading.endswith(WAITING) and (holds_days(heading, fact, by_heading) or 10 ** 6) <= NOW_DAYS
        if about_now and new:
            spoken = True
            print(f"  - {fact['text']}")
            print("".join(f"       new: {item}\n" for item in new), end="")
    if not spoken:
        print("  none.")
    print(f"""
what to do with this sheet, once, as the weekly review:
  1. Read each fact of A and B against the notes and goals listed under it.
     - They show it still holds: `fact keep --match "…" --from-notes`, and do not ask about it.
     - They show it changed: it goes in the message as «به نظرم عوض شده به …».
     - A fact of A with nothing to go on goes in the message as «هنوز درسته؟». A fact of B with nothing against it is left alone.
  2. Send the user ONE short message in Persian with only those open facts, numbered, so they can answer «۱ آره، ۲ نه، …».
     With nothing open, say in one line that the facts are up to date.
  3. On their answer: still true -> `fact keep --match "…"`; changed -> `fact retire --match "…" --replaced-by "…"`,
     then `fact add`; true and lasting, not a passing state -> `fact keep --match "…" --heading "<a lasting heading>"`.
Outside this review do not ask about waiting facts: say «تا <its date> این‌طور بود» and go on.""")


def find_fact(lines, match):
    # A retired line in the history often repeats the words of the line that replaced it, so it does not count.
    hits = [number for number, _, _ in fact_lines("\n".join(lines)) if squash(match) in squash(lines[number])]
    if len(hits) != 1:
        fail(f"--match must hit exactly one fact line; `{match}` hit {len(hits)}. Run `brain.py fact list`.")
    return hits[0]


def cmd_fact(args):
    path = facts_file(args.scope)
    text = read(path)
    if args.action == "list":
        heading = None
        for line in split_frontmatter(text)[1].splitlines():
            if line.startswith("## "):
                heading = line[3:]
            elif line.startswith("- "):
                print(f"[{heading}] {line[2:]}")
        return
    if args.action == "review":
        review(args.scope, args.days)
        return
    args.heading = heading_named(text, args.heading)
    lines = text.splitlines()
    if args.action == "keep":
        at = find_fact(lines, args.match)
        fact = FACT_LINE.match(lines[at])
        if not fact:
            fail("that line is not a well-formed fact line")
        home = next(heading for number, heading, _ in fact_lines(text) if number == at)
        heading = args.heading or home.removesuffix(WAITING)
        if heading not in headings(text) or heading == HISTORY:
            fail(f"no heading «{heading}». Use one of: " + to_type(h for h in headings(text) if h != HISTORY))
        known = fact["source"].split(STILL)[0] if STILL in fact["source"] else f"{fact['source']}، {fact['date']}"
        del lines[at]
        seen = " طبق یادداشت‌های تازه" if args.from_notes else ""  # the notes said so, not the user
        text = insert_under_heading("\n".join(lines) + "\n", heading, f"- {fact['text']} ({known}{STILL}{seen}، {TODAY})")
        write(path, touch_updated(text))
        days = holds_days(heading, FACT_LINE.match(f"- {fact['text']} ({known}{STILL}{seen}، {TODAY})"), lifetimes(text))
        print(f"kept under «{heading}»" + (f", good for {days} more days" if days else ", with no end date"))
        print("next: run `python3 scripts/brain.py check`.")
        return
    if args.action == "add":
        heading = PROPOSED_FACTS if args.proposed else args.heading
        if heading not in headings(text) or heading == HISTORY:
            fail(f"no heading «{heading}» in {rel(path)}. Use one of: "
                 + to_type(h for h in headings(text) if h not in (HISTORY, "هنوز نمی‌دانیم")))
        source = args.source
        if args.proposed and not source.startswith("برداشت AI"):
            source = "برداشت AI" + (f" از {source}" if source and source != "گفتهٔ خودم" else "")
        sentence = args.text.strip()
        if sentence[-1] not in ".؟!":
            sentence += "."
        if args.valid:
            source += f"؛ اعتبار {args.valid}"
        text = insert_under_heading(text, heading, f"- {sentence} ({source}، {args.date or TODAY})")
        days = holds_days(heading, FACT_LINE.match(f"- {sentence} ({source}، {TODAY})"), lifetimes(text))
        print(f"added under «{heading}» in {rel(path)}; "
              + (f"it holds for {days} days from its date, then the weekly review asks about it" if days
                 else "it holds until the user says otherwise (pass --valid when it is about a passing state)"))
        print_same_subject(sentence, args.scope, "the new fact may replace one of them")
        goals = same_subject(sentence, [f"{g['id']} · {g['title']}" for g in load_goals(args.scope).values()])
        if goals:
            print("goals that speak of the same thing: " + " | ".join(goals))
            print("  a goal lives only in goals.md: when the new line just restates one, retire it and point to the goal.")
    elif args.action == "confirm":
        at = find_fact(lines, args.match)
        fact = FACT_LINE.match(lines[at])
        if not fact:
            fail("that line is not a well-formed fact line")
        if args.heading not in headings(text):
            fail(f"no heading «{args.heading}». Use one of: " + to_type(headings(text)))
        del lines[at]
        text = insert_under_heading("\n".join(lines) + "\n", args.heading,
                                    f"- {fact.group('text')} (گفتهٔ خودم، {TODAY})")
        print(f"confirmed and moved under «{args.heading}»")
    elif args.action == "retire":
        at = find_fact(lines, args.match)
        fact = FACT_LINE.match(lines[at])
        if not fact:
            fail("that line is not a well-formed fact line")
        del lines[at]
        old = fact.group("text").rstrip(".")
        retired = (f"- {old}. بعد عوض شد به: {args.replaced_by.strip().rstrip('.')}. "
                   f"({fact.group('source')}، {fact.group('date')} تا {TODAY})")
        text = insert_under_heading("\n".join(lines) + "\n", HISTORY, retired)
        print(f"retired into «{HISTORY}». Now add the new fact with `brain.py fact add`.")
    write(path, touch_updated(text))
    if args.scope == "work":
        print("next: if this changes who the user is, their current work, or how to talk to them, "
              "edit the matching line in Brain/me/profile.md. Then run `python3 scripts/brain.py check`.")
    else:
        print("next: run `python3 scripts/brain.py check`.")


def cmd_goal(args):
    if args.action == "list":
        for goal in all_goals().values():
            print(f"{goal['id']} · {goal['title']}")
            for key, value in goal["fields"].items():
                print(f"    {key}: {value}")
        return
    if args.action == "add":
        path = SCOPES[args.scope]["dir"] / "goals.md"
        prefix = SCOPES[args.scope]["prefix"]
        numbers = [int(g[1:]) for g in load_goals(args.scope)]
        goal_id = f"{prefix}{max(numbers, default=0) + 1}"
        status = PROPOSED if args.proposed else ACTIVE
        source = args.source or ("برداشت AI" if args.proposed else "گفتهٔ خودم")
        block = [f"## {goal_id} · {args.title}", "",
                 f"- {STATUS}: {status}", f"- {PRIORITY}: {args.priority or ''}".rstrip(),
                 f"- {HORIZON}: {args.horizon or ''}".rstrip(), f"- {WHY}: {args.why}",
                 f"- {SIGN}: {args.sign}", f"- {RECORDED}: {source}، {TODAY}", ""]
        lines = read(path).splitlines()
        tail = next((i for i, line in enumerate(lines) if line.strip() == f"## {HISTORY}"), len(lines))
        lines[tail:tail] = block
        write(path, touch_updated("\n".join(lines) + "\n"))
        print(f"added {goal_id} to {rel(path)}")
    elif args.action == "set":
        scope = "personal" if args.id.startswith("P") else "work"
        path = SCOPES[scope]["dir"] / "goals.md"
        if args.id not in load_goals(scope):
            fail(f"unknown goal `{args.id}`")
        updates = {STATUS: args.status, PRIORITY: args.priority, HORIZON: args.horizon,
                   WHY: args.why, SIGN: args.sign}
        updates = {k: v for k, v in updates.items() if v is not None}
        if args.status and args.status not in STATUSES:
            fail(f"--status must be one of: {' | '.join(STATUSES)}")
        lines, inside = read(path).splitlines(), False
        for i, line in enumerate(lines):
            head = GOAL_HEAD.match(line)
            if head:
                inside = head.group(1) == args.id
                if inside and args.title:
                    lines[i] = f"## {args.id} · {args.title}"
                continue
            if line.startswith("## "):
                inside = False
            field = FIELD.match(line)
            if inside and field and field.group(1).strip() in updates:
                lines[i] = f"- {field.group(1).strip()}: {updates[field.group(1).strip()]}"
            if inside and field and field.group(1).strip() == RECORDED and args.status == ACTIVE:
                lines[i] = f"- {RECORDED}: گفتهٔ خودم، {TODAY}"
        write(path, touch_updated("\n".join(lines) + "\n"))
        print(f"updated {args.id} in {rel(path)}")
    else:  # link / unlink
        note = (ROOT / args.note).resolve()
        if not note.exists():
            fail(f"no such note: {args.note} (give the path from the repo root)")
        if args.goal not in all_goals():
            fail(f"unknown goal `{args.goal}`. Known: {', '.join(all_goals()) or 'none'}")
        if args.goal.startswith("P") != (scope_of(note) == "personal"):
            fail("work notes take G goals and personal notes take P goals; the two sides stay apart")
        text = read(note)
        meta = parse_frontmatter(text)
        direct, support = as_list(meta.get("goals")), as_list(meta.get("goals_support"))
        direct = [g for g in direct if g != args.goal]
        support = [g for g in support if g != args.goal]
        if args.action == "link":
            (support if args.support else direct).append(args.goal)
        text = set_frontmatter(text, "goals", direct)
        text = set_frontmatter(text, "goals_support", support)
        write(note, text)
        print(f"{args.action}ed {args.goal} on {rel(note)}")
    maps = write_maps()
    if maps:
        print("rebuilt: " + ", ".join(maps))
    if args.action in ("add", "set"):
        goal = load_goals("personal" if (args.id or "").startswith("P") else args.scope).get(args.id or goal_id)
        print_same_subject(f"{goal['title']} {goal['fields'].get(WHY, '')}", "personal" if goal["id"].startswith("P") else "work",
                           "the goal may have made one of them untrue")
        print("next: bring the «هدف‌های من» lines of the profile card in line with the goals, set its `updated`, "
              "then run `python3 scripts/brain.py check`.")
        return
    print("next: run `python3 scripts/brain.py check`.")


def cmd_map(_args):
    changed = write_maps()
    print("rebuilt: " + ", ".join(changed) if changed else "goal maps already up to date")


def cmd_project(args):
    args.name = english_name(args.name, args.title)
    folder = BRAIN / "work" / "projects" / args.name
    index = folder / f"{args.name}.md"
    if folder.exists():
        fail(f"{rel(folder)} already exists. Existing projects: {choices('work/projects')}")
    goals = all_goals()
    for goal in args.goal + args.support:
        if goal not in goals or goal.startswith("P"):
            fail(f"unknown work goal `{goal}`. Known: {', '.join(g for g in goals if g.startswith('G')) or 'none'}")
    work_index = BRAIN / "work" / "work.md"
    text = read(TEMPLATES / "TEMPLATE-project.md")
    values = {"title": args.title, "date": TODAY, "why": args.why, "goals": ", ".join(args.goal),
              "support": ", ".join(args.support), "back": link(work_index, folder, title_of(work_index))}
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    write(index, text)
    write(work_index, insert_under_heading(read(work_index), "پروژه‌ها", f"- {link(index, work_index.parent, args.title)}: {args.why}"))
    write_maps()
    print(f"created: {rel(index)}\nlisted in: {rel(work_index)} under «پروژه‌ها»")
    print(f"next: `python3 scripts/brain.py new project-note --project {args.name} --slug ... --title ... --summary ...`")


RULES = re.compile(r"<!-- brain:rules:start.*?<!-- brain:rules:end -->", re.S)
LAUNCHER = Path("scripts") / "brain.py"


def rules_block():
    """The rules every vault shares. They live in the template and are copied into each vault's AGENTS.md."""
    return RULES.search(read(ENGINE / "template" / "AGENTS.md")).group(0)


def cmd_sync(_args):
    agents = ROOT / "AGENTS.md"
    text = read(agents) if agents.exists() else ""
    if not RULES.search(text):
        fail(f"AGENTS.md has no `<!-- brain:rules:start -->` … `<!-- brain:rules:end -->`; put the two lines where the shared rules go")
    changed = []
    old_pages = {BRAIN / old: BRAIN / new for old, new in OLD_PAGES.items() if (BRAIN / old).exists()}
    if old_pages:
        rename_all(old_pages)
        changed.append(f"{len(old_pages)} page(s) got their English names")
        text = read(agents)
    new = RULES.sub(lambda _: rules_block(), text, count=1)
    if new != text:
        write(agents, new)
        changed.append("AGENTS.md (only between the two brain:rules lines)")
    launcher = read(ENGINE / "template" / LAUNCHER)
    if not (ROOT / LAUNCHER).exists() or read(ROOT / LAUNCHER) != launcher:
        write(ROOT / LAUNCHER, launcher)
        changed.append(str(LAUNCHER))
    import connect
    own = connect.sync_own()
    changed += own
    if (ROOT / ".codex" / "agents").is_dir():
        done = subprocess.run([sys.executable, str(ENGINE / "scripts" / "sync-agents.py")], capture_output=True, text=True, env={**os.environ, "BRAIN_VAULT": str(ROOT)})
        changed += [line.split(": ", 1)[-1] for line in done.stdout.splitlines() if line.startswith("wrote: ")]
    if connect.mend_hermes():
        changed.append("the folder Hermes reads the skills from")
    changed += write_maps()
    print("updated: " + ", ".join(changed) if changed else "already up to date")
    if not old_pages:
        print("no note was touched")
    if not_english():
        print(f"{len(not_english())} name(s) are not in English letters yet: `brain.py rename` lists them")
    if own:
        print("Claude Code and Codex see a new expert or skill in the next session; in the chat, /new is enough")


def cmd_init(args):
    """A new vault from the template. A file that is already there is never written over."""
    target, made, kept = Path(args.folder).expanduser().resolve(), 0, []
    for source in sorted((ENGINE / "template").rglob("*")):
        if source.is_dir() or "__pycache__" in source.parts:
            continue
        name = source.relative_to(ENGINE / "template")
        name = name.with_name(".gitignore") if name.name == "gitignore" else name
        if (target / name).exists():
            kept.append(str(name))
            continue
        write(target / name, read(source).replace("{{date}}", TODAY).replace("{{name}}", args.name))
        made += 1
    print(f"vault: {target}\nmade {made} file(s)" + (f"; left {len(kept)} that were already there: {', '.join(kept[:6])}" if kept else ""))
    # The launcher looks where the tools put a plugin. A plugin that sits anywhere else is written down once.
    config = target / "brain.toml"
    alone = {key: value for key, value in os.environ.items() if key not in ("BRAIN_ENGINE", "BRAIN_VAULT")}
    seen = subprocess.run([sys.executable, str(target / LAUNCHER), "map"], capture_output=True, text=True, env=alone)
    if seen.returncode and "plugin was not found" in seen.stderr and "\nengine" not in read(config):
        write(config, re.sub(r"(?m)^# engine = .*$", lambda _: f'engine = "{ENGINE.as_posix()}"', read(config), count=1))
        print(f"the plugin is in {ENGINE}; written into brain.toml")
        subprocess.run([sys.executable, str(target / LAUNCHER), "map"], capture_output=True, env=alone)
    print(f"next: cd {target} && python3 scripts/brain.py check")


def cmd_youtube(args):
    sys.exit(subprocess.run([sys.executable, str(ENGINE / "scripts" / "youtube.py"), args.link],
                            env={**os.environ, "BRAIN_VAULT": str(ROOT)}).returncode)


def cmd_check(_args):
    maps = write_maps()  # the generated pages follow the notes; nobody has to remember to rebuild them
    if maps:
        print("rebuilt: " + ", ".join(maps), flush=True)
    sys.exit(subprocess.run([sys.executable, str(ENGINE / "scripts" / "check-vault.py")],
                            env={**os.environ, "BRAIN_VAULT": str(ROOT)}).returncode)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="goals, topics, inbox; run this first").set_defaults(run=cmd_status)
    sub.add_parser("map", help="rebuild the map of files and the goal maps").set_defaults(run=cmd_map)
    sub.add_parser("check", help="health check").set_defaults(run=cmd_check)

    find = sub.add_parser("find", help="find notes by words, however the Persian was typed")
    find.add_argument("words", nargs="+", help="what to look for, typed any way; a name may be in any of its spellings")
    find.add_argument("--limit", type=int, default=8, help="how many notes to list; default 8")
    find.add_argument("--personal", action="store_true", help="also search Brain/personal (only in a personal conversation)")
    find.add_argument("--old", action="store_true", help="also show replaced notes and each page's history")
    find.set_defaults(run=cmd_find)

    new = sub.add_parser("new", help="create a note from its template and link it from its index")
    new.add_argument("kind", choices=NOTE_KINDS)
    new.add_argument("--title", required=True, help="the note's title, in the user's language")
    new.add_argument("--summary", required=True, help="one sentence for the index: what it is and how it relates")
    new.add_argument("--slug", help="the file name after the date: two to five English words, like first-price; not needed when the title is in English")
    new.add_argument("--project", help="folder name under Brain/work/projects")
    new.add_argument("--topic", help="folder name under Brain/work/learning")
    new.add_argument("--person", help="folder name under Brain/work/people")
    new.add_argument("--said", choices=["ویس", "پیام", "جلسه", "نقل من"], help="mentor-session: how the words reached us")
    new.add_argument("--goal", action="append", default=[], help="goal id this note serves; repeatable")
    new.add_argument("--about", action="append", default=[], help="another topic the note speaks of; it waits at that board too; repeatable")
    new.set_defaults(run=cmd_new)

    move = sub.add_parser("move", help="move notes or assets inside Brain/; links and index lines follow")
    move.add_argument("paths", nargs="+", metavar="path",
                      help="the files to move, then the folder they go to (or, for one file, its new path)")
    move.add_argument("--heading", help="the heading of the new index that lists the note, when the folder has no usual one")
    move.set_defaults(run=cmd_move)

    person = sub.add_parser("person", help="add a person the user learns from")
    person.add_argument("--name", required=True, help="their name, as the owner writes it")
    person.add_argument("--slug", help="the same name in English letters, for the folder, like mina")
    person.add_argument("--role", required=True, help="one phrase: who they are to the user")
    person.set_defaults(run=cmd_person)

    path = sub.add_parser("path", help="start a new learning path (a topic under Brain/work/learning)")
    path.add_argument("--name", required=True, help="folder name in Latin letters, like product-thinking")
    path.add_argument("--title", required=True, help="the path's title, in the user's language")
    path.add_argument("--why", required=True, help="one sentence: why the user is learning this now")
    path.add_argument("--goal", action="append", default=[], help="goal it serves directly; repeatable")
    path.add_argument("--support", action="append", default=[], help="goal it supports; repeatable")
    path.set_defaults(run=cmd_path)

    project = sub.add_parser("project", help="start a new project (a topic under Brain/work/projects)")
    project.add_argument("--name", required=True, help="folder name in Latin letters, like my-shop")
    project.add_argument("--title", required=True, help="the project's title, in the user's language")
    project.add_argument("--why", required=True, help="one sentence: what the project is for")
    project.add_argument("--goal", action="append", default=[], help="goal it serves directly; repeatable")
    project.add_argument("--support", action="append", default=[], help="goal it supports; repeatable")
    project.set_defaults(run=cmd_project)

    import board
    now = sub.add_parser("now", help="what is true today in a topic; each line has a source and a date")
    now.add_argument("action", choices=["show", "set", "keep", "drop"])
    now.add_argument("--topic", help="folder name of a project, a learning path or a person")
    now.add_argument("--text", help="set: one plain sentence that is true today")
    now.add_argument("--match", help="set: replace the line with these words; drop: take that line off")
    now.add_argument("--from", dest="note", help="set: the note that says so, from the vault root")
    now.add_argument("--source", default="گفتهٔ خودم", help="set: where it comes from, when no note says it")
    now.add_argument("--date", help="set: since when it is true, YYYY-MM-DD; default the note's date, else today")
    now.add_argument("--why", help="drop: why the line goes")
    now.set_defaults(run=board.cmd_now)

    replace = sub.add_parser("replace", help="mark a note whose place another note took")
    replace.add_argument("old", help="the note that no longer holds, from the vault root")
    replace.add_argument("--by", required=True, help="the note that took its place")
    replace.add_argument("--part", help="only this part no longer holds; say which, in a few words")
    replace.set_defaults(run=board.cmd_replace)

    task = sub.add_parser("task", help="things to be done; a task has a doer and an end, an idea waits for a yes")
    task.add_argument("action", choices=["add", "list", "done", "drop", "start", "later", "where"])
    task.add_argument("--to", help="where: files, github:me/tasks or gitlab:group/project; the open tasks go along")
    task.add_argument("--scope", choices=SCOPES, default="work")
    task.add_argument("--text", help="add: what is to be done, starting with the thing itself")
    task.add_argument("--topic", help="add, list: the project, learning path or person it belongs to")
    task.add_argument("--due", help="add, later: a day the user gave, in their own words («پنج شنبه», «13 دی») or as YYYY-MM-DD")
    task.add_argument("--from", dest="note", help="add: the note it came out of, from the vault root")
    task.add_argument("--source", default="گفتهٔ خودم", help="add: where it comes from, when there is no note")
    task.add_argument("--idea", action="store_true", help="add: the user has not said to do it yet")
    task.add_argument("--id", help="done, drop, start, later: the task, like T3")
    task.add_argument("--result", help="done: what came of it, in one sentence")
    task.add_argument("--why", help="drop: why it is not needed any more")
    task.set_defaults(run=board.cmd_task)

    weekly = sub.add_parser("review", help="the sheet of the weekly review: facts, boards, tasks, open questions")
    weekly.add_argument("--days", type=int, default=7, help="how many days back counts as new; default 7")
    weekly.set_defaults(run=board.cmd_review)

    import connect
    sub.add_parser("setup", help="what of the setup is done and what is still open").set_defaults(run=connect.cmd_setup)

    sub.add_parser("update", help="the newest version of the plugin, then the vault's copies of what it shares; no note is touched").set_defaults(run=connect.cmd_update)
    news = sub.add_parser("news", help="what changed since a version")
    news.add_argument("--since", default="0.0.0")
    news.set_defaults(run=connect.cmd_news)

    import exam
    import hear
    import when
    heard = sub.add_parser("hear", help="take a message of the owner apart: what each sentence asks for, its days, what it speaks of")
    heard.add_argument("words", nargs="+", help="the message itself, in single quotes")
    heard.set_defaults(run=hear.cmd_hear)
    dated = sub.add_parser("when", help="the date of a day named in Persian, Iranian calendar included")
    dated.add_argument("words", nargs="+", help="like 'تا پنج شنبه', '13 دی' or 'دو هفته دیگه'")
    dated.set_defaults(run=when.cmd_when)
    summed = sub.add_parser("sum", help="plain arithmetic, like '900 - 20%%'")
    summed.add_argument("words", nargs="+")
    summed.set_defaults(run=hear.cmd_sum)
    sat = sub.add_parser("exam", help="is a cheaper model good enough? eighteen Persian messages on a made-up brain, graded by what is in the files")
    sat.add_argument("--model", help="its name at the provider; run it through Hermes")
    sat.add_argument("--provider", default="openrouter")
    sat.add_argument("--only", nargs="+", metavar="question")
    sat.add_argument("--dollars", type=float, default=1.0, help="stop asking when this much is spent; default 1")
    sat.add_argument("--seconds", type=int, default=240, help="how long one message may take")
    sat.add_argument("--at-once", type=int, default=2)
    sat.add_argument("--login", action="store_true", help="in the owner's own terminal: a key that only the exam has")
    sat.add_argument("--results", action="store_true", help="every model that sat the exam here")
    sat.add_argument("--prepare", metavar="folder", help="for another tool: a brain and a message for each question")
    sat.add_argument("--grade", metavar="folder", help="grade the ANSWER.txt files of a prepared folder")
    sat.set_defaults(run=exam.cmd_exam)

    start = sub.add_parser("start", help="for the owner's own terminal: a brain and its chat, from nothing, step by step")
    start.add_argument("folder", nargs="?", default="~/my-brain")
    start.set_defaults(run=connect.cmd_start)

    hermes = sub.add_parser("hermes", help="connect Hermes to this vault; shows what it would change, --apply does it")
    hermes.add_argument("--apply", action="store_true")
    hermes.add_argument("--deliver", help="also schedule the weekly review and send it there, like telegram")
    hermes.add_argument("--soul", action="store_true", help="let Hermes take its character from hermes/SOUL.md of the vault")
    hermes.set_defaults(run=connect.cmd_hermes)

    skill = sub.add_parser("skill", help="skills of the owner's own: steps that repeat")
    skill.add_argument("action", choices=["list", "add"])
    skill.add_argument("--name", help="add: in Latin letters, like monthly-report")
    skill.add_argument("--title", help="add: its name in the owner's language")
    skill.add_argument("--about", help="add: one phrase, what it does")
    skill.set_defaults(run=connect.cmd_skill)

    expert = sub.add_parser("expert", help="experts of the owner's own: someone to ask")
    expert.add_argument("action", choices=["list", "add", "sync"])
    expert.add_argument("--name", help="add: in Latin letters, like tax-expert")
    expert.add_argument("--title", help="add: its name in the owner's language")
    expert.add_argument("--about", help="add: one phrase, what it is asked about")
    expert.set_defaults(run=connect.cmd_expert)

    sub.add_parser("sync", help="bring AGENTS.md up to this version, and show every tool the owner's own experts and skills").set_defaults(run=cmd_sync)
    init = sub.add_parser("init", help="make a new, empty vault in a folder")
    init.add_argument("folder")
    init.add_argument("--name", default="My Brain", help="the vault's name")
    init.set_defaults(run=cmd_init)
    rename = sub.add_parser("rename", help="list what has no English name yet; with that list filled in, rename it all and mend every link")
    rename.add_argument("list", nargs="?", help="the filled-in list")
    rename.add_argument("--apply", action="store_true", help="do it; without this it only shows what would change")
    rename.set_defaults(run=cmd_rename)
    youtube = sub.add_parser("youtube", help="print the transcript of a YouTube video")
    youtube.add_argument("link")
    youtube.set_defaults(run=cmd_youtube)

    fact = sub.add_parser("fact", help="add, confirm, keep, retire, review, or list facts about the user")
    fact.add_argument("action", choices=["add", "confirm", "keep", "retire", "review", "list"])
    fact.add_argument("--scope", choices=SCOPES, default="work")
    fact.add_argument("--heading", help="the section the fact belongs under")
    fact.add_argument("--text", help="add: one full first-person sentence")
    fact.add_argument("--source", default="گفتهٔ خودم", help="add: گفتهٔ خودم | تصمیم خودم | از [note](link)")
    fact.add_argument("--date", help="add: YYYY-MM-DD the fact is known from; default today")
    fact.add_argument("--proposed", action="store_true", help="add: an AI inference awaiting the user's yes")
    fact.add_argument("--match", help="confirm/keep/retire: text that appears in exactly one fact line")
    fact.add_argument("--valid", choices=list(PERIODS),
                      help="add: how long this fact holds, when that differs from its heading's «اعتبار هر خط»")
    fact.add_argument("--days", type=int, default=7, help="review: how many days back counts as new; default 7")
    fact.add_argument("--from-notes", dest="from_notes", action="store_true",
                      help="keep: new notes show the fact still holds; the user was not asked")
    fact.add_argument("--replaced-by", dest="replaced_by", help="retire: what is true now")
    fact.set_defaults(run=cmd_fact)

    goal = sub.add_parser("goal", help="add, change, or list goals; link notes to them")
    goal.add_argument("action", choices=["add", "set", "link", "unlink", "list"])
    goal.add_argument("--scope", choices=SCOPES, default="work")
    goal.add_argument("--id", help="set: goal id, like G1")
    goal.add_argument("--title")
    goal.add_argument("--why", help="why this goal matters to the user")
    goal.add_argument("--sign", help="the observable sign that the goal is reached")
    goal.add_argument("--horizon", help="target month, YYYY-MM")
    goal.add_argument("--priority", choices=["1", "2", "3"], help="1 is the most important")
    goal.add_argument("--status", help=" | ".join(STATUSES))
    goal.add_argument("--source", help="add: where the goal came from; default گفتهٔ خودم")
    goal.add_argument("--proposed", action="store_true", help="add: an AI suggestion awaiting the user's yes")
    goal.add_argument("--note", help="link/unlink: note path from the repo root")
    goal.add_argument("--goal", help="link/unlink: goal id")
    goal.add_argument("--support", action="store_true", help="link: the note supports the goal indirectly")
    goal.set_defaults(run=cmd_goal)

    args = parser.parse_args()
    if (ROOT / ".agents" / PLUGIN).is_symlink():
        connect.follow_plugin()
    required = {
        ("fact", "add"): ["heading", "text"] if not getattr(args, "proposed", False) else ["text"],
        ("fact", "confirm"): ["match", "heading"], ("fact", "retire"): ["match", "replaced_by"],
        ("fact", "keep"): ["match"],
        ("goal", "add"): ["title", "why", "sign"], ("goal", "set"): ["id"],
        ("goal", "link"): ["note", "goal"], ("goal", "unlink"): ["note", "goal"],
        ("now", "set"): ["topic", "text"], ("now", "keep"): ["topic"], ("now", "drop"): ["topic", "match"],
        ("task", "add"): ["text"], ("task", "done"): ["id", "result"], ("task", "drop"): ["id", "why"],
        ("expert", "add"): ["name", "title", "about"], ("skill", "add"): ["name", "title", "about"],
        ("task", "start"): ["id"], ("task", "later"): ["id", "due"],
    }.get((args.command, getattr(args, "action", None)), [])
    missing = [f"--{name.replace('_', '-')}" for name in required if not getattr(args, name)]
    if missing:
        fail(f"`{args.command} {args.action}` needs {' '.join(missing)}")
    if not BRAIN.is_dir() and args.command not in ("init", "start", "exam"):
        fail(f"no vault here: {ROOT} has no Brain/ folder. Run this inside a vault, or make one with `init <folder>`")
    args.run(args)


if __name__ == "__main__":
    main()
