"""More stories from the Talmud in its own Aramaic: the fall of Jerusalem and tales of the
sages (the Aramaic shelf's B2+ floor, 2026-12-03).

Aramaic is never written by a model (design.md §12, 2026-10-25), so every Aramaic word a
row's line names has to be in that row, in the segment it is said to be in. These read
the sets' lines against every segment they cover, saved from Sefaria by
`scripts/file_talmud_tales.py --fixture` into `fixtures/sefaria/talmud-tales.json`.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType

from targum import catalogue
from targum.annotate import aramaic
from targum.ingest.fetch import sefaria

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "file_talmud_tales.py"
SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "talmud-tales.json"
EARLIER = Path(__file__).parent / "fixtures" / "sefaria"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("file_talmud_tales", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


tales = _load()
SEGMENTS: dict[str, dict[str, str]] = json.loads(SAVED.read_text(encoding="utf-8"))
_SEGMENT = re.compile(r"^(?P<tractate>.+?) (?P<page>\d+)(?P<side>[ab]):(?P<line>\d+)$")


def _place(ref: str) -> tuple[str, int, str, int]:
    match = _SEGMENT.match(ref)
    assert match is not None, ref
    return (match["tractate"], int(match["page"]), match["side"], int(match["line"]))


def segments_of(passage: object) -> list[str]:
    """Every saved segment a range covers, across an amud's end (`Gittin 56a:18-56b:2`)."""
    ref = passage.ref  # type: ignore[attr-defined]
    tractate = sefaria.tractate_of(ref)
    first, _, last = ref.removeprefix(f"{tractate} ").partition("-")
    amud, line = first.split(":")
    end_amud, end_line = last.split(":") if ":" in last else (amud, last or line)
    start = _place(f"{tractate} {amud}:{line}")
    end = _place(f"{tractate} {end_amud}:{end_line}")
    return sorted((r for r in SEGMENTS if start <= _place(r) <= end), key=_place)


def words(text: str) -> set[str]:
    """A segment's words keyed as the hand table files a spelling, with every one-letter
    prefix taken off as well."""
    out: set[str] = set()
    for word in re.split(r"[\s־]+", text):
        folded = aramaic.key(word)
        while folded:
            out.add(folded)
            if len(folded) < 3 or folded[0] not in "ודבלמכה":
                break
            folded = folded[1:]
    return out


def quoted(line: str) -> set[str]:
    return {
        aramaic.key(word)
        for word in re.findall(r"[֐-׿]+", line)
        if not word.startswith("־") and len(aramaic.key(word)) >= 2
    }


def test_two_sets_the_fall_of_jerusalem_first() -> None:
    assert [g.id for g in tales.GROUPS] == ["talmud-churban", "talmud-sages"]
    assert [p.ref for p in tales.PASSAGES] == [
        "Gittin 56a:8-10", "Gittin 56a:11-14", "Gittin 56a:15-17",
        "Gittin 56a:18-56b:2", "Gittin 56b:3-6",
        "Shabbat 33b:5-7", "Shabbat 33b:8-10",
        "Taanit 23a:18-23b:2", "Taanit 23b:3-7",
        "Taanit 24b:14-25a:4", "Taanit 25a:5-7",
        "Berakhot 5b:10-16", "Ketubot 104a:2-5",
    ]  # fmt: skip
    for group in tales.GROUPS:
        found = tales.collection(group)
        assert found["members"] == [p.id for p in group.passages]
        assert found["door"] == "targum" and found["ordered"] and found["swipe"]
    assert len({p.id for p in tales.PASSAGES}) == 13


def test_the_fall_of_jerusalem_goes_on_where_kamtza_leaves_off() -> None:
    """`file_talmud_stories.py` ends on Gittin 56a:2-5; nothing here repeats a segment of
    that set or of the baraitot."""
    earlier: set[str] = set()
    for name in ("talmud-stories.json", "talmud-baraita.json"):
        earlier |= set(json.loads((EARLIER / name).read_text(encoding="utf-8")))
    for passage in tales.PASSAGES:
        assert not set(segments_of(passage)) & earlier, passage.ref
    assert tales.PASSAGES[0].ref == "Gittin 56a:8-10"


def test_every_passage_is_saved_whole_on_both_sides() -> None:
    """A segment broken across an amud comes back under its first number, so a range over
    the page's end has one segment fewer than its numbers say."""
    expected = {
        "Gittin 56a:8-10": 3, "Gittin 56a:11-14": 4, "Gittin 56a:15-17": 3,
        "Gittin 56a:18-56b:2": 2, "Gittin 56b:3-6": 4,
        "Shabbat 33b:5-7": 3, "Shabbat 33b:8-10": 3,
        "Taanit 23a:18-23b:2": 2, "Taanit 23b:3-7": 5,
        "Taanit 24b:14-25a:4": 4, "Taanit 25a:5-7": 3,
        "Berakhot 5b:10-16": 7, "Ketubot 104a:2-5": 4,
    }  # fmt: skip
    for passage in tales.PASSAGES:
        found = segments_of(passage)
        assert len(found) == expected[passage.ref], passage.ref
        for ref in found:
            assert SEGMENTS[ref]["arc"] and SEGMENTS[ref]["en"], ref


