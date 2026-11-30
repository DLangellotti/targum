"""The Aramaic of the prayers: five short texts for a reader starting from zero
(targum-internal#757).

Aramaic is never written by a model (design.md §12, 2026-10-25), so every Aramaic word a
row's line names has to be in that row, in the segment it is said to be in. These read
the set's lines against both sides of every segment, saved from Sefaria by
`scripts/file_aramaic_prayers.py --fixture` into `fixtures/sefaria/aramaic-prayers.json`.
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
SCRIPT = ROOT / "scripts" / "file_aramaic_prayers.py"
SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "aramaic-prayers.json"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("file_aramaic_prayers", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


prayers = _load()
SEGMENTS: dict[str, dict[str, str]] = json.loads(SAVED.read_text(encoding="utf-8"))


def words(text: str) -> set[str]:
    """A segment's words keyed as the hand table files a spelling, with every one-letter
    prefix taken off as well, so `וְאַתְרָךְ` answers for `אַתְרָךְ`."""
    out: set[str] = set()
    for word in re.split(r"[\s־]+", text):
        folded = aramaic.key(word)
        while folded:
            out.add(folded)
            if len(folded) < 3 or folded[0] not in "ודבלמכה":
                break
            folded = folded[1:]
    return out


def segments_of(prayer: object) -> list[str]:
    node = prayer.node  # type: ignore[attr-defined]
    return [ref for ref in SEGMENTS if ref.rpartition(" ")[0] == node]


def quoted(line: str) -> set[str]:
    """The words a line quotes in Hebrew letters, leaving out an ending (־ֵהּ) and a
    letter alone (ד־), which are spoken of rather than quoted."""
    return {
        aramaic.key(word)
        for word in re.findall(r"[֐-׿]+", line)
        if not word.startswith("־") and len(aramaic.key(word)) >= 2
    }


def test_six_rows_the_plainest_first() -> None:
    assert [p.english for p in prayers.PRAYERS] == [
        "Ha Lachma Anya",
        "Chad Gadya",
        "Yah Ribon",
        "Mourner's Kaddish",
        "Kaddish DeRabbanan",
        "Brikh Shmei",
    ]
    assert prayers.collection()["members"] == [p.id for p in prayers.PRAYERS]
    assert prayers.collection()["door"] == "targum"


def test_every_segment_has_both_sides() -> None:
    for prayer in prayers.PRAYERS:
        held = segments_of(prayer)
        assert held, prayer.id
        for ref in held:
            assert SEGMENTS[ref].get("arc") and SEGMENTS[ref].get("en"), ref


def test_no_instruction_reaches_a_row() -> None:
    """The heading and the instructions are outside each row's range, and the inline
    notes of what is said on other days are taken out."""
    for ref, sides in SEGMENTS.items():
        assert "בעשי" not in sides["arc"] and "Penitence" not in sides["en"], ref
        assert "מגלה את המצות" not in sides["arc"], ref
        assert "איתא בזהר" not in sides["arc"], ref


def test_each_row_is_aramaic_on_the_aramaic_shelf_with_its_english() -> None:
    for prayer in prayers.PRAYERS:
        entry = catalogue._entry(prayers.row(prayer))
        assert entry.language == "arc" and "arc" in entry.languages
        assert entry.source == f"sefaria:arc:{prayer.ref}"
        assert [t.source for t in entry.translations] == [f"sefaria:en:{prayer.ref}"]
        assert sefaria.prayer_of(prayer.ref) == prayer.work
        assert not entry.model


def test_each_word_a_line_names_is_in_its_segment() -> None:
    for prayer in prayers.PRAYERS:
        for segment, word in prayer.words:
            ref = f"{prayer.node} {segment}"
            assert ref in SEGMENTS, f"{prayer.id} does not read {ref}"
            assert aramaic.key(word) in words(SEGMENTS[ref]["arc"]), (ref, word)


def test_a_line_quotes_only_the_row_s_aramaic_and_the_hebrew_it_names() -> None:
    for prayer in prayers.PRAYERS:
        found = set().union(*(words(SEGMENTS[ref]["arc"]) for ref in segments_of(prayer)))
        named = {aramaic.key(word) for word in prayer.hebrew}
        for line in (prayer.blurb, prayer.russian):
            for word in quoted(line):
                assert word in found or word in named, f"{prayer.id} quotes {word}"


def test_each_russian_line_quotes_the_words_its_english_line_does() -> None:
    for prayer in prayers.PRAYERS:
        assert re.search(r"[а-яё]", prayer.russian), prayer.id
        assert quoted(prayer.russian) == quoted(prayer.blurb), prayer.id


def test_the_set_s_own_name_and_line_quote_no_aramaic() -> None:
    assert not re.search(r"[֐-׿]", prayers.BLURB + prayers.ENGLISH + prayers.BLURB_RU)
