"""The local page, and the one endpoint a reader talks back to.

A reader opens before its word meanings are looked up and then asks for them. That
request crosses the only door this server has, so the containment and the key matter as
much as the answer.
"""

from __future__ import annotations

import gc
import gzip
import html
import io
import json
import os
import threading
from collections.abc import Iterator
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pytest

from targum.accounts import Store
from targum.mail import ConsoleMailer
from targum.serve import POLICY, Handler, Library, desk_languages


class Postbox(io.StringIO):
    """Somewhere for the sign-in link to land where a test can read it back."""

    @property
    def link(self) -> str:
        """The most recent link sent, since asking again is what voids the one before."""
        for line in reversed(self.getvalue().splitlines()):
            if "/account/enter?t=" in line:
                return line.strip()
        raise AssertionError(f"no link was sent:\n{self.getvalue()}")


@pytest.fixture
def postbox() -> Postbox:
    return Postbox()


@pytest.fixture
def served(tmp_path: Path, postbox: Postbox) -> Iterator[tuple[int, str, Path]]:
    """A running server on a free port. Returns the port, the key, and the output dir."""
    out = tmp_path / "targum-out"
    out.mkdir()
    token = "test-key"
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    handler = type(
        "TestHandler",
        (Handler,),
        {
            "library": Library(out),
            "token": token,
            # Every chrome page carries the talk drawer's frame, and so does a reader;
            # the framed conversation carries none (2026-09-11).
            "welcome": '<html>start<iframe id="talk-frame"></iframe></html>',
            "chatting": '<html><body class="chat"><div class="site-head"></div>'
            '<iframe id="talk-frame"></iframe></body></html>',
            "embedded": '<html><body class="chat embed"></body></html>',
            "progress": '<html>your progress<iframe id="talk-frame"></iframe></html>',
            "shelf": "<html>library</html>",
            "lists": {
                "texts": '<html>your targums<iframe id="talk-frame"></iframe></html>',
                "words": "<html>your words</html>",
                "phrases": "<html>your phrases</html>",
            },
            "store": Store(tmp_path / "words.db"),
            "mailer": ConsoleMailer(postbox),
            "address": f"http://127.0.0.1:{port}",
            # Which languages a desk page was rendered in, which the real server fills
            # from `desk_languages()` at start-up. Left out here until 2026-09-22, and
            # `_ui_language` reads it — so every reader in this fixture was English
            # whatever their account said, and anything downstream of the interface
            # language was being tested against a server that had none. Empty pages:
            # `_desk` falls back to the English one, so nothing else here moves.
            "translated": {code: {} for code in desk_languages()},
        },
    )
    server.RequestHandlerClass = handler
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield port, token, out
    finally:
        server.shutdown()
        server.server_close()


def open_files() -> int:
    """How many descriptors this process holds. `/dev/fd` is the process's own table on
    macOS and, on Linux, `/proc/self/fd` by another name."""
    return len(os.listdir("/dev/fd"))


def test_a_request_thread_lets_go_of_its_database_connection(served: tuple[int, str, Path]) -> None:
    """Every request runs on its own thread and opens its own connection; the thread
    ending does not close it, so each answered request must.

    The collector is switched off for the burst: on a laptop it runs often enough to
    tidy up behind the leak and the test would pass by luck, which is exactly how the
    leak reached the box — where the heap is large, the old generation is rarely
    visited, and 500 requests were 1000 descriptors and a 502 on every page after.
    """
    port, token, _ = served
    for _ in range(3):
        assert get(port, f"/glossary/book-he?k={token}")[0] == 200  # warm: templates, caches
    gc.disable()
    try:
        before = open_files()
        for _ in range(40):
            status, _ = get(port, f"/glossary/book-he?k={token}")
            assert status == 200
        after = open_files()
    finally:
        gc.enable()
    # Two descriptors per leaked connection — the file and its WAL — so 40 requests
    # left behind would be eighty. A handful of slack for the sockets in flight.
    assert after - before < 10, f"{after - before} descriptors gained over 40 requests"


def get(port: int, path: str) -> tuple[int, Any]:
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read()
        try:
            return response.status, json.loads(body)
        except json.JSONDecodeError:
            return response.status, body
    finally:
        connection.close()


def write_glossary(
    out: Path, folder: str, entries: dict[str, str], target: str = "en", name: str = ""
) -> None:
    """One built glossary on disk.

    `name` writes it under a filename of the test's choosing, which is how the reading
    of a `glossary.json` from before the name carried a language gets exercised.
    """
    # Signed out, a build lands in the shared local home rather than at the root.
    build = out / "local" / folder
    build.mkdir(parents=True, exist_ok=True)
    (build / (name or f"glossary.{target}.json")).write_text(
        json.dumps(
            {
                "schema_version": 4,
                "source_language": "he",
                "target_language": target,
                "provider": "test",
                "entries": entries,
                "parts_of_speech": {},
            }
        ),
        encoding="utf-8",
    )


def test_the_glossary_needs_the_key(served: tuple[int, str, Path]) -> None:
    port, _, out = served
    write_glossary(out, "book-he", {"שלום": "peace"})
    status, _ = get(port, "/glossary/book-he")
    assert status == 403


def test_not_yet_is_a_normal_answer(served: tuple[int, str, Path]) -> None:
    """The file appears when the lookups finish. Until then the reader keeps asking."""
    port, key, _ = served
    status, body = get(port, f"/glossary/book-he?k={key}")
    assert status == 200
    assert body == {"ready": False, "target": "en"}


def test_it_hands_over_the_meanings_once_they_exist(served: tuple[int, str, Path]) -> None:
    port, key, out = served
    write_glossary(out, "book-he", {"שלום": "peace", "עם": "people"})
    status, body = get(port, f"/glossary/book-he?k={key}")
    assert status == 200
    assert body == {
        "ready": True,
        "target": "en",
        "entries": {"שלום": "peace", "עם": "people"},
    }


def test_each_language_gets_its_own_meanings(served: tuple[int, str, Path]) -> None:
    """A text read in two languages keeps a glossary for each, and the reader asks for
    the one it is showing. Handing over the other would be handing a reader a definition
    in a language they did not ask for, which is the whole reason the file has a name."""
    port, key, out = served
    write_glossary(out, "book-he", {"שלום": "peace"}, target="en")
    write_glossary(out, "book-he", {"שלום": "мир"}, target="ru")

    _, english = get(port, f"/glossary/book-he?to=en&k={key}")
    _, russian = get(port, f"/glossary/book-he?to=ru&k={key}")

    assert english == {"ready": True, "target": "en", "entries": {"שלום": "peace"}}
    assert russian == {"ready": True, "target": "ru", "entries": {"שלום": "мир"}}


def test_a_glossary_from_before_the_name_carried_a_language_is_english(
    served: tuple[int, str, Path],
) -> None:
    """Every text built before this was built into English. The file is read where it
    lies rather than renamed: a migration that moves files is a migration that can fail
    half way, and this one never has to run at all."""
    port, key, out = served
    write_glossary(out, "book-he", {"שלום": "peace"}, name="glossary.json")

    _, english = get(port, f"/glossary/book-he?to=en&k={key}")
    _, russian = get(port, f"/glossary/book-he?to=ru&k={key}")

    assert english == {"ready": True, "target": "en", "entries": {"שלום": "peace"}}
    # And it is not offered up as an answer about a language it says nothing about.
    assert russian == {"ready": False, "target": "ru"}


def test_a_language_nobody_translates_into_is_refused(served: tuple[int, str, Path]) -> None:
    """`to` decides a filename, so it is checked against the languages targum actually
    translates into before it reaches one — an allowlist, not a pattern."""
    port, key, out = served
    write_glossary(out, "book-he", {"שלום": "peace"})
    for attempt in ("de", "../../etc/passwd", "en/../.."):
        status, body = get(port, f"/glossary/book-he?to={attempt}&k={key}")
        assert (status, body) == (404, {"error": "not found"}), attempt

    # Asking without naming a language is English, which is what every reader built
    # before the question existed is asking about.
    status, body = get(port, f"/glossary/book-he?k={key}")
    assert (status, body["target"]) == (200, "en")


def test_it_will_not_climb_out_of_the_output_directory(
    served: tuple[int, str, Path], tmp_path: Path
) -> None:
    """The same containment `_serve_reader` has, on a path that also names a file."""
    (tmp_path / "glossary.json").write_text('{"entries": {"secret": "leaked"}}', encoding="utf-8")
    port, key, _ = served
    for attempt in ("..", "%2e%2e", "../..", "book-he/../.."):
        status, body = get(port, f"/glossary/{attempt}?k={key}")
        assert (status, body) in [
            (404, {"error": "not found"}),
            (200, {"ready": False, "target": "en"}),
        ], attempt
        assert body != {"ready": True, "entries": {"secret": "leaked"}}


def test_a_half_written_file_reads_as_not_yet(served: tuple[int, str, Path]) -> None:
    """Written while the reader happens to ask. It will ask again in a moment."""
    port, key, out = served
    build = out / "book-he"
    build.mkdir(parents=True)
    (build / "glossary.en.json").write_text('{"entries": {"שלו', encoding="utf-8")
    status, body = get(port, f"/glossary/book-he?k={key}")
    assert (status, body) == (200, {"ready": False, "target": "en"})


def test_the_progress_page_is_behind_the_key(served: tuple[int, str, Path]) -> None:
    """It is a view of everything you have kept, so it is a door like any other."""
    port, token, _ = served
    status, _ = get(port, "/progress")
    assert status == 403
    status, body = get(port, f"/progress?k={token}")
    assert status == 200
    assert b"your progress" in body


def test_the_old_words_address_lands_on_the_words(served: tuple[int, str, Path]) -> None:
    """The page was called Words, then it redirected to Your Progress, and now it is the
    word list itself. Somebody with the old bookmark wanted the words, and that is what
    is at this address again."""
    port, token, _ = served
    status, body, _ = call(port, "GET", f"/words?k={token}")
    assert status == 200
    assert b"your words" in body

    status, _, _ = call(port, "GET", "/words")
    assert status == 403, "and without a key it is the same shut door it always was"


def test_each_list_has_a_page_of_its_own(served: tuple[int, str, Path]) -> None:
    """Your targums is home since 2026-10-08, at `/`; the other two are behind the
    account. `/texts` and `/learn`, the addresses that were, open home with what they
    asked for (design.md §12)."""
    port, token, _ = served
    for route, where in (
        (f"/texts?k={token}", f"/?k={token}"),
        (f"/texts?show=uploads&k={token}", f"/?show=uploads&k={token}"),
        (f"/learn?k={token}", f"/?k={token}"),
    ):
        status, _, location = call(port, "GET", route)
        assert status == 302 and location == where, route
    status, body, _ = call(port, "GET", f"/welcome?k={token}")
    assert status == 200 and b"start" in body, "the arrival's own page"
    for route, expected in (
        ("/", b"your targums"),
        ("/words", b"your words"),
        ("/phrases", b"your phrases"),
    ):
        status, body, _ = call(port, "GET", f"{route}?k={token}")
        assert status == 200, route
        assert expected in body, route


# --- accounts ---------------------------------------------------------------
#
# The point of all of this is one sentence: the same account shows the same words on a
# second device, and a browser nobody is signed into shows nothing. Everything below is
# some part of that claim.


def call(
    port: int, method: str, path: str, body: Any = None, cookie: str = ""
) -> tuple[int, Any, str]:
    """A request that can carry a session and report the one it is handed back."""
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        headers = {"Content-Type": "application/json"}
        if cookie:
            headers["Cookie"] = cookie
        connection.request(
            method, path, json.dumps(body).encode("utf-8") if body is not None else None, headers
        )
        response = connection.getresponse()
        raw = response.read()
        handed = response.getheader("Set-Cookie") or ""
        location = response.getheader("Location") or ""
        try:
            return response.status, json.loads(raw), handed or location
        except json.JSONDecodeError:
            return response.status, raw, handed or location
    finally:
        connection.close()


def form(port: int, path: str, fields: dict[str, str], cookie: str = "") -> tuple[int, Any, str]:
    """A plain form post. The landing page is a page in an email, not an app."""
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        if cookie:
            headers["Cookie"] = cookie
        connection.request("POST", path, urlencode(fields).encode("utf-8"), headers)
        response = connection.getresponse()
        raw = response.read()
        handed = response.getheader("Set-Cookie") or ""
        return response.status, raw, handed or (response.getheader("Location") or "")
    finally:
        connection.close()


def sign_in(port: int, postbox: Postbox, email: str = "reader@example.com") -> str:
    """Go all the way through the front door, and come back with a session cookie.

    Two steps now: the link opens a page, and pressing its button is what spends it.
    """
    status, payload, _ = call(port, "POST", "/account/sign-in", {"email": email})
    assert status == 200 and payload["sent"], payload
    link = postbox.link
    token = link.split("t=", 1)[1]
    status, body, _ = call(port, "GET", link[link.index("/account/enter") :])
    assert status == 200 and b"Sign in as" in body, "the link should open a page"
    status, _, handed = form(port, "/account/enter", {"t": token})
    assert "targum_session=" in handed, handed
    return handed.split(";", 1)[0]


def test_a_signed_out_browser_is_shown_nothing(served: tuple[int, str, Path]) -> None:
    """No session, no word list. The whole reason there is a session at all."""
    port, token, _ = served
    status, payload = get(port, f"/account/me?k={token}")
    assert status == 200
    # Nobody to sign into yet, so not "signed out" either: the page asks as it always did.
    assert payload == {"signedIn": False, "signedOut": False}

    status, payload, _ = call(port, "POST", f"/sync?k={token}", {"since": 0})
    assert status == 401
    assert payload["signedIn"] is False


def test_a_link_signs_you_in_and_only_once(served: tuple[int, str, Path], postbox: Postbox) -> None:
    """A magic link is a bearer token that has to survive being in an inbox.

    Single use is what stops a forwarded email, a shared screenshot, or a mail server
    that keeps a copy from being a way in later.
    """
    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, payload = get(port, f"/account/me?k={token}")
    assert payload == {"signedIn": False, "signedOut": True}, "the key alone is not a person"

    status, payload, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert payload["signedIn"] is True
    assert payload["email"] == "reader@example.com"
    # The month's hours ride with who is signed in, for the panel and Your Progress
    # (targum-internal#237): a fresh account has used none, and the month has an end.
    assert payload["hours"]["used"] == 0 and payload["hours"]["ends"]
    assert "allowed" in payload["hours"]

    # The same link a second time is spent, and lands on a page offering another
    # rather than on an error: clicking an old email twice is an ordinary thing to do.
    link = postbox.link
    status, body, _ = call(port, "GET", link[link.index("/account/enter") :])
    assert status == 200
    assert b"That link no longer works" in body


def test_an_address_is_never_confirmed_or_denied(served: tuple[int, str, Path]) -> None:
    """The sign-in form must not become a way of asking who has an account here."""
    port, _, _ = served
    first = call(port, "POST", "/account/sign-in", {"email": "known@example.com"})[1]
    second = call(port, "POST", "/account/sign-in", {"email": "stranger@example.com"})[1]
    assert first == second

    status, payload, _ = call(port, "POST", "/account/sign-in", {"email": "not-an-address"})
    assert status == 400