def test_every_passage_is_long_enough_to_place() -> None:
    """Under `levelmap.NATIVE_MIN_WORDS` a Talmud passage is too short to be given a
    level at all; each of these is over it."""
    from targum.levelmap import NATIVE_MIN_WORDS

    for passage in tales.PASSAGES:
        count = sum(len(SEGMENTS[ref]["arc"].split()) for ref in segments_of(passage))
        assert count > NATIVE_MIN_WORDS, (passage.ref, count)


def test_each_row_reads_the_aramaic_beside_steinsaltz_s_english() -> None:
    for passage in tales.PASSAGES:
        entry = catalogue._entry(tales.row(passage))
        assert entry.source == f"sefaria:arc:{passage.ref}" and entry.language == "arc"
        assert [t.source for t in entry.translations] == [f"sefaria:en:{passage.ref}"]
        assert sefaria.version_for("en", passage.ref) == tales.STEINSALTZ
        assert sefaria.version_for("arc", passage.ref) == sefaria.TALMUD.hebrew
        assert entry.licence in sefaria.COMMONS
        assert not entry.model


def test_each_line_names_two_to_five_words_each_in_its_segment() -> None:
    for passage in tales.PASSAGES:
        assert 2 <= len(passage.words) <= 5, passage.id
        for ref, word in passage.words:
            assert ref in segments_of(passage), f"{ref} is not in {passage.ref}"
            assert aramaic.key(word) in words(SEGMENTS[ref]["arc"]), (ref, word)
            assert word in re.split(r"[\s־.,:;?!]+", SEGMENTS[ref]["arc"]), (ref, word)


def test_a_line_quotes_only_its_passage_and_the_hebrew_it_names() -> None:
    for passage in tales.PASSAGES:
        found = set().union(*(words(SEGMENTS[ref]["arc"]) for ref in segments_of(passage)))
        named = {aramaic.key(word) for word in passage.hebrew}
        for line in (passage.blurb, passage.russian):
            for word in quoted(line):
                assert word in found or word in named, f"{passage.id} quotes {word}"
        listed = {aramaic.key(word) for _ref, word in passage.words}
        assert quoted(passage.blurb) - named == listed, passage.id


def test_each_russian_line_quotes_the_words_its_english_line_does() -> None:
    for passage in tales.PASSAGES:
        assert re.search(r"[а-яё]", passage.russian), passage.id
        assert quoted(passage.russian) == quoted(passage.blurb), passage.id


def test_each_row_and_the_sets_are_named_in_russian() -> None:
    for passage in tales.PASSAGES:
        entry = catalogue._entry(tales.row(passage))
        assert entry.name_in("ru") == passage.russian_name
        assert entry.blurb_in("ru") == passage.russian
    for group in tales.GROUPS:
        found = catalogue._collection(tales.collection(group))
        assert found.name_in("ru") == group.russian


def test_the_sets_own_lines_quote_no_aramaic_and_nothing_shouts() -> None:
    for group in tales.GROUPS:
        assert not re.search(r"[֐-׿]", group.blurb + group.english + group.blurb_ru)
        assert "!" not in group.blurb + group.blurb_ru
    for passage in tales.PASSAGES:
        assert "!" not in passage.blurb + passage.russian, passage.id


TRACTATES = {
    "Gittin": "גיטין",
    "Shabbat": "שבת",
    "Taanit": "תענית",
    "Berakhot": "ברכות",
    "Ketubot": "כתובות",
}


def _number(n: int) -> str:
    """A daf as a printed Gemara numbers it, past a hundred too: 104 is קד."""
    hundreds, rest = divmod(n, 100)
    if rest in (15, 16):
        tail = {15: "טו", 16: "טז"}[rest]
    else:
        tens, ones = divmod(rest, 10)
        tail = "יכלמנסעפצ"[tens - 1 : tens] * (tens > 0) + "אבגדהוזחט"[ones - 1 : ones] * (ones > 0)
    return "קרשת"[hundreds - 1 : hundreds] * (hundreds > 0) + tail


def _daf(amud: str) -> str:
    """`23b` -> `כג:`, as a printed Gemara cites a page."""
    return _number(int(amud[:-1])) + {"a": ".", "b": ":"}[amud[-1]]


def test_each_row_is_named_for_its_story_and_cites_its_pages() -> None:
    """David, 2026-12-02: the story's name, with the passage in parentheses."""
    for passage in tales.PASSAGES:
        name, cited = re.fullmatch(r"(.+) \((.+)\)", passage.title).groups()  # type: ignore[union-attr]
        assert name == tales.STORIES[passage.story][1], passage.id
        assert re.fullmatch(r"[א-ת ]+", name), name
        tractate = sefaria.tractate_of(passage.ref)
        first, _, last = passage.ref.removeprefix(f"{tractate} ").partition("-")
        start = first.split(":")[0]
        end = last.split(":")[0] if ":" in last else start
        pages = _daf(start) if start == end else f"{_daf(start)} – {_daf(end)}"
        assert cited == f"{TRACTATES[tractate]} {pages}", passage.id
        assert passage.english == f"{passage.story} ({passage.span})"
        assert passage.russian_name == f"{tales.STORIES[passage.story][0]} ({passage.span})"
