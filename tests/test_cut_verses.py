"""A section finished in a portion or a daily page checks its chapters on the Tanakh map
(David, 2026-12-01: "why is it not showing checkmarks for parasha portions I have
finished?").

Those readings are cut outside the library, so no built folder carries their document;
their verses are read off their own section pages instead (`parasha.verses`).
"""

from __future__ import annotations

from pathlib import Path

from targum.occurrences import finished_chapters
from targum.parasha import verses as cut

HASH = "053fc348c8ef072aea9b63f4b6892c593a42ec3eb4466b6cf31e250d7a90110c"


def _page(folder: Path, section: int, refs: list[str], document: str = HASH) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    rows = "".join(f'<div class="pair verse" data-ref="{ref}" data-id="x"></div>' for ref in refs)
    page = folder / f"sec-{section:04d}.html"
    page.write_text(
        f'<body data-document="{document}" data-section="{section}" data-sections="2">'
        f"<main>{rows}</main></body>",
        encoding="utf-8",
    )
    return page


def _nowhere(_document: str) -> None:
    """The library knows none of them, as it knows no cut reading."""
    return None


def test_a_page_names_its_document_section_and_verses(tmp_path: Path) -> None:
    page = _page(tmp_path / "balak" / "reader", 2, ["Numbers 22:13", "Numbers 22:14"])
    assert cut.read_page(page) == (HASH, 2, ("Numbers 22:13", "Numbers 22:14"))
    (tmp_path / "bare.html").write_text("<body></body>", encoding="utf-8")
    assert cut.read_page(tmp_path / "bare.html") is None


def test_a_second_language_s_reader_adds_nothing_twice(tmp_path: Path) -> None:
    en = _page(tmp_path / "reader", 1, ["Genesis 1:1", "Genesis 1:2"])
    ru = _page(tmp_path / "reader-ru", 1, ["Genesis 1:1", "Genesis 1:2"])
    assert cut.read_pages([en, ru]) == {HASH: {1: ("Genesis 1:1", "Genesis 1:2")}}


def test_a_finished_portion_section_checks_its_chapter() -> None:
    held = {HASH: {1: ("Jonah 1:1", "Jonah 1:2"), 2: ("Jonah 1:3", "Jonah 2:1")}}
    counts = {"Jonah 1": 3, "Jonah 2": 1}
    assert finished_chapters([(HASH, "1", 10)], _nowhere, "he", counts, held) == set()
    assert finished_chapters([(HASH, "1", 10), (HASH, "2", 20)], _nowhere, "he", counts, held) == {
        "Jonah 1",
        "Jonah 2",
    }
    # Without the cut verses, as before the fix: nothing.
    assert finished_chapters([(HASH, "1", 10), (HASH, "2", 20)], _nowhere, "he", counts) == set()


def test_a_chapter_the_map_does_not_count_is_read_when_the_reading_holds_all_of_it() -> None:
    held = {HASH: {1: ("Jonah 1:1",), 2: ("Jonah 1:2",)}}
    assert finished_chapters([(HASH, "1", 1)], _nowhere, "he", {}, held) == set()
    assert finished_chapters([(HASH, "1", 1), (HASH, "2", 1)], _nowhere, "he", {}, held) == {
        "Jonah 1"
    }


def test_verses_pool_across_a_portion_and_a_daily_page() -> None:
    """Noach finishes Genesis 6 only with 6:1-8 read somewhere else."""
    held = {"noach": {1: ("Genesis 6:9", "Genesis 6:10")}, "daily": {1: ("Genesis 6:1",)}}
    counts = {"Genesis 6": 3}
    assert finished_chapters([("noach", "1", 1)], _nowhere, "he", counts, held) == set()
    assert finished_chapters(
        [("noach", "1", 1), ("daily", "1", 2)], _nowhere, "he", counts, held
    ) == {"Genesis 6"}


def test_the_corpus_is_read_off_disk_and_kept_until_a_cut(tmp_path: Path, monkeypatch) -> None:
    from targum.daily import build as daily
    from targum.parasha import build as corpus
    from targum.parasha import calendar

    parasha, days = tmp_path / "parasha", tmp_path / "parasha" / "daily"
    monkeypatch.setattr(calendar, "root", lambda: parasha)
    monkeypatch.setattr(corpus, "index_path", lambda: parasha / "index.json")
    monkeypatch.setattr(daily, "root", lambda: days)
    monkeypatch.setattr(daily, "index_path", lambda: days / "index.json")
    monkeypatch.setattr(cut, "_cached", None)
    _page(parasha / "read" / "balak" / "reader", 1, ["Numbers 22:2"])
    _page(days / "read" / "tanakh-yomi" / "2026-12-01" / "reader", 3, ["Joshua 1:1"], "d" * 64)
    (parasha / "index.json").write_text("{}", encoding="utf-8")
    days.mkdir(exist_ok=True)
    (days / "index.json").write_text("{}", encoding="utf-8")

    found = cut.cut_verses()
    assert found == {HASH: {1: ("Numbers 22:2",)}, "d" * 64: {3: ("Joshua 1:1",)}}
    # A page written without a new index is not looked for: a cut writes the index last.
    _page(parasha / "read" / "balak" / "reader", 2, ["Numbers 22:3"])
    assert cut.cut_verses() == found
    (parasha / "index.json").write_text('{"cut": 2}', encoding="utf-8")
    assert cut.cut_verses()[HASH] == {1: ("Numbers 22:2",), 2: ("Numbers 22:3",)}
