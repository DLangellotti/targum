"""What to read after a whole text, for this reader: three offers side by side.

David, 2026-12-17 (design.md §12, "Up next is three texts at the reader's own level"):
the end of a text offered "The easiest text in the library" after an upload he knew 79%
of, because the offer was baked into the page when it was built and an upload had nothing
to step up from. This asks at the finish instead, against the reader's own marks, and
answers three slots:

- **like** — the text nearest in subject to the one just finished, in range;
- **level** — the text nearest the middle of the range, of any kind;
- **stretch** — the most known text a little under the range.

The range is 80–90% of a text's distinct words, the figure the end card and the Library
row show (`coverage.measure`), and nothing under 75% is offered. That is the figure the
reader sees, not the running-word band Home's chooser uses (§12, "What to read next is
chosen on running words"): a reader asked for both said "the figure I see".

"Like" is measured on the words two texts share, each weighed by how few texts in the
library use it, so a shared ה or אמר counts for nothing and a shared מגרש for a lot. It is
the one measure an upload and a catalogue text both have: an upload records no kind, no
register and no subject. Read only; spends nothing.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from . import choose as choose_module
from . import coverage as coverage_module

if TYPE_CHECKING:
    from .catalogue import Entry

#: The range, in distinct words known (David, 2026-12-17).
LOW = 0.80
HIGH = 0.90
CENTRE = (LOW + HIGH) / 2
#: Nothing under this is offered, as a stretch or as anything.
FLOOR = 0.75
#: A text so short its share is noise: a scene of twenty words moves five points a word.
SHORTEST = 60

SLOTS = ("like", "level", "stretch")


@dataclass(frozen=True)
class Pick:
    slot: str
    entry: Entry
    share: float


def _idf(index: coverage_module.Index) -> dict[int, float]:
    """How rare each dictionary form is across the library, by position in the shared
    table: log(texts / texts using it). Worked out once per index."""
    held = _IDF.get(id(index))
    if held is not None and held[0] is index:
        return held[1]
    uses: dict[int, int] = {}
    for positions in index.texts.values():
        for at in positions:
            uses[at] = uses.get(at, 0) + 1
    whole = max(1, len(index.texts))
    out = {at: math.log(whole / n) for at, n in uses.items()}
    _IDF.clear()
    _IDF[id(index)] = (index, out)
    return out


_IDF: dict[int, tuple[coverage_module.Index, dict[int, float]]] = {}


def likeness(index: coverage_module.Index, mine: Iterable[str], entry_id: str) -> float:
    """How alike two texts are by the rarer words they share: the cosine of their word
    sets, each word weighed by its rarity (`_idf`). 0 where nothing rare is shared."""
    weights = _idf(index)
    here = {at for lemma in mine if (at := index._position(lemma)) is not None}
    there = set(index.texts.get(entry_id, ()))
    if not here or not there:
        return 0.0
    shared = math.fsum(weights.get(at, 0.0) ** 2 for at in here & there)
    if not shared:
        return 0.0
    norm_here = math.sqrt(math.fsum(weights.get(at, 0.0) ** 2 for at in here))
    norm_there = math.sqrt(math.fsum(weights.get(at, 0.0) ** 2 for at in there))
    return shared / (norm_here * norm_there) if norm_here and norm_there else 0.0


def picks(
    entries: Iterable[Entry],
    index: coverage_module.Index,
    marked: Mapping[str, int],
    *,
    language: str,
    mine: Iterable[str] = (),
    finished: Entry | None = None,
    skip: Iterable[str] = (),
    opened: frozenset[str] = frozenset(),
) -> list[Pick]:
    """Up to three picks in slot order, each a different text. A slot with nothing that
    fits is left out rather than filled with something that does not: no text in range
    gives no "like" and no "level", and nothing between 75% and 80% gives no stretch."""
    from .catalogue import scene_number

    code = language.split("-")[0].lower()
    passed = set(skip)
    if finished is not None:
        passed.add(finished.id)
    measured: list[tuple[Entry, float]] = []
    for entry in entries:
        if entry.id in passed or entry.language.split("-")[0].lower() != code:
            continue
        # A scene is beginner supply, and its share is noise at twenty words.
        if scene_number(entry.id) or (0 < entry.words < SHORTEST):
            continue
        # An older Hebrew waits for a reader who has opened it (§12, 2026-11-03).
        if choose_module.held(entry.register.value, opened):
            continue
        got = index.against(entry.id, dict(marked))
        if got is None or got.total < SHORTEST or got.known < FLOOR:
            continue
        measured.append((entry, got.known))
    in_range = [(entry, share) for entry, share in measured if LOW <= share <= HIGH]
    out: list[Pick] = []
    taken: set[str] = set()

    def near(row: tuple[Entry, float]) -> tuple[float, int, str]:
        return (abs(row[1] - CENTRE), row[0].words, row[0].id)

    words = list(mine)
    if words and in_range:
        scored = [(likeness(index, words, entry.id), entry, share) for entry, share in in_range]
        alike = [row for row in scored if row[0] > 0]
        if alike:
            _, entry, share = max(alike, key=lambda row: (row[0], -near((row[1], row[2]))[0]))
            out.append(Pick("like", entry, share))
            taken.add(entry.id)
    rest = [row for row in in_range if row[0].id not in taken]
    if rest:
        entry, share = min(rest, key=near)
        out.append(Pick("level", entry, share))
        taken.add(entry.id)
    under = [
        (entry, share)
        for entry, share in measured
        if FLOOR <= share < LOW and entry.id not in taken
    ]
    if under:
        entry, share = max(under, key=lambda row: (row[1], -row[0].words, row[0].id))
        out.append(Pick("stretch", entry, share))
    return out


def said(pick: Pick, *, percent: Any) -> dict[str, Any]:
    """One pick as the page is sent it: what to open, what to call it and the share,
    in whole percent the way the end card says its own (`percent`, the page's rounding)."""
    entry = pick.entry
    return {
        "slot": pick.slot,
        "id": entry.id,
        "title": entry.title,
        "english": entry.english,
        "minutes": entry.minutes,
        "known": percent(pick.share),
    }
