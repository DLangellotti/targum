"""The Bible stories for beginners in Aramaic: the same passages, in the targum read beside
each book (targum-internal#772, David 2026-12-01: "Onkelos twins").

Aramaic is never written by a model (design.md §12, 2026-10-25), so every Aramaic word a
row's line names has to be in that row, in the verse it is said to be in. These read the
sets' lines against every verse they cover, saved from Sefaria by
`scripts/file_aramaic_twins.py --fixture` into `fixtures/sefaria/aramaic-twins.json`.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType

from targum import catalogue
from targum.align import parallel
from targum.annotate import aramaic
from targum.ingest.fetch import sefaria
from targum.render.builder import read_as_portions, read_in_aramaic

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "file_aramaic_twins.py"
SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "aramaic-twins.json"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("file_aramaic_twins", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


twins = _load()
VERSES: dict[str, str] = json.loads(SAVED.read_text(encoding="utf-8"))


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


def test_a_twin_for_every_hebrew_passage_in_the_same_sets_and_order() -> None:
    hebrew = twins.hebrew
    assert [g.id for g in twins.GROUPS] == [
        "aramaic-exodus-david",
        "aramaic-genesis",
        "aramaic-joseph",
        "aramaic-ruth-jonah",
    ]
    assert [t.of.ref for t in twins.ALL] == [p.ref for p in hebrew.ALL]
    assert len({t.id for t in twins.ALL}) == len(hebrew.ALL) == 53
    for group in twins.GROUPS:
        found = twins.collection(group)
        assert found["members"] == [t.id for t in group.twins]
        assert found["door"] == "targum" and found["ordered"] and found["swipe"]


def test_every_verse_is_saved_in_aramaic() -> None:
    for twin in twins.ALL:
        for verse in twin.of.verses:
            assert VERSES[verse].strip() not in ("", "—"), verse


def test_each_book_reads_its_own_targum_under_a_licence_the_shelf_takes() -> None:
    expected = {
        "Genesis": ("Genesis 2:8-17", "Torat Emet"),
        "Exodus": ("Exodus 3:1-6", "Torat Emet"),
        "I Samuel": ("Targum Jonathan on I Samuel 17:1-11", "Mikraot Gedolot"),
        "Jonah": ("Targum Jonathan on Jonah 1:1-6", "Mikraot Gedolot"),
        "Ruth": ("Aramaic Targum to Ruth 1:1-7", "Mikraot Gedolot"),
    }
    seen: dict[str, str] = {}
    for twin in twins.ALL:
        seen.setdefault(twin.of.book, twin.ref)
        entry = catalogue._entry(twins.row(twin))
        assert entry.language == "arc" and entry.source == f"sefaria:arc:{twin.ref}"
        assert entry.licence in sefaria.SHELF
        assert not entry.model
        assert sefaria.version_for("arc", twin.ref) == expected[twin.of.book][1]
    assert seen == {book: ref for book, (ref, _) in expected.items()}


def test_each_row_reads_the_hebrew_row_s_own_english() -> None:
    for twin in twins.ALL:
        entry = catalogue._entry(twins.row(twin))
        hebrew = catalogue._entry(twins.hebrew.row(twin.of))
        assert [t.source for t in entry.translations] == [t.source for t in hebrew.translations]
        assert [t.name for t in entry.translations] == [t.name for t in hebrew.translations]


def test_each_row_is_named_for_the_hebrew_row_s_story_and_cites_its_targum() -> None:
    first = next(t for t in twins.ALL if t.of.ref == "Genesis 37:1-11")
    assert first.title == "יוסף ואחיו (תרגום אונקלוס, בראשית לז, א-יא)"
    assert first.english == "Joseph and his brothers (Genesis 37:1–11), in Aramaic"
    for twin in twins.ALL:
        assert twin.title == (
            f"{twin.of.story_he} ({twins.TARGUM_OF[twin.of.book][4]}, {twin.of.citation})"
        )
        assert twin.title != twin.of.title, twin.id


class _Doc:
    def __init__(self, source: str) -> None:
        self.source = source
        self.ingester = "sefaria/1"


def test_each_targum_pairs_with_its_book_s_english_by_numbering() -> None:
    """Declared, so `parallel.pair` links verse to verse; nothing is matched by guess."""
    for twin in twins.ALL:
        mine = parallel.parallel_key(_Doc(f"sefaria:arc:{twin.ref}"))
        theirs = parallel.parallel_key(_Doc(f"sefaria:en:{twin.of.ref}"))
        assert mine == theirs is not None, twin.ref
    # The whole books, as the shelf's own rows have them, still pair as before.
    assert parallel.parallel_key(_Doc("sefaria:arc:Targum Jonathan on Jonah")) == (
        parallel.parallel_key(_Doc("sefaria:en:Targum Jonathan on Jonah"))
    )


def test_a_passage_opens_as_its_own_reader_not_a_portion() -> None:
    """Onkelos on a whole book opens its portions (#770); a passage of it is its own row."""
    for twin in twins.ALL:
        entry = catalogue._entry(twins.row(twin))
        assert read_in_aramaic(entry) == "", twin.ref
        assert not read_as_portions(entry), twin.ref


def test_each_word_a_line_names_is_in_its_verse() -> None:
    for twin in twins.ALL:
        for verse, word in twin.words:
            assert verse in twin.of.verses, f"{verse} is not in {twin.ref}"
            assert aramaic.key(word) in words(VERSES[verse]), (verse, word)


def test_a_line_quotes_only_its_passage_and_the_hebrew_it_names() -> None:
    for twin in twins.ALL:
        found = set().union(*(words(VERSES[verse]) for verse in twin.of.verses))
        named = {aramaic.key(word) for word in twin.hebrew}
        assert twin.words, twin.id
        for line in (twin.blurb, twin.russian):
            for word in quoted(line):
                assert word in found or word in named, f"{twin.id} quotes {word}"


def test_each_russian_line_quotes_the_words_its_english_line_does() -> None:
    for twin in twins.ALL:
        assert re.search(r"[а-яё]", twin.russian), twin.id
        assert quoted(twin.russian) == quoted(twin.blurb), twin.id


def test_each_line_starts_with_the_hebrew_row_s_story() -> None:
    for twin in twins.ALL:
        story = twin.blurb.removesuffix(twin.note).strip()
        assert story and not re.search(r"[֐-׿]", story), twin.id
        story_ru = twin.russian.removesuffix(twin.note_ru).strip()
        assert story_ru and not re.search(r"[֐-׿]", story_ru), twin.id


def test_each_row_and_set_is_named_in_russian() -> None:
    for twin in twins.ALL:
        entry = catalogue._entry(twins.row(twin))
        assert entry.name_in("ru") == twin.russian_name
        assert entry.blurb_in("ru") == twin.russian
    for group in twins.GROUPS:
        found = catalogue._collection(twins.collection(group))
        assert found.name_in("ru") == group.russian


def test_the_sets_own_lines_quote_no_aramaic_and_nothing_shouts() -> None:
    for group in twins.GROUPS:
        assert not re.search(r"[֐-׿]", group.blurb + group.english + group.blurb_ru)
    for twin in twins.ALL:
        assert "!" not in twin.blurb + twin.russian, twin.id


def test_pseudo_jonathan_on_the_torah_still_keys_as_itself() -> None:
    assert parallel.parallel_key(_Doc("sefaria:arc:Targum Jonathan on Genesis 1:1-5")) != (
        parallel.parallel_key(_Doc("sefaria:en:Genesis 1:1-5"))
    )
    assert parallel.parallel_key(_Doc("sefaria:arc:Aramaic Targum to Ruth 1:1-7")) == (
        parallel.parallel_key(_Doc("sefaria:Ruth 1:1-7"))
    )
