"""How far along each language is, as a promise checked against the facts.

design.md §12, "A badge is a promise, checked" (2026-10-12); targum-internal#445.

A language in the menu wears one of three words — Experimental, Alpha, Beta — and each is
a promise to the reader, not a note about how targum was built:

- **Experimental:** we read it and translate it. Nothing else is promised.
- **Alpha:** the learning loop works, and a person has checked it. Every word has a
  lemma above its floor, there is a ladder of levels, the chat talks it, a voice reads
  it, the shelf has texts and recordings at every level a learner sits at, David has
  read ten texts end to end as a learner, and every hard spot on the language's list is
  covered: computed per word, shown on a card or lens, and measured against gold with a
  floor.
- **Beta:** what we would let a stranger pay for, unattended. Alpha plus a bigger shelf
  with a second medium and a feed that grows by itself, the box building a new text with
  no laptop in the loop, chat evals in the language with floors, a practice for every
  hard spot, and no blocker on the known-issues list.

The two tables that used to say this disagreed — `translate/prompts.py` called Hebrew
"alpha" and the rest "R&D", `lang.js` called Hebrew Beta and three others Alpha — and
neither could be checked. This module is the one place the claim is made (`DECLARED`),
and `tests/test_stages.py` fails when a claim outruns the facts (`earned`). A promotion
is a commit here; a regression anywhere in the pipeline fails CI.

**An exception is named and dated** (`KEPT`). Hebrew kept the Beta it wore before the
standard from 2026-10-12, while its measurements, its read-through record and its
practices caught up, and the test printed its shortfall instead of failing on it. It
earned Beta on 2026-10-14 and the entry came out. Russian is kept at Alpha from 2026-10-21,
short only of its read-through (David). Hebrew is kept at Beta again from 2026-10-25, when
the floors came to count modern Hebrew alone and its B1 held 53 texts of 90 (David). B1
cleared on the box's measure of 2026-11-16, and the Beta now stands on A2, at 80 texts of
90. Nothing may be added to `KEPT` without a design.md
entry first, and the entry's name is in its `why`.

**The record is a fact here, its substance stays private** (`RECORDED`, 2026-10-13). The
read-through, the known-issues list and the reading of that list for blockers live in
targum-internal (`languages/<code>.md`, `known-issues.md`), which nothing public can read.
Each is entered in `RECORDED` with its date and the targum-internal commit it points to,
so the test checks that the record exists, is complete and is fresh, and a person can
follow the pointer to read it. The read-through names its ten texts; the reading for
blockers goes stale after `BLOCKERS_FRESH` days, because a list read once is not a list
read before the next stranger arrives.

The shelf is counted on the library's own ruler (`levelmap`), which places a text on
three levels. CEFR is finer, and the floors are stated in CEFR by the mapping in
`levelmap.cefr_rows`: A1 is an Easy text under both of Easy's ceilings and short (the Easy
spec without its floors, 2026-11-15), A2 the rest of Easy, B1 is Simplified, and Native
is counted as one level, B2 and up (David, 2026-10-12). The
text ruler splits Native into B2, C1, C2 and Past C2 for a text's own level since
2026-10-29 (design.md §12, "Your level, v3"), and `cefr_rows` still gives `B2+` as the four
together, which is what the floors read. The counts a test reads are the
committed snapshot in `evals/shelf.json`, written by `targum stages --measure` from a
catalogue, the week's published issues and the builds on disk, the way the evals ledger is
committed and re-run.

**The floors count the modern ladder** (David, 2026-10-25; `levelmap.ladder_of`). A
language's row in the snapshot is its modern texts, which for every language but Hebrew is
all of them. Hebrew's Tanakh, revival, rabbinic and medieval texts are counted beside it,
per register, under `registers`, and printed by `targum stages`; none of them is held to a
floor. The weekly's three editions are modern Hebrew and are counted on the ladder.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Any

from .translate.prompts import READING


class Stage(StrEnum):
    """The three words, in order. A language wears the highest it has earned."""

    experimental = "experimental"
    alpha = "alpha"
    beta = "beta"

    @property
    def rank(self) -> int:
        return ORDER.index(self)

    def __lt__(self, other: object) -> bool:
        return isinstance(other, Stage) and self.rank < other.rank

    def __ge__(self, other: object) -> bool:
        return isinstance(other, Stage) and self.rank >= other.rank


ORDER: tuple[Stage, ...] = (Stage.experimental, Stage.alpha, Stage.beta)

#: The levels the shelf floors are stated at. "B2+" is Native counted as one level: B2, C1,
#: C2 and Past C2 together (`levelmap.NATIVE_ALIAS`).
CEFR_LEVELS: tuple[str, ...] = ("A1", "A2", "B1", "B2+")

#: The levels a learner sits at, which Alpha must furnish.
LEARNER_LEVELS: tuple[str, ...] = ("A1", "A2", "B1", "B2+")


@dataclass(frozen=True)
class Floor:
    """A shelf floor at one level: texts, and texts with a recording."""

    texts: int
    recordings: int


#: Shelf floors per stage and level, set 2026-10-12 against the measured Hebrew shelf once
#: `scripts/measure_difficulty.py` had written `sentence` for the catalogue (David,
#: 2026-10-11: Beta just under Hebrew, Alpha about two fifths of Beta). Hebrew's thinnest
#: level held 95 texts (A2) and 37 recordings (B2+); one floor serves every level.
SHELF: dict[Stage, dict[str, Floor]] = {
    Stage.alpha: {level: Floor(36, 14) for level in LEARNER_LEVELS},
    Stage.beta: {level: Floor(90, 35) for level in CEFR_LEVELS},
}


@dataclass(frozen=True)
class HardSpot:
    """One of a language's known difficulties, and how targum covers it.

    Covered means all three: `computed` names what the pipeline computes per word or
    line; `shown` names where the reader sees it; `floor` names the (system, corpus,
    metric) in `evals/floors.json` that measures it against gold. A spot with no floor is
    not covered, however well it is drawn.
    """

    name: str
    #: "feature:Case" (a kept morphological feature), "stage:stress" (a pipeline stage),
    #: "dicta:binyan" (derived by the Hebrew annotator), "syntax:governed" (read off the
    #: stored syntax, `annotate.governed`), "lookup:openrussian:partners", "lookup:motion"
    #: (`annotate.motion`), "grammar:word_order" (read off the stored grammar,
    #: `annotate.word_order`), "pointing:vav_consecutive" (read off the pointed text,
    #: `annotate.vav_consecutive`), "pieces:suffixes" (read off the pieces line and the
    #: word's letters, `annotate.suffixes`), "lookup:false_friends"
    #: (`annotate.false_friends`), "rule:french_register" (read off the words,
    #: `annotate.french_register`), "pointing:aramaic_state" (read off the pointed text,
    #: `annotate.aramaic_state`), "lookup:aramaic_particles" (read off the hand table's
    #: answer, `annotate.aramaic_particles`), "pointing:aramaic_suffixes"
    #: (`annotate.aramaic_suffixes`), "pointing:aramaic_stems" (`annotate.aramaic_stems`),
    #: "pointing:aramaic_participle" (`annotate.aramaic_participle`),
    #: "lookup:aramaic_abbreviations" (`annotate.aramaic_abbreviations`),
    #: "lookup:aramaic_moves" (the Gemara's argument terms, `annotate.aramaic_moves`), or
    #: "none".
    computed: str
    #: "card", "lens", "marks" (in the text), "pieces" (the pieces line), or "none".
    shown: str
    floor: tuple[str, str, str] | None = None
    #: Where the research (targum-internal, research/hard-spots-2026-10-11) says a lens
    #: rather than a card is the right surface, because feedback does not fix it.
    lens: bool = False
    #: The registers the spot is declared out of, each with the reason written beside it
    #: (design.md §12, "Past Beta, the badge drops", 2026-10-14): ("modern", "…") for a
    #: spot that is Biblical only. Claimed in every other register in `REGISTERS`. A
    #: declaration with no reason, or one out of every register, is not covered.
    declared_out: tuple[tuple[str, str], ...] = ()
    #: A floor per register, for a spot claimed in more than one where each has its own
    #: gold (targum-internal#450, 2026-10-21): pronoun suffixes are scored against IAHLT in
    #: modern text and against Open Scriptures in Biblical, and one floor holds only one of
    #: them. Each register claimed must name one that exists. Empty where `floor` speaks
    #: for the spot, which is every spot before this one.
    floors: tuple[tuple[str, tuple[str, str, str]], ...] = ()

    @property
    def computed_at_all(self) -> bool:
        return self.computed != "none"

    @property
    def shown_at_all(self) -> bool:
        return self.shown != "none"

    @property
    def registers(self) -> tuple[str, ...]:
        """The registers the spot is claimed in."""
        out = {register for register, _ in self.declared_out}
        return tuple(register for register in REGISTERS if register not in out)

    @property
    def declared_honestly(self) -> bool:
        """Every register it is declared out of is one targum reads, with a reason, and at
        least one register is left to claim."""
        return bool(self.registers) and all(
            register in REGISTERS and why.strip() for register, why in self.declared_out
        )


#: The registers a spot is covered in, past Beta (design.md §12, 2026-10-14). Rabbinic
#: Hebrew and liturgy are not required. A text is Biblical when `models.is_biblical` says
#: so, and modern otherwise. Hebrew's alone: no other language targum reads has a second
#: register on the shelf, so `targum stages` says no register for theirs.
REGISTERS: tuple[str, ...] = ("modern", "biblical")
REGISTERED_LANGUAGES: frozenset[str] = frozenset({"he"})


@dataclass(frozen=True)
class Kept:
    """A badge kept by decision rather than earned, with its date and its review date."""

    stage: Stage
    since: date
    review: date
    why: str


#: The claim. One word per language targum reads; a language not here wears nothing.
DECLARED: dict[str, Stage] = {
    "he": Stage.beta,
    "ru": Stage.alpha,
    "it": Stage.experimental,
    "fr": Stage.experimental,
    "arc": Stage.experimental,
    "yi": Stage.experimental,
}


@dataclass(frozen=True)
class Record:
    """The private record, entered as public facts (see the module docstring).

    `read_through` is the ten texts David read end to end as a learner, A1 to B2, with
    the date the findings were filed; `issues_listed` the date the known-issues list was
    drawn up; `blockers_read` the date the list was last read with no blocker open.
    `where` is the targum-internal commit each date points to."""

    read: tuple[str, ...] = ()
    read_through: date | None = None
    issues_listed: date | None = None
    blockers_read: date | None = None
    where: str = ""
    #: Who read the ten texts, where a language's `Bar` names who may (Aramaic's, David's
    #: decision of 2026-12-02). Empty for a read-through by David, which every other
    #: language's is.
    reader: str = ""


#: How many texts a read-through names, and how long a reading for blockers holds.
READ_THROUGH_TEXTS = 10
BLOCKERS_FRESH = 45

#: The record per language. A language not here has none.
RECORDED: dict[str, Record] = {
    "he": Record(
        read=(
            "scene-118-the-payslip",
            "scene-74-the-group-chat",
            "scene-191-working-from-home",
            "mjb-egalat-habarzel",
            "ruth",
            "mjb-havera",
            "gv-baloch-march",
            "news-jaffa-conference",
            "mishnah-bikkurim",
            "parasha-tazria",
        ),
        read_through=date(2026, 10, 14),
        issues_listed=date(2026, 10, 12),
        blockers_read=date(2026, 10, 14),
        where="targum-internal ea4f23d (languages/he.md, known-issues.md)",
    ),
    "ru": Record(
        issues_listed=date(2026, 10, 13),
        where="targum-internal 30d9a1e (languages/ru.md)",
    ),
    # The list drawn up with the per-language records (targum-internal#445), entered under
    # targum-internal#644. No read-through yet, and no reading for blockers.
    "fr": Record(
        issues_listed=date(2026, 10, 12),
        where="targum-internal b4c0740 (languages/fr.md)",
    ),
    # A draft list, drawn up 2026-12-02 with the proposal for Aramaic's own Alpha
    # (design.md §12, "Aramaic's Alpha is a reader's, not a speaker's"), on a targum-internal
    # branch not yet merged. No read-through, and no reading for blockers.
    "arc": Record(
        issues_listed=date(2026, 12, 2),
        where="targum-internal 8941a14 (languages/arc.md, branch arc-known-issues)",
    ),
}


#: The exception the test tolerates, named and dated. Hebrew earned the Beta it had been
#: kept at on 2026-10-14 (David, 2026-10-12), and is kept at it again from 2026-10-25 while
#: modern B1 is under the floor; Russian is kept at Alpha from 2026-10-21 while its
#: read-through is done. See the module docstring.
KEPT: dict[str, Kept] = {
    "he": Kept(
        stage=Stage.beta,
        since=date(2026, 10, 25),
        review=date(2026, 12, 31),
        why=(
            'design.md §12, "The floors count modern Hebrew" (David, 2026-10-25): '
            "the shelf floors read the modern ladder alone. Modern B1 cleared its floor on "
            "2026-11-16; A2 holds 80 texts of 90, and is the one floor short."
        ),
    ),
    "ru": Kept(
        stage=Stage.alpha,
        since=date(2026, 10, 21),
        review=date(2026, 12, 31),
        why=(
            'design.md §12, "Russian wears Alpha while its read-through is done" '
            "(David, 2026-10-21): short only of the read-through of ten texts on record."
        ),
    ),
}


@dataclass(frozen=True)
class Bar:
    """Where a language's Alpha asks something else of it than the standard does, by a
    design.md §12 entry named in `why`.

    The standard was written for spoken modern languages: the chat talks it, a voice reads
    it, David reads ten texts. A language nobody speaks is held to what a reader of it can
    be given, and every other criterion stands as written.
    """

    why: str
    #: The chat explains the language in English and quotes only the text's own words,
    #: in place of talking it: the language is never in `TALKED`, and is in `QUOTES_ONLY`.
    explains: bool = False
    #: A voice where a licensed recording exists, and where none does, none, with the page
    #: saying so (`UNVOICED`), in place of a synthetic voice reading it.
    recordings_or_said: bool = False
    #: The shelf's recording floor at every level, in place of the stage's, while no
    #: recording a reader may be given exists.
    recordings: int | None = None
    #: Who may do the read-through, by the name `Record.reader` carries.
    readers: tuple[str, ...] = ()


#: The languages under a bar of their own, each with its design.md entry: Aramaic's,
#: decided by David 2026-12-02.
BARS: dict[str, Bar] = {
    "arc": Bar(
        why=(
            "design.md §12, \"Aramaic's Alpha is a reader's, not a speaker's\" (proposed "
            "2026-12-02): Aramaic is never written by a model (2026-10-25), no reading "
            "tradition has been chosen for a voice, and nobody here but ling-arc reads it."
        ),
        explains=True,
        recordings_or_said=True,
        recordings=0,
        readers=("ling-arc",),
    ),
}

#: Languages the chat answers in the reader's own language, quoting only the words of
#: the texts: every run in Hebrew letters in a reply is checked against the text the
#: reader has open, what they and targum's tools put in the conversation, and the shelf's
#: published text in the language, and a run those do not have is taken out before the
#: reader sees it (`chat/quotes.py`). This set is what turns the check on in the chat
#: (`session.Chats.answer`), so a language here is held to it on the next deploy.
#:
#: Aramaic since 2026-12-03 (design.md §12, 2026-12-02). Being here is half the fact: the
#: other half is the check's eval holding its floors on the committed ledger
#: (`QUOTE_EVALS`), so `Facts.explains` is not earned by a name alone.
QUOTES_ONLY: frozenset[str] = frozenset({"arc"})

#: The eval that shows the quote check works, per language in `QUOTES_ONLY`: the
#: (stage, corpus) its floors are named under (`scripts/eval_aramaic_quotes.py`).
QUOTE_EVALS: dict[str, tuple[str, str]] = {"arc": ("quotes", "arc-quotes")}

#: Languages with no licensed recording on the shelf, and the string that tells a reader
#: so where a voice would be (`strings/en.json`). A language enters with its string; the
#: string must exist for the fact to hold. The reader draws it where Listen would be, on
#: any text in the language with no recording and no film (`builder._unvoiced`).
#:
#: Aramaic since 2026-12-03 (design.md §12, 2026-12-02): no voice reads it
#: (`speech.SPOKEN`), and no licensed recording of an Orthodox male reader is known.
UNVOICED: dict[str, str] = {"arc": "reader.page.no-recording-yet"}


def bar(language: str) -> Bar | None:
    return BARS.get(_code(language))


def floors_for(language: str, stage: Stage) -> dict[str, Floor]:
    """The shelf floors a language is held to at a stage: the stage's, with the
    language's bar's recording floor in place of the stage's where it names one."""
    wanted = SHELF[stage]
    held = bar(language)
    if held is None or held.recordings is None:
        return dict(wanted)
    count = held.recordings
    return {level: Floor(floor.texts, count) for level, floor in wanted.items()}


