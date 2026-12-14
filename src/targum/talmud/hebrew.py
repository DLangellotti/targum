"""Which segments of the Gemara are Hebrew, by rule (David, 2026-12-02).

The Bavli is Aramaic around a Hebrew core. The Mishnah it comments on is Hebrew, and so is
a baraita, the Gemara quoting a teaching of the Tannaim in their own Mishnaic Hebrew. A
word in a Hebrew segment opens the Hebrew card and goes to the Hebrew list; read as
Aramaic, it is answered by the Aramaic table only where it is spelled as an Aramaic word
is, and otherwise left unanswered (`sefaria.HEBREW_IN_TALMUD`, whose rules this keeps).

`sefaria.HEBREW_IN_TALMUD` is a hand table, and covers the story passages only. Across the
whole Bavli this marks two kinds of segment, and nothing else:

* **The Mishnah**, from its print head to the Gemara's: the William Davidson Edition sets
  the opening word of each in large bold, `גְּמָ׳` for the Gemara and `מַתְנִי׳` (or the
  chapter's first word) for a Mishnah. A Mishnah can turn the page, so an amud may open
  inside one: `in_mishnah` carries that over from the amud before.
* **A baraita, where the rule is sure.** A segment that opens with a formula that quotes
  the Tannaim (תָּנוּ רַבָּנַן, תַּנְיָא, תְּנַן, תָּנָא, ת״ר, ת״ש and their joined forms) is
  Hebrew only when the rest of it is clearly Hebrew by its function words, and has not
  one Aramaic function word in it. **A segment with an Aramaic sentence in it stays
  Aramaic**, as the hand table's own rule has it: a segment is one block, and a block has
  one language, and a wrong card is worse than none.
* **And a segment that is plainly Hebrew without a formula** (David, 2026-12-02): five
  Hebrew function words or more and not one Aramaic one, a baraita's story going on or
  an Amora's saying in Hebrew. The same veto holds: one Aramaic word and it is Aramaic.

Conservative on purpose: measured against the hand table (`scripts/measure_talmud_hebrew.
py`), every segment this calls Hebrew should be one a person would, and recall is what is
given up for that. The word lists are function words, not text: nothing here writes a
word a reader reads.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

#: Every mark that is not a letter: points, dagesh, meteg, the shin and sin dots, and the
#: cantillation the edition does not carry but another might.
_MARKS = re.compile(r"[֑-ׇ]")
_TAGS = re.compile(r"<[^>]+>")
#: A word: letters, their marks, and the geresh and gershayim of an abbreviation.
_WORD = re.compile(r"[א-ת֑-ֽֿ-ׇ׳״\"']+")
#: A verse quoted inside a segment, between the edition's own quotation marks. Its words
#: are the Bible's, not the speaker's, so they are no evidence of either language.
_QUOTED = re.compile(r"[״“][^״”]*[״”]")
_SEGOL = "ֶ"

#: A print head the edition sets in large bold, in either order of the two tags, after any
#: line breaks.
_HEAD = re.compile(
    r"^\s*(?:<br\s*/?>\s*)*(?:<(?:big|strong)>\s*){2}"
    r"(?P<head>(?:[^<]|<br\s*/?>)*?)\s*(?:<br\s*/?>\s*)*(?:</(?:big|strong)>\s*){2}"
)


def unpointed(word: str) -> str:
    """A word as its letters, with the abbreviation marks made one: `ת"ר` is `ת״ר`."""
    return _MARKS.sub("", word).replace('"', "״").replace("'", "׳")


def print_head(segment: str) -> str:
    """The word a segment opens with in large print, unpointed, or "". The edition nests
    the two tags either way round (`<big><strong>` and `<strong><big>` both occur, about
    three to two), and sets a chapter's closing הדרן the same way."""
    found = _HEAD.match(segment or "")
    return unpointed(_TAGS.sub("", found.group("head"))).strip() if found else ""


