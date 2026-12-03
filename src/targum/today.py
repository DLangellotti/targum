"""What home's Today strip offers, per language (targum-internal#777, step 3).

The strip stands over Continue and names what a daily learner reads today. Hebrew: this
week's portion, Nach Yomi, Mishnah Yomit and the day's Tehillim. Aramaic: the Daf Yomi
and this week's Onkelos, the portion opened Aramaic-first (`?lead=arc`, design.md §12,
"From the Aramaic side, Onkelos is the text"). A language with no cycle has no strip.

Everything is read off what is built and what is cached, never off the network, so
nothing here runs while a reader waits on a fetch: a cycle whose calendar this box has
not cached still offers its page (`/nach-yomi` is today, forever), and a portion that is
not built opens `/parasha`. The day is handed in, so a test can fix it.

Nothing here is a string a reader sees: the client names each item by its `id`, in the
reader's language, and only the citations (Hebcal's, the portion's name) come from here.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

log = logging.getLogger(__name__)

#: The languages with a strip, and its items in order.
STRIPS: dict[str, tuple[str, ...]] = {
    "he": ("parasha", "nach-yomi", "mishna-yomi", "tehillim"),
    "arc": ("daf-yomi", "onkelos"),
}

#: Today's daf, on the Bavli's own page (`/daf/yomi`, talmud/shas.py's count).
DAF_YOMI_PAGE = "/daf/yomi"

#: The Daf Yomi's tractates in Hebrew, as the strip writes them. The count itself is
#: `talmud.shas.daf_yomi`'s, the one copy.
TRACTATES_HE = {
    "Berakhot": "ברכות",
    "Shabbat": "שבת",
    "Eruvin": "עירובין",
    "Pesachim": "פסחים",
    "Shekalim": "שקלים",
    "Yoma": "יומא",
    "Sukkah": "סוכה",
    "Beitzah": "ביצה",
    "Rosh Hashanah": "ראש השנה",
    "Taanit": "תענית",
    "Megillah": "מגילה",
    "Moed Katan": "מועד קטן",
    "Chagigah": "חגיגה",
    "Yevamot": "יבמות",
    "Ketubot": "כתובות",
    "Nedarim": "נדרים",
    "Nazir": "נזיר",
    "Sotah": "סוטה",
    "Gittin": "גיטין",
    "Kiddushin": "קידושין",
    "Bava Kamma": "בבא קמא",
    "Bava Metzia": "בבא מציעא",
    "Bava Batra": "בבא בתרא",
    "Sanhedrin": "סנהדרין",
    "Makkot": "מכות",
    "Shevuot": "שבועות",
    "Avodah Zarah": "עבודה זרה",
    "Horayot": "הוריות",
    "Zevachim": "זבחים",
    "Menachot": "מנחות",
    "Chullin": "חולין",
    "Bekhorot": "בכורות",
    "Arakhin": "ערכין",
    "Temurah": "תמורה",
    "Keritot": "כריתות",
    "Meilah": "מעילה",
    "Kinnim": "קינים",
    "Tamid": "תמיד",
    "Middot": "מדות",
    "Niddah": "נדה",
}


def _portion(day: date, schedule: str) -> Any:
    from .parasha import build as corpus
    from .parasha.calendar import Schedule

    which = Schedule.israel if schedule == "israel" else Schedule.diaspora
    moment = datetime(day.year, day.month, day.day, 12)
    index = corpus.load()
    if not index.portions:
        return None, set()
    return corpus.current(which, moment, index=index), corpus.readable(index)


def portion_item(day: date, schedule: str, *, onkelos: bool = False) -> dict[str, Any]:
    """This week's portion, or this week's Onkelos, which is the same reader led by it."""
    from .parasha import build as corpus

    out: dict[str, Any] = {
        "id": "onkelos" if onkelos else "parasha",
        "hebrew": "תרגום אונקלוס" if onkelos else "פרשת השבוע",
        "said": "",
        "saidHebrew": "",
        "href": "/parasha",
    }
    try:
        portion, readable = _portion(day, schedule)
    except Exception as error:  # pragma: no cover - a box with no corpus
        log.warning("today: no portion: %s", error)
        portion, readable = None, set()
    if portion is None:
        return out
    out["said"] = portion.name
    out["saidHebrew"] = portion.hebrew
    out["slug"] = portion.slug
    if portion.folder in readable:
        href = corpus.reader_href(portion, "sec-0001.html")
        out["href"] = href + ("?lead=arc" if onkelos else "")
    else:
        out["href"] = f"/parasha/{portion.slug}"
    return out


def cycle_item(slug: str, day: date) -> dict[str, Any]:
    """One learning cycle's day: its citation, and the day's reader where it is built."""
    from .daily import build as corpus
    from .daily.calendar import for_day, hebrew_citation
    from .daily.cycles import BY_SLUG

    cycle = BY_SLUG[slug]
    out: dict[str, Any] = {
        "id": slug,
        "hebrew": cycle.hebrew,
        "said": "",
        "saidHebrew": "",
        "href": f"/{slug}",
    }
    try:
        found = for_day(cycle, day, allow_fetch=False)
    except Exception as error:  # pragma: no cover - a calendar cache that will not read
        log.warning("today: no %s for %s: %s", slug, day, error)
        found = None
    if found is None:
        return out
    out["said"] = found.title
    out["saidHebrew"] = hebrew_citation(found.hebrew) if found.hebrew else ""
    if corpus.readable(slug, found.day):
        out["href"] = f"/{slug}/read/{found.slug}/reader/{corpus.opens_at(slug, found.day)}"
    return out


def daf_item(day: date) -> dict[str, Any]:
    """Today's daf, worked out by `talmud.shas`, opening on the Bavli's own page."""
    from .ingest.fetch.sefaria import hebrew_numeral
    from .talmud.shas import daf_yomi

    tractate, daf = daf_yomi(day)
    return {
        "id": "daf-yomi",
        "hebrew": "דף יומי",
        "said": f"{tractate} {daf}",
        "saidHebrew": f"{TRACTATES_HE.get(tractate, tractate)} {hebrew_numeral(daf)}",
        "tractate": tractate,
        "daf": daf,
        "href": DAF_YOMI_PAGE,
    }


def strip(language: str, day: date, *, schedule: str = "diaspora") -> list[dict[str, Any]]:
    """The strip for one language on one day, in order; [] for a language with none."""
    code = (language or "").split("-")[0].lower()
    out: list[dict[str, Any]] = []
    for one in STRIPS.get(code, ()):
        if one == "parasha":
            out.append(portion_item(day, schedule))
        elif one == "onkelos":
            out.append(portion_item(day, schedule, onkelos=True))
        elif one == "daf-yomi":
            out.append(daf_item(day))
        else:
            out.append(cycle_item(one, day))
    return out
