"""More Bible stories in Aramaic: Onkelos, Targum Jonathan and the Targum to Esther, a whole
scene at a time (the Aramaic shelf's A2 floor, 2026-12-03).

Aramaic is never written by a model (design.md §12, 2026-10-25), so every Aramaic word a
row's line names has to be in that row, in the verse it is said to be in. These read the
sets' lines against every verse they cover, saved from Sefaria by
`scripts/file_targum_stories.py --fixture` into `fixtures/sefaria/targum-stories.json`.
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
from targum.align import parallel
from targum.annotate import aramaic
from targum.ingest.fetch import sefaria
from targum.render.builder import read_as_portions, read_in_aramaic

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "file_targum_stories.py"
SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "targum-stories.json"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("file_targum_stories", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


stories = _load()
FIXTURE: dict[str, Any] = json.loads(SAVED.read_text(encoding="utf-8"))
VERSES: dict[str, str] = FIXTURE["verses"]
EDITIONS: dict[str, list[str]] = FIXTURE["editions"]


def words(text: str) -> set[str]:
    """A verse's words as the hand table keys a spelling, with every one-letter prefix
    taken off as well."""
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


def test_three_sets_in_the_order_of_the_books() -> None:
    assert [g.id for g in stories.GROUPS] == [
        "onkelos-stories",
        "jonathan-stories",
        "esther-targum",
    ]
    assert [len(g.passages) for g in stories.GROUPS] == [23, 12, 9]
    assert len({p.id for p in stories.ALL}) == len(stories.ALL) == 44
    for group in stories.GROUPS:
        found = stories.collection(group)
        assert found["members"] == [p.id for p in group.passages]
        assert found["door"] == "targum" and found["ordered"] and found["swipe"]


def test_no_passage_repeats_a_row_already_on_the_shelf() -> None:
    """The twin sets (`file_aramaic_twins.py`) already read these ranges; nothing here
    overlaps one of them."""
    shelf = json.loads((Path(__file__).parent / "fixtures" / "sefaria" / "aramaic-twins.json")
                       .read_text(encoding="utf-8"))  # fmt: skip
    for passage in stories.ALL:
        assert not set(passage.verses) & set(shelf), passage.ref


def test_every_verse_is_saved_in_aramaic() -> None:
    for passage in stories.ALL:
        for verse in passage.verses:
            assert VERSES[verse].strip() not in ("", "—"), verse


def test_a_range_across_a_chapter_names_every_verse() -> None:
    jacob = next(p for p in stories.ALL if p.ref == "Genesis 32:4-33:20")
    assert len(jacob.verses) == 30 + 20
    assert jacob.verses[0] == "Genesis 32:4" and jacob.verses[-1] == "Genesis 33:20"
    assert jacob.span == "32:4–33:20"
    assert jacob.citation == "בראשית לב, ד – לג, כ"


def test_each_book_reads_its_own_targum_under_a_licence_the_shelf_takes() -> None:
    expected = {
        "Genesis": "Torat Emet",
        "Numbers": "Torat Emet",
        "Judges": "Mikraot Gedolot",
        "II Kings": "Mikraot Gedolot",
        "Esther": "Mikraot Gedolot",
    }
    for passage in stories.ALL:
        entry = catalogue._entry(stories.row(passage))
        assert entry.language == "arc" and entry.source == f"sefaria:arc:{passage.targum_ref}"
        assert entry.licence in sefaria.SHELF
        assert not entry.model
        version = sefaria.version_for("arc", passage.targum_ref)
        assert EDITIONS[f"arc:{passage.book}"] == [version, entry.licence], passage.ref
        if passage.book in expected:
            assert version == expected[passage.book]


def test_each_row_reads_its_book_s_own_orthodox_english() -> None:
    """Metsudah or Koren, the English the book's own row reads, under the licence Sefaria
    reported when the fixture was made."""
    for passage in stories.ALL:
        entry = catalogue._entry(stories.row(passage))
        (english,) = entry.translations
        assert english.source == f"sefaria:en:{passage.ref}"
        assert english.name == sefaria.version_for("en", passage.ref)
        assert english.name.startswith(("Metsudah", "The Metsudah", "The Koren")), passage.ref
        assert EDITIONS[f"en:{passage.book}"] == [english.name, english.licence], passage.ref
        assert english.licence in sefaria.SHELF


def test_each_row_is_named_for_its_story_and_cites_its_targum() -> None:
    akedah = next(p for p in stories.ALL if p.ref == "Genesis 22:1-19")
    assert akedah.title == "עקידת יצחק (תרגום אונקלוס, בראשית כב, א-יט)"
    assert akedah.english == "The binding of Isaac (Genesis 22:1–19), in Aramaic"
    assert akedah.russian_name == "Связывание Ицхака (Берешит 22:1–19), по-арамейски"
    for passage in stories.ALL:
        name, cited = re.fullmatch(r"(.+) \((.+)\)", passage.title).groups()  # type: ignore[union-attr]
        assert name == stories.STORY_HE[passage.story], passage.id
        assert re.fullmatch(r"[א-ת ]+", name), name
        assert cited == f"{stories.TARGUM_OF[passage.book][4]}, {passage.citation}"


class _Doc:
    def __init__(self, source: str) -> None:
        self.source = source
        self.ingester = "sefaria/1"


def test_each_targum_pairs_with_its_book_s_english_by_numbering() -> None:
    """Declared, so `parallel.pair` links verse to verse; nothing is matched by guess."""
    for passage in stories.ALL:
        mine = parallel.parallel_key(_Doc(f"sefaria:arc:{passage.targum_ref}"))
        theirs = parallel.parallel_key(_Doc(f"sefaria:en:{passage.ref}"))
        assert mine == theirs is not None, passage.ref


def test_a_passage_opens_as_its_own_reader_not_a_portion() -> None:
    for passage in stories.ALL:
        entry = catalogue._entry(stories.row(passage))
        assert read_in_aramaic(entry) == "", passage.ref
        assert not read_as_portions(entry), passage.ref


def test_each_line_names_two_to_five_words_each_in_its_verse() -> None:
    for passage in stories.ALL:
        assert 2 <= len(passage.words) <= 5, passage.id
        for verse, word in passage.words:
            assert verse in passage.verses, f"{verse} is not in {passage.ref}"
            assert aramaic.key(word) in words(VERSES[verse]), (verse, word)


def test_each_word_is_spelled_as_its_verse_spells_it() -> None:
    """Pointing and all: a word is copied out of the edition, never respelled."""
    for passage in stories.ALL:
        for verse, word in passage.words:
            assert word in re.split(r"[\s־:]+", VERSES[verse]), (verse, word)


def test_a_line_quotes_only_its_passage_and_the_hebrew_it_names() -> None:
    for passage in stories.ALL:
        found = set().union(*(words(VERSES[verse]) for verse in passage.verses))
        named = {aramaic.key(word) for word in passage.hebrew}
        for line in (passage.blurb, passage.russian):
            for word in quoted(line):
                assert word in found or word in named, f"{passage.id} quotes {word}"
        listed = {aramaic.key(word) for _verse, word in passage.words}
        assert quoted(passage.blurb) - named == listed, passage.id


def test_each_russian_line_quotes_the_words_its_english_line_does() -> None:
    for passage in stories.ALL:
        assert re.search(r"[а-яё]", passage.russian), passage.id
        assert quoted(passage.russian) == quoted(passage.blurb), passage.id


def test_each_line_opens_with_its_story_in_plain_words() -> None:
    for passage in stories.ALL:
        story = re.split(r"(?<=[.;])\s", passage.blurb)[0]
        assert not re.search(r"[֐-׿]", story), passage.id
        story_ru = re.split(r"(?<=[.;])\s", passage.russian)[0]
        assert not re.search(r"[֐-׿]", story_ru), passage.id


def test_each_row_and_set_is_named_in_russian() -> None:
    for passage in stories.ALL:
        entry = catalogue._entry(stories.row(passage))
        assert entry.name_in("ru") == passage.russian_name
        assert entry.blurb_in("ru") == passage.russian
    for group in stories.GROUPS:
        found = catalogue._collection(stories.collection(group))
        assert found.name_in("ru") == group.russian


def test_the_sets_own_lines_quote_no_aramaic_and_nothing_shouts() -> None:
    for group in stories.GROUPS:
        assert not re.search(r"[֐-׿]", group.blurb + group.english + group.blurb_ru)
    for passage in stories.ALL:
        assert "!" not in passage.blurb + passage.russian, passage.id