_DICTA = "dicta/dicta-il/dictabert-joint"
_MENAKED = "dicta-il/dictabert-large-char-menaked"

#: Each language's hard spots, ranked by how much they block a reader, from the research
#: of 2026-10-11 (targum-internal, research/hard-spots-2026-10-11). Five to seven each,
#: and up to eleven where design.md §12 lengthens the list past Beta ("Past Beta, the
#: badge drops", 2026-10-14: Hebrew's seven become eleven, the cheapest first).
#: The floors named here must exist in `evals/floors.json` for the spot to count as
#: covered; `tests/test_stages.py` checks that.
HARD_SPOTS: dict[str, tuple[HardSpot, ...]] = {
    "he": (
        HardSpot(
            "root and binyan", "dicta:binyan", "card", (_DICTA, "iahltknesset", "binyan_accuracy")
        ),
        HardSpot(
            "nikkud and homographs",
            "stage:vocalize",
            "marks",
            (_MENAKED, "dicta-modern", "word_exact"),
        ),
        HardSpot(
            "tense, person and the participle",
            "feature:Tense",
            "card",
            (_DICTA, "iahltknesset", "tense_accuracy"),
        ),
        HardSpot(
            "governed prepositions and et",
            "syntax:governed",
            "card",
            (_DICTA, "iahltknesset", "governed_precision"),
            lens=True,
            # Read off the stored syntax, which Biblical text barely has (targum-internal
            # #454): the reader's lens and the practice keep to modern text.
            declared_out=(
                (
                    "biblical",
                    "Biblical text carries almost no syntax: 199 of Genesis's 20,753 tokens "
                    "have a parse, and the floor is IAHLT's modern treebank",
                ),
            ),
        ),
        HardSpot(
            "gender and number agreement",
            "feature:Gender",
            "card",
            (_DICTA, "iahltknesset", "gender_accuracy"),
        ),
        HardSpot(
            "construct state and definiteness",
            "feature:Definite",
            "card",
            (_DICTA, "iahltknesset", "construct_precision"),
            # Biblical text says it from Open Scriptures' state letter since oshb/7
            # (targum-internal#454): a floor for each register, as pronoun suffixes have.
            floors=(
                ("modern", (_DICTA, "iahltknesset", "construct_precision")),
                ("biblical", ("oshb-state/1", "oshb-wlc", "construct_precision")),
            ),
        ),
        HardSpot(
            "stress and pronunciation",
            "stage:stress",
            "marks",
            ("stress-rule/1", "tanakh-taamim-v2", "rule_accuracy"),
            # A floor for each register since the segolate rule (targum-internal#454): the
            # Tanakh's accents, and ling-he's hand-read modern gold.
            floors=(
                ("biblical", ("stress-rule/1", "tanakh-taamim-v2", "rule_accuracy")),
                ("modern", ("stress-rule/2", "modern-stress-handread", "modern_milel_precision")),
            ),
        ),
        # The first of the four design.md §12 adds past Beta (targum-internal#449,
        # 2026-10-21). ויאמר is past: read off the pointing on every Biblical text
        # (`annotate.vav_consecutive`), said on the card and lit by a lens, and scored
        # against Open Scriptures' own tag, recall beside precision in floors.json.
        HardSpot(
            "the vav-consecutive",
            "pointing:vav_consecutive",
            "card",
            ("vav-rule/1", "oshb-wlc", "vav_precision"),
            lens=True,
            declared_out=(
                (
                    "modern",
                    "modern Hebrew does not use the form, and ויאמר in a modern text is a verse "
                    "quoted",
                ),
            ),
        ),
        # The second (targum-internal#450, 2026-10-21). שלו, אותך, לפניהם: the pronoun on
        # the end, named on the card off the pieces line and the word's own letters
        # (`annotate.suffixes`), lit by a lens, and asked whose or to whom. Claimed in both
        # registers, so a floor for each: IAHLT's split-off pronouns for modern text, Open
        # Scriptures' suffix codes for Biblical.
        HardSpot(
            "pronoun suffixes",
            "pieces:suffixes",
            "card",
            (_DICTA, "iahltknesset", "suffix_precision"),
            lens=True,
            floors=(
                ("modern", (_DICTA, "iahltknesset", "suffix_precision")),
                ("biblical", ("suffix-rule/1", "oshb-wlc", "suffix_precision")),
            ),
        ),
    ),
    # Measured on `ru-local` (`annotate/russian.py`), the reader production has run since
    # 2026-09-27, not on the model it replaced.
    "ru": (
        HardSpot(
            "cases with their governing preposition",
            "feature:Case",
            "lens",
            ("ru-local", "ud-ru-syntagrus", "case_accuracy"),
        ),
        HardSpot(
            "aspect",
            "feature:Aspect",
            "card",
            ("ru-local", "ud-ru-syntagrus", "aspect_accuracy"),
        ),
        HardSpot(
            "stress", "stage:stress", "marks", ("stress", "wiktionary-ru", "stress_precision")
        ),
        HardSpot(
            "verbs of motion",
            "lookup:motion",
            "card",
            ("ru-local", "ud-ru-syntagrus", "motion_precision"),
        ),
        HardSpot(
            "gender and animacy",
            "feature:Gender",
            "card",
            ("ru-local", "ud-ru-syntagrus", "gender_accuracy"),
        ),
        HardSpot(
            "word order",
            "grammar:word_order",
            "lens",
            ("ru-local", "ud-ru-syntagrus", "inverted_subject_precision"),
            lens=True,
        ),
        HardSpot(
            "participles",
            "feature:VerbForm",
            "card",
            ("ru-local", "ud-ru-syntagrus", "participle_precision"),
        ),
    ),
    "fr": (
        HardSpot(
            "gender", "feature:Gender", "card", ("model-lemma", "ud-fr-gsd", "gender_accuracy")
        ),
        HardSpot(
            "object clitics, role and antecedent",
            "feature:Role",
            "card",
            ("model-lemma", "ud-fr-gsd", "role_accuracy"),
        ),
        # Scored on ling-fr's hand-read gold of 62 sentences from the French shelf, the
        # tense the card names against the one she read (targum-internal#644), with the
        # traps it must call neither beside it in floors.json.
        HardSpot(
            "passé composé against imparfait",
            "feature:Tense",
            "card",
            ("model-lemma", "pd-fr-pc-imp", "pc_imp_accuracy"),
        ),
        HardSpot(
            "liaison and the sound-spelling gap",
            "stage:said",
            "pieces",
            ("morphalou-3.1+gruut-liaison", "pd-fr-drafted", "liaison_precision"),
        ),
        # targum's own list, read line by line and in context by ling-fr on 2026-11-05
        # (targum-internal#644, #267).
        HardSpot(
            "false friends",
            "lookup:false_friends",
            "card",
            ("false-friends", "pd-fr-friends", "friend_precision"),
        ),
        HardSpot(
            "subjunctive", "feature:Mood", "card", ("model-lemma", "ud-fr-gsd", "mood_accuracy")
        ),
        # Register, not error (D5, 2026-11-05): a negation said without *ne* gets its
        # formal clause on the card, and an *on* the sentence says is "we" says so. Rules
        # on the words (`annotate/french_register.py`), scored on a 134-sentence gold.
        HardSpot(
            "register: ne-drop and on/nous",
            "rule:french_register",
            "card",
            ("register-rule", "fr-register-own", "nedrop_precision"),
        ),
    ),
    "it": (
        HardSpot(
            "gender, agreement and the article system",
            "feature:Gender",
            "card",
            ("model-lemma", "ud-it-isdt", "gender_accuracy"),
        ),
        HardSpot("clitics and clusters", "none", "none", None),
        HardSpot(
            "the past system: essere/avere and the passato remoto", "feature:Tense", "card", None
        ),
        HardSpot(
            "subjunctive", "feature:Mood", "card", ("model-lemma", "ud-it-isdt", "mood_accuracy")
        ),
        HardSpot("articulated prepositions", "none", "none", None),
        HardSpot("stress and gemination", "none", "none", None),
        HardSpot("non-canonical mapping: piacere and si", "none", "none", None),
    ),
    # No list yet: a list is written when somebody who reads the language can review it.
    "yi": (),
    # The research's seven (ling-arc, 2026-10-25), ranked by how much each blocks a reader,
    # and taken by design.md §12 ("Aramaic has a hard-spot list"). The emphatic state is
    # the first covered: read off Onkelos's pointing (`annotate.aramaic_state`), lit by
    # the state lens and scored on Open Scriptures' state letter in Daniel and Ezra; ד־
    # the second, read off the hand table's answer (`annotate.aramaic_particles`) and lit
    # by the particles lens beside ית; the pronoun on the end the third, read off the
    # pointing (`annotate.aramaic_suffixes`) and lit, ending alone, by the suffix lens.
    # The participle as present is read off the pointing (`annotate.aramaic_participle`)
    # and said on the card; its floor scores the participle, and the fused pronoun and קא
    # wait on ling-arc's hand gold. The abbreviations are written out on the card from the
    # hand table, every reading it holds (`annotate.aramaic_abbreviations`). The argument
    # terms are found in the Gemara's words (`annotate.aramaic_moves`), named on the card
    # and lit one move at a time by the moves lens, and scored on the William Davidson
    # English's renderings over Berakhot. All seven are covered; the list does not move
    # the badge.
    "arc": (
        HardSpot(
            "prefixed particles and ד־",
            "lookup:aramaic_particles",
            "lens",
            ("arc-particles/1", "oshb-aramaic", "dalet_precision"),
            lens=True,
        ),
        HardSpot(
            "emphatic, absolute and construct state",
            "pointing:aramaic_state",
            "lens",
            ("arc-state/3", "oshb-aramaic", "emphatic_precision"),
            lens=True,
        ),
        HardSpot(
            "suffixes on nouns, prepositions and ית",
            "pointing:aramaic_suffixes",
            "lens",
            ("arc-suffixes/1", "oshb-aramaic", "suffix_precision"),
            lens=True,
        ),
        HardSpot(
            "the participle as present, its enclitics and קא",
            "pointing:aramaic_participle",
            "card",
            ("arc-participle/1", "oshb-aramaic", "participle_precision"),
        ),
        HardSpot(
            "the verb stems",
            "pointing:aramaic_stems",
            "card",
            ("arc-stems/1", "oshb-aramaic", "stem_precision"),
        ),
        # Written out on the card from the hand table (`annotate.aramaic_abbreviations`),
        # scored on the William Davidson Edition's own expansions of the Vilna text's.
        HardSpot(
            "abbreviations and roshei teivot",
            "lookup:aramaic_abbreviations",
            "card",
            ("arc-abbreviations/1", "davidson-abbreviations", "abbreviation_precision"),
        ),
        HardSpot(
            "the argument terms and the move each makes",
            "lookup:aramaic_moves",
            "lens",
            ("arc-moves/1", "davidson-berakhot", "move_precision"),
            lens=True,
        ),
    ),
}

