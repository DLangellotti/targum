"""The daf's Aramaic meanings are Steinsaltz's own words (targum-internal#775).

David, 2026-12-01: "Steinsaltz's bold literal spans read by rule and aligned to the
Aramaic, plus a hand table for the commonest misses. No model writes meanings, and the
tests must pin that every meaning traces to a bold span or a hand-table line."

Read against Berakhot 2a–2b as Sefaria holds it, saved in
`fixtures/sefaria/berakhot-2a-2b-editions.json`: the vocalized Gemara (`g`), the English
(`e`) and Steinsaltz's Hebrew (`h`), segment for segment, markup and all.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from targum.annotate import aramaic, closed, talmud_meanings
from targum.annotate.gloss import EDITION, edition_glossary, fill_from_cache
from targum.models import Annotation, Glossary, Token

SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "berakhot-2a-2b-editions.json"
EDITIONS: dict[str, list[str]] = json.loads(SAVED.read_text(encoding="utf-8"))
REFS = [f"Berakhot 2a:{n}" for n in range(1, 15)] + [
    f"Berakhot 2b:{n}" for n in range(1, len(EDITIONS["g"]) - 13)
]


def segments() -> list[tuple[str, str, str, str]]:
    return list(zip(REFS, EDITIONS["g"], EDITIONS["h"], EDITIONS["e"], strict=True))


@pytest.fixture(scope="module")
def found() -> dict[str, talmud_meanings.Meaning]:
    return talmud_meanings.meanings(segments())


def test_every_meaning_is_a_bold_span_of_its_segment(found) -> None:
    english = dict(zip(REFS, EDITIONS["e"], strict=True))
    for form, meaning in found.items():
        spans = talmud_meanings.bold_spans(english[meaning.ref])
        if meaning.by == "rule":
            assert meaning.english in [talmud_meanings.trimmed(span) for span in spans], form
        else:
            assert any(talmud_meanings.within(span, meaning.english) for span in spans), form


def test_every_hand_line_is_read_back_out_of_the_edition(found) -> None:
    for form, (ref, run) in talmud_meanings.HAND.items():
        assert form in found, f"{form}: {run!r} is not bold in {ref}"
        if found[form].by == "hand":
            assert found[form].english == run and found[form].ref == ref


def test_each_word_given_a_meaning_is_a_word_of_its_segment(found) -> None:
    gemara = dict(zip(REFS, EDITIONS["g"], strict=True))
    for form, meaning in found.items():
        folded = [
            talmud_meanings._folded(word) for word in talmud_meanings.words(gemara[meaning.ref])
        ]
        assert form in folded, (form, meaning.ref)


def test_the_rule_pairs_only_where_the_runs_agree() -> None:
    # Five English runs against six Hebrew ones: nothing is paired.
    assert not talmud_meanings.aligned("x", EDITIONS["g"][6], EDITIONS["h"][6], EDITIONS["e"][6])
    one = talmud_meanings.aligned(
        "Berakhot 2a:2", EDITIONS["g"][1], EDITIONS["h"][1], EDITIONS["e"][1]
    )
    assert [m.english for m in one] == []  # both runs are phrases, never one word


def test_a_pair_out_of_step_drops_its_whole_segment() -> None:
    """Berakhot 2b:15 agrees on five runs, and the second pairs one Aramaic word with
    "not conclude from this the time for": out of step, so none of it is used."""
    at = REFS.index("Berakhot 2b:15")
    assert not talmud_meanings.aligned(
        REFS[at], EDITIONS["g"][at], EDITIONS["h"][at], EDITIONS["e"][at]
    )


def test_the_meanings_double_what_the_hand_table_alone_gives(found) -> None:
    """Measured on 2a–2b's Gemara, outside quotation: 23.1% before, 47.9% after."""
    known = with_meaning = total = 0
    gemara = False
    for segment in EDITIONS["g"]:
        if "גמ׳" in talmud_meanings._POINTS.sub("", talmud_meanings._TAGS.sub("", segment)):
            gemara = True
        if not gemara:
            continue
        quoting = False
        for word in talmud_meanings.words(segment):
            if "״" in word and not (word.startswith("״") and word.endswith("״")):
                quoting = not quoting
            if word.startswith("״") or quoting:
                continue
            total += 1
            hand = aramaic.look_up(word)
            had = bool(hand and hand.headword and aramaic.sense(aramaic.HAND + hand.headword))
            known += had
            with_meaning += had or talmud_meanings._folded(word) in found
    assert total == 493
    assert round(known / total, 3) == 0.231
    assert round(with_meaning / total, 3) == 0.479


def _annotation(words: list[str]) -> Annotation:
    tokens, at = [], 0
    for word in words:
        tokens.append(Token(start=at, end=at + len(word), surface=word, lemma=word, band=3))
        at += len(word) + 1
    return Annotation(
        document_hash="h",
        language="arc",
        annotator="test/1",
        method="frequency",
        method_note="a test",
        tokens={"s1": tokens},
    )


def test_the_edition_glossary_is_the_hand_tables_and_the_edition_and_nothing_else(
    found, monkeypatch: pytest.MonkeyPatch
) -> None:
    from targum.annotate import gloss

    def bought(*_: Any, **__: Any) -> None:
        raise AssertionError("the daf's glossary asked the cache or a provider")

    monkeypatch.setattr(gloss, "build_glossary", bought)
    annotation = _annotation(["תנא", "היכא", "שמע", "בלבול"])
    given = talmud_meanings.glossed(
        [t for tokens in annotation.tokens.values() for t in tokens], found
    )
    glossary = edition_glossary(annotation, "en", given)
    assert glossary.provider == EDITION
    assert glossary.entries["תנא"] == "tanna"
    assert "בלבול" not in glossary.entries
    for lemma, said in glossary.entries.items():
        traced = (
            said == given.get(lemma)
            or said == closed.function_gloss("arc", lemma, "en")
            or said == aramaic.sense(lemma)
            or said in closed.TARGUM_GLOSSES.values()
        )
        assert traced, (lemma, said)


def test_a_rebuild_never_adds_to_the_edition_glossary() -> None:
    annotation = _annotation(["היכא"])
    held = Glossary(source_language="arc", target_language="en", provider=EDITION, entries={})

    class Provider:
        name = "anything"

        def gloss(self, *_: Any) -> None:
            raise AssertionError("a provider was asked")

    assert fill_from_cache(annotation, {"en": held}, ["en"], provider=Provider()) == {}


def test_a_talmud_row_s_build_takes_the_edition_s_meanings() -> None:
    from targum import pipeline

    assert pipeline.talmud_ref("sefaria:arc:Berakhot 2a-2b") == "Berakhot 2a-2b"
    assert pipeline.talmud_ref("sefaria:arc:Genesis") is None
    assert pipeline.talmud_ref("sefaria:Berakhot 2a") is None
