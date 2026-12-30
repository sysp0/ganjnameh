#!/usr/bin/env python3
"""Tests for what holds today: boards, replaced notes, tasks, the review, experts and a fresh vault.

  python3 scripts/test_board.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Fresh(unittest.TestCase):
    """A vault made by `init`, with one project."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.env = {}
        self.day("2026-03-01")
        self.brain("init", str(self.root))
        self.brain("goal", "add", "--title", "فروشگاه راه بیندازم", "--why", "درآمد", "--sign", "ده سفارش", "--priority", "1")
        self.brain("project", "--name", "shop", "--title", "فروشگاه", "--why", "فروش قهوه", "--goal", "G1")


    def day(self, date):
        self.today = date

    def brain(self, *args, ok=True):
        run = subprocess.run([sys.executable, str(HERE / "brain.py"), *args], capture_output=True, text=True, cwd=self.root,
                             env={**os.environ, "BRAIN_VAULT": str(self.root), "BRAIN_TODAY": self.today, **self.env})
        self.assertEqual(run.returncode == 0, ok, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def note(self, slug, words, summary="خلاصه"):
        """File a dated note in the shop and fill its placeholders."""
        self.brain("new", "project-note", "--project", "shop", "--title", slug, "--slug", slug, "--summary", summary)
        path = self.root / f"Brain/work/projects/shop/notes/{self.today}-{slug}.md"
        path.write_text(f"---\ndate: {self.today}\ngoals: []\n---\n\n# {slug}\n\n{words}\n", encoding="utf-8")
        return str(path.relative_to(self.root))

    def page(self):
        return (self.root / "Brain/work/projects/shop/shop.md").read_text(encoding="utf-8")


class BoardTest(Fresh):
    def test_a_new_note_has_to_reach_the_board(self):
        self.brain("check")
        self.day("2026-03-05")
        note = self.note("payment", "پرداخت با کارت شد.")
        self.assertIn("has not taken in", self.brain("check", ok=False))
        self.brain("now", "set", "--topic", "shop", "--text", "پرداخت فقط با کارت است.", "--from", note)
        self.brain("check")
        self.assertIn("پرداخت فقط با کارت است. ([payment](notes/2026-03-05-payment.md)، 2026-03-05)", self.page())

    def test_keep_says_the_note_changed_nothing(self):
        self.day("2026-03-05")
        self.note("idea", "یک فکر.")
        self.brain("now", "keep", "--topic", "shop")
        self.brain("check")
        self.assertIn("به‌روز تا 2026-03-05.", self.page())

    def test_a_second_note_of_the_same_day_waits_too(self):
        self.day("2026-03-05")
        first = self.note("first-price", "قیمت ۴۵۰ شد.")
        self.brain("now", "set", "--topic", "shop", "--text", "قیمت ۴۵۰ است.", "--from", first)
        self.assertIn("vault ok", self.brain("check"))
        second = self.note("second-price", "قیمت ۹۰۰ شد.")
        self.assertIn(f"has not taken in {second}", self.brain("check", ok=False))
        self.assertIn(f"read it before you answer: {second}", self.brain("find", "قیمت"))
        self.brain("now", "set", "--topic", "shop", "--text", "انبار اجاره شد.")  # says nothing about the second note
        self.assertIn("has not taken in", self.brain("check", ok=False))
        self.brain("now", "set", "--topic", "shop", "--match", "۴۵۰", "--text", "قیمت ۹۰۰ است.", "--from", second)
        self.assertEqual(self.brain("check").strip(), "vault ok")
        self.assertIn("به‌روز تا 2026-03-05.\n", self.page())
        self.assertNotIn("newer, and not on that board", self.brain("find", "قیمت"))

    def test_a_note_filed_elsewhere_waits_at_each_board_it_speaks_of(self):
        self.brain("path", "--name", "pricing", "--title", "قیمت‌گذاری", "--why", "یاد بگیرم")
        self.brain("person", "--name", "مینا", "--slug", "mina", "--role", "دوست")
        said = self.brain("new", "mentor-session", "--person", "مینا", "--project", "shop", "--about", "pricing",
                          "--slug", "own-hours", "--title", "دستمزد خودت", "--summary", "دستمزد هم هزینه است", "--said", "پیام")
        for topic in ("mina", "shop", "pricing"):
            self.assertIn(f"now keep --topic {topic}", said)
        note = self.root / f"Brain/work/people/mina/sessions/{self.today}-own-hours.md"
        note.write_text(f"---\ndate: {self.today}\ngoals: []\n---\n\n# دستمزد خودت\n\nخودت را مجانی حساب نکن.\n", encoding="utf-8")
        for page in ("people/mina/mina.md", "projects/shop/shop.md", "learning/pricing/pricing.md"):
            self.assertRegex(self.brain("check", ok=False), f"has not taken in .*own-hours.md  Brain/work/{page}")
        path = self.root / "Brain/work/learning/pricing/pricing.md"
        path.write_text(path.read_text(encoding="utf-8").replace("[یک توانایی مشخص و قابل دیدن]", "کف قیمت را حساب کنم"), encoding="utf-8")
        moved = "Brain/work/people/mina/sessions/2026-03-01-count-hours.md"
        self.brain("move", str(note.relative_to(self.root)), moved)
        self.assertIn(f"not on it yet: {moved}", self.brain("now", "show", "--topic", "shop"))
        self.assertIn(f"read, and it changes nothing here: {moved}", self.brain("now", "keep", "--topic", "shop"))
        self.brain("now", "keep", "--topic", "mina")
        self.brain("now", "keep", "--topic", "pricing")
        self.assertIn("vault ok", self.brain("check"))

    def test_a_title_with_brackets_waits_like_any_other(self):
        self.brain("new", "project-note", "--project", "shop", "--slug", "price-one", "--title", "[پیش‌نویس] قیمت تازه", "--summary", "x")
        self.assertIn("not on it yet: ", self.brain("now", "show", "--topic", "shop"))
        self.assertIn("has not taken in", self.brain("check", ok=False))
        note = f"Brain/work/projects/shop/notes/{self.today}-price-one.md"
        self.brain("now", "set", "--topic", "shop", "--text", "قیمت تازه در راه است.", "--from", note)
        self.assertNotIn("board line without", self.brain("check", ok=False))

    def test_a_note_moved_into_a_topic_waits_at_its_board(self):
        self.brain("new", "work-note", "--slug", "filed", "--title", "انبار", "--summary", "x")
        note = self.root / f"Brain/work/notes/{self.today}-filed.md"
        note.write_text(f"---\ndate: {self.today}\ngoals: []\n---\n\n# انبار\n\nاجاره شد.\n\nبازگشت به [کار](../work.md)\n", encoding="utf-8")
        self.brain("move", str(note.relative_to(self.root)), "Brain/work/projects/shop/notes", "--heading", "یادداشت های تازه")
        self.assertIn(f"has not taken in Brain/work/projects/shop/notes/{self.today}-filed.md", self.brain("check", ok=False))
        self.brain("now", "keep", "--topic", "shop")
        self.assertIn("vault ok", self.brain("check"))

    def test_a_board_without_a_date_remembers_what_waits(self):
        self.brain("project", "--name", "ads", "--title", "تبلیغ", "--why", "فروش")
        page = self.root / "Brain/work/projects/ads/ads.md"
        page.write_text(page.read_text(encoding="utf-8").replace(f"به‌روز تا {self.today}.\n", ""), encoding="utf-8")
        self.brain("new", "project-note", "--project", "shop", "--about", "ads", "--slug", "both", "--title", "هر دو", "--summary", "x")
        self.assertIn("both.md", self.brain("now", "show", "--topic", "ads"))

    def test_a_replaced_line_leaves_the_search_and_stays_in_the_history(self):
        self.brain("now", "set", "--topic", "shop", "--text", "سفارش‌ها در دفتر کاغذی ثبت می‌شوند.")
        self.day("2026-04-01")
        self.brain("now", "set", "--topic", "shop", "--match", "دفتر کاغذی", "--text", "سفارش‌ها در برنامه ثبت می‌شوند.")
        board = self.page().split("## تاریخچه")[0]
        self.assertNotIn("دفتر کاغذی", board)
        self.assertIn("2026-03-01 تا 2026-04-01). بعد شد: سفارش‌ها در برنامه", self.page())
        found = self.brain("find", "سفارش", "کجا", "ثبت", "می", "شود")
        self.assertLess(found.index("سفارش‌ها در برنامه"), found.index("notes:"))
        self.assertNotIn("دفتر کاغذی", found)
        self.assertIn("shop.md", self.brain("find", "دفتر", "کاغذی", "--old"))

    def test_a_line_with_brackets_is_shown_whole(self):
        self.brain("now", "set", "--topic", "shop", "--text", "انبار (طبقهٔ دوم) اجاره شد.")
        self.assertIn("* انبار (طبقهٔ دوم) اجاره شد.  ·", self.brain("find", "انبار"))
        self.assertIn("* انبار", self.brain("find", "انبار", "به", "کجا", "رسید"))

    def test_the_first_line_of_a_new_page_leaves_no_history(self):
        self.brain("now", "set", "--topic", "shop", "--match", "پروژه تازه شروع شده", "--text", "انبار اجاره شد.")
        self.assertNotIn("تازه شروع شده", self.page())
        self.assertNotIn("\n\n\n", self.page())

    def test_the_board_stays_short_and_needs_one_exact_line(self):
        for number in range(6):
            self.brain("now", "set", "--topic", "shop", "--text", f"چیز شمارهٔ {number} درست است.")
        self.assertIn("already holds 7 lines", self.brain("now", "set", "--topic", "shop", "--text", "یکی دیگر", ok=False))
        self.assertIn("in 6 lines", self.brain("now", "drop", "--topic", "shop", "--match", "درست است", ok=False))
        self.brain("now", "drop", "--topic", "shop", "--match", "شماره 3", "--why", "تمام شد")
        self.assertIn("کنار رفت: تمام شد", self.page())


class ReplaceTest(Fresh):
    def test_a_replaced_note_is_hidden_and_a_partly_replaced_one_warns(self):
        old = self.note("old-plan", "انبار جدا اجاره می‌کنیم.")
        self.day("2026-03-09")
        new = self.note("new-plan", "انبار همان مغازه است.")
        self.brain("replace", old, "--by", new, "--part", "انبار جدا")
        found = self.brain("find", "انبار")
        self.assertLess(found.index("new-plan"), found.index("old-plan"))
        self.assertIn("! [!warning] این بخش دیگر برقرار نیست", found)
        self.brain("replace", old, "--by", new)
        found = self.brain("find", "انبار")
        self.assertNotIn("old-plan", found)
        self.assertIn("1 replaced note(s) left out", found)
        self.assertIn("old-plan", self.brain("find", "انبار", "--old"))


    def test_a_sentence_of_a_living_page_is_struck_out_and_the_rest_stands(self):
        rules = self.root / "Brain/work/projects/shop/decisions.md"
        rules.write_text("# تصمیم‌های فروشگاه\n\n- همهٔ قهوه‌ها در انبار مرکزی می‌مانند.\n- ارسال رایگان نداریم.\n\n"
                         "| قاعده | از کی |\n|---|---|\n| قهوه فقط از انبار مرکزی فروخته می‌شود. | مینا |\n\nبازگشت به [فروشگاه](shop.md)\n", encoding="utf-8")
        self.brain("now", "set", "--topic", "shop", "--text", "همهٔ قهوه‌ها در انبار مرکزی می‌مانند و از همان‌جا فروخته می‌شوند.")
        self.day("2026-03-09")
        new = self.note("no-warehouse", "انبار را پس دادیم؛ قهوه در مغازه است.")
        said = self.brain("now", "set", "--topic", "shop", "--match", "انبار مرکزی", "--text", "قهوه در خود مغازه است.", "--from", new)
        self.assertIn("still say something like the old line", said)
        self.assertIn("decisions.md: ", said)
        page = "Brain/work/projects/shop/decisions.md"
        self.assertIn("is in 0 lines", self.brain("replace", page, "--by", new, "--part", "چیزی که نیست", ok=False))
        self.brain("replace", page, "--by", new, "--part", "همهٔ قهوه ها در انبار")
        self.brain("replace", page, "--by", new, "--part", "فقط از انبار مرکزی")
        text = rules.read_text(encoding="utf-8")
        self.assertIn("- ~~همهٔ قهوه‌ها در انبار مرکزی می‌مانند.~~ دیگر نه؛ تازه‌اش: [no-warehouse](notes/2026-03-09-no-warehouse.md)، از 2026-03-09.\n- ارسال رایگان نداریم.", text)
        self.assertIn("| ~~قهوه فقط از انبار مرکزی فروخته می‌شود.~~ دیگر نه؛", text)
        self.assertIn("| مینا |", text)
        self.assertNotIn("انبار مرکزی", self.brain("find", "انبار", "مرکزی"))
        self.assertIn("decisions.md", self.brain("find", "ارسال", "رایگان"))
        self.assertIn("decisions.md", self.brain("find", "انبار", "مرکزی", "--old"))
        self.brain("check")


    def test_only_the_sentence_that_was_meant_is_struck_out(self):
        self.brain("project", "--name", "ads", "--title", "تبلیغ", "--why", "فروش")
        for topic in ("shop", "ads"):
            self.brain("now", "set", "--topic", topic, "--text", "قیمت اشتراک ماهانه صد هزار تومان است.")
        self.day("2026-03-09")
        new = self.note("price-up", "قیمت دویست هزار شد.")
        said = self.brain("now", "set", "--topic", "shop", "--match", "صد هزار", "--text", "قیمت اشتراک ماهانه دویست هزار تومان است.", "--from", new)
        self.assertIn("a board of its own: `now set --topic ads --match", said)
        other = "Brain/work/projects/ads/ads.md"
        self.assertIn("taken off the board of ads", self.brain("replace", other, "--by", new, "--part", "صد هزار"))
        board, history = (self.root / other).read_text(encoding="utf-8").split("## تاریخچه")
        self.assertNotIn("صد هزار", board)
        self.assertIn("صد هزار", history)
        self.brain("check")
        page = self.root / "Brain/work/concepts/price.md"
        text = ("---\nkind: concept\ndescription: monthly price is 100\n---\n\n# قیمت\n\nThe monthly price is 100 today.\n\n```\nmonthly price = 100\n```\n\n"
                "| what | how much |\n|---|---|\n| yearly price | 1000 now |\n\nبازگشت به [کار](../work.md)\n")
        page.write_text(text, encoding="utf-8")
        name = "Brain/work/concepts/price.md"
        self.brain("replace", name, "--by", new, "--part", "monthly price")
        after = page.read_text(encoding="utf-8")
        self.assertIn("description: monthly price is 100\n", after)
        self.assertIn("```\nmonthly price = 100\n```", after)
        self.assertIn("~~The monthly price is 100 today.~~", after)
        self.assertIn("not inside one cell", self.brain("replace", name, "--by", new, "--part", "yearly price | 1000", ok=False))
        self.assertEqual(page.read_text(encoding="utf-8"), after)


# Stands in for `gh` and `glab`: keeps issues in a file, and answers the way the two services do.
HOSTS = r'''#!PYTHON
import json, os, re, sys
from pathlib import Path
store, args = Path(__file__).with_name("issues.json"), sys.argv[2:]
issues = json.loads(store.read_text()) if store.exists() else []
github, path = Path(sys.argv[0]).name == "gh", args[0]
method = args[args.index("--method") + 1]
fields = [value.split("=", 1) for flag, value in zip(args, args[1:]) if flag == "-f"]
got = dict(fields)
if "closed-to-you" in path:
    sys.exit("gh: Not Found (HTTP 404)")
assert path.startswith("repos/me/tasks" if github else "projects/team%2Ftasks") or "everybody" in path or "company" in path, path
tail = re.sub(r"^(repos/[^/]+/[^/?]+|projects/[^/?]+)", "", path)
number = int(re.search(r"/issues/(\\d+)", tail).group(1)) if re.search(r"/issues/\\d+", tail) else 0
one = next((issue for issue in issues if issue["n"] == number), None)
def shown(issue):
    names = issue["labels"]
    return ({"number": issue["n"], "title": issue["title"], "body": issue["body"], "labels": [{"name": name} for name in names], "html_url": f"https://example.test/{issue['n']}"}
            if github else {"iid": issue["n"], "title": issue["title"], "description": issue["body"], "labels": names, "web_url": f"https://example.test/{issue['n']}"}) | {"created_at": "2026-03-01T10:00:00Z"}
answer = {}
if not tail:
    answer = {"private": "everybody" not in path, "visibility": "public" if "everybody" in path else "internal" if "company" in path else "private"} if github else {"visibility": "public" if "everybody" in path else "private"}
elif method == "GET":
    answer = [shown(issue) for issue in issues if issue["open"]] + ([{"pull_request": {}, "labels": []}] if github else [])
elif method == "POST" and tail == "/issues":
    names = [value for key, value in fields if key == "labels[]"] if github else got["labels"].split(",")
    issues.append({"n": len(issues) + 1, "title": got["title"], "body": got["body" if github else "description"], "labels": names, "open": True, "said": []})
    answer = shown(issues[-1])
elif method == "POST":
    one["said"].append(got["body"])
elif method == "DELETE":
    one["labels"].remove(tail.rsplit("/", 1)[1])
else:
    one["body"] = got.get("body", got.get("description", one["body"]))
    one["open"] = one["open"] and got.get("state") != "closed" and got.get("state_event") != "close"
    one["labels"] = [name for name in one["labels"] if name != got.get("remove_labels")]
store.write_text(json.dumps(issues, ensure_ascii=False))
print(json.dumps(answer))
'''


class IssueTest(Fresh):
    def setUp(self):
        super().setUp()
        self.tools = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tools)
        for name in ("gh", "glab"):
            (self.tools / name).write_text(HOSTS.replace("PYTHON", sys.executable).replace("\\\\", "\\"), encoding="utf-8")
            (self.tools / name).chmod(0o755)
        self.env = {"PATH": f"{self.tools}{os.pathsep}{os.environ['PATH']}"}

    def issues(self):
        return json.loads((self.tools / "issues.json").read_text(encoding="utf-8"))

    def test_the_same_words_work_when_tasks_are_issues(self):
        for place in ("github:me/tasks", "gitlab:team/tasks"):
            with self.subTest(place):
                (self.tools / "issues.json").unlink(missing_ok=True)
                self.brain("task", "where", "--to", "files")
                self.day("2026-03-01")
                note = self.note(f"plan-{place[3:6]}", "انبار لازم داریم.")
                self.brain("now", "keep", "--topic", "shop")
                self.brain("task", "add", "--text", "پیدا کردن انبار", "--topic", "shop", "--due", "2026-03-10", "--from", note)
                self.brain("task", "add", "--text", "فروش چای", "--idea")
                self.assertIn("moved: 2 task(s)", self.brain("task", "where", "--to", place))
                self.assertIn(f'where = "{place}"', (self.root / "brain.toml").read_text(encoding="utf-8"))
                self.assertRegex((self.root / "Brain/work/tasks.md").read_text(encoding="utf-8"), f"رفت به {place}، I1.")
                self.assertIn(f"({note})", self.issues()[0]["body"])  # the path, not a link that only works inside the vault
                listed = self.brain("task", "list")
                self.assertIn("باز (1):\n  I1 · پیدا کردن انبار (shop · تا 2026-03-10 · از", listed)
                self.assertIn("ایده (1):\n  I2 · فروش چای", listed)
                self.brain("task", "later", "--id", "I1", "--due", "2026-03-20")
                self.brain("task", "start", "--id", "i2")
                self.assertIn("no task T1", self.brain("task", "done", "--id", "T1", "--result", "x", ok=False))  # an old number names nothing
                self.assertIn("باز (2)", self.brain("task", "list"))
                self.day("2026-03-21")
                self.assertIn("due now: I1", self.brain("status"))
                self.assertIn("I1 · پیدا کردن انبار (due 2026-03-20", self.brain("review"))
                self.assertIn("«وضعیت امروز» of فروشگاه", self.brain("task", "done", "--id", "I1", "--result", "اجاره شد"))
                self.assertEqual(self.issues()[0]["said"], ["نتیجه: اجاره شد"])
                self.assertIn("https://example.test/3", self.brain("task", "add", "--text", "خرید قفسه"))
                self.brain("task", "add", "--scope", "personal", "--text", "دندان‌پزشک")
                self.assertEqual(len(self.issues()), 3)  # a personal task never leaves the vault
                self.assertIn("moved: 2 task(s)", self.brain("task", "where", "--to", "files"))
                self.assertIn("خرید قفسه", self.brain("task", "list"))
                self.assertFalse([issue for issue in self.issues() if issue["open"]])
                self.brain("check")
                for left in ("T3", "T4", "T5", "T6"):
                    if f"{left} ·" in self.brain("task", "list"):
                        self.brain("task", "drop", "--id", left, "--why", "پایان آزمون")

    def test_a_move_loses_no_task_and_can_be_repeated(self):
        self.brain("project", "--name", "ads", "--title", "تبلیغ", "--why", "فروش")
        self.brain("task", "add", "--text", "پیگیری", "--topic", "ads")
        self.brain("task", "where", "--to", "github:me/tasks")
        config = self.root / "brain.toml"
        config.write_text(config.read_text(encoding="utf-8").replace('where = "github:me/tasks"', 'where = "files"'), encoding="utf-8")
        self.brain("task", "add", "--text", "پیگیری", "--topic", "shop", "--due", "2026-03-05")  # the same words, another task
        said = self.brain("task", "where", "--to", "github:me/tasks")
        self.assertIn("T2 is I2 now", said)
        self.assertEqual([issue["body"] for issue in self.issues()], ["مغز: ads · گفتهٔ خودم", "مغز: shop · تا 2026-03-05 · گفتهٔ خودم"])

    def test_a_section_of_the_settings_with_a_comment_is_found(self):
        config = self.root / "brain.toml"
        config.write_text(config.read_text(encoding="utf-8").replace("[tasks]\n", "[tasks]   # mine\n"), encoding="utf-8")
        self.brain("task", "where", "--to", "files")
        self.assertEqual(config.read_text(encoding="utf-8").count("[tasks]"), 1)
        self.brain("status")

    def test_tasks_never_go_where_others_can_read_them(self):
        self.brain("task", "add", "--text", "پیدا کردن انبار")
        self.assertIn("not a private project", self.brain("task", "where", "--to", "github:everybody/tasks", ok=False))
        self.assertIn("not a private project", self.brain("task", "where", "--to", "github:company/tasks", ok=False))
        self.assertIn("Not Found", self.brain("task", "where", "--to", "github:me/closed-to-you", ok=False))
        config = self.root / "brain.toml"
        before = config.read_text(encoding="utf-8")
        config.write_text(before.replace("[tasks]\n", '[tasks]\nwhere = "github:everybody/tasks"\n'), encoding="utf-8")  # private once, public now
        self.assertIn("not a private project", self.brain("task", "add", "--text", "راز", ok=False))
        self.assertFalse((self.tools / "issues.json").exists() and self.issues())
        config.write_text(before, encoding="utf-8")
        self.assertIn("cannot live in", self.brain("task", "where", "--to", "trello:me/tasks", ok=False))
        self.assertIn("work tasks live in Brain/work/tasks.md", self.brain("task", "where"))
        self.assertIn("T1", self.brain("task", "list"))

    def test_a_host_that_does_not_answer_stops_only_the_tasks(self):
        config = self.root / "brain.toml"
        config.write_text(config.read_text(encoding="utf-8").replace("[tasks]\n", '[tasks]\nwhere = "github:me/closed-to-you"\n'), encoding="utf-8")
        self.assertIn("could not be reached", self.brain("task", "list", ok=False))
        self.assertIn("could not be reached now", self.brain("status"))
        self.assertIn("could not be reached", self.brain("review"))
        self.assertIn("vault ok", self.brain("check"))


