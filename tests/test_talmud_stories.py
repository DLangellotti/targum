"""Four stories from the Talmud, in its own Aramaic, a short passage at a time
(targum-internal#761).

Aramaic is never written by a model (design.md §12, 2026-10-25), so every Aramaic word a
row's line names has to be in that row, in the segment it is said to be in. These read
the set's lines against every segment it covers, saved from Sefaria by
`scripts/file_talmud_stories.py --fixture` into `fixtures/sefaria/talmud-stories.json`.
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
SCRIPT = ROOT / "scripts" / "file_talmud_stories.py"
SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "talmud-stories.json"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("file_talmud_stories", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


stories = _load()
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


def test_eight_passages_four_stories_honi_first() -> None:
    assert [p.ref for p in stories.PASSAGES] == [
        "Taanit 23a:14-15", "Taanit 23a:16-17",
        "Ketubot 62b:15-63a:1", "Ketubot 63a:2",
        "Bava Metzia 84a:12-14", "Bava Metzia 84a:15-18",
        "Gittin 55b:16-56a:1", "Gittin 56a:2-5",
    ]  # fmt: skip
    assert stories.collection()["members"] == [p.id for p in stories.PASSAGES]
    assert stories.collection()["door"] == "targum"


def test_every_passage_is_saved_whole_on_both_sides() -> None:
    expected = {
        "Taanit 23a:14-15": 2, "Taanit 23a:16-17": 2,
        "Ketubot 62b:15-63a:1": 2, "Ketubot 63a:2": 1,
        "Bava Metzia 84a:12-14": 3, "Bava Metzia 84a:15-18": 4,
        "Gittin 55b:16-56a:1": 4, "Gittin 56a:2-5": 4,
    }  # fmt: skip
    for passage in stories.PASSAGES:
        found = segments_of(passage)
        assert len(found) == expected[passage.ref], passage.ref
        for ref in found:
            assert SEGMENTS[ref]["arc"] and SEGMENTS[ref]["en"], ref


def test_each_row_reads_the_aramaic_beside_steinsaltz_s_english() -> None:
    for passage in stories.PASSAGES:
        entry = catalogue._entry(stories.row(passage))
        assert entry.source == f"sefaria:arc:{passage.ref}" and entry.language == "arc"
        assert [t.source for t in entry.translations] == [f"sefaria:en:{passage.ref}"]
        assert sefaria.version_for("en", passage.ref) == stories.STEINSALTZ
        assert sefaria.version_for("arc", passage.ref) == sefaria.TALMUD.hebrew
        assert entry.licence in sefaria.COMMONS
        assert not entry.model


def test_each_word_a_line_names_is_in_its_segment() -> None:
    for passage in stories.PASSAGES:
        for ref, word in passage.words:
            assert ref in segments_of(passage), f"{ref} is not in {passage.ref}"
            assert aramaic.key(word) in words(SEGMENTS[ref]["arc"]), (ref, word)


def test_a_line_quotes_only_its_passage_and_the_hebrew_it_names() -> None:
    for passage in stories.PASSAGES:
        found = set().union(*(words(SEGMENTS[ref]["arc"]) for ref in segments_of(passage)))
        named = {aramaic.key(word) for word in passage.hebrew}
        for line in (passage.blurb, passage.russian):
            for word in quoted(line):
                assert word in found or word in named, f"{passage.id} quotes {word}"


def test_each_russian_line_quotes_the_words_its_english_line_does() -> None:
    for passage in stories.PASSAGES:
        assert re.search(r"[а-яё]", passage.russian), passage.id
        assert quoted(passage.russian) == quoted(passage.blurb), passage.id


def test_each_row_and_the_set_are_named_in_russian() -> None:
    for passage in stories.PASSAGES:
        entry = catalogue._entry(stories.row(passage))
        assert entry.name_in("ru") == passage.russian_name
        assert entry.blurb_in("ru") == passage.russian
    group = catalogue._collection(stories.collection())
    assert group.name_in("ru") == stories.RUSSIAN


def test_the_set_s_own_name_and_line_quote_no_aramaic() -> None:
    assert not re.search(r"[֐-׿]", stories.BLURB + stories.ENGLISH + stories.BLURB_RU)


def test_no_line_shouts() -> None:
    for passage in stories.PASSAGES:
        assert "!" not in passage.blurb + passage.russian, passage.id
    assert "!" not in stories.BLURB + stories.BLURB_RU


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
    for passage in stories.PASSAGES:
        name, cited = re.fullmatch(r"(.+) \((.+)\)", passage.title).groups()  # type: ignore[union-attr]
        assert name == stories.STORY_HE[passage.story], passage.id
        assert re.fullmatch(r"[א-ת ]+", name), name
        tractate = sefaria.tractate_of(passage.ref)
        first, _, last = passage.ref.removeprefix(f"{tractate} ").partition("-")
        start = first.split(":")[0]
        end = last.split(":")[0] if ":" in last else start
        pages = _daf(start) if start == end else f"{_daf(start)} – {_daf(end)}"
        assert cited == f"{TRACTATES[tractate]} {pages}", passage.id
        assert passage.english == f"{passage.story} ({passage.span})"
        assert passage.russian_name == f"{passage.story_ru} ({passage.span})"
