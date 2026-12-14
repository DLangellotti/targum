"""Which segments of the Gemara are Hebrew, by rule (`talmud.hebrew`; David, 2026-12-02).

Read against Sefaria's own segments, saved by `scripts/measure_talmud_hebrew.py`'s cache
into `fixtures/sefaria/talmud-hebrew.json`: the amudim the hand table covers, the story
passages' other amudim, and a few for the print heads. Nothing in Hebrew or Aramaic is
written here: every segment read is the edition's.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

from targum.ingest.fetch import sefaria
from targum.talmud import hebrew

ROOT = Path(__file__).resolve().parent.parent
SAVED: dict[str, list[str]] = json.loads(
    (Path(__file__).parent / "fixtures" / "sefaria" / "talmud-hebrew.json").read_text(
        encoding="utf-8"
    )
)


def _measure() -> ModuleType:
    path = ROOT / "scripts" / "measure_talmud_hebrew.py"
    spec = importlib.util.spec_from_file_location("measure_talmud_hebrew", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def whys(amud: str) -> list[str]:
    return [one.why for one in hebrew.tag(SAVED[amud])]


# -- the Mishnah ----------------------------------------------------------------------


def test_a_print_head_is_read_whichever_way_its_tags_nest() -> None:
    """The edition sets `<big><strong>` and `<strong><big>` both; before 2026-12-02 the
    second was not read, and the Gemara after a Mishnah so headed read as its Hebrew."""
    gemara = next(s for s in SAVED["Bava Metzia 59b"] if s.startswith("<strong><big>"))
    assert hebrew.print_head(gemara) in ("מתני׳", "גמ׳")
    assert sefaria.print_head(gemara) == hebrew.print_head(gemara)
    assert hebrew.print_head("<big><strong>x</strong></big> y") == "x"
    assert hebrew.print_head("<strong><big>x</big></strong> y") == "x"
    assert hebrew.print_head("plain") == ""


def test_the_mishnah_runs_from_its_head_to_the_gemaras() -> None:
    said = whys("Berakhot 2a")
    gemara = next(n for n, s in enumerate(SAVED["Berakhot 2a"]) if hebrew.print_head(s) == "גמ׳")
    assert said[:gemara] == ["mishnah"] * gemara
    assert "mishnah" not in said[gemara:]


def test_a_mishnah_headed_in_plain_text_is_the_mishnah_too() -> None:
    """Pesachim 2a and Chullin 2a open `מַתְנִי׳ <big>…</big>`: the word in plain text and
    the Mishnah's first word set large after it."""
    for amud in ("Pesachim 2a", "Chullin 2a"):
        assert hebrew.print_head(SAVED[amud][0]) == ""
        assert whys(amud)[0] == "mishnah", amud


def test_a_chapters_close_ends_a_mishnah_and_is_not_one() -> None:
    """הדרן עלך is set large as a Mishnah's head is, and is the Gemara's Aramaic."""
    for amud in ("Pesachim 50a", "Sanhedrin 90a"):
        closes = [n for n, s in enumerate(SAVED[amud]) if hebrew.head_of(s).startswith("הדרן")]
        assert closes, amud
        for at in closes:
            assert whys(amud)[at] != "mishnah"


def test_a_mishnah_that_turns_the_page_is_carried_over() -> None:
    mishnah = [SAVED["Berakhot 2a"][0], SAVED["Berakhot 2a"][1]]
    assert hebrew.ends_in_mishnah(mishnah)
    assert not hebrew.ends_in_mishnah(SAVED["Berakhot 2a"])
    after = SAVED["Berakhot 2a"][1:3]
    assert hebrew.tag(after, in_mishnah=True)[0].why == "mishnah"
    assert hebrew.tag(after)[0].why != "mishnah"


# -- a baraita ------------------------------------------------------------------------


def test_a_baraita_with_an_aramaic_sentence_in_it_stays_aramaic() -> None:
    """Avodah Zarah 17a:12 opens with the Gemara's own Aramaic question before its
    וְהָתַנְיָא: the hand table calls it Hebrew, and the rule leaves it, because a segment
    with one Aramaic function word in it is never called Hebrew."""
    segment = SAVED["Avodah Zarah 17a"][11]
    assert hebrew.evidence(hebrew.words_of(segment)).aramaic >= 1
    assert whys("Avodah Zarah 17a")[11] == ""