class TaskTest(Fresh):
    def test_a_finished_task_shows_the_board_it_changes(self):
        self.brain("task", "add", "--text", "پیدا کردن انبار (ارزان)", "--topic", "shop", "--due", "2026-03-10")
        self.brain("task", "add", "--text", "فروش چای", "--idea")
        listed = self.brain("task", "list")
        self.assertLess(listed.index("T1"), listed.index("ایده (1)"))
        self.day("2026-03-12")
        self.assertIn("overdue", self.brain("task", "list"))
        self.assertIn("T1", self.brain("review"))
        self.brain("task", "later", "--id", "T1", "--due", "2026-03-20")
        self.assertNotIn("overdue", self.brain("task", "list"))
        done = self.brain("task", "done", "--id", "t1", "--result", "انبار پیدا شد")
        self.assertIn("«وضعیت امروز» of فروشگاه", done)
        self.assertNotIn("T1", self.brain("task", "list"))
        self.brain("task", "start", "--id", "T2")
        self.assertIn("باز (1)", self.brain("task", "list"))
        self.brain("task", "add", "--text", "سومی")
        self.assertIn("T3", self.brain("task", "list"))
        self.brain("now", "keep", "--topic", "shop")
        self.brain("check")

    def test_a_hand_written_line_is_reported(self):
        path = self.root / "Brain/work/tasks.md"
        path.write_text(path.read_text(encoding="utf-8").replace("## باز\n", "## باز\n\n- یک کار بی‌شکل\n"), encoding="utf-8")
        self.assertIn("task line not in the shape", self.brain("check", ok=False))


