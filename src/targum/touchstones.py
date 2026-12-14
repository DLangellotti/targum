"""Where a reader is, said in levels of text they could open (design.md §12, "Your level
leads with what you can read", 2026-10-28, which replaced "Your Progress is a story in
three parts"'s ladder of kinds, 2026-10-09).

David, 2026-10-28: kinds of text don't have one difficulty — an easy video is easier than
a hard conversation — so the ladder is the texts' own measured levels, Beginner · A1, A2,
B1 and B2 and up (`levelmap.text_level`, the rule `levelmap.cefr_rows` counts the shelf
by). Each row counts the texts at that level this reader could read now, by the Library's
Read it now measure (90% of a text's words known), so the number on a row is the number
on the shelf it opens; a level is easy for you where most of its measured texts are.
Aramaic climbs its Targums instead (2026-10-25), which no level has been measured for.

Nothing on the page is a percentage. Everything here is arithmetic over the catalogue and
the lemma index beside it, with nothing fetched and nothing spent.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from statistics import median
from typing import Any

from .coverage import Index

#: The rows of a modern ladder, easiest first: the texts' own levels, A1 to C2 and Past
#: C2 since the text ruler split Native (design.md §12, "Your level, v3", 2026-10-29).
LEVELS: tuple[str, ...] = ("A1", "A2", "B1", "B2", "C1", "C2", "past-C2")

#: No ladder at all. Aramaic was here from 2026-10-08, when wordfreq's missing list made
#: every Aramaic text measure 0; it climbs `aramaic_ladder` since the shelf's own Aramaic
#: was counted (`annotate.aramaic_frequency`, targum-internal G1; design.md §12, "Aramaic
#: gets a ladder, from our own counts", 2026-10-25).
NO_LADDER: frozenset[str] = frozenset()

#: Aramaic's rungs, in the order ling-arc's plan climbs them (2026-10-25): the shelf's
#: Aramaic is all prose and poetry by the catalogue's kinds, so a rung is a body of Targum
#: rather than a kind of text. Each is named by the test a source passes.
ARAMAIC_FAMILIES: tuple[tuple[str, Callable[[str], bool]], ...] = (
    ("onkelos", lambda book: "Targum" not in book),
    (
        "former-prophets",
        lambda book: (
            book.startswith("Targum Jonathan on ")
            and book.removeprefix("Targum Jonathan on ")
            in {"Joshua", "Judges", "I Samuel", "II Samuel", "I Kings", "II Kings"}
        ),
    ),
    (
        "jonathan-torah",
        lambda book: (
            book.startswith("Targum Jonathan on ")
            and book.removeprefix("Targum Jonathan on ")
            in {"Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"}
        ),
    ),
    ("latter-prophets", lambda book: book.startswith("Targum Jonathan on ")),
    ("writings", lambda book: book.startswith(("Aramaic Targum to ", "Targum of "))),
)


def aramaic_family(source: str) -> str | None:
    """Which body of Targum an Aramaic source belongs to, or None for anything else.

    A whole book only. A passage (`Genesis 2:8-17`, `Targum Jonathan on Jonah 4:1-11`,
    `Taanit 23a:14-15`) names a chapter, and a rung is a body of Targum, not a lesson cut
    from one: before 2026-12-02 every passage on the shelf, the Talmud's among them, was
    counted as Onkelos, because the Onkelos test asks only that "Targum" is not in the name.
    It went unseen while no Aramaic row was measured.
    """
    if not source.startswith("sefaria:arc:"):
        return None
    book = source.removeprefix("sefaria:arc:")
    if any(character.isdigit() for character in book):
        return None
    for family, belongs in ARAMAIC_FAMILIES:
        if belongs(book):
            return family
    return None


def aramaic_ladder(entries: Iterable[Any]) -> list[Rung]:
    """Aramaic's rungs, easiest first, by the median measured difficulty of each family.

    The same rule as `ladder`: a family with no measured text is not a rung, and ties keep
    the plan's order. Measured on 2026-10-25 off the counted list, Onkelos's five books
    came out at 9 to 13, Jonathan on the Former Prophets 11 to 14, on the Torah 16 to 20,
    the Latter Prophets 11 to 28 and the Writings 14 to 37 — the order ling-arc's plan
    climbs, found rather than assumed.
    """
    order = [family for family, _ in ARAMAIC_FAMILIES]
    by_family: dict[str, list[Any]] = {}
    for entry in entries:
        if str(getattr(entry, "language", "")) != "arc":
            continue
        family = aramaic_family(str(getattr(entry, "source", "")))
        if family is not None:
            by_family.setdefault(family, []).append(entry)
    rungs: list[Rung] = []
    for family, members in by_family.items():
        measured = [int(getattr(m, "difficulty", 0) or 0) for m in members]
        measured = [d for d in measured if d > 0]
        if not measured:
            continue
        rungs.append(
            Rung(
                kind=family,
                name=family,
                difficulty=float(median(measured)),
                texts=tuple(str(m.id) for m in members),
            )
        )
    rungs.sort(key=lambda rung: (rung.difficulty, order.index(rung.kind)))
    return rungs


#: A text is on the Library's Read it now shelf from this share of its words (percent).
NEARLY = 90

#: How many texts "Texts at your level now" names, and how many words the other half.
TEXTS = 3
WORDS = 5
#: A word met in fewer texts than this is not one you "keep meeting".
OFTEN = 2


@dataclass(frozen=True)
class Rung:
    """One row of a language's ladder: a level of text, or for Aramaic a body of Targum."""

    kind: str
    name: str
    difficulty: float
    texts: tuple[str, ...]


