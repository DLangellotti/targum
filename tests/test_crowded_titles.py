"""Two texts under one title are built into folders of their own (2026-12-02).

A catalogue row is built into `<slug(title)>-<language>`, and the five Taanit 23a
passages were all titled "תענית כג.": each build wrote over the last, and a reader
opened one passage's Aramaic beside another's English.
"""

from __future__ import annotations

import json
from pathlib import Path

from targum import catalogue
from targum.catalogue import Entry, crowded_titles, own_folder
from targum.errors import TargumError
from targum.ids import slug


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


def _built(folder: Path, source: str) -> None:
    folder.mkdir(parents=True)
    (folder / "document.json").write_text(
        json.dumps({"schema_version": 4, "source": source, "title": "x"}), encoding="utf-8"
    )


def test_seed_sets_a_copy_built_under_an_old_title_aside(tmp_path: Path, monkeypatch) -> None:
    """A row renamed is built into a new folder; the copy under its old title would be a
    second copy of one source on the shelf (2026-12-02, the story passages' names)."""
    from targum import cli

    renamed = row("bible-joseph-1", "יוסף ואחיו (בראשית לז, א-יא)", "sefaria:Genesis 37:1-11", "he")
    other = row("bible-joseph-2", "יוסף ואחיו (בראשית לז, יב-כד)", "sefaria:Genesis 37:12-24", "he")
    monkeypatch.setattr(catalogue, "CATALOGUE", [renamed, other])
    monkeypatch.setattr(catalogue, "everything", lambda: [renamed, other])
    root = tmp_path / "targums"
    shared = root / "shared"
    old = shared / "בראשית-לז-א-יא-he"
    _built(old, "sefaria:Genesis 37:1-11")
    # Its new folder, a source seed does not build, a stray folder and a broken copy stay.
    new = shared / f"{slug(renamed.title)}-he"
    _built(new, "sefaria:Genesis 37:1-11")
    unseeded = shared / "בראשית-לז-יב-כד-he"
    _built(unseeded, "sefaria:Genesis 37:12-24")
    (shared / "no-document").mkdir()
    broken = shared / "broken"
    broken.mkdir()
    (broken / "document.json").write_text("{not json")
    (shared / "a-file.json").write_text("{}")

    assert cli._stale_copies(shared, [renamed], crowded_titles([renamed, other])) == [old]

    monkeypatch.setattr(cli, "seeds", lambda: ["bible-joseph-1"])
    monkeypatch.setattr(cli, "Build", _NoBuild)
    cli.seed(out=root, to="en", kind="")
    assert not old.exists()
    assert new.is_dir() and unseeded.is_dir() and broken.is_dir()
    aside = list((tmp_path / "targums-aside").iterdir())
    assert len(aside) == 1 and aside[0].name.startswith(old.name)
    assert json.loads((aside[0] / "document.json").read_text())["source"] == renamed.source


def test_a_copy_under_an_old_title_is_moved_to_its_new_name(tmp_path: Path, monkeypatch) -> None:
    """Where nothing stands under the new name, the old copy is renamed, not rebuilt."""
    from targum import cli

    renamed = row("bible-joseph-1", "יוסף ואחיו (בראשית לז, א-יא)", "sefaria:Genesis 37:1-11", "he")
    monkeypatch.setattr(catalogue, "CATALOGUE", [renamed])
    monkeypatch.setattr(catalogue, "everything", lambda: [renamed])
    root = tmp_path / "targums"
    old = root / "shared" / "בראשית-לז-א-יא-he"
    _built(old, "sefaria:Genesis 37:1-11")
    monkeypatch.setattr(cli, "seeds", lambda: ["bible-joseph-1"])
    monkeypatch.setattr(cli, "Build", _NoBuild)
    cli.seed(out=root, to="en", kind="")
    new = root / "shared" / f"{slug(renamed.title)}-he"
    assert not old.exists() and (new / "document.json").is_file()
    assert not (tmp_path / "targums-aside").exists()


class _NoBuild:
    """A build that stops before it starts, as a row this machine cannot build does."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        pass

    def run(self) -> None:
        raise TargumError("not here", "")


def test_a_built_source_is_read_off_the_head_or_the_whole_file(tmp_path: Path) -> None:
    from targum import cli

    head = tmp_path / "head"
    _built(head, 'sefaria:Genesis 37:1-11 "quoted"')
    assert cli._built_source(head) == 'sefaria:Genesis 37:1-11 "quoted"'
    late = tmp_path / "late"
    late.mkdir()
    (late / "document.json").write_text(json.dumps({"blocks": ["x" * 5000], "source": "s:1"}))
    assert cli._built_source(late) == "s:1"
    assert cli._built_source(tmp_path / "missing") is None