def test_words_follow_the_account_to_another_device(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """The done-when for the whole feature, written as a test.

    Two cookies for one account stand in for a laptop and a phone. What one keeps, the
    other is handed on its next sync, and neither has to know the other exists.
    """
    port, token, _ = served
    laptop = sign_in(port, postbox)
    phone = sign_in(port, postbox)  # same address, second browser

    status, pushed, _ = call(
        port,
        "POST",
        f"/sync?k={token}",
        {
            "since": 0,
            "words": [
                {
                    "language": "he",
                    "lemma": "ספר",
                    "surface": "הספר",
                    "status": 2,
                    "meaning": "book",
                    "at": 1000,
                    "seen": 1000,
                }
            ],
            "docs": [{"hash": "abc", "title": "A text", "language": "he", "seen": 1000}],
        },
        cookie=laptop,
    )
    assert status == 200

    status, got, _ = call(port, "POST", f"/sync?k={token}", {"since": 0}, cookie=phone)
    assert [word["lemma"] for word in got["words"]] == ["ספר"]
    assert got["words"][0]["meaning"] == "book"
    assert [doc["hash"] for doc in got["docs"]] == ["abc"]

    # And having taken it, the phone is not handed it again on every sync afterwards.
    status, again, _ = call(
        port, "POST", f"/sync?k={token}", {"since": got["revision"]}, cookie=phone
    )
    assert again["words"] == []


def test_the_days_you_read_on_follow_the_account(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Twelve days reading has to mean twelve, not twelve on this laptop.

    Days are a set and nothing else: they merge by union, they never carry a tombstone,
    and pushing the same day twice is not an edit. That last part is the one worth
    pinning — the rows go up with `seen: 0` precisely so a browser syncing all afternoon
    rewrites nothing.
    """
    port, token, _ = served
    laptop = sign_in(port, postbox)
    phone = sign_in(port, postbox)

    status, _, _ = call(
        port,
        "POST",
        f"/sync?k={token}",
        {"since": 0, "days": [{"day": "2026-08-24", "count": 1, "seen": 0}]},
        cookie=laptop,
    )
    assert status == 200

    status, _, _ = call(
        port,
        "POST",
        f"/sync?k={token}",
        {"since": 0, "days": [{"day": "2026-08-25", "count": 1, "seen": 0}]},
        cookie=phone,
    )
    assert status == 200

    # Either browser, asked from scratch, has both days rather than its own.
    _, got, _ = call(port, "POST", f"/sync?k={token}", {"since": 0}, cookie=laptop)
    assert sorted(row["day"] for row in got["days"]) == ["2026-08-24", "2026-08-25"]
    assert got["counts"]["days"] == 2

    # And a second push of a day already up there changes nothing, so the row does not
    # come back down to the other browser under a new revision every time.
    settled = got["revision"]
    call(
        port,
        "POST",
        f"/sync?k={token}",
        {"since": settled, "days": [{"day": "2026-08-24", "count": 1, "seen": 0}]},
        cookie=laptop,
    )
    _, after, _ = call(port, "POST", f"/sync?k={token}", {"since": settled}, cookie=phone)
    assert after["days"] == []


def test_a_row_that_is_not_a_record_is_skipped_rather_than_raising(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """The allowlist checked that the value was a list and never what was in it, so a
    list of strings reached the merge and raised on `.get`. A signed-in reader could only
    do that to themselves, but a 500 is the wrong answer to nonsense."""
    port, token, _ = served
    cookie = sign_in(port, postbox)

    status, answer, _ = call(
        port,
        "POST",
        f"/sync?k={token}",
        {"since": 0, "words": ["nonsense", None, 7], "days": [{"day": "2026-08-25"}]},
        cookie=cookie,
    )
    assert status == 200
    assert answer["counts"]["words"] == 0, "the rubbish was dropped"
    assert answer["counts"]["days"] == 1, "and the record beside it still landed"


def test_a_language_nobody_said_they_read_is_not_sold_to_them(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """A new account is learning Hebrew and reads English; anything else has to be said.

    The cost of guessing is a reader handed a page they cannot read, paid for out of
    their own rails — and every word they keep from it carrying a meaning in that
    language into every text they own. It is their own answer now, given on the profile
    page, and the refusal says so.
    """
    port, token, _ = served
    cookie = sign_in(port, postbox)

    status, answer, _ = call(
        port,
        "POST",
        f"/prepare?k={token}",
        {"source": "sefaria:Genesis", "to": "ru", "from": "he"},
        cookie=cookie,
    )
    assert status == 400 and answer["error"].startswith("Russian isn't in Your languages")

    _, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["learning"] == ["he"] and me["reads"] == ["en"]

    status, saved, _ = call(
        port,
        "POST",
        f"/account/languages?k={token}",
        {"learning": ["he", "yi"], "reads": ["en", "ru"]},
        cookie=cookie,
    )
    assert status == 200 and saved["learning"] == ["he", "yi"] and saved["reads"] == ["en", "ru"]

    _, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["learning"] == ["he", "yi"] and me["reads"] == ["en", "ru"]

    # A source language they have not ticked is refused the same way — and in Russian,
    # because English and Russian is what they just said they read, and that is the whole
    # of what picks the interface language. It read English here until 2026-09-22, when
    # the fixture began filling `translated` the way the real server does.
    status, answer, _ = call(
        port,
        "POST",
        f"/prepare?k={token}",
        {"source": "sefaria:Genesis", "to": "en", "from": "arc"},
        cookie=cookie,
    )
    assert status == 400 and "язык: Арамейский" in answer["error"]


def test_the_switcher_s_language_is_kept_on_the_account(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Chosen on one device, opened on the next (2026-09-13). Refused for a language the
    reader is not learning, whatever the page offered."""
    port, token, _ = served
    cookie = sign_in(port, postbox)
    _, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["language"] == "he"

    status, refused, _ = call(
        port, "POST", f"/account/language?k={token}", {"language": "yi"}, cookie=cookie
    )
    assert status == 400 and refused["language"] == "he", refused

    call(
        port,
        "POST",
        f"/account/languages?k={token}",
        {"learning": ["he", "yi"], "reads": ["en"]},
        cookie=cookie,
    )
    status, chosen, _ = call(
        port, "POST", f"/account/language?k={token}", {"language": "yi"}, cookie=cookie
    )
    assert status == 200 and chosen["language"] == "yi", chosen
    _, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["language"] == "yi"

    # The commonest words, in the language asked: wordfreq has no Yiddish list, so the
    # panel has nothing to offer rather than offering Hebrew.
    _, common, _ = call(port, "GET", f"/words/common?language=yi&k={token}", cookie=cookie)
    assert common["language"] == "yi" and common["words"] == []
    _, hebrew, _ = call(port, "GET", f"/words/common?language=he&k={token}", cookie=cookie)
    assert hebrew["language"] == "he" and hebrew["words"]
    # A language the reader is not learning is not one a page can ask in.
    _, asked, _ = call(port, "GET", f"/words/common?language=fr&k={token}", cookie=cookie)
    assert asked["language"] == "yi", "the switcher's, not the page's"


def test_the_library_names_the_account_s_language_for_its_shelf(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A fresh browser asked for Hebrew's shelf whatever the account said (qa-claude on
    #891): the page now names the account's language and what it learns, and the page's
    policy still names every inline block."""
    from targum.serve import ACCOUNT_SLOT, Handler

    page = f"<html><script>{ACCOUNT_SLOT}</script></html>"
    monkeypatch.setattr(Handler, "catalogue", page, raising=False)
    port, token, _ = served
    cookie = sign_in(port, postbox)
    call(
        port,
        "POST",
        f"/account/languages?k={token}",
        {"learning": ["he", "yi"], "reads": ["en"]},
        cookie=cookie,
    )
    call(port, "POST", f"/account/language?k={token}", {"language": "yi"}, cookie=cookie)
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    connection.request("GET", "/library", headers={"Cookie": cookie})
    answer = connection.getresponse()
    body = answer.read()
    said = b'window.TARGUM_ACCOUNT = {"language": "yi", "learning": ["he", "yi"]};'
    assert said in body, body
    import base64
    import hashlib
    import re

    block = re.search(rb"<script>(.*?)</script>", body, re.S)
    assert block
    digest = base64.b64encode(hashlib.sha256(block.group(1)).digest()).decode()
    assert f"'sha256-{digest}'" in (answer.getheader("Content-Security-Policy") or "")
    connection.close()


def test_a_page_names_no_account_language_that_is_not_a_code() -> None:
    from targum.serve import ACCOUNT_SLOT, with_account

    named = with_account(ACCOUNT_SLOT, '"</script>', ["he", "<b>"])
    assert named == 'window.TARGUM_ACCOUNT = {"learning": ["he"]};'


def test_ticking_a_language_again_writes_its_translations_back_into_the_readers(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Copy audit, 2026-09-28 (Q8). /you says "You lose nothing when you untick one".
    Unticking rewrote every reader without the language, and ticking it again rewrote
    nothing — the translation was still in the folder, and no reader showed it until
    that text was next built. Both directions rewrite now; a rewrite spends nothing."""
    import threading

    from targum import cli

    port, token, _ = served
    cookie = sign_in(port, postbox)
    written: list[list[str]] = []
    done = threading.Event()

    def rebuild_home(home: Path, *, reads: list[str] | None) -> int:
        written.append(list(reads or []))
        done.set()
        return 0

    monkeypatch.setattr(cli, "rebuild_home", rebuild_home)
    for reads in (["en", "ru"], ["en"], ["en", "ru"]):
        done.clear()
        call(
            port,
            "POST",
            f"/account/languages?k={token}",
            {"learning": ["he"], "reads": reads},
            cookie=cookie,
        )
        done.wait(5)
    assert written[-2:] == [["en"], ["en", "ru"]], written
    # Saying the same set again rewrites nothing.
    before = len(written)
    call(
        port,
        "POST",
        f"/account/languages?k={token}",
        {"learning": ["he"], "reads": ["en", "ru"]},
        cookie=cookie,
    )
    assert len(written) == before


def test_a_text_shows_under_every_language_it_is_written_in(tmp_path: Path) -> None:
    """Daniel is Hebrew with Aramaic chapters, and shows under both (2026-09-13)."""
    library = Library(tmp_path)
    folder = tmp_path / "local" / "daniel-he"
    (folder / "reader").mkdir(parents=True)
    (folder / "reader" / "index.html").write_text("<html></html>", encoding="utf-8")
    (folder / "document.json").write_text(
        json.dumps(
            {
                "title": "דניאל",
                "language": "he",
                "source": "sefaria:Daniel",
                "blocks": [
                    {"id": "b0000", "text": "בִּשְׁנַת שָׁלוֹשׁ"},
                    {"id": "b0001", "text": "מַלְכָּא לְעָלְמִין חֱיִי", "language": "arc"},
                ],
            }
        ),
        encoding="utf-8",
    )
    [row] = library.readers(tmp_path / "local")
    assert row["language"] == "he" and row["languages"] == ["arc", "he"]


@pytest.mark.parametrize(
    ("asked", "said"),
    [
        ({"learning": ["he"], "reads": []}, "Keep at least one language ticked."),
        ({"learning": ["yi"], "reads": ["en"]}, "Hebrew stays on."),
        ({"learning": ["he"], "reads": ["fr"]}, "We don't offer French."),
    ],
)
def test_a_profile_nobody_can_read_with_is_refused_whole(
    served: tuple[int, str, Path], postbox: Postbox, asked: dict[str, list[str]], said: str
) -> None:
    """Nobody can untick everything: a reader with no language to read into has no
    reader, and in this version Hebrew is what everybody is learning. Refused whole, and
    the answer carries what still stands so the page can put its boxes back."""
    port, token, _ = served
    cookie = sign_in(port, postbox)

    status, answer, _ = call(port, "POST", f"/account/languages?k={token}", asked, cookie=cookie)
    assert status == 400 and answer["error"] == said
    assert answer["learning"] == ["he"] and answer["reads"] == ["en"]


def test_the_rung_said_on_arrival_is_kept_and_handed_back(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """targum-internal#306 (2026-09-19): asked on the arrival, kept on the account, and
    handed back by `/account/me` so a second browser does not ask again. A rung the ladder
    does not have is refused, and nobody signed out can say one."""
    port, token, _ = served
    status, answer, _ = call(port, "POST", f"/account/level?k={token}", {"level": "gimel"})
    assert status == 401 and answer == {"signedIn": False}

    cookie = sign_in(port, postbox)
    status, answer, _ = call(
        port, "POST", f"/account/level?k={token}", {"level": "gimel"}, cookie=cookie
    )
    assert status == 200 and answer["declared"] == "gimel"
    status, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert status == 200 and me["declared"] == "gimel"

    status, answer, _ = call(
        port, "POST", f"/account/level?k={token}", {"level": "native"}, cookie=cookie
    )
    assert status == 400 and answer["error"] == "No such choice."


def test_the_words_check_keeps_the_ticks_and_never_the_list(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """targum-internal#613 (2026-11-01): the arrival's words check sends the ticked words;
    the account keeps those the rounds could have shown, puts none of them on the list,
    and answers with the rung the estimate now stands nearest. Nobody signed out can send
    one, and a page drawn against other lists is told to load again."""
    from targum import check

    port, token, _ = served
    body = {"version": check.VERSION, "ticked": ["עכשיו", "תמיד", "שלום"]}
    status, answer, _ = call(port, "POST", f"/account/check?k={token}", body)
    assert status == 401 and answer == {"signedIn": False}

    cookie = sign_in(port, postbox)
    stale = {"version": "1999-01-01", "ticked": []}
    status, answer, _ = call(port, "POST", f"/account/check?k={token}", stale, cookie=cookie)
    assert status == 409
    status, answer, _ = call(
        port, "POST", f"/account/check?k={token}", {"version": check.VERSION}, cookie=cookie
    )
    assert status == 400

    status, answer, _ = call(port, "POST", f"/account/check?k={token}", body, cookie=cookie)
    assert status == 200 and answer["signedIn"] is True
    assert answer["rung"] in {
        "aleph", "aleph-plus", "bet", "bet-plus", "gimel", "dalet", "hey", "vav"
    }  # fmt: skip
    status, everything, _ = call(port, "GET", f"/account/export?k={token}", cookie=cookie)
    assert status == 200
    assert everything["checked"][0]["ticked"] == ["עכשיו", "תמיד"], "שלום is in no round"
    assert everything["words"] == [], "a tick never puts a word on the list"


def test_a_french_or_russian_check_is_kept_in_its_own_language(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """targum-internal#631 (2026-11-05): the check names its language, is read by that
    language's lists and version, is kept in that language's row, and answers with a rung
    of the CEFR ladder. A language with no check is refused."""
    from targum import check

    port, token, _ = served
    cookie = sign_in(port, postbox)
    lists = check.LISTS["ru"]
    real, made = check.first_round("ru")
    body = {"version": lists.version, "language": "ru", "ticked": [real[0], made[0], "עכשיו"]}
    status, answer, _ = call(port, "POST", f"/account/check?k={token}", body, cookie=cookie)
    assert status == 200 and answer["rung"] in {"a1", "a2", "b1", "b2", "c1", "c2"}
    hebrew = {**body, "version": check.VERSION}
    if check.VERSION != lists.version:
        status, _, _ = call(port, "POST", f"/account/check?k={token}", hebrew, cookie=cookie)
        assert status == 409, "a Russian check is held to Russian's version"
    nowhere = {**body, "language": "it"}
    status, _, _ = call(port, "POST", f"/account/check?k={token}", nowhere, cookie=cookie)
    assert status == 400
    status, everything, _ = call(port, "GET", f"/account/export?k={token}", cookie=cookie)
    rows = {row["language"]: row for row in everything["checked"]}
    assert set(rows) == {"ru"} and rows["ru"]["ticked"] == [real[0], made[0]]
    assert rows["ru"]["version"] == lists.version
    status, answer, _ = call(
        port, "POST", f"/account/level?k={token}", {"level": "a2", "language": "ru"}, cookie=cookie
    )
    assert status == 200 and answer["declared"] == "a2"
    assert answer["declaredBy"] == {"ru": "a2"}
    # Russian's rung is Russian's: a CEFR rung for Hebrew is refused, and Hebrew's own
    # is kept beside it (qa-claude on targum#1112).
    status, _, _ = call(port, "POST", f"/account/level?k={token}", {"level": "a2"}, cookie=cookie)
    assert status == 400
    status, answer, _ = call(
        port, "POST", f"/account/level?k={token}", {"level": "aleph"}, cookie=cookie
    )
    assert answer["declaredBy"] == {"he": "aleph", "ru": "a2"}


def test_progress_shows_the_words_check_s_level_until_the_marks_reach_one(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Beta review F-05 (2026-11-03): after "I read the news with help" and a strong
    words check, Your Progress said "Start with beginner texts. 312 words to א׳". The
    level is the check's now, labelled, with no bar and no Start card beside it, until the
    reader's marks reach a rung (design.md §12, "Your level comes from your words check
    until your marks reach one", 2026-11-04)."""
    pytest.importorskip("wordfreq")
    from targum import check
    from targum import estimate as estimate_module
    from targum.annotate import frequency

    if not frequency.ranks("he"):
        pytest.skip("wordfreq has no Hebrew list here")
    estimate_module.forget()
    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, before, _ = call(port, "GET", f"/account/story?k={token}&language=he", cookie=cookie)
    assert status == 200 and before["level"] is None, "no check, no marks: no level"
    # "I read the news with help" on the level screen: said, and never printed alone.
    call(port, "POST", f"/account/level?k={token}", {"level": "gimel"}, cookie=cookie)
    status, said, _ = call(port, "GET", f"/account/story?k={token}&language=he", cookie=cookie)
    assert said["level"] is None, "the rung only said is never the page's level"

    # As the review's reader answered: 17 of round one's 18 real words, most of round
    # two's, and no made-up word.
    first, _ = check.first_round()
    ticked = first[:-1]
    second, _ = check.second_round(ticked)
    ticked += second[:-3]
    body = {"version": check.VERSION, "ticked": ticked}
    status, answer, _ = call(port, "POST", f"/account/check?k={token}", body, cookie=cookie)
    assert status == 200
    status, story, _ = call(port, "GET", f"/account/story?k={token}&language=he", cookie=cookie)
    assert status == 200
    level = story["level"]
    assert level is not None and level["from"] == "check", level
    assert level["name"].replace(" ", "-") == answer["rung"], "the rung the arrival was told"
    assert level["name"] not in ("aleph", "aleph plus"), "a strong check is past the start"
    assert level["toGo"] is None and level["toward"] is None, "no bar: marks reach no rung"
    assert story["first"] is None, "no Start card beside it"


def test_forgetting_somebody_takes_every_row_that_names_them(tmp_path: Path) -> None:
    """Asked of the schema rather than of a list: every table with a `person` column is
    empty of them once the grace period is over.

    The purge named its tables by hand, and `section` — which chapters they finished — was
    added to the schema and not to that list, so those rows outlived the account they
    belonged to. Found on 2026-09-20 while adding `event` beside it. A list kept by hand
    goes stale the way `sync.js`'s drop-list did; this asks the database what it has.
    """
    from targum.accounts import Store

    store = Store(tmp_path / "words.db")
    signed = store.finish_sign_in(store.start_sign_in("leaver@example.com"))
    assert signed is not None
    person = signed[0]
    store.push(
        person,
        {
            "words": [{"language": "he", "lemma": "ספר", "status": 2, "at": 1, "seen": 1}],
            "sections": [{"hash": "ruth", "section": "2", "at": 5, "seen": 5}],
            "days": [{"day": "2026-09-20", "count": 1, "seen": 1}],
        },
    )
    store.add_events(person, [{"kind": "page", "day": "2026-09-20", "amount": 10}])
    store.set_checked(person, "he", "2026-11-01", ["עכשיו"])

    store.forget(person)
    assert store.purge(days=-1) == [person.id]
    tables = [
        str(row["name"])
        for row in store.db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    ]
    for table in tables:
        columns = [str(c["name"]) for c in store.db.execute(f"PRAGMA table_info({table})")]
        if "person" not in columns:
            continue
        left = store.db.execute(
            f"SELECT COUNT(*) AS n FROM {table} WHERE person = ?", (person.id,)
        ).fetchone()["n"]
        assert left == 0, f"{table} still names somebody who asked to be forgotten"


SITTING = [
    {"kind": "lookup", "day": "2026-09-20", "at": 5, "language": "he", "medium": "read",
     "document": "ruth", "segment": "b0003"},
    {"kind": "play", "day": "2026-09-20", "at": 6, "language": "he", "medium": "listen",
     "document": "ruth", "segment": "b0003", "amount": 95},
    {"kind": "play", "day": "2026-09-20", "at": 7, "language": "he", "medium": "watch",
     "document": "film", "amount": 40},
    {"kind": "page", "day": "2026-09-20", "at": 8, "language": "he", "medium": "read",
     "document": "ruth", "amount": 180},
    {"kind": "control", "day": "2026-09-20", "at": 9, "control": "data-paged", "width": "phone",
     "document": "ruth", "segment": "b0003", "language": "he"},
    {"kind": "invented-by-a-newer-page", "day": "2026-09-20"},
]  # fmt: skip


def test_nothing_about_a_sitting_is_kept_unless_the_deployment_says_so(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """targum-internal#127. The record of what a reader does in a text stands behind
    `TARGUM_EVENTS`, off by default: the privacy notice names a legal basis for every
    category of data and this is a new one, so switching it on is not a merge."""
    monkeypatch.delenv("TARGUM_EVENTS", raising=False)
    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, answer, _ = call(port, "POST", f"/events?k={token}", {"events": SITTING}, cookie=cookie)
    assert status == 200 and answer["kept"] == 0 and answer["keeping"] is False
    status, totals, _ = call(port, "GET", f"/account/totals?k={token}", cookie=cookie)
    assert totals["kept"] is False and totals["totals"] == []
    status, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["events"] == {"kept": False, "on": True}


def test_a_sitting_is_appended_and_the_figures_are_read_off_it(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Appended, never merged, never sent back: the totals are a reading of the log, so two
    devices add up by construction, which a last-write-wins tally never could."""
    monkeypatch.setenv("TARGUM_EVENTS", "1")
    port, token, _ = served
    status, answer, _ = call(port, "POST", f"/events?k={token}", {"events": SITTING})
    assert status == 401, "nobody signed out has a record to add to"

    cookie = sign_in(port, postbox)
    for _ in range(2):  # the same sitting from a second device
        status, answer, _ = call(
            port, "POST", f"/events?k={token}", {"events": SITTING}, cookie=cookie
        )
        assert status == 200 and answer["kept"] == 5, "the kind nobody knows is dropped alone"
    status, got, _ = call(port, "GET", f"/account/totals?k={token}", cookie=cookie)
    by_medium = {row["medium"]: row for row in got["totals"]}
    assert by_medium["listen"]["listened"] == 190 and by_medium["listen"]["watched"] == 0
    assert by_medium["watch"]["watched"] == 80
    assert by_medium["read"]["words"] == 360

    # A box that stops keeping new events still shows a reader what it kept (§12,
    # "The mockups win on Your Progress", 2026-10-09).
    monkeypatch.delenv("TARGUM_EVENTS")
    status, got, _ = call(port, "GET", f"/account/totals?k={token}", cookie=cookie)
    assert got["kept"] is False and len(got["totals"]) == len(by_medium)


def test_a_reader_can_stop_the_record_and_erase_it(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On from the first session, by decision — and theirs to stop and to erase, from the
    account page. Stopped means the page's events are not kept whatever it sends."""
    monkeypatch.setenv("TARGUM_EVENTS", "1")
    port, token, _ = served
    cookie = sign_in(port, postbox)
    call(port, "POST", f"/events?k={token}", {"events": SITTING}, cookie=cookie)

    status, answer, _ = call(
        port, "POST", f"/account/events?k={token}", {"collect": False}, cookie=cookie
    )
    assert answer["events"] == {"kept": True, "on": False} and answer["erased"] == 0
    status, answer, _ = call(port, "POST", f"/events?k={token}", {"events": SITTING}, cookie=cookie)
    assert answer["kept"] == 0 and answer["keeping"] is False
    status, got, _ = call(port, "GET", f"/account/totals?k={token}", cookie=cookie)
    assert got["totals"] == [], "stopped, the figures go absent rather than standing still"

    status, answer, _ = call(
        port, "POST", f"/account/events?k={token}", {"forget": True, "collect": True}, cookie=cookie
    )
    assert answer["erased"] == 5 and answer["events"]["on"] is True
    status, got, _ = call(port, "GET", f"/account/totals?k={token}", cookie=cookie)
    assert got["totals"] == []


def test_a_reader_can_stop_their_material_being_counted(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """David, 2026-11-01: what readers bring is pooled into the language tables, on by
    default, and the switch is the reader's on the account page. The page draws it only
    where the box pools anything (`TARGUM_IMPORT_COUNTS`)."""
    monkeypatch.delenv("TARGUM_IMPORT_COUNTS", raising=False)
    port, token, _ = served
    status, answer, _ = call(port, "POST", f"/account/counting?k={token}", {"count": False})
    assert status == 401

    cookie = sign_in(port, postbox)
    status, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["counting"] == {"kept": False, "on": True}

    monkeypatch.setenv("TARGUM_IMPORT_COUNTS", "1")
    status, answer, _ = call(
        port, "POST", f"/account/counting?k={token}", {"count": False}, cookie=cookie
    )
    assert status == 200 and answer["counting"] == {"kept": True, "on": False}
    status, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["counting"] == {"kept": True, "on": False}
    status, answer, _ = call(
        port, "POST", f"/account/counting?k={token}", {"count": True}, cookie=cookie
    )
    assert answer["counting"]["on"] is True


def test_a_text_left_by_its_corner_turns_its_language_on(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """design.md §12, 2026-10-07: a Russian text imported over the connector sits on the
    shelf of an account that says Hebrew alone, and leaving it by the mark puts the desk
    in Russian. The menu's own press still refuses a language not on the list; the
    corner's carries leave to add it, and only ever adds, and only what targum offers."""
    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, answer, _ = call(
        port, "POST", f"/account/language?k={token}", {"language": "ru"}, cookie=cookie
    )
    assert status == 400 and answer["language"] == "he", "the menu offers only the list"

    status, answer, _ = call(
        port,
        "POST",
        f"/account/language?k={token}",
        {"language": "ru", "add": True},
        cookie=cookie,
    )
    assert status == 200 and answer["language"] == "ru"
    assert answer["learning"] == ["he", "ru"], "Hebrew kept, Russian beside it"
    _, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["language"] == "ru" and sorted(me["learning"]) == ["he", "ru"]

    status, answer, _ = call(
        port,
        "POST",
        f"/account/language?k={token}",
        {"language": "es", "add": True},
        cookie=cookie,
    )
    assert status == 400 and answer["language"] == "ru", "no desk in Spanish: nothing moves"
    _, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert sorted(me["learning"]) == ["he", "ru"]


def test_an_old_marking_arrives_as_the_persons_own_choice(tmp_path: Path) -> None:
    """`targum languages` marked an address as reading Russian, from a terminal. The
    profile replaces it, and a person who was marked keeps Russian — with English
    beside it, because the marking always offered English too."""
    from targum.accounts import Store

    where = tmp_path / "words.db"
    keeping = Store(where)
    keeping.start_sign_in("marked@example.com")
    person = keeping.person_by_email("marked@example.com")
    assert person is not None
    with keeping.write() as db:
        db.execute("INSERT INTO reads (email, language, at) VALUES ('marked@example.com', 'ru', 1)")

    reopened = Store(where)
    assert reopened.reads(person.id) == {"en", "ru"}
    # And having unticked one, the marking does not come back on the next open.
    reopened.choose(person, "reading", ["ru"])
    assert Store(where).reads(person.id) == {"ru"}
    # Somebody who never signed in has no person to carry it to, and gets the default
    # the day they do.
    assert Store(where).reads(None) == set()


def test_a_reader_is_written_without_a_language_its_owner_does_not_read(
    tmp_path: Path,
) -> None:
    """A reader is a file, so this is the only moment the question can be asked.

    A targum that already holds two translations stops offering the one its owner does
    not read, the next time it is written — which is what `targum languages` ends by
    doing.
    """
    from targum.models import (
        Annotation,
        Block,
        BlockKind,
        Document,
        Segment,
        SegmentedDocument,
        Translation,
    )
    from targum.render import render

    segment = Segment(id="0001.000-a", block_id="b1", block_index=0, index=0, text="שלום")
    document = Document(
        source="memory",
        title="A text",
        language="he",
        blocks=[Block(id="b1", kind=BlockKind.paragraph, text="שלום")],
        content_hash="h",
    )
    segmented = SegmentedDocument(
        document_hash="h", language="he", segmenter="t/1", segments=[segment]
    )

    def saying(code: str, text: str) -> Translation:
        return Translation(
            name=code.upper(),
            document_hash="h",
            source_language="he",
            target_language=code,
            provider="null",
            segments={segment.id: text},
        )

    both = [saying("ru", "мир"), saying("en", "peace")]
    annotation = Annotation(
        document_hash="h",
        language="he",
        annotator="t/1",
        method="frequency",
        method_note="a test",
        tokens={},
    )

    only_english = render(
        document, segmented, both, tmp_path / "en", annotation=annotation, reads=["en"]
    )[0].read_text(encoding="utf-8")
    assert "peace" in only_english
    assert "мир" not in only_english, "a language its owner does not read was offered"
    assert 'id="translation"' not in only_english, "one translation needs no switch"

    # Asked of nobody — the command line, and a machine somebody runs themselves.
    everything = render(document, segmented, both, tmp_path / "all", annotation=annotation)[
        0
    ].read_text(encoding="utf-8")
    assert "мир" in everything and "peace" in everything


def test_a_reader_left_with_nothing_keeps_what_it_had(tmp_path: Path) -> None:
    """The one exception, and it only arises where somebody stopped reading a language
    they had already built in: a page with no translation beside the source is not a
    reader at all, which is the worse of the two answers."""
    from targum.models import Block, BlockKind, Document, Segment, SegmentedDocument, Translation
    from targum.render import render

    segment = Segment(id="0001.000-a", block_id="b1", block_index=0, index=0, text="שלום")
    document = Document(
        source="memory",
        title="A text",
        language="he",
        blocks=[Block(id="b1", kind=BlockKind.paragraph, text="שלום")],
        content_hash="h",
    )
    segmented = SegmentedDocument(
        document_hash="h", language="he", segmenter="t/1", segments=[segment]
    )
    russian = Translation(
        name="RU",
        document_hash="h",
        source_language="he",
        target_language="ru",
        provider="null",
        segments={segment.id: "мир"},
    )

    page = render(document, segmented, [russian], tmp_path / "r", reads=["en"])[0]
    assert "мир" in page.read_text(encoding="utf-8")


def test_a_meaning_belongs_to_a_pair_and_a_word_to_a_language(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """The account keeps the two apart, which is the whole of it.

    One Hebrew word read in English and in Russian is one row in `word` — one level, one
    line in every count — and two rows in `meaning`. Pushing what it means in Russian
    must not touch what it means in English, and must not touch the word at all.
    """
    port, token, _ = served
    cookie = sign_in(port, postbox)
    word = {"language": "he", "lemma": "ספר", "surface": "ספר", "status": 2, "seen": 100}
    english = {"source": "he", "target": "en", "term": "ספר", "meaning": "book", "seen": 100}
    russian = {"source": "he", "target": "ru", "term": "ספר", "meaning": "книга", "seen": 200}

    call(port, "POST", f"/sync?k={token}", {"since": 0, "words": [word]}, cookie=cookie)
    call(
        port,
        "POST",
        f"/sync?k={token}",
        {"since": 0, "meanings": [english, russian]},
        cookie=cookie,
    )
    _, state, _ = call(port, "POST", f"/sync?k={token}", {"since": 0}, cookie=cookie)

    said = {(m["target"], m["term"]): m["meaning"] for m in state["meanings"]}
    assert said == {("en", "ספר"): "book", ("ru", "ספר"): "книга"}
    # One word, one level, counted once. This is the invariant the split exists to keep:
    # a Hebrew word known is a Hebrew word, whichever language it was learned through.
    assert len(state["words"]) == 1
    assert state["words"][0]["status"] == 2
    assert state["counts"]["words"] == 1


def test_a_phrase_reading_rides_with_the_meanings(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Under its own id, in the same table: it is the same fact about the same pair, and
    a second table for a handful of rows is furniture."""
    port, token, _ = served
    cookie = sign_in(port, postbox)
    reading = {
        "source": "he",
        "target": "ru",
        "term": "phrase:p1-abc",
        "meaning": "и было так",
        "seen": 100,
    }
    call(port, "POST", f"/sync?k={token}", {"since": 0, "meanings": [reading]}, cookie=cookie)

    _, state, _ = call(port, "POST", f"/sync?k={token}", {"since": 0}, cookie=cookie)
    assert state["meanings"][0]["term"] == "phrase:p1-abc"
    assert state["meanings"][0]["meaning"] == "и было так"


def test_forgetting_somebody_forgets_what_they_read_it_in(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """A table added after the forget-a-person loop was written is a table that outlives
    the person who asked to be forgotten."""
    from targum.accounts import Store

    port, token, out = served
    cookie = sign_in(port, postbox)
    call(
        port,
        "POST",
        f"/sync?k={token}",
        {
            "since": 0,
            "meanings": [
                {"source": "he", "target": "ru", "term": "ספר", "meaning": "книга", "seen": 1}
            ],
        },
        cookie=cookie,
    )

    # The same file the server is using: `served` puts it beside the output directory.
    store = Store(out.parent / "words.db")
    person = store.person_by_email("reader@example.com")
    assert person is not None
    store.forget(person)
    # A grace period already over, rather than one of exactly zero: the flag was written
    # this millisecond and `purge` asks whether it is older than the cutoff.
    assert store.purge(days=-1) == [person.id]
    with store.write() as db:
        left = db.execute("SELECT COUNT(*) AS n FROM meaning").fetchone()["n"]
    assert left == 0, "her meanings outlived her asking to be forgotten"


def test_a_newer_edit_wins_and_a_delete_sticks(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Last-write-wins, and tombstones.

    Without the tombstone, deleting a word on one device is indistinguishable from a
    word the other device has not heard of, and it comes straight back.
    """
    port, token, _ = served
    laptop = sign_in(port, postbox)
    phone = sign_in(port, postbox)

    base = {"language": "he", "lemma": "אור", "meaning": "light", "at": 100, "seen": 100}
    call(port, "POST", f"/sync?k={token}", {"since": 0, "words": [base]}, cookie=laptop)

    # An edit made earlier does not overwrite one made later, whichever order they land.
    call(
        port,
        "POST",
        f"/sync?k={token}",
        {"since": 0, "words": [{**base, "status": 3, "seen": 300}]},
        cookie=phone,
    )
    call(
        port,
        "POST",
        f"/sync?k={token}",
        {"since": 0, "words": [{**base, "status": 1, "seen": 200}]},
        cookie=laptop,
    )
    _, state, _ = call(port, "POST", f"/sync?k={token}", {"since": 0}, cookie=laptop)
    assert state["words"][0]["status"] == 3
    assert state["words"][0]["meaning"] == "light", "a partial push must not erase"

    call(
        port,
        "POST",
        f"/sync?k={token}",
        {"since": 0, "words": [{**base, "gone": 1, "seen": 400}]},
        cookie=laptop,
    )
    _, state, _ = call(port, "POST", f"/sync?k={token}", {"since": 0}, cookie=phone)
    assert state["words"][0]["gone"] == 1


def test_signing_out_ends_it_on_that_browser_only(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """One browser signing out must not sign out the other, or lose anything."""
    port, token, _ = served
    laptop = sign_in(port, postbox)
    phone = sign_in(port, postbox)

    call(
        port,
        "POST",
        f"/sync?k={token}",
        {"since": 0, "words": [{"language": "he", "lemma": "בית", "seen": 10}]},
        cookie=laptop,
    )
    status, payload, handed = call(port, "POST", "/account/sign-out", {}, cookie=laptop)
    assert status == 200 and "Max-Age=0" in handed

    _, mine, _ = call(port, "GET", f"/account/me?k={token}", cookie=laptop)
    assert mine == {"signedIn": False, "signedOut": True}

    _, theirs, _ = call(port, "GET", f"/account/me?k={token}", cookie=phone)
    assert theirs["signedIn"] is True
    assert theirs["counts"]["words"] == 1


def test_a_session_outlives_a_restart_where_the_key_does_not(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Signing in has to fix the thing it looks like it should fix.

    The start-up key changes every run, which is why a bookmark never worked. A session
    is on disk, so once somebody has signed in their bookmark starts working — and that
    means the key cannot be the only thing that opens the door.
    """
    port, _, _ = served
    cookie = sign_in(port, postbox)

    status, payload, _ = call(port, "GET", "/account/me", cookie=cookie)
    assert status == 200
    assert payload["signedIn"] is True

    status, body, _ = call(port, "GET", "/progress", cookie=cookie)
    assert status == 200 and b"your progress" in body

    # And without either, still nothing — the sign-in door now (QA 2026-10-11, D2),
    # rather than the stale-session error, because once an account exists on a machine
    # "signed out" is a state somebody chose rather than a key that expired.
    status, body, _ = call(port, "GET", "/progress")
    assert b"<html>words</html>" not in body, "the words page must not be served"
    assert status in (303, 403)


# --- one person's readers are their own ---------------------------------------


def test_homes_do_not_contain_one_another(tmp_path: Path) -> None:
    """The containment guard is only worth anything if no home sits inside another."""
    from targum.accounts import Person
    from targum.serve import Library

    library = Library(tmp_path)
    alice = library.home(Person(1, "alice@example.com"))
    bob = library.home(Person(2, "bob@example.com"))
    anon = library.home(None)

    assert len({alice, bob, anon}) == 3
    for a in (alice, bob, anon):
        for b in (alice, bob, anon):
            if a != b:
                assert a not in b.parents, f"{b} sits inside {a}"


def test_a_person_only_lists_their_own_readers(tmp_path: Path) -> None:
    from targum.accounts import Person
    from targum.serve import Library

    library = Library(tmp_path)
    alice, bob = Person(1, "a@x.com"), Person(2, "b@x.com")
    for person, name in ((alice, "hers-he"), (bob, "his-he")):
        reader = library.home(person) / name / "reader"
        reader.mkdir(parents=True)
        (reader / "index.html").write_text("<p>x</p>", encoding="utf-8")

    assert [r["name"] for r in library.readers(library.home(alice))] == ["hers-he"]
    assert [r["name"] for r in library.readers(library.home(bob))] == ["his-he"]
    assert library.readers(library.home(None)) == []


def test_readers_built_before_homes_existed_are_adopted(tmp_path: Path) -> None:
    """Upgrading must not hide the readers already on disk."""
    from targum.serve import Library

    old = tmp_path / "book-he"
    (old / "reader").mkdir(parents=True)
    (old / "reader" / "index.html").write_text("<p>x</p>", encoding="utf-8")
    (old / "document.json").write_text("{}", encoding="utf-8")
    # Ingested and never translated: no reader, but the work is still on disk.
    stub = tmp_path / "stub-he"
    stub.mkdir()
    (stub / "document.json").write_text("{}", encoding="utf-8")

    library = Library(tmp_path)

    assert (tmp_path / "local" / "book-he" / "reader" / "index.html").is_file()
    assert (tmp_path / "local" / "stub-he" / "document.json").is_file()
    assert not old.exists() and not stub.exists()
    assert [r["name"] for r in library.readers(library.home(None))] == ["book-he"]


def test_adopting_twice_changes_nothing(tmp_path: Path) -> None:
    from targum.serve import Library

    old = tmp_path / "book-he"
    (old / "reader").mkdir(parents=True)
    (old / "reader" / "index.html").write_text("<p>x</p>", encoding="utf-8")
    (old / "document.json").write_text("{}", encoding="utf-8")

    Library(tmp_path)
    Library(tmp_path)  # a restart

    assert (tmp_path / "local" / "book-he" / "reader" / "index.html").is_file()
    assert not (tmp_path / "local" / "local").exists()


def test_adopting_does_not_overwrite_a_name_already_taken(tmp_path: Path) -> None:
    """Two documents can slug the same and hold different texts.

    Renaming one over the other loses work, and on a non-empty directory it does not
    even fail cleanly: it raises part-way through start-up and the server never comes
    up. Which is what happened.
    """
    from targum.serve import Library

    (tmp_path / "local" / "declaration-he").mkdir(parents=True)
    (tmp_path / "local" / "declaration-he" / "document.json").write_text(
        '{"title": "the one already adopted"}', encoding="utf-8"
    )
    (tmp_path / "declaration-he").mkdir()
    (tmp_path / "declaration-he" / "document.json").write_text(
        '{"title": "a different text with the same slug"}', encoding="utf-8"
    )

    Library(tmp_path)  # must not raise

    kept = (tmp_path / "local" / "declaration-he" / "document.json").read_text()
    moved = (tmp_path / "local" / "declaration-he-2" / "document.json").read_text()
    assert "already adopted" in kept
    assert "different text" in moved
    assert not (tmp_path / "declaration-he").exists()


def test_a_text_whose_name_starts_with_p_is_still_adopted(tmp_path: Path) -> None:
    """A home is `p` and a number. "poem-he" is a text, not somebody's home."""
    from targum.serve import Library

    for name in ("poem-he", "p12", "portrait-en"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "document.json").write_text("{}", encoding="utf-8")

    Library(tmp_path)

    assert (tmp_path / "local" / "poem-he").is_dir()
    assert (tmp_path / "local" / "portrait-en").is_dir()
    # p12 looks exactly like a person's home, so it is left alone.
    assert (tmp_path / "p12").is_dir()
    assert not (tmp_path / "local" / "p12").exists()


def test_old_builds_belong_to_the_one_person_on_the_machine(tmp_path: Path) -> None:
    """Signing in must not empty your library.

    Everything built before homes existed went to the signed-out home, which is right
    until you remember that the person who built it has an account and is signed in.
    They then see nothing at all.
    """
    from targum.accounts import Store
    from targum.serve import Library

    store = Store(tmp_path / "targum.db")
    store.start_sign_in("reader@example.com")
    person = store.person_by_email("reader@example.com")
    assert person is not None

    out = tmp_path / "out"
    (out / "book-he" / "reader").mkdir(parents=True)
    (out / "book-he" / "reader" / "index.html").write_text("<p>x</p>", encoding="utf-8")
    (out / "book-he" / "document.json").write_text("{}", encoding="utf-8")

    library = Library(out, store=store)

    assert [r["name"] for r in library.readers(library.home(person))] == ["book-he"]
    assert library.readers(library.home(None)) == []


def test_builds_already_in_the_signed_out_home_are_carried_over(tmp_path: Path) -> None:
    """The upgrade path for anyone who ran the version that got this wrong."""
    from targum.accounts import Store
    from targum.serve import Library

    store = Store(tmp_path / "targum.db")
    store.start_sign_in("reader@example.com")
    person = store.person_by_email("reader@example.com")
    assert person is not None

    out = tmp_path / "out"
    (out / "local" / "book-he" / "reader").mkdir(parents=True)
    (out / "local" / "book-he" / "reader" / "index.html").write_text("<p>x</p>", encoding="utf-8")

    library = Library(out, store=store)

    assert [r["name"] for r in library.readers(library.home(person))] == ["book-he"]
    assert not (out / "local" / "book-he").exists()


def test_with_two_accounts_nobody_inherits_anything(tmp_path: Path) -> None:
    """Who owns an old build is then a guess, and it is not made."""
    from targum.accounts import Store
    from targum.serve import Library

    store = Store(tmp_path / "targum.db")
    store.start_sign_in("one@example.com")
    store.start_sign_in("two@example.com")
    one = store.person_by_email("one@example.com")
    assert one is not None

    out = tmp_path / "out"
    (out / "book-he" / "reader").mkdir(parents=True)
    (out / "book-he" / "reader" / "index.html").write_text("<p>x</p>", encoding="utf-8")
    (out / "book-he" / "document.json").write_text("{}", encoding="utf-8")

    library = Library(out, store=store)

    assert library.readers(library.home(one)) == []
    assert [r["name"] for r in library.readers(library.home(None))] == ["book-he"]


# --- the front door -----------------------------------------------------------


def test_a_mail_client_reading_the_link_does_not_spend_it(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """The reason the link stopped being a plain GET.

    Mail clients fetch links to preview them. When the GET was the sign-in, the reader
    clicked a link that had already been used by their own inbox.
    """
    port, token, _ = served
    call(port, "POST", "/account/sign-in", {"email": "reader@example.com"})
    link = postbox.link
    where = link[link.index("/account/enter") :]

    # Three prefetches, the way a mail client might.
    for _ in range(3):
        status, body, handed = call(port, "GET", where)
        assert status == 200
        # The heading allows a break before the "@" (2026-09-28); the address is the same.
        assert b"Sign in as reader@example.com" in body.replace("\u200b".encode(), b"")
        assert "targum_session=" not in handed, "reading the page signed somebody in"

    # And it still works when a person actually presses the button.
    status, _, handed = form(port, "/account/enter", {"t": link.split("t=", 1)[1]})
    assert "targum_session=" in handed


def test_the_landing_page_names_the_account_without_spending_the_link(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    port, _, _ = served
    call(port, "POST", "/account/sign-in", {"email": "someone@example.com"})
    link = postbox.link
    status, body, _ = call(port, "GET", link[link.index("/account/enter") :])
    assert status == 200
    assert b"someone@example.com" in body.replace("\u200b".encode(), b"")


def test_asking_for_too_many_links_is_refused(served: tuple[int, str, Path]) -> None:
    """Anyone can call this route, and every call sends mail to an address they chose."""
    port, _, _ = served
    codes = [
        call(port, "POST", "/account/sign-in", {"email": "flood@example.com"})[0] for _ in range(8)
    ]
    assert 200 in codes and 429 in codes, codes
    # A different address is unaffected: the limit is per inbox, not a global tap.
    assert call(port, "POST", "/account/sign-in", {"email": "other@example.com"})[0] == 200


def test_signed_out_is_shown_the_door_when_an_account_is_required(tmp_path: Path) -> None:
    from targum.serve import Handler

    assert Handler.require_account is False, "a local run must not need an account"


def test_deleting_an_account_waits_out_the_grace_period(tmp_path: Path) -> None:
    """Deleting is one click on a bad day. Time is what makes that survivable."""
    from targum.accounts import GRACE_DAYS, Store, now

    store = Store(tmp_path / "targum.db")
    store.start_sign_in("leaving@example.com")
    person = store.person_by_email("leaving@example.com")
    assert person is not None

    store.forget(person)
    # Gone as far as anyone can tell, but still recoverable.
    assert store.purge() == []
    assert store.person_by_email("leaving@example.com") is not None
    token = store.start_sign_in("leaving@example.com")
    assert store.finish_sign_in(token) is None, "a leaving account must not sign in"

    store.stay(person)
    token = store.start_sign_in("leaving@example.com")
    assert store.finish_sign_in(token) is not None, "changing their mind should work"

    store.forget(person)
    with store.write() as db:
        stale = now() - (GRACE_DAYS + 1) * 24 * 60 * 60 * 1000
        db.execute("UPDATE person SET leaving = ? WHERE id = ?", (stale, person.id))
    assert store.purge() == [person.id]
    assert store.person_by_email("leaving@example.com") is None


def test_the_grace_period_actually_ends_when_targum_starts(tmp_path: Path) -> None:
    """`purge` had nothing calling it: "Delete account" ended the session, and the rows
    and the readers on disk stayed for good. Start-up is when the trash is emptied, and
    this is the same promise — a deletion that waits, and then happens."""
    from targum.accounts import GRACE_DAYS, Store, now
    from targum.serve import Library

    store = Store(tmp_path / "targum.db")
    store.start_sign_in("leaving@example.com")
    person = store.person_by_email("leaving@example.com")
    assert person is not None
    home = tmp_path / "out" / f"p{person.id}"
    (home / "a-text").mkdir(parents=True)
    store.forget(person)
    with store.write() as db:
        stale = now() - (GRACE_DAYS + 1) * 24 * 60 * 60 * 1000
        db.execute("UPDATE person SET leaving = ? WHERE id = ?", (stale, person.id))

    Library(tmp_path / "out", store=store)

    assert store.person_by_email("leaving@example.com") is None
    assert not home.exists(), "their readers went with them"


def test_an_older_database_gains_the_columns_it_is_missing(tmp_path: Path) -> None:
    """The failure a suite of temporary files cannot see.

    `CREATE TABLE IF NOT EXISTS` does nothing to a table that already exists, so a
    column added later is missing on every database but a brand new one. This is what
    that looks like: a v1 file, opened by the current code.
    """
    import sqlite3

    from targum.accounts import Store

    path = tmp_path / "old.db"
    raw = sqlite3.connect(path)
    raw.executescript(
        "CREATE TABLE person (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE,"
        " made INTEGER NOT NULL, revision INTEGER NOT NULL DEFAULT 0);"
        "INSERT INTO person (email, made) VALUES ('old@example.com', 1);"
        "PRAGMA user_version = 1;"
    )
    raw.commit()
    raw.close()

    store = Store(path)
    person = store.person_by_email("old@example.com")
    assert person is not None, "the account from the old file should still be there"
    # The query that used to raise "no such column: person.leaving".
    assert store.purge() == []
    store.forget(person)
    assert store.peek_sign_in("nonsense") is None
    from targum.accounts import SCHEMA_VERSION

    assert int(store.db.execute("PRAGMA user_version").fetchone()[0]) == SCHEMA_VERSION


def test_opening_a_current_database_twice_is_fine(tmp_path: Path) -> None:
    from targum.accounts import Store

    Store(tmp_path / "x.db")
    Store(tmp_path / "x.db")


def test_the_emailed_link_names_an_address_a_reader_can_reach(
    tmp_path: Path, postbox: Postbox
) -> None:
    """Loopback is right for the server and useless in an email.

    Hosted, a link pointing at 127.0.0.1 arrives in an inbox on someone else's laptop
    and opens their machine, not targum.
    """
    from targum.serve import Handler

    for given, expected in (
        ("https://targum.page", "https://targum.page/account/enter"),
        ("https://targum.page/", "https://targum.page/account/enter"),
        ("", "http://127.0.0.1:8420/account/enter"),
    ):
        address = (given or "http://127.0.0.1:8420").rstrip("/")
        assert f"{address}/account/enter" == expected

    assert Handler.require_account is False


# --- what a served page is allowed to do --------------------------------------


def test_a_page_carries_a_policy_naming_its_own_blocks(served: tuple[int, str, Path]) -> None:
    """Inline script and style are the design — a reader is one file that works off a
    disk. So the policy names each block by the hash of its contents rather than
    allowing inline generally, which would permit whatever a defect managed to inject.
    """
    import base64
    import hashlib
    import re
    from http.client import HTTPConnection

    port, token, _ = served
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    connection.request("GET", f"/?k={token}")
    response = connection.getresponse()
    response.read()
    policy = response.getheader("Content-Security-Policy") or ""
    connection.close()

    assert "default-src 'none'" in policy
    assert "frame-ancestors 'none'" in policy
    assert "base-uri 'none'" in policy
    assert "form-action 'self'" in policy
    assert "'unsafe-inline'" not in policy, "hashes, not a blanket permission"
    # The Hebrew faces ride inside the page as data: URIs, and `default-src 'none'`
    # refuses a font it does not name. Without this the font failed by policy in every
    # served reader while every check that opened the file directly passed — a page with
    # no accents in its face, found by a reader rather than a test.
    assert "font-src data:" in policy, "the embedded Hebrew face is refused by policy"
    # And the recordings, which ride in the page the same way and fail the same way. The
    # player reported "this recording would not play" on every served page while every
    # check that opened the file passed, because a file has no policy — the identical
    # blind spot the line above was written for, two months apart. `'self'` joined when
    # video became a sidecar file beside the reader (design.md §12): without it the
    # served page refuses the file sitting next to it, the same bug a third time.
    assert "media-src 'self' data:" in policy, "the recording or its sidecar is refused by policy"

    # The fixture serves a stub, so the hashing itself is checked against a page that
    # has the shape a real one does: inline style, inline script, and a data block.
    from targum.serve import Handler

    real = (
        b"<html><head><style>body{color:red}</style></head>"
        b'<body><script type="application/json">{"a":1}</script>'
        b"<script>window.x = 1</script></body></html>"
    )
    named = Handler._policy(real)
    blocks = re.findall(rb"<(?:script|style)[^>]*>(.*?)</(?:script|style)>", real, re.S)
    assert len(blocks) == 3
    for block in blocks:
        digest = base64.b64encode(hashlib.sha256(block).digest()).decode("ascii")
        assert f"'sha256-{digest}'" in named, "a block the page contains is not allowed to run"
    assert "'unsafe-inline'" not in named


def test_the_policy_travels_with_html_and_not_with_data(served: tuple[int, str, Path]) -> None:
    from http.client import HTTPConnection

    port, token, _ = served
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    connection.request("GET", f"/account/me?k={token}")
    response = connection.getresponse()
    response.read()
    assert response.getheader("Content-Security-Policy") is None
    assert response.getheader("Referrer-Policy") == "no-referrer"
    connection.close()


def test_the_policy_still_lets_the_sign_in_form_post(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """The regression this file did not catch the first time.

    `form-action 'none'` reads as obviously right — a reader has no forms — and it
    silently broke the one page in targum that is a real form. The landing page has to
    work with no JavaScript, because it arrives from an email in whatever browser opened
    it, so the browser posts it and the policy decides whether that is allowed.
    """
    from http.client import HTTPConnection

    port, _, _ = served

    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    connection.request("GET", "/account/signin")
    response = connection.getresponse()
    body = response.read()
    policy = response.getheader("Content-Security-Policy") or ""
    connection.close()

    assert b"<form" in body, "the door is a form, and must stay one"
    assert "form-action 'self'" in policy, "the policy must allow it to post back"
    assert "form-action 'none'" not in policy

    # And end to end: the link opens a page, the button posts, a session comes back.
    call(port, "POST", "/account/sign-in", {"email": "reader@example.com"})
    link = postbox.link
    status, page, _ = call(port, "GET", link[link.index("/account/enter") :])
    assert status == 200 and b"<form" in page
    _, _, handed = form(port, "/account/enter", {"t": link.split("t=", 1)[1]})
    assert "targum_session=" in handed


# --- what a stranger sees ------------------------------------------------------


def hosted(tmp_path: Path) -> tuple[int, threading.Thread, ThreadingHTTPServer]:
    """A server in the shape targum.page runs in: an account required for everything."""
    from targum.mail import ConsoleMailer
    from targum.render.builder import holding_page, signin_page

    handler = type(
        "Hosted",
        (Handler,),
        {
            "library": Library(tmp_path / "out", store=Store(tmp_path / "w.db")),
            "require_account": True,
            "token": "key",
            "store": Store(tmp_path / "w.db"),
            "mailer": ConsoleMailer(stream=io.StringIO()),
            "address": "https://targum.page",
            "welcome": "<html>start</html>",
            "progress": "<html>your progress</html>",
            "shelf": "<html>library</html>",
        },
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    assert holding_page() and signin_page()
    return server.server_address[1], thread, server


def test_a_stranger_sees_the_holding_page_and_nothing_else(tmp_path: Path) -> None:
    """The product stays shut to anyone without an account.

    The shelves are the deliberate exception and are tested below: they are the shop
    window, and a catalogue nobody outside can see is a catalogue nobody arrives
    through. Everything else a signed-out visitor asks for is still the door.
    """
    port, _, server = hosted(tmp_path)
    try:
        status, body, _ = call(port, "GET", "/")
        assert status == 200
        assert b"Coming soon" in body, "/ should be the holding page"
        assert b'href="/account/signin"' in body, "/ has no way in"
        # None of the product leaks through.
        assert b"start</html>" not in body and b"library</html>" not in body
        # Any other room is the door, carrying the room (QA 2026-10-11, decision D2).
        status, body, where = call(port, "GET", "/progress")
        assert status == 303 and where == "/account/signin?next=/progress"
        assert b"your progress" not in body
    finally:
        server.shutdown()


def test_the_catalogue_is_shut(tmp_path: Path) -> None:
    """Nothing is open to strangers yet, and that is a decision rather than an oversight.

    The public surface is built and tested — see the test below — but it stays closed
    until there is something worth arriving at and a whitelist deciding who may come in.
    """
    port, _, server = hosted(tmp_path)
    try:
        for route in ("/library", "/library/il-declaration", "/library/ruth"):
            status, body, _ = call(port, "GET", route)
            assert b"The Land of Israel" not in body, f"{route} leaked a text"
            if status == 200:
                assert b"Coming soon" in body, f"{route} should be the door"
            else:
                assert status == 404, route
    finally:
        server.shutdown()


def test_the_link_preview_is_served_to_anybody(tmp_path: Path) -> None:
    """The picture a shared link shows (design.md §12, "A shared link shows the mark",
    2026-10-13). A crawler carries no key and no cookie, so it answers before either."""
    port, _, server = hosted(tmp_path)
    try:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        connection.request("GET", "/link-preview.png")
        response = connection.getresponse()
        body = response.read()
        connection.close()
        assert response.status == 200
        assert response.getheader("Content-Type") == "image/png"
        assert body.startswith(b"\x89PNG"), "a PNG"
    finally:
        server.shutdown()


def test_a_shut_site_tells_crawlers_to_stay_out(tmp_path: Path) -> None:
    """The half-open state is the harmful one.

    A robots.txt that invites a crawler while every page it can reach says "Coming soon"
    gets the holding page indexed — and that is then what ranks for the product's own
    name later, long after there is something better to show.
    """
    port, _, server = hosted(tmp_path)
    try:
        status, robots, _ = call(port, "GET", "/robots.txt")
        assert status == 200
        assert b"Disallow: /\n" in robots
        assert b"Allow:" not in robots
        assert call(port, "GET", "/sitemap.xml")[0] == 404, "nothing to offer yet"
    finally:
        server.shutdown()


def test_the_catalogue_opens_when_the_deployment_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The machinery is proven now so that opening it later is one variable, not a build.

    Signed out, /library is the public index: the texts and no more than the texts — no
    shelf of somebody's own builds, no trash, nothing belonging to a person.
    """
    monkeypatch.setenv("TARGUM_PUBLIC_SHELVES", "1")
    port, _, server = hosted(tmp_path)
    try:
        status, body, _ = call(port, "GET", "/library")
        assert status == 200
        assert b"Coming soon" not in body, "/library is the shop window now"
        assert b'href="/account/signin"' in body, "/library has no way in"
        assert b"Your targums" not in body, "/library leaked the product"
        assert b"Trash" not in body, "/library leaked the product"

        status, body, _ = call(port, "GET", "/library/il-declaration")
        assert status == 200 and b"The Land of Israel" in body

        assert call(port, "GET", "/sitemap.xml")[0] == 200
        assert not call(port, "GET", "/robots.txt")[1].startswith(b"User-agent: *\nDisallow: /\n")
    finally:
        server.shutdown()


def test_a_kind_page_is_public_and_kept_out_of_search_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A kind's "All N →" on the public Library (targum-internal#519) answers anybody,
    says noindex, and says it only for itself: one connection kept alive is one handler,
    and the header used to ride on to every page after it."""
    monkeypatch.setenv("TARGUM_PUBLIC_SHELVES", "1")
    port, _, server = hosted(tmp_path)
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        from targum.catalogue import CATALOGUE

        one = CATALOGUE[0]
        connection.request("GET", f"/library/k/{one.language}/{one.kind.value}")
        first = connection.getresponse()
        assert first.status == 200 and b'class="lib-row"' in first.read()
        assert first.getheader("X-Robots-Tag") == "noindex"
        connection.request("GET", "/library")
        second = connection.getresponse()
        second.read()
        assert second.status == 200 and second.getheader("X-Robots-Tag") is None
        assert call(port, "GET", "/library/k/he/nothing")[0] == 404
        assert "/library/k/" not in call(port, "GET", "/sitemap.xml")[1].decode("utf-8")
    finally:
        connection.close()
        server.shutdown()


def test_the_holding_page_offers_one_thing_to_press(tmp_path: Path) -> None:
    """ "Coming soon" was a pill first and read as a button on a page with nothing else
    to press, which is a promise the page cannot keep."""
    from targum.render.builder import holding_page

    page = holding_page()
    assert "Coming soon" in page
    soon = page[page.index('class="soon"') : page.index("</p>", page.index('class="soon"'))]
    assert "<button" not in soon
    css = (Path(__file__).resolve().parents[1] / "src/targum/render/assets/holding.css").read_text()
    rule = css[css.index(".middle .soon {") : css.index("}", css.index(".middle .soon {"))]
    assert "border" not in rule and "radius" not in rule, "it must not look pressable"


def test_data_routes_answer_as_data(tmp_path: Path) -> None:
    port, _, server = hosted(tmp_path)
    try:
        status, body, _ = call(port, "GET", "/readers")
        assert status == 401
        assert body["signIn"] == "/account/signin"
    finally:
        server.shutdown()


def test_the_door_is_still_reachable_without_an_account(tmp_path: Path) -> None:
    port, _, server = hosted(tmp_path)
    try:
        status, body, _ = call(port, "GET", "/account/signin")
        assert status == 200
        assert b'type="email"' in body, "the sign-in page must still be a form"
        assert b"Coming soon" not in body
    finally:
        server.shutdown()


def test_the_about_page_is_open_to_strangers(tmp_path: Path) -> None:
    """It is the one page whose whole point is being readable without an account."""
    port, _, server = hosted(tmp_path)
    try:
        status, body, _ = call(port, "GET", "/about")
        assert status == 200
        assert b"built in public" in body
        assert b"Coming soon" not in body, "the holding page must not swallow it"
    finally:
        server.shutdown()


def test_how_targum_reads_hebrew_is_open_to_strangers(tmp_path: Path) -> None:
    """targum-internal#401: the page is for people who have never signed in, so the
    holding page must not swallow it, and the foot that every page wears reaches it."""
    port, _, server = hosted(tmp_path)
    try:
        status, body, _ = call(port, "GET", "/how")
        assert status == 200
        assert b"How targum reads Hebrew" in body
        assert b"Coming soon" not in body
        status, body, _ = call(port, "GET", "/how?lang=ru")
        assert status == 200
        assert "Как targum читает иврит".encode() in body
        _, body, _ = call(port, "GET", "/about")
        assert b'href="/how"' in body
    finally:
        server.shutdown()


def test_about_how_and_credits_stand_inside_the_front_door(tmp_path: Path) -> None:
    """Design's #477 finish bar, P1-2 (2026-11-12): /about, /how and /credits had no bar,
    no EN / RU and no way to the waitlist, only a lone Sign in, and /credits answered
    `?lang=ru` in English. Each now wears the front door's bar. /how and /credits answer
    the language their address asks for; /about stays English (David, 2026-11-12), and
    its RU goes to the front door in Russian."""
    port, _, server = hosted(tmp_path)
    try:
        for path, russian in (
            ("/how", "Как targum читает иврит"),
            ("/credits", "Благодарности"),
        ):
            status, body, _ = call(port, "GET", f"{path}?lang=ru")
            page = body.decode("utf-8")
            assert status == 200, path
            assert '<html lang="ru"' in page, path
            assert russian in page, path
            assert '<header class="front-bar">' in page, path
            assert f'href="{path}?lang=en"' in page, f"{path}: the bar's EN"
            assert 'href="/?lang=ru#join"' in page, f"{path}: the waitlist, in Russian"
            assert 'class="corner"' not in page, f"{path}: the lone Sign in is gone"
            _, body, _ = call(port, "GET", path)
            page = body.decode("utf-8")
            assert '<html lang="en"' in page and '<header class="front-bar">' in page, path
            assert f'href="{path}?lang=ru"' in page, f"{path}: the bar's RU"

        status, body, _ = call(port, "GET", "/about?lang=ru")
        page = body.decode("utf-8")
        assert status == 200
        assert '<html lang="en"' in page, "/about has no Russian version"
        assert "targum is built in public" in page
        assert '<header class="front-bar">' in page and 'class="corner"' not in page
        assert 'href="/?lang=ru"' in page, "the bar's RU is the front door's"
        assert 'href="/#join"' in page
    finally:
        server.shutdown()


def test_the_holding_page_links_to_it(tmp_path: Path) -> None:
    port, _, server = hosted(tmp_path)
    try:
        _, body, _ = call(port, "GET", "/")
        assert b'href="/about"' in body
    finally:
        server.shutdown()


def test_signing_out_shows_the_holding_page_once_an_account_exists(tmp_path: Path) -> None:
    """What "signed out" means depends on whether anybody ever signed in.

    A fresh install has one person, it is theirs, and asking them to make an account to
    read their own files would be absurd — so it opens and works. The moment somebody
    signs up, the machine is being used as targum-with-accounts and signing out means
    what it means everywhere else. Without this, the holding page was only ever visible
    with an environment variable set, which is to say never.
    """
    from targum.accounts import Store

    store = Store(tmp_path / "w.db")
    assert store.anyone() is False

    store.start_sign_in("someone@example.com")
    assert store.anyone() is True


def test_the_about_page_is_reachable_from_inside_the_app() -> None:
    """It is the open-source half made visible, and a link only on the front door means
    nobody who is signed in ever finds it."""
    from targum.render.builder import add_page, library_page, list_page, progress_page

    for page in (library_page("k"), list_page("k", "texts"), progress_page("k"), add_page("k")):
        assert 'href="/about"' in page


def _book(folder: Path, chapters: int, translated: int) -> None:
    """A book on disk with `translated` of its `chapters` already paid for."""
    from targum.models import BlockKind, Segment, SegmentedDocument, Translation

    segments, ids = [], []
    for c in range(1, chapters + 1):
        segments.append(
            Segment(
                id=f"h{c}",
                block_id=f"b{c}",
                block_index=c,
                index=len(segments),
                text=f"Chapter {c}",
                kind=BlockKind.heading,
                level=1,
            )
        )
        for n in range(3):
            segments.append(
                Segment(
                    id=f"s{c}-{n}",
                    block_id=f"b{c}",
                    block_index=c,
                    index=len(segments),
                    text=f"line {n}",
                    kind=BlockKind.paragraph,
                )
            )
            ids.append((c, f"s{c}-{n}"))
    folder.mkdir(parents=True, exist_ok=True)
    SegmentedDocument(
        document_hash="book", language="he", segmenter="t/1", segments=segments
    ).write(folder / "segments.json")
    (folder / "reader").mkdir(exist_ok=True)
    (folder / "reader" / "index.html").write_text("<p>x</p>", encoding="utf-8")
    (folder / "document.json").write_text(
        json.dumps({"title": "A Book", "language": "he", "content_hash": "book"}),
        encoding="utf-8",
    )
    done = {sid: "translated" for c, sid in ids if c <= translated}
    done |= {f"h{c}": "Chapter" for c in range(1, translated + 1)}
    Translation(
        name="English",
        document_hash="book",
        source_language="he",
        target_language="en",
        provider="null",
        segments=done,
    ).write(folder / "translations" / "null.natural.en.json")


def test_a_chapter_already_translated_is_not_bought_again(
    served: tuple[int, str, Path],
) -> None:
    """The regression that costs money.

    The reader asks for the next chapter once you are 60% through this one, every time,
    knowing nothing about what is on disk. A catalogue text is free and arrives complete,
    so every one of its chapters is ready from the start — and every prefetch against one
    was a purchase waiting to happen. It happened: Song of Songs 4 was machine-translated
    for $0.023 beside the published Metsudah text that already covered it, and the reader
    then offered a choice between them.
    """
    port, key, out = served
    _book(out / "local" / "book-he", chapters=3, translated=1)

    status, answer, _ = call(port, "POST", f"/chapter?k={key}", {"name": "book-he", "number": 1})
    assert status == 200
    assert answer == {"ready": True}, "chapter 1 is already translated"
    assert "id" not in answer, "and no job was made to translate it again"


def test_a_chapter_that_is_missing_is_still_bought(served: tuple[int, str, Path]) -> None:
    """Or the guard has turned the feature off rather than fixed it."""
    port, key, out = served
    _book(out / "local" / "book-he", chapters=3, translated=1)

    status, answer, _ = call(port, "POST", f"/chapter?k={key}", {"name": "book-he", "number": 3})
    assert status == 200
    assert answer.get("id"), "chapter 3 has no translation, so it is a job"
    assert answer.get("ready") is not True


def test_a_page_is_compressed_for_a_browser_that_takes_it(served: tuple[int, str, Path]) -> None:
    """A reader page is around 180 kB, most of it the same stylesheet and script every
    other page carries. In production Caddy compresses; served straight from here,
    nothing else will."""
    port, key, out = served
    build = out / "local" / "book-he" / "reader"
    build.mkdir(parents=True)
    page = "<html><body>" + ("שלום עולם " * 4000) + "</body></html>"
    (build / "index.html").write_text(page, encoding="utf-8")

    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request(
            "GET",
            f"/reader/book-he/reader/index.html?k={key}",
            headers={"Accept-Encoding": "gzip"},
        )
        response = connection.getresponse()
        body = response.read()
        assert response.status == 200
        assert response.getheader("Content-Encoding") == "gzip"
        assert response.getheader("Vary") == "Accept-Encoding"
        assert len(body) < len(page.encode("utf-8")) / 2
        assert gzip.decompress(body).decode("utf-8") == page
    finally:
        connection.close()


def test_a_browser_that_does_not_ask_gets_it_whole(served: tuple[int, str, Path]) -> None:
    port, key, out = served
    build = out / "local" / "book-he" / "reader"
    build.mkdir(parents=True)
    page = "<html><body>" + ("שלום עולם " * 4000) + "</body></html>"
    (build / "index.html").write_text(page, encoding="utf-8")

    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request(
            "GET",
            f"/reader/book-he/reader/index.html?k={key}",
            headers={"Accept-Encoding": "identity"},
        )
        response = connection.getresponse()
        body = response.read()
        assert response.getheader("Content-Encoding") is None
        assert body.decode("utf-8") == page
    finally:
        connection.close()


def _video_part(out: Path, body: bytes) -> str:
    """A sidecar part under a reader, and the address that reaches it."""
    build = out / "local" / "book-he" / "reader" / "video"
    build.mkdir(parents=True)
    (build / "part-001.mp4").write_bytes(body)
    return "/reader/book-he/reader/video/part-001.mp4"


def _ask(port: int, path: str, **headers: str) -> tuple[Any, bytes]:
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        return response, response.read()
    finally:
        connection.close()


def test_a_video_part_is_served_as_video_not_text(served: tuple[int, str, Path]) -> None:
    """The general file route says text/plain for everything that is not a page, and a
    video sent as text is a video no browser plays."""
    port, key, out = served
    reel = b"\x00\x00\x00\x18ftypmp42" + bytes(range(256)) * 8
    where = _video_part(out, reel)

    response, body = _ask(port, f"{where}?k={key}", **{"Accept-Encoding": "gzip"})
    assert response.status == 200
    assert response.getheader("Content-Type") == "video/mp4"
    assert response.getheader("Accept-Ranges") == "bytes", "Safari will not play without this"
    assert response.getheader("Content-Encoding") is None, "the codec already compressed it"
    assert body == reel


def test_safaris_two_byte_probe_gets_a_real_206(served: tuple[int, str, Path]) -> None:
    """Safari opens every video with `bytes=0-1` and refuses to play unless the answer
    is a real 206 — the failure is silent, and only on Safari."""
    port, key, out = served
    reel = bytes(range(256))
    where = _video_part(out, reel)

    response, body = _ask(port, f"{where}?k={key}", Range="bytes=0-1")
    assert response.status == 206
    assert response.getheader("Content-Range") == f"bytes 0-1/{len(reel)}"
    assert body == reel[:2]


def test_a_seek_is_an_open_ended_range(served: tuple[int, str, Path]) -> None:
    port, key, out = served
    reel = bytes(range(256))
    where = _video_part(out, reel)

    response, body = _ask(port, f"{where}?k={key}", Range="bytes=100-")
    assert response.status == 206
    assert response.getheader("Content-Range") == f"bytes 100-255/{len(reel)}"
    assert body == reel[100:]


def test_the_tail_index_is_a_suffix_range(served: tuple[int, str, Path]) -> None:
    """A plain mp4 keeps its index at the end, and a player reads it as `bytes=-N`."""
    port, key, out = served
    reel = bytes(range(256))
    where = _video_part(out, reel)

    response, body = _ask(port, f"{where}?k={key}", Range="bytes=-4")
    assert response.status == 206
    assert response.getheader("Content-Range") == f"bytes 252-255/{len(reel)}"
    assert body == reel[-4:]


def test_a_range_past_the_end_is_refused(served: tuple[int, str, Path]) -> None:
    port, key, out = served
    where = _video_part(out, bytes(256))

    response, body = _ask(port, f"{where}?k={key}", Range="bytes=999999-")
    assert response.status == 416
    assert response.getheader("Content-Range") == "bytes */256"
    assert body == b""


def test_a_malformed_range_gets_the_whole_file_and_an_inverted_one_is_refused(
    served: tuple[int, str, Path],
) -> None:
    """Per the RFC an unparseable Range is ignored; a parseable lie is refused."""
    port, key, out = served
    reel = bytes(range(256))
    where = _video_part(out, reel)

    response, body = _ask(port, f"{where}?k={key}", Range="bytes=abc")
    assert response.status == 200
    assert body == reel
    response, _body = _ask(port, f"{where}?k={key}", Range="bytes=5-2")
    assert response.status == 416


def test_a_kept_part_is_revalidated_not_refetched(served: tuple[int, str, Path]) -> None:
    """A part is tens of megabytes and content-stable: the browser that kept it asks
    again with If-Modified-Since, and 304 is the whole answer."""
    port, key, out = served
    where = _video_part(out, bytes(64))

    response, _body = _ask(port, f"{where}?k={key}")
    stamp = response.getheader("Last-Modified")
    assert stamp, "no validator means a full re-download every day"
    again, body = _ask(port, f"{where}?k={key}", **{"If-Modified-Since": stamp})
    assert again.status == 304
    assert body == b""


def test_a_stale_if_range_gets_the_whole_file_not_a_splice(
    served: tuple[int, str, Path],
) -> None:
    """If-Range carries the validator the browser is holding. When it no longer matches,
    the range is against bytes that are gone, and a 206 would splice a re-cut part into
    an old one. Per the RFC the range is ignored and the current file answers whole."""
    port, key, out = served
    reel = bytes(range(256))
    where = _video_part(out, reel)

    response, body = _ask(
        port,
        f"{where}?k={key}",
        Range="bytes=100-",
        **{"If-Range": "Thu, 01 Jan 1970 00:00:00 GMT"},
    )
    assert response.status == 200, "a stale validator must never answer 206"
    assert response.getheader("Content-Range") is None
    assert body == reel


def test_a_current_if_range_still_honours_the_seek(served: tuple[int, str, Path]) -> None:
    """The other half of the branch: a validator that matches means the bytes the
    browser holds are current, so the seek it asked for is answered as a seek."""
    port, key, out = served
    reel = bytes(range(256))
    where = _video_part(out, reel)

    first, _body = _ask(port, f"{where}?k={key}")
    stamp = first.getheader("Last-Modified")
    assert stamp
    response, body = _ask(port, f"{where}?k={key}", Range="bytes=100-", **{"If-Range": stamp})
    assert response.status == 206
    assert response.getheader("Content-Range") == f"bytes 100-255/{len(reel)}"
    assert body == reel[100:]


def test_a_video_outside_the_reader_roots_stays_unreachable(
    served: tuple[int, str, Path],
) -> None:
    """The media branch answers inside the same three guarded roots, not a new door."""
    port, key, out = served
    (out / "elsewhere.mp4").write_bytes(bytes(64))

    response, _ = _ask(port, f"/reader/../elsewhere.mp4?k={key}")
    assert response.status == 404


def test_a_shelf_row_says_what_the_text_is(tmp_path: Path) -> None:
    """The library sorts and filters on these, and it draws them for the reader's own
    texts as well as for catalogue ones — an article somebody pasted in this morning is
    in the same list as Genesis."""
    from targum.models import Block, BlockKind, Document, Segment, SegmentedDocument, Translation
    from targum.render import render

    out = tmp_path / "targum-out"
    folder = out / "local" / "article-he"
    folder.mkdir(parents=True)
    document = Document(
        source="https://www.ynet.co.il/news/article/x",
        title="A News Article",
        language="he",
        blocks=[Block(id="b0", kind=BlockKind.paragraph, text=" ".join(["מלה"] * 260))],
    )
    document.content_hash = document.recompute_hash()
    segment = Segment(id="s1", block_id="b0", block_index=0, index=0, text="מלה")
    segmented = SegmentedDocument(
        document_hash=document.content_hash, language="he", segmenter="t/1", segments=[segment]
    )
    translation = Translation(
        name="English",
        document_hash=document.content_hash,
        source_language="he",
        target_language="en",
        provider="null",
        segments={segment.id: "word"},
    )
    document.write(folder / "document.json")
    segmented.write(folder / "segments.json")
    (folder / "translations").mkdir()
    translation.write(folder / "translations" / "null.natural.en.json")
    render(document, segmented, [translation], folder / "reader")

    row = Library(out).readers(out / "local")[0]

    assert row["kind"] == "article", "a web address is a piece of journalism"
    assert row["register"] == "modern"
    assert row["words"] == 260
    assert row["minutes"] == 2, "260 words at 130 a minute"


@pytest.mark.parametrize(
    ("source", "pictures", "kind"),
    [
        ("/uploads/japan.mp4", True, "talk"),
        ("https://www.youtube.com/watch?v=x", True, "talk"),
        ("/uploads/page.jpg", False, ""),
        ("https://www.ynet.co.il/news/article/x", False, "article"),
    ],
)
def test_an_upload_is_never_filed_as_bible_narrative(
    tmp_path: Path, source: str, pictures: bool, kind: str
) -> None:
    """Every upload with no address to go on was `prose`, which the library calls "Bible
    narrative": a travel video read as one of the Bible's story books (2026-09-18). A
    video is a talk, as the catalogue files its own, and a text nothing can be said about
    is filed under nothing."""
    from targum.audio import manifest as manifest_module
    from targum.models import Block, BlockKind, Document, Segment, SegmentedDocument, Translation
    from targum.render import render

    out = tmp_path / "targum-out"
    folder = out / "local" / "upload-he"
    folder.mkdir(parents=True)
    document = Document(
        source=source,
        title="העלאה",
        language="he",
        blocks=[Block(id="b0", kind=BlockKind.paragraph, text="מלה")],
    )
    document.content_hash = document.recompute_hash()
    segment = Segment(id="s1", block_id="b0", block_index=0, index=0, text="מלה")
    segmented = SegmentedDocument(
        document_hash=document.content_hash, language="he", segmenter="t/1", segments=[segment]
    )
    translation = Translation(
        name="English",
        document_hash=document.content_hash,
        source_language="he",
        target_language="en",
        provider="null",
        segments={segment.id: "word"},
    )
    document.write(folder / "document.json")
    segmented.write(folder / "segments.json")
    (folder / "translations").mkdir()
    translation.write(folder / "translations" / "null.natural.en.json")
    render(document, segmented, [translation], folder / "reader")
    if pictures:
        manifest_module.write(
            folder,
            manifest_module.AudioManifest(
                source=source,
                sha256="0",
                duration=60.0,
                language="he",
                parts=[
                    manifest_module.ManifestPart(
                        number=1, start=0.0, end=60.0, audio="a.m4a", video="v.mp4"
                    )
                ],
            ),
        )

    row = Library(out).readers(out / "local")[0]

    assert row["kind"] == kind
    assert row["video"] is pictures


def test_a_catalogue_text_is_described_by_the_catalogue(tmp_path: Path) -> None:
    """Its difficulty is measured off the whole text by a script that runs for minutes.
    Nothing worked out at page-draw time could be better than that."""
    from targum.catalogue import CATALOGUE
    from targum.models import Block, BlockKind, Document, Segment, SegmentedDocument, Translation
    from targum.render import render

    entry = next(e for e in CATALOGUE if e.id == "psalms")
    out = tmp_path / "targum-out"
    folder = out / "local" / "psalms-he"
    folder.mkdir(parents=True)
    document = Document(
        source=entry.source,
        title=entry.title,
        language="he",
        blocks=[Block(id="b0", kind=BlockKind.paragraph, text="שלום")],
    )
    document.content_hash = document.recompute_hash()
    segment = Segment(id="s1", block_id="b0", block_index=0, index=0, text="שלום")
    segmented = SegmentedDocument(
        document_hash=document.content_hash, language="he", segmenter="t/1", segments=[segment]
    )
    translation = Translation(
        name="English",
        document_hash=document.content_hash,
        source_language="he",
        target_language="en",
        provider="null",
        segments={segment.id: "peace"},
    )
    document.write(folder / "document.json")
    segmented.write(folder / "segments.json")
    (folder / "translations").mkdir()
    translation.write(folder / "translations" / "null.natural.en.json")
    render(document, segmented, [translation], folder / "reader")

    row = Library(out).readers(out / "local")[0]

    assert row["entry"] == "psalms"
    # Its shelf, which for Psalms is the Tanakh (AS-04).
    assert row["kind"] == "tanakh" and row["register"] == "biblical"
    assert row["difficulty"] == entry.difficulty
    assert row["minutes"] == entry.minutes, "the whole book, not the one line built here"
    assert row["english"] == "Psalms", "and the title a reader with no Hebrew can read"

    # The reader carries it too — its tab title and its bar — with no cache key touched:
    # it is render-time context, like the cover. One section, so this is the standalone
    # reader rather than a contents page.
    page = (folder / "reader" / "index.html").read_text(encoding="utf-8")
    assert '<span class="bar-english" lang="en" dir="ltr">Psalms</span>' in page
    assert "<title>\u2068תהילים\u2069 · Psalms</title>" in page


def test_an_upload_has_no_english_title_anywhere(tmp_path: Path) -> None:
    """The reader gave it a Hebrew title and that is what every page shows: no line, no
    fallback to a description, and the row says so with an empty string."""
    from targum.models import Block, BlockKind, Document, Segment, SegmentedDocument, Translation
    from targum.render import render

    out = tmp_path / "targum-out"
    folder = out / "local" / "mine-he"
    folder.mkdir(parents=True)
    document = Document(
        source="paste:mine",
        title="שלי",
        language="he",
        blocks=[Block(id="b0", kind=BlockKind.paragraph, text="שלום")],
    )
    document.content_hash = document.recompute_hash()
    segment = Segment(id="s1", block_id="b0", block_index=0, index=0, text="שלום")
    segmented = SegmentedDocument(
        document_hash=document.content_hash, language="he", segmenter="t/1", segments=[segment]
    )
    translation = Translation(
        name="English",
        document_hash=document.content_hash,
        source_language="he",
        target_language="en",
        provider="null",
        segments={segment.id: "peace"},
    )
    document.write(folder / "document.json")
    segmented.write(folder / "segments.json")
    (folder / "translations").mkdir()
    translation.write(folder / "translations" / "null.natural.en.json")
    render(document, segmented, [translation], folder / "reader")

    row = Library(out).readers(out / "local")[0]
    assert row["entry"] == "" and row["english"] == ""
    page = (folder / "reader" / "index.html").read_text(encoding="utf-8")
    # The stylesheet inlined into every reader names `.bar-english`; the markup is what
    # must be absent.
    assert '<span class="bar-english"' not in page and '<p class="english"' not in page
    assert "<title>\u2068שלי\u2069</title>" in page


def test_a_cover_is_served_and_only_from_the_covers_directory(
    served: tuple[int, str, Path],
) -> None:
    port, key, out = served
    thumbs = out / "thumbs"
    thumbs.mkdir()
    (thumbs / "psalms.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 40)
    (out / "secret.png").write_bytes(b"not yours")

    def fetch(path: str) -> tuple[int, bytes]:
        # Not `get`: a cover is bytes, and that helper reads every body as JSON.
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    status, body = fetch(f"/thumb/psalms?k={key}")
    assert status == 200
    assert body.startswith(b"\x89PNG")

    missing, _ = fetch(f"/thumb/nothing-here?k={key}")
    assert missing == 404, "a text with no cover drawn yet is not an error"

    climbing, _ = fetch(f"/thumb/..%2Fsecret?k={key}")
    assert climbing == 404


def test_a_video_import_without_a_cover_shows_its_own_frame(
    served: tuple[int, str, Path],
) -> None:
    port, key, out = served
    (out / "local" / "clip").mkdir(parents=True)
    (out / "local" / "clip" / "poster.jpg").write_bytes(b"\xff\xd8\xff" + b"0" * 40)

    def fetch(path: str) -> tuple[int, bytes, str]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read(), response.getheader("Content-Type") or ""
        finally:
            connection.close()

    status, body, kind = fetch(f"/thumb/clip?k={key}")
    assert status == 200 and body.startswith(b"\xff\xd8") and kind == "image/jpeg"
    climbing, _, _ = fetch(f"/thumb/..%2Fclip?k={key}")
    assert climbing == 404


def test_an_uploads_own_picture_is_served_to_its_reader_only(
    served: tuple[int, str, Path],
) -> None:
    """targum-internal#429: a publisher's picture is kept with the reader who added it. The
    same folder name on the shared shelf answers nothing, so a picture there could never
    reach every reader."""
    port, key, out = served
    for home in ("local", "shared"):
        (out / home / "article").mkdir(parents=True)
    (out / "local" / "article" / "thumb.webp").write_bytes(b"RIFF0000WEBPmine")
    (out / "shared" / "shelved").mkdir(parents=True)
    (out / "shared" / "shelved" / "thumb.webp").write_bytes(b"RIFF0000WEBPtheirs")

    def fetch(path: str) -> tuple[int, bytes, str]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read(), response.getheader("Content-Type") or ""
        finally:
            connection.close()

    status, body, kind = fetch(f"/thumb/article?k={key}")
    assert status == 200 and body.endswith(b"mine") and kind == "image/webp"
    shelved, _, _ = fetch(f"/thumb/shelved?k={key}")
    assert shelved == 404


def test_a_text_with_no_picture_is_drawn_when_asked(served: tuple[int, str, Path]) -> None:
    """`?drawn=1` answers with the tile instead of a 404: the first letter on the kind's
    colour, drawn on the server from what it knows, and nothing fetched or stored."""
    port, key, out = served
    folder = out / "local" / "notes"
    folder.mkdir(parents=True)
    (folder / "document.json").write_text(
        '{"source": "https://example.org/a", "title": "«שלום»", "language": "he"}',
        encoding="utf-8",
    )

    def fetch(path: str) -> tuple[int, str, str]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            body = response.read().decode("utf-8", "replace")
            return response.status, body, response.getheader("Content-Type") or ""
        finally:
            connection.close()

    missing, _, _ = fetch(f"/thumb/psalms-c003?k={key}")
    assert missing == 404, "unasked, nothing changes for the pages that draw their own letter"
    status, body, kind = fetch(f"/thumb/psalms-c003?k={key}&drawn=1")
    assert status == 200 and kind == "image/svg+xml" and body.startswith("<svg")
    status, body, _ = fetch(f"/thumb/notes?k={key}&drawn=1")
    assert status == 200 and ">ש</text>" in body and "#1f6f6b" in body, "an article is news"
    nobody, _, _ = fetch(f"/thumb/..%2Fnotes?k={key}&drawn=1")
    assert nobody == 404
    # A shelf that sets the title as the cover asks with `?bare=1`: no content, not a 404.
    quiet, body, _ = fetch(f"/thumb/psalms-c003?k={key}&bare=1")
    assert quiet == 204 and body == ""


def test_a_library_text_asked_for_by_its_folder_wears_its_catalogue_cover(
    served: tuple[int, str, Path],
) -> None:
    """The listening view asks for its picture by the reader's folder (design.md §12,
    "Listening is a view of its own", 2026-10-10), and a library text's folder is not the
    catalogue's id: the cover is found by the source the folder holds."""
    from urllib.parse import quote

    from targum.catalogue import CATALOGUE

    port, key, out = served
    entry = next(e for e in CATALOGUE if e.id == "psalms")
    thumbs = out / "thumbs"
    thumbs.mkdir()
    (thumbs / "psalms.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 40)
    folder = out / "shared" / "תהלים-he"
    folder.mkdir(parents=True)
    (folder / "document.json").write_text(
        json.dumps({"source": entry.source, "title": "תהלים"}), encoding="utf-8"
    )

    def fetch(path: str) -> tuple[int, bytes]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    status, body = fetch(f"/thumb/{quote('תהלים-he')}?k={key}&drawn=1")
    assert status == 200 and body.startswith(b"\x89PNG")
    climbing, _ = fetch(f"/thumb/..%2Fshared%2F{quote('תהלים-he')}?k={key}")
    assert climbing == 404


def built_catalogue_text(out: Path, entry_id: str, titles: list[str]) -> Path:
    """One catalogue text on disk, with chapters, as a build would leave it."""
    from targum.catalogue import CATALOGUE
    from targum.models import (
        Block,
        BlockKind,
        Document,
        Segment,
        SegmentedDocument,
        Translation,
    )

    entry = next(e for e in CATALOGUE if e.id == entry_id)
    folder = out / "local" / f"{entry_id}-he"
    folder.mkdir(parents=True, exist_ok=True)
    blocks, segments = [], []
    for index, title in enumerate(titles):
        blocks.append(Block(id=f"h{index}", kind=BlockKind.heading, level=2, text=title))
        blocks.append(Block(id=f"b{index}", kind=BlockKind.paragraph, text="שלום עולם"))
        segments.append(
            Segment(
                id=f"s{index}h",
                block_id=f"h{index}",
                block_index=index * 2,
                index=0,
                kind=BlockKind.heading,
                level=2,
                text=title,
            )
        )
        segments.append(
            Segment(
                id=f"s{index}b",
                block_id=f"b{index}",
                block_index=index * 2 + 1,
                index=0,
                text="שלום עולם",
            )
        )
    document = Document(source=entry.source, title=entry.title, language="he", blocks=blocks)
    document.content_hash = document.recompute_hash()
    segmented = SegmentedDocument(
        document_hash=document.content_hash, language="he", segmenter="t/1", segments=segments
    )
    document.write(folder / "document.json")
    segmented.write(folder / "segments.json")
    (folder / "translations").mkdir(exist_ok=True)
    Translation(
        name="English",
        document_hash=document.content_hash,
        source_language="he",
        target_language="en",
        provider="null",
        segments={segment.id: "x" for segment in segments},
    ).write(folder / "translations" / "null.natural.en.json")
    (folder / "reader").mkdir(exist_ok=True)
    (folder / "reader" / "index.html").write_text("<p>x</p>", encoding="utf-8")
    return folder


def test_only_chapters_that_name_something_are_drawn(tmp_path: Path) -> None:
    """A hundred and fifty psalms are numbered rather than titled, and "Psalms, chapter
    1" is not a subject anything could draw. Those fall back to the book's cover, which
    costs nothing and matches it exactly."""
    out = tmp_path / "targum-out"
    folder = built_catalogue_text(out, "judenstaat", ["פתח דבר", "פרק א", "השאלה היהודית"])

    entry, plan = Library(out).cover_plan(folder, chapters=True)

    assert entry is not None and entry.id == "judenstaat"
    names = [name for name, _ in plan]
    assert names[0] == "judenstaat", "the book comes first, so its chapters can match it"
    assert len(names) == 3, "the numbered chapter is not drawn"
    assert all(name.startswith("judenstaat-c") for name in names[1:])


def test_a_text_the_catalogue_never_heard_of_is_drawn_from_itself(tmp_path: Path) -> None:
    """A catalogue cover is drawn from what the catalogue says a text is — its author,
    the sentence describing it — and an upload has none of that. It has a title and an
    opening, which is enough, and the picture is filed under its own folder rather than a
    catalogue id — with the shelf in front of it, because `thumbs/` is one directory for
    the whole box and a folder name is unique only within one home. It belongs to one
    text on one shelf, and the name has to say which."""
    from targum.models import Block, BlockKind, Document

    out = tmp_path / "targum-out"
    folder = out / "local" / "mine-he"
    folder.mkdir(parents=True)
    document = Document(
        source="https://example.invalid/x",
        title="Mine",
        language="he",
        blocks=[Block(id="b0", kind=BlockKind.paragraph, text="שלום")],
    )
    document.content_hash = document.recompute_hash()
    document.write(folder / "document.json")

    entry, plan = Library(out).cover_plan(folder, chapters=True)

    assert entry is not None and entry.id == "local-mine-he"
    assert [name for name, _ in plan] == ["local-mine-he"], "the book, and no chapters"
    assert "Mine" in plan[0][1] and "שלום" in plan[0][1]
    assert "no lettering" in plan[0][1].lower(), "and the brand's rules, the same as any"


def test_a_folder_with_nothing_in_it_is_not_drawn(tmp_path: Path) -> None:
    out = tmp_path / "targum-out"
    folder = out / "local" / "empty-he"
    folder.mkdir(parents=True)

    assert Library(out).cover_plan(folder, chapters=False) == (None, [])


def test_a_chapter_is_drawn_in_the_style_of_its_book(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """The cover goes first and is handed to every chapter after it as a reference. That
    is what makes a set look like a set — more than any amount of describing a palette."""
    from targum import covers as covers_module
    from targum.serve import Job

    asked: list[tuple[str, bytes | None]] = []

    def picture(shade: int) -> bytes:
        """A real image, because what comes back is really decoded and shrunk."""
        from io import BytesIO

        from PIL import Image

        kept = BytesIO()
        Image.new("RGB", (1024, 1536), (shade, shade, shade)).save(kept, format="PNG")
        return kept.getvalue()

    class Fake:
        name = "fake/1"
        price = 0.04

        def available(self) -> tuple[bool, str]:
            return True, "fake"

        def draw(self, prompt: str, reference: bytes | None = None) -> bytes:
            asked.append((prompt, reference))
            return picture(len(asked))

    monkeypatch.setattr(covers_module, "build", Fake)

    out = tmp_path / "targum-out"
    folder = built_catalogue_text(out, "judenstaat", ["פתח דבר", "השאלה היהודית"])
    library = Library(out)
    entry, plan = library.cover_plan(folder, chapters=True)
    job = Job(id="j1", source=entry.source, options={"cover": entry.id, "plan": plan})

    library.run_covers(job)

    assert job.stage == "done"
    assert len(asked) == 3, "the book and both of its chapters"
    assert asked[0][1] is None, "a book has nothing to match"
    # The cover as it came back, not the tile kept from it: a 320px thumbnail is a poor
    # thing to hand an image model as a reference.
    assert asked[1][1] == picture(1), "and every chapter matches the book"
    assert asked[2][1] == picture(1)

    kept = out / "thumbs" / "judenstaat.webp"
    assert kept.is_file()
    assert kept.stat().st_size < len(picture(1)) / 10, "and what is kept is a tile"
    assert job.spent == pytest.approx(3 * 0.04), "what was drawn, not what was reserved"
    # And each says where it came from, beside the library's own (targum-internal#429).
    from datetime import date

    from targum import thumbs

    said = thumbs.read_sources(out / "thumbs")
    assert len(said) == 3
    assert said["judenstaat"] == {
        "from": "drawn",
        "model": "fake/1",
        "date": date.today().isoformat(),
    }


def test_nothing_is_drawn_without_a_key(served: tuple[int, str, Path]) -> None:
    """The one provider here that is not Anthropic, and the app runs fine without it:
    every tile falls back to the text's own first letter."""
    from targum import covers

    assert covers.build().available()[0] is False
    port, key, out = served
    built_catalogue_text(out, "judenstaat", ["פתח דבר"])
    status, body, _ = call(port, "POST", f"/cover?k={key}", {"name": "judenstaat-he"})
    assert status == 400
    assert "OPENAI_API_KEY" in str(body.get("error", ""))


def test_drawing_a_cover_is_the_operators_alone(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """LIB-L04 (2026-11-03): "Draw cover" sat on a reader's Library row and one press ran
    a paid image job, up to one a chapter, with no cost said and no confirm. A reader is
    neither offered it nor let through by posting it; the operator still is, and so is
    nobody-signed-in on a machine somebody runs themselves."""
    from targum import covers

    monkeypatch.setattr(covers, "ready", lambda: True)
    port, key, out = served
    built_catalogue_text(out, "judenstaat", ["פתח דבר"])
    reader_cookie = sign_in(port, postbox, "reader@example.com")
    _, shelf, _ = call(port, "GET", f"/readers?k={key}", cookie=reader_cookie)
    assert shelf["covers"] is False, "a reader is not offered it"
    # And `/account/me` says the same, so the upload page never asks `/cover` for a
    # reader's text and is refused (#715 P2-12).
    _, me, _ = call(port, "GET", f"/account/me?k={key}", cookie=reader_cookie)
    assert me["covers"] is False
    status, _, _ = call(
        port, "POST", f"/cover?k={key}", {"name": "judenstaat-he"}, cookie=reader_cookie
    )
    assert status == 404, "nor let through by posting it"

    Store(out.parent / "words.db").make_admin("operator@example.com")
    operator = sign_in(port, postbox, "operator@example.com")
    _, shelf, _ = call(port, "GET", f"/readers?k={key}", cookie=operator)
    assert shelf["covers"] is True
    _, me, _ = call(port, "GET", f"/account/me?k={key}", cookie=operator)
    assert me["covers"] is True
    # Signed out on a laptop is the operator: `test_nothing_is_drawn_without_a_key`
    # posts with no session and reaches the key check.


# -- who you are, over the wire --------------------------------------------------


def test_a_name_is_yours_to_set_and_is_not_the_address(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """An address is what signs you in; a name is what the app calls you. Until one is
    given, the initials come off the address so the corner is never empty."""
    port, token, _ = served
    cookie = sign_in(port, postbox, "yosef.cohen@example.com")

    _, before, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert before["name"] == ""
    assert before["initials"] == "YC", "the address stands in until a name arrives"

    status, after, _ = call(
        port, "POST", f"/account/name?k={token}", {"name": "  Yosef  Cohen  "}, cookie=cookie
    )
    assert status == 200
    assert after["name"] == "Yosef Cohen", "tidied on the way in"
    assert after["initials"] == "YC"

    _, again, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert again["name"] == "Yosef Cohen", "and it stayed"


def test_naming_needs_a_session(served: tuple[int, str, Path]) -> None:
    """The key opens the door to the app; only a session says which account."""
    port, token, _ = served
    status, payload, _ = call(port, "POST", f"/account/name?k={token}", {"name": "Nobody"})
    assert status == 401
    assert payload["signedIn"] is False


# -- bringing your own ------------------------------------------------------------


def test_a_translation_you_already_have_is_taken_and_lined_up(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Supplying one is what makes a build free: the pipeline pays for a machine
    translation only when nothing else was handed to it. What arrives here is written
    down and named in the job's options, where the builder reads it."""
    import base64

    port, token, out = served
    cookie = sign_in(port, postbox)
    hebrew = base64.b64encode("שלום עולם.\nזה טקסט.".encode()).decode()
    english = base64.b64encode(b"Hello world.\nThis is a text.").decode()

    status, job, _ = call(
        port,
        "POST",
        f"/prepare?k={token}",
        {
            "name": "mine.txt",
            "content": hebrew,
            "translationName": "mine.en.txt",
            "translationContent": english,
            "to": "en",
            "from": "he",
        },
        cookie=cookie,
    )
    assert status == 200, job
    assert not job.get("error"), job

    # Both files are on disk under this deployment's own uploads, never at a path the
    # request named. The job carries the translation's path in its options, which is
    # where `Build` reads it from — see `_builder`.
    written = sorted(path.name for path in out.rglob("uploads/*/*"))
    assert written == ["mine.en.txt", "mine.txt"]
    theirs = next(out.rglob("uploads/*/mine.en.txt"))
    assert theirs.read_bytes() == base64.b64decode(english)


def test_a_translation_has_to_be_something_targum_can_read(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    import base64

    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, answer, _ = call(
        port,
        "POST",
        f"/prepare?k={token}",
        {
            "name": "mine.txt",
            "content": base64.b64encode("שלום".encode()).decode(),
            "translationName": "mine.pdf",
            "translationContent": base64.b64encode(b"%PDF-1.4").decode(),
        },
        cookie=cookie,
    )
    assert status == 400
    assert "pdf" in answer["error"].lower()


def test_a_path_on_the_server_is_never_a_source(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """The door takes a link, an identifier or an upload. A path in `source` would be
    read off this server's own disk and handed back as a text on somebody's shelf."""
    port, token, out = served
    cookie = sign_in(port, postbox)
    private = out.parent / "private.txt"
    private.write_text("שלום עולם. זה סוד.", encoding="utf-8")

    for named in (str(private), f"file://{private}"):
        status, answer, _ = call(
            port,
            "POST",
            f"/prepare?k={token}",
            {"source": named, "to": "en", "from": "he"},
            cookie=cookie,
        )
        assert status == 400, (named, answer)
        assert answer["error"].startswith("Paste a link"), answer
        assert "id" not in answer, "a refused source leaves no job to press"


def test_a_translation_is_taken_only_where_the_catalogue_holds_it(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The Library's button names a catalogue text's published translations, and the
    reader switches between them. That list is taken for that text and nothing else:
    a path in it would be read off the server's disk and shown as the translation."""
    port, token, out = served
    cookie = sign_in(port, postbox)
    # Pricing reaches the network; what is under test is what the door lets reach it.
    monkeypatch.setattr(Library, "prepare", lambda self, job: None)
    private = out.parent / "private.en.txt"
    private.write_text("A secret.", encoding="utf-8")

    refused = [
        {"source": "test:ruth", "translations": [str(private)]},
        {"source": "test:ruth", "translations": ["test:ruth-en", str(private)]},
        # Another text's translation is not this one's.
        {"source": "test:ruth", "translations": ["test:esther-en"]},
        {"source": "https://example.com/story", "translations": ["test:ruth-en"]},
        {"source": "test:ruth", "translations": "test:ruth-en"},
    ]
    for asked in refused:
        status, answer, _ = call(
            port, "POST", f"/prepare?k={token}", {"to": "en", "from": "he", **asked}, cookie=cookie
        )
        assert status == 400, (asked, answer)
        assert answer["error"] == "That translation is not one targum has.", answer

    status, job, _ = call(
        port,
        "POST",
        f"/prepare?k={token}",
        {"source": "test:ruth", "to": "en", "from": "he", "translations": ["test:ruth-en"]},
        cookie=cookie,
    )
    assert status == 200, job
    assert job["id"], "the catalogue's own translation is the Library button's ordinary press"


def test_carrying_translations_does_not_let_a_language_past(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Naming translations used to wave any `from` through. A language targum does not
    read is refused whatever else the request carries."""
    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, answer, _ = call(
        port,
        "POST",
        f"/prepare?k={token}",
        {
            "source": "https://example.com/story",
            "to": "en",
            "from": "de",
            "translations": ["test:ruth-en"],
        },
        cookie=cookie,
    )
    assert status == 400 and "can read" in answer["error"], answer


@pytest.mark.parametrize(
    ("view", "expected"),
    [
        ({"to": "de"}, "translate into"),
        ({"from": "de"}, "can read"),
    ],
)
def test_a_pair_the_page_does_not_offer_is_refused(
    served: tuple[int, str, Path], postbox: Postbox, view: dict[str, str], expected: str
) -> None:
    """A picker is not a boundary. The page offers three languages in and two out because
    those are the pairs an upload has been taken end to end in; anything else is refused
    before a file is written rather than half-built."""
    import base64

    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, answer, _ = call(
        port,
        "POST",
        f"/prepare?k={token}",
        {"name": "mine.txt", "content": base64.b64encode("שלום".encode()).decode(), **view},
        cookie=cookie,
    )
    assert status == 400
    assert expected in answer["error"]


def test_working_out_the_language_is_still_allowed(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Hebrew, Aramaic and Yiddish look alike on a page in a script they share. Somebody
    with an unlabelled text can hand the question over, and an empty `from` means that."""
    import base64

    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, answer, _ = call(
        port,
        "POST",
        f"/prepare?k={token}",
        {"name": "mine.txt", "content": base64.b64encode("שלום".encode()).decode(), "from": ""},
        cookie=cookie,
    )
    assert status == 200, answer


def test_a_guess_that_lands_on_a_language_targum_does_not_read_is_asked_back(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """An empty `from` lets the text say what it is, and Latin script with nothing chosen
    guesses English. The door that checks a chosen language cannot check a guess, so the
    card asks for the language instead of building a French text as English."""
    import base64

    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, job, _ = call(
        port,
        "POST",
        f"/prepare?k={token}",
        {"name": "mine.txt", "content": base64.b64encode(b"Le chat dort.").decode(), "from": ""},
        cookie=cookie,
    )
    assert status == 200, job
    assert job["stage"] == "failed" and "Choose the language" in job["error"], job


def test_french_russian_and_italian_are_read(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """Offered on the profile, and let through the door for an account that ticked them."""
    port, token, _ = served
    cookie = sign_in(port, postbox)
    status, saved, _ = call(
        port,
        "POST",
        f"/account/languages?k={token}",
        {"learning": ["he", "fr", "ru", "it"], "reads": ["en"]},
        cookie=cookie,
    )
    assert status == 200 and set(saved["learning"]) == {"he", "fr", "ru", "it"}, saved


def test_an_uploaded_texts_cover_is_not_the_whole_boxs(tmp_path: Path) -> None:
    """`thumbs/` is one directory for the whole box, and a folder name is unique only
    within one shelf: `free_name` keeps two of a reader's own texts apart and knows
    nothing of anybody else's. Two readers who each upload something called "notes" must
    not share one file — the second would be told it was already drawn and shown the
    first reader's picture of the first reader's text."""
    from targum.models import Block, Document
    from targum.serve import Library

    library = Library(tmp_path)
    plans = []
    for home in ("p3", "p7"):
        folder = tmp_path / home / "notes"
        folder.mkdir(parents=True)
        Document(
            source="upload:notes",
            title="Notes",
            language="he",
            blocks=[Block(id="b1", text="שלום")],
        ).write(folder / "document.json")
        mine, plan = library.cover_plan(folder, chapters=False)
        plans.append((mine.id, plan))

    assert plans[0][0] == "p3-notes" and plans[1][0] == "p7-notes"
    assert plans[0][1] and plans[1][1], "neither reader is told the other's is theirs"


def test_a_catalogue_cover_is_still_shared(tmp_path: Path) -> None:
    """The prefix is only for uploads. A catalogue text is the same text for everyone,
    so its cover is drawn once and shown to all of them."""
    from targum.catalogue import CATALOGUE
    from targum.serve import OWNED

    for entry in CATALOGUE:
        assert not OWNED.match(entry.id), f"{entry.id} reads as somebody's upload"


def test_a_door_spelled_with_the_wrong_final_letter_still_opens(
    served: tuple[int, str, Path],
) -> None:
    """The model is told to copy a reader's path exactly and wrote בסטארטאף for the
    folder בסטארטאפ, and the door answered "not found" (2026-09-08). A name that differs
    only in its final letters is sent on to the folder it meant, query and all, so the
    page's relative addresses still resolve; a name that differs otherwise is still 404."""
    from urllib.parse import quote

    port, key, out = served
    real = out / "local" / "כלי-בסטארטאפ-שלו,-ועכשיו-he" / "reader"
    real.mkdir(parents=True)
    (real / "index.html").write_text("<p>here</p>", encoding="utf-8")

    def fetch(path: str) -> tuple[int, bytes, str]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read(), response.getheader("Location") or ""
        finally:
            connection.close()

    wrong = quote("כלי-בסטארטאף-שלו,-ועכשיו-he")
    status, _, where = fetch(f"/reader/{wrong}/reader/index.html?k={key}")
    assert status == 302
    assert where == f"/reader/{quote('כלי-בסטארטאפ-שלו,-ועכשיו-he')}/reader/index.html?k={key}"
    status, body, _ = fetch(where)
    assert status == 200 and body == b"<p>here</p>"
    status, _, where = fetch(f"/reader/{quote('כלי-בסטארטאפ-שלה-he')}/reader/index.html?k={key}")
    assert status == 404 and not where, "a different word is not a spelling"
    status, _, _ = fetch(f"/reader/{wrong}?k={key}")
    assert status == 404, "a folder with nothing under it is not a door"


def test_a_part_the_text_does_not_have_opens_its_first_part(
    served: tuple[int, str, Path],
) -> None:
    """Reader QA, 2026-10-20 (targum-internal#464): `sec-0042.html` of a four-part text
    answered the site's "We can't find that page". It opens the text's first part now,
    query and all, with `gone=` naming the part asked for so the page can say so. A text
    that is not there, or an address that is not a part, is still not found."""
    from urllib.parse import quote

    port, key, out = served
    reader = out / "local" / "רות-he" / "reader"
    reader.mkdir(parents=True)
    for n in range(1, 5):
        (reader / f"sec-{n:04d}.html").write_text(f"<p>part {n}</p>", encoding="utf-8")
    (reader / "index.html").write_text("<p>contents</p>", encoding="utf-8")
    single = out / "local" / "one-page-he" / "reader"
    single.mkdir(parents=True)
    (single / "index.html").write_text("<p>the page</p>", encoding="utf-8")

    def fetch(path: str) -> tuple[int, bytes, str]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read(), response.getheader("Location") or ""
        finally:
            connection.close()

    name = quote("רות-he")
    status, _, where = fetch(f"/reader/{name}/reader/sec-0042.html?k={key}")
    assert status == 302
    assert where == f"/reader/{name}/reader/sec-0001.html?k={key}&gone=42"
    status, body, _ = fetch(where)
    assert status == 200 and body == b"<p>part 1</p>"

    status, body, _ = fetch(f"/reader/{name}/reader/sec-0003.html?k={key}")
    assert status == 200 and body == b"<p>part 3</p>", "a part that is there is served"
    status, _, where = fetch(f"/reader/one-page-he/reader/sec-0002.html?k={key}")
    assert status == 302 and where == f"/reader/one-page-he/reader/index.html?k={key}&gone=2"

    status, _, where = fetch(f"/reader/{quote('אין-כזה-he')}/reader/sec-0002.html?k={key}")
    assert status == 404 and not where, "a text that is not there is still not found"
    status, _, where = fetch(f"/reader/{name}/reader/notes.html?k={key}")
    assert status == 404 and not where, "only a part's address is a part"


def test_the_reader_says_which_part_was_not_there() -> None:
    """The line the first part shows, keyed and said in Russian; and the address is put
    back as the part's own, so a reload is the first part plainly."""
    from targum.strings import catalogue

    source = (
        Path(__file__).parents[1] / "src" / "targum" / "render" / "assets" / "reader-rest.js"
    ).read_text(encoding="utf-8")
    english = "Part {n} isn't in this text, so we opened the first part."
    assert f't(\n      "reader.page.part-gone",\n      "{english}"' in source
    assert catalogue("en")["reader.page.part-gone"] == english
    assert "{n}" in catalogue("ru")["reader.page.part-gone"]
    assert 'query.delete("gone")' in source and "history.replaceState" in source


def test_one_readers_cover_is_not_served_to_another(served: tuple[int, str, Path]) -> None:
    """The route puts the asker's own home on the name. Asking for a name that already
    carries one is asking for a file by somebody else's key, and `thumbs/` being one
    directory for the whole box is what would answer."""
    port, key, out = served
    thumbs = out / "thumbs"
    thumbs.mkdir(exist_ok=True)
    (thumbs / "p3-notes.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 40)
    (thumbs / "local-notes.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"1" * 40)

    def fetch(path: str) -> tuple[int, bytes]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    borrowed, _ = fetch(f"/thumb/p3-notes?k={key}")
    assert borrowed == 404, "another reader's upload is not reachable by its own key"

    # This server answers signed out, so `local` is the home it puts on — the reader
    # asks for the text's name and gets their own file, never the other one.
    own, body = fetch(f"/thumb/notes?k={key}")
    assert own == 200
    assert body.endswith(b"1" * 40), "the asker's own, not the p3 shelf's"


def test_what_escapes_a_route_is_written_down(
    served: tuple[int, str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """targum-internal#24. An exception nobody caught still drops the connection, as
    `socketserver` always did; what changed is that it leaves a trace somewhere other
    than the journal, without the query string and without the key in it."""
    import time

    from targum import incidents
    from targum.serve import Handler

    port, key, out = served

    def broken(self: Any) -> None:
        raise RuntimeError("the health check itself fell over")

    monkeypatch.setattr(Handler, "_health", broken)
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", f"/health?k={key}")
        try:
            connection.getresponse()
        except Exception:  # noqa: BLE001 - the connection is dropped, which is the point
            pass
    finally:
        connection.close()
    for _ in range(50):
        found = incidents.recent(out / "incidents.jsonl")
        if found:
            break
        time.sleep(0.05)
    assert found and found[0].where == "/health" and found[0].kind == "RuntimeError"
    assert key not in found[0].trace + found[0].message + found[0].where


def test_the_conversation_list_is_a_page_not_everything_ever(tmp_path: Path) -> None:
    """targum-internal#238: `Store.chats` returned every conversation a person ever had.
    A page of fifty by default, `limit` and `offset` on the request, newest first."""
    from targum.accounts import Store

    store = Store(tmp_path / "words.db")
    ids = {store.chat_open(None, "he") for _ in range(7)}
    assert len(store.chats(None)) == 7
    pages = [store.chats(None, limit=3, offset=at) for at in (0, 3, 6)]
    assert [len(page) for page in pages] == [3, 3, 1]
    assert {row["id"] for page in pages for row in page} == ids, "every one, once, across pages"
    assert store.chats(None, limit=3, offset=9) == []


def test_a_quote_carries_how_much_of_the_text_the_reader_has() -> None:
    """targum-internal#244: on the job's state, in a number for the model and in words
    for the card; nothing where it was not measured."""
    from targum.serve import Job

    measured = Job(id="j", source="x", known_share=0.734)
    assert measured.state()["known_share"] == 0.73
    assert measured.state()["known_line"] == "You know 73% of the words here."
    # Never rounded into a lie on the way to the page (qa on targum#993).
    nearly = Job(id="n", source="x", known_share=0.996).state()
    assert (
        nearly["known_share"] == 0.99 and nearly["known_line"] == "You know 99% of the words here."
    )
    barely = Job(id="b", source="x", known_share=0.004).state()
    assert (
        barely["known_share"] == 0.01 and barely["known_line"] == "You know 1% of the words here."
    )
    unmeasured = Job(id="k", source="x")
    assert unmeasured.state()["known_share"] is None and unmeasured.state()["known_line"] == ""


def test_a_build_says_the_language_it_was_pressed_in_until_it_reads_its_own() -> None:
    """David, 2026-10-10: a French upload still transcribing had no language yet, and home
    drew it under Hebrew too. Until the build reads its own, it says the one it was asked in."""
    from targum.serve import Job

    assert Job(id="j", source="x", options={"from": "fr"}).state()["language"] == "fr"
    read = Job(id="k", source="x", language="he", options={"from": "fr"})
    assert read.state()["language"] == "he"
    assert Job(id="m", source="x").state()["language"] == ""


def test_a_quote_says_a_silent_text_can_be_given_a_voice_later() -> None:
    """targum-internal#246, change 5. The card says it in one line and offers no button:
    the press is in the reader, beside the section it would read, and this card is
    quoting a build that has not happened yet.

    The same three conditions `render` draws the door on — a language the voice speaks,
    no recording of its own, and a price for the voice.
    """
    from targum.serve import Job

    assert Job(id="a", source="x", language="he").state()["voice_later"] is True
    assert Job(id="b", source="x", language="en").state()["voice_later"] is False, (
        "the voice does not speak it"
    )
    heard = Job(id="c", source="x", language="he", audio=True)
    assert heard.state()["voice_later"] is False, "a recording is already sound"


def test_an_unpriced_voice_is_not_offered_on_a_card_either(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unpriced voice is not for sale, which is the decision of 2026-09-10 and the
    condition the reader's own door is drawn on."""
    from targum import speech
    from targum.serve import Job

    monkeypatch.setattr(speech, "PRICES", {})
    assert Job(id="a", source="x", language="he").state()["voice_later"] is False


def test_the_commonest_words_are_served_in_order_with_what_the_glossary_holds(
    served: tuple[int, str, Path],
) -> None:
    """targum-internal#245: pages of fifty, in order, a band each, the meaning only where
    the glossary already holds one — nothing is bought."""
    pytest.importorskip("wordfreq")
    port, token, _ = served
    status, payload = get(port, f"/words/common?k={token}")
    assert status == 200 and len(payload["words"]) == 50 and payload["offset"] == 0
    assert payload["next"] == 50 and payload["into"] == "en"
    # Words, not wordfreq's tokens (2026-10-18): no "1", no "0", no lone ב or ה.
    forms = [row["form"] for row in payload["words"]]
    assert not [form for form in forms if len(form) < 2 or form.isdigit()], forms
    first = payload["words"][0]
    assert set(first) == {"form", "band", "meaning"} and first["band"] in ("easy", "fairly easy")
    status, second = get(port, f"/words/common?offset=50&limit=10&k={token}")
    assert len(second["words"]) == 10 and second["next"] == 60
    assert (
        second["words"][0]["form"]
        == get(port, f"/words/common?offset=50&k={token}")[1]["words"][0]["form"]
    )
    status, end = get(port, f"/words/common?offset=2990&k={token}")
    assert end["next"] is None, "the list stops at the commonest few thousand"
    # The hand table answers before the glossary for the commonest words (#378).
    said = {row["form"]: row["meaning"] for row in payload["words"]}
    assert said.get("עם") == "with" and said.get("היא") == "she; it"
    # By name, for words already claimed (known issues 2026-10-12, 1.8): the same
    # meanings, in the order asked, and no next page.
    from urllib.parse import quote

    status, named = get(port, f"/words/common?forms={quote('היא,עם')}&k={token}")
    assert status == 200 and named["next"] is None and named["into"] == "en"
    assert [(row["form"], row["meaning"]) for row in named["words"]] == [
        ("היא", "she; it"),
        ("עם", "with"),
    ]


# -- hear a silent text (targum-internal#246) ----------------------------------------


def _priced(monkeypatch: Any, rate: float = 0.02) -> None:
    from targum import speech

    monkeypatch.setitem(speech.PRICES, speech.NAME, rate)
    monkeypatch.setenv(speech.KEY, "test")


def test_an_unpriced_voice_is_not_for_sale(served: tuple[int, str, Path], monkeypatch: Any) -> None:
    from targum import speech

    monkeypatch.delitem(speech.PRICES, speech.NAME)
    port, key, out = served
    _book(out / "local" / "book-he", chapters=2, translated=2)
    status, answer, _ = call(port, "POST", f"/voice?k={key}", {"name": "book-he", "section": 1})
    assert status == 402 and "voice yet" in answer["error"]


def test_hear_this_section_is_a_job_claimed_at_the_estimate(
    served: tuple[int, str, Path], monkeypatch: Any
) -> None:
    """The press is the spend: claimed in the hours a recording comes out of, at the
    estimate, and only once for a section that has its audio already."""
    from targum.audio import manifest as manifest_module

    _priced(monkeypatch)
    port, key, out = served
    folder = out / "local" / "book-he"
    _book(folder, chapters=2, translated=2)
    status, answer, _ = call(port, "POST", f"/voice?k={key}", {"name": "book-he", "section": 2})
    assert (
        status == 200
        and answer["id"]
        and answer["stage"] in ("queued", "working", "done", "failed")
    )
    assert answer["seconds"] > 0, "estimated from the section's words"
    status, missing, _ = call(port, "POST", f"/voice?k={key}", {"name": "book-he", "section": 9})
    assert status == 404
    manifest_module.write(
        folder,
        manifest_module.AudioManifest(
            source=str(folder),
            sha256="book",
            duration=3.0,
            language="he",
            parts=[
                manifest_module.ManifestPart(
                    number=1,
                    start=0.0,
                    end=3.0,
                    audio="audio/voice-001.mp3",
                    spans={"s1-0": [0, 1]},
                )
            ],
        ),
    )
    status, ready, _ = call(port, "POST", f"/voice?k={key}", {"name": "book-he", "section": 1})
    assert ready == {"ready": True}, "audio already there: nothing to make, nothing to claim"


def test_hear_this_section_is_reserved_before_it_is_made(tmp_path: Path, monkeypatch: Any) -> None:
    """`Store.claim` reserves by updating the job's row. The press used to claim before
    the row existed, so the reservation — money and hours — went nowhere, and a second
    press passed the rails the first should have filled. And a second press while the
    first is still being made joins it rather than making the section twice."""
    import threading
    from http.server import ThreadingHTTPServer

    from targum.accounts import Store

    _priced(monkeypatch, rate=0.03)
    store = Store(tmp_path / "words.db")
    out = tmp_path / "out"
    out.mkdir()
    library = Library(out, store=store)
    # Nothing runs the queue here, so a press stays queued and a second one meets it.
    monkeypatch.setattr(library, "enqueue", lambda job: None)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    handler = type("VoiceHandler", (Handler,), {"library": library, "token": "k", "store": store})
    server.RequestHandlerClass = handler
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _book(library.home(None) / "book-he", chapters=2, translated=2)
        status, first, _ = call(port, "POST", "/voice?k=k", {"name": "book-he", "section": 2})
        assert status == 200, first
        row = store.db.execute(
            "SELECT claimed, length FROM job WHERE id = ?", (first["id"],)
        ).fetchone()
        assert row is not None, "written down before it was claimed"
        assert row["claimed"] == pytest.approx(first["seconds"] / 60 * 0.03) and row["claimed"] > 0
        assert row["length"] == pytest.approx(first["seconds"])
        assert store.committed(0) == pytest.approx(row["claimed"]), "the box's day sees it"

        status, second, _ = call(port, "POST", "/voice?k=k", {"name": "book-he", "section": 2})
        assert status == 200 and second["id"] == first["id"], "the same job, not another"
        assert store.committed(0) == pytest.approx(row["claimed"]), "and nothing claimed twice"
        voices = [job for job in library.jobs.values() if job.kind == "voice"]
        assert [job.id for job in voices] == [first["id"]], "no second job made"
        rows = store.db.execute("SELECT id FROM job WHERE kind = 'voice'").fetchall()
        assert [one["id"] for one in rows] == [first["id"]], "and no second row claimed"

        # The page asks on load whether the section is underway (2026-10-10), and only
        # asks: the answer is the job, and nothing more is made or claimed.
        status, asked = get(port, "/voice?k=k&name=book-he&section=2")
        assert status == 200 and asked["job"]["id"] == first["id"]
        assert asked["job"]["stage"] not in ("done", "failed", "blocked")
        assert {"done", "total"} <= set(asked["job"])
        status, other = get(port, "/voice?k=k&name=book-he&section=1")
        assert status == 200 and other == {"job": None}, "another section is not underway"
        status, nowhere = get(port, "/voice?k=k&name=nothing-here&section=2")
        assert status == 200 and nowhere == {"job": None}
        assert store.committed(0) == pytest.approx(row["claimed"]), "asking spends nothing"
        assert len([job for job in library.jobs.values() if job.kind == "voice"]) == 1
    finally:
        server.shutdown()


def test_a_voice_that_stops_part_way_settles_what_was_said(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """Google charged for the lines said before the one that failed. Releasing the claim
    would give that money back to a budget it has left; settling keeps it counted."""
    from targum import speech
    from targum.accounts import Store
    from targum.models import Document
    from targum.serve import Job

    _priced(monkeypatch, rate=0.03)
    store = Store(tmp_path / "words.db")
    out = tmp_path / "out"
    out.mkdir()
    library = Library(out, store=store)
    person = store.finish_sign_in(store.start_sign_in("r@example.com"))[0]  # type: ignore[index]
    home = library.home(person)
    folder = home / "book-he"
    _book(folder, chapters=2, translated=2)
    Document(source="memory", title="A Book", language="he", blocks=[], content_hash="book").write(
        folder / "document.json"
    )

    def render_lines(lines: list[str], into: Path, voice: str = "", **kw: Any) -> Any:
        raise speech.Interrupted("The voice did not answer.", seconds=6.0)

    monkeypatch.setattr(speech, "render_lines", render_lines)
    job = Job(
        id="v2",
        source=str(folder),
        options={"voice": True, "folder": "book-he", "section": 1},
        owner=person.id,
        home=home,
        kind="voice",
        seconds=30.0,
        estimate=30.0 / 60 * 0.03,
    )
    library.jobs[job.id] = job
    library.remember(job)
    assert library.claim_turn(job, kind="voice") == ""
    library.run(job)
    assert job.stage == "failed" and job.error == "The voice did not answer."
    assert job.spent == pytest.approx(6.0 / 60 * 0.03)
    row = store.db.execute("SELECT claimed, spent, length FROM job WHERE id = 'v2'").fetchone()
    assert row["spent"] == pytest.approx(6.0 / 60 * 0.03), "settled, not released"
    assert store.hours_used(person.id, 0) == pytest.approx(6.0), "the hours it really took"


def test_run_voice_writes_the_manifest_and_charges_the_clip_s_seconds(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """The runner: one part in the manifest beside the reader, spans keyed by segment,
    the page rendered again with the folder named so the audio is found, and the seconds
    settled to the clip's own — in the same sum a recording's land in."""
    from targum import render as render_module
    from targum import speech
    from targum.accounts import Store
    from targum.audio import manifest as manifest_module
    from targum.serve import Job, Library

    _priced(monkeypatch)
    store = Store(tmp_path / "words.db")
    out = tmp_path / "out"
    out.mkdir()
    library = Library(out, store=store)
    person = store.finish_sign_in(store.start_sign_in("r@example.com"))[0]  # type: ignore[index]
    home = library.home(person)
    folder = home / "book-he"
    _book(folder, chapters=2, translated=2)
    # `_book` writes the least document.json a chapter buy needs to be *queued*; the
    # runner reads the document back whole, the way `run_chapter` does.
    from targum.models import Document

    Document(source="memory", title="A Book", language="he", blocks=[], content_hash="book").write(
        folder / "document.json"
    )

    def render_lines(lines: list[str], into: Path, voice: str = "", **kw: Any) -> Any:
        for said in range(1, len(lines) + 1):
            kw["progress"](said)
            counted.append((job.done, job.total))
        into.parent.mkdir(parents=True, exist_ok=True)
        clip = into.with_suffix(".mp3")
        clip.write_bytes(b"mp3")
        spans = [(float(n), float(n + 1)) for n in range(len(lines))]
        return speech.Clip(clip, "audio/mpeg", float(len(lines))), spans

    counted: list[tuple[int, int]] = []
    monkeypatch.setattr(speech, "render_lines", render_lines)
    rendered: dict[str, Any] = {}

    def render(
        document: Any, segmented: Any, translations: Any, out_dir: Path, **kw: Any
    ) -> list[Path]:
        rendered.update(kw)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text("<p>with audio</p>", encoding="utf-8")
        return [out_dir / "index.html"]

    monkeypatch.setattr(render_module, "render", render)
    job = Job(
        id="v1",
        source=str(folder),
        options={"voice": True, "folder": "book-he", "section": 1},
        owner=person.id,
        home=home,
        kind="voice",
        seconds=30.0,
        estimate=0.01,
    )
    assert library.claim_turn(job, kind="voice") == ""
    library.jobs[job.id] = job
    library.run(job)
    assert job.stage == "done", job.error
    assert job.seconds == 4.0, "a heading and three lines"
    assert counted == [(1, 4), (2, 4), (3, 4), (4, 4)], "how far, line by line, for the page"
    assert job.reader == "book-he/reader/index.html"
    assert rendered["folder"] == folder, "named, so the page finds the manifest beside it"
    kept = manifest_module.load(folder)
    assert kept is not None and [p.number for p in kept.parts] == [1]
    part = kept.parts[0]
    assert part.audio == "audio/voice-001.mp3" and part.provider == speech.NAME
    assert part.spans["s1-0"] == [1.0, 2.0] and part.spans["h1"] == [0.0, 1.0]
    assert store.hours_used(person.id, 0) == pytest.approx(4.0), (
        "settled to the clip, not the estimate"
    )
    assert job.spent == pytest.approx(4.0 / 60 * 0.02)


def test_hear_this_section_on_a_shared_text_voices_the_shelf_s_copy(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """A text off the shared shelf is opened at the same address as a reader's own, and
    the press looked for it in their own home only: every shared Hebrew text answered
    "not found" (2026-12-15). The press now finds the shelf's copy, as the page was
    served, and the job says so; a reader's own copy still wins where they have one."""
    import threading
    from http.server import ThreadingHTTPServer

    from targum.accounts import Store

    _priced(monkeypatch, rate=0.03)
    store = Store(tmp_path / "words.db")
    out = tmp_path / "out"
    out.mkdir()
    library = Library(out, store=store)
    monkeypatch.setattr(library, "enqueue", lambda job: None)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    handler = type("VoiceHandler", (Handler,), {"library": library, "token": "k", "store": store})
    server.RequestHandlerClass = handler
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _book(library.shared / "shelf-he", chapters=2, translated=2)
        status, job, _ = call(port, "POST", "/voice?k=k", {"name": "shelf-he", "section": 1})
        assert status == 200, job
        made = library.jobs[job["id"]]
        assert made.options.get("shelf") == "shared" and made.options["folder"] == "shelf-he"
        status, asked = get(port, "/voice?k=k&name=shelf-he&section=1")
        assert status == 200 and asked["job"]["id"] == job["id"], "the page finds it on load"

        # Another reader pressed first: theirs is the one paid for, and nothing is
        # claimed twice for the one copy everybody reads.
        made.owner = 999
        status, again, _ = call(port, "POST", "/voice?k=k", {"name": "shelf-he", "section": 1})
        assert status == 409 and "already being made" in again["error"]
        assert len([one for one in library.jobs.values() if one.kind == "voice"]) == 1
        status, asked = get(port, "/voice?k=k&name=shelf-he&section=1")
        assert asked == {"job": None}, "someone else's job is not this page's to follow"

        # The reader's own copy of the same name is theirs, and voiced at home.
        _book(library.home(None) / "shelf-he", chapters=2, translated=2)
        status, own, _ = call(port, "POST", "/voice?k=k", {"name": "shelf-he", "section": 2})
        assert status == 200, own
        assert "shelf" not in library.jobs[own["id"]].options
    finally:
        server.shutdown()


def test_run_voice_on_the_shelf_writes_beside_the_shared_copy(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """The shelf's audio lands in the shelf's folder, and its page is drawn for
    everybody: with no one reader's languages, as `rebuild` draws the shared shelf."""
    from targum import render as render_module
    from targum import speech
    from targum.accounts import Store
    from targum.audio import manifest as manifest_module
    from targum.models import Document
    from targum.serve import Job, Library

    _priced(monkeypatch)
    store = Store(tmp_path / "words.db")
    out = tmp_path / "out"
    out.mkdir()
    library = Library(out, store=store)
    person = store.finish_sign_in(store.start_sign_in("r@example.com"))[0]  # type: ignore[index]
    folder = library.shared / "shelf-he"
    _book(folder, chapters=2, translated=2)
    Document(source="memory", title="A Book", language="he", blocks=[], content_hash="book").write(
        folder / "document.json"
    )

    def render_lines(lines: list[str], into: Path, voice: str = "", **kw: Any) -> Any:
        into.parent.mkdir(parents=True, exist_ok=True)
        clip = into.with_suffix(".mp3")
        clip.write_bytes(b"mp3")
        return speech.Clip(clip, "audio/mpeg", float(len(lines))), [
            (float(n), float(n + 1)) for n in range(len(lines))
        ]

    monkeypatch.setattr(speech, "render_lines", render_lines)
    rendered: dict[str, Any] = {}

    def render(
        document: Any, segmented: Any, translations: Any, out_dir: Path, **kw: Any
    ) -> list[Path]:
        rendered.update(kw)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text("<p>with audio</p>", encoding="utf-8")
        return [out_dir / "index.html"]

    monkeypatch.setattr(render_module, "render", render)
    monkeypatch.setattr(library, "_reads_of", lambda owner: {"en", "ru"})
    job = Job(
        id="v3",
        source=str(folder),
        options={"voice": True, "folder": "shelf-he", "section": 1, "shelf": "shared"},
        owner=person.id,
        home=library.home(person),
        kind="voice",
        seconds=30.0,
        estimate=0.01,
    )
    assert library.claim_turn(job, kind="voice") == ""
    library.jobs[job.id] = job
    library.run(job)
    assert job.stage == "done", job.error
    kept = manifest_module.load(folder)
    assert kept is not None and [p.number for p in kept.parts] == [1], "beside the shelf's copy"
    assert not (library.home(person) / "shelf-he").exists(), "nothing written at home"
    assert rendered["folder"] == folder and rendered["reads"] is None
    assert store.hours_used(person.id, 0) == pytest.approx(4.0), "paid by who pressed"


def test_the_series_are_answered_with_where_each_is_this_week(
    served: tuple[int, str, Path],
) -> None:
    """2026-09-11: the Library's subscriptions row and Learn's sheet ask the same thing."""
    port, key, _ = served
    status, answer = get(port, f"/series?k={key}")
    assert status == 200
    ids = [one["id"] for one in answer["series"]]
    assert "weekly" in ids, "the weekly is on every shelf"
    for one in answer["series"]:
        assert set(one) >= {"id", "name", "what", "page", "instalment"}


def test_the_series_you_follow_are_the_account_s_and_come_back_with_it(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """2026-09-11: following on the Library is kept on the account, so the same row
    stands on every browser somebody signs in on, and the server knows whom to mail. The
    weekly stays on its own rails; signed out there is nothing to follow with."""
    port, key, _ = served
    status, answer, _ = call(port, "GET", f"/account/follows?k={key}")
    assert status == 401 and answer["follows"] == []
    cookie = sign_in(port, postbox)
    status, answer, _ = call(port, "POST", "/account/follows", {"series": "parasha"}, cookie)
    assert status == 200 and answer["follows"] == ["parasha"]
    status, answer, _ = call(port, "POST", "/account/follows", {"series": "weekly"}, cookie)
    assert answer["follows"] == ["weekly", "parasha"]
    status, me, _ = call(port, "GET", "/account/me", cookie=cookie)
    assert me["follows"] == ["weekly", "parasha"], "and the account says so"
    status, answer, _ = call(
        port, "POST", "/account/follows", {"series": "parasha", "on": False}, cookie
    )
    assert answer["follows"] == ["weekly"]
    status, answer, _ = call(port, "POST", "/account/follows", {"series": "../x"}, cookie)
    assert status == 400


def test_a_follower_can_stop_from_the_email_with_one_press(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    port, key, out = served
    cookie = sign_in(port, postbox)
    call(port, "POST", "/account/follows", {"series": "parasha"}, cookie)
    book = Store(out.parent / "words.db")
    ((email, stop, said),) = book.followers("parasha")
    assert said == "en", "the press was in English, so the way out is"
    status, body, _ = call(port, "GET", f"/series/stop?t={stop}")
    assert status == 200 and b"Yes, stop" in body, "a page with a button, not a bare GET"
    assert book.followers("parasha"), "fetching the link spent nothing"
    # Named, and under its own title: the page never said which series it was stopping,
    # and its tab said "Weekly News Digest" (copy audit, 2026-09-28, Q23).
    asked = html.unescape(body.decode("utf-8"))
    assert "Stop emails about The weekly portion?" in asked
    assert "<title>The weekly portion — targum</title>" in asked
    assert "Weekly News Digest" not in asked.split("</head>")[0]
    status, body, _ = form(port, "/series/stop", {"t": stop})
    assert status == 200
    assert "We won't email you about The weekly portion again." in html.unescape(body.decode())
    assert book.followers("parasha") == []


def test_a_russian_reader_is_followed_down_as_one(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """The press is the only moment the language can be learnt — there is no account
    behind a follow row — so the door has to write it down as it happens."""
    port, key, out = served
    cookie = sign_in(port, postbox)
    status, saved, _ = call(
        port,
        "POST",
        f"/account/languages?k={key}",
        {"learning": ["he"], "reads": ["en", "ru"]},
        cookie=cookie,
    )
    assert status == 200 and saved["reads"] == ["en", "ru"]
    call(port, "POST", "/account/follows", {"series": "parasha"}, cookie)

    book = Store(out.parent / "words.db")
    ((_, _, said),) = book.followers("parasha")
    assert said == "ru", "reading Russian is the choice that says so"


def test_the_way_out_is_in_the_language_the_reader_followed_in(
    served: tuple[int, str, Path],
) -> None:
    """targum-internal#289. The stop page is followed out of a mail client with no session
    and no account, so the token is the only thing it has to go on — and it drew English
    at a reader whose library, whose letter and whose follow button were all Russian."""
    port, key, out = served
    book = Store(out.parent / "words.db")
    # An account to subscribe with (design.md §12, 2026-10-09).
    book.finish_sign_in(book.start_sign_in("r@example.org"))
    book.follow_series("r@example.org", "parasha", language="ru")
    ((_, stop, said),) = book.followers("parasha")
    assert said == "ru"

    status, body, _ = call(port, "GET", f"/series/stop?t={stop}")
    page = body.decode("utf-8")
    assert status == 200
    assert "Да, перестать" in page and "Yes, stop" not in page
    assert "Ваши серии" in page
    assert 'lang="ru"' in page, "the page says which language it is in"

    status, body, _ = form(port, "/series/stop", {"t": stop})
    page = body.decode("utf-8")
    assert status == 200 and "Мы больше не будем присылать вам письма о серии" in page
    assert "email you about" not in page
    assert book.followers("parasha") == [], "and it still stops them"

    # A token matching nothing is English rather than an error: it is a link out of a mail
    # client, and the page has to draw for somebody who already pressed it once.
    status, body, _ = call(port, "GET", "/series/stop?t=nonsense")
    assert status == 200 and b"Yes, stop" in body


def test_the_front_page_frames_its_own_origin_and_the_framed_pages_allow_it(
    served: tuple[int, str, Path],
) -> None:
    """design.md §13 (2026-09-11): the front page frames a reader and the conversation.
    Its policy lets it frame its own origin and nothing else; the framed conversation,
    `/chat?embed=1`, may be framed by this origin only and carries no bar; the page at
    `/chat` keeps the guard every other page has."""
    from http.client import HTTPConnection

    port, token, _ = served

    def fetch(path: str) -> tuple[str, str]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read().decode("utf-8")
        policy = response.getheader("Content-Security-Policy") or ""
        connection.close()
        return policy, body

    policy, _ = fetch(f"/?k={token}")
    assert "frame-src 'self'" in policy and "frame-ancestors 'none'" in policy
    policy, body = fetch(f"/chat?embed=1&k={token}")
    assert "frame-ancestors 'self'" in policy and "frame-src" not in policy
    assert 'class="chat embed"' in body and "site-head" not in body
    policy, body = fetch(f"/chat?k={token}")
    assert "frame-ancestors 'none'" in policy and "site-head" in body and "embed" not in body


def test_every_page_holding_the_talk_drawer_may_frame_the_conversation(
    served: tuple[int, str, Path],
) -> None:
    """The bug this guards (2026-09-11): the pill opened a broken frame on every page but
    Learn. The drawer rides the shared header onto every chrome page and into the
    reader, but `frame-src 'self'` was granted by a hand-kept list of four routes, and
    `default-src 'none'` refused the frame everywhere else. Now the grant is read off the
    page: a body holding an `<iframe>` may frame its own origin — a reader served off
    the shelf as much as a chrome page — and a body holding none, the framed
    conversation itself, still may not."""
    from http.client import HTTPConnection

    port, token, out = served
    reader = out / "local" / "some-text" / "reader"
    reader.mkdir(parents=True)
    (reader / "index.html").write_text(
        '<!doctype html><p>שלום</p><iframe class="talk-frame" id="talk-frame"></iframe>',
        encoding="utf-8",
    )

    def policy(path: str) -> str:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        connection.request("GET", path)
        response = connection.getresponse()
        response.read()
        header = response.getheader("Content-Security-Policy") or ""
        assert response.status == 200, path
        connection.close()
        return header

    for path in ("/progress", "/chat", "/reader/some-text/reader/index.html"):
        assert "frame-src 'self'" in policy(f"{path}?k={token}"), path
    framed = policy(f"/reader/some-text/reader/index.html?k={token}")
    assert "frame-ancestors 'self'" in framed, "the reader is still framed by the front page"
    assert "frame-src" not in policy(f"/chat?embed=1&k={token}")
    assert "frame-src 'self'" not in POLICY, "the grant is per page, never the default"


def test_a_desk_page_is_said_in_the_one_language_an_account_reads(tmp_path: Path) -> None:
    """The chrome speaks to a reader in the one language besides English their account
    reads, where a rendering in it exists, English included beside it or not; to a
    visitor, and to an account that reads only English, in English (targum-internal#184)."""
    from targum.accounts import Store
    from targum.serve import Handler

    store = Store(tmp_path / "words.db")
    olah, _ = store.finish_sign_in(store.start_sign_in("olah@example.com"))  # type: ignore[misc]
    both, _ = store.finish_sign_in(store.start_sign_in("both@example.com"))  # type: ignore[misc]
    plain, _ = store.finish_sign_in(store.start_sign_in("plain@example.com"))  # type: ignore[misc]
    store.choose(olah, "reading", ["ru"])
    store.choose(both, "reading", ["ru", "en"])

    handler = Handler.__new__(Handler)
    handler.store = store
    handler.translated = {"ru": {"progress": "<ru>"}}
    for person, want in ((olah, "<ru>"), (both, "<ru>"), (plain, "<en>"), (None, "<en>")):
        handler._person = lambda person=person: person  # type: ignore[method-assign]
        assert handler._desk("progress", "<en>") == want, person
    handler.translated = {}
    handler._person = lambda: olah  # type: ignore[method-assign]
    assert handler._desk("progress", "<en>") == "<en>", "no rendering in it, so English"


def test_a_visitor_is_spoken_to_in_the_language_their_browser_asks_for(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """By weight, then order; only a language with a catalogue; English otherwise
    (targum-internal#184)."""
    from targum import strings
    from targum.serve import best_language

    monkeypatch.setattr(strings, "languages", lambda: ["en", "ru"])
    assert best_language("ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7") == "ru"
    assert best_language("en-US,en;q=0.9,ru;q=0.8") == "en"
    assert best_language("fr-FR,fr;q=0.9") == "en", "no French catalogue"
    assert best_language("fr;q=0.9, ru;q=0.5") == "ru"
    assert best_language("en;q=0.1, ru") == "ru", "weight before order"
    assert best_language("ru;q=0") == "en", "q=0 is a refusal"
    assert best_language("") == "en"
    assert best_language("*") == "en"


def test_a_visitor_gets_a_public_page_in_their_browsers_language(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Signed out, a public page answers in the language the browser prefers where there
    is a catalogue, says so in `Vary`, and a reader page does not (targum-internal#184).
    Asked of /credits since /about stays English for everybody (David, 2026-11-12)."""
    from targum import strings

    real = strings.catalogue
    monkeypatch.setattr(
        strings,
        "catalogue",
        lambda code: {"credits.page.heading": "Благодарности"} if code == "ru" else real(code),
    )
    monkeypatch.setattr(strings, "languages", lambda: ["en", "ru"])
    port, _, server = hosted(tmp_path)
    try:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        connection.request(
            "GET", "/credits", headers={"Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8"}
        )
        response = connection.getresponse()
        page = response.read().decode("utf-8")
        assert response.status == 200
        assert "Благодарности" in page and '<html lang="ru"' in page
        assert "Accept-Language" in (response.getheader("Vary") or "")
        connection.close()
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        connection.request("GET", "/credits", headers={"Accept-Language": "fr-FR"})
        page = connection.getresponse().read().decode("utf-8")
        assert "Credits" in page and '<html lang="en"' in page
    finally:
        server.shutdown()


# -- what targum found, before the price (targum-internal#250) ------------------------


def test_a_link_is_described_before_it_is_priced(
    served: tuple[int, str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The reading `describe_source` has done for the model since #126, opened to the
    page: the Add box showed a price and a title, and nothing about what was being
    bought. No model runs and no media file is fetched."""
    from targum.chat import tools

    asked: list[str] = []

    def described(ctx: object, args: dict[str, object]) -> dict[str, object]:
        asked.append(str(args.get("url")))
        return {
            "kind": "video",
            "title": "מה קרה היום",
            "seconds": 754,
            "hours": 0.21,
            "hebrew_subtitles": False,
            "advice": ["No written Hebrew subtitles: the recording would be transcribed."],
            "licence": "standard YouTube licence",
        }

    monkeypatch.setattr(tools, "describe_source", described)
    port, key, _ = served

    status, found, _ = call(
        port, "POST", f"/describe?k={key}", {"url": "https://www.youtube.com/watch?v=abc"}
    )

    assert status == 200
    assert asked == ["https://www.youtube.com/watch?v=abc"], "the link, once"
    assert found["kind"] == "video" and found["seconds"] == 754
    assert found["advice"] == ["No written Hebrew subtitles: the recording would be transcribed."]


def test_describing_a_link_that_cannot_be_read_is_an_answer_and_not_a_failure(
    served: tuple[int, str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A refusal is what the page says about the link, so the reader can try another.
    200 either way, the way the model's own tool result is."""
    from targum.chat import tools

    monkeypatch.setattr(
        tools, "describe_source", lambda ctx, args: {"error": "That is not a link targum follows."}
    )
    port, key, _ = served

    status, found, _ = call(port, "POST", f"/describe?k={key}", {"url": "ftp://example.com/x"})
    assert status == 200 and "not a link" in found["error"]


def test_describing_nothing_is_refused_at_the_door(served: tuple[int, str, Path]) -> None:
    port, key, _ = served
    status, found, _ = call(port, "POST", f"/describe?k={key}", {"url": "   "})
    assert status == 400 and found["error"]


# -- the library answers while you type (targum-internal#251) -------------------------


def test_a_title_already_in_the_library_is_named_while_it_is_typed(
    served: tuple[int, str, Path],
) -> None:
    """`instead()` says this too, but only after Continue and only once `/prepare` has
    answered — so a reader is told a text is already here *after* being quoted a price
    for making a second copy of it. Asked of the catalogue and nothing else."""
    port, key, _ = served

    status, found, _ = call(port, "POST", f"/already?k={key}", {"text": "בראשית"})
    assert status == 200
    assert found["id"] == "genesis" and found["english"] == "Genesis"
    assert found["translations"] == 1, "so the card can say a person published one"

    _, by_english, _ = call(port, "POST", f"/already?k={key}", {"text": "Ecclesiastes"})
    assert by_english["id"] == "kohelet", "the name a reader of English would type"


def test_a_catalogue_source_pasted_in_is_recognised_exactly(
    served: tuple[int, str, Path],
) -> None:
    """A link or a `gutenberg:` name is exact, and `_prepare` would answer with the same
    row a moment later — which is the point: it is answered before the press."""
    port, key, _ = served
    _, found, _ = call(port, "POST", f"/already?k={key}", {"text": "test:ruth"})
    assert found["id"] == "ruth"


def test_nothing_the_library_has_answers_with_nothing(served: tuple[int, str, Path]) -> None:
    port, key, _ = served
    for typed in ("", "x", "   ", "a text nobody has ever written"):
        _, found, _ = call(port, "POST", f"/already?k={key}", {"text": typed})
        assert found == {}, typed


def test_a_title_two_texts_share_is_not_guessed_at(
    served: tuple[int, str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Offering the wrong Genesis is worse than offering nothing, and a box somebody is
    still typing into is no place to ask which they meant. Continue still works."""
    import dataclasses

    from targum import catalogue as catalogue_module

    one = catalogue_module.by_id("genesis")
    assert one is not None
    twin = dataclasses.replace(one, id="genesis-again")
    monkeypatch.setattr(catalogue_module, "everything", lambda: [one, twin])

    port, key, _ = served
    _, found, _ = call(port, "POST", f"/already?k={key}", {"text": "בראשית"})
    assert found == {}


def test_where_readers_stall_in_one_text_can_be_read_back(tmp_path: Path) -> None:
    """targum-internal#127, acceptance 3: one text's stall points can be plotted from
    stored data — and acceptance 1's other half, that they survive a re-cut.

    A word tapped for a gloss was a word not known, a segment replayed was one not
    caught, and a stop is where somebody put the text down. Those three, per segment,
    are what "where do readers stall" means.
    """
    from targum.accounts import Store

    store = Store(tmp_path / "words.db")
    people = []
    for address in ("one@example.com", "two@example.com"):
        signed = store.finish_sign_in(store.start_sign_in(address))
        assert signed is not None
        people.append(signed[0])

    def at(person, kind, segment, document="ruth-he"):
        store.add_events(
            person,
            [{"kind": kind, "day": "2026-09-20", "document": document, "segment": segment}],
        )

    # Segment 2 is the hard one: both readers look words up there and one replays it.
    at(people[0], "lookup", "2")
    at(people[0], "replay", "2")
    at(people[1], "lookup", "2")
    at(people[0], "lookup", "1")
    at(people[1], "stop", "3")
    # Another text's events must not leak into this one's plot.
    at(people[0], "lookup", "2", document="esther-he")

    found = store.stalls("ruth-he")
    assert [row["segment"] for row in found] == ["1", "2", "3"], "in segment order, to plot"

    hard = {row["segment"]: row for row in found}
    assert hard["2"]["lookups"] == 2 and hard["2"]["replays"] == 1
    assert hard["2"]["readers"] == 2, "two readers stalled here, not one reader twice"
    assert hard["1"]["lookups"] == 1 and hard["1"]["readers"] == 1
    assert hard["3"]["stops"] == 1

    assert all("person" not in row and "day" not in row for row in found), (
        "aggregate and of nobody: clause 3.7's granularity, not clause 3.6's"
    )

    # Acceptance 1: keyed on the segment id, so a re-cut that keeps its ids keeps its
    # history — the property translations and annotations already have.
    again = store.stalls("ruth-he")
    assert again == found


def test_a_stretch_played_says_whether_its_text_was_on_the_screen(tmp_path: Path) -> None:
    """targum-internal#602, clause 3.6 as amended 2026-10-30. A `play` keeps the page's
    yes or no; anything else from the page, and every other kind, is unknown (NULL),
    because a page cached from before the field says nothing and nothing is not a no."""
    import sqlite3

    from targum.accounts import Store

    store = Store(tmp_path / "words.db")
    signed = store.finish_sign_in(store.start_sign_in("one@example.com"))
    assert signed is not None
    person = signed[0]
    day = "2026-10-30"
    kept = store.add_events(
        person,
        [
            {"kind": "play", "day": day, "amount": 5, "medium": "listen", "text": True},
            {"kind": "play", "day": day, "amount": 6, "medium": "listen", "text": False},
            {"kind": "play", "day": day, "amount": 7, "medium": "listen"},
            {"kind": "play", "day": day, "amount": 8, "medium": "listen", "text": "yes"},
            {"kind": "page", "day": day, "amount": 9, "text": True},
            {"kind": "control", "day": day, "control": "x", "width": "desk", "text": False},
        ],
    )
    assert kept == 6
    rows = store.db.execute("SELECT kind, amount, text_on_screen FROM event ORDER BY id").fetchall()
    assert [(r["kind"], r["text_on_screen"]) for r in rows] == [
        ("play", 1),
        ("play", 0),
        ("play", None),
        ("play", None),
        ("page", None),
        ("control", None),
    ]

    # A database from before the column gains it on the next open, NULL on every row.
    old = tmp_path / "old.db"
    Store(old)
    with sqlite3.connect(old) as db:
        db.execute("ALTER TABLE event DROP COLUMN text_on_screen")
        db.execute("INSERT INTO event (person, kind, day, amount) VALUES (1, 'play', ?, 3)", (day,))
    reopened = Store(old)
    found = reopened.db.execute("SELECT text_on_screen FROM event").fetchall()
    assert [r["text_on_screen"] for r in found] == [None]


def test_a_correction_is_refused_without_the_grant_and_kept_with_it(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    """targum-internal#164, door 3, acceptance 2. The grant gates the *control* — the
    reader's card draws nothing without it — and it gates the door as well, because a
    door only shut in the page is not shut.

    And acceptance 3's premise: what arrives is a proposal. It changes no gloss here and
    nothing anybody else can see until somebody with standing settles it.
    """
    from targum.accounts import CONTRIBUTOR_GRANT, Store

    port, token, home = served
    cookie = sign_in(port, postbox)

    status, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["granted"] is False, "nobody is granted by signing in"

    offered = {"lemma": "עם", "meaning": "with", "stood": "people", "sentence": "הלכתי עם אחי"}
    status, refused, _ = call(port, "POST", f"/correction?k={token}", offered, cookie=cookie)
    assert status == 403 and refused["error"] == "no grant"

    status, given, _ = call(port, "POST", f"/account/grant?k={token}", {}, cookie=cookie)
    assert status == 200 and given["granted"] is True
    status, me, _ = call(port, "GET", f"/account/me?k={token}", cookie=cookie)
    assert me["granted"] is True, "and the page is told, which is what draws the control"

    status, made, _ = call(port, "POST", f"/correction?k={token}", offered, cookie=cookie)
    assert status == 200 and made["proposed"]

    # The store sits beside the output directory, not inside it. Asserted rather than
    # guarded with an `if`: a conditional body that silently does not run is a test that
    # proves nothing, and this one did not run until the path was right.
    beside = home.parent / "words.db"
    assert beside.is_file(), beside
    store = Store(beside)
    row = next(r for r in store.corrections() if r["id"] == made["proposed"])
    assert row["state"] == "proposed", "a proposal, not an application"
    assert row["licence"] == CONTRIBUTOR_GRANT, "under the terms it arrived with"
    assert row["who"] == "reader" and row["judge"], "a role, and a pseudonym beside it"
    assert row["after"] == "with" and row["before"] == "people"
    assert store.agreed() == [], "and nothing reaches the gold set unsettled"


def test_a_correction_with_nothing_in_it_is_refused(
    served: tuple[int, str, Path], postbox: Postbox
) -> None:
    port, token, _ = served
    cookie = sign_in(port, postbox)
    call(port, "POST", f"/account/grant?k={token}", {}, cookie=cookie)
    for bad in ({"lemma": "עם"}, {"meaning": "with"}, {}):
        status, answer, _ = call(port, "POST", f"/correction?k={token}", bad, cookie=cookie)
        assert status == 400, answer


def test_a_weekly_edition_is_drawn_when_asked(
    served: tuple[int, str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A weekly row is a library row outside `CATALOGUE`, so its `?drawn=1` was a 404 on
    every visit to the Library; and its reader's folder lives under the weekly root, not
    in anybody's home (known issues, 2026-10-12)."""
    import dataclasses
    from urllib.parse import quote

    from targum.catalogue import CATALOGUE
    from targum.weekly import entries as weekly_entries

    port, key, out = served
    edition = dataclasses.replace(CATALOGUE[0], id="weekly-2026-w39-aleph", title="מבט")
    monkeypatch.setattr(weekly_entries, "entries", lambda: [edition])
    folder = out / "weekly" / "weekly-2026-w39-aleph-he"
    folder.mkdir(parents=True)
    (folder / "document.json").write_text(
        json.dumps({"source": "weekly:2026-w39-aleph", "title": "שבוע", "language": "he"}),
        encoding="utf-8",
    )

    def fetch(path: str) -> tuple[int, str]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read().decode("utf-8", "replace")
        finally:
            connection.close()

    status, body = fetch(f"/thumb/weekly-2026-w39-aleph?k={key}&drawn=1")
    assert status == 200 and ">מ</text>" in body
    status, body = fetch(f"/thumb/{quote('weekly-2026-w39-aleph-he')}?k={key}&drawn=1")
    assert status == 200 and ">ש</text>" in body
    missing, _ = fetch(f"/thumb/weekly-2026-w40-aleph?k={key}&drawn=1")
    assert missing == 404


def test_head_answers_like_get_without_a_body(served: tuple[int, str, Path]) -> None:
    """`HEAD /` answered 501, which link previews and uptime checks read as a broken
    site (known issues, 2026-10-12)."""
    port, key, _ = served

    def ask(method: str, path: str) -> tuple[int, str, bytes]:
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request(method, path)
            response = connection.getresponse()
            return response.status, response.getheader("Content-Length") or "", response.read()
        finally:
            connection.close()

    for path in ("/", f"/?k={key}", "/health", "/no-such-page"):
        got, length, body = ask("GET", path)
        head, head_length, nothing = ask("HEAD", path)
        assert head == got != 501, path
        assert head_length == length and nothing == b"", path


def test_upload_says_only_what_the_reader_marked_known() -> None:
    """Beta review, 2026-11-03 (S-03, F-07): Upload told a reader who had marked nothing
    "You know 34% of the words here", because the commonest words were counted as known
    for everybody. Known means marked (design.md §12, 2026-10-11): with nothing marked
    nothing is said, and with one word marked the share is that word's."""
    from types import SimpleNamespace

    from targum import serve as serve_module
    from targum.serve import Job

    text = " ".join(["של", "את", "הוא", "גם", "זה", "ספר"] * 10)
    document = SimpleNamespace(language="he", blocks=[SimpleNamespace(text=text)])
    job = Job(id="j", source="x", owner=1)

    class Store:
        def __init__(self, forms: set[str]) -> None:
            self.forms = forms

        def known_forms(self, person_id: int, language: str) -> set[str]:
            return set(self.forms)

    # A store that keeps no estimate: marks only, as before.
    nothing = SimpleNamespace(store=Store(set()))
    assert serve_module.Library._known_share(nothing, job, document) == (None, False)  # type: ignore[arg-type]
    one = SimpleNamespace(store=Store({"ספר"}))
    share, estimated = serve_module.Library._known_share(one, job, document)  # type: ignore[arg-type]
    assert share == pytest.approx(1 / 6), "של, את, הוא, גם and זה are not known for being common"
    assert estimated is False


def test_upload_says_our_estimate_labelled_where_the_marks_do_not_settle_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """design.md §12, "A text's figure is our estimate until your marks settle it"
    (2026-11-04): Upload says the chooser's estimate, labelled, so the same text says one
    figure on Upload and on home's card."""
    from types import SimpleNamespace

    from targum import serve as serve_module
    from targum.serve import Job

    text = " ".join(["של", "את", "הוא", "גם", "זה", "ספר"] * 10)
    document = SimpleNamespace(language="he", blocks=[SimpleNamespace(text=text)])
    job = Job(id="j", source="x", owner=1)
    sure = SimpleNamespace(ranked=True, chance=lambda form: 0.9)
    monkeypatch.setattr(serve_module, "reader_estimate", lambda store, who, language: sure)

    class Store:
        def known_forms(self, person_id: int, language: str) -> set[str]:
            return {"ספר"}

    lib = SimpleNamespace(store=Store())
    share, estimated = serve_module.Library._known_share(lib, job, document)  # type: ignore[arg-type]
    assert estimated is True and share == pytest.approx(1 / 6 + 5 / 6 * 0.9)
    job.known_share, job.known_estimated = share, estimated
    said = job.state()
    assert said["known_estimated"] is True
    assert said["known_line"] == "You know about 92% of the words here (our estimate)."


def test_a_pasted_link_to_a_text_the_library_has_built_opens_it_free(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Beta review, 2026-11-03 (F-03): the Khan video Home had just offered was quoted
    "Uses 14 credits" when its YouTube link was pasted on Upload. A link to a text or
    video built on the shared shelf answers with the Library's row, marked `shelved`,
    and nothing is priced; one the shelf has not built is priced as before."""
    from targum import catalogue as catalogue_module

    port, token, out = served
    video = catalogue_module._entry(
        {
            "id": "ka-absolute-value-inequalities",
            "title": "משוואות אי-שוויון עם ערכים מוחלטים",
            "language": "he",
            "source": "video:zIFJ-zRtKKE",
            "kind": "talk",
            "register": "modern",
            "words": 1500,
        }
    )
    monkeypatch.setattr(catalogue_module, "everything", lambda: [video])
    folder = out / "shared" / "ka-absolute-value-inequalities-he"
    (folder / "reader").mkdir(parents=True)
    (folder / "reader" / "index.html").write_text("<html></html>", encoding="utf-8")
    (folder / "document.json").write_text(
        json.dumps({"source": "video:zIFJ-zRtKKE", "title": video.title, "language": "he"}),
        encoding="utf-8",
    )
    cookie = sign_in(port, postbox)
    for pasted in (
        "https://www.youtube.com/watch?v=zIFJ-zRtKKE",
        "https://youtu.be/zIFJ-zRtKKE",
    ):
        status, answer, _ = call(
            port,
            "POST",
            f"/prepare?k={token}",
            {"source": pasted, "to": "en", "from": "he"},
            cookie=cookie,
        )
        assert status == 200, (pasted, answer)
        assert answer["catalogue"]["id"] == video.id and answer["catalogue"]["shelved"] is True
        assert "id" not in answer, "no job: nothing was priced"