#: Languages whose ladder is their own rather than a word ladder in `level.LADDERS`.
#: Aramaic climbs its Targums, by the median measured difficulty of each body of them
#: (`touchstones.aramaic_ladder`), and shows the reader no CEFR letter, since the CEFR is
#: tied to a language's everyday words (design.md §12, "Aramaic climbs from Onkelos to the
#: daf", 2026-10-25). It is the ladder the standard asks for; its texts are placed on the
#: shelf's levels by the same rule as every language's (`levelmap.level_for`), which the
#: shelf floors count.
OWN_LADDERS: frozenset[str] = frozenset({"arc"})

#: Which languages the box can build a new text in with no laptop in the loop. A
#: language whose lemmas are bought by the model is cache-only on the box (memory
#: 2026-09-17): a text built on the laptop ships its reader, not its cache entries.
#: Aramaic has no lemmatiser at all.
#:
#: French since 2026-11-17 (French Beta's two ops gaps, epic targum-internal#628): a
#: new French video is built on the box by `targum grow run` on its timer, pressed
#: through `Library.press` and claimed like any build, its lemmas bought inside that
#: claim into the box's own cache — so the cache-only rule above is a rebuild's, not a
#: new build's. The promise holds once the timer is armed (`deploy/targum-grow.service`).
BUILDS_UNATTENDED: frozenset[str] = frozenset({"he", "fr"})

