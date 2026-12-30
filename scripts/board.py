"""What holds today: the board of each topic, the notes whose place was taken, the task list and the weekly review.

A dated note is a newspaper: it stays as it was written. The board «وضعیت امروز» at the top of a topic's page is the one
place that says «now». Every line of it names its source and date, and a line that stops being true moves to the page's
«تاریخچه». A new note waits on the board's date line until somebody says what it changes, and `brain.py check` fails
while one waits, so a note cannot leave the board behind, not even one filed on the day the board was confirmed.
"""
import math
import re
from pathlib import Path

import brain
import issues
import when
from brain import BRAIN, DATED, FACT_LINE, HISTORY, ROOT, TODAY, days_since, fail, link, read, rel, squash, title_of, write

NOW = "وضعیت امروز"
UNREAD = "هنوز ندیده"  # then the notes the board was told about and has not taken in; the owner sees them there too
NOW_DATE = re.compile(rf"^به‌روز تا (\d{{4}}-\d{{2}}-\d{{2}})\.(?: {UNREAD}: .+)?\s*$")
NOW_LIMIT = 7  # a board is read at a glance; an eighth line means one of the seven is no news any more

OPEN, IDEA, DONE = "باز", "ایده", "تمام‌شده"
TASK = re.compile(r"^- \[(?P<mark>[ x])\] (?P<id>T\d+) · (?P<text>.+?) "
                  r"\((?P<meta>[^()]*(?:\([^()]*\)[^()]*)*)، (?P<date>\d{4}-\d{2}-\d{2})\)(?P<rest>.*)$")
DUE = re.compile(r"تا (\d{4}-\d{2}-\d{2})")
WAITING_ANSWER = "در انتظار پاسخ"

# How a page says «now» a second time, below its board: under a heading of its own, or in passing. Read on the folded text.
def spoken(*phrases):
    return re.compile(r"\b(?:" + "|".join(brain.fold(words).replace(" ", " ?") for words in phrases) + r")\b")


AGAIN = spoken("قدم بعدی", "قدم های بعدی", "از اینجا ادامه", "وضعیت فعلی", "تمرکز فعلی")
IN_PASSING = spoken("تمرکز فعلی", "در حال حاضر", "این روزها", "همین هفته")
DATED_PARTS = (NOW, HISTORY, "یادداشت", "جلسه")  # sections that hold the board, or things that carry their own date


# ---------- topics ----------

def topic_page(name):
    """The page of a topic, by the name of its folder."""
    pages = {folder.name: brain.topic_index(folder) for folder in brain.topic_folders()}
    for folder, page in pages.items():
        if page and squash(name) in (squash(folder), squash(title_of(page))):
            return page
    fail(f"no topic `{name}`. Available: {', '.join(name for name, page in pages.items() if page) or 'none yet'}")


def vault_file(name):
    path = Path(name)
    path = path if path.is_absolute() else ROOT / path
    if not path.is_file():
        fail(f"no such note: {name}. Give its path from the vault root; `brain.py find <words>` prints it")
    return path


def dated_notes(page):
    """The dated notes of a topic, oldest first, without those whose place was taken."""
    found = [path for path in brain.notes(page.parent) if DATED.match(path.name)
             and not brain.parse_frontmatter(read(path)).get("replaced")]
    return sorted(found, key=lambda path: DATED.match(path.name).group(1))


# ---------- the board ----------

def board(page):
    """(date the board was last confirmed, [(line number, line, parsed line or None)]); None when the page has no board."""
    lines = read(page).splitlines()
    bounds = brain.section_bounds(lines, NOW)
    if bounds is None:
        return None
    rows = range(*bounds)
    confirmed = next((match.group(1) for match in (NOW_DATE.match(lines[i]) for i in rows) if match), None)
    return confirmed, [(i, lines[i], FACT_LINE.match(lines[i])) for i in rows if lines[i].startswith("- ")]


def unread(page):
    """The notes this board was told about and has not taken in, its own or those filed under a person or another topic."""
    lines = read(page).splitlines()
    waiting = [i for i in range(*(brain.section_bounds(lines, NOW) or (0, 0))) if NOW_DATE.match(lines[i])]
    return [path for i in waiting[:1] for _, path in brain.line_links(lines[i], page.parent)
            if path.is_file() and not brain.parse_frontmatter(read(path)).get("replaced")]


