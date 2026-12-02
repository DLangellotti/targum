"""What a word of the Gemara means, in Rabbi Steinsaltz's own words (targum-internal#775).

David, 2026-12-01: the daf's Aramaic meanings are **Steinsaltz's bold literal spans, read
by rule and aligned to the Aramaic, plus a hand table for the commonest misses. No model
writes meanings.** Every meaning this module hands out is a span the William Davidson
Edition sets in bold, and `tests/test_talmud_meanings.py` pins that it is.

**How the edition marks it.** The English interleaves a literal translation, in bold,
with Steinsaltz's explanation, in roman: "<b>The Rabbis say:</b> The time for the
recitation of the evening Shema is <b>until midnight.</b>" Steinsaltz's Hebrew does the
same with the Gemara's own words in bold: "<b>וחכמים אומרים:</b> זמן קריאת שמע של ערבית
הוא <b>עד חצות</b> הלילה." So the Hebrew's bold runs are the Gemara's words in order, and
the English's bold runs are what they say.

**The rule, and why it is strict.** The two sides agree on how many bold runs a segment
has in only about a quarter of segments (Berakhot 2a–2b: 8 of 33), because English
reorders and splits what Aramaic says in one run ("מאי שנא דתני" is "what distinguishes …
teach"). Where they agree the runs pair in order; where they do not, nothing is paired,
because pairing out of order would give a word another word's meaning. And a meaning is
given to a word only where its Hebrew run is that one word: a run of several words has a
meaning as a phrase, not as each of its words, and a glossary is filed by word.

**The hand table** covers the commonest words the rule misses. Each line names the
segment and the bold English span it takes, and the test reads that span back out of the
edition: the table chooses which of Steinsaltz's words belong to a form, and writes none
of them. ling-arc reviews it.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from . import aramaic

_BOLD = re.compile(r"<b>(.*?)</b>", re.S)
_TAGS = re.compile(r"<[^>]+>")
_POINTS = re.compile(r"[֑-ׇ]")
_WORD = re.compile(r"[א-ת֑-ׇ׳״\"'״׳]+")
#: What is trimmed off a span's ends when it is filed as a meaning: the punctuation the
#: sentence it sat in gave it.
_EDGES = " \t\n,.;:?!\"'“”‘’()[]—–-"


@dataclass(frozen=True)
class Meaning:
    """One word's meaning, and where in the edition it was read."""

    #: The word as the Gemara writes it, pointed.
    form: str
    #: The bold English span, trimmed of the sentence's punctuation.
    english: str
    #: The segment it was read in, `Berakhot 2a:2`.
    ref: str
    #: "rule" where the alignment found it, "hand" where the hand table chose it.
    by: str


#: The commonest Gemara words on Berakhot 2a–2b the rule misses, each with the segment it
#: is read in and the words its meaning takes: a run of words inside one of that
#: segment's bold English spans, verbatim. Keyed by the form as `aramaic.key` folds it.
#: Chosen, not written: `tests/test_talmud_meanings.py` reads each run back out of its
#: span. Names are left to the card, which says a name is a name.
HAND: dict[str, tuple[str, str]] = {
    "תנא": ("Berakhot 2a:6", "tanna"),
    "ותו": ("Berakhot 2a:7", "And furthermore"),
    "משעה": ("Berakhot 2b:8", "From the time when"),
    "לאכול": ("Berakhot 2b:5", "to eat"),
    "כהנימ": ("Berakhot 2b:17", "priests"),
    "שהכהנימ": ("Berakhot 2a:12", "when the priests"),
    "בתרומתנ": ("Berakhot 2a:12", "of their teruma"),
    "הכוכבימ": ("Berakhot 2a:12", "the stars"),
    "צאת": ("Berakhot 2a:12", "the emergence"),
    "ביאת": ("Berakhot 2a:14", "setting"),
    "טהר": ("Berakhot 2a:14", "is pure"),
    "מינה": ("Berakhot 2b:12", "from this"),
    "עני": ("Berakhot 2b:7", "the poor person"),
    "דעני": ("Berakhot 2b:16", "poor person"),
    "וכהנ": ("Berakhot 2b:14", "the priest"),
    "נכנסינ": ("Berakhot 2b:8", "enter"),
    "ואי": ("Berakhot 2b:14", "if"),
    "ומאי": ("Berakhot 2b:1", "what"),
    "אדמ": ("Berakhot 2b:12", "people"),
    "אומר": ("Berakhot 2b:13", "says"),
    "בערבית": ("Berakhot 2b:8", "in the evening"),
    "לתני": ("Berakhot 2a:10", "should have taught"),
    "אימת": ("Berakhot 2a:12", "When"),
    "והדר": ("Berakhot 2a:11", "and then"),
}


def bold_spans(text: str) -> list[str]:
    """The runs an edition sets in bold, as plain text, in order."""
    return [html.unescape(_TAGS.sub("", found)).strip() for found in _BOLD.findall(text or "")]


def trimmed(span: str) -> str:
    return span.strip(_EDGES)


def _english_words(text: str) -> list[str]:
    return [word.strip(_EDGES) for word in text.split() if word.strip(_EDGES)]


