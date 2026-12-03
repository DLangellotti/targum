"""Per-aliyah progress marks (design.md §12, "A portion's aliyot are ticked where they are
read", 2026-12-02).

Finishing an aliyah was recorded and counted nowhere a reader could see it: the map
checks a chapter only once every verse is read, and a portion's contents page is served
as built. Three marks now:

- a portion's (and a day's) contents page checks each aliyah the signed-in reader has
  finished, drawn on the copy handed out, so a stranger and a save get the page on disk;
- the map dots a chapter read in part, and says how many verses;
- the year's strip fills each portion's tick by the share of its aliyot finished.
"""

from __future__ import annotations

import json
import re
from http.client import HTTPConnection
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import test_serve
from test_parasha_page import built  # noqa: F401
from test_serve import Postbox, call, sign_in
from test_tanakh_map_page import ANSWER, YEAR, _open, browser, shelf, tanakh_map_page  # noqa: F401

from targum import coverage, serve
from targum.occurrences import chapters_read
from targum.parasha import build as corpus
from targum.parasha import verses as cut
from targum.render import builder
from targum.serve import Handler, read_marks

served = test_serve.served
postbox = test_serve.postbox

VAYESHEV = "385b71af4b3feed648590af8b44ca522d81a316a29ec535b9f0a7ce9474da3c0"

#: Vayeshev's aliyot as Hebcal divides it and the corpus cuts it: (first, last) verse.
ALIYOT = [
    ((37, 1), (37, 11)),
    ((37, 12), (37, 22)),
    ((37, 23), (37, 36)),
    ((38, 1), (38, 30)),
    ((39, 1), (39, 6)),
    ((39, 7), (39, 23)),
    ((40, 1), (40, 23)),
]

#: Where the laptop keeps the corpus it ships; absent in CI and in a fresh clone.
LOCAL_CORPUS = Path("/Users/david/Vaults/Projects/targum/targum-out/parasha")


def vayeshev() -> dict[str, dict[int, tuple[str, ...]]]:
    """`cut_verses` for Vayeshev alone, written out from `ALIYOT`."""
    held = {}
    for number, ((chapter, first), (_, last)) in enumerate(ALIYOT, start=1):
        held[number] = tuple(f"Genesis {chapter}:{verse}" for verse in range(first, last + 1))
    return {VAYESHEV: held}


def _nowhere(_document: str) -> None:
    return None


def _verses() -> dict[str, int]:
    return {ref: chapter.verses for ref, chapter in coverage.read_map().chapters.items()}


# -- the map's part-read chapters --------------------------------------------------------


def test_the_fixture_is_the_corpus_where_the_corpus_is_here() -> None:
    """The fixture is checked against `cut_verses` reading the real portion's pages, on
    the machine that has them."""
    reader = LOCAL_CORPUS / "read" / "vayeshev" / "reader"
    if not reader.is_dir():
        pytest.skip("no local parasha corpus")
    assert cut.read_pages(sorted(reader.glob("sec-*.html"))) == vayeshev()


def test_vayeshev_aliyah_2_reads_part_of_genesis_37() -> None:
    """37:12–22 is eleven of Genesis 37's thirty-six verses: part read, not read."""
    verses = _verses()
    assert verses["Genesis 37"] == 36
    done, partly = chapters_read([(VAYESHEV, "2", 1)], _nowhere, "he", verses, vayeshev())
    assert done == set()
    assert partly == {"Genesis 37": 11}


def test_a_whole_chapter_moves_from_part_read_to_read() -> None:
    verses = _verses()
    finished = [(VAYESHEV, str(n), n) for n in (1, 2, 3, 5)]
    done, partly = chapters_read(finished, _nowhere, "he", verses, vayeshev())
    assert done == {"Genesis 37"}, "1–3 are the whole of chapter 37"
    assert partly == {"Genesis 39": 6}, "a chapter read is never also part read"


