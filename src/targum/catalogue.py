"""Texts worth reading that already have a published translation.

Every entry here is a pair: a source, and one or more translations somebody has
already made and put in the public domain. Building from one costs nothing at all —
no model is asked to translate anything, the two texts are matched to each other with
embeddings on this machine — and the reading is better for it, because a translator
who worked on a text for a year beats a model that saw it once.

Each entry has been fetched and checked. Wikisource is full of index pages that look
like texts and turn out to be four links: a Hebrew Tanakh book is usually a list of
its chapters, not the chapters. Nothing goes in here until both sides come back with
a plausible amount of prose in them, so add entries the same way — fetch both, look
at the word counts, and only then write them down.

**And count the script, which is the check that was missing.** A text must be at least
95% in the language it claims, measured over its letters. Global Voices taught this the
expensive way: its house style is to quote a source in the original and translate
underneath, so a Hebrew article about Acapulco came back 54% Spanish. Nothing about that
is visible in a word count. What it costs is real — the reader taps a Spanish word and is
handed a Hebrew lemma, and the difficulty measurement, counting Spanish against Hebrew
frequency, called a news brief harder than Gnessin.
"""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass, field, replace
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Any


class Tag(StrEnum):
    """What a text *is*, rather than where it is filed.

    There was a Beit Midrash shelf here once, and splitting the catalogue in two turned
    out to be the wrong shape: a reader looking for something to read wants one list, and
    a Tanakh is not hidden from them by being in a room they have to know to enter.

    What the split was really for survives, and is the reason this is data rather than a
    heading: some readers — ultra-Orthodox ones especially — would rather not be shown
    secular material at all. Tagging says which texts those readers came for, so a Beit
    Midrash mode can one day show only them.

    Since the arrival began asking in subjects (targum-internal#307) this is also the
    vocabulary those doors are answered from, so the list runs well past what is filed
    today. A tag with nothing behind it is not a mistake here: the door is drawn either
    way and the texts are tagged as they arrive, which is the order those two jobs
    actually happen in.
    """

    #: The twenty-four books.
    tanakh = "tanakh"
    #: Jewish and religious, but not Tanakh — liturgy, Mishnah, rabbinic commentary.
    #: It was a vocabulary with nothing in it for a long time, on purpose, so that
    #: `tanakh` could not quietly become a synonym for the whole idea. The Mishneh Torah,
    #: the Kuzari and the weekday siddur are what filled it.
    judaica = "judaica"
    #: Reported writing, written to be read the week it happened. The register a learner
    #: meets in a newspaper and nowhere else on this shelf.
    journalism = "journalism"
    #: Match reports. Their own tag rather than a corner of `journalism`, because they are
    #: the fastest, most colloquial Hebrew in the catalogue and a reader either wants them
    #: or does not.
    sport = "sport"

    # The subjects below arrived with the arrival's doors (targum-internal#307). They are
    # named the way a person says what they are interested in, not the way a librarian
    # files it: a reader says "archaeology", never "material culture, Levantine".
    #
    #: How things work — physics, biology, chemistry, the sky, the ground. The Khan
    #: talks are the whole of it today.
    science = "science"
    #: What happened, and writing about it. Not a text that is merely old: the Tanakh is
    #: not history to the reader who came for history.
    history = "history"
    #: Digs, finds and what they settle. Nothing carries it yet.
    archaeology = "archaeology"
    #: Machines, software, the internet.
    technology = "technology"
    #: Bodies, medicine, what to do about them.
    health = "health"
    #: Cooking and eating, which is the one subject every learner has a use for by the
    #: end of their first week.
    food = "food"
    #: Places, and going to them.
    travel = "travel"
    #: Songs, players, the making of them. A song's words are the first Hebrew many
    #: people learn on purpose.
    music = "music"
    #: Pictures, buildings, and looking at them.
    art = "art"
    #: Government, elections, argument. Its own tag rather than a corner of `journalism`,
    #: because a reader who wants the news does not always want this.
    politics = "politics"
    #: Work, money, what things cost.
    business = "business"
    #: Ideas, argued. The revival essayists are here once they are filed.
    philosophy = "philosophy"
    #: Hebrew itself — its words, where they came from, how it is said. The Ben-Yehuda
    #: articles about pronunciation are exactly this and nothing else.
    language = "language"
    #: Living in Israel day to day: money and paperwork, health, children and school, home
    #: and work — the four things an oleh meets in the first months (targum-internal#386).
    #: One subject rather than four, by decision (David, 2026-10-02, #393): simple to
    #: choose on the way in, at the price of a shelf that cannot be browsed by the four.
    israel = "israel"


#: The tags a Beit Midrash mode would keep. Named explicitly because `Tag` stopped being a
#: Jewish-only vocabulary the moment journalism arrived: "has any tag at all" used to mean
#: "came for this" and would now hand an Orthodox reader a football report.
JEWISH: frozenset[Tag] = frozenset({Tag.tanakh, Tag.judaica})


class Kind(StrEnum):
    """What sort of thing a text is, which is the first question a reader asks of a list.

    Not a genre taxonomy — six values a reader would actually filter by. Scripture is
    split from poetry on purpose: Psalms and Genesis are both in the Tanakh and are not
    the same reading, and a reader with twenty minutes wants to know which they are
    about to get.
    """

    prose = "prose"
    poetry = "poetry"
    novel = "novel"
    story = "story"
    essay = "essay"
    document = "document"
    #: Journalism. Nothing in the catalogue is one; a reader's own shelf is full of them.
    article = "article"
    #: A play. Its own value rather than a corner of `prose` because it is the only thing
    #: here that is written to be spoken: a named speaker, then a line, and almost nothing
    #: else. It is the closest the public domain gets to conversational Hebrew, and a
    #: reader looking for that will not find it filed under narrative.
    play = "play"
    #: A dialogue written to be learned from — two people, an everyday situation, and a
    #: recording of it. Shaped like a play on the page and nothing like one to a reader
    #: looking through a library: Peretz wrote drama, and these are a scene at a pharmacy
    #: written so somebody can learn to ask for something at a pharmacy. Filed together,
    #: the fifteen minutes a learner has goes to the wrong one.
    dialogue = "dialogue"
    #: A lecture or an explainer: somebody talking to a camera, and the text is what they
    #: said. Its own value because `prose` is the catalogue's word for the narrative books
    #: of the Tanakh and the shelf says so in as many words — a Khan Academy lesson on the
    #: heart filed there is labelled "Bible narrative", which is not a near miss. It is
    #: also the register a learner meets in a classroom and nowhere else on this shelf.
    talk = "talk"
    #: Prayer: the siddur, the haggadah, a piyyut in its place in a service. Its own value
    #: rather than `document` or `prose` because it is the only thing on this shelf a
    #: reader does not read *once*. It is the same words in the same order every day, which
    #: is why it is the best text here to learn from and why it wants a page of its own
    #: eventually — Hebrew first, the translation second, and a gloss that stops repeating
    #: itself by the tenth morning. `document` would have been the shrug, and `Kind` exists
    #: so a reader is told what they are holding (targum-internal#120, decided 2026-09-09).
    #:
    #: It was not a filing waiting to happen. The three weekday services were already on
    #: the shelf under `prose`, which `library.js` labels "Bible narrative — the Bible's
    #: story books" in as many words. So this is a correction, of the same shape as the
    #: one `talk` was added to make.
    liturgy = "liturgy"


