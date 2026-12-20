"""A saved word keeps what it came with in its line (targum-internal#782): the account's
half, and the Anki notes'.

A Hebrew verb saved from a line where it took a preposition keeps `Takes=ל`; a noun keeps
`Gender=Fem` or `Gender=Masc`. The first frame stays. Your Words draws it after the word
and both Anki paths write it in Word, while the voice still says the word alone. The
page's half, which reads the frame off the grammar line, is
`test_pages_browser.py::test_a_saved_verb_keeps_its_preposition_in_your_words`.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from targum import accounts, anki_send
from targum.accounts import Store, frame_of


def _store(tmp_path: Path) -> tuple[Store, Any]:
    store = Store(tmp_path / "db")
    person, _ = store.finish_sign_in(store.start_sign_in("r@example.com"))  # type: ignore[misc]
    return store, person


def _word(lemma: str, seen: int, **more: Any) -> dict[str, Any]:
    return {"language": "he", "lemma": lemma, "status": 2, "at": seen, "seen": seen, **more}


def _frame(store: Store, person: Any, lemma: str) -> str:
    row = store.db.execute(
        "SELECT frame FROM word WHERE person = ? AND lemma = ?", (person.id, lemma)
    ).fetchone()
    assert row is not None
    return str(row["frame"])


def test_the_frame_is_a_synced_word_field() -> None:
    assert accounts.SCHEMA_VERSION >= 76
    assert "frame" in accounts.KINDS["words"].fields


def test_an_older_database_gains_the_column_empty(tmp_path: Path) -> None:
    store, person = _store(tmp_path)
    store.push(person, {"words": [_word("ספר", store.began() + 10)]})
    store.db.close()
    raw = sqlite3.connect(tmp_path / "db")
    raw.execute("ALTER TABLE word DROP COLUMN frame")
    raw.commit()
    raw.close()
    again = Store(tmp_path / "db")
    assert _frame(again, person, "ספר") == ""


def test_a_verb_keeps_the_preposition_it_took_and_a_noun_its_gender(tmp_path: Path) -> None:
    store, person = _store(tmp_path)
    began = store.began()
    store.push(
        person,
        {
            "words": [
                _word("חיכה", began + 10, frame="Takes=ל"),
                _word("שולחן", began + 11, frame="Gender=Masc"),
                _word("ספר", began + 12),
            ]
        },
    )
    assert _frame(store, person, "חיכה") == "Takes=ל"
    assert _frame(store, person, "שולחן") == "Gender=Masc"
    assert _frame(store, person, "ספר") == ""
    pulled = {row["lemma"]: row for row in store.pull(person)["words"]}
    assert pulled["חיכה"]["frame"] == "Takes=ל"


def test_the_first_frame_stays(tmp_path: Path) -> None:
    """Saved again from a line where the verb took another preposition, or pushed by a
    page that sends "" or nothing, the word keeps the frame it was first saved with."""
    store, person = _store(tmp_path)
    began = store.began()
    store.push(person, {"words": [_word("דיבר", began + 10, frame="Takes=עם")]})
    store.push(person, {"words": [_word("דיבר", began + 20, frame="Takes=על")]})
    assert _frame(store, person, "דיבר") == "Takes=עם"
    store.push(person, {"words": [_word("דיבר", began + 30, frame="")]})
    store.push(person, {"words": [_word("דיבר", began + 40)]})
    assert _frame(store, person, "דיבר") == "Takes=עם"


def test_a_word_saved_bare_takes_a_frame_later(tmp_path: Path) -> None:
    store, person = _store(tmp_path)
    began = store.began()
    store.push(person, {"words": [_word("חיכה", began + 10, frame="")]})
    store.push(person, {"words": [_word("חיכה", began + 20, frame="Takes=ל")]})
    assert _frame(store, person, "חיכה") == "Takes=ל"


def test_only_a_frame_the_page_could_have_read_is_kept() -> None:
    assert frame_of("Takes=ל") == "Takes=ל"
    assert frame_of("Takes=ל,על") == "Takes=ל,על"
    assert frame_of("Gender=Fem") == "Gender=Fem"
    assert frame_of("Gender=Neut") == ""
    assert frame_of("Takes=למען") == "", "the long tail is meaning, not government"
    assert frame_of("Takes=<b>") == ""
    assert frame_of("anything") == ""
    assert frame_of(None) == ""


def test_an_anki_note_says_the_frame_and_the_voice_does_not() -> None:
    verb = {"lemma": "חיכה", "status": 2, "surface": "חיכה", "meaning": "wait", "note": ""}
    verb["frame"] = "Takes=ל"
    noun = {"lemma": "שולחן", "status": 2, "surface": "שולחן", "frame": "Gender=Masc"}
    plain = {"lemma": "ספר", "status": 2, "surface": "ספר", "frame": ""}
    assert anki_send.apkg_word(verb) == "חיכה ל־"
    assert anki_send.apkg_word(noun) == "שולחן (m)"
    assert anki_send.apkg_word(noun, "ru") == "שולחן (м)"
    assert anki_send.apkg_word(plain) == "ספר"
    assert anki_send.bare_word(verb) == "חיכה"
    assert anki_send.frame_said("Takes=ל,על") == "ל־ · על"
    line = {"before": "", "gap": "חיכיתי", "after": " לאוטובוס", "translation": "", "title": "T"}
    said = anki_send.note(verb, "he", line, None, None)
    assert said["term"] == "חיכיתי ל־"
    assert said["apkgWord"] == "חיכה ל־"
    assert said["apkgBare"] == "חיכה"