def test_the_map_answers_part_read_chapters_and_portions(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    port, token, _ = served
    monkeypatch.setattr(cut, "cut_verses", vayeshev)
    portion = SimpleNamespace(slug="vayeshev", folder="vayeshev")
    monkeypatch.setattr(corpus, "load", lambda: SimpleNamespace(listed=lambda: [portion]))
    monkeypatch.setattr(corpus, "document_of", lambda folder: (VAYESHEV, 7))

    status, said, _ = call(port, "GET", f"/tanakh-map.json?k={token}")
    assert status == 200 and not said.get("partly") and not said.get("portions")

    cookie = sign_in(port, postbox)
    status, said, _ = call(port, "GET", f"/tanakh-map.json?k={token}", cookie=cookie)
    assert said["partly"] == {} and said["portions"] == {}, "nothing read, nothing filled"

    sections = [{"hash": VAYESHEV, "section": str(n), "at": n, "seen": n} for n in (1, 2, 3, 5)]
    status, _, _ = call(port, "POST", f"/sync?k={token}", {"sections": sections}, cookie=cookie)
    assert status == 200
    status, said, _ = call(port, "GET", f"/tanakh-map.json?k={token}", cookie=cookie)
    assert said["finished"] == ["Genesis 37"]
    assert said["partly"] == {"Genesis 39": 6}
    assert said["portions"] == {"vayeshev": [4, 7]}


def test_a_portions_share_counts_only_its_own_aliyot(monkeypatch: pytest.MonkeyPatch) -> None:
    listed = [
        SimpleNamespace(slug="vayeshev", folder="vayeshev"),
        SimpleNamespace(slug="miketz", folder="miketz"),
    ]
    monkeypatch.setattr(corpus, "load", lambda: SimpleNamespace(listed=lambda: listed))
    documents = {"vayeshev": (VAYESHEV, 7), "miketz": ("m" * 64, 7)}
    monkeypatch.setattr(corpus, "document_of", lambda folder: documents[folder])
    finished = [(VAYESHEV, "2", 1), (VAYESHEV, "2", 2), (VAYESHEV, "9", 3), ("other", "1", 4)]
    assert Handler._portions_read(finished, vayeshev()) == {"vayeshev": [1, 7]}
    # With no cut verses for it, its section files are counted.
    assert Handler._portions_read(finished, {}) == {"vayeshev": [1, 7]}
    assert Handler._portions_read([], vayeshev()) == {}


# -- the contents page ---------------------------------------------------------------------


def test_finished_rows_are_checked_and_the_rest_left_as_built() -> None:
    page = (
        b"<html><head><style>x</style></head><body>"
        b'<ol class="toc" dir="rtl" data-document="' + VAYESHEV.encode() + b'">'
        b'<li data-chapter="1" data-from="37:1"><a href="sec-0001.html">A</a></li>'
        b'<li data-chapter="2"><a href="sec-0002.html">B</a></li>'
        b'<li data-chapter="12"><a href="sec-0012.html">C</a></li>'
        b"</ol></body></html>"
    )
    marked = read_marks(page, {"2"}, "Прочитано")
    rows = re.findall(rb"<li[^>]*>.*?</li>", marked)
    assert b"toc-read" not in rows[0] and b"toc-read" not in rows[2]
    assert b'class="read"' in rows[1] and "Прочитано".encode() in rows[1]
    assert marked.count(b"<style>") == 2, "the check's rules ride in once"
    assert read_marks(marked, {"2"}, "Read").count(b'toc-read"') == 1, "never twice"
    assert read_marks(page, set(), "Read") == page
    assert read_marks(page, {"7"}, "Read") == page, "no such row: the page as built"


def _navigate(port: int, path: str, cookie: str = "") -> tuple[int, bytes, dict[str, str]]:
    """A browser opening the page, which is when it is handed named and marked."""
    connection = HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        headers = {"Sec-Fetch-Mode": "navigate", "Accept": "text/html"}
        if cookie:
            headers["Cookie"] = cookie
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        return response.status, response.read(), dict(response.getheaders())
    finally:
        connection.close()


def _rows(page: bytes) -> dict[int, bool]:
    return {
        int(number): b"toc-read" in inside
        for number, inside in re.findall(rb'<li data-chapter="(\d+)"[^>]*>(.*?)</li>', page, re.S)
    }


def test_a_portions_contents_checks_what_the_reader_finished(
    built: Any,  # noqa: F811
    served: tuple[int, str, Path],
    postbox: Postbox,
) -> None:
    port, token, _ = served
    folder = "nitzavim-vayeilech"
    reader = f"/parasha/read/{folder}/reader/index.html"
    on_disk = (corpus.reader_dir(folder) / "index.html").read_bytes()
    document, sections = corpus.document_of(folder)
    assert document and sections >= 3

    status, stranger, before = _navigate(port, reader)
    assert status == 200 and not any(_rows(stranger).values()), "signed out, no checks"
    assert b"toc-read" not in stranger

    cookie = sign_in(port, postbox)
    status, nothing_yet, unmarked = _navigate(port, reader, cookie)
    assert status == 200 and not any(_rows(nothing_yet).values())

    done = [{"hash": document, "section": n, "at": 5, "seen": 5} for n in ("1", "3")]
    call(port, "POST", f"/sync?k={token}", {"sections": done}, cookie=cookie)
    status, theirs, after = _navigate(port, reader, cookie)
    rows = _rows(theirs)
    assert status == 200 and rows[1] and rows[3] and not rows[2]
    assert "Read</span>" in theirs.decode("utf-8")
    assert after.get("Content-Security-Policy", "").count("sha256-") > before.get(
        "Content-Security-Policy", ""
    ).count("sha256-"), "the check's rules are named in the page's policy"

    # The page everybody is handed is kept unmarked, and a save is the page on disk.
    status, stranger_again, again = _navigate(port, reader)
    assert stranger_again == stranger and not any(_rows(stranger_again).values())
    assert before.get(serve.VERSION_HEADER)
    assert again.get(serve.VERSION_HEADER) == before.get(serve.VERSION_HEADER)
    assert after.get(serve.VERSION_HEADER) == unmarked.get(serve.VERSION_HEADER), (
        "a saved copy is not made stale by what one reader finished"
    )
    status, saved, _ = call(port, "GET", reader, cookie=cookie)
    assert b"toc-read" not in saved, "fetched rather than opened, it is the page as built"
    assert on_disk == (corpus.reader_dir(folder) / "index.html").read_bytes()
    # And a section's own page is never marked.
    status, section, _ = _navigate(port, f"/parasha/read/{folder}/reader/sec-0001.html", cookie)
    assert status == 200 and b"toc-read" not in section


# -- in a browser --------------------------------------------------------------------------


def test_a_checked_aliyah_is_drawn_as_the_desk_contents_draws_read(
    browser: Any,  # noqa: F811
    built: Any,  # noqa: F811
) -> None:
    folder = "nitzavim-vayeilech"
    page_on_disk = (corpus.reader_dir(folder) / "index.html").read_bytes()
    document, _ = corpus.document_of(folder)
    marked = read_marks(page_on_disk, {"2"}, "Read").decode("utf-8")
    opened = browser.new_context(viewport={"width": 390, "height": 844})
    page = opened.new_page()
    thrown: list[str] = []
    page.on("pageerror", lambda error: thrown.append(str(error)))
    page.set_content(marked)
    look = page.evaluate(
        """() => {
          const mark = document.querySelector('.toc li[data-chapter="2"] .toc-read');
          const svg = mark.querySelector('svg');
          return {colour: getComputedStyle(mark).color, weight: getComputedStyle(mark).fontWeight,
                  text: mark.textContent, width: svg.getBoundingClientRect().width,
                  fill: getComputedStyle(svg).fill, row: mark.closest('li').className,
                  others: document.querySelectorAll('.toc-read').length,
                  wide: document.documentElement.scrollWidth};
        }"""
    )
    assert look["colour"] == "rgb(90, 115, 64)", "leaf, §4's progress"
    assert look["weight"] == "600" and look["text"] == "Read"
    assert look["width"] == 14 and look["fill"] == "none"
    assert look["row"] == "read" and look["others"] == 1
    assert look["wide"] <= 390
    assert not thrown
    opened.close()


def test_a_chapter_read_in_part_wears_a_dot_and_its_card_counts_verses(
    browser: Any,  # noqa: F811
    shelf: None,  # noqa: F811
) -> None:
    answer = {
        **ANSWER,
        "finished": ["Genesis 1"],
        "partly": {"Genesis 2": 11, "Genesis 3": 1, "Genesis 1": 4, "Exodus 3": 2},
    }
    opened, page = _open(
        browser, tanakh_map_page(""), answer, viewport={"width": 1280, "height": 900}
    )
    look = """(sel) => {
        const cell = document.querySelector(sel);
        const mark = getComputedStyle(cell, '::after');
        return {classes: cell.className, content: mark.content, radius: mark.borderTopLeftRadius,
                width: parseFloat(mark.width), colour: mark.backgroundColor,
                cell: cell.getBoundingClientRect().width};
    }"""
    deep, low = (page.evaluate(look, f"[data-ref='Genesis {n}']") for n in (2, 3))
    read = page.evaluate(look, "[data-ref='Genesis 1']")
    away = page.evaluate(look, "[data-ref='Exodus 3']")
    legend = page.evaluate(look, ".tanakh-legend .cell.part")
    for dot in (deep, low, legend):
        assert dot["content"] not in ("none", "normal") and dot["radius"] == "50%"
        assert 0 < dot["width"] < dot["cell"] / 2
    assert "part" in deep["classes"].split() and "part" in low["classes"].split()
    assert "part" not in read["classes"].split(), "a chapter read through is checked, not dotted"
    assert "part" not in away["classes"].split(), "a book the library lacks is never marked"
    assert deep["colour"] != low["colour"], "the dot turns to read on a deep step"
    assert legend["width"] == low["width"], "the legend's swatch is the square's dot"
    assert "Part read" in page.inner_text("#tanakh-legend")

    page.hover("[data-ref='Genesis 2']")
    assert "You've read 11 verses of it" in page.inner_text("#tanakh-card")
    page.hover("[data-ref='Genesis 3']")
    assert "You've read 1 verse of it" in page.inner_text("#tanakh-card")
    page.hover("[data-ref='Genesis 1']")
    card = page.inner_text("#tanakh-card")
    assert "You've read it" in card and "verses of it" not in card
    assert not page.thrown
    opened.close()


def _fills(page: Any) -> dict[str, Any]:
    return page.evaluate(
        """() => Object.fromEntries([...document.querySelectorAll('.year-tick')].map((tick) => {
            const fill = getComputedStyle(tick, '::before');
            return [tick.dataset.slug, {
              some: tick.classList.contains('some'),
              share: fill.content === 'none' ? 0
                : parseFloat(fill.width) / tick.getBoundingClientRect().width,
              colour: fill.backgroundColor,
              label: tick.getAttribute('aria-label')}];
        }))"""
    )


def test_the_year_fills_each_tick_by_the_share_of_its_aliyot(
    browser: Any,  # noqa: F811
    shelf: None,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(builder, "tanakh_year", lambda: YEAR)
    portions = {"noach": [3, 7], "lech-lecha": [7, 7]}
    answer = {**ANSWER, "portion": "lech-lecha", "portions": portions}
    opened, page = _open(
        browser, tanakh_map_page(""), answer, viewport={"width": 1440, "height": 900}
    )
    fills = _fills(page)
    assert not fills["bereshit"]["some"] and fills["bereshit"]["share"] == 0
    assert fills["noach"]["some"] and abs(fills["noach"]["share"] - 3 / 7) < 0.02
    assert abs(fills["lech-lecha"]["share"] - 1) < 0.02
    assert fills["noach"]["colour"] == "rgb(90, 115, 64)", "leaf on the rule's tone"
    assert fills["lech-lecha"]["colour"] == "rgb(168, 195, 126)", "leaf's cut for ink this week"
    assert fills["noach"]["label"] == "Noach, Genesis 6–11, 3 of 7 aliyot read"
    assert fills["bereshit"]["label"] == "Bereshit, Genesis 1–6"
    page.hover(".year-tick[data-slug='noach']")
    assert "3 of 7 aliyot read" in page.inner_text("#year-said")
    lit = page.evaluate(
        "getComputedStyle(document.querySelector('.year-tick.lit'), '::after').boxShadow"
    )
    assert lit != "none", "the lit ring stands over the fill"
    assert not page.thrown
    opened.close()


def test_signed_out_nothing_in_the_year_is_filled(
    browser: Any,  # noqa: F811
    shelf: None,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(builder, "tanakh_year", lambda: YEAR)
    answer = {"signedIn": False, "chapters": {}, "week": [], "portion": "noach"}
    opened, page = _open(
        browser, tanakh_map_page(""), answer, viewport={"width": 390, "height": 844}
    )
    fills = _fills(page)
    assert all(not one["some"] and one["share"] == 0 for one in fills.values()), fills
    marked = "#tanakh-map .cell.part, #tanakh-map .cell.read"
    assert page.evaluate(f"document.querySelectorAll('{marked}').length") == 0
    assert not page.thrown
    opened.close()


def test_the_russian_drafts_say_what_the_english_says() -> None:
    from targum import strings

    english, russian = strings.catalogue("en"), strings.catalogue("ru")
    for key in ("tanakh.page.partly", "tanakh.card.partly.other", "tanakh.year.read.other"):
        assert key in english and key in russian
    assert json.dumps(russian["tanakh.year.read.few"], ensure_ascii=False).count("{read}") == 1
