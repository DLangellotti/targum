"""Three stories from Daniel, in Aramaic, a short passage at a time (targum-internal#757).

Aramaic is never written by a model (design.md §12, 2026-10-25), so every Aramaic word a
row's line names has to be in that row, in the verse it is said to be in. These read the
set's lines against every verse it covers, saved from Sefaria by
`scripts/file_daniel_stories.py --fixture` into `fixtures/sefaria/daniel-stories.json`.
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
SCRIPT = ROOT / "scripts" / "file_daniel_stories.py"
SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "daniel-stories.json"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("file_daniel_stories", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


stories = _load()
VERSES: dict[str, dict[str, str]] = json.loads(SAVED.read_text(encoding="utf-8"))


def words(text: str) -> set[str]:
    """A verse's words keyed as the hand table files a spelling, with every one-letter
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


#: Daniel's chapters, as many verses as each has in the Hebrew numbering.
LENGTHS = {2: 49, 3: 33, 4: 34, 5: 30, 6: 29}


def verses_of(passage: object) -> list[str]:
    """Every verse a range covers, across a chapter's end (`Daniel 3:31-4:6`)."""
    span = passage.ref.removeprefix("Daniel ")  # type: ignore[attr-defined]
    first, _, last = span.partition("-")
    chapter, verse = (int(n) for n in first.split(":"))
    end = tuple(int(n) for n in last.split(":")) if ":" in last else (chapter, int(last))
    out: list[str] = []
    while (chapter, verse) <= end:
        out.append(f"Daniel {chapter}:{verse}")
        verse += 1
        if verse > LENGTHS[chapter]:
            chapter, verse = chapter + 1, 1
    return out


def quoted(line: str) -> set[str]:
    return {
        aramaic.key(word)
        for word in re.findall(r"[֐-׿]+", line)
        if not word.startswith("־") and len(aramaic.key(word)) >= 2
    }


def test_nine_passages_three_stories_the_lions_den_first() -> None:
    assert [p.ref for p in stories.PASSAGES] == [
        "Daniel 6:1-10", "Daniel 6:11-18", "Daniel 6:19-29",
        "Daniel 3:1-7", "Daniel 3:8-18", "Daniel 3:19-30",
        "Daniel 5:1-9", "Daniel 5:10-16", "Daniel 5:17-30",
    ]  # fmt: skip
    assert stories.collection()["members"] == [p.id for p in stories.PASSAGES]
    assert stories.collection()["door"] == "targum"


def test_every_verse_of_every_passage_is_aramaic() -> None:
    """Inside `BIBLICAL_ARAMAIC`, and saved as Aramaic, so no row is half Hebrew."""
    for passage in stories.ALL:
        for ref in verses_of(passage):
            assert VERSES[ref]["language"] == "arc", ref
            chapter, verse = (int(n) for n in ref.removeprefix("Daniel ").split(":"))
            assert sefaria.language_of("Daniel", chapter, verse) == "arc", ref


def test_each_story_ends_where_its_chapter_does() -> None:
    lengths = {3: 33, 5: 30, 6: 29}
    ends = {int(p.ref.split(":")[0].split()[-1]): p.ref for p in stories.PASSAGES}
    assert ends[6].endswith(f"-{lengths[6]}") and ends[5].endswith(f"-{lengths[5]}")
    # The furnace story ends at 3:30; 3:31-33 opens the letter of chapter 4.
    assert ends[3].endswith("-30")


def test_each_row_reads_its_passage_beside_the_daniel_row_s_english() -> None:
    for passage in stories.ALL:
        entry = catalogue._entry(stories.row(passage))
        assert entry.source == f"sefaria:{passage.ref}" and entry.language == "he"
        assert [t.source for t in entry.translations] == [f"sefaria:en:{passage.ref}"]
        assert sefaria.version_for("en", passage.ref) == stories.SILVERSTEIN
        assert not entry.model


def test_each_word_a_line_names_is_in_its_verse() -> None:
    for passage in stories.ALL:
        for ref, word in passage.words:
            assert ref in verses_of(passage), f"{ref} is not in {passage.ref}"
            assert aramaic.key(word) in words(VERSES[ref]["he"]), (ref, word)


