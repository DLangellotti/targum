"""Bible stories a beginner knows, in the Hebrew, a short passage at a time and easiest
first (targum-internal#772).

Every Hebrew word a row's line names has to be in that row, in the verse it is said to be
in. These read the sets' lines against every verse they cover, saved from Sefaria by
`scripts/file_bible_stories.py --fixture` into `fixtures/sefaria/bible-stories.json`.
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
from targum.render.builder import read_as_portions

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "file_bible_stories.py"
SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "bible-stories.json"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("file_bible_stories", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


stories = _load()
VERSES: dict[str, dict[str, str]] = json.loads(SAVED.read_text(encoding="utf-8"))


def words(text: str) -> set[str]:
    """A verse's words, bare, with every one-letter prefix taken off as well."""
    out: set[str] = set()
    for word in re.split(r"[\s־]+", text):
        folded = aramaic.key(word)
        while folded:
            out.add(folded)
            if len(folded) < 3 or folded[0] not in "ודבלמכהש":
                break
            folded = folded[1:]
    return out


def quoted(line: str) -> set[str]:
    return {
        aramaic.key(word)
        for word in re.findall(r"[֐-׿]+", line)
        if not word.startswith("־") and len(aramaic.key(word)) >= 2
    }


def test_four_sets_fifty_three_passages_the_exodus_first() -> None:
    assert [g.id for g in stories.GROUPS] == [
        "bible-exodus-david",
        "bible-genesis",
        "bible-joseph",
        "bible-ruth-jonah",
    ]
    assert len(stories.ALL) == 53
    assert len({p.id for p in stories.ALL}) == 53
    for group in stories.GROUPS:
        assert stories.collection(group)["members"] == [p.id for p in group.passages]
        assert stories.collection(group)["door"] == "tanakh"


def test_a_passage_is_four_to_fourteen_verses_and_saved_whole_on_both_sides() -> None:
    for passage in stories.ALL:
        assert 4 <= len(passage.verses) <= 14, passage.ref
        for verse in passage.verses:
            assert VERSES[verse]["he"] and VERSES[verse]["en"], verse


def test_a_story_is_read_in_its_own_order_and_never_split_across_sets() -> None:
    tales: dict[str, list[object]] = {}
    for group in stories.GROUPS:
        for passage in group.passages:
            tales.setdefault(passage.tale, []).append(passage)
    for tale, passages in tales.items():
        assert len({p.group for p in passages}) == 1, tale  # type: ignore[attr-defined]
        places = [p.place for p in passages]  # type: ignore[attr-defined]
        assert places == sorted(places), tale
        ids = [stories.ALL.index(p) for p in passages]
        assert ids == list(range(ids[0], ids[0] + len(ids))), f"{tale} is interrupted"


def test_no_two_passages_share_a_verse() -> None:
    every = [verse for passage in stories.ALL for verse in passage.verses]
    assert len(every) == len(set(every))


def test_each_row_reads_beside_its_book_s_own_english() -> None:
    for passage in stories.ALL:
        entry = catalogue._entry(stories.row(passage))
        assert entry.source == f"sefaria:{passage.ref}" and entry.language == "he"
        assert [t.source for t in entry.translations] == [f"sefaria:en:{passage.ref}"]
        assert entry.translations[0].name == sefaria.version_for("en", passage.ref)
        assert sefaria.version_for("he", passage.ref) == "Tanach with Ta'amei Hamikra"
        assert entry.licence == "Public Domain"
        assert not entry.model
    named = {p.book: stories.row(p)["translations"][0]["name"] for p in stories.ALL}
    assert named["Genesis"] == named["Exodus"] == "Metsudah Chumash, Metsudah Publications, 2009"
    assert named["Jonah"] == "The Koren Jerusalem Bible"


def test_a_passage_is_a_row_and_not_a_book_read_as_its_portions() -> None:
    """`read_as_portions` sends the five books to the 54 portions; a passage stays a row."""
    for passage in stories.ALL:
        assert not read_as_portions(catalogue._entry(stories.row(passage))), passage.ref


