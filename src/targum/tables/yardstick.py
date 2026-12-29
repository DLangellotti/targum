"""The yardsticks (targum-internal#579): one fixed word-frequency list per register, which
"How much Hebrew you understand" measures a reader against (#575, design.md §12, "How
much Hebrew you understand is measured on a fixed yardstick", 2026-10-30).

A snapshot is the commonest content lemmas of one register, at most `DEPTH`, each with
its share of the list's running words, so the weights add up to one. It is read from the
language tables (`Store.top`, which already leaves out function words, names and numbers
by `weights.weighed`) and written as a versioned JSON file, `yardstick-<register>-v<N>.json`,
to the tables directory: `/var/lib/targum/tables/` on the box, `~/.targum/tables/` on a
laptop. Neither is in the repository, and no page serves a file from it: a page is shown
one reader's percentage, never the list.

Consumers read the snapshot, never the live counts, so a reader's figure moves only when
they learn a word. The counts keep growing underneath; a new version is written once a
month (David, 2026-10-30, the spec's question 4), and every reader's history is then
recomputed against it from the dates their words became known (`level.coverage_days`).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from collections.abc import Iterable, Mapping
from contextlib import closing
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .registers import (
    EVERYDAY,
    IMPORTS,
    NEWS,
    PODCASTS,
    SOCIAL,
    TELEVISION,
    VIDEO,
    every_picker,
    pooled,
)

if TYPE_CHECKING:
    from .store import Store

#: How deep a yardstick goes: the commonest 20,000 content lemmas of its register.
DEPTH = 20_000

#: The running content words a register must hold before its first snapshot. Below it
#: the list is a handful of texts, and freezing it for a month would measure readers
#: against whatever those few happened to be about. A register short of it is left out
#: of the picker, as one with no counts at all is.
FLOOR = 50_000

#: The content words a register's share of the imports pool must hold before it is
#: blended into that register's list (David, 2026-11-01; design.md §12, "What learners
#: bring is counted in the tables, never kept"). Below it, news is its own sources alone.
BLEND_FLOOR = 200_000

#: The lists with sources of their own that what readers bring is blended into, and the
#: most of one it may be. Conversation stays film and TV subtitles; literature and the
#: Bible stay pure.
BLENDED = (NEWS,)
BLEND_CAP = 0.5

#: The lists made of what readers bring, sorted by source, with any public counts of the
#: same register added in plainly: both are the same kind of text, and there is no other
#: source for these to be held to half of.
SUMMED = (SOCIAL, VIDEO, TELEVISION, PODCASTS, EVERYDAY)

#: The registers a list takes in besides its own, public counts and readers' alike. A
#: broadcaster's video is television and still online video (David, 2026-12-29), so the
#: online video list did not lose it when television got a list of its own.
ALSO: dict[str, tuple[str, ...]] = {VIDEO: (TELEVISION,)}

#: The lists made of what readers bring, which may shrink by design: a reader who turns
#: counting off leaves the pool, and the list at the month's turn (design.md §12, "What
#: learners bring is counted in the tables, never kept"), so none is kept for a source
#: gone from the pool.
SHRINKS = (IMPORTS, *SUMMED)

#: The version of the snapshot's own rule (what is read, and how it is weighed). A new
#: number writes a new version at the next run, whatever the month.
RULE = "yardstick/1"

#: Where a snapshot file is looked for and written, unless `TARGUM_TABLES_DIR` says.
BOX_DIR = Path("/var/lib/targum/tables")
LAPTOP_DIR = Path.home() / ".targum" / "tables"

#: A snapshot's file: `yardstick-news-v3.json` for Hebrew, `yardstick-ru-conversation-v1.json`
#: for another language's (targum-internal#752), whose register `ru:conversation` is
#: written with a hyphen, since a colon is no character for a file's name.
_FILE = re.compile(r"^yardstick-(?P<register>(?:[a-z]{2,3}-)?[a-z]+)-v(?P<version>\d+)\.json$")


def file_stem(register: str) -> str:
    """How a register is spelled in its snapshot's file name: `ru-conversation` for
    `ru:conversation`, and a Hebrew register as it is."""
    return register.replace(":", "-")


def _register_of_stem(stem: str) -> str:
    head, sep, tail = stem.partition("-")
    return f"{head}:{tail}" if sep else stem


def directory() -> Path:
    """The tables directory: `TARGUM_TABLES_DIR`, the box's where the box's state is,
    the laptop's everywhere else."""
    named = os.environ.get("TARGUM_TABLES_DIR", "").strip()
    if named:
        return Path(named).expanduser()
    return BOX_DIR if BOX_DIR.parent.is_dir() else LAPTOP_DIR


