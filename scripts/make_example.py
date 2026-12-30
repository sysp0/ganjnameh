#!/usr/bin/env python3
"""Builds a whole example brain through the real commands: two months of a made-up potter.

  python3 scripts/make_example.py <empty folder>

It is the content of https://github.com/sysp0/ganjnameh-example, and a test from end to end: it stops at the first command
that fails and ends with the health check. Everybody and every number in it is made up.
"""
import os
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
ROOT = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) == 2 else sys.exit(__doc__)
SHOP, NOWRUZ = "Brain/work/projects/shop", "Brain/work/projects/nowruz"
today = ""


def brain(*args):
    run = subprocess.run([sys.executable, str(ENGINE / "scripts" / "brain.py"), *args], capture_output=True, text=True, cwd=ROOT,
                         env={**os.environ, "BRAIN_VAULT": str(ROOT), "BRAIN_TODAY": today, "PYTHONIOENCODING": "utf-8"})
    if run.returncode:
        sys.exit(f"on {today}, `{' '.join(args[:3])} …` failed:\n{run.stdout}{run.stderr}")
    return run.stdout


def day(date):
    global today
    today = date


def put(name, text):
    path = ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip("\n") + "\n", encoding="utf-8")


def edit(name, old, new):
    text = (ROOT / name).read_text(encoding="utf-8")
    if old not in text:
        sys.exit(f"{name} no longer holds «{old[:50]}»")
    put(name, text.replace(old, new, 1))


def note(kind, slug, title, summary, place, body, *more):
    """File a note with the real command, then write its words under the title and keep the way back."""
    brain("new", kind, "--title", title, "--slug", slug, "--summary", summary, *more)
    name = f"{place}/{today}-{slug}.md"
    text = (ROOT / name).read_text(encoding="utf-8")
    head, back = text.split("\n## ", 1)[0], text.rstrip("\n").rsplit("\n", 1)[1]
    put(name, f"{head.rstrip()}\n\n{body.strip()}\n\n{back}")
    return name


# ---------- 3 November: the folder becomes a brain ----------

day("2026-11-03")
ROOT.mkdir(parents=True, exist_ok=True)
brain("init", str(ROOT), "--name", "مغز نمونهٔ سارا")
config = ROOT / "brain.toml"  # where the plugin sits is a matter of this machine, not of the example
put("brain.toml", "\n".join(line for line in config.read_text(encoding="utf-8").splitlines() if not line.startswith("engine = ")))
edit("Brain/me/profile.md", "هنوز پر نشده است. مهارت `setup-brain` با چند سؤال پرش می‌کند.",
     "سارا هستم (آدمی فرضی، برای این نمونه). کاسه و لیوان سرامیکی می‌سازم و خودم آنلاین می‌فروشم. نه حسابدار دارم نه عکاس؛ همه‌اش را خودم یاد می‌گیرم.\n\n"
     "## این روزها\n\n- مجموعهٔ عید را می‌سازم: ۴۰ کاسه.\n- می‌خواهم بفهمم هر کاسه واقعاً چند تمام می‌شود.")
edit("Brain/me/profile.md", "- فارسی ساده و مؤدب، با جمله‌های کوتاه.", "- خودمونی و کوتاه. عدد را با حساب ساده نشانم بده.")
edit("Brain/me/profile.md", "- رمز، توکن و اطلاعات واقعی مشتری‌ها هیچ‌جا ذخیره نشود.", "- اسم، آدرس و شمارهٔ کارت مشتری‌ها هیچ‌جا نوشته نشود.")
brain("goal", "add", "--title", "ماهی ۳۰ کاسه با قیمتی بفروشم که دستمزدم را هم بدهد", "--why", "الان بعضی کاسه‌ها زیر قیمت تمام‌شده می‌روند",
      "--sign", "سه ماه پشت سر هم ۳۰ کاسه، با سود", "--horizon", "2027-06", "--priority", "1")
