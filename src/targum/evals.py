"""Where a score goes so the next one can be compared with it (targum-internal#163).

Every Hebrew stage has been measured at most once, and none of the numbers survive a
change. `annotate/score.py` fixed the hard half of that for the annotator: it runs the
production path over a hand tagging and produces a scorecard. What it does not do is
remember. A scorecard is written, read once by whoever ran it, and superseded by the next
one, so "did that change make it better" is answered from memory or not at all.

This is the remembering. One append-only file of rows, each one a stage, the system that
ran, the version of it, a metric and a number.

**Rows, not scorecards.** A scorecard is a shape that belongs to the annotator, and
alignment, nikkud and transcription will each want their own. What they have in common is
exactly a row: on this date, this system at this version scored this on this metric over
this many items. Keeping the common part means one file holds every stage and a trend is
a filter rather than a join.

**JSONL, in the repository, appended to.** A score is a number about content rather than
content — `LICENSING.md`'s line, and the reason #163 can keep scores for sources whose
text may never ship. So this file is public, and putting it in git rather than beside the
models means the trend has a history with commits attached: what changed on the day the
number moved is the next question every time, and `git log -p` already answers it.

**Nothing is de-duplicated.** Running the same version twice appends twice, and the two
rows agreeing is the evidence that the harness is deterministic — which is #163's fourth
acceptance criterion and cannot be checked by a file that silently collapses them.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from collections.abc import Iterable, Sequence
from datetime import date
from pathlib import Path
from typing import Any

#: In the repository, beside the code that produced the numbers.
DEFAULT = Path("evals/ledger.jsonl")

#: Where a score may not fall below, or rise above, before a PR fails. One file, beside
#: the ledger, so that accepting a worse number is an edit a reviewer sees rather than a
#: threshold argued with somewhere else (targum-internal#163, criterion 5).
FLOORS = Path("evals/floors.json")

#: The stages #163 names, the chat's (`grading`, #213; `recast`, #219; `chat`, #242;
#: `ask`, #223), `stress` (#260), `suggest` (#244), `rail` (#324, which writes no rows
#: yet) and `said` (#266, how French is said on its card). `evals/README.md` says what
#: writes each. Not an enum: a stage nobody has written yet should be recordable the day
#: somebody does, without this file being the thing in the way.
STAGES = (
    "segment",
    "lemma",
    "vocalize",
    "stress",
    "difficulty",
    "align",
    "transcribe",
    "grading",
    "recast",
    "chat",
    "ask",
    "suggest",
    "rail",
    "said",
    # How the connector reads to a host (2026-10-06): time to the first Hebrew line,
    # tool calls, result sizes and the contract, from scripts/eval_connector.py. It
    # writes its own rows under evals/connector/ rather than the ledger.
    "connector",
    # The card's Russian aspect partner line against ling-ru's reviewed list
    # (2026-10-30), from scripts/eval_aspect_partners.py.
    "partners",
    # The French card's false friend line, read in context by ling-fr (2026-11-05,
    # targum-internal#644), from scripts/eval_false_friends.py.
    "friends",
    # The French card's register lines, *ne* dropped and *on* for "we" (French hard spot
    # 7), on ling-fr's own gold, from scripts/eval_register.py.
    "register",
    # The Gemara's argument terms and the move each makes, against the William Davidson
    # English (Aramaic's seventh hard spot), from scripts/eval_aramaic_moves.py.
    "moves",
    # The chat's quote check on Aramaic (design.md §12, 2026-12-02): unsourced runs in
    # Hebrew letters taken out of a reply, sourced quotes kept, from
    # scripts/eval_aramaic_quotes.py.
    "quotes",
)


#: What `targum eval <name>` runs: the harness in `scripts/` for each stage. A stage two
#: scripts measure is named `stage/<corpus>`, after the corpora in `evals/SOURCES.md`,
#: and the bare stage lists both rather than picking one. `evals/README.md` says what
#: each writes; the scripts stay where they are, and this is only the way in.
SCRIPTS = {
    "lemma/iahlt": "score_annotation.py",
    "lemma/ud": "eval_lemma.py",
    "vocalize": "measure_pointing.py",
    "stress/wiktionary-ru": "eval_stress.py",
    "stress/tanakh-taamim": "eval_hebrew_stress.py",
    # The same gold, the stress rule fed by a local tagger instead of OSHB (#325).
    "stress/tanakh-taamim-tagger": "eval_stress_tagger.py",
    # The vav-consecutive read off the pointing, against OSHB's own tag (#449).
    "lemma/oshb": "eval_vav_consecutive.py",
    # The pronoun on the end read off the pieces line, against OSHB's suffix codes (#450).
    "lemma/oshb-suffixes": "eval_pronoun_suffixes.py",
    # The construct state from OSHB's state letter, on the build's token (#454).
    "lemma/oshb-construct": "eval_construct_state.py",
    # Aramaic's emphatic state read off the pointing, against OSHB's state letter in
    # Daniel and Ezra (design.md §12, "Aramaic's lenses").
    "lemma/oshb-aramaic": "eval_aramaic_state.py",
    # ד־ read off the hand table's answer, against OSHB's דִּי (the same section).
    "lemma/oshb-aramaic-particles": "eval_aramaic_particles.py",
    # A pronoun on the end of an Aramaic word, against OSHB's Sp2/Sp3 (the same section).
    "lemma/oshb-aramaic-suffixes": "eval_aramaic_suffixes.py",
    # An Aramaic verb's stem read off the pointing, against OSHB's stem letter (the same
    # section).
    "lemma/oshb-aramaic-stems": "eval_aramaic_stems.py",
    # The Gemara's abbreviations written out, against the William Davidson Edition's own
    # expansions of the Vilna text's (the same section).
    "lemma/davidson-abbreviations": "eval_aramaic_abbreviations.py",
    # An Aramaic participle read off the pointing, against OSHB's participle tags (the
    # same section).
    "lemma/oshb-aramaic-participle": "eval_aramaic_participle.py",
    # The Aramaic lemmatiser's headwords against OSHB's lexemes, the stage standard's
    # lemma floor for Aramaic (the same section, 2026-12-02).
    "lemma/oshb-aramaic-lemma": "eval_aramaic_lemma.py",
    # The pointing's stress rules for modern text, against the accents (#454, #500).
    "stress/tanakh-segolate": "eval_segolate.py",
    "align": "eval_align.py",
    # Onkelos's words to the Hebrew words they render, against ling-arc's hand gold
    # (targum-internal G3, design.md §12, 2026-10-25).
    "align/onkelos-gold": "eval_onkelos_align.py",
    "grading": "eval_grading.py",
    "recast": "eval_recast.py",
    "chat": "eval_why.py",
    # French's own set: learner lines and a rubric read off the reply (#644).
    "chat/fr-cases": "eval_chat_fr.py",
    "ask": "eval_ask.py",
    "suggest": "eval_suggest.py",
    # The estimate of the words a reader has not marked, held out and simulated (#613).
    "suggest/estimate": "eval_estimate.py",
    "suggest/difficulty": "eval_difficulty_features.py",
    "suggest/learning": "eval_learning.py",
    "rail": "eval_rail.py",
    "said": "eval_liaison.py",
    "connector": "eval_connector.py",
    "partners": "eval_aspect_partners.py",
    "friends": "eval_false_friends.py",
    # French register: *ne* dropped and *on* for "we", on ling-fr's own gold.
    "register": "eval_register.py",
    # The passé composé against the imparfait, on ling-fr's French-shelf gold (#644).
    "lemma/pc-imparfait": "eval_pc_imparfait.py",
    # The Gemara's argument terms, against the William Davidson English's renderings.
    "moves": "eval_aramaic_moves.py",
    # The chat's quote check on Aramaic, over recorded replies; `--live` prices a run of
    # the model itself and `--spend` makes it.
    "quotes": "eval_aramaic_quotes.py",
}


def script_for(name: str) -> str:
    """The script `targum eval <name>` runs, or a `ValueError` saying what would do."""
    if name in SCRIPTS:
        return SCRIPTS[name]
    within = sorted(known for known in SCRIPTS if known.startswith(f"{name}/"))
    if within:
        raise ValueError(f"{name} is measured more than one way; one of {', '.join(within)}")
    raise ValueError(f"no eval called {name!r}; one of {', '.join(SCRIPTS)}")


@dataclasses.dataclass(frozen=True)
class Row:
    """One number, and everything needed to know what it is a number about."""

    at: str
    stage: str
    system: str
    version: str
    metric: str
    score: float
    n: int
    corpus: str = ""
    note: str = ""

    def key(self) -> tuple[str, str, str]:
        """What makes two rows comparable: the same measurement, taken twice.

        The system is deliberately *not* in it. In this codebase the annotator's name is
        its version — the name is the cache key, so it changes whenever anything about
        the annotator does — and keying on it would file every change under a heading of
        its own, so nothing would ever be seen to move. What a trend is about is the
        measurement: lemma accuracy on iahltwiki, across whatever produced it.
        """
        return (self.stage, self.corpus, self.metric)

    def as_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def read(path: Path = DEFAULT) -> list[Row]:
    """Every row, oldest first. A ledger that is not there yet is an empty one."""
    if not path.exists():
        return []
    rows: list[Row] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        rows.append(Row(**json.loads(line)))
    return rows


def append(rows: Sequence[Row], path: Path = DEFAULT) -> int:
    """Add rows to the end. Returns how many were written.

    Appended rather than rewritten: two people scoring different stages on the same
    afternoon should not be able to lose each other's numbers, and an append of a whole
    line is the one write a filesystem will not tear.
    """
    if not rows:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row.as_dict(), ensure_ascii=False, sort_keys=True) + "\n")
    return len(rows)


def _files(paths: Iterable[Path]) -> list[tuple[str, Path]]:
    """Every file under `paths`, named the way the fingerprint names it: a file by its
    own name, a file in a directory by its path inside that directory."""
    found: list[tuple[str, Path]] = []
    for path in paths:
        if path.is_dir():
            found.extend(
                (inner.relative_to(path).as_posix(), inner)
                for inner in path.rglob("*")
                if inner.is_file()
            )
        else:
            found.append((path.name, path))
    return sorted(found)


def fingerprint(paths: Iterable[Path]) -> str:
    """The first 12 hex of a sha256 over the reference files a score was taken against.

    Almost every gold set is fetched from a default branch or a live dump, so the command
    that fetched it can bring down different bytes next year (`evals/SOURCES.md`). The
    ledger cannot keep the set, but it can keep what the set was, so that a number can be
    checked again against exactly the files it came from, or known not to be.

    One file is its own sha256, so `shasum -a 256 <file>` re-checks it by eye. Several
    files, or a directory, hash the lines `<sha256>  <name>` sorted by name, a file in a
    directory named by its path inside it; `targum evals --fingerprint <path>` computes
    either. A file that is not there hashes as `missing` rather than failing a run whose
    score has already been paid for.
    """
    files = _files(paths)
    if len(files) == 1 and files[0][1].is_file():
        return hashlib.sha256(files[0][1].read_bytes()).hexdigest()[:12]
    lines = []
    for name, path in files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"
        lines.append(f"{digest}  {name}\n")
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()[:12]


def pinned(note: str, paths: Iterable[Path]) -> str:
    """`note` with `gold=<fingerprint>` on the end: the reference a row was scored on.

    In the note rather than a column of its own, so the ledger's schema, and every row
    written before the pin existed, stays as it was.
    """
    return marked(note, fingerprint(paths))


def marked(note: str, gold: str) -> str:
    """`note` with a fingerprint already taken on the end, after a space where the note
    is `key=value` pairs and after a semicolon where it is a sentence."""
    mark = f"gold={gold}"
    if not note:
        return mark
    last = note.split()[-1]
    return f"{note} {mark}" if "=" in last else f"{note}; {mark}"


def latest(rows: Iterable[Row]) -> dict[tuple[str, str, str], Row]:
    """The most recent row for each measurement, by position in the file.

    By position and not by date, because two runs on one day are ordinary and the file
    is the record of what happened in what order.
    """
    found: dict[tuple[str, str, str], Row] = {}
    for row in rows:
        found[row.key()] = row
    return found


def moved(rows: Sequence[Row], key: tuple[str, str, str]) -> tuple[Row, Row] | None:
    """The last two rows of one measurement that came from different systems, older first.

    The pair a regression is read off. Two rows from the same system at the same version
    are the determinism check rather than a trend, so they are skipped: comparing a
    thing with itself reports no movement and hides the movement before it.
    """
    seen = [row for row in rows if row.key() == key]
    if len(seen) < 2:
        return None
    last = seen[-1]
    for row in reversed(seen[:-1]):
        if (row.system, row.version) != (last.system, last.version):
            return (row, last)
    return None


@dataclasses.dataclass(frozen=True)
class Floor:
    """One line a measurement may not cross, for one system.

    Named for the system because the ledger holds every system ever measured against a
    key — the one the shelf runs and the ones it was compared with — and a comparison run
    of a worse system is a measurement, not a regression. `system` is a prefix, so a
    name that carries a revision after it still matches. One of `at_least` and `at_most`
    is set: a rate wants a floor, a count of failures wants a ceiling.
    """

    stage: str
    corpus: str
    metric: str
    system: str
    at_least: float | None = None
    at_most: float | None = None
    why: str = ""

    def key(self) -> tuple[str, str, str]:
        return (self.stage, self.corpus, self.metric)

    def holds(self, score: float) -> bool:
        if self.at_least is not None and score < self.at_least:
            return False
        return not (self.at_most is not None and score > self.at_most)

    def line(self) -> str:
        if self.at_least is not None:
            return f"at least {self.at_least}"
        return f"at most {self.at_most}"


@dataclasses.dataclass(frozen=True)
class Breach:
    floor: Floor
    row: Row

    def __str__(self) -> str:
        return (
            f"{self.row.stage} {self.row.metric} on {self.row.corpus or '-'}: "
            f"{self.row.system} scored {self.row.score} on {self.row.at}, "
            f"wanted {self.floor.line()}"
        )


def floors(path: Path = FLOORS) -> list[Floor]:
    """Every floor in the file. No file, no floors — and no gate, which is said in the
    table rather than hidden."""
    if not path.exists():
        return []
    loaded = json.loads(path.read_text(encoding="utf-8"))
    out: list[Floor] = []
    for raw in loaded:
        one = Floor(**raw)
        if (one.at_least is None) == (one.at_most is None):
            raise ValueError(f"a floor sets exactly one of at_least and at_most: {raw}")
        out.append(one)
    return out


def breaches(rows: Sequence[Row], limits: Sequence[Floor]) -> list[Breach]:
    """Every floor the ledger's newest matching row crosses.

    Newest by position, among the rows of the floor's key whose system starts with the
    floor's. A floor with no row yet is not a breach: nothing has been measured, and a
    gate that failed on a stage nobody has run would be a gate everybody learns to
    ignore. It is the table's job to say that the floor is waiting.
    """
    found: list[Breach] = []
    for floor in limits:
        matching = [
            row for row in rows if row.key() == floor.key() and row.system.startswith(floor.system)
        ]
        if matching and not floor.holds(matching[-1].score):
            found.append(Breach(floor, matching[-1]))
    return found


def rows_from_scorecard(
    payload: dict[str, Any],
    *,
    stage: str = "lemma",
    at: str | None = None,
    note: str = "",
) -> list[Row]:
    """Turn a `scripts/score_annotation.py` scorecard into ledger rows.

    That script already writes `{"gold": ..., "cards": [...]}` with a `rates` block per
    card, so the numbers exist and the only thing missing was somewhere to put them.
    Reading its output rather than re-running the annotator is deliberate: scoring loads
    a BERT model and takes minutes, and nothing about recording a number should need one.

    A rate of `None` is not a score of zero — it is a base of zero, a metric that had
    nothing to measure — so it is left out rather than written down as a nought that a
    trend would later read as a collapse.

    A scorecard that carries `gold.fingerprints` (one per corpus, which
    `score_annotation.py` writes) has each row's note pinned to its corpus's; `+dict`
    cards are the same sentences, so they take the same pin.
    """
    when = at or date.today().isoformat()
    pins = (payload.get("gold") or {}).get("fingerprints") or {}
    rows: list[Row] = []
    for card in payload.get("cards", []):
        system = str(card.get("annotator", "?"))
        version = str(card.get("version") or system)
        corpus = str(card.get("corpus", ""))
        paired = int(card.get("paired") or 0)
        pin = pins.get(corpus.split("+")[0])
        said = marked(note, str(pin)) if pin else note
        for metric, score in (card.get("rates") or {}).items():
            if score is None:
                continue
            rows.append(
                Row(
                    at=when,
                    stage=stage,
                    system=system,
                    version=version,
                    metric=str(metric),
                    score=float(score),
                    n=paired,
                    corpus=corpus,
                    note=said,
                )
            )
    return rows


def table(rows: Sequence[Row]) -> str:
    """The ledger as one table: where each measurement stands, and what it did last.

    Movement is shown against the last different version, so a re-run says nothing and a
    change says how much. Blank where there is only one version to go on, because a first
    measurement has not moved — it has arrived.
    """
    if not rows:
        return "No scores recorded yet."
    lines = [f"{'stage':11} {'metric':22} {'corpus':14} {'score':>8} {'moved':>9}  system"]
    for key, row in sorted(latest(rows).items()):
        pair = moved(rows, key)
        shift = ""
        if pair:
            delta = row.score - pair[0].score
            shift = f"{delta:+.4f}"
        lines.append(
            f"{row.stage:11} {row.metric:22} {row.corpus:14} "
            f"{row.score:8.4f} {shift:>9}  {row.system[:44]}"
        )
    return "\n".join(lines)