def in_language(entry: Any, language: str) -> bool:
    """Whether a row is on this language's shelf, as `inLanguage` in library.js reads it:
    any of the languages it is written in."""
    codes = getattr(entry, "languages", None) or [getattr(entry, "language", "")]
    return language in {str(code).split("-")[0].lower() for code in codes}


def ladder(
    entries: Iterable[Any], language: str, level_of: Callable[[Any], str] | None = None
) -> list[Rung]:
    """A language's rows, easiest first: each level of text, A1 to Past C2.

    For a language with a word ladder (`level.ladder_for`) every level is a row, with
    texts or without, because the words to go are worth showing on a level with no texts
    (design.md §12, "Your level, v3", 2026-10-29). Elsewhere a level with nothing on this
    language's shelf is not a row. Empty for a language the library has nothing measured
    in. Aramaic's rows are bodies of Targum (`aramaic_ladder`). `level_of` says a text's
    level; `levelmap.text_level` by default.
    """
    if language in NO_LADDER:
        return []
    if language == "arc":
        return aramaic_ladder(entries)
    if level_of is None:
        from .levelmap import text_level

        level_of = text_level
    by_level: dict[str, list[str]] = {}
    for entry in entries:
        if not in_language(entry, language):
            continue
        level = level_of(entry)
        if level in LEVELS:
            by_level.setdefault(level, []).append(str(entry.id))
    if not by_level:
        return []
    from .level import ladder_for

    every = ladder_for(language) is not None
    return [
        Rung(kind=level, name=level, difficulty=float(at), texts=tuple(by_level.get(level, ())))
        for at, level in enumerate(LEVELS)
        if every or by_level.get(level)
    ]


def words_to_go(rows: list[dict[str, Any]], found: Any) -> list[dict[str, Any]]:
    """Each row of the ladder with what the reader's words say of it (design.md §12, "Your
    level, v3", 2026-10-29): `covered` where their known words reach the level's
    threshold, and otherwise `toGo`, the words left to it, exact, from `level.words_to` —
    the function the card's "637 words to ה׳" comes from, so the C1 row's number is the
    card's. Past C2 has no threshold: no number, and covered only at the ladder's top rung.
    A language with no word ladder is left as it is.
    """
    from .level import reader_ladder_for, words_to
    from .levelmap import rung_at

    ladder = reader_ladder_for(getattr(found, "language", "") or "")
    if ladder is None:
        return rows
    top = ladder.rungs[-1]
    for row in rows:
        at = rung_at(ladder, str(row.get("kind") or ""))
        if at is None:
            row["covered"] = getattr(found, "here", None) == top
            row["toGo"] = None
            continue
        left = words_to(found, at)
        row["covered"] = left == 0
        row["toGo"] = left or None
    return rows


