"""Every chrome page, opened in a real browser, asked one question: did it throw?

A page's scripts are one scope. A `ReferenceError` on the way down it does not fail the
line it is on and carry on — it ends the run, so everything below it never happens. The
Add page lost its button that way: a `var` moved into an IIFE, two things outside reached
for it, and `go.onclick = …` sat below the throw and was never assigned. The page drew
perfectly. Nothing on it did anything.

Nothing else catches this. `node --check` parses and does not run. The node harnesses in
`tests/js` cover the pages that have one, and the Add page has none. Python cannot see
inside a `<script>` at all. So this is the cheapest thing that would have caught it: open
the page, and listen.

It asks nothing about what the pages look like or do — `test_pages.py` and the node
harnesses do that. Uncaught errors only, which is why every page fits in one file and one
loop.

Skips itself unless Playwright and its Chromium are installed, the way the node tests skip
without node:

    uv sync --extra browser && uv run playwright install chromium
"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from urllib.parse import urlparse

import pytest

from targum.render.builder import (
    LISTS,
    about_page,
    add_page,
    asset_files,
    carried,
    chat_page,
    holding_page,
    legal_page,
    library_page,
    list_page,
    not_found_page,
    playlists_page,
    progress_page,
    saved_page,
    signin_page,
    subscription_page,
    tanakh_map_page,
    welcome_page,
    you_page,
)

playwright_api = pytest.importorskip(
    "playwright.sync_api", reason="Playwright is not installed: uv sync --extra browser"
)

TOKEN = "test-key"


def pages() -> dict[str, str]:
    """Every page the server renders at start-up, as it renders them."""
    built = {
        "add": add_page(TOKEN),
        "chat": chat_page(TOKEN),
        "welcome": welcome_page(TOKEN),
        "library": library_page(TOKEN),
        "playlists": playlists_page(TOKEN),
        "subscription": subscription_page(TOKEN),
        "progress": progress_page(TOKEN),
        "tanakh": tanakh_map_page(TOKEN),
        "you": you_page(TOKEN),
        "saved": saved_page(TOKEN),
        # The 404 is a desk page with the top bar since 2026-10-09 (design.md §12).
        "missing": not_found_page(TOKEN),
    }
    built.update({f"words:{which}": list_page(TOKEN, which) for which in LISTS})
    return built


@pytest.fixture(scope="module")
def browser():
    """One Chromium for the file. Launching one a test is most of the run."""
    try:
        driver = playwright_api.sync_playwright().start()
    except Exception as why:  # pragma: no cover - environment, not behaviour
        pytest.skip(f"Playwright will not start: {why}")
    try:
        running = driver.chromium.launch()
    except Exception as why:  # pragma: no cover - the browser itself is not installed
        driver.stop()
        pytest.skip(f"no Chromium: run `playwright install chromium` ({why})")
    yield running
    running.close()
    driver.stop()


@pytest.mark.parametrize("name", sorted(pages()))
def test_a_page_runs_its_scripts_without_throwing(browser, tmp_path: Path, name: str) -> None:
    """Opened off the disk, so there is no server behind it.

    That is the harsher of the two cases and the right one to hold: every fetch fails,
    every page has to survive it, and what is left is the page's own code. A failed fetch
    should be a rejected promise the page catches — the You page and the library did not,
    which this found on its first run, and a You page whose request failed showed nothing
    at all, not even the line telling somebody where to sign in.
    """
    page_file = tmp_path / f"{name.replace(':', '-')}.html"
    page_file.write_text(carried(pages()[name]), encoding="utf-8")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    thrown: list[str] = []
    open_page.on("pageerror", lambda error: thrown.append(str(error)))
    open_page.goto(page_file.as_uri())
    # Long enough for the account to have been asked for and refused.
    open_page.wait_for_timeout(300)
    context.close()

    assert not thrown, f"{name} threw: {thrown}"


def test_the_grammar_page_catches_a_first_ask_that_fails_before_its_last_script(
    browser,
) -> None:
    """The flake in the test above, made to happen every time (targum-internal#504).

    `grammar.js` asks for the practice as it runs, and `yours.js`, the page's last script,
    is what catches a refusal. Read off the disk as one document the two run back to back,
    and only a parser that yielded between them let the failed fetch land first: about one
    CI run in three, "Failed to fetch". Served as a desk page is, by address, the browser
    runs other tasks between one file and the next, so a reader offline met it too. Here
    `yours.js` is held until the ask has failed, which is the gap made wide.
    """
    files = asset_files()
    last = next(path for path in files if re.fullmatch(r"/assets/yours\.[0-9a-f]+\.js", path))
    html = list_page(TOKEN, "grammar")
    assert last in html, "the grammar page no longer ends on yours.js"
    # Named somewhere else for this test: every route here answers the desk's own files
    # before the test's handler sees them (`conftest.desk_files_in_routed_browsers`).
    html = html.replace(f'src="{last}"', 'src="/held/yours.js"')
    held: list = []
    failed: list[str] = []

    def answer(route, request):
        path = urlparse(request.url).path
        if path == "/grammar":
            route.fulfill(status=200, content_type="text/html", body=html)
        elif path == "/held/yours.js":
            held.append(route)
        else:
            if path == "/account/practice":
                failed.append(path)
            route.abort()

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    thrown: list[str] = []
    open_page.on("pageerror", lambda error: thrown.append(str(error)))
    open_page.route("http://grammar.test/**", answer)
    open_page.goto("http://grammar.test/grammar", wait_until="commit")
    for _ in range(50):
        if failed and held:
            break
        open_page.wait_for_timeout(50)
    # Long enough for an uncaught rejection to be reported, then the last script.
    open_page.wait_for_timeout(300)
    assert failed and held, "the practice was never asked for, or yours.js never fetched"
    body, kind, _ = files[last]
    held[0].fulfill(status=200, content_type=kind, body=body)
    open_page.wait_for_timeout(300)
    said = open_page.evaluate("() => document.getElementById('nothing').hidden")
    context.close()

    assert not thrown, f"the grammar page threw: {thrown}"
    assert said is False, "the refusal was not drawn once yours.js ran"


def test_the_add_page_wires_its_button(browser, tmp_path: Path) -> None:
    """The one assertion that says what the throw cost, rather than that there was one.

    `go.onclick` is assigned near the bottom of `add.js`, below everything else the page
    sets up, which makes it a good witness: if anything above it threw, this is null and
    the button a reader presses does nothing at all — no upload, no pasted text, no link.
    """
    page_file = tmp_path / "add.html"
    page_file.write_text(carried(add_page(TOKEN)), encoding="utf-8")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.goto(page_file.as_uri())
    open_page.wait_for_timeout(300)
    wired = open_page.evaluate("() => !!document.getElementById('go').onclick")
    context.close()

    assert wired, "the Add button is not wired to anything"


#: What the page sends when somebody presses Add. `/prepare` is answered here rather than
#: by a server: what is under test is the client's half — that pressing the button reads
#: what was given and asks for a price — and a real one would ingest, segment and cost
#: real time to say the same thing.
PRICED = {"id": "j1", "title": "A text", "cost": 0.02, "chapters": 1, "buying": 1, "words": 4}


def _press_and_wait_for_the_price(page, press: str = "#go") -> None:
    """Press `press` and return once `/prepare` has been answered.

    Waited on, not slept on (targum-internal#713): a fixed 400–500 ms after the press failed
    once on a slow runner with `/prepare` never asked, because the page reads the files
    it was given before it asks. The route's answer is what puts the request in `asked`,
    so the response is the moment the assertions can read it. A press that never asks
    still fails, as Playwright's timeout."""
    with page.expect_response(lambda response: "/prepare" in response.url):
        page.click(press)


def test_pasted_text_reaches_the_server_when_the_button_is_pressed(browser, tmp_path: Path) -> None:
    """The whole of what a reader does on this page, end to end on the client's side.

    It is not enough that the button is wired: what broke was a throw above it, and the
    thing that made it invisible is that the page still drew perfectly. So this presses
    it, and reads what came out the other end.
    """
    # Served from an address rather than opened off the disk, unlike the tests above: a
    # `file://` page cannot fetch a relative path at all — the browser refuses the scheme
    # before anything can answer — and what is under test here is the request.
    html = add_page(TOKEN)
    asked: list[dict] = []

    def answer(route, request):
        if "/prepare" in request.url:
            asked.append(request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(PRICED))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            # Everything else the page asks for on the way up — the account, mostly.
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.fill("#given", "בארץ־ישראל קם העם היהודי")
    _press_and_wait_for_the_price(open_page)
    context.close()

    assert asked, "pressing Add asked for nothing"
    sent = asked[0]
    # Pasted text is a file like any other by the time it leaves: named for its first
    # line, because a paste has no other way of carrying a title.
    assert sent["name"].endswith(".txt")
    assert base64.b64decode(sent["content"]).decode("utf-8") == "בארץ־ישראל קם העם היהודי"
    assert sent["to"] and sent["words"] is True


#: A subtitle file, a text and its translation, as the box is given them.
SUBTITLE = b"1\n00:00:01,000 --> 00:00:02,000\nshalom\n"
ENGLISH = b"In the beginning God created the heaven and the earth."
HEBREW = "בראשית ברא אלהים את השמים ואת הארץ".encode()


def _add_served(browser, asked: list[dict]):
    """The Add page from an address, with `/prepare` answered and remembered."""
    html = add_page(TOKEN)

    def answer(route, request):
        if "/prepare" in request.url:
            asked.append(request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(PRICED))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    return context, open_page


def test_with_nothing_new_to_make_the_line_under_the_box_does_not_say_press_upload(
    browser,
) -> None:
    """QA 2026-10-11: on a box that can make nothing new, Upload is drawn disabled under
    a banner that says so, and the line under the field still said "Press Upload and
    we'll look for it" and "We'll work out how long it'll take". It says what still
    works now; the banner says what doesn't, once (QA 2026-10-20, targum-internal#466)."""
    html = add_page(TOKEN, no_key="We can't get anything new ready right now.")

    def answer(route, request):
        if request.url.endswith("/add"):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    page.route("http://add.test/**", answer)
    page.goto("http://add.test/add")
    said = []
    for typed in ("https://www.youtube.com/watch?v=abc", "I want something about cooking"):
        page.fill("#given", typed)
        page.wait_for_timeout(250)
        said.append(page.locator("#understood").inner_text())
    disabled = page.locator("#go").is_disabled()
    context.close()
    assert disabled
    for line in said:
        assert "Press Upload" not in line and "work out how long" not in line, said
        assert line == "Everything you have still opens.", said


def test_a_link_in_the_box_is_priced_as_a_link(browser) -> None:
    """One box (2026-09-13, targum-internal#249): a link typed where a text could be is
    sent as the source, and the line under the box says it is a link before anything."""
    asked: list[dict] = []
    context, open_page = _add_served(browser, asked)
    open_page.fill("#given", "https://www.kan.org.il/content/kan/podcasts/p-1/12345/")
    said = open_page.text_content("#understood")
    summary = open_page.is_visible("#summary")
    _press_and_wait_for_the_price(open_page)
    context.close()

    assert said and said.startswith("Thanks for the link"), said
    assert summary, "every choice on one line once something is in the box"
    assert asked and asked[0]["source"].startswith("https://www.kan.org.il/"), asked
    assert "content" not in asked[0], "a link is not a pasted text"


def test_a_recording_and_its_subtitles_are_paired_without_asking(browser) -> None:
    """Dropped together, a recording and a subtitle file are a recording with its own
    transcript: Transcript is set to I have one by the box, not by the reader."""
    context, open_page = _add_served(browser, [])
    open_page.set_input_files(
        "#file",
        [
            {"name": "shiur-12.m4a", "mimeType": "audio/mp4", "buffer": b"\x00" * 2048},
            {"name": "shiur-12.srt", "mimeType": "text/plain", "buffer": SUBTITLE},
        ],
    )
    open_page.wait_for_timeout(200)
    got = open_page.evaluate(
        """() => ({
          chips: [...document.querySelectorAll('.given-file-meta')].map((m) => m.textContent),
          said: document.getElementById('understood').textContent,
          mine: document.querySelector('[data-spoken="mine"]').getAttribute('aria-pressed'),
          transcriptRow: !document.getElementById('audio-extra').hidden,
          translationRow: !document.getElementById('translation-row').hidden,
          line: document.getElementById('summary-line').textContent,
        })"""
    )
    context.close()

    assert len(got["chips"]) == 2 and got["chips"][1].startswith("transcript"), got
    assert "the transcript that came with it" in got["said"], got
    assert got["mine"] == "true" and got["transcriptRow"], got
    assert not got["translationRow"], "a recording goes up in pieces, with no translation row"
    assert "your transcript" in got["line"], got


def test_a_text_and_its_translation_are_paired_by_their_script(browser) -> None:
    """Two plain texts, one in Hebrew letters and one in Latin: the Hebrew is the text and
    the other is its translation, and both reach `/prepare`."""
    asked: list[dict] = []
    context, open_page = _add_served(browser, asked)
    open_page.set_input_files(
        "#file",
        [
            {"name": "english.txt", "mimeType": "text/plain", "buffer": ENGLISH},
            {"name": "hebrew.txt", "mimeType": "text/plain", "buffer": HEBREW},
        ],
    )
    # Both files are read before the box can pair them; it says so by pressing I have one
    # (a button in a row that need not be open, so attached rather than visible).
    open_page.wait_for_selector('[data-how="mine"][aria-pressed="true"]', state="attached")
    mine = open_page.get_attribute('[data-how="mine"]', "aria-pressed")
    _press_and_wait_for_the_price(open_page)
    context.close()

    assert mine == "true", "the box pressed I have one"
    assert asked, "Continue asked for a price"
    assert asked[0]["name"] == "hebrew.txt", asked[0].get("name")
    assert asked[0]["translationName"] == "english.txt"


#: The line that was refused on 2026-09-14, as it was pasted.
ITALIAN = "Suo marito sta guardando nella macchina. \u201cDov\u2019\u00e8 la tenda?\u201d dice."


def _add_in(browser, code: str, asked: list[dict]):
    """The Add page with `code` chosen in the menu at the top, as a reader left it."""
    html = add_page(TOKEN)

    def answer(route, request):
        if "/prepare" in request.url:
            asked.append(request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(PRICED))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    context.add_init_script(f"localStorage.setItem('targum:language', '{code}')")
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    return context, open_page


def test_a_paste_is_read_in_the_language_chosen(browser) -> None:
    """Italian chosen at the top, Italian pasted: a text in Italian, priced as one
    (2026-09-14). It was refused as "another script", because the box only ever looked
    for Hebrew letters, and every line on the page said Hebrew."""
    asked: list[dict] = []
    context, open_page = _add_in(browser, "it", asked)
    open_page.fill("#given", ITALIAN)
    got = open_page.evaluate(
        """() => ({
          from: document.getElementById('from').value,
          said: document.getElementById('understood').textContent,
          placeholder: document.getElementById('given').placeholder,
          label: document.getElementById('given').getAttribute('aria-label'),
        })"""
    )
    open_page.click("#change")
    open_page.click('[data-how="mine"]')
    note = open_page.text_content("#how-note")
    _press_and_wait_for_the_price(open_page)
    context.close()

    assert got["from"] == "it", got
    assert got["said"] == "That's 10 words of Italian.", got
    assert "Italian" in got["placeholder"] and "Hebrew" not in got["placeholder"], got
    assert "Italian" in got["label"] and "Hebrew" not in got["label"], got
    assert note and "Italian" in note, note
    assert asked and asked[0]["from"] == "it", asked


def test_english_is_a_request_beside_a_latin_alphabet_language(browser) -> None:
    """With French chosen, English letters are French letters, so the words decide: a
    line about what the reader wants is still a request, never priced as French."""
    asked: list[dict] = []
    context, open_page = _add_in(browser, "fr", asked)
    open_page.fill("#given", "a short podcast about why flats in Paris cost so much")
    said = open_page.text_content("#understood")
    open_page.click("#go")
    open_page.wait_for_timeout(400)
    context.close()

    assert said and "what you want to read" in said, said
    assert asked == [], "a description never reaches /prepare"


def test_the_wrong_script_names_the_language_chosen(browser) -> None:
    """Hebrew pasted with Russian chosen is not refused as Hebrew's other script: the
    line names Russian, its letters, and where the language is chosen."""
    context, open_page = _add_in(browser, "ru", [])
    open_page.fill("#given", " ".join(["בראשית ברא אלהים את השמים ואת הארץ"] * 7))
    said = open_page.text_content("#understood")
    context.close()

    assert said == (
        "You're adding Russian, and this isn't in Cyrillic letters. "
        "Choose the language it's in beside Upload."
    ), said


def test_a_description_is_never_priced(browser) -> None:
    """A sentence about what the reader wants is a request, not a text: Continue sends
    nothing to `/prepare`. Ask targum is gone with the board (2026-10-09); a description
    typed anyway is still looked for in place."""
    asked: list[dict] = []
    context, open_page = _add_served(browser, asked)
    open_page.fill("#given", "a short podcast about why flats in Tel Aviv cost so much")
    said = open_page.text_content("#understood")
    open_page.click("#go")
    open_page.wait_for_timeout(400)
    context.close()

    assert said and "what you want to read" in said, said
    assert asked == [], "a description never reaches /prepare"


def test_a_library_card_holds_together_at_phone_width(browser, tmp_path: Path) -> None:
    """A text carries a chip, a Hebrew title and an English one. At 390px the Hebrew
    title never breaks across lines — a title in two pieces reads as two titles — and the
    row of See all keeps its picture, its title and how much is known inside the phone
    (board SeeAllPhone; design.md §12, "The Library stands on the ground", 2026-10-09).
    """
    page_file = tmp_path / "library.html"
    page_file.write_text(carried(library_page(TOKEN)), encoding="utf-8")

    shared = [
        {
            "name": "scene-01-nice-to-meet-you-he",
            "title": "נעים מאוד",
            "english": "Nice to meet you",
            "language": "he",
            "document": "h1",
            "entry": "scene-01-nice-to-meet-you",
            "kind": "dialogue",
            "register": "modern",
            "difficulty": 5,
            "minutes": 1,
            "words": 22,
            "spoken": True,
            "shared": True,
            "drawn": False,
            "sections": 1,
            "chapters": [],
            "readyChapters": 0,
            "built": 0,
        }
    ]
    context = browser.new_context(viewport={"width": 390, "height": 844})
    open_page = context.new_page()
    # Over http, not off the disk: a page on `file:` cannot fetch at all, and the shared
    # rows arrive by fetch. Both the page and its one request are answered here.
    html = page_file.read_text(encoding="utf-8")
    # The last route registered is asked first, so the catch-all goes in before the two
    # that answer.
    open_page.route("http://targum.test/**", lambda route: route.fulfill(status=404, body=""))
    open_page.route(
        "http://targum.test/library*",
        lambda route: route.fulfill(status=200, content_type="text/html", body=html),
    )
    open_page.route(
        "**/readers*",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({"readers": [], "shared": shared, "trash": [], "covers": False}),
        ),
    )
    # The list, which is behind See all since the Library landed on its shelves
    # (design.md §12, 2026-10-09): sent to the scene, as Learn's links were, so its
    # shelf is open and the card is in the list.
    open_page.goto("http://targum.test/library#scene-01-nice-to-meet-you")
    open_page.wait_for_timeout(500)
    measured = open_page.evaluate(
        """() => {
          const row = document.querySelector('[data-row="scene-01-nice-to-meet-you"]');
          if (!row) return { missing: true };
          const bdi = row.querySelector('.row-name');
          const chip = row.querySelector('.row-next');
          const known = row.querySelector('.see-known');
          if (!bdi) return { missing: true };
          const b = bdi.getBoundingClientRect();
          const k = known.getBoundingClientRect();
          return {
            titleLines: bdi.getClientRects().length,
            chipText: chip ? chip.textContent : "",
            knownInside: k.right <= 390 && k.width > 0,
            titleInside: b.right <= 390,
            width: document.documentElement.scrollWidth,
          };
        }"""
    )
    context.close()

    assert not measured.get("missing"), "the shared scene has a card"
    assert measured["titleLines"] == 1, "the Hebrew title never breaks"
    assert measured["chipText"] == "Start here"
    assert measured["knownInside"] and measured["titleInside"], measured
    assert measured["width"] <= 390, "and the page does not scroll sideways"


@pytest.mark.parametrize("width", [320, 390, 430, 540])
def test_the_header_holds_its_corners_at_phone_width(browser, tmp_path: Path, width: int) -> None:
    """On a phone the header is one line — the name at one corner and the bell and the
    account at the other, find in the account's sheet since 2026-09-14 (design.md §13;
    the light switch that sat beside it left on 2026-09-19) — and the four places are a bar at the
    foot of the window (phase 4, 2026-09-11), flush with its edges. They used to sit
    under the name, and before that indented under it with Upload cut off at the edge:
    a cascade bug is invisible in the file and obvious on a phone, which is why this is
    measured rather than read."""
    page_file = tmp_path / "home.html"
    page_file.write_text(carried(list_page(TOKEN, "texts")), encoding="utf-8")
    context = browser.new_context(viewport={"width": width, "height": 844})
    open_page = context.new_page()
    open_page.goto(page_file.as_uri())
    open_page.wait_for_timeout(300)
    measured = open_page.evaluate(
        """() => {
          const box = (s) => document.querySelector(s).getBoundingClientRect();
          const brand = box('.brand'), nav = box('.site-nav');
          const account = box('.account');
          const shown = (s) => getComputedStyle(document.querySelector(s)).display;
          return {
            navFlush: nav.left <= 1 && nav.right >= document.documentElement.clientWidth - 1,
            navBelow: Math.abs(nav.bottom - window.innerHeight) <= 1
              && getComputedStyle(document.querySelector('.site-nav')).position === 'fixed',
            barFind: shown('.site-head-row > .palette-open'),
            anySwitch: !!document.querySelector('[data-theme-toggle]'),
            accountBeside: account.top < brand.bottom && account.bottom > brand.top,
            accountAtEdge: account.right >= document.documentElement.clientWidth - 24,
            noUpload: document.querySelector('.upload') === null,
            cut: [...document.querySelectorAll('.site-nav a')]
              .filter((a) => a.scrollWidth > a.clientWidth + 1).map((a) => a.textContent),
            width: document.documentElement.scrollWidth,
          };
        }"""
    )
    context.close()

    assert measured["navFlush"], "the places take the whole foot of the window"
    assert measured["navBelow"], "and stay there"
    assert measured["accountBeside"], "the corner is the account's"
    assert measured["accountAtEdge"], "at the far edge"
    assert measured["barFind"] == "none", measured
    assert not measured["anySwitch"], "there is one look, and no switch for another"
    assert measured["noUpload"], "Upload left the corner on 2026-09-06: it is the + on the box"
    assert measured["cut"] == [], "all four places are read whole, Add among them (2026-09-13)"
    assert measured["width"] <= width, "and the page does not scroll sideways"


@pytest.mark.parametrize("width", [320, 360, 384, 412])
def test_a_signed_in_header_fits_a_phone(browser, width: int) -> None:
    """Signed in, with two languages, the bar holds the name, the language, find, the
    bell and the account. It was 385px wide whatever the screen, so a
    phone narrower than that scrolled sideways; the account was squashed into an oval;
    and the language's chevron stood outside its pill, its `::after` taken by the reach
    `reader.css` gives the button on a touch screen (2026-09-14)."""
    html = list_page(TOKEN, "texts")

    def answer(route, request):
        u = request.url
        if "/account/me" in u:
            # The two languages said by the account as well as by this browser, as the
            # server always says them (2026-10-07, targum-internal#425). Without them
            # `sync.js` mirrored `me.learning || []` over the init script's two, so the
            # menu was drawn twice: with two by the nav's own default at load, visible,
            # and again by Learn once the shelf answered, with one and hidden. Which of
            # the two the wait below met was a matter of timing, and on a slow runner it
            # met the second and waited 30 s for a button that never shows.
            body = {
                "signedIn": True,
                "email": "d@x.test",
                "initials": "DJ",
                "language": "he",
                "learning": ["he", "it"],
            }
        elif request.resource_type == "document":
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        else:
            body = {}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(
        viewport={"width": width, "height": 700}, is_mobile=True, has_touch=True
    )
    page = context.new_page()
    page.add_init_script(
        "localStorage.setItem('targum:learning', JSON.stringify(['he', 'it']));"
        "localStorage.setItem('targum:language', 'he');"
        "sessionStorage.setItem('targum:arrival-over', '1');"
    )
    page.route("http://learn.test/**", answer)
    page.goto(f"http://learn.test/learn?k={TOKEN}")
    page.wait_for_selector(".account > button.avatar")
    # Home's own menu, not the nav's default drawn before it: the waiting line is hidden
    # once the shelf is drawn, so once it is gone the menu measured is the last one.
    page.wait_for_selector("#home-waiting", state="hidden")
    page.wait_for_selector(".lang-open")
    page.wait_for_timeout(200)
    got = page.evaluate(
        """() => {
          const open = document.querySelector('.lang-open');
          const pill = open.getBoundingClientRect();
          const chevron = getComputedStyle(open, '::before');
          const account = document.querySelector('.account > button').getBoundingClientRect();
          // What a thumb reaches: 20px either side of the middle, and above and below.
          const reaches = (sel) => {
            const el = document.querySelector(sel);
            const box = el.getBoundingClientRect();
            const x = box.left + box.width / 2, y = box.top + box.height / 2;
            const hit = (dx, dy) => el.contains(document.elementFromPoint(x + dx, y + dy));
            return hit(-20, 0) && hit(20, 0) && hit(0, -20) && hit(0, 20);
          };
          return {
            bell: reaches('.notices > button'), avatar: reaches('.account > button'),
            inner: window.innerWidth, scrollWidth: document.documentElement.scrollWidth,
            chevronDrawn: chevron.content === '""' && chevron.position !== 'absolute',
            flag: !open.querySelector('[class*="flag"]'),
            round: Math.abs(account.width - account.height) <= 1,
            worn: (open.querySelector('.lang-status') || {}).textContent || '',
            listed: [...document.querySelectorAll('.lang-panel [role="menuitemradio"]')].map(
              (item) => [item.getAttribute('data-code'),
                         (item.querySelector('.lang-status') || {}).textContent || '']),
          };
        }"""
    )
    context.close()
    assert got["inner"] == width and got["scrollWidth"] <= width, f"sideways at {width}px: {got}"
    # No flag since 2026-10-09 (design.md §12, "The boards are the desk"): the name says it.
    assert got["chevronDrawn"] and got["flag"], f"the chevron in its pill, and no flag: {got}"
    assert got["round"], f"the account is a circle: {got}"
    # QA 2026-10-11: the bell was 30px wide under a thumb, and the account's reach was
    # clipped to its circle by `overflow: hidden`.
    assert got["bell"] and got["avatar"], f"the bell and the account reach 44px: {got}"
    # How far along each language is, a badge and nothing more (design.md §12, 2026-10-09),
    # from the one table the test in `test_stages.py` holds to the facts (2026-10-12).
    assert got["worn"] == "Beta", got
    assert got["listed"] == [["he", "Beta"], ["it", "Experimental"]], got


def _arrival_page(
    browser,
    width: int,
    height: int = 667,
    language: str | None = "English",
    locale: str = "ru-RU",
):
    """The arrival for a brand-new account on a shelf of three, at a phone's size.

    A brand-new account whose browser gives a sign of Russian is asked which language the
    page speaks before anything else (design.md §12, 2026-09-20 and 2026-09-28), so the
    page handed back is the one after that answer — which language they are learning —
    unless `language` is None, which leaves it on the first screen for the test that is
    about it. With no sign of Russian nothing is asked and the page starts on the three."""
    html = welcome_page(TOKEN)
    shelf = [
        {
            "name": name, "document": name, "entry": name, "title": title, "language": "he",
            "register": "modern", "kind": "article", "tags": ["sport", "journalism"],
            "difficulty": hard, "sections": 1, "chapters": [], "readyChapters": 0, "built": 1,
            "opened": 0, "drawn": True,
        }
        for name, title, hard in (("easy", "קל", 5), ("mid", "בינוני", 20), ("hard", "קשה", 45))
    ]  # fmt: skip
    went: list[str] = []

    def answer(route, request):
        u = request.url
        if "/reader/" in u:
            went.append(u)
            return route.fulfill(status=200, content_type="text/html", body="<p>reader</p>")
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        if "/account/me" in u:
            body = {"signedIn": True, "email": "new@x.test", "initials": "N", "language": "he"}
        elif "/readers" in u:
            body = {"readers": [], "shared": shelf, "trash": [], "covers": False}
        else:
            body = {}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(
        viewport={"width": width, "height": height},
        is_mobile=True,
        has_touch=True,
        locale=locale,
    )
    page = context.new_page()
    page.route("http://learn.test/**", answer)
    page.goto(f"http://learn.test/welcome?k={TOKEN}")

    if not locale.startswith("ru"):
        page.wait_for_selector("#arrival-learning:not([hidden]) .arrival-lang")
        page.wait_for_timeout(300)
        return context, page, went
    page.wait_for_selector("#arrival-language:not([hidden]) .arrival-rung")
    if language is not None:
        page.locator("#arrival-tongues .arrival-rung", has_text=language).tap()
        page.wait_for_selector("#arrival-learning:not([hidden]) .arrival-lang")
    page.wait_for_timeout(300)
    return context, page, went


ARRIVAL_MEASURE = """() => {
  const seen = (el) => {
    if (!el || el.hidden) return false;
    const box = el.getBoundingClientRect();
    return box.width > 0 && box.height > 0 && getComputedStyle(el).visibility !== 'hidden';
  };
  const filled = [...document.querySelectorAll('button, a')].filter((el) => {
    if (!seen(el)) return false;
    const paint = getComputedStyle(el).backgroundColor;
    return paint === 'rgb(31, 111, 107)';  // the primary, filled (§13)
  });
  const foot = document.querySelector('.arrival-foot').getBoundingClientRect();
  const cards = [...document.querySelectorAll('.arrival-lang')]
    .map((d) => d.getBoundingClientRect());
  return {
    filled: filled.map((el) => el.id || el.className),
    footInView: foot.top >= 0 && foot.bottom <= window.innerHeight,
    footFixed: getComputedStyle(document.querySelector('.arrival-foot')).position,
    cards: cards.length,
    tall: cards.every((d) => d.height >= 43.5),
    clearOfFoot: cards.every((d) => d.bottom <= foot.top + 1),
    chrome: ['.site-head', '.talk-cta', '.site-footer']
      .filter((s) => seen(document.querySelector(s))),
    sideways: document.documentElement.scrollWidth > window.innerWidth,
    badges: [...document.querySelectorAll('.arrival-lang .lang-status')].map((b) => b.textContent),
  };
}"""


@pytest.mark.parametrize("width", [320, 375, 412])
def test_the_arrival_is_the_screen_on_a_phone(browser, width: int) -> None:
    """The FirstRunPhone board (2026-10-09): the six languages a row each, a thumb's
    height, all above Continue across the foot of the window, and nothing of the chrome —
    no head, no pill, no foot: there is nowhere to go yet, and the pill covered the press.

    Measured in a browser because none of this is visible in the file — it is a cascade
    and a fixed foot, and the last notes' bugs were all found by opening the page."""
    context, page, _ = _arrival_page(browser, width)
    got = page.evaluate(ARRIVAL_MEASURE)
    context.close()
    assert got["footFixed"] == "fixed" and got["footInView"], got
    assert got["filled"] == ["arrival-done"], f"Continue is the one filled press: {got}"
    assert got["cards"] == 6 and got["tall"] and got["clearOfFoot"], got
    # Hebrew wears the Beta it earned and Russian the Alpha it is kept at (design.md §12,
    # "Russian wears Alpha while its read-through is done", 2026-10-21); the rest wear what
    # they have earned (§12, "A badge is a promise, checked", 2026-10-12).
    assert got["badges"] == ["Beta", "Alpha"] + ["Experimental"] * 4
    assert got["chrome"] == [], got
    assert not got["sideways"]


def test_the_arrival_leads_into_a_text_past_the_words_check(browser) -> None:
    """Continue on Hebrew, a subject, Continue, a level, Continue — then the words check's
    two rounds and its thanks (design.md §12, "The arrival asks which words you know",
    2026-11-01) — and the reader is open, at the level they named (2026-09-19 and
    2026-10-09)."""
    context, page, went = _arrival_page(browser, 375, locale="en-US")
    page.locator("#arrival-done").tap()
    page.wait_for_selector("#arrival-subjects:not([hidden]) .arrival-door")
    page.locator(".arrival-door", has_text="News").first.tap()
    page.locator("#arrival-done").tap()
    page.wait_for_selector("#arrival-level:not([hidden]) .arrival-rung")
    second = page.evaluate(
        """() => ({
          step: document.getElementById('arrival-step').textContent,
          rungs: [...document.querySelectorAll('#arrival-levels .arrival-rung')]
            .map((r) => r.textContent),
          asked: document.getElementById('arrival-asks-level').getBoundingClientRect().top >= 0,
          asleep: document.getElementById('arrival-done').disabled,
          why: (() => {
            const why = document.getElementById('arrival-why');
            const box = why.getBoundingClientRect();
            const done = document.getElementById('arrival-done').getBoundingClientRect();
            return {said: why.hidden ? '' : why.textContent, height: box.height,
                    above: box.bottom <= done.top,
                    inView: box.top >= 0 && box.bottom <= innerHeight,
                    tied: document.getElementById('arrival-done').getAttribute('aria-describedby')};
          })(),
        })"""
    )
    assert second["step"] == "3 of 5" and len(second["rungs"]) == 4, second
    assert second["asked"] and second["asleep"], second
    # Why it is asleep, over the press on a phone and tied to it (targum-internal#523).
    why = second["why"]
    assert why["said"] == "Choose a level to continue." and why["height"] > 0, why
    assert why["above"] and why["inView"] and why["tied"] == "arrival-why", why
    page.locator(".arrival-rung", has_text="I’m just starting").tap()
    assert page.locator("#arrival-why").is_hidden(), "awake, it needs no reason"
    page.locator("#arrival-done").tap()
    page.wait_for_selector("#arrival-check:not([hidden]) .arrival-word")
    assert page.inner_text("#arrival-step") == "4 of 5"
    page.locator("#arrival-done").tap()  # Next
    page.wait_for_function("document.getElementById('arrival-step').textContent === '5 of 5'")
    page.locator("#arrival-done").tap()  # Done
    page.wait_for_selector("#arrival-thanks:not([hidden])")
    page.locator("#arrival-done").tap()  # Continue
    page.wait_for_timeout(300)
    context.close()
    assert went and "/reader/easy" in went[-1], f"the letters open the easiest text: {went}"


def test_the_phones_back_gesture_steps_back_through_the_arrival(browser) -> None:
    """Each step of the arrival is an entry in the browser's history (QA 2026-10-11). The
    back gesture on a phone left /welcome altogether from the second step, and coming
    forward again started over with every answer gone."""
    context, page, _ = _arrival_page(browser, 390, locale="en-US")
    step = "document.body.dataset.step"
    page.locator("#arrival-done").tap()
    page.wait_for_selector("#arrival-subjects:not([hidden]) .arrival-door")
    page.locator(".arrival-door", has_text="News").first.tap()
    page.locator("#arrival-done").tap()
    page.wait_for_selector("#arrival-level:not([hidden]) .arrival-rung")
    page.locator(".arrival-rung", has_text="I can read simple things").tap()

    page.go_back()
    assert page.evaluate(step) == "subjects"
    news = page.locator(".arrival-door", has_text="News").first
    assert news.get_attribute("aria-pressed") == "true", "the subject chosen is still chosen"
    page.go_back()
    assert page.evaluate(step) == "learning"
    assert page.url.endswith("/welcome?k=" + TOKEN), "and the page never left"

    page.go_forward()
    page.go_forward()
    assert page.evaluate(step) == "level"
    rung = page.locator(".arrival-rung", has_text="I can read simple things")
    assert rung.get_attribute("aria-checked") == "true", "the level chosen is still chosen"
    assert not page.locator("#arrival-done").is_disabled()

    page.locator("#arrival-back-mark").tap()
    assert page.evaluate(step) == "subjects", "the page's own back walks the same history"
    page.go_forward()
    assert page.evaluate(step) == "level"

    # A reload on the last step carries on there: the subjects kept at the second step
    # read as an arrival answered, and the level was never asked.
    page.reload()
    page.wait_for_selector("#arrival-level:not([hidden]) .arrival-rung")
    assert page.evaluate(step) == "level"
    context.close()


@pytest.mark.parametrize("width", [320, 360, 660, 768, 900])
def test_the_languages_fit_in_russian(browser, width: int) -> None:
    """In Russian «Арамейский» and «Экспериментальный» side by side pushed Aramaic's
    greeting off a 320px phone, and the three columns ran past a 660px window
    (QA 2026-10-11). The badge folds under the name instead."""
    context, page, _ = _arrival_page(browser, width, language="Русский")
    got = page.evaluate(
        """() => ({
          sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
          outside: [...document.querySelectorAll('.arrival-lang .arrival-greeting')]
            .filter((g) => {
              const box = g.getBoundingClientRect();
              const card = g.closest('.arrival-lang').getBoundingClientRect();
              return box.right > card.right + 1 || box.left < card.left - 1;
            }).map((g) => g.textContent),
        })"""
    )
    context.close()
    assert got["outside"] == [] and not got["sideways"], got


LANGUAGE_MEASURE = """() => {
  const foot = document.querySelector('.arrival-foot').getBoundingClientRect();
  const rows = [...document.querySelectorAll('#arrival-tongues .arrival-rung')];
  const seen = (el) => !!el && !el.hidden && el.getBoundingClientRect().width > 0;
  return {
    step: document.getElementById('arrival-step').textContent,
    rows: rows.map((row) => row.textContent),
    spoken: rows.map((row) => row.getAttribute('lang')),
    asks: [...document.querySelectorAll('#arrival-asks-language span')].map((s) => s.textContent),
    tall: rows.every((row) => row.getBoundingClientRect().height >= 43.5),
    rowsClearOfFoot: rows.every((row) => row.getBoundingClientRect().bottom <= foot.top + 1),
    back: seen(document.getElementById('arrival-back')),
    next: seen(document.getElementById('arrival-done')),
    learning: seen(document.getElementById('arrival-learning')),
    sideways: document.documentElement.scrollWidth > window.innerWidth,
  };
}"""


@pytest.mark.parametrize("width", [320, 375, 412])
def test_the_arrival_asks_which_language_first_on_a_phone(browser, width: int) -> None:
    """design.md §12, 2026-09-20. The first screen a browser that may read Russian meets
    is the one they can read whatever they read: the question a line a language, and a
    row each in its own name. Pressing a row is the answer."""
    context, page, _ = _arrival_page(browser, width, language=None)
    got = page.evaluate(LANGUAGE_MEASURE)
    context.close()
    # Four questions and the words check's two rounds (2026-11-01).
    assert got["step"] == "1 of 6", got
    assert got["rows"] == ["English", "Русский", "Other · Другой"], got
    # Each language's row says which language it is in; the last is in both, and says none.
    assert got["spoken"] == ["en", "ru", None], got
    assert len(got["asks"]) == 2, f"asked once in each language: {got['asks']}"
    assert got["tall"] and got["rowsClearOfFoot"], got
    assert not got["back"] and not got["next"], got
    assert not got["learning"], "one question a screen"
    assert not got["sideways"], got


def _progress_with(
    browser,
    totals: dict,
    reading: dict | None = None,
    width: int = 390,
    story: dict | None = None,
    language: str = "en",
    vocab: dict | None = None,
):
    from datetime import date, timedelta

    from targum.render.builder import progress_page

    html = progress_page(TOKEN, language)
    today = date.today()

    def row(day: date, language: str, medium: str, **amounts: int) -> dict[str, object]:
        base = {"listened": 0, "watched": 0, "words": 0}
        return {"day": str(day), "language": language, "medium": medium, **base, **amounts}

    rows = [
        row(today, "he", "listen", listened=5700),
        row(today, "he", "watch", watched=1500),
        row(today - timedelta(days=60), "he", "read", words=12400),
        row(today, "ru", "read", words=999),
    ]
    said = {"signedIn": True, "kept": True, "on": True, "totals": rows, **totals}

    def answer(route, request):
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        body = said if "/account/totals" in request.url else {}
        if "/account/reading" in request.url and reading is not None:
            body = {"signedIn": True, "reading": reading}
        if "/account/story" in request.url and story is not None:
            body = {"signedIn": True, **story}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(viewport={"width": width, "height": 844})
    page = context.new_page()
    words = vocab or {"a": {"surface": "a", "status": 9, "band": "easy", "at": 1}}
    page.add_init_script(
        f"localStorage.setItem('targum:vocab:he', {json.dumps(json.dumps(words))});"
        " localStorage.setItem('targum:language', 'he')"
    )
    page.route("http://progress.test/**", answer)
    page.goto(f"http://progress.test/progress?k={TOKEN}")
    page.wait_for_timeout(600)
    return context, page


SPENT = """() => ({
  shown: !document.getElementById('spent').hidden,
  off: !document.getElementById('spent-off').hidden,
  figures: [...document.querySelectorAll('.spent-figure')].map(
    (f) => [...f.children].map((c) => c.textContent).join(' | ')
  ),
  pressed: [...document.querySelectorAll('#how-by button')].map(
    (b) => b.textContent + ':' + b.getAttribute('aria-pressed')
  ),
  days: document.getElementById('how-days').hidden
    ? null : document.getElementById('days-grid').getAttribute('aria-label'),
  sideways: document.documentElement.scrollWidth > window.innerWidth,
})"""


@pytest.mark.parametrize("width", [390, 1440])
def test_progress_says_words_read_and_time_listening_and_narrows_them(browser, width: int) -> None:
    """design.md §12, 2026-10-30: two figures, listening and watching as one with the
    watched part under it, read off the account's own record in the page's language (the
    Russian row is not counted here). Today | Week | Month | All time is a `.seg` that a keyboard
    presses and a screen reader hears pressed; the days active go on All time."""
    context, page = _progress_with(browser, {}, width=width)
    month = page.evaluate(SPENT)
    page.locator("#how-by button", has_text="All time").focus()
    page.keyboard.press("Enter")
    ever = page.evaluate(SPENT)
    page.locator("#how-by button", has_text="Week").click()
    week = page.evaluate(SPENT)
    context.close()

    assert month["shown"] and not month["sideways"], month
    assert month["pressed"] == ["Today:false", "Week:false", "Month:true", "All time:false"]
    assert month["figures"] == [
        "0 | Words read",
        "2 h | Time listening | Including 25 min of video",
    ], "the book was two months ago, and nothing before it to compare with"
    assert month["days"] == "You were active on 1 of the last 30 days."
    assert ever["pressed"] == ["Today:false", "Week:false", "Month:false", "All time:true"]
    assert ever["figures"][0] == "12,400 | Words read"
    assert ever["days"] is None, "no grid on All time"
    assert week["days"] == "You were active on 1 of the last 7 days."
    assert not week["sideways"]


STORY = {
    "library": True,
    "known": 1,
    "ladder": [
        {"kind": "A1", "name": "A1", "state": "easy", "texts": 120, "readable": 118},
        {"kind": "A2", "name": "A2", "state": "easy", "texts": 150, "readable": 143},
        {"kind": "B1", "name": "B1", "state": "next", "texts": 90, "readable": 12},
        {"kind": "B2", "name": "B2", "state": "ahead", "texts": 45, "readable": 0},
    ],
    "here": 1,
    "next": 2,
    "level": None,
    "texts": [{"id": "jonah", "title": "יונה", "english": "Jonah", "known": 91}],
    "words": [{"lemma": "a", "texts": 3}],
}

STORY_SEEN = """() => ({
  head: document.getElementById('where-title').textContent,
  title: document.getElementById('where-section').textContent,
  rungs: [...document.querySelectorAll('#touchstones .touch a')].map((a) => ({
    text: a.textContent, href: a.getAttribute('href'), height: a.getBoundingClientRect().height,
  })),
  parts: [...document.querySelectorAll('.story-step')].map((p) => p.textContent),
  credits: !!document.getElementById('hours-line'),
  level: [...document.querySelectorAll('#level-rows .next-row')].map((r) => r.textContent),
  sideways: document.documentElement.scrollWidth > window.innerWidth,
})"""


@pytest.mark.parametrize("width", [390, 1280])
def test_progress_tells_its_story_in_three_parts(browser, width: int) -> None:
    """§12, 2026-10-09 and 2026-10-28: your level, on the ladder of the language's own
    kinds of text, each opening its shelf; how you got here; what next. No credits on the
    page, and nothing wider than a phone."""
    import os

    context, page = _progress_with(browser, {}, width=width, story=STORY)
    got = page.evaluate(STORY_SEEN)
    shots = os.environ.get("TARGUM_SHOTS")
    if shots:
        page.screenshot(path=f"{shots}/progress-{width}.png", full_page=True)
    page.locator("#touchstones .touch a", has_text="B1").click()
    page.wait_for_timeout(200)
    went = page.url
    context.close()

    assert got["title"] == "Reading level"
    assert got["parts"] == ["How you got here", "What next"]
    assert [rung["text"] for rung in got["rungs"]][1:3] == [
        "A2Easy for you143 you can read now›",
        "B1Next12 you can read now›",
    ]
    assert not got["credits"], "credits are the account page's"
    assert got["level"] == ["יונה91% known"], "the title alone, as the board has it"
    assert not got["sideways"], got
    assert all(rung["height"] >= 44 for rung in got["rungs"]), "§8's thumb"
    assert went.endswith("/library?k=" + TOKEN + "#see/now/level/B1"), went


def test_progress_draws_no_such_figures_where_there_is_no_record(browser) -> None:
    """Absent, not nought. Where the box keeps no record the panel is not drawn; where the
    reader has stopped theirs, one quiet line says why and where to start it again."""
    context, page = _progress_with(browser, {"kept": False, "totals": []})
    none = page.evaluate(SPENT)
    context.close()
    assert not none["shown"] and not none["off"]

    context, page = _progress_with(browser, {"on": False, "totals": []})
    stopped = page.evaluate(SPENT)
    context.close()
    assert not stopped["shown"] and stopped["off"]


READING = """() => {
  const panel = document.getElementById('reading');
  const svg = panel.querySelector('svg');
  const box = svg ? svg.getBoundingClientRect() : null;
  return {
    shown: !panel.hidden && panel.getBoundingClientRect().height > 0,
    points: panel.querySelectorAll('.reading-point').length,
    said: [...panel.querySelectorAll('.reading-words p')].map((p) => p.textContent),
    width: box ? box.width : 0,
    height: box ? box.height : 0,
    // Inside the card's padding: the reading line is a card of its own since #553.
    panelWidth: panel.getBoundingClientRect().width
      - parseFloat(getComputedStyle(panel).paddingLeft)
      - parseFloat(getComputedStyle(panel).paddingRight),
    sideways: document.documentElement.scrollWidth > window.innerWidth,
    rem: parseFloat(getComputedStyle(document.documentElement).fontSize),
    text: panel.textContent,
  };
}"""


@pytest.mark.parametrize("width", [390, 1280])
def test_progress_draws_what_you_knew_of_what_you_read_at_phone_and_desk(
    browser, width: int
) -> None:
    """targum-internal#291. Three months draw one line across the panel, as the board
    draws it (§12, 2026-10-09), at a phone's width and on the desk; the last month is said
    as an exact percentage and a fall is not explained (§12, "Your level, v3")."""
    import os

    days = [
        {"day": "2025-06-10", "known": 70, "tokens": 100, "sections": 3},
        {"day": "2025-07-10", "known": 80, "tokens": 100, "sections": 5},
        {"day": "2025-08-10", "known": 55, "tokens": 100, "sections": 2},
    ]
    context, page = _progress_with(
        browser, {}, reading={"he": {"line": [], "days": days, "sections": 10}}, width=width
    )
    got = page.evaluate(READING)
    shots = os.environ.get("TARGUM_SHOTS")
    if shots:
        page.locator("#reading").screenshot(path=f"{shots}/reading-{width}.png")
    context.close()

    assert got["shown"] and got["points"] == 3, got
    assert got["said"][0] == "In August 2025 you knew 55% of the words you read."
    assert len(got["said"]) == 1, "a fall is drawn and not explained (David, 2026-10-29)"
    assert not got["sideways"], got
    assert 0 < got["width"] <= got["panelWidth"] + 0.5, got
    assert got["width"] >= got["panelWidth"] - 2, "the panel's full width, as the board"


def test_progress_hides_the_line_under_two_days(browser) -> None:
    """No line and no paragraph about one (David, 2026-10-09): the part is absent until
    two days can be drawn (§12, "Your level, v3")."""
    context, page = _progress_with(
        browser,
        {},
        reading={
            "he": {
                "line": [],
                "days": [{"day": "2025-06-10", "known": 7, "tokens": 100, "sections": 2}],
                "sections": 2,
            }
        },
    )
    got = page.evaluate(READING)
    context.close()
    assert not got["shown"] and got["points"] == 0, got


def test_a_deleted_text_says_where_it_went_and_can_be_undone_in_place(
    browser, tmp_path: Path
) -> None:
    """Delete sits beside Chapters, and a reload used to take the row away with Put back
    in a panel further down. The row stays, says it is in Trash, and Undo is where Delete
    was (targum-internal#278)."""
    page_file = tmp_path / "texts.html"
    page_file.write_text(carried(list_page(TOKEN, "texts")), encoding="utf-8")
    chapters = [{"number": 1, "title": "א", "ready": True, "file": "1.html"}]
    readers = [
        {
            "name": name,
            "document": name,
            "title": title,
            "language": "he",
            "chapters": chapters,
            "readyChapters": 1,
            "sections": 1,
            "built": 1,
        }
        for name, title in (("jonah", "יונה"), ("ruth", "רות"))
    ]
    # Tall enough that the shelf under home's Continue is on screen without a scroll: a
    # scroll closes an open ⋯, which is right for a reader and not what this is about.
    context = browser.new_context(viewport={"width": 390, "height": 1600})
    open_page = context.new_page()
    # The page asks the server with fetch; this answers for it, and keeps what was posted
    # across the reload Undo ends with.
    open_page.add_init_script(
        f"const readers = {json.dumps(readers)};"
        """
        const said = (x) => Promise.resolve(new Response(JSON.stringify(x)));
        window.fetch = (url, opts) => {
          const path = String(url).split('?')[0];
          if (path.endsWith('/readers')) return said({ readers, trash: [] });
          if (path.endsWith('/trash') || path.endsWith('/restore')) {
            const posted = JSON.parse(sessionStorage.getItem('posted') || '[]');
            posted.push([path.split('/').pop(), JSON.parse(opts.body).name]);
            sessionStorage.setItem('posted', JSON.stringify(posted));
            return said({ ok: true });
          }
          return said({});
        };
        """
    )
    open_page.goto(page_file.as_uri())
    # Chapters and Delete are under the row's ⋯ since 2026-09-24 (design.md §12).
    open_page.wait_for_selector(".row-more")
    open_page.locator(".row-more").first.click()
    open_page.locator(".row-menu .open-chapters").click()
    open_page.locator(".row-more").first.click()
    open_page.locator(".row-menu .bin").click()
    open_page.wait_for_selector("li.binned")
    got = open_page.evaluate(
        """() => ({
          note: document.querySelector('li.binned .binned-note').textContent,
          focused: document.activeElement.textContent,
          tree: !!document.querySelector('.chapters'),
          rows: document.querySelectorAll('#library-list > li').length,
        })"""
    )
    assert got == {"note": "יונה is in Trash", "focused": "Undo", "tree": False, "rows": 2}
    # Undo reloads the page. Waiting on the navigation itself, not on a selector the old
    # page still matches, or the evaluate below can land in the middle of the reload.
    with open_page.expect_navigation():
        open_page.locator("li.binned .restore").click()
    open_page.wait_for_selector(".row-more")
    posted = open_page.evaluate("() => JSON.parse(sessionStorage.getItem('posted'))")
    context.close()
    assert posted == [["trash", "jonah"], ["restore", "jonah"]]


def test_the_bell_is_a_sheet_that_fits_a_phone(browser) -> None:
    """A long inbox on a phone ran off the top of the screen with Clear all above it, a
    failure's address ran past the edge, a line with nothing to open put its × in the
    Open column, and the round pill stood over the sheet (2026-09-14). The pill has left a
    phone's foot for the bar since 2026-11-04, so nothing at the foot stands over it."""
    html = list_page(TOKEN, "texts")
    address = "https://www.example.test/" + "a-long-path-segment-" * 8 + "?utm_source=copy_link"
    jobs = [
        {"id": f"j{n}", "title": f"text {n}", "stage": "done", "reader": f"r{n}/reader/index.html"}
        for n in range(24)
    ] + [
        {"id": "bad", "title": "", "stage": "failed", "error": f"Client error for url '{address}'"}
    ]

    def answer(route, request):
        u = request.url
        if "/jobs" in u:
            body = {"jobs": jobs}
        elif "/account/me" in u:
            body = {"signedIn": True, "email": "d@x.test", "initials": "DJ"}
        elif request.resource_type == "document":
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        else:
            body = {}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(
        viewport={"width": 384, "height": 694}, is_mobile=True, has_touch=True
    )
    page = context.new_page()
    # Home, past the arrival a new account would be sent to first (2026-10-08).
    page.add_init_script("sessionStorage.setItem('targum:arrival-over', '1');")
    page.route("http://learn.test/**", answer)
    page.goto(f"http://learn.test/learn?k={TOKEN}")
    page.wait_for_selector("#notices-count:not([hidden])")
    page.click("#notices-open")
    page.wait_for_timeout(300)
    got = page.evaluate(
        """() => {
          const panel = document.getElementById('notices-panel');
          const box = panel.getBoundingClientRect();
          const clear = document.getElementById('notices-clear').getBoundingClientRect();
          const xs = [...panel.querySelectorAll('.notices-x')]
            .map((x) => Math.round(x.getBoundingClientRect().right));
          const pill = document.getElementById('talk-open').getBoundingClientRect();
          return {
            top: box.top, bottom: box.bottom, height: innerHeight, width: innerWidth,
            scrollWidth: document.documentElement.scrollWidth,
            panelScrolls: panel.scrollHeight > panel.clientHeight,
            clearTop: clear.top, clearBottom: clear.bottom,
            xs: [...new Set(xs)],
            pillDrawn: pill.width * pill.height > 0,
            wide: [...panel.querySelectorAll('li')]
              .filter((li) => li.scrollWidth > li.clientWidth + 1).length,
          };
        }"""
    )
    context.close()
    assert got["top"] >= 40 and got["bottom"] <= got["height"] + 1, f"on the screen: {got}"
    assert got["panelScrolls"], "the inbox scrolls inside the sheet"
    assert got["top"] <= got["clearTop"] and got["clearBottom"] <= got["bottom"], got
    assert len(got["xs"]) == 1, f"every × in one column: {got['xs']}"
    assert got["wide"] == 0 and got["scrollWidth"] <= got["width"], f"an address runs past: {got}"
    assert not got["pillDrawn"], "no pill at a phone's foot to stand over the sheet"


@pytest.mark.parametrize(
    ("language", "width", "one_line"),
    [
        ("en", 768, False),
        ("ru", 768, False),
        ("ru", 834, False),
        ("en", 1024, True),
        ("ru", 1024, True),
    ],
)
def test_the_header_never_runs_past_a_tablet(
    browser, tmp_path: Path, language: str, width: int, one_line: bool
) -> None:
    """The header is one line where it fits and two where it does not, and never wider
    than the window. This test said "at 768px everything fits" until the QA pass of
    2026-10-11 measured it in a running app: it did not, by 25px signed out and by 73px
    in Russian on every desk page, so an iPad held upright scrolled sideways and its
    account sat past the edge. Two lines start under 56rem now; at a laptop the header is
    still the one line it always was."""
    page_file = tmp_path / "home.html"
    page_file.write_text(carried(list_page(TOKEN, "texts", language)), encoding="utf-8")
    context = browser.new_context(viewport={"width": width, "height": 1024})
    open_page = context.new_page()
    open_page.goto(page_file.as_uri())
    open_page.wait_for_timeout(300)
    got = open_page.evaluate(
        """() => {
          const brand = document.querySelector('.brand').getBoundingClientRect();
          const nav = document.querySelector('.site-nav').getBoundingClientRect();
          const account = document.querySelector('.account').getBoundingClientRect();
          return {
            oneLine: nav.top < brand.bottom && nav.bottom > brand.top,
            accountInside: account.right <= document.documentElement.clientWidth + 1,
            sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
          };
        }"""
    )
    glyphs = open_page.evaluate(
        """() => [...document.querySelectorAll('.site-nav a')]
          .filter((a) => getComputedStyle(a.querySelector('.nav-glyph')).display !== 'none')
          .map((a) => a.dataset.nav)"""
    )
    context.close()
    assert got["oneLine"] is one_line, got
    assert got["accountInside"] and not got["sideways"], f"the page scrolls sideways: {got}"
    assert glyphs == ["add"], "at a desk only Add keeps its glyph, a + before the word"


def test_a_menu_chevron_points_down_in_either_direction(browser, tmp_path: Path) -> None:
    """A chevron drawn from two logical borders and a turn: under RTL the borders swap
    sides, so the same turn pointed the language menu's chevron sideways. (The doors'
    menu, which had one too, went with Learn on 2026-10-08.)"""
    page_file = tmp_path / "home.html"
    page_file.write_text(carried(list_page(TOKEN, "texts")), encoding="utf-8")
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    open_page = context.new_page()
    open_page.goto(page_file.as_uri())
    open_page.wait_for_timeout(300)
    pointing = open_page.evaluate(
        """() => {
          const out = {};
          for (const dir of ['ltr', 'rtl']) {
            const host = document.createElement('div');
            host.dir = dir;
            host.innerHTML = '<span class="lang-menu">'
              + '<button class="lang-open">Hebrew</button></span>';
            document.body.append(host);
            for (const [name, sel, pseudo] of [['lang', '.lang-open', '::before']]) {
              const st = getComputedStyle(host.querySelector(sel), pseudo);
              const on = (side) => parseFloat(st['border' + side + 'Width']) > 0;
              // The corner the two borders make, as a vector, then turned by the transform.
              const x = (on('Right') ? 1 : 0) - (on('Left') ? 1 : 0);
              const y = (on('Bottom') ? 1 : 0) - (on('Top') ? 1 : 0);
              const m = new DOMMatrix(st.transform === 'none' ? undefined : st.transform);
              out[name + ':' + dir] = [m.a * x + m.c * y, m.b * x + m.d * y];
            }
          }
          return out;
        }"""
    )
    context.close()
    for key, (x, y) in pointing.items():
        assert abs(x) < 0.01 and y > 1, f"{key} points down, not {(x, y)}"


def test_a_long_title_does_not_push_the_conversation_rail_under_the_thread(browser) -> None:
    """A conversation is titled with its first line, and a first line can be long. The
    rail's column is 14rem; a grid item's minimum width is its content unless told
    otherwise, so a long title widened the rail out under the raised thread, where every
    title was cut off behind it (2026-09-06). Measured, because a cascade rule is
    invisible in the file."""
    import json

    html = chat_page(TOKEN)
    long_title = "Can you find for me something interesting to read at about a bet plus level"
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()

    def answer(route, request):
        if "/chat/list" in request.url:
            body = {
                "chats": [
                    {"id": "a", "title": long_title},
                    {"id": "b", "title": "שלום בוקר טוב אני רוצה משהו מעניין תקחו"},
                ],
                "usable": True,
                "talk": True,
                "hours": {"used": 0.14, "allowed": 8, "ends": "1 October"},
            }
        elif "/chat/a" in request.url:
            body = {"chat": {"id": "a", "mode": "talk"}, "seconds": 0, "turns": []}
        elif "/account/me" in request.url:
            body = {
                "signedIn": True,
                "email": "r@example.org",
                "counts": {},
                "learning": ["he"],
                "reads": ["en"],
            }
        else:
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        route.fulfill(
            status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False)
        )

    page.route("http://chat.test/**", answer)
    page.goto(f"http://chat.test/chat?k={TOKEN}")
    page.wait_for_selector(".chat-list button")
    page.wait_for_timeout(200)
    measured = page.evaluate(
        """() => {
          const rail = document.querySelector('.chat-side').getBoundingClientRect();
          const thread = document.querySelector('.chat-thread').getBoundingClientRect();
          const buttons = [...document.querySelectorAll('.chat-list button')]
            .map((b) => b.getBoundingClientRect().right);
          return {
            railRight: rail.right,
            threadLeft: thread.left,
            buttonsRight: Math.max(...buttons),
          };
        }"""
    )
    context.close()
    assert measured["railRight"] <= measured["threadLeft"] + 1, "the rail keeps to its column"
    assert measured["buttonsRight"] <= measured["threadLeft"] + 1, "and so does every title in it"


