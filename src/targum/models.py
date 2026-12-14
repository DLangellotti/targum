"""The artifacts every stage reads and writes.

These models are the contract between stages. They are versioned, they go to disk as
readable JSON, and the cache key includes the schema version, so a change here can
never serve a stale artifact against new code.
"""

from __future__ import annotations

import json
import re
from enum import StrEnum
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, Field, PrivateAttr

from .ids import content_hash
from .paths import write_atomic

# 2: M2 added source_hash and ingester to Document, and the byline block kind.
# 3: M3 added Link and Alignment. M4 added Token and Annotation.
# 4: added Vocalization.
SCHEMA_VERSION = 4

#: What a verb's meaning is filed under, after its lemma: `משנה (verb)`. A key and a
#: form both — it goes to the model as the form to gloss, so the model knows which word
#: the spelling is — and never a display string: the card shows the lemma.
VERB_MARK = " (verb)"

#: The few unpointed spellings that stand for a grammatical word and another word on
#: nearly every modern page, filed by part of speech the way a verb is (known issues
#: 1.21, 2026-10-13). עם is "with" and "people", את the object marker and "you", אל "to",
#: "God" and "don't", עד "until" and "witness", תחת "under" and "bottom". Filed under one
#: key, the card on the commonest of them said the wrong one: "with" read "people;
#: nation" on 96 of the shelf's modern texts. A closed list, because a mark on every
#: preposition would buy every preposition's meaning again for nothing.
POS_MARKS = {
    "ADP": " (preposition)",
    "NOUN": " (noun)",
    "PRON": " (pronoun)",
    "ADV": " (adverb)",
}
#: The marks only the spellings added on 2026-11-14 carry (targum-internal#701). Not in
#: `POS_MARKS`, because the first five split on every part of speech there and on no
#: other: an עד a tagger calls SCONJ keeps its bare key.
WORD_MARKS = {
    "ADJ": " (adjective)",
    "DET": " (determiner)",
    "NUM": " (number)",
    "PART": " (particle)",
    "CCONJ": " (conjunction)",
    "SCONJ": " (conjunction)",
}
#: What a noun or adjective use of a verb's participle is filed under, after the verb's
#: lemma: `טיפל (participle)` for the מטפל of "הרופא המטפל" (`participle_of`).
PARTICIPLE_MARK = " (participle)"

_NOUN, _ADV, _ADP, _PRON = (POS_MARKS[pos] for pos in ("NOUN", "ADV", "ADP", "PRON"))
_ADJ, _DET, _NUM, _PART = (WORD_MARKS[pos] for pos in ("ADJ", "DET", "NUM", "PART"))

#: Each spelling filed by part of speech, with the mark each part of speech is filed
#: under; a part of speech not named keeps the bare key. Two parts of speech share a mark
#: where they are one word: the ADV, CCONJ and DET אף are all "even; also", and only the
#: NOUN is "nose". The 2026-11-14 additions are the homographs ling-he's A1-B1 read found
#: sharing one meaning (targum-internal#701): פה "mouth" read on "here", שום "garlic" on
#: "any", כלל "rule" on "at all", מי "water" on "who", רבה "rabbi" on "much". Only where
#: the part of speech is what tells the senses apart; a spelling the tagger gives one
#: part of speech for both words (the verbs) is the pointed headword's to split.
SPLIT_BY_POS: dict[str, dict[str, str]] = {
    **{word: POS_MARKS for word in ("עם", "את", "אל", "עד", "תחת")},
    "פה": {"NOUN": _NOUN, "ADV": _ADV, "ADP": _ADP},
    "שום": {"NOUN": _NOUN, "DET": _DET, "ADV": _DET},
    "אי": {"NOUN": _NOUN, "ADV": _PART, "PART": _PART},
    "מי": {"NOUN": _NOUN, "PRON": _PRON, "PART": _PRON, "ADV": _PRON},
    "אתן": {"PRON": _PRON},
    "כלל": {"NOUN": _NOUN, "ADV": _ADV},
    "אף": {"NOUN": _NOUN, **dict.fromkeys(("ADV", "CCONJ", "SCONJ", "DET", "PART"), _ADV)},
    "רב": {"NOUN": _NOUN, "ADJ": _ADJ, "ADV": _ADV},
    "רבה": {"NOUN": _NOUN, "ADJ": _ADJ, "ADV": _ADV},
    "אחר": {"ADP": _ADP, "ADV": _ADV, "ADJ": _ADJ},
    "שבע": {"NUM": _NUM, "ADJ": _ADJ},
    "חדש": {"ADJ": _ADJ, "NOUN": _NOUN},
    "חדשה": {"ADJ": _ADJ, "NOUN": _NOUN},
    "זמן": {"NOUN": _NOUN},
    "לבוש": {"NOUN": _NOUN, "ADJ": _ADJ},
    "ועד": {"NOUN": _NOUN, "ADP": _ADP},
    "סמך": {"NOUN": _NOUN, "ADP": _ADP},
}
#: Every mark a meaning's key can carry after the form.
MARKS = (VERB_MARK, *POS_MARKS.values(), *dict.fromkeys(WORD_MARKS.values()), PARTICIPLE_MARK)

