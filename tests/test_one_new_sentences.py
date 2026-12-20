"""Sentences where a saved word is the one the reader doesn't know (targum-internal#783):
the pick off the Tatoeba pool. The card's half is `test_yours_js.py`."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import test_serve
from test_serve import Postbox, call, sign_in

from targum.chat.exemplars import Exemplar, with_one_new

served = test_serve.served
postbox = test_serve.postbox


def _row(id_: int, hebrew: str, lemmas: set[str], *, original: bool = False) -> Exemplar:
    return Exemplar(
        id=id_, hebrew=hebrew, english=f"e{id_}", lemmas=frozenset(lemmas), by="u",
        original=original,
    )  # fmt: skip


POOL = [
    _row(1, "אני מחכה לאוטובוס הזה", {"אני", "חיכה", "אוטובוס", "זה"}),
    _row(2, "האוטובוס בא", {"אוטובוס", "בא"}),
    _row(3, "אוטובוס", {"אוטובוס"}),
    _row(4, "האוטובוס הירוק בא", {"אוטובוס", "ירוק", "בא"}),
    _row(5, "אני בא באוטובוס", {"אני", "בא", "אוטובוס"}, original=True),
    _row(6, "הספר על השולחן", {"ספר", "שולחן"}),
]


def test_only_sentences_where_the_word_is_the_one_unknown() -> None:
    picked = with_one_new(POOL, "אוטובוס", {"אני", "בא", "חיכה", "זה"})
    ids = [row.id for row in picked]
    assert 4 not in ids, "ירוק is a second word the reader doesn't know"
    assert 3 not in ids, "the word on its own is not a sentence"
    assert 6 not in ids
    assert ids == [5, 2, 1], "originals first, then shortest"


def test_at_most_three_and_none_without_the_word() -> None:
    many = [_row(n, "x" * n, {"אוטובוס", "בא"}) for n in range(1, 10)]
    assert len(with_one_new(many, "אוטובוס", {"בא"})) == 3
    assert with_one_new(POOL, "מטוס", {"אני", "בא"}) == []
    assert with_one_new([], "אוטובוס", {"בא"}) == []


def test_the_account_answers_from_the_reader_s_known_words(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`/account/word/sentences` picks against the words this reader knows, glosses in
    the page's language, credits Tatoeba, and answers nothing for a word already known,
    for a language with no pool, or signed out."""
    from urllib.parse import quote

    from test_anki_send import keep

    from targum.serve import Handler

    monkeypatch.setattr(Handler, "chats", SimpleNamespace(exemplars=POOL))
    port, token, _ = served
    cookie = sign_in(port, postbox)
    keep(port, token, cookie, [("אני", 9), ("בא", 9), ("אוטובוס", 2), ("זה", 9), ("חיכה", 9)])

    def ask(lemma: str, language: str = "he", who: str = cookie) -> tuple[int, Any]:
        path = f"/account/word/sentences?language={language}&lemma={quote(lemma)}&k={token}"
        status, said, _ = call(port, "GET", path, cookie=who)
        return status, said

    status, said = ask("אוטובוס")
    assert status == 200
    assert [one["id"] for one in said["sentences"]] == [5, 2, 1]
    assert said["sentences"][0] == {
        "id": 5,
        "text": "אני בא באוטובוס",
        "said": "e5",
        "by": "u",
        "link": "https://tatoeba.org/sentences/show/5",
    }
    assert ask("בא")[1]["sentences"] == [], "a word already known"
    assert ask("אוטובוס", "ru")[1]["sentences"] == []
    assert ask("אוטובוס", who="")[0] in (401, 404), "signed out, nothing"