def test_a_formula_opens_a_baraita_inside_a_segment_too() -> None:
    """Taanit 23a:4 quotes the Mishnah it is on (`… וכו׳.`) and then opens תָּנוּ רַבָּנַן."""
    assert hebrew.opened_inside(SAVED["Taanit 23a"][3])
    assert whys("Taanit 23a")[3] == "baraita"


def test_the_story_goes_on_in_hebrew_after_its_baraita() -> None:
    said = whys("Taanit 23a")
    assert said[3:6] == ["baraita", "continued", "continued"]


def counts(rules: tuple[str, ...]) -> tuple[int, int, int]:
    """Against the hand table, over the segments the story passages cover: Hebrew by
    both, by the rule only, by the table only."""
    universe = _measure().labelled()
    right = wrong = missed = 0
    for amud, covered in universe.items():
        tagged = hebrew.tag(SAVED[amud], rules=rules)
        table = sefaria.HEBREW_IN_TALMUD.get(amud, frozenset())
        for number in covered:
            if number > len(tagged):
                continue
            said, truth = tagged[number - 1].hebrew, number in table
            right += said and truth
            wrong += said and not truth
            missed += truth and not said
    return right, wrong, missed


def test_against_the_hand_table_every_call_is_right() -> None:
    """The floors, measured 2026-12-02 over the 51 segments the story passages cover, 23
    of them Hebrew by the hand table. By the default rules (David, 2026-12-02: the wider
    "clear" rule on): precision 100%, recall 69.6% (16 of 23). Precision is what is held,
    because a wrong Hebrew card is worse than none; recall may only rise."""
    right, wrong, missed = counts(hebrew.RULES)
    assert right + missed == 23
    assert wrong == 0, "precision 100%"
    assert right >= 16, "recall at least 16 of 23, 69.6%"


def test_without_the_wider_rule_recall_is_what_it_was() -> None:
    """The narrower rules alone, as first shipped: precision 100%, recall 39.1%."""
    right, wrong, missed = counts(("baraita", "continued"))
    assert wrong == 0
    assert right >= 9, "recall at least 9 of 23, 39.1%"


def test_a_segment_plainly_hebrew_is_hebrew_without_a_formula() -> None:
    """Shabbat 31a:7, the convert who came before Shammai: no formula opens it, and the
    hand table calls it Hebrew. So does the wider rule."""
    segment = SAVED["Shabbat 31a"][6]
    assert not hebrew.opened_inside(segment)
    assert hebrew.tag([segment])[0].why == "clear"
    assert hebrew.tag([segment], rules=("baraita", "continued"))[0].why == ""


@pytest.mark.parametrize("amud", sorted(sefaria.HEBREW_IN_TALMUD))
def test_where_the_hand_table_has_the_amud_it_is_the_word(amud: str) -> None:
    """The document of an amud the hand table covers reads as it always did: the table's
    segments and the Mishnah, and nothing the rule would add."""
    payload = {
        "edition": {"text": SAVED[amud]},
        "body": {"sections": [amud.split()[-1]], "textDepth": 2, "isSpanning": False},
    }
    document = sefaria.document_from_payload(payload, amud, sefaria.ARAMAIC)
    hebrew_refs = {b.ref for b in document.blocks if b.language == "he"}
    table = {f"{amud}:{n}" for n in sefaria.HEBREW_IN_TALMUD[amud]}
    mishnah = {
        f"{amud}:{n}" for n, one in enumerate(hebrew.tag(SAVED[amud], rules=()), 1) if one.hebrew
    }
    assert hebrew_refs == table | mishnah
    assert document.ingester == f"{sefaria.SefariaFetcher.name}+hebrew"


def test_elsewhere_a_baraita_is_hebrew_in_the_document() -> None:
    amud = "Berakhot 3a"
    payload = {
        "edition": {"text": SAVED[amud]},
        "body": {"sections": ["3a"], "textDepth": 2, "isSpanning": False},
    }
    document = sefaria.document_from_payload(payload, amud, sefaria.ARAMAIC)
    said = {b.ref: b.language for b in document.blocks if b.ref}
    tagged = hebrew.tag(SAVED[amud])
    assert any(one.why == "baraita" for one in tagged)
    for number, one in enumerate(tagged, start=1):
        assert (said[f"{amud}:{number}"] == "he") == one.hebrew