#: Which languages have chat evals *in the language* with floors in `evals/floors.json`.
#: The `recast` rows for `tatoeba-ru` and `ntrex-128-in-ru` measure Hebrew recast for a
#: Russian-reading account, not Russian talk; Russian's own are targum-internal#286.
CHAT_EVALS: frozenset[str] = frozenset({"he"})

#: A language's own chat eval set, as (stage, corpus) in the ledger: its chat evals are
#: present once every floor on that set has a row, and the newest row holds it. French's
#: is forty-two learner lines and a rubric read off the reply (`scripts/eval_chat_fr.py`,
#: `chat/rubric.py`, targum-internal#644); its floors are in `evals/floors.json`, held by
#: the French contract at its version (`chat-contract/fr2`), so a run of an older contract
#: is history and recording a run of today's that holds them is what moves French.
CHAT_EVAL_SETS: dict[str, tuple[str, str]] = {"fr": ("chat", "fr-cases")}

#: The cases each set is scored on. A row counts only where it was scored on these bytes
#: (its note's `gold=`) and at the chat's model of today (its version): a run on cases
#: since changed, or on a model since replaced, says nothing about the chat now (qa on
#: #1287).
CHAT_EVAL_CASES: dict[str, Path] = {
    "fr": Path(__file__).resolve().parent.parent.parent / "evals" / "chat-fr-cases.jsonl"
}