brain("goal", "add", "--title", "عکس محصول را خودم بگیرم، با رنگ واقعی", "--why", "بیشتر سؤال مشتری‌ها دربارهٔ رنگ است",
      "--sign", "یک ماه بدون سؤال رنگ", "--horizon", "2027-03", "--priority", "2")
brain("fact", "add", "--heading", "هویت و نقش", "--text", "سرامیک می‌سازم و خودم آنلاین می‌فروشم.")
brain("fact", "add", "--heading", "کار فعلی", "--text", "هر پخت کوره ۳۰۰ هزار تومان درمی‌آید و ۱۲ کاسه جا می‌گیرد.")
brain("project", "--name", "shop", "--title", "فروشگاه سرامیک", "--why", "کاسه‌ها و لیوان‌های دست‌سازم را این‌جا می‌فروشم.", "--goal", "G1")

# ---------- a first price, which later turns out wrong ----------

day("2026-11-05")
first = note("project-note", "first-price", "قیمت اول: همه ۴۵۰ هزار تومان", "اولین قیمتی که گذاشتم، از روی قیمت بقیه.", f"{SHOP}/notes", """
## خلاصه

چند فروشگاه را نگاه کردم و همهٔ کاسه‌ها را ۴۵۰ هزار تومان گذاشتم.

## قدم بعدی

دو هفته بفروشم و ببینم چه می‌شود.

## منبع

نگاه کردن به قیمت پنج فروشگاه دیگر، ۵ نوامبر.

## چه می‌گوید

بیشترشان بین ۴۰۰ تا ۶۰۰ هزار تومان می‌فروشند.

## برداشت من

حساب نکرده‌ام خودم چقدر خرج می‌کنم.
""", "--project", "shop")
brain("now", "set", "--topic", "shop", "--match", "پروژه تازه شروع شده", "--text", "قیمت همهٔ کاسه‌ها ۴۵۰ هزار تومان است.", "--from", first)

# ---------- somebody teaches her something ----------

day("2026-11-18")
brain("person", "--name", "مینا", "--slug", "mina", "--role", "دوستم که ده سال است صنایع‌دستی می‌فروشد (آدمی فرضی)")
talk = note("mentor-session", "count-your-own-hours", "دستمزد خودت را هم حساب کن", "چرا قیمت اول من ضرر می‌داد.",
            "Brain/work/people/mina/sessions", """
## خلاصه

مینا پرسید «خودت را مجانی حساب کرده‌ای؟». دیدم سه ساعت کار هر کاسه در قیمتم نیست.

## قدم بعدی

هزینهٔ یک کاسه را با دستمزد خودم حساب کنم.

## زمینه

۱۸ نوامبر، پای تلفن، وقتی گفتم با این همه فروش باز پول کم می‌آورم.

## حرف خودش

> خودت را مجانی حساب کرده‌ای؟ اگر یکی دیگر این کاسه را برایت می‌ساخت، چقدر بهش می‌دادی؟

## درس‌ها

1. **دستمزد خودم هم هزینه است.** · چرا گفت: چون با هر فروش ضرر می‌کردم و نمی‌دیدم · کجا به کارم می‌آید: قیمت هر چیزی که می‌سازم

## برداشت من

قیمت بقیه به من نمی‌گوید من چقدر خرج می‌کنم.

## توضیح AI

ندارد

## کارها و تصمیم‌ها

- قیمت تازه را از هزینهٔ خودم حساب می‌کنم، نه از قیمت بقیه.

## سؤال‌های تازه برای دفعهٔ بعد

- برای سفارش عمده تخفیف بدهم؟

""", "--person", "مینا", "--said", "نقل من")
MINA = "Brain/work/people/mina/mina.md"
edit(MINA, "| درس | تاریخ | توضیح کامل | کجا به کار رفت |\n|---|---|---|---|\n",
     "| درس | تاریخ | توضیح کامل | کجا به کار رفت |\n|---|---|---|---|\n"
     "| دستمزد خودم هم هزینه است. | 2026-11-18 | [جلسه](sessions/2026-11-18-count-your-own-hours.md) | [حساب تازهٔ قیمت](../../projects/shop/notes/2026-11-20-new-price.md) |\n")