_POINTING = re.compile("[\u0591-\u05c7]")
_PLAIN_HEBREW = re.compile("[\u05d0-\u05ea]+")


def participle_of(stem: str, lemma: str) -> bool:
    """Whether `stem`, a word as written without its prefixes, is the present participle
    of the verb `lemma`: מטפל of טיפל, מנצח of ניצח, מעסיק of העסיק, מתלבשת of התלבש.

    DICTA gives a participle used as a noun or an adjective the verb's past-tense lemma,
    so "הרופא המטפל" was filed under טיפל and read "treated; took care of". Only the
    מ-participles, whose stem says the verb outright: a pi'el's yod becomes the מ's
    vowel (טיפל, מטפל) and a hif'il's or hitpa'el's ה becomes the מ (העסיק, מעסיק). The
    pu'al's (סודר, מסודר) is left out, because it is also any word read with its מ
    "from" still on (מקול). So is a verb whose lemma ends in ה: its מ-word is a noun of
    its own more often than the participle (מטה "bed" under הטה, משקה "a drink" under
    השקה, מראה, מעלה, מחנה, מגלה), and those keep the verb's key."""
    if len(lemma) < 3 or lemma[0] == "מ" or lemma[-1] == "ה" or not stem.startswith("מ"):
        return False
    stems = {stem} | {
        stem[: -len(ending)]
        for ending in ("ים", "ות", "ת", "ה")
        if stem.endswith(ending) and len(stem) - len(ending) >= 3
    }
    if lemma[0] == "ה":
        return any(found[1:] == lemma[1:] for found in stems)
    if lemma[1] == "י":
        return any(found[1:] == lemma[0] + lemma[2:] for found in stems)
    return False


def filed_under(lemma: str, pos: str | None, stem: str = "") -> str:
    """The key a meaning is filed under, from the lemma, its part of speech and, for a
    noun or an adjective, the word as written without its prefixes: `Token.glossed_as`
    without a scripture headword."""
    if pos == "VERB":
        return lemma + VERB_MARK
    mark = SPLIT_BY_POS.get(lemma, {}).get(pos or "")
    if mark:
        return lemma + mark
    if pos in ("NOUN", "ADJ") and stem and participle_of(stem, lemma):
        return lemma + PARTICIPLE_MARK
    return lemma


#: What a pointed headword carries when the lexicon points more than one word alike:
#: `אֵת (H854)`, "with", beside `אֵת (H853)`, the object marker (`oshb.filed_as`). A key
#: like `VERB_MARK`, and one a model asked for the meaning can read: it names the entry.
NUMBER_MARK = " (H{})"
_NUMBERED = re.compile(r" \(H(\d+)\)$")


def shown(headword: str) -> str:
    """A headword as a reader is shown it: without the number it is filed under."""
    return _NUMBERED.sub("", headword)


def numbered(form: str) -> str:
    """The Strong's number a form is filed under, or "" where it carries none."""
    found = _NUMBERED.search(form)
    return found.group(1) if found else ""


# BCP-47 primary subtags written right to left.
RTL_LANGUAGES = frozenset({"he", "iw", "ar", "fa", "ur", "yi", "ji", "arc", "dv", "ps", "sd", "ug"})


def direction_for(language: str) -> str:
    """'rtl' or 'ltr' from a BCP-47 tag. No script or direction is ever hardcoded."""
    return "rtl" if language.split("-")[0].lower() in RTL_LANGUAGES else "ltr"


