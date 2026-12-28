"""A full browser store, in a browser (targum-internal#788).

Measured on 2026-12-28: a reader's `localStorage` on targum.page at the browser's 10 MB,
and every write refused in silence. The foot's press marked the words and showed no
finish, and a reload took both back. `keep.js` now makes room by dropping the library's
cached answer, and where there is nothing to drop it holds the write for the page and
reports it, while `durable.js` keeps it in IndexedDB for the next opening.
"""

# ruff: noqa: F811

from __future__ import annotations

from test_reader_browser import browser  # noqa: F401
from test_reader_qa_browser import WIDE, opened, served  # noqa: F401

#: Fill `localStorage` under one name until the browser refuses another character.
FILL = """
(name) => {
  let kept = '';
  for (let size = 4 * 1024 * 1024; size >= 1; size = Math.floor(size / 2)) {
    for (;;) {
      try {
        localStorage.setItem(name, kept + 'x'.repeat(size));
        kept += 'x'.repeat(size);
      } catch (e) {
        break;
      }
    }
  }
  try {
    localStorage.setItem('targum:probe', 'x');
    localStorage.removeItem('targum:probe');
    return false;
  } catch (e) {
    return kept.length > 1000000;
  }
}
"""

#: Whether a text has a finish in its record, as the page reads it. Each test opens a
#: fresh browser, so the only record with one is this page's.
FINISHED = """
() => Object.values(JSON.parse(localStorage.getItem('targum:docs') || '{}'))
  .some((record) => Object.keys(record.sections || {}).length > 0)
"""


#: The ink block, drawn for a finish.
DONE = "#finished.is-done:not([hidden])"


def press_done(page) -> None:
    page.evaluate("() => document.getElementById('done-go').click()")
    page.wait_for_selector(DONE, state="attached")


def test_a_full_store_makes_room_by_dropping_the_library_s_copy(browser, served: str) -> None:
    context, page = opened(browser, served, WIDE)
    try:
        assert page.evaluate(FILL, "targum:library-last"), "the store is full"
        press_done(page)
        assert page.evaluate(FINISHED)
        assert page.evaluate("() => localStorage.getItem('targum:library-last')") is None

        page.reload()
        page.wait_for_function("() => !!document.querySelector('.pair.verse:not([hidden])')")
        page.wait_for_selector(DONE, state="attached")
        assert page.evaluate(FINISHED), "and the finish is still there after a reload"
    finally:
        context.close()


def test_a_full_store_with_nothing_to_drop_holds_the_finish_and_says_so(
    browser, served: str
) -> None:
    context, page = opened(browser, served, WIDE)
    reported: list[str] = []
    page.on(
        "request",
        lambda request: (
            reported.append(request.post_data or "") if request.url.endswith("/errors") else None
        ),
    )
    try:
        # Not ours to drop: a name outside targum's, which nothing here may take away.
        assert page.evaluate(FILL, "elsewhere:filler"), "the store is full"
        press_done(page)
        assert page.evaluate(FINISHED), "the page reads the finish it could not store"
        page.wait_for_timeout(300)
        assert any("Storage full" in body for body in reported), reported

        # The next opening believes IndexedDB, which kept the finish.
        page.reload()
        page.wait_for_function("() => !!document.querySelector('.pair.verse:not([hidden])')")
        page.wait_for_selector(DONE, state="attached")
        assert page.evaluate(FINISHED)
    finally:
        context.close()