class Register(StrEnum):
    """Which Hebrew this is, which decides whether a reader can read it at all.

    Someone fluent in the news is not fluent in Samuel, and the reverse is commoner
    still. The distinction matters more here than in most languages, so it is a field
    rather than something to be inferred from a tag downstream.

    **Five values, oldest to newest, because two of them were a lie about half the
    shelf.** `biblical` and `modern` were the whole vocabulary for as long as the
    catalogue held scripture and journalism. It stopped being true twice. The Mishneh
    Torah and the siddur are not the Hebrew of the Tanakh. And a hundred and fifty-three
    of the entries filed `modern` were written between 1853 and 1930 — Mapu, Mendele,
    Ahad Ha'am, Ben-Yehuda's own journalism, Brenner, Gnessin, Berdichevsky — in a
    literary Hebrew built deliberately out of the biblical and rabbinic layers, before
    the spoken language settled. The measurement agrees with the reader: Gnessin comes
    out at 26-31% hard words and Mapu at 25, against 11-19 for the news filed beside
    them. A reader who filters for the Hebrew they can read was being handed Gnessin.

    The order below is the order the library shows them in, and it is chronological
    rather than alphabetical: the field is a ramp a learner climbs, and sorting `Modern`
    above `Rabbinic` because M precedes R would throw that away.
    """

    #: The Tanakh.
    biblical = "biblical"
    #: Mishnah, Talmud, midrash, the codes, the liturgy. The Hebrew of the study house.
    rabbinic = "rabbinic"
    #: Andalusia and Provence: philosophy, and the Tibbonide Hebrew built to carry Arabic
    #: argument. Its own value rather than a corner of `rabbinic` because it is a
    #: translator's language — a calque syntax nobody ever spoke — and a reader who can
    #: follow a page of Mishnah is not thereby able to read the Kuzari.
    medieval = "medieval"
    #: 1850 to 1930, the Haskalah and the revival. Written Hebrew before there were
    #: native speakers of it, and the largest shelf in the catalogue.
    revival = "revival"
    #: Hebrew as it is written today.
    modern = "modern"
    #: Anything not in Hebrew, where the axis does not apply.
    none = ""


#: The Hebrew a text is labelled with wherever it shows: its Library card and row, the
#: text's own page, the reader the arrival opens and the connector's rows (David,
#: 2026-10-25; design.md §12, "An older Hebrew says which it is"). They stay on every
#: shelf, mixed in with the modern; the label is what keeps a learner who asked for the
#: Hebrew spoken today from opening Brenner without knowing it. Biblical is not here:
#: the Tanakh has its own map and its own face, and says what it is already.
ERAS: tuple[Register, ...] = (Register.rabbinic, Register.medieval, Register.revival)

#: A year in a byline: "אברהם מאפו, 1853", "משה בן מימון, 1180 · ספר המדע". The catalogue
#: has no date field; the year rides in the author line where anybody wrote one down.
_YEAR = re.compile(r"(?<!\d)(1[0-9]{3})(?!\d)")


def era_of(entry: Entry) -> Register | None:
    """The older Hebrew a text is in, where it is one of `ERAS`; None for modern Hebrew,
    the Tanakh and every other language."""
    if entry.language.split("-")[0].lower() != "he":
        return None
    return entry.register if entry.register in ERAS else None


def decade_of(entry: Entry) -> int:
    """The decade the byline dates the text to, 1890 for 1896; 0 where it gives no year."""
    found = _YEAR.search(entry.author or "")
    return int(found.group(1)) // 10 * 10 if found else 0


def era_said(entry: Entry, language: str = "en") -> str:
    """The label, in the reader's language: "Revival-era Hebrew, 1890s", or without the
    decade where the row has no date. Empty for a text that needs none."""
    from .strings import text

    era = era_of(entry)
    if era is None:
        return ""
    decade = decade_of(entry)
    if decade:
        return text(f"library.era.{era.value}-dated", language, decade=str(decade))
    return text(f"library.era.{era.value}", language)


@dataclass(frozen=True)
class Line:
    """One sentence of a text beside its translation.

    A handful of these ship with each entry so the public page has real reading on it.
    Fetching them at render time would put the network between a visitor and a page, and
    a page that sometimes fails to load is a page that does not get indexed.
    """

    source: str
    target: str
    #: The same line in any other language targum speaks, by code (targum-internal#188).
    #: The *only* place a sample is drawn is the public text page, and that page is the
    #: one a Russian searcher arrives at from a Russian search — so a sample that can
    #: only be English is a page that answers in English whatever the address said.
    #: Empty for every sample written before this, which `said_in` reads as the English.
    said: dict[str, str] = field(default_factory=dict)
    #: Where a line in `said` came from, by the same code: the `source` of the entry's
    #: published rendering it was copied out of (`"from": {"ru": "published:ru:Genesis"}`
    #: in the file). Empty for every sample written before it, and a line with no entry
    #: here is ours: `scripts/russian_samples.py`, the only thing that has ever written
    #: `said`, translated each one from the English beside it with a model. The page's
    #: credit says which (targum-internal#521), so it never names a published translation
    #: for words that are not that translation's.
    drawn: dict[str, str] = field(default_factory=dict)

    def said_in(self, language: str) -> str:
        """This line's translation in `language`, English where it has none.

        Never wrong, only foreign — the same fallback every other string on the shelf
        makes, and the one that lets a language be filled a row at a time.
        """
        return self.said.get(language.split("-")[0].lower()) or self.target


@cache
def _samples() -> dict[str, list[Line]]:
    """The opening lines, from the catalogue file: content, beside the entries it belongs to."""
    raw = _read().get("samples") or {}
    return {
        entry_id: [
            Line(
                source=line["source"],
                target=line["target"],
                said={
                    str(code): str(text) for code, text in (line.get("said") or {}).items() if text
                },
                drawn={
                    str(code): str(source)
                    for code, source in (line.get("from") or {}).items()
                    if source
                },
            )
            for line in lines
        ]
        for entry_id, lines in raw.items()
    }


def sample_for(entry_id: str) -> list[Line]:
    """The opening of one text, or nothing if none has been chosen yet."""
    return _samples().get(entry_id, [])