# The one shelf targum serves from a pinned, published, Masoretic edition. Scripture gets
# rules the rest of the library does not: verses are never re-split, never machine-pointed,
# and paired by their numbering rather than matched. Asked in four places, so it is written
# once — four hand-copied prefix tests is how the fifth comes to disagree with the others.
#
# The prefix alone used to be the whole of it, and was right for as long as the Tanakh was
# all `sefaria:` fetched. The Mishneh Torah and the Kuzari ended that, and the difference
# is not cosmetic: scripture's words are banded against a table counted from the Tanakh
# itself, which knows nothing of a rabbinic vocabulary and would hand a reader of the
# Rambam an unrated word wherever it mattered most.
#
#: What Sefaria holds that is not scripture, by the name its references begin with. Named
#: here rather than read from `ingest.fetch.sefaria`, which imports this module — and
#: bound to it by a test, so a work added there and forgotten here fails the suite rather
#: than being quietly called scripture.
#: `Pirkei Avot` is the one tractate Sefaria does not file as `Mishnah …`, and it is
#: the most read of the sixty-three, so leaving it out would be leaving out the one
#: that matters. `Mishneh Torah` and `Mishnah` differ by a letter and are two works.
#: And the Hebrew of a daf (targum-internal#193): the Mishnah in the daf's own edition,
#: `sefaria:daf:<tractate>`, and the commentaries, `Rashi on <tractate>` and
#: `Tosafot on <tractate>`. Rabbinic, not scripture, like the Mishnah above.
#: And the two vocalized mussar works (targum-internal#120). Both spellings of each,
#: because Sefaria answers to its English index title and to the transliterated one, and
#: a work banded as scripture because it was typed the other way would be wrong quietly.
BEYOND_SCRIPTURE = (
    "Mishneh Torah",
    "Mishnah",
    "Pirkei Avot",
    "Kuzari",
    "daf:",
    "Rashi on ",
    "Tosafot on ",
    "Mesilat Yesharim",
    "Mesillat Yesharim",
    "Chovot HaLevavot",
    "Duties of the Heart",
)


def is_biblical(source: object) -> bool:
    """Whether this text is scripture.

    Which decides four things: that no diacritizer is ever asked about it, that its words
    are banded against the Tanakh rather than against modern Hebrew, that a verse is drawn
    as a numbered row, and that the audio it looks for is a recitation.
    """
    text = str(source or "")
    if not text.startswith("sefaria:"):
        return False
    ref = text.split(":", 1)[1]
    head, sep, tail = ref.partition(":")
    if sep and len(head) <= 3 and head.isalpha() and head != "daf":
        ref = tail  # a language was named: `sefaria:en:Ruth`
    return not ref.strip().startswith(BEYOND_SCRIPTURE)


#: Where a text arrives already pointed, by whoever published it. `sefaria:` covers the
#: Tanakh and the Mishneh Torah; `siddur:` the weekday services.
PINNED_EDITIONS = ("sefaria:", "siddur:")

#: The exception inside `sefaria:`: the Hebrew of a daf (targum-internal#193). Romm and
#: Vilna print no vowels, so an edition that "keeps its own pointing" would keep none,
#: and these go to the diacritizer like any modern text.
UNPOINTED_EDITIONS = ("sefaria:daf:", "sefaria:Rashi on ", "sefaria:Tosafot on ")


def read_from_pictures(ingester: str) -> bool:
    """Whether a model read this text off photographs, where a page's marks can be lost.

    Every other ingester takes the text from the file itself, character for character.
    """
    return str(ingester or "").startswith("picture/")


def keeps_its_own_pointing(source: object) -> bool:
    """Whether a diacritizer must never be asked about this text.

    Scripture was the whole of this rule and was the wrong way to state it. What the rule
    is actually about is a published, pointed edition: where such an edition leaves a word
    bare it is bare on purpose, and a model filling it in prints an invention in the one
    place a reader has no way to doubt it. In the Masoretic text that is a ketiv. In Torat
    Emet's Mishneh Torah it is the scriptural citations — `ישעיה נט כ` — and the chapter
    numerals, which are set unpointed throughout and are three quarters of the halakhot on
    their own. Keyed to scripture, this let a diacritizer at exactly those.
    """
    text = str(source or "")
    if text.startswith(UNPOINTED_EDITIONS):
        return False
    return text.startswith(PINNED_EDITIONS)


class BlockKind(StrEnum):
    heading = "heading"
    byline = "byline"
    paragraph = "paragraph"
    verse = "verse"
    blockquote = "blockquote"
    #: One person's line in a dialogue. Its own kind rather than a paragraph because a
    #: reader shows it differently — who is speaking sits beside it — and because the
    #: speaker must not be words inside the text, where the diacritizer would point it,
    #: the lemmatizer would count it as vocabulary and a voice would read it aloud.
    turn = "turn"


