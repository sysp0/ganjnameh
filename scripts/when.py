"""Dates the way people say them in Persian: «تا پنج‌شنبه», «۱۳ دی», «دو هفتهٔ دیگه».

No model should count days in its head, and few of them know the Iranian calendar well. They pass the owner's words on and
this file does the counting. Words that can mean two days are refused with both days named, so that nobody guesses.
"""
import datetime
import re

import brain

DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
DAYS = ["دوشنبه", "سه شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]  # Monday first, as Python counts
JALALI = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
GREGORIAN = [("ژانویه", "january"), ("فوریه", "february"), ("مارس", "march"), ("آوریل", "april"), ("مه", "may"), ("ژوئن", "june"),
             ("ژوئیه", "جولای", "july"), ("اوت", "آگوست", "august"), ("سپتامبر", "september"), ("اکتبر", "october"), ("نوامبر", "november"), ("دسامبر", "december")]
LATER = r"(?:دیگه|دیگر|بعد|بعدی|آینده|اینده)"


class TwoDays(ValueError):
    """The words can mean more than one day."""


def from_jalali(year, month, day):
    """The Gregorian date of a day in the Iranian calendar (the 33-year rule, right for 1206 to 1498)."""
    year += 1595
    days = -355668 + 365 * year + year // 33 * 8 + (year % 33 + 3) // 4 + day + ((month - 1) * 31 if month < 7 else (month - 7) * 30 + 186)
    return datetime.date(1, 1, 1) + datetime.timedelta(days=days - 366)


def to_jalali(date):
    year = date.year - 621
    if date < from_jalali(year, 1, 1):
        year -= 1
    passed = (date - from_jalali(year, 1, 1)).days
    return (year, passed // 31 + 1, passed % 31 + 1) if passed < 186 else (year, (passed - 186) // 30 + 7, (passed - 186) % 30 + 1)


def spelled(date):
    """«پنجشنبه 10 دی 1405»: said back to the owner, so that a wrong day is seen at once."""
    year, month, day = to_jalali(date)
    return f"{DAYS[date.weekday()]} {day} {JALALI[month - 1]} {year}"


def in_letters(text):
    """One spelling: folded letters, plain digits, single spaces, and weekdays in one form."""
    text = re.sub(r"\s+", " ", brain.fold(text.replace("\u200c", " ")).translate(DIGITS))
    text = re.sub(r"(?<!\w)(\d|یک|دو|سه|چهار|چار|پنج) ?شنبه", lambda day: {"1": "یک", "2": "دو", "3": "سه ", "4": "چهار", "5": "پنج", "سه": "سه ", "چار": "چهار"}.get(day[1], day[1]) + "شنبه", text)
    return text


ONES = {"یک": 1, "یه": 1, "دو": 2, "سه": 3, "چهار": 4, "چار": 4, "پنج": 5, "شش": 6, "شیش": 6, "هفت": 7, "هشت": 8, "نه": 9}
TEENS = {"ده": 10, "یازده": 11, "دوازده": 12, "سیزده": 13, "چهارده": 14, "پانزده": 15, "پونزده": 15, "شانزده": 16, "شونزده": 16, "هفده": 17, "هجده": 18, "نوزده": 19}
TENS = {"بیست": 20, "سی": 30, "چهل": 40, "پنجاه": 50, "شصت": 60, "هفتاد": 70, "هشتاد": 80, "نود": 90}
fold = lambda words: "|".join(sorted((brain.fold(word) for word in words), key=len, reverse=True))
NUMBER = rf"(?:\d{{1,3}}|(?:{fold(TENS)}) و (?:{fold(ONES)})|{fold({**ONES, **TEENS, **TENS})})"
PAST = r"(?:پیش|قبل|قبلی|گذشته)"
UNIT = r"(?:روز|هفته|ماه|سال)"


def number(word):
    values = {brain.fold(name): value for name, value in {**ONES, **TEENS, **TENS}.items()}
    return int(word) if word.isdigit() else sum(values[part] for part in word.split(" و "))


def find(text, today=None):
    """[(date, the words it came from)] for every day a text names, in order. Raises TwoDays when the words leave it open."""
    now = datetime.date.fromisoformat(today or brain.TODAY)
    said, found = in_letters(text), []

    def take(pattern, make):
        nonlocal said
        whole = rf"(?<!\w)(?:{pattern})(?!\w)"
        for match in re.finditer(whole, said):
            try:
                found.append((match.start(), make(match), match[0].strip()))
            except ValueError as wrong:
                if isinstance(wrong, TwoDays):
                    raise
                continue  # 31 مهر and the like are no day at all
        said = re.sub(whole, lambda match: "·" * len(match[0]), said)

    def month_day(match, table, build, this_year):
        month = next(i for i, names in enumerate(table, 1) if match[2] in [brain.fold(name) for name in ([names] if isinstance(names, str) else names)])
        day = number(match[1])
        if match[3]:
            return build(int(match[3]), month, day)
        if match[4]:
            return build(this_year - 1, month, day)
        date = build(this_year, month, day)
        return date if (now - date).days < 60 else build(this_year + 1, month, day)  # a month long past means the next one

    def span(match):
        way = -1 if re.search(PAST + "$", match[0]) else 1
        parts = re.findall(rf"({NUMBER}) ({UNIT})", match[0])
        date = now
        for count, unit in parts:
            date = {"روز": lambda n: date + datetime.timedelta(days=n), "هفته": lambda n: date + datetime.timedelta(days=7 * n),
                    "ماه": lambda n: months_on(date, n), "سال": lambda n: months_on(date, 12 * n)}[unit](way * number(count))
        return date

    def open_words(match):
        raise TwoDays(f"«{match[0].strip()}» does not name one day; ask the owner which day they mean")

    year_ago = "(?: (پارسال|سال (?:قبل|پیش|گذشته)))?"
    take(r"(1[34]\d\d)[/-](\d{1,2})[/-](\d{1,2})", lambda m: checked_jalali(int(m[1]), int(m[2]), int(m[3])))
    take(r"(20\d\d)[/-](\d{1,2})[/-](\d{1,2})", lambda m: datetime.date(int(m[1]), int(m[2]), int(m[3])))
    take(rf"({NUMBER}) ?(?:ام )?({fold(JALALI)})(?: ?ماه)?(?: (1[34]\d\d))?{year_ago}", lambda m: month_day(m, JALALI, checked_jalali, to_jalali(now)[0]))
    take(rf"({NUMBER}) ?(?:ام )?({fold(name for names in GREGORIAN for name in names)})(?: (20\d\d))?{year_ago}", lambda m: month_day(m, GREGORIAN, datetime.date, now.year))
    # «دو سه روز دیگه», «یه روز دیگه», «اول هفته بعد»: people say them when they have no day in mind
    take(rf"{NUMBER} {NUMBER} {UNIT} (?:{LATER}|{PAST})|(?:یه|یک) روز (?:دیگه|دیگر)|(?:اول|اوایل|وسط|وسطای|اواسط|اخرای|اواخر) (?:این |همین )?(?:هفته|ماه|سال)(?: ?(?:ی )?{LATER})?"
         rf"|(?:اخر) (?:هفته|ماه|سال) ?(?:ی )?{LATER}", open_words)
    take(rf"({fold(DAYS)}) (?:این |ی )?هفته ?(?:ی )?{LATER}", lambda m: week_after(now, m[1]))
    take(rf"هفته ?(?:ی )?{LATER} ({fold(DAYS)})", lambda m: week_after(now, m[1]))
    take(rf"({fold(DAYS)}) ?(?:ی )?(?:{PAST}|ای که گذشت|که گذشت)", lambda m: coming(now, m[1]) - datetime.timedelta(days=7))
    take(rf"({fold(DAYS)}) ?(?:ی )?{LATER}", lambda m: two(m[0], coming(now, m[1]), coming(now, m[1]) + datetime.timedelta(days=7)))
    take(rf"{NUMBER} {UNIT}(?: و {NUMBER} {UNIT})* ?(?:ی )?(?:{LATER}|{PAST})", span)
    take(rf"(?<!این )(?<!همین )(هفته|ماه) ?(?:ی )?({LATER}|{PAST})", lambda m: (
        now + datetime.timedelta(days=7 * (-1 if re.fullmatch(PAST, m[2]) else 1)) if m[1] == "هفته" else months_on(now, -1 if re.fullmatch(PAST, m[2]) else 1)))
    take("اخر (?:این |همین )?هفته", lambda m: two(m[0], coming(now, brain.fold("جمعه")), coming(now, brain.fold("یکشنبه"))))
    take("اخر (?:این |همین )?ماه", lambda m: two(m[0], last_of_jalali(now), now.replace(day=1) + datetime.timedelta(days=31) - datetime.timedelta(days=(now.replace(day=1) + datetime.timedelta(days=31)).day)))
    take("پس ?فردا", lambda m: now + datetime.timedelta(days=2))
    take("فردا(?: شب| صبح| ظهر| عصر)?", lambda m: now + datetime.timedelta(days=1))
    take("پریروز|پریشب", lambda m: now - datetime.timedelta(days=2))
    take("دیروز|دیشب", lambda m: now - datetime.timedelta(days=1))
    take("امروز|امشب", lambda m: now)
    take(fold(DAYS), lambda m: coming(now, m[0]))
    return [(date, words) for _, date, words in sorted(found)]


def checked_jalali(year, month, day):
    date = from_jalali(year, month, day)
    if to_jalali(date) != (year, month, day):
        raise ValueError("no such day")
    return date


def coming(now, name):
    """The next day of that name, today included."""
    day = next(i for i, known in enumerate(DAYS) if brain.fold(known) == name)
    return now + datetime.timedelta(days=(day - now.weekday()) % 7)


def week_after(now, name):
    """The day of that name in the week after this one; a week begins on Saturday."""
    saturday = now + datetime.timedelta(days=7 - (now.weekday() + 2) % 7)
    return saturday + datetime.timedelta(days=(next(i for i, known in enumerate(DAYS) if brain.fold(known) == name) + 2) % 7)


def months_on(now, count):
    """The same day some months on, by the Iranian calendar: whoever says «یک ماه دیگه» counts in it."""
    year, month, day = to_jalali(now)
    year, month = year + (month - 1 + count) // 12, (month - 1 + count) % 12 + 1
    while True:  # 31 Shahrivar and a month is 30 Mehr
        try:
            return checked_jalali(year, month, day)
        except ValueError:
            day -= 1


def last_of_jalali(now):
    year, month, _ = to_jalali(now)
    return from_jalali(year + month // 12, month % 12 + 1, 1) - datetime.timedelta(days=1)


def two(words, first, second):
    raise TwoDays(f"«{words.strip()}» can be {first.isoformat()} ({spelled(first)}) or {second.isoformat()} ({spelled(second)}); ask the owner which one")


def one(text, today=None):
    """The one day a text names, as YYYY-MM-DD; fails with what to do when there is none, or more than one."""
    try:
        found = {date.isoformat(): words for date, words in find(text, today)}
    except TwoDays as open_question:
        brain.fail(str(open_question))
    if len(found) != 1:
        brain.fail(f"«{text}» names {len(found) or 'no'} day(s). Give the owner's words for one day, like «پنج شنبه», «13 دی» or «دو هفته دیگه», or YYYY-MM-DD")
    day = next(iter(found))
    if day < (today or brain.TODAY):
        brain.fail(f"«{text}» is {day}, which has passed. Ask the owner which day they mean")
    return day


def cmd_when(args):
    text = " ".join(args.words)
    try:
        found = find(text)
    except TwoDays as open_question:
        print(open_question)
        return
    print("\n".join(f"{date.isoformat()}  {spelled(date)}  ·  «{words}»" for date, words in found) or f"no day in «{text}»")