class ReviewTest(Fresh):
    def test_only_an_old_board_is_asked_about(self):
        self.assertIn("C. boards to confirm", self.brain("review"))
        self.assertNotIn("- shop:", self.brain("review"))
        self.day("2026-03-20")
        self.assertIn("- shop: confirmed 2026-03-01", self.brain("review"))


    def test_a_sentence_that_says_now_below_the_board_is_asked_about_too(self):
        page = self.root / "Brain/work/projects/shop/shop.md"
        page.write_text(self.page().replace("## یادداشت‌های تازه", "## قدم بعدی\n\nانبار را تا جمعه اجاره کنم.\n\n## فکرها\n\n"
                                            "این روزها فقط اسپرسو می‌فروشیم.\n\nچای فعلاً بماند.\n\n```\nاین روزها در کد\n```\n\n## یادداشت‌های تازه", 1), encoding="utf-8")
        sheet = self.brain("review")
        self.assertIn("shop · «قدم بعدی»: انبار را تا جمعه اجاره کنم.", sheet)
        self.assertIn("shop · «فکرها»: این روزها فقط اسپرسو می‌فروشیم.", sheet)
        self.assertNotIn("چای", sheet)
        self.assertIn("below the board to the page's history: «انبار را تا جمعه اجاره کنم.»",
                      self.brain("now", "drop", "--topic", "shop", "--match", "انبار را تا جمعه", "--why", "اجاره شد"))
        self.brain("now", "set", "--topic", "shop", "--match", "فقط اسپرسو", "--text", "اسپرسو و دمی می‌فروشیم.")
        above, history = self.page().split("## تاریخچه")
        self.assertNotIn("قدم بعدی", above)
        self.assertNotIn("فقط اسپرسو", above)
        self.assertIn(f"- انبار را تا جمعه اجاره کنم (تا {self.today}). کنار رفت: اجاره شد", history)
        self.assertIn("بعد شد: اسپرسو و دمی می‌فروشیم.", history)
        self.assertNotIn("C2.", self.brain("review"))
        self.assertIn("```\nاین روزها در کد\n```", self.page())
        self.brain("check")
        page.write_text(self.page().replace("## یادداشت‌های تازه", "## قدم بعدی\n\n- انبار\n  - اجاره\n\n## یادداشت‌های تازه", 1), encoding="utf-8")
        self.assertIn("lines of its own under it", self.brain("now", "drop", "--topic", "shop", "--match", "انبار", "--why", "x", ok=False))

    def test_a_box_left_in_a_meeting_note_is_shown(self):
        note = self.note("talk", "حرف زدیم.\n\n- [x] قیمت را بفرستم\n- [ ] پیدا کردن انبار")
        self.brain("now", "keep", "--topic", "shop")
        sheet = self.brain("review")
        self.assertIn("(1; at most 5 are shown):\n  - پیدا کردن انبار\n       in: " + note, sheet)
        self.assertNotIn("قیمت را بفرستم", sheet)
        self.brain("task", "add", "--text", "پیدا کردن انبار", "--from", note)
        path = self.root / note
        path.write_text(path.read_text(encoding="utf-8").replace("- [ ] پیدا کردن انبار", "- پیدا کردن انبار، T1"), encoding="utf-8")
        self.assertNotIn("D2.", self.brain("review"))

    def test_a_full_board_takes_no_sentence_from_below(self):
        page = self.root / "Brain/work/projects/shop/shop.md"
        page.write_text(self.page().replace("## یادداشت‌های تازه", "## قدم بعدی\n\nانبار را اجاره کنم.\n\n## یادداشت‌های تازه", 1), encoding="utf-8")
        for number in range(6):
            self.brain("now", "set", "--topic", "shop", "--text", f"چیز شمارهٔ {number} درست است.")
        before = self.page()
        self.assertIn("already holds 7 lines", self.brain("now", "set", "--topic", "shop", "--match", "انبار را", "--text", "انبار داریم.", ok=False))
        self.assertEqual(self.page(), before)