def _head_kind(head: str) -> str:
    """ "gemara", "mishnah", "hadran" (a chapter's close, Aramaic and neither), or ""."""
    if not head:
        return ""
    first = head.split()[0].rstrip("׳'").rstrip(":")
    if first == "גמ":
        return "gemara"
    if first == "הדרן":
        return "hadran"
    return "mishnah"


#: The formulas a baraita, or a Mishnah quoted, is introduced by, as words. Longest first,
#: so `תניא נמי הכי` is taken whole and its two Aramaic words are the formula's, not the
#: segment's.
OPENERS: tuple[tuple[str, ...], ...] = (
    ("תניא", "נמי", "הכי"),
    ("ותניא", "נמי", "הכי"),
    ("תנו", "רבנן"),
    ("ותנו", "רבנן"),
    ("תא", "שמע"),
    ("ת״ר",),
    ("ת״ש",),
    ("תניא",),
    ("ותניא",),
    ("דתניא",),
    ("והתניא",),
    ("כדתניא",),
    ("תנן",),
    ("ותנן",),
    ("דתנן",),
    ("והתנן",),
    ("כדתנן",),
    ("תנא",),
    ("ותנא",),
    ("דתנא",),
    ("תני",),
    ("ותני",),
)

#: Function words of Mishnaic Hebrew that Babylonian Aramaic does not use, unpointed.
HEBREW_WORDS = frozenset(
    {
        "של", "שלא", "שאין", "שנאמר", "אין", "ואין", "אינו", "אינה", "אינן", "אינם",
        "להם", "להן", "אותו", "אותה", "אותן", "אותם", "לו", "זה", "זו", "אלו", "יש",
        "אומר", "אומרים", "ואומר", "אמרו", "עליו", "היה", "היו", "היתה", "מפני", "כיצד",
        "הרי", "לפיכך", "אם", "ואם", "כשם", "כאן", "יכול", "עכשיו", "כשהוא", "עצמו",
    }
)  # fmt: skip

#: Function words of Babylonian Aramaic that Mishnaic Hebrew does not use, unpointed.
ARAMAIC_WORDS = frozenset(
    {
        "ליה", "להו", "לן", "ביה", "בהו", "מיניה", "מינה", "מינייהו", "מאי", "הוה",
        "הואי", "הוו", "קא", "הכי", "נמי", "איכא", "ליכא", "אי", "ואי", "והא", "חד",
        "אתא", "משום", "לאו", "קאמר", "קתני", "אימא", "בריה", "ההוא", "ההיא", "הכא",
        "התם", "טעמא", "איהו", "איהי", "אינהו", "אנן", "היכי", "אמאי", "היכא", "דהא",
        "אלמא", "אטו", "היינו", "ניהו", "הני", "האי", "לית", "אית", "איתא", "בעי",
        "בעא", "דכתיב", "דאמר", "דאמרי", "אמרי", "דלא", "מיהו", "נפקא", "תיקו", "פשיטא",
        "מהכא", "מהתם", "אידך", "ואידך", "רמינהו", "ורמינהו", "מיתיבי", "איתיביה",
        "קאי", "קאמרי", "קמשמע", "דקתני", "מנלן", "מנא", "אשכחן", "הניחא", "בשלמא",
        "תינח", "דבי", "אמינא", "סלקא", "דעתך", "קמ״ל", "תיובתא", "ותו", "מאן", "כולי",
    }
)  # fmt: skip

#: Pointed forms tell the languages apart where the letters do not: the Aramaic negative
#: is לָא and the Hebrew לֹא; the Hebrew object marker אֶת and the Aramaic pronoun אַתְּ;
#: and the Aramaic past אֲמַר where Hebrew says אָמַר.
_ARAMAIC_POINTED = frozenset({"לָא", "אַתְּ", "אֲמַר", "וַאֲמַר"})
_HEBREW_POINTED = frozenset({"לֹא", "אֶת", "אֵת"})


def _pointed(word: str) -> str:
    """A word with its vowels and no dagesh, meteg, rafe, or shin and sin dots."""
    return re.sub(r"[֑-ּֽֿׁׂ֯]", "", word)