#: What grows a language's shelf without anybody's hand: the parasha, the daily and the
#: weekly for Hebrew; the weekly's Russian edition for Russian; for French, the catalogue's
#: growing channels, built on the box inside a month's credits (`grow`, 2026-11-17).
GROWING: dict[str, str] = {
    "he": "parasha, daily, weekly",
    "ru": "weekly, Russian edition",
    "fr": "growing channels (targum grow)",
}

#: Where the committed shelf snapshot lives, and where the floors do.
SHELF_SNAPSHOT = Path(__file__).resolve().parent.parent.parent / "evals" / "shelf.json"
FLOORS = Path(__file__).resolve().parent.parent.parent / "evals" / "floors.json"
LEDGER = Path(__file__).resolve().parent.parent.parent / "evals" / "ledger.jsonl"


@dataclass
class Facts:
    """What is true of a language, read off the code, the ledger and the shelf snapshot."""

    language: str
    reads: bool
    #: None where no lemma floors are named for the language; otherwise whether every
    #: named floor holds against the committed ledger.
    lemmatiser: bool | None
    ladder: bool
    talk: bool
    voice: bool
    #: Counts per CEFR level, or None where no snapshot covers the language.
    shelf: dict[str, Floor] | None
    #: Hard spot name -> covered.
    covered: dict[str, bool] = field(default_factory=dict)
    #: Hard spot name -> a practice is registered for it.
    practices: dict[str, bool] = field(default_factory=dict)
    read_through: bool = False
    known_issues: bool = False
    builds_unattended: bool = False
    chat_evals: bool = False
    second_medium: bool | None = None
    growing: bool = False
    no_blocker: bool = False
    #: The chat answers in English and quotes only the text's words (`QUOTES_ONLY`), and
    #: never holds a conversation in the language.
    explains: bool = False
    #: The page says plainly that no licensed recording exists (`UNVOICED`).
    unvoiced_said: bool = False
    #: Who did the read-through, as the record names them ("" for David).
    reader: str = ""