@pytest.mark.parametrize("width", [390, 1280])
def test_the_box_is_one_row_at_every_width(browser, width: int) -> None:
    """Since 2026-09-10 (targum-internal#235) the `+`, the field, Speak and Send share
    the field's row, on a phone as on a desk; the buttons used to sit on a row under it.
    Measured, because a grid template is a promise the stylesheet cannot prove — one
    control with a minimum width the column cannot give would wrap the row."""
    html = chat_page(TOKEN)
    context = browser.new_context(viewport={"width": width, "height": 800})
    page = context.new_page()

    def answer(route, request):
        if "/chat/list" in request.url:
            body = {"chats": [], "usable": True, "talk": True}
        elif "/account/me" in request.url:
            body = {
                "signedIn": True,
                "email": "r@example.org",
                "counts": {},
                "learning": ["he"],
                "reads": ["en"],
            }
        else:
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    page.route("http://chat.test/**", answer)
    page.goto(f"http://chat.test/chat?k={TOKEN}")
    page.wait_for_timeout(300)
    # A plain http origin has no microphone, so the page hides Speak; shown by hand here
    # so the row is measured with all four of its controls in it.
    page.evaluate("() => { document.getElementById('chat-mic').hidden = false; }")
    boxes = page.evaluate(
        """() => Object.fromEntries(['chat-bring', 'say', 'chat-mic', 'chat-send'].map((id) => {
          const node = document.getElementById(id);
          const r = node.getBoundingClientRect();
          return [id, { bottom: r.bottom, left: r.left, right: r.right, hidden: node.hidden }];
        }))"""
    )
    words = page.evaluate(
        """() => ['chat-mic', 'chat-send']
          .map((id) => document.getElementById(id).textContent.trim())"""
    )
    context.close()
    shown = {name: box for name, box in boxes.items() if not box["hidden"]}
    assert sorted(shown) == ["chat-bring", "chat-mic", "chat-send", "say"]
    # The buttons sit on the field's baseline, so it is the bottoms that agree: the field
    # itself may be two lines tall where its placeholder wraps.
    bottoms = {name: box["bottom"] for name, box in shown.items()}
    assert max(bottoms.values()) - min(bottoms.values()) < 4, f"one row at {width}px: {bottoms}"
    assert shown["chat-bring"]["right"] <= shown["say"]["left"] + 1
    assert shown["say"]["right"] <= shown["chat-mic"]["left"] + 1
    assert shown["chat-mic"]["right"] <= shown["chat-send"]["left"] + 1
    assert words == ["", ""], "glyphs, with the word as the label"