edit(MINA, "## سؤال‌هایی که باید بپرسم\n", "## سؤال‌هایی که باید بپرسم\n\n- برای سفارش عمده تخفیف بدهم؟\n")
brain("now", "set", "--topic", "مینا", "--match", "هنوز گفت‌وگویی", "--text", "یادم داد دستمزد خودم را هم در قیمت حساب کنم.", "--from", talk)

# ---------- the new price takes the place of the old one ----------

day("2026-11-20")
price = note("project-note", "new-price", "حساب تازهٔ قیمت", "کف قیمت از روی هزینهٔ خودم؛ جای قیمت اول را می‌گیرد.", f"{SHOP}/notes", """
## خلاصه

هر کاسه برای خودم ۶۹۵ هزار تومان تمام می‌شود. قیمت اول، ۴۵۰ هزار، یعنی هر فروش ۲۴۵ هزار تومان ضرر. قیمت فروش شد ۹۰۰ هزار.

## قدم بعدی

یک ماه با قیمت تازه بفروشم و تعداد را با ماه قبل مقایسه کنم.

## منبع

حساب خودم، بعد از [حرف مینا](../../../people/mina/sessions/2026-11-18-count-your-own-hours.md).

## چه می‌گوید

| چیزی که خرج می‌شود | هزار تومان |
|---|---|
| ۳ ساعت کار، ساعتی ۲۰۰ | ۶۰۰ |
| گل و لعاب | ۴۰ |
| بسته‌بندی | ۳۰ |
| سهم کوره: ۳۰۰ برای ۱۲ کاسه | ۲۵ |
| **جمع** | **۶۹۵** |

## برداشت من

با ۱۰٪ تخفیف، سود هر کاسه از ۲۰۵ به ۱۱۵ هزار تومان می‌رسد. پس برای همان سود باید حدود ۷۸٪ بیشتر بفروشم.
""", "--project", "shop")
brain("replace", first, "--by", price)
brain("now", "set", "--topic", "shop", "--match", "۴۵۰ هزار", "--text", "کف قیمت هر کاسه ۶۹۵ هزار تومان است و ۹۰۰ هزار می‌فروشم؛ زیر کف نمی‌فروشم.", "--from", price)
put("Brain/work/concepts/profit-margin.md", """---
kind: concept
goals: [G1]
---

# حاشیهٔ سود

**تصویر روزمره:** حاشیهٔ سود مثل فاصلهٔ آب تا لبهٔ کاسه است. هر چه کمتر باشد، با یک تکان کوچک می‌ریزد.

**یعنی:** از قیمتی که مشتری می‌دهد، چه سهمی بعد از همهٔ خرج‌ها برایت می‌ماند.

**در کار من:** کاسه را ۹۰۰ هزار تومان می‌فروشم و ۶۹۵ هزار خرجش است. ۲۰۵ هزار می‌ماند، یعنی حدود ۲۳٪.

**خلاصه در یک جمله:** تخفیف از حاشیهٔ سود کم می‌شود، نه از قیمت.

منبع: [حساب تازهٔ قیمت](../projects/shop/notes/2026-11-20-new-price.md)

بازگشت به [کار](../work.md)
""")
edit("Brain/work/work.md", "## مفهوم‌ها\n", "## مفهوم‌ها\n\n- [حاشیهٔ سود](concepts/profit-margin.md): چرا تخفیف گران‌تر از چیزی است که به نظر می‌آید.\n")

# ---------- «یه متخصص قیمت‌گذاری می‌خوام» ----------