#: The languages whose Progress leads with what the reader can read in the library
#: rather than with texts by level (design.md §12, "Progress leads with what you can
#: read", 2026-11-08). Hebrew keeps its card.
COVERAGE_LANGUAGES: frozenset[str] = frozenset({"fr", "ru", "it"})

#: A text is ready for you from this share of its running words known (percent), and a
#: stretch from `STRETCH` up to it: Hu and Nation (2000) for 98%, Laufer and
#: Ravenhorst-Kalovski (2010) for 95% as the minimal one (same entry).
READY = 98
STRETCH = 95


def coverage(texts: Iterable[str], known_of: Callable[[str], float | None]) -> dict[str, int]:
    """How many of a language's library texts are ready for this reader, a stretch, or
    not yet, by the share of their running words the reader knows, as the Library reads
    it (`known_of`, the function `standing` is given). A text with no measure is in none.
    """
    ready = stretch = later = 0
    for entry_id in dict.fromkeys(texts):
        share = known_of(entry_id)
        if share is None:
            continue
        if share * 100 >= READY:
            ready += 1
        elif share * 100 >= STRETCH:
            stretch += 1
        else:
            later += 1
    return {"ready": ready, "stretch": stretch, "notYet": later}


def percent(share: float) -> int:
    """A share as the whole percentage the page prints, never rounded up into a band:
    89.6% is "most of", not "nearly all of"."""
    return max(0, min(100, int(share * 100)))


#: A level is called easy by its texts only on this many measured texts or more
#: (targum-internal#693, 2026-11-13). One readable C2 text out of one made C2 "Easy for
#: you", and the climb then ticked every row under it, for a reader at B2. Below it, a
#: level the reader's words reach is easy by the words, as a level with no texts at it
#: always was; a level they do not reach is not easy at all.
SAMPLE = 10


def standing(
    rungs: list[Rung],
    known_of: Callable[[str], float | None],
    reached: Callable[[str], bool] | None = None,
) -> dict[str, Any]:
    """The ladder as the page draws it: each row easy, the next step or not yet, and how
    many of its texts the reader could read now.

    `known_of` answers a text's share of words known the way the Library does (a built
    copy's own measure over the catalogue's, None where nothing was measured), so a row's
    count is the Library's Read it now at that level. A row is easy for you where more
    than half its measured texts are on that shelf, and so is every row below the hardest
    easy one: the ladder climbs. The next step is the row after it, or the first row where
    none is easy yet.

    `reached`, for a language with a word ladder, says whether the level the page's
    Reading level card shows reaches a row (`reached_by`). Then the two panels agree
    (targum-internal#693): a row it does not reach is never easy and never the next step,
    since it says its words to go; texts decide a row only on `SAMPLE` measured texts or
    more, and a reached row with fewer is easy by the words. The next step is the first
    reached row past the hardest easy one that texts decide against, if there is one.
    """
    counts: list[int] = []
    measured_at: list[int] = []
    easy: list[bool] = []
    for rung in rungs:
        shares = [known_of(entry_id) for entry_id in rung.texts]
        measured = [share for share in shares if share is not None]
        readable = sum(1 for share in measured if share * 100 >= NEARLY)
        counts.append(readable)
        measured_at.append(len(measured))
        easy.append(bool(measured) and readable * 2 > len(measured))

    here: int | None = None
    following: int | None
    if reached is None:
        for at, yes in enumerate(easy):
            if yes:
                here = at
        if here is None:
            following = 0 if rungs else None
        else:
            following = here + 1 if here + 1 < len(rungs) else None
        last_easy = here
    else:
        reach = [reached(rung.kind) for rung in rungs]
        for at, yes in enumerate(easy):
            if yes and reach[at] and measured_at[at] >= SAMPLE:
                here = at
        # Above the hardest level its texts call easy, a reached level too thin to decide
        # by texts is easy by the words, until one its texts decide against: the next step.
        last_easy = here
        following = None
        start = 0 if here is None else here + 1
        for at in range(start, len(rungs)):
            if not reach[at]:
                break
            if measured_at[at] >= SAMPLE:
                following = at
                break
            last_easy = at
        here = last_easy

    out = []
    for at, rung in enumerate(rungs):
        if last_easy is not None and at <= last_easy:
            state = "easy"
        elif at == following:
            state = "next"
        else:
            state = "ahead"
        out.append(
            {
                "kind": rung.kind,
                "name": rung.name,
                "state": state,
                "texts": len(rung.texts),
                "readable": counts[at],
            }
        )
    return {"ladder": out, "here": here, "next": following}