def test_on_a_phone_the_list_is_a_sheet_behind_a_pill_at_the_top(browser) -> None:
    """targum-internal#238. The list stood under the whole thread and the box on a phone,
    past everything. Now the side comes first as one row, the list is out of the flow,
    and the pill opens it as a sheet over the page; at a desk the pill is not drawn and
    the list stands in its column. Measured, because `display` under a media query is
    a promise the file cannot prove."""
    html = chat_page(TOKEN)

    def answer(route, request):
        if "/chat/list" in request.url:
            body = {
                "chats": [{"id": "a", "title": "Something to read", "seen": 1}],
                "usable": True,
                "talk": True,
            }
        elif "/chat/a" in request.url:
            body = {"chat": {"id": "a", "mode": "talk"}, "seconds": 0, "turns": []}
        elif "/account/me" in request.url:
            body = {"signedIn": False}
        else:
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    seen = {}
    for width in (390, 1280):
        context = browser.new_context(viewport={"width": width, "height": 800})
        page = context.new_page()
        page.route("http://chat.test/**", answer)
        page.goto(f"http://chat.test/chat?k={TOKEN}")
        page.wait_for_timeout(300)
        before = page.evaluate(
            """() => ({
              pill: getComputedStyle(document.getElementById('chat-open-list')).display,
              list: getComputedStyle(document.getElementById('chat-list')).display,
              sideTop: document.querySelector('.chat-side').getBoundingClientRect().top,
              threadTop: document.querySelector('.chat-thread').getBoundingClientRect().top,
            })"""
        )
        if width == 390:
            page.click("#chat-open-list")
            page.wait_for_timeout(100)
            opened = page.evaluate(
                """() => ({
                  list: getComputedStyle(document.getElementById('chat-list')).display,
                  position: getComputedStyle(document.getElementById('chat-list')).position,
                })"""
            )
            page.click(".chat-list button")
            page.wait_for_timeout(200)
            after = page.evaluate(
                """() => ({
                  list: getComputedStyle(document.getElementById('chat-list')).display,
                  hash: location.hash,
                })"""
            )
            seen["phone"] = (before, opened, after)
        else:
            seen["desk"] = before
        context.close()

    before, opened, after = seen["phone"]
    assert before["pill"] != "none" and before["list"] == "none", "a pill, no list in the flow"
    assert before["sideTop"] < before["threadTop"], "the side comes first"
    assert opened["list"] != "none" and opened["position"] == "fixed", "the sheet"
    assert after["list"] == "none" and after["hash"] == "#a", (
        "a row closes it and writes the address"
    )
    assert seen["desk"]["pill"] == "none" and seen["desk"]["list"] != "none", (
        "at a desk, the column"
    )


