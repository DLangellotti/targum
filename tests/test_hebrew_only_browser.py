"""A Jewish text with no Orthodox English opens on its own text, in a real browser
(David, 2026-12-01, targum-internal#774): the Hebrew alone, no English column, nothing
offered for sale, and a tapped word still opens its card.

Skips itself unless Playwright and its Chromium are installed, as the reader's own browser
tests do.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from test_reader_browser import address, browser, opened  # noqa: F401

from targum.models import (
    Annotation,
    Block,
    BlockKind,
    Document,
    Segment,
    SegmentedDocument,
    Token,
)
from targum.pipeline import withheld_english
from targum.render import render

pytest.importorskip("playwright.sync_api", reason="Playwright is not installed")

WORDS = ["אבות", "הטומאות", "השרץ", "ושכבת", "זרע"]


def _hebrew_only(out: Path) -> Path:
    segments, tokens = [], {}
    for n in range(12):
        text = " ".join(WORDS)
        segment = Segment(
            id=f"{n:04d}.000-aaaaaa",
            block_id=f"b{n:04d}",
            block_index=n,
            index=n,
            text=text,
            kind=BlockKind.paragraph,
        )
        segments.append(segment)
        offset, marks = 0, []
        for word in WORDS:
            marks.append(
                Token(start=offset, end=offset + len(word), surface=word, lemma=word, band=2)
            )
            offset += len(word) + 1
        tokens[segment.id] = marks
    document = Document(
        source="memory",
        title="כלים",
        language="he",
        blocks=[Block(id="b0000", kind=BlockKind.paragraph, text=segments[0].text)],
        content_hash="h",
    )
    segmented = SegmentedDocument(
        document_hash="h", language="he", segmenter="test/1", segments=segments
    )
    annotation = Annotation(
        document_hash="h",
        language="he",
        annotator="test/1",
        method="frequency",
        method_note="a test",
        tokens=tokens,
    )
    pages = render(document, segmented, [withheld_english(segmented)], out, annotation=annotation)
    return pages[0]


@pytest.fixture(scope="module")
def reader(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return _hebrew_only(tmp_path_factory.mktemp("hebrew-only") / "reader")


def test_it_opens_on_the_hebrew_alone_and_a_word_opens_its_card(browser, reader: Path) -> None:  # noqa: F811
    context = opened(browser)
    page = context.new_page()
    try:
        page.goto(address(reader))
        page.wait_for_selector(".pair .src")
        seen = page.evaluate(
            """() => ({
                hebrew: [...document.querySelectorAll('.pair .src')]
                    .filter((p) => p.offsetParent).length,
                english: document.querySelectorAll('.pair .tr').length,
                waiting: !!document.getElementById('waiting-note'),
                translate: !!document.getElementById('translate-chapter'),
            })"""
        )
        assert seen["hebrew"] > 0, seen
        assert seen["english"] == 0, "an English column on a text with none"
        assert not seen["waiting"] and not seen["translate"], "a Translate press on it"

        page.locator(".pair .w").first.click()
        page.wait_for_selector("#gloss-card:not([hidden])")
        said = page.evaluate("() => document.getElementById('gloss-card').textContent")
        assert WORDS[0] in said, said
    finally:
        context.close()
