"""Hebrew's household words, for "Words you may already know" (targum-internal#784).

The claim panel (`/words/common`, targum-internal#245) offers modern Hebrew's commonest
words by wordfreq, fifty a page, for a reader to tick off the ones they know. A word every
adult knows and few texts use (fridge, sink, toothbrush) is far down that list or off it,
so a reader who knows it from life never gets to say so. This list is those words, made by
`scripts/everyday_words.py` (a model asked domain by domain, each word kept only where
DICTA gives it a lemma), and `mixed` sets them among the commonest, one slot in
`EVERY`.

The list is data, not code, and stays out of the repository and the wheel: a file named
by `TARGUM_EVERYDAY`, else `~/.targum/everyday.json`, else `/etc/targum/everyday.json`,
as the Tatoeba pool is kept. A box without one offers the commonest words alone.
"""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path

#: One slot in this many on a page of the claim panel is a household word.
EVERY = 10


def path() -> Path | None:
    named = os.environ.get("TARGUM_EVERYDAY", "").strip()
    if named:
        return Path(named) if Path(named).is_file() else None
    for one in (Path.home() / ".targum" / "everyday.json", Path("/etc/targum/everyday.json")):
        if one.is_file():
            return one
    return None


def words() -> tuple[str, ...]:
    """The household words, commonest first. Empty where there is no file."""
    where = path()
    if where is None:
        return ()
    try:
        stamp = where.stat().st_mtime
    except OSError:
        return ()
    return _read(str(where), stamp)


@lru_cache(maxsize=2)
def _read(where: str, stamp: float) -> tuple[str, ...]:
    try:
        raw = json.loads(Path(where).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    listed = raw.get("words") if isinstance(raw, dict) else None
    if not isinstance(listed, list):
        return ()
    return tuple(str(word).strip() for word in listed if str(word).strip())


def mixed(common: Sequence[str], extra: Sequence[str], *, every: int = EVERY) -> list[str]:
    """`common` with `extra` set among it, one slot in `every`, skipping any extra word
    `common` already holds, and what is left of `extra` after the last common word: the
    commonest list ran out at 1,816 words on 2026-12-20, and one slot in ten would have
    offered about 200 of the 1,084 household words. Mixed against the whole of `common`,
    the same lists always give the same order, so a page's offsets agree from one ask to
    the next."""
    held = set(common)
    waiting = [word for word in dict.fromkeys(extra) if word not in held]
    out: list[str] = []
    for word in common:
        if waiting and (len(out) + 1) % every == 0:
            out.append(waiting.pop(0))
        out.append(word)
    return out + waiting