@dataclass(frozen=True)
class Rendering:
    """One published translation of a catalogue text.

    `publisher` and `licence` are not bookkeeping. A reader decides whether to trust a
    translation of scripture by who made it, so both are shown wherever the text is —
    and naming the licence is also how a CC-BY obligation gets discharged by the code
    rather than remembered by a person.

    `licence_url` is where that claim was read, and it is the half this carried until
    2026-09-22 (targum-internal#355). LICENSING.md's own standard asks for both, and says
    why: the URL is kept verbatim *precisely so the claim can be re-checked against the
    page rather than against somebody's summary of it*. Without it a rendering's licence
    is recorded and cannot be re-checked.

    The row's URL cannot stand in for it. A rendering's provenance is often nothing like
    its row's: the five Russian Torah rows are Sefaria's Hebrew, and the rendering beside
    them is Gerstein & Gordon 1875 off a scan at the Russian State Library.

    Optional and empty by default, so every catalogue written before it still reads — and
    `targum licences` names the ones still empty, so silence is not read as a checked
    licence.
    """

    name: str
    source: str
    note: str = ""
    publisher: str = ""
    licence: str = ""
    licence_url: str = ""
    #: The note in the other languages a page is read in, by code, as `Entry.blurbs`
    #: keeps a blurb (targum-internal#477, P2-10). English lives in `note`. Empty means
    #: none is written, and a page in that language says no note rather than an English
    #: one: the credit still names the work, its publisher and its licence.
    #:
    #: Out of the hash, not out of equality: a rendering is frozen and hashed (a credit
    #: drops a repeat with `dict.fromkeys`), and a dict cannot be. Two equal renderings
    #: still hash alike, since the hash is taken over the other fields.
    notes: dict[str, str] = field(default_factory=dict, hash=False)

    def note_in(self, code: str) -> str:
        """The note in `code`, English for an English page, and "" where none is written."""
        base = code.split("-")[0].lower()
        return self.note if base == "en" else self.notes.get(base, "")

    @property
    def language(self) -> str:
        """What it is written in, as its source names it — `sefaria:en:Genesis`, and
        `sefaria:arc:Genesis` for Targum Onkelos — by the rule `parallel_key` reads a
        language off a source with. English where the source names none: a Global Voices
        address is the English original, and so is everything else on the shelf."""
        parts = self.source.split(":")
        named = parts[1] if len(parts) > 2 else ""
        return named if named.isalpha() and named.islower() and len(named) <= 3 else "en"


#: The doors of the Beit Midrash, in the order they stand (targum-internal#340,
#: 2026-09-19). The library's third tab walks the texts `beit_midrash()` keeps as a tree,
#: the way Sefaria's contents does, and these are its top level. A collection — or a text
#: that is in none — says which door it stands behind in its `door` field; the catalogue
#: file is where that is written, and a file that says nothing draws no tab.
#:
#: Seven and not Sefaria's dozen, because this is what the shelf has: there is no Talmud
#: and no Midrash on it (the only free Hebrew Bavli is CC BY-SA and Aramaic), and a door
#: with nothing behind it is a dead end (design.md §12, "a row of chips is drawn from the
#: rows that exist"). A door is added here the day its first text is filed.
DOORS: tuple[str, ...] = (
    "tanakh",
    "portions",
    "targum",
    "mishnah",
    "halakhah",
    "thought",
    "liturgy",
)


#: The shelves a classical text stands on in the Library, in place of its kind (beta
#: review AS-04, 2026-11-03; design.md §12). `prose` was drawn as "Tanakh" everywhere,
#: so the Tanakh row held the sixty-three tractates and the Mishneh Torah while Psalms and
#: Isaiah, filed as poetry, stood apart from it. A shelf is named for the collection, and
#: every other text keeps its kind.
CLASSICAL_SHELVES: tuple[str, ...] = ("tanakh", "targum", "mishnah", "halakhah")


#: What each classical shelf is also called, for a search (`Entry.also_called`).
SHELF_NAMES: dict[str, tuple[str, ...]] = {
    "tanakh": ("Tanakh", "Bible", "תנ״ך", "Танах"),
    "targum": ("Targum", "Targumim", "תרגום", "Таргум"),
    "mishnah": ("Mishnah", "Mishna", "משנה", "Мишна"),
    "halakhah": (
        "Mishneh Torah",
        "Rambam",
        "Maimonides",
        "Yad HaHazakah",
        "משנה תורה",
        "רמב״ם",
        "רמבם",
        "Мишне Тора",
        "Рамбам",
        "Маймонид",
    ),
}


def shelf_of(kind: str, source: str, language: str, *, tanakh: bool = False) -> str:
    """Which shelf a text stands on: `tanakh`, `targum`, `mishnah`, `halakhah`, or its
    own kind for everything else.

    `tanakh` is the row's tag. A text with no row (a reader's own) has only its source to
    go on, which says scripture the way `is_biblical` reads it.
    """
    from .ingest.fetch.sefaria import is_mishnah
    from .models import is_biblical

    scheme, _, ref = (source or "").partition(":")
    head, sep, tail = ref.partition(":")
    if sep and len(head) <= 3 and head.isalpha():
        ref = tail
    ref = ref.strip()
    if scheme == "sefaria":
        if is_mishnah(ref):
            return "mishnah"
        if ref.startswith("Mishneh Torah"):
            return "halakhah"
        if kind in ("prose", "poetry") and is_biblical(source):
            tanakh = True
    if tanakh:
        return "targum" if (language or "").split("-")[0] == "arc" else "tanakh"
    return kind


def _door(raw: object) -> str:
    """A door read back from the file, dropping one this targum does not know — forgiving
    on the way out, as `interests_of` is, so a newer file does not break an older page."""
    said = str(raw or "").strip().lower()
    return said if said in DOORS else ""