def reading_codes() -> set[str]:
    return {code for code, _ in READING}


def wears(language: str) -> Stage | None:
    """The word a language wears, or None for one not in the table."""
    return DECLARED.get(_code(language))


def _code(language: str) -> str:
    return (language or "").split("-")[0].lower()


def _floors_for(language: str, floors: Iterable[Any]) -> list[Any]:
    """The lemma floors that measure this language's lemmatiser."""
    corpora = {
        "he": ("iahltwiki", "iahltknesset"),
        "fr": ("ud-fr-gsd", "ud-fr-gsd-curly"),
        "ru": ("ud-ru-syntagrus",),
        "it": ("ud-it-isdt", "ud-it-isdt-curly"),
        "yi": ("ud-yi-yitb",),
        # Open Scriptures' lexemes over the Aramaic of Daniel and Ezra (2026-12-02,
        # `scripts/eval_aramaic_lemma.py`). The hard spots share the corpus and are told
        # apart by their metrics, none of which is a lemma's.
        "arc": ("oshb-aramaic",),
    }.get(language, ())
    return [
        floor
        for floor in floors
        if floor.stage == "lemma"
        and floor.corpus in corpora
        and floor.metric
        in {
            "lemma",
            "lemma_accuracy",
            "token_recall",
            "pos",
            "upos_accuracy",
            "lemma_precision",
            "lemma_recall",
        }
    ]


def _lemmatiser_holds(language: str, floors: list[Any], rows: list[Any]) -> bool | None:
    from . import evals

    mine = _floors_for(language, floors)
    if not mine:
        return None
    return not evals.breaches(rows, mine)


def _chat_evals_hold(language: str, floors: list[Any], rows: list[Any]) -> bool:
    """Whether a language has chat evals in the language, with floors: named in
    `CHAT_EVALS`, or its set in `CHAT_EVAL_SETS` measured against every floor it has, the
    newest row of each holding. A floor with no row yet is not met: the set has not run."""
    from . import evals

    if language in CHAT_EVALS:
        return True
    named = CHAT_EVAL_SETS.get(language)
    if named is None:
        return False
    mine = [floor for floor in floors if (floor.stage, floor.corpus) == named]
    if not mine:
        return False
    rows = _current(rows, named, CHAT_EVAL_CASES.get(language))
    for floor in mine:
        if not any(
            row.key() == floor.key() and row.system.startswith(floor.system) for row in rows
        ):
            return False
    return not evals.breaches(rows, mine)


def _quote_evals_hold(language: str, floors: list[Any], rows: list[Any]) -> bool:
    """Whether the quote check's eval for a language has floors, a row of its system for
    each, and no breach, on the committed ledger. Unlike a chat eval it calls no model,
    so no case file or model is pinned: the check is code, and the row is its output."""
    from . import evals

    named = QUOTE_EVALS.get(language)
    if named is None:
        return False
    mine = [floor for floor in floors if (floor.stage, floor.corpus) == named]
    if not mine:
        return False
    for floor in mine:
        if not any(
            row.key() == floor.key() and row.system.startswith(floor.system) for row in rows
        ):
            return False
    return not evals.breaches(rows, mine)


