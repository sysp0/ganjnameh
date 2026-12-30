#!/usr/bin/env python3
"""Tests for `brain.py move` and `brain.py find`, on a throwaway vault:  python3 scripts/test_brain.py"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent

FILES = {
    "Brain/work/work.md": (
        "# کار\n\n## گزارش‌ها\n\n"
        "- [گزارش](reports/report%20one.md): خلاصه. منبع: [منبع](research_notes/report%20one/source.md).\n\n"
        "بازگشت به [مغز](../main.md)\n"),
    "Brain/main.md": "# مغز\n",
    "Brain/work/projects/a/A.md": (
        "---\nkind: topic\n---\n\n# پروژهٔ آ\n\n## یادداشت‌های تازه\n\n"
        "- [یک](notes/2026-01-01-one.md) · 2026-01-01 · با [دو](notes/2026-01-02-two.md) می‌آید\n"
        "- [دو](notes/2026-01-02-two.md) · 2026-01-02 · می‌ماند\n\n"
        "بازگشت به [کار](../../work.md)\n"),
    "Brain/work/projects/b/B.md": "---\nkind: topic\n---\n\n# پروژهٔ ب\n\nبازگشت به [کار](../../work.md)\n",
    "Brain/work/projects/a/notes/2026-01-01-one.md": (
        "---\ndate: 2026-01-01\n---\n\n# یک\n\n"
        "کنار [دو](2026-01-02-two.md#بخش) و ![عکس](../assets/p.png) و [وب](https://example.com/a.md).\n"
        "نمونه: `[نه](../A.md)` و [با `کد`](../A.md)\n\n"
        "```md\n[نه](../A.md)\n```\n\n"
        "بازگشت به [پروژهٔ آ](../A.md)"),  # no newline at the end: the file must keep that
    "Brain/work/projects/a/notes/2026-01-02-two.md": "# دو\n\nبعد از [یک](2026-01-01-one.md).\n",
    "Brain/work/projects/a/assets/p.png": "png",
    "Brain/work/reports/report one.md": "# گزارش\n\nاز [منبع](../research_notes/report%20one/source.md).\n",
    "Brain/work/research_notes/report one/source.md": "# منبع\n\nپشتوانهٔ [گزارش](../../reports/report%20one.md).\n",
}


FIND_FILES = {
    "Brain/system/names.md": "# اسم‌ها\n\n| اسم | شکل‌های دیگر | چیست |\n|---|---|---|\n| Hermes | هرمس، هرمز | دستیار |\n",
    "Brain/work/notes/2026-01-01-messenger.md": "# طراحی پیام‌رسان\n\nپیام‌رسان باید قابل اعتماد باشد.\n",
    "Brain/work/notes/2026-01-02-bot.md": "# بات تلگرام\n\nبا Hermes حرف می‌زنم و ۱۲ پیام می‌دهم.\n",
    "Brain/work/notes/2026-01-03-other.md": "# چیز دیگر\n\nاین‌جا حرفی از پیام نیست و رسانه هم فرق دارد.\n",
    "Brain/personal/notes/2026-01-04-home.md": "# خانه\n\nپیام‌رسان خانوادگی.\n",
}


class Vault(unittest.TestCase):
    files = {}

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for name, text in self.files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def brain(self, *args, ok=True, today=None):
        run = subprocess.run([sys.executable, str(HERE / "brain.py"), *args], capture_output=True, text=True,
                             env={**os.environ, "BRAIN_VAULT": str(self.root), **({"BRAIN_TODAY": today} if today else {})})
        self.assertEqual(run.returncode == 0, ok, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def text(self, name):
        return (self.root / name).read_text(encoding="utf-8")


class MoveTest(Vault):
    files = FILES

    def test_note_moves_with_its_links_and_its_index_line(self):
        self.brain("move", "Brain/work/projects/a/notes/2026-01-01-one.md", "Brain/work/projects/b/notes")
        self.assertFalse((self.root / "Brain/work/projects/a/notes/2026-01-01-one.md").exists())
        self.assertEqual(self.text("Brain/work/projects/b/notes/2026-01-01-one.md"), (
            "---\ndate: 2026-01-01\n---\n\n# یک\n\n"
            "کنار [دو](../../a/notes/2026-01-02-two.md#بخش) و ![عکس](../../a/assets/p.png) و [وب](https://example.com/a.md).\n"
            "نمونه: `[نه](../A.md)` و [با `کد`](../../a/A.md)\n\n"
            "```md\n[نه](../A.md)\n```\n\n"
            "بازگشت به [پروژهٔ ب](../B.md)"))
        self.assertEqual(self.text("Brain/work/projects/a/notes/2026-01-02-two.md"),
                         "# دو\n\nبعد از [یک](../../b/notes/2026-01-01-one.md).\n")
        self.assertNotIn("2026-01-01-one", self.text("Brain/work/projects/a/A.md"))
        self.assertIn("- [دو](notes/2026-01-02-two.md) · 2026-01-02 · می‌ماند", self.text("Brain/work/projects/a/A.md"))
        self.assertIn("## یادداشت‌های تازه\n\n- [یک](notes/2026-01-01-one.md) · 2026-01-01 · "
                      "با [دو](../a/notes/2026-01-02-two.md) می‌آید\n\nبازگشت به",
                      self.text("Brain/work/projects/b/B.md"))

    def test_asset_moves_and_its_empty_folder_goes(self):
        out = self.brain("move", "Brain/work/projects/a/assets/p.png", "Brain/work/projects/b/assets/")
        self.assertIn("![عکس](../../b/assets/p.png)", self.text("Brain/work/projects/a/notes/2026-01-01-one.md"))
        self.assertFalse((self.root / "Brain/work/projects/a/assets").exists())
        self.assertIn("removed empty folder: Brain/work/projects/a/assets", out)

    def test_report_and_source_leave_the_old_folders(self):
        refused = self.brain("move", "Brain/work/reports/report one.md", "Brain/work/projects/b", ok=False)
        self.assertIn("--heading", refused)  # the folder has no usual heading, so nothing moved
        self.brain("move", "Brain/work/reports/report one.md", "Brain/work/projects/b/notes")
        self.brain("move", "Brain/work/research_notes/report one/source.md", "Brain/work/projects/b/notes/report one")
        self.assertFalse((self.root / "Brain/work/reports").exists())
        self.assertFalse((self.root / "Brain/work/research_notes").exists())
        self.assertNotIn("گزارش", self.text("Brain/work/work.md").replace("## گزارش‌ها", ""))
        self.assertIn("- [گزارش](notes/report%20one.md): خلاصه. منبع: [منبع](notes/report%20one/source.md).",
                      self.text("Brain/work/projects/b/B.md"))
        self.assertEqual(self.text("Brain/work/projects/b/notes/report one.md"),
                         "# گزارش\n\nاز [منبع](report%20one/source.md).\n")
        self.assertEqual(self.text("Brain/work/projects/b/notes/report one/source.md"),
                         "# منبع\n\nپشتوانهٔ [گزارش](../report%20one.md).\n")

    def test_one_file_can_take_a_new_name_and_nothing_is_overwritten(self):
        self.brain("move", "Brain/work/projects/a/notes/2026-01-02-two.md", "Brain/work/projects/a/notes/2026-01-02-second.md")
        self.assertIn("- [دو](notes/2026-01-02-second.md) · 2026-01-02 · می‌ماند", self.text("Brain/work/projects/a/A.md"))
        self.assertIn("[دو](2026-01-02-second.md#بخش)", self.text("Brain/work/projects/a/notes/2026-01-01-one.md"))
        refused = self.brain("move", "Brain/work/projects/a/notes/2026-01-01-one.md",
                             "Brain/work/projects/a/notes/2026-01-02-second.md", ok=False)
        self.assertIn("already exists", refused)


class FindTest(Vault):
    files = FIND_FILES

    def first(self, *words):
        return self.brain("find", *words).split("\n1. ")[-1].split("  ·  ")[0].removeprefix("1. ")

    def test_any_way_of_typing_a_word_finds_the_same_note(self):
        for typed in (["پیام", "رسان"], ["پیامرسان"], ["پيام‌رسان"], ["دربارهٔ", "پیام", "رسان", "چی", "داریم؟"]):
            self.assertEqual(self.first(*typed), "Brain/work/notes/2026-01-01-messenger.md", typed)
        self.assertEqual(self.first("12", "پیام"), "Brain/work/notes/2026-01-02-bot.md")  # ۱۲ and 12 are one number

    def test_a_name_is_found_by_its_other_spellings(self):
        out = self.brain("find", "هرمز")
        self.assertIn("also searched as: Hermes، هرمس، هرمز", out)
        self.assertIn("1. Brain/work/notes/2026-01-02-bot.md", out)
        self.assertNotIn("names.md  ·", out)  # the names page is the tool's own table, not a result

    def test_personal_notes_wait_for_a_personal_conversation(self):
        self.assertNotIn("Brain/personal", self.brain("find", "پیام رسان"))
        self.assertIn("Brain/personal/notes/2026-01-04-home.md", self.brain("find", "پیام رسان", "--personal"))
        self.assertIn("nothing found", self.brain("find", "زرافه"))


FACT_FILES = {
    "Brain/system/names.md": "# اسم‌ها\n\n| اسم | شکل‌های دیگر | چیست |\n|---|---|---|\n| گلخانه | Golkhaneh | پروژه |\n| گزارش فروش | Sales report | گزارش |\n",
    "Brain/me/facts.md": (
        "---\nupdated: 2026-01-10\n---\n\n# فکت‌ها\n\n"
        "## هویت و نقش\n\nاعتبار هر خط: یک سال\n\n- اسم من سارا است. (گفتهٔ خودم؛ اعتبار همیشه، 2020-01-01)\n"
        "- در شرکت الف کار می‌کنم. (گفتهٔ خودم، 2025-06-01)\n\n"
        "## کار فعلی\n\nاعتبار هر خط: دو هفته\n\n- روی گزارش فروش کار می‌کنم. (گفتهٔ خودم، 2026-01-01)\n"
        "- گلخانه فعلاً کنار است. (گفتهٔ خودم، 2026-01-10)\n\n"
        "## تاریخچه\n"),
    "Brain/me/goals.md": "---\nupdated: 2026-01-10\n---\n\n# هدف‌ها\n\n## تاریخچه\n",
    "Brain/work/notes/2026-01-14-sales.md": "# گزارش فروش تمام شد\n\nگزارش فروش را تحویل دادم.\n",
}


class FactTest(Vault):
    files = FACT_FILES

    def test_a_state_fact_waits_after_two_weeks_and_a_yes_brings_it_back(self):
        sheet = self.brain("fact", "review", today="2026-01-16")
        facts = self.text("Brain/me/facts.md")
        current, waiting = facts.split("## کار فعلی، منتظر تأیید")
        self.assertIn("\n\n- روی گزارش فروش کار می‌کنم. (گفتهٔ خودم، 2026-01-01)\n", waiting)
        self.assertNotIn("گزارش فروش", current)
        self.assertIn("## کار فعلی\n\nاعتبار هر خط: دو هفته\n\n- گلخانه فعلاً کنار است.", facts)  # six days old: still good
        self.assertIn("- در شرکت الف کار می‌کنم. (گفتهٔ خودم، 2025-06-01)\n\n## کار فعلی\n", facts)  # good for a year
        self.assertIn("## کار فعلی، منتظر تأیید\n\nاین‌ها تا تاریخ آخر خطشان", facts)  # the list is made under its section
        self.assertIn("1. [کار فعلی] روی گزارش فروش کار می‌کنم.", sheet)
        self.assertIn("since then: Brain/work/notes/2026-01-14-sales.md", sheet)  # it names what the fact names
        self.assertNotIn("new: Brain/work/notes/2026-01-14-sales.md", sheet)  # B is for facts still inside their two weeks
        self.brain("fact", "keep", "--match", "گزارش فروش", today="2026-01-16")
        self.assertIn("- روی گزارش فروش کار می‌کنم. (گفتهٔ خودم، 2026-01-01؛ هنوز درست، 2026-01-16)",
                      self.text("Brain/me/facts.md").split("## کار فعلی، منتظر تأیید")[0])
        self.assertIn("A. waiting for the user's yes (0)", self.brain("fact", "review", today="2026-01-24"))
        self.assertIn("A. waiting for the user's yes (2)", self.brain("fact", "review", today="2026-01-31"))  # both are past 14 days
        late = self.brain("fact", "review", today="2026-06-02")  # the employer's year is over; the name holds for ever
        self.assertIn("[هویت و نقش] در شرکت الف کار می‌کنم.", late)
        self.assertNotIn("اسم من سارا", late)
        out = self.brain("fact", "add", "--heading", "هویت و نقش", "--text", "این ماه مشاور شرکت ب هستم", "--valid", "یک ماه",
                         today="2026-06-02")
        self.assertIn("it holds for 30 days", out)
        self.assertIn("- این ماه مشاور شرکت ب هستم. (گفتهٔ خودم؛ اعتبار یک ماه، 2026-06-02)", self.text("Brain/me/facts.md"))

    def test_a_new_goal_names_the_facts_it_may_have_made_untrue(self):
        out = self.brain("goal", "add", "--title", "گلخانه را راه بیندازم", "--why", "لازمش دارم", "--sign", "کار کند",
                         "--priority", "1", today="2026-01-12")
        self.assertIn("facts that speak of the same thing", out)
        self.assertIn("  - گلخانه فعلاً کنار است.", out)
        self.assertNotIn("اسم من سارا", out)
        out = self.brain("fact", "add", "--heading", "کار فعلی", "--text", "Golkhaneh را دوباره می‌سازم", today="2026-01-12")
        self.assertIn("  - گلخانه فعلاً کنار است.", out)  # the other spelling of the name is the same subject
        self.assertIn("goals that speak of the same thing: G1 · گلخانه را راه بیندازم", out)


if __name__ == "__main__":
    unittest.main()
