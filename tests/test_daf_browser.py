"""The daf in the reader (targum-internal#775): laid out as Vilna printed it on a desk, every
word a card, and a word saved to the list of its language.

A daf built in memory the way the pipeline builds one: the Gemara's lines with their amud
addresses, Rashi and Steinsaltz beside them as commentaries, Rashi's words read as Hebrew.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from targum.models import (
    Annotation,
    Block,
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

GEMARA = [
    ("תנא היכא קאי דקתני מאימתי", "Berakhot 2a:1"),
    ("ותו מאי שנא דתני בערבית ברישא", "Berakhot 2a:2"),
]
RASHI = {"Berakhot 2a:1": "תנא היכא קאי – על מה הוא סומך"}
STEINSALTZ = {"Berakhot 2a:1": "התנא של משנתנו היכן הוא עומד", "Berakhot 2a:2": "ועוד מה שונה"}
ENGLISH = {"Berakhot 2a:1": "On what does the tanna base himself?", "Berakhot 2a:2": "And further"}


def _tokens(text: str, language_word: str = "") -> list[Token]:
    out, at = [], 0
    for word in text.split():
        if not any("\u05d0" <= letter <= "\u05ea" for letter in word):
            continue
        start = text.index(word, at)
        out.append(
            Token(
                start=start,
                end=start + len(word),
                surface=word,
                lemma=f"{language_word}{word}",
                band=3,
            )
        )
        at = start + len(word)
    return out


def daf(out: Path, reads: list[str] | None = None, daf_nav: dict | None = None) -> Path:
    heading = Segment(
        id="0000.head-aaaaaa",
        block_id="h0",
        block_index=0,
        index=0,
        kind=BlockKind.heading,
        level=2,
        text="ברכות ב.",
    )
    lines = [
        Segment(
            id=f"{n + 1:04d}.000-aaaaaa",
            block_id=f"b{n}",
            block_index=n + 1,
            index=n + 1,
            kind=BlockKind.verse,
            text=text,
            ref=ref,
        )
        for n, (text, ref) in enumerate(GEMARA)
    ]
    segments = [heading, *lines]
    document = Document(
        source="sefaria:arc:Berakhot 2a-2b",
        title="Berakhot 2",
        language="arc",
        blocks=[Block(id="b0", kind=BlockKind.verse, text=GEMARA[0][0])],
        content_hash="h",
    )
    segmented = SegmentedDocument(
        document_hash="h", language="arc", segmenter="test/1", segments=segments
    )
    by_ref = {segment.ref: segment.id for segment in lines}

    def rendering(name: str, language: str, said: dict[str, str]) -> Translation:
        return Translation(
            name=name,
            document_hash="h",
            source_language="arc",
            target_language=language,
            provider="published",
            kind="published",
            segments={by_ref[ref]: text for ref, text in said.items()},
        )

    english = rendering("Berakhot 2", "en", ENGLISH)
    rashi = rendering("Rashi on Berakhot 2a-2b", "he", RASHI)
    steinsaltz = rendering("Steinsaltz on Berakhot 2a-2b", "he", STEINSALTZ)
    annotation = Annotation(
        document_hash="h",
        language="arc",
        annotator="test/1",
        method="frequency",
        method_note="a test",
        tokens={segment.id: _tokens(segment.text, "targum:") for segment in lines},
    )

    def words_of(translation: Translation) -> Annotation:
        return Annotation(
            document_hash="h",
            language="he",
            annotator="test/1",
            method="frequency",
            method_note="a test",
            tokens={sid: _tokens(text) for sid, text in translation.segments.items()},
        )

    pages = render(
        document,
        segmented,
        [english, steinsaltz, rashi],
        out,
        annotation=annotation,
        commentary_words={
            words_key(rashi): words_of(rashi),
            words_key(steinsaltz): words_of(steinsaltz),
        },
        reads=reads,
        daf_nav=daf_nav,
    )
    return pages[0]


def test_a_reader_of_english_gets_the_daf_with_its_commentaries(tmp_path: Path) -> None:
    """Built from a reader's own press, the build knows which languages they read. Rashi
    and Steinsaltz are Hebrew beside the Aramaic, the daf's own as Rashi is the Torah's,
    and were taken away from a reader of English (2026-12-02)."""
    page = daf(tmp_path / "reader", reads=["en"]).read_text(encoding="utf-8")
    assert "Rashi on Berakhot" in page and "Steinsaltz on Berakhot" in page


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return daf(tmp_path_factory.mktemp("daf") / "reader")


@pytest.fixture
def page(chromium, built: Path):
    context = chromium.browser().new_context(viewport=WINDOW, reduced_motion="reduce")
    tab = context.new_page()
    faults: list[str] = []
    tab.on("pageerror", lambda error: faults.append(str(error)))
    tab.goto(built.as_uri())
    tab.wait_for_selector(".daf-page .pair.verse .w")
    yield tab, faults
    context.close()


STAGES = """
(language) => JSON.parse(localStorage.getItem('targum:vocab:' + language) || '{}')
"""


def test_the_daf_is_laid_out_as_print_on_a_desk(page) -> None:
    tab, faults = page
    assert tab.evaluate("() => document.body.classList.contains('daf')")
    laid = tab.evaluate(
        "() => ({pages: document.querySelectorAll('.daf-page').length,"
        " lines: document.querySelectorAll('.daf-page .pair.verse').length,"
        " rashi: document.querySelectorAll('.daf-page .daf-shell[data-who=rashi] .w').length})"
    )
    assert laid == {"pages": 1, "lines": 2, "rashi": 7}
    # Not paged: one page an amud.
    assert not tab.evaluate("() => document.body.classList.contains('paged')")
    assert faults == []


def test_a_gemara_word_tapped_and_saved_goes_to_the_aramaic_list(page) -> None:
    tab, _ = page
    tab.locator(".daf-page .pair.verse .w", has_text="היכא").first.click()
    tab.wait_for_selector("#gloss-card")
    tab.locator("#gloss-card .level", has_text="Learning").first.click()
    tab.wait_for_timeout(200)
    saved = tab.evaluate(STAGES, "arc")
    assert "targum:היכא" in saved, saved


def test_a_rashi_word_in_the_margin_goes_to_the_hebrew_list(page) -> None:
    tab, _ = page
    tab.locator(".daf-page .daf-shell[data-who=rashi] .w", has_text="סומך").first.click()
    tab.wait_for_selector("#gloss-card")
    tab.locator("#gloss-card .level", has_text="Learning").first.click()
    tab.wait_for_timeout(200)
    assert "סומך" in tab.evaluate(STAGES, "he")


def test_a_comment_lights_the_words_its_catchword_quotes(page) -> None:
    tab, _ = page
    tab.locator(".daf-page .daf-shell[data-who=rashi] .w", has_text="סומך").first.click()
    quoted = tab.evaluate(
        "() => Array.from(document.querySelectorAll('.w.daf-quoted')).map(w => w.textContent)"
    )
    assert quoted == ["תנא", "היכא", "קאי"]


def test_a_line_s_number_opens_steinsaltz_beside_it(page) -> None:
    tab, _ = page
    tab.locator(".daf-page .pair.verse .verse-number").first.click()
    tab.wait_for_selector(".daf-explain:not([hidden])")
    said = tab.locator(".daf-explain").inner_text()
    assert "התנא של משנתנו" in said and "On what does the tanna" in said
    assert "2a:1" in said.lower()
    # And it stands beside the page: the page made room.
    assert tab.evaluate("() => document.body.classList.contains('daf-explaining')")


def test_on_a_phone_the_gemara_is_the_spine_and_a_mark_opens_the_comments(
    chromium, built: Path
) -> None:
    context = chromium.browser().new_context(
        viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True
    )
    tab = context.new_page()
    tab.goto(built.as_uri())
    tab.wait_for_selector(".pair.verse .w")
    assert tab.evaluate("() => document.querySelectorAll('.daf-page').length") == 0
    tab.locator(".pair.verse:not([hidden]) .daf-mark").first.tap()
    tab.wait_for_selector(".daf-explain:not([hidden])")
    assert "סומך" in tab.locator(".daf-explain").inner_text()
    context.close()