def test_the_box_stays_in_view_however_long_the_thread(browser) -> None:
    """targum-internal#247: the page is the viewport. Thirty turns, and the box is still
    on screen at a phone's height, with the thread scrolling inside itself; and a
    reader who asked for no motion gets none."""
    html = chat_page(TOKEN)
    turns = []
    for n in range(30):
        turns.append(
            {"n": 2 * n + 1, "role": "user", "said": f"line {n}", "stage": "done", "error": ""}
        )
        turns.append(
            {
                "n": 2 * n + 2,
                "role": "assistant",
                "said": "שָׁלוֹם.\n= Hello.",
                "stage": "done",
                "error": "",
            }
        )

    def answer(route, request):
        if "/chat/list" in request.url:
            body = {"chats": [{"id": "a", "title": "t", "seen": 1}], "usable": True, "talk": True}
        elif "/chat/a" in request.url:
            body = {"chat": {"id": "a", "mode": "talk"}, "seconds": 0, "turns": turns}
        elif "/account/me" in request.url:
            body = {"signedIn": False}
        else:
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        route.fulfill(
            status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False)
        )

    seen = {}
    for width, height in ((390, 700), (1280, 800)):
        context = browser.new_context(
            viewport={"width": width, "height": height}, reduced_motion="reduce"
        )
        page = context.new_page()
        page.route("http://chat.test/**", answer)
        page.goto(f"http://chat.test/chat?k={TOKEN}")
        page.wait_for_selector(".chat-turn")
        page.wait_for_timeout(300)
        seen[width] = page.evaluate(
            """() => {
              const send = document.getElementById('chat-send').getBoundingClientRect();
              const thread = document.getElementById('chat-thread');
              const bar = document.querySelector('.site-nav').getBoundingClientRect();
              return {
                sendBottom: send.bottom,
                room: thread.clientHeight,
                barTop: getComputedStyle(document.querySelector('.site-nav')).position === 'fixed'
                  ? bar.top : innerHeight,
                turns: document.querySelectorAll('.chat-turn').length,
                scrolls: thread.scrollHeight > thread.clientHeight,
                labels: [...document.querySelectorAll('.chat-who')].length,
                motion: getComputedStyle(document.querySelector('.chat-turn')).animationName,
              };
            }"""
        )
        context.close()
    for width, height in ((390, 700), (1280, 800)):
        got = seen[width]
        assert got["turns"] == 60
        assert got["sendBottom"] <= height + 1, f"Send in view at {width}px: {got}"
        # QA 2026-10-11: the site's foot stood inside the one screen and left the thread
        # 32px on a phone; and the box must stand above the phone's bar of places.
        assert got["room"] >= 0.3 * height, f"the thread has the screen at {width}px: {got}"
        assert got["sendBottom"] <= got["barTop"] + 1, f"Send above the bar at {width}px: {got}"
        assert got["scrolls"], "the thread scrolls inside itself"
        assert got["labels"] == 0, "no word over a turn"
        assert got["motion"] == "none", "asked for no motion, given none"


def test_two_pictures_chosen_on_the_front_door_become_one_card(browser, tmp_path: Path) -> None:
    """The whole of what a reader does with a phone's worth of pages, on the client's
    side: two files chosen together in the drawer sit in the box as chips, Send takes them up
    one after another, `/prepare` is asked once with both, `/build` is pressed by Send
    itself, and the reader opens when the build is done. The server is answered here —
    what is under test is that a real file input with `multiple` reaches the box's
    script as a set, and that the page ends up in the reader."""
    fixture = Path(__file__).parent / "fixtures" / "pages" / "screenshot.png"
    prepared: list[dict] = []
    built: list[dict] = []
    begun = 0
    quote = {
        "id": "j1",
        "title": "נָסַעְתִּי לַנֶּגֶב",
        "language": "he",
        "segments": 6,
        "total": 6,
        "chapters": 1,
        "pages": 2,
        "doubtful": 1,
        "excerpt": ["נָסַעְתִּי לַנֶּגֶב בַּשָּׁבוּעַ שֶׁעָבַר", "בבוקר יצאנו לטיול"],
        "estimate": 0.02,
        "stage": "ready",
        "blocked": "",
        "error": "",
        "audio": False,
    }

    def answer(route, request):
        nonlocal begun
        # The path under the host, without the key: "chat/list", "upload/u1/end".
        path = urlparse(request.url).path.strip("/")
        if path in ("", "learn", "learn.html"):
            route.fulfill(status=200, content_type="text/html", body=list_page(TOKEN, "texts"))
        elif path == "chat":
            embed = "embed=1" in request.url
            route.fulfill(status=200, content_type="text/html", body=chat_page(TOKEN, embed=embed))
        elif path == "chat/list":
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"chats": [], "usable": True, "talk": True}),
            )
        elif path == "upload/begin":
            begun += 1
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"upload": f"u{begun}", "chunk": 1_000_000}),
            )
        elif path.startswith("upload/") and path.endswith("/end"):
            which = path.split("/")[1]
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"upload": which, "picture": True}),
            )
        elif path.startswith("upload/"):
            route.fulfill(status=200, content_type="application/json", body='{"got": 0}')
        elif path == "prepare":
            prepared.append(request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(quote))
        elif path == "job/j1":
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(dict(quote, stage="done", reader="negev-he/reader/index.html")),
            )
        elif path.startswith("reader/"):
            route.fulfill(status=200, content_type="text/html", body="<html>the reader</html>")
        elif path == "build":
            built.append(request.post_data_json)
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(dict(quote, stage="working")),
            )
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.add_init_script("sessionStorage.setItem('targum:arrival-over', '1');")
    open_page.route("http://learn.test/**", answer)
    open_page.goto("http://learn.test/")
    # The box is in the conversation page framed in the drawer (2026-09-11); the text it
    # opens must open in the page that holds the drawer.
    open_page.click("#talk-open")
    talk = open_page.frame_locator("#talk-frame")
    talk.locator("#chat-send").wait_for()
    open_page.wait_for_timeout(300)
    talk.locator("#chat-file").set_input_files([str(fixture), str(fixture)])
    chips = talk.locator(".chat-chip").count()
    assert talk.locator(".quote-card").count() == 0, "held, not yet brought"
    talk.locator("#chat-send").click()
    # The text opens the reader itself (2026-10-08): Learn's sheet, which held it beside
    # the conversation, went with Learn.
    open_page.wait_for_url("**/reader/negev-he/reader/index.html*", timeout=5000)
    landed = open_page.url
    context.close()

    assert chips == 2, "one chip a file"
    assert prepared and prepared[0]["uploads"] == ["u1", "u2"], prepared
    assert built == [{"id": "j1"}], "Send was the press"
    assert "/reader/negev-he/reader/index.html" in landed, landed


def test_a_card_follows_its_build_to_open_it_without_a_refresh(browser) -> None:
    """David, 2026-10-10: a news quote pressed said "We're getting it ready" and nothing
    more, for a long time, and the finished text showed only after a refresh. The card
    now draws the stage over the building meter while `/job/<id>` says it is working,
    and turns into Open it when it is done. Its facts are in the desk's face: the "73
    sentences" were in a monospace that read as a terminal."""
    html = chat_page(TOKEN)
    job = {
        "id": "j1",
        "title": "מאמר על הים",
        "language": "he",
        "segments": 73,
        "total": 73,
        "done": 20,
        "chapters": 1,
        "stage": "working",
        "message": "Finding each word's dictionary form…",
        "said": "20 of 73 sentences are translated.",
        "blocked": "",
        "error": "",
        "source": "https://www.ynet.co.il/news/article/abc",
    }
    asked = {"job": 0}

    def answer(route, request):
        path = urlparse(request.url).path.strip("/")
        if path == "chat/list":
            body: dict = {"chats": [{"id": "a", "title": "news"}], "usable": True, "talk": True}
        elif path == "chat/a":
            body = {
                "chat": {"id": "a"},
                "turns": [
                    {"n": 1, "role": "user", "said": "news please", "stage": "done"},
                    {
                        "n": 2,
                        "role": "assistant",
                        "said": "Here.",
                        "stage": "done",
                        "quotes": [job],
                    },
                ],
            }
        elif path == "job/j1":
            asked["job"] += 1
            body = (
                job
                if asked["job"] < 2
                else dict(
                    job, stage="done", reader="sea-he/reader/index.html", said="It's ready to read."
                )
            )
        elif path in ("chat", "chat.html"):
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        else:
            body = {}
        route.fulfill(
            status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False)
        )

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    page.route("http://chat.test/**", answer)
    page.goto(f"http://chat.test/chat?k={TOKEN}#a")
    page.wait_for_selector(".quote-card .quote-meter")
    working = page.evaluate(
        """() => {
          const card = document.querySelector('.quote-card');
          const fill = card.querySelector('.quote-meter > span').getBoundingClientRect();
          const rail = card.querySelector('.quote-meter').getBoundingClientRect();
          return {
            stage: card.querySelector('.quote-stage').textContent,
            said: card.querySelector('.quote-said').textContent,
            share: fill.width / rail.width,
            face: getComputedStyle(card.querySelector('.quote-meta')).fontFamily,
          };
        }"""
    )
    page.wait_for_selector(".quote-card .quote-open", timeout=6000)
    done = page.evaluate(
        """() => {
          const card = document.querySelector('.quote-card');
          const open = card.querySelector('.quote-open');
          return {
            text: open.textContent,
            href: open.getAttribute('href'),
            meter: !!card.querySelector('.quote-meter'),
            note: card.querySelector('.quote-note').textContent,
          };
        }"""
    )
    url = page.url
    context.close()

    assert working["stage"] == "We're reading the words…"
    assert working["said"] == "20 of 73 sentences are translated."
    assert 0.2 < working["share"] < 0.35, working
    assert "monospace" not in working["face"], working["face"]
    assert done["text"] == "Open it" and "/reader/sea-he/reader/index.html" in done["href"]
    assert done["meter"] is False and done["note"] == "It's ready to read."
    assert "/chat" in url, "the card offers the reader; it does not take them there"