class SetupTest(Fresh):
    def hermes(self):
        """A stand-in for Hermes that works in this vault; it only answers questions."""
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home)
        script = home / "hermes"
        script.write_text(f"""#!/bin/sh
case "$1 $2 $3" in
  "config get terminal.cwd") echo "{self.root.resolve()}" ;;
  "config path "*) echo "{home}/config.yaml" ;;
  "cron list "*) echo "" ;;
esac
""", encoding="utf-8")
        script.chmod(0o755)
        self.env = {"PATH": f"{home}{os.pathsep}/usr/bin{os.pathsep}/bin"}
        return home

    def test_setup_says_what_is_left_wherever_it_began(self):
        home = self.hermes()
        first = self.brain("setup")
        for step in ("the profile card", "facts about the owner", "where the tasks live", "the weekly review", "its name and character", "the first helper", "the first note"):
            self.assertIn(f"OPEN  {step}", first)
        self.assertIn("done  the chat works in this brain", first)
        card = self.root / "Brain/me/profile.md"
        card.write_text(card.read_text(encoding="utf-8").replace("هنوز پر نشده است.", "قهوه می‌فروشم."), encoding="utf-8")
        self.brain("fact", "add", "--heading", "هویت و نقش", "--text", "قهوه می‌فروشم.")
        self.brain("task", "add", "--text", "پیدا کردن انبار")
        self.brain("task", "where", "--to", "files")
        self.assertIn('where = "files"   # files, github:me/tasks', (self.root / "brain.toml").read_text(encoding="utf-8"))
        soul = self.root / "hermes/SOUL.md"
        soul.parent.mkdir(exist_ok=True)
        soul.write_text("- Name: دانه\n", encoding="utf-8")
        self.assertIn("OPEN  its name and character", self.brain("setup"))  # written, but Hermes does not read it yet
        (home / "SOUL.md").symlink_to(soul)
        script = home / "hermes"
        script.write_text(script.read_text(encoding="utf-8").replace('*) echo "" ;;', '*) echo "weekly-brain-review" ;;'), encoding="utf-8")
        last = self.brain("setup")
        self.assertIn("1 open.", last)
        self.assertIn("OPEN  the first helper", last)

    def test_setup_without_hermes_asks_about_the_chat_once(self):
        self.env = {"PATH": "/usr/bin:/bin"}
        said = self.brain("setup")
        self.assertIn("OPEN  the chat:", said)
        self.assertNotIn("the weekly review", said)

    def test_a_heading_is_found_when_it_is_typed_with_plain_spaces(self):
        wrong = self.brain("fact", "add", "--heading", "من کی ام", "--text", "کوتاه بنویس.", ok=False)
        self.assertIn("ترجیح های گفت وگو", wrong)
        self.assertNotIn("\u200c", wrong.split("Use one of:")[1])
        self.brain("fact", "add", "--heading", "ترجیح های گفت وگو", "--text", "کوتاه بنویس.")
        self.assertIn("کوتاه بنویس.", self.brain("fact", "list"))

    def test_file_names_are_english_and_the_map_knows_the_titles(self):
        self.assertIn("--slug is the file name", self.brain("new", "project-note", "--project", "shop", "--title", "قیمت تازه", "--summary", "x", ok=False))
        self.assertIn("--slug is the file name", self.brain("person", "--name", "مینا", "--role", "دوست", ok=False))
        self.brain("person", "--name", "مینا", "--slug", "Mina", "--role", "دوست")
        self.brain("new", "mentor-session", "--person", "مینا", "--slug", "own hours", "--title", "دستمزد خودت", "--summary", "x", "--said", "پیام")
        note = self.root / f"Brain/work/people/mina/sessions/{self.today}-own-hours.md"
        self.assertIn("person: مینا", note.read_text(encoding="utf-8"))
        files = (self.root / "Brain/map.md").read_text(encoding="utf-8")
        self.assertIn(f"| [دستمزد خودت](work/people/mina/sessions/{self.today}-own-hours.md) | `sessions/{self.today}-own-hours.md` |", files)
        self.assertNotIn("personal/", files)

    def test_a_title_changed_by_hand_reaches_the_map_with_the_next_check(self):
        page = self.root / "Brain/work/projects/shop/shop.md"
        page.write_text(page.read_text(encoding="utf-8").replace("# فروشگاه", "# مغازهٔ قهوه", 1), encoding="utf-8")
        self.assertIn("rebuilt: Brain/map.md", self.brain("check"))
        self.assertIn("[مغازهٔ قهوه](work/projects/shop/shop.md)", (self.root / "Brain/map.md").read_text(encoding="utf-8"))
        self.assertEqual(self.brain("check").strip(), "vault ok")

    def test_a_persian_file_name_is_reported_and_move_mends_it(self):
        odd = self.root / "Brain/work/concepts/حاشیهٔ سود.md"
        odd.write_text("---\nkind: concept\n---\n\n# حاشیهٔ سود\n\nبازگشت به [کار](../work.md)\n", encoding="utf-8")
        self.assertIn("not in English letters", self.brain("check", ok=False))
        self.assertIn("names are English", self.brain("move", "Brain/work/concepts/حاشیهٔ سود.md", "Brain/work/concepts/سود.md", ok=False))
        self.brain("move", "Brain/work/concepts/حاشیهٔ سود.md", "Brain/work/concepts/profit-margin.md")
        self.assertIn("vault ok", self.brain("check"))

    def test_a_vault_of_the_first_version_gets_english_names(self):
        brain, note = self.root / "Brain", f"{self.today}-قیمت-اول.md"
        for old, new in {"مغز دوم.md": "home.md", "me/من.md": "me/profile.md", "work/کار.md": "work/work.md"}.items():
            (brain / new).rename(brain / old)
        for path in [*brain.rglob("*.md"), self.root / "AGENTS.md"]:
            text = path.read_text(encoding="utf-8")
            path.write_text(text.replace("home.md", "مغز%20دوم.md").replace("profile.md", "من.md").replace("work.md", "کار.md"), encoding="utf-8")
        shop = brain / "work/projects/shop"
        (shop / "notes" / note).parent.mkdir(exist_ok=True)
        (shop / "notes" / note).write_text(f"---\ndate: {self.today}\ngoals: []\n---\n\n# قیمت اول\n\nبازگشت به [فروشگاه](../shop.md)\n", encoding="utf-8")
        page = shop / "shop.md"
        page.write_text(page.read_text(encoding="utf-8").replace("## یادداشت‌های تازه", f"## یادداشت‌های تازه\n\n- [قیمت اول](notes/{note}) و `Brain/work/projects/shop/notes/{note}`"), encoding="utf-8")
        self.assertIn("3 page(s) got their English names", self.brain("sync"))
        self.assertTrue((brain / "me/profile.md").exists())
        listed = self.brain("rename")
        self.assertIn(f"-> {self.today}-?.md  # قیمت اول", listed)
        names = self.root / "names.txt"
        names.write_text(listed.replace("-?.md", "-first-price.md"), encoding="utf-8")
        self.assertIn("Nothing was changed", self.brain("rename", str(names)))
        self.assertIn("renamed 1 file(s)", self.brain("rename", str(names), "--apply"))
        self.assertIn(f"- [قیمت اول](notes/{self.today}-first-price.md) و `Brain/work/projects/shop/notes/{self.today}-first-price.md`", page.read_text(encoding="utf-8"))
        self.assertIn("vault ok", self.brain("check"))

    def test_init_never_writes_over_a_file(self):
        card = self.root / "Brain/me/profile.md"
        card.write_text("مال خودم\n", encoding="utf-8")
        self.assertIn("left", self.brain("init", str(self.root)))
        self.assertEqual(card.read_text(encoding="utf-8"), "مال خودم\n")

    def test_sync_touches_only_the_shared_rules(self):
        agents = self.root / "AGENTS.md"
        text = agents.read_text(encoding="utf-8").replace("There are four kinds of writing", "OLD RULES")
        agents.write_text(text + "\nقاعدهٔ خودم\n", encoding="utf-8")
        self.assertIn("not this version's", self.brain("check", ok=False))
        self.brain("sync")
        self.assertIn("There are four kinds of writing", agents.read_text(encoding="utf-8"))
        self.assertTrue(agents.read_text(encoding="utf-8").endswith("قاعدهٔ خودم\n"))
        self.brain("check")

    def test_the_launcher_of_a_vault_finds_the_plugin(self):
        run = subprocess.run([sys.executable, "scripts/brain.py", "check"], cwd=self.root, capture_output=True, text=True,
                             env={**os.environ, "BRAIN_ENGINE": str(HERE.parent), "BRAIN_TODAY": self.today})
        self.assertEqual(run.stdout.strip(), "vault ok", run.stderr)

    def test_a_plugin_in_an_unusual_place_is_written_down_once(self):
        engine = [line for line in (self.root / "brain.toml").read_text(encoding="utf-8").splitlines() if line.startswith("engine")]
        clean = {key: value for key, value in os.environ.items() if not key.startswith("BRAIN_")}
        run = subprocess.run([sys.executable, "scripts/brain.py", "status"], cwd=self.root, capture_output=True, text=True, env=clean)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertLessEqual(len(engine), 1)

    def test_a_skill_of_the_owners_own_reaches_every_tool(self):
        self.assertIn("already", self.brain("skill", "add", "--name", "librarian", "--title", "x", "--about", "x", ok=False))
        self.brain("skill", "add", "--name", "monthly-report", "--title", "گزارش ماه", "--about", "گزارش ماهانهٔ فروش")
        self.assertIn("placeholder", self.brain("sync", ok=False))
        skill = self.root / "Brain/system/skills/monthly-report/SKILL.md"
        skill.write_text("---\nname: monthly-report\ndescription: گزارش. Use when the owner says «گزارش ماه».\n---\n\n# گزارش ماه\n\nجمع بزن.\n", encoding="utf-8")
        self.assertIn("do not see this version", self.brain("check", ok=False))
        self.assertIn("monthly-report", self.brain("sync"))
        for home in (".claude", ".agents"):
            self.assertEqual((self.root / home / "skills/monthly-report/SKILL.md").read_text(encoding="utf-8"), skill.read_text(encoding="utf-8"))
        self.assertIn("already up to date", self.brain("sync"))
        self.assertIn("[گزارش ماه](skills/monthly-report/SKILL.md): گزارش.", (self.root / "Brain/system/system.md").read_text(encoding="utf-8"))
        self.assertEqual(self.brain("check").strip(), "vault ok")

    def test_a_skill_folder_somebody_made_by_hand_is_not_touched(self):
        mine = self.root / ".claude/skills/monthly-report/SKILL.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("مال خودم\n", encoding="utf-8")
        skill = self.root / "Brain/system/skills/monthly-report/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\nname: monthly-report\ndescription: x. Use when asked.\n---\n\n# x\n", encoding="utf-8")
        self.assertIn("folder of its own", self.brain("sync", ok=False))
        self.assertEqual(mine.read_text(encoding="utf-8"), "مال خودم\n")

    def test_the_codex_copies_follow_the_plugin_and_name_no_model(self):
        copy = self.root / ".codex/agents/librarian.toml"
        copy.parent.mkdir(parents=True)
        copy.write_text('name = "librarian"\nmodel = "some-model-1"\n', encoding="utf-8")
        self.assertIn("run `brain.py sync`", self.brain("check", ok=False))
        self.assertIn(".codex/agents/librarian.toml", self.brain("sync"))
        self.assertNotIn("model", copy.read_text(encoding="utf-8"))
        self.brain("check")

    def test_an_expert_of_the_owners_own(self):
        self.brain("expert", "add", "--name", "coffee-expert", "--title", "متخصص قهوه", "--about", "قهوه و برشته‌کاری")
        self.assertIn("placeholder", self.brain("expert", "sync", ok=False))
        card = self.root / "Brain/system/experts/coffee-expert.md"
        card.write_text("---\ndescription: قهوه. Use when the owner asks about it.\n---\n\n# متخصص قهوه\n\nاول یادداشت‌ها را بخوان.\n", encoding="utf-8")
        self.assertIn("do not see this version", self.brain("check", ok=False))
        self.assertIn("coffee-expert", self.brain("sync"))
        self.assertIn("name: coffee-expert", (self.root / ".claude/agents/coffee-expert.md").read_text(encoding="utf-8"))
        self.brain("check")