@dataclass(frozen=True)
class Collection:
    """Several texts a reader meets as one thing.

    The library is one row per text, which was the right shape for forty texts and stops
    being it somewhere around a hundred: the Mishneh Torah is thirteen rows of `הלכות …`,
    Berdichevsky is thirty-nine stories, and the Mishnah would be sixty-three tractates.
    A reader asking what to read cannot see past any of them. So a collection collapses to
    one row carrying what the whole of it is, and opens where it stands.

    It is deliberately one concept for two things a reader does not distinguish: a work
    with parts (the Torah, the Mishneh Torah, the Kuzari) and everything one author wrote
    (Brenner, Berdichevsky). Both answer the same question — *these forty rows are one
    thing* — and a second concept would be a second thing to file every new text under.

    Membership lives here rather than on the entry, in one ordered list, because the order
    is half the point: `ordered` says whether it is a real one.
    """

    id: str
    #: The Hebrew name, which is what the row shows.
    title: str
    #: Under it, in ink, the way every other row carries its English.
    english: str
    blurb: str = ""
    #: Entry ids. The order is the reading order where there is one.
    members: tuple[str, ...] = ()
    #: Whether that order means something. True for a work read front to back — the five
    #: books, the sixty-three tractates — and the list inside keeps it whatever column the
    #: page is sorted on, the way the scenes already do. False for an author's shelf,
    #: where the order is only the order somebody typed them in and the reader's sort is
    #: the better one.
    ordered: bool = False
    #: Which door of the Beit Midrash it stands behind: one of `DOORS`, or "" for a
    #: collection that is not in it (an author's shelf, the scenes).
    door: str = ""
    #: The name and the blurb in the other languages the interface is read in
    #: (targum-internal#289), by language code, exactly as an `Entry` keeps them. English
    #: lives in `english` and `blurb` rather than in here, for the reason the entry's own
    #: comment gives: a fallback that sits in the same map as the things falling back to
    #: it is a fallback you can delete by accident.
    #:
    #: A Russian reader met an all-English library. The rows learned their own language in
    #: targum#280 and the collections they fold into did not, so a shelf could read
    #: "Тора" over rows whose group was still called "Torah".
    named: dict[str, str] = field(default_factory=dict)
    blurbs: dict[str, str] = field(default_factory=dict)
    #: Whether this is one of targum's own playlists (targum-internal#368; design.md §12,
    #: "A playlist is swiped, and one press takes the set", 2026-09-23): short texts
    #: built once on the shared shelf, which a reader opens as a playlist of their own
    #: and swipes through for nothing. `"swipe": true` in the file.
    swipe: bool = False
    #: The YouTube channel its texts come from, where the file names one
    #: (`"channel": "https://www.youtube.com/@…"`): a Library row of it then offers
    #: Subscribe, which is a subscription to that channel confirmed on targum's own page
    #: (design.md §12, "A channel or a podcast is subscribed to", 2026-10-09). Empty for
    #: everything else, which is most collections.
    channel: str = ""
    #: Whether its channel grows the shelf by itself: a new upload that passes is built on
    #: the box, inside the month's credits, and joins this collection (`grow`; design.md
    #: §12, "The shelf grows by itself", 2026-11-17). `"grows": true` in the file,
    #: and only with a `channel`.
    grows: bool = False

    def name_in(self, code: str) -> str:
        """The collection's name for somebody reading the interface in `code`, and the
        English where that language has none — never wrong, only foreign."""
        return self.named.get(code.split("-")[0].lower(), "") or self.english

    def blurb_in(self, code: str) -> str:
        """And the blurb, the same way and for the same reason."""
        return self.blurbs.get(code.split("-")[0].lower(), "") or self.blurb

    def state(self) -> dict[str, object]:
        return {
            "id": self.id,
            "title": self.title,
            "english": self.english,
            "blurb": self.blurb,
            "named": dict(self.named),
            "blurbs": dict(self.blurbs),
            "members": list(self.members),
            "ordered": self.ordered,
            "door": self.door,
            "swipe": self.swipe,
            "channel": self.channel,
            "grows": self.grows,
        }


#: The words a minute a learner reads at, which every "how long it takes" in the library
#: is counted at. Named on 2026-10-06 so the text card counts a shelf text, which carries
#: its words and not its minutes, at the same rate the library counts its own.
READING_WORDS_PER_MINUTE = 130


