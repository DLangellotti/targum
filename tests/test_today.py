"""Home's Today strip and Your path, per language (targum-internal#777, steps 3–5).

The strip is read off what is built and cached, on a day handed in, so each test fixes
the day and says what the calendar and the shelf hold. Hebrew is the portion and three
daily cycles; Aramaic is the Daf Yomi, worked out here, and the week's Onkelos; a language
with no cycle has no strip.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import pytest

from targum import path as path_module
from targum import today
from targum.daily import daf_yomi


@dataclass
class Portion:
    slug: str
    name: str
    hebrew: str
    folder: str


VAYESHEV = Portion("vayeshev", "Vayeshev", "וַיֵּשֶׁב", "vayeshev")


@dataclass
class Day:
    day: date
    title: str
    hebrew: str

    @property
    def slug(self) -> str:
        return self.day.isoformat()


CALENDAR = {
    "nach-yomi": ("Ezekiel 29", "יחזקאל כט"),
    "mishna-yomi": ("Negaim 4:11-5:1", "נגעים 4:11-5:1"),
    "tehillim": ("Psalms 106-107", "תהלים קו-קז"),
}


@pytest.fixture
def shelf(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """This week is Vayeshev and its reader is built; of the cycles, only Tehillim's day
    has a reader on this box."""
    held: dict[str, Any] = {"portion": VAYESHEV, "built": {"vayeshev"}, "days": {"tehillim"}}

    def portion(day: date, schedule: str) -> tuple[Any, set[str]]:
        held["asked"] = (day, schedule)
        return held["portion"], held["built"]

    def for_day(cycle: Any, when: date, *, allow_fetch: bool = True) -> Day | None:
        assert allow_fetch is False, "nothing here may go to the network"
        said = CALENDAR.get(cycle.slug)
        return Day(when, *said) if said else None

    from targum.daily import build as daily_build
    from targum.daily import calendar as daily_calendar

    monkeypatch.setattr(today, "_portion", portion)
    monkeypatch.setattr(daily_calendar, "for_day", for_day)
    monkeypatch.setattr(daily_build, "readable", lambda cycle, day: cycle in held["days"])
    monkeypatch.setattr(daily_build, "opens_at", lambda cycle, day: "sec-0001.html")
    return held


def test_hebrew_s_strip_is_the_portion_then_three_cycles(shelf: dict[str, Any]) -> None:
    items = today.strip("he", date(2026, 12, 2))
    assert [one["id"] for one in items] == ["parasha", "nach-yomi", "mishna-yomi", "tehillim"]
    portion, nach, mishnah, psalms = items
    assert portion["said"] == "Vayeshev" and portion["saidHebrew"] == "וַיֵּשֶׁב"
    assert portion["href"] == "/parasha/read/vayeshev/reader/sec-0001.html"
    assert nach["said"] == "Ezekiel 29"
    # A day not built here opens the cycle's page, which is today forever.
    assert nach["href"] == "/nach-yomi"
    assert mishnah["saidHebrew"] == "נגעים ד׳, י״א–ה׳, א׳", "the Mishnah's numbers in letters"
    assert psalms["href"] == "/tehillim/read/2026-12-02/reader/sec-0001.html"


def test_the_portion_not_built_opens_its_page(shelf: dict[str, Any]) -> None:
    shelf["built"] = set()
    assert today.strip("he", date(2026, 12, 2))[0]["href"] == "/parasha/vayeshev"
    shelf["portion"] = None
    assert today.strip("he", date(2026, 12, 2))[0]["href"] == "/parasha"


def test_aramaic_s_strip_is_the_daf_and_the_week_s_onkelos(shelf: dict[str, Any]) -> None:
    items = today.strip("arc", date(2026, 12, 2))
    assert [one["id"] for one in items] == ["daf-yomi", "onkelos"]
    daf, onkelos = items
    assert (daf["tractate"], daf["daf"]) == ("Arakhin", 15)
    assert daf["said"] == "Arakhin 15" and daf["saidHebrew"] == "ערכין ט״ו"
    # The shelf has Berakhot 2a alone until the whole Bavli lands (talmud-corpus).
    assert daf["later"] is True and daf["href"] == today.TALMUD_DOOR
    # Onkelos is the portion's reader opened Aramaic first (design.md §12, 2026-12-01).
    assert onkelos["href"] == "/parasha/read/vayeshev/reader/sec-0001.html?lead=arc"
    assert onkelos["said"] == "Vayeshev"


@pytest.mark.parametrize("language", ["fr", "ru", "it", "yi", ""])
def test_a_language_with_no_cycle_has_no_strip(shelf: dict[str, Any], language: str) -> None:
    assert today.strip(language, date(2026, 12, 2)) == []


def test_the_schedule_is_handed_to_the_portion(shelf: dict[str, Any]) -> None:
    today.strip("he", date(2026, 12, 2), schedule="israel")
    assert shelf["asked"] == (date(2026, 12, 2), "israel")


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2020, 1, 5), ("Berakhot", 2)),
        (date(2020, 3, 7), ("Berakhot", 64)),
        (date(2020, 3, 8), ("Shabbat", 2)),
        (date(2026, 12, 2), ("Arakhin", 15)),
        (date(2027, 6, 7), ("Niddah", 73)),
        # The sixteenth cycle begins the next day, at Berakhot 2 again.
        (date(2027, 6, 8), ("Berakhot", 2)),
    ],
)
def test_the_daf_yomi_is_counted_from_the_fifteenth_cycle(
    day: date, expected: tuple[str, int]
) -> None:
    assert daf_yomi.daf_yomi(day) == expected
    assert daf_yomi.CYCLE_DAYS == 2711


def test_berakhot_2_is_the_one_day_the_shelf_has_the_daf(shelf: dict[str, Any]) -> None:
    item = today.daf_item(date(2027, 6, 8))
    assert item["said"] == "Berakhot 2" and item["later"] is False


# -- Your path's ladders ------------------------------------------------------------------


def test_only_hebrew_and_aramaic_have_a_path() -> None:
    assert path_module.has_path("he") and path_module.has_path("arc")
    for language in ("fr", "ru", "it", "yi"):
        assert not path_module.has_path(language)
        assert path_module.ladders(language) == []


def test_the_ladders_are_the_sets_measured_easiest_first() -> None:
    biblical, modern = path_module.LADDERS["he"]
    assert biblical.sets[:4] == (
        "bible-exodus-david",
        "bible-genesis",
        "bible-joseph",
        "bible-ruth-jonah",
    )
    assert biblical.sets[4:] == ("torah", "neviim", "ketuvim")
    assert modern.sets == ("scenes",) and modern.levels[0] == "A1"
    (aramaic,) = path_module.LADDERS["arc"]
    assert aramaic.sets[0] == "onkelos-starter" and aramaic.sets[-1] == "daf-berakhot"
    assert aramaic.sets.index("aramaic-prayers") < aramaic.sets.index("talmud-stories")


def test_a_ladder_names_only_what_is_on_the_shelf() -> None:
    """The fixture catalogue holds the scenes and none of the Biblical path's sets: there
    is no Biblical path to draw, and the Modern one is the scenes then the levels."""
    paths = {one["id"]: one for one in path_module.ladders("he")}
    assert "biblical" not in paths
    modern = [step["id"] for step in paths["modern"]["steps"]]
    assert modern[0] == "scenes" and modern[1:] == [
        "level-A1",
        "level-A2",
        "level-B1",
        "level-B2",
        "level-C1",
    ]
    scenes = paths["modern"]["steps"][0]
    assert scenes["members"][0]["id"] == "scene-01-nice-to-meet-you", "in reading order"


# -- a text on every shelf it teaches ------------------------------------------------------


def test_the_gemara_teaches_hebrew_and_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    from targum import catalogue

    daf = next(entry for entry in catalogue.CATALOGUE if entry.language == "arc")
    assert daf.mix == {} and "he" not in daf.languages
    gemara = catalogue.Collection(
        id="daf-berakhot", title="ברכות", english="Berakhot", members=(daf.id,)
    )
    monkeypatch.setattr(catalogue, "COLLECTIONS", [*catalogue.COLLECTIONS, gemara])
    assert daf.mix == {"he": "gemara"}
    assert daf.languages == ["arc", "he"]
    assert daf.state()["mix"] == {"he": "gemara"}
