"""The strip under the daf's bar (David, 2026-12-02): the way through the Bavli on an amud
of the corpus, in a browser.

The reader is the one `test_daf_browser` builds, handed the corpus's `daf_nav` and served
at its own address through a routed origin, so every address it goes to is a request this
test answers and sees. Nothing it asks for is anybody else's.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import pytest
from test_daf_browser import WINDOW, daf
from test_talmud_shas import HEBCAL

from targum.talmud import build, shas

pytest.importorskip(
    "playwright.sync_api", reason="Playwright is not installed: uv sync --extra browser"
)

ORIGIN = "http://targum.test"
CORPUS = [
    shas.Tractate("Berakhot", "B", "2a", "64a", order=1),
    shas.Tractate("Shabbat", "S", "2a", "157b", order=2),
    shas.Tractate("Meilah", "M", "2a", "22a", order=35),
    shas.Tractate("Tamid", "T", "25b", "33b", order=36),
    shas.Tractate("Niddah", "N", "2a", "73a", order=38),
]


def nav_at(ref: str) -> dict[str, Any]:
    places = build.sequence(CORPUS)
    at = next(n for n, place in enumerate(places) if place.ref == ref)
    return build.nav(CORPUS, places, at)


@pytest.fixture(scope="module")
def last_of_berakhot(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return daf(tmp_path_factory.mktemp("daf-nav") / "reader", daf_nav=nav_at("Berakhot 64a"))


@pytest.fixture
def page(chromium, last_of_berakhot: Path):
    context = chromium.browser().new_context(viewport=WINDOW, reduced_motion="reduce")
    asked: list[str] = []
    body = last_of_berakhot.read_text(encoding="utf-8")

    def answer(route: Any) -> None:
        url = route.request.url
        asked.append(url)
        if url.startswith(f"{ORIGIN}/daf/Berakhot/64a"):
            route.fulfill(status=200, content_type="text/html; charset=utf-8", body=body)
        else:
            route.fulfill(status=200, content_type="text/html", body="<p>elsewhere</p>")

    context.route(f"{ORIGIN}/**", answer)
    elsewhere: list[str] = []
    context.on(
        "request",
        lambda request: (
            None
            if request.url.startswith((ORIGIN, "data:", "blob:", "about:"))
            else elsewhere.append(request.url)
        ),
    )
    tab = context.new_page()
    faults: list[str] = []
    tab.on("pageerror", lambda error: faults.append(str(error)))
    tab.goto(f"{ORIGIN}/daf/Berakhot/64a")
    tab.wait_for_selector("#daf-nav")
    yield tab, asked, faults, elsewhere
    context.close()


def test_the_strip_names_where_it_stands(page) -> None:
    tab, _, faults, elsewhere = page
    assert tab.evaluate("() => document.querySelector('.daf-tractate').value") == "Berakhot"
    assert tab.evaluate("() => document.querySelector('.daf-number').value") == "64"
    pressed = tab.evaluate(
        "() => document.querySelector('.daf-side [aria-pressed=true]').dataset.side"
    )
    assert pressed == "a"
    options = tab.evaluate(
        "() => Array.from(document.querySelectorAll('.daf-tractate option')).map(o => o.value)"
    )
    assert options == ["Berakhot", "Shabbat", "Meilah", "Tamid", "Niddah"], "Sefaria's order"
    assert faults == [] and elsewhere == []


def test_the_next_amud_crosses_the_tractates_end_and_stands_to_the_left(page) -> None:
    tab, _, _, _ = page
    hrefs = tab.evaluate(
        "() => [document.querySelector('.daf-prev').getAttribute('href'),"
        " document.querySelector('.daf-next').getAttribute('href')]"
    )
    assert hrefs == ["/daf/Berakhot/63b", "/daf/Shabbat/2a"]
    # In Hebrew the next amud is to the left of the one before.
    prev_x = tab.locator(".daf-prev").bounding_box()["x"]
    next_x = tab.locator(".daf-next").bounding_box()["x"]
    assert (
        tab.evaluate("() => getComputedStyle(document.getElementById('daf-nav')).direction")
        == "rtl"
    )
    assert next_x < prev_x


def test_shift_and_the_left_arrow_turn_to_the_next_amud(page) -> None:
    tab, asked, _, _ = page
    tab.locator("body").click(position={"x": 5, "y": 400})
    with tab.expect_navigation():
        tab.keyboard.press("Shift+ArrowLeft")
    assert asked[-1] == f"{ORIGIN}/daf/Shabbat/2a"


def test_shift_and_an_arrow_turn_the_amud_from_a_word_in_the_margin(page) -> None:
    """The arrows walk into Rashi now (2026-12-03), and Shift with one still turns the
    amud from there rather than taking a step."""
    tab, asked, _, _ = page
    tab.locator(".daf-page .daf-shell[data-who=rashi] .w").first.click()
    tab.keyboard.press("ArrowLeft")
    assert tab.evaluate("() => !!document.querySelector('.daf-shell .w.queued')")
    with tab.expect_navigation():
        tab.keyboard.press("Shift+ArrowLeft")
    assert asked[-1] == f"{ORIGIN}/daf/Shabbat/2a"


def test_shift_and_the_right_arrow_turn_back(page) -> None:
    tab, asked, _, _ = page
    tab.locator("body").click(position={"x": 5, "y": 400})
    with tab.expect_navigation():
        tab.keyboard.press("Shift+ArrowRight")
    assert asked[-1] == f"{ORIGIN}/daf/Berakhot/63b"


def test_a_daf_the_tractate_does_not_have_is_said_and_not_gone_to(page) -> None:
    tab, asked, _, _ = page
    tab.fill(".daf-number", "65")
    tab.press(".daf-number", "Enter")
    tab.wait_for_timeout(100)
    assert "runs from 2a to 64a" in tab.inner_text("#daf-said")
    assert [url for url in asked if "/daf/" in url] == [f"{ORIGIN}/daf/Berakhot/64a"]


def test_a_daf_and_its_side_go_there(page) -> None:
    tab, asked, _, _ = page
    tab.fill(".daf-number", "12")
    with tab.expect_navigation():
        tab.click(".daf-side [data-side=b]")
    assert asked[-1] == f"{ORIGIN}/daf/Berakhot/12b"


def test_a_tractate_chosen_opens_at_its_start(page) -> None:
    tab, asked, _, _ = page
    with tab.expect_navigation():
        tab.select_option(".daf-tractate", "Tamid")
    assert asked[-1] == f"{ORIGIN}/daf/Tamid/25b"


def test_the_pages_daf_yomi_is_the_servers(page) -> None:
    tab, _, _, _ = page
    for day, tractate, number in HEBCAL:
        when = date.fromisoformat(day)
        said = tab.evaluate(
            "([y, m, d]) => window.targumDafYomi.dafYomi(Date.UTC(y, m - 1, d))",
            [when.year, when.month, when.day],
        )
        assert said == [tractate, number], day
    for name, number in (("Kinnim", 23), ("Tamid", 26), ("Middot", 35), ("Shekalim", 4)):
        opened = tab.evaluate(
            "([n, d]) => { const o = window.targumDafYomi.opens(n, d); return [o[0].name, o[1]]; }",
            [name, number],
        )
        assert tuple(opened) == shas.opens(name, number, CORPUS), name
    href = tab.evaluate("() => document.getElementById('daf-yomi').getAttribute('href')")
    assert href.startswith("/daf/")
