"""The move each argument term makes in the Gemara: Aramaic's seventh hard spot (design.md
§12, "Aramaic has a hard-spot list" and "Aramaic's lenses", 2026-10-25).

מיתיבי says an objection is coming before a word of it is read; תא שמע brings a source,
תיובתא closes the exchange. A learner meets these terms as moves, not as words, and on a
page the Gemara printed without punctuation the move is what stands in for it. So each
term the hand table holds (`closed.TALMUD_TERMS`, ling-arc's Berakhot count with
Mielziner's terms beside it) is found in the words, the longest first (מאי טעמא before
מאי), and every word of it is given the term's move. Only the term is marked, never the
clause after it: where an objection ends is a reading, and nothing here claims it.

Only the five moves design.md names are shown: a source quoted, a question, an objection,
an answer and a verdict. The table's sixth, the frame (גופא, בשלמא, איכא דאמרי), is not
yet a lens of its own. And a term the table flags (`Term.check`) is left unmarked: מאי
opens a question and also a restatement, אלא is "rather" and also plain "but", קשיא is
raised and also left standing, so the word alone does not say the move. Seven more are
left unmarked because the published English renders them as plain words too often
(`AMBIGUOUS`). What is left is measured against the William
Davidson English's renderings over all of Berakhot (`scripts/eval_aramaic_moves.py`).

Read off the words when the page is built, so a text already annotated shows it without
being annotated again.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from .closed import TALMUD_TERMS, argument_term

#: The eval's label for this rule.
NAME = "arc-moves/1"

#: The moves shown, in the order a sugya usually makes them, which is the lens's order.
SHOWN_MOVES: tuple[str, ...] = ("source", "question", "objection", "answer", "verdict")

#: Terms with no `check` that the William Davidson English, over Berakhot 2a–30b, renders
#: as plain words too often to mark on the word alone (`scripts/eval_aramaic_moves.py`,
#: 2026-12-02). והא is "but surely" and as often "and this" (והא קמשמע לן); כאן is "here …
#: there" and also עד כאן, "to this point"; לעולם is "in fact" and as often "always";
#: לימא is "shall we say" and also "let him say"; בעי is "he asked" and mostly "he
#: wants"; and איני and שאני are also the Hebrew of a baraita, "I am not" and "that I".
AMBIGUOUS: frozenset[str] = frozenset({"והא", "כאן", "לעולם", "לימא", "בעי", "איני", "שאני"})


#: A flagged term whose flag is about which kind of source it brings, not whether it
#: brings one: תא שמע brings a source as a proof or as an objection, and either way it
#: brings a source.
CHECKED_BUT_SHOWN: frozenset[str] = frozenset({"תא שמע"})


def shown(term: str) -> bool:
    """Whether a term is marked with its move on the page."""
    entry = TALMUD_TERMS.get(term)
    return (
        entry is not None
        and entry.move in SHOWN_MOVES
        and (not entry.check or term in CHECKED_BUT_SHOWN)
        and term not in AMBIGUOUS
    )


_PLAIN = re.compile(r"\s+")


def moves(
    text: str, spans: Sequence[tuple[int, int]], every: bool = False
) -> list[tuple[str, str]]:
    """The move of each word, with the term it is part of, as ("objection", "מיתיבי");
    ("", "") for a word that is part of no term shown.

    `spans` are the words' offsets into `text`, in order. A term of several words is found
    only where nothing but space stands between them, so a phrase is never read across a
    full stop or a question mark. `every` finds every term the table holds, shown or not,
    which is how the eval counts the terms a reader is not shown.
    """
    words = [text[start:end] for start, end in spans]
    out: list[tuple[str, str]] = [("", "")] * len(words)
    at = 0
    while at < len(words):
        run = [words[at]]
        for k in range(at + 1, min(len(words), at + 4)):
            if not _PLAIN.fullmatch(text[spans[k - 1][1] : spans[k][0]] or " "):
                break
            run.append(words[k])
        found = argument_term(run)
        if found is None or not (every or shown(found[0])):
            at += 1
            continue
        term, entry, taken = found
        for k in range(at, at + taken):
            out[k] = (entry.move, term)
        at += taken
    return out