def behind(page):
    """The notes whose word on this topic is not on its board yet: those dated after it, and those it was told about."""
    found = board(page)
    since = (found and found[0]) or ""
    late = [path for path in dated_notes(page) if DATED.match(path.name).group(1) > since]
    return late + [path for path in unread(page) if path not in late]


def said_again(page):
    """[(line number, section, line)]: the sentences of a page that say «now» outside its board, where nobody looks after them."""
    section, found = "", []
    for number, line in brain.prose(read(page)):
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.strip() and not line.lstrip().startswith(("#", "|", ">", "- [", "بازگشت", "برگشت")) and not section.startswith(DATED_PARTS):
            if AGAIN.search(brain.fold(section)) or IN_PASSING.search(brain.fold(line)):
                found.append((number, section, line))
    return found


def stamp(page, left=(), date=TODAY):
    """Write the day the board was looked at, and the notes it has still not taken in."""
    says = f"به‌روز تا {date}." + (f" {UNREAD}: " + "، ".join(link(note, page.parent, title_of(note)) for note in left) if left else "")
    lines = read(page).splitlines()
    bounds = brain.section_bounds(lines, NOW)
    if bounds is None:  # the board sits above every other section
        first = next((i for i, line in enumerate(lines) if line.startswith("## ")), len(lines))
        lines[first:first] = [f"## {NOW}", "", says, ""]
    else:
        dated = next((i for i in range(*bounds) if NOW_DATE.match(lines[i])), None)
        if dated is None:
            lines[bounds[0]:bounds[0]] = ["", says]
        else:
            lines[dated] = says
    write(page, "\n".join(lines) + "\n")


def tell(page, note):
    """Let a new note wait at a board until somebody says what it changes there."""
    found = board(page)
    if found and note not in unread(page):
        stamp(page, [*unread(page), note] if found[0] else dict.fromkeys([*behind(page), note]), found[0] or TODAY)


def one_line(page, match):
    found = [(i, line, fact) for i, line, fact in (board(page) or (None, []))[1] if squash(match) in squash(line)]
    if not found:  # a sentence that says «now» further down the page leaves the same way
        found = [(i, line, None) for i, _, line in said_again(page) if squash(match) in squash(line)]
    if len(found) != 1:
        fail(f"--match «{match}» is in {len(found)} lines of the board of {rel(page)}, or of what the page says about now below it; give words that are in exactly one")
    return found[0]


# The first line a new page is born with. It says nothing about the topic, so its history does not keep it.
FIRST_LINES = ("پروژه تازه شروع شده است.", "مسیر تازه شروع شده است؛ قدم بعدی اولین جلسه است.", "هنوز گفت‌وگویی ثبت نشده است.")