def bare(lemma: str) -> str:
    """A lemma as a yardstick keys it: without points, so a word kept from a pointed
    headword meets the list's unpointed lemma (`level.known_share` does the same)."""
    from ..vocalize.base import strip_nikkud

    return strip_nikkud(lemma)[0].strip()


@dataclass(frozen=True)
class Yardstick:
    """One register's snapshot, as a reader's figure is measured against it."""

    register: str
    version: int
    made_at: str
    #: Bare lemma → its share of the list's running words; the shares add up to one.
    weights: Mapping[str, float] = field(repr=False)
    tokens: int = 0
    digest: str = ""

    def coverage(self, known: Iterable[str]) -> float:
        """The share of the list's running words that `known` covers. A word not on the
        list — a function word, a name, a word too rare to be on it — adds nothing."""
        keys = {bare(lemma) for lemma in known}
        # fsum, so the same words give the same share in whatever order a set yields them.
        return min(1.0, math.fsum(self.weights.get(key, 0.0) for key in keys))


#: The dashes a line of dialogue opens with, which a lemma never begins with.
_DASHES = "-\u2010\u2011\u2012\u2013\u2014\u2212"


def _counts(store: Store, register: str, depth: int) -> dict[str, int]:
    """One register's commonest content lemmas, bare, with their counts."""
    from .words import WORDS

    counts: dict[str, int] = {}
    for key, n in store.top(WORDS, register, limit=depth * 2):
        # A subtitle's dialogue dash reaches some lemmas ("-знать"): the word is the same.
        lemma = bare(key).lstrip(_DASHES)
        if lemma:
            counts[lemma] = counts.get(lemma, 0) + int(n)
    return counts


def blend_share(own: int, brought: int) -> float:
    """How much of a blended list is readers' material: its share of the two registers'
    content words together, and never more than `BLEND_CAP`. Nothing where the pool is
    under `BLEND_FLOOR`."""
    if brought < BLEND_FLOOR or own <= 0:
        return 0.0
    return min(BLEND_CAP, brought / (own + brought))