class PluginTest(unittest.TestCase):
    """The plugin as somebody has it: a clone or an installed copy, a vault beside it, and a Hermes that remembers its settings."""

    def setUp(self):
        self.home = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.home)
        self.vault = self.home / "my-brain"
        script = self.home / "bin" / "hermes"
        script.parent.mkdir()
        script.write_text(f"""#!{sys.executable}
import json, sys
from pathlib import Path
store = Path({str(self.home / "hermes.json")!r})
kept, args = json.loads(store.read_text()) if store.exists() else {{}}, sys.argv[1:]
if args[:2] == ["config", "get"]:
    said = kept.get(args[2], "Config key not set: " + args[2])
    print("\\n".join("- " + item for item in json.loads(said)) if said.startswith("[") else said)
elif args[:2] == ["config", "set"]:
    kept[args[2]] = args[3]
elif args[:2] == ["config", "path"]:
    print({str(self.home / "config.yaml")!r})
elif args[:2] == ["cron", "create"]:
    kept["jobs"] = " ".join(args)
elif args[:2] == ["cron", "list"]:
    print(kept.get("jobs", ""))
elif args == ["status"]:
    print("  Model:        " + kept.get("model", "(not set)") if "model" in kept else "  Model:        not set")
    print("  Platforms:    " + kept.get("chat", "none configured"))
elif args == ["setup"]:
    kept["model"] = "some-model"
elif args == ["gateway", "setup"]:
    kept["chat"] = "Telegram"
elif args == ["gateway", "restart"]:
    kept["restarted"] = "yes"
store.write_text(json.dumps(kept))
""", encoding="utf-8")
        script.chmod(0o755)
        self.env = {key: value for key, value in os.environ.items() if not key.startswith("BRAIN_")}
        self.env |= {"HOME": str(self.home), "PATH": f"{script.parent}{os.pathsep}/usr/bin{os.pathsep}/bin", "GIT_CONFIG_GLOBAL": "/dev/null"}

    def run_it(self, *command, cwd=None, ok=True):
        run = subprocess.run(list(map(str, command)), cwd=cwd or self.home, capture_output=True, text=True, env=self.env)
        self.assertEqual(run.returncode == 0, ok, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def copy(self, place, version):
        shutil.copytree(HERE.parent, place, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        self.raise_to(place, version)

    def raise_to(self, place, version):
        old = json.loads((place / "plugin.json").read_text(encoding="utf-8"))["version"]
        for name in ("plugin.json", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
            (place / name).write_text((place / name).read_text(encoding="utf-8").replace(old, version), encoding="utf-8")
        log = place / "CHANGELOG.md"
        log.write_text(log.read_text(encoding="utf-8").replace("# Changelog\n", f"# Changelog\n\n## {version} (2027-01-01)\n\n- news of {version}\n", 1), encoding="utf-8")

    def settings(self):
        return json.loads((self.home / "hermes.json").read_text(encoding="utf-8"))

    def test_an_update_of_an_installed_plugin_does_not_empty_the_chat(self):
        shelf = self.home / ".claude/plugins/cache/market/ganjnameh"
        self.copy(shelf / "7.0.0", "7.0.0")
        self.run_it(sys.executable, shelf / "7.0.0/scripts/brain.py", "init", self.vault)
        self.run_it(sys.executable, "scripts/brain.py", "hermes", "--apply", cwd=self.vault)
        link = self.vault / ".agents/ganjnameh"
        self.assertIn(str(link), json.loads(self.settings()["skills.external_dirs"]))
        self.assertTrue((link / "keep/librarian/SKILL.md").exists())
        self.assertIn("would do", self.run_it(sys.executable, "scripts/brain.py", "hermes", "--soul", cwd=self.vault))
        self.copy(shelf / "7.1.0", "7.1.0")
        (shelf / "7.0.0/.orphaned_at").write_text("1", encoding="utf-8")  # what Claude Code does last, so the old folder is the newer one
        os.utime(shelf / "7.1.0", (1, 1))
        self.run_it(sys.executable, "scripts/brain.py", "status", cwd=self.vault)  # any command
        self.assertEqual(link.resolve(), (shelf / "7.1.0/skills").resolve())
        shutil.rmtree(shelf / "7.0.0")  # and some days later
        self.assertIn("vault ok", self.run_it(sys.executable, "scripts/brain.py", "check", cwd=self.vault))

    def test_update_of_an_installed_plugin_reaches_the_brain(self):
        shelf = self.home / ".claude/plugins/cache/market/ganjnameh"
        self.copy(shelf / "7.0.0", "7.0.0")
        self.copy(self.home / "next", "7.10.0")  # 7.10 is newer than 7.9 and than 7.0, whatever the letters say
        self.copy(shelf / "6.9.0", "6.9.0")
        claude = self.home / "bin/claude"
        claude.write_text(f"""#!/bin/sh
echo "$@" >> "{self.home}/asked"
case "$2" in update) cp -R "{self.home}/next" "{shelf}/7.10.0"; touch -t 200001010000 "{shelf}/7.10.0"; echo 1 > "{shelf}/7.0.0/.orphaned_at" ;; esac
""", encoding="utf-8")
        claude.chmod(0o755)
        self.run_it(sys.executable, shelf / "7.0.0/scripts/brain.py", "init", self.vault)
        launcher = self.vault / "scripts/brain.py"
        old = launcher.read_text(encoding="utf-8").replace("newest_first(Path.home().glob(place))", "sorted(Path.home().glob(place), key=lambda path: path.stat().st_mtime, reverse=True)")
        os.utime(shelf / "7.0.0")
        launcher.write_text(old, encoding="utf-8")  # the launcher of a brain made before 0.3.1
        said = self.run_it(sys.executable, "scripts/brain.py", "update", cwd=self.vault)
        self.assertIn("7.0.0 -> 7.10.0", said)
        self.assertIn("vault ok", said)
        self.assertEqual((self.home / "asked").read_text(encoding="utf-8"), "plugin marketplace update market\nplugin update ganjnameh@market\n")
        self.assertIn("7.10.0 is the newest version", self.run_it(sys.executable, "scripts/brain.py", "news", "--since", "7.10.0", cwd=self.vault))

    def test_a_hermes_connected_by_an_older_version_is_mended_by_sync(self):
        shelf = self.home / ".claude/plugins/cache/market/ganjnameh"
        self.copy(shelf / "7.1.0", "7.1.0")
        self.run_it(sys.executable, shelf / "7.1.0/scripts/brain.py", "init", self.vault)
        old = [str(shelf / "0.2.0/skills"), "/somebody/elses/skills"]
        (self.home / "hermes.json").write_text(json.dumps({"terminal.cwd": str(self.vault), "skills.external_dirs": json.dumps(old)}), encoding="utf-8")
        self.run_it("git", "init", "-q", cwd=self.vault)
        (self.vault / ".gitignore").unlink()  # as in a vault of 0.2.0, which does not know the link
        self.assertIn("the folder Hermes reads the skills from", self.run_it(sys.executable, "scripts/brain.py", "sync", cwd=self.vault))
        self.assertNotIn("ganjnameh", self.run_it("git", "status", "--short", "--untracked-files=all", ".agents", cwd=self.vault))
        self.assertEqual(json.loads(self.settings()["skills.external_dirs"]), ["/somebody/elses/skills", str(self.vault / ".agents/ganjnameh"), str(self.vault / "Brain/system/skills")])
        self.assertIn("already up to date", self.run_it(sys.executable, "scripts/brain.py", "sync", cwd=self.vault))

    def test_update_brings_a_clone_to_the_newest_version_and_says_what_is_new(self):
        git = ["git", "-c", "user.name=x", "-c", "user.email=x@example.test"]
        origin = self.home / "origin"
        self.copy(origin, "7.0.0")
        self.run_it(*git, "init", "-q", "-b", "main", cwd=origin)
        self.run_it(*git, "add", "-A", cwd=origin)
        self.run_it(*git, "commit", "-qm", "one", cwd=origin)
        engine = self.home / "ganjnameh"
        self.run_it("git", "clone", "-q", origin, engine)
        self.run_it(sys.executable, engine / "scripts/brain.py", "init", self.vault)
        self.assertIn("it was here already", self.run_it(sys.executable, "scripts/brain.py", "update", cwd=self.vault))
        note = self.vault / "Brain/me/profile.md"
        note.write_text(note.read_text(encoding="utf-8") + "\nمال خودم\n", encoding="utf-8")
        self.raise_to(origin, "7.1.0")
        rules = origin / "template/AGENTS.md"
        rules.write_text(rules.read_text(encoding="utf-8").replace("Rules:\n", "Rules, the new ones:\n", 1), encoding="utf-8")
        self.run_it(*git, "commit", "-qam", "two", cwd=origin)
        said = self.run_it(sys.executable, "scripts/brain.py", "update", cwd=self.vault)
        self.assertLess(said.index("7.0.0 -> 7.1.0"), said.index("vault ok"))
        self.assertIn("news of 7.1.0", said)
        self.assertNotIn("news of 7.0.0", said)
        self.assertIn("vault ok", said)
        self.assertIn("Rules, the new ones:", (self.vault / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertTrue(note.read_text(encoding="utf-8").endswith("مال خودم\n"))
        # the same for a vault that holds the plugin as a submodule, which is how its makers use it
        held = self.home / "held"
        self.run_it(sys.executable, engine / "scripts/brain.py", "init", held)
        self.run_it(*git, "init", "-q", cwd=held)
        self.run_it("git", "-c", "protocol.file.allow=always", "submodule", "add", "-q", origin, "plugin", cwd=held)
        config = held / "brain.toml"
        config.write_text("".join('engine = "plugin"\n' if "engine = " in line else line for line in config.read_text(encoding="utf-8").splitlines(True)), encoding="utf-8")
        self.raise_to(origin, "7.2.0")
        self.run_it(*git, "commit", "-qam", "three", cwd=origin)
        said = self.run_it(sys.executable, "scripts/brain.py", "update", cwd=held)
        self.assertIn("7.1.0 -> 7.2.0", said)
        self.assertIn("commit plugin there", said)
        (engine / "README.md").write_text("mine", encoding="utf-8")
        self.assertIn("changes of its own", self.run_it(sys.executable, "scripts/brain.py", "update", cwd=self.vault, ok=False))

    def test_start_goes_from_nothing_to_the_chat(self):
        import pty
        engine = self.home / "ganjnameh"
        self.copy(engine, "7.0.0")
        waiting = self.run_it(sys.executable, engine / "scripts/brain.py", "start", self.vault)  # nobody at the keyboard
        self.assertIn("hermes setup", waiting)
        self.assertIn("این قدم مانده است", waiting)
        ours, theirs = pty.openpty()
        run = subprocess.run([sys.executable, str(engine / "scripts/brain.py"), "start", str(self.vault)], stdin=theirs, capture_output=True, text=True, env=self.env)
        os.close(ours), os.close(theirs)
        self.assertIn("حالا در Telegram برایش بنویس", run.stdout, run.stdout + run.stderr)
        kept = self.settings()
        self.assertEqual(kept["terminal.cwd"], str(self.vault))
        self.assertIn("--deliver telegram", kept["jobs"])
        self.assertEqual(kept["restarted"], "yes")
        self.assertIn("vault ok", self.run_it(sys.executable, "scripts/brain.py", "check", cwd=self.vault))


if __name__ == "__main__":
    unittest.main()
