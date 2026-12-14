"""The Gemara's clause languages carried from the edition to the reader's rows
(targum-internal#779): set at ingest, kept on the segment, read clause by clause, and
shipped as one list per row.

Read against the saved amudim in `fixtures/sefaria/talmud-clauses.json`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from targum.annotate.aramaic import AramaicLemmatizer
from targum.ingest.fetch import sefaria
from targum.models import Block, BlockKind, Document, Segment, Token, Tongue
from targum.segment.base import segment_document

SAVED: dict[str, list[str]] = json.loads(
    (Path(__file__).parent / "fixtures" / "sefaria" / "talmud-clauses.json").read_text(
        encoding="utf-8"
    )
)


def ingested(amud: str = "Berakhot 2a") -> Document:
    payload: dict[str, Any] = {
        "edition": {"text": SAVED[amud], "versionTitle": "William Davidson"},
        "body": {"sections": [amud.split()[-1]], "textDepth": 2, "ref": amud},
    }
    return sefaria.document_from_payload(payload, amud, "arc")


def by_ref(document: Document) -> dict[str, Block]:
    return {block.ref: block for block in document.blocks if block.ref}


def said(block: Block) -> list[tuple[str, str]]:
    return [(one.language, block.text[one.start : one.end].strip()) for one in block.tongues or ()]


def test_a_baraita_inside_the_gemara_s_line_is_hebrew() -> None:
    line = by_ref(ingested())["Berakhot 2a:13"]
    assert line.language is None
    found = said(line)
    assert [language for language, _ in found] == ["arc", "he"]
    assert found[0][1].endswith("כִּדְתַנְיָא:")
    assert "בִּיאַת שִׁמְשׁוֹ" in found[1][1]


def test_the_mishnah_and_a_plain_aramaic_line_carry_no_tongues() -> None:
    lines = by_ref(ingested())
    assert lines["Berakhot 2a:1"].language == "he" and lines["Berakhot 2a:1"].tongues is None
    assert lines["Berakhot 2a:7"].tongues is None


def test_tongues_cover_the_line_in_order_and_land_on_words() -> None:
    for block in ingested().blocks:
        if not block.tongues:
            continue
        assert block.tongues[0].start == 0 and block.tongues[-1].end == len(block.text)
        for one, after in zip(block.tongues, block.tongues[1:], strict=False):
            assert one.end == after.start and one.language != after.language
            # A clause begins on a word, never inside one.
            assert block.text[after.start - 1] == " ", block.ref


def test_a_line_keeps_its_tongues_through_the_segmenter() -> None:
    class Whole:
        name = "whole/1"

        def split(self, texts: list[str], language: str) -> list[list[str]]:
            return [[text] for text in texts]

    document = ingested()
    segmented = segment_document(document, Whole())
    line = next(one for one in segmented.segments if one.ref == "Berakhot 2a:13")
    block = by_ref(document)["Berakhot 2a:13"]
    assert line.tongues == block.tongues
    word = line.text.index("כַּפָּרָתוֹ")
    assert line.language_at(word, "arc") == "he"
    assert line.language_at(0, "arc") == "arc"


class Hebrew:
    """The Hebrew reader's part: every word, with HE: before its lemma."""

    name = "fake-hebrew/1"

    def __init__(self) -> None:
        self.asked: list[tuple[str, str]] = []

    def lemmas(self, segments: list[Segment], language: str) -> dict[str, list[Token]]:
        out: dict[str, list[Token]] = {}
        for segment in segments:
            self.asked.append((segment.text, language))
            tokens, at = [], 0
            for word in segment.text.split():
                start = segment.text.index(word, at)
                at = start + len(word)
                tokens.append(Token(start=start, end=at, surface=word, lemma=f"HE:{word}", band=0))
            out[segment.id] = tokens
        return out


def test_a_line_is_read_a_clause_at_a_time_and_put_back_in_place() -> None:
    text = "תנא קאי ובא השמש וטהר"
    verse = text.index("ובא")
    line = Segment(
        id="s1",
        block_id="b1",
        block_index=1,
        index=0,
        kind=BlockKind.verse,
        text=text,
        tongues=[
            Tongue(start=0, end=verse, language="arc"),
            Tongue(start=verse, end=len(text), language="he"),
        ],
    )
    hebrew = Hebrew()
    found = AramaicLemmatizer(hebrew).lemmas([line], "arc")["s1"]
    assert hebrew.asked == [("ובא השמש וטהר", "he")]
    assert [text[one.start : one.end] for one in found] == text.split()
    assert [one.lemma.startswith("HE:") for one in found] == [False, False, True, True, True]


def test_the_annotator_keeps_its_name() -> None:
    """A text without tongues reads as it did, and the daf is cut afresh by `talmud build`
    anyway: a rename would only re-read every Aramaic text on the box at the next deploy."""
    assert AramaicLemmatizer(Hebrew()).name.startswith("aramaic/2+")