def test_a_line_quotes_only_its_passage_and_the_hebrew_it_names() -> None:
    for passage in stories.ALL:
        found = set().union(*(words(VERSES[ref]["he"]) for ref in verses_of(passage)))
        named = {aramaic.key(word) for word in passage.hebrew}
        for line in (passage.blurb, passage.russian):
            for word in quoted(line):
                assert word in found or word in named, f"{passage.id} quotes {word}"


def test_each_russian_line_quotes_the_words_its_english_line_does() -> None:
    for passage in stories.ALL:
        assert re.search(r"[а-яё]", passage.russian), passage.id
        assert quoted(passage.russian) == quoted(passage.blurb), passage.id


def test_each_row_and_the_set_are_named_in_russian() -> None:
    for passage in stories.ALL:
        entry = catalogue._entry(stories.row(passage))
        assert entry.name_in("ru") == passage.russian_name
        assert entry.blurb_in("ru") == passage.russian
    group = catalogue._collection(stories.collection())
    assert group.name_in("ru") == stories.RUSSIAN


def test_the_set_s_own_name_and_line_quote_no_aramaic() -> None:
    assert not re.search(r"[֐-׿]", stories.BLURB + stories.ENGLISH + stories.BLURB_RU)


def test_the_dreams_are_a_second_set_read_after_the_first() -> None:
    assert [p.ref for p in stories.DREAMS] == [
        "Daniel 2:4-13", "Daniel 2:14-23", "Daniel 2:24-35", "Daniel 2:36-49",
        "Daniel 3:31-4:6", "Daniel 4:7-15", "Daniel 4:16-24", "Daniel 4:25-34",
    ]  # fmt: skip
    group = stories.dreams_collection()
    assert group["members"] == [p.id for p in stories.DREAMS]
    assert group["door"] == "targum"
    assert not set(group["members"]) & set(stories.collection()["members"])
    assert not re.search(r"[֐-׿]", stories.DREAMS_BLURB + stories.DREAMS_BLURB_RU)


def test_the_dreams_cover_daniel_2_and_4_without_a_gap() -> None:
    read = [ref for p in stories.DREAMS for ref in verses_of(p)]
    assert len(read) == len(set(read))
    assert read[0] == "Daniel 2:4" and "Daniel 2:49" in read
    assert read[-1] == "Daniel 4:34" and "Daniel 3:31" in read


def _load_bible() -> ModuleType:
    path = ROOT / "scripts" / "file_bible_stories.py"
    spec = importlib.util.spec_from_file_location("file_bible_stories", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BIBLE = sys.modules.get("file_bible_stories") or _load_bible()


def test_each_row_is_named_for_its_story_and_cites_its_verses() -> None:
    """David, 2026-12-02: the story's name, with the passage in parentheses."""
    for passage in stories.ALL:
        name, cited = re.fullmatch(r"(.+) \((.+)\)", passage.title).groups()  # type: ignore[union-attr]
        assert name == stories.STORY_HE[passage.story], passage.id
        assert re.fullmatch(r"[א-ת ]+", name), name
        first, _, last = passage.ref.removeprefix("Daniel ").partition("-")
        chapter, verse = (int(n) for n in first.split(":"))
        if ":" in last:
            end_chapter, end_verse = (int(n) for n in last.split(":"))
            expected = (
                f"דניאל {BIBLE.hebrew_number(chapter)}, {BIBLE.hebrew_number(verse)} - "
                f"{BIBLE.hebrew_number(end_chapter)}, {BIBLE.hebrew_number(end_verse)}"
            )
        else:
            expected = (
                f"דניאל {BIBLE.hebrew_number(chapter)}, "
                f"{BIBLE.hebrew_number(verse)}-{BIBLE.hebrew_number(int(last))}"
            )
        assert cited == expected, passage.id
        assert passage.english == f"{passage.story} (Daniel {passage.span})"
        assert passage.russian_name == f"{passage.story_ru} (Даниэль {passage.span})"
