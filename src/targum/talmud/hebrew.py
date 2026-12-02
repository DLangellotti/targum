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
