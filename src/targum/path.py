"""Your path: the next set on a language's ladder (targum-internal#777, step 4).

Home's "Your path" row names the set a reader is on, the next text in it, their level and
what comes after. This is the ladder, as data: which of targum's sets come in which order,
for each language that has one. Which texts a reader has finished is their browser's and
their account's (`targum:docs`, the shelf's Finished), so the page works out where they
stand (`home.js`, `pathNext`); this only says what the rungs are.

**The order is the sets' measured one.** The four Bible sets were filed easiest first by
targum's own count (`scripts/file_bible_stories.py`, `easiest_first`): the Exodus and
David and Goliath, then Genesis, Joseph, and Ruth and Jonah. Their Aramaic twins follow
the Hebrew ones (`scripts/file_aramaic_twins.py`). After the sets come the Tanakh's own
books on the Biblical path, and the daf on the Aramaic one. Inside a set the members are
in its file's reading order.

**Hebrew has two paths**, Biblical and Modern. Modern is the numbered scenes, then the
Library's texts a level at a time. A language with no ladder (French, Russian, Italian,
Yiddish) has no path, and home keeps its "One to try next" card there.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Ladder:
    """One path through a language: its steps, each a collection id or a level."""

    id: str
    #: Collection ids, in order. A step whose collection is not on this shelf is skipped.
    sets: tuple[str, ...]
    #: CEFR levels that follow the sets, each the Library's list at that level.
    levels: tuple[str, ...] = ()


LADDERS: dict[str, tuple[Ladder, ...]] = {
    "he": (
        Ladder(
            "biblical",
            (
                "bible-exodus-david",
                "bible-genesis",
                "bible-joseph",
                "bible-ruth-jonah",
                "torah",
                "neviim",
                "ketuvim",
            ),
        ),
        Ladder("modern", ("scenes",), levels=("A1", "A2", "B1", "B2", "C1")),
    ),
    "arc": (
        Ladder(
            "aramaic",
            (
                "onkelos-starter",
                "aramaic-exodus-david",
                "aramaic-genesis",
                "aramaic-joseph",
                "aramaic-ruth-jonah",
                "aramaic-prayers",
                "daniel-stories",
                "daniel-dreams",
                "talmud-stories",
                "talmud-baraita",
                "daf-berakhot",
            ),
        ),
    ),
}


def has_path(language: str) -> bool:
    return (language or "").split("-")[0].lower() in LADDERS


def ladders(language: str, ui: str = "en") -> list[dict[str, Any]]:
    """Each path for `language`, its steps with their members, for the page to walk.

    A step is a collection that is on the shelf (`catalogue.COLLECTIONS`, so a set of one,
    the daf, is kept), or a level. Each set step carries its members' ids and titles in
    reading order; the page finds the first one the reader has not finished.
    """
    from . import catalogue

    code = (language or "").split("-")[0].lower()
    have = {entry.id: entry for entry in catalogue.everything()}
    groups = {group.id: group for group in catalogue.COLLECTIONS}
    shelved = {group.id: group for group in catalogue.collections()}
    out: list[dict[str, Any]] = []
    for ladder in LADDERS.get(code, ()):
        steps: list[dict[str, Any]] = []
        for set_id in ladder.sets:
            group = shelved.get(set_id) or groups.get(set_id)
            if group is None:
                continue
            members = [have[member] for member in group.members if member in have]
            if not members:
                continue
            steps.append(
                {
                    "id": group.id,
                    "kind": "set",
                    "title": group.title,
                    "name": group.name_in(ui),
                    "swipe": group.swipe,
                    "members": [{"id": entry.id, "title": entry.title} for entry in members],
                }
            )
        for level in ladder.levels:
            steps.append({"id": f"level-{level}", "kind": "level", "level": level})
        if steps:
            out.append({"id": ladder.id, "steps": steps})
    return out