def _relative_she(word: str) -> bool:
    """Whether a word opens with the Hebrew relative שֶׁ־: shin with a segol. Aramaic says
    the same with דְּ־, and a shin under a segol at a word's start is Mishnaic Hebrew."""
    if not word.startswith("ש") or len(unpointed(word)) < 3:
        return False
    marks = re.match(r"ש([֑-ׇ]*)", word)
    return marks is not None and _SEGOL in marks.group(1)


@dataclass(frozen=True)
class Evidence:
    hebrew: int
    aramaic: int


def evidence(words: Sequence[str]) -> Evidence:
    """How many of the words are Hebrew function words, and how many Aramaic ones."""
    hebrew = aramaic = 0
    for word in words:
        bare = unpointed(word)
        pointed = _pointed(word)
        if bare in ARAMAIC_WORDS or pointed in _ARAMAIC_POINTED:
            aramaic += 1
        elif bare in HEBREW_WORDS or pointed in _HEBREW_POINTED or _relative_she(word):
            hebrew += 1
    return Evidence(hebrew, aramaic)


def words_of(segment: str) -> list[str]:
    """A segment's own words, pointed: no markup, no verse it quotes."""
    text = _QUOTED.sub(" ", _TAGS.sub(" ", segment or ""))
    return [one for one in _WORD.findall(text.replace("־", " ")) if unpointed(one)]


def opener(words: Sequence[str]) -> int:
    """How many words of a baraita's formula a segment opens with, or 0."""
    bare = [unpointed(word) for word in words[:3]]
    for formula in OPENERS:
        if tuple(bare[: len(formula)]) == formula:
            return len(formula)
    return 0


#: How many Hebrew function words, with no Aramaic one, make a baraita clearly Hebrew.
BARAITA_FLOOR = 2
#: And a segment that goes on from a Hebrew one, with no formula of its own.
CONTINUED_FLOOR = 3
#: And a segment that stands alone, with no formula and nothing Hebrew before it.
CLEAR_FLOOR = 5

#: The rules `tag` applies, weakest last. Each is measured by `scripts/
#: measure_talmud_hebrew.py` against the hand table, over the 51 segments the story
#: passages cover (23 Hebrew): with "baraita" and "continued" alone, precision 100% and
#: recall 39.1%; with "clear" as well, precision 100% and recall 69.6%. David chose the
#: three on 2026-12-02. `tests/test_talmud_hebrew.py` holds both floors: precision may
#: never fall, and recall may only rise.
RULES: tuple[str, ...] = ("baraita", "continued", "clear")

_SENTENCE = re.compile(r"[.:?!;]\s+")


@dataclass(frozen=True)
class Tagged:
    """One segment's language, and why: "mishnah", "baraita", "continued", "clear", or ""
    for Aramaic."""

    why: str = ""

    @property
    def hebrew(self) -> bool:
        return bool(self.why)


def head_of(segment: str) -> str:
    """What opens a segment, as `_head_kind` reads it: the print head, or the plain
    `מַתְנִי׳` or `גְּמָ׳` the edition sometimes sets before a large first word."""
    head = print_head(segment)
    if head:
        return head
    text = _TAGS.sub(" ", segment or "").strip()
    first = unpointed(text.split(maxsplit=1)[0]) if text else ""
    return first if first.rstrip("׳'") in ("מתני", "גמ") else ""


def opened_inside(segment: str) -> bool:
    """Whether a baraita's formula opens the segment or one of its sentences: a segment
    can quote the Mishnah it is about (`… וכו׳.`) before the formula."""
    text = _QUOTED.sub(" ", _TAGS.sub(" ", segment or ""))
    return any(opener(words_of(one)) for one in _SENTENCE.split(text))