@dataclass(frozen=True)
class Entry:
    id: str
    title: str
    author: str
    language: str
    source: str
    blurb: str
    words: int
    #: The title in English, under the Hebrew one wherever a title is shown. Every title
    #: and byline in the catalogue is Hebrew script, which for a reader who cannot yet
    #: read it is a list of things they cannot tell apart. Drafted once by
    #: `scripts/english_titles.py` and reviewed by hand; empty means nothing is shown,
    #: never a fallback to the blurb, which in a title's place reads as a title.
    english: str = ""
    #: The same title in the other languages the interface is read in
    #: (targum-internal#289), by language code. English lives in `english` rather than
    #: in here: it is the one every other language falls back to, and a fallback that
    #: sits in the same map as the things falling back to it is a fallback you can
    #: delete by accident.
    #:
    #: A Russian reader met an all-English library — the front door sells in Russian and
    #: the shelf behind it did not. Empty means "not drafted yet" and the English shows,
    #: which is what every row did before and is never wrong, only foreign.
    named: dict[str, str] = field(default_factory=dict)
    #: And the blurb, the same way and for the same reason.
    blurbs: dict[str, str] = field(default_factory=dict)
    tags: frozenset[Tag] = frozenset()
    translations: list[Rendering] = field(default_factory=list)

    #: What it is and which Hebrew it is in. Both are what the library filters on.
    kind: Kind = Kind.prose
    register: Register = Register.none

    #: How hard the words are, measured rather than judged: the share of running words
    #: (names and numerals left out) whose dictionary form is band 4 or rarer on the
    #: reader's own six-band scale — "hard and up", where a learner starts looking things
    #: up — counted off the same annotation the reader marks words with, and against
    #: modern frequency whatever the register. 0 where nothing has been measured yet.
    #: `scripts/measure_difficulty.py` prints these; they are written down here so a
    #: library page costs no lemmatiser to draw.
    difficulty: int = 0

    #: Mean words per sentence, the other half of a level (targum-internal#382). The
    #: share above cannot tell an easy text from a simplified one — the weekly measured
    #: its two editions the wrong way round on it — and sentence length can. Measured off
    #: the segmentation a build makes, by `annotate.difficulty.sentence_length`, printed
    #: by the same script and written down here the same way. 0 where nothing has been
    #: measured yet, and `targum levels` says how many that is rather than guessing.
    sentence: float = 0.0

    @property
    def minutes(self) -> int:
        """How long this takes to read, at the 130 words a minute a learner manages."""
        return max(1, round(self.words / READING_WORDS_PER_MINUTE))

    #: The model this text's English was bought with, where nobody had published one.
    #:
    #: An entry is one of two things. Most carry a `Rendering`: somebody translated the
    #: text and a build asks no model for anything. The rest were translated once, by us,
    #: and paid for once — the cache is keyed on the model among other things, so a build
    #: that does not name the same model would translate the whole book again at the
    #: reader's expense. Naming it here is what makes the second kind free too, and it is
    #: read from the catalogue rather than from the request: a model that arrived in a
    #: payload would be a way to spend somebody else's money.
    model: str = ""

    #: The source text's own licence and the credit it asks for, on an entry that has
    #: no `Rendering` to carry them — a text promoted from a reader's shelf
    #: (`promote.py`), whose English targum bought — and, since 2026-09-08, on every
    #: curated row too, filled from what the source itself says by
    #: `scripts/backfill_licences.py` (targum-internal#115). Empty means nobody has
    #: checked, and `licensing.verdict` reads empty as unknown, never as free.
    licence: str = ""
    credit: str = ""
    #: Where the licence was read, so the claim can be re-checked against the page rather
    #: than against somebody's summary of it. Empty rather than guessed.
    licence_url: str = ""
    #: Which statement the licence is, where it is not the text's own page: `publisher`
    #: for the licence an outlet states for its whole site, `youtube` for a video's own
    #: licence field (design.md §12, 2026-11-02). Empty for every other row.
    licence_from: str = ""

    #: The day this row joined the catalogue, as `YYYY-MM-DD`.
    #:
    #: "I want to see what was recently added right away" (2026-09-17), and the catalogue
    #: carried no date at all: not when a row arrived, not when it changed, nothing. A
    #: shelf that grows every week and cannot say what is new is a shelf where the new
    #: thing is found by whoever already knew it was coming.
    #:
    #: A day and not a timestamp. What the reader is asking is "what is new since I last
    #: looked", which is a question about days; an hour would be precision nobody can use
    #: and one more thing to keep true. Rows added before this field existed were dated
    #: from the catalogue file's own history — see `scripts/backfill_added.py` — and a row
    #: that was never dated sorts last under Newest rather than first, because "we do not
    #: know" must never read as "just arrived".
    added: str = ""

    #: Which door of the Beit Midrash a text stands behind when it is in no collection:
    #: one of `DOORS`, or "". A member of a collection stands behind its collection's.
    door: str = ""

    @property
    def sample(self) -> list[Line]:
        """The opening, both languages, for the public page.

        Looked up by id rather than stored on the entry, so the excerpt and the entry
        cannot drift apart. Empty is allowed: the page drops the section rather than
        showing a heading over nothing.
        """
        return sample_for(self.id)

    @property
    def shelf(self) -> str:
        """The Library shelf this text stands on: see `shelf_of`."""
        return shelf_of(self.kind.value, self.source, self.language, tanakh=Tag.tanakh in self.tags)

    @property
    def also_called(self) -> str:
        """The other names a search may know this text by, by its shelf (beta review
        AS-20, 2026-11-03): "Rambam" and "Maimonides" found none of the thirteen sections
        of the Mishneh Torah, whose rows say only משה בן מימון and the section's name."""
        names = SHELF_NAMES.get(self.shelf, ())
        if self.shelf == "targum" and "onkelos" in self.id:
            names = (*names, "Onkelos", "אונקלוס")
        return " ".join(names)

    @property
    def languages(self) -> list[str]:
        """Every language this text is written in (2026-09-14).

        Its own, and Aramaic for a book of the Bible with Aramaic chapters in it, which is
        Daniel and Ezra. Not the language of a rendering read beside it: a Torah book
        carrying Onkelos as a column was filed under Aramaic for a morning, and the
        Aramaic shelf became the Hebrew Torah. Onkelos and the other targums are texts of
        their own on that shelf now, written in Aramaic.

        And Aramaic for a lesson in reading it: a row in a collection behind the targum
        door (`onkelos-starter`, "A first week of Onkelos") is a Torah passage with Onkelos
        under it, filed as Hebrew because the Hebrew is what it is cut from, and it was on
        the Hebrew shelf and missing from the Aramaic one, which is the shelf a reader who
        set out to learn Aramaic looks on (David, 2026-11-24). A Torah book outside such a
        collection still is not.
        """
        from .ingest.fetch.sefaria import BIBLICAL_ARAMAIC

        found = [self.language]
        scheme, _, book = self.source.partition(":")
        if scheme == "sefaria" and book in BIBLICAL_ARAMAIC:
            found.append("arc")
        if any(self.id in group.members for group in COLLECTIONS if group.door == "targum"):
            found.append("arc")
        # And Hebrew for the Gemara (targum-internal#777, step 5): a text sits on the shelf
        # of every language it teaches, and the Gemara's Hebrew is its Mishnah and its
        # baraitot. Its words are still filed by the row they are met in.
        if self.mix:
            found.extend(self.mix)
        return list(dict.fromkeys(code for code in found if code))

    @property
    def mix(self) -> dict[str, str]:
        """The other languages this text teaches, by code, with what of it is in each:
        the label a shelf in that language draws over it (`library.mix.<what>`).

        Only the Gemara so far. Everything else in two languages is labelled by its two
        names alone ("Hebrew text, with Aramaic") and needs nothing here.
        """
        if any(self.id in group.members for group in COLLECTIONS if group.id in GEMARA_SETS):
            return {"he": "gemara"}
        return {}

    def name_in(self, code: str) -> str:
        """The text's name for somebody reading the interface in `code`, and the English
        where that language has none — which is never wrong, only foreign.

        The same rule `library.js` reads these by, so the page a stranger is shown and the
        shelf a reader is shown do not disagree about what a book is called. The Hebrew
        title is not this: that is `title`, and it stays Hebrew in every language.
        """
        return self.named.get(code.split("-")[0].lower(), "") or self.english

    def blurb_in(self, code: str) -> str:
        """And the blurb, the same way and for the same reason."""
        return self.blurbs.get(code.split("-")[0].lower(), "") or self.blurb

    def state(self) -> dict[str, object]:
        from .spoken import is_spoken as _is_spoken
        from .spoken import is_video as _is_video

        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "language": self.language,
            "languages": self.languages,
            # What it teaches beyond its own language, said on that shelf (#777).
            "mix": self.mix,
            "source": self.source,
            "blurb": self.blurb,
            "english": self.english,
            "named": dict(self.named),
            "blurbs": dict(self.blurbs),
            "words": self.words,
            "minutes": self.minutes,
            "kind": self.kind.value,
            # The shelf it stands on, which is its kind except for a classical text
            # (`shelf_of`): what the Library groups and names it by.
            "shelf": self.shelf,
            "register": self.register.value,
            # The older Hebrew it is in and the decade it was written, for the label every
            # surface draws (`ERAS`, David, 2026-10-25). "" and 0 where none is due.
            "era": era.value if (era := era_of(self)) is not None else "",
            "decade": decade_of(self) if era is not None else 0,
            "difficulty": self.difficulty,
            # Whether it can be listened to. Asked of the disk rather than stored here,
            # so an entry never claims a recording this machine has not got — see
            # `spoken.py`. Imported inside the method for the same reason `everything`
            # does it: this module reads the catalogue file and nothing else.
            "spoken": _is_spoken(self.source),
            # And whether it can be watched: the same question of the same disk. A
            # video is not a second kind of audio on the shelf — a lecture with its
            # slides and a podcast were one row saying "audio", and the reader who
            # imported the lecture could not find it again by looking.
            "video": _is_video(self.source),
            "tags": sorted(tag.value for tag in self.tags),
            # When it arrived, so the shelf can say what is new (targum-internal#315).
            "added": self.added,
            # The door of the Beit Midrash a text in no collection stands behind
            # (targum-internal#340). A member of a collection stands behind its door.
            "door": self.door,
            # Not the model: the page has no use for it and it is not the browser's to
            # ask for. The server reads it back from here when a build starts.
            "translations": [
                {
                    "name": t.name,
                    "source": t.source,
                    "note": t.note,
                    "publisher": t.publisher,
                    "licence": t.licence,
                }
                for t in self.translations
            ],
        }