day("2026-11-21")
brain("expert", "add", "--name", "ceramic-pricing", "--title", "متخصص قیمت‌گذاری سرامیک", "--about", "قیمت و تخفیف کاسه‌ها، از روی هزینه‌های خودم")
put("Brain/system/experts/ceramic-pricing.md", """---
description: قیمت و تخفیف کاسه‌ها، از روی هزینه‌های خودم. Use when the owner asks «این کاسه رو چند بفروشم؟» or «تخفیف عید بدم؟».
date: 2026-11-21
---

# متخصص قیمت‌گذاری سرامیک

You are this second brain's expert on: the price of one handmade bowl, out of the owner's own costs.

## Read first

1. `Brain/me/profile.md`: who the owner is and how to talk to them.
2. `python3 scripts/brain.py now show --topic shop`: the price that holds today.
3. The newest price note under `Brain/work/projects/shop/notes/`: every cost, with its number.

## What you master

- The floor price: hours, material, packaging, the share of a kiln firing, the fee of the shop.
- What a discount costs: with a discount `d` and a margin `m` of the price, sales have to grow by `d ÷ (m − d)` for the same profit.
- Prices of other makers are only a check at the end, never the start.

## Always settle

- Is a cost missing: a half-empty kiln, a fee, a broken piece?
- Is this number a floor or a target? Say which.

## Answer in this shape

1. The number, in one plain sentence.
2. The sum, line by line, and where each number comes from.
3. One next step.
4. How sure you are: from the notes, your own reading, or a guess.

## Limits

- You suggest; the owner sets the price.
- You do not promise how many will sell.
- Tax is a question for an accountant: say so.
""")
brain("sync")

# ---------- a second project, tasks and an idea ----------

day("2026-11-28")
brain("project", "--name", "nowruz", "--title", "مجموعهٔ عید", "--why", "۴۰ کاسهٔ فیروزه‌ای که باید تا نیمهٔ اسفند آماده شود.", "--goal", "G1", "--support", "G2")
plan = note("project-note", "nowruz-plan", "طرح مجموعهٔ عید", "چند کاسه، چه رنگی و تا کی.", f"{NOWRUZ}/notes", """
## خلاصه

۴۰ کاسه با لعاب فیروزه‌ای. باید تا ۵ مارس آماده باشد تا دو هفته برای فروش بماند.

## قدم بعدی

اول یک نمونه با لعاب تازه بپزم.

## منبع

طرح خودم، ۲۸ نوامبر.

## چه می‌گوید

۴۰ کاسه یعنی چهار پخت: سه پخت پر و یک پخت ۴ تایی.

## برداشت من

پخت آخر خالی می‌ماند. شاید با لیوان پرش کنم.
""", "--project", "nowruz")
brain("now", "set", "--topic", "nowruz", "--match", "پروژه تازه شروع شده", "--text", "۴۰ کاسهٔ فیروزه‌ای، آماده تا ۵ مارس ۲۰۲۷.", "--from", plan)
brain("task", "add", "--topic", "nowruz", "--text", "خرید ۲۰ کیلو گل", "--due", "2026-12-05", "--from", plan)
brain("task", "add", "--topic", "nowruz", "--text", "پختن نمونهٔ اول با لعاب فیروزه‌ای", "--due", "2026-12-12", "--from", plan)
brain("task", "add", "--topic", "shop", "--text", "کلاس یک‌روزهٔ سفال برای مشتری‌ها", "--idea")

day("2026-12-04")
brain("task", "done", "--id", "T1", "--result", "۲۰ کیلو خریدم؛ برای ۴۵ کاسه بس است.")

# ---------- things change, and the board changes with them ----------

