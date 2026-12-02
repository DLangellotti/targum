"""Four more stories from the Talmud, the ones it quotes in the Hebrew of the Mishnah
(targum-internal#771).

Each segment is Hebrew or Aramaic whole, as `sefaria.HEBREW_IN_TALMUD` marks it, and its
words go to the list of its language. Nothing in either language is written by a model
(design.md §12, 2026-10-25): every word a row's line names has to be in that row, in the
segment it is said to be in. These read the set's lines against every segment it covers,
saved from Sefaria by `scripts/file_talmud_baraita.py --fixture` into
`fixtures/sefaria/talmud-baraita.json`.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from targum import catalogue
from targum.annotate import aramaic
from targum.ingest.fetch import sefaria

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "file_talmud_baraita.py"
SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "talmud-baraita.json"
SHABBAT = Path(__file__).parent / "fixtures" / "sefaria" / "shabbat-31a.json"
KETUBOT = Path(__file__).parent / "fixtures" / "sefaria" / "ketubot-62b-63a.json"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("file_talmud_baraita", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


baraita = _load()
SEGMENTS: dict[str, dict[str, str]] = json.loads(SAVED.read_text(encoding="utf-8"))
_SEGMENT = re.compile(r"^(?P<tractate>.+?) (?P<page>\d+)(?P<side>[ab]):(?P<line>\d+)$")


def _place(ref: str) -> tuple[str, int, str, int]:
    match = _SEGMENT.match(ref)
    assert match is not None, ref
    return (match["tractate"], int(match["page"]), match["side"], int(match["line"]))


def segments_of(passage: object) -> list[str]:
    """Every saved segment a range covers, across an amud's end (`Gittin 55b:16-56a:1`)."""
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


#: The segments read as Hebrew. Everything else the set covers is Aramaic.
HEBREW = {
    *(f"Taanit 23a:{n}" for n in range(4, 11)),
    *(f"Avodah Zarah 17a:{n}" for n in (12, 13, 14, 16)),
    *(f"Shabbat 31a:{n}" for n in (7, 8, 9)),
    "Bava Metzia 59a:12",
    *(f"Bava Metzia 59b:{n}" for n in (2, 3, 4, 6, 7, 8, 9)),
}

#: Marked Hebrew in a passage of the first set, `file_talmud_stories.py`: Rabbi
#: Yochanan's saying in Kamtza and Bar Kamtza.
HEBREW_ELSEWHERE = {"Gittin 56a:5"}


def test_thirteen_passages_honi_first_akhnai_last() -> None:
    assert [p.ref for p in baraita.PASSAGES] == [
        "Taanit 23a:4-5", "Taanit 23a:6-8", "Taanit 23a:9-10",
        "Avodah Zarah 17a:12-14", "Avodah Zarah 17a:15-16",
        "Shabbat 31a:5", "Shabbat 31a:6", "Shabbat 31a:7-9",
        "Bava Metzia 59a:12-59b:3", "Bava Metzia 59b:4-5", "Bava Metzia 59b:6-7",
        "Bava Metzia 59b:8-9", "Bava Metzia 59b:10-11",
    ]  # fmt: skip
    group = baraita.collection()
    assert group["members"] == [p.id for p in baraita.PASSAGES]
    assert group["door"] == "targum" and group["ordered"] and group["swipe"]
    assert group["id"] == "talmud-baraita"


def test_every_passage_is_saved_whole_on_both_sides() -> None:
    covered = [ref for passage in baraita.PASSAGES for ref in segments_of(passage)]
    assert len(covered) == len(set(covered)) == 29
    for ref in covered:
        assert SEGMENTS[ref]["arc"] and SEGMENTS[ref]["en"], ref


def test_the_hebrew_segments_are_the_ones_the_table_marks() -> None:
    marked = {f"{amud}:{n}" for amud, numbers in sefaria.HEBREW_IN_TALMUD.items() for n in numbers}
    assert marked == HEBREW | HEBREW_ELSEWHERE
    covered = {ref for passage in baraita.PASSAGES for ref in segments_of(passage)}
    assert HEBREW <= covered, "the table marks nothing outside the set"


def test_a_segment_with_an_aramaic_sentence_in_it_stays_aramaic() -> None:
    """Hillel's answer, Elijah's, and the Gemara's question after Elazar's death."""
    for ref, sentence in (
        ("Shabbat 31a:6", "דַּעֲלָךְ סְנֵי לְחַבְרָךְ לָא תַּעֲבֵיד"),
        ("Bava Metzia 59b:5", "קָא חָיֵיךְ"),
        ("Avodah Zarah 17a:15", "הֲוָה וּמִית"),
    ):
        assert ref not in HEBREW
        assert sentence in SEGMENTS[ref]["arc"], ref


def test_honi_s_rain_is_hebrew_from_end_to_end() -> None:
    for passage in baraita.PASSAGES[:3]:
        assert set(segments_of(passage)) <= HEBREW, passage.ref


def test_the_aramaic_is_marked_per_segment_as_it_is_read() -> None:
    found: dict[str, Any] = json.loads(SHABBAT.read_text(encoding="utf-8"))["arc"]
    document = sefaria.document_from_payload(
        {"edition": found["versions"][0], "body": found}, "Shabbat 31a:5-9", "arc"
    )
    said = [(b.ref, b.language) for b in document.blocks if b.ref]
    assert said == [
        ("Shabbat 31a:5", None),
        ("Shabbat 31a:6", None),
        ("Shabbat 31a:7", "he"),
        ("Shabbat 31a:8", "he"),
        ("Shabbat 31a:9", "he"),
    ]