def test_a_row_is_cited_in_hebrew_numbers() -> None:
    assert stories.hebrew_number(15) == "טו" and stories.hebrew_number(16) == "טז"
    assert stories.hebrew_number(37) == "לז" and stories.hebrew_number(10) == "י"
    first = next(p for p in stories.ALL if p.ref == "Genesis 2:8-17")
    assert first.citation == "בראשית ב, ח-יז"


def test_a_row_is_named_for_its_story_and_cites_its_passage() -> None:
    """David, 2026-12-02: the story's name, with the passage in parentheses."""
    first = next(p for p in stories.ALL if p.ref == "Genesis 2:8-17")
    assert first.title == "גן עדן (בראשית ב, ח-יז)"
    assert first.english == "The garden of Eden (Genesis 2:8–17)"
    assert first.russian_name == "Эдемский сад (Берешит 2:8–17)"
    for passage in stories.ALL:
        name, cited = re.fullmatch(r"(.+) \((.+)\)", passage.title).groups()  # type: ignore[union-attr]
        assert name == stories.STORY_HE[passage.story], passage.id
        assert re.fullmatch(r"[א-ת ]+", name), name
        book, chapter, first_verse, last_verse = passage.place
        assert cited == (
            f"{stories.BOOKS[book][0]} {stories.hebrew_number(chapter)}, "
            f"{stories.hebrew_number(first_verse)}-{stories.hebrew_number(last_verse)}"
        ), passage.id
        assert passage.english == f"{passage.story} ({book} {passage.span})"


def test_each_word_a_line_names_is_in_its_verse() -> None:
    for passage in stories.ALL:
        assert passage.words, passage.id
        for verse, word in passage.words:
            assert verse in passage.verses, f"{verse} is not in {passage.ref}"
            assert aramaic.key(word) in words(VERSES[verse]["he"]), (verse, word)


def test_a_line_quotes_only_its_own_passage() -> None:
    for passage in stories.ALL:
        found = set().union(*(words(VERSES[verse]["he"]) for verse in passage.verses))
        for line in (passage.blurb, passage.russian):
            for word in quoted(line):
                assert word in found, f"{passage.id} quotes {word}"


def test_each_russian_line_quotes_the_words_its_english_line_does() -> None:
    for passage in stories.ALL:
        assert re.search(r"[а-яё]", passage.russian), passage.id
        assert quoted(passage.russian) == quoted(passage.blurb), passage.id


def test_each_row_and_set_is_named_in_russian() -> None:
    for passage in stories.ALL:
        entry = catalogue._entry(stories.row(passage))
        assert entry.name_in("ru") == passage.russian_name
        assert entry.blurb_in("ru") == passage.russian
    for group in stories.GROUPS:
        assert catalogue._collection(stories.collection(group)).name_in("ru") == group.russian


def test_a_set_s_own_line_quotes_no_hebrew_and_nothing_shouts() -> None:
    for group in stories.GROUPS:
        assert not re.search(r"[֐-׿]", group.blurb + group.english + group.blurb_ru)
        assert "!" not in group.blurb + group.blurb_ru
    for passage in stories.ALL:
        assert "!" not in passage.blurb + passage.russian, passage.id


def test_easiest_first_keeps_the_most_words_known() -> None:
    bands = {"common": 1}
    groups = {
        "hard": {"a": ["rare", "rare", "common"]},
        "easy": {"b": ["common", "common", "rare"], "c": ["rare", "other"]},
    }
    order = stories.easiest_first(groups, bands)
    assert [name for name, _share, _stories in order] == ["easy", "hard"]
    # Once "b" has been read, "rare" is known, so "c" is half known and "hard" all of it.
    assert order[0][2] == [("b", 2 / 3), ("c", 0.5)]
    assert order[1][1] == 1.0
    assert stories.known_share([], set(), bands) == 0.0