def tag(
    segments: Sequence[str], *, in_mishnah: bool = False, rules: Sequence[str] = RULES
) -> list[Tagged]:
    """Each segment of an amud, in order, Hebrew or Aramaic. `in_mishnah` is whether the
    amud opens inside a Mishnah that began on the amud before."""
    out: list[Tagged] = []
    for segment in segments:
        kind = _head_kind(head_of(segment))
        if kind == "gemara" or kind == "hadran":
            in_mishnah = False
        elif kind == "mishnah":
            in_mishnah = True
        if in_mishnah:
            out.append(Tagged("mishnah"))
            continue
        words = words_of(segment)
        found = evidence(words[opener(words) :])
        before = out[-1].why if out else ""
        if found.aramaic:
            out.append(Tagged())
        elif "baraita" in rules and found.hebrew >= BARAITA_FLOOR and opened_inside(segment):
            out.append(Tagged("baraita"))
        elif (
            "continued" in rules
            and before in ("baraita", "continued")
            and found.hebrew >= CONTINUED_FLOOR
        ):
            out.append(Tagged("continued"))
        elif "clear" in rules and found.hebrew >= CLEAR_FLOOR:
            out.append(Tagged("clear"))
        else:
            out.append(Tagged())
    return out


def ends_in_mishnah(segments: Sequence[str], *, in_mishnah: bool = False) -> bool:
    """Whether an amud's last segment is inside a Mishnah, so the next amud opens in one."""
    for segment in segments:
        kind = _head_kind(head_of(segment))
        if kind in ("gemara", "hadran"):
            in_mishnah = False
        elif kind == "mishnah":
            in_mishnah = True
    return in_mishnah


#: The amudim the corpus builder found to open inside a Mishnah that began on the amud
#: before, as `Berakhot 13a`. Filled by `talmud.build` before it builds such an amud on its
#: own, because a document of one amud cannot see the page it continues; empty otherwise.
OPENS_IN_MISHNAH: set[str] = set()


# --- Within a segment: which clause is Hebrew and which Aramaic (David, 2026-12-14) ---
#
# A segment is the edition's unit, and the Gemara does not change language at its edges:
# `כִּדְתַנְיָא:` and the baraita it opens sit in one segment, and so do the Gemara's question
# and the verse it quotes. So a segment is cut into clauses, at the edition's own
# punctuation and quotation marks, and each clause is Hebrew, Aramaic, or unsure. A word
# goes to the list of its clause's language, and a word in an unsure clause to neither:
# a word left uncounted is better than a word counted in the wrong language.

#: A piece of a segment: a quotation between the edition's marks, or a run of text up to
#: and including the punctuation that ends a clause. The dash and the comma end one too:
#: `שֶׁבִּכְתָב אֲנִי מַאֲמִינְךָ, וְשֶׁבְּעַל פֶּה —` and `זוֹ הִיא כׇּל הַתּוֹרָה כּוּלָּהּ, וְאִידַּךְ
#: פֵּירוּשַׁהּ הוּא` both change language at the mark.
_CLAUSE = re.compile(r"[״“][^״”]*[״”]|[^״“.?!:;—–,]+[.?!:;—–,]*")

#: The formulas that hand the floor to a Tanna, Aramaic themselves: what follows them is
#: Hebrew until something says otherwise. `אָמַר מָר` quotes the Mishnah or a baraita
#: already cited.
FORMULAS: tuple[tuple[str, ...], ...] = (*OPENERS, ("אמר", "מר"))

#: Aramaic by an ending only it has, read off the points: the suffix ־ֵיהּ, "his" or
#: "him" (Hebrew says ־וֹ), and the first person plural ־ִינַן.
_ARAMAIC_ENDING = re.compile("(?:ֵיהּ|ִינַן)$")
#: Aramaic "yes" is אִין; the Hebrew negative is אֵין.
_ARAMAIC_POINTED_MORE = frozenset({"אִין"})
#: More function words than the segment rule needs: a clause is short, so a single word
#: has to carry it. Hebrew's own pronouns and "so", where Aramaic says אֲנָא, אַתְּ, הָכִי.
CLAUSE_HEBREW_WORDS = HEBREW_WORDS | frozenset(
    {"אני", "אתה", "אתם", "אנו", "אנחנו", "כך", "נאמר", "לומר", "האמור", "האמורה", "האמורים"}
)
#: And the Gemara's own words the segment rule never needed: "it is written", "on the
#: contrary", "again", "things", "they say", "go", "perhaps", "a baraita".
CLAUSE_ARAMAIC_WORDS = ARAMAIC_WORDS | frozenset(
    {
        "כתיב", "אדרבה", "הדר", "מילי", "אמרי", "קאי", "זיל", "תיקו", "איבעית", "דלמא",
        "דילמא", "מתניתא",
    }
)  # fmt: skip
#: `אִי אַתָּה`, "you may not", is Hebrew: אִי before a pronoun or אֶפְשָׁר is not the
#: Aramaic "if".
_HEBREW_AFTER_I = frozenset({"אתה", "אפשר", "את", "אתם"})
#: A clause that ends `וְכוּ׳` quotes the head of a Mishnah. Asked of the clause unpointed.
_ETCETERA = re.compile(r"(?:^|\s)ו?כו[׳']\s*[.:]?\s*$")
#: "As Rav So-and-so", `כִּדְרַב`: Aramaic's כְּדְ־ before a rabbi's title.
_AS_RAV = re.compile(r"^כדר(?:ב|בי|׳)")