day("2026-12-13")
cracked = note("project-note", "glaze-cracked", "نمونهٔ اول: لعاب ترک خورد", "لعاب فیروزه‌ای در ۱۰۵۰ درجه ترک برمی‌دارد.", f"{NOWRUZ}/notes", """
## خلاصه

هر سه کاسهٔ نمونه با ۱۰۵۰ درجه پخته شدند و لعاب دوتایشان ترک خورد.

## قدم بعدی

همین لعاب را با ۱۰۲۰ درجه امتحان کنم.

## منبع

پخت خودم، ۱۲ دسامبر.

## چه می‌گوید

روی قوطی لعاب نوشته ۱۰۰۰ تا ۱۰۴۰ درجه. من بالاتر رفته بودم.

## برداشت من

قبل از هر لعاب تازه، برچسبش را بخوانم.
""", "--project", "nowruz")
brain("now", "set", "--topic", "nowruz", "--text", "لعاب فیروزه‌ای در ۱۰۵۰ درجه ترک می‌خورد؛ نمونهٔ دوم با ۱۰۲۰ درجه در راه است.", "--from", cracked)
brain("task", "done", "--id", "T2", "--result", "لعاب دو کاسه از سه تا ترک خورد.")
brain("task", "add", "--topic", "nowruz", "--text", "پختن نمونهٔ دوم با ۱۰۲۰ درجه", "--due", "2026-12-19", "--from", cracked)

day("2026-12-15")
brain("path", "--name", "photography", "--title", "عکاسی محصول", "--why", "مشتری‌ها مدام می‌پرسند رنگ واقعی‌اش همین است؟", "--goal", "G2")
edit("Brain/work/learning/photography/photography.md", "- [ ] [یک توانایی مشخص و قابل دیدن]", "- [ ] عکسی بگیرم که رنگش کنار خود کاسه فرقی نکند.")
light = note("learning-session", "window-light-or-flash", "نور پنجره یا فلاش؟", "چرا رنگ کاسه در عکس عوض می‌شود.", "Brain/work/learning/photography/sessions", """
## خلاصه

لامپ زرد خانه رنگ را عوض می‌کند. نور پنجره، قبل از ظهر، نزدیک‌ترین رنگ را می‌دهد.

## قدم بعدی

یک کاسه را یک بار کنار پنجره و یک بار زیر لامپ عکس بگیرم و کنار خودش بگذارم.

## هدف این جلسه

بفهمم چرا کاسهٔ آبی در عکس سبز می‌شود.

## مثال کارشده

نیما (فرضی) یک لیوان سفید را زیر لامپ زرد عکس گرفت و عکسش کرم شد. همان لیوان کنار پنجره سفید ماند. چیزی که عوض شد نور بود، نه لیوان.

## سؤال تمرینی

قاعده: رنگ عکس، رنگ نور را هم با خودش دارد.
تغییر: این بار کنار پنجره‌ای هستی که پرده‌اش قرمز است.
سؤال: لیوان سفید در عکس چه رنگی می‌شود، و چرا؟

پاسخ من: کمی قرمز، چون نور از پردهٔ قرمز رد شده است.

## چه چیزی را واقعاً نشان دادم

قاعده را در یک موقعیت تازه درست به کار بردم. هنوز عکسی نگرفته‌ام.
""", "--topic", "photography")
brain("now", "set", "--topic", "photography", "--match", "مسیر تازه شروع شده", "--text", "قاعدهٔ نور را فهمیده‌ام؛ هنوز عکس مقایسه‌ای نگرفته‌ام.", "--from", light)

day("2026-12-20")
fine = note("project-note", "second-sample-held", "نمونهٔ دوم سالم ماند", "۱۰۲۰ درجه جواب داد؛ پخت اصلی از ۲ ژانویه.", f"{NOWRUZ}/notes", """
## خلاصه

سه کاسه با ۱۰۲۰ درجه پختم و هر سه سالم ماندند. رنگشان هم روشن‌تر شد و بیشتر دوستش دارم.

## قدم بعدی

پخت اصلی را از ۲ ژانویه شروع کنم، هر بار ۱۲ کاسه.

## منبع

پخت خودم، ۱۹ دسامبر.

## چه می‌گوید

همان لعاب، همان گل، فقط ۳۰ درجه پایین‌تر.

## برداشت من

مشکل از لعاب نبود، از عجلهٔ من بود.
""", "--project", "nowruz")
brain("now", "set", "--topic", "nowruz", "--match", "ترک می‌خورد", "--text", "لعاب فیروزه‌ای با ۱۰۲۰ درجه سالم می‌ماند؛ پخت اصلی از ۲ ژانویه شروع می‌شود.", "--from", fine)
brain("task", "done", "--id", "T4", "--result", "هر سه کاسه سالم ماندند.")
brain("task", "add", "--topic", "nowruz", "--text", "پختن ۱۲ کاسهٔ اول", "--due", "2027-01-04", "--from", fine)