# -- clauses inside a segment (2026-12-14) ---------------------------------------------
#
# A word goes to the list of its clause's language, so the measure is by word: right, in
# the other language's list (wrong), or in neither (unsure). Measured against 349 clauses
# labelled by hand (`scripts/measure_talmud_hebrew.py --clauses`). The floors are what the
# rule scored when it was written; wrong may never rise and right may never fall.

CLAUSES: dict[str, list[str]] = json.loads(
    (Path(__file__).parent / "fixtures" / "sefaria" / "talmud-clauses.json").read_text(
        encoding="utf-8"
    )
)


def _clauses(amud: str, number: int) -> list[tuple[str, str]]:
    """One segment's clauses as (language, unpointed text)."""
    raw = CLAUSES[amud]
    texts = [hebrew._TAGS.sub("", one) for one in raw]
    found = hebrew.tag_clauses(texts, hebrew.tag(raw))[number - 1]
    text = texts[number - 1]
    return [(one.language, hebrew.unpointed(text[one.start : one.end])) for one in found]


@pytest.mark.parametrize(
    ("draw", "right", "wrong"), [("tuning", 0.917, 0.0069), ("held", 0.954, 0.0164)]
)
def test_by_word_a_clause_is_rarely_in_the_wrong_language(
    draw: str, right: float, wrong: float
) -> None:
    found = _measure().score_clauses(draw)
    words = found["right"] + found["wrong"] + found["unsure"]
    assert found["right"] / words >= right
    assert found["wrong"] / words <= wrong
    # And the segment rule alone, which this replaces for the lists, is far worse: a
    # third or more of the same words in the other language's list.
    assert found["segment_wrong"] / words > 0.3


def test_a_formula_is_the_gemaras_and_the_baraita_after_it_the_tannas() -> None:
    """Berakhot 2a:13: `כִּדְתַנְיָא:` is Aramaic, the verse quoted Hebrew, and the
    baraita's own words Hebrew, in a segment the segment rule calls Aramaic throughout."""
    said = _clauses("Berakhot 2a", 13)
    assert ("arc", "כדתניא:") in said
    assert ("he", "״ובא השמש וטהר״") in said
    assert any(lang == "he" and text.startswith("ביאת שמשו") for lang, text in said)
    assert any(lang == "arc" and text.startswith("והא קמשמע לן") for lang, text in said)


def test_two_words_of_formula_split_off_and_one_does_not() -> None:
    """`אָמַר מָר` hands over to the Mishnah's words; `תַּנָּא פָּתַח` is "the Tanna began",
    and the Gemara's own Aramaic."""
    said = _clauses("Berakhot 2a", 12)
    assert said[0] == ("arc", "אמר מר")
    assert said[1][0] == "he"
    assert all(lang != "he" for lang, _ in _clauses("Berakhot 2a", 11))


def test_a_clause_with_both_languages_in_it_is_unsure() -> None:
    """Neither list is better than the wrong one."""
    found = hebrew.clauses("אָמַר לֵיהּ שֶׁהָיָה אוֹמֵר.")[0]
    assert [one.language for one in found] == [""]


def test_a_quoted_verse_is_hebrew_inside_the_aramaic() -> None:
    said = _clauses("Berakhot 2a", 8)
    assert ("he", "״בשכבך ובקומך״") in said
    assert any(lang == "arc" and "דכתיב" in text for lang, text in said)


def test_the_mishnah_is_hebrew_clause_by_clause() -> None:
    assert {lang for lang, _ in _clauses("Berakhot 2a", 1)} == {"he"}


def test_clause_offsets_cover_the_words_and_never_overlap() -> None:
    for amud, raw in CLAUSES.items():
        texts = [hebrew._TAGS.sub("", one) for one in raw]
        for text, found in zip(texts, hebrew.tag_clauses(texts, hebrew.tag(raw)), strict=True):
            ends = 0
            for one in found:
                assert ends <= one.start < one.end <= len(text), amud
                ends = one.end
            covered = " ".join(text[one.start : one.end] for one in found)
            assert len(hebrew._clause_words(covered)) == len(hebrew._clause_words(text)), amud