def reached_by(found: Any, check: str | None = None) -> Callable[[str], bool]:
    """Whether the level on the Reading level card reaches a row of Texts by level.

    `found` is the reader's `level.snapshot`: a row is reached where their known words
    reach its threshold (`level.words_to` is 0, as `words_to_go` marks it `covered`), and
    Past C2 only at the ladder's top rung. `check` is the CEFR level the words check gave
    (`_checked_level`'s `cefr`), which the card shows until the marks reach a rung: every
    row up to it is reached too.
    """
    from .level import reader_ladder_for, words_to
    from .levelmap import rung_at

    ladder = reader_ladder_for(getattr(found, "language", "") or "") if found is not None else None
    ceiling = -1
    if check:
        plain = check.rstrip("+")
        ceiling = LEVELS.index(plain) if plain in LEVELS else -1

    def reached(kind: str) -> bool:
        if kind in LEVELS and LEVELS.index(kind) <= ceiling:
            return True
        if ladder is None:
            return False
        at = rung_at(ladder, kind)
        if at is None:
            return getattr(found, "here", None) == ladder.rungs[-1]
        return words_to(found, at) == 0

    return reached


def at_level(
    entries: Iterable[Any],
    index: Index,
    marked: Mapping[str, int],
    language: str,
    ui_language: str = "en",
    limit: int = TEXTS,
    chances: Sequence[float] | None = None,
    taught: Any = None,
    registers: frozenset[str] | None = None,
    offset: float = 0.0,
    built: Mapping[str, tuple[float, bool]] | None = None,
    floor: float = 0.0,
) -> list[dict[str, Any]]:
    """Texts this reader could read now, chosen as Home's card chooses them
    (`choose.key`; design.md §12, "What to read next is chosen on running words",
    2026-10-31): at least 90% of their running words known, the nearest the 94–97% aim
    first, a real text before a scene, and a text known through and through last.

    `chances`, the reader's estimate by position in the index (`estimate.Estimate.
    chances`), makes "known" the estimated share of running words, as Home's card
    chooses since 2026-11-01 ("The chooser estimates the words you have not marked").
    `known` on each row is the one figure every page prints for the text (`estimate.
    shown`): the marked share where the reader's marks settle it, else our estimate, with
    `estimated` true (design.md §12, "A text's figure is our estimate until your marks
    settle it", 2026-11-04).

    `taught` (`chat.tools.teaching`) weighs what each text would teach the reader, as
    Home's card does since 2026-11-01 ("What to read next teaches words that come back").

    An entry the index holds no running counts for is measured by its distinct forms, as
    before, rather than left out.

    `registers`, where given, is the older registers the reader has asked for (`choose.
    opened`); a text in any other older register is never listed (design.md §12, "An
    older Hebrew waits until it is asked for", 2026-11-03).

    `offset` is the reader's learned offset on the aim (`choose.offset_for`), the same
    one Home's card is chosen with (design.md §12, "The aim moves with what you finish",
    2026-11-05).

    `built`, by entry id, is a copy's own figure and whether it is our estimate, where
    the reader or the shared shelf has one built (`Handler._built_shares`): the figure
    "What you can read in our library" counts the text by (`_known_of`), so a text that
    card calls ready is never left off this list for a lower catalogue measure, and Home's
    card chooses it on the same figure (targum-internal#664). A row is on this list when
    it is on its language's shelf by any of the languages it is written in (`in_language`),
    as the card counts it.

    `floor`, a percent, leaves out a text whose printed figure is under it: French,
    Russian and Italian pass `STRETCH`, so "Texts at your level now" never offers a text
    the card beside it calls "Not yet: under 95%" (targum-internal#714; design.md §12,
    "Progress leads with what you can read", 2026-11-08).
    """
    from . import catalogue as catalogue_module
    from . import choose, estimate
    from .level import known_percent

    held = dict(marked)
    statuses = index.statuses(held)
    found: list[tuple[tuple[Any, ...], tuple[float | None, bool], Any]] = []
    copies = built or {}
    for entry in entries:
        if not in_language(entry, language):
            continue
        entry_id = str(entry.id)
        register = getattr(entry, "register", "")
        register = str(getattr(register, "value", register) or "")
        if registers is not None and choose.held(register, registers):
            continue
        copy = copies.get(entry_id)
        measured = index.running(entry_id, held, statuses) or index.against(entry_id, held)
        figure: tuple[float | None, bool]
        if copy is not None:
            # A built copy is measured on its own words, as the Library and the card
            # read it (`_known_of`), and chosen on that.
            chosen_on, figure = copy[0], (copy[0], copy[1])
        elif measured is not None:
            expected = index.expected(entry_id, statuses, chances) if chances is not None else None
            chosen_on = measured.known if expected is None else expected
            figure = estimate.shown(measured.known, expected)
        else:
            continue
        if floor and (figure[0] is None or figure[0] * 100 < floor):
            continue
        medium = choose.medium_of(
            str(getattr(entry, "kind", "")), source=str(getattr(entry, "source", ""))
        )
        if chosen_on < choose.band(medium).floor:
            continue
        learn, interest = (
            taught.of(index, entry_id, choose.fit(chosen_on, medium))
            if taught is not None and index.counts.get(entry_id) is not None
            else (None, 0)
        )
        rank = choose.key(
            chosen_on,
            scene=bool(catalogue_module.scene_number(entry_id)),
            gentle=int(getattr(entry, "difficulty", 0) or 0),
            medium=medium,
            learn=learn or 0.0,
            interest=interest,
            offset=offset,
        )
        found.append((rank, figure, entry))
    found.sort(key=lambda one: one[0])
    out = []
    for _, (share, estimated), entry in found[:limit]:
        named = getattr(entry, "named", {}) or {}
        out.append(
            {
                "id": str(entry.id),
                "title": str(entry.title),
                "english": str(named.get(ui_language) or getattr(entry, "english", "") or ""),
                "author": str(getattr(entry, "author", "") or ""),
                "kind": str(getattr(entry, "kind", "")),
                "known": known_percent(share) or 0,
                # Whether `known` is our estimate, which the page labels so (design.md
                # §12, "A text's figure is our estimate until your marks settle it").
                "estimated": estimated,
            }
        )
    return out