def test_an_amud_the_table_does_not_name_is_aramaic_throughout() -> None:
    found: dict[str, Any] = json.loads(KETUBOT.read_text(encoding="utf-8"))["arc"]
    document = sefaria.document_from_payload(
        {"edition": found["versions"][0], "body": found}, "Ketubot 62b:15-63a:1", "arc"
    )
    assert all(b.language is None for b in document.blocks)


def test_the_english_is_never_marked() -> None:
    found: dict[str, Any] = json.loads(KETUBOT.read_text(encoding="utf-8"))["en"]
    document = sefaria.document_from_payload(
        {"edition": found["versions"][0], "body": found}, "Ketubot 62b:15-63a:1", "en"
    )
    assert all(b.language is None for b in document.blocks)


def test_each_row_reads_the_edition_beside_steinsaltz_s_english() -> None:
    for passage in baraita.PASSAGES:
        entry = catalogue._entry(baraita.row(passage))
        assert entry.source == f"sefaria:arc:{passage.ref}" and entry.language == "arc"
        assert [t.source for t in entry.translations] == [f"sefaria:en:{passage.ref}"]
        assert sefaria.version_for("en", passage.ref) == baraita.STEINSALTZ
        assert sefaria.version_for("arc", passage.ref) == sefaria.TALMUD.hebrew
        assert entry.licence in sefaria.COMMONS
        assert not entry.model


def test_each_word_a_line_names_is_in_its_segment() -> None:
    for passage in baraita.PASSAGES:
        assert passage.words, passage.id
        for ref, word in passage.words:
            assert ref in segments_of(passage), f"{ref} is not in {passage.ref}"
            assert aramaic.key(word) in words(SEGMENTS[ref]["arc"]), (ref, word)


def test_a_line_quotes_only_its_passage() -> None:
    for passage in baraita.PASSAGES:
        found = set().union(*(words(SEGMENTS[ref]["arc"]) for ref in segments_of(passage)))
        named = {aramaic.key(word) for word in passage.hebrew}
        for line in (passage.blurb, passage.russian):
            for word in quoted(line):
                assert word in found or word in named, f"{passage.id} quotes {word}"


def test_each_russian_line_quotes_the_words_its_english_line_does() -> None:
    for passage in baraita.PASSAGES:
        assert re.search(r"[а-яё]", passage.russian), passage.id
        assert quoted(passage.russian) == quoted(passage.blurb), passage.id


def test_each_row_and_the_set_are_named_in_russian() -> None:
    for passage in baraita.PASSAGES:
        entry = catalogue._entry(baraita.row(passage))
        assert entry.name_in("ru") == passage.russian_name
        assert entry.blurb_in("ru") == passage.russian
    group = catalogue._collection(baraita.collection())
    assert group.name_in("ru") == baraita.RUSSIAN


def test_the_set_s_own_name_and_line_quote_no_hebrew_letters() -> None:
    assert not re.search(r"[֐-׿]", baraita.BLURB + baraita.ENGLISH + baraita.BLURB_RU)


def test_no_line_shouts() -> None:
    for passage in baraita.PASSAGES:
        assert "!" not in passage.blurb + passage.russian, passage.id
    assert "!" not in baraita.BLURB + baraita.BLURB_RU


def _load_bible() -> ModuleType:
    path = ROOT / "scripts" / "file_bible_stories.py"
    spec = importlib.util.spec_from_file_location("file_bible_stories", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BIBLE = sys.modules.get("file_bible_stories") or _load_bible()


TRACTATES = {
    "Taanit": "תענית",
    "Ketubot": "כתובות",
    "Bava Metzia": "בבא מציעא",
    "Gittin": "גיטין",
    "Avodah Zarah": "עבודה זרה",
    "Shabbat": "שבת",
}


def _daf(amud: str) -> str:
    """`62b` -> `סב:`, as a printed Gemara cites a page."""
    return BIBLE.hebrew_number(int(amud[:-1])) + {"a": ".", "b": ":"}[amud[-1]]


def test_each_row_is_named_for_its_story_and_cites_its_pages() -> None:
    """David, 2026-12-02: the story's name, with the passage in parentheses."""
    for passage in baraita.PASSAGES:
        name, cited = re.fullmatch(r"(.+) \((.+)\)", passage.title).groups()  # type: ignore[union-attr]
        assert name == baraita.STORY_HE[passage.story], passage.id
        assert re.fullmatch(r"[א-ת ]+", name), name
        tractate = sefaria.tractate_of(passage.ref)
        first, _, last = passage.ref.removeprefix(f"{tractate} ").partition("-")
        start = first.split(":")[0]
        end = last.split(":")[0] if ":" in last else start
        pages = _daf(start) if start == end else f"{_daf(start)} – {_daf(end)}"
        assert cited == f"{TRACTATES[tractate]} {pages}", passage.id
        assert passage.english == f"{passage.story} ({passage.span})"
        assert passage.russian_name == f"{passage.story_ru} ({passage.span})"
