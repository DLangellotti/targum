"""Past marks on the daf filed again by the clause they were read in (targum-internal#779).

A reader's account with words on its Hebrew and Aramaic lists and the lookups that put
them there, and a rebuilt amud on disk that says which list each word goes to.
"""

from __future__ import annotations

import json
from pathlib import Path

from targum.accounts import Store
from targum.talmud import refile

DOC = "doc-berakhot-2a"
#: Line 1 is Aramaic then Hebrew: the Gemara's קאי, then a baraita's שמש and ביאת.
#: Line 2 has שמע in a Hebrew clause and an Aramaic one.
LINE_1 = "קאי שמש ביאת"
LINE_2 = "שמע שמע"
LEMMAS = ["קאי", "שמש", "ביאה", "שמע", "שמע"]
TONGUES = ["arc", "he", "he", "he", "arc"]
WORDS = {
    "s1": [[0, 3, 3, 0, 0], [4, 7, 3, 0, 1], [8, 12, 3, 0, 2]],
    "s2": [[0, 3, 3, 0, 3], [4, 7, 3, 0, 4]],
}


def amud(root: Path) -> Path:
    folder = root / "Berakhot" / "2a" / "reader"
    folder.mkdir(parents=True)
    data = {
        "document": DOC,
        "lemmas": LEMMAS,
        "tongues": TONGUES,
        "words": WORDS,
    }
    lines = "".join(
        f'<div class="pair verse" data-id="{sid}" data-lang="arc">'
        f'<p class="src plain" lang="he">{text}</p></div>'
        for sid, text in (("s1", LINE_1), ("s2", LINE_2))
    )
    (folder / "index.html").write_text(
        f"<html><body>{lines}"
        f'<script type="application/json" id="targum-data">{json.dumps(data)}</script>'
        "</body></html>",
        encoding="utf-8",
    )
    return root


def account(tmp_path: Path) -> tuple[Store, int]:
    store = Store(tmp_path / "corpus.db")
    person, _ = store.finish_sign_in(store.start_sign_in("r@example.com"))  # type: ignore[misc]
    return store, int(person.id)


def word(store: Store, person: int, language: str, lemma: str, surface: str = "") -> None:
    with store.write() as db:
        db.execute(
            "INSERT INTO word (person, language, lemma, surface, status, meaning, at, seen)"
            " VALUES (?, ?, ?, ?, 2, 'a meaning', 5, 10)",
            (person, language, lemma, surface or lemma),
        )


def looked(store: Store, person: int, segment: str, lemma: str, document: str = DOC) -> None:
    with store.write() as db:
        db.execute(
            "INSERT INTO event (person, kind, day, language, document, segment, word)"
            " VALUES (?, 'lookup', '2026-12-01', 'arc', ?, ?, ?)",
            (person, document, segment, lemma),
        )


def lists(store: Store, person: int) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {"he": set(), "arc": set()}
    for row in store.db.execute(
        "SELECT language, lemma FROM word WHERE person = ? AND gone = 0", (person,)
    ):
        out[row["language"]].add(row["lemma"])
    return out


def test_a_baraita_word_marked_as_aramaic_moves_to_hebrew(tmp_path: Path) -> None:
    store, person = account(tmp_path)
    root = amud(tmp_path / "talmud")
    word(store, person, "arc", "שמש")
    looked(store, person, "s1", "שמש")
    report = refile.refile(store, root)
    assert report.moved == {"he": 1, "arc": 0}
    assert lists(store, person) == {"he": {"שמש"}, "arc": set()}
    moved = store.db.execute(
        "SELECT status, meaning, at FROM word WHERE person = ? AND language = 'he'", (person,)
    ).fetchone()
    assert tuple(moved) == (2, "a meaning", 5)


def test_a_word_the_rebuild_reads_under_another_form_is_found_by_its_surface(
    tmp_path: Path,
) -> None:
    """The Aramaic table read ביאת as itself; the Hebrew reader reads it as ביאה."""
    store, person = account(tmp_path)
    root = amud(tmp_path / "talmud")
    word(store, person, "arc", "ביאת", surface="בִּיאַת")
    looked(store, person, "s1", "ביאת")
    refile.refile(store, root)
    assert lists(store, person) == {"he": {"ביאה"}, "arc": set()}


def test_a_word_read_in_both_languages_in_its_line_stays(tmp_path: Path) -> None:
    store, person = account(tmp_path)
    root = amud(tmp_path / "talmud")
    word(store, person, "arc", "שמע")
    looked(store, person, "s2", "שמע")
    report = refile.refile(store, root)
    assert report.moves == [] and report.stayed == 1
    assert lists(store, person) == {"he": set(), "arc": {"שמע"}}


def test_a_word_already_where_it_belongs_or_never_looked_up_stays(tmp_path: Path) -> None:
    store, person = account(tmp_path)
    root = amud(tmp_path / "talmud")
    word(store, person, "arc", "קאי")
    looked(store, person, "s1", "קאי")
    word(store, person, "arc", "ביאה")
    assert refile.refile(store, root).moves == []
    assert lists(store, person) == {"he": set(), "arc": {"קאי", "ביאה"}}


def test_a_word_looked_up_elsewhere_in_its_own_language_stays(tmp_path: Path) -> None:
    """Looked up in Onkelos as Aramaic too: the daf alone does not decide it."""
    store, person = account(tmp_path)
    root = amud(tmp_path / "talmud")
    word(store, person, "arc", "שמש")
    looked(store, person, "s1", "שמש")
    looked(store, person, "v1", "שמש", document="onkelos")
    assert refile.refile(store, root).moves == []


def test_a_dry_run_changes_nothing_and_a_second_run_moves_nothing(tmp_path: Path) -> None:
    store, person = account(tmp_path)
    root = amud(tmp_path / "talmud")
    word(store, person, "arc", "שמש")
    looked(store, person, "s1", "שמש")
    revision = store.revision(store.person_by_id(person))  # type: ignore[arg-type]
    assert refile.refile(store, root, dry_run=True).moved == {"he": 1, "arc": 0}
    assert lists(store, person) == {"he": set(), "arc": {"שמש"}}
    assert store.revision(store.person_by_id(person)) == revision  # type: ignore[arg-type]
    refile.refile(store, root)
    assert store.revision(store.person_by_id(person)) > revision  # type: ignore[arg-type]
    assert refile.refile(store, root).moves == []


def test_a_word_the_other_list_has_keeps_that_list_s_mark(tmp_path: Path) -> None:
    store, person = account(tmp_path)
    root = amud(tmp_path / "talmud")
    word(store, person, "arc", "שמש")
    with store.write() as db:
        db.execute(
            "INSERT INTO word (person, language, lemma, status, seen)"
            " VALUES (?, 'he', 'שמש', 4, 9)",
            (person,),
        )
    looked(store, person, "s1", "שמש")
    refile.refile(store, root)
    assert lists(store, person) == {"he": {"שמש"}, "arc": set()}
    kept = store.db.execute(
        "SELECT status FROM word WHERE person = ? AND language = 'he'", (person,)
    ).fetchone()
    assert kept["status"] == 4


def test_undo_puts_a_run_back(tmp_path: Path) -> None:
    store, person = account(tmp_path)
    root = amud(tmp_path / "talmud")
    word(store, person, "arc", "שמש")
    looked(store, person, "s1", "שמש")
    report = refile.refile(store, root)
    assert refile.undo(store, report.run) == 2
    assert lists(store, person) == {"he": set(), "arc": {"שמש"}}