def a_word(lemma: str) -> bool:
    """Whether a dictionary form can be a word to learn at all, by its shape alone: two
    letters or more, marks not counted. A clitic DICTA split off (ו ה ב כ ל מ ש) has a
    lemma of one letter, and a reader who tapped one has it on their list; "כ" was the
    first of "Words you keep meeting" on 2026-10-30. A form met only as a closed-class
    word is the other half, which only its tokens can tell (`occurrences.Occurrences`'s
    `function`, asked by `texts_met(words_only=True)`)."""
    # Stops at the second letter: every shelf measure asks this of every form of every
    # text, and counting all of a long word's letters was a sixth of Home's time
    # (targum-internal#484, 2026-11-10).
    letters = 0
    for c in lemma:
        if unicodedata.category(c)[0] == "L":
            letters += 1
            if letters == 2:
                return True
    return False


def learning(marked: Mapping[str, int]) -> list[str]:
    """The words at steps 1 to 3: on the list, not known, not ignored, and words by their
    shape (`a_word`)."""
    return [lemma for lemma, status in marked.items() if status in (1, 2, 3) and a_word(lemma)]


def met_often(
    lemmas: Iterable[str],
    texts_met: Callable[[str], int],
    limit: int = WORDS,
) -> list[dict[str, Any]]:
    """The words still being learned that the reader keeps meeting, most texts first.

    `texts_met` says in how many texts a word was met; a word met in fewer than two is
    not one anybody keeps meeting, and is left out rather than padded in.
    """
    counted = [(texts_met(lemma), lemma) for lemma in lemmas]
    counted = [(n, lemma) for n, lemma in counted if n >= OFTEN]
    counted.sort(key=lambda pair: (-pair[0], pair[1]))
    return [{"lemma": lemma, "texts": n} for n, lemma in counted[:limit]]
