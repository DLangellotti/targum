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
    Tongue,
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


def daf(
    out: Path,
    reads: list[str] | None = None,
    daf_nav: dict | None = None,
    *,
    gemara: list[tuple[str, str]] | None = None,
    comments: dict[str, dict[str, str]] | None = None,
    mishnah: frozenset[str] = frozenset(),
    tongues: dict[str, list[Tongue]] | None = None,
) -> Path:
    """A daf built in memory: by default the two lines of 2a with Rashi on the first;
    `gemara` and `comments` (each commentator's lines by ref) for a page of another
    shape. The lines `mishnah` names are Hebrew, as the Mishnah on an amud is, with
    Hebrew lemmas: the shape of the live 2a, where Rashi quotes the Mishnah's words."""
    gemara = gemara or GEMARA
    comments = comments or {"Rashi": RASHI}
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
            language="he" if ref in mishnah else None,
            tongues=(tongues or {}).get(ref),
        )
        for n, (text, ref) in enumerate(gemara)
    ]
    segments = [heading, *lines]
    document = Document(
        source="sefaria:arc:Berakhot 2a-2b",
        title="Berakhot 2",
        language="arc",
        blocks=[Block(id="b0", kind=BlockKind.verse, text=gemara[0][0])],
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
            segments={by_ref[ref]: text for ref, text in said.items() if ref in by_ref},
        )

    english = rendering("Berakhot 2", "en", ENGLISH)
    commentaries = [
        rendering(f"{who} on Berakhot 2a-2b", "he", said) for who, said in comments.items()
    ]
    steinsaltz = rendering("Steinsaltz on Berakhot 2a-2b", "he", STEINSALTZ)
    annotation = Annotation(
        document_hash="h",
        language="arc",
        annotator="test/1",
        method="frequency",
        method_note="a test",
        tokens={
            segment.id: _tokens(segment.text, "" if segment.ref in mishnah else "targum:")
            for segment in lines
        },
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
        [english, steinsaltz, *commentaries],
        out,
        annotation=annotation,
        commentary_words={
            **{words_key(one): words_of(one) for one in commentaries},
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


#: A word's shade where it stands, by the selector it is found with and its text.
SHADE = """
([selector, text]) => {
  const word = [...document.querySelectorAll(selector)].find((w) => w.textContent === text);
  return word ? word.getAttribute('data-status') : 'missing';
}
"""

RASHI_WORD = ".daf-page .daf-shell[data-who=rashi] .w"
GEMARA_WORD = ".daf-page .pair.verse .src:not([hidden]) .w"


def _learning(tab, selector: str, text: str) -> None:
    tab.locator(selector, has_text=text).first.click()
    tab.wait_for_selector("#gloss-card:not([hidden])")
    tab.locator("#gloss-card .level", has_text="Learning").first.click()
    tab.wait_for_timeout(300)


def _reopened(tab) -> None:
    tab.reload()
    tab.wait_for_selector(".daf-page .daf-shell .w")
    tab.wait_for_timeout(300)


def test_a_rashi_word_marked_is_shaded_at_once_and_on_the_next_visit(page) -> None:
    """David, 2026-12-03: "marking is not working on the rashi or tosefot". The mark was
    kept, and never drawn: the margins stand outside their verse, where the redraw after a
    mark did not look, and the commentaries' words arrive after the store was read, so a
    reload drew them bare too."""
    tab, faults = page
    _learning(tab, RASHI_WORD, "סומך")
    assert tab.evaluate(SHADE, [RASHI_WORD, "סומך"]) == "2", "not drawn when marked"
    _reopened(tab)
    assert tab.evaluate(SHADE, [RASHI_WORD, "סומך"]) == "2", "not drawn on the next visit"
    assert faults == []


def test_a_word_of_steinsaltz_goes_to_the_hebrew_list(page) -> None:
    tab, _ = page
    tab.locator(".daf-page .pair.verse .verse-number").first.click()
    tab.wait_for_selector(".daf-explain:not([hidden]) .w")
    _learning(tab, ".daf-explain .w", "משנתנו")
    assert "משנתנו" in tab.evaluate(STAGES, "he")
    assert "משנתנו" not in tab.evaluate(STAGES, "arc")
    assert tab.evaluate(SHADE, [".daf-explain .w", "משנתנו"]) == "2"


@pytest.fixture(scope="module")
def with_mishnah(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return daf(tmp_path_factory.mktemp("mishnah") / "reader", mishnah=frozenset({"Berakhot 2a:1"}))


def test_a_mishnah_word_marked_stays_marked(chromium, with_mishnah: Path) -> None:
    """David, 2026-12-03: "the words I mark keep on refreshing in the gemara too". The
    Mishnah on 2a is Hebrew, and Rashi quotes its words: the two were one word in the
    Hebrew list and two on the page, and Rashi's, unmarked, took the Mishnah's mark out of
    the list on every save. Gone on the next visit, and never sent to the account."""
    context = chromium.browser().new_context(viewport=WINDOW, reduced_motion="reduce")
    tab = context.new_page()
    tab.goto(with_mishnah.as_uri())
    tab.wait_for_selector(".daf-page .daf-shell .w")
    _learning(tab, GEMARA_WORD, "היכא")
    assert "היכא" in tab.evaluate(STAGES, "he"), "the save took it out of the list"
    # Rashi's היכא is the same Hebrew word, and says so.
    assert tab.evaluate(SHADE, [RASHI_WORD, "היכא"]) == "2"
    _learning(tab, GEMARA_WORD, "דקתני")
    _reopened(tab)
    assert tab.evaluate(SHADE, [GEMARA_WORD, "היכא"]) == "2"
    assert tab.evaluate(SHADE, [GEMARA_WORD, "דקתני"]) == "2"
    assert tab.evaluate(SHADE, [RASHI_WORD, "היכא"]) == "2"
    context.close()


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


# -- the columns never overlap (David, 2026-12-03: "words on top of words") -------------

#: Words to make a full amud of: a long Gemara, and Rashi and Tosafot long enough to run
#: on across the page under it, as most amudim do. Pointed, as the edition's Gemara is.
WORDS = (
    "תַּנָּא הֵיכָא קָאֵי דְּקָתָנֵי מֵאֵימָתַי וְתוּ מַאי שְׁנָא דְּתָנֵי בְּעַרְבִית בְּרֵישָׁא "
    "וּמִמַּאי דְּהַאי וּבָא הַשֶּׁמֶשׁ וְטָהַר לָא מְעַכְּבָא יוֹמָא אִיבָּעֵית אֵימָא קְרָא "
    "דִּכְתִיב מְבַעֲתַתְּ אָמַר רַבִּי יוֹחָנָן"
).split()


def _run(seed: int, count: int) -> str:
    import random

    pick = random.Random(seed)
    return " ".join(pick.choice(WORDS) for _ in range(count))


#: Two amudim of the shapes that overlapped on the corpus (2026-12-03), each drawn one
#: over the other before the fix: a Gemara with Rashi and Tosafot both running on across
#: the page under it (Berakhot 2a's shape, the renderer's "stairs"), and one with Rashi
#: alone (Ketubot 77b's, the renderer's edge case, which sizes the margin from the comment
#: and not the Gemara). Lines, words a line, Rashi's words a line, Tosafot's.
SHAPES = {"rashi-and-tosafot": (10, 24, 40, 90), "rashi-alone": (14, 34, 20, 0)}


def _amud(shape: str) -> tuple[list[tuple[str, str]], dict[str, dict[str, str]]]:
    lines, words, rashi, tosafot = SHAPES[shape]
    gemara = [(_run(n, words), f"Berakhot 2a:{n + 1}") for n in range(lines)]
    comments = {
        "Rashi": {
            ref: f"{_run(100 + n, 3)} – {_run(200 + n, rashi)}" for n, (_, ref) in enumerate(gemara)
        }
    }
    if tosafot:
        comments["Tosafot"] = {
            ref: f"{_run(300 + n, 3)} – {_run(400 + n, tosafot)}"
            for n, (_, ref) in enumerate(gemara)
        }
    return gemara, comments


#: Every run of text in the three columns as the rectangles its lines are drawn in, and
#: each pair from two different columns that cross by more than two pixels each way; and
#: any line drawn below the page's own box, onto what follows it.
OVERLAPS = """
() => {
  function rects(root) {
    const out = [];
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (!/\\S/.test(node.nodeValue)) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      for (const r of range.getClientRects()) if (r.width > 0.5 && r.height > 0.5) out.push(r);
    }
    return out;
  }
  const found = { crossed: 0, below: 0, columns: 0 };
  for (const page of document.querySelectorAll('.daf-page')) {
    const columns = ['main', 'inner', 'outer'].map(
      (name) => rects(page.querySelector(`[class*="styles_${name}"] > [class*="styles_text"]`))
    );
    found.columns += columns.filter((one) => one.length).length;
    const edge = page.getBoundingClientRect().bottom;
    for (let i = 0; i < 3; i++) {
      found.below += columns[i].filter((r) => r.bottom > edge + 2).length;
      for (let j = i + 1; j < 3; j++)
        for (const a of columns[i])
          for (const b of columns[j]) {
            const x = Math.min(a.right, b.right) - Math.max(a.left, b.left);
            const y = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
            if (x > 2 && y > 2) found.crossed++;
          }
    }
  }
  return found;
}
"""


@pytest.fixture(scope="module", params=sorted(SHAPES))
def full(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Path:
    gemara, comments = _amud(request.param)
    return daf(tmp_path_factory.mktemp("full") / "reader", gemara=gemara, comments=comments)


@pytest.mark.parametrize("width", [1280, 1440])
def test_no_column_of_the_daf_is_drawn_over_another(chromium, full: Path, width: int) -> None:
    """The Gemara's last lines ran down over the comments that go on across the page
    under it (David, 2026-12-03, on Berakhot 2a: "words on top of words"). The renderer
    works the columns' heights out from areas, and was told line heights the page did not
    draw (31px and 21px against 39px and 23px); where one margin is short or empty it
    sizes the other from the comment alone. The page now holds its lines to what the
    renderer is told, and measures itself as drawn, holding a margin down beside the
    Gemara wherever the Gemara still runs past it. Both shapes failed before."""
    context = chromium.browser().new_context(
        viewport={"width": width, "height": 900}, reduced_motion="reduce"
    )
    tab = context.new_page()
    tab.goto(full.as_uri())
    tab.wait_for_function("document.body.classList.contains('daf-laid')")
    found = tab.evaluate(OVERLAPS)
    assert found["columns"] >= 2, "the page has its Gemara and a margin with text in it"
    assert (found["crossed"], found["below"]) == (0, 0)
    # Laid out again in the width Steinsaltz leaves it, it still holds.
    tab.locator(".daf-page .pair.verse .verse-number").first.click()
    tab.wait_for_selector(".daf-explain:not([hidden])")
    found = tab.evaluate(OVERLAPS)
    assert (found["crossed"], found["below"]) == (0, 0)
    context.close()


# -- the word's card stands over Steinsaltz (David, 2026-12-03) ---------------------------

#: The open card's box, whether it is drawn on top at its centre, and whether all of it is
#: inside the window.
CARD_ON_TOP = """
() => {
  const card = document.getElementById('gloss-card');
  if (!card || card.hidden) return null;
  const r = card.getBoundingClientRect();
  const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  const corners = [[r.left + 12, r.top + 12], [r.right - 12, r.top + 12],
                   [r.left + 12, r.bottom - 12], [r.right - 12, r.bottom - 12]];
  return {
    onTop: !!hit && card.contains(hit),
    cornersOnTop: corners.every(([x, y]) => card.contains(document.elementFromPoint(x, y))),
    inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight,
  };
}
"""


@pytest.mark.parametrize(
    "window",
    [
        {"viewport": {"width": 1280, "height": 900}},
        {"viewport": {"width": 1440, "height": 900}},
        {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True},
    ],
    ids=["1280", "1440", "phone"],
)
@pytest.mark.parametrize("where", ["steinsaltz", "gemara"])
def test_a_word_s_card_stands_over_steinsaltz(
    chromium, built: Path, window: dict, where: str
) -> None:
    """With Steinsaltz open, a word tapped in it, or in the Gemara beside it, opened its
    card under the panel: the card at the floating 20, the panel at 30, so only its edge,
    "ignore" and Ask showed past the panel (David, 2026-12-03, Berakhot 2a at a desk)."""
    context = chromium.browser().new_context(reduced_motion="reduce", **window)
    tab = context.new_page()
    tab.goto(built.as_uri())
    tab.wait_for_selector(".pair.verse .w")
    phone = window["viewport"]["width"] < 768
    if phone:
        tab.locator(".pair.verse:not([hidden]) .daf-mark").first.tap()
    else:
        tab.wait_for_selector(".daf-page .pair.verse .w")
        tab.locator(".daf-page .pair.verse .verse-number").first.click()
    tab.wait_for_selector(".daf-explain:not([hidden])")
    if where == "steinsaltz":
        word = tab.locator(".daf-explain .cmp-text .w").first
    elif phone:
        word = tab.locator(".pair.verse:not([hidden]) .src:not([hidden]) .w").first
    else:
        word = tab.locator(".daf-page .pair.verse .w").first
    if phone and where == "gemara":
        # The line's number has a thumb's reach of its own, and it once lay over the
        # line's first row of words, so a tap on the first word opened Steinsaltz.
        hit = """(word) => { const r = word.getBoundingClientRect();
          const at = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          return !!at && word.contains(at); }"""
        assert word.evaluate(hit), "the line's number lies over its first word"
    if phone:
        word.tap()
    else:
        word.click()
    tab.wait_for_selector("#gloss-card:not([hidden])")
    tab.wait_for_timeout(300)
    assert tab.evaluate(CARD_ON_TOP) == {"onTop": True, "cornersOnTop": True, "inside": True}
    context.close()


# -- the arrows walk the margins too (David, 2026-12-03) --------------------------------

TOSAFOT = {"Berakhot 2a:2": "ותו – קשיא ליה"}

#: Where the arrows stand: the word, and the column it is in.
STANDING = """
() => {
  const word = document.querySelector('.w.queued');
  if (!word) return null;
  const shell = word.closest('.daf-shell');
  const who = !shell ? 'gemara'
    : shell.closest('.daf-explain') ? 'steinsaltz' : shell.getAttribute('data-who');
  return [who, word.textContent, document.activeElement === word];
}
"""


@pytest.fixture(scope="module")
def with_tosafot(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return daf(
        tmp_path_factory.mktemp("tosafot") / "reader",
        comments={"Rashi": RASHI, "Tosafot": TOSAFOT},
    )


@pytest.fixture
def margins(chromium, with_tosafot: Path):
    context = chromium.browser().new_context(viewport=WINDOW, reduced_motion="reduce")
    tab = context.new_page()
    faults: list[str] = []
    tab.on("pageerror", lambda error: faults.append(str(error)))
    tab.goto(with_tosafot.as_uri())
    tab.wait_for_selector(".daf-page .daf-shell[data-who=tosafot] .w")
    yield tab, faults
    context.close()


def _walk(tab, key: str, times: int) -> list:
    out = []
    for _ in range(times):
        tab.keyboard.press(key)
        out.append(tab.evaluate(STANDING))
    return out


def test_the_arrows_walk_the_gemara_then_rashi_then_tosafot_and_back(margins) -> None:
    """Hebrew reads to the left, so ← is onward: down the Gemara, then Rashi's inner
    margin, then Tosafot's outer one, a column at a time as print is read; → walks back
    the same way, out of the margins into the Gemara."""
    tab, faults = margins
    onward = _walk(tab, "ArrowLeft", 5 + 6 + 7 + 3)
    columns = [step[0] for step in onward]
    assert columns == ["gemara"] * 11 + ["rashi"] * 7 + ["tosafot"] * 3, onward
    assert [step[1] for step in onward[11:13]] == ["תנא", "היכא"]
    assert onward[-1][1] == "ליה" and all(step[2] for step in onward), "the word has the focus"
    back = _walk(tab, "ArrowRight", 3 + 7 + 1)
    assert [step[0] for step in back] == ["tosafot"] * 2 + ["rashi"] * 7 + ["gemara"] * 2
    assert [step[1] for step in back[-2:]] == ["ברישא", "בערבית"]
    assert faults == []


def test_a_tap_in_rashi_is_where_the_arrows_go_on_from(margins) -> None:
    tab, _ = margins
    tab.locator(RASHI_WORD, has_text="הוא").first.click()
    tab.wait_for_selector("#gloss-card:not([hidden])")
    tab.keyboard.press("ArrowLeft")
    assert tab.evaluate(STANDING) == ["rashi", "סומך", True]
    tab.keyboard.press("ArrowLeft")
    assert tab.evaluate(STANDING)[:2] == ["tosafot", "ותו"]


def test_the_card_follows_the_arrows_into_the_margin_and_the_word_is_in_view(margins) -> None:
    tab, _ = margins
    tab.locator(GEMARA_WORD, has_text="בערבית").first.click()
    tab.keyboard.press("ArrowLeft")
    assert tab.evaluate(STANDING)[:2] == ["gemara", "ברישא"]
    tab.keyboard.press("Enter")  # what it means: the card, which then rides the arrows
    tab.wait_for_selector("#gloss-card:not([hidden])")
    tab.keyboard.press("ArrowLeft")
    standing = tab.evaluate(STANDING)
    assert standing[:2] == ["rashi", "תנא"]
    card = tab.evaluate(
        "() => { const c = document.getElementById('gloss-card');"
        " const w = document.querySelector('.w.queued');"
        " const b = w.getBoundingClientRect();"
        " return {up: !c.hidden, about: w.classList.contains('looked-up'),"
        " seen: b.top >= 0 && b.bottom <= innerHeight}; }"
    )
    assert card == {"up": True, "about": True, "seen": True}


def test_brackets_jump_from_column_to_column(margins) -> None:
    tab, _ = margins
    tab.keyboard.press("ArrowLeft")
    assert tab.evaluate(STANDING)[0] == "gemara"
    tab.keyboard.press("BracketRight")
    assert tab.evaluate(STANDING)[:2] == ["rashi", "תנא"]
    tab.keyboard.press("BracketRight")
    assert tab.evaluate(STANDING)[:2] == ["tosafot", "ותו"]
    tab.keyboard.press("BracketLeft")
    assert tab.evaluate(STANDING)[:2] == ["rashi", "תנא"]
    tab.keyboard.press("BracketLeft")
    assert tab.evaluate(STANDING)[:2] == ["gemara", "תנא"]
    # Named in the Keys card, once.
    assert tab.locator("#keys dt.daf-columns-key").count() == 1


def test_a_word_walked_to_in_a_long_margin_is_brought_into_view(chromium, full: Path) -> None:
    """The margins are long and set small: every word the arrows stand on there is on the
    screen, scrolled to where it is not. Walked back, which is every word: onward is the
    words not met yet, and a made-up amud repeats its words."""
    context = chromium.browser().new_context(viewport=WINDOW, reduced_motion="reduce")
    tab = context.new_page()
    tab.goto(full.as_uri())
    tab.wait_for_function("document.body.classList.contains('daf-laid')")
    tab.keyboard.press("ArrowLeft")
    tab.keyboard.press("BracketRight")
    tab.keyboard.press("BracketRight")
    if tab.evaluate(STANDING)[0] != "tosafot":
        pytest.skip("Rashi alone: no column after his to walk back from")
    unseen, scrolled, columns = [], 0, set()
    for _ in range(150):
        tab.keyboard.press("ArrowRight")
        box = tab.evaluate(
            "() => { const b = document.querySelector('.w.queued').getBoundingClientRect();"
            " return [b.top, b.bottom, innerHeight, scrollY]; }"
        )
        columns.add(tab.evaluate(STANDING)[0])
        scrolled = max(scrolled, box[3])
        if box[0] < 0 or box[1] > box[2]:
            unseen.append(box)
    assert unseen == []
    assert "rashi" in columns and scrolled > 0, "the walk went down the margin"
    context.close()


# -- a phrase kept in any column (David, 2026-12-04: "I should be able to save phrases
# here", over a span selected in the margin) -------------------------------------------

#: The cell a column's words stand in, by where the phrase is dragged.
COLUMN = {
    "gemara": ".daf-page .pair.verse .src:not([hidden])",
    "rashi": ".daf-page .daf-shell[data-who=rashi] .cmp-text",
    "tosafot": ".daf-page .daf-shell[data-who=tosafot] .cmp-text",
    "steinsaltz": ".daf-explain .cmp-text",
}


def _steinsaltz(tab) -> None:
    tab.locator(".daf-page .pair.verse .verse-number").first.click()
    tab.wait_for_selector(".daf-explain:not([hidden]) .w")


def _drag(tab, cell: str, count: int) -> None:
    """From a column's first word to its `count`th, the way a reader drags."""
    box = tab.evaluate(
        """([cell, count]) => {
          const ws = document.querySelector(cell).querySelectorAll('.w');
          ws[0].scrollIntoView({block: 'center'});
          const a = ws[0].getBoundingClientRect(), b = ws[count - 1].getBoundingClientRect();
          return {x1: a.right - 1, y1: a.top + a.height / 2,
                  x2: b.left + 1, y2: b.top + b.height / 2};
        }""",
        [cell, count],
    )
    tab.mouse.move(box["x1"], box["y1"])
    tab.mouse.down()
    tab.mouse.move(box["x2"], box["y2"], steps=10)
    tab.mouse.up()
    tab.wait_for_timeout(200)


@pytest.mark.parametrize("where", sorted(COLUMN))
def test_a_phrase_is_kept_in_every_column_and_is_picked_on_the_next_visit(
    margins, where: str
) -> None:
    """A drag over words of Rashi, Tosafot or Steinsaltz drew no card: the phrase card
    looked for the text's own cell, and a commentary's words stand in theirs."""
    tab, faults = margins
    if where == "steinsaltz":
        _steinsaltz(tab)
    _drag(tab, COLUMN[where], 2)
    tab.wait_for_selector("#pick-chip:not([hidden])")
    assert tab.locator("#pick-chip .drop-pick").inner_text() == "Keep"
    tab.click("#pick-chip .drop-pick")
    tab.wait_for_timeout(300)
    picked = """(cell) => [...document.querySelectorAll(cell + ' .picked')]
      .map((w) => w.textContent).join(' ')"""
    said = tab.evaluate(picked, COLUMN[where])
    assert len([word for word in said.split() if word != "–"]) == 2, said
    _reopened(tab)
    if where == "steinsaltz":
        _steinsaltz(tab)
    assert tab.evaluate(picked, COLUMN[where]) == said, "not picked on the next visit"
    # Kept once, under its line and, beside the text, its commentary.
    kept = tab.evaluate(
        """() => Object.keys(localStorage).filter((k) => k.startsWith('targum:picked:'))
          .flatMap((k) => Object.keys(JSON.parse(localStorage.getItem(k))))"""
    )
    assert len(kept) == 1, kept
    assert ("~" in kept[0]) == (where != "gemara"), kept
    assert faults == []


# -- the Hebrew list the account keeps (David, 2026-12-04: Steinsaltz "not synced with
# my Hebrew vocabulary") ----------------------------------------------------------------


def test_a_word_marked_on_the_daf_takes_no_other_word_off_the_hebrew_list(page) -> None:
    """Until 2026-12-03 every word marked on an amud took every Hebrew word of its Rashi
    and Steinsaltz off this browser's Hebrew list, since the page had not read them in.
    Now only a word the page itself takes off goes: one put on the list behind its back,
    by the account or another tab, stays."""
    tab, faults = page
    tab.evaluate(
        """() => { const he = JSON.parse(localStorage.getItem('targum:vocab:he') || '{}');
          he['סומך'] = {status: 9, surface: 'סומך', band: '', learned: 0, at: 1, seen: 1};
          localStorage.setItem('targum:vocab:he', JSON.stringify(he)); }"""
    )
    _learning(tab, GEMARA_WORD, "קאי")
    assert "סומך" in tab.evaluate(STAGES, "he"), "a word of Rashi's was taken off"
    # And a word taken off on the page still goes.
    _learning(tab, RASHI_WORD, "הוא")
    assert "הוא" in tab.evaluate(STAGES, "he")
    tab.locator(RASHI_WORD, has_text="הוא").first.click()
    tab.wait_for_selector("#gloss-card:not([hidden])")
    tab.keyboard.press("u")
    tab.wait_for_timeout(300)
    assert "הוא" not in tab.evaluate(STAGES, "he")
    assert faults == []


# -- the arrows walk Steinsaltz's panel (David, 2026-12-04: "the arrows are not working
# in it") --------------------------------------------------------------------------------


@pytest.mark.parametrize("width", [1280, 390])
def test_opening_steinsaltz_puts_the_arrows_in_his_words(
    chromium, with_tosafot: Path, width: int
) -> None:
    """Steinsaltz came last in the walk, after the whole Gemara and both margins, so the
    arrows walked on in the Gemara beside a panel the reader had just opened. A line's
    number (a mark, on a phone) is where the walk goes on from now: his first word next.
    `[` from there is the column before him, and his panel shut under the walk does not
    stop it."""
    phone = width < 768
    context = chromium.browser().new_context(
        viewport={"width": width, "height": 844 if phone else 900},
        reduced_motion="reduce",
        has_touch=phone,
    )
    tab = context.new_page()
    faults: list[str] = []
    tab.on("pageerror", lambda error: faults.append(str(error)))
    tab.goto(with_tosafot.as_uri())
    tab.wait_for_selector(".pair.verse .w")
    tab.wait_for_timeout(300)
    walked = _walk(tab, "ArrowLeft", 2)
    assert [step[0] for step in walked] == ["gemara", "gemara"]
    if phone:
        tab.locator(".pair.verse:not([hidden]) .daf-mark").first.click()
    else:
        tab.locator(".daf-page .pair.verse .verse-number").first.click()
    tab.wait_for_selector(".daf-explain:not([hidden]) .w")
    walked = _walk(tab, "ArrowLeft", 3)
    assert [step[:2] for step in walked] == [
        ["steinsaltz", "התנא"],
        ["steinsaltz", "של"],
        ["steinsaltz", "משנתנו"],
    ]
    assert all(step[2] for step in walked), "the word has the focus"
    back = _walk(tab, "ArrowRight", 1)
    assert back[0][:2] == ["steinsaltz", "של"]
    if not phone:
        tab.keyboard.press("BracketLeft")
        assert tab.evaluate(STANDING)[0] == "tosafot"
        tab.keyboard.press("BracketRight")
        assert tab.evaluate(STANDING)[:2] == ["steinsaltz", "התנא"]
    # Shut on the word the walk stood on, the arrows still go.
    tab.locator(".daf-close").click()
    tab.keyboard.press("ArrowLeft")
    assert tab.evaluate(STANDING) is not None
    assert faults == []
    context.close()


#: One line of three clauses: Aramaic, a quoted verse, and one nobody can be sure of.
#: שמע is in the first two, as the Gemara's "hear" and the verse's.
CLAUSED = "קאי שמע שמע ישראל מאי היכא"


@pytest.fixture(scope="module")
def with_clauses(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The Gemara's line in three languages (targum-internal#779)."""
    verse, unsure = CLAUSED.index("שמע ישראל"), CLAUSED.index("מאי")
    return daf(
        tmp_path_factory.mktemp("clauses") / "reader",
        gemara=[(CLAUSED, "Berakhot 2a:1"), GEMARA[1]],
        tongues={
            "Berakhot 2a:1": [
                Tongue(start=0, end=verse, language="arc"),
                Tongue(start=verse, end=unsure, language="he"),
                Tongue(start=unsure, end=len(CLAUSED), language=""),
            ]
        },
    )


@pytest.fixture
def clauses(chromium, with_clauses: Path):
    context = chromium.browser().new_context(viewport=WINDOW, reduced_motion="reduce")
    tab = context.new_page()
    faults: list[str] = []
    tab.on("pageerror", lambda error: faults.append(str(error)))
    tab.goto(with_clauses.as_uri())
    tab.wait_for_selector(".daf-page .daf-shell .w")
    yield tab, faults
    context.close()


#: The nth word of a text, among the Gemara's.
NTH = """
([text, n]) => {
  const words = [...document.querySelectorAll('.daf-page .pair.verse .src:not([hidden]) .w')]
    .filter((w) => w.textContent === text);
  return words[n] ? words[n].getAttribute('data-status') : 'missing';
}
"""


def _learning_nth(tab, text: str, n: int) -> None:
    words = tab.locator(GEMARA_WORD).filter(has_text=text)
    words.nth(n).click()
    tab.wait_for_selector("#gloss-card:not([hidden])")
    tab.locator("#gloss-card .level", has_text="Learning").first.click()
    tab.wait_for_timeout(300)


def test_a_word_goes_to_the_list_of_the_clause_it_is_read_in(clauses) -> None:
    """The verse's שמע to the Hebrew list and the Gemara's to the Aramaic, spelled alike
    and marked apart (targum-internal#779, #778)."""
    tab, faults = clauses
    _learning_nth(tab, "שמע", 1)
    assert "targum:שמע" in tab.evaluate(STAGES, "he")
    assert "targum:שמע" not in tab.evaluate(STAGES, "arc")
    assert tab.evaluate(NTH, ["שמע", 1]) == "2"
    assert tab.evaluate(NTH, ["שמע", 0]) != "2", "the Aramaic שמע took the Hebrew's mark"
    _learning_nth(tab, "קאי", 0)
    assert "targum:קאי" in tab.evaluate(STAGES, "arc")
    assert "targum:קאי" not in tab.evaluate(STAGES, "he")
    _reopened(tab)
    assert tab.evaluate(NTH, ["שמע", 1]) == "2"
    assert tab.evaluate(NTH, ["שמע", 0]) != "2"
    assert faults == []


def test_a_word_of_an_unsure_clause_is_marked_on_the_page_and_saved_nowhere(clauses) -> None:
    """David, 2026-12-14: its card opens and its buttons answer, and neither count moves."""
    tab, faults = clauses
    before = {code: tab.evaluate(STAGES, code) for code in ("he", "arc")}
    _learning_nth(tab, "היכא", 0)
    assert tab.evaluate(NTH, ["היכא", 0]) == "2", "the button did not answer"
    assert {code: tab.evaluate(STAGES, code) for code in ("he", "arc")} == before
    assert tab.evaluate("() => localStorage.getItem('targum:vocab:none')") is None
    # The other היכא, in Rashi, is a Hebrew word of its own and stays unmarked.
    _reopened(tab)
    assert tab.evaluate(NTH, ["היכא", 0]) != "2", "kept past the page"
    assert faults == []