@pytest.mark.parametrize(("language", "width"), [("en", 320), ("en", 375), ("ru", 320)])
def test_see_all_fits_a_phone_and_its_menus_come_up_as_sheets(
    browser, language: str, width: int
) -> None:
    """QA 2026-10-11: on a phone See all's Kind, Level and Language were one row that
    could not wrap — 386px wide at 320 in English, 436px in Russian — so the page went
    sideways and the bar of places with it. Wrapped, the menu on the second line opened
    past the window's edge; on a phone it is a sheet from the foot, as every panel is."""
    html = library_page(TOKEN, language=language)

    def answer(route, request):
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        body: dict[str, object] = {}
        if "/readers" in request.url:
            body = {"readers": [], "shared": [], "trash": [], "covers": False, "catalogue": {}}
        elif "/jobs" in request.url:
            body = {"jobs": []}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(
        viewport={"width": width, "height": 700}, is_mobile=True, has_touch=True
    )
    page = context.new_page()
    page.route("http://library.test/**", answer)
    page.goto(f"http://library.test/library?k={TOKEN}#see/kind/article")
    page.wait_for_selector(".see-menu-press")
    page.wait_for_timeout(300)
    sideways = page.evaluate(
        "() => document.documentElement.scrollWidth > document.documentElement.clientWidth"
    )
    page.locator(".see-menu-press").last.tap()
    page.wait_for_timeout(200)
    menu = page.evaluate(
        """() => {
          const list = [...document.querySelectorAll('.see-menu-list')]
            .find((l) => !l.hidden && l.getBoundingClientRect().width);
          if (!list) return null;
          const box = list.getBoundingClientRect();
          return {left: box.left, right: box.right, bottom: box.bottom};
        }"""
    )
    context.close()
    assert not sideways, f"See all scrolls sideways at {width}px in {language}"
    assert menu, "the menu opens"
    assert menu["left"] >= 0 and menu["right"] <= width + 1, menu
    assert abs(menu["bottom"] - 700) <= 1, f"a sheet from the foot: {menu}"


@pytest.mark.parametrize("width", [390, 1280])
def test_the_beit_midrash_opens_on_its_doors_and_two_presses_reach_ruth(
    browser, width: int
) -> None:
    """targum-internal#340, in a browser because both of its bugs were only visible in one.

    The first build hid the subject chips, the sorts and the Cards/List switch with the
    `hidden` attribute, and each of them is `display: flex`, which beats it — so the doors
    stood under three rows of controls with no list to act on. And a first visit opens
    All texts on the Scenes, which carried into the tree left every door empty.
    """
    html = library_page(TOKEN)

    def answer(route, request):
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        body: dict[str, object] = {}
        if "/readers" in request.url:
            body = {"readers": [], "shared": [], "trash": [], "covers": False, "catalogue": {}}
        elif "/jobs" in request.url:
            body = {"jobs": []}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(viewport={"width": width, "height": 844})
    page = context.new_page()
    page.route("http://library.test/**", answer)
    page.goto(f"http://library.test/library?k={TOKEN}#bm")
    page.wait_for_selector(".door-card")
    page.wait_for_timeout(300)
    at_doors = page.evaluate(
        """() => {
          const shown = (id) => {
            const el = document.getElementById(id);
            return !!el && getComputedStyle(el).display !== 'none';
          };
          const tops = [...document.querySelectorAll('.door-card')]
            .map((d) => Math.round(d.getBoundingClientRect().top));
          return {
            doors: [...document.querySelectorAll('.door-card')].map((d) => d.dataset.door),
            controls: ['see-menus', 'lib-doors', 'picked', 'crumbs', 'shelves'].filter(shown),
            texts: document.querySelectorAll('#catalogue > li').length,
            sameRow: tops.length > 1 && tops[0] === tops[1],
            back: shown('see-back'),
            sideways: document.documentElement.scrollWidth > window.innerWidth,
          };
        }"""
    )
    page.locator('.door-card[data-door="tanakh"]').click()
    page.wait_for_selector("#catalogue > li")
    inside = page.evaluate(
        """() => ({
          hash: location.hash,
          crumbs: document.getElementById('crumbs').innerText,
          titles: [...document.querySelectorAll('#catalogue .row-name')].map((t) => t.textContent),
          sorts: getComputedStyle(document.getElementById('rows-head')).display !== 'none',
          map: (document.querySelector('#crumbs a.crumb-map') || {}).href || '',
          sideways: document.documentElement.scrollWidth > window.innerWidth,
        })"""
    )
    page.locator("#crumbs button").click()
    page.wait_for_selector(".door-card")
    back = page.evaluate("() => location.hash")
    context.close()

    assert at_doors["back"] and at_doors["doors"] == ["tanakh", "targum"]
    assert at_doors["controls"] == [], f"nothing that narrows a list there is not: {at_doors}"
    assert at_doors["texts"] == 0 and at_doors["sameRow"] and not at_doors["sideways"], at_doors
    assert inside["hash"] == "#bm/tanakh" and "Tanakh" in inside["crumbs"], inside
    assert "רות" in inside["titles"], "the door, then Tanakh, and Ruth is on the page"
    assert inside["sorts"], "and inside a door the list has its heads"
    assert "/tanakh-map" in inside["map"], "the Tanakh door leads on to its map (#144)"
    assert not inside["sideways"], inside
    assert back == "#bm"


@pytest.mark.parametrize("width", [390, 1440])
def test_the_pill_opens_the_conversation_as_a_drawer_on_any_page(browser, width: int) -> None:
    """2026-09-11: "'talk to targum' can be in the sticky CTA on every page that opens
    up for you". On the Library: the pill is on screen, nothing is loaded until it is
    pressed, the drawer then stands on screen with the conversation in it, Escape closes
    it, and at a desk it is open again on the next page since the conversation is not
    over; on a phone the next page has it closed (QA 2026-10-11, D7). A text
    the conversation offers on a page without a sheet opens the reader itself. On a
    phone the door is the bar's icon beside the bell, and it stays in the bar while the
    sheet is open (design.md §12, "On a phone the AI Assistant is in the bar",
    2026-11-04)."""
    html = library_page(TOKEN)
    door = "#talk-head" if width < 641 else "#talk-open"

    def answer(route, request):
        u = request.url
        if "/chat/list" in u:
            body = {
                "chats": [],
                "usable": True,
                "talk": True,
                "chips": [{"id": "read", "line": "Find me something"}],
            }
        elif "/readers" in u:
            body = {"readers": [], "shared": [], "trash": [], "covers": False}
        elif "/account/me" in u or "/account/follows" in u:
            body = {"signedIn": False}
        elif "/series" in u:
            body = {"series": []}
        elif "/words/common" in u:
            body = {"words": [], "offset": 0, "next": None}
        elif "/reader/" in u:
            route.fulfill(
                status=200, content_type="text/html", body="<html><body>the reader</body></html>"
            )
            return
        elif "embed=1" in u:
            route.fulfill(status=200, content_type="text/html", body=chat_page(TOKEN, embed=True))
            return
        elif "/library" in u:
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        else:
            body = {}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(viewport={"width": width, "height": 800})
    page = context.new_page()
    page.route("http://learn.test/**", answer)
    page.goto(f"http://learn.test/library?k={TOKEN}")
    page.wait_for_selector(door)
    measure = """(door) => {
      const pill = document.querySelector(door).getBoundingClientRect();
      const drawer = document.getElementById('talk-drawer');
      const box = drawer.getBoundingClientRect();
      return {
        pill: { left: pill.left, right: pill.right, top: pill.top, bottom: pill.bottom },
        pillShown: getComputedStyle(document.querySelector(door)).display !== 'none',
        iconShown: getComputedStyle(document.getElementById('talk-head')).display !== 'none',
        floating: getComputedStyle(document.getElementById('talk-open')).display !== 'none',
        open: !drawer.hidden,
        drawer: { left: box.left, right: box.right, top: box.top, bottom: box.bottom },
        loaded: !!document.getElementById('talk-frame').getAttribute('src'),
        remembered: localStorage.getItem('targum:talk'),
        dimmed: getComputedStyle(document.getElementById('talk-scrim')).display !== 'none',
        title: getComputedStyle(drawer.querySelector('.talk-drawer-title')).fontFamily,
        head: document.querySelector('.site-head').getBoundingClientRect().bottom,
      };
    }"""
    before = page.evaluate(measure, door)
    page.click(door)
    page.frame_locator("#talk-frame").locator(".chat-ask").first.wait_for()
    # Past the drawer's own settling, which is the one motion it has.
    page.wait_for_timeout(300)
    opened = page.evaluate(measure, door)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    closed = page.evaluate(measure, door)
    page.click(door)
    page.goto(f"http://learn.test/library?k={TOKEN}")
    page.wait_for_selector(door, state="attached")
    page.wait_for_timeout(200)
    again = page.evaluate(measure, door)
    if width < 1024:
        # On a phone the next page does not bring it back (QA 2026-10-11, D7), so the
        # pill is pressed again, and the conversation is there behind it.
        page.click(door)
    # A text offered where there is no sheet: the reader itself.
    page.frame_locator("#talk-frame").locator(".chat-ask").first.wait_for()
    frame = [f for f in page.frames if "embed=1" in f.url][0]
    frame.evaluate(
        "() => window.parent.postMessage("
        "{type: 'targum:open', reader: 'negev-he/reader/index.html'}, location.origin)"
    )
    page.wait_for_url("**/reader/negev-he/**", timeout=5000)
    context.close()
    assert before["pillShown"] and not before["open"] and not before["loaded"], before
    assert 0 <= before["pill"]["left"] and before["pill"]["right"] <= width, "the pill on screen"
    assert 0 <= before["pill"]["top"] and before["pill"]["bottom"] <= 800
    # A desk keeps its pill and draws no icon; a phone has no pill floating over the page.
    assert before["iconShown"] == (width < 641) and before["floating"] == (width >= 641), before
    assert opened["open"] and opened["loaded"], opened
    # The pill is put away while its drawer is open; the bar's icon stays in the bar.
    assert opened["pillShown"] == (door == "#talk-head"), opened
    assert 0 <= opened["drawer"]["left"] and opened["drawer"]["right"] <= width + 1, opened
    assert 0 <= opened["drawer"]["top"] and opened["drawer"]["bottom"] <= 800 + 1, opened
    assert not closed["open"] and closed["pillShown"] and closed["remembered"] is None
    if width < 1024:
        # QA 2026-10-11, decision D7: on a phone the drawer is a sheet over the whole
        # page, so leaving the page closes it and the next page forgets it was open.
        assert not again["open"] and again["remembered"] is None, again
        assert again["pillShown"] and not again["dimmed"], again
    else:
        assert again["open"] and again["remembered"] == "open", "open again on the next page"
        # Audit 2, 2026-10-09: open on the next page because it was left open, not
        # because it was pressed there — so beside the page, undimmed, under its bar.
        assert not again["dimmed"], "a drawer brought back does not dim the page"
        assert abs(again["drawer"]["right"] - width) <= 1, again
        assert again["drawer"]["top"] >= again["head"] - 1 > 0, again
    # design.md §12, "Talk is a sheet over a dimmed page" (2026-10-09; boards ChatDesk
    # and ChatPhone): the page dims under it at every width, the title is in the serif,
    # and at a desk it stands 460px from the end edge, top to foot.
    assert opened["dimmed"] and not before["dimmed"] and not closed["dimmed"], opened
    assert "Iowan" in opened["title"], opened["title"]
    if width >= 1024:
        box = opened["drawer"]
        assert abs(box["right"] - width) <= 1 and box["top"] <= 1, box
        assert abs((box["right"] - box["left"]) - 460) <= 1, box


@pytest.mark.parametrize("width", [320, 390, 1440])
def test_the_pages_in_front_of_the_door_stand_on_the_desk(browser, tmp_path: Path, width) -> None:
    """Sign-in, the holding page, its 404 and What's built were paper with serif headings
    while everything behind the door is the desk (targum-internal#276). Each is on the
    ground in the chrome's face now; none scrolls sideways; and a footer item is never
    broken across two lines — "AGPL-3.0" stood on a line of its own on sign-in."""
    pages = {
        "signin": signin_page(),
        "holding": holding_page(),
        "missing": not_found_page(),
        "about": about_page(),
    }
    context = browser.new_context(viewport={"width": width, "height": 800})
    seen = {}
    for name, html in pages.items():
        page_file = tmp_path / f"{name}.html"
        page_file.write_text(carried(html), encoding="utf-8")
        open_page = context.new_page()
        open_page.goto(page_file.as_uri())
        open_page.wait_for_timeout(100)
        seen[name] = open_page.evaluate(
            """() => {
              const body = getComputedStyle(document.body);
              const ground = getComputedStyle(document.documentElement)
                .getPropertyValue('--ground').trim();
              const probe = document.createElement('i');
              probe.style.color = ground;
              document.body.append(probe);
              const groundRgb = getComputedStyle(probe).color;
              return {
                ground: body.backgroundColor === groundRgb,
                face: body.fontFamily.includes('Source Sans 3'),
                sideways: document.documentElement.scrollWidth > window.innerWidth + 1,
                split: [...document.querySelectorAll('.foot > *')]
                  .filter((el) => el.getClientRects().length > 1).map((el) => el.textContent),
              };
            }"""
        )
        open_page.close()
    context.close()
    for name, got in seen.items():
        assert got == {"ground": True, "face": True, "sideways": False, "split": []}, (
            f"{name} at {width}px: {got}"
        )


def test_the_drawer_takes_the_keyboard_in_and_gives_it_back(browser) -> None:
    """QA 2026-10-11: pressed open from the keyboard the drawer left focus on the page's
    body; Escape typed in its box did nothing, because a key pressed in a frame never
    reaches the page around it; and a close left focus on the body again. Now the box
    takes focus, Escape from inside closes the drawer, and the pill has focus after."""
    html = library_page(TOKEN)

    def answer(route, request):
        u = request.url
        if "/chat/list" in u:
            body: dict[str, object] = {"chats": [], "usable": True, "talk": True}
        elif "/readers" in u:
            body = {"readers": [], "shared": [], "trash": [], "covers": False}
        elif "/account/me" in u or "/account/follows" in u:
            body = {"signedIn": False}
        elif "/words/common" in u:
            body = {"words": [], "offset": 0, "next": None}
        elif "embed=1" in u:
            route.fulfill(status=200, content_type="text/html", body=chat_page(TOKEN, embed=True))
            return
        elif "/library" in u:
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        else:
            body = {}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(viewport={"width": 1366, "height": 800})
    page = context.new_page()
    page.route("http://learn.test/**", answer)
    page.goto(f"http://learn.test/library?k={TOKEN}")
    page.wait_for_selector("#talk-open")
    page.focus("#talk-open")
    page.keyboard.press("Enter")
    box = page.frame_locator("#talk-frame").locator("#say")
    box.wait_for()
    page.wait_for_function(
        "() => document.activeElement && document.activeElement.id === 'talk-frame'"
    )
    page.wait_for_timeout(300)
    assert box.evaluate("(e) => e === document.activeElement"), "the box has the keyboard"
    page.keyboard.type("שלום")
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    got = page.evaluate(
        """() => ({
          open: !document.getElementById('talk-drawer').hidden,
          focus: document.activeElement && document.activeElement.id,
          role: document.getElementById('talk-drawer').getAttribute('role'),
        })"""
    )
    context.close()
    assert not got["open"], "Escape typed in the box closes the drawer"
    assert got["focus"] == "talk-open", got
    assert got["role"] == "dialog"


def test_find_and_the_account_give_the_keyboard_back_on_escape(browser) -> None:
    """QA 2026-10-11: Escape closed the search palette and the account panel and left
    focus on the page's body, so a keyboard user started again from the top of the page.
    The bell and the language menu already gave it back; now all of them do."""
    html = library_page(TOKEN)

    def answer(route, request):
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        body: dict[str, object] = {}
        if "/account/me" in request.url:
            body = {"signedIn": True, "email": "d@x.test", "initials": "DJ", "language": "he"}
        elif "/readers" in request.url:
            body = {"readers": [], "shared": [], "trash": [], "covers": False, "catalogue": {}}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(viewport={"width": 1366, "height": 800})
    page = context.new_page()
    page.route("http://library.test/**", answer)
    page.goto(f"http://library.test/library?k={TOKEN}")
    page.wait_for_selector("#palette-open")
    page.wait_for_timeout(300)
    back = {}
    for opener in ("#palette-open", "#account-open"):
        page.focus(opener)
        page.keyboard.press("Enter")
        page.wait_for_timeout(200)
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        back[opener] = page.evaluate("() => document.activeElement.id")
    context.close()
    assert back == {"#palette-open": "palette-open", "#account-open": "account-open"}, back


def test_the_drawer_speaks_the_language_of_the_page_holding_it(browser) -> None:
    """The drawer's frame loads once and stays up, and home switches language in place.
    The conversation read the language for itself as it loaded, so it was one switch
    behind the page: Italian under a Hebrew header, "Write in Hebrew" under an Italian
    one (2026-09-14). It follows the page now, as it opens and after."""
    html = list_page(TOKEN, "texts")
    asked: list[str] = []

    def answer(route, request):
        u = request.url
        if "embed=1" in u:
            route.fulfill(status=200, content_type="text/html", body=chat_page(TOKEN, embed=True))
            return
        if "/chat/list" in u:
            asked.append(u.split("language=")[1].split("&")[0] if "language=" in u else "")
            body: dict = {"chats": [], "usable": True, "talk": True, "chips": []}
        elif "/readers" in u:
            body = {"readers": [], "shared": [], "trash": []}
        elif "/account/me" in u:
            body = {"signedIn": False}
        elif "/words/common" in u:
            body = {"words": [], "offset": 0, "next": None, "into": "en"}
        elif u.split("?")[0].endswith("/learn"):
            route.fulfill(status=200, content_type="text/html", body=html)
            return
        else:
            body = {}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    page.add_init_script(
        "localStorage.setItem('targum:learning', JSON.stringify(['he', 'it']));"
        "localStorage.setItem('targum:language', 'he');"
        "sessionStorage.setItem('targum:arrival-over', '1');"
    )
    page.route("http://learn.test/**", answer)
    page.goto(f"http://learn.test/learn?k={TOKEN}")
    page.wait_for_timeout(300)
    # On a phone the door is the bar's icon (2026-11-04).
    page.click("#talk-head")
    talk = page.frame_locator("#talk-frame")
    field = talk.locator("#say")
    field.wait_for()
    page.wait_for_timeout(300)
    hebrew = field.get_attribute("placeholder")
    # The page changes language in place, the way Learn's menu does.
    page.evaluate("() => window.TargumLang.remember('it')")
    page.wait_for_timeout(400)
    italian = field.get_attribute("placeholder")
    context.close()
    assert hebrew == "Hebrew or English", hebrew
    assert italian == "Italian or English", italian
    # Learn asks for its own chips without a language; the drawer asks in the page's.
    assert [code for code in asked if code] == ["he", "it"], asked