@dataclass(frozen=True)
class Clause:
    """A stretch of a segment and its language: "he", "arc", or "" for unsure. `why` is
    the rule that said so, for the measurement and the tests."""

    start: int
    end: int
    language: str
    why: str


def _bare_forms(word: str) -> tuple[str, ...]:
    """A word unpointed, and again without the ו, ד or וד on its front."""
    bare = unpointed(word)
    out = [bare]
    for prefix in ("וד", "ו", "ד"):
        if bare.startswith(prefix) and len(bare) > len(prefix) + 1:
            out.append(bare[len(prefix) :])
    return tuple(out)


def clause_evidence(words: Sequence[str]) -> Evidence:
    """How many words of a clause are Hebrew's own, and how many Aramaic's."""
    hebrew = aramaic = 0
    for at, word in enumerate(words):
        forms = _bare_forms(word)
        pointed = _pointed(word)
        following = unpointed(words[at + 1]) if at + 1 < len(words) else ""
        if forms[0] == "אי" and following in _HEBREW_AFTER_I:
            hebrew += 1
        elif (
            any(form in CLAUSE_ARAMAIC_WORDS for form in forms)
            or pointed in _ARAMAIC_POINTED
            or pointed in _ARAMAIC_POINTED_MORE
            or _AS_RAV.match(forms[0])
            or _ARAMAIC_ENDING.search(_MARKS_BUT_VOWELS.sub("", word))
        ):
            aramaic += 1
        elif (
            forms[0] in CLAUSE_HEBREW_WORDS
            or (len(forms) > 1 and forms[1] in CLAUSE_HEBREW_WORDS and forms[0][0] == "ו")
            or pointed in _HEBREW_POINTED
            or _relative_she(word)
        ):
            hebrew += 1
    return Evidence(hebrew, aramaic)


#: Cantillation, meteg, rafe and the shin and sin dots, which no ending above is spelled
#: with; the vowels and the dagesh (and mappiq) stay.
_MARKS_BUT_VOWELS = re.compile("[֑-ֽֿׁׂ֯]")


def _clause_words(text: str) -> list[str]:
    return [
        one
        for one in _WORD.findall(text.replace("־", " ").replace("״", " ").replace("“", " "))
        if unpointed(one)
    ]


def _formula_length(words: Sequence[str]) -> int:
    bare = [unpointed(word) for word in words[:3]]
    for formula in FORMULAS:
        if tuple(bare[: len(formula)]) == formula:
            return len(formula)
    return 0


def _after_words(text: str, start: int, count: int) -> int:
    """The offset just after the `count`th word of `text` from `start`."""
    seen = 0
    for found in _WORD.finditer(text, start):
        if unpointed(found.group(0)):
            seen += 1
            if seen == count:
                return found.end()
    return len(text)


@dataclass
class _Piece:
    start: int
    end: int
    quote: bool
    language: str = ""
    why: str = ""