def build(store: Store, register: str, depth: int = DEPTH) -> dict[str, Any] | None:
    """The snapshot of one register as it stands in the tables now, or None where the
    register holds fewer than `FLOOR` running content words. Not written: `write` does.

    News takes in the news readers brought once that share of the pool holds
    `BLEND_FLOOR` content words: each lemma's weight is its rate in the register and its
    rate in the pool, mixed by `blend_share`, so readers' material is never more than half
    of the list. News must still cross `FLOOR` on its own sources. Social, video,
    podcasts and everyday are what readers brought of each, with any public counts of
    the register added (`SUMMED`); "What learners bring" is the rest of the pool. Online
    video takes in television's counts too (`ALSO`).
    """
    counts = _counts(store, register, depth)
    for also in ALSO.get(register, ()):
        for held in (also, pooled(also)):
            for lemma, n in _counts(store, held, depth).items():
                counts[lemma] = counts.get(lemma, 0) + n
    if register in SUMMED:
        for lemma, n in _counts(store, pooled(register), depth).items():
            counts[lemma] = counts.get(lemma, 0) + n
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:depth]
    total = sum(n for _, n in ranked)
    if total < FLOOR:
        return None
    share = 0.0
    brought_total = 0
    brought: list[tuple[str, int]] = []
    if register in BLENDED:
        pool = _counts(store, pooled(register), depth)
        brought = sorted(pool.items(), key=lambda item: (-item[1], item[0]))[:depth]
        brought_total = sum(n for _, n in brought)
        share = blend_share(total, brought_total)
    if share:
        mixed: dict[str, float] = {}
        for lemma, n in ranked:
            mixed[lemma] = mixed.get(lemma, 0.0) + (1 - share) * n / total
        for lemma, n in brought:
            mixed[lemma] = mixed.get(lemma, 0.0) + share * n / brought_total
        kept = sorted(mixed.items(), key=lambda item: (-item[1], item[0]))[:depth]
        whole = math.fsum(weight for _, weight in kept)
        weights = {lemma: weight / whole for lemma, weight in kept}
        hashed: list[Any] = [RULE, ranked, {"imports": brought, "share": share}]
    else:
        weights = {lemma: n / total for lemma, n in ranked}
        hashed = [RULE, ranked]
    digest = hashlib.sha256(
        json.dumps(hashed, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    made: dict[str, Any] = {
        "register": register,
        "rule": RULE,
        "depth": depth,
        "tokens": total,
        "lemmas": len(weights),
        "digest": digest,
        "provenance": provenance(store, register),
        "weights": weights,
    }
    if share:
        made["blend"] = {"imports_share": share, "imports_tokens": brought_total}
        made["provenance"] += provenance(store, pooled(register))
    elif register in SUMMED:
        made["provenance"] += provenance(store, pooled(register))
    for also in ALSO.get(register, ()):
        made["provenance"] += provenance(store, also) + provenance(store, pooled(also))
    return made


def provenance(store: Store, register: str) -> list[dict[str, Any]]:
    """What a register's counts came from: per licence and tool, how many units and
    running words (every word, function words included), and up to five of its sources."""
    from .words import WORDS

    if not store.file.is_file():
        return []
    with closing(store._connect()) as db:
        rows = db.execute(
            "SELECT c.licence, c.tool, COUNT(DISTINCT c.id), COALESCE(SUM(t.n), 0),"
            " GROUP_CONCAT(DISTINCT c.source) FROM contribution c"
            " LEFT JOIN tally t ON t.contribution_id = c.id"
            " WHERE c.superseded_at IS NULL AND c.tbl = ? AND c.register = ?"
            " GROUP BY c.licence, c.tool ORDER BY 4 DESC",
            (WORDS, register),
        ).fetchall()
    return [
        {
            "licence": str(licence),
            "tool": str(tool),
            "units": int(units),
            "tokens": int(tokens),
            "sources": sorted(str(sources or "").split(","))[:5],
        }
        for licence, tool, units, tokens, sources in rows
    ]


def missing_sources(store: Store, register: str, last: Mapping[str, Any]) -> list[str]:
    """The sources a list names in its provenance that this ledger holds no current count
    of, in the register or in the pool's share of it: what a list made elsewhere would
    lose if it were rebuilt here."""
    from .words import WORDS

    named = {
        str(source)
        for entry in last.get("provenance") or []
        for source in (entry.get("sources") or [])
        if source
    }
    if not named:
        return []
    if not store.file.is_file():
        return sorted(named)
    registers = [register, pooled(register)]
    for also in ALSO.get(register, ()):
        registers += [also, pooled(also)]
    marks = ",".join("?" * len(registers))
    with closing(store._connect()) as db:
        held = {
            str(row[0])
            for row in db.execute(
                "SELECT DISTINCT source FROM contribution WHERE superseded_at IS NULL"
                f" AND tbl = ? AND register IN ({marks})",  # noqa: S608 - marks only
                (WORDS, *registers),
            )
        }
    return sorted(named - held)


def versions(register: str, where: Path | None = None) -> list[tuple[int, Path]]:
    """Every snapshot file of one register in the tables directory, oldest first."""
    folder = where or directory()
    if not folder.is_dir():
        return []
    found = []
    for file in folder.iterdir():
        matched = _FILE.match(file.name)
        if matched and _register_of_stem(matched["register"]) == register:
            found.append((int(matched["version"]), file))
    return sorted(found)


def _month(stamp: str) -> str:
    return stamp[:7]


@dataclass
class Written:
    """What `write` did for one register."""

    register: str
    #: `written`, `unchanged` (the counts give the same list), `held` (this month's
    #: version stands until the month turns), `short` (under `FLOOR`, nothing written), or
    #: `kept` (these counts lack a source the list they would replace was made from).
    outcome: str
    version: int = 0
    file: Path | None = None
    tokens: int = 0


def write(
    store: Store,
    register: str,
    where: Path | None = None,
    *,
    force: bool = False,
    now: datetime | None = None,
) -> Written:
    """Write a new snapshot of one register when one is due: there is none yet, the last
    one was made in an earlier month (UTC), its rule is not this one, or `force`. A list
    the counts give unchanged is never written twice. The file is written whole and then
    renamed into place, so a reader never meets half of one.
    """
    folder = where or directory()
    stamp = (now or datetime.now(UTC)).isoformat(timespec="seconds")
    held = versions(register, folder)
    last: dict[str, Any] | None = None
    if held:
        try:
            last = json.loads(held[-1][1].read_text(encoding="utf-8"))
        except (OSError, ValueError):
            last = None
    if (
        not force
        and last is not None
        and last.get("rule") == RULE
        and _month(str(last.get("made_at") or "")) == _month(stamp)
    ):
        return Written(register, "held", held[-1][0], held[-1][1], int(last.get("tokens") or 0))
    made = build(store, register)
    if made is None:
        return Written(register, "short")
    if last is not None and last.get("digest") == made["digest"]:
        return Written(register, "unchanged", held[-1][0], held[-1][1], made["tokens"])
    if (
        not force
        and last is not None
        and last.get("rule") == RULE
        and register not in SHRINKS
        and missing_sources(store, register, last)
    ):
        # A list is never replaced by counts that lack one of its sources: a list made on
        # a laptop from an outside corpus, copied to a box whose ledger never had that
        # corpus's counts, keeps the corpus rather than dropping it at the month's turn.
        # A changed rule or `force` writes anyway: the operator, or the rule, decided.
        return Written(register, "kept", held[-1][0], held[-1][1], made["tokens"])
    version = (held[-1][0] if held else 0) + 1
    made = {"version": version, "made_at": stamp, **made}
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / f"yardstick-{file_stem(register)}-v{version}.json"
    partial = file.with_suffix(".json.partial")
    partial.write_text(json.dumps(made, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    partial.replace(file)
    return Written(register, "written", version, file, made["tokens"])


def write_all(
    store: Store, where: Path | None = None, *, force: bool = False, now: datetime | None = None
) -> list[Written]:
    """`write` for each register the card's picker may offer, in every language that has
    yardsticks (`registers.every_picker`, targum-internal#752), and no other: targum's own
    scenes and the weekly are never a yardstick (David, 2026-10-30). What learners bring
    is (`registers.IMPORTS`, 2026-11-01), once its pool crosses `FLOOR` like any other:
    every row of it already stands on ten readers' material."""
    return [write(store, register, where, force=force, now=now) for register in every_picker()]


#: (file, its mtime) → the yardstick read from it, so a page load reads no file twice.
_LOADED: dict[tuple[str, float], Yardstick] = {}


def load(register: str, where: Path | None = None) -> Yardstick | None:
    """The newest snapshot of one register, or None where there is none (or it cannot be
    read). A register with none is absent from the card, never a 0%."""
    if register not in every_picker():
        return None
    held = versions(register, where)
    for version, file in reversed(held):
        try:
            key = (str(file), file.stat().st_mtime)
        except OSError:
            continue
        if key in _LOADED:
            return _LOADED[key]
        try:
            raw = json.loads(file.read_text(encoding="utf-8"))
            weights = {str(k): float(v) for k, v in dict(raw["weights"]).items()}
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if not weights:
            continue
        one = Yardstick(
            register=register,
            version=version,
            made_at=str(raw.get("made_at") or ""),
            weights=weights,
            tokens=int(raw.get("tokens") or 0),
            digest=str(raw.get("digest") or ""),
        )
        _LOADED[key] = one
        return one
    return None