#: What `/describe` says about a link, in the shape `chat.tools._describe` returns.
FOUND = {
    "kind": "video",
    "title": "מה קרה היום",
    "seconds": 754,
    "hebrew_subtitles": False,
    "advice": ["No written Hebrew subtitles: the recording would be transcribed."],
    "licence": "standard YouTube licence",
    "known_share": 0.7,
}


def test_a_pasted_link_says_what_was_found_before_it_says_the_price(
    browser, tmp_path: Path
) -> None:
    """targum-internal#250. The box showed a price and a title and nothing about what
    was being bought. `describe_source` has read this for the model since #126; the page
    asks it now, and says it while `/prepare` is still fetching."""
    html = add_page(TOKEN)
    order: list[str] = []
    let_price_through: list[object] = []

    def answer(route, request):
        if "/describe" in request.url:
            order.append("describe")
            route.fulfill(status=200, content_type="application/json", body=json.dumps(FOUND))
        elif "/prepare" in request.url:
            order.append("prepare")
            let_price_through.append(request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(PRICED))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.fill("#given", "https://www.youtube.com/watch?v=abc")
    open_page.click("#go")
    open_page.wait_for_selector(".found", timeout=4000)
    found_text = open_page.inner_text(".found")
    open_page.wait_for_timeout(400)
    still_there = open_page.is_visible(".found")
    context.close()

    assert order[:2] == ["describe", "prepare"], "what it is, before what it costs"
    assert "What we found" in found_text
    assert "12:34" in found_text, "the length, as a clock"
    assert "standard YouTube licence" in found_text
    assert "No written Hebrew subtitles" not in found_text, (
        "the advice is written for the model: English, Hebrew-only, and it says the cost "
        "the card says again (2026-10-01)"
    )
    assert "You know 70% of the words" in found_text, "how much of it the reader already has"
    assert still_there, "the price is drawn under what was found, not over it"
    assert let_price_through, "the price still follows"


def test_what_was_found_still_says_the_price_is_coming(browser, tmp_path: Path) -> None:
    """`/prepare` can take minutes on a video. What was found used to replace the
    waiting line, so the reader saw a finished-looking card with nothing to press and
    nothing saying more was on its way."""
    html = add_page(TOKEN)

    def answer(route, request):
        if "/describe" in request.url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(FOUND))
        elif "/prepare" in request.url:
            return  # held open: the price has not arrived yet
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.fill("#given", "https://www.youtube.com/watch?v=abc")
    open_page.click("#go")
    open_page.wait_for_selector(".found", timeout=4000)
    status = open_page.inner_text("#status")
    context.close()

    assert "What we found" in status
    assert "We're reading it" in status, "the waiting line stays under what was found"
    assert status.index("What we found") < status.index("We're reading it")


def test_progress_without_a_total_says_no_percentage(browser, tmp_path: Path) -> None:
    """A stage can count what it has done before it knows the total, and done over a
    total of nothing was drawn as "Infinity%"."""
    html = add_page(TOKEN)

    def answer(route, request):
        if "/describe" in request.url:
            route.fulfill(status=500, content_type="application/json", body="{}")
        elif "/prepare" in request.url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(PRICED))
        elif "/job/" in request.url:
            body = {"stage": "working", "done": 3, "total": 0, "message": ""}
            route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.fill("#given", "https://www.youtube.com/watch?v=abc")
    open_page.click("#go")
    open_page.click("#status button.filled", timeout=4000)
    open_page.wait_for_selector("#status .wait-meter", timeout=4000)
    open_page.wait_for_timeout(1200)  # past the first poll
    status = open_page.inner_text("#status")
    context.close()

    assert "Infinity" not in status and "NaN" not in status, status
    assert "We're getting it ready" in status


def test_open_says_a_lost_build_and_is_pressed_once(browser, tmp_path: Path) -> None:
    """The card's title is a line of its own in its own direction (board UploadDesk,
    2026-10-09), so a Hebrew title never takes its facts into its run. And Confirm: one
    press while `/build` is answering, and the server's own sentence when the build was
    lost to a restart — it used to poll a job that no longer existed."""
    html = add_page(TOKEN)
    built: list[object] = []
    priced = dict(PRICED, title="זו מדינת אויב?")

    def answer(route, request):
        if "/describe" in request.url:
            route.fulfill(status=500, content_type="application/json", body="{}")
        elif "/prepare" in request.url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(priced))
        elif "/build" in request.url:
            built.append(request.post_data_json)
            lost = {"error": "We lost that build when we restarted."}
            route.fulfill(status=404, content_type="application/json", body=json.dumps(lost))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.fill("#given", "https://www.youtube.com/watch?v=abc")
    open_page.click("#go")
    open_page.wait_for_selector("#status button.filled", timeout=4000)
    isolated = open_page.evaluate(
        "() => { const t = document.querySelector('#status .quote-title');"
        " return !!t && t.getAttribute('dir') === 'auto' && !t.querySelector('.clock'); }"
    )
    open_page.evaluate(
        "() => { const b = document.querySelector('#status button.filled'); b.click(); b.click(); }"
    )
    open_page.wait_for_function(
        "() => document.getElementById('status').textContent.includes('lost that build')",
        timeout=4000,
    )
    context.close()

    assert isolated, "the title on a line of its own, in its own direction"
    assert len(built) == 1, "two presses, one build"


def test_the_card_says_each_thing_once(browser, tmp_path: Path) -> None:
    """2026-10-01. The length was said by what was found and again beside the title; the
    line under the box promised the card while the card was up; and a text priced after
    a link was shown under the link's facts."""
    html = add_page(TOKEN)
    heard = dict(PRICED, title="זו מדינת אויב?", audio=True, seconds=754, parts=1)

    def answer(route, request):
        if "/describe" in request.url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(FOUND))
        elif "/prepare" in request.url:
            body = heard if request.post_data_json.get("source") else PRICED
            route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.fill("#given", "https://www.youtube.com/watch?v=abc")
    assert open_page.is_visible("#understood"), "the box says what it was given"
    open_page.click("#go")
    open_page.wait_for_selector("#status button.filled", timeout=4000)
    status = open_page.inner_text("#status")
    note_while_card = open_page.is_visible("#understood")

    open_page.fill("#given", "בארץ־ישראל קם העם היהודי, בה עוצבה דמותו הרוחנית.")
    note_after_edit = open_page.is_visible("#understood")
    open_page.click("#go")
    open_page.wait_for_function(
        "() => document.querySelector('#status button.filled') && "
        "!document.getElementById('status').textContent.includes('זו מדינת')",
        timeout=4000,
    )
    stale = open_page.is_visible("#status .found")
    context.close()

    assert status.count("12:34") == 1, status
    assert not note_while_card, "the card is up, so its promise is put away"
    assert note_after_edit, "and back when the box holds something else"
    assert not stale, "a text is not priced under the last link's facts"


def test_a_link_nothing_can_be_found_about_is_still_priced(browser, tmp_path: Path) -> None:
    """The reading never decides anything. A `/describe` that refuses, or falls over, is
    passed over in silence and the price follows exactly as it did before."""
    html = add_page(TOKEN)
    priced: list[object] = []

    def answer(route, request):
        if "/describe" in request.url:
            route.fulfill(status=500, content_type="application/json", body="{}")
        elif "/prepare" in request.url:
            priced.append(request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(PRICED))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.fill("#given", "https://www.youtube.com/watch?v=abc")
    open_page.click("#go")
    open_page.wait_for_timeout(600)
    drawn = open_page.is_visible(".found")
    context.close()

    assert priced, "a link that could not be described was not priced either"
    assert not drawn, "nothing was found, so nothing is said about it"


def test_the_library_answers_while_the_box_is_typed_in(browser, tmp_path: Path) -> None:
    """targum-internal#251. `instead()` says a text is already here, but only after
    Continue and only once `/prepare` has answered — so a reader was told after being
    quoted a price for a second copy. This is asked while they type, and asks nothing
    of `/prepare`."""
    html = add_page(TOKEN)
    asked: list[str] = []

    def answer(route, request):
        if "/already" in request.url:
            asked.append("already")
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(
                    {"id": "genesis", "title": "בראשית", "english": "Genesis", "translations": 1}
                ),
            )
        elif "/prepare" in request.url:
            asked.append("prepare")
            route.fulfill(status=200, content_type="application/json", body=json.dumps(PRICED))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.fill("#given", "בראשית")
    open_page.wait_for_selector(".already", timeout=4000)
    said = open_page.inner_text("#already")
    context.close()

    assert "prepare" not in asked, "nothing was priced"
    assert "בראשית" in said and "already in the library" in said
    assert "a translation a person published" in said
    assert "Bring my own copy" in said, "and the way past it"


def test_a_box_the_library_does_not_know_says_nothing(browser, tmp_path: Path) -> None:
    """Empty is the ordinary state of this: most of what a reader pastes is not in the
    catalogue, and a card that appeared for everything would be noise under the box."""
    html = add_page(TOKEN)

    def answer(route, request):
        if "/already" in request.url:
            route.fulfill(status=200, content_type="application/json", body="{}")
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.fill("#given", "https://example.com/an-article")
    open_page.wait_for_timeout(700)
    drawn = open_page.is_visible("#already")
    context.close()

    assert not drawn


def test_the_upload_page_is_the_boards_box_and_card(browser, tmp_path: Path) -> None:
    """Boards UploadDesk and UploadPhone (design.md §12, "Upload is the board's",
    2026-10-09): a field for a link, a dashed place to drop that is itself the press for
    choosing, the language beside Upload, What works, and the priced card at the right
    with Confirm and Cancel. Record is drawn beside Choose a file and the field invites
    what the reader wants in their own words (both back on 2026-10-10); Ask targum is
    not drawn."""
    html = add_page(TOKEN)

    def answer(route, request):
        if "/prepare" in request.url:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(PRICED))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1440, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    drawn = open_page.evaluate(
        """() => ({
          record: !!document.getElementById('record'),
          recordClass: (document.getElementById('record') || {}).className || '',
          placeholder: document.getElementById('given').placeholder,
          ask: !!document.getElementById('ask-targum'),
          works: document.querySelectorAll('.works-list li').length,
          go: document.getElementById('go').textContent.trim(),
          label: document.querySelector('.from-field span').textContent.trim(),
        })"""
    )
    with open_page.expect_file_chooser() as chooser:
        open_page.click("#drop-say")
    opened = chooser.value is not None
    open_page.fill("#given", "https://www.kan.org.il/content/kan/podcasts/p-1/12345/")
    open_page.click("#go")
    open_page.wait_for_selector("#status .confirm")
    card = open_page.evaluate(
        """() => {
          const box = document.getElementById('bring-box').getBoundingClientRect();
          const card = document.getElementById('status').getBoundingClientRect();
          return {
            beside: card.left > box.right,
            confirm: document.querySelector('#status .confirm').textContent,
            cancel: !!document.querySelector('#status .cancel'),
            until: document.querySelector('#status .quote-until').textContent,
          };
        }"""
    )
    open_page.click("#status .cancel")
    put_away = open_page.evaluate("() => document.getElementById('status').hidden")
    context.close()

    assert drawn["record"] and not drawn["ask"], drawn
    assert "btn" in drawn["recordClass"] and "outline" in drawn["recordClass"], drawn
    assert drawn["placeholder"].endswith("or say what you want"), drawn
    assert drawn["works"] == 6 and drawn["go"] == "Upload", drawn
    assert drawn["label"] == "The text is in", drawn
    assert opened, "the dashed place opens the file chooser"
    assert card["beside"], "the priced card stands to the right of the box at a desk"
    assert card["confirm"] == "Confirm" and card["cancel"], card
    assert "Nothing is used until you confirm." in card["until"], card
    assert put_away, "Cancel puts the card away"


def test_add_records_a_voice_note_and_prices_it_like_a_dropped_file(
    browser, tmp_path: Path
) -> None:
    """targum-internal#254, back on the board's card since 2026-10-10 (design.md §12).
    The recorder is `speak.js`'s, the same one the composer's Speak uses; what a clip is
    for is the caller's, and here it is a file like any dropped one — up the chunked
    door, priced as a recording, and nothing spent until Confirm."""
    html = add_page(TOKEN)
    sent: list[dict] = []
    asked_paths: list[str] = []

    def answer(route, request):
        asked_paths.append(request.url)
        if "/upload/begin" in request.url:
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"upload": "u1", "chunk": 1024 * 1024}),
            )
        elif "/upload/" in request.url:
            route.fulfill(
                status=200, content_type="application/json", body=json.dumps({"upload": "u1"})
            )
        elif "/prepare" in request.url:
            sent.append(request.post_data_json or {})
            route.fulfill(status=200, content_type="application/json", body=json.dumps(PRICED))
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(
        viewport={"width": 1280, "height": 900}, permissions=["microphone"]
    )
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    # A recorder that answers without a microphone: what is under test is the page's
    # half — that a clip becomes a held file and goes up as a recording.
    open_page.add_init_script(
        """
        navigator.mediaDevices = navigator.mediaDevices || {};
        navigator.mediaDevices.getUserMedia = () =>
          Promise.resolve({ getTracks: () => [{ stop() {} }] });
        window.MediaRecorder = class {
          constructor() { this.mimeType = "audio/webm"; }
          start() { setTimeout(() => this.ondataavailable(
            { data: new Blob([new Uint8Array(2048)], { type: "audio/webm" }) }), 0); }
          stop() { setTimeout(() => this.onstop(), 0); }
        };
        """
    )
    open_page.goto("http://add.test/add")
    open_page.wait_for_selector("#record:not([hidden])", timeout=4000)
    open_page.click("#record")
    open_page.wait_for_timeout(200)
    while_recording = open_page.inner_text("#record-word")
    open_page.click("#record")
    open_page.wait_for_selector(".given-file", timeout=4000)
    chip = open_page.inner_text("#given-files")
    open_page.click("#go")
    open_page.wait_for_timeout(600)
    built = [one for one in asked_paths if "/build" in one]
    context.close()

    assert not built, "a recording is priced on the card, and only Confirm spends"
    assert while_recording == "Stop", "the word follows the press"
    assert "Recorded just now" in chip, f"the chip says what it is: {chip!r}"
    assert sent, "Upload sent nothing"
    assert sent[0].get("upload") == "u1", "up the chunked door, like any recording"


def test_a_browser_that_cannot_record_is_not_offered_the_button(browser, tmp_path: Path) -> None:
    """The page never offers what it cannot do — the same rule the composer's Speak
    follows. Nothing here defines `MediaRecorder`."""
    html = add_page(TOKEN)

    def answer(route, request):
        if request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.add_init_script("delete window.MediaRecorder;")
    open_page.goto("http://add.test/add")
    open_page.wait_for_timeout(400)
    drawn = open_page.is_visible("#record")
    context.close()

    assert not drawn


def test_an_english_phone_is_shown_no_russian(browser) -> None:
    """ "I don't want a non russian to see any russian" (David, 2026-09-28). A browser with
    no sign of Russian is not asked which language the page speaks; the one way into
    Russian is EN · RU, and nothing on the screen is Cyrillic but Russian's own greeting
    on its card, which is the language to learn and not a word to read (2026-10-09)."""
    context, page, _ = _arrival_page(browser, 375, locale="en-US")
    try:
        seen = page.evaluate(
            """() => ({
              language: !document.getElementById('arrival-language').hidden,
              switch: document.getElementById('arrival-switch').innerText,
              text: (() => {
                const copy = document.getElementById('arrival').cloneNode(true);
                copy.querySelectorAll('.arrival-greeting').forEach((g) => g.remove());
                return copy.textContent;
              })(),
            })"""
        )
        assert not seen["language"]
        assert "EN" in seen["switch"] and "RU" in seen["switch"]
        assert not re.search("[\u0400-\u04ff]", seen["text"]), seen["text"]
    finally:
        context.close()


def _home(
    browser,
    width: int,
    readers: list[dict],
    stored: dict[str, str],
    over: bool = True,
    suggestion: dict | None = None,
    other: dict | None = None,
):
    """Home, served as the box would serve it, with `readers` on the shelf and `stored` in
    this browser's storage. Signed out: the account's places are refused, and this
    browser's are all there are."""
    html = list_page(TOKEN, "texts")
    went: list[str] = []

    def answer(route, request):
        u = request.url
        path = urlparse(u).path
        if path in ("/welcome", "/reader/new/reader/index.html") or path.startswith("/reader/"):
            went.append(path)
            return route.fulfill(status=200, content_type="text/html", body="<p>elsewhere</p>")
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        if path == "/readers":
            body: dict = {"readers": readers, "shared": [], "trash": []}
        elif path == "/account/places":
            return route.fulfill(status=401, content_type="application/json", body="{}")
        elif path == "/account/me":
            body = {"signedIn": False}
        elif path == "/suggest" and other and "instead_of" in (request.post_data or ""):
            body = {"suggestion": other}
        elif path == "/suggest":
            body = {
                "suggestion": suggestion
                or {"id": "ruth", "title": "רות", "language": "he", "minutes": 9}
            }
        else:
            body = {}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(
        viewport={"width": width, "height": 844}, is_mobile=width < 640, has_touch=width < 640
    )
    page = context.new_page()
    script = "".join(
        f"localStorage.setItem({json.dumps(k)}, {json.dumps(v)});" for k, v in stored.items()
    )
    if over:
        script += "sessionStorage.setItem('targum:arrival-over', '1');"
    page.add_init_script(script)
    page.route("http://home.test/**", answer)
    page.goto(f"http://home.test/?k={TOKEN}")
    return context, page, went


def _shelf_row(name: str, title: str, built: int, **extra: object) -> dict:
    row = {
        "name": name, "document": name, "entry": "", "title": title, "language": "he",
        "register": "modern", "kind": "article", "sections": 1, "chapters": [],
        "readyChapters": 0, "built": built, "drawn": False, "words": 100,
    }  # fmt: skip
    row.update(extra)
    return row