def retire(page, match, then):
    """Take a line off the board and keep it, with its dates, in the page's history."""
    number, line, fact = one_line(page, match)
    lines = read(page).splitlines()
    depth = lambda text: len(text) - len(text.lstrip())
    if number + 1 < len(lines) and lines[number + 1].strip() and line.lstrip().startswith("- ") and depth(lines[number + 1]) > depth(line):
        fail(f"«{line.strip()[:80]}» in {rel(page)} has lines of its own under it; move them to «{HISTORY}» together, by hand")
    del lines[number]
    above = next((i for i in range(number - 1, -1, -1) if lines[i].strip()), 0)
    below = next((i for i in range(number, len(lines)) if lines[i].strip()), len(lines))
    if lines[above].startswith("## ") and AGAIN.search(brain.fold(lines[above])) and (below == len(lines) or lines[below].startswith(("## ", "بازگشت", "برگشت"))):
        del lines[above:below]  # «قدم بعدی» with nothing under it any more
        number = above
    while number < len(lines) - 1 and not lines[number].strip() and not lines[number - 1].strip():
        del lines[number]  # the empty line the taken one stood on
    if fact and fact["text"] in FIRST_LINES:
        write(page, "\n".join(lines) + "\n")
        return
    old = (f"- {fact['text']} ({fact['source']}، {fact['date']} تا {TODAY})" if fact
           else "- " + re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", line).strip().rstrip(".") + (f" (تا {TODAY})" if not line.startswith("- ") else "")) + f". {then}"
    write(page, brain.insert_under_heading("\n".join(lines) + "\n", HISTORY, old, top=True))


def show(page):
    found = board(page)
    if found is None:
        print(f"{rel(page)} has no «{NOW}» yet; the first `now set` makes it")
        return
    print(f"«{NOW}» of {title_of(page)} ({rel(page)}), confirmed {found[0] or 'never'}:")
    for number, (_, line, _) in enumerate(found[1], 1):
        print(f"  {number}. {line[2:]}")
    if not found[1]:
        print("  (empty)")
    for path in behind(page):
        print(f"  not on it yet: {rel(path)}  ·  {title_of(path)}")


def after_new_note(pages, note, summary):
    """Printed when a note is filed: the moment its writer knows best what it changes."""
    for page in pages:
        tell(page, note)
        print()
        show(page)
        print("does the new note change what holds today?\n"
              f'  yes -> `brain.py now set --topic {page.parent.name} --text "…" --from {rel(note)}` (add --match "…" to replace a line)\n'
              f"  no  -> `brain.py now keep --topic {page.parent.name}`")
    others = [(fact, page) for fact, page in hits(brain.concepts_of([title_of(note), summary])[0]) if page not in pages]
    if others:
        print("\nother boards that speak of something like it; when the note changes one, say so there too, with --topic and --match:")
        for fact, page in others:
            print(f"  - {page.parent.name}: {fact['text']} ({fact['date']})")


def echoes(said, skip):
    """[(page, line)]: where else the brain still says what a board just stopped saying, the closest first, three at most."""
    def words(text):
        return {word for word in re.findall(r"\w+", brain.fold(text)) if len(word) > 2}
    asked, rows = words(said), []
    for path in brain.notes():
        if path in skip or path == brain.NAMES or BRAIN / "personal" in path.parents or brain.parse_frontmatter(read(path)).keys() & {"replaced", "partly_replaced"}:
            continue
        rows += [(words(line) & asked, path, line) for line in brain.current_text(path).splitlines() if line.strip() and not line.startswith("#")]
    weight = {word: math.log(1 + len(rows) / (1 + sum(1 for shared, *_ in rows if word in shared))) for word in asked}
    best = {}
    for shared, path, line in rows:
        score = sum(weight[word] for word in shared) / (sum(weight.values()) or 1)
        if score >= 0.4 and score > best.get(path, (0,))[0]:
            best[path] = (score, line)
    return [(path, line) for path, (_, line) in sorted(best.items(), key=lambda item: -item[1][0])[:3]]


def cmd_now(args):
    if args.action == "show":
        pages = [topic_page(args.topic)] if args.topic else [brain.topic_index(f) for f in brain.topic_folders()]
        for page in filter(None, pages):
            if args.topic:
                show(page)
                continue
            found, late = board(page), len(behind(page))
            state = "no board" if found is None else f"confirmed {found[0]}, {len(found[1])} line(s)"
            print(f"  {page.parent.name}: {state}" + (f", {late} newer note(s)" if late else ""))
        return
    page = topic_page(args.topic)
    waiting, gone = behind(page), ""
    if args.action == "keep":
        stamp(page)
        for note in waiting:
            print(f"read, and it changes nothing here: {rel(note)}")
    if args.action == "drop":
        gone = one_line(page, args.match)
        retire(page, args.match, f"کنار رفت: {args.why or 'دیگر لازم نیست'}")
        stamp(page, waiting)
    if args.action == "set":
        source, date, note = args.source, args.date or TODAY, None
        if any(fact and squash(fact["text"]) == squash(args.text) for _, _, fact in (board(page) or (None, []))[1]):
            fail(f"the board of {page.parent.name} says exactly that already. To confirm it: `now keep --topic {page.parent.name}`")
        if args.note:
            note = vault_file(args.note)
            source = link(note, page.parent, title_of(note))
            date = args.date or (DATED.match(note.name).group(1) if DATED.match(note.name) else TODAY)
        on_board = args.match and one_line(page, args.match)[0] in [i for i, _, _ in (board(page) or (None, []))[1]]
        if args.match and (on_board or len((board(page) or (None, []))[1]) < NOW_LIMIT):
            gone = one_line(page, args.match)
            retire(page, args.match, f"بعد شد: {args.text}")
        elif board(page) and len(board(page)[1]) >= NOW_LIMIT:
            fail(f"the board of {page.parent.name} already holds {NOW_LIMIT} lines; replace one with --match, or `now drop` one")
        stamp(page, [path for path in waiting if path != note])
        write(page, brain.insert_under_heading(read(page), NOW, f"- {args.text.strip()} ({source}، {date})", top=True))
    print(f"updated: {rel(page)}")
    if gone and not gone[2] and gone[1].lstrip("- ") and gone[1] not in read(page).splitlines():
        print(f"moved from the text below the board to the page's history: «{gone[1].strip()[:200]}»")
    show(page)
    if gone and not (gone[2] and gone[2]["text"] in FIRST_LINES):
        same = echoes(gone[2]["text"] if gone[2] else gone[1], {page, note if args.action == "set" else None})
        if same:
            print("these still say something like the old line; mark the ones that no longer hold:")
            for path, line in same:
                on_board = line in [row for _, row, _ in (board(path) or (None, []))[1]]
                print(f"  - {rel(path)}: {line.strip()[:160]}" + (f"  <- a board of its own: `now set --topic {path.parent.name} --match …`" if on_board else ""))
            print('  `brain.py replace <the page> --by <the note that is true now> --part "<some words of it>"`')


def hits(concepts):
    """The board lines that answer a search best: (line, page)."""
    rows = []
    for folder in brain.topic_folders():
        page = brain.topic_index(folder)
        for _, line, fact in (board(page) or (None, []))[1] if page else []:
            if fact:
                rows.append((squash(folder.name + title_of(page) + fact["text"]), fact, page))
    scores = [0.0] * len(rows)
    full = 0.0
    for concept in concepts:
        if max(map(len, concept)) < 3:
            continue  # «به» and «از» sit inside other words and say nothing about the subject
        inside = [any(form in text for form in concept) for text, _, _ in rows]
        rarity = math.log((len(rows) - sum(inside) + 0.5) / (sum(inside) + 0.5) + 1) * (2 if len(concept) > 1 else 1)  # a known name is what the question is about
        full += rarity if any(inside) else 0
        for i, there in enumerate(inside):
            scores[i] += rarity * there
    best = sorted((i for i in range(len(rows)) if scores[i] >= 0.45 * full and scores[i] > 0), key=lambda i: -scores[i])
    return [rows[i][1:] for i in best[:3]]


# ---------- notes whose place was taken ----------

def cmd_replace(args):
    old, new = vault_file(args.old), vault_file(args.by)
    if old == new:
        fail("a note cannot take its own place")
    pointer = link(new, old.parent, title_of(new))
    if args.part and not DATED.match(old.name):  # a page of decisions or a concept lives on; only the sentence goes
        lines = read(old).splitlines()
        past = range(*(brain.section_bounds(lines, HISTORY) or (0, 0)))
        rows = [i for i, line in brain.prose(read(old)) if squash(args.part) in squash(line) and i not in past and not line.startswith("#") and "~~" not in line]
        if len(rows) != 1:
            fail(f"--part «{args.part}» is in {len(rows)} lines of {rel(old)}; give words that are in exactly one")
        at = rows[0]
        if at in [i for i, _, _ in (board(old) or (None, []))[1]]:  # a board holds only what is true now
            retire(old, args.part, f"تازه‌اش: {pointer}")
            print(f"taken off the board of {old.parent.name} and kept in its history. What holds there now?\n"
                  f'  `brain.py now set --topic {old.parent.name} --text "…" --from {rel(new)}`')
            return
        gone = lambda words: f"~~{words.strip()}~~ دیگر نه؛ تازه‌اش: {pointer}، از {TODAY}."
        if lines[at].lstrip().startswith("|"):  # in a table only that cell
            cells = lines[at].split("|")
            which = [i for i, cell in enumerate(cells) if squash(args.part) in squash(cell)]
            if len(which) != 1:
                fail(f"--part «{args.part}» is not inside one cell of the table in {rel(old)}; give words of one cell")
            cells[which[0]] = f" {gone(cells[which[0]])} "
            lines[at] = "|".join(cells)
        else:
            mark, words = re.match(r"(\s*(?:[-*]\s+(?:\[.\]\s+)?|\d+\.\s+)?)(.*)", lines[at]).groups()
            lines[at] = mark + gone(words)
        write(old, "\n".join(lines) + "\n")
        print(f"struck out, with a link to what holds now: {rel(old)}:{at + 1}\nthe rest of the page stands; `find` no longer answers from this line")
        return
    text = brain.set_frontmatter(read(old), "partly_replaced" if args.part else "replaced", TODAY)
    lines = text.splitlines()
    title = next((i for i, line in enumerate(lines) if line.startswith("# ")), None)
    if title is None:
        fail(f"{rel(old)} has no title line")
    says = (f"این بخش دیگر برقرار نیست: «{args.part}». تازه‌اش: {pointer}، از {TODAY}." if args.part
            else f"این یادداشت دیگر برقرار نیست. جایش را {pointer} گرفته است، از {TODAY}.")
    lines[title + 1:title + 1] = ["", f"> [!warning] {says}"]
    write(old, "\n".join(lines) + "\n")
    print(f"marked: {rel(old)}")
    print("it stays where it is; `find` " + ("lists it lower, with a warning" if args.part else "hides it, and `find --old` shows it"))


# ---------- tasks ----------

def task_file(scope):
    return BRAIN / scope / "tasks.md"


class FileTasks:
    """The task list as lines of tasks.md: the way a brain begins, and the way personal tasks always stay."""

    def __init__(self, scope):
        self.scope, self.path, self.place = scope, task_file(scope), rel(task_file(scope))

    def rows(self):
        section, found = None, []
        for number, line in enumerate(read(self.path).splitlines() if self.path.exists() else []):
            if line.startswith("## "):
                section = line[3:].strip()
            task = TASK.match(line)
            if task:
                found.append((number, section, task))
        return found

    def put(self, section, line, drop=None):
        if not self.path.exists():
            index = BRAIN / self.scope / brain.SIDE_INDEXES[self.scope]
            write(self.path, read(brain.TEMPLATES / "TEMPLATE-tasks.md").replace("{{back}}", link(index, self.path.parent, title_of(index))))
        lines = read(self.path).splitlines()
        if drop is not None:
            del lines[drop]
        write(self.path, brain.insert_under_heading("\n".join(lines) + "\n", section, line, top=section == DONE))

    def source(self, note, title):
        return "از " + link(ROOT / note, self.path.parent, title)

    def adopt(self, meta):
        return meta

    def add(self, text, meta, idea=False):
        number = max((int(task["id"][1:]) for _, _, task in self.rows()), default=0) + 1
        self.put(IDEA if idea else OPEN, f"- [ ] T{number} · {text} ({meta}، {TODAY})")
        return f"T{number}", ""

    def task(self, number):
        section, task = next((section, task) for at, section, task in self.rows() if at == number)
        return section, task, f"{task['id']} · {task['text']} ({task['meta']}، {task['date']})"

    def close(self, number, says, dropped=False):
        self.put(DONE, f"- [x] {self.task(number)[2]} {says} ({TODAY})", drop=number)

    def start(self, number):
        self.put(OPEN, f"- [ ] {self.task(number)[2]}", drop=number)

    def later(self, number, meta):
        section, task, _ = self.task(number)
        self.put(section, f"- [ ] {task['id']} · {task['text']} ({meta}، {task['date']})", drop=number)


def task_list(scope="work", where=None):
    """Where the tasks of one side are kept. Personal tasks never leave the vault."""
    where = where or brain.setting("tasks", "where", "files")
    host, _, project = where.partition(":")
    if scope != "work" or where == "files":
        return FileTasks(scope)
    if host not in issues.TOOLS or not re.fullmatch(r"[\w.-]+(/[\w.-]+)+", project):
        fail(f"tasks cannot live in `{where}`. Use files, github:me/tasks or gitlab:group/project")
    return issues.IssueTasks(host, project)


def tasks(scope):
    """[(where it is, section, task)] of one side, the finished ones only when they are lines of a file."""
    shelf = task_list(scope)
    return shelf.rows() if isinstance(shelf, FileTasks) else shelf.rows(IDEA, OPEN)


def due_of(task):
    found = DUE.search(task["meta"])
    return found.group(1) if found else ""


def move_tasks(to):
    """Keep the work tasks somewhere else from now on; what is still open goes along."""
    here, there = task_list(), task_list(where=to)
    if there.place != here.place:
        if to != "files":
            there.ready()
        same = lambda text, meta: (squash(text), squash(meta))
        known = {same(task["text"], task["meta"]): task["id"]  # from a move that stopped halfway
                 for _, section, task in (there.rows() if to == "files" else there.rows(IDEA, OPEN)) if section != DONE}
        gone = []
        for number, section, task in tasks("work"):  # all of them arrive before one of them leaves
            if section != DONE:
                meta = there.adopt(task["meta"])
                name = known.get(same(task["text"], meta)) or there.add(task["text"], meta, section == IDEA)[0]
                gone.append((number, task["id"], name))
        for number, _, name in sorted(gone, reverse=True):
            here.close(number, f"رفت به {there.place}، {name}.", dropped=True)
        print(f"moved: {len(gone)} task(s) and idea(s), from {here.place} to {there.place}")
        for _, old, name in gone:
            print(f"  {old} is {name} now")
    brain.set_setting("tasks", "where", to)
    print(f"work tasks live in {there.place} from now on; personal ones stay in the vault")


def cmd_task(args):
    try:
        run_task(args)
    except issues.Unreachable as why:
        fail(f"the tasks in {args.to or brain.setting('tasks', 'where', 'files')} could not be reached: {why}")


def run_task(args):
    if args.action == "where":
        if args.to:
            move_tasks(args.to)
        else:
            print(f"work tasks live in {task_list().place}. To change it: `task where --to files`, `--to github:me/tasks` or `--to gitlab:group/project`")
        return
    if args.due:
        args.due = when.one(args.due)
    shelf, known = task_list(args.scope), tasks(args.scope)
    if args.action == "list":
        shown = [(section, task) for _, section, task in known
                 if section != DONE and (not args.topic or squash(args.topic) in squash(task["meta"]))]
        for name in (OPEN, IDEA):
            rows = sorted((task for section, task in shown if section == name), key=lambda task: due_of(task) or "9999")
            print(f"{name} ({len(rows)}):")
            for task in rows:
                due = due_of(task)
                late = "  <- overdue" if due and due < TODAY else "  <- today" if due == TODAY else ""
                print(f"  {task['id']} · {task['text']} ({task['meta']}، {task['date']}){late}")
        return
    if args.action == "add":
        parts = []
        if args.topic:
            parts.append(topic_page(args.topic).parent.name)
        if args.due:
            parts.append(f"تا {args.due}")
        twin = next((task for _, section, task in known if section != DONE and squash(task["text"]) == squash(args.text)), None)
        if twin:  # small models repeat a write they are unsure of
            print(f"already there: {twin['id']} · {twin['text']} ({twin['meta']}). Nothing was added; `task later --id {twin['id']} --due …` moves it")
            return
        note = vault_file(args.note) if args.note else None
        parts.append(shelf.source(rel(note), title_of(note)) if note else args.source)
        name, url = shelf.add(args.text.strip(), " · ".join(parts), args.idea)
        print(f"added to «{IDEA if args.idea else OPEN}» in {shelf.place}: {name}" + (f"  ·  {url}" if url else ""))
        return
    found = [(number, task) for number, section, task in known if task["id"] == (args.id or "").upper()]
    if not found:
        fail(f"no task {args.id}. `brain.py task list` shows them")
    number, task = found[0]
    if args.action == "done":
        page = next((brain.topic_index(f) for f in brain.topic_folders() if f.name == task["meta"].split(" · ")[0]), None)
        shelf.close(number, f"نتیجه: {args.result}")
        print(f"done: {task['id']} · {task['text']}")
        if page:  # a finished task is what most often makes a line about «now» untrue
            print()
            show(page)
            print(f'a finished task usually changes this board: `brain.py now set --topic {page.parent.name} --text "…" --match "…"`')
    if args.action == "drop":
        shelf.close(number, f"کنار رفت: {args.why}", dropped=True)
        print(f"dropped: {task['id']} · {task['text']}")
    if args.action == "start":
        shelf.start(number)
        print(f"now open: {task['id']} · {task['text']}")
    if args.action == "later":
        shelf.later(number, DUE.sub(f"تا {args.due}", task["meta"]) if due_of(task) else f"تا {args.due} · {task['meta']}")
        print(f"moved to {args.due}: {task['id']} · {task['text']}")


# ---------- the weekly review ----------

def loose_boxes():
    """[(note, line)]: things to do that were left as a box in the note of a meeting or a project, where no list shows them."""
    return [(path, line.strip()[6:]) for root in ("people", "projects") for path in brain.notes(BRAIN / "work" / root)
            if DATED.match(path.name) and not brain.parse_frontmatter(read(path)).get("replaced")
            for line in read(path).splitlines() if line.lstrip().startswith("- [ ] ")]


def unanswered():
    """Practice questions the user has not answered, oldest first."""
    return [path for path in sorted(brain.notes(BRAIN / "work"), key=lambda path: path.name)
            if DATED.match(path.name) and WAITING_ANSWER in read(path)]


def cmd_review(args):
    stale_after = int(brain.setting("review", "stale_days", 14))
    most = int(brain.setting("review", "max", 7))
    brain.review("work", args.days)
    print(f"\nC. boards to confirm (a line older than {stale_after} days, or a note newer than the board):")
    asked = 0
    for page in filter(None, (brain.topic_index(folder) for folder in brain.topic_folders())):
        found, late = board(page), behind(page)
        old = [fact for _, _, fact in (found or (None, []))[1] if fact and days_since(fact["date"]) > stale_after]
        if found is None or late or (old and days_since(found[0] or "2000-01-01") > stale_after):
            asked += 1
            print(f"  - {page.parent.name}: confirmed {found[0] if found else 'never'}")
            print("".join(f"       says: {fact['text']} ({fact['date']})\n" for fact in old)
                  + "".join(f"       newer: {rel(path)}  ·  {title_of(path)}\n" for path in late[-3:]), end="")
    print("" if asked else "  none.")
    again = [(page, section, line) for page in filter(None, (brain.topic_index(folder) for folder in brain.topic_folders()))
             for section, line in {section: line for _, section, line in reversed(said_again(page))}.items()]
    if again:
        print(f"C2. sentences that say «now» below a board, where nothing keeps them true ({len(again)}; at most 5 are shown):")
        for page, section, line in sorted(again, key=lambda found: board(found[0])[0] if board(found[0]) else "", reverse=True)[:5]:
            print(f"  - {page.parent.name} · «{section or 'the top of the page'}»: {line.strip()[:220]}")
        print()
    print("D. tasks that need a word:")
    try:
        known = tasks("work")
    except issues.Unreachable as why:
        known = []
        print(f"  the tasks in {task_list().place} could not be reached: {why}")
    waiting = [task for _, section, task in known if section == OPEN
               and ((due_of(task) and due_of(task) <= TODAY) or days_since(task["date"]) > stale_after)]
    for task in sorted(waiting, key=lambda task: due_of(task) or task["date"]):
        print(f"  - {task['id']} · {task['text']} (due {due_of(task) or 'no date'}, written {task['date']})")
    print("" if waiting else "  none.")
    boxes = loose_boxes()
    if boxes:
        print(f"D2. things to do that sit in a note and not on the task list ({len(boxes)}; at most 5 are shown):")
        print("".join(f"  - {line[:200]}\n       in: {rel(path)}\n" for path, line in boxes[:5]))
    left = unanswered()
    print(f"E. practice questions without an answer: {len(left)}")
    print("".join(f"  - {rel(path)}  ·  {title_of(path)}\n" for path in left[:2]), end="")
    print(f"""
what to do with C, D and E, in the same message as the facts:
  1. Settle first what the notes settle: read the newer notes of a board, then `now set … --match "…"` or `now keep`.
     Ask only what no note answers. A guess of yours never replaces what the user said.
     A sentence of C2 leaves its place with the same commands: still true -> `now set --topic … --match "<some words of it>"
     --text "<it, short>" --from <its note>`; not true any more -> `now drop --topic … --match "…" --why "…"`.
     A box of D2 that the notes show done gets its tick there. Any other goes to the list, `task add --text "…" --from <that note>`,
     and the box gives way to the task's number («- پیدا کردن انبار، T4»), so that each thing to do is in one place.
  2. For a board line or a task ask «به کجا رسید؟» in the user's words, one line each. From E ask at most one question.
  3. The whole message holds at most {most} numbered lines, the oldest and the most used first; the rest waits a week.
     He answers «۱ آره، ۲ تمام شد، ۳ ایستاده».
  4. On their answer: done -> `task done --id T… --result "…"`; still going -> `task later --id T… --due …`;
     changed -> `now set --topic … --match "…" --text "…" --source "گفتهٔ خودم"`; stopped -> `now set` says it stopped, and why.
  5. Finish with `brain.py check`.""")
