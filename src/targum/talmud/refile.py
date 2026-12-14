"""Past marks on the daf, filed again by the clause they were read in (targum-internal#779).

Until the Gemara's clauses had languages, a word marked on the daf went to the list of
its segment's language, and then of its spelling across the page: a word of a baraita
inside an Aramaic segment was counted as Aramaic, and a word the Mishnah shares with the
Gemara as Aramaic too (#778). The rebuilt amudim say, for each word on them, which list
it goes to. This reads that off the readers and moves the marks it can be sure of.

Sure means: the reader looked the word up (`event`, kind `lookup`) in the daf, and every
time they did, every place the word stands in that line of the rebuilt amud says the
other language, and says it with one dictionary form. Anything mixed, unsure, looked up
somewhere else in the same language, or never looked up stays where it is. A mark has
no record of where it was made, and a lookup is the nearest thing to one.

A move is a tombstone on the old row and a new row in the other language, keeping the
stage, the meaning, the note and the dates, both under a new revision so every signed-in
browser takes them (`sync.js`, `MENDED`). Nothing is deleted. Each run saves the rows it
changed, so `undo` can put them back, skipping any the reader has touched since.

A browser that is not signed in is not re-filed: there is no record of it to read.
"""

from __future__ import annotations

import html as markup
import json
import re
import time
import uuid
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ..vocalize.base import strip_nikkud

if TYPE_CHECKING:
    from ..accounts import Store

#: The two lists a daf word can be filed in.
LISTS = ("he", "arc")

_DATA = re.compile(r'<script type="application/json" id="targum-data">(.*?)</script>', re.DOTALL)
#: A line's bare text, which a row's offsets are counted in.
_LINE = re.compile(
    r'data-id="(?P<sid>[^"]+)"[^>]*>.*?<p class="src plain"[^>]*>(?P<text>.*?)</p>', re.DOTALL
)

#: The table each run's saved rows are kept in, for `undo`. Made here, not in the
#: accounts schema: it belongs to this one repair.
_LOG = """
CREATE TABLE IF NOT EXISTS refile_daf (
  run      TEXT    NOT NULL,
  person   INTEGER NOT NULL,
  language TEXT    NOT NULL,
  lemma    TEXT    NOT NULL,
  was      TEXT,
  seen     INTEGER NOT NULL
);
"""


@dataclass(frozen=True)
class Place:
    """One word on a rebuilt amud: its surface without points, its dictionary form, and
    the list it goes to ("" for none)."""

    surface: str
    lemma: str
    tongue: str


def places(html: str) -> tuple[str, dict[str, list[Place]]]:
    """A built reader's document id, and every word of it by segment."""
    found = _DATA.search(html)
    if found is None:
        return "", {}
    lines = {one["sid"]: markup.unescape(one["text"]) for one in _LINE.finditer(html)}
    data = json.loads(found.group(1).replace("<\\/", "</"))
    lemmas: list[str] = data.get("lemmas") or []
    tongues: list[str] | None = data.get("tongues")
    page = "arc"
    out: dict[str, list[Place]] = {}
    for sid, rows in (data.get("words") or {}).items():
        # A row's offsets are into the line's bare text, which the page prints.
        text = lines.get(sid, "")
        for row in rows:
            index = int(row[4])
            if index >= len(lemmas):
                continue
            tongue = tongues[index] if tongues is not None and index < len(tongues) else page
            surface = text[int(row[0]) : int(row[1])]
            out.setdefault(sid, []).append(Place(surface, lemmas[index], tongue))
    return str(data.get("document") or ""), out


def readers(root: Path) -> Iterator[Path]:
    """Every amud's reader under the corpus root."""
    yield from sorted(root.glob("*/*/reader/index.html"))


def amudim(paths: Iterable[Path], wanted: set[str]) -> dict[str, dict[str, list[Place]]]:
    """The words of each wanted document, by its id, read from whichever reader has it.

    A reader is about a megabyte, and only the documents somebody looked a word up in are
    wanted, so each file is checked for a wanted id before it is parsed."""
    out: dict[str, dict[str, list[Place]]] = {}
    for path in paths:
        if len(out) == len(wanted):
            break
        html = path.read_text(encoding="utf-8")
        if not any(one in html for one in wanted - out.keys()):
            continue
        document, words = places(html)
        if document in wanted:
            out[document] = words
    return out


@dataclass
class Move:
    person: int
    language: str
    lemma: str
    to_language: str
    to_lemma: str


@dataclass
class Report:
    run: str = ""
    moved: dict[str, int] = field(default_factory=lambda: {"he": 0, "arc": 0})
    stayed: int = 0
    moves: list[Move] = field(default_factory=list)


def _bare(text: str) -> str:
    return strip_nikkud(text)[0]


def verdict(
    lemma: str,
    surface: str,
    language: str,
    looked: Iterable[tuple[str, str, str]],
    words: Mapping[str, Mapping[str, list[Place]]],
) -> tuple[str, str] | None:
    """Where a word should be filed, as (list, dictionary form), or None to leave it.

    `looked` is each lookup of the word: its document, segment and the language the page
    filed it under then. A lookup outside the rebuilt daf in the word's own language says
    it belongs where it is. Inside, every place the word stands in the line it was looked
    up in must say the same other list with one dictionary form. A word the rebuild
    reads under another dictionary form, as the Hebrew reader reads a baraita's words
    that the Aramaic table read before, is found by the surface it was marked at."""
    written = _bare(surface)
    targets: set[tuple[str, str]] = set()
    for document, segment, said in looked:
        amud = words.get(document)
        if amud is None:
            if said == language:
                return None
            continue
        line = amud.get(segment, [])
        here = [one for one in line if one.lemma == lemma]
        if not here and written:
            here = [one for one in line if _bare(one.surface) == written]
        if not here:
            return None
        targets.update((one.tongue, one.lemma) for one in here)
    if len(targets) != 1:
        return None
    tongue, form = next(iter(targets))
    if tongue == language or tongue not in LISTS:
        return None
    return tongue, form


