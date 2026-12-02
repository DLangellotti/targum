"""The Gemara's argument terms and the move each makes (`annotate.aramaic_moves`)."""

from __future__ import annotations

import json
from pathlib import Path

from targum import stages
from targum.annotate import aramaic
from targum.annotate.aramaic_moves import AMBIGUOUS, SHOWN_MOVES, moves, shown
from targum.annotate.closed import TALMUD_TERMS
from targum.models import Segment, Token
from targum.render.builder import _move_lines

ROOT = Path(__file__).resolve().parents[1]


def said(text: str, every: bool = False) -> list[tuple[str, str]]:
    segment = Segment(id="s", block_id="s", block_index=0, index=0, text=text, ref="")
    words = aramaic.tokens(segment)
    from targum.vocalize.base import strip_nikkud

    bare, _ = strip_nikkud(text)
    return moves(bare, [(t.start, t.end) for t in words], every=every)


def test_a_term_of_several_words_is_marked_on_every_word_and_the_longest_wins() -> None:
    # Berakhot 2a, as the William Davidson Edition prints it.
    assert said("מַאי טַעְמָא? מִשּׁוּם דִּכְתִיב") == [
        ("question", "מאי טעמא"),
        ("question", "מאי טעמא"),
        ("", ""),
        ("source", "דכתיב"),
    ]
    assert said("תָּא שְׁמַע: מֵאֵימָתַי")[:2] == [("source", "תא שמע")] * 2
    assert said("לָא קַשְׁיָא") == [("answer", "לא קשיא")] * 2


def test_a_phrase_is_never_read_across_punctuation() -> None:
    # מאי alone is flagged in the table (a question, or a restatement), so it is not
    # marked, and טעמא after a question mark does not make it מאי טעמא.
    assert said("מַאי? טַעְמָא") == [("", ""), ("", "")]


def test_a_flagged_or_ambiguous_term_is_not_marked_but_is_counted_for_the_eval() -> None:
    # אלא: "rather", and also plain "but"; והא: "but surely", and also "and this".
    assert said("אֶלָּא וְהָא") == [("", ""), ("", "")]
    assert said("אֶלָּא וְהָא", every=True) == [("answer", "אלא"), ("objection", "והא")]
    assert not shown("אלא") and not shown("מאי") and not shown("קשיא")
    assert all(term in TALMUD_TERMS and not shown(term) for term in AMBIGUOUS)


def test_written_short_it_answers_through_its_expansion() -> None:
    assert said("ת״ש מֵהָא") == [("source", "תא שמע"), ("", "")]


def test_only_the_five_moves_are_shown_and_every_term_shown_has_one() -> None:
    assert SHOWN_MOVES == ("source", "question", "objection", "answer", "verdict")
    assert not shown("גופא")  # a frame term: not a lens of its own
    assert {TALMUD_TERMS[t].move for t in TALMUD_TERMS if shown(t)} == set(SHOWN_MOVES)


def test_the_build_writes_the_move_and_the_term_on_the_words_line() -> None:
    text = "מיתיבי תא שמע"
    tokens = [
        Token(start=0, end=6, surface="מיתיבי", lemma="מיתיבי", band=0),
        Token(start=7, end=9, surface="תא", lemma="תא", band=0),
        Token(start=10, end=13, surface="שמע", lemma="שמע", band=0),
    ]
    lines = _move_lines(text, tokens)
    assert [lines[id(token)] for token in tokens] == [
        "Move=objection|Term=מיתיבי",
        "Move=source|Term=תא שמע",
        "Move=source|Term=תא שמע",
    ]


def test_the_gemara_alone_is_read_for_terms() -> None:
    from targum.render.builder import _is_gemara

    assert _is_gemara("Berakhot 2a:3") and _is_gemara("Taanit 23a:14")
    # Onkelos's וְהָא is "and behold", and Daniel is not the Gemara either.
    assert not _is_gemara("Onkelos Genesis 1:1") and not _is_gemara("Daniel 2:4")


def test_the_spot_is_covered_on_a_floor_that_exists() -> None:
    assert stages.facts("arc").covered["the argument terms and the move each makes"]
    floors = json.loads((ROOT / "evals" / "floors.json").read_text(encoding="utf-8"))
    named = {(f["system"], f["corpus"], f["metric"]) for f in floors}
    assert ("arc-moves/1", "davidson-berakhot", "move_precision") in named
    assert ("arc-moves/1", "davidson-berakhot", "move_recall") in named


def test_the_gold_is_the_davidson_english_over_berakhot() -> None:
    rows = [
        json.loads(line)
        for line in (ROOT / "evals" / "arc-moves-gold.jsonl").read_text("utf-8").splitlines()
    ]
    assert all(row["ref"].startswith("Berakhot ") for row in rows)
    assert not any(row["ref"].split(":")[0].endswith(("34b", "53b", "64a")) for row in rows)
    # Rendered no more times than the Aramaic has the term.
    for row in rows[:200]:
        held = {t for _, t in said(row["arc"], every=True) if t}
        assert set(row["rendered"]) <= held, row["ref"]