@pytest.mark.parametrize("width", [320, 390, 1280])
def test_home_leads_with_continue_and_picks_up_where_you_stopped(browser, width: int) -> None:
    """design.md §12, "Home is Your targums, and Continue leads it" (2026-10-08): the last
    texts opened or uploaded, newest first, four at a desk and on a phone a row to swipe
    (board HomePhone, P4 2026-10-09), each one press back to the part it was left in —
    a book's chapter by name; the upload under Continue on a phone and beside the shelf
    at a desk; and nothing but that row scrolls sideways."""
    chapters = [
        {"number": n, "title": str(n), "file": f"sec-000{n}.html", "ready": True} for n in (1, 2, 3)
    ]
    readers = [
        _shelf_row("book", "ספר", 100, kind="novel", chapters=chapters, sections=3),
        *(_shelf_row(f"up{n}", f"העלאה {n}", 200 + n) for n in range(4)),
    ]
    now = 1_900_000_000_000
    places = {"book": {"section": "2", "path": "/reader/book/reader/sec-0002.html", "segment": "s9",
                       "seconds": 0, "at": now}}  # fmt: skip
    context, page, went = _home(browser, width, readers, {"targum:places": json.dumps(places)})
    page.wait_for_selector("#continue:not([hidden]) .home-card")
    page.wait_for_selector("#try-next:not([hidden])")
    got = page.evaluate(
        """() => {
          const seen = (el) => !!el && el.getBoundingClientRect().height > 0
            && getComputedStyle(el).display !== 'none';
          const cards = [...document.querySelectorAll('#continue-cards > li')];
          const top = (s) => document.querySelector(s).getBoundingClientRect().top;
          return {
            cards: cards.length,
            shown: cards.filter(seen).length,
            swipes: (() => {
              const row = document.getElementById('continue-cards');
              return getComputedStyle(row).overflowX === 'auto'
                && row.scrollWidth > row.clientWidth;
            })(),
            first: cards[0].querySelector('.home-card-title').textContent,
            go: cards[0].querySelector('.home-card-go').textContent,
            href: cards[0].querySelector('.home-card-open').getAttribute('href'),
            picture: (cards[0].querySelector('img') || {}).src || '',
            uploadFirst: top('.upload-card') < top('.home-shelf'),
            sideways: document.documentElement.scrollWidth > window.innerWidth,
          };
        }"""
    )
    page.locator("#continue-cards .home-card-open").first.click()
    page.wait_for_timeout(300)
    context.close()
    assert got["cards"] == 4, got
    assert got["shown"] == 4, got
    assert got["swipes"] == (width < 640), got
    assert got["first"] == "ספר" and got["go"] == "Pick up at chapter 2", got
    assert got["href"].startswith("/reader/book/reader/sec-0002.html"), got
    assert got["uploadFirst"] == (width < 640), got
    assert not got["sideways"], got
    assert went == ["/reader/book/reader/sec-0002.html"], went


def test_a_new_reader_is_asked_first_and_then_sees_an_honest_home(browser) -> None:
    """Nothing opened and nothing answered: the arrival's questions, on their own page.
    Once they are over, home says what will appear here, with one to start with and the
    upload (the FirstRun boards)."""
    context, page, went = _home(browser, 1280, [], {}, over=False)
    page.wait_for_timeout(500)
    context.close()
    assert went == ["/welcome"], went

    context, page, went = _home(browser, 1280, [], {})
    page.wait_for_selector("#first-home:not([hidden])")
    page.wait_for_selector("#try-next:not([hidden])")
    got = page.evaluate(
        """() => ({
          label: document.querySelector('#try-next .home-label').textContent,
          tabs: getComputedStyle(document.getElementById('yours-tabs')).display,
          shelf: document.getElementById('shelf-panel').hidden,
        })"""
    )
    context.close()
    assert went == []
    # The tabs stay, at the top (#716 P2-3): playlists and subscriptions are reached here.
    assert got == {"label": "One to start with", "tabs": "flex", "shelf": True}, got


def test_home_notes_what_became_of_its_suggestion(browser) -> None:
    """targum-internal#612, clause 3.6 as amended 2026-11-01: the card drawn is noted as
    shown, Something else as the text set aside and the next shown, Open as opened with
    its origin, pool id and estimate, and a text opened from the card and since finished
    as finished, once. Signed out here, so `events.js` only holds them."""
    first = {
        "id": "ruth",
        "title": "רות",
        "language": "he",
        "minutes": 9,
        "origin": "shelf",
        "running_share": 0.95,
        "fit": "band",
    }
    find = {
        "id": "find-12",
        "find": 12,
        "origin": "find",
        "title": "חדשות",
        "language": "he",
        "minutes": 3,
        "running_share": 0.931,
        "credits": 0,
        "host": "example.com",
    }
    readers = [_shelf_row("jonah-he", "יונה", 100, entry="jonah", document="jonah-doc")]
    opened = {
        "jonah": {
            "id": "jonah",
            "origin": "shelf",
            "running_share": 0.96,
            "language": "he",
            "folder": "",
            "at": 1_900_000_000_000,
        }
    }
    stored = {
        "targum:suggest-opened": json.dumps(opened),
        "targum:docs": json.dumps({"jonah-doc": {"done": 1}}),
    }  # fmt: skip
    context, page, went = _home(browser, 1280, readers, stored, suggestion=first, other=find)
    page.wait_for_selector("#try-next:not([hidden]) .try-else")
    page.click("#try-next .try-else")
    page.wait_for_function(
        "() => document.querySelector('#try-next .home-label').textContent === 'From the news'"
    )
    held = page.evaluate("() => window.TargumEvents.held()")
    left = page.evaluate("() => localStorage.getItem('targum:suggest-opened')")
    context.close()
    said = [
        (e["act"], e["document"], e["origin"], e.get("pool"), e.get("coverage"))
        for e in held
        if e["kind"] == "suggest"
    ]
    assert said == [
        ("finished", "jonah", "shelf", None, 0.96),
        ("shown", "ruth", "shelf", None, 0.95),
        ("aside", "ruth", "shelf", None, 0.95),
        ("shown", "find-12", "find", 12, 0.931),
    ], held
    assert all(not e.get("segment") and not e.get("amount") for e in held if e["kind"] == "suggest")
    assert json.loads(left or "{}") == {}, "a finish is said once and then forgotten"

    # Open on a shelf text: opened, and remembered until it is finished.
    context, page, went = _home(browser, 1280, [], {}, suggestion=first)
    page.wait_for_selector("#try-next:not([hidden]) .try-open")
    page.evaluate(
        "() => document.querySelector('#try-next .try-open')"
        ".addEventListener('click', (e) => e.preventDefault())"
    )
    page.click("#try-next .try-open")
    held = page.evaluate("() => window.TargumEvents.held()")
    kept = json.loads(page.evaluate("() => localStorage.getItem('targum:suggest-opened')"))
    context.close()
    assert [e["act"] for e in held if e["kind"] == "suggest"] == ["shown", "opened"], held
    assert kept["ruth"]["origin"] == "shelf" and kept["ruth"]["running_share"] == 0.95, kept


SCENE_SEEN = """() => {
  const card = document.getElementById('try-next');
  const box = card.getBoundingClientRect();
  const open = card.querySelector('.try-open').getBoundingClientRect();
  return {
    label: card.querySelector('.home-label').textContent,
    title: card.querySelector('.try-what bdi, .try-what [lang]').textContent,
    facts: !!card.querySelector('.home-card-facts'),
    picture: !!card.querySelector('img, svg, .home-cover, .cover'),
    scene: card.getAttribute('data-scene'),
    href: card.querySelector('.try-open').getAttribute('href'),
    cards: document.querySelectorAll('#try-next').length,
    tall: Math.round(open.height),
    inside: box.right <= window.innerWidth + 0.5 && box.left >= -0.5,
    sideways: document.documentElement.scrollWidth > window.innerWidth,
    continueFirst: (() => {
      const c = document.getElementById('continue');
      return !c || c.hidden || c.getBoundingClientRect().top <= box.top;
    })(),
  };
}"""


def _scene(id_: str, title: str, first: bool) -> dict:
    return {
        "id": id_, "title": title, "language": "he", "kind": "dialogue", "minutes": 1,
        "because": "You know 40% of its words.", "reader": f"/reader/{id_}/reader/index.html",
        "scene": {"first": first},
    }  # fmt: skip


def _shot(page, name: str) -> None:
    """Kept for the card's evidence (design.md §14, 1 and 2) in the folder `TARGUM_SHOTS`
    names, when it names one."""
    import os

    where = os.environ.get("TARGUM_SHOTS")
    if where:
        Path(where).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(where) / f"{name}.png"), full_page=True)


@pytest.mark.parametrize("width", [390, 1440])
def test_a_hebrew_beginners_one_card_is_their_next_scene(browser, width: int) -> None:
    """design.md §12, "A Hebrew beginner's one card is their next scene" (2026-10-27), in
    the three states §14 asks of it at both widths: a first visit (Start here, scene 1),
    a reader coming back (Continue leads, then Your next scene), and a reader with a lot
    (five hundred texts, and still one card). One line, no facts, nothing spends."""
    # First visit: nothing opened yet.
    context, page, went = _home(
        browser, width, [], {}, suggestion=_scene("scene-01-nice-to-meet-you", "נעים מאוד", True)
    )
    page.wait_for_selector("#try-next:not([hidden])")
    first = page.evaluate(SCENE_SEEN)
    _shot(page, f"scene-first-{width}")
    context.close()
    assert first["label"] == "Start here" and first["scene"] == "first", first
    assert first["title"] == "נעים מאוד" and not first["facts"], first
    assert first["href"].startswith("/reader/scene-01-nice-to-meet-you/"), first
    assert first["inside"] and not first["sideways"], first
    assert went == []

    # Coming back: a scene finished, another under way in Continue.
    now = 1_900_000_000_000
    readers = [_shelf_row("scene-02", "בבית קפה", 100, kind="dialogue", entry="scene-02-in-a-cafe")]
    places = {"scene-02": {"section": "", "path": "/reader/scene-02/reader/index.html",
                           "segment": "s3", "seconds": 0, "at": now}}  # fmt: skip
    context, page, _ = _home(
        browser, width, readers, {"targum:places": json.dumps(places)},
        suggestion=_scene("scene-03-which-way", "איפה הרחוב", False),
    )  # fmt: skip
    page.wait_for_selector("#continue:not([hidden]) .home-card")
    page.wait_for_selector("#try-next:not([hidden])")
    back = page.evaluate(SCENE_SEEN)
    _shot(page, f"scene-returning-{width}")
    context.close()
    assert back["label"] == "Your next scene" and back["scene"] == "next", back
    assert back["continueFirst"], "Continue leads"
    assert not back["sideways"], back

    # A reader with a lot: five hundred texts, and still the one card.
    many = [_shelf_row(f"t{n}", f"טקסט {n}", 1000 + n) for n in range(500)]
    context, page, _ = _home(
        browser, width, many, {},
        suggestion=_scene("scene-140-the-clinic", "בקופת חולים", False),
    )  # fmt: skip
    page.wait_for_selector("#try-next:not([hidden])")
    lot = page.evaluate(SCENE_SEEN)
    _shot(page, f"scene-a-lot-{width}")
    context.close()
    assert lot["label"] == "Your next scene" and lot["cards"] == 1, lot
    assert lot["inside"] and not lot["sideways"], lot
    if width < 640:
        assert lot["tall"] >= 44, "a thumb reaches the press"


def test_anyone_else_keeps_the_ordinary_suggestion(browser) -> None:
    """A suggestion with no `scene` is the ordinary one, said as it always was."""
    context, page, _ = _home(browser, 1440, [], {})
    page.wait_for_selector("#try-next:not([hidden])")
    seen = page.evaluate(SCENE_SEEN)
    context.close()
    assert seen["label"] == "One to start with" and seen["scene"] is None, seen


WORDS_SEEN = """() => ({
  back: document.querySelector('.words-back').getAttribute('href'),
  summary: document.getElementById('words-summary').textContent,
  tabs: [...document.querySelectorAll('.list-tabs a')].map(
    (a) => a.textContent.trim().replace(/\\s+/g, ' ')
  ),
  current: document.querySelector('.list-tabs a[aria-current="page"]').textContent.trim(),
  chips: [...document.querySelectorAll('#stage-chips .tab')].map((c) => c.textContent),
  steps: [...document.querySelectorAll('#word-rows tr')].map(
    (row) => [...row.querySelectorAll('.stage .level')].map((b) => b.textContent)
  ),
  met: [...document.querySelectorAll('#word-rows tr')].map(
    (row) => row.querySelector('.status').textContent
  ),
  practise: (() => {
    const card = document.getElementById('practise');
    if (!card || card.hidden) return null;
    const box = card.getBoundingClientRect();
    const table = document.querySelector('.words-card').getBoundingClientRect();
    return {
      word: card.querySelector('.practise-word').textContent,
      at: document.getElementById('practise-at').textContent,
      meaningShown: getComputedStyle(card.querySelector('.practise-meaning')).display !== 'none',
      first: box.top < table.top,
    };
  })(),
  sideways: document.documentElement.scrollWidth > window.innerWidth,
})"""


@pytest.mark.parametrize("width", [390, 1280])
def test_your_words_opens_from_progress_with_the_five_stages_on_every_row(
    browser, width: int
) -> None:
    """design.md §12, "Your Words is reached from Your Progress, by stage", and "Your Words
    is one table and a practice card" (both 2026-10-09)."""
    import os

    html = list_page(TOKEN, "words")
    said = "בְּדַרְכֵי הָעִיר"
    facts = {
        "signedIn": True,
        "met": {"עיר": 3, "דרך": 1},
        "often": 2,
        "notes": {},
        "practise": [
            {
                "lemma": "עיר",
                "line": said,
                "start": said.index("הָעִיר"),
                "end": len(said),
                "word": "הָעִיר",
                "translation": "in the ways of the city",
                "title": "רות",
                "chapter": 2,
                "name": "ruth",
                "language": "he",
                "case": "",
            }
        ],
    }

    def answer(route, request):
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        body = json.dumps(facts) if "/account/words" in request.url else "{}"
        route.fulfill(status=200, content_type="application/json", body=body)

    context = browser.new_context(viewport={"width": width, "height": 900})
    page = context.new_page()
    page.add_init_script(
        "localStorage.setItem('targum:vocab:he', JSON.stringify({"
        "'ספר': {surface: 'ספר', status: 9, at: 1},"
        "'דרך': {surface: 'דרכים', status: 2, at: 2},"
        "'עיר': {surface: 'עיר', status: 1, at: 3}}));"
        "localStorage.setItem('targum:language', 'he')"
    )
    page.route("http://words.test/**", answer)
    page.goto(f"http://words.test/words?k={TOKEN}")
    page.wait_for_timeout(500)
    got = page.evaluate(WORDS_SEEN)
    shots = os.environ.get("TARGUM_SHOTS")
    if shots:
        page.screenshot(path=f"{shots}/words-{width}.png", full_page=True)
    page.locator("#word-rows tr", has_text="עיר").locator(".level-3").click()
    page.wait_for_timeout(200)
    stored = page.evaluate("JSON.parse(localStorage.getItem('targum:vocab:he'))['עיר'].status")
    # And 3 pressed again changes nothing: still 3, not written again, still pressed (QA
    # 2026-10-11, decision D8). The row used to write the word again on a second press.
    word = "JSON.parse(localStorage.getItem('targum:vocab:he'))['עיר']"
    first = page.evaluate(word)
    page.wait_for_timeout(20)
    row = page.locator("#word-rows tr", has_text="עיר")
    row.locator(".level-3").click()
    page.wait_for_timeout(200)
    again = page.evaluate(word)
    still = row.locator(".level-3").get_attribute("aria-pressed")
    context.close()
    assert again == first, f"a second press of 3 wrote the word again: {first} → {again}"
    assert still == "true"

    assert got["back"].startswith("/progress")
    assert got["summary"] == "3 on your list · 1 known"
    assert got["tabs"] == ["Words 3", "Phrases 0", "Grammar", "Sentences"]
    assert got["current"].startswith("Words")
    assert got["chips"][0] == "To work on" and "Still learning" in got["chips"]
    five = ["New", "Learning", "Almost", "Known", "ignore"]
    assert got["steps"] and all(steps == five for steps in got["steps"])
    assert not got["sideways"], got
    assert stored == 3
    # Most met first, with how often on the row, and the card a line the reader read: the
    # meaning on show beside the table, asked for first on a phone, where the card leads.
    assert got["met"][0].startswith("New to you")
    assert got["practise"]["word"] == "הָעִיר" and got["practise"]["at"] == "1 of 1"
    assert got["practise"]["meaningShown"] == (width > 640)
    assert got["practise"]["first"] == (width <= 640)


def _words_page(browser, width: int):
    """Your Words, signed out, on a list of two words still being learned."""
    html = list_page(TOKEN, "words")

    def answer(route, request):
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": width, "height": 844})
    page = context.new_page()
    page.add_init_script(
        "if (!sessionStorage.getItem('seeded')) {"
        "sessionStorage.setItem('seeded', '1');"
        "localStorage.setItem('targum:vocab:he', JSON.stringify({"
        "'דרך': {surface: 'דרך', status: 2, at: 2},"
        "'עיר': {surface: 'עיר', status: 1, at: 3}}));"
        "localStorage.setItem('targum:language', 'he')}"
    )
    page.route("http://words.test/**", answer)
    page.goto(f"http://words.test/words?k={TOKEN}")
    page.wait_for_selector("#word-rows tr")
    return context, page


STAGE_OF = "(lemma) => JSON.parse(localStorage.getItem('targum:vocab:he'))[lemma].status"


@pytest.mark.parametrize("width", [390, 1280])
def test_a_word_claimed_from_the_list_shows_its_meaning(browser, width: int) -> None:
    """Known issues 2026-10-12, 1.8 (DESK-10, targum-internal#378). A word marked known
    from "Words you may already know" had its meaning written onto its own record, which
    Your Words never reads, so the row was blank. The page asks for it by name, files it
    where meanings live, and the row says it."""
    html = list_page(TOKEN, "words")
    asked: list[str] = []

    def answer(route, request):
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        if "/words/common" in request.url and "forms=" in request.url:
            asked.append(request.url)
            body = {
                "words": [{"form": "עם", "meaning": "with", "band": "easy"}],
                "next": None,
                "into": "en",
            }
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
        route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": width, "height": 844})
    page = context.new_page()
    page.add_init_script(
        "if (!sessionStorage.getItem('seeded')) {"
        "sessionStorage.setItem('seeded', '1');"
        "localStorage.setItem('targum:vocab:he', JSON.stringify({"
        "'עם': {surface: 'עם', status: 9, source: 'claimed', meaning: 'with', at: 2},"
        "'עיר': {surface: 'עיר', status: 1, at: 3}}));"
        # The meanings moved out of the word's record long before the list existed, so
        # that move never ran over a claim.
        "localStorage.setItem('targum:migrated', JSON.stringify({meanings: 1}));"
        "localStorage.setItem('targum:language', 'he')}"
    )
    page.route("http://words.test/**", answer)
    try:
        page.goto(f"http://words.test/words?k={TOKEN}")
        page.wait_for_selector("#word-rows tr")
        page.wait_for_function(
            "() => !!JSON.parse(localStorage.getItem('targum:meanings:he:en') || '{}')['עם']",
            timeout=5000,
        )
        known = page.locator("#stage-chips [data-stage]").filter(
            has_text=re.compile(r"^\s*Known\b")
        )
        if known.count():
            known.first.click()
        page.wait_for_selector("#word-rows tr[data-word='עם']")
        meaning = page.locator("#word-rows tr[data-word='עם'] td.meaning").first.inner_text()
    finally:
        context.close()
    assert len(asked) == 1
    assert meaning.strip() == "with"


