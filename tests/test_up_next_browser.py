"""The end of a whole text shows the reader's own three, asked at the finish (design.md
§12, "Up next is three texts at the reader's own level", 2026-12-21): like this one, at
their level, a stretch, side by side where there is room and stacked where there is not.
The server half is `test_upnext.py`."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from test_reader_browser import PHONE, WINDOW, address, browser, chapter, opened  # noqa: E402,F401

PICKS = [
    {
        "slot": "like",
        "id": "playground",
        "title": "במגרש",
        "english": "At the park",
        "minutes": 6,
        "known": 84,
    },
    {
        "slot": "level",
        "id": "market",
        "title": "בשוק",
        "english": "At the market",
        "minutes": 9,
        "known": 86,
    },
    {
        "slot": "stretch",
        "id": "letter",
        "title": "מכתב לסבתא",
        "english": "A letter to grandma",
        "minutes": 12,
        "known": 77,
    },
]


@pytest.mark.parametrize("viewport", [WINDOW, PHONE], ids=["desk", "phone"])
def test_the_finish_shows_the_reader_s_own_three(browser, tmp_path: Path, viewport) -> None:  # noqa: F811
    last = chapter(tmp_path / "reader")
    context = opened(browser, viewport)
    page = context.new_page()
    asked: list[dict] = []

    def answer(route, request):
        asked.append(json.loads(request.post_data or "{}"))
        return route.fulfill(
            status=200, content_type="application/json", body=json.dumps({"picks": PICKS})
        )

    page.route("**/up-next*", answer)
    page.route(
        "**/known-ahead*",
        lambda route, request: route.fulfill(
            status=200, content_type="application/json", body=json.dumps({"known": None})
        ),
    )
    page.add_init_script("localStorage.setItem('targum:went-home:he', '1')")
    page.goto(address(last) + "?k=test")
    page.wait_for_selector(".pair")
    page.wait_for_timeout(300)
    assert not asked, "never on load"
    page.locator("#done-mark").scroll_into_view_if_needed()
    page.click("#done-mark")
    page.wait_for_function("() => !document.getElementById('next-up-three').hidden")
    (question,) = asked
    assert question["document"] and question["known"], "the press's words go with it"
    items = page.locator("#next-up-three .next-up-pick")
    assert items.count() == 3
    assert [items.nth(n).locator(".next-up-slot").inner_text() for n in range(3)] == [
        "Like this one",
        "At your level",
        "A stretch",
    ]
    first = items.nth(0)
    assert first.locator("a").get_attribute("href") == "/open/playground"
    assert first.locator(".next-up-pick-why").inner_text() == (
        "At the park · You know 84% of its words · 6 min"
    )
    built = page.locator("#next-up > .next-up-link")
    assert built.count() == 0 or built.is_hidden(), "the built-in offer gives way"
    boxes = [items.nth(n).bounding_box() for n in range(3)]
    assert all(
        box and box["x"] >= 0 and box["x"] + box["width"] <= viewport["width"] for box in boxes
    )
    tops = {round(box["y"]) for box in boxes if box}
    if viewport is WINDOW:
        assert len(tops) == 1, "side by side on a desk"
    else:
        assert len(tops) == 3, "stacked on a phone"
    shots = os.environ.get("TARGUM_SHOTS")
    if shots:
        page.locator("#next-up").screenshot(
            path=str(Path(shots) / f"up-next-{'desk' if viewport is WINDOW else 'phone'}.png")
        )
    context.close()


def test_with_nothing_to_offer_an_upload_s_end_stays_empty(browser, tmp_path: Path) -> None:  # noqa: F811
    last = chapter(tmp_path / "reader")
    context = opened(browser, WINDOW)
    page = context.new_page()
    page.route(
        "**/up-next*",
        lambda route, request: route.fulfill(
            status=200, content_type="application/json", body=json.dumps({"picks": []})
        ),
    )
    page.add_init_script("localStorage.setItem('targum:went-home:he', '1')")
    page.goto(address(last) + "?k=test")
    page.wait_for_selector(".pair")
    page.locator("#done-mark").scroll_into_view_if_needed()
    page.click("#done-mark")
    page.wait_for_timeout(500)
    assert page.locator("#next-up-three").is_hidden()
    if page.locator("#next-up.waits").count():
        assert page.locator("#next-up").is_hidden(), "an upload with nothing to offer"
    context.close()