def _current(rows: list[Any], named: tuple[str, str], cases: Path | None) -> list[Any]:
    """The set's rows scored on its case file as it stands and at today's chat model."""
    from . import evals
    from .chat import CHAT_MODEL

    if cases is None:
        return []
    gold = f"gold={evals.fingerprint([cases])}"
    return [
        row
        for row in rows
        if (row.stage, row.corpus) == named
        and row.version == CHAT_MODEL
        # `evals.marked` always puts the pin last.
        and str(row.note or "").endswith(gold)
    ]


def _covered(spot: HardSpot, floors: Iterable[Any]) -> bool:
    if spot.floor is None or not spot.computed_at_all or not spot.shown_at_all:
        return False
    if not spot.declared_honestly:
        return False
    held = list(floors)
    if spot.floors:
        named = dict(spot.floors)
        return all(
            register in named and _floored(named[register], held) for register in spot.registers
        )
    return _floored(spot.floor, held)


def _floored(floor: tuple[str, str, str], floors: Iterable[Any]) -> bool:
    system, corpus, metric = floor
    # A floor names a system by prefix, as `evals.breaches` matches it.
    return any(
        system.startswith(f.system) and f.corpus == corpus and f.metric == metric for f in floors
    )


def read_shelf(path: Path = SHELF_SNAPSHOT) -> dict[str, dict[str, Floor]]:
    """The committed shelf snapshot: language -> CEFR level -> counts."""
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Floor]] = {}
    for language, levels in (raw.get("languages") or {}).items():
        out[language] = {
            level: Floor(int(counts.get("texts", 0)), int(counts.get("recordings", 0)))
            for level, counts in levels.items()
        }
    return out


def _levels(levels: Mapping[str, Floor]) -> dict[str, dict[str, int]]:
    return {
        level: {"texts": floor.texts, "recordings": floor.recordings}
        for level, floor in levels.items()
    }


def write_shelf(
    counts: Mapping[str, Mapping[str, Floor]],
    *,
    measured: date,
    videos: Mapping[str, int] | None = None,
    registers: Mapping[str, Mapping[str, Mapping[str, Floor]]] | None = None,
    path: Path = SHELF_SNAPSHOT,
) -> None:
    """The snapshot `targum stages --measure` writes, dated, for the test to read: the
    modern ladder per language under `languages`, which the floors read, and every other
    register per language under `registers`, which they do not (David, 2026-10-25)."""
    payload = {
        "measured": measured.isoformat(),
        "levels": list(CEFR_LEVELS),
        "languages": {language: _levels(levels) for language, levels in sorted(counts.items())},
        "videos": dict(sorted((videos or {}).items())),
        "registers": {
            language: {register: _levels(levels) for register, levels in sorted(held.items())}
            for language, held in sorted((registers or {}).items())
        },
    }
    path.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def _practices(language: str) -> dict[str, bool]:
    """Which hard spots have a practice registered (`practices.REGISTERED`,
    targum-internal#440)."""
    from . import practices

    registered = getattr(practices, "REGISTERED", {}).get(language, {})
    return {spot.name: bool(registered.get(spot.name)) for spot in HARD_SPOTS.get(language, ())}


def read_registers(path: Path = SHELF_SNAPSHOT) -> dict[str, dict[str, dict[str, Floor]]]:
    """The registers off the modern ladder, per language, from the committed snapshot:
    language -> register -> CEFR level -> counts. Reported, never held to a floor."""
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {
        language: {
            register: {
                level: Floor(int(counts.get("texts", 0)), int(counts.get("recordings", 0)))
                for level, counts in levels.items()
            }
            for register, levels in held.items()
        }
        for language, held in (raw.get("registers") or {}).items()
    }


def read_videos(path: Path = SHELF_SNAPSHOT) -> dict[str, int]:
    """Videos on each language's shelf, at any level, from the committed snapshot. A
    snapshot written before videos were counted has none, and says nothing either way."""
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {language: int(count) for language, count in (raw.get("videos") or {}).items()}


def _record_holds(record: Record | None, today: date) -> tuple[bool, bool, bool]:
    """Read-through, known-issues list, and no blocker, as the record says them."""
    if record is None:
        return False, False, False
    read = record.read_through is not None and len(set(record.read)) >= READ_THROUGH_TEXTS
    listed = record.issues_listed is not None
    fresh = (
        listed
        and record.blockers_read is not None
        and 0 <= (today - record.blockers_read).days <= BLOCKERS_FRESH
    )
    return read, listed, bool(fresh)


def facts(
    language: str,
    *,
    floors: list[Any] | None = None,
    rows: list[Any] | None = None,
    shelf: Mapping[str, Mapping[str, Floor]] | None = None,
    videos: Mapping[str, int] | None = None,
    record: Record | None = None,
    today: date | None = None,
) -> Facts:
    """Everything the standard asks of a language, read off the code and the committed
    files. Nothing here fetches or spends."""
    from . import evals
    from .chat.hebrew import TALKED
    from .level import ladder_for
    from .speech import SPOKEN

    code = _code(language)
    limits = floors if floors is not None else evals.floors(FLOORS)
    ledger = rows if rows is not None else evals.read(LEDGER)
    snapshot = shelf if shelf is not None else read_shelf()
    filmed = videos if videos is not None else read_videos()
    held = record if record is not None else RECORDED.get(code)
    read, listed, clear = _record_holds(held, today or date.today())
    spots = HARD_SPOTS.get(code, ())
    counts = snapshot.get(code)
    return Facts(
        language=code,
        reads=code in reading_codes(),
        lemmatiser=_lemmatiser_holds(code, limits, ledger),
        ladder=ladder_for(code) is not None or code in OWN_LADDERS,
        talk=code in TALKED,
        voice=code in SPOKEN,
        shelf=dict(counts) if counts is not None else None,
        covered={spot.name: _covered(spot, limits) for spot in spots},
        practices=_practices(code),
        read_through=read,
        known_issues=listed,
        builds_unattended=code in BUILDS_UNATTENDED,
        chat_evals=_chat_evals_hold(code, limits, ledger),
        # Video, not recordings: a text read aloud is the same text, and the standard's
        # second medium is a video or a podcast (design.md §12).
        second_medium=None if code not in filmed else filmed[code] > 0,
        growing=code in GROWING,
        no_blocker=clear,
        explains=code in QUOTES_ONLY
        and code not in TALKED
        and _quote_evals_hold(code, limits, ledger),
        unvoiced_said=code in UNVOICED and _string_exists(UNVOICED[code]),
        reader=held.reader if held is not None else "",
    )