# ---------- steps that repeat become a skill of her own ----------

day("2026-12-22")
brain("skill", "add", "--name", "order-log", "--title", "ثبت سفارش", "--about", "یک سفارش تازه را بدون مشخصات مشتری ثبت می‌کند")
put("Brain/system/skills/order-log/SKILL.md", """---
name: order-log
description: یک سفارش تازه را بدون مشخصات مشتری ثبت می‌کند. Use when the owner says «سفارش اومد» or «اینو فروختم».
---

# ثبت سفارش

آخرش یک خط در جدول سفارش‌هاست و اگر کاسه‌ای ساختنی باشد، یک کار.

## Steps

1. Take four things from what the owner says: the date, the piece, how many, the price. Ask only for the one that is missing.
2. Never write a customer's name, address or card number. When the message holds one, leave it out and say so.
3. Add one row to `Brain/work/projects/shop/orders.md`.
4. Below the floor price on the board of `shop`? Say it in one line; the owner decides.
5. The piece still has to be made? `python3 scripts/brain.py task add --topic shop --text "…"`.
6. `python3 scripts/brain.py check`.

## Done when

The row is there, it holds nobody's details, and the check says `vault ok`.
""")
put(f"{SHOP}/orders.md", """# سفارش‌ها

بدون اسم و مشخصات مشتری. مهارت `order-log` این جدول را پر می‌کند.

| تاریخ | چه چیزی | تعداد | قیمت هر کدام (هزار تومان) |
|---|---|---|---|
| 2026-12-22 | کاسهٔ سفید | 2 | 900 |
| 2026-12-24 | لیوان خاکستری | 4 | 520 |

بازگشت به [فروشگاه سرامیک](shop.md)
""")
edit(f"{SHOP}/shop.md", "## کجا پیدایش کنم\n\nندارد", "## کجا پیدایش کنم\n\n- [سفارش‌ها](orders.md)")
brain("sync")

day("2026-12-24")
note("personal-note", "walking-shoes", "کفش پیاده‌روی", "شماره و مدلی که پایم را نزد.", "Brain/personal/notes", """
## خلاصه

مدل سبک با کف نرم، شمارهٔ ۳۸. دو ساعت راه رفتم و پایم نزد.

## قدم بعدی

ندارد؛ فقط مرجع است.

## منبع

خودم، ۲۴ دسامبر.

## چه می‌گوید

ندارد

## برداشت من

یادداشت شخصی از کار جداست: جست‌وجوی کاری این را نشان نمی‌دهد.
""")

# ---------- Sunday: the weekly review asks, she answers ----------

day("2026-12-27")
brain("fact", "review")
brain("fact", "confirm", "--match", "هر پخت کوره", "--heading", "کار فعلی")

# ---------- the chat: what her Hermes is called, and how it talks ----------

soul = (ENGINE / "templates" / "SOUL.md").read_text(encoding="utf-8")
soul = soul.replace("- Name: not chosen yet", "- Name: گلی").replace("- Tone: plain, warm Persian in short messages", "- Tone: خودمونی و کوتاه؛ عدد را با حساب ساده بگو")
assert "گلی" in soul and "حساب ساده" in soul, "templates/SOUL.md changed its two lines"
put("hermes/SOUL.md", soul)

# ---------- the page that greets a visitor, in two languages ----------

