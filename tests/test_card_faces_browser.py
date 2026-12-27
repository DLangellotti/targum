"""The word's card is a glance and three faces, and it never scrolls inside itself
(targum-internal#787; design.md §12, "The word's card is a glance and three faces",
2026-12-27).

Measured on the live site before this, a verb's card on a desk was a 515px box holding
853px, with the stage below the fold, and a phone's sheet was 380px holding 903px. The
glance is the word, its meaning, what it is here and the stage. The rest waits under
The word, Its family and Yours.

Set `TARGUM_SHOTS` to a folder to keep a picture of each state.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import test_reader_browser
from test_occurrences_card_browser import ME, SAID, VERB, verb_page  # noqa: F401

#: One Chromium, shared with the reader's own browser tests.
browser = test_reader_browser.browser

SHOTS = os.environ.get("TARGUM_SHOTS", "")
DESK = {"width": 1280, "height": 800}
PHONE = {"width": 390, "height": 844}

#: The card's box, its inner scroll, the stage's top, which face is open and the tabs.
STATE = """
() => {
  const card = document.getElementById('gloss-card');
  const box = card.getBoundingClientRect();
  const stage = card.querySelector('.vocab-editor .levels');
  return {
    top: box.top, bottom: box.bottom, height: box.height,
    scroll: card.scrollHeight, client: card.clientHeight,
    stage: stage ? stage.getBoundingClientRect().top : null,
    open: card.getAttribute('data-face-open'),
    tabs: [...card.querySelectorAll('.card-face-tab')].map((t) => t.textContent),
    selected: [...card.querySelectorAll('.card-face-tab[aria-selected="true"]')]
      .map((t) => t.textContent),
    shown: [...card.querySelectorAll('.card-face:not([hidden])')].map((p) => p.id),
  };
}
"""

WORD_BOX = f"""
() => {{
  const w = [...document.querySelectorAll('.w')].find((w) => w.textContent === '{VERB}');
  const r = w.getBoundingClientRect();
  return {{ top: r.top, bottom: r.bottom }};
}}
"""


def card_open(chromium: Any, page_file: Path, viewport: dict[str, int], touch: bool = False):
    html = page_file.read_text(encoding="utf-8")
    context = chromium.new_context(
        viewport=viewport, reduced_motion="reduce", has_touch=touch, is_mobile=touch
    )
    page = context.new_page()
    me = {**ME, "occurrences": True}

    def answer(route: Any, request: Any) -> None:
        if "/account/me" in request.url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(me))
        elif "/word/met" in request.url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(SAID))
        elif "/sync" in request.url or "/gloss" in request.url or "/events" in request.url:
            route.fulfill(status=200, content_type="application/json", body="{}")
        else:
            route.fulfill(status=200, content_type="text/html", body=html)

    page.route("http://reader.test/**", answer)
    page.goto("http://reader.test/reader/a-build/reader/index.html?k=test")
    page.wait_for_selector(".pair")
    page.wait_for_function("() => window.TargumSync && window.TargumSync.who")
    tap = f"() => [...document.querySelectorAll('.w')].find((w) => w.textContent === '{VERB}')"
    if touch:
        box = page.evaluate(tap + ".getBoundingClientRect().toJSON()")
        page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    else:
        page.evaluate(tap + ".click()")
    page.wait_for_selector("#gloss-card .card-round", state="attached")
    page.wait_for_timeout(300)
    return context, page


def shot(page: Any, name: str) -> None:
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(SHOTS) / f"{name}.png"))


def test_a_desk_card_opens_on_the_word_and_never_scrolls(browser: Any, verb_page: Path) -> None:  # noqa: F811
    context, page = card_open(browser, verb_page, DESK)
    try:
        first = page.evaluate(STATE)
        assert first["tabs"][:2] == ["The word", "Its family"], first
        assert first["open"] == "word" and first["selected"] == ["The word"], first
        assert first["shown"] == ["card-face-word"], first
        shot(page, "desk-word")
        # The open face pressed folds the card, so the others first and The word last.
        for name in first["tabs"][1:] + first["tabs"][:1]:
            page.click(f"#gloss-card .card-face-tab:text-is('{name}')")
            page.wait_for_timeout(150)
            now = page.evaluate(STATE)
            assert now["selected"] == [name], now
            assert now["scroll"] <= now["client"] + 1, f"{name} scrolls inside the card: {now}"
            # The tallest face holds the area, so nothing above it moves and the card
            # keeps its height.
            assert abs(now["stage"] - first["stage"]) < 1, (name, now, first)
            assert abs(now["height"] - first["height"]) < 1, (name, now, first)
            shot(page, "desk-" + name.lower().replace(" ", "-"))
        # The face pressed again folds the card to its glance.
        page.click("#gloss-card .card-face-tab:text-is('The word')")
        folded = page.evaluate(STATE)
        assert folded["open"] is None and folded["shown"] == [], folded
        assert folded["height"] < first["height"], folded
    finally:
        context.close()


def test_the_family_lives_on_its_own_face(browser: Any, verb_page: Path) -> None:  # noqa: F811
    context, page = card_open(browser, verb_page, DESK)
    try:
        where = page.evaluate(
            "() => [...document.querySelectorAll('#gloss-card .card-round')]"
            ".map((line) => line.closest('.card-face') && line.closest('.card-face').id)"
        )
        assert where and set(where) == {"card-face-family"}, where
        # The root itself is a fact of the word, and stays on The word.
        assert (
            page.evaluate(
                "() => document.querySelector('#gloss-card .card-facts').closest('.card-face').id"
            )
            == "card-face-word"
        )
        # The glance holds the word, its meaning and the stage, outside every face.
        assert page.evaluate(
            "() => ['.lemma', '.meaning', '.vocab-editor .levels'].every((s) => {"
            " const el = document.querySelector('#gloss-card ' + s);"
            " return el && !el.closest('.card-face'); })"
        )
    finally:
        context.close()


def test_a_phone_sheet_opens_low_on_its_glance(browser: Any, verb_page: Path) -> None:  # noqa: F811
    context, page = card_open(browser, verb_page, PHONE, touch=True)
    try:
        state = page.evaluate(STATE)
        assert state["open"] is None and state["shown"] == [], state
        assert state["scroll"] <= state["client"] + 1, state
        word = page.evaluate(WORD_BOX)
        assert word["bottom"] <= state["top"], ("the word tapped stays in sight", word, state)
        shot(page, "phone-glance")
        page.tap("#gloss-card .card-face-tab:text-is('Its family')")
        page.wait_for_timeout(150)
        opened = page.evaluate(STATE)
        assert opened["open"] == "family" and opened["shown"] == ["card-face-family"], opened
        assert opened["scroll"] <= opened["client"] + 1, opened
        assert opened["height"] > state["height"], opened
        shot(page, "phone-family")
    finally:
        context.close()


def test_a_pull_up_on_the_sheet_opens_a_face(browser: Any, verb_page: Path) -> None:  # noqa: F811
    context, page = card_open(browser, verb_page, PHONE, touch=True)
    try:
        grab = page.evaluate(
            "() => document.querySelector('#gloss-card .grab').getBoundingClientRect().toJSON()"
        )
        x, y = grab["x"] + grab["width"] / 2, grab["y"] + grab["height"] / 2
        session = context.new_cdp_session(page)
        touch = lambda kind, at: session.send(  # noqa: E731
            "Input.dispatchTouchEvent",
            {"type": kind, "touchPoints": [{"x": x, "y": at}] if kind != "touchEnd" else []},
        )
        touch("touchStart", y)
        for step in range(1, 6):
            touch("touchMove", y - step * 30)
        touch("touchEnd", y - 150)
        page.wait_for_timeout(200)
        state = page.evaluate(STATE)
        assert state["open"] == "word", state
        assert page.is_visible("#gloss-card"), "a pull up opens the card, it does not close it"
    finally:
        context.close()