def _pieces(text: str) -> list[_Piece]:
    out: list[_Piece] = []
    for found in _CLAUSE.finditer(text):
        piece = found.group(0)
        words = _clause_words(piece)
        if not words:
            continue
        start = found.start() + (len(piece) - len(piece.lstrip()))
        end = found.start() + len(piece.rstrip())
        if piece.lstrip()[:1] in "״“":
            out.append(_Piece(start, end, True))
            continue
        length = _formula_length(words)
        if length and length == len(words):
            out.append(_Piece(start, end, False, "arc", "formula"))
        elif length > 1:
            # A formula of two words or more opens a clause that goes on, `אָמַר מָר
            # מִשָּׁעָה…`: the formula is the Gemara's and the rest the Tanna's. One word
            # alone, `תַּנָּא פָּתַח…`, is a subject, "the Tanna began", and opens nothing.
            cut = _after_words(text, found.start(), length)
            out.append(_Piece(start, cut, False, "arc", "formula"))
            rest = cut + (len(text[cut:end]) - len(text[cut:end].lstrip()))
            out.append(_Piece(rest, end, False))
        else:
            out.append(_Piece(start, end, False))
    return out


#: A segment the segment rule calls Aramaic, which is every segment not the Mishnah's.
_ARAMAIC = Tagged()


def clauses(
    text: str, *, segment: Tagged = _ARAMAIC, opened: bool = False, before: str = ""
) -> tuple[list[Clause], bool, str]:
    """Each clause of one segment's text and its language, and what the next segment
    inherits: whether a Tanna still has the floor, and the last language said for sure.

    `segment` is the segment's own tag (`tag`): a Mishnah is Hebrew to its last word.
    `text` is the text as the reader carries it, without markup; the offsets are into it.
    """
    pieces = _pieces(text)
    if segment.why == "mishnah":
        return [Clause(one.start, one.end, "he", "mishnah") for one in pieces], False, ""
    for one in pieces:
        if one.why == "formula":
            opened = True
            continue
        words = _clause_words(text[one.start : one.end])
        found = clause_evidence(words)
        if one.quote:
            # A verse, or the Mishnah's words, quoted: Hebrew, unless it says otherwise.
            if found.aramaic > found.hebrew:
                one.language, one.why = "arc", "quoted"
            else:
                one.language, one.why = "he", "quoted"
        elif found.hebrew and found.aramaic:
            one.language, one.why = "", "both"
        elif found.aramaic:
            one.language, one.why = "arc", "aramaic"
            opened = False
        elif found.hebrew:
            one.language, one.why = "he", "hebrew"
        elif _ETCETERA.search(unpointed(text[one.start : one.end])):
            one.language, one.why = "he", "mishnah-head"
        elif opened:
            one.language, one.why = "he", "tanna"
    # A clause with no word of either language's own takes its neighbours' language where
    # they agree: the one said last before it, in this segment or the one before, and the
    # first said after it in this segment. Where they differ it stays unsure. Quotations
    # and formulas are no neighbours: a verse is Hebrew in the middle of any Aramaic.
    sure = [
        at for at, one in enumerate(pieces) if one.language and one.why not in ("quoted", "formula")
    ]
    last = before
    out: list[Clause] = []
    for at, one in enumerate(pieces):
        if not one.language and one.why != "both":
            earlier = [pieces[i].language for i in sure if i < at]
            later = [pieces[i].language for i in sure if i > at]
            near = {earlier[-1] if earlier else last} | ({later[0]} if later else set())
            near.discard("")
            if len(near) == 1:
                one.language, one.why = near.pop(), "neighbours"
            else:
                one.why = "between" if near else "nothing"
        out.append(Clause(one.start, one.end, one.language, one.why))
    for at in sure:
        last = pieces[at].language
    return out, opened, last


def tag_clauses(
    texts: Sequence[str], segments: Sequence[Tagged], *, opened: bool = False
) -> list[list[Clause]]:
    """Each segment of an amud cut into clauses, in order, with what one segment says
    carried to the next."""
    out: list[list[Clause]] = []
    before = ""
    for text, segment in zip(texts, segments, strict=True):
        found, opened, before = clauses(text, segment=segment, opened=opened, before=before)
        out.append(found)
    return out