class Style(StrEnum):
    natural = "natural"
    direct = "direct"


class Artifact(BaseModel):
    """Base for anything written to disk."""

    schema_version: int = SCHEMA_VERSION

    def write(self, path: Path) -> Path:
        """Write it whole, or not at all.

        The glossary is rewritten every batch while a reader is polling for it, so a
        half-written file is a thing someone can actually read.
        """
        body = json.dumps(self.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"
        return write_atomic(path, body)


A = TypeVar("A", bound=Artifact)


def read_artifact(cls: type[A], path: Path) -> A | None:
    """Load an artifact, or None if it is absent or from an older schema."""
    if not path.exists():
        return None
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        return None
    try:
        return cls.model_validate(data)
    except Exception:
        return None


class Mark(BaseModel):
    """A stretch of a block its edition sets apart: a citation it prints small, the
    catchword a commentary prints bold. In characters of the block's own text.

    Beside the text and never in it (design.md §12, "A text keeps the shape its edition
    gives it", 2026-11-04): every stage is keyed to the text, so a mark written into it
    would re-buy the whole of it, and a mark kept here costs nothing.
    """

    start: int
    end: int
    #: "cite" or "catch".
    kind: str


class Note(BaseModel):
    """A translator's footnote: its numeral, what it says, and where in the line it
    stands, in characters of the block's own text. Shown quietly, never read as text."""

    at: int
    mark: str
    text: str


class Picture(BaseModel):
    """A picture an article set beside a paragraph, on the block of its caption: where it
    was, its size, and what it said in place of itself. Kept as a file beside the reader
    when the text is built (`figures.keep`), and never fetched by a page."""

    src: str
    width: int = 0
    height: int = 0
    alt: str = ""


class Tongue(BaseModel):
    """Which language a stretch of a block is in, where the block changes language inside
    itself: a Gemara segment that opens a baraita, or quotes a verse in the middle of its
    Aramaic (targum-internal#779). Offsets are `str` indices into the block's text, half
    open. "" is a stretch nobody can be sure of, whose words go to no list."""

    start: int
    end: int
    language: str


class Block(Artifact):
    """One structural unit of the source: a paragraph, a heading, a line of verse."""

    id: str
    kind: BlockKind = BlockKind.paragraph
    level: int | None = None
    text: str
    #: Where this block sits in the work that numbers itself — "Ruth 1:1". Set only by a
    #: source that has such numbering, which today is scripture. It is not decoration and
    #: it is not the block's id: a recording is aligned to verses, and a verse is the only
    #: thing a recording and a text both agree on. Left out of `body()` on purpose, so
    #: giving an existing document its refs costs a re-ingest and not a re-translation.
    ref: str = ""
    #: Which side of a dialogue said this, where the block is a turn. Absent everywhere
    #: else, and optional so every artifact written before dialogues existed still reads.
    speaker: str | None = None
    #: Which language this block is in, where it is not the document's. None means the
    #: document's, which is every block of every text but two: Daniel and Ezra switch
    #: into Aramaic mid-book and back, and a document with one language sent their
    #: Aramaic through the Hebrew lemmatizer, which tagged half of it as names and read
    #: יָת as the Hebrew verb נתן (targum-internal#66). A BCP-47 tag, like the document's.
    #: Optional so every artifact written before it existed still reads, and left out of
    #: `body()` like `ref`, so giving a text its languages costs a re-ingest and not a
    #: re-translation.
    language: str | None = None
    #: The language of each stretch of the block, where it changes inside it. Sorted,
    #: never overlapping, and covering the whole text, so every word falls in exactly one.
    #: None means the block's own language throughout, which is every block of every text
    #: but the Gemara's (`talmud.hebrew.tag_clauses`). Left out of `body()` like
    #: `language`, so giving a text its clauses costs a re-ingest and not a re-translation.
    tongues: list[Tongue] | None = None
    #: What the edition sets apart inside the text, and the translator's notes on it.
    #: Left out of `body()` like `ref`, so an edition read again for its marks costs a
    #: fetch and nothing else. None where the source marks nothing, which is every
    #: block written before 2026-11-04 and every block of every source but Sefaria.
    marks: list[Mark] | None = None
    notes: list[Note] | None = None
    #: The picture this block is the caption of, where an article set one beside its
    #: text (2026-11-04). The caption's words are the block's text, read and translated
    #: like any other; the picture is beside them, outside `body()`.
    picture: Picture | None = None


class Document(Artifact):
    """Ingest output. Hand-editable: fix a bad extraction here and rerun."""

    source: str
    title: str | None = None
    author: str | None = None
    language: str
    blocks: list[Block] = Field(default_factory=list)
    content_hash: str = ""
    source_hash: str = ""
    ingester: str = ""

    @property
    def direction(self) -> str:
        return direction_for(self.language)

    def body(self) -> str:
        return "\n\n".join(block.text for block in self.blocks)

    def recompute_hash(self) -> str:
        """The hash the blocks actually imply.

        Never trust the stored value: a hand-edited document.json carries the old hash,
        and trusting it would serve stale segments against new text.
        """
        return content_hash(self.body())


class Segment(Artifact):
    """One sentence. The unit everything downstream is keyed to."""

    id: str
    block_id: str
    block_index: int
    index: int
    kind: BlockKind = BlockKind.paragraph
    level: int | None = None
    text: str
    #: The block's own ref, carried through. A verse is never split, so a segment of a
    #: numbered text is a verse and can be addressed as one.
    ref: str = ""
    #: The block's own language, carried through the same way, and None where the block
    #: has none of its own. Ask `language_in()` rather than reading this: what a stage
    #: wants to know is which language the words are in, and the answer is usually the
    #: document's.
    language: str | None = None
    #: The block's tongues, carried through the same way. Only an unsplit block carries
    #: them, so the offsets are into this segment's text too.
    tongues: list[Tongue] | None = None

    def language_in(self, document: str) -> str:
        """Which language this segment's words are in, given the document's."""
        return self.language or document

    def language_at(self, at: int, document: str) -> str:
        """Which language the word starting at `at` is in: its tongue's where the segment
        has tongues, "" where that tongue is unsure, and the segment's otherwise."""
        for tongue in self.tongues or ():
            if tongue.start <= at < tongue.end:
                return tongue.language
        return self.language_in(document)


class SegmentedDocument(Artifact):
    document_hash: str
    language: str
    segmenter: str
    segments: list[Segment] = Field(default_factory=list)
    #: The lines a reader started a part at, by id (`correct.cut`, targum-internal#533).
    #: Read by `render.split_sections` beside the headings, so a cut moves no id.
    breaks: list[str] = Field(default_factory=list)

    @property
    def direction(self) -> str:
        return direction_for(self.language)


class Syntax(BaseModel):
    """Which word a word hangs off, and how, as DICTA's syntax head read it.

    `head` is the index of the governing word in the same segment's token list, and -1
    for the root or for a head that was not kept (punctuation is never a token).
    `relation` is DICTA's label for the link: `compound:smixut` on the governed noun of a
    construct chain, `nummod`, `det`, and the rest of Universal Dependencies.
    `prefixes` are DICTA's tags for what is glued to the front (DET, ADP, CCONJ, SCONJ),
    and `lead` is how many letters those take up.

    Kept because DICTA marks the construct state nowhere else. Its morphology never
    emits `Definite`, so until this was stored no annotation could say that a word heads
    a chain, and the scene gate re-read every scene with the local model to find out
    (targum-internal#134). Not on the page: the reader is sent `feats`, which now carries
    `Definite=Cons` on the head of a chain.
    """

    head: int
    relation: str
    prefixes: tuple[str, ...] = ()
    lead: int = 0


class Token(Artifact):
    """One word of the source, with what makes it hard.

    Offsets are into the segment's own text, so the reader can mark words without the
    HTML having to carry a span for every word it might never show.
    """

    start: int
    end: int
    surface: str
    lemma: str
    band: int
    # Hebrew attaches prefixes directly to words, so the same string can be one word or
    # a prefix plus a word. Where the segmenter split a token, that is recorded: the
    # reading is a decision, not a fact.
    split: bool = False
    # The part of speech Stanza gave the content word, as a Universal POS tag. Read by
    # nothing in the reader; it is how a difficulty count leaves names and numerals
    # out, since a name is not a word a learner has to acquire — wherever `entity` below
    # is absent, since that is the better answer where it exists. Absent on annotations
    # written before it existed.
    pos: str | None = None
    # Hebrew verbs only, and only where Stanza tagged a binyan. The root is worked out
    # from the lemma and the binyan together, and is absent wherever that could not be
    # done honestly — see annotate/hebrew.py.
    binyan: str | None = None
    root: str | None = None
    # Which Hebrew this word belongs to, where its two registers disagree: "biblical"
    # for a word ordinary in the Tanakh and rare today, "modern" for one in use that the
    # Tanakh never had. None wherever they agree, which is most words. On the lemma's
    # behalf rather than the occurrence's — see annotate/register.py. Named at length
    # because a field called `register` shadows the metaclass method of the same name
    # and pydantic warns about it; everything downstream of here calls it the register.
    word_register: str | None = None
    # How this occurrence is said, in IPA with the stress marked. On the token rather
    # than on the lemma because the reading is a property of the occurrence: בצל is
    # batsˈal in one sentence and btsˈel in the next, and the lemma cannot say which.
    # Absent where the word has no vowels to read — see annotate/pronounce.py.
    ipa: str | None = None
    # How a split surface is put together, said the card's way: "ו and + ל to + בית".
    # English like the card's other labels, whatever the reader's target language —
    # the precedent `Glossary.parts_of_speech` set. Only on split tokens, and absent
    # on annotations written before it existed — see annotate/hebrew.py.
    built: str | None = None
    # The slice of Stanza's morphology the card reads — person, gender, number, tense,
    # verb form, and the construct state — in the pipe format Stanza gave it. On the
    # occurrence, because agreement is: מילים is Plur where מילה is Sing.
    feats: str | None = None
    # The pointed dictionary form, carried only where the bare lemma is shared by more
    # than one word. `אלה` is filed under one spelling whether it is אֵלֶּה, these, or
    # אָלָה, a curse, and a meaning bought for one was shown for the other (the first
    # tap in a parasha with five curses grounded "curse; oath" onto every "these" in the
    # Tanakh). The lemma stays the word's identity — what a reader marks known, what
    # the bands are counted on — and this is what its meaning is looked up under. Only
    # the scripture path knows it, from the lexicon; absent everywhere else, and on
    # annotations written before it existed.
    headword: str | None = None
    # Which lexeme this is, as Strong numbered it. The one identity in the pipeline that
    # is neither guessed nor a spelling: the hand tagging says it outright, and it tells
    # apart what no spelling can. `בַּיִת` is three entries under one pointed form — a
    # house, its Aramaic twin, and a place in Palestine — so a meaning looked up by
    # spelling refuses to answer for the commonest nouns in the book. By number it is
    # exact. Only the scripture path knows it; absent everywhere else, and on annotations
    # written before it existed (targum-internal#64).
    lexeme: str | None = None
    # What a named-entity reader said about this occurrence, in BIO form: `B-PER` on the
    # word that opens a person's name, `I-PER` on each word after it, `B-GPE` for a
    # place, and so on through the model's labels (TTL a title, TIMEX a date, ORG, LOC…).
    # `O` only where it overrules the part of speech: a PROPN the NER placed in no
    # entity. Where this is set it, and not `pos`, says whether a word is a name — see
    # `annotate.base.not_vocabulary`. Only DICTA reads entities; absent everywhere else,
    # and on annotations written before it did (targum-internal#149).
    entity: str | None = None
    # What a French object pronoun stands for, where the words that name it are in reach:
    # how many segments back they are (0 this one, 1 the one before) and the words as
    # written — `[0, "le livre"]` on the *le* of *je le lis*. Words rather than offsets,
    # because a sentence's reading is cached and shared by every text that has it, and
    # only the page knows which segment comes before; it places them (targum-internal#264).
    # Only the model's French reading says it, from prompt 3; absent everywhere else.
    stands_for: tuple[int, str] | None = None
    # How this word is governed, as DICTA's syntax head said: see `Syntax`. Only DICTA
    # reads syntax; absent everywhere else, and on annotations written before it was
    # kept (targum-internal#134, annotator `…+smixut`).
    syntax: Syntax | None = None
    #: The surface DICTA gave as this verb's lemma, where the annotator's present rule
    #: replaced it (`dicta._surface_present`), so `dicta.mend_pointed` can take back what
    #: that rule did and nothing else (grammar/8, #931). Private: never written to disk,
    #: never part of the schema, and gone once the annotation is built.
    _standing: str | None = PrivateAttr(default=None)

    @property
    def glossed_as(self) -> str:
        """The form a meaning is bought and filed under: the headword where two words
        share a spelling, the lemma with `VERB_MARK` on a verb, a `SPLIT_BY_POS` spelling
        with its part of speech, a noun or adjective participle with `PARTICIPLE_MARK`,
        the lemma everywhere else (`filed_under`).

        The mark, since 2026-09-08. DICTA names many verbs by their present participle,
        and in modern Hebrew a participle is a noun as often as not: מְשַׁנּוֹת, "are
        changing", was filed under משנה, which is also מִשְׁנָה, and the card on the verb
        read "doctrine; teachings" with the noun's plural beside the verb's grammar line.
        Nothing pointed tells the two apart off the Tanakh, so the part of speech does —
        for every verb rather than the participle-shaped ones alone (decided 2026-09-08:
        one rule, no heuristic about which spellings collide). The lemma stays the word's
        identity for marks and bands, exactly as under a pointed headword; only where
        the meaning is filed moves. Computed rather than stored so it reaches every
        annotation already written without re-annotating a library.
        """
        if self.headword:
            return self.headword
        return filed_under(self.lemma, self.pos, self.stem if self.pos in ("NOUN", "ADJ") else "")

    @property
    def stem(self) -> str:
        """The word as written, unpointed and without the letters glued to its front:
        מטפל for הַמְּטַפֵּל. From the content piece of `built` where the split said it,
        else from `Syntax.lead`, else the whole surface."""
        built: str | None = getattr(self, "built", None)
        if built:
            pieces = [piece for piece in built.split(" + ") if _PLAIN_HEBREW.fullmatch(piece)]
            if pieces:
                return pieces[-1]
        bare = _POINTING.sub("", getattr(self, "surface", "") or "")
        syntax = getattr(self, "syntax", None)
        lead = syntax.lead if isinstance(syntax, Syntax) else 0
        return bare[lead:] if 0 < lead < len(bare) else bare

    @property
    def head(self) -> str:
        """What the page carries beside the lemma so the meaning is looked up by the
        word rather than the spelling; empty wherever `glossed_as` is the lemma."""
        filed = self.glossed_as
        return "" if filed == self.lemma else filed


class Annotation(Artifact):
    """Difficulty bands for one document."""

    document_hash: str
    language: str
    annotator: str
    method: str
    method_note: str
    band_count: int = 6
    #: What share of this document's segments the Open Scriptures tagging actually read,
    #: where a scripture lemmatizer was in the chain at all. `None` means nothing asked
    #: the question — either the text is not scripture, or it was annotated before this
    #: was recorded — and is not the same fact as `0.0`, which says the lookup was in
    #: place and lined up with nothing.
    #:
    #: Here because the annotator name states configuration and cannot state outcome:
    #: two copies of Genesis, one read by the tagging and one entirely by the model, are
    #: five points apart in difficulty and record the same name byte for byte
    #: (targum-internal#180). Additive on purpose — it is not in the name, so it
    #: invalidates no cache and re-annotates nothing.
    scripture_share: float | None = None
    #: What each segment was when it was read: its text and its pointing, hashed
    #: (`pipeline.reading_fingerprint`). A recording grows a part at a time, and these
    #: let the next build keep the words of every sentence that did not move instead of
    #: reading two hours of Hebrew again for each new part (2026-11-23). Additive: a file
    #: without them is read whole once, and carries them after.
    #: Before `tokens`, which the corpus ledger reads as the file's last field.
    fingerprints: dict[str, str] = Field(default_factory=dict)
    tokens: dict[str, list[Token]] = Field(default_factory=dict)

    def counts(self) -> dict[int, int]:
        out: dict[int, int] = {}
        for tokens in self.tokens.values():
            for token in tokens:
                out[token.band] = out.get(token.band, 0) + 1
        return dict(sorted(out.items()))


class Glossary(Artifact):
    """Dictionary forms and what they mean, for one language pair.

    Cached per lemma across every text, so the second book in a language costs a
    fraction of the first.
    """

    source_language: str
    target_language: str
    provider: str
    entries: dict[str, str] = Field(default_factory=dict)
    parts_of_speech: dict[str, str] = Field(default_factory=dict)
    #: Verbs: the form a learner keeps — the infinitive with its governing preposition.
    #: Facts about the source word riding with the pair, only where there is one to say;
    #: absent for every lemma glossed before 2026-08-31, filling in as words are looked up.
    citations: dict[str, str] = Field(default_factory=dict)
    #: Nouns: the plural, only where it lies about the gender or changes the stem.
    plurals: dict[str, str] = Field(default_factory=dict)


def glossary_path(folder: Path, target: str) -> Path:
    """Where a text's meanings for one target language live.

    Named for the pair, the way a translation already is
    (`{provider}.{style}.{lang}.json`) and the way the standalone `gloss` command already
    writes one. It was `glossary.json`, with nothing in the name to say which language it
    was written in — so building a text into Russian wrote over its English meanings in
    place, and the reader then handed Russian to whoever asked for English.
    """
    return folder / f"glossary.{target}.json"


def glossaries_in(folder: Path) -> dict[str, Glossary]:
    """Every glossary a build folder holds, by target language.

    A `glossary.json` with no language in its name is one written before the name carried
    the language, and it is read rather than ignored — the artifact has always recorded
    its own `target_language`, so nothing has to be guessed and no file has to be
    renamed. That is what keeps this from being a migration.
    """
    found: dict[str, Glossary] = {}
    legacy = read_artifact(Glossary, folder / "glossary.json")
    if legacy is not None:
        found[legacy.target_language or "en"] = legacy
    for path in sorted(folder.glob("glossary.*.json")):
        book = read_artifact(Glossary, path)
        if book is not None:
            # The name is the fallback, not the answer: the file says what it is.
            found[book.target_language or path.stem.rsplit(".", 1)[-1]] = book
    return found


class Link(Artifact):
    """One pairing between source segments and target segments.

    Both sides are lists because translators merge and split. An empty list on either
    side is a null link: something the translator dropped, or added.
    """

    source: list[str] = Field(default_factory=list)
    target: list[str] = Field(default_factory=list)
    confidence: float = 0.0
    coarse: bool = False

    @property
    def kind(self) -> str:
        return f"{len(self.source)}:{len(self.target)}"


class Alignment(Artifact):
    """How one existing translation maps onto the source."""

    name: str
    document_hash: str
    translation_hash: str
    source_language: str
    target_language: str
    aligner: str
    length_ratio: float = 1.0
    links: list[Link] = Field(default_factory=list)

    def coverage(self) -> float:
        """The share of links that pair something with something."""
        if not self.links:
            return 0.0
        paired = sum(1 for link in self.links if link.source and link.target)
        return paired / len(self.links)


class Translation(Artifact):
    """One rendering of the source, keyed by segment ID.

    Several of these can exist for one document. The reader switches between them by
    swapping which mapping it draws from, which is also how aligned human translations
    will arrive in M3.
    """

    name: str
    document_hash: str
    source_language: str
    target_language: str
    provider: str
    model: str | None = None
    style: Style = Style.natural
    kind: str = "machine"
    segments: dict[str, str] = Field(default_factory=dict)
    #: A published translation's marks and notes, by the source segment they render, in
    #: characters of that segment's text here: Rashi's catchwords, Glazer's footnotes.
    #: Not part of `renderings.rendering_hash`, which reads the text alone.
    marks: dict[str, list[Mark]] = Field(default_factory=dict)
    notes: dict[str, list[Note]] = Field(default_factory=dict)
    # Segments whose pairing is paragraph-level rather than sentence-level. The reader
    # marks these, because a visibly coarser pairing beats a confidently wrong one.
    coarse: list[str] = Field(default_factory=list)
    confidence: dict[str, float] = Field(default_factory=dict)

    @property
    def direction(self) -> str:
        return direction_for(self.target_language)


#: The kind of a rendering that is an English withheld by choice (targum-internal#774):
#: no lines, written so a Jewish text with no Orthodox English opens on its own text.
WITHHELD = "withheld"


def is_withheld(translation: Translation) -> bool:
    """Whether a rendering is an English withheld by choice rather than a translation."""
    return translation.kind == WITHHELD


class Vocalization(Artifact):
    """The pointed form of each segment, for the reader's nikkud toggle.

    Nikkud only ever adds marks above the letters, never changes them, so every entry
    here has the same consonant skeleton as the segment it belongs to. Segments that end
    up with no marks at all are left out: there is nothing to toggle for them.

    The one exception is a scene's (`vocalizer` "scene/1", targum-internal#568): its
    pointed lines are in standard ktiv menukad and its text in full spelling, so a word
    may have a letter fewer. Anything mapping offsets onto a pointed line goes through
    `vocalize.aligned_positions`, which handles both.
    """

    document_hash: str
    language: str
    vocalizer: str
    model: str | None = None
    segments: dict[str, str] = Field(default_factory=dict)
    # Segments carrying at least one word a diacritizer pointed rather than the source.
    # The reader marks these, because a diacritizer is 55-73% right on classical Hebrew
    # and a visibly uncertain vowel beats a confidently wrong one. Same reasoning as
    # Translation.coarse above.
    machine: list[str] = Field(default_factory=list)
    # Segments whose vocalized form was refused because it changed a letter rather than
    # only the marks. Kept rather than merely counted: which sentence broke is the first
    # thing worth knowing when a diacritizer starts misbehaving.
    rejected: list[str] = Field(default_factory=list)
