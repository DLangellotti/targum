"""The Daf Yomi, by arithmetic (targum-internal#777, step 3).

Home's Today strip names today's daf on the Aramaic side. It is worked out here rather
than asked of Hebcal: a cycle is 2,711 days, the fifteenth began on 2020-01-05 at
Berakhot 2, and every cycle since the eighth reads Shekalim as the Vilna's twenty-two
dafim, so the count reaches back to 1975-06-24 unchanged.

**One copy, to be shared.** The talmud-corpus branch (the whole Bavli as a daf reader,
targum-internal#775) carries the same table and the same function in
`targum/talmud/shas.py`, written the same day. Whichever lands second should import from
the other rather than keep two: the numbers here are that branch's, line for line, and
`tests/test_today.py` pins the same dates its `tests/test_talmud_shas.py` does.

The cycle reads Kinnim, Tamid and Middot after Meilah, numbered on from it (Kinnim
23–25, Tamid 26–33, Middot 34–37), as the printed volume binds them.
"""

from __future__ import annotations

from datetime import date

#: The cycle's tractates in its order, each with the first and last daf it reads, and
#: its name in Hebrew as the strip writes it.
DAF_YOMI: tuple[tuple[str, int, int, str], ...] = (
    ("Berakhot", 2, 64, "ברכות"),
    ("Shabbat", 2, 157, "שבת"),
    ("Eruvin", 2, 105, "עירובין"),
    ("Pesachim", 2, 121, "פסחים"),
    ("Shekalim", 2, 22, "שקלים"),
    ("Yoma", 2, 88, "יומא"),
    ("Sukkah", 2, 56, "סוכה"),
    ("Beitzah", 2, 40, "ביצה"),
    ("Rosh Hashanah", 2, 35, "ראש השנה"),
    ("Taanit", 2, 31, "תענית"),
    ("Megillah", 2, 32, "מגילה"),
    ("Moed Katan", 2, 29, "מועד קטן"),
    ("Chagigah", 2, 27, "חגיגה"),
    ("Yevamot", 2, 122, "יבמות"),
    ("Ketubot", 2, 112, "כתובות"),
    ("Nedarim", 2, 91, "נדרים"),
    ("Nazir", 2, 66, "נזיר"),
    ("Sotah", 2, 49, "סוטה"),
    ("Gittin", 2, 90, "גיטין"),
    ("Kiddushin", 2, 82, "קידושין"),
    ("Bava Kamma", 2, 119, "בבא קמא"),
    ("Bava Metzia", 2, 119, "בבא מציעא"),
    ("Bava Batra", 2, 176, "בבא בתרא"),
    ("Sanhedrin", 2, 113, "סנהדרין"),
    ("Makkot", 2, 24, "מכות"),
    ("Shevuot", 2, 49, "שבועות"),
    ("Avodah Zarah", 2, 76, "עבודה זרה"),
    ("Horayot", 2, 14, "הוריות"),
    ("Zevachim", 2, 120, "זבחים"),
    ("Menachot", 2, 110, "מנחות"),
    ("Chullin", 2, 142, "חולין"),
    ("Bekhorot", 2, 61, "בכורות"),
    ("Arakhin", 2, 34, "ערכין"),
    ("Temurah", 2, 34, "תמורה"),
    ("Keritot", 2, 28, "כריתות"),
    ("Meilah", 2, 22, "מעילה"),
    ("Kinnim", 23, 25, "קינים"),
    ("Tamid", 26, 33, "תמיד"),
    ("Middot", 34, 37, "מדות"),
    ("Niddah", 2, 73, "נדה"),
)

#: The first day of the fifteenth cycle, and every cycle's length in days.
CYCLE_START = date(2020, 1, 5)
CYCLE_DAYS = sum(last - first + 1 for _, first, last, _ in DAF_YOMI)
#: Since the eighth cycle (1975-06-24) every cycle is this one's length.
EARLIEST = date(1975, 6, 24)

HEBREW = {name: hebrew for name, _, _, hebrew in DAF_YOMI}


def daf_yomi(day: date) -> tuple[str, int]:
    """The tractate and daf the Daf Yomi reads on `day`."""
    if day < EARLIEST:
        raise ValueError("the Daf Yomi's count is the Vilna's from 1975-06-24 on")
    left = (day - CYCLE_START).days % CYCLE_DAYS
    for tractate, first, last, _ in DAF_YOMI:
        span = last - first + 1
        if left < span:
            return tractate, first + left
        left -= span
    raise AssertionError("a day past the end of the cycle")  # pragma: no cover
