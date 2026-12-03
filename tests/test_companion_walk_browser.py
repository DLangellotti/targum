"""A Torah portion with Onkelos and Rashi under each verse, in a real browser: their words
filed in the right list, and the arrows walking into them (David, 2026-12-03, "likewise
this should work in the parasha/torah pages with the rashi and the onkelos too").

A portion built in memory the way `targum parasha build` cuts one: Hebrew verses with
their words, Onkelos aligned beside them, and Rashi with his words read as Hebrew.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from targum.models import (
    Annotation,
    BlockKind,
    Document,
    Segment,
    SegmentedDocument,
    Token,
    Translation,
)
from targum.render import render
from targum.renderings import words_key

pytest.importorskip(
    "playwright.sync_api", reason="Playwright is not installed: uv sync --extra browser"
)

WINDOW = {"width": 1280, "height": 900}

VERSES = [
    ("בראשית ברא אלהים", "Genesis 1:1"),
    ("והארץ היתה תהו", "Genesis 1:2"),
]
ONKELOS = ["בקדמין ברא יי", "וארעא הות צדיא"]
RASHI = ["אמר רבי יצחק", "תהו ובהו"]


def _tokens(text: str) -> list[Token]:
    out, at = [], 0
    for word in text.split():
        start = text.index(word, at)
        out.append(Token(start=start, end=start + len(word), surface=word, lemma=word, band=3))
        at = start + len(word)
    return out


def portion(out: Path) -> Path:
    segments = [
        Segment(
            id="0000.000-aaaaaa",
            block_id="h0",
            block_index=0,
            index=0,
            kind=BlockKind.heading,
            level=2,
            text="ראשון",
        )
    ]
    for n, (text, ref) in enumerate(VERSES):
        segments.append(
            Segment(
                id=f"{n + 1:04d}.000-aaaaaa",
                block_id=f"b{n + 1}",
                block_index=n + 1,
                index=0,
                kind=BlockKind.verse,
                text=text,
                ref=ref,
            )
        )
    verses = segments[1:]
    document = Document(
        source="sefaria:Genesis",
        title="בראשית",
        language="he",
        blocks=[],
        content_hash="h",
        ingester="parasha/1",
    )
    segmented = SegmentedDocument(
        document_hash="h", language="he", segmenter="test/1", segments=segments
    )

    def rendering(name: str, language: str, lines: list[str], provider: str) -> Translation:
        return Translation(
            name=name,
            document_hash="h",
            source_language="he",
            target_language=language,
            provider=provider,
            segments={s.id: line for s, line in zip(verses, lines, strict=True)},
        )

    english = rendering("English", "en", ["In the beginning", "And the earth"], "null")
    onkelos = rendering("Onkelos", "arc", ONKELOS, "aligned")
    rashi = rendering("Rashi on Genesis", "he", RASHI, "null")
    annotation = Annotation(
        document_hash="h",
        language="he",
        annotator="test/1",
        method="frequency",
        method_note="a test",
        tokens={s.id: _tokens(s.text) for s in verses},
    )
    rashi_words = Annotation(
        document_hash="h",
        language="he",
        annotator="test/1",
        method="frequency",
        method_note="a test",
        tokens={s.id: _tokens(line) for s, line in zip(verses, RASHI, strict=True)},
    )
    render(
        document,
        segmented,
        [english, onkelos, rashi],
        out,
        annotation=annotation,
        commentary_words={words_key(rashi): rashi_words},
    )
    return out / "sec-0001.html" if (out / "sec-0001.html").exists() else out / "index.html"


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return portion(tmp_path_factory.mktemp("portion") / "reader")


def _open(chromium, built: Path, query: str = ""):
    context = chromium.browser().new_context(viewport=WINDOW, reduced_motion="reduce")
    tab = context.new_page()
    faults: list[str] = []
    tab.on("pageerror", lambda error: faults.append(str(error)))
    tab.goto(built.as_uri() + query)
    tab.wait_for_selector(".pair.verse .w")
    return context, tab, faults


@pytest.fixture
def page(chromium, built: Path):
    context, tab, faults = _open(chromium, built)
    tab.wait_for_selector('.cmp[data-companion="rashi"] .w')
    yield tab, faults
    context.close()


STAGES = """
(language) => JSON.parse(localStorage.getItem('targum:vocab:' + language) || '{}')
"""

ONKELOS_WORD = '.cmp[data-companion="targum"] .w'
RASHI_WORD = '.cmp[data-companion="rashi"] .w'
VERSE_WORD = ".pair.verse .src:not([hidden]) .w"


def _learning(tab, selector: str, text: str) -> None:
    tab.locator(selector, has_text=text).first.click()
    tab.wait_for_selector("#gloss-card:not([hidden])")
    tab.locator("#gloss-card .level", has_text="Learning").first.click()
    tab.wait_for_timeout(300)


def test_both_companions_are_shown_with_their_words(page) -> None:
    tab, faults = page
    shown = tab.evaluate(
        "() => ['targum', 'rashi'].map((k) => [...document.querySelectorAll("
        "'.cmp[data-companion=\"' + k + '\"]')].every((c) => !c.hidden))"
    )
    assert shown == [True, True]
    assert faults == []


def test_a_rashi_word_goes_to_the_hebrew_list(page) -> None:
    tab, _ = page
    _learning(tab, RASHI_WORD, "יצחק")
    assert "יצחק" in tab.evaluate(STAGES, "he")
    assert "יצחק" not in tab.evaluate(STAGES, "arc")


def test_an_onkelos_word_goes_to_the_aramaic_list(page) -> None:
    tab, _ = page
    _learning(tab, ONKELOS_WORD, "בקדמין")
    assert "בקדמין" in tab.evaluate(STAGES, "arc")
    assert "בקדמין" not in tab.evaluate(STAGES, "he")