def within(span: str, run: str) -> bool:
    """Whether `run` is a run of whole words inside `span`, punctuation aside."""
    inside, wanted = _english_words(span), _english_words(run)
    return any(inside[at : at + len(wanted)] == wanted for at in range(len(inside)))


def _balanced(hebrew_words: int, english_words: int) -> bool:
    """Whether a pair of runs could be one thing said twice. A run of one Aramaic word
    against seven English ones is two runs out of step, and so is everything after it."""
    return english_words <= 4 * hebrew_words + 1 and hebrew_words <= 3 * english_words + 1


def words(text: str) -> list[str]:
    """A segment's words as written, markup dropped, in order."""
    return _WORD.findall(html.unescape(_TAGS.sub("", text or "")))


def _folded(word: str) -> str:
    return aramaic.key(_POINTS.sub("", word))


def aligned(ref: str, gemara: str, steinsaltz: str, english: str) -> list[Meaning]:
    """One segment's words with a meaning by the rule: the two editions' bold runs pair
    in order where they are as many, and a Hebrew run of one word gives that word the
    English run's meaning, found in the Gemara at the place the runs have reached."""
    hebrew_runs = bold_spans(steinsaltz)
    english_runs = bold_spans(english)
    if not hebrew_runs or len(hebrew_runs) != len(english_runs):
        return []
    for run, said in zip(hebrew_runs, english_runs, strict=True):
        if not _balanced(len(words(run)), len(_english_words(said))):
            return []
    gemara_words = words(gemara)
    at = 0
    out: list[Meaning] = []
    for run, said in zip(hebrew_runs, english_runs, strict=True):
        run_words = [_folded(word) for word in words(run)]
        if not run_words:
            continue
        # The run's place in the Gemara, from where the last run ended: the runs are the
        # Gemara's words in order, so a run that is not found ahead is not this segment's
        # and nothing after it can be trusted.
        found = _find(gemara_words, run_words, at)
        if found is None:
            return out
        at = found + len(run_words)
        meaning = trimmed(said)
        if len(run_words) == 1 and meaning:
            out.append(Meaning(gemara_words[found], meaning, ref, "rule"))
    return out


def _find(haystack: list[str], needle: list[str], start: int) -> int | None:
    folded = [_folded(word) for word in haystack]
    for at in range(start, len(folded) - len(needle) + 1):
        if folded[at : at + len(needle)] == needle:
            return at
    return None


def meanings(segments: Iterable[tuple[str, str, str, str]]) -> dict[str, Meaning]:
    """Every word with a meaning, by its folded form: the rule's first, then the hand
    table's for the forms the rule left. `segments` are (ref, gemara, steinsaltz,
    english), each as Sefaria sends it, markup and all."""
    by_form: dict[str, Meaning] = {}
    english_of: dict[str, str] = {}
    gemara_of: dict[str, str] = {}
    for ref, gemara, steinsaltz, english in segments:
        english_of[ref] = english
        gemara_of[ref] = gemara
        for meaning in aligned(ref, gemara, steinsaltz, english):
            by_form.setdefault(_folded(meaning.form), meaning)
    for form, (ref, span) in HAND.items():
        if form in by_form or ref not in english_of:
            continue
        if not any(within(bold, span) for bold in bold_spans(english_of[ref])):
            continue
        written = next((word for word in words(gemara_of[ref]) if _folded(word) == form), form)
        by_form[form] = Meaning(written, span, ref, "hand")
    return by_form


def for_ref(ref: str) -> dict[str, Meaning]:
    """The meanings of an amud range as Sefaria holds it, `Berakhot 2a-2b`: the vocalized
    Gemara, Steinsaltz's Hebrew and the English, fetched and read side by side."""
    from ..ingest.fetch import sefaria

    def flat(text: Any) -> list[str]:
        if isinstance(text, str):
            return [text]
        out: list[str] = []
        for item in text or []:
            out.extend(flat(item))
        return out

    gemara = flat(sefaria._payload(ref, sefaria.ARAMAIC)["edition"]["text"])
    english = flat(sefaria._payload(ref, "en")["edition"]["text"])
    steinsaltz = flat(sefaria._payload(f"Steinsaltz on {ref}", "he")["edition"]["text"])
    refs = segment_refs(ref, gemara, sefaria)
    return meanings(zip(refs, gemara, steinsaltz, english, strict=False))


def segment_refs(ref: str, gemara: list[str], sefaria: Any) -> list[str]:
    """`Berakhot 2a:1` … for each segment of a range, as the document numbers them."""
    tractate = sefaria.tractate_of(ref)
    document = sefaria.document_from_payload(
        sefaria._payload(ref, sefaria.ARAMAIC), ref, sefaria.ARAMAIC
    )
    found = [block.ref for block in document.blocks if block.ref]
    return found if len(found) == len(gemara) else [f"{tractate} ?:{n}" for n in range(len(gemara))]


def glossed(tokens: Iterable[Any], by_form: Mapping[str, Meaning]) -> dict[str, str]:
    """Each token's glossary key with its meaning, where its form has one."""
    out: dict[str, str] = {}
    for token in tokens:
        meaning = by_form.get(_folded(getattr(token, "surface", "") or ""))
        if meaning is not None and token.glossed_as not in out:
            out[token.glossed_as] = meaning.english
    return out
