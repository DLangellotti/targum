"""Two texts under one title are built into folders of their own (2026-12-02).

A catalogue row is built into `<slug(title)>-<language>`, and the five Taanit 23a
passages were all titled "תענית כג.": each build wrote over the last, and a reader
opened one passage's Aramaic beside another's English.
"""

from __future__ import annotations

from pathlib import Path

from targum import catalogue
from targum.catalogue import Entry, crowded_titles, own_folder


def row(id_: str, title: str, source: str, language: str = "arc") -> Entry:
    return Entry(
        id=id_, title=title, author="", language=language, source=source, blurb="", words=0
    )


def test_texts_under_one_title_are_crowded() -> None:
    one = row("talmud-stories-1", "תענית כג.", "sefaria:arc:Taanit 23a:14-15")
    two = row("talmud-baraita-3", "תענית כג.", "sefaria:arc:Taanit 23a:9-10")
    alone = row("talmud-baraita-6", "שבת לא.", "sefaria:arc:Shabbat 31a:5-6")
    crowded = crowded_titles([one, two, alone])
    assert own_folder(one, crowded) == "תענית-כג-talmud-stories-1-arc"
    assert own_folder(two, crowded) == "תענית-כג-talmud-baraita-3-arc"
    assert own_folder(one, crowded) != own_folder(two, crowded)
    # A title nobody else has keeps the folder it always had, so no copy moves.
    assert own_folder(alone, crowded) is None


def test_one_text_under_two_rows_keeps_one_folder() -> None:
    # The shelf finds a copy by its source, so two rows of one text are one copy.
    starter = row("onkelos-starter-1", "בראשית א, א-ה", "sefaria:Genesis 1:1-5", "he")
    story = row("bible-genesis-8", "בראשית א, א-ה", "sefaria:Genesis 1:1-5", "he")
    crowded = crowded_titles([starter, story])
    assert own_folder(starter, crowded) is None
    assert own_folder(story, crowded) is None


def test_the_same_title_in_two_languages_is_two_folders() -> None:
    he = row("a", "שלום", "sefaria:x", "he")
    arc = row("b", "שלום", "sefaria:y", "arc")
    assert crowded_titles([he, arc]) == frozenset()


def test_titles_that_slug_alike_are_crowded() -> None:
    # The folder is the slug, so titles that differ only in what the slug drops collide.
    one = row("x-1", "Где здесь аптека?", "dialogue:ru-02", "ru")
    two = row("x-2", "Где здесь аптека", "dialogue:ru-32", "ru")
    assert own_folder(one, crowded_titles([one, two])) == "Где-здесь-аптека-x-1-ru"


def test_no_two_catalogue_texts_share_a_folder() -> None:
    from targum.ids import slug

    crowded = crowded_titles(catalogue.CATALOGUE)
    folders: dict[str, set[str]] = {}
    for entry in catalogue.CATALOGUE:
        name = own_folder(entry, crowded) or f"{slug(entry.title)}-{entry.language}"
        folders.setdefault(name, set()).add(catalogue._key(entry.source))
    assert {name: held for name, held in folders.items() if len(held) > 1} == {}


def test_seed_sets_the_mixed_folder_aside(tmp_path: Path, monkeypatch) -> None:
    from targum import cli

    one = row("talmud-stories-1", "תענית כג.", "sefaria:arc:Taanit 23a:14-15")
    two = row("talmud-baraita-3", "תענית כג.", "sefaria:arc:Taanit 23a:9-10")
    monkeypatch.setattr(catalogue, "CATALOGUE", [one, two])
    monkeypatch.setattr(catalogue, "everything", lambda: [one, two])
    monkeypatch.setattr(cli, "seeds", lambda: [])
    root = tmp_path / "targums"
    mixed = root / "shared" / "תענית-כג-arc"
    mixed.mkdir(parents=True)
    (mixed / "document.json").write_text("{}")
    cli.seed(out=root, to=None, kind=None)
    assert not mixed.exists()
    aside = list((tmp_path / "targums-aside").iterdir())
    assert len(aside) == 1 and (aside[0] / "document.json").is_file()