#: What a drawn cover has to obey, which is most of §10 of the brand guidelines said in
#: the second person. An image model asked for "a Hebrew book cover" will return a scroll,
#: a menorah and a flag every time, and all three are named in the guidelines as things
#: this brand never does — texts, not countries; a letterform may be pure form, never an
#: identity signal. The palette is named in hex because "warm" is not a colour.
COVER_RULES = (
    "Flat matte illustration, no gradients, no metallic sheen, no drop shadows. "
    "Warm off-white paper (#fbf9f5), near-black ink (#1c1a17), and one muted brown-gold "
    "(#7a5c38) used sparingly. No lettering, no numerals, no calligraphy, no logos, no "
    "watermark. No religious or ritual objects of any tradition, no scrolls, no candelabra, "
    "no flags, no maps of any country, no mascots or characters. No faces. "
    "Portrait (2:3), printed endpaper rather than photograph, calm and unhurried."
)


def cover_prompt(entry: Entry) -> str:
    """What to ask an image model for, for one text.

    The subject comes from the text itself — its title, who wrote it, and the sentence
    the catalogue already uses to describe it — and the rest is the brand telling the
    model what not to do. Kept here rather than in the script that runs it so a cover
    and the entry it belongs to cannot drift apart.
    """
    kind = {
        Kind.prose: "a narrative",
        Kind.poetry: "a book of poetry",
        Kind.novel: "a novel",
        Kind.story: "a short story",
        Kind.essay: "an essay",
        Kind.document: "a founding document",
        Kind.article: "an article",
        Kind.play: "a play",
        # Every value of `Kind`, or the library page's Draw button dies on the first text
        # of the kind that was left out — which is what happened to the scenes.
        Kind.dialogue: "a short scene of everyday conversation",
        Kind.talk: "a recorded lesson, explained aloud",
        # Said this way round on purpose: the brand rules below already refuse ritual
        # objects of any tradition, and the honest subject of a prayer book is not an
        # object but the hour it is opened at. "Each day" rather than "each morning",
        # because the first three rows filed here are Shacharit, Minchah and Maariv and
        # two of them are not the morning.
        Kind.liturgy: "a book of daily prayer, read at the same hour each day",
    }[entry.kind]
    return (
        f"A cover image for {kind}: {entry.title} — {entry.author}. {entry.blurb} "
        f"Read the sentence above for its subject and mood, and draw that: "
        f"one still image, a landscape, an interior, or an abstract arrangement of shapes. "
        f"{COVER_RULES}"
    )


def cover_prompt_for(title: str, opening: str = "") -> str:
    """What to ask an image model for, for a text that is not in the catalogue.

    Somebody's own upload has no entry behind it — no kind, no author, no sentence
    describing it — so the subject is what there is: the title, and the first line or two
    of the text itself. The rules are the same rules, because a cover drawn for an upload
    sits on the same shelf as a cover drawn for the catalogue.
    """
    said = " ".join(str(opening).split())[:240]
    return (
        f"A cover image for a text titled: {title}. "
        + (f"It opens: {said} " if said else "")
        + COVER_RULES
    )


#: A chapter numeral, in any of the forms a Hebrew book writes one: א׳, כ״ב, פרק ג,
#: chapter 4, IV, 12. A title that is only this names nothing — `תהילים א׳` is "Psalms 1",
#: and it is the book's name with a number after it.
_NUMBERED = re.compile(
    r"^(?:(?:פרק|chapter|section|part)\s+)?"
    # A Hebrew numeral puts its mark before the last letter once it passes ten: א׳ is 1
    # and ל״ב is 32, so the mark is not a suffix and cannot be matched as one.
    r"(?:[IVXLC]{1,7}|\d{1,3}|[\u05D0-\u05EA]{1,3}(?:[\u05F3\u05F4\"'][\u05D0-\u05EA]{0,2})?)"
    r"[.:]?$",
    re.I,
)


def names_something(title: str, book: str) -> bool:
    """Whether a chapter title is a subject or only a number.

    This is what decides whether a chapter is worth drawing. Most of the library's
    chapters are numerals — a hundred and fifty psalms, fifty chapters of Genesis — and
    asking an image model for "Psalms, chapter 1" gets an invention, confidently drawn.
    Herzl writes `השאלה היהודית` at the top of his, and that is a picture.
    """
    line = " ".join(title.split())
    if book and line.startswith(book):
        line = line[len(book) :].strip()
    return bool(line) and not _NUMBERED.match(line)


def chapter_prompt(entry: Entry, title: str) -> str:
    """What to ask for, for one chapter of a text that already has a cover.

    Consistency is not a thing to describe twice: the rules below are the same rules the
    cover was drawn to, and the drawing script hands the finished cover back as a
    reference image. What changes is the subject, which is the chapter's own title.
    """
    return (
        f"One image in a set, for a chapter of {entry.title} by {entry.author}. "
        f"The set already has a cover; this must sit beside it as obviously the same hand "
        f"and the same series — same palette, same flatness, same weight of mark. "
        f'The chapter is called "{title}". Draw its subject, not the book\'s. '
        f"{COVER_RULES}"
    )


#: What the prose canon's English was translated with, once, in August 2026. Named in one
#: place because the cache is keyed on it: a build that says anything else buys the book
#: again. The catalogue file may say otherwise; this is the default.
BOUGHT_WITH = "claude-opus-5"


# -- the catalogue is data, and the data is private ----------------------------------
#
# The entries — what is in the library, where each text comes from, which published
# translation it pairs with, how hard it measured — are not in this repository. They are
# the product, and the code here is the reader of them. `catalogue.json` is read from the
# first of: TARGUM_CATALOGUE, ~/.targum/catalogue.json, /etc/targum/catalogue.json. With
# none of those the library is empty and says so; nothing else changes.


def catalogue_path() -> Path | None:
    """Where the catalogue is. A path named in the environment is the path, found or
    not — falling back from a wrong one to the machine's own would hand a test suite
    the real catalogue and a deployment somebody else's."""
    named = os.environ.get("TARGUM_CATALOGUE", "").strip()
    if named:
        return Path(named) if Path(named).is_file() else None
    for path in (Path.home() / ".targum" / "catalogue.json", Path("/etc/targum/catalogue.json")):
        if path.is_file():
            return path
    return None


def lemmas_path() -> Path | None:
    """Where the catalogue's lemma index is (targum-internal#293).

    Beside the catalogue, and found the same way, because it is the same kind of thing:
    a fact about the library's contents, which are not public and do not live in the
    repo. `TARGUM_CATALOGUE_LEMMAS` overrides it the way `TARGUM_CATALOGUE` does; failing
    that it is `lemmas.json` in whichever directory the catalogue itself was found in, so
    moving one moves the other.
    """
    named = os.environ.get("TARGUM_CATALOGUE_LEMMAS", "").strip()
    if named:
        return Path(named) if Path(named).is_file() else None
    beside = catalogue_path()
    if beside is None:
        return None
    path = beside.parent / "lemmas.json"
    return path if path.is_file() else None