def _string_exists(key: str) -> bool:
    """Whether the English strings carry this key."""
    strings = Path(__file__).resolve().parent / "strings" / "en.json"
    if not strings.is_file():
        return False
    return key in json.loads(strings.read_text(encoding="utf-8"))


def _shelf_short(counts: Mapping[str, Floor] | None, wanted: Mapping[str, Floor]) -> list[str]:
    if counts is None:
        return ["shelf not measured (no snapshot in evals/shelf.json)"]
    short: list[str] = []
    for level, floor in wanted.items():
        have = counts.get(level, Floor(0, 0))
        if have.texts < floor.texts:
            short.append(f"shelf at {level}: {have.texts} texts of {floor.texts}")
        if have.recordings < floor.recordings:
            short.append(f"shelf at {level}: {have.recordings} recordings of {floor.recordings}")
    return short


def shortfall(known: Facts, stage: Stage) -> list[str]:
    """What stands between a language and a stage, in words. Empty means earned."""
    if stage is Stage.experimental:
        return [] if known.reads else ["not a language targum reads"]
    missing: list[str] = []
    if not known.reads:
        missing.append("not a language targum reads")
    if known.lemmatiser is None:
        missing.append("no lemma floors named for it")
    elif not known.lemmatiser:
        missing.append("a lemma floor is breached")
    held = bar(known.language)
    if not known.ladder:
        missing.append("no ladder of levels")
    if held is not None and held.explains:
        if known.talk:
            missing.append("the chat talks it, which its bar rules out")
        elif not known.explains:
            missing.append("the chat does not yet keep to explaining it and quoting the text")
    elif not known.talk:
        missing.append("the chat does not talk it")
    if held is not None and held.recordings_or_said:
        recorded = sum(floor.recordings for floor in (known.shelf or {}).values())
        if not recorded and not known.unvoiced_said:
            missing.append("no licensed recording, and the page does not say so")
    elif not known.voice:
        missing.append("no voice reads it")
    missing.extend(_shelf_short(known.shelf, floors_for(known.language, Stage.alpha)))
    if not known.read_through:
        missing.append(f"no read-through of {READ_THROUGH_TEXTS} texts on record")
    elif held is not None and held.readers and known.reader not in held.readers:
        missing.append(f"the read-through is not by {' or '.join(held.readers)}")
    spots = HARD_SPOTS.get(known.language, ())
    if not spots:
        missing.append("no hard-spot list")
    for spot in spots:
        if not known.covered.get(spot.name):
            missing.append(f"hard spot not covered: {spot.name}")
    if not known.known_issues:
        missing.append("no known-issues list")
    if stage is Stage.alpha:
        return missing
    missing.extend(_shelf_short(known.shelf, floors_for(known.language, Stage.beta)))
    if known.second_medium is not True:
        missing.append("no second medium on the shelf")
    if not known.growing:
        missing.append("nothing grows the shelf by itself")
    if not known.builds_unattended:
        missing.append("the box cannot build a new text unattended")
    if not known.chat_evals:
        missing.append("no chat evals in the language")
    for spot in spots:
        if not known.practices.get(spot.name):
            missing.append(f"no practice for: {spot.name}")
    if not known.no_blocker:
        missing.append(
            f"the known-issues list has not been read clear of blockers in {BLOCKERS_FRESH} days"
        )
    return missing


def earned(known: Facts) -> Stage | None:
    """The highest stage every criterion of which holds, or None for a language targum
    does not read at all."""
    best: Stage | None = None
    for stage in ORDER:
        if shortfall(known, stage):
            break
        best = stage
    return best


def kept(language: str) -> Kept | None:
    return KEPT.get(_code(language))


def label_key(stage: Stage) -> str:
    """The string key for the word a reader sees."""
    return f"lang.status.{stage.value}"


#: A register as `targum stages` writes it.
_REGISTER_SAID = {"modern": "modern", "biblical": "Biblical"}


def registers_said(spot: HardSpot) -> str:
    """Where a spot is claimed, in words: "modern and Biblical", or "Biblical only, not
    modern: <the reason>" for a spot declared out of one (design.md §12, 2026-10-14)."""
    claimed = " and ".join(_REGISTER_SAID.get(one, one) for one in spot.registers)
    if not spot.declared_out:
        return claimed
    out = "; ".join(f"not {_REGISTER_SAID.get(one, one)}: {why}" for one, why in spot.declared_out)
    return f"{claimed} only, {out}"


def report(language: str, **over: Any) -> dict[str, Any]:
    """One language's row for `targum stages`: declared, kept, earned, shortfall, and each
    hard spot with whether it is covered, whether it has a practice and where it is
    claimed."""
    known = facts(language, **over)
    worn = wears(language)
    held = kept(language)
    got = earned(known)
    return {
        "language": known.language,
        # The registers off the modern ladder, counted and held to no floor (2026-10-25).
        "registers": {
            register: {level: [floor.texts, floor.recordings] for level, floor in levels.items()}
            for register, levels in read_registers().get(known.language, {}).items()
        },
        "declared": worn.value if worn else "",
        "kept": held is not None,
        "review": held.review.isoformat() if held else "",
        "earned": got.value if got else "",
        "shortfall": shortfall(known, worn) if worn else [],
        "spots": [
            {
                "name": spot.name,
                "covered": bool(known.covered.get(spot.name)),
                "practice": bool(known.practices.get(spot.name)),
                "registers": list(spot.registers),
                "declared_out": [list(pair) for pair in spot.declared_out],
                "said": registers_said(spot) if known.language in REGISTERED_LANGUAGES else "",
            }
            for spot in HARD_SPOTS.get(known.language, ())
        ],
    }