put("README.md", """<p align="center">
  <b>English</b> &nbsp;·&nbsp; <a href="README.fa.md">فارسی</a>
</p>

# An example brain

This is the second brain of Sara, who does not exist. She makes ceramic bowls and sells them online, and this folder is two months of her work. Every person and every number in it is made up.

It was built with [Ganjnameh](https://github.com/sysp0/ganjnameh) and is here only to give you ideas. You do not need it for a brain of your own: install the plugin and say "Set up my brain".

The notes are in Persian, because that is what Ganjnameh writes in for now. This table tells you in English what each page shows.

## Start here

| Open | What it shows |
|---|---|
| [The ceramics shop](Brain/work/projects/shop/shop.md) | **The board for today**: the price that is true now, and the old one, moved to the history |
| [The first price](Brain/work/projects/shop/notes/2026-11-05-first-price.md) | A note that another one replaced. It is still there, and it says itself that it no longer holds |
| [The Nowruz set](Brain/work/projects/nowruz/nowruz.md) | A glaze that cracked and was then fixed, and the board that changed with it |
| [Tasks](Brain/work/tasks.md) | Tasks and ideas kept apart, and how each finished task ended |
| [The ceramics pricing expert](Brain/system/experts/ceramic-pricing.md) | An expert Sara made with one sentence: "I want a pricing expert" |
| [Order log](Brain/system/skills/order-log/SKILL.md) | A job that kept coming back, until it became a skill of its own |
| [Mina](Brain/work/people/mina/mina.md) | What Sara learned from one person, with the lesson and the question for next time |
| [Product photography](Brain/work/learning/photography/photography.md) | A learning path that is tied to a goal |
| [The map of files](Brain/map.md) | File names are in English; this page says which file each Persian title is |

## A week in Sara's Telegram

Most days Sara does not open this folder at all. She talks to her bot, which she named [Geli](hermes/SOUL.md), "made of clay":

| When | Sara writes | Geli answers |
|---|---|---|
| Sunday | The second sample held, 1020 degrees worked | Noted. The board of the Nowruz set changed too: it fires at 1020 degrees, not 1050. |
| Tuesday | What happened to the price of the bowls? | 900 thousand toman, since 20 November. Your floor is 695 thousand. |
| Thursday | What's on my list? | One thing: fire the first 12 bowls, by 4 January. |
| Sunday, 18:00 | | 1. I wrote that each firing of the kiln costs about 300 thousand toman. Is that still true? |
| | 1 yes | Confirmed. |

The last message is the librarian's: once a week, and only about things that may no longer be true.

## Try it

Install the plugin, take this folder and ask it something:

```bash
git clone https://github.com/sysp0/ganjnameh-example
cd ganjnameh-example
python3 scripts/brain.py find قیمت کاسه
python3 scripts/brain.py task list
```

Or open the folder in Claude Code and say "Should I give a discount for Nowruz?"

One script makes this whole folder with the real commands: [make_example.py](https://github.com/sysp0/ganjnameh/blob/main/scripts/make_example.py).

## License

[MIT](LICENSE)
""")

