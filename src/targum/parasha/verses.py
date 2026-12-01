"""The verses each section of a cut reading holds, read off its own pages.

A portion, a haftarah and a daily page are cut outside the library (`parasha build`,
`daily build`), so a section finished in one is a document hash no built folder carries,
and the Tanakh map's "Read through" never saw it (David, 2026-12-01: "why is it not
showing checkmarks for parasha portions I have finished?"). The pages already say all of
it: each section's file names its document, its number and every verse in it
(`data-document`, `data-section`, `data-ref`). Reading them here needs no new cut and
nothing shipped.
"""

from __future__ import annotations

import html
import re
import threading
from collections.abc import Iterable
from pathlib import Path

#: Document hash -> section number -> the verse references that section holds.
Verses = dict[str, dict[int, tuple[str, ...]]]

_DOCUMENT = re.compile(r'data-document="([0-9a-f]{16,})"')
_SECTION = re.compile(r'data-section="(\d+)"')
_REF = re.compile(r'data-ref="([^"]+)"')


def read_page(page: Path) -> tuple[str, int, tuple[str, ...]] | None:
    """One section page's document, number and verses, or None where it names none."""
    try:
        text = page.read_text(encoding="utf-8")
    except OSError:
        return None
    document, section = _DOCUMENT.search(text), _SECTION.search(text)
    if document is None or section is None:
        return None
    refs = tuple(dict.fromkeys(html.unescape(ref) for ref in _REF.findall(text)))
    return document.group(1), int(section.group(1)), refs


def read_pages(pages: Iterable[Path]) -> Verses:
    out: Verses = {}
    for page in pages:
        found = read_page(page)
        if found is None:
            continue
        document, section, refs = found
        held = out.setdefault(document, {})
        # A reader in a second language keeps the same document and the same verses.
        held[section] = tuple(dict.fromkeys(held.get(section, ()) + refs))
    return out


def _pages(parasha: Path, daily: Path) -> list[Path]:
    # `reader*`: the English reader and any other language's (`reader-ru`).
    found = list(parasha.glob("read/*/reader*/sec-*.html"))
    found.extend(daily.glob("read/*/*/reader*/sec-*.html"))
    return sorted(found)


def _stamp(*paths: Path) -> tuple[tuple[int, int], ...]:
    out = []
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            out.append((0, 0))
            continue
        out.append((stat.st_mtime_ns, stat.st_size))
    return tuple(out)


_lock = threading.Lock()
_cached: tuple[tuple[object, ...], Verses] | None = None


def cut_verses() -> Verses:
    """Every cut reading's sections and their verses: the portions and haftarot, and the
    daily pages still kept. Read again only when either index has been rewritten, which
    is what a cut does last."""
    global _cached
    from ..daily import build as daily
    from . import build as corpus
    from .calendar import root

    parasha_root, daily_root = root(), daily.root()
    stamp = (parasha_root, daily_root, _stamp(corpus.index_path(), daily.index_path()))
    with _lock:
        if _cached is not None and _cached[0] == stamp:
            return _cached[1]
    verses = read_pages(_pages(parasha_root, daily_root))
    with _lock:
        _cached = (stamp, verses)
    return verses