def plan(store: Store, words: Mapping[str, Mapping[str, list[Place]]]) -> Report:
    """What a run would move, reading only."""
    report = Report()
    db = store.db
    rows = db.execute(
        "SELECT person, language, lemma, surface FROM word WHERE gone = 0 AND language IN (?, ?)",
        LISTS,
    ).fetchall()
    for row in rows:
        looked = [
            (str(one["document"]), str(one["segment"]), str(one["language"]))
            for one in db.execute(
                "SELECT DISTINCT document, segment, language FROM event"
                " WHERE person = ? AND kind = 'lookup' AND word = ?",
                (row["person"], row["lemma"]),
            )
        ]
        if not any(document in words for document, _, _ in looked):
            continue
        found = verdict(str(row["lemma"]), str(row["surface"]), str(row["language"]), looked, words)
        if found is None:
            report.stayed += 1
            continue
        report.moves.append(
            Move(int(row["person"]), str(row["language"]), str(row["lemma"]), *found)
        )
        report.moved[found[0]] += 1
    return report


def wanted(store: Store) -> set[str]:
    """Every document a word on a Hebrew or Aramaic list was looked up in."""
    return {
        str(row["document"])
        for row in store.db.execute(
            "SELECT DISTINCT event.document FROM event JOIN word"
            " ON word.person = event.person AND word.lemma = event.word"
            " WHERE event.kind = 'lookup' AND word.gone = 0 AND word.language IN (?, ?)"
            " AND event.document != ''",
            LISTS,
        )
    }


def refile(store: Store, root: Path, *, dry_run: bool = False) -> Report:
    """Move every mark the rebuilt daf is sure of, or say what would move."""
    words = amudim(readers(root), wanted(store))
    report = plan(store, words)
    if dry_run or not report.moves:
        return report
    report.run = uuid.uuid4().hex[:12]
    now = int(time.time() * 1000)
    with store.write() as db:
        db.execute(_LOG.strip())
        stamps: dict[int, int] = {}
        for move in report.moves:
            if move.person not in stamps:
                stamps[move.person] = _revision(db, move.person)
            stamp = stamps[move.person]
            old = db.execute(
                "SELECT * FROM word WHERE person = ? AND language = ? AND lemma = ?",
                (move.person, move.language, move.lemma),
            ).fetchone()
            there = db.execute(
                "SELECT * FROM word WHERE person = ? AND language = ? AND lemma = ?",
                (move.person, move.to_language, move.to_lemma),
            ).fetchone()
            _log(db, report.run, move.person, move.language, move.lemma, old, now)
            _log(db, report.run, move.person, move.to_language, move.to_lemma, there, now)
            db.execute(
                "UPDATE word SET gone = 1, seen = ?, revision = ?"
                " WHERE person = ? AND language = ? AND lemma = ?",
                (now, stamp, move.person, move.language, move.lemma),
            )
            if there is not None and not there["gone"]:
                # The other list has the word already, marked there by the reader: that
                # mark is theirs, and this one only leaves the wrong list.
                continue
            moved = {**dict(old), "language": move.to_language, "lemma": move.to_lemma}
            moved.update(seen=now, gone=0, revision=stamp)
            _put(db, moved)
    return report


def undo(store: Store, run: str) -> int:
    """Put back what one run changed, row by row, where the reader has not touched the
    row since. Returns how many rows were put back."""
    with store.write() as db:
        db.execute(_LOG.strip())
        logged = db.execute(
            "SELECT * FROM refile_daf WHERE run = ? ORDER BY rowid", (run,)
        ).fetchall()
        now = int(time.time() * 1000)
        stamps: dict[int, int] = {}
        back = 0
        for one in logged:
            person = int(one["person"])
            current = db.execute(
                "SELECT * FROM word WHERE person = ? AND language = ? AND lemma = ?",
                (person, one["language"], one["lemma"]),
            ).fetchone()
            if current is not None and int(current["seen"]) > int(one["seen"]):
                continue  # touched since the run: the reader's say wins
            if person not in stamps:
                stamps[person] = _revision(db, person)
            if one["was"] is None:
                if current is not None:
                    db.execute(
                        "UPDATE word SET gone = 1, seen = ?, revision = ?"
                        " WHERE person = ? AND language = ? AND lemma = ?",
                        (now, stamps[person], person, one["language"], one["lemma"]),
                    )
                    back += 1
                continue
            row: dict[str, Any] = json.loads(one["was"])
            row.update(seen=now, revision=stamps[person])
            _put(db, row)
            back += 1
        return back


def _revision(db: Any, person: int) -> int:
    db.execute("UPDATE person SET revision = revision + 1 WHERE id = ?", (person,))
    return int(db.execute("SELECT revision FROM person WHERE id = ?", (person,)).fetchone()[0])


def _log(db: Any, run: str, person: int, language: str, lemma: str, row: Any, now: int) -> None:
    db.execute(
        "INSERT INTO refile_daf (run, person, language, lemma, was, seen)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (run, person, language, lemma, None if row is None else json.dumps(dict(row)), now),
    )


def _put(db: Any, row: Mapping[str, Any]) -> None:
    columns = list(row)
    db.execute(
        f"INSERT OR REPLACE INTO word ({', '.join(columns)})"
        f" VALUES ({', '.join('?' for _ in columns)})",
        [row[name] for name in columns],
    )