def _said_in(raw: object) -> dict[str, str]:
    """A language-code map off the catalogue file, with anything unusable dropped.

    The catalogue is edited by hand and by scripts, so a half-written entry is a thing
    that happens; a row that is not a string keyed by a language code is not a title in
    a language and is left out rather than shown as one.
    """
    if not isinstance(raw, dict):
        return {}
    return {
        str(code): str(said)
        for code, said in raw.items()
        if str(code).isalpha() and str(said).strip()
    }


def _entry(raw: dict[str, Any]) -> Entry:
    return Entry(
        id=str(raw["id"]),
        title=str(raw["title"]),
        author=str(raw.get("author", "")),
        language=str(raw["language"]),
        source=str(raw["source"]),
        blurb=str(raw.get("blurb", "")),
        english=str(raw.get("english", "")),
        named=_said_in(raw.get("named")),
        blurbs=_said_in(raw.get("blurbs")),
        words=int(raw.get("words", 0)),
        tags=frozenset(Tag(tag) for tag in raw.get("tags", [])),
        translations=[
            Rendering(
                name=str(t["name"]),
                source=str(t["source"]),
                note=str(t.get("note", "")),
                notes=_said_in(t.get("notes")),
                publisher=str(t.get("publisher", "")),
                licence=str(t.get("licence", "")),
                licence_url=str(t.get("licence_url", "")),
            )
            for t in raw.get("translations", [])
        ],
        kind=Kind(raw.get("kind", Kind.prose.value)),
        register=Register(raw.get("register", Register.none.value)),
        difficulty=int(raw.get("difficulty", 0)),
        sentence=float(raw.get("sentence", 0)),
        model=str(raw.get("model", "")),
        licence=str(raw.get("licence", "")),
        credit=str(raw.get("credit", "")),
        licence_url=str(raw.get("licence_url", "")),
        licence_from=str(raw.get("licence_from", "")),
        # A row written before the field existed has no date, and the shelf reads that as
        # "not known" rather than as "new" — see `Entry.added`.
        added=str(raw.get("added", "")),
        door=_door(raw.get("door")),
    )


def _collection(raw: dict[str, Any]) -> Collection:
    return Collection(
        id=str(raw["id"]),
        title=str(raw["title"]),
        english=str(raw.get("english", "")),
        blurb=str(raw.get("blurb", "")),
        members=tuple(str(member) for member in raw.get("members", [])),
        ordered=bool(raw.get("ordered", False)),
        door=_door(raw.get("door")),
        named=_said_in(raw.get("named")),
        blurbs=_said_in(raw.get("blurbs")),
        swipe=bool(raw.get("swipe", False)),
        channel=str(raw.get("channel") or ""),
        grows=bool(raw.get("grows", False)),
    )


@cache
def _read() -> dict[str, Any]:
    path = catalogue_path()
    if path is None:
        sys.stderr.write(
            "targum: no catalogue file — the library is empty. "
            "Put one at ~/.targum/catalogue.json or name it in TARGUM_CATALOGUE.\n"
        )
        return {}
    loaded = json.loads(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, dict) else {}


def load() -> list[Entry]:
    """Every entry in the catalogue file, in its order."""
    return [_entry(raw) for raw in _read().get("entries", [])]


def load_collections() -> list[Collection]:
    """Every collection in the catalogue file, in its order.

    A collection naming an entry that is not there is not an error: the catalogue is data
    and a member can be removed without the collection having to know. What it must never
    do is claim the entry is on the shelf — `members_of` answers from the shelf itself.
    """
    return [_collection(raw) for raw in _read().get("collections", [])]


BOUGHT_WITH = str(_read().get("bought_with") or BOUGHT_WITH)

CATALOGUE: list[Entry] = load()

#: The Talmud's sets: a Gemara is Aramaic with Hebrew in it, its Mishnah and its
#: baraitot, so each stands on the Hebrew shelf too, labelled (targum-internal#777).
GEMARA_SETS = frozenset({"daf-berakhot", "talmud-stories", "talmud-baraita"})

COLLECTIONS: list[Collection] = load_collections()


def reload() -> None:
    """Read the file again, in place — for a shelf that grew while the server ran.

    In place, because `CATALOGUE` is the list every page and every test holds a
    reference to; rebinding the name would leave them reading the old one. A page
    rendered at start-up with the catalogue baked in (`learn_page`) still shows the old
    shelf until a restart; `everything()` and the chat read this list and see the new.
    """
    # The file is read through a cache, because every page asks for it; a reload is
    # the one moment the memo is wrong.
    _read.cache_clear()
    _samples.cache_clear()
    CATALOGUE[:] = load()
    COLLECTIONS[:] = load_collections()


def beit_midrash() -> list[Entry]:
    """What a reader who wants only Jewish texts would be left with.

    The catalogue is one list and stays one list; this is the predicate a Beit Midrash
    mode would filter by, defined now so the tagging can be shown to be sufficient for
    it. Nothing in the product calls this yet.
    """
    return [entry for entry in CATALOGUE if entry.tags & JEWISH]


def crowded_titles(entries: list[Entry] | None = None) -> frozenset[tuple[str, str]]:
    """The (folder name, language) pairs that more than one text's title comes to.

    A catalogue row is built into `<slug(title)>-<language>` in the shared home, so two
    rows of different texts under one title — the five passages of Taanit 23a, each
    titled "תענית כג.", or two Russian scenes both called «Где здесь аптека?» — were
    built into one folder, each build writing over the last. A reader then opened one
    passage's Aramaic beside another's English (2026-12-02). Rows of one source sharing
    a folder are one text, which is how the shelf finds a copy, so they are not counted.
    """
    from .ids import slug

    sources: dict[tuple[str, str], set[str]] = {}
    for entry in everything() if entries is None else entries:
        if entry.title:
            sources.setdefault((slug(entry.title), entry.language), set()).add(_key(entry.source))
    return frozenset(name for name, held in sources.items() if len(held) > 1)


def own_folder(entry: Entry, crowded: frozenset[tuple[str, str]] | None = None) -> str | None:
    """The folder a row is built into when its title alone would share one with another
    text's, or `None` where the title names it alone, as every row's has until now — so
    no copy already on the shelf moves."""
    from .ids import slug

    name = slug(entry.title or "")
    if (name, entry.language) not in (crowded_titles() if crowded is None else crowded):
        return None
    return f"{name}-{entry.id}-{entry.language}"