put("README.fa.md", """<p align="center">
  <a href="README.md">English</a> &nbsp;·&nbsp; <b>فارسی</b>
</p>

<div dir="rtl">

# یه مغز نمونه

این مغز دوم ساراست؛ آدمی که وجود نداره. سارا کاسهٔ سفالی می‌سازه و آنلاین می‌فروشه، و این پوشه دو ماه از کارشه. همهٔ آدم‌ها و عددهای این‌جا ساختگی‌ان.

با [گنج‌نامه](https://github.com/sysp0/ganjnameh/blob/main/README.fa.md) ساخته شده و فقط برای ایده گرفتنه. برای ساختن مغز خودت لازمش نداری؛ پلاگین رو نصب کن و بگو «مغزم رو راه بنداز».

## از این‌ها شروع کن

| ببین | چی رو نشون می‌ده |
|---|---|
| [فروشگاه سرامیک](Brain/work/projects/shop/shop.md) | **وضعیت امروز**: قیمتی که الان درسته، و قیمت قبلی که رفته توی تاریخچه |
| [قیمت اول](Brain/work/projects/shop/notes/2026-11-05-first-price.md) | یادداشتی که یکی دیگه جاش رو گرفته: پاک نشده، ولی خودش می‌گه دیگه برقرار نیست |
| [مجموعهٔ عید](Brain/work/projects/nowruz/nowruz.md) | لعابی که ترک خورد و بعد درست شد، و تابلویی که باهاش عوض شد |
| [کارها](Brain/work/tasks.md) | کار و ایده جدا از هم، و نتیجهٔ هر کاری که تموم شده |
| [متخصص قیمت‌گذاری سرامیک](Brain/system/experts/ceramic-pricing.md) | متخصصی که سارا با یه جمله ساخت: «یه متخصص قیمت‌گذاری می‌خوام» |
| [ثبت سفارش](Brain/system/skills/order-log/SKILL.md) | کاری که هی تکرار می‌شد و آخرش شد یه مهارت |
| [مینا](Brain/work/people/mina/mina.md) | چیزی که سارا از یه آدم یاد گرفت، با درسش و سؤال دفعهٔ بعد |
| [عکاسی محصول](Brain/work/learning/photography/photography.md) | یه مسیر یادگیری که به هدفش وصله |
| [نقشهٔ فایل‌ها](Brain/map.md) | اسم فایل‌ها انگلیسیه؛ این صفحه می‌گه هر عنوان فارسی کدوم فایله |

## یه هفته توی تلگرام سارا

سارا بیشتر روزها اصلاً این پوشه رو باز نمی‌کنه. با رباتش حرف می‌زنه که اسمش رو گذاشته [گِلی](hermes/SOUL.md):

| کی | سارا می‌نویسه | گِلی جواب می‌ده |
|---|---|---|
| یکشنبه | «نمونهٔ دوم سالم موند، ۱۰۲۰ درجه جواب داد» | «ثبت شد. تابلوی مجموعهٔ عید هم عوض شد: دمای پخت ۱۰۲۰ درجه‌ست، نه ۱۰۵۰.» |
| سه‌شنبه | «قیمت کاسه‌ها چی شد؟» | «۹۰۰ هزار، از ۲۰ نوامبر. کف قیمتت ۶۹۵ هزاره.» |
| پنج‌شنبه | «کارهام چیه؟» | «یکی: پختن ۱۲ کاسهٔ اول، تا ۴ ژانویه.» |
| یکشنبه، ۱۸:۰۰ | | «۱. نوشتم هر پخت کوره حدود ۳۰۰ هزار تومن می‌شه. هنوز درسته؟» |
| | «۱ آره» | «تأیید شد.» |

پیام آخر مال کتابداره: هفته‌ای یه بار، فقط دربارهٔ چیزهایی که شاید دیگه درست نباشن.

## امتحانش کن

پلاگین رو نصب کن، همین پوشه رو بگیر و یه چیزی ازش بپرس:

<div dir="ltr">

```bash
git clone https://github.com/sysp0/ganjnameh-example
cd ganjnameh-example
python3 scripts/brain.py find قیمت کاسه
python3 scripts/brain.py task list
```

</div>

یا پوشه رو توی Claude Code باز کن و بگو «تخفیف عید بدم؟».

کل این پوشه رو یه اسکریپت با همون دستورهای واقعی می‌سازه: [make_example.py](https://github.com/sysp0/ganjnameh/blob/main/scripts/make_example.py).

## مجوز

آزاد و رایگان، با مجوز [MIT](LICENSE).

</div>
""")
put("LICENSE", (ENGINE / "LICENSE").read_text(encoding="utf-8"))

day("2026-12-29")
brain("map")
print(brain("check").strip())
print(f"example brain: {ROOT}")