@pytest.mark.parametrize("width", [390, 1280])
def test_an_ignored_word_can_be_undone_in_its_row(browser, width: int) -> None:
    """QA 2026-10-11, decision D6 (design.md §12, "An ignored word can be taken back"):
    ignore took the word off the list at once with no way back. Its row stays, says where
    it went, and holds Undo under the keyboard, clear of the phone's bar of places; Undo
    puts the word back at the stage it had."""
    context, page = _words_page(browser, width)
    try:
        page.locator("#word-rows tr", has_text="דרך").locator(".level-0").click()
        page.wait_for_selector("#word-rows tr.held")
        got = page.evaluate(
            """() => {
              const undo = document.querySelector('#word-rows tr.held .held-undo');
              undo.scrollIntoView({ block: 'end' });
              undo.focus();
              const bar = document.querySelector('.site-nav').getBoundingClientRect();
              const fixed = getComputedStyle(document.querySelector('.site-nav')).position;
              return {
                note: document.querySelector('#word-rows tr.held .held-note').textContent,
                focused: document.activeElement === undo,
                clear: fixed !== 'fixed' || undo.getBoundingClientRect().bottom <= bar.top,
                tabs: [...document.querySelectorAll('#stage-chips .tab')].map((c) => c.textContent),
              };
            }"""
        )
        ignored = page.evaluate(STAGE_OF, "דרך")
        page.keyboard.press("Enter")
        page.wait_for_selector("#word-rows tr.held", state="detached")
        back = page.evaluate(
            """() => [...document.querySelectorAll('#word-rows tr')].map(
              (row) => [row.dataset.word, row.querySelector('.status-name').textContent]
            )"""
        )
        stage = page.evaluate(STAGE_OF, "דרך")
    finally:
        context.close()
    assert got["note"] == "דרך is in Ignored" and got["focused"] and got["clear"], got
    assert "Ignored" in got["tabs"]
    assert ignored == 0 and stage == 2
    assert ["דרך", "Still learning"] in back


def test_an_ignored_word_is_found_under_ignored_and_put_back_by_a_stage(browser) -> None:
    """QA 2026-10-11, decision D6: the Ignored tab lists what was ignored, All does not,
    and pressing a stage there puts the word back on the list."""
    context, page = _words_page(browser, 1280)
    try:
        page.locator("#word-rows tr", has_text="עיר").locator(".level-0").click()
        page.wait_for_selector("#word-rows tr.held")
        page.locator("#stage-chips .tab", has_text="All").click()
        everything = page.evaluate(
            "() => [...document.querySelectorAll('#word-rows tr')].map((r) => r.dataset.word)"
        )
        page.locator("#stage-chips .tab", has_text="Ignored").click()
        listed = page.evaluate(
            """() => [...document.querySelectorAll('#word-rows tr')].map(
              (row) => [row.dataset.word, row.querySelector('.status-name').textContent]
            )"""
        )
        page.locator("#word-rows tr", has_text="עיר").locator(".level-1").click()
        page.wait_for_timeout(200)
        after = page.evaluate(
            """() => ({
              rows: document.querySelectorAll('#word-rows tr').length,
              empty: document.getElementById('words-empty').hidden,
            })"""
        )
        stage = page.evaluate(STAGE_OF, "עיר")
        page.locator("#stage-chips .tab", has_text="To work on").click()
        working = page.evaluate(
            "() => [...document.querySelectorAll('#word-rows tr')].map((r) => r.dataset.word)"
        )
    finally:
        context.close()
    assert everything == ["דרך"], everything
    assert listed == [["עיר", "Ignored"]], listed
    assert after == {"rows": 0, "empty": False} and stage == 1
    assert sorted(working) == ["דרך", "עיר"]


#: What a card is, as the browser draws it: the card's paper, a shadow, and a card's
#: corners (a pill on the card's paper is an outlined press, not a card). Measured rather
#: than read from the class, so a page that draws its own card under another name is
#: caught too.
CARD_SURFACES = """() => {
  const card = (node) => {
    const cs = getComputedStyle(node);
    return cs.backgroundColor === 'rgb(255, 253, 249)'
      && cs.boxShadow && cs.boxShadow !== 'none'
      && parseFloat(cs.borderTopLeftRadius) >= 12
      && parseFloat(cs.borderTopLeftRadius) < 100;  // a pill on the card is a press
  };
  const nested = [];
  for (const node of document.querySelectorAll('main *')) {
    if (!card(node)) continue;
    for (let up = node.parentElement; up && up.tagName !== 'MAIN'; up = up.parentElement) {
      if (card(up)) { nested.push(`${up.className} > ${node.className}`); break; }
    }
  }
  const tabs = [...document.querySelectorAll('.tab')].map((tab) => {
    const cs = getComputedStyle(tab);
    return {
      radius: cs.borderTopLeftRadius, under: cs.borderBottomWidth, line: cs.textDecorationLine,
    };
  });
  return { nested, tabs };
}"""


@pytest.mark.parametrize("name", sorted(pages()))
def test_no_card_sits_in_a_card_and_no_tab_is_underlined(
    browser, tmp_path: Path, name: str
) -> None:
    """design.md §9 and §12 ("The boards are the desk"): a card is never inside a card — what
    groups inside one is a hairline — and a tab is a tinted pill, never a word over a line.
    Every desk page as the server draws it, hidden parts included: a computed style is
    computed whether or not the part is showing."""
    page_file = tmp_path / f"{name.replace(':', '-')}.html"
    page_file.write_text(carried(pages()[name]), encoding="utf-8")
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    open_page = context.new_page()
    open_page.goto(page_file.as_uri())
    open_page.wait_for_timeout(200)
    got = open_page.evaluate(CARD_SURFACES)
    context.close()

    assert not got["nested"], f"{name}: a card inside a card: {got['nested']}"
    for tab in got["tabs"]:
        assert tab["radius"] == "999px", f"{name}: a tab that is not a pill: {tab}"
        assert tab["under"] == "0px" and tab["line"] != "underline", f"{name}: {tab}"


#: §4, §12 "The focus ring is teal everywhere" (QA 2026-10-11, decision D3): the gold ring
#: was 2.31:1 on the ground. Computed, so a rule that names a colour of its own fails too.
TEAL = "rgb(31, 111, 107)"


@pytest.mark.parametrize("name", ["library", "progress", "you"])
def test_a_desk_page_rings_its_focus_in_teal(browser, tmp_path: Path, name: str) -> None:
    page_file = tmp_path / f"{name}.html"
    page_file.write_text(carried(pages()[name]), encoding="utf-8")
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.goto(page_file.as_uri())
    seen = []
    for _ in range(6):
        open_page.keyboard.press("Tab")
        seen.append(
            open_page.evaluate(
                """() => { const el = document.activeElement;
                    if (!el || el === document.body) return null;
                    const s = getComputedStyle(el);
                    return [el.className || el.tagName, s.outlineStyle, s.outlineColor]; }"""
            )
        )
    context.close()
    rings = [one for one in seen if one and one[1] != "none"]
    assert rings, f"{name}: nothing Tab reached drew a ring: {seen}"
    for where, _, colour in rings:
        assert colour == TEAL, f"{name}: {where} rings in {colour}"


@pytest.mark.parametrize("language", ["en", "ru"])
def test_your_level_is_shown_whole_on_a_desk(browser, language: str) -> None:
    """Signed-in walk 2026-10-12, m14: "Your Hebrew" was cut to "I follow the news with ·"
    at a desk, the row's choice held to 13rem. The longest rung is read whole."""
    import json as _json

    from targum.strings import catalogue

    said = catalogue(language)
    longest = max((said[key] for key in said if key.startswith("learn.level.")), key=len)
    css = (
        Path(__file__).parents[1] / "src" / "targum" / "render" / "assets" / "shared.css"
    ).read_text(encoding="utf-8") + (
        Path(__file__).parents[1] / "src" / "targum" / "render" / "assets" / "you.css"
    ).read_text(encoding="utf-8")
    html = (
        "<!doctype html><html><head><style>" + css + "</style></head><body>"
        "<main style='max-inline-size: 58rem; margin: auto'><div class='acct-rows'>"
        "<div class='row' style='display:flex;justify-content:space-between'>"
        "<span class='row-main'>Your Hebrew</span>"
        "<select class='acct-pick' id='pick'></select></div></div></main></body></html>"
    )
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()
    try:
        page.set_content(html)
        page.evaluate(
            "(text) => { const o = document.createElement('option'); o.textContent = text;"
            " document.getElementById('pick').appendChild(o); }",
            longest,
        )
        fits = page.evaluate(
            """(text) => {
              const pick = document.getElementById('pick');
              const style = getComputedStyle(pick);
              const ctx = document.createElement('canvas').getContext('2d');
              ctx.font = style.fontWeight + ' ' + style.fontSize + ' ' + style.fontFamily;
              const room = pick.clientWidth - parseFloat(style.paddingLeft)
                - parseFloat(style.paddingRight);
              return {room: room, text: ctx.measureText(text).width};
            }""",
            longest,
        )
    finally:
        context.close()
    assert fits["text"] <= fits["room"], _json.dumps({"label": longest, **fits})


@pytest.mark.parametrize("width", [390, 1280])
def test_a_pressed_shelf_card_asks_inside_itself(browser, width: int) -> None:
    """Signed-in walk 2026-10-12, m1: a card pressed on a shelf drew Start reading and Not
    now under its own bottom edge, the card stopped filling its cell, and it said "Ready
    in a moment." beside a press nobody had made yet. The presses sit inside the card's
    surface now, the line says how long it takes, and Not now puts the card back."""
    html = library_page(TOKEN, language="en")

    def answer(route, request):
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        body: dict[str, object] = {}
        if "/readers" in request.url:
            body = {"readers": [], "shared": [], "trash": [], "covers": False, "catalogue": {}}
        elif "/jobs" in request.url:
            body = {"jobs": []}
        elif "/prepare" in request.url:
            body = {"id": "j1", "estimate": 0}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

    context = browser.new_context(viewport={"width": width, "height": 800})
    page = context.new_page()
    try:
        page.route("http://library.test/**", answer)
        page.goto(f"http://library.test/library?k={TOKEN}")
        page.wait_for_selector(".band-card[data-build]")
        page.locator(".band-card[data-build]").first.click()
        page.wait_for_selector(".band-item.asking .row-go")
        laid = page.evaluate(
            """() => {
              const item = document.querySelector('.band-item.asking');
              const box = (e) => e.getBoundingClientRect();
              const surface = getComputedStyle(item).backgroundColor;
              return {
                item: box(item).toJSON(),
                go: box(item.querySelector('.row-go')).toJSON(),
                not: box(item.querySelector('.row-not')).toJSON(),
                surface: surface,
                said: item.querySelector('.row-state').textContent,
              };
            }"""
        )
        for press in ("go", "not"):
            assert laid[press]["bottom"] <= laid["item"]["bottom"], (press, laid)
            assert laid[press]["right"] <= laid["item"]["right"], (press, laid)
        assert laid["surface"] not in ("rgba(0, 0, 0, 0)", "transparent"), "the card's surface"
        assert laid["said"] == "It takes a moment."
        page.locator(".band-item.asking .row-not").click()
        assert page.locator(".band-item.asking").count() == 0
        assert page.locator(".band-ask").count() == 0
    finally:
        context.close()


RULE = "The letters added before and after the root say who; their pattern says when."
PRACTICE = {
    "signedIn": True,
    "language": "he",
    "spots": [
        {"key": "tense", "kind": "choice", "encounters": 9, "texts": 2, "ready": True,
         "step": 0, "due": 0, "needs": {"encounters": 6, "texts": 2}},
        {"key": "construct", "kind": "choice", "encounters": 2, "texts": 1, "ready": False,
         "step": 0, "due": 0, "needs": {"encounters": 6, "texts": 2}},
    ],
    "round": {
        "spot": "tense",
        "due": True,
        "items": [
            {"key": "a:s1", "spot": "tense", "example": True,
             "ask": "When, and who?",
             "options": ["past · I", "past · he"], "answer": 0, "said": "past · I",
             "rule": RULE,
             "hard": True, "contrast": None, "line": "כתבתי מכתב", "start": 0, "end": 5,
             "word": "כתבתי", "translation": "I wrote a letter.", "title": "A Book"},
            {"key": "a:s2", "spot": "tense", "example": False,
             "ask": "When, and who?",
             "options": ["past · he", "future · he"], "answer": 0, "said": "past · he",
             "rule": RULE,
             "hard": False, "line": "הוא כתב", "start": 4, "end": 7, "word": "כתב",
             "translation": "He wrote.", "title": "A Book",
             "contrast": {"line": "הוא יכתוב", "start": 4, "end": 9, "word": "יכתוב",
                          "translation": "He will write.", "said": "future · he"}},
        ],
    },
}  # fmt: skip


@pytest.mark.parametrize("width", [390, 1280])
def test_the_grammar_tab_works_one_example_then_asks_and_says_why(browser, width: int) -> None:
    """targum-internal#440 (design.md §12, "A practice for every hard spot", 2026-10-13):
    each spot says how often it was met, a round opens on a worked example, an answer is
    sent to the server and followed by the rule and a line where the other answer is
    right, and the end of the round is sent once."""
    html = list_page(TOKEN, "grammar")
    posted: list[dict] = []

    def answer(route, request):
        if request.resource_type == "document":
            return route.fulfill(status=200, content_type="text/html", body=html)
        if "/account/practice" in request.url:
            return route.fulfill(
                status=200, content_type="application/json", body=json.dumps(PRACTICE)
            )
        if request.url.split("?")[0].endswith("/practice") and request.method == "POST":
            posted.append(json.loads(request.post_data or "{}"))
            return route.fulfill(status=200, content_type="application/json", body='{"ok": true}')
        route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": width, "height": 900})
    page = context.new_page()
    page.add_init_script("localStorage.setItem('targum:language', 'he')")
    page.route("http://words.test/**", answer)
    page.goto(f"http://words.test/grammar?k={TOKEN}")
    page.wait_for_selector("#grammar-round:not([hidden]) .grammar-option")
    spots = page.eval_on_selector_all(
        ".grammar-spot",
        "(rows) => rows.map((r) => [r.dataset.spot,"
        " r.querySelector('.grammar-spot-met').textContent,"
        " !!r.querySelector('.grammar-go')])",
    )
    assert spots[0] == ["tense", "Met in 9 lines across 2 texts.", True]
    assert spots[1][0] == "construct" and not spots[1][2] and "So far: 2" in spots[1][1]
    assert page.text_content("#grammar-round-at") == "Worked example"
    assert page.text_content(".grammar-verdict") == "Here it's past · I."
    page.click(".grammar-next")
    assert page.text_content("#grammar-round-at") == "1 of 1"
    page.click(".grammar-option >> nth=1")
    page.wait_for_selector(".grammar-feedback")
    assert page.text_content(".grammar-verdict") == "It's past · he here."
    assert page.text_content(".grammar-other") == "Where it's future · he:"
    assert page.text_content(".grammar-other-line mark") == "יכתוב"
    page.click(".grammar-next")
    page.wait_for_selector(".grammar-done")
    page.wait_for_timeout(100)
    context.close()
    assert posted[0] == {"spot": "tense", "key": "a:s2", "right": False, "language": "he"}
    assert posted[1] == {"spot": "tense", "done": [0, 1], "language": "he"}
    assert len(posted) == 2


@pytest.mark.parametrize("which", ["privacy", "terms", "retention", "deletion"])
def test_the_legal_pages_sign_in_keeps_the_buttons_colours(browser, which: str) -> None:
    """targum-internal#516: the documents' link rule outranked the corner's call to action,
    so on the four legal pages Sign in was ink text on its ink fill, about 1.1:1. §9: a
    call to action is ink-filled with paper text. The document's own links stay ink."""
    html = legal_page(which)

    def answer(route, request):
        if urlparse(request.url).path == f"/{which}":
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.route("http://legal.test/**", answer)
    page.goto(f"http://legal.test/{which}")
    page.wait_for_selector(".corner .enter")
    got = page.evaluate(
        """() => {
          const style = getComputedStyle(document.querySelector('.corner .enter'));
          const link = document.querySelector('.legal .changed a');
          const linked = getComputedStyle(link);
          return {
            color: style.color,
            fill: style.backgroundColor,
            weight: style.fontWeight,
            border: style.borderBottomStyle,
            link: linked.color,
            underline: linked.borderBottomStyle,
          };
        }"""
    )
    context.close()

    assert got["color"] == "rgb(255, 253, 249)", got
    assert got["fill"] == "rgb(18, 17, 16)", got
    assert got["weight"] == "600", got
    assert got["border"] == "none", "the document's underline does not reach the button"
    assert got["underline"] == "solid", "the document's links keep their rule"
    assert got["link"] != got["color"], got


def test_add_says_why_a_held_photo_was_refused_where_it_can_be_seen(
    browser, tmp_path: Path
) -> None:
    """David, 2026-12-16: a photo refused at the upload door looked like a press that did
    nothing. The refusal was put under the text field, which is put away while a file is
    held. It is said under the drop that holds the file, and choosing another clears it."""
    html = add_page(TOKEN)
    refusal = "That picture is over 20 MB. Try a smaller one."

    def answer(route, request):
        if "/upload/begin" in request.url:
            route.fulfill(
                status=413, content_type="application/json", body=json.dumps({"error": refusal})
            )
        elif request.url.endswith(("/add", "/add.html")):
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            route.fulfill(status=200, content_type="application/json", body="{}")

    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"\xff\xd8\xff" + bytes(2048))
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    open_page = context.new_page()
    open_page.route("http://add.test/**", answer)
    open_page.goto("http://add.test/add")
    open_page.set_input_files("#file", str(photo))
    open_page.wait_for_selector(".given-file", timeout=4000)
    open_page.click("#go")
    said = open_page.locator(".fault-under", has_text=refusal)
    said.wait_for(state="visible", timeout=4000)
    outlined = open_page.evaluate(
        "() => document.getElementById('drop').classList.contains('fault-field')"
    )
    other = tmp_path / "other.jpg"
    other.write_bytes(photo.read_bytes())
    open_page.set_input_files("#file", str(other))
    open_page.wait_for_timeout(200)
    left = open_page.locator(".fault-under").all_inner_texts()
    context.close()

    assert outlined, "the drop holding the file is what is outlined"
    assert left == [], f"choosing another takes the refusal away: {left}"