def everything() -> list[Entry]:
    """The curated catalogue, plus whatever the box has published this week.

    `CATALOGUE` stays exactly what it is — a list, built once at import, that tests
    replace wholesale — because making it mutable would make every reader of it racy
    for the sake of one caller. The weekly is generated content with its own clock and
    its own file, so it is joined on at the point of asking rather than merged in.

    Imported here rather than at the top so `catalogue` keeps importing nothing from
    the rest of the package: the weekly reads `Entry` from this module.
    """
    from . import grow
    from .shelf_file import JOINED
    from .weekly import entries as weekly_entries

    # And what joined the shelf on the box by itself — a find, an accepted proposal —
    # which lives beside its copy, never in the catalogue file the box may not write
    # (targum-internal#738), and the videos the box grew by itself (`grow.entries`). A row
    # the catalogue itself now carries is the catalogue's.
    curated = {entry.id for entry in CATALOGUE}
    joined = [entry for entry in JOINED.entries() if entry.id not in curated]
    grown = [entry for entry in grow.entries() if entry.id not in curated]
    return [*CATALOGUE, *weekly_entries.entries(), *joined, *grown]


def collections() -> list[Collection]:
    """The collections, with only the members that are actually on the shelf.

    Asked of the shelf rather than trusted, and empty ones are dropped: a collection whose
    texts are all gone is a row that opens onto nothing.
    """
    from . import grow

    shelf = everything()
    have = {entry.id for entry in shelf}
    grown = grow.members()
    kept: list[Collection] = []
    for collection in COLLECTIONS:
        listed = (*collection.members, *grown.get(collection.id, ()))
        members = _scenes_in_order(collection, shelf) or tuple(
            member for member in dict.fromkeys(listed) if member in have
        )
        if len(members) > 1:
            kept.append(replace(collection, members=members))
    return kept


def _scenes_in_order(collection: Collection, shelf: list[Entry]) -> tuple[str, ...]:
    """A collection of one series' scenes holds every scene of that series on the shelf,
    in the order of their numbers (David, 2026-10-28: Hebrew's Scenes run 1 to 240 as one,
    "also we'll add more soon"). Its order is built from the numbers, so a scene 241 joins
    it by being on the shelf, with no new collection and no edit to the list. Empty for a
    collection that is anything else."""
    listed = [member for member in collection.members if scene_number(member)]
    if not listed or len(listed) != len(collection.members):
        return ()
    series = {scene_series(member) for member in listed}
    if len(series) != 1:
        return ()
    (only,) = series
    language = next((entry.language for entry in shelf if entry.id in set(listed)), "")
    if not language:
        return ()
    found = [
        entry.id
        for entry in shelf
        if scene_number(entry.id) and scene_series(entry.id) == only and entry.language == language
    ]
    return tuple(sorted(found, key=lambda each: (scene_number(each), each)))


def swipe_sets() -> list[Collection]:
    """targum's own playlists, as the file lists them (targum-internal#368).

    Not `collections()`, which folds rows for the library and drops a collection of one:
    a playlist of one is still a playlist, and which members are built is a question for
    the box that serves them (`Library.targum_sets`), not for the file.
    """
    return [collection for collection in COLLECTIONS if collection.swipe]


def collection_of(entry_id: str) -> Collection | None:
    """Which collection a text belongs to, or None. A text is in at most one."""
    for collection in collections():
        if entry_id in collection.members:
            return collection
    return None


def by_id(entry_id: str) -> Entry | None:
    for entry in everything():
        if entry.id == entry_id:
            return entry
    return None


def _key(source: str) -> str:
    """A source flattened enough that two spellings of one text match.

    Wikisource titles arrive with underscores or spaces and in either case, and a
    Gutenberg id can be typed with or without the prefix.
    """
    return source.strip().lower().replace("_", " ").rstrip("/")


#: The numbered scenes: a hundred short dialogues whose ids are `scene-NN-slug`, and the
#: number is the order somebody with no Hebrew reads them in. A scene in another language
#: says so after `scene-` (`scene-ru-01-slug`, 2026-10-13), and its number orders its own
#: language's scenes only. Parsed from the id rather
#: than stored beside it — the id is the one key every page already has, and a second
#: copy of the number would be a second thing to drift. `render/assets/scenes.js` is the
#: same rule in the browser.
#:
#: **The code after `scene-` names a series, not only a language.** The Hebrew B1
#: conversations are `scene-he-01…` (2026-10-27), Hebrew like the A1 path's `scene-01…`
#: and numbered from 1 again, so a number means nothing without its series: ordered by
#: number alone, B1's scene 1 sat beside A1's and became a new reader's Start here. The
#: series is `""` for the unprefixed A1 path and the code otherwise; order and "next"
#: never cross one.
SCENE = re.compile(r"^scene-(?:([a-z]{2,3})-)?(\d+)-")


def scene_number(entry_id: str) -> int:
    """Which scene an entry is within its series, or 0 for anything that is not one."""
    found = SCENE.match(entry_id or "")
    return int(found.group(2)) if found else 0


def scene_series(entry_id: str) -> str:
    """The series a scene belongs to: `""` for the A1 path, its code otherwise."""
    found = SCENE.match(entry_id or "")
    return (found.group(1) or "") if found else ""


def same_source(first: str, second: str) -> bool:
    """Whether two sources are the same one. A web address is compared exactly, as it is
    written (a path's case is the server's to decide, so `/Talk` and `/talk` may be two
    pages); anything else as `matching` compares it, where case and underscores are
    spelling (a Wikisource title, a Gutenberg id)."""
    first, second = first.strip(), second.strip()
    if any(one.lower().startswith(("http://", "https://")) for one in (first, second)):
        return bool(first) and first == second
    return bool(_key(first)) and _key(first) == _key(second)


def english_withheld(source: str, target_language: str = "en") -> bool:
    """Whether `source` is a Jewish text read with no English by choice (David,
    2026-12-01, targum-internal#774; design.md §12, "The English beside a Jewish text is an
    Orthodox translation, or none").

    A Sefaria text whose own catalogue row lists no English: the twenty-two tractates no
    Orthodox English fits, Targum Jonathan on the Torah and on Isaiah, and the targums
    nothing Jewish translates whole. Built into English it opens in its own language
    alone, with its words to tap, and nothing is bought for it: a machine's English is not
    an Orthodox source either. Another language than English is not withheld here; a
    reader who reads Russian is quoted for it as before.
    """
    if target_language.split("-")[0] != "en" or not str(source).startswith("sefaria:"):
        return False
    entry = matching(source)
    return entry is not None and _key(entry.source) == _key(source) and not entry.translations


def matching(source: str) -> Entry | None:
    """The catalogue entry a source is already, if it is one.

    Used to stop someone paying to translate a text that is sitting here with a
    published translation attached to it.
    """
    wanted = _key(source)
    if not wanted:
        return None
    entries = everything()
    # A text's own row before any row it is shown beside. Onkelos on Genesis is a row of
    # its own and also a rendering on the Hebrew Genesis, which comes first; asked in one
    # pass, the Hebrew row answered for it, so pricing Onkelos came back as "already
    # translated, here is Genesis" with no build in it, and the Library's press said the
    # build was lost (2026-09-14).
    for entry in entries:
        if _key(entry.source) == wanted:
            return entry
    for entry in entries:
        for rendering in entry.translations:
            if _key(rendering.source) == wanted:
                return entry
    return None
