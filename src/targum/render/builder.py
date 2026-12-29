"""Turning artifacts into readable HTML.

The output is split into sections rather than written as one file. A full-length book
with several translations and, later, per-token annotation runs to tens of megabytes,
and a phone browser will not open it. Splitting is decided here, at the top of the
renderer, because it is not something that can be added later without a rewrite.
"""

from __future__ import annotations

import base64
import json
import math
import mimetypes
import os
import re
import shutil
from collections import Counter
from collections.abc import Callable, Collection, Mapping, Sequence
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from functools import cache, lru_cache, partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple
from urllib.parse import urlencode, urlparse

from jinja2 import Environment, FileSystemLoader, Template, pass_context
from jinja2.runtime import Context
from jinja2.utils import htmlsafe_json_dumps

if TYPE_CHECKING:  # imported for types only; the real import is inside each function,
    from ..catalogue import Entry, Rendering  # because catalogue imports nothing from here
    from ..weekly.models import Issue as WeeklyIssue
    from ..weekly.models import Level as WeeklyLevel
from markupsafe import Markup, escape

from ..annotate.base import (
    BAND_NAMES,
    KIND_COLUMN,
    LABEL_COLUMN,
    chips,
    entity_label,
    kind_of,
    method_label,
)
from ..annotate.gloss import from_klein
from ..annotate.model_lemma import antecedents_shown, tenses_apart
from ..annotate.pronounce import guessed, qatan
from ..correct import own_source
from ..licensing import changes_owed
from ..models import (
    Annotation,
    BlockKind,
    Document,
    Glossary,
    Segment,
    SegmentedDocument,
    Token,
    Translation,
    Vocalization,
    direction_for,
    is_biblical,
    is_withheld,
)
from ..paths import write_atomic
from ..translate.prompts import BESIDE, language_name
from ..vocalize import has_taamim, js_span, map_span, strip_nikkud, strip_taamim
from . import shape

# A section beyond this many segments is split again. Sized so a section stays under a
# megabyte once M4 adds per-token annotation.
MAX_SEGMENTS_PER_SECTION = 400
#: How many aspect partners a card names. OpenRussian lists сделать and поделать for
#: делать; the first is the pair a course teaches, and a third is a list.
PARTNERS = 2

TEMPLATES = Path(__file__).parent / "templates"
ASSETS = Path(__file__).parent / "assets"

# A run keeps its interior spaces, so "Magma Devs" isolates as one name rather than
# two words with a gap the bidi algorithm is free to reorder.
# The en dash is in the run: a range — a clock's 0:00–10:58, a year's 1897–1948 — is
# one thing to say, and split at the dash its halves are two isolates an RTL paragraph
# reorders, so every range read backwards.
# A mention and an address are one run too (targum-internal#159): a post's `@kan_news`
# split at its `@` and its `_` into isolates an RTL line reordered, and read "news_kan@".
_LATIN_RUN = re.compile(r"@?[A-Za-z0-9][A-Za-z0-9 .,:/'’&–_=?%#-]*[A-Za-z0-9/]|@?[A-Za-z0-9]")
# And a Hebrew run keeps its numbers and its inner punctuation (2026-09-14): stopped at
# a digit or a colon, "פרק 3 של ספר" was two isolates, and an LTR line laid the halves
# out left to right, so the phrase read in the wrong order. Only what cannot end a
# Hebrew phrase — a trailing full stop belongs to the English sentence around it — stays
# outside.
#: A number with its separators and nothing else — a score's 72-73, a clock's 0:00–10:58,
#: a year's 1897–1948. One isolate already keeps its halves in order; this keeps them on
#: one line, where a break after the dash laid "72-" at the end of one line of Hebrew and
#: "73" at the start of the next, read as ".73" (2026-11-04).
_ONE_NUMBER = re.compile(r"[0-9]+(?:[ .,:/–-][0-9]+)+")
_RTL_RUN = re.compile(r"[֐-׿؀-ۿ][֐-ۿ\s.,:;?!()'\"״׳־–0-9-]*[֐-׿؀-ۿ]|[֐-׿]")


@dataclass(slots=True)
class Section:
    number: int
    title: str
    segment_ids: list[str] = field(default_factory=list)
    #: Whether `title` is a chapter's label ("פרק א׳") standing for a heading that named
    #: the whole work again (`chapter_label`), so the bar says it beside the work.
    chapter: bool = False

    @property
    def filename(self) -> str:
        return f"sec-{self.number:04d}.html"


#: The address on the end of a ref: the "2:1" of "Ruth 2:1", the "1:3" of "Mishnah
#: Berakhot 1:3". Chapter and verse is how every learner of a Biblical text locates a
#: line, so it is the one part of a ref a link is allowed to name. A course book's line,
#: `L3:2`, is lesson and line the same way (`ingest/fetch/course.py`): the `L` is the
#: whole of what comes before it, so `Ruth L1:2` and `XL1:2` are still no address.
# An amud's line answers the same way, `2a:3` (targum-internal#775): the daf's lines are
# numbered by page and side, as Sefaria and every learner address them.
_VERSE_ADDRESS = re.compile(r"(?:^L?|\s)(\d+[ab]?):(\d+)$")


def verse_address(ref: str) -> str:
    """The "2:1" of "Ruth 2:1", or nothing where a ref does not end in one.

    Nothing rather than a guess: an imported recording's `:waiting` part, or a prose
    block with no ref at all, is not a place a link can point to, and a number drawn
    beside it would be a number that meant nothing.
    """
    found = _VERSE_ADDRESS.search(ref.strip())
    return f"{found[1]}:{found[2]}" if found else ""


def isolate(text: str, direction: str, lang: str = "") -> Markup:
    """Wrap opposite-direction runs in <bdi>.

    Without this, a year or a Latin name inside a Hebrew sentence drags its punctuation
    to the wrong end of the line. The browser's own bidi algorithm is correct and still
    produces this, because it has no way to know where the embedded run ends.

    `lang` names the language of the runs it wraps, where the caller knows it: a Hebrew
    word inside a Latin byline ("Omid Memarian, תרגם Gallia Hoz") was read with the
    page's English voice (design's #477 pass, polish 10).
    """
    pattern = _LATIN_RUN if direction == "rtl" else _RTL_RUN
    named = f' lang="{escape(lang)}"' if lang else ""
    parts: list[str] = []
    position = 0
    for match in pattern.finditer(text):
        parts.append(str(escape(text[position : match.start()])))
        whole = ' class="unbroken"' if _ONE_NUMBER.fullmatch(match.group()) else ""
        parts.append(f"<bdi{named}{whole}>{escape(match.group())}</bdi>")
        position = match.end()
    parts.append(str(escape(text[position:])))
    return Markup("".join(parts))


#: A letter of another alphabet, Latin or Cyrillic, and a Hebrew letter.
_FOREIGN_LETTER = re.compile(r"[A-Za-z\u00C0-\u024F\u0400-\u04FF]")
_HEBREW_LETTER = re.compile(r"[\u05D0-\u05EA\uFB1D-\uFB4F]")


def _foreign_letters_only(surface: str) -> bool:
    """Whether a token in a Hebrew-script text is written in another alphabet and none of
    its own: a Latin or Cyrillic name in a Hebrew line, never a number or a mark."""
    return bool(_FOREIGN_LETTER.search(surface)) and not _HEBREW_LETTER.search(surface)


def _lang_if_written(text: str, lang: str) -> Markup:
    """` lang="he"` on a run written in the text's own right-to-left script, and nothing on
    one that is not: a show, a presenter or a maker in a head may be either ("עושים
    פוליטיקה", "Yair Lapid"), and a Hebrew one under the page's `lang="en"` was read in
    the English voice (targum-internal#703, design.md §14.3)."""
    if not lang or not _RTL_RUN.search(text or ""):
        return Markup("")
    return Markup(f' lang="{escape(lang)}"')


def _dress(text: str, direction: str, cuts: list[shape.Cut] | None = None) -> Markup:
    """A line isolated as `isolate` does it, with the shape its edition gives it."""
    return shape.dress(text, direction, cuts, isolate)


# The version of the shape `embed_json` writes into `targum-data`, so a payload can say
# what it is to a reader that did not ship with it. Not `models.SCHEMA_VERSION`, which
# keys the cache and re-buys every translation when it moves: this one costs a local
# re-render and nothing else, because every targum carries its own copy of the reader.
# Bump it when a key changes meaning or moves, not when one is added — a reader ignores
# what it does not know. 1 is the first shape stamped at all; a payload without the key
# is older than that.
PAYLOAD_VERSION = 1


def embed_json(payload: object) -> Markup:
    r"""JSON safe to sit inside a <script> element.

    The HTML parser ends the element at the first "</script" it meets, even inside a
    JSON string, so a translation containing that sequence would break out into
    markup. Splitting every "</" across an escape closes the door; "<\/" is the same
    string once JSON-decoded.
    """
    return Markup(json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))


def split_sections(segmented: SegmentedDocument) -> list[Section]:
    """Break at top-level headings, at the lines a reader cut at, then on length."""
    sections: list[Section] = []
    current: Section | None = None
    has_body = False
    cuts = set(segmented.breaks)

    # A heading only opens a new section once the current one holds actual prose.
    # Otherwise a title, or a title and byline, would each become a section of its own.
    front_matter = {BlockKind.heading, BlockKind.byline}

    for segment in segmented.segments:
        starts_section = (
            (
                (segment.kind is BlockKind.heading and (segment.level or 1) <= 2)
                or segment.id in cuts
            )
            and current is not None
            and has_body
        )
        too_long = current is not None and len(current.segment_ids) >= MAX_SEGMENTS_PER_SECTION
        if current is None or starts_section or too_long:
            title = segment.text if segment.kind is BlockKind.heading else ""
            current = Section(number=len(sections) + 1, title=title)
            sections.append(current)
            has_body = False
        has_body = has_body or segment.kind not in front_matter
        if not current.title and segment.kind is BlockKind.heading:
            current.title = segment.text
        current.segment_ids.append(segment.id)

    by_id = {segment.id: segment for segment in segmented.segments}
    for section in sections:
        if not section.title:
            section.title = f"Part {section.number}"
        elif label := chapter_label(section, by_id, segmented.language):
            section.title, section.chapter = label, True
    return sections


def chapter_label(section: Section, by_id: Mapping[str, Segment], language: str) -> str:
    """ "פרק א׳" for a part whose heading is "<work> א׳" and whose verses are chapter 1.

    A numbered text from Sefaria heads each chapter with the whole work's name and the
    chapter's numeral ("משנה תורה, הלכות יסודי התורה א׳"), which said the work again on
    every row of the contents page and read in English like a volume number. The work is
    named once at the top; a part says which chapter it is (David, 2026-11-03, design.md
    §12). Only the label moves: the heading in the text, its words, its translation and
    every id are as they were, so nothing is annotated or bought again.

    The verses are the proof, not the heading's shape: a part is a chapter only where its
    first verse's ref is that chapter, so a daf ("ברכות ב."), an aliyah or a heading that
    happens to end in a letter keeps its own title. Said in the text's language, like the
    heading it stands for. Empty where it is not a chapter.
    """
    from ..ingest.fetch.sefaria import hebrew_numeral

    first = next(
        (by_id[sid].ref for sid in section.segment_ids if sid in by_id and by_id[sid].ref), ""
    )
    found = _VERSE_ADDRESS.search(first.strip())
    # An amud ("2a") is a page, not a chapter: the daf keeps its own heading.
    if not found or not found[1].isdigit():
        return ""
    number = int(found[1])
    numeral = hebrew_numeral(number)
    head, _, last = section.title.strip().rpartition(" ")
    if not head:
        return ""
    # With its marks or without them: "א׳" and "א" are the same chapter.
    if last.replace("׳", "").replace("״", "") == numeral.replace("׳", "").replace("״", ""):
        return f"פרק {numeral}"
    if last == str(number):
        return f"Глава {number}" if language.split("-")[0] == "ru" else f"Chapter {number}"
    return ""


#: What a learner reads in a minute. The library's own figure (`catalogue.Entry.minutes`),
#: repeated rather than imported because the catalogue is the private half and the reader
#: builds without it.
WORDS_A_MINUTE = 130


def reader_strings(translations: list[Translation]) -> dict[str, Any]:
    """`reader_strings_in` the language of the page's first rendering."""
    if not translations:
        return {}
    return reader_strings_in(translations[0].target_language)


def reader_strings_in(language: str) -> dict[str, Any]:
    """The reader's own sentences in the language its page is read in, for `reader.js`'s
    `t` and `tn` (targum-internal#184).

    The page's language is its first rendering's — the list is sorted so a rendering read
    beside the text never comes first — and English is the code's own, so it ships
    nothing. Only the `reader.` and `vocab.` keys, and only what it has filled:
    a key it has not is said in English by the script.
    """
    from ..strings import SOURCE, catalogue

    code = (language or SOURCE).split("-")[0].lower()
    if code == SOURCE:
        return {}
    # And the word card's own, which `vocab.js` says inside every reader.
    said = {
        key: text
        for key, text in catalogue(code).items()
        if key.startswith(("reader.", "vocab.", "playlist-menu.", "fault.", "offline."))
    }
    return {"strings": said, "stringsLanguage": code} if said else {}


def said_strings(translations: list[Translation]) -> dict[str, Any]:
    """`said_strings_in` the language of the page's first rendering."""
    if not translations:
        return {}
    return said_strings_in(translations[0].target_language)


def said_strings_in(language: str) -> dict[str, Any]:
    """The "as said" switch's own words in `language`, for `said.js` (targum-internal
    #266). Kept out of `reader_strings`, whose `reader.` keys every reader carries: a page
    written with the switch off must not carry a word more than it did."""
    from ..strings import SOURCE, catalogue

    code = (language or SOURCE).split("-")[0].lower()
    if code == SOURCE:
        return {}
    said = {key: text for key, text in catalogue(code).items() if key.startswith("said.")}
    return {"saidWords": said} if said else {}


def accent_rows(text: str, ref: str | None, bare: str) -> list[list[Any]]:
    """Each accented word of a verse as [bareStart, bareEnd, key, disjunctive].

    Read by `vocalize.trope`, so the card says what the tikkun would: the accent that
    rules the word, never meteg. Offsets are into the bare text, where the page's words
    keep theirs. Empty for a verse in the poetic books, whose accents are another system
    and would be named wrongly by the prose one, and for a pointed text whose letters are
    not the bare text's — a gap rather than a name under the wrong word.
    """
    from ..vocalize.trope import PoeticAccents, read

    here, to_bare = strip_nikkud(text)
    if here != bare:
        return []
    try:
        verse = read(text, ref or None)
    except PoeticAccents:
        return []
    return [
        [
            *js_span(bare, to_bare[word.start], to_bare[word.end]),
            word.accent.key,
            int(word.accent.disjunctive),
        ]
        for word in verse.words
        if word.accent is not None
    ]


def beside_words(
    translation: Translation, section: Section, by_id: Mapping[str, Segment]
) -> dict[str, Any]:
    """The words of a rendering read beside the text — Onkelos — so a word in it can be
    tapped like a word of the Hebrew (targum-internal#202).

    A table of its own, never merged into the page's `words`: the rendering is keyed by
    the Hebrew segment ids, so one table could not hold both, and its lemmas are Aramaic
    headwords that share spellings with Hebrew ones (מן, על, כל). Same row shape as the
    Hebrew's, offsets into the rendering's own bare text; meanings only from the hand
    table (`aramaic.sense`), never from the page's Hebrew glossaries. Read at render and
    kept nowhere: the Onkelos is already cut to the portion, and reading it is free.
    """
    from ..annotate import aramaic

    lemmas: list[str] = []
    heads: list[str | None] = []
    meanings: list[str] = []
    at: dict[tuple[str, str | None], int] = {}
    builts: list[str] = [""]
    built_at: dict[str, int] = {"": 0}
    words: dict[str, list[list[int]]] = {}
    for sid in section.segment_ids:
        text = translation.segments.get(sid, "")
        if not text:
            continue
        bare_text, _ = strip_nikkud(text)
        ref = by_id[sid].ref if sid in by_id else ""
        rows: list[list[int]] = []
        for token in aramaic.rendering_tokens(text, f"Onkelos {ref}" if ref else ""):
            word = (token.lemma, token.head)
            if word not in at:
                at[word] = len(lemmas)
                lemmas.append(token.lemma)
                heads.append(token.head)
                meanings.append(aramaic.sense(token.lexeme))
            if token.built and token.built not in built_at:
                built_at[token.built] = len(builts)
                builts.append(token.built)
            start, end = js_span(bare_text, token.start, token.end)
            rows.append(
                [
                    start,
                    end,
                    token.band,
                    1 if token.split else 0,
                    at[word],
                    0,
                    KIND_COLUMN.get(token.pos or "", 0),
                    built_at.get(token.built or "", 0),
                    0,
                ]
            )
        words[sid] = rows
    return {
        "language": translation.target_language,
        "words": words,
        "lemmas": lemmas,
        "heads": heads,
        "built": builts,
        **({"glosses": {"en": meanings}} if any(meanings) else {}),
    }


def commentary_beside_words(
    translation: Translation,
    section: Section,
    words: Annotation,
    glossaries: Mapping[str, Glossary] | None,
) -> dict[str, Any]:
    """The words of a commentary read beside the text in its own language — Rashi
    beside the Torah — so a word of it is tapped like a word of the Hebrew
    (targum-internal#414).

    The same table as Onkelos's (`beside_words`), with two differences. The words were
    read at build time, by the annotator the Hebrew has, and kept beside the rendering
    (`Build.annotate_commentaries`); so they are read here rather than worked out. And a
    word of Rashi is a Hebrew word, so its meaning is the one the page's own glossaries
    hold for it, in every language they hold, and it is kept in the reader's Hebrew list
    rather than one of its own.
    """
    lemmas: list[str] = []
    heads: list[str] = []
    at: dict[tuple[str, str], int] = {}
    builts: list[str] = [""]
    built_at: dict[str, int] = {"": 0}
    rows_by: dict[str, list[list[int]]] = {}
    for sid in section.segment_ids:
        text = translation.segments.get(sid, "")
        tokens = words.tokens.get(sid)
        if not text or not tokens:
            continue
        bare_text, to_bare = strip_nikkud(text)
        rows: list[list[int]] = []
        for token in tokens:
            if token.end > len(text):
                # Read from another edition's text: nothing here lines up with it.
                rows = []
                break
            word = (token.lemma, token.head)
            if word not in at:
                at[word] = len(lemmas)
                lemmas.append(token.lemma)
                heads.append(token.head)
            if token.built and token.built not in built_at:
                built_at[token.built] = len(builts)
                builts.append(token.built)
            start, end = js_span(bare_text, *map_span(token.start, token.end, to_bare))
            rows.append(
                [
                    start,
                    end,
                    token.band,
                    1 if token.split else 0,
                    at[word],
                    0,
                    kind_of(token.pos, token.entity),
                    built_at.get(token.built or "", 0),
                    0,
                ]
            )
        if rows:
            rows_by[sid] = rows
    forms = [head or lemma for lemma, head in zip(lemmas, heads, strict=True)]
    glosses = {
        code: filled
        for code, book in (glossaries or {}).items()
        if (filled := [book.entries.get(form, "") for form in forms]) and any(filled)
    }
    return {
        "language": translation.target_language,
        # Filed with the page's own words where the commentary is in the page's language
        # — Rashi beside the Torah: they are Hebrew words, as the verse's are. Beside the
        # daf's Aramaic, Rashi and Tosafot are Hebrew, filed in the Hebrew list under a
        # prefix of their own, the way Onkelos's Aramaic is beside the Torah
        # (targum-internal#775).
        "own": translation.target_language.split("-")[0]
        == translation.source_language.split("-")[0],
        "words": rows_by,
        "lemmas": lemmas,
        "heads": heads,
        "built": builts,
        **({"glosses": glosses} if glosses else {}),
    }


def section_word_counts(sections: list[Section], by_id: Mapping[str, Segment]) -> dict[int, int]:
    """Running words of the source in each section, by section number: the figure
    `section_minutes` divides, and the one a contents page says."""
    return {
        section.number: sum(
            len(by_id[sid].text.split()) for sid in section.segment_ids if sid in by_id
        )
        for section in sections
    }


def section_minutes(sections: list[Section], by_id: Mapping[str, Segment]) -> dict[int, int]:
    """How long each section takes to read, by section number.

    Running words of the source, the way the leyning counts them and the way the library
    turns them into minutes — one figure, so a chapter's estimate and its book's cannot
    disagree. Rounded up to a minute, because a section that says it takes no time is a
    section a reader cannot decide about.
    """
    return {
        section.number: max(
            1,
            round(
                sum(len(by_id[sid].text.split()) for sid in section.segment_ids if sid in by_id)
                / WORDS_A_MINUTE
            ),
        )
        for section in sections
    }


#: targum's own accounts, linked from the foot of every page in the app and every page a
#: stranger can reach (2026-09-27). The handle is the domain wherever plain "targum" was
#: taken. Only accounts that exist: a link to a page nobody made is worse than none.
SOCIAL: tuple[tuple[str, str], ...] = (
    # X cannot hold a dot, so the handle there is @targum_app rather than the domain.
    ("X", "https://x.com/targum_app"),
    ("Instagram", "https://www.instagram.com/targum.page/"),
    ("LinkedIn", "https://www.linkedin.com/company/targum-page/"),
)


def _plans_are_on() -> bool:
    from .. import plans

    return plans.on()


_STRINGS_AT = re.compile(r"window\.TARGUM_STRINGS\s*=\s*")
#: A catalogued sentence as a script asks for it: `t("key", ...)` or `tn("key", ...)`.
_CALLED = re.compile(r'\btn?\(\s*"([a-z0-9][a-z0-9._-]*)"')


def _with_called_strings(html: str) -> str:
    """A page whose scripts ask for a sentence its strings were not handed gets it.

    Each page is handed its words by key prefix (`script_strings`), less the `.page.` keys
    its template is assumed to have said. Scripts drifted from those lists: in Russian,
    /you showed "Learning" and every level in English, the chat's word table said WORD and
    MEANING, and the arrival's shelf named its kinds in English, with every one of those
    sentences in `ru.json` (QA 2026-10-11). So after a page is rendered, any key its own
    inlined scripts call, that its language has and its strings lack, is added. English
    pages carry no strings and are left alone."""
    at = _STRINGS_AT.search(html)
    if not at:
        return html
    try:
        given, end = json.JSONDecoder().raw_decode(html, at.end())
    except ValueError:
        return html
    code = given.get("language") if isinstance(given, dict) else None
    said = given.get("strings") if isinstance(given, dict) else None
    if not code or not isinstance(said, dict):
        return html
    from ..strings import CASED, catalogue, language_codes

    known = catalogue(code)
    missing = {
        key: known[key]
        # A desk page's scripts are files of their own since 2026-10-18, and a key they
        # call is still the page's to carry.
        for key in dict.fromkeys(_CALLED.findall(html + linked_scripts(html)))
        if key in known and key not in said
    }
    filled = {**given, "strings": {**said, **missing}}
    if any(CASED.search(text) for text in filled["strings"].values()):
        # A sentence that names a language in a case (targum-internal#524) needs the
        # forms, and the names the page fills it with mapped to their codes.
        filled["strings"].update(
            {key: text for key, text in known.items() if key.startswith("language-")}
        )
        filled["names"] = language_codes(code)
    if filled == given:
        return html
    return html[: at.end()] + str(htmlsafe_json_dumps(filled, sort_keys=True)) + html[end:]


class _Page(Template):
    """A template whose rendered page carries every sentence its scripts ask for."""

    def render(self, *args: Any, **kwargs: Any) -> str:
        if self.name in DESK_PAGES:
            kwargs.setdefault("linked_assets", True)
        html = _with_called_strings(super().render(*args, **kwargs))
        if self.name in PUBLIC_PAGES and kwargs.get("linked_assets", True):
            # Said on the page, so `first_visit` warms the public set and not the desk's.
            at = html.find("<html")
            end = html.find(">", at)
            if at >= 0 and end > at:
                html = f"{html[:end]} {PUBLIC_MARK}{html[end:]}"
        return html


def _environment() -> Environment:
    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        # Unconditionally, not select_autoescape: that helper matches on the final
        # extension, and these templates end in .j2, so it silently escaped nothing.
        # Every template renders text that can come from a fetched web page.
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.template_class = _Page
    env.filters["isolate"] = isolate
    env.filters["dress"] = _dress
    env.filters["lang_if_written"] = _lang_if_written
    env.globals["asset"] = _asset
    # A page's own files: by address on a desk page, inline everywhere else (`DESK_PAGES`).
    env.globals["script"] = _script
    env.globals["styles"] = _styles
    env.globals["data_uri"] = _data_uri
    # The faces likewise: a stylesheet by address on a desk page, a `<style>` elsewhere.
    env.globals["hebrew_face"] = _page_hebrew_face
    env.globals["hebrew_letters_face"] = _page_hebrew_letters_face
    env.globals["scripture_face"] = _page_scripture_face
    env.globals["chrome_face"] = _page_chrome_face
    env.globals["legal_is_public"] = legal_is_public
    # How far along each language is, for the menu's badge (design.md §12, 2026-10-12).
    env.globals["stage_table"] = _stage_table
    # The foot carries the way into Claude and ChatGPT, and only where there is one
    # to carry (design.md §12, 2026-09-24). A function rather than a value, like the
    # line above it, so a template cannot be rendered against a stale answer.
    env.globals["connector_is_open"] = _connector_is_open
    env.globals["social"] = SOCIAL
    env.globals["link_preview"] = _link_preview
    env.globals["link_preview_size"] = LINK_PREVIEW_SIZE
    # The foot offers the waitlist only while it takes an address, read at call time
    # for the reason `connector_is_open` is (design.md §12, 2026-09-28).
    env.globals["front_door_is_open"] = _front_door_is_open
    # And whether that door opens an account itself (design.md §12, "When the door is
    # open, every door says so", 2026-11-10): every template that draws the waitlist asks
    # it, and says Sign up where it said Join the waitlist.
    env.globals["door_is_open"] = _door_is_open
    # Where a gift goes (design.md §12, "Gifts keep targum free, and a gift unlocks
    # nothing", 2026-12-01): the foot and /about, never a reader. Empty draws nothing, read
    # at call time like the doors above.
    env.globals["donate_url"] = donate_url
    # And whether Continue with Google can stand beside that form (design.md §12, "Sign
    # in with Google goes live", 2026-11-14): only where this install has a client, read
    # at call time like the two above.
    env.globals["google_is_configured"] = _google_is_configured
    # The foot inside the app links the plans page only while plans are on (design.md
    # §12, "The plans page is the one place money shows", 2026-10-09).
    env.globals["plans_are_on"] = _plans_are_on
    # The English, for any template that says a catalogued sentence and is not told
    # another language; a reader's render passes its own (`page_words`).
    env.globals["t"] = page_words("en")
    # Which build drew the page, for what `fault.js` reports when the page breaks and
    # for Tell us (targum-internal#456, #457): "dev" anywhere but a stamped wheel.
    env.globals["build"] = _build
    return env


def _build() -> str:
    from ..about import build

    return build()


#: A run written in Hebrew letters (Hebrew, Yiddish, Aramaic in square script).
_HEBREW_LETTERS = re.compile(r"[\u0590-\u05ff\ufb1d-\ufb4f]")


def _page_language(language: str) -> str:
    """What a desk page's `<html lang>` says: the language its words are in, where the
    catalogue has that language, and English where they fell back to it."""
    from ..strings import SOURCE, languages

    code = (language or SOURCE).split("-")[0].lower()
    return code if code in languages() else SOURCE


#: Which companions wait off the page until a reader turns them on (targum-internal#414).
#: David, 2026-10-04: a new reader starts with the English, Onkelos and Rashi's Hebrew on,
#: the page a printed chumash is, and Rashi in English off. Each is one press away, and
#: the press is kept.
COMPANIONS_OFF: frozenset[str] = frozenset({"rashi-en"})


def _language_said(tag: str, chrome: str = "en") -> str:
    """A language's name as the reader's own words say it: "English" on a reader built
    in English, «Английский» on one built in Russian (QA, 2026-10-05). English is
    `language_name`, exactly as it was."""
    from ..strings import SOURCE, catalogue

    code = (chrome or SOURCE).split("-")[0].lower()
    if code != SOURCE:
        said = catalogue(code).get(f"language.{tag.split('-')[0].lower()}")
        if said:
            return said
    return language_name(tag)


#: The few words about a section's sound that the page assembles rather than says whole —
#: what the sound is ("the reading") and who made it ("Chanted by") — by their English,
#: which is what `Spoken` carries, to the keys that say them in another language (QA,
#: 2026-10-05). The name of the sound is said in the accusative, the case every sentence
#: it goes into wants in Russian: «Слушать чтение», «включить сцену».
_SOUND_WORDS = {
    "the reading": "reader.sound.the-reading",
    "the scene": "reader.sound.the-scene",
    "the recording": "reader.sound.the-recording",
    "the video": "reader.sound.the-video",
    "Read by": "reader.credit.read-by",
    "Chanted by": "reader.credit.chanted-by",
    "Video by": "reader.credit.video-by",
}


def _sound_said(english: str, chrome: str = "en") -> str:
    """One of `_SOUND_WORDS` in the reader's own language; English, and anything the table
    does not hold, exactly as it was."""
    from ..strings import SOURCE, catalogue

    code = (chrome or SOURCE).split("-")[0].lower()
    key = _SOUND_WORDS.get(english)
    if code == SOURCE or key is None:
        return english
    return catalogue(code).get(key) or english


def _companion_label(translation: Translation, source_language: str, chrome: str = "en") -> str:
    """What a companion's own switch says: "Onkelos", "Rashi", "Rashi · English" — and
    «Онкелос», «Раши», «Раши · английский» on a reader built in Russian.

    By the work rather than the language. Beside the verse a reader turns on a work —
    the targum, the commentary — and "Aramaic" names neither the targum nor which one.
    """
    from ..renderings import commentator
    from ..strings import SOURCE, catalogue

    code = (chrome or SOURCE).split("-")[0].lower()
    said = catalogue(code) if code != SOURCE else {}

    def work(name: str) -> str:
        return said.get(f"reader.companion.{name.lower()}") or name

    who = commentator(translation.name)
    if who:
        own = translation.target_language.split("-")[0] == source_language.split("-")[0]
        if own:
            return work(who)
        language = _language_said(translation.target_language, code)
        # Inside a name a language is lower case in Russian: «Раши · английский».
        return f"{work(who)} · {language if code == SOURCE else language.lower()}"
    named = translation.name or ""
    if "onkelos" in named.lower() or "אונקלוס" in named:
        return work("Onkelos")
    return _language_said(translation.target_language, code)


def is_daf(source: str, translations: list[Any]) -> bool:
    """Whether a text is read as the daf: an amud range of the Gemara in Aramaic, with
    Rashi or Tosafot beside it (targum-internal#775). The Talmud's story sets are amudim
    too, with only an English beside them, and stay a reader of lines."""
    from ..ingest.fetch.sefaria import tractate_of
    from ..renderings import commentator

    text = str(source or "")
    ref = text.removeprefix("sefaria:arc:")
    if not text.startswith("sefaria:arc:") or tractate_of(ref) is None:
        return False
    return any(commentator(getattr(t, "name", "")) in ("Rashi", "Tosafot") for t in translations)


def _commentary_named(name: str) -> bool:
    """Whether a rendering's name says it is a commentary — "Rashi on Genesis".

    The same shape `align.parallel` keys one by, and the reason the two agree is that
    they are asking the same question: a commentary is numbered by the book it comments
    on, and it is drawn as comments rather than as a line of prose.
    """
    import re

    return bool(re.match(r"^[A-Z][A-Za-z]+ on .+$", (name or "").strip()))


def _addressed_in(base: str, language: str) -> tuple[str, list[tuple[str, str]]]:
    """A public page's own address and the addresses of its other languages
    (targum-internal#188).

    `hreflang` needs a URL per language: a crawler cannot be told that two languages of a
    page exist unless each has one, and a page that serves both by `Accept-Language` at a
    single address reads as one page that keeps changing. So `?lang=` is the address, the
    way the front door's switcher already writes it.

    **Each language canonicals to itself.** Pointing the Russian page's canonical at the
    English one would say "index the English", which is the opposite of the point: the
    Russian would never be indexed and the card exists to have it indexed.

    English carries no `?lang=`, so every address already published stays exactly what it
    was and nothing that is indexed today moves.
    """
    from ..strings import SOURCE, languages

    if not base:
        return "", []

    def address(code: str) -> str:
        return base if code == SOURCE else f"{base}?lang={code}"

    alternates = [(code, address(code)) for code in languages()]
    # `x-default` is where a crawler sends somebody whose language is neither, and that
    # is the English: it is the one every other language falls back to already.
    alternates.append(("x-default", address(SOURCE)))
    return address(_page_language(language)), alternates


def _asked_for(language: str) -> str:
    """The language a public page carries on the front door's bar (`asked` in
    `_front_bar.html.j2`): none for English, whose addresses carry no `?lang=`."""
    code = _page_language(language)
    return "" if code == "en" else code


def page_words(language: str) -> Callable[..., Markup]:
    """A template's `t(key, English)` in `language` (targum-internal#184): that language's
    catalogue where it has the key, the English written in the template where not.

    Markup, not escaped: the text is the repository's own, and escaping it would turn an
    English apostrophe into an entity and change every page that has one. The catalogue
    test keeps these strings free of quotes and angle brackets, so one can stand in an
    attribute."""
    from ..strings import SOURCE, cased, catalogue

    code = (language or SOURCE).split("-")[0].lower()
    said = catalogue(code) if code != SOURCE else {}

    def t(key: str, english: str, **fill: object) -> Markup:
        # A blank is filled escaped, since what fills it can come from anywhere.
        if not fill:
            return Markup(said.get(key, english))
        # A language's name in the case the sentence asks for (targum-internal#524).
        text, filled = cased(said.get(key, english), code, fill)
        return Markup(text).format(**filled)

    return t


def page_counts(language: str) -> Callable[..., Markup]:
    """A template's `tn(key, n, one, other)`: a counted string in the right plural form.

    The scripts have had this since #184 through `Intl.PluralRules`; a server-rendered
    page had nothing, so anything counted was written in English word order with an
    English plural (targum-internal#348). Russian has three forms and the teens are the
    trap — 21 is `one` and 11 is `many` — so a page that guessed would read as broken
    rather than as foreign.

    The English written at the call is the fallback, the same promise `t` makes, and `{n}`
    is filled for free because every counted string wants it.
    """
    from ..strings import cased, counted

    def tn(key: str, n: int, one: str, other: str, **fill: object) -> Markup:
        said = counted(key, n, language, {"one": one, "other": other})
        text, filled = cased(said, language, fill)
        return Markup(text).format(n=n, **filled)

    return tn


#: What the scripts every desk page carries say: the charts, the language menu, the
#: notices bell, the account panel, the series the nav follows and the palette — and
#: the nav's own words, which the palette says again.
SHARED_SCRIPT_KEYS = (
    "charts.",
    "lang.",
    "building.",
    "account.",
    "follow.",
    "palette.",
    "nav.",
    # How a refusal is drawn, on every page (`fault.js`, design.md §12, 2026-10-09).
    "fault.",
    # Saving for offline, which every page with the bar carries (design.md §12, 2026-10-09).
    "offline.",
    # A text's one figure, said by `strings.js` on every desk page (targum-internal#716).
    "known.",
)


#: Every key `bring.js` says a word through, by prefix: the quote card's facts, its
#: progress and its refusals, and the credits line above the box. Handed to each page that
#: carries `bring.js`, so a Russian reader's card is not half English — the chat page
#: shipped only `bring.` and `t()` fell back for the rest (targum-internal#733).
#: `test_every_page_carrying_bring_js_ships_every_word_it_asks_for` keeps it whole.
BRING_STRINGS = (
    "bring.",
    "add.job.",
    "add.doubtful",
    "job.said.",
    "building.",
    "shelf.building.",
    "account.hours",
    "account.minutes",
)


def script_strings(language: str, *prefixes: str) -> dict[str, Any]:
    """What a desk page's `strings.js` is handed (targum-internal#184): the keys under
    `prefixes` that `language` has filled, less the `.page.` ones its template has already
    said, and nothing for English, whose words are written at every call. Every desk
    page's language menu and charts are said through it too, so their keys always ride."""
    from ..strings import SOURCE, catalogue

    code = (language or SOURCE).split("-")[0].lower()
    if code == SOURCE:
        return {}
    wanted = (*prefixes, *SHARED_SCRIPT_KEYS)
    said = {
        key: text
        for key, text in catalogue(code).items()
        if key.startswith(wanted) and ".page." not in key
    }
    return {"strings": said, "language": code} if said else {}


def _strip(name: str, text: str) -> str:
    """An asset with its comments taken out, for baking into a page.

    The comments in these files are for whoever reads them here, and a reader carries
    its whole stylesheet and script inlined — so every one of them is paid for again on
    every page, and a book of 151 chapters is 151 copies. Across the set they are 30% of
    what gets baked in: 129 kB a page before compression, and near a megabyte on disk
    per book. The source keeps them; the page does not need them.

    Whole lines only, and nothing is ever joined. Two things follow from that, and both
    are the reason this is thirty lines rather than a dependency:

    * A comment that opens a line cannot be inside a string, because no asset carries a
      template literal that spans a line — `test_render.py` holds that to be true rather
      than trusting it, since the day one appears this would quietly eat it.
    * Because every removal takes a whole line, nothing that stood on two lines ends up
      on one, so JavaScript's semicolon insertion sees exactly what it saw before.

    Trailing comments are left alone. Telling `//` in code from `//` inside a string or
    a regular expression needs a parser, and there are 78 bytes of them in the whole set.

    Each kept line loses its indentation too (targum-internal#670). The indentation is for
    whoever reads the source, like the comments, and it was 5.8 kB gzipped of what a word
    waits for on a portion page. It is safe for the reason above: leading space only means
    something inside a string that spans a line, and the same test holds that none does,
    nor any string continued with a backslash.
    """
    js = name.endswith(".js")
    kept: list[str] = []
    inside = False
    for line in text.splitlines():
        bare = line.strip()
        if inside:
            if "*/" not in bare:
                continue
            inside = False
            rest = line.split("*/", 1)[1]
            if rest.strip():
                kept.append(rest.lstrip())
            continue
        if not bare:
            continue
        if js and bare.startswith("//"):
            continue
        if bare.startswith("/*"):
            head = line.split("/*", 1)[1]
            if "*/" not in head:
                inside = True
                continue
            rest = head.split("*/", 1)[1]
            if rest.strip():
                kept.append(rest.lstrip())
            continue
        kept.append(line.lstrip())
    if inside:
        # Loud, because the alternative is a page missing the second half of its script.
        raise ValueError(f"{name}: a block comment is never closed")
    return "\n".join(kept) + "\n"


@cache
def _asset(name: str) -> Markup:
    """One stylesheet or script, ready to bake in.

    Cached like `_data_uri` and for the same reason: the same two files are asked for on
    every page of every section, and rewriting a book asks 151 times. The cost is that a
    running `targum serve` reads each asset once — editing one while it is up needs a
    restart to see it.
    """
    return Markup(_strip(name, (ASSETS / name).read_text(encoding="utf-8")))


@cache
def worker_script() -> str:
    """targum's worker as it is served from `/sw.js` (design.md §12, 2026-10-09): the one
    script that is a file of its own rather than baked into a page, because a worker is
    named by an address and cannot be inline."""
    return _strip("sw.js", (ASSETS / "sw.js").read_text(encoding="utf-8"))


# A desk page's own files, loaded by address and kept (design.md §11 and §12, "A desk page
# loads its files once and keeps them", 2026-10-18, targum-internal#484).
#
# Every page carried every stylesheet and script inline, which is what lets a reader open
# off a disk and fetch nothing. The desk paid for the same rule without needing it: home
# was 206 kB gzipped, nearly all of it the same files Library and Progress carry again, and
# nothing was kept between pages, so a phone on a slow line waited about two seconds for
# every page. A desk page is only ever served, so it now names its files under
# `/assets/<name>.<hash>.<ext>` and the browser keeps them for a year. The hash is of the
# file as served, so a changed file is a new address and nothing stale is ever kept.
#
# Everything else still carries its files inline: readers, contents pages, the series
# pages, a card in a host's frame, a printed page, and the one desk page a worker
# keeps for offline (Saved on this device), whose saved copy must open with nothing else
# in the cache. The public pages in front of the account joined the desk on 2026-10-28
# (`PUBLIC_PAGES`). A page is linked only when it is named here; one left out is inline.
ASSET_ROUTE = "/assets/"

#: The public pages in front of the account that load their files by address too:
#: the front door, a text's public page, About and the legal pages (targum-internal#549,
#: 2026-10-28; design.md §12, proposed). Each is only ever served, never opened off a disk
#: or kept by the worker, and a stranger who opens a second one paid for the faces and the
#: stylesheets again on every page: 65 to 122 kB of faces and up to 290 kB of CSS under
#: `no-store`. A first visit still gets each of them whole (`first_visit`).
#: The public Library and its kind pages (`shelf.html.j2`) joined them on 2026-10-29
#: (targum-internal#558): missed in #549, so it still carried 65 kB of faces and 119 kB of
#: CSS on every visit, the public page nearest §14's 1.5 s on a phone. How it works, the
#: credits, /connect signed out and /aliyah joined on 2026-11-13 (targum-internal#484):
#: missed the same way, they carried 67 to 96 kB of faces in `<head>`, and /how was over
#: 1.5 s on Slow 4G. None of them is opened off a disk, framed or kept by the worker.
PUBLIC_PAGES = frozenset(
    {
        "about.html.j2",
        "aliyah.html.j2",
        "connect.html.j2",
        "credits.html.j2",
        "how.html.j2",
        "landing.html.j2",
        "legal.html.j2",
        "shelf.html.j2",
        "text.html.j2",
    }
)

#: What a public page says on its `<html>`, so a first visit to it warms only the files
#: the public pages use (`public_files`), never the desk's whole set.
PUBLIC_MARK = 'data-files="public"'

#: The desk pages that load their files by address. Template names, so a page that is
#: not named keeps inlining.
DESK_PAGES = PUBLIC_PAGES | frozenset(
    {
        "add.html.j2",
        "chat.html.j2",
        "connect-desk.html.j2",
        "library.html.j2",
        "missing.html.j2",
        "plans.html.j2",
        "playlists.html.j2",
        "press.html.j2",
        "progress.html.j2",
        "set.html.j2",
        "signin.html.j2",
        "subscribe.html.j2",
        "subscription.html.j2",
        "tanakh.html.j2",
        "welcome.html.j2",
        "you.html.j2",
        "yours.html.j2",
    }
)

#: What a desk page still carries inline: `strings.js` is a few lines, and it is the one
#: every page's own TARGUM_STRINGS is read through, so it stays beside them.
CARRIED = frozenset({"strings.js"})

ASSET_KINDS = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}


def _faces() -> dict[str, Markup]:
    """The faces a page carries, as the stylesheets a desk page names instead (each is
    `@font-face` with the font inside it as a `data:` URI, so `font-src` is unchanged)."""
    return {
        "face-hebrew.css": _hebrew_face(),
        "face-hebrew-biblical.css": _hebrew_face(biblical=True),
        "face-hebrew-letters.css": _hebrew_letters_face(),
        "face-scripture.css": _scripture_face(),
        "face-chrome.css": _chrome_face(),
        "face-chrome-upright.css": _chrome_face(italic=False),
        "face-chrome-ru.css": _chrome_face(cyrillic=True),
        "face-chrome-upright-ru.css": _chrome_face(italic=False, cyrillic=True),
        # The Cyrillic cut alone, which the server puts in a reader written in another
        # language for a reader whose interface is Russian (`chromed`, 2026-11-03).
        "face-chrome-upright-cyrillic.css": _chrome_face(italic=False, cyrillic=True, latin=False),
    }


def carried_sheet(name: str) -> str:
    """A face as a page carries it, by its file's name: what the server puts in a reader
    for a reader whose interface needs a cut the page was written without (`chromed`).
    Nothing for a name that is not one of the faces."""
    return str(_faces().get(name, ""))


def carried_named(value: Mapping[str, Any]) -> str:
    """A piece a reader names rather than carries (`chromed.SHEET`, `chromed.WORDS`), as
    the page would carry it: a face, or the reader's script lines in a language."""
    from .chromed import SHEET, WORDS

    if value.get(SHEET):
        return carried_sheet(str(value[SHEET]))
    code = str(value.get(WORDS) or "")
    return str(
        embed_json(
            {**reader_strings_in(code), **(said_strings_in(code) if value.get("said") else {})}
        )
    )


@cache
def _asset_text(name: str) -> str:
    """One linkable file's text: an asset as baked, or a face without its `<style>`."""
    face = _faces().get(name)
    if face is not None:
        return str(face).removeprefix("<style>").removesuffix("</style>")
    return str(_asset(name))


@cache
def asset_address(name: str) -> str:
    """Where one asset is served, named by a hash of what is served there."""
    import hashlib

    digest = hashlib.sha256(_asset_text(name).encode("utf-8")).hexdigest()[:16]
    stem, _, kind = name.rpartition(".")
    return f"{ASSET_ROUTE}{stem}.{digest}.{kind}"


#: Files made rather than read: the Library's shelf data (`data_file`), by address.
#: Filled as pages are rendered, which `targum serve` does at start-up.
_GENERATED: dict[str, tuple[bytes, str, str]] = {}

#: Every address a desk page has named, in the order first named: what a page sent whole
#: fetches after it has loaded, so the next desk page finds them kept (`first_visit`).
_DESK_NAMED: dict[str, None] = {}


def _named(address: str) -> str:
    _DESK_NAMED.setdefault(address, None)
    return address


def asset_files() -> dict[str, tuple[bytes, str, str]]:
    """Every file a desk page may name, by its address: the bytes, their type and the
    asset they are. Read once, so `targum serve` answers from memory; an address that is
    not here is a 404. The worker is left out: it is served from the root, and only there
    (`worker_script`)."""
    return {**_read_files(), **_pictures(), **_GENERATED}


def asset_set() -> str:
    """One name for every file there is to keep, as they are now: what the kept-files
    cookie holds (design.md §12, 2026-10-19). Any file changing changes it, so a browser
    that kept the old ones is sent its next page whole and fetches the new ones."""
    import hashlib

    return hashlib.sha256("\n".join(sorted(asset_files())).encode("utf-8")).hexdigest()[:16]


#: The pictures a page served by the server wears (targum-internal#484): a series' head
#: photograph, the parasha's scroll and each cycle's manuscript. Folders under `assets/`.
PICTURE_FOLDERS = ("manuscripts", "scroll")


@cache
def _pictures() -> dict[str, tuple[bytes, str, str]]:
    """Every picture `picture_address` can name, by its address."""
    found: dict[str, tuple[bytes, str, str]] = {}
    for folder in PICTURE_FOLDERS:
        for path in sorted((ASSETS / folder).glob("*.jpg")):
            name = f"{folder}/{path.name}"
            found[picture_address(name)] = (path.read_bytes(), "image/jpeg", name)
    return found


@cache
def picture_address(name: str) -> str:
    """Where one of the pictures is served, named by a hash of its bytes, so it is kept
    for a year and a changed picture is a new address.

    It rode inside the page as a `data:` URI until 2026-10-22, in a `<style>` that holds
    the first paint until all of it has arrived: on /parasha 151 kB gzipped of a 305 kB
    page, the only page whose first paint came late (1.40 s on the phone profile,
    qa-claude's audit, #484). From our own origin it arrives after the page has drawn,
    and the reader still fetches nothing from anybody else's."""
    import hashlib

    path = ASSETS / name
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    stem, _, kind = path.name.rpartition(".")
    return f"{ASSET_ROUTE}{stem}.{digest}.{kind}"


@cache
def _read_files() -> dict[str, tuple[bytes, str, str]]:
    names = [
        path.name
        for path in sorted(ASSETS.iterdir())
        if path.suffix in ASSET_KINDS
        and path.is_file()
        and not path.name.startswith(".")
        and path.name != "sw.js"
    ]
    return {
        asset_address(name): (
            _asset_text(name).encode("utf-8"),
            ASSET_KINDS[name[name.rindex(".") :]],
            name,
        )
        for name in [*names, *_faces()]
    }


def _attributes(given: Mapping[str, Any]) -> str:
    return "".join(f' {key.replace("_", "-")}="{escape(value)}"' for key, value in given.items())


@pass_context
def _script(context: Context, name: str, **attributes: Any) -> Markup:
    """One script: named by address on a desk page, inline everywhere else. Either way
    it is a classic script that runs where it stands, so the order the page's scripts
    run in is the order they are written in."""
    said = _attributes(attributes)
    if context.get("linked_assets") and name not in CARRIED:
        return Markup(f'<script{said} src="{_named(asset_address(name))}"></script>')
    return Markup(f"<script{said}>") + _asset(name) + Markup("</script>")


def data_file(name: str, value: Any) -> str:
    """A page's data as a JSON file of its own, such as the Library's shelf: its address,
    named by the hash of what it says, so a browser keeps it until the data changes.

    It was a classic script the page ran where it stood until 2026-10-22, which a desk
    page sent whole (a first visit) carried inside it: 303 kB gzipped of a 479 kB Library,
    all of it in front of the first card (2.78 s on the phone profile, #484). The page
    now asks for it once it is up, beside what it asks the account, and never carries it."""
    import hashlib

    body = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    stem, _, kind = name.rpartition(".")
    address = f"{ASSET_ROUTE}{stem}.{hashlib.sha256(body).hexdigest()[:16]}.{kind}"
    _GENERATED[address] = (body, "application/json; charset=utf-8", name)
    # Named like the desk's files, so a page sent whole fetches it with them once it is
    # up, and the Library after it finds it kept.
    return _named(address)


@pass_context
def _styles(context: Context, *names: str) -> Markup:
    """Stylesheets, in order: one `<link>` each on a desk page, one `<style>` holding
    them all everywhere else. An empty name is skipped, so a template can leave one out
    with a condition."""
    wanted = [name for name in names if name]
    if context.get("linked_assets"):
        return Markup(
            "".join(
                f'<link rel="stylesheet" href="{_named(asset_address(name))}">' for name in wanted
            )
        )
    return Markup("<style>") + Markup("").join(_asset(name) for name in wanted) + Markup("</style>")


def _sheet(context: Context, name: str, inline: Markup) -> Markup:
    if context.get("linked_assets"):
        return Markup(f'<link rel="stylesheet" href="{_named(asset_address(name))}">')
    return inline


@pass_context
def _page_hebrew_face(context: Context, biblical: bool = False) -> Markup:
    name = "face-hebrew-biblical.css" if biblical else "face-hebrew.css"
    return _sheet(context, name, _hebrew_face(biblical))


@pass_context
def _page_hebrew_letters_face(context: Context) -> Markup:
    return _sheet(context, "face-hebrew-letters.css", _hebrew_letters_face())


@pass_context
def _page_scripture_face(context: Context) -> Markup:
    return _sheet(context, "face-scripture.css", _scripture_face())


@pass_context
def _page_chrome_face(context: Context, italic: bool = True) -> Markup:
    # A page rendered in Russian carries the Cyrillic subset beside the Latin one. A
    # reader's `page_language` is a piece put in per reader (`chromed`); the language it
    # is written in is `chrome_base`.
    written = context.get("chrome_base") or context.get("page_language") or ""
    cyrillic = str(written).split("-")[0] == "ru"
    name = ("face-chrome" if italic else "face-chrome-upright") + ("-ru" if cyrillic else "")
    return _sheet(context, f"{name}.css", _chrome_face(italic, cyrillic))


#: A script a page names by address.
_LINKED = re.compile(r'<script\b[^>]*\bsrc="(' + re.escape(ASSET_ROUTE) + r'[^"]+)"')


_FILE_TAG = re.compile(
    r'<script\b([^>]*?) src="(' + re.escape(ASSET_ROUTE) + r'[^"]+)"></script>'
    r'|<link rel="stylesheet" href="(' + re.escape(ASSET_ROUTE) + r'[^"]+)">'
)


def carried(html: str) -> str:
    """A desk page with every file it names put back inside it, in the same places: what
    the page runs and draws, read as one document (the checks read pages this way)."""
    files = asset_files()

    def inline(match: re.Match[str]) -> str:
        if match.group(2):
            return f"<script{match.group(1)}>{files[match.group(2)][0].decode()}</script>"
        return f"<style>{files[match.group(3)][0].decode()}</style>"

    return _FILE_TAG.sub(inline, html)


#: Where a page sent whole says it has fetched every file, so the browser is given the
#: kept-files cookie (design.md §12, 2026-10-19). Its query names the set it fetched.
KEPT_ROUTE = f"{ASSET_ROUTE}kept"

#: The languages a public page is drawn in, each with the faces of its own.
PUBLIC_LANGUAGES = ("en", "ru")


@cache
def public_files(language: str) -> tuple[str, ...]:
    """Every file the public pages name in `language`: their stylesheets, their scripts
    and the faces they wear, and nothing else (David, 2026-10-28, targum-internal#549).
    What a stranger's first public page warms, so nobody who has not signed in fetches
    the desk's scripts, the Library's catalogues or another language's faces. Read off
    the pages as drawn, so a page that starts naming another file adds it here."""
    from ..catalogue import Entry

    entry = Entry(
        id="public-files",
        title="רות",
        author="",
        language="he",
        source="",
        blurb="",
        words=1,
    )
    pages = [
        front_page(language),
        about_page(language),
        how_page(language),
        credits_page(language),
        connect_page(language),
        aliyah_page(language),
        text_page(entry, language=language),
        shelf_page(language=language),
        *(legal_page(which) for which in LEGAL),
    ]
    named = (address for html in pages for address in named_files(html))
    return tuple(sorted(dict.fromkeys(named)))


def _set_name(files: Any) -> str:
    import hashlib

    return hashlib.sha256("\n".join(sorted(files)).encode("utf-8")).hexdigest()[:16]


def public_set(language: str) -> str:
    """The name of one language's public set: what the public kept-files cookie holds."""
    return _set_name(("public", *public_files(language)))


def public_kept(value: str) -> frozenset[str] | None:
    """The files a public kept-files cookie vouches for, or None if it names no set this
    build has (an old build's, or nothing)."""
    for language in PUBLIC_LANGUAGES:
        if value and value == public_set(language):
            return frozenset(public_files(language))
    return None


def named_files(html: str | bytes) -> list[str]:
    """The files a page names under `/assets/`, in order."""
    text = html.decode("utf-8") if isinstance(html, bytes) else html
    return [match.group(2) or match.group(3) for match in _FILE_TAG.finditer(text)]


#: How long after `load` a page sent whole waits before it fetches the files, and how
#: many it asks for at once: late and few enough that what the page itself fetches once
#: it is up (the reader's words, the covers) is never queued behind them.
WARM_AFTER_MS = 1500
WARM_LANES = 3


#: A face's stylesheet, as a desk page names it: what a page sent whole puts on late.
_FACE_TAG = re.compile(
    r'<link rel="stylesheet" href="' + re.escape(ASSET_ROUTE) + r'face-[a-z-]+\.[0-9a-f]+\.css">'
)
#: The `<template>` they wait in, which `warm.js` looks for.
LATE_FACES = "late-faces"

_FILE_TAG_BYTES = re.compile(_FILE_TAG.pattern.encode("utf-8"))


def names_files(html: str | bytes) -> bool:
    """Whether a page names any file under `/assets/`: a desk page, linked."""
    if isinstance(html, bytes):
        return _FILE_TAG_BYTES.search(html) is not None
    return _FILE_TAG.search(html) is not None


def first_visit(html: str) -> str:
    """A desk page for a browser that has not kept its files: whole, as every page was
    before 2026-10-18, so nothing waits on a file. Once it has loaded, and a moment after,
    it fetches the files it carried and the desk's others, a few at a time and never
    ahead of anything the page asks for. When the last arrives it asks `KEPT_ROUTE`,
    which gives the browser the kept-files cookie, so the next desk page names its files
    by address and finds them kept. A page left before then has no cookie, and the next
    one is sent whole too (design.md §12, "A first visit gets the page whole")."""
    own = list(dict.fromkeys(named_files(html)))
    # A public page warms the public set in its own language and nothing more (David,
    # 2026-10-28, targum-internal#549): a stranger reading the privacy notice is not sent
    # the desk's scripts, the catalogues or the other language's faces. A desk page warms
    # the desk's whole set, as before.
    public = PUBLIC_MARK in html[: html.find(">", html.find("<html")) + 1]
    if public:
        language = "ru" if re.search(r'<html[^>]*\blang="ru', html) else "en"
        pool: Any = public_files(language)
        kept = public_set(language)
    else:
        # The desk's set, and a served reader's files with it (2026-10-29): a reader is
        # opened from the desk, and finds them kept.
        pool, kept = {**_DESK_NAMED, **dict.fromkeys(reader_files())}, asset_set()
    files = [*own, *(address for address in pool if address not in own)]
    # The faces are not carried in place: about 67 kB gzipped that stood in front of the
    # page's own script and, on the Library, of its shelf (#484). They wait at the foot in
    # an inert `<template>`, which nothing fetches, and `warm.js` puts them on once the
    # page is up: at `load`, or where the page asks (`TARGUM_FACES_AFTER`), once it has
    # drawn. Until then the page wears the platform's face (design.md §12, 2026-10-23).
    faces = "".join(match.group(0) for match in _FACE_TAG.finditer(html))
    html = _FACE_TAG.sub("", html)
    said = _attributes(
        {
            "data_files": json.dumps(files),
            "data_kept": f"{KEPT_ROUTE}?set={kept}",
            "data_after": WARM_AFTER_MS,
            "data_lanes": WARM_LANES,
        }
    )
    tag = f"<script{said}>{_asset('warm.js')}</script>"
    if faces:
        tag = f'<template id="{LATE_FACES}">{faces}</template>' + tag
    whole = carried(html)
    at = whole.rfind("</body>")
    return whole[:at] + tag + whole[at:] if at >= 0 else whole + tag


# A served reader names its files (design.md §12, "A served reader loads its files once",
# 2026-10-29, targum-internal#559; approved by David). A reader on disk is whole and stays
# whole: it is what opens off a disk, what a save keeps for offline and what a download
# hands over, and it fetches nothing. Opened on targum.page it was the same 156 to 332 kB
# gzipped on every open, the faces and the stylesheets and the scripts each time, under
# `no-store`. So the server hands a browser opening one (a navigation) the same page with
# every block that is one of today's files put back as its address, and the browser keeps
# them like a desk page's. A block that is not exactly one of today's files (a reader
# built before a file changed) stays where it is, so a stale reader still works.

_INLINE_BLOCK = re.compile(r"<(script|style)\b([^>]*)>(.*?)</\1>", re.S)
#: How much of a file's text opens its entry in `_by_opening`.
_OPENING = 160


@cache
def _by_opening() -> tuple[dict[str, str], dict[str, list[tuple[str, str]]]]:
    """Today's files by their whole text (scripts), and the stylesheets by how they open:
    a reader's `<style>` holds several sheets end to end, so it is split by finding which
    sheet each stretch begins with."""
    scripts: dict[str, str] = {}
    sheets: dict[str, list[tuple[str, str]]] = {}
    for address, (body, kind, name) in asset_files().items():
        if not kind.startswith(("text/javascript", "text/css")):
            continue
        text = body.decode("utf-8")
        # What a desk page carries inline (`CARRIED`) a served reader carries too.
        if not text or name in CARRIED:
            continue
        if kind.startswith("text/javascript"):
            scripts.setdefault(text, address)
        elif kind.startswith("text/css"):
            sheets.setdefault(text[:_OPENING], []).append((text, address))
    for found in sheets.values():
        # The longest first, so a sheet that begins another is never taken for it.
        found.sort(key=lambda one: -len(one[0]))
    return scripts, sheets


def _split_sheets(body: str) -> list[str] | None:
    """The addresses of the sheets a `<style>` holds end to end, or None if any of it is
    not one of today's files."""
    _, sheets = _by_opening()
    at, found = 0, []
    while at < len(body):
        for text, address in sheets.get(body[at : at + _OPENING], ()):
            if body.startswith(text, at):
                found.append(address)
                at += len(text)
                break
        else:
            return None
    return found


@cache
def reader_files() -> tuple[str, ...]:
    """The addresses of the files a served reader names (`served_reader`), read off its
    template: every `styles(...)` and `script(...)` in it and the faces it may wear. What
    a desk page sent whole warms besides its own, so the first reader opened after it
    finds them kept."""
    template = (TEMPLATES / "reader.html.j2").read_text(encoding="utf-8")
    names = [
        name
        for call in re.findall(r"\{\{\s*(?:styles|script)\(([^)]*)\)", template)
        for name in re.findall(r"'([^']+\.(?:css|js))'", call)
    ]
    names += [
        "face-hebrew.css",
        "face-hebrew-biblical.css",
        "face-chrome-upright.css",
        "face-chrome-upright-cyrillic.css",
    ]
    held = {name for _, _, name in asset_files().values()}
    return tuple(
        asset_address(name) for name in dict.fromkeys(names) if name in held and name not in CARRIED
    )


def served_reader(html: str) -> str:
    """A reader as the server hands it to a browser opening it: each block that is one of
    today's files named by its address instead, everything else as written. `carried`
    puts them back, so `carried(served_reader(page)) == page` for a reader built today."""
    scripts, _ = _by_opening()

    def name(match: re.Match[str]) -> str:
        tag, attributes, body = match.group(1), match.group(2), match.group(3)
        if tag == "script":
            if "src=" in attributes or "type=" in attributes:
                return match.group(0)
            address = scripts.get(body)
            if address is None:
                return match.group(0)
            return f'<script{attributes} src="{_named(address)}"></script>'
        if attributes.strip() or not body:
            return match.group(0)
        addresses = _split_sheets(body)
        if not addresses:
            return match.group(0)
        return "".join(f'<link rel="stylesheet" href="{_named(one)}">' for one in addresses)

    return _INLINE_BLOCK.sub(name, html)


def linked_scripts(html: str) -> str:
    """The scripts a page names under `/assets/`, as their text, in order — what the page
    runs that is not written in it."""
    files = asset_files()
    return "".join(
        files[address][0].decode("utf-8") for address in _LINKED.findall(html) if address in files
    )


# The Hebrew faces, one per register, and why they are in the page rather than named.
#
# The stack asked for "Frank Ruhl CLM" and "Taamey Frank CLM" and never got either: they
# are not on a stock machine, so every reader fell through to New Peninim MT — which has
# no accents at all, nor meteg, paseq, sof pasuq or qamats qatan. That was invisible while
# the Tanakh arrived stripped of its accents. The moment it did not, every letter carrying
# one was borrowed from whatever font the browser could find, and Safari substitutes the
# whole cluster, so the letter changed size too. A font a page merely asks for is a font
# some readers do not have; the only fix is to carry it.
#
# Two faces because the shelves read differently: Taamey Frank CLM is cut for pointed and
# accented scripture, and its accents are designed rather than tolerated — and its letters
# hold one size, which Taamey Ashkenaz beside it in the same collection does not: its shin,
# mem and final mem draw visibly larger than their neighbours, which on a page of verses
# reads as broken text.
#
# The modern face was Frank Ruhl Libre until 2026-09-17 — a serif, chosen so a Hebrew
# column and the Latin one beside it would read as one document. It is a sans now, and
# design.md §12 (2026-09-17) records why: the first stranger to read a modern scene here
# said the face was "too much like these hard to read Torah fonts they always use", and
# from the Israeli side serif Hebrew is the siddur and the Orthodox publisher's shelf,
# which §1 names as a position targum avoids. Everyday Hebrew is sans. The old argument
# was overridden rather than refuted, and the entry says so.
#
# Licences, and check before swapping any of these: Taamey Frank CLM is Yoram Gnat's, GPL
# with the font-embedding exception that says a document carrying the font is not itself
# covered — which is exactly what a reader is. The exception is per author and not per
# project: Taamey David CLM sits in the same collection and does not carry it, because
# its glyphs are Maxim Iorsh's. Noto Sans Hebrew is SIL OFL 1.1, which permits embedding
# outright, as Frank Ruhl Libre's OFL did before it.
BIBLICAL_FACE = ("Taamey Frank CLM", "fonts/TaameyFrankCLM-Medium.woff2")
MODERN_FACE = ("Noto Sans Hebrew", "fonts/NotoSansHebrew-Regular.woff2")
#: The letters, the geresh and the plus at 600, for Your Progress's level letter (design.md
#: §12, "Your level, v3", 2026-10-29): a second face of the modern family at that weight,
#: so the letter is drawn in a real 600 and never a synthesised bold. 2.8 kB, cut by
#: `scripts/hebrew_letter_face.py`.
#: No `unicode-range`: the 600 is only ever asked of a letter, its geresh and its plus.
LETTERS_600 = "fonts/NotoSansHebrew-Letters600.woff2"

# What a page falls back through if it somehow carries no face of its own. Kept in step
# with `--reading-hebrew` in reader.css.
_FALLBACK = '"Taamey Frank CLM", "Frank Ruhl CLM", "SBL Hebrew", "New Peninim MT", David, serif'


def _language_names(language: str = "en") -> list[tuple[str, str]]:
    """Every language a page may have to name: offered, learned or read into — named in
    `language`, where its catalogue names them (targum-internal#184).

    `OFFERED` alone left Aramaic and Yiddish out, and the language menu called them
    "ARC" and "YI" (2026-09-14).
    """
    from ..strings import SOURCE, catalogue
    from ..translate.prompts import INTO, OFFERED, READING, language_name

    code_ = (language or SOURCE).split("-")[0].lower()
    said = catalogue(code_) if code_ != SOURCE else {}
    codes = dict.fromkeys([*OFFERED, *(code for code, _ in READING), *(code for code, _ in INTO)])
    return [(code, said.get(f"language.{code}") or language_name(code)) for code in codes]


@cache
def _hebrew_face(biblical: bool = False) -> Markup:
    """The page's own Hebrew face, carried rather than hoped for.

    Emitted per page instead of from the stylesheet because a page needs one of the two
    and paying for both would double the cost of the thing for no reader's benefit.
    """
    # `block`, not `swap`: the face is in the page, so there is nothing to wait for and
    # nothing to gain from painting a fallback first — and a fallback that is painted is
    # a fallback the page gets measured in. reader.js measures again when the font
    # arrives; this is what keeps there being nothing to measure twice.
    family, file = BIBLICAL_FACE if biblical else MODERN_FACE
    return Markup(
        "<style>"
        f'@font-face{{font-family:"{family}";'
        f'src:url({_data_uri(file)}) format("woff2");font-display:block}}'
        f':root{{--reading-hebrew:"{family}", {_FALLBACK}}}'
        "</style>"
    )


@cache
def _hebrew_letters_face() -> Markup:
    """The modern face's letters at 600, beside the Regular `_hebrew_face` carries."""
    family = MODERN_FACE[0]
    return Markup(
        "<style>"
        f'@font-face{{font-family:"{family}";font-weight:600;font-style:normal;'
        f'src:url({_data_uri(LETTERS_600)}) format("woff2");font-display:block}}'
        "</style>"
    )


@cache
def _scripture_face() -> Markup:
    """The accented face, beside the modern one, for a page that shows both.

    `_hebrew_face` carries one or the other, because a reader is one text and wants one.
    The front door is not one text: it shows a recipe and Genesis on the same scroll, and
    with only the modern face every ta'am in the Torah demo drew as a box (2026-09-16).
    28 KB, and it names its own token so nothing but scripture pays it any attention.
    """
    family, file = BIBLICAL_FACE
    return Markup(
        "<style>"
        f'@font-face{{font-family:"{family}";'
        f'src:url({_data_uri(file)}) format("woff2");font-display:block}}'
        f':root{{--scripture:"{family}", {_FALLBACK}}}'
        "</style>"
    )


#: The chrome's own face (design.md §13, 2026-09-11): Source Sans 3, Adobe's, under the
#: OFL, the variable Latin cut from Google Fonts and its italic. Carried in the page like
#: the Hebrew faces, because a page fetches nothing and one that merely named the face
#: would get whatever the machine has, which is the wall of text §12 records. Chrome
#: pages carry both cuts; a reader carries the upright, for its menus (2026-10-09).
CHROME_FACE = ("Source Sans 3", "fonts/SourceSans3.woff2", "fonts/SourceSans3-Italic.woff2")
#: Its Cyrillic subset (design.md §13, "Russian is carried too", 2026-10-21;
#: targum-internal#476, B1), carried only on a page in Russian, as a second face of the
#: same family whose range is the Cyrillic block: the Latin still comes from the Latin
#: file, and a page in English pays nothing. `scripts/cyrillic_face.py` cuts both.
CHROME_CYRILLIC = ("fonts/SourceSans3-Cyrillic.woff2", "fonts/SourceSans3-Cyrillic-Italic.woff2")
CYRILLIC_RANGE = "U+0400-04FF,U+2011,U+2116"


@cache
def _chrome_face(italic: bool = True, cyrillic: bool = False, latin: bool = True) -> Markup:
    """The chrome's face, in the page. `--chrome` in reader.css names it with its
    fallbacks; this is what makes the name true.

    A reader carries the upright cut alone (`italic=False`): its menus speak in the
    chrome's face since 2026-10-09 (design.md §12, "The reader's menus are the board's"),
    and nothing in them is set in italic, so the second thirty kilobytes would ride in
    every section of every book for nothing."""
    family, upright, slanted = CHROME_FACE
    faces = (
        f'@font-face{{font-family:"{family}";font-weight:200 900;font-style:normal;'
        f'src:url({_data_uri(upright)}) format("woff2");font-display:block}}'
        if latin
        else ""
    )
    if italic and latin:
        faces += (
            f'@font-face{{font-family:"{family}";font-weight:200 900;font-style:italic;'
            f'src:url({_data_uri(slanted)}) format("woff2");font-display:block}}'
        )
    if cyrillic:
        cyr_upright, cyr_slanted = CHROME_CYRILLIC
        faces += (
            f'@font-face{{font-family:"{family}";font-weight:200 900;font-style:normal;'
            f'src:url({_data_uri(cyr_upright)}) format("woff2");font-display:block;'
            f"unicode-range:{CYRILLIC_RANGE}}}"
        )
        if italic:
            faces += (
                f'@font-face{{font-family:"{family}";font-weight:200 900;font-style:italic;'
                f'src:url({_data_uri(cyr_slanted)}) format("woff2");font-display:block;'
                f"unicode-range:{CYRILLIC_RANGE}}}"
            )
    return Markup(f"<style>{faces}</style>")


@cache
def _data_uri(name: str) -> str:
    """An asset as a `data:` URI, for the places only a URL will do.

    A built reader is one file in a folder of its own — there is nowhere to put a
    sibling icon and nothing serving it, so the icons ride inside the page. They are
    small enough (the whole set is under 3 kB) not to matter beside the inlined CSS.
    Cached because the same three icons are asked for on every page of every section.
    """
    path = ASSETS / name
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if mime == "image/svg+xml":
        mime += ";charset=utf-8"
    # Not every machine's mimetypes knows woff2, and a font served as octet-stream is a
    # font some browsers decline to use.
    if path.suffix == ".woff2":
        mime = "font/woff2"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


class Spoken(NamedTuple):
    """The sound of one section: who says each line, where each line is, and the file.

    `credit` and `licence` are not decoration. A dialogue is ours and needs neither; a
    recording is somebody else's reading, used under a licence that requires them to be
    named, and the page carries the naming because a credit kept in a spreadsheet is one
    the person listening never sees.
    """

    speakers: dict[str, str]
    spans: dict[str, list[float]]
    audio: str
    credit: str = ""
    licence: str = ""
    licence_url: str = ""
    #: What the page calls this sound, in the one place a reader reads it: "Listen to the
    #: scene", "play the reading". A dialogue is a scene and a recorded book is a reading,
    #: and calling a chapter of Ruth a scene is the kind of wrong word a reader notices
    #: and nothing else does.
    label: str = "the scene"
    #: Per segment, each written word's clock — [charStart, charEnd, start, end] — for
    #: the card's own ear. Everywhere else the card simply offers no sound, the way the
    #: phrase chip asks only where the page can.
    #:
    #: Only `_imported`, `_read_along` and `_read_aloud` fill this, and not because the
    #: other branches forgot: a word clock exists only where something timed the audio
    #: word by word. ASR returns word timings for an upload, `recording.attach` runs the
    #: forced aligner over a LibriVox reading, and `parasha.leyning` over the chanted
    #: Torah, whose word clocks are kept since 2026-09-28 (targum-internal#329) — a
    #: scripture recording attached before then was cut on verses and still has none. A
    #: dialogue's turns come back from the voice with turn boundaries and nothing finer,
    #: and the weekly is read straight through, so `_scene` and `_read_through` have
    #: nothing to put here. Giving the library's readers a card that speaks is a data
    #: pass, not an argument.
    words: dict[str, list[list[float]]] = {}
    #: The part's video cut on disk, or "". Never a data URI: the one file too heavy to
    #: inline rides beside the reader instead — `render()` copies it and writes the
    #: relative address the page carries.
    video: str = ""
    #: Where the video lives, when it lives somewhere: the canonical YouTube address
    #: for an import fetched from there, and "" for everything else. An uploaded file
    #: has no home — the sidecar is the video and possession is the whole of ownership
    #: — so the page must not offer to open one. Only `_imported` fills this.
    home: str = ""
    #: Seconds into the whole recording at which this part's file begins. The spans
    #: are into the part's own cut, and a link home has to say where in the whole
    #: video a line is — so the two are added at the click. Only meaningful with a home.
    offset: float = 0.0
    #: How the credit line names what was done: "Read by" for a reading, "Video by" for
    #: a lecture somebody filmed. The same argument `label` makes about the control —
    #: a chapter of Ruth is not a scene, and a Khan Academy lecture was not read aloud
    #: by anybody. Only ever seen where `credit` is set, so a dialogue keeps its default
    #: and shows nothing.
    credited: str = "Read by"
    #: The video cut's shape as a player draws it, `[width, height]`, or `[]`. What lets
    #: the page stand an upright film upright before the film has loaded.
    frame: list[int] = []
    #: Which of a section's readings this is, where it has two (targum-internal#412):
    #: "chanted" for the leyning and "spoken" for the book read aloud. The key the switch
    #: and the reader's kept choice go by; "" for the one reading every other text has.
    voice: str = ""
    #: Whether `audio` is a file on this disk rather than a data URI. `render()` copies
    #: it beside the reader and writes the relative address in its place — the video's
    #: arrangement, for a portion's pages, which carried their chanting inlined at three
    #: megabytes an aliyah before they carried two readings.
    beside: bool = False


SILENT = Spoken({}, {}, "")


#: Set while `on_disk` asks: `_inlined` then names the file rather than reading it in.
_NAMED: ContextVar[bool] = ContextVar("named", default=False)


def _inlined(path: Path) -> str:
    """An audio file as a data URI, or "" where it is not there.

    In the page rather than beside it, because a reader fetches nothing — the rule that
    decides the fonts and the icons decides this too. Under `on_disk`, the path instead.
    """
    if not path.exists():
        return ""
    if _NAMED.get():
        return str(path)
    mime = mimetypes.guess_type(path.name)[0] or "audio/mpeg"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def _word_clocks(
    spoken: Spoken, bare: Mapping[str, str], to_bare: Mapping[str, list[int]]
) -> dict[str, list[list[Any]]]:
    """A reading's word clocks with their char offsets mapped into the bare text, like
    every token row, so the card can find the sound under a tapped word by overlap."""
    return {
        sid: [
            [*js_span(bare[sid], *map_span(int(cs), int(ce), to_bare[sid])), s, e]
            for cs, ce, s, e in rows
        ]
        for sid, rows in spoken.words.items()
        if sid in to_bare
    }


def _copy_beside(source: Path, sidecar: Path) -> None:
    """A file put beside the reader, unless the copy already there is this file."""
    # Size and mtime both: a re-transcoded part of identical size is still a
    # different file, and copy2 carries the mtime over so the pair agree.
    fresh = sidecar.is_file() and (
        sidecar.stat().st_size == source.stat().st_size
        and sidecar.stat().st_mtime >= source.stat().st_mtime
    )
    if fresh:
        return
    # Copied beside and renamed over, never written in place: a hosted rebuild runs
    # while somebody may be streaming this very file, and a rename leaves their open
    # handle on the old bytes — the same move write_atomic makes for the same reason.
    sidecar.parent.mkdir(parents=True, exist_ok=True)
    passing = sidecar.with_name(sidecar.name + ".part")
    passing.unlink(missing_ok=True)
    # A second name for the same bytes where the disk allows it (2026-12-29): the copy
    # beside the reader was a full second copy of every part, 6.4 GB of one account's
    # 24. A link costs nothing, and a part re-cut later is a new file renamed over the
    # old, so the link keeps the old bytes until this check finds it stale and links
    # again. Another disk, or one without links, still gets a copy.
    try:
        os.link(source, passing)
    except OSError:
        shutil.copy2(source, passing)
    os.replace(passing, sidecar)


def _carried(spoken: Spoken, out_dir: Path, number: int) -> Spoken:
    """A reading named on this disk, copied into `audio/` and named by where it now is.

    Named by the reading and the section, so the chanting and the plain reading of one
    aliyah never share a name, and a relative address, so a folder that travels to a
    disk keeps its sound and the page still fetches nothing from any network.
    """
    if not spoken.beside:
        return spoken
    source = Path(spoken.audio)
    if not source.is_file():
        return SILENT
    name = f"{spoken.voice or 'reading'}-{number:04d}{source.suffix.lower() or '.mp3'}"
    _copy_beside(source, out_dir / "audio" / name)
    return spoken._replace(audio=f"audio/{name}", beside=False)


def _scene(document: Document, segments: list[Segment]) -> Spoken:
    """A dialogue: written here, voiced here, so the audio and the text are one thing."""
    from ..dialogue import index as dialogue_index

    try:
        scene = dialogue_index.load(document.source.split(":", 1)[1])
    except Exception:  # noqa: BLE001 - a missing scene must not stop a rebuild
        return SILENT
    by_block = {f"b{n:04d}": turn for n, turn in enumerate(scene.turns)}
    speakers: dict[str, str] = {}
    spans: dict[str, list[float]] = {}
    for segment in segments:
        turn = by_block.get(segment.block_id)
        if turn is None:
            continue
        speakers[segment.id] = getattr(scene.cast, turn.who).name or turn.who
        # Asked of the two values rather than through `Turn.voiced`, which says the same
        # thing and says it in a way a type checker cannot follow into the list below.
        if turn.start is not None and turn.end is not None:
            spans[segment.id] = [turn.start, turn.end]
    audio = _inlined(dialogue_index.root() / scene.audio) if scene.audio and spans else ""
    return Spoken(speakers, spans, audio)


def _read_aloud(document: Document, segments: list[Segment], *, beside: bool = False) -> Spoken:
    """A recording of scripture, found by ref and never by position.

    The section decides which part of the recording it wants by naming the verses it
    holds. A reader built for one chapter, for a range, or for a whole book all ask the
    same question and all get the right answer — where a positional rule would hand a
    reader of Job 3 the sound of Job 1 and say nothing.

    `beside` names the file rather than inlining it; see `Spoken.beside`.
    """
    from ..recording import index as recording_index

    recording = recording_index.load(document.source)
    if recording is None:
        return SILENT
    part = recording.part_for([segment.ref for segment in segments])
    if part is None:
        return SILENT
    spans = {
        segment.id: list(part.spans[segment.ref])
        for segment in segments
        if segment.ref and segment.ref in part.spans
    }
    if not spans:
        return SILENT
    path = recording_index.folder(document.source) / part.audio
    if beside:
        audio = str(path) if path.is_file() else ""
    else:
        audio = _inlined(path)
    if not audio:
        return SILENT
    words = {
        segment.id: rows
        for segment in segments
        if segment.id in spans and (rows := part.word_clocks(segment.ref, segment.text))
    }
    return Spoken(
        {},
        spans,
        audio,
        recording.credit,
        recording.licence,
        recording.licence_url,
        "the reading",
        words,
        beside=beside,
    )


def _read_from_the_books(segments: list[Segment]) -> Spoken:
    """A section of a portion, in the reading of the books it is cut from.

    The book's recording is one file per chapter and is found by the book's own source —
    "Genesis 1:5" is read in `sefaria:Genesis` — so a section that crosses a chapter
    takes a piece of each, and one that crosses a book (a haftarah of two prophets)
    takes a piece of each book. The pieces are joined into one file by
    `recording.splice`, and where that cannot be done (no ffmpeg, a file that will not
    read) the section keeps the first chapter's file whole: its verses in that chapter
    are heard, and the rest go without a control rather than pointing at the wrong sound.
    Always beside the reader, never inlined.
    """
    from ..errors import TargumError
    from ..recording import Part, Recording
    from ..recording import index as recording_index
    from ..recording import splice as splicing

    refs = [segment.ref for segment in segments if segment.ref]
    books = list(dict.fromkeys(ref.rsplit(" ", 1)[0] for ref in refs if " " in ref))
    pieces: list[tuple[Path, Part]] = []
    credited: Recording | None = None
    for book in books:
        recording = recording_index.load(f"sefaria:{book}")
        if recording is None:
            continue
        home = recording_index.folder(recording.source)
        parts = recording.parts_for(refs)
        if parts and credited is None:
            credited = recording
        pieces += [(home, part) for part in parts]
    if not pieces or credited is None:
        return SILENT
    try:
        path, by_ref = splicing.splice(pieces, refs)
    except TargumError:
        home, part = pieces[0]
        path, by_ref = home / part.audio, dict(part.spans)
        if not path.is_file():
            return SILENT
    spans = {
        segment.id: list(by_ref[segment.ref])
        for segment in segments
        if segment.ref and segment.ref in by_ref
    }
    if not spans:
        return SILENT
    return Spoken(
        {},
        spans,
        str(path),
        credited.credit,
        credited.licence,
        credited.licence_url,
        "the reading",
        voice="spoken",
        beside=True,
    )


def voices(
    document: Document,
    segments: list[Segment],
    folder: Path | None = None,
    *,
    beside: bool = False,
) -> list[Spoken]:
    """Every reading this section can be heard in, the one the page opens on first.

    One, or none, for every text but scripture cut out of its books with `beside` asked
    for — which is what a portion is built with (targum-internal#412). A portion has
    two: the chanting attached to the portion itself, and the plain reading attached to
    the books, which the Library's Tanakh already carries. Both are named beside the
    reader rather than inlined, since a page that carried two would carry six megabytes.

    A book's own reader is not a cut: its recording *is* the plain reading, found by
    `speech` as it always was, and asking the books again would offer it twice.
    """
    if not beside or not is_biblical(document.source):
        spoken = speech(document, segments, folder)
        return [spoken] if spoken.audio else []
    books = {
        f"sefaria:{segment.ref.rsplit(' ', 1)[0]}" for segment in segments if " " in segment.ref
    }
    if document.source in books:
        spoken = _read_aloud(document, segments, beside=True)
        return [spoken] if spoken.audio else []
    chanted = _read_aloud(document, segments, beside=True)._replace(
        voice="chanted", credited="Chanted by"
    )
    plain = _read_from_the_books(segments)
    return [one for one in (chanted, plain) if one.audio]


def _read_along(document: Document, segments: list[Segment]) -> Spoken:
    """A recording of prose, following along line by line.

    Prose has no refs, so the section finds its part by the blocks it holds, and the
    spans are derived here at every build from the word timings the attach wrote down —
    the words and their clocks do not move, and everything keyed to them can. A section
    that straddles two files keeps the file it starts in; its last lines go without a
    control rather than pointing at sound the page is not carrying.
    """
    from ..audio.spans import spans_for, word_spans_for
    from ..recording import index as recording_index
    from ..transcribe.models import Word

    recording = recording_index.load(document.source)
    if recording is None:
        return SILENT
    part = recording.part_reading([segment.block_index for segment in segments])
    if part is None or not part.words:
        return SILENT
    home = recording_index.folder(document.source)
    try:
        rows = json.loads((home / part.words).read_text(encoding="utf-8"))
        words = [
            Word(text=str(text), start=float(start), end=float(end), confidence=float(score))
            for text, start, end, score in rows
        ]
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        # A words file that cannot be read is a section without sound, the same answer
        # as a missing file or a wrong slug — rows of the wrong shape included, or one
        # bad file aborts the build of a text that reads fine in silence.
        return SILENT
    mine = [
        segment
        for segment in segments
        if len(part.blocks) == 2 and part.blocks[0] <= segment.block_index <= part.blocks[1]
    ]
    spans = spans_for(mine, words)
    if not spans:
        return SILENT
    audio = _inlined(home / part.audio)
    if not audio:
        return SILENT
    return Spoken(
        {},
        spans,
        audio,
        recording.credit,
        recording.licence,
        recording.licence_url,
        "the reading",
        word_spans_for(mine, words),
    )


def _read_through(document: Document) -> Spoken:
    """A recording of prose, played straight through.

    No spans, and that is the point. A dialogue is turns and scripture is verses, and both
    are addressed unit by unit because both are read that way. An article is not: it is
    read from the top, and cutting it into sentences so a highlight can crawl down it
    would be answering a question nobody asked of prose.

    So the player plays and the text stays still. Everything else works — pausing where it
    stands, the clock, saving the file — because none of that ever needed a span.
    """
    from ..recording import index as recording_index

    recording = recording_index.load(document.source)
    if recording is None or not recording.parts:
        return SILENT
    part = recording.parts[0]
    audio = _inlined(recording_index.folder(document.source) / part.audio)
    if not audio:
        return SILENT
    return Spoken(
        {}, {}, audio, recording.credit, recording.licence, recording.licence_url, "the reading"
    )


def _from_manifest(
    folder: Path,
    segments: list[Segment],
    *,
    credit: str = "",
    licence: str = "",
    licence_url: str = "",
    credited: str = "Read by",
    label: str = "the recording",
) -> Spoken:
    """One section's sound, read off an import manifest and the parts it names.

    Shared by the two things that keep one: a reader's own upload, which is credited to
    nobody because nobody verified it, and a curated video, where the operator checked
    the licence by hand before the fetch and the page therefore states it. The reading
    of the manifest is identical — the difference is entirely what may be said about it,
    which is why that arrives as arguments rather than being worked out here.
    """
    from ..audio import PAD
    from ..audio import manifest as manifest_module
    from ..video import hosts

    kept = manifest_module.load(folder)
    if kept is None:
        return SILENT
    part = kept.part_for([segment.id for segment in segments])
    if part is None or not part.audio:
        return SILENT
    spans = {
        segment.id: list(part.spans[segment.id]) for segment in segments if segment.id in part.spans
    }
    if not spans:
        return SILENT
    audio = _inlined(folder / part.audio)
    if not audio:
        return SILENT
    speakers = {
        segment.id: part.speakers[segment.id] for segment in segments if segment.id in part.speakers
    }
    word_clocks = {
        segment.id: [list(row) for row in part.words[segment.id]]
        for segment in segments
        if segment.id in part.words
    }
    reel = folder / part.video if part.video else None
    # The manifest's measure where it has one. Every manifest written before 2026-09-20
    # has none, and those are all the films there are: the cut is on this disk, so it is
    # asked here, and a reader rendered again gets its shape without being imported
    # again. Where there is no ffprobe to ask, `[]`, and the page waits for the film as
    # it always did.
    frame = list(part.frame)
    if not frame and reel is not None and reel.is_file():
        from ..audio import tools

        frame = tools.frame(reel)
    return Spoken(
        speakers,
        spans,
        audio,
        credit,
        licence,
        licence_url,
        label,
        word_clocks,
        str(reel) if reel is not None and reel.is_file() else "",
        # One shape whatever the reader pasted, or nothing: a podcast episode's address
        # is also a home, but not one the page may link to — the reader's outbound
        # addresses are a closed list, and only the video hosts' are on it.
        hosts.home_url(kept.home),
        # The cut begins a pad before the part does — the same arithmetic the build
        # used to make it, and the one figure that turns a span into a place in the
        # whole video.
        max(0.0, part.start - PAD),
        credited,
        frame,
    )


def _imported(folder: Path, segments: list[Segment]) -> Spoken:
    """A recording somebody brought, found by the manifest beside the reader.

    No credit line and no licence link: the file is the reader's own, and a licence
    targum cannot verify is one it must not print. The artist tag became the byline at
    ingest, which is where a name a page can stand behind belongs.
    """
    return _from_manifest(folder, segments)


def _curated(document: Document, segments: list[Segment]) -> Spoken:
    """A video the operator chose, found in the shelf rather than beside the reader.

    The same manifest an import keeps, in a folder every reader on the box shares — so
    one copy of the parts serves everybody, the way one copy of a recording does, and a
    reader's own folder holds only the page.

    And it is credited, which is the whole reason this is a branch rather than a path
    argument. `_imported` prints no licence because it cannot check one. Here the licence
    was read off the video and written down before it was fetched, so the page states it
    and links it — which is not politeness but the condition on which a CC BY video may
    be published at all.
    """
    from ..video import store as video_store

    identifier = document.source.split(":", 1)[1]
    held = video_store.load(identifier)
    if held is None:
        return SILENT
    return _from_manifest(
        video_store.folder(identifier),
        segments,
        credit=held.credit,
        licence=held.licence,
        licence_url=held.licence_url,
        # Nobody read this aloud. A lecture is spoken to a camera, and "Read by Khan
        # Academy Hebrew" is the kind of wrong word a reader notices and nothing else
        # does — the same argument `label` records one field up.
        credited="Video by",
        label="the video",
    )


def speech(document: Document, segments: list[Segment], folder: Path | None = None) -> Spoken:
    """Where in the audio each line of this section is said, and the audio itself.

    The spans are per line and the reader plays a slice of one file rather than fetching
    a clip for each — a folder of small files is not a thing a one-file reader can carry,
    and a reader fetches nothing.

    A line whose span is missing is simply left without a control. That is the same rule
    the rest of the build follows: a gap a reader can see past beats a button that lies.

    `folder` is the targum's own directory. An imported recording lives inside it and is
    found by the manifest beside the reader — asked of the disk, like `spoken.sources()`,
    but per text and per build, so new audio needs no restart to be seen.
    """
    from ..audio import manifest as manifest_module

    if folder is not None and (folder / manifest_module.MANIFEST).is_file():
        return _imported(folder, segments)
    # A curated video keeps its manifest on the shelf rather than beside the reader, so
    # the branch above never answers for one: a reader's copy of a catalogue video holds
    # the page and nothing else, and one folder of parts serves everybody on the box.
    if document.source.startswith("video:"):
        return _curated(document, segments)
    if document.source.startswith("dialogue:"):
        return _scene(document, segments)
    if is_biblical(document.source):
        return _read_aloud(document, segments)
    if document.source.startswith("weekly:"):
        return _read_through(document)
    return _read_along(document, segments)


def on_disk(document: Document, segments: list[Segment], folder: Path | None = None) -> Spoken:
    """`speech`, with `audio` the file on this disk rather than a data URI.

    For a page that plays one line from a recording a text already has (Dictation,
    design.md §12, "Sentences: dictation and fill the gap", 2026-10-27): the same
    question the reader's build asks, in the same order, so a line has a clock here
    exactly where it has one in the reader, and nothing is read in to be thrown away.
    """
    named = _NAMED.set(True)
    try:
        return speech(document, segments, folder)
    finally:
        _NAMED.reset(named)


def _this_week() -> dict[str, Any] | None:
    """The newest readable issue of the weekly, as Your Progress needs it."""
    from ..weekly import index as weekly
    from ..weekly.models import LEVELS, folder

    issue = next(iter(weekly.readable()), None)
    if issue is None:
        return None
    return {
        "id": issue.id,
        "dated": issue.dated,
        "title": issue.title,
        "levels": [
            {
                "level": edition.level.value,
                "name": LEVELS[edition.level].name,
                "figure": LEVELS[edition.level].figure,
                "written_for": LEVELS[edition.level].written_for,
                "folder": folder(issue.id, edition.level),
            }
            for edition in issue.editions
        ],
    }


#: How many texts to write into the page. One is the offer; the rest are what
#: "something else" draws. Three because two is barely a choice and a page that carries a
#: shelf is a library, which is the thing this door exists not to be.
OFFERS = 3

#: How far apart two texts can be and still be called about as hard as each other. The
#: number is the width of one of the library's own levels (`library.js:LEVELS`): easier
#: is up to one word in five new, middling about one in four, harder more than that.
LEVEL = 5


def next_after(document: Document, count: int = OFFERS) -> list[dict[str, str]]:
    """What to read after this one, decided when the reader is written.

    A reader fetches nothing, so it cannot ask a library what else there is — the answer
    is baked in. That means it is the same suggestion for everybody, which rules out the
    one the learn page makes: that one is measured against a reader's own marked words,
    and this one can only know what is true of the texts themselves.

    So: the next step up. The nearest text harder than this one, in the same Hebrew,
    because somebody who has just finished a dialogue is not looking for Psalms — and the
    shorter of two at the same difficulty, because the step should be one thing at a time.

    **And why, in a sentence the page shows.** An unexplained offer is a curator's
    opinion; an explained one is a fact about the catalogue, and the reader can disagree
    with it (targum-internal#176). The reason is what this function actually did — which
    pool it drew from, and whether anything was harder — rather than a phrase chosen to
    sound helpful. It went out carrying the text's own blurb, which says what the text is
    and not why it is next.

    **A list, not one.** The reader shows the first and offers to draw again
    (targum-internal#233). Every pick keeps the reason that is true of *it*, so the
    second and third are not "another one" — a text drawn from the wider pool still says
    it is a different Hebrew, and one below this text says it is easier rather than
    pretending to be a step up. A refusal that lied about what it was offering would be
    worse than no refusal.
    """
    from ..catalogue import CATALOGUE, scene_number, scene_series

    mine = next((entry for entry in CATALOGUE if entry.source == document.source), None)
    out: list[dict[str, str]] = []
    taken: set[str] = set()

    def offer(entry: Any, because: str, scene: str = "") -> None:
        if entry.id in taken or len(out) >= count:
            return
        taken.add(entry.id)
        out.append(
            {
                "id": entry.id,
                "title": entry.title,
                "english": entry.english,
                "blurb": entry.blurb,
                "minutes": str(entry.minutes),
                "scene": scene,
                "because": because,
            }
        )

    # A scene is one of a numbered sequence, and after scene 3 comes scene 4 — not the
    # nearest harder text, whose measured share is noise at twenty words. It leads; the
    # step-up below fills the rest, so drawing again after a scene still offers
    # something. Past the last scene the step-up is all there is. Within its series:
    # after B1's scene-he-01 comes scene-he-02, never A1's scene-02 (2026-10-27). The
    # next is the next higher number, not number + 1: B1 skips 15, 25 and 29 and Russian
    # skips six, and a gap is not the end of the path.
    if mine is not None and scene_number(mine.id):
        following = min(
            (
                e
                for e in CATALOGUE
                if scene_number(e.id) > scene_number(mine.id)
                and scene_series(e.id) == scene_series(mine.id)
                and e.language == mine.language
            ),
            key=lambda e: (scene_number(e.id), e.id),
            default=None,
        )
        if following is not None:
            offer(following, "Next in the sequence.", f"Scene {scene_number(following.id)}")

    # An upload, which the catalogue has never measured, is not a step up from anything,
    # and the easiest text in the library was offered to a reader who knew 79% of theirs
    # (David, 2026-12-17). It has nothing built in: the end of it asks the server for the
    # reader's own three (`upnext`; design.md §12, "Up next is three texts at the
    # reader's own level", 2026-12-21).
    if mine is None:
        return out
    here = mine.difficulty
    rest = [
        entry
        for entry in CATALOGUE
        if entry.language == document.language
        and entry.difficulty > 0
        and (mine is None or entry.id != mine.id)
    ]
    if not rest:
        return out
    # Same register first. Falling back to any of them is better than offering nothing,
    # but a learner reading modern Hebrew should not be handed scripture by arithmetic.
    same = [entry for entry in rest if entry.register is mine.register]
    for pool, label in (
        (same, "A step up from this one."),
        (rest, "A step up, in a different Hebrew."),
    ):
        harder = sorted(
            (entry for entry in pool if entry.difficulty > here),
            key=lambda entry: (entry.difficulty, entry.words),
        )
        for entry in harder:
            offer(entry, label)

    # Nothing harder, or not enough of it. The nearest by difficulty is a door out where
    # a dead end would otherwise be, and it says which way it went: a text well below this
    # one is an honest thing to offer somebody who has now refused twice, and a dishonest
    # thing to call about as hard.
    #
    # Five points, because that is roughly what the library's own levels are worth —
    # easier is up to one word in five, middling about one in four, harder more than that
    # (`library.js:LEVELS`). Inside a level "about as hard" is true; a level away it is
    # not, and the third draw is the one that would reach that far.
    for entry in sorted(rest, key=lambda entry: (abs(entry.difficulty - here), entry.words)):
        if len(out) >= count:
            break
        near = abs(entry.difficulty - here) <= LEVEL
        offer(entry, "About as hard as this one." if near else "Easier than this one.")
    return out


def offers_in(
    offers: list[dict[str, str]], language: str, said: Callable[..., Markup] | None = None
) -> list[dict[str, str]]:
    """`next_after`'s offers with their reason said in `language`, the language the
    reader's own words are in (targum-internal#287), and their scene number left off.
    `next_after` keeps its English and the number, which is what its tests read. `said`
    is the page's own `t` where it says each reason in every interface language."""
    said = said or page_words(language)
    reasons = {
        "Next in the sequence.": said("reader.next.sequence", "Next in the sequence."),
        "A step up from this one.": said("reader.next.step-up", "A step up from this one."),
        "A step up, in a different Hebrew.": said(
            "reader.next.step-up-other", "A step up, in a different Hebrew."
        ),
        "About as hard as this one.": said("reader.next.as-hard", "About as hard as this one."),
        "Easier than this one.": said("reader.next.easier", "Easier than this one."),
    }
    out = []
    for offer in offers:
        worded = dict(offer)
        worded["because"] = str(reasons.get(offer.get("because", ""), offer.get("because", "")))
        # The scene number orders the offers and never reaches the page: "Up next ·
        # Scene 14" was the catalogue's place for it (design.md §12, "A text is named in
        # everyday words", 2026-10-09).
        worded.pop("scene", None)
        out.append(worded)
    return out


def welcome_page(token: str, language: str = "en") -> str:
    """The arrival: three questions a new reader is asked, one a screen.

    Which language they are learning, what they like and how much they read, as the
    FirstRun boards draw them (design.md §12, "The arrival is three plain questions",
    2026-10-09), and for a Hebrew, French or Russian reader which words they know, in
    two rounds ("The arrival asks which words you know", 2026-11-01; "The words check in
    French and Russian", 2026-11-05). Home sends a reader with nothing of
    their own here, and `arrival.js` sends anybody it has nothing to ask straight back.
    Nothing about the reader is baked in: the shelf comes from `/readers` and the answers
    from the account, so one page serves everybody; the words check's lists are the same
    for everybody too.
    """
    from .. import check as check_module
    from ..translate.prompts import INTO

    return (
        _environment()
        .get_template("welcome.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            # The badges are `lang.js`'s, worn here as in the menu.
            strings=script_strings(language, "learn.arrival.", "welcome.", "lang.status."),
            token=token,
            languages=_language_names(language),
            # Which languages a translation can be in, for the first question
            # (targum-internal#243).
            into=[code for code, _ in INTO],
            # The words check's fixed lists, by language: Hebrew's (targum-internal#613),
            # French's and Russian's (#631). The page picks by the language pressed.
            checks=check_module.pages(),
        )
    )


#: What each of the three list pages is called. The route names are code — "texts"
#: rather than "targums" — and the heading is the copy. `texts` is home since 2026-10-08,
#: served at `/`; `/texts` sends there.
LISTS = {
    "texts": "Your targums",
    "words": "Your Words",
    "phrases": "Your Phrases",
    "grammar": "Grammar",
    "sentences": "Sentences",
}


def _find_button() -> bool:
    """Whether home draws "Find me something" in its one card (targum-internal#615)."""
    from ..finds.button import on

    return on()


def _floor_percent() -> int:
    """The floor home's one card states when nothing fits, as a whole percentage
    (`choose.FLOOR`; design.md §12, "Show me something harder", 2026-11-02)."""
    from ..choose import FLOOR

    return round(FLOOR * 100)


def list_page(token: str, which: str, language: str = "en") -> str:
    """One of the three lists, whole, its words said in `language` (targum-internal#184).

    `texts` is home (design.md §12, "Home is Your targums, and Continue leads it",
    2026-10-08): Continue, one text to try next and the upload over the shelf. `words` and
    `phrases` are behind the account. One template three times rather than three
    templates: the difference between them is which section is rendered.
    """

    if which not in LISTS:
        raise KeyError(which)
    return (
        _environment()
        .get_template("yours.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            token=token,
            which=which,
            languages=_language_names(language),
            find_button=_find_button(),
            # The floor home's empty card states (`choose.FLOOR`, design.md §12).
            floor=_floor_percent(),
            strings=script_strings(
                language,
                "yours.",
                "lists.",
                "vocab.",
                "claim.",
                "shelf.",
                "playlist-menu.",
                "home.",
                "follow.",
                "subs.",
                "practice.",
                "sentences.",
                # Home's words to know first share the reader's name for its own list
                # (design.md §12, 2026-11-05).
                "reader.preread.words-to-know-first",
            ),
        )
    )


def add_page(token: str, no_key: str = "", language: str = "en") -> str:
    """Bringing a text targum does not have.

    No longer the page anybody lands on — home is — so it introduces nothing and says
    what it is for. It is still the only place in the product with a file input, a free
    source field, a choice of language pair, and a price shown before anything is spent.

    `no_key` is the notice to show when nothing can be translated. It is passed in rather
    than worked out here, so the page states the same thing the builder would have
    refused with — and it matters more here than it used to, this now being the only page
    that spends anything.
    """
    from ..translate.prompts import INTO, READING

    return (
        _environment()
        .get_template("add.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            strings=script_strings(language, "add.", "speak.", *BRING_STRINGS),
            token=token,
            # What an upload may be, and what it may become. Narrower than `languages`
            # below, which is every language the rest of the app knows how to show.
            reading=_staged(READING, language),
            into=_staged(INTO, language),
            no_key=no_key,
            languages=_language_names(language),
        )
    )


def chat_page(token: str, embed: bool = False, language: str = "en") -> str:
    """The conversation page: one conversation, in Hebrew, and the box under it.

    Reached from the box on Learn, which is the front door (2026-09-06): a line typed
    there opens a conversation and lands here with its id in the hash. Nothing about the
    reader is baked in, for the reason `learn_page` gives: the conversations come from
    `/chat/list` and the answers stream in, so one rendered page serves everybody. The
    page is chrome, not a reader — it talks to its own origin and nothing else, and
    `design.md` §12 records what that means for the fetch-nothing rule.

    `embed` is the same page without the bar and the foot, for the frame on the front
    page (design.md §13, 2026-09-11): the front page holds the conversation itself
    rather than a copy of its box. Every link inside opens in the page that holds it.

    `language` is the one its own words are said in (targum-internal#184); the
    conversation itself is Hebrew whatever it is.
    """
    from ..translate.prompts import INTO

    return (
        _environment()
        .get_template("chat.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            token=token,
            into=[code for code, _ in INTO],
            languages=_language_names(language),
            embed=embed,
            strings=script_strings(
                language,
                "chat.",
                "claim.",
                "speak.",
                "shelf.",
                "learn.",
                "vocab.",
                # What a search found, drawn as cards in the thread (targum-internal#735):
                # the Add page's words for it, and the Library's bands.
                "add.found.",
                "library.band.now",
                "library.band.stretch",
                "library.band.hard",
                *BRING_STRINGS,
            ),
        )
    )


def _stage_table() -> str:
    """`stages.DECLARED` as the JSON object every page carries in `window.TARGUM_STAGES`,
    for `lang.js` to badge the menu from (design.md §12, "A badge is a promise, checked",
    2026-10-12). A function, like the globals beside it, so no page renders a stale table."""
    from ..stages import DECLARED

    return json.dumps({code: stage.value for code, stage in DECLARED.items()})


def _staged(pairs: tuple[tuple[str, str], ...], language: str = "en") -> list[dict[str, str]]:
    """A language list with how far along each is beside it, for a page to draw a picker
    from, named and labelled in `language` (targum-internal#184).

    The reading side's word is the badge's (`stages.DECLARED`); the into side's two words
    (`prompts.INTO`) are not a badge and read as "alpha" for English and "Experimental"
    for Russian, as they did before the standard of 2026-10-12.
    """
    from ..stages import Stage, label_key, wears

    names = dict(_language_names(language))
    said = page_words(language)
    into_words = {
        "alpha": str(said("stage.alpha", "alpha")),
        "beta": str(said(label_key(Stage.experimental), "Experimental")),
    }
    rows: list[dict[str, str]] = []
    for code, how in pairs:
        worn = wears(code)
        if worn is not None and how not in into_words:
            stage, label = worn.value, str(said(label_key(worn), worn.value.capitalize()))
        else:
            stage, label = how, into_words.get(how, "")
        rows.append({"code": code, "name": names.get(code, code), "stage": stage, "label": label})
    return rows


def about_page(language: str = "en", address: str = "") -> str:
    """That targum is built in public: how much has landed lately, and what it was.

    The count and the calendar come from `git log`. The days under them come from
    `built.txt`, a line or three each, and every line is asked of `about.refused` before
    it is drawn (2026-09-29). They are English on every page: the Russian page says its
    own words around them and marks the list as English.

    Indexed, and in the sitemap, so it names its own address like every other page a
    crawler is sent to. One address, and English for everybody (David, 2026-11-12): the
    front door's bar is on it, and its RU goes to the front door in Russian.
    """
    from ..about import DAYS, built, work
    from ..strings import said_day

    # The year is said only on a day that is not in the newest day's year, which is the
    # one place a column of days and months can be misread.
    found = work()
    days = built()
    newest = days[0][0].year if days else 0
    log = [
        {
            "iso": day.isoformat(),
            "said": said_day(day, language, year=day.year != newest),
            "lines": lines,
        }
        for day, lines in days
    ]

    def level(count: int, busiest: int) -> int:
        """Which of five shades a day gets. Zero stays zero rather than rounding up."""
        if not count or not busiest:
            return 0
        return min(4, 1 + int(3 * (count - 1) / max(1, busiest - 1)))

    said = page_words(language)
    return (
        _environment()
        .get_template("about.html.j2")
        .render(
            t=said,
            page_language=_page_language(language),
            title=said("about.page.built-in-public-targum", "built in public — targum"),
            description=said("about.head.description", "Every change to targum, day by day."),
            work=found,
            tn=page_counts(language),
            # The count as a person writes it: 1,174, and 1 174 in Russian.
            commits=f"{found.commits:,}".replace(",", "\u00a0" if language == "ru" else ","),
            # The days the count runs between, in the page's language: «с 31 августа по
            # 29 сентября», where `Work.through` alone said "по 29 September".
            since=said_day(date.fromisoformat(found.days[0][0]), language) if found.days else "",
            through=(
                said_day(date.fromisoformat(found.days[-1][0]), language) if found.days else ""
            ),
            days=DAYS,
            level=level,
            log=log,
            canonical=f"{address.rstrip('/')}/about" if address else "",
        )
    )


def credits_page(language: str = "en", address: str = "", opened: str = "") -> str:
    """Whose work targum uses, and under what licence (targum-internal#610; design.md §12,
    "A word is said by a person where one recorded it", 2026-10-31).

    Every speaker whose recordings a word card can play, with their licence and each word,
    linked to its file's page on Commons: CC BY-SA asks for the credit on the file itself,
    and a card that plays one links here. Read from the manifest beside the files
    (`voices.credits`), so only a recording on disk is credited and every one that is.
    An address for each language, like /about.

    Each speaker's words are drawn only for the row `opened` names (its `Speaker.key`,
    `?speaker=`), and fetched from `/credits/words` when a row is opened (`credits.js`;
    targum-internal#484, step 2). Drawn whole, the page carried every word's Commons link,
    3,546 of them and 863 kB, in front of anything else. Every file's credit is still a
    press away, and without a script the row's link opens the page with that row drawn.
    """
    from .. import voices

    said = page_words(language)
    here, alternates = _addressed_in(f"{address.rstrip('/')}/credits" if address else "", language)
    return (
        _environment()
        .get_template("credits.html.j2")
        .render(
            t=said,
            tn=page_counts(language),
            page_language=_page_language(language),
            title=said("credits.head.title", "Credits — targum"),
            description=said(
                "credits.head.description",
                "The people whose work targum uses, and the licences we use it under.",
            ),
            language="he",
            speakers=voices.credits("he"),
            opened=opened,
            canonical=here,
            alternates=alternates,
            asked=_asked_for(language),
        )
    )


#: The examples /how shows, copied out of real builds by `scripts/how_examples.py`.
HOW = Path(__file__).resolve().parent.parent / "how.json"


def how_examples() -> dict[str, Any]:
    """What /how shows, as the script wrote it down."""
    examples: dict[str, Any] = json.loads(HOW.read_text(encoding="utf-8"))
    return examples


def how_page(language: str = "en", address: str = "") -> str:
    """How targum reads Hebrew: each hard part, and a real example of it solved
    (targum-internal#401).

    Written for somebody who builds things, in the public register. It says what is
    solved and shows it working; it does not say how, which model, or where a stage falls
    short. Every example is the pipeline's own output, read out of a build by
    `scripts/how_examples.py` into `how.json`, so nothing on the page is typed in to look
    right. The prose is said in the page's language; the examples' English is the
    reader's own English, so it stays English and says so.

    Baked in like every public page: the reel's frame is carried as webp data and the
    vowel switch is a checkbox, so the page fetches nothing and runs no script.
    """
    said = page_words(language)
    here, alternates = _addressed_in(f"{address.rstrip('/')}/how" if address else "", language)
    examples = how_examples()
    # The rungs a Hebrew reader climbs, read off the ladder the level is counted on, so
    # the page and the Reading level card can never disagree (2026-12-16).
    from ..level import COMMON_TOP, DEEPER_TOP, ULPAN_KNOWN

    ladder = [
        {
            "letter": rung.letter,
            "cefr": rung.cefr,
            "at": _grouped(rung.at, language),
            "deeper": _grouped(rung.deeper, language) if rung.deeper else "",
        }
        for rung in ULPAN_KNOWN
    ]

    def clock(seconds: float) -> str:
        """A word's time in the recording, as a player writes it: 0:12.0."""
        return f"{int(seconds // 60)}:{seconds % 60:04.1f}"

    return (
        _environment()
        .get_template("how.html.j2")
        .render(
            t=said,
            page_language=_page_language(language),
            title=said("how.head.title", "How targum reads Hebrew"),
            description=said(
                "how.head.description",
                "The hard parts of Hebrew for a machine, and each one solved on a real text.",
            ),
            canonical=here,
            alternates=alternates,
            how=examples,
            ladder=ladder,
            common=_grouped(COMMON_TOP, language),
            deeper=_grouped(DEEPER_TOP - COMMON_TOP, language),
            clock=clock,
            asked=_asked_for(language),
        )
    )


def front_page(
    language: str = "en",
    address: str = "",
    asked: str = "",
    tried: dict[str, Any] | None = None,
    came: str = "",
) -> str:
    """The front door: what a stranger meets once there is something to meet them with.

    The page `holding_page` stands in for. It is served at `/` only while
    `serve.front_door_is_open()` says so, which is what lets it be built, deployed and
    looked at on the box before anybody outside sees it (targum-internal#69).

    Everything it needs is baked in, as a reader's is: the two faces, the stylesheet and
    the one script are inlined, and nothing on the page fetches anything.

    `tried` is what the box under the headline found in a link a visitor pasted
    (`serve.tried_for`, targum-internal#399): the page comes back with the answer in
    place of the box's empty state and the waitlist's form carrying the link.

    `came` is the tag the link to the page carried (`serve.came_from`,
    targum-internal#676), already narrowed: the forms say it as where they stand, so
    joining counts the channel without any pixel.
    """
    from ..ingest import x as x_door

    shelf_n = hebrew_shelf_size()
    words = page_words(language)
    _front_at = _addressed_in(address.rstrip("/") + "/" if address else "", language)
    return (
        _environment()
        .get_template("landing.html.j2")
        .render(
            t=words,
            page_language=_page_language(language),
            # The language the visitor pressed for, or "" where the browser chose: only a
            # press is carried on to the sign-in page.
            asked=asked,
            # The tab and the search result speak the page's language too. They are the
            # two sentences a stranger reads before the page itself.
            title=words("landing.head.title", "targum — learn modern and biblical Hebrew"),
            description=words(
                "landing.head.description",
                "Learn modern and biblical Hebrew from videos, podcasts and books, or bring "
                "your own. Vowels on every word, English beside every line, and any word "
                "explained the moment you tap it.",
            ),
            joined_from=came or "/",
            tried=tried,
            tn=page_counts(language),
            library_n=shelf_n,
            library_count=_grouped(shelf_n, language),
            canonical=_front_at[0],
            alternates=_front_at[1],
            strings=script_strings(language, "landing."),
            # X is a door the deployment arms (targum-internal#158), so the list says it
            # works only where it does: "soon" on a box with the switch off.
            x_open=x_door.is_open(),
        )
    )


def aliyah_page(
    language: str = "en",
    address: str = "",
    asked: str = "",
    signed_in: bool = False,
    came: str = "",
) -> str:
    """The olim's own door, at `/aliyah` (targum-internal#385, 2026-09-29).

    The front door speaks to every learner at once and stays as it is; this is the page
    for the one the ICP names first, somebody in Israel whose ulpan ended and whose
    Hebrew stopped where it did. It leads with what they would pay for, their own
    Hebrew, and leaves the Torah to the front door.

    Drawn from the front door's parts and held to its rules: everything is baked in and
    nothing is fetched. It carries no script, because nothing on it moves.

    `signed_in` takes the waitlist off the page, as it does on `/connect`: somebody who
    has already chosen targum is not asked to join (§6).

    `came` is the tag the link to the page carried, as on the front page (#676).
    """
    shelf_n = hebrew_shelf_size()
    words = page_words(language)
    here, alternates = _addressed_in(f"{address.rstrip('/')}/aliyah" if address else "", language)
    return (
        _environment()
        .get_template("aliyah.html.j2")
        .render(
            t=words,
            page_language=_page_language(language),
            asked=asked,
            signed_in=signed_in,
            tn=page_counts(language),
            library_n=shelf_n,
            library_count=_grouped(shelf_n, language),
            title=words("aliyah.head.title", "targum — Hebrew for life in Israel"),
            description=words(
                "aliyah.head.description",
                "Learn Hebrew from your own life in Israel. Bring a letter, a message or "
                "a video, and read it with vowels on every word and English beside every "
                "line.",
            ),
            canonical=here,
            alternates=alternates,
            joined_from=came or here,
        )
    )


def holding_page(language: str = "en") -> str:
    """What a stranger sees while the product is not open yet.

    Deliberately not the sign-in page: that is a door, and a door presented to somebody
    with no key is a wall that looks like a mistake. This says where things are, and
    keeps the door in the corner for the people who have one.
    """
    return (
        _environment()
        .get_template("holding.html.j2")
        .render(t=page_words(language), page_language=_page_language(language))
    )


def build_card(language: str = "en") -> str:
    """The build card a host draws beside `check_job` (design.md §12, "A card in
    someone else's chat", 2026-10-06).

    The whole document, style and script inline, because the frame a host draws it in
    is somebody else's and the card fetches nothing — no face carried either, only named.
    The labels are in the reader's language where the catalogue has it; what the card
    says about the build arrives in the tool result, so this renders the same for every
    build and a host may keep it.
    """
    return (
        _environment()
        .get_template("card-build.html.j2")
        .render(t=page_words(language), page_language=_page_language(language))
    )


def _plural_forms(key: str, language: str, one: str, other: str) -> dict[str, str]:
    """Every plural form a counted string has in `language`, for a card's script to choose
    from with `Intl.PluralRules`: a card carries no catalogue of its own."""
    from ..strings import SOURCE, catalogue

    code = (language or SOURCE).split("-")[0].lower()
    said = catalogue(code)
    forms = {"one": one, "other": other}
    for form in ("zero", "one", "two", "few", "many", "other"):
        found = said.get(f"{key}.{form}")
        if found:
            forms[form] = found
    return forms


def build_offer_card(language: str = "en") -> str:
    """The offer card a host draws beside `quote_set` and `quote_subscription` (design.md
    §12, "A third card, the offer", 2026-10-09).

    Built as the other two are, on the same bridge. What it offers arrives in the tool
    result; this hands it only its labels, and each counted one in every plural form the
    reader's language has, so the script picks the right one for any number.
    """
    return (
        _environment()
        .get_template("card-offer.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            forms={
                "credits": _plural_forms(
                    "card.offer.credits", language, "{n} credit", "{n} credits"
                ),
                "total": _plural_forms(
                    "card.offer.total",
                    language,
                    "Uses {n} credit in all",
                    "Uses {n} credits in all",
                ),
                "each": _plural_forms(
                    "card.offer.each",
                    language,
                    "About {n} credit a new one",
                    "About {n} credits a new one",
                ),
                "week": _plural_forms(
                    "card.offer.week", language, "About {n} a week", "About {n} a week"
                ),
            },
        )
    )


#: The kinds a text card names, with the desk's word for each (`home.kind.*`).
CARD_KINDS = (
    ("video", "Video"),
    ("article", "Article"),
    ("talk", "Video"),
    ("dialogue", "Conversation"),
    ("story", "Story"),
    ("novel", "Book"),
    ("essay", "Essay"),
    ("tanakh", "Tanakh"),
    ("targum", "Aramaic translation"),
    ("mishnah", "Mishnah"),
    ("halakhah", "Halakhah"),
    ("prose", "Prose"),
    ("poetry", "Poetry"),
    ("play", "Play"),
    ("liturgy", "Prayer"),
)


def build_text_card(language: str = "en") -> str:
    """The text card a host draws beside `find_text` and `open_library_text` (design.md
    §12, "A card in someone else's chat", 2026-10-06).

    Built as the build card is, and on the same bridge (`card-bridge.js`). What it says
    about each text — title, length, how much of it the reader knows — is drawn from the
    tool's own rows; its doors and any recording arrive beside them in the result's
    `_meta` (`mcp_http.text_card_meta`). The known share is said the way the app says it
    (`level.known_line`), an exact percentage from the same catalogue key in the reader's
    language, filled in by the script.

    Beside `search_sources` too (2026-10-06): an article a publisher put out, with who
    published it, and a door named for what the reader will do there (read, watch,
    listen) that opens our add page with its address in the box.
    """
    from ..catalogue import READING_WORDS_PER_MINUTE

    t = page_words(language)
    return (
        _environment()
        .get_template("card-text.html.j2")
        .render(
            t=t,
            page_language=_page_language(language),
            pace=READING_WORDS_PER_MINUTE,
            # Each kind in one everyday word, the desk's own (design.md §12, "The boards
            # are the desk"), so a row says "Dialogue · 3 min" as the board draws it.
            kinds={kind: str(t(f"home.kind.{kind}", word)) for kind, word in CARD_KINDS},
            # Which older Hebrew a row is in, plain and with its decade, in the page's
            # language (David, 2026-10-25): the row brings `era_of`, the card says it.
            eras={
                "rabbinic": [
                    str(t("library.era.rabbinic", "Rabbinic Hebrew")),
                    str(t("library.era.rabbinic-dated", "Rabbinic Hebrew, {decade}s")),
                ],
                "medieval": [
                    str(t("library.era.medieval", "Medieval Hebrew")),
                    str(t("library.era.medieval-dated", "Medieval Hebrew, {decade}s")),
                ],
                "revival": [
                    str(t("library.era.revival", "Revival-era Hebrew")),
                    str(t("library.era.revival-dated", "Revival-era Hebrew, {decade}s")),
                ],
            },
        )
    )


def not_found_page(token: str = "", language: str = "en", stranger: bool = False) -> str:
    """An address that is not a page: said plainly, with the way back, as a whole page
    under the desk's own top bar (design.md §12, 2026-10-09).

    For a `stranger` the bar is the door's — the Library and nothing that needs an
    account. It was the whole desk: the four places, the bell and the AI Assistant, each
    a door to a page that would only ask them to sign in, and the page asked the server
    for their jobs and conversations and was refused (QA 2026-10-11)."""
    return (
        _environment()
        .get_template("missing.html.j2")
        .render(
            stranger=stranger,
            t=page_words(language),
            page_language=_page_language(language),
            strings=script_strings(language),
            token=token,
            languages=_language_names(language),
        )
    )


def torah_forward_page(book: str, chapter: int, language: str = "en") -> str:
    """What an old address of a Torah book's reader answers now (targum-internal#446):
    the same verse, in the portion that reads it.

    A page and not a redirect, because the verse is in the address's `#12:5`, which a
    browser never sends; only the page can read it. With no verse it is the file's own
    chapter, from its first verse. The address's query rides along, so a local key still
    reaches `/torah/`. Without a script it is one link, to the chapter.
    """
    t = page_words(language)
    fallback = f"/torah/{book}.{chapter}.1"
    script = (
        "(function(){var h=location.hash.slice(1),m=/^(\\d+):(\\d+)$/.exec(h);"
        f"location.replace((m?'/torah/{book}.'+m[1]+'.'+m[2]:'{fallback}')+location.search);"
        "})();"
    )
    return (
        f'<!doctype html><html lang="{escape(_page_language(language))}"><head>'
        '<meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<meta name="robots" content="noindex">'
        f"<script>{script}</script></head><body>"
        f'<p><a href="{fallback}">{t("torah.forward.open", "Open it in its portion")}</a></p>'
        "</body></html>"
    )


#: The date the four legal pages say they were last changed on. One line rather than
#: four, because the date is the sentence on those pages nobody would notice going stale.
LEGAL_CHANGED = "19 November 2026"
#: Whether the Privacy Notice, as published, lets the back office show the languages an
#: account reads in (clause 3.2) and how many were active in each language (clause 3.7),
#: as David approved on 2026-11-17 (design's back-office plan). Set True in the change
#: that landed those words, so the Readers table and the Overview never ask whether the
#: Notice's wording matches.
NOTICE_ALLOWS_LANGUAGES = True

#: The four pages A7 owes a reader about their own data, and what a search engine is told
#: each one is. Keyed on the route so `serve` dispatches from this rather than from a
#: second list that would drift away from it.
LEGAL = {
    "privacy": (
        "Privacy Notice — targum",
        "The controller, the categories of personal data processed and the legal basis "
        "for each, the recipients, the transfers and the rights of the data subject.",
    ),
    "terms": (
        "Terms of Service — targum",
        "The terms governing access to and use of targum: accounts, user content, "
        "intellectual property, notice of infringement, and limitation of liability.",
    ),
    "retention": (
        "Data Retention Schedule — targum",
        "The period for which each category of personal data is retained, and the "
        "criteria where no fixed period applies.",
    ),
    "siddur": (
        "Siddur by targum: Privacy and Support",
        "What the Siddur by targum app does with data, which is to collect none, "
        "and how to reach us about it.",
    ),
    "deletion": (
        "Erasure and Account Closure — targum",
        "The procedure for deleting a targum or closing an account, and the consequences of each.",
    ),
}


#: Where the picture a shared link shows is served (design.md §12, "A shared link shows
#: the mark", 2026-10-13). One file, for every public page; `serve` answers it.
LINK_PREVIEW_ROUTE = "/link-preview.png"
LINK_PREVIEW = Path(__file__).parent / "assets" / "brand" / "link-preview.png"
LINK_PREVIEW_SIZE = (1200, 630)


def _link_preview(canonical: str = "") -> str:
    """The absolute address of the picture a shared link shows, or nothing.

    A crawler takes `og:image` only as a full address, so it is the page's own origin,
    read off its canonical, or the deployment's public address where a page names none.
    A local build with neither carries no picture rather than a broken one. A meta tag
    is read by a crawler and never fetched by the page, so a reader's page loads nothing
    more for it.
    """
    parts = urlparse(canonical or "")
    if parts.scheme in ("http", "https") and parts.netloc:
        origin = f"{parts.scheme}://{parts.netloc}"
    else:
        origin = os.environ.get("TARGUM_PUBLIC_ADDRESS", "").strip().rstrip("/")
    return f"{origin}{LINK_PREVIEW_ROUTE}" if origin else ""


def _front_door_is_open() -> bool:
    """Whether the waitlist takes an address, for the foot to know."""
    from ..serve import front_door_is_open

    return front_door_is_open()


def donate_url() -> str:
    """The address a Support link goes to, or "" for none (targum-internal#759).

    `TARGUM_DONATE_URL`, a setting and not a secret. Only an https address is drawn, so a
    typo in the environment cannot put a `javascript:` link in the foot of every page.
    """
    address = os.environ.get("TARGUM_DONATE_URL", "").strip()
    return address if address.startswith("https://") else ""


def _door_is_open() -> bool:
    """Whether a stranger may open an account without being let in, for every template
    that draws the waitlist to know (targum-internal#671). `serve.signup_is_open`: the
    switch asked for with plans on, read at call time for the reason the two above are."""
    from ..serve import signup_is_open

    return signup_is_open()


def _google_is_configured() -> bool:
    """Whether this install can finish a Google sign-in, for the join form to know."""
    from .. import google as google_module

    return google_module.configured()


def _connector_is_open() -> bool:
    """Whether targum can be added to Claude or ChatGPT, for the foot to know.

    Read through `serve` at call time rather than imported at module scope: `serve`
    imports this module, and the other direction would be a cycle. The switch is one line
    in `targum.env`, so a value captured at start-up would also be a value that could go
    stale between a deploy and a restart.
    """
    from ..serve import connector_is_open

    return connector_is_open()


def legal_is_public() -> bool:
    """Whether the four legal documents are reachable. Off unless the deployment says so.

    Shut for the alpha the same way the catalogue is shut, and for the same reason it is
    written that way there: built, tested, and deliberately not open yet. Shut means shut
    all the way — the routes answer 404, nothing links to them, and neither robots nor
    the sitemap mentions them. `TARGUM_PUBLIC_LEGAL=1` opens them, which is the switch to
    throw at beta.

    Worth knowing while the switch is off: the documents describe processing that is
    happening now, to an account that exists now. Article 13 wants the notice available
    where the address is collected, and while this is off it is not. That is a decision
    rather than an oversight — David's, taken on 2026-08-30 with the position stated —
    and it stops being one the moment somebody who is not him signs up.
    """
    return os.environ.get("TARGUM_PUBLIC_LEGAL", "").strip().lower() in {"1", "true", "yes"}


def _find_rungs(finds: object | None) -> list[tuple[str, str, int]]:
    """The pool's measured finds by language and rung, the rung by its letter."""
    from ..level import ladder_for

    out: list[tuple[str, str, int]] = []
    for (language, at), n in sorted(getattr(finds, "by_rung", {}).items()):
        ladder = ladder_for(language)
        rungs = ladder.rungs if ladder else ()
        out.append((language, rungs[at].letter if 0 <= at < len(rungs) else str(at), n))
    return out


def back_office_page(
    found: object,
    days: int,
    proposed: list[dict[str, Any]] | None = None,
    wanted: list[dict[str, Any]] | None = None,
    said: str = "",
    joined: list[dict[str, Any]] | None = None,
    incidents: list[Any] | None = None,
    balances: dict[str, dict[str, Any]] | None = None,
    visits: object | None = None,
    told: list[dict[str, Any]] | None = None,
    faults: list[dict[str, Any]] | None = None,
    reader: object | None = None,
    finds: object | None = None,
    fit: list[Any] | None = None,
    withheld: Mapping[str, int] | None = None,
    listed: object | None = None,
    section: str = "overview",
    overview: object | None = None,
) -> str:
    """One of the operator's own pages, at `bo.<domain>`: `section` is which of
    `backoffice.PAGES`, or "reader" for one account's (design.md §12, 2026-11-17).

    Rendered here with everything else rather than in `backoffice.py`, so the one place
    that knows how a targum page is put together stays the one place. `found` is a
    `backoffice.Survey`; it is typed loosely to keep the import one way, since nothing
    in the renderer should need the store.
    """
    from ..accounts import TOLD_STATES
    from ..backoffice import (
        ACCOUNT_SEARCH,
        ACCOUNT_SORTS,
        NEAR_THE_RAIL,
        PAGES,
        READER_ACTIVITY,
        READER_PLANS,
        READER_SORTS,
        WAITING_SEARCH,
        WAITING_SORTS,
        Listing,
        credits,
        page_route,
    )
    from ..catalogue import Kind, Register
    from ..services import SAID_MAX, SERVICES

    read = balances or {}
    # Where the page's list stands, so a link to its next page keeps its search and order
    # (targum-internal#542). A default is left out of the address. Each list is on a page
    # of its own now, so a link carries that list's settings and no other's.
    accounts = getattr(found, "account_listing", None) or Listing(sort="joined")
    still = getattr(found, "waiting_listing", None) or Listing(sort="oldest")
    let_in = getattr(found, "let_in_listing", None) or Listing(sort="oldest")
    unconfirmed = getattr(found, "unconfirmed_listing", None) or Listing(sort="oldest")
    here: dict[str, object] = {}
    if section == "readers" and listed is not None:
        # The Readers table's settings (design's plan, 2026-11-17, PR 4), so its pages
        # keep the search, the order and every filter.
        table = getattr(listed, "listing", Listing(sort="seen"))
        sift = getattr(listed, "filter", None)
        here = {
            ACCOUNT_SEARCH: table.q,
            "sort": "" if table.sort == next(iter(READER_SORTS)) else table.sort,
            "lang": getattr(sift, "language", ""),
            "active": getattr(sift, "active", ""),
            "plan": getattr(sift, "plan", ""),
            "follow": "1" if getattr(sift, "follow", False) else "",
            "flagged": "1" if getattr(sift, "flagged", False) else "",
            "page": table.page,
        }
    elif section == "waitlist":
        here = {
            WAITING_SEARCH: still.q,
            "wsort": "" if still.sort == next(iter(WAITING_SORTS)) else still.sort,
            "wfake": "1" if still.fake else "",
            "wpage": still.page,
            "ipage": let_in.page,
            "upage": unconfirmed.page,
        }

    def bo_url(**changes: object) -> str:
        """This page's address with `changes` made: what is default is dropped."""
        merged = {**here, **changes}
        pairs = [
            (key, str(value))
            for key, value in merged.items()
            if value not in ("", None) and not (key.endswith("page") and int(str(value)) <= 1)
        ]
        return f"{page_route(section)}{'?' + urlencode(pairs) if pairs else ''}"

    services = [
        {
            "id": service.id,
            "name": service.name,
            "used_for": service.used_for,
            "configured": service.configured(),
            "console": service.console,
            "said": read.get(service.id, {}).get("said", ""),
            # Month first, as every other date in the product is written.
            "as_of": _as_of(read[service.id]["at"]) if service.id in read else "",
        }
        for service in SERVICES
    ]
    return (
        _environment()
        .get_template("backoffice.html.j2")
        .render(
            survey=found,
            days=days,
            proposed=proposed or [],
            joined=joined or [],
            wanted=wanted or [],
            said=said,
            # What went wrong lately, newest first (`incidents.py`; targum-internal#24).
            incidents=incidents or [],
            registers=[r.value for r in Register if r is not Register.none],
            kinds=[k.value for k in Kind],
            services=services,
            said_max=SAID_MAX,
            # `visits.Visits`, typed loosely for the reason `found` is.
            visits=visits,
            # Waitlist sign-ups by the day they asked, beside that day's visitors: the
            # one conversion the front door has.
            asked=getattr(found, "asked_by_day", None)
            or Counter(who.asked for who in getattr(found, "waiting_list", [])),
            # Paging, searching and ordering the lists (targum-internal#542).
            accounts_listing=accounts,
            waiting_listing=still,
            let_in_listing=let_in,
            unconfirmed_listing=unconfirmed,
            account_sorts=ACCOUNT_SORTS,
            waiting_sorts=WAITING_SORTS,
            # The Readers table (design's plan, 2026-11-17, PR 4): a
            # `backoffice.ReadersPage`, typed loosely for the reason `found` is.
            listed=listed,
            reader_sorts=READER_SORTS,
            reader_activity=READER_ACTIVITY,
            reader_plans=READER_PLANS,
            bo_url=bo_url,
            # Which page this is, and the bar's (design.md §12, 2026-11-17).
            bo_page=section,
            # `backoffice.Overview`, typed loosely for the reason `found` is.
            overview=overview,
            # What needs doing, counted (design.md §12, 2026-11-17).
            faults_open=sum(1 for row in faults or [] if row.get("since")),
            incidents_today=sum(
                1 for one in incidents or [] if _within_a_day(str(getattr(one, "at", "")))
            ),
            signed=_signed,
            near_share=NEAR_THE_RAIL,
            bo_pages=PAGES,
            bo_route=page_route,
            # One account's credits, at `/back-office/readers/<id>` (targum-internal#543): a
            # `backoffice.Reader`, typed loosely for the reason `found` is.
            reader=reader,
            credits=credits,
            # The pool of web finds (targum-internal#619): a `finds.pool.Survey`, typed
            # loosely for the reason `found` is, and its rungs by their letters.
            finds=finds,
            find_rungs=_find_rungs(finds),
            # Looking up against the estimate, pooled (#612, clause 3.7): `backoffice.Fit`.
            fit=fit or [],
            # Built texts of a kind not listed public, by kind (`kinds.withheld_kinds`).
            withheld=dict(withheld or {}),
            # What readers wrote to us, newest first, and what broke in their browsers,
            # counted by message and page (targum-internal#456, #457).
            told=[dict(row, when=_as_of(int(row["at"]))) for row in told or []],
            told_open=sum(1 for row in told or [] if row.get("state") in ("open", "asked")),
            told_states=TOLD_STATES,
            # What the reader on this page wrote to us, dated as the Overview's are.
            reader_told=[
                dict(row, when=_as_of(int(row["at"]))) for row in getattr(reader, "told", [])
            ],
            # A fault marked fixed folds away until a report comes after the fix.
            faults=[
                dict(
                    row,
                    when=_as_of(int(row["last"])),
                    fixed_on=_as_of(int(row["fixed"])) if row.get("fixed") else "",
                )
                for row in faults or []
            ],
        )
    )


def _within_a_day(stamp: str) -> bool:
    """Whether an incident's ISO time is in the last twenty-four hours."""
    try:
        when = datetime.fromisoformat(stamp)
    except ValueError:
        return False
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return datetime.now(UTC) - when < timedelta(hours=24)


def _signed(n: float, money: bool = False) -> str:
    """A change said with its sign, a true minus for less: "+3", "−1", "±0", "+$1.20"."""
    if money:
        body = f"${abs(n):.2f}"
        if abs(n) < 0.005:
            return "±$0.00"
    else:
        body = f"{abs(round(n)):d}"
        if round(n) == 0:
            return "±0"
    return ("+" if n > 0 else "\u2212") + body


def _as_of(stamp_ms: int) -> str:
    """The day a balance was read, month first: "September 18"."""
    day = datetime.fromtimestamp(stamp_ms / 1000, tz=UTC)
    return f"{day.strftime('%B')} {day.day}"


def legal_page(which: str, address: str = "") -> str:
    """One of the four pages the alpha owes a reader about their own data.

    One template with four states rather than four files, which is the shape
    `signin_page` already uses: they differ in prose and in nothing else, and the three
    hand-written copies of the public footer are what four files cost.
    """
    title, description = LEGAL[which]
    return (
        _environment()
        .get_template("legal.html.j2")
        .render(
            which=which,
            title=title,
            description=description,
            canonical=f"{address}/{which}" if address else "",
            changed=LEGAL_CHANGED,
        )
    )


def _said_here(
    text: str,
    tokens: list[Any],
    lexicon: Any,
    said_marks: dict[str, list[list[object]]],
    sid: str,
    bare: str,
    to_bare: Any,
) -> dict[int, str]:
    """A French row's words as said there (targum-internal#266): each word's reading for the
    card, keyed by where it starts, and the row's marks for the "as said" switch, measured
    as the word rows are."""
    from ..annotate import french_said

    said = french_said.sentence(text, list(tokens), lexicon)
    drawn: list[list[object]] = []
    for start, end, kind, consonant in french_said.marks(text, list(tokens), said):
        first, last = js_span(bare, *map_span(start, end, to_bare))
        drawn.append([first, last, kind, consonant] if consonant else [first, last, kind])
    said_marks[sid] = drawn
    return {token.start: one.as_said for token, one in zip(tokens, said, strict=True) if one.ipa}


def _governed_lines(tokens: Sequence[Token]) -> dict[int, str]:
    """The grammar-line additions for one segment, keyed by `id(token)`.

    A verb gets `Takes=` and the prepositions it takes here; its argument, and the
    preposition's own word where it has one, get `Governor=` and the verb's dictionary
    form with `Prep=` (design.md §12, "Governed prepositions on the card", 2026-10-13).
    Empty for every segment with no syntax, which is every language but Hebrew."""
    from ..annotate.governed import governed

    out: dict[int, list[str]] = {}
    takes: dict[int, list[str]] = {}
    for pair in governed(tokens):
        verb = tokens[pair.verb]
        if pair.preposition not in takes.setdefault(pair.verb, []):
            takes[pair.verb].append(pair.preposition)
        said = [f"Governor={verb.lemma}", f"Prep={pair.preposition}"]
        for at in (pair.argument, pair.marker):
            if at is not None:
                out.setdefault(id(tokens[at]), list(said))
    for at, prepositions in takes.items():
        out.setdefault(id(tokens[at]), []).append("Takes=" + ",".join(prepositions))
    return {key: "|".join(parts) for key, parts in out.items()}


def _vav_line(biblical: bool, token: Token, text: str) -> str:
    """`Vav=Cons` for a Biblical word that opens with the narrative vav, which the card
    says and the vav lens lights: Hebrew's eighth hard spot (targum-internal#449,
    2026-10-21). Read off the pointed text the page carries (`annotate.vav_consecutive`),
    so a text annotated before the rule shows it without being annotated again, and a
    verse Open Scriptures could not line up shows it too.

    Biblical only, as the spot is declared: modern Hebrew does not use the form. Where
    the annotator says the word is something other than a verb, it is not marked: the
    rule's misses are nouns paired with ו (וָאָרֶץ, וָאֵפֶר), so the floor, which scores
    the rule alone, is the lower bound of what ships."""
    if not biblical or token.pos not in (None, "", "VERB", "AUX"):
        return ""
    if "Vav=Cons" in (token.feats or ""):
        return ""
    from ..annotate.vav_consecutive import consecutive

    return "Vav=Cons" if consecutive(text[token.start : token.end]) else ""


def _state_line(aramaic: bool, token: Token, text: str, after: Token | None = None) -> str:
    """`State=Emph`, `State=Abs` or `State=Cstr` for an Aramaic word whose form says its
    state, which the state lens lights one state at a time: Aramaic's second hard spot
    (design.md §12, "Aramaic's lenses", 2026-10-25). מַלְכָּא is "the king", and the "the" is
    the ending, where a reader from Hebrew looks for ה־; שְׁנִין is "years", with none; בְּנֵי
    is "sons of", bound to the word after it, which `after` is.

    Read off the pointed text the page carries (`annotate.aramaic_state`), so Onkelos shows
    it without being annotated again. A name is never lit: its state is not the point."""
    if not aramaic or token.entity or token.pos == "PROPN":
        return ""
    from ..annotate.aramaic_state import state

    next_word = text[after.start : after.end] if after is not None else ""
    named = after is not None and (bool(after.entity) or after.pos == "PROPN")
    said = state(text[token.start : token.end], next_word, named)
    return f"State={said}" if said else ""


def _stem_line(aramaic: bool, token: Token, text: str) -> str:
    """`Stem=Pael` and the like for an Aramaic verb whose form says its stem, which the
    card names as Hebrew's binyan is named: Aramaic's fifth hard spot (design.md §12,
    "Aramaic has a hard-spot list", 2026-10-25). Read off the pointed text the page carries
    (`annotate.aramaic_stems`), so Onkelos shows it without being annotated again. A name
    is never given one."""
    if not aramaic or token.entity or token.pos == "PROPN":
        return ""
    from ..annotate.aramaic_stems import stem

    said = stem(text[token.start : token.end])
    return f"Stem={said}" if said else ""


def _short_line(aramaic: bool, token: Token, text: str, shorts: dict[str, list[list[str]]]) -> str:
    """`Short=א״ר` for an Aramaic word written short, its full forms put in `shorts` for
    the card to write out: Aramaic's sixth hard spot (design.md §12, "Abbreviations
    written out", 2026-10-25). Read off the text the page carries, the geresh after the
    word taken in (`annotate.aramaic_abbreviations`), so a text on the shelf writes its
    abbreviations out without being annotated again."""
    if not aramaic:
        return ""
    from ..annotate.aramaic_abbreviations import expansions, span

    start, end = span(text, token.start, token.end)
    form = re.sub(r"[֑-ׇ]", "", text[start:end])
    said = expansions(form)
    if not said:
        return ""
    shorts.setdefault(form, [[full, sense] for full, sense in said])
    return f"Short={form}"


def _participle_line(aramaic: bool, token: Token, text: str) -> str:
    """`Ptc=Pres` for an Aramaic participle, which Aramaic uses as its present, with
    `Encl=1s` and the like for a pronoun fused onto its end and `Ka=Yes` for קָא written
    onto its front: Aramaic's fourth hard spot (design.md §12, "Aramaic has a hard-spot
    list", 2026-10-25), on the card. Read off the pointed text the page carries
    (`annotate.aramaic_participle`), so Onkelos shows it without being annotated again. A
    name is never read."""
    if not aramaic or token.entity or token.pos == "PROPN":
        return ""
    from ..annotate.aramaic_participle import reading

    found = reading(text[token.start : token.end])
    if found is None:
        return ""
    parts = ["Ptc=Pres"]
    if found.enclitic:
        parts.append(f"Encl={found.enclitic}")
    if found.ka:
        parts.append("Ka=Yes")
    return "|".join(parts)


def _particle_line(aramaic: bool, token: Token) -> str:
    """`Particle=D` for an Aramaic word that is or starts with ד־, and `Particle=Yat` for
    the object marker, which the particles lens lights one at a time (design.md §12,
    "Aramaic's lenses", 2026-10-25). Read off what the annotator found: the hand table's
    headword and the prefixes it took off (`annotate.aramaic_particles`)."""
    if not aramaic:
        return ""
    from ..annotate.aramaic_particles import particle

    said = particle(token)
    return f"Particle={said}" if said else ""


def _is_gemara(ref: str) -> bool:
    from ..ingest.fetch.sefaria import tractate_of

    return tractate_of(ref) is not None


def _tongue_of(segment: Segment | None, token: Token, language: str) -> str | None:
    """The language of the clause a word stands in, where its segment has clauses
    (targum-internal#779); None for a segment without them."""
    if segment is None:
        return None
    return segment.language_at(token.start, language).split("-")[0].lower()


def _move_lines(text: str, tokens: list[Token]) -> dict[int, str]:
    """`Move=source|Term=תא שמע` for each word of an argument term in a line of the Gemara,
    the term as the hand table files it, unpointed, which the card names and
    the moves lens lights one move at a time: Aramaic's seventh hard spot (design.md §12,
    "Aramaic's lenses", 2026-10-25). Read off the words (`annotate.aramaic_moves`), so a
    text already annotated shows it without being annotated again. Only the term is
    marked, never the clause after it."""
    from ..annotate.aramaic_moves import moves

    found = moves(text, [(token.start, token.end) for token in tokens])
    out: dict[int, str] = {}
    for token, (move, term) in zip(tokens, found, strict=True):
        if move:
            out[id(token)] = f"Move={move}|Term={term}"
    return out


def _arc_suffix_line(aramaic: bool, token: Token, text: str) -> str:
    """`Ending=3` for an Aramaic word with a pronoun on the end, the ending's letters
    counted, which the suffix lens lights and leaves the stem plain: Aramaic's third hard
    spot (design.md §12, "Aramaic's lenses", 2026-10-25). Read off the pointed text the
    page carries (`annotate.aramaic_suffixes`); never on a name."""
    if not aramaic or token.entity or token.pos == "PROPN":
        return ""
    from ..annotate.aramaic_suffixes import suffix_letters

    n = suffix_letters(text[token.start : token.end])
    return f"Ending={n}" if n else ""


def _suffix_line(hebrew: bool, token: Token, text: str) -> str:
    """`Pron=before them` for a Hebrew word with a pronoun on the end, which the card says
    and the suffix lens lights: Hebrew's ninth hard spot (targum-internal#450, 2026-10-21).
    Read off the pieces line and the word as the page writes it (`annotate.suffixes`), so a
    text annotated before the reading names its suffixes without being annotated again.

    Both registers: the pieces line is DICTA's in modern text and Open Scriptures' cut in a
    verse it tagged, and the reading knows which it is looking at. Hebrew only, by the
    segment's language, because Aramaic writes its suffixes otherwise."""
    if not hebrew or not token.built:
        return ""
    from ..annotate.suffixes import reading, said

    code = reading(
        surface=token.surface,
        built=token.built,
        pos=token.pos,
        lemma=token.lemma,
        pointed=text[token.start : token.end],
    )
    words = (
        said(code, pos=token.pos, lemma=token.lemma, built=token.built, lexeme=token.lexeme)
        if code
        else ""
    )
    return f"Pron={words}" if words else ""


def _order_lines(text: str, tokens: Sequence[Token]) -> dict[int, str]:
    """The grammar-line addition for a Russian subject that comes after its verb, keyed by
    `id(token)`: `Order=VS`, which the word-order lens lights (design.md §12, "Subjects
    after their verb, on a lens", 2026-10-13). Read off the stored grammar
    (`annotate.word_order`), so a text annotated before this shows it as it is."""
    from ..annotate.word_order import inverted

    return {id(tokens[one.subject]): "Order=VS" for one in inverted(text, tokens)}


def _register_lines(text: str, tokens: Sequence[Token]) -> dict[int, str]:
    """The grammar-line additions for French register, keyed by `id(token)`: French's
    seventh hard spot (`annotate/french_register.py`). A negator said without *ne* gets
    `Reg=NeDrop` and the formal clause as `Formal=`; every *on* gets `On=We` where the
    sentence says it is "we", `On=Open` where it does not. Read off the words, so a text
    annotated before the rule says it without being annotated again."""
    from ..annotate.french_register import Word, lines

    words = [
        Word(token.start, token.end, token.surface, token.pos, token.feats) for token in tokens
    ]
    return {id(tokens[at]): line for at, line in lines(text, words).items()}


def _family_at(
    token: object,
    families: list[list[list[str]]],
    family_at: dict[str, int],
) -> int:
    """Where this word's family sits in the page's own list, or 0 for none.

    A word of the Tanakh, which the tagging names by its Strong's number, has the family
    Strong's derivations give it, across parts of speech: מֶלֶךְ with מָלַךְ, מַמְלָכָה and
    מַלְכָּה, each row its headword and its part of speech (`oshb.family`,
    targum-internal#591). Keyed by the number, so two roots spelled alike are two
    families. A word Strong's gives no family keeps the verb family below.

    Otherwise a verb's: keyed on the lemma and its binyan together, which is what the
    family is worked out from: two verbs spelled alike in different binyanim have
    different families, and `כתב` is both.
    """
    from ..annotate.paradigms import SIBLINGS, family_of

    lexeme = str(getattr(token, "lexeme", "") or "").strip()
    if lexeme:
        from ..annotate import oshb

        key = f"H{lexeme.split(' ')[0]}"
        if family_at.get(key):
            return family_at[key]
        rows: list[list[str]] = []
        for member in oshb.family(lexeme):
            written = oshb.headword(member)
            if written and all(written != row[0] for row in rows):
                rows.append([written, oshb.kind(member)])
            if len(rows) == SIBLINGS:
                break
        if rows:
            families.append(rows)
            family_at[key] = len(families) - 1
            return family_at[key]

    lemma = str(getattr(token, "lemma", "") or "")
    binyan = str(getattr(token, "binyan", "") or "")
    if not lemma or not binyan or getattr(token, "pos", "") != "VERB":
        return 0
    key = f"{lemma}\u0000{binyan}"
    if key in family_at:
        return family_at[key]
    kin = family_of(lemma, binyan)
    if not kin:
        family_at[key] = 0
        return 0
    families.append([[written, name] for written, name in kin])
    family_at[key] = len(families) - 1
    return family_at[key]


def _paradigm_at(
    token: object,
    tables: list[list[list[object]]],
    table_at: dict[str, int],
    feature_at: dict[str, int],
    written: tuple[str, ...] = (),
    said: tuple[tuple[str, str, str], ...] = (),
    seen: str = "",
) -> int:
    """Where this word's conjugations sit in the page's own tables, or 0 for none.

    Only Hebrew verbs, and only where the lookup is unambiguous — `Table.of` answers None
    for a spelling two verbs share that nothing settles, because choosing between them
    would be guessing and a wrong table is worse than no table.

    The binyan goes with it (targum-internal#307). Hebrew writes two binyanim of a root
    identically without points, so `הלך` is both הָלַךְ and הִלֵּךְ and the source cannot say
    which; the binyan targum worked out for this word can, and it is what takes the table
    from 55.4% of the shelf's verb tokens to 72.4%. It is a fact about the lemma's
    analysis rather than about this occurrence, so it keys the cache beside the lemma.

    `seen` is this occurrence's own pointed form (`paradigms.pointed_form`), and it is
    passed per occurrence, never for the lemma (decided 2026-10-03, targum-internal#307):
    the table drawn once for the word is drawn without it, so the first occurrence on the
    page does not decide for the others, and each occurrence whose vowels name a verb —
    or refuse the word's — carries its own (`paradigmsHere`). It keys the cache too.

    `written` is every form this word takes on the page, which is the other way round:
    all of them have a say, so none decides for the rest (targum-internal#307, 2026-09-27).
    It is asked only where the word has no binyan, against how targum's own tagging reads
    each form elsewhere on the shelf — and one form read as a different verb refuses the
    table for all of them. It keys the cache with the lemma, because two words with the
    same lemma can be written differently on one page.

    `said` is the same forms with the grammar each occurrence was tagged with, and it is
    asked whatever the binyan: a participle tagged present names its verb where the
    source has two spelled alike, and refuses a binyan that says otherwise
    (targum-internal#307). Every occurrence has its say, as with `written`, so it keys
    the cache too. Its surface rides along only for the dot on a ש, which is a letter
    and not a pointing: shin against sin is the same for every occurrence of a word.
    """
    from ..annotate.paradigms import table as paradigm_table

    lemma = str(getattr(token, "lemma", "") or "")
    if not lemma or getattr(token, "pos", "") != "VERB":
        return 0
    binyan = str(getattr(token, "binyan", "") or "")
    infinitive = "VerbForm=Inf" in str(getattr(token, "feats", "") or "")
    key = f"{lemma}\u0000{binyan}" + ("\u0000\u0003inf" if infinitive else "")
    if not binyan and written:
        key += "\u0000" + "|".join(sorted(set(written)))
    if said:
        key += "\u0000" + "|".join(sorted({"\u0001".join(one) for one in said}))
    if seen:
        key += "\u0000\u0002" + seen
    if key in table_at:
        return table_at[key]
    found = paradigm_table().of(
        lemma, seen=seen, binyan=binyan or None, written=written, said=said, infinitive=infinitive
    )
    if found is None:
        table_at[key] = 0
        return 0
    # One verb reached from two words — `אומר` and `אמר` both read as אָמַר — ships once.
    drawn = f"\u0001{id(found)}"
    if drawn in table_at:
        table_at[key] = table_at[drawn]
        return table_at[key]
    rows: list[list[object]] = []
    for form in found.forms:
        codes = []
        for feature in form.features:
            if feature not in feature_at:
                feature_at[feature] = len(feature_at)
            codes.append(feature_at[feature])
        rows.append([form.written, codes])
    tables.append(rows)
    table_at[key] = table_at[drawn] = len(tables) - 1
    return table_at[key]


def signin_page(
    *,
    landing: str = "",
    token: str = "",
    expired: bool = False,
    language: str = "en",
    said: str = "",
    asked: str = "",
    connecting: str = "",
    again: str = "",
    closing: bool = False,
    lost: bool = False,
    back: str = "",
    join: str = "",
    address: str = "",
    heading: str = "",
    email: str = "",
) -> str:
    """The door. Three states, one template.

    Empty is the sign-in form. `landing` is the page an emailed link opens, naming the
    account it would sign in without having spent anything to find out. `expired` is
    what a link that has been used or has aged out arrives at, which is a normal thing
    to hit rather than an error.

    `connecting` is the line that says why they are here when Claude or ChatGPT sent
    them — "Sign in to finish connecting Claude" — said by the server, which is what
    knows (copy audit, 2026-09-28).

    `again` is where Sign in again goes, for a sign-in that took too long, so `said` is
    drawn as a panel with that one button; `closing` is the whole page an account in its
    grace period meets at every door (design.md §12, 2026-10-09).

    `back` is the room a signed-out reader was turned away from (design.md §12,
    2026-10-11), already checked as one of ours by `serve.safe_next`: the form posts it
    with the address, and the mailed link's page posts it with the press.

    `join` is where the waitlist is, for "New here? Join the waitlist" under the heading
    (beta review PUB-05, 2026-11-03): only where an address must have been invited and
    the front door takes one, so a stranger learns that before typing, not after.

    `address` is the public origin, for the head every public page carries: its
    canonical and the picture a shared link shows (design's #477 pass, P2-13).

    `heading` stands over the form in place of "Sign in to targum", and `email` fills
    its field: an old waitlist mail opened once the door is open lands here, "targum is
    open now" over the address it joined with (targum-internal#477, C).
    """
    from .. import google as google_module

    words = page_words(language)
    return (
        _environment()
        .get_template("signin.html.j2")
        .render(
            t=words,
            # What targum is, the front door's own line: the page a shared sign-in link
            # opens says so to a stranger, as every other public page does.
            description=words(
                "landing.head.description",
                "Learn modern and biblical Hebrew from videos, podcasts and books, or bring "
                "your own. Vowels on every word, English beside every line, and any word "
                "explained the moment you tap it.",
            ),
            canonical=f"{address.rstrip('/')}/account/signin" if address else "",
            page_language=_page_language(language),
            asked=asked,
            landing=landing,
            token=token,
            expired=expired,
            said=said,
            again=again,
            closing=closing,
            lost=lost,
            connecting=connecting,
            back=back,
            join=join,
            heading=heading,
            email=email,
            # Only where this install can finish a Google sign-in. A door that fails at
            # its last step is worse than a door that is not there (#304).
            google=google_module.configured(),
            strings=script_strings(language, "signin."),
        )
    )


def _clock(minutes: int, language: str) -> str:
    """Minutes as a reader reads a stretch of audio: "5 h 54 min", "2 h", "40 min"."""
    t = page_words(language)
    hours, rest = divmod(max(0, int(minutes)), 60)
    if hours and rest:
        return str(t("playlists.hours-minutes", "{h} h {m} min", h=hours, m=rest))
    if hours:
        return str(t("playlists.hours", "{h} h", h=hours))
    return str(t("library.minutes", "{n} min", n=rest))


def approve_page(
    *,
    client: str,
    scopes: list[dict[str, str]],
    spends: bool,
    query: str,
    redirect: str,
    language: str = "en",
    email: str = "",
    left: int | None = None,
    back: str = "",
    already: bool = False,
) -> str:
    """Where a reader grants a connector its scopes (targum-internal#80).

    The one press design.md §12 rests on ("The grant is one press, and chatting is
    included", 2026-09-24): every scope the app asked for, in words, granted together by
    Connect. Chatting is said to be included rather than costed, because a message rounds
    to no credits at all.

    `client` is the name the client registered, which is the client's claim about itself
    and not a fact about who it is — dynamic registration means a stranger wrote it. So
    the host the reader will be sent back to stands beside the press, in bold: a client
    that calls itself "targum" still says where it lives.

    `query` is the original authorization request, carried through the form so the press
    can be read again from it. Nothing on the grant is taken from the form itself; see
    `serve.Handler._oauth_approve` for why that matters.

    `email` is who is signed in, said with Not you? beside it, and `left` the credits
    the month has left, None where the reader is held to no allowance (design.md §12,
    "The connector's pages are the boards'", 2026-10-09). `back` is the day they come
    back, from the same month boundary the claim counts from: with none left the well
    says they are used and when they return, never "0 credits, about 0 min" (§12, "A
    spending press says what it spends", 2026-11-03; targum-internal#721).

    `already` is whether this reader has this app connected now, so the page says that
    connecting again replaces what it may do (#721 P2-3; §12, 2026-11-14).
    """
    parsed = urlparse(redirect)
    host = parsed.netloc or redirect
    t = page_words(language)
    return (
        _environment()
        .get_template("approve.html.j2")
        .render(
            t=t,
            tn=page_counts(language),
            page_language=_page_language(language),
            email=email,
            left=left,
            back=back,
            already=already,
            clock=_clock(left or 0, language),
            client=client,
            scopes=scopes,
            spends=spends,
            query=query,
            host=Markup('<b class="host">{}</b>').format(host),
        )
    )


def press_page(
    job: dict[str, Any],
    language: str = "en",
    credits: dict[str, Any] | None = None,
    token: str = "",
) -> str:
    """Where a quote made through a connector is pressed (targum-internal#80).

    In the chat a quote becomes a card in the thread and the card's button posts
    `/build`. Over a connector there is no thread of ours, so the quote comes back
    carrying a link to this — the same quote, the same press, on a page targum drew.
    `Handler._build` stays the only path to `Library.claim`.

    `job` is `Job.state()`, so this page and the chat's card are drawn from one shape and
    cannot drift into saying different things about the same build.

    `tn` because this page counts out loud and got it wrong: a one-minute video read
    "Uses 1 minutes of your hours" (2026-09-23, §12). Every counted line here goes through
    it, including the ones the credits vocabulary will replace.

    In the app's shell since 2026-10-09 (design.md §12, "The connector's pages are the
    boards'"): `credits` is what the month has left beside the cost, as the subscription's
    confirm page says it, and `token` the bar's key where the request carried one.
    """
    left = (credits or {}).get("left")
    return (
        _environment()
        .get_template("press.html.j2")
        .render(
            t=page_words(language),
            tn=page_counts(language),
            page_language=_page_language(language),
            job=job,
            credits=credits or {},
            cost=credits_of(float(job.get("seconds") or 0)) if job.get("audio") else 0,
            clock=_clock(int(left or 0), language),
            # `press.js` narrates the build and says how much longer, so it says
            # sentences — and said them in English on a Russian page until this was
            # passed, because nothing had handed the page a `TargumStrings`. The bar's
            # scripts say theirs from the same catalogue.
            strings=script_strings(language),
            token=token,
            names=_language_names(language),
        )
    )


def credits_of(seconds: float) -> int:
    """The credits a recording of this many seconds uses: a credit is a minute, and any
    part of a minute is a whole one, so twenty seconds of audio is never "0 credits"."""
    return math.ceil(max(0.0, float(seconds or 0)) / 60 - 1e-9)


def set_page(
    playlist: dict[str, Any],
    jobs: list[dict[str, Any] | None],
    language: str = "en",
    refused: str = "",
    balance: dict[str, Any] | None = None,
    token: str = "",
) -> str:
    """Where a set a model quoted is pressed, as one (targum-internal#365).

    `press_page` for a list: each text with what it uses, the total, and one button that
    claims them all or none (design.md §12). `jobs` runs beside `playlist["items"]` —
    each item's `Job.state()`, or None where the item was already on the shelf. No
    script: a text is unticked with a checkbox and the press is a form post, so the page
    is the same with script off, and the CSP has nothing to hash but the styles.
    """
    rows = []
    total = 0
    for item, job in zip(playlist.get("items") or [], jobs, strict=False):
        credits = credits_of(float(job.get("seconds") or 0)) if job and job.get("audio") else 0
        stage = "ready" if job is None and item.get("reader") else (job or {}).get("stage", "")
        if item.get("failed"):
            stage = "failed"
        if stage == "ready" and job is not None:
            total += credits
        rows.append({"item": item, "job": job, "credits": credits, "stage": stage})
    waiting = [row for row in rows if row["job"] is not None and row["stage"] == "ready"]
    # Anything claimed and not yet settled is being made, whatever step it is on.
    making = [
        row
        for row in rows
        if row["job"] is not None
        and row["stage"] not in ("ready", "done", "failed", "blocked")
        and not row["item"].get("reader")
    ]
    first = next(
        (
            row["item"]
            for row in rows
            if row["item"].get("reader") and not row["item"].get("failed")
        ),
        None,
    )
    return (
        _environment()
        .get_template("set.html.j2")
        .render(
            t=page_words(language),
            tn=page_counts(language),
            page_language=_page_language(language),
            playlist=playlist,
            rows=rows,
            waiting=waiting,
            making=making,
            first=first,
            total=total,
            refused=refused,
            # The app's shell since 2026-10-09 (design.md §12, "The connector's pages are
            # the boards'"): the month's credits beside the total, and the bar.
            credits=balance or {},
            strings=script_strings(language),
            token=token,
            names=_language_names(language),
        )
    )


def connect_page(
    language: str = "en",
    address: str = "",
    signed_in: bool = False,
    asked: str = "",
    token: str = "",
    connected: list[str] | None = None,
) -> str:
    """targum in Claude and ChatGPT: what it does, and how to add it (#80).

    A public page, so §6's selling register applies and the feature names we use inside
    the team do not. "MCP" is on it once, in the steps, because that is what the menu the
    reader has to find is called.

    Note 2 of 2026-09-22 is the design: assume this is their first connector of any kind.
    One block a host, each with its own steps, and nothing detected — a reader in the
    wrong block can see that they are, which is not true of a page that chose for them.

    `signed_in` decides the shell (design.md §12, "The connector's pages are the
    boards'", 2026-10-09): a reader meets the page in the app's bar and foot, a stranger
    in the public ones, told that connecting needs an account — accounts come off the
    waitlist, and a stranger sent to the steps would otherwise meet a sign-in door they
    cannot get through.

    `connected` is the names of the apps a signed-in reader has connected, "" for one
    that gave none (`serve.connected_names`). Where there are any, the hero says which
    and links to Your account, where an app is disconnected (design.md §12, "A signed-in
    reader's /connect says what is connected", 2026-11-14). Empty, the page is as it was.
    """
    shelf_n = hebrew_shelf_size()
    said = page_words(language)
    apps = [str(name or said("connect.page.an-app", "an app")) for name in connected or []]
    if len(apps) > 1:
        apps_said = (
            ", ".join(apps[:-1]) + " " + str(said("connect.page.and", "and")) + " " + apps[-1]
        )
    else:
        apps_said = apps[0] if apps else ""
    # Its own address per language, like every other public page (#188): a crawler
    # cannot be told two languages of this exist unless each has a URL.
    here, alternates = _addressed_in(f"{address.rstrip('/')}/connect" if address else "", language)
    return (
        _environment()
        .get_template("connect-desk.html.j2" if signed_in else "connect.html.j2")
        .render(
            t=said,
            page_language=_page_language(language),
            tn=page_counts(language),
            library_n=shelf_n,
            library_count=_grouped(shelf_n, language),
            title=said("connect.head.title", "targum in Claude and ChatGPT"),
            description=said(
                "connect.head.description",
                "Learn Hebrew in Claude, ChatGPT and the AI you already use. It talks to "
                "you at your level and shows you how to fix each mistake.",
            ),
            signed_in=signed_in,
            joined_from="/connect",
            asked=asked,
            canonical=here,
            alternates=alternates,
            address=address,
            # Copied, through `strings.js`; and, in the app's shell, everything the bar's
            # scripts say.
            strings=script_strings(language) if signed_in else script_strings(language, "connect."),
            token=token,
            names=_language_names(language),
            connected=apps_said if signed_in else "",
        )
    )


def connect_refused_page(language: str = "en") -> str:
    """A Connect that could not be read, said to the reader instead of to the client.

    Its own page rather than a redirect carrying an error: the request that failed is
    one we could not verify, so the address it asked to be sent back to is an address
    nobody has checked. The reason is one catalogue line; the client's own description
    of what was wrong is for the log, not the reader.
    """
    return (
        _environment()
        .get_template("connect_refused.html.j2")
        .render(t=page_words(language), page_language=_page_language(language))
    )


def progress_page(token: str, language: str = "en") -> str:
    """Everything kept, with what it adds up to.

    Built from the browser's own store like the start page, because that is where a
    word list lives; the server only hands over the page. `language` is the one its own
    words and the bar are said in (targum-internal#184): one rendering a language, chosen
    per request by `Handler._desk`.
    """

    return (
        _environment()
        .get_template("progress.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            token=token,
            languages=_language_names(language),
            # The week's issue, if there is a readable one. Learn is the only surface
            # that knows who is reading, so it is the only one that can open the digest
            # at the reader's own rung rather than asking them to pick a level — see
            # `charts.levelFor`. Absent where no issue has been published and built.
            weekly=_this_week(),
            strings=script_strings(language, "progress.", "vocab."),
            # What you can read offers Home's find, which exists only behind its switch
            # (design.md §12, "Progress leads with what you can read", 2026-11-08).
            find_button=_find_button(),
        )
    )


#: The Writings' Hebrew names, which the parasha corpus never needed: `parasha.cut` holds
#: the Torah's and the Prophets', by the English names the chapter file uses too.
KETUVIM = {
    "Psalms": "תהילים",
    "Proverbs": "משלי",
    "Job": "איוב",
    "Song of Songs": "שיר השירים",
    "Ruth": "רות",
    "Lamentations": "איכה",
    "Ecclesiastes": "קהלת",
    "Esther": "אסתר",
    "Daniel": "דניאל",
    "Ezra": "עזרא",
    "Nehemiah": "נחמיה",
    "I Chronicles": "דברי הימים א",
    "II Chronicles": "דברי הימים ב",
}

#: The Hebrew count: twenty-four books, so the four the printed Bible splits are one
#: each on the map. By the chapter file's name, to the book it is part of and what its
#: half is called there. The Twelve stay twelve, as the issue asks.
ONE_BOOK = {
    "I Samuel": ("Samuel", "שמואל", "I"),
    "II Samuel": ("Samuel", "שמואל", "II"),
    "I Kings": ("Kings", "מלכים", "I"),
    "II Kings": ("Kings", "מלכים", "II"),
    "Ezra": ("Ezra–Nehemiah", "עזרא ונחמיה", "Ezra"),
    "Nehemiah": ("Ezra–Nehemiah", "עזרא ונחמיה", "Nehemiah"),
    "I Chronicles": ("Chronicles", "דברי הימים", "I"),
    "II Chronicles": ("Chronicles", "דברי הימים", "II"),
}


def tanakh_map() -> list[dict[str, Any]]:
    """The Tanakh as the map draws it: three parts, their books in the Hebrew order and
    count, and every chapter with where it is read (targum-internal#144).

    A chapter's address is its book's catalogue door with the chapter's first verse on
    it, `/open/genesis#12:1`: the door opens the reader's copy, and its contents page
    sends `#12:1` on to the file that holds it. A book the catalogue does not have has
    no address, and the map draws it as unavailable rather than as unknown. The portion
    a Torah chapter falls in is the one its first verse is read in, as the book's own
    contents page files it.
    """
    from .. import catalogue as catalogue_module
    from .. import coverage as coverage_module
    from ..parasha.cut import BOOKS, NEVIIM

    hebrew = {**BOOKS, **NEVIIM, **KETUVIM}
    counted = coverage_module.read_map()
    from ..parasha import build as corpus

    # Where the portions are built, the Torah is read as them (targum-internal#446).
    as_portions = bool(corpus.readable())
    parts: dict[str, list[dict[str, Any]]] = {}
    for book, part, chapters in counted.books:
        entry = catalogue_module.matching(f"sefaria:{book}")
        door = f"/open/{entry.id}" if entry is not None and entry.language == "he" else ""
        starts = _portion_starts(book) if part == "torah" else []
        run = []
        for number in range(1, chapters + 1):
            ref = f"{book} {number}"
            chapter = counted.chapters.get(ref)
            portion = next(
                (s for s in reversed(starts) if (s.chapter, s.verse) <= (number, 1)), None
            )
            run.append(
                {
                    "ref": ref,
                    "number": number,
                    "verses": chapter.verses if chapter else 0,
                    "language": chapter.language if chapter else "he",
                    # The Torah is read as its portions (targum-internal#446): a chapter
                    # opens the one its first verse is read in, at that verse.
                    "href": (
                        f"/torah/{book}.{number}.1"
                        if part == "torah" and as_portions
                        else f"{door}#{number}:1"
                        if door
                        else ""
                    ),
                    "portion": portion.name if portion else "",
                }
            )
        name, whole, half = ONE_BOOK.get(book, (book, hebrew.get(book, ""), ""))
        books = parts.setdefault(part, [])
        if books and books[-1]["name"] == name:
            books[-1]["halves"].append({"book": book, "mark": half, "chapters": run})
            continue
        books.append(
            {
                "name": name,
                "hebrew": whole,
                "halves": [{"book": book, "mark": half, "chapters": run}],
            }
        )
    return [{"part": part, "books": books} for part, books in parts.items()]


def tanakh_year() -> list[dict[str, Any]]:
    """The Torah's year of portions, for the strip above the map (targum-internal#144).

    The cycle in the order it is read, each portion with the chapters it is read from
    (`parasha.build.chapters_of`), its Library row, and how many chapters it spans so the
    strip can be drawn in proportion. Nothing where the parasha corpus is not on this
    machine: the map then has no strip, which is true.
    """
    try:
        from ..parasha import build as corpus

        listed = corpus.load().listed()
    except Exception:  # noqa: BLE001 - a missing corpus is a map without its strip
        return []
    year = []
    for portion in listed:
        chapters = corpus.chapters_of(portion)
        if not chapters:
            continue
        year.append(
            {
                "slug": portion.slug,
                "name": portion.name,
                "hebrew": portion.hebrew,
                "chapters": chapters,
                # Its reader at its first verse, as a chapter square opens it, rather than
                # the portion's page (targum-internal#446).
                "href": "/torah/"
                + re.sub(r"[ :]", ".", portion.opening_ref or portion.summary.partition("-")[0]),
            }
        )
    return year


def _portion_starts(book: str) -> list[Any]:
    """Where each portion begins in one book of the Torah, or nothing where the parasha
    corpus is not on this machine: the card then names no portion, which is true."""
    try:
        from ..parasha.build import portions_for

        return portions_for(book)
    except Exception:  # noqa: BLE001 - a missing corpus is a card with one line fewer
        return []


def tanakh_map_page(token: str, language: str = "en") -> str:
    """Every chapter of the Tanakh, shaded by how much of it the reader knows
    (targum-internal#144).

    Built once, like the other desk pages: the books, the chapters and their addresses
    are the same for everyone, and the shading is asked for by `tanakh.js` from
    `/tanakh-map.json`, which answers for whoever is signed in. `steps` is where the ramp
    turns, handed to the script so the page and the server count one way.
    """
    from ..coverage import MAP_STEPS

    return (
        _environment()
        .get_template("tanakh.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            token=token,
            languages=_language_names(language),
            parts=tanakh_map(),
            year=tanakh_year(),
            steps=list(MAP_STEPS),
            strings=script_strings(language, "tanakh."),
        )
    )


#: One catalogue, one name for it. There were two — a Library and a Beit Midrash — and
#: the split made the Tanakh harder to find rather than easier to avoid. What the Beit
#: Midrash was for is now a tag on the entries themselves.
#: What each level of the weekly is, for somebody choosing one before they can read any
#: of it. Short, second person, and about the Hebrew rather than about the reader: a
#: level named after the person reading it grades them, which the voice rules refuse.
WEEKLY_LEVELS: dict[str, str] = {
    "aleph": (
        "Short sentences, one clause each, in the present and past. Every place and "
        "person is explained in a few words the first time it appears."
    ),
    "bet": (
        "Ordinary reporting, the way a news site writes when it isn't trying to be "
        "difficult: longer sentences, past and future."
    ),
    "gimel": (
        "Not simplified: official statements quoted as they were said, idioms, and the "
        "sentences a real paper uses. The week's biggest story runs at length."
    ),
}


#: The three parts of the Tanakh as a catalogue byline spells them ("Ketuvim · Ruth"), and
#: the key each is said by on the Tanakh page.
_TANAKH_PARTS = {
    "Torah": "tanakh.page.torah",
    "Nevi'im": "tanakh.page.prophets",
    "Ketuvim": "tanakh.page.writings",
}


def _place_in(byline: str, language: str) -> str:
    """A byline that is a book's place ("Ketuvim · Ruth") in the page's language, with
    the book names David chose for Russian on 2026-10-21 (`reference.*`); anything else,
    and any place a part of which has no key, exactly as the catalogue wrote it."""
    from ..strings import SOURCE
    from ..strings import catalogue as strings_in

    part, dot, book = byline.partition(" · ")
    if not dot or language == SOURCE or part not in _TANAKH_PARTS:
        return byline
    key = "reference." + book.lower().replace(" ", "-")
    said = strings_in(language)
    if not said.get(key) or not said.get(_TANAKH_PARTS[part]):
        return byline
    return f"{said[_TANAKH_PARTS[part]]} · {said[key]}"


class _ShelfRow(NamedTuple):
    """One row of the public shelf, already in the page's language (targum-internal#520).

    Worked out here, once per render from the catalogue in memory, rather than in the
    template: the template only draws. `named_lang` and `blurb_lang` are the language of
    what is drawn, so a row that fell back to English still says it is English.
    """

    entry: Entry
    named: str
    named_lang: str
    byline: str
    blurb: str
    blurb_lang: str


def _shelf_rows(entries: Sequence[Entry], language: str) -> list[_ShelfRow]:
    code = _page_language(language)
    rows = []
    for entry in entries:
        # A title already in the page's language needs no gloss under it: a Russian
        # conversation on a Russian page drew its English name (design's #477 pass, P2-10).
        named = "" if entry.language == code else entry.name_in(code)
        blurb = entry.blurb_in(code)
        rows.append(
            _ShelfRow(
                entry=entry,
                named=named,
                named_lang=code if entry.named.get(code) else "en",
                byline=_place_in(entry.author, code),
                blurb=blurb,
                blurb_lang=code if entry.blurbs.get(code) else "en",
            )
        )
    return rows


#: The kinds the public shelf stands its texts under, in the order the signed-in
#: Library's chips stand them (`KINDS` in `library.js`), and the words each is called by
#: there. One list for every language: a kind with nothing in a language is not drawn.
_SHELF_KINDS: tuple[tuple[str, str], ...] = (
    ("dialogue", "Conversations"),
    ("story", "Stories"),
    ("article", "News"),
    ("novel", "Novels"),
    ("essay", "Essays"),
    ("talk", "Videos"),
    # The classical shelves, each under its own name (beta review AS-04, 2026-11-03):
    # `prose` stood for all of them and called a tractate Tanakh. See `shelf_of`.
    ("tanakh", "Tanakh"),
    ("targum", "Aramaic translations"),
    ("mishnah", "Mishnah"),
    ("halakhah", "Halakhah"),
    ("prose", "Prose"),
    ("poetry", "Poetry"),
    ("document", "Documents"),
    ("play", "Plays"),
    ("liturgy", "Prayer"),
)

#: How many texts a kind shows on the Library before its "All N →" (targum-internal#519):
#: two rows of three on a wide screen, and few enough that no page draws 1,315 rows.
SHELF_ROWS = 6


class _ShelfKind(NamedTuple):
    """One kind of text in one language: what it is called, how many there are, the
    rows it shows, and the address of all of them."""

    kind: str
    name: str
    size: int
    rows: list[_ShelfRow]
    at: str


class _ShelfLanguage(NamedTuple):
    code: str
    name: str
    size: int
    kinds: list[_ShelfKind]


def _first_rows(entries: Sequence[Entry], held: Mapping[str, str]) -> list[Entry]:
    """A kind's first `SHELF_ROWS`, one from each collection before a second from any:
    thirty-nine of Berdichevsky's stories are one place to start, and a kind that showed
    six of them would say the shelf has one author. Kept in the catalogue's order."""
    picked: list[Entry] = []
    seen: set[str] = set()
    for entry in entries:
        group = held.get(entry.id, "")
        if group and group in seen:
            continue
        if group:
            seen.add(group)
        picked.append(entry)
        if len(picked) == SHELF_ROWS:
            break
    if len(picked) < SHELF_ROWS:
        chosen = {entry.id for entry in picked}
        picked += [entry for entry in entries if entry.id not in chosen][: SHELF_ROWS - len(picked)]
    order = {entry.id: n for n, entry in enumerate(entries)}
    return sorted(picked, key=lambda entry: order[entry.id])


def _shelf_languages(
    entries: Sequence[Entry], language: str, *, every: bool = False
) -> list[_ShelfLanguage]:
    """The catalogue as the public Library stands it (targum-internal#519): Hebrew first,
    then each other language by how much it has, and inside each the kinds in the
    signed-in Library's order. `every` keeps all of a kind's rows, for its own page."""
    from ..catalogue import collections

    say = page_words(language)
    names = dict(_language_names(language))
    held = {member: c.id for c in collections() for member in c.members}
    by_language: dict[str, list[Entry]] = {}
    for entry in entries:
        by_language.setdefault(entry.language, []).append(entry)
    order = sorted(by_language, key=lambda code: (code != "he", -len(by_language[code]), code))
    shelves = []
    for code in order:
        kinds = []
        for kind, english in _SHELF_KINDS:
            these = [entry for entry in by_language[code] if entry.shelf == kind]
            if not these:
                continue
            shown = these if every else _first_rows(these, held)
            kinds.append(
                _ShelfKind(
                    kind=kind,
                    name=str(say(f"library.kind.{kind}", english)),
                    size=len(these),
                    rows=_shelf_rows(shown, language),
                    at=kind_address(code, kind),
                )
            )
        listed = sum(one.size for one in kinds)
        if listed:
            shelves.append(_ShelfLanguage(code, names.get(code, code), listed, kinds))
    return shelves


def hebrew_shelf_size() -> int:
    """How many Hebrew texts and videos the public Library stands: the number its Hebrew
    group's heading says ("Hebrew · 948 texts"), and the one figure the landing, /aliyah
    and /connect sell (design's #477 pass, P2-7, 2026-11-12). Drawn from the shelf so it
    never goes stale, and Hebrew only, since those pages sell Hebrew: a count of every
    language would sell a Hebrew learner the French and Russian shelves (§6)."""
    from ..catalogue import everything

    kinds = {kind for kind, _ in _SHELF_KINDS}
    return sum(1 for entry in everything() if entry.language == "he" and entry.shelf in kinds)


def kind_address(language: str, kind: str) -> str:
    """Where all of one language's texts of one kind are: `/library/k/he/story`."""
    return f"/library/k/{language}/{kind}"


def shelf_page(address: str = "", language: str = "en", asked: str = "") -> str:
    """The catalogue, for somebody who has not signed in.

    Public on purpose. It is the shop window, and until it exists there is nothing for a
    search engine to find but a page saying "Coming soon".

    Since targum-internal#519 it stands the catalogue by language and kind, the way the
    signed-in Library does, and shows each kind's first rows with a way to all of them:
    one list of 1,315 texts in five languages was 237,000px tall at 1440. It wears the
    front door's desk, its bar and its face (David, 2026-10-24), so the public front reads
    as one place.
    """
    from ..catalogue import everything
    from ..strings import text

    # The name and the line under it in the page's language, since these are the title
    # and the description a search result shows (targum-internal#188).
    name, blurb = text("nav.library", language), text("library.head.description", language)
    _shelf_at = _addressed_in(f"{address}/library" if address else "", language)
    shelves = _shelf_languages(everything(), language)
    return (
        _environment()
        .get_template("shelf.html.j2")
        .render(
            t=page_words(language),
            tn=page_counts(language),
            page_language=_page_language(language),
            title=f"{name} — targum",
            description=blurb,
            canonical=_shelf_at[0],
            alternates=_shelf_at[1],
            shelf_name=name,
            total=_grouped(sum(one.size for one in shelves), language),
            total_n=sum(one.size for one in shelves),
            shelves=shelves,
            here="/library",
            asked=asked,
        )
    )


def kind_page(
    code: str, kind: str, address: str = "", language: str = "en", asked: str = ""
) -> str | None:
    """Every text of one kind in one language, for somebody who has not signed in: what
    a kind's "All N →" on the public Library opens (targum-internal#519). None where the
    shelf has no such texts, so the route can answer 404.

    Not indexed for now (`robots`): whether these pages should be is David's call, and a
    noindex page's links are still followed to the texts, which are."""
    from ..catalogue import everything
    from ..strings import text

    mine = [entry for entry in everything() if entry.language == code]
    shelves = _shelf_languages(mine, language, every=True)
    found = next((one for shelf in shelves for one in shelf.kinds if one.kind == kind), None)
    if found is None and kind == "prose":
        # `/library/k/he/prose` was the Tanakh's address until the classical texts stood
        # on shelves of their own (AS-04), and an address once given keeps answering.
        kind = "tanakh"
        found = next((one for shelf in shelves for one in shelf.kinds if one.kind == kind), None)
    if found is None:
        return None
    shelf = shelves[0]
    library = text("nav.library", language)
    heading = f"{shelf.name} · {found.name}"
    at = kind_address(code, kind)
    _kind_at = _addressed_in(f"{address}{at}" if address else "", language)
    counts = page_counts(language)
    # Videos are counted as videos: "178 texts" headed Russian · Videos (design, #925).
    noun = ("videos", "{count} video", "{count} videos") if kind == "talk" else None
    count_line = counts(
        f"shelf.page.{noun[0] if noun else 'texts'}",
        found.size,
        noun[1] if noun else "{count} text",
        noun[2] if noun else "{count} texts",
        count=_grouped(found.size, language),
    )
    return (
        _environment()
        .get_template("shelf.html.j2")
        .render(
            t=page_words(language),
            tn=counts,
            page_language=_page_language(language),
            title=f"{heading} — {library} — targum",
            description=str(count_line),
            canonical=_kind_at[0],
            alternates=_kind_at[1],
            robots="noindex",
            shelf_name=heading,
            library=library,
            total=_grouped(found.size, language),
            total_n=found.size,
            shelves=[shelf._replace(kinds=[found], size=found.size)],
            kind_page=True,
            count_line=count_line,
            here=at,
            asked=asked,
        )
    )


class Credit(NamedTuple):
    """Who made the translation a text page shows, and nobody else (targum-internal#521).

    `shown` is the language of the translated lines on the page. `renderings` are the
    published translations those lines are, or were made from. `ours` says what targum
    made itself: "" for nothing, `"lines"` where the shown lines are our translation of
    the English renderings listed beside them, and `"text"` where the whole translation
    is ours (an entry with a `model` and no rendering).
    """

    shown: str
    renderings: list[Rendering]
    ours: str


def translation_credit(entry: Entry, language: str = "en") -> Credit:
    """The translation a text page in `language` shows, and who made it.

    The page said "Translation" over Metsudah's English beside Russian lines that are not
    Metsudah's: a credit for words it did not show, and none for the words it did. So the
    credit follows the lines:

    - A sample whose every line has the page's language shows that language. Where each
      line says which published rendering it was copied out of (`Line.drawn`), that
      rendering is the credit. Where it does not, the line is ours, translated from the
      English by `scripts/russian_samples.py`, and the credit is the English it was made
      from, with a line saying so: a translation of a CC BY work still names the work.
    - A text in the page's own language shows its English: a Russian story "translated"
      into Russian beside itself is no translation, and the lines were a model's Russian
      of the English original, put back into the language it started in.
    - Otherwise the page shows the English, and the English renderings are the credit.
    - With no sample at all, the renderings in the page's language where it has one,
      since those are what the reader opens; else the English.

    A commentary (Rashi) and a column in another language (Onkelos) are never what the
    page shows, so they are not credited here; the reader's own credits name them.
    """
    from ..renderings import commentary_ref
    from ..strings import SOURCE

    code = _page_language(language)
    lines = entry.sample
    published = [r for r in entry.translations if not commentary_ref(r.source)]

    def written_in(tongue: str) -> list[Rendering]:
        return [r for r in published if r.language.split("-")[0] == tongue]

    shown = SOURCE
    if code != SOURCE and code != entry.language.split("-")[0]:
        if lines and all(line.said.get(code) for line in lines):
            shown = code
        elif not lines and written_in(code):
            return Credit(code, written_in(code), "")
    if shown == SOURCE:
        english = written_in(SOURCE)
        return Credit(SOURCE, english, "" if english or not entry.model else "text")
    by_source = {r.source: r for r in published}
    drawn = [by_source.get(line.drawn.get(code, "")) for line in lines]
    if all(drawn):
        return Credit(code, list(dict.fromkeys(r for r in drawn if r is not None)), "")
    english = written_in(SOURCE)
    return Credit(code, english, "lines" if english else "text" if entry.model else "")


def text_schema(entry: Entry, address: str = "", language: str = "en") -> dict[str, Any]:
    """What a text page is about, in the vocabulary a search engine reads.

    Every one of these pages carries a title, a byline, a translator and two lines of the
    text itself, and until now said none of it in a form a machine could read — so four
    hundred pages about four hundred books looked like four hundred pages.

    **Nothing goes in here that the catalogue actually knows.** `author` is the trap: the
    field holds a person for the moderns and something else entirely for the rest —
    `Ketuvim · Ruth`, `משנה · סדר זרעים` — and writing those down as a Person would be
    telling a machine something untrue in order to fill a slot. A byline carrying `·` is
    a place, not a person, and is left out. What a text belongs to is said instead by
    `isPartOf`, off the collections, which is real structure rather than a guess at one.

    `inLanguage` is the source's, because that is what the work is in; the translation is
    named as a separate `workTranslation` rather than folded in, since who made it is the
    thing a reader of scripture decides on.
    """
    from ..catalogue import collection_of

    about: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Book",
        "name": entry.title,
        "inLanguage": entry.language,
    }
    if entry.english:
        about["alternateName"] = entry.english
    if entry.blurb:
        about["description"] = entry.blurb
    if entry.author and "·" not in entry.author:
        about["author"] = {"@type": "Person", "name": entry.author}
    if address:
        about["url"] = f"{address}/library/{entry.id}"
    holding = collection_of(entry.id)
    if holding is not None:
        about["isPartOf"] = {
            "@type": "Book",
            "name": holding.title,
            **({"alternateName": holding.english} if holding.english else {}),
        }
    # The same pick the page's credit makes (targum-internal#521): the translation shown
    # in the page's language, and not every rendering the row carries.
    credit = translation_credit(entry, language)
    translated: list[dict[str, Any]] = [
        {
            "@type": "Book",
            "name": rendering.name,
            "inLanguage": rendering.language,
            **(
                {"publisher": {"@type": "Organization", "name": rendering.publisher}}
                if rendering.publisher
                else {}
            ),
            **(
                {"license": rendering.licence_url or rendering.licence} if rendering.licence else {}
            ),
        }
        for rendering in credit.renderings
    ]
    if credit.ours and credit.shown not in {work["inLanguage"] for work in translated}:
        translated.append(
            {
                "@type": "Book",
                "inLanguage": credit.shown,
                "translator": {"@type": "Organization", "name": "targum"},
            }
        )
    if translated:
        about["workTranslation"] = translated
    return about


#: The deed each licence a source states is linked to, keyed by `licensing._flat`. CC BY's
#: one condition is attribution — the work named and the licence indicated, "with a URI
#: or hyperlink" — so a credit links the licence rather than only naming it (beta review
#: AS-01, 2026-11-03). Sefaria writes "CC-BY" and "CC-BY-SA" with no version, and links
#: them to the 3.0 deeds on its own pages; those are the deeds used here for them.
LICENCE_DEEDS: dict[str, str] = {
    "cc by": "https://creativecommons.org/licenses/by/3.0/",
    "cc by 3 0": "https://creativecommons.org/licenses/by/3.0/",
    "cc by 3 0 unported": "https://creativecommons.org/licenses/by/3.0/",
    "cc by 4 0": "https://creativecommons.org/licenses/by/4.0/",
    "cc by sa": "https://creativecommons.org/licenses/by-sa/3.0/",
    "cc by sa 3 0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "cc by sa 4 0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "cc0": "https://creativecommons.org/publicdomain/zero/1.0/",
}


class Credited(NamedTuple):
    """One line of credit for a piece of a text: what it is (`label`), whose it is
    (`name`, linked to `href` where the claim was read), and under what (`licence`, linked
    to its deed at `deed`)."""

    label: str
    name: str
    href: str
    licence: str
    deed: str
    #: Whether the licence asks us to say we changed it, and so the line says that targum
    #: added the vowel points and notes (David, 2026-11-03; `licensing.changes_owed`).
    changed: bool = False


def _web(address: object) -> str:
    text = str(address or "").strip()
    return text if text.startswith(("https://", "http://")) else ""


def licence_said(licence: str, where: str = "") -> tuple[str, str]:
    """A licence as its source names it, and the address that indicates it: the deed for a
    Creative Commons licence, the page it was read from for anything else, or "" where
    there is nothing to link (public domain, read off no page)."""
    from ..licensing import _flat

    # Named as the source names it: the string is kept verbatim so the claim can be
    # checked against the page it was read from (`catalogue.Rendering`).
    return (licence or "").strip(), LICENCE_DEEDS.get(_flat(licence), "") or _web(where)


def _written_in(rendering: Rendering, entry: Entry) -> str:
    """The language a rendering is written in. A commentary's source names none for the
    commentary's own text — `sefaria:Rashi on Genesis` is Rashi's Hebrew — so it is
    written in the language of the text it comments on."""
    from ..renderings import commentary_ref

    parts = rendering.source.split(":")
    if commentary_ref(rendering.source) and len(parts) == 2:
        return entry.language.split("-")[0]
    return rendering.language.split("-")[0]


def _book_of(source: str) -> str:
    """The book a range of scripture or Mishnah is cut from: `sefaria:Genesis
    37:1-40:23` is Genesis, `sefaria:Mishnah Berakhot 1:1-2` is Mishnah Berakhot. ""
    for a source that names no range."""
    scheme, _, ref = (source or "").partition(":")
    if scheme != "sefaria":
        return ""
    found = re.match(r"^(.+?)\s+\d", ref.split(";")[0].strip())
    return found.group(1) if found else ""


def credited_entries(source: str) -> tuple[Entry | None, Entry | None]:
    """The catalogue rows that credit a text: its own row, which names its edition, and
    the row whose renderings it carries.

    The same row for nearly everything. A weekly portion, a haftarah and a daily page are
    ranges cut out of a book on the shelf: the portion's row names the Hebrew and carries
    no renderings, and a haftarah has no row at all, so both are credited from the book
    they were cut from — whose English, Onkelos and Rashi are the ones they carry.
    """
    from .. import catalogue as catalogue_module

    # The text's own row only, never a row that carries it as a rendering: Onkelos is a
    # row of its own and a rendering on the Hebrew Genesis, and is credited as itself.
    key = catalogue_module._key(source)
    own = next(
        (
            e
            for e in catalogue_module.everything()
            if key and catalogue_module._key(e.source) == key
        ),
        None,
    )
    if own is not None and own.translations:
        return own, own
    book = _book_of(source)
    whole = catalogue_module.matching(f"sefaria:{book}") if book else None
    if whole is not None and whole is own:
        whole = None
    return (own if own is not None and own.credit else whole), (whole or own)


def edition_credit(
    entry: Entry | None, language: str = "en", *, linked: bool = True
) -> Credited | None:
    """Which edition a text is (beta review AS-03, 2026-11-03): "Hebrew · Torat Emet 357,
    via Sefaria · Public Domain". The catalogue has held it for every row since
    targum#122, and no page drew it, so "which text is this?" — a scholar's first
    question — had no answer anywhere, and a CC BY Hebrew (the Metsudah siddur) went
    uncredited. None for a row that names no edition."""
    if entry is None or not entry.credit:
        return None
    say = page_words(language)
    code = entry.language.split("-")[0]
    label = (
        say("text.page.source-he", "Hebrew")
        if code == "he"
        else say("text.page.source-arc", "Aramaic")
        if code == "arc"
        else _language_said(code, language)
    )
    where = entry.licence_url if linked else ""
    licence, deed = licence_said(entry.licence, where)
    return Credited(
        str(label), entry.credit, _web(where), licence, deed, changes_owed(entry.licence)
    )


def layer_credits(
    entry: Entry | None,
    translations: Sequence[Translation],
    source_language: str,
    language: str = "en",
    *,
    linked: bool = True,
) -> list[Credited]:
    """A credit for each published rendering a reader carries (beta review AS-01,
    2026-11-03): its English, and beside a verse its Onkelos, Rashi and Rashi in English,
    each under its own name and licence. The Metsudah Rashi is CC BY and was shown on
    every aliyah with no credit at all.

    A reader's rendering is matched to the catalogue's by language, and by whether it is
    a commentary; one the catalogue does not list (a translation targum made) is not
    credited here, because nobody else made it.

    `linked` off is a reader's: it names every source and links only a licence's deed,
    because a reader carries no address but the pinned few (`test_render.py`), and the
    page the claim was read from is on the text's Library page.
    """
    from ..renderings import commentary_ref, commentator

    if entry is None:
        return []
    out: list[Credited] = []
    seen: set[str] = set()
    for translation in translations:
        commentary = bool(commentator(translation.name))
        rendering = next(
            (
                r
                for r in entry.translations
                if _written_in(r, entry) == translation.target_language.split("-")[0]
                and bool(commentary_ref(r.source)) == commentary
            ),
            None,
        )
        if rendering is None or rendering.source in seen:
            continue
        seen.add(rendering.source)
        name = rendering.name
        if rendering.publisher and rendering.publisher.lower() not in name.lower():
            name = f"{name}, {rendering.publisher}"
        where = rendering.licence_url if linked else ""
        licence, deed = licence_said(rendering.licence, where)
        out.append(
            Credited(
                _companion_label(translation, source_language, language),
                name,
                _web(where),
                licence,
                deed,
            )
        )
    return out


def beside_credits(entry: Entry | None, language: str = "en") -> list[Credited]:
    """What a text's page credits as read beside it: Onkelos and Rashi on a book of the
    Torah, each with its licence (beta review AS-01, 2026-11-03). `translation_credit`
    leaves them out, because they are not the translation the page shows; the readers
    show them, so the page that is about the text names them too."""
    from ..renderings import commentary_ref

    if entry is None:
        return []
    say = page_words(language)
    source = entry.language.split("-")[0]
    out: list[Credited] = []
    for rendering in entry.translations:
        ref = commentary_ref(rendering.source)
        written = _written_in(rendering, entry)
        if ref:
            who = ref.split(" on ")[0]
            work = str(say(f"reader.companion.{who.lower()}", who))
            tongue = _language_said(written, language)
            # Inside a name a language is lower case in Russian: «Раши · английский».
            tongue = tongue if _page_language(language) == "en" else tongue.lower()
            label = work if written == source else f"{work} · {tongue}"
        elif written in BESIDE:
            label = (
                str(say("reader.companion.onkelos", "Onkelos"))
                if "onkelos" in rendering.name.lower()
                else _language_said(written, language)
            )
        else:
            continue
        name = rendering.name
        if rendering.publisher and rendering.publisher.lower() not in name.lower():
            name = f"{name}, {rendering.publisher}"
        licence, deed = licence_said(rendering.licence, rendering.licence_url)
        out.append(Credited(label, name, _web(rendering.licence_url), licence, deed))
    return out


def _all_hebrew(said: str) -> bool:
    """Whether a line has Hebrew letters and no Latin or Cyrillic ones."""
    letters = [c for c in said if c.isalpha()]
    return bool(letters) and all(
        "\u0590" <= c <= "\u05ff" or "\ufb1d" <= c <= "\ufb4f" for c in letters
    )


def _medium_of(entry: Entry) -> str:
    """ "watch", "listen" or "read": what a reader does with this text, as the shelf says it."""
    from ..spoken import is_video

    if is_video(entry.source):
        return "watch"
    if entry.kind.value == "talk":
        return "listen"
    return "read"


def text_page(entry: Entry, address: str = "", language: str = "en") -> str:
    """One text, for somebody who has not signed in.

    A page about the text rather than about targum: whoever arrives here searched for the
    book, and the sample is the reason the page is worth indexing at all.
    """
    from ..catalogue import era_said
    from ..models import direction_for
    from ..strings import text

    name = text("nav.library", language)
    # A portion's row carries no renderings of its own: its English, Onkelos and Rashi
    # are the book's, so the book is what credits them (`credited_entries`).
    named: Entry | None = None
    if not entry.translations and _book_of(entry.source):
        named = credited_entries(entry.source)[1]
    credited = named if named is not None and named.translations else entry
    credit = translation_credit(credited, language)
    here, alternates = _addressed_in(f"{address}/library/{entry.id}" if address else "", language)
    return (
        _environment()
        .get_template("text.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            title=f"\u2068{entry.title}\u2069 — {name} — targum",
            # The name and the blurb in the language this page is speaking
            # (targum-internal#188). Every catalogue row carries both in Russian, and the
            # shelf behind the sign-in has shown them since #289 — but this page, the one
            # a search engine actually reads, said them in English to everybody. Somebody
            # who found targum by searching in Russian met an English description of the
            # book they had searched for.
            named=entry.name_in(language),
            lede=entry.blurb_in(language),
            description=entry.blurb_in(language),
            canonical=here,
            alternates=alternates,
            og_type="book",
            structured=text_schema(entry, address, language),
            entry=entry,
            # A book's place ("Ketuvim · Ruth") in the page's language, as the shelf says
            # it (targum-internal#523, from #477's polish).
            byline=_place_in(entry.author, _page_language(language)),
            # A byline written in Hebrew says so, upright and right to left: ויקימסע stood
            # in italic under `lang=en` (targum-internal#696, P2-13; design.md §14.3).
            byline_hebrew=_all_hebrew(_place_in(entry.author, _page_language(language))),
            era=era_said(entry, language),
            credit=credit,
            # Which edition the text is, and what is read beside it, each with its licence
            # linked (beta review AS-01 and AS-03, 2026-11-03).
            edition=edition_credit(entry if entry.credit else named, language),
            beside=beside_credits(credited, language),
            licence_said=licence_said,
            shelf_name=name,
            direction=direction_for(entry.language),
            # The opening, with its translation in the language this page speaks
            # (targum-internal#188). The name and the blurb above it have been the
            # reader's language since targum#362; the sample was the last English on a
            # page whose whole point is that a Russian searcher can read it.
            # In the language the credit says is shown, all lines alike, so the `lang` on
            # each and the credit under them cannot disagree (targum-internal#521).
            sample=[
                {
                    "source": line.source,
                    "target": line.said.get(credit.shown) or line.target,
                }
                for line in entry.sample
            ],
            sample_language=credit.shown,
            minutes=max(1, round(entry.words / 130)),
            # Read, listen or watch (design.md §6; targum-internal#696, P1-2): a video's
            # page said "Read it" and "minutes of reading", where its shelf card says
            # "Video · 11 min". The verb and the length follow the medium, as the
            # Library's own press does (`library.js` `confirmBuild`).
            medium=_medium_of(entry),
            spoken_minutes=max(1, entry.minutes),
            # "1,129 words", as the shelf says it, not "1129" (#696, P2-15).
            words=_grouped(entry.words, _page_language(language)),
            # For the front door's bar (beta review PUB-06, 2026-11-03): this page's path
            # for its language links, and the language carried on its other links.
            here=f"/library/{entry.id}",
            asked=language if language != "en" else "",
            # The door carries the text (known issues 2.13): "Read it" signed in and then
            # landed home, and the learner had to find the text again. `/open/` is the
            # one door onto a catalogue text, so the sign-in lands in its reader.
            door="/account/signin?"
            + urlencode(
                {"next": f"/open/{entry.id}", **({"lang": language} if language != "en" else {})}
            ),
        )
    )


# The outlets the weekly can show a wordmark for, keyed exactly as `weekly/sources.py`
# attributes stories. §12: third-party marks in their own colours, shown only for
# outlets the issue on the page actually cites. The wordmark SVGs in `assets/press/`
# are verifiably free (PD-textlogo); `assets/press/pages/` — the hero's front-page
# photographs — is different, and its README says how.
PRESS_MARKS = {
    "ynet": "press/ynet.svg",
    "walla": "press/walla.svg",
    "haaretz": "press/haaretz.svg",
    "globes": "press/globes.svg",
    "israel hayom": "press/hayom.svg",
    "maariv": "press/maariv.svg",
    "kan": "press/kan11.svg",
}


def _press(issue: WeeklyIssue) -> list[tuple[str, str]]:
    """The press line: every cited outlet that has a mark, busiest first.

    Derived from what the issue actually cites, so nothing on the hero claims a source
    the foot does not.
    """
    counts = Counter(
        outlet for story in issue.sources for outlet in story.outlets if outlet in PRESS_MARKS
    )
    return [(outlet, PRESS_MARKS[outlet]) for outlet, _ in counts.most_common()]


def _english() -> Mapping[str, str]:
    from ..strings import SOURCE, catalogue

    return catalogue(SOURCE)


def _series_page(language: str, **context: Any) -> str:
    """A series' own page, on the desk, for everyone (design.md §12, "A series is one page
    of the desk, for everyone", 2026-10-09): `series.html.j2` with what every series
    shares."""
    context.setdefault("signed_in", False)
    context.setdefault("subscribed", False)
    context.setdefault("token", "")
    context.setdefault("asked", "")
    context.setdefault("scripture", False)
    context.setdefault("picture_uri", "")
    context.setdefault("head_tile", {"src": "", "letter": "", "tone": "book"})
    context.setdefault("schedules_apart", False)
    context.setdefault("open_sources", False)
    context.setdefault("around", None)
    context.setdefault("name_of", str)
    for name in ("past", "credits", "stories", "listed", "others", "absent", "cells", "parts"):
        context.setdefault(name, [])
    for name in ("next", "pdf_href", "see_all_href", "schedules", "levels", "month_title"):
        context.setdefault(name, None)
    return (
        _environment()
        .get_template("series.html.j2")
        .render(
            t=page_words(language),
            tn=page_counts(language),
            page_language=_page_language(language),
            strings=script_strings(language, "series.", "subs.", "parasha.sheet."),
            languages=_language_names(language),
            **context,
        )
    )


def _series_words(slug: str, language: str) -> dict[str, str]:
    """A series' name and sentence in `language`, as its follow button says them."""
    from ..strings import text

    return {
        "name": text(f"series.{slug}.name", language),
        "what": text(f"series.{slug}.what", language),
    }


def _mark_of(view_mark: Mapping[str, Any] | None) -> dict[str, Any]:
    return dict(view_mark or {"state": ""})


def weekly_page(
    issue: WeeklyIssue,
    level: WeeklyLevel,
    *,
    address: str = "",
    archive: list[WeeklyIssue] | None = None,
    language: str = "en",
    edition: str = "en",
    signed_in: bool = False,
    asked: str = "",
    view: Mapping[str, Any] | None = None,
    subscribed: bool = False,
    token: str = "",
) -> str:
    """The weekly's page (design.md §12, "A series is one page of the desk, for
    everyone", 2026-10-09; board SeriesWeekly): this issue at its three levels, the one
    at `level` chosen, how much of each the reader knows, the next issue and the ones
    before it. One address a level, each canonical to itself, because the three are
    genuinely different Hebrew.

    `edition` is which language's reader "Read at" opens — the page's own where the
    issue was built into it, English otherwise (targum-internal#288). `view` is the
    account's half (`series_view.weekly_view`); without it the page is a stranger's.
    """
    from datetime import date as _date
    from datetime import timedelta

    from ..strings import said_day, text
    from ..weekly.models import LEVELS, Level, label_in
    from ..weekly.models import folder as weekly_folder

    t = page_words(language)
    tn = page_counts(language)
    view = view or {}
    known = view.get("known") or {}
    blurb = " ".join(filter(None, (issue.blurb, text("series.weekly.what", language))))
    published = [one for one in (archive or []) if one.id != issue.id]
    is_newest = not any(one.dated > issue.dated for one in published)
    try:
        dated = _date.fromisoformat(issue.dated)
    except ValueError:
        dated, is_newest = None, True
    _weekly_at = f"{address}/weekly/{issue.id}/{level.value}" if address else ""
    kept = f"?lang={asked}" if asked else ""
    names = {one: str(t(f"weekly.level.{one.value}", named.name)) for one, named in LEVELS.items()}
    shown = names.get(level, LEVELS[level].name)
    levels = [
        {
            "value": edition_.level.value,
            "name": names[edition_.level],
            "figure": LEVELS[edition_.level].figure_in(language),
            "known": known.get(edition_.level.value),
            "chosen": edition_.level == level,
            "href": f"/weekly/{issue.id}/{edition_.level.value}{kept}",
        }
        for edition_ in issue.editions
    ]
    chosen = issue.edition(level)
    day_said = said_day(dated, language) if dated else ""
    kicker = (
        t("series.weekly.this-week", "This week · {date}", date=day_said)
        if is_newest
        else t("series.weekly.issue-of", "The issue of {date}", date=day_said)
    )
    facts = []
    if issue.sources:
        facts.append(
            str(tn("series.weekly.stories", len(issue.sources), "{n} story", "{n} stories"))
        )
    if chosen is not None and chosen.words:
        facts.append(
            str(
                t(
                    "series.weekly.words-at",
                    "{n} words at {level}",
                    n=f"{chosen.words:,}",
                    level=shown,
                )
            )
        )
    reading = weekly_folder(issue.id, level, edition)
    now = {
        "kicker": kicker,
        "date_said": day_said,
        "hebrew": issue.title,
        "name": "",
        "blurb": issue.blurb,
        "facts": " · ".join(facts),
        "known": known.get(level.value),
        "band": "",
        "go_href": f"/weekly/read/{reading}/reader/index.html",
        "go_label": t("series.weekly.read-at", "Read at {level}", level=shown),
    }
    past = []
    rows: list[dict[str, Any]] = (
        view.get("past")
        or [
            {"issue": one, "mark": {"state": ""}, "known": None}
            for one in published
            if one.dated < issue.dated
        ][:5]
    )
    for row in rows:
        one = row["issue"]
        at = row["mark"].get("level") or ""
        try:
            when = said_day(_date.fromisoformat(one.dated), language)
        except ValueError:
            when = ""
        line = t("series.weekly.monday", "Monday {date}", date=when)
        if at:
            line = Markup("{} · {}").format(line, names.get(Level(at), at))
        past.append(
            {
                "hebrew": one.title,
                "name": "",
                "blurb": one.blurb,
                "line": line,
                "mark": _mark_of(row["mark"]),
                "known": row.get("known"),
                "href": f"/weekly/{one.id}/{at or level.value}{kept}",
                "tile": {"src": "", "letter": "מ", "tone": "news"},
            }
        )
    upcoming = None
    if is_newest and dated is not None:
        # The Monday after this one, or — where the next has not been published yet —
        # the coming Monday, never one already gone.
        nxt = dated + timedelta(days=7)
        while nxt < _date.today():
            nxt += timedelta(days=7)
        note = ""
        if view.get("next_known") is not None and view.get("next_counted"):
            note = tn(
                "series.weekly.going-by",
                int(view["next_counted"]),
                "Going by your last issue.",
                "Going by your last {n} issues.",
            )
        upcoming = {
            "kicker": t("series.weekly.next-issue", "Next issue"),
            "hebrew": "",
            "name": t("series.weekly.monday", "Monday {date}", date=said_day(nxt, language)),
            "line": "",
            "known": view.get("next_known"),
            "note": note,
            "href": "",
        }
    return _series_page(
        language,
        kind="weekly",
        title=(
            f"\u2068{issue.title}\u2069 — {label_in(level, language)} — "
            f"{text('series.weekly.name', language)} — targum"
        ),
        description=blurb,
        canonical=_addressed_in(_weekly_at, language)[0],
        alternates=_addressed_in(_weekly_at, language)[1],
        series={
            "id": "weekly",
            "hebrew": "מבט השבוע",
            **_series_words("weekly", language),
            "cadence": t("series.weekly.cadence", "Every Monday · three levels · free"),
            "says": t(
                "subs.series.weekly-says",
                "New issues show in Your targums and come by mail each Monday.",
            ),
        },
        now=now,
        levels=levels,
        past=past,
        past_title=t("series.weekly.past", "Past issues"),
        next=upcoming,
        stories=issue.sources,
        sources_title=t("series.weekly.sources", "Sources"),
        credits=[],
        signed_in=signed_in,
        subscribed=subscribed,
        token=token,
        asked=asked,
    )


def _first_up(said: str) -> str:
    """A phrase written to follow a dash, made to begin a line: "a few psalms a day"."""
    return said[:1].upper() + said[1:]


def _cycle_tile(cycle: Any) -> dict[str, str]:
    """A cycle's letter on the colour of its kind: Mishnah iris, the rest the books'."""
    letter = (cycle.hebrew or cycle.name or "?")[:1]
    return {"src": "", "letter": letter, "tone": "set" if "mishn" in cycle.slug else "book"}


def _short_reference(title: str) -> str:
    """What a cell of a cycle's month says: the numbers of its reading, without the
    book's name, which the card above it already says ("Psalms 120-134" → "120–134")."""
    found = re.search(r"(\d[\d:\-–, ]*)$", title.strip())
    return found.group(1).strip().replace("-", "–") if found else title


def daily_page(
    cycle: Any,
    day: Any,
    *,
    nearby: list[Any] | None = None,
    others: list[tuple[Any, str]] | None = None,
    absent: list[tuple[str, str]] | None = None,
    opens: str = "index.html",
    is_today: bool = True,
    address: str = "",
    language: str = "en",
    signed_in: bool = False,
    asked: str = "",
    view: Mapping[str, Any] | None = None,
    subscribed: bool = False,
    token: str = "",
) -> str:
    """One day of a learning cycle (design.md §12, "A series is one page of the desk,
    for everyone", 2026-10-09; board SeriesCycle): the day's reading and its press, the
    month as the contents of the book, tomorrow and the other cycles beside it, and the
    days before it. `view` is `series_view.cycle_view`'s answer; without it the page has
    the days either side (`nearby`) and no month.
    """
    from ..ingest.fetch.sefaria import hebrew_numeral
    from ..strings import said_day, said_hebrew_date, said_reference, text

    t = page_words(language)
    view = view or {}
    named = text(f"series.{cycle.slug}.name", language)
    titled = said_reference(day.title, language)
    here, alternates = _addressed_in(
        f"{address}/{cycle.slug}" if address and is_today else "", language
    )
    kept = f"?lang={asked}" if asked else ""

    def hdate_short(hdate: str) -> str:
        said = said_hebrew_date(hdate, language)
        return re.sub(r"\s+\d{4}$", "", said)

    def href(one: Any) -> str:
        return f"/{cycle.slug}/{one.slug}{kept}"

    day_said = said_day(day.day, language)
    kicker = (
        t(
            "series.cycle.today-kicker",
            "Today · {date} · {hdate}",
            date=day_said,
            hdate=hdate_short(day.hdate),
        )
        if is_today
        else Markup("{} · {}").format(day_said, hdate_short(day.hdate))
    )
    mark = view.get("mark") or {"state": "", "here": ""}
    now = {
        "kicker": kicker,
        "hebrew": day.hebrew or "",
        "name": "",
        "english": titled,
        "facts": "",
        "known": None,
        "band": "",
        "tile": {"src": "@pic", "letter": "", "tone": "book"},
        "go_href": f"/{cycle.slug}/read/{day.slug}/reader/{opens}",
        "go_label": (
            t("series.cycle.pick-up", "Pick up where you stopped")
            if mark.get("state") == "started"
            else t("series.cycle.read-today", "Read today's reading")
            if is_today
            else t("series.cycle.read-this-day", "Read this day")
        ),
    }
    cells = []
    for cell in view.get("cells") or []:
        one = cell["day"]
        try:
            letter = hebrew_numeral(int(cell["number"]))
        except (TypeError, ValueError):
            letter = str(cell["number"])
        cells.append(
            {
                "letter": letter,
                "short": _short_reference(one.title),
                "title": f"{said_reference(one.title, language)} · {said_day(one.day, language)}",
                "href": href(one) if cell["built"] else "",
                "read": (cell.get("mark") or {}).get("state") == "read",
                "here": cell["here"],
            }
        )
    month_title = ""
    if view.get("month"):
        month = said_hebrew_date(f"1 {view['month']} 5000", language).split(" ", 1)[1]
        month = re.sub(r"\s+\d{4}$", "", month)
        month_title = t("series.cycle.month", "{month}, day by day", month=month)
    if view.get("past") is not None:
        rows = view["past"]
    else:
        rows = [
            {"day": one, "mark": {"state": ""}}
            for one in reversed(nearby or [])
            if one.day < day.day
        ][:5]
    past = [
        {
            "hebrew": row["day"].hebrew or "",
            "name": "",
            "line": Markup("{} · {}").format(
                said_reference(row["day"].title, language),
                Markup("{} · {}").format(
                    said_day(row["day"].day, language), hdate_short(row["day"].hdate)
                ),
            ),
            "mark": _mark_of(row["mark"]),
            "known": None,
            "href": href(row["day"]),
            "tile": {"src": "@pic", "letter": "", "tone": "book"},
        }
        for row in rows
    ]
    upcoming = None
    tomorrow = view.get("tomorrow")
    if tomorrow is not None:
        upcoming = {
            "kicker": (
                t(
                    "series.cycle.tomorrow",
                    "Tomorrow · {date}",
                    date=said_day(tomorrow.day, language),
                )
                if is_today
                else Markup("{}").format(said_day(tomorrow.day, language))
            ),
            "hebrew": tomorrow.hebrew or "",
            "name": "",
            "line": said_reference(tomorrow.title, language),
            "known": None,
            "note": "",
            "href": href(tomorrow) if view.get("tomorrow_built") else "",
            "open": t("series.cycle.open", "Open"),
        }
    return _series_page(
        language,
        kind="cycle",
        scripture=True,
        title=f"{titled} — {named} — targum",
        description=text(
            "daily.head.description",
            language,
            name=named,
            date=said_hebrew_date(day.hdate, language),
            title=titled,
            blurb=text(f"series.{cycle.slug}.what", language),
        ),
        canonical=here,
        alternates=alternates,
        og_type="article",
        series={
            "id": cycle.slug,
            "hebrew": cycle.hebrew,
            **_series_words(cycle.slug, language),
            "cadence": Markup("{} · {}").format(
                _first_up(text(f"series.{cycle.slug}.rhythm", language)), t("series.free", "free")
            ),
            "says": t(
                "subs.series.cycle-says",
                "Each day's reading shows in Your targums and comes in your daily mail.",
            ),
        },
        head_tile={"src": "@pic", "letter": "", "tone": "book"},
        picture_uri=picture_address("manuscripts/" + cycle.picture),
        now=now,
        cells=cells,
        month_title=month_title,
        past=past,
        past_title=t("series.cycle.past", "Past days"),
        next=upcoming,
        others=[
            {
                "name": text(f"series.{one.slug}.name", language),
                "hebrew": one.hebrew,
                "today": said,
                "href": f"/{one.slug}{kept}",
                **{key: value for key, value in _cycle_tile(one).items() if key != "src"},
            }
            for one, said in others or []
        ],
        absent=[_absent_in(name, why, language) for name, why in absent or []],
        sources_title=t("series.cycle.credits", "Credits"),
        credits=[
            t(
                "daily.page.made-honestly-says",
                _english()["daily.page.made-honestly-says"],
                translation=_translation_said(day, language),
                picture=text(f"series.{cycle.slug}.credit", language),
            )
        ],
        signed_in=signed_in,
        subscribed=subscribed,
        token=token,
        asked=asked,
    )


def _absent_in(name: str, why: str, language: str) -> tuple[str, str]:
    """A cycle this shelf does not carry, and why, in `language`.

    Keyed by the name as `daily.cycles.ABSENT` writes it; a name the catalogue has no key
    for is said as written, since a new row there should not stop the page."""
    from ..strings import catalogue, text

    key = "daily.absent." + "-".join(name.lower().split())
    if key not in catalogue("en"):
        return name, why
    return text(key, language), text(f"{key}.why", language)


def _translation_said(day: Any, language: str = "en") -> str:
    """Who made the English on a daily page, in a sentence.

    Off the catalogue rather than written down here, so a page never credits an edition
    the shelf has since swapped. The edition's own name is not translated — it is what it
    is called — but the words around it are (targum-internal#348).
    """
    from ..daily.cut import entry_for

    said = page_words(language)
    entry = entry_for(day.span.book) if getattr(day, "span", None) else None
    if entry is None or not entry.translations:
        return str(said("daily.page.a-published-translation", "a published translation"))
    rendering = entry.translations[0]
    if not rendering.publisher:
        return str(rendering.name)
    return str(
        said(
            "daily.page.published-by",
            "{name}, published by {who}",
            name=rendering.name,
            who=rendering.publisher,
        )
    )


def parasha_page(
    portion: Any,
    *,
    schedule: Any,
    other: Any = None,
    diaspora: Any = None,
    israel: Any = None,
    listed: list[Any] | None = None,
    taamim: bool = True,
    shabbat: date | None = None,
    hdate: str = "",
    haftarah: Any = None,
    haftarah_reason: str = "",
    haftarah_readable: bool = False,
    address: str = "",
    signed_in: bool = False,
    week: dict[str, Any] | None = None,
    language: str = "en",
    asked: str = "",
    view: Mapping[str, Any] | None = None,
    subscribed: bool = False,
    token: str = "",
    pictures: bool = False,
    chanted: bool | None = None,
    rashi_soon: bool = False,
) -> str:
    """The weekly portion's page (design.md §12, "A series is one page of the desk, for
    everyone", 2026-10-09; board SeriesPortion): this Shabbat's reading — or, at
    `/parasha/<name>`, one portion any week of the year — its aliyot and haftarah as rows
    with the reader's marks, its press, Diaspora and Israel, next Shabbat and the weeks
    before. `chanted` False says once that the reading has no chanted recording (a
    festival's: PocketTorah has none); None says nothing. `rashi_soon` says Rashi on
    Exodus comes before Shemot (David, 2026-11-19; #409), until the Exodus rebuild.
    `view` is `series_view.portion_view`'s answer; `pictures` says whether the
    asker may be handed `/thumb/` (a stranger may not, and has the scroll instead).

    Everything about the reading comes off the corpus index and the calendar's cache, as
    it always did; nothing here fetches. `taamim` and `week` are kept for the callers
    that still pass them: the reader has its own switch now, and the marks are the
    account's.
    """
    from ..parasha.build import COLLECTION_ID, served_as
    from ..parasha.cut import ALIYOT
    from ..parasha.models import neighbours
    from ..strings import said_day, said_hebrew_date, said_portion, said_reference, text

    del taamim, week
    t = page_words(language)
    tn = page_counts(language)
    view = view or {}
    code = language.split("-")[0].lower()
    named = said_portion(portion.slug, portion.name, language)
    ranged = said_reference(portion.summary, language)
    here, alternates = _addressed_in(
        f"{address}/parasha/{portion.slug}" if address else "", language
    )
    kept = f"?lang={asked}" if asked else ""
    reading = served_as(portion.folder, code)

    def hdate_short(said: str) -> str:
        return re.sub(r"\s+\d{4}$", "", said_hebrew_date(said, language)) if said else ""

    def picture(one: Any) -> dict[str, str]:
        if pictures:
            return {"src": f"/thumb/parasha-{one.slug}?drawn=1", "letter": "", "tone": "book"}
        return {"src": "@pic", "letter": "", "tone": "book"}

    def letter(one: Any) -> dict[str, str]:
        first = re.sub(r"[\u0591-\u05c7]", "", one.hebrew or one.name or "?")[:1]
        return {"src": "", "letter": first, "tone": "book"}

    def verses(n: int) -> Markup:
        return tn("parasha.page.verses", n, "{n} verse", "{n} verses")

    # The sheet as a PDF (targum-internal#415), with the reader's own defaults.
    asking = [("schedule", "israel")] if shabbat is not None and schedule.value == "israel" else []
    if asked:
        asking.append(("lang", asked))
    pdf_href = f"/parasha/{portion.slug}.pdf" + (f"?{urlencode(asking)}" if asking else "")

    mark = view.get("mark") or {"state": "", "finished": set(), "here": ""}
    finished = {str(one) for one in mark.get("finished") or ()}
    stopped_at = str(mark.get("here") or "")
    # How many section files the reader has: none is a reading written whole.
    sections = int(view["sections"]) if "sections" in view else int(portion.aliyot or 0)
    ranges = {int(one["number"]): one for one in view.get("aliyot") or []}
    parts: list[dict[str, Any]] = []
    for n in range(1, max(sections, 1) + 1):
        span = ranges.get(n)
        line: Any = ""
        if span is not None:
            book = said_reference(span["book"], language)
            line = Markup("{} {}–{} · {}").format(
                book, span["begin"], span["end"], verses(int(span["verses"]))
            )
        state = "read" if str(n) in finished else ""
        parts.append(
            {
                "number": n,
                "name": ALIYOT[n - 1] if n <= len(ALIYOT) else str(n),
                "english": "",
                "line": line,
                "href": f"/parasha/read/{reading}/reader/"
                + (f"sec-{n:04d}.html" if sections > 1 else "index.html"),
                "mark": {"state": state},
                "stopped": stopped_at == str(n) and state != "read",
            }
        )
    if haftarah is not None:
        reason = (
            t(
                "series.portion.haftarah-instead",
                "{reason}, read in place of the portion's own",
                reason=haftarah_reason,
            )
            if haftarah_reason
            else ""
        )
        parts.append(
            {
                "number": 0,
                "name": "הפטרה",
                "english": t("parasha.page.the-haftarah", "The haftarah"),
                "line": Markup(" · ").join(
                    [
                        one
                        for one in (
                            said_reference(haftarah.summary, language),
                            verses(haftarah.verses),
                            reason,
                        )
                        if one
                    ]
                ),
                "href": (
                    f"/parasha/read/{served_as(haftarah.folder, code)}/reader/{haftarah.opens}"
                    if haftarah_readable
                    else ""
                ),
                "mark": view.get("haftarah_mark") or {"state": ""},
                "stopped": False,
            }
        )
    every = sections > 1 and all(str(n) in finished for n in range(1, sections + 1))
    if every:
        # All read: the press is to read it again, not "Read Bereshit" as if new (#409).
        go_label = t("parasha.page.read-again", "Read it again from aliyah 1")
        go_href = f"/parasha/read/{reading}/reader/sec-0001.html"
    elif stopped_at and stopped_at not in finished and stopped_at.isdigit():
        go_label = t("series.portion.pick-up", "Pick up at aliyah {n}", n=stopped_at)
        go_href = f"/parasha/read/{reading}/reader/sec-{int(stopped_at):04d}.html"
    elif finished and sections > 1 and len(finished) < sections:
        first = next(n for n in range(1, sections + 1) if str(n) not in finished)
        go_label = t("series.portion.pick-up", "Pick up at aliyah {n}", n=first)
        go_href = f"/parasha/read/{reading}/reader/sec-{first:04d}.html"
    else:
        go_label = t("series.portion.read", "Read {name}", name=named)
        go_href = f"/parasha/read/{reading}/reader/" + (
            "sec-0001.html" if sections > 1 else "index.html"
        )
    if shabbat is not None:
        when = said_day(shabbat, language)
        kicker = t(
            "series.portion.this-shabbat",
            "This Shabbat · {date} · {hdate}",
            date=when,
            hdate=hdate_short(hdate),
        )
    else:
        kicker = Markup(" · ").join(said_reference(book, language) for book in portion.books)
    known = view.get("known")
    from ..search import band as band_of

    band_name = {
        "now": t("library.band.now", "Read it now"),
        "stretch": t("library.band.stretch", "A stretch"),
        "hard": t("library.band.hard", "Hard for now"),
    }.get(band_of(None if known is None else known / 100), "")
    festival = ""
    if portion.kind.value == "festival":
        festival = t("parasha.page.festival-instead", _english()["parasha.page.festival-instead"])
    elif portion.doubled:
        festival = t("parasha.page.two-portions", "Two portions are read together this week.")
    now = {
        "kicker": kicker,
        "hebrew": portion.hebrew,
        "name": named,
        "facts": Markup("{} · {}").format(
            ranged,
            t(
                "series.portion.verses-in",
                "{verses} in {aliyot}",
                verses=verses(portion.verses),
                aliyot=tn("parasha.page.aliyot", portion.aliyot, "{n} aliyah", "{n} aliyot"),
            ),
        ),
        "known": known,
        "band": band_name,
        "tile": picture(portion),
        "go_href": go_href,
        "go_label": go_label,
        "festival": festival,
        "no_chanting": (
            t(
                "parasha.page.no-chanting",
                "No chanted recording for this reading; the spoken reading is here.",
            )
            if chanted is False
            else ""
        ),
        "rashi_soon": (
            t("parasha.page.rashi-exodus-soon", "Rashi on Exodus comes before Shemot.")
            if rashi_soon
            else ""
        ),
    }
    schedules = None
    apart = False
    if shabbat is not None and diaspora is not None and israel is not None:
        apart = diaspora.slug != israel.slug
        schedules = [
            {
                "label": t("parasha.page.diaspora", "Diaspora"),
                "hebrew": diaspora.hebrew if apart else "",
                "href": "/parasha?schedule=diaspora" + (f"&lang={asked}" if asked else ""),
                "on": schedule.value == "diaspora",
            },
            {
                "label": t("parasha.page.israel", "Israel"),
                "hebrew": israel.hebrew if apart else "",
                "href": "/parasha?schedule=israel" + (f"&lang={asked}" if asked else ""),
                "on": schedule.value == "israel",
            },
        ]
    # The way round the year: the portion before and the one after, in the order they are
    # read — it wraps, after וזאת הברכה comes בראשית — and every portion. A festival
    # belongs to a date, not to the cycle, and has only the list.
    previous, after = neighbours(portion, listed or [])
    mine = next(
        (
            one
            for one in listed or []
            if one.slug == portion.slug or set(one.numbers) & set(portion.numbers)
        ),
        None,
    )
    if signed_in:
        all_href = f"/library#parasha-{mine.slug}" if mine else f"/library#group:{COLLECTION_ID}"
    else:
        all_href = f"/parasha?lang={asked}#sources" if asked else "/parasha#sources"
    around = {
        "previous": previous,
        "following": after,
        "all_href": all_href,
        "href": lambda one: f"/parasha/{one.slug}{kept}",
    }
    following = view.get("next")
    upcoming = None
    if following is not None:
        next_day = view.get("next_day")
        upcoming = {
            "kicker": (
                t(
                    "series.portion.next-shabbat",
                    "Next Shabbat · {date}",
                    date=said_day(next_day, language),
                )
                if next_day is not None
                else t("series.portion.next", "Read after it")
            ),
            "hebrew": following.hebrew,
            "name": said_portion(following.slug, following.name, language),
            "line": Markup("{} · {}").format(
                said_reference(following.summary, language), verses(following.verses)
            ),
            "known": view.get("next_known"),
            "note": "",
            "href": f"/parasha/{following.slug}{kept}",
            "open": t("series.portion.open-next", "See the portion"),
        }
    past = [
        {
            "hebrew": row["portion"].hebrew,
            "name": said_portion(row["portion"].slug, row["portion"].name, language),
            "line": Markup("{} · {}").format(
                t(
                    "series.portion.shabbat-on",
                    "Shabbat {date}",
                    date=said_day(row["day"], language),
                ),
                said_reference(row["portion"].summary, language),
            ),
            "mark": _mark_of(row["mark"]),
            "known": row.get("known"),
            "href": f"/parasha/{row['portion'].slug}{kept}",
            "tile": letter(row["portion"]),
        }
        for row in view.get("past") or []
    ]
    del other
    link = Markup('<a href="{}" rel="noopener noreferrer">{}</a>')
    # The spoken reading. The chanting (PocketTorah) is withdrawn: sources for Jewish texts
    # are Orthodox Jewish only (design.md §12, 2026-12-01).
    recording = link.format(
        "https://archive.org/details/TanakhAudioRecordingByRabbiDanBeeri-BookByBook",
        t("parasha.page.rabbi-dan-beeri-reading", "Rabbi Dan Be'eri's reading"),
    )
    licence = link.format("https://creativecommons.org/licenses/by-sa/3.0/", "CC BY-SA 3.0")
    photograph = link.format(
        "https://commons.wikimedia.org/wiki/File:Closeup_of_Torah_Scroll.jpg",
        t("parasha.page.photographed-by-jacob-gucker", "photographed by Jacob Gucker"),
    )
    # Which edition the Hebrew is, and whose Onkelos and Rashi are beside it, linked
    # (beta review AS-01 and AS-03, 2026-11-03): the reader names them in its foot, and
    # this is where a portion's credits are gathered for somebody who has not opened one.
    from ..catalogue import matching

    torah = edition_credit(matching("sefaria:Genesis"), language)
    edition = (
        link.format(torah.href, torah.name)
        if torah is not None and torah.href
        else (torah.name if torah is not None else "")
    )
    rashi_licence = link.format(LICENCE_DEEDS["cc by"], "CC BY")
    russian_beside = reading != portion.folder and code == "ru"
    translation = text(
        "parasha.page.russian-translation" if russian_beside else "parasha.page.metsudah-linear",
        language,
    )
    return _series_page(
        language,
        kind="parasha",
        scripture=True,
        title=(
            text("parasha.head.this-week", language, name=named)
            if shabbat is not None
            else f"{named} — {ranged} — targum"
            if portion.summary
            else text("parasha.head.a-portion", language, name=named)
        ),
        description=(
            f"{named} — {portion.opening} — {ranged}. " + text("parasha.head.description", language)
        ).replace(" —  — ", " — "),
        canonical=here,
        alternates=alternates,
        series={
            "id": "parasha",
            "hebrew": "פרשת השבוע",
            **_series_words("parasha", language),
            "cadence": t(
                "series.portion.cadence", "Every Shabbat · seven aliyot and the haftarah · free"
            ),
            "says": t(
                "subs.series.portion-says",
                "Each week's portion shows in Your targums and comes in your daily mail.",
            ),
        },
        head_tile={"src": "@pic", "letter": "", "tone": "book"},
        picture_uri=picture_address("scroll/columns.jpg"),
        pdf_href=pdf_href,
        now=now,
        parts=parts,
        schedules=schedules,
        schedules_apart=apart,
        around=around,
        next=upcoming,
        past=past,
        past_title=t("series.portion.past", "Past weeks"),
        see_all_href="#sources",
        listed=listed or [],
        name_of=lambda one: said_portion(one.slug, one.name, language),
        sources_title=t("series.portion.sources", "Every portion, and credits"),
        credits=[
            t(
                "parasha.page.made-honestly-says",
                _english()["parasha.page.made-honestly-says"],
                translation=translation,
            ),
            t(
                "parasha.page.credits-say-read",
                _english()["parasha.page.credits-say-read"],
                photograph=photograph,
                recording=recording,
                licence=licence,
            ),
            *(
                [
                    t(
                        "parasha.page.edition-and-beside",
                        _english()["parasha.page.edition-and-beside"],
                        edition=edition,
                        rashi_licence=rashi_licence,
                    )
                ]
                if edition
                else []
            ),
        ],
        signed_in=signed_in,
        subscribed=subscribed,
        token=token,
        asked=asked,
    )


def weekly_note(
    message: str,
    *,
    address: str = "",
    done: bool = True,
    pending: dict[str, str] | None = None,
    heading: str = "Weekly News Digest",
    home: str = "/weekly",
    language: str = "en",
    title: str = "",
    description: str = "",
) -> str:
    """A sentence back from the weekly's own door — or, since 2026-09-11, from a series'
    (`heading`, `home`): the same furniture, read out of a mail client.

    Separate from `weekly_page` because these are read in a mail client, arrived at from
    a link, by somebody who has no account and may never have seen targum. Nothing here
    needs JavaScript and nothing here is behind anything.

    `language` is the reader's (targum-internal#289). `message` and `heading` are the
    caller's words and are expected in it already; what this settles is the furniture —
    the page's `lang`, the foot, and the door at the bottom — which took `t` from the
    environment's English global and so was English on a page that was otherwise not.
    The page's own title and description are said in it too (targum-internal#288).

    `title` and `description` are the caller's where the page is not the weekly's: the
    waitlist's notes and a series' stop page carried the Weekly News Digest's tab title
    and description (copy audit, 2026-09-28). Such a page is canonical to nothing.
    """
    from ..strings import text

    return (
        _environment()
        .get_template("weekly-note.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            title=title or text("weekly.note.title", language),
            description=description or text("weekly.note.description", language),
            canonical=f"{address}/weekly" if address and not title else "",
            message=message,
            done=done,
            pending=pending,
            heading=heading,
            home=home,
        )
    )


def playlists_page(token: str, language: str = "en") -> str:
    """Your playlists, and the sheet a shelf row and a reader's ⋯ menu open
    (targum-internal#364). Built like the other app pages: the server hands over the page
    and the browser asks for the reader's own playlists."""
    return (
        _environment()
        .get_template("playlists.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            strings=script_strings(language, "playlists.", "home.kind.", "home.failed."),
            token=token,
            languages=_language_names(language),
        )
    )


def subscribe_page(
    offer: dict[str, Any] | None,
    *,
    language: str = "en",
    refused: str = "",
    credits: dict[str, Any] | None = None,
    already: dict[str, Any] | None = None,
    allowed: bool = True,
    via: str = "",
    cap: int = 0,
    token: str = "",
    unreachable: bool = False,
    again: str = "",
) -> str:
    """Where a subscription is confirmed (design.md §12, "A monthly cap is the second press
    that lasts", 2026-10-09; boards SubConfirm and ConnConfirm). What it is, what a new one
    uses and — for a channel or a podcast — the month's cap, chosen here and nowhere else,
    then one press. No script: the cap is a radio and the press a form post, so the page
    is the same with script off, as the set's is."""
    from ..accounts import CAPS, DEFAULT_CAP
    from ..strings import text as said_text

    each = int((offer or {}).get("creditsEach") or 0)
    chosen = cap if cap in CAPS else DEFAULT_CAP
    weekly = float((offer or {}).get("perWeek") or 0)
    # How the thing is named, and in what (targum-internal#475 B4, B5): a topic by the
    # catalogue's name in the page's language, never its key; a channel's, a podcast's or
    # an outlet's own name marked Hebrew only when it is written in Hebrew letters; a
    # series by its name in the interface. The tile's letter follows the letter it draws.
    code = _page_language(language)
    name, name_lang = "", ""
    if offer is not None:
        if offer.get("kind") == "topic":
            name = said_text(f"subs.topic.{offer.get('key')}", code)
            name_lang = code
        else:
            name = str(offer.get("name") or "")
            if offer.get("kind") != "series" and _HEBREW_LETTERS.search(name):
                name_lang = str(offer.get("language") or "he")
    letter = str((offer or {}).get("hebrew") or name)[:1]
    letter_rtl = bool(_HEBREW_LETTERS.search(letter))
    return (
        _environment()
        .get_template("subscribe.html.j2")
        .render(
            t=page_words(language),
            tn=page_counts(language),
            page_language=_page_language(language),
            offer=offer,
            refused=refused,
            credits=credits or {},
            already=already,
            allowed=allowed,
            via=via,
            # A cap smaller than one new one says so, and never rounds up (#475 B7).
            caps=[
                {
                    "cap": one,
                    "about": (one // each) if each else 0,
                    "short": bool(each) and one < each,
                }
                for one in CAPS
            ],
            chosen=chosen,
            name=name,
            name_lang=name_lang,
            unreachable=unreachable,
            again=again,
            letter=letter,
            letter_lang="he" if letter_rtl else "",
            per_week=round(weekly) if weekly >= 1 else 0,
            per_month=max(1, round(weekly * 30 / 7)) if 0 < weekly < 1 else 0,
            languages=dict(_language_names(language)),
            # The app's bar since 2026-10-09 (design.md §12, "The boards are the desk").
            names=_language_names(language),
            strings=script_strings(language),
            token=token,
        )
    )


def plans_page(
    plan: dict[str, Any],
    *,
    language: str = "en",
    token: str = "",
    pay: bool = False,
    failed: bool = False,
    checkout: dict[str, str] | None = None,
) -> str:
    """The plans page (design.md §12, "The plans page is the one place money shows",
    2026-10-09; boards PlanPricing and PlanPricingPhone): Free and Plan side by side, what
    the credits buy, and the questions. `plan` is `plans.summary` for the reader looking,
    which says whose plan is whose. The figures come from `plans`, the one place they
    are kept. `pay` is whether Paddle is configured, which makes Upgrade a real
    press; `failed`, that the last press found no checkout to open. `checkout` is the
    one view that opens Paddle's overlay (design.md §12, 2026-11-17): the transaction our
    server made, the client-side token, the environment and Paddle.js's address. None
    everywhere else, and then the page carries nothing of Paddle's."""
    from .. import plans

    return (
        _environment()
        .get_template("plans.html.j2")
        .render(
            t=page_words(language),
            tn=page_counts(language),
            page_language=_page_language(language),
            plan=plan,
            free_credits=plans.FREE_CREDITS,
            free_hours=f"{plans.FREE_CREDITS / 60:g}",
            free_words=plans.FREE_WORDS,
            plan_credits=plans.PLAN_CREDITS,
            plan_hours=f"{plans.PLAN_CREDITS / 60:g}",
            price_month=plans.PRICE_MONTH,
            top_up_hour=plans.TOP_UP_HOUR,
            languages=_language_names(language),
            strings=script_strings(language),
            token=token,
            pay=pay,
            failed=failed,
            checkout=checkout,
        )
    )


def subscription_page(token: str, language: str = "en") -> str:
    """One subscription's own page (design.md §12, "A subscription is the account's",
    2026-10-09): what it brought, newest first, its cap, Pause and Unsubscribe. Built like
    Playlists: the server hands over the page and the browser asks for the subscription
    the address names."""
    return (
        _environment()
        .get_template("subscription.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            strings=script_strings(language, "subs.", "home.kind.", "home.failed."),
            token=token,
            languages=_language_names(language),
        )
    )


def you_page(token: str, language: str = "en") -> str:
    """Who you are, how you read, and the two things that end an account.

    Built like the other app pages: the server hands over the page and the browser asks
    who is looking. Nothing about a person is baked into it, so one page serves everyone
    and a signed-out visitor gets a sentence rather than an empty form. The languages
    are baked in: which exist is a fact about targum, not about the person.
    """
    from .. import google as google_module
    from ..accounts import GRACE_DAYS
    from ..translate.prompts import INTO, READING, REQUIRED_LEARNING

    return (
        _environment()
        .get_template("you.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            strings=script_strings(language, "you."),
            token=token,
            reading=_staged(READING, language),
            into=_staged(INTO, language),
            required=list(REQUIRED_LEARNING),
            languages=_language_names(language),
            grace=GRACE_DAYS,
            # Google's row in Ways to sign in, only where this install can finish a Google
            # sign-in (targum-internal#502), as the sign-in page's button is.
            google=google_module.configured(),
        )
    )


def saved_page(token: str, language: str = "en") -> str:
    """Saved on this device (design.md §12, 2026-10-09): what this browser keeps for
    offline, the room it takes, and what saves itself. Nothing about a person is in it —
    every line is read from the browser — so one page serves everyone, and it keeps
    itself so that it opens with no connection."""
    return (
        _environment()
        .get_template("saved.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            strings=script_strings(language, "saved.", "home.kind."),
            token=token,
            languages=_language_names(language),
        )
    )


def _opens(entry: Any) -> dict[str, str]:
    """A row's `opens`, where it opens without being built: Onkelos on a book of the
    Torah opens its portions, Aramaic first (targum-internal#770)."""
    at = read_in_aramaic(entry)
    return {"opens": at} if at else {}


def read_as_portions(entry: Any) -> bool:
    """Whether a catalogue entry is one of the five books, which are read as their
    portions wherever the portions are built (targum-internal#446, David 2026-10-12): no
    plainer Genesis beside the 54. A machine with no corpus keeps the books, so the Torah
    is never missing from a shelf altogether."""
    from ..parasha import build as corpus
    from ..parasha.cut import BOOKS

    source = str(getattr(entry, "source", "") or "")
    if getattr(entry, "language", "") != "he" or source.removeprefix("sefaria:") not in BOOKS:
        return False
    return bool(corpus.readable())


def read_in_aramaic(entry: Any) -> str:
    """Where Onkelos on one of the five books opens, or "" (targum-internal#770).

    Its portions, Aramaic first: from the Aramaic side Onkelos is the text and the Hebrew
    verse is a tap away (David, 2026-12-01; design.md §12). `lead=arc` is what the portion
    reader reads that off, and it rides through `/torah/` to the reader's address. A
    machine with no corpus keeps the book, as `read_as_portions` does for the Hebrew."""
    from ..parasha import build as corpus
    from ..parasha.cut import BOOKS

    source = str(getattr(entry, "source", "") or "")
    book = source.removeprefix("sefaria:arc:")
    if getattr(entry, "language", "") != "arc" or book == source or book not in BOOKS:
        return ""
    return f"/torah/{book}?lead=arc" if corpus.readable() else ""


def _unvoiced(language: str) -> str:
    """The key of the line that tells a reader a text has no recording, for a language in
    `stages.UNVOICED`, or "" for any other."""
    from ..stages import UNVOICED

    return UNVOICED.get((language or "").split("-")[0].lower(), "")


#: What a row on the shelf carries in a file of its own rather than in its language's
#: rows, so the first card does not wait for it (#484): its blurbs, which are a file per
#: page language, and what a Build press sends.
AFTER_THE_CARD = frozenset({"blurb", "blurbs", "source", "translations"})

#: The language whose shelf also carries another's rows: the Aramaic door stands on the
#: Hebrew shelf (`BESIDE_HEBREW` in `library.js`).
SHELF_BESIDE = {"arc": "he"}


def shelf_files(
    entries: list[dict[str, Any]], groups: list[Any], sets: list[Any]
) -> dict[str, str]:
    """The Library's shelf as files, by language: what `TARGUM_SHELF_FILES` names.

    `""` is what every shelf needs: the collections and the sets. `"order"` is every
    row's id in the catalogue's order (where a row sits is the only evidence of arrival
    most rows have), asked from the head beside the rows (#557). Each language's file is its rows,
    each carrying its `place` in that order, so a row in two
    languages is in both files and the page merges them back into one order. The page
    asks for the shelf it opens on and another only when the reader moves to it
    (targum-internal#484): the whole shelf was 270 kB gzipped and the Hebrew is half.

    A row's blurbs are not in its language's file but in one per page language,
    `"<code>.<page language>"`, asked beside the rows by a page in that language (#484,
    2026-10-23): a page shows the blurb in its own language or the English one and never
    another, and every page took every language's before its first card. `"<code>.en"`
    is `{"blurb": {id: text}}`; another page language's is `{"blurbs": {id: text}}`
    with `"blurb"` for the rows it has none for, so the first card wants one file. A page
    in another language asks for the English after it has drawn, for search.

    What only a Build press reads, a row's `source` and `translations`, is
    `"<code>.build"`, asked beside the rows from the head too (#557), and waited for by a press that
    comes before it.
    """
    by_language: dict[str, list[dict[str, Any]]] = {}
    for place, whole in enumerate(entries, start=1):
        entry = {key: value for key, value in whole.items() if key not in AFTER_THE_CARD}
        codes = {
            str(code).split("-")[0].lower()
            for code in (entry.get("languages") or [entry.get("language", "")])
            if code
        }
        codes |= {SHELF_BESIDE[code] for code in codes if code in SHELF_BESIDE}
        for code in codes:
            by_language.setdefault(code, []).append({**entry, "place": place, "said": whole})
    files = {
        "": data_file("catalogue.json", {"collections": groups, "sets": sets}),
        # Every row's id in the catalogue's order, which only the line under a language
        # with no shelf reads: asked beside the rows from the head (11.6 kB gzipped, #484, #557).
        "order": data_file("catalogue-order.json", {"ids": [entry["id"] for entry in entries]}),
    }
    for code in sorted(by_language):
        rows = by_language[code]
        files[code] = data_file(
            f"catalogue-{code}.json",
            {"catalogue": [{k: v for k, v in row.items() if k != "said"} for row in rows]},
        )
        english = {row["id"]: row["said"]["blurb"] for row in rows if row["said"].get("blurb")}
        files[f"{code}.en"] = data_file(f"catalogue-{code}-en.json", {"blurb": english})
        files[f"{code}.build"] = data_file(
            f"catalogue-{code}-build.json",
            {
                "build": {
                    row["id"]: {
                        "source": row["said"].get("source", ""),
                        "translations": row["said"].get("translations") or [],
                    }
                    for row in rows
                }
            },
        )
        others = sorted(
            {key for row in rows for key, said in row["said"].get("blurbs", {}).items() if said}
        )
        for other in others:
            theirs = {
                row["id"]: row["said"]["blurbs"][other]
                for row in rows
                if row["said"].get("blurbs", {}).get(other)
            }
            files[f"{code}.{other}"] = data_file(
                f"catalogue-{code}-{other}.json",
                {
                    "blurbs": theirs,
                    "blurb": {key: said for key, said in english.items() if key not in theirs},
                },
            )
    return files


def library_page(token: str, language: str = "en") -> str:
    """Texts worth reading, and the ones you have already built.

    The catalogue ships with targum rather than being asked of a model or the network:
    it is a file of this origin's, the same for everybody (`data_file`). Since 2026-10-22
    `library.js` fetches it beside `/readers` instead of the page carrying it (#484).
    """
    from ..catalogue import collections, everything, swipe_sets
    from ..chat.sources import TOPICS as news_topics
    from ..levelmap import text_level
    from ..strings import text as said_text

    return (
        _environment()
        .get_template("library.html.j2")
        .render(
            t=page_words(language),
            page_language=_page_language(language),
            token=token,
            # The shelf, as files of their own: the desk keeps them, named by what they
            # say, so each is fetched again only when the catalogue changes (design.md
            # §12, 2026-10-19 and 2026-10-22). The same in every page language.
            shelf=shelf_files(
                # Each with its own level, which Your Progress's Level rows open the
                # shelf at (`#see/level/<level>`, design.md §12, 2026-10-28).
                [
                    {**entry.state(), "cefr": text_level(entry), **_opens(entry)}
                    for entry in everything()
                    if not read_as_portions(entry)
                ],
                # Which texts the page meets as one thing, and only the members actually
                # on the shelf, so a collection can never open onto a row that is not there.
                [group.state() for group in collections()],
                # targum's own playlists, a shelf of their own (design.md §12,
                # 2026-10-09). The page offers only the ones with members built on the
                # shared shelf, as `Library.targum_sets` does, from what `/readers` says.
                [group.state() for group in swipe_sets()],
            ),
            languages=_language_names(language),
            strings=script_strings(language, "library."),
            # The news topics a reader can follow, each a row in News with Subscribe going
            # to the confirm page (David, 2026-10-22; targum-internal#475 B3).
            topics=[
                (key, said_text(f"subs.topic.{key}", _page_language(language)))
                for key in news_topics
            ],
        )
    )


#: What a drawn cover may have been saved as, newest format first.
COVER_SUFFIXES = ((".webp", "image/webp"), (".png", "image/png"), (".jpg", "image/jpeg"))

#: How wide a cover rides on a chapter page. The contents page carries the whole 320px
#: tile once; a chapter page carries one on every page of a book, so it gets a smaller
#: one — a hundred and fifty psalms would otherwise add three megabytes to a reader for
#: an image the size of a thumbnail.
PLATE_WIDTH = 128


def _stands_at(
    token: Token,
    sid: str,
    earlier: str | None,
    bare: Mapping[str, str],
    to_bare: Mapping[str, list[int]],
) -> list[object] | None:
    """Where the words a pronoun stands for are, as [segment, start, end] in the page's
    coordinates: the last place they are written before the pronoun in its own segment,
    or the last in the segment before. None where they are not there — the reading is
    shared by every text with the sentence, and this one may not have them."""
    if not token.stands_for:
        return None
    back, words = token.stands_for
    target = sid if back == 0 else earlier
    if target is None or target not in bare:
        return None
    text = bare[target]
    limit = map_span(token.start, token.end, to_bare[sid])[0] if back == 0 else len(text)
    at = text.rfind(words, 0, limit)
    if at < 0:
        return None
    return [target, *js_span(text, at, at + len(words))]


def cover_bytes(covers: Path | None, name: str) -> bytes | None:
    """A drawn cover, whatever it was saved as, or None where nobody has drawn one."""
    if covers is None or not name:
        return None
    for suffix, _ in COVER_SUFFIXES:
        found = covers / f"{name}{suffix}"
        if found.is_file():
            return found.read_bytes()
    return None


def has_cover(covers: Path | None, name: str) -> bool:
    """Whether a drawn cover is kept for `name`, without reading it."""
    if covers is None or not name:
        return False
    return any((covers / f"{name}{suffix}").is_file() for suffix, _ in COVER_SUFFIXES)


def cover_uri(covers: Path | None, name: str) -> str:
    """A cover as a `data:` URI, because a reader fetches nothing.

    The whole point of a built reader is that it is one file that works off a disk, on a
    plane, in an e-reader's browser. An image it had to go and get would be the first
    thing in it that could fail — so covers ride inside the page, the same way the icons
    already do.
    """
    raw = cover_bytes(covers, name)
    if raw is None:
        return ""
    return f"data:image/webp;base64,{base64.b64encode(raw).decode('ascii')}"


def own_cover_uri(folder: Path | None) -> str:
    """An upload's own picture (`thumbs.THUMB`), carried in the page like a cover."""
    from ..thumbs import THUMB

    return _kept_uri(folder, THUMB) if folder is not None else ""


def _picture_size(path: Path) -> tuple[int, int] | None:
    """A kept picture's width and height, so the page knows its shape before it draws it
    and a page is laid out once, not again when the picture arrives."""
    try:
        from PIL import Image

        with Image.open(path) as image:
            return image.width, image.height
    except Exception:  # noqa: BLE001 - a picture that will not open is not drawn
        return None


def _kept_uri(folder: Path, relative: str) -> str:
    """A picture a post keeps beside its reader, as a `data:` URI, or "".

    Only a file inside the folder: the path came out of a JSON file on the disk, and a
    page that inlined whatever it named could be made to carry any file on the box.
    """
    if not relative:
        return ""
    try:
        found = (folder / relative).resolve()
        found.relative_to(folder.resolve())
        raw = found.read_bytes()
    except (OSError, ValueError):
        return ""
    return f"data:image/webp;base64,{base64.b64encode(raw).decode('ascii')}"


def post_card(
    folder: Path | None, segmented: SegmentedDocument, language: str
) -> tuple[dict[str, Any] | None, set[str]]:
    """What the post card draws, and which rows it stands in for (design.md §12, "A post
    keeps its shape", 2026-09-27; targum-internal#159).

    None for a folder without a `post.json`, which is every text that is not a post. For a
    post: its head (the author's picture or first letter, their name and handle, the day),
    the pictures in the post's order at their own shape, and the one link home. Everything
    is carried in the page, as covers are: nothing is fetched.

    The rows it stands in for are the title and byline the text path put above the
    caption. The head takes the title's place, and the title is the caption's first line,
    which is still the first line under the pictures.
    """
    from ..ingest import post as post_module
    from ..strings import said_date
    from ..video import hosts as video_hosts

    manifest = post_module.read(folder) if folder is not None else None
    if manifest is None or folder is None:
        return None, set()
    author = manifest.get("author") or {}
    handle = str(author.get("handle") or "").lstrip("@")
    name = str(author.get("name") or "")
    day, stamp = "", str(manifest.get("posted_at") or "")
    if stamp:
        try:
            when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        except ValueError:
            pass
        else:
            day, stamp = said_date(when.date(), language), when.date().isoformat()
    pictures: list[dict[str, Any]] = []
    # Where a film's caption starts (#158, rule 7: a separate item's text, drawn under
    # the video), so the page can say that what follows is what the author typed.
    caption_blocks = {
        str(block)
        for item in manifest.get("items") or []
        if item.get("kind") == "caption"
        for block in item.get("block_ids") or []
    }
    caption_from = next(
        (segment.id for segment in segmented.segments if segment.block_id in caption_blocks), ""
    )
    for item in manifest.get("items") or []:
        for media in item.get("media") or []:
            # A film is the film panel's (§12, 2026-08-31), which already draws it at
            # its own shape; the card carries pictures only.
            if media.get("kind") != "image":
                continue
            uri = _kept_uri(folder, str(media.get("path") or ""))
            width, height = int(media.get("width") or 0), int(media.get("height") or 0)
            if uri and width > 0 and height > 0:
                pictures.append(
                    {"src": uri, "width": width, "height": height, "alt": media.get("alt") or ""}
                )
    platform = str(manifest.get("platform") or "")
    if platform == "x":
        # X is not a video host: its one address is its own module's (targum-internal#158).
        from ..ingest import x as x_module

        home = x_module.home_url(str(manifest.get("url") or ""))
    else:
        home = video_hosts.home_url(str(manifest.get("url") or ""))
    card = {
        "handle": handle,
        "name": name,
        # Their first letter where there is no picture, as a text with no cover wears
        # its letter on the shelf.
        "letter": (name or handle or "?")[:1].upper(),
        "avatar": _kept_uri(folder, str(author.get("avatar") or "")),
        "day": day,
        "stamp": stamp,
        "pictures": pictures,
        "home": home,
        "home_named": "X" if platform == "x" else (video_hosts.named(home) or platform.title()),
        "caption_from": caption_from,
        "more": bool(manifest.get("more")),
    }
    # The rows the head stands in for: the title and the byline the front matter put at
    # the top, and only while they are at the top — a heading further down is the
    # caption's own.
    covered: set[str] = set()
    for segment in segmented.segments:
        if segment.kind is BlockKind.heading and (segment.level or 1) == 1:
            covered.add(segment.id)
        elif segment.kind is BlockKind.byline:
            covered.add(segment.id)
        else:
            break
    return card, covered


def cover_name(document: Document) -> str:
    """Which cover belongs to this text.

    Covers are drawn for the library's own texts and named by the catalogue's id, which
    is what lets one drawing serve every reader who builds that text. Anything else has
    none, and asks for none.
    """
    from .. import catalogue as catalogue_module

    entry = catalogue_module.matching(document.source)
    return entry.id if entry else ""


def english_title(document: Document, language: str = "en") -> str:
    """The title in English, for a catalogue text; nothing for anything else.

    Render-time context, like the cover: it reaches every reader on the next rebuild and
    touches no cache key, and an upload — which has no English title anywhere — shows
    its Hebrew one alone.

    In `language` where the reader is built in another (QA, 2026-10-05): the row's own
    name in it, or a portion's from the catalogue's `portion.name.*` — «Берейшит» beside
    בְּרֵאשִׁית on the reader built in Russian, not "Bereshit".
    """
    return english_of_source(document.source, language)


def _entry_of_source(source: str) -> Entry | None:
    """The catalogue entry a build was made from, or None."""
    from .. import catalogue as catalogue_module

    if not source:
        return None
    # `matching` knows the public source shapes; a source it does not recognise is still
    # a catalogue text if an entry names it exactly, which is how `/readers` decides too.
    return catalogue_module.matching(source) or next(
        (e for e in catalogue_module.CATALOGUE if e.source == source), None
    )


def english_of_source(source: str, language: str = "en") -> str:
    """`english_title`, by the build's source: what a contents page drawn from its
    `contents.json` says under the title, in the reader's language (beta review
    2026-11-03, R26)."""
    entry = _entry_of_source(source)
    if entry is None:
        return ""
    code = (language or "en").split("-")[0].lower()
    if code != "en":
        from ..strings import said_portion

        if entry.named.get(code):
            return entry.named[code]
        if entry.id.startswith("parasha-"):
            return said_portion(entry.id.removeprefix("parasha-"), entry.english, code)
    return entry.english


def _rides_late(entry: dict[str, Any], key: str, drawn_at: int) -> bool:
    """Whether a rendering's data waits for the block after `reader.js`: a commentary
    beside the verse (Rashi), which is not the rendering drawn in the column. Onkelos
    stays, because the verse walk asks for it as the page opens."""
    return bool(entry.get("companion")) and bool(entry.get("commented")) and key != f"t{drawn_at}"


#: Where a podcast episode or a video is from, beside its reader (targum-internal#691).
FROM_FILE = "from.json"


def keep_from(folder: Path, known: dict[str, Any]) -> None:
    """Write what a build already knew of where its source is from — the show or
    channel, who makes it, its day and its own page — beside the reader, for its head.
    Nothing is fetched to make it; a failure here never fails the build."""
    fields = {
        key: known[key]
        for key in ("show", "presenter", "by", "date", "page")
        if key in known and known[key] not in ("", 0, None)
    }
    if not fields.get("show"):
        return
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / FROM_FILE).write_text(
            json.dumps(fields, ensure_ascii=False, indent=1), encoding="utf-8"
        )
    except OSError:
        return


def from_card(folder: Path | None, language: str) -> dict[str, str] | None:
    """The reader's head for a podcast episode or a video (targum-internal#691): the
    show, who makes it, the day in the page's language and the episode's own page, from
    `from.json`. None where the folder has none, as every text that is not one has."""
    from ..strings import said_day

    if folder is None:
        return None
    path = folder / FROM_FILE
    if not path.is_file():
        return None
    try:
        said = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(said, dict):
        return None
    show = str(said.get("show") or "").strip()
    if not show:
        return None
    by = str(said.get("by") or "").strip()
    # Who presents it, as its feed said (targum-internal#691); "" in a from.json
    # written before that was, whose head then says who makes it alone, as it did.
    presenter = str(said.get("presenter") or "").strip()[:160]
    page = str(said.get("page") or "").strip()
    day = stamp = ""
    try:
        at = int(said.get("date") or 0)
    except (TypeError, ValueError):
        at = 0
    if at > 0:
        when = datetime.fromtimestamp(at / 1000, tz=UTC).date()
        day, stamp = said_day(when, language, year=True), when.isoformat()
    return {
        "show": show,
        "presenter": presenter if presenter.casefold() != show.casefold() else "",
        "by": by if by.casefold() != show.casefold() else "",
        "letter": show[:1].upper(),
        "day": day,
        "stamp": stamp,
        "page": page if page.startswith(("https://", "http://")) else "",
    }


def text_credit_in(folder: Path | None) -> dict[str, str] | None:
    """A shared copy's credit (`credit.json`): the outlet, the original's address, the
    licence and its address. None for every other folder, and for one whose addresses are
    not plain web addresses."""
    if folder is None:
        return None
    path = folder / "credit.json"
    if not path.is_file():
        return None
    try:
        said = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(said, dict):
        return None

    def web(address: object) -> str:
        address = str(address or "").strip()
        return address if address.startswith(("https://", "http://")) else ""

    outlet = str(said.get("outlet") or "").strip()
    source = web(said.get("source"))
    if not outlet or not source:
        return None
    licence = str(said.get("licence") or "").strip()
    return {
        "outlet": outlet,
        "source": source,
        "licence": licence,
        "licence_url": web(said.get("licence_url")),
        # A CC BY find says we changed it (David, 2026-11-03; `licensing.changes_owed`).
        "changed": "yes" if changes_owed(licence) else "",
    }


def render(
    document: Document,
    segmented: SegmentedDocument,
    translations: list[Translation],
    out_dir: Path,
    annotation: Annotation | None = None,
    glossaries: Mapping[str, Glossary] | None = None,
    vocalization: Vocalization | None = None,
    clean: bool = True,
    glossary_pending: str = "",
    covers: Path | None = None,
    reads: Collection[str] | None = None,
    siblings: list[dict[str, str]] | None = None,
    whole: bool = False,
    folder: Path | None = None,
    moves: Mapping[str, object] | None = None,
    recordings_beside: bool = False,
    commentary_words: Mapping[str, Annotation] | None = None,
    carries_from: str = "",
    beyond: Mapping[str, Mapping[str, str]] | None = None,
    daf_nav: Mapping[str, Any] | None = None,
) -> list[Path]:
    """Write the reader. Returns every file written, index first.

    `daf_nav` is an amud's way through the Bavli, for one cut into the corpus
    (`talmud.build.nav`): the band under the bar with the tractates, the daf, the amud
    either side and the Daf Yomi. None for every other text, the daf a reader built
    among them.

    `beyond` is where the text goes past its own ends: `before` for its first section's
    previous and `after` for its last section's next, each an `href`, a `hebrew` and a
    `name` — a weekly portion's neighbours in the book (`parasha.build.beyond`). None for
    every text whose first section is the start and whose last is the end.

    `folder` is the targum's own directory, where an imported recording's manifest and
    parts live — see `speech`. None for every text that has no such folder to ask.

    `recordings_beside` is a portion's: each section carries both its readings, chanted
    and spoken, as files in `audio/` beside the pages rather than inside them — see
    `voices`. Off, a text's one recording rides inside the page as it always has.

    `glossaries` is keyed by target language, because a meaning is written in one and a
    reader may hold translations into two. A word means what it means in Russian and
    something else in English, and the page has to be able to hand a reader the one they
    asked for rather than whichever was built last.

    `glossary_pending` is the target whose meanings are still being written, or "". It is
    a language rather than a flag for the same reason: the reader polls for the target it
    is showing, and switching to one that was never bought must not start a wait for a
    file nobody is writing.

    `moves` is what this text's words used to be called, when it has just been
    re-annotated by a different annotator — see `annotate/moves.py`. A mark is filed by
    lemma, so without it a reader's word quietly stops being theirs. Each text carries its
    own; there is no table of the library.

    `reads` is which languages the person this reader belongs to reads. A translation into
    any other is left out of the page: a picker offering a language somebody cannot read
    offers them a page of nothing, and a word kept from it would carry a meaning in that
    language into every text they own. None means ask nobody, which is the command line
    and a machine somebody runs themselves.

    A reader left with nothing by that keeps what it had. A page with no translation
    beside the source is not a reader at all, which is the worse of the two answers — and
    it only arises where somebody stopped reading a language they had already built in.

    A rendering in a `BESIDE` language is not a translation into anything a person reads,
    so the question is not put to it: Onkelos stays on a Torah reader whatever the reader
    reads. It does not count as the page's translation, though — a reader of Russian
    handed a Genesis with only English and Onkelos in it still keeps the English.

    `siblings` are other readers of the same text at other levels, each a dict of
    `name`, `figure`, `href` and `current`. The weekly is one issue written three times,
    and a reader who finds one level too hard should be able to say so in one press
    rather than going back out to the library to look for the easier one. Relative
    hrefs, so a folder that travels to a disk keeps working.

    `whole` keeps the text in one piece instead of breaking it at its headings. A book
    is chapters and a reader wants them one at a time; an issue of the weekly is five
    short sections that add up to a twenty-minute read, and splitting it gave a stranger
    a contents page and five clicks before any Hebrew. One file, no contents page, and
    the headings stay headings inside it.

    `clean=False` writes over what is already there instead of emptying the directory
    first. It is for the second pass, once the word meanings have arrived: the same
    segments produce the same section files under the same names, so overwriting leaves
    nothing stale behind, and a reader someone has open does not have the page they are
    reading deleted from under them for the moment it takes to write the new one.
    """
    from ..video import hosts as video_hosts

    if not translations:
        raise ValueError("a reader needs at least one translation")
    if annotation is not None:
        # A lemma the word does not spell is put right before anything reads it: the card,
        # the root, the family and the conjugations all follow it (`annotate.lemma_check`).
        from ..annotate.lemma_check import mended

        annotation = mended(annotation, segmented)
    # A word the diacritizer pointed as another word that the words around it rule out
    # (קולה, cola, read as קוֹלָהּ, her voice): put right from the hand-kept table, here,
    # so a free rebuild reaches every page (`vocalize.overrides`, targum-internal#689).
    from ..vocalize.overrides import overridden

    vocalization = overridden(vocalization, segmented, annotation)

    from ..renderings import (
        EMPTY,
        companion_key,
        is_commentary,
        is_companion,
        words_key,
    )
    from ..renderings import (
        words_in as commentary_words_in,
    )

    if reads is not None and any(t.target_language in reads for t in translations):
        # A commentary in the text's own language is read the way the text is — Rashi in
        # Hebrew beside the Torah — whatever the reader reads the meanings in
        # (targum-internal#414). One in another language answers to `reads` like a
        # translation: Rashi in English is offered to a reader of English.
        own = segmented.language.split("-")[0]
        # The Gemara's commentaries are Hebrew beside its Aramaic — Rashi, Tosafot,
        # Steinsaltz — and are the daf's own as Rashi is the Torah's: a reader of English
        # who built the daf was handed it with all three taken away (2026-12-02).
        owned = {own, "he"} if own == "arc" else {own}
        translations = [
            t
            for t in translations
            if t.target_language in reads
            or t.target_language in BESIDE
            or (is_commentary(t.name) and t.target_language.split("-")[0] in owned)
        ]
    # Beside the verse, rather than in the switch, only where there is a translation
    # for them to sit beside: a text carrying Onkelos alone still reads it in the column.
    with_companions = any(not is_companion(t, BESIDE) for t in translations)
    # And it comes after them, so a Torah opens in the reader's language with Onkelos one
    # press away — asked of the language rather than left to the order the files on disk
    # happen to sort in. Stable, so nothing else moves. Beside a translation, the
    # commentaries come after the targum, the order a printed chumash sets them in.
    # A commentary's own words come before their translation: Rashi, then Rashi in
    # English, the way the Metsudah page sets them.
    own_language = segmented.language.split("-")[0]
    # Klein's brief glosses, named where a glossary shows one (design.md §12, 2026-12-01).
    # Asked once of the whole text: the tables of meanings ride every page of it.
    glosses_credit = any(
        from_klein(annotation, book.entries)
        for code, book in (glossaries or {}).items()
        if code.split("-")[0] == "en"
    )
    # A find that joined the library names where it came from, linking the original and
    # its licence (design.md §12, 2026-11-02): `credit.json`, which only the shelf's copy
    # carries (`promote.join_find`). Its two addresses are the only ones of its own a
    # shared copy may link, and `test_render.py` holds that.
    text_credit = text_credit_in(folder)
    # Which edition the text is and whose each rendering is, from the catalogue (beta
    # review AS-01 and AS-03, 2026-11-03). A find that joined the library already says
    # where it came from in `text_credit`, so it is not said twice.
    credited_own, credited_carried = credited_entries(document.source)
    said_in = translations[0].target_language if translations else "en"
    edition = None if text_credit else edition_credit(credited_own, said_in, linked=False)
    layers = layer_credits(
        credited_carried, translations, segmented.language, said_in, linked=False
    )

    def beside_order(t: Translation) -> tuple[int, int]:
        if not with_companions:
            return (int(t.target_language in BESIDE), 0)
        if not is_companion(t, BESIDE):
            return (0, 0)
        if t.target_language in BESIDE:
            return (1, 0)
        return (2, 0 if t.target_language.split("-")[0] == own_language else 1)

    translations = sorted(translations, key=beside_order)
    commentary_words_of: Mapping[str, Annotation] = (
        commentary_words
        if commentary_words is not None
        else commentary_words_in(folder, translations)
        if folder is not None
        else {}
    )

    if clean and out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    env = _environment()
    sections = (
        [
            Section(
                number=1,
                title=document.title or "",
                segment_ids=[segment.id for segment in segmented.segments],
            )
        ]
        if whole
        else split_sections(segmented)
    )
    by_id = {segment.id: segment for segment in segmented.segments}
    single = len(sections) == 1

    # Two ways to show the same sentence. The bare form is what the page renders by
    # default and the one every stored offset is measured against; the pointed form is
    # the cell the switch reveals — everything the edition wrote above and below the
    # letters, accents included where it has them. Both are built here rather than in
    # the browser so each goes through isolate() and neither has to be reassembled in
    # JavaScript.
    #
    # One switch, two positions: bare, or the whole text.
    #
    # A middle step that showed the vowels without the accents existed for a day and
    # went — a third form on a Tanakh was a state to be lost in, and the only thing it
    # ever taught a reader was that the arrows had stopped working. It is back, on
    # 2026-09-01, and neither of those is true of what came back. It is not a middle
    # step: the vowel switch still has its two positions and the accents are their own
    # control, which is off in the ⋯ menu where a setting made once belongs. And the
    # arrows work because the reason they broke was fixed elsewhere in the meantime —
    # `markMap` in reader.js derives a cell's offsets from that cell's own characters,
    # so a form nobody had thought of when it was written maps like any other.
    #
    # What it is for: somebody preparing to leyn reads the te'amim, and somebody reading
    # the parasha for the Hebrew finds them noise on top of the vowels they are still
    # learning. Both are the same page. See `/parasha` and §12 of design.md.
    bare: dict[str, str] = {}
    to_bare: dict[str, list[int]] = {}
    # The segment before each, in the document's order: where a pronoun's words may be.
    before_of: dict[str, str] = {}
    for segment in segmented.segments:
        bare[segment.id], to_bare[segment.id] = strip_nikkud(segment.text)
    for earlier, later in zip(segmented.segments, segmented.segments[1:], strict=False):
        before_of[later.id] = earlier.id
    pointed = dict(vocalization.segments) if vocalization is not None else {}
    machine = set(vocalization.machine) if vocalization is not None else set()

    # The pointed text with the chanting marks taken out, for the segments that have
    # any. Built here beside the other two so it goes through the same isolate() and the
    # browser never has to reassemble a sentence; absent everywhere else, which is what
    # keeps every modern text exactly two cells and one switch.
    unaccented: dict[str, str] = {}
    for segment_id, text in pointed.items():
        if not has_taamim(text):
            continue
        without = strip_taamim(text)
        if without != text:
            unaccented[segment_id] = without

    # Which face this page carries follows the text, not the shelf. The modern face is
    # chosen for reading a newspaper and has no accents in it, so a text that carries one
    # anywhere — an essay quoting a verse — must be set in the face that can draw them. A
    # page that cannot draw its own text is the whole bug this began as.
    accented = any(has_taamim(text) for text in pointed.values())

    # Whose pointing this mostly is. A Tanakh or a pointed poem arrives with its vowels
    # already on the page and someone chose it for them, so it opens pointed; a news
    # article whose points are all guessed opens bare, which is how it was written.
    # The marker on a guessed sentence follows the same fact: when every line is
    # guessed it distinguishes nothing and only adds noise, so it is left off.
    from_source = len(pointed) - len(machine)
    source_pointed = bool(pointed) and from_source * 2 >= len(pointed)
    mark_guessed = bool(machine) and len(machine) * 2 < len(pointed)

    biblical = is_biblical(document.source)
    # The accent that rules each word, named on its card while the chanting marks are
    # shown (design.md §12, "A word in scripture names its accent", 2026-09-28). Only
    # scripture, only where the switch exists, and never the poetic books.
    refs = {segment.id: segment.ref for segment in segmented.segments}
    accents = {
        segment_id: chant
        for segment_id in unaccented
        if biblical
        and (
            chant := accent_rows(
                pointed[segment_id], refs.get(segment_id), bare.get(segment_id, "")
            )
        )
    }
    # Which verse each row is, by the address a learner would write. The number stands in
    # the margin and the row answers to `#2:1`, so a link to Ruth 2:1 opens on Ruth 2:1
    # (targum-internal#28). Only a verse carries one: prose has no address, and a heading
    # is the chapter's, not a verse's.
    verses = {
        segment.id: verse_address(segment.ref)
        for segment in segmented.segments
        if segment.kind is BlockKind.verse and verse_address(segment.ref)
    }
    # The shape the edition gives the text (design.md §12, "A text keeps the shape its
    # edition gives it", 2026-11-04): its numbers in its own letters, a chapter named as
    # a chapter, the parashot a scribe closed, the half-lines of the poetic books, and the
    # sentences that are one paragraph. All markup around the text; not one character of
    # it changes, so no word moves and nothing counts differently.
    letters = shape.in_letters(segmented.language)
    numbers = {sid: shape.verse_label(at, letters) for sid, at in verses.items()}
    plates = shape.plates(document.title, segmented.language, segmented.segments)
    ends: dict[str, str] = {}
    dressing: dict[str, dict[str, list[shape.Cut]]] = {"plain": {}, "pointed": {}, "unaccented": {}}
    for segment in segmented.segments:
        if segment.kind is not BlockKind.verse:
            continue
        if parasha_end := shape.parasha(segment.text):
            ends[segment.id] = parasha_end
        with_taamim = next(
            (text for text in (pointed.get(segment.id), segment.text) if text and has_taamim(text)),
            "",
        )
        stich = shape.half_line(segment.ref, with_taamim) if with_taamim else None
        stich_words = shape.word_count(with_taamim) if stich is not None else 0
        shaped_forms = {
            "plain": bare[segment.id],
            "pointed": pointed.get(segment.id, ""),
            "unaccented": unaccented.get(segment.id, ""),
        }
        for form, form_text in shaped_forms.items():
            if not form_text:
                continue
            shaped = shape.parasha_cut(form_text)
            if stich is not None:
                shaped += shape.break_after(form_text, stich, stich_words)
            if shaped:
                dressing[form][segment.id] = shaped
    # And what the edition itself set apart, kept beside the text since sefaria/6: the
    # citations Torat Emet prints small. Found again in each form by their words.
    marked_blocks = {one.id: one for one in document.blocks if one.marks}
    for segment in segmented.segments:
        marked_block = marked_blocks.get(segment.block_id)
        marked_at = marked_block.text.find(segment.text) if marked_block is not None else -1
        if marked_block is None or marked_at < 0:
            continue
        cited = [
            segment.text[mark.start - marked_at : mark.end - marked_at]
            for mark in marked_block.marks or ()
            if mark.kind == "cite"
            and marked_at <= mark.start
            and mark.end <= marked_at + len(segment.text)
        ]
        if not cited:
            continue
        for form, form_text in (
            ("plain", bare[segment.id]),
            ("pointed", pointed.get(segment.id, "")),
            ("unaccented", unaccented.get(segment.id, "")),
        ):
            if not form_text:
                continue
            cite_pieces = [strip_nikkud(one)[0] for one in cited] if form == "plain" else cited
            if cite_found := shape.found_in(form_text, cite_pieces, "cite"):
                dressing[form].setdefault(segment.id, []).extend(cite_found)
    # An edition with citations of its own has them in its translation too: "(Deut. 6,5)".
    cites_its_own = any(
        mark.kind == "cite" for one in marked_blocks.values() for mark in one.marks or ()
    )
    # An article's pictures, each over the first line of its caption, carried in the page
    # from the file the build kept beside it (`figures.keep`); and every line of a caption
    # set as one. A picture not kept is not drawn, and its caption is still its line.
    captions: set[str] = set()
    pictures: dict[str, dict[str, Any]] = {}
    pictured = {one.id: one.picture for one in document.blocks if one.picture is not None}
    if pictured:
        from .. import figures as figures_module

        drawn_for: set[str] = set()
        for segment in segmented.segments:
            picture = pictured.get(segment.block_id)
            if picture is None:
                continue
            captions.add(segment.id)
            if segment.block_id in drawn_for or folder is None:
                continue
            drawn_for.add(segment.block_id)
            relative = figures_module.kept_path(segment.block_id)
            uri = _kept_uri(folder, relative)
            size = _picture_size(folder / relative) if uri else None
            if uri and size:
                pictures[segment.id] = {
                    "src": uri,
                    "width": size[0],
                    "height": size[1],
                    "alt": picture.alt,
                }
    continues: set[str] = set()
    for earlier, later in zip(segmented.segments, segmented.segments[1:], strict=False):
        if (
            later.block_id == earlier.block_id
            and later.kind is not BlockKind.heading
            and earlier.kind is not BlockKind.heading
        ):
            continues.add(later.id)
    source_direction = direction_for(segmented.language)
    # OpenRussian's tables, where the text is Russian and this machine fetched them. A
    # reader built without them is the reader every earlier build made.
    lexicon = None
    if segmented.language.split("-")[0].lower() == "ru":
        from ..annotate import openrussian

        lexicon = openrussian.lexicon()
    # How a French word is said (targum-internal#266), where the switch is on and this
    # machine fetched Morphalou. Off, or without the table, the page is the one it was.
    pronouncing = None
    if segmented.language.split("-")[0].lower() == "fr" and annotation is not None:
        from ..annotate import french_said, morphalou

        if french_said.is_on():
            pronouncing = morphalou.lexicon()
    # Which rows are in a language other than the document's. Daniel and Ezra turn into
    # Aramaic mid-book and back, and a row of Aramaic drawn under `lang="he"` is a lie to
    # a screen reader and a spell-checker both. Those rows carry no tokens — the annotator
    # leaves a block it cannot read honestly alone — so there is no card to draw for them,
    # and nothing to tap (targum-internal#66).
    languages = {
        segment.id: segment.language
        for segment in segmented.segments
        if segment.language and segment.language != segmented.language
    }

    # Where a reader may jump to. Only the top-level headings, and never the first one,
    # which is the masthead: the weekly is one long targum, and somebody who does not
    # want the politics should not have to scroll past them to find the sport.
    parts: list[dict[str, str]] = []
    for segment in segmented.segments:
        if segment.kind is not BlockKind.heading or (segment.level or 1) > 1:
            continue
        parts.append({"id": segment.id, "title": segment.text})
    # The first is the masthead, which is where a reader already is.
    parts = parts[1:]

    drawn = cover_name(document)
    # A post read as a post (design.md §12, "A post keeps its shape"): the head, the
    # pictures and the link home, and the rows the head takes the place of.
    chrome_language = translations[0].target_language if translations else "en"
    post, post_covers = post_card(folder, segmented, chrome_language)
    # Where a podcast episode or a video is from, at the head of every part
    # (targum-internal#691). A post's head already says whose it is.
    heard_from = None if post else from_card(folder, chrome_language)
    # Read once for the whole text, so a switch thrown mid-build cannot give one chapter
    # the list and the next none.
    from .preread import SHOWN as PREREAD_SHOWN
    from .preread import chapter_words
    from .preread import is_on as preread_is_on

    preread_on = preread_is_on()
    # Its hashtags, mentions and addresses, which are names and not words: nothing in
    # them is tapped or counted on the page (David, 2026-09-27). At render, not in the
    # annotator, so no text is annotated again for it.
    unwordly: dict[str, list[tuple[int, int]]] = {}
    from ..ingest.post import inside

    # A run with no letter of the text's own script in a Hebrew-script text — "Yair Lapid"
    # in an uploaded podcast's title — is not a word to learn, and was drawn and counted
    # as one (targum-internal#703). At render, as the post's names are, so nothing is
    # annotated again for it.
    hebrew_script = segmented.language.split("-")[0].lower() in {"he", "arc", "yi"}

    if post is not None:
        from ..ingest.post import unwordly as unwordly_in

        unwordly = {
            segment.id: found
            for segment in segmented.segments
            if (found := unwordly_in(segment.text))
        }
    # A classical text's headings are labels — "משנה ברכות א׳", "רות א׳", "ראשון" — not
    # words to learn: "משנה" at the top of every tractate's chapter opened a card saying
    # "verb · to change", and the chapter's letter one saying "number" (beta review
    # AS-23, 2026-11-03). Nothing in them is tapped or counted, as a post's hashtags.
    if document.source.startswith("sefaria:"):
        for segment in segmented.segments:
            if segment.kind is BlockKind.heading and segment.text:
                unwordly.setdefault(segment.id, []).append((0, len(segment.text)))
    # Which languages the renderings are in, for naming them on the switch.
    into = [
        translation.target_language
        for translation in translations
        if not (with_companions and is_companion(translation, BESIDE))
    ]
    # Whether this text is an imported recording. The contents page asks so its
    # waiting rows can offer the work actually owed — a transcript, not a translation.
    from ..audio import manifest as manifest_module

    has_audio = folder is not None and (folder / manifest_module.MANIFEST).is_file()
    # What the contents page's first press says (copy audit, 2026-09-28): the verb, by
    # medium, as Learn's rows choose it (§6) — a recording is listened to, a film watched.
    # Each part's length rode along for the waiting rows' Transcribe and Prepare all to
    # price; a recording's contents page has neither since 2026-10-07 (design.md §12,
    # "One press gets the whole video, a part at a time").
    medium = "read"
    if has_audio and folder is not None:
        kept_manifest = manifest_module.load(folder)
        if kept_manifest is not None:
            medium = "watch" if any(part.video for part in kept_manifest.parts) else "listen"
    by_id = {segment.id: segment for segment in segmented.segments}
    section_parts = {
        section.number: sorted(
            {
                int(head[5:])
                for head in (
                    by_id[sid].ref.split(":", 1)[0] for sid in section.segment_ids if sid in by_id
                )
                if head.startswith("part ") and head[5:].isdigit()
            }
        )
        for section in sections
    }
    # The language the page's own words are said in: its first rendering's
    # (targum-internal#184). The text keeps its own on `data-language`.
    chrome = translations[0].target_language if translations else "en"
    # And every other interface language, in the places the page would say differently
    # in it, for the server to put in for a reader whose interface is another
    # (`chromed`; design.md §12, "A reader's chrome is the reader's language",
    # 2026-11-03). The page as written is the one above, as it always was.
    from ..strings import languages as interface_languages
    from .chromed import SHEET, WORDS, Chrome, seal

    pieces = Chrome(_page_language(chrome), interface_languages())
    if post is not None and post.get("day"):
        post["day"] = pieces.each(
            lambda code: (post_card(folder, segmented, code)[0] or {}).get("day", "")
        )
    if heard_from is not None and heard_from.get("day"):
        heard_from["day"] = pieces.each(lambda code: (from_card(folder, code) or {}).get("day", ""))
    offered = next_after(document)
    offers = offers_in(offered, chrome, said=pieces.words(page_words))
    shared = {
        "has_audio": has_audio,
        "medium": medium,
        "section_parts": section_parts,
        # What to read next, worked out here because a reader cannot ask anybody. The
        # first is the offer; the rest are what "something else" draws, written into the
        # page because the page fetches nothing (targum-internal#233).
        "suggested": offers[0] if offers else {},
        "suggested_more": pieces.each(
            lambda code: json.dumps(offers_in(offered, code)[1:], ensure_ascii=False)
        )
        if offers[1:]
        else "",
        "parts": parts,
        "document": document,
        "siblings": siblings or [],
        "title": document.title or "targum",
        "english": pieces.each(lambda code: english_title(document, code)),
        # Which older Hebrew, beside the title: the reader the arrival opens is where a
        # learner who asked for Hebrew to read first meets Brenner (David, 2026-10-25).
        "era": pieces.each(lambda code: _era_of_source(document.source, code)),
        "era_lang": pieces.each(lambda code: code),
        # And the language it is in, for its `lang`: a reader built in Russian names the
        # text in Russian where the catalogue has the name, and in English where not.
        "english_lang": pieces.each(
            lambda code: code if english_title(document, code) != english_title(document) else "en"
        ),
        # The whole tile, once, on the page that lists the chapters.
        # An upload's is its own picture, kept beside it when it was added (#429).
        "cover": cover_uri(covers, drawn) or own_cover_uri(folder),
        "sections": sections,
        # How long each section is, in the minutes the library already says a text is.
        # A targum finishes at the end of a chapter now (targum-internal#173), so the
        # figure that decides whether to start one more is the section's and not the
        # book's — and a reader had to guess it from a count of sentences.
        "minutes": section_minutes(sections, by_id),
        "source_language": segmented.language,
        "source_direction": source_direction,
        "page_direction": source_direction,
        "has_nikkud": bool(pointed),
        # Russian's marks are stress, not vowels, and the switch says so.
        "stress_marks": bool(pointed) and segmented.language.split("-")[0].lower() == "ru",
        "has_taamim": bool(unaccented),
        "source_pointed": source_pointed,
        "mark_guessed": mark_guessed,
        # A verse is not a paragraph. Tanakh pairs one pasuk to a row, and rows spaced
        # like paragraphs put a blank line between every verse — a chapter then reads as
        # a list of separate sayings rather than as continuous text. Asked of the source
        # rather than guessed from the content, the same way `biblical.for_source()`
        # decides which difficulty bands to use, and for the same reason.
        "verse_by_verse": biblical,
        # Which of the two Hebrew faces this page carries. Scripture is set in a face cut
        # for the Masorah; a newspaper is not — but see `accented` above: the deciding
        # question is what the text holds, not which shelf it came from.
        "biblical": accented,
        "difficulty": None
        if annotation is None
        else {
            "method": method_label(annotation.method),
            "note": annotation.method_note,
            "annotator": annotation.annotator,
        },
        # Shnayim mikra, where it can be kept: a Hebrew source with Onkelos beside it. What
        # the section is called in it — an aliyah on a portion, a chapter on a book — or
        # "" where the practice is not offered, which is every other text on the shelf.
        "practice": (
            ("aliyah" if document.ingester.startswith("parasha/") else "chapter")
            if segmented.language.split("-")[0] == "he"
            and any(t.target_language in BESIDE for t in translations)
            else ""
        ),
        "translations": [
            {
                "id": f"t{index}",
                "name": translation.name,
                # What the switch calls it, on a text that carries more than one. The
                # language where the languages differ — Aramaic beside English is the
                # whole of what a reader doing shnayim mikra is choosing between — and
                # the rendering's own name where two are in the same language, since
                # "English | English" says nothing. The full name is the button's title.
                "label": (
                    pieces.each(partial(_companion_label, translation, segmented.language))
                    if with_companions and is_companion(translation, BESIDE)
                    else pieces.each(partial(_language_said, translation.target_language))
                    if into.count(translation.target_language) == 1
                    else translation.name
                ),
                # Which companion this is, where it sits beside the verse rather than in
                # the switch (targum-internal#414): what a reader's on or off is kept
                # under, the same on every text. "" for a translation.
                "companion": (
                    companion_key(translation, segmented.language, BESIDE)
                    if with_companions
                    else ""
                ),
                "on": companion_key(translation, segmented.language, BESIDE) not in COMPANIONS_OFF,
                "language": translation.target_language,
                "direction": direction_for(translation.target_language),
                "kind": translation.kind,
                "style": translation.style.value,
                "provider": translation.provider,
            }
            for index, translation in enumerate(translations)
        ],
    }

    written: list[Path] = []
    from ..audio.manifest import MANIFEST as RECORDING

    by_part = folder is not None and (folder / RECORDING).is_file()
    # A portion's sections are its aliyot, and the bar says so: "Aliyah 1 of 7", never
    # "Chapter 1 of 7" over Genesis 23 (beta review AS-05, 2026-11-03). Known by the
    # headings the cut writes; a haftarah has none of them.
    by_aliyah = not by_part and any(block.id.startswith("aliyah-") for block in document.blocks)
    for section in sections:
        segments = [by_id[sid] for sid in section.segment_ids]
        # Only this section's translations ship with the page, so a long book stays
        # openable on a phone.
        payload = {
            f"t{index}": {
                "text": {sid: translation.segments.get(sid, "") for sid in section.segment_ids},
                # Regions that fell back to paragraph pairing, so the reader can mark
                # them. A learner needs to know the pairing here is approximate.
                "coarse": [sid for sid in section.segment_ids if sid in set(translation.coarse)],
                # Which language this one is, and which way it runs. The page used to
                # take both from `translations[0]` and stamp them on the cells once, so
                # switching to a translation in another language left every cell claiming
                # the first one's language — and left the reader's word lookups asking
                # for meanings in a language nobody was reading.
                "language": translation.target_language,
                "direction": direction_for(translation.target_language),
                # A rendering read beside the text rather than into a language — Onkelos
                # — which the page shows without looking a word up in it. Only where it
                # is true, so every other text's payload is the one it always was.
                **(
                    {"beside": True, "tokens": beside_words(translation, section, by_id)}
                    if translation.target_language in BESIDE
                    else {}
                ),
                # Whether this one's lines are several comments joined with a newline
                # (targum-internal#200). The template can only stamp the rendering it
                # draws, so on a text carrying both Onkelos and Rashi a reader who
                # pressed Rashi got the comments run together again — the same shape of
                # bug as the language and direction three fields up, one press away.
                **({"commented": True} if _commentary_named(translation.name) else {}),
                # Beside the verse, in a cell of its own that the reader turns on and off
                # (targum-internal#414), rather than one position of the switch.
                **(
                    {
                        "companion": companion_key(translation, segmented.language, BESIDE),
                        **(
                            {
                                "tokens": commentary_beside_words(
                                    translation, section, read_words, glossaries
                                )
                            }
                            if (read_words := commentary_words_of.get(words_key(translation)))
                            is not None
                            else {}
                        ),
                    }
                    if with_companions and is_companion(translation, BESIDE)
                    else {}
                ),
            }
            for index, translation in enumerate(translations)
        }
        # Per-word data ships as offsets rather than as a span for every word. A book
        # has hundreds of thousands of tokens, and emitting markup for all of them up
        # front is what makes a reader too heavy for a phone.
        # Lemmas go in a table and the words point into it: the same lemma turns up
        # dozens of times in a chapter, and repeating it with every token is what makes
        # a page heavy.
        lemmas: list[str] = []
        # A row is a word, not a spelling: אֵלֶּה and אָלָה share the lemma אלה and get a
        # row each, because a row has one meaning and they have two. The lemma is
        # repeated on both — it is what the reader's marks are filed under, and a mark
        # on one is a mark on the other — and the pointed headword rides beside it in
        # `heads`, which is what the meaning is looked up by. A verb rides there too,
        # marked as one (`Token.head`): משנה the verb and משנה the noun are two rows.
        # Empty on every row of every word that has the spelling to itself, and the
        # table is left out where no row on the page needs it.
        lemma_at: dict[tuple[str, str, str], int] = {}
        heads: list[str] = []
        # Which language each row is in, where the page changes language inside its
        # segments (the Gemara's clauses, targum-internal#779). A row is one word in one
        # language there: a Hebrew שמע in the Mishnah and an Aramaic one in the Gemara
        # are two rows, each filed in its own list, and "" is a word whose clause nobody
        # can be sure of, filed in none. Everywhere else the key's last part is "" on
        # every row and the table is not shipped, so no other page changes.
        row_languages: list[str] = []
        # How each word is used on the page, its part of speech and the word after it,
        # for the false friends said only of some uses (`false_friends.gates`).
        uses: dict[int, list[tuple[str, str]]] = {}
        # Root and binyan belong to the dictionary form, not to the occurrence, so they
        # ride in tables beside the lemmas rather than on every token. Empty for every
        # word that is not a Hebrew verb, and for the verbs whose root could not be had
        # — and the table itself is left out where no word on the page had one.
        roots: list[str] = []
        # What targum's own root lexicons say of each word beyond a verb's root
        # (`annotate.root_card`, targum-internal#593 and #596): a Hebrew noun's root and
        # mishkal, a borrowed word, a Russian word's root morphs and prefixes. 0 for a
        # word with nothing to say, and both tables left out where no word has anything,
        # which is every page on a machine with no lexicon.
        shapes: list[list[object] | int] = []
        morphemes: list[list[object] | int] = []
        # Named `kin` and not `siblings`: on this page a sibling is another level of the
        # same weekly issue, and the word is taken.
        kin: list[int] = []
        families: list[list[list[str]]] = [[]]
        family_at: dict[str, int] = {"": 0}
        binyanim: list[str] = []
        # The conjugations of each verb on this page (targum-internal#300). A paradigm is
        # thirty-odd forms, so it cannot ride as one string per lemma the way a root
        # does: `paradigms` is an index per lemma into `tables`, and 0 means "no table
        # for this word". Only the verbs this page actually has, so a chapter carries its
        # own conjugations and not a dictionary.
        paradigms: list[int] = []
        tables: list[list[list[object]]] = [[]]
        table_at: dict[str, int] = {}
        # The feature names the tables point into, once per page rather than on every
        # form: `masculine` spelled out 200 times is most of what a table would weigh.
        feature_at: dict[str, int] = {}
        # And so does the register, for the same reason: which Hebrew a word belongs to
        # is a fact about the dictionary form. Codes rather than sentences, so the words
        # on the card can be rewritten without re-annotating a library.
        registers: list[str] = []
        # How a word is said belongs to the occurrence, not to the dictionary form — that
        # is the whole reason it is worth having — so it cannot ride beside the lemmas.
        # It rides in its own table instead, with an index on each token: a chapter has
        # far fewer distinct spellings than tokens, and the same word said twice is
        # stored once.
        sounds: list[str] = [""]
        # Beside each sound, what of it we guessed (`pronounce.guessed`), so the card can
        # say "inferred" (design.md §12, 2026-09-27). Keyed by the pair rather than the
        # reading: the same reading can be read off a mark in one place and guessed in
        # another. Nothing on the word rows grows; one small number per distinct sound.
        guesses: list[int] = [0]
        sound_at: dict[tuple[str, int], int] = {("", 0): 0}
        as_written = {segment.id: segment.text for segment in segmented.segments}
        # Which segments are Hebrew, for the pronoun on the end (targum-internal#450): a
        # Biblical page can switch into Aramaic, which writes its suffixes otherwise.
        hebrew_at = {
            segment.id: segment.language_in(segmented.language).split("-")[0].lower() == "he"
            for segment in segmented.segments
        }
        # And which are Aramaic, for the state lens: Onkelos, and the Aramaic of Daniel and
        # Ezra inside their Hebrew books (design.md §12, "Aramaic's lenses").
        aramaic_at = {
            segment.id: segment.language_in(segmented.language).split("-")[0].lower() == "arc"
            for segment in segmented.segments
        }
        # And which are the Gemara's, for its argument terms: an Aramaic segment of an amud
        # of the Bavli, so Onkelos's וְהָא, "and behold", is never read as "but surely".
        gemara_at = {
            segment.id: aramaic_at[segment.id] and _is_gemara(segment.ref or "")
            for segment in segmented.segments
        }
        # And where a segment changes language inside itself, each word's own: the
        # clause it stands in decides, not the segment (`Segment.language_at`).
        clauses_at = {segment.id: segment for segment in segmented.segments if segment.tongues}
        has_clauses = bool(clauses_at)

        # Whether a subject after its verb is looked for: Russian alone, where the case
        # says who did it and the order is free (`annotate.word_order`).
        ordered = segmented.language.split("-")[0].lower() == "ru"
        # And French register, *ne* dropped and *on* for "we" (`annotate.french_register`).
        french = segmented.language.split("-")[0].lower() == "fr"
        # How a split surface is put together, and the occurrence's grammar. Both are
        # facts about the occurrence, like the sound, and ride the same way: a table of
        # distinct strings with an index on each token, because ולבית is built the same
        # way every time it appears and a chapter conjugates far fewer ways than it has
        # words. Index 0 is "nothing to say".
        builts: list[str] = [""]
        built_at: dict[str, int] = {"": 0}
        grammar: list[str] = [""]
        grammar_at: dict[str, int] = {"": 0}
        # A written-short Aramaic word's full forms, by the form as printed (`_short_line`).
        shorts: dict[str, list[list[str]]] = {}
        words: dict[str, list[list[int]]] = {}
        # The "as said" marks, per row, where the page says how its French is said.
        said_marks: dict[str, list[list[object]]] = {}
        # What a French pronoun stands for, placed on this page: per segment, rows of
        # [the pronoun's row, the segment that names it, start, end]. Only once the words
        # are measured to be right (`model_lemma.antecedents_shown`), and only where they
        # are on this page to be gone to (targum-internal#264).
        stands: dict[str, list[list[object]]] = {}
        # Every form each verb is written in on this page, so the conjugation table a
        # word gets is one all of them agree on and not the first one's (#307).
        verb_forms: dict[tuple[str, str, str], list[str]] = {}
        # And the grammar each of those forms was tagged with, which is what tells a
        # participle's verb from a verb spelled like it (#307).
        verb_said: dict[tuple[str, str, str], list[tuple[str, str, str]]] = {}
        # Where an occurrence's own pointing names another table than the word's, or
        # refuses it: per segment, rows of [the token's row, the table] (#307, decided
        # 2026-10-03). Only where it differs, so a page the vowels change nothing on
        # weighs what it did.
        paradigms_here: dict[str, list[list[int]]] = {}
        # And an occurrence's own binyan where it is not the word's (targum-internal#508):
        # the row above is the first occurrence's, so Gen 12:3 וְנִבְרְכוּ (nif'al) was
        # shown as the page's first ברך, a pi'el. Per segment, [the token's row, binyan];
        # only where it differs, like `paradigms_here`, and its table rides there.
        binyanim_here: dict[str, list[list[object]]] = {}
        from ..annotate.base import not_vocabulary
        from ..annotate.root_card import hebrew_shape, russian_shape
        from ..annotate.verb_roots import root_for, said_roots

        # How the annotator spelled each verb's root where it gave one on the page, for a
        # hollow root the CC0 table files under both ו and י (`verb_roots.filled`, #601).
        said_rows: list[tuple[str, str | None]] = []
        if annotation is not None:
            from ..annotate.paradigms import bare as unpointed
            from ..annotate.paradigms import pointed_form, written_form

            for sid in section.segment_ids:
                for token in chips(annotation.tokens.get(sid) or ()):
                    if token.pos == "VERB":
                        said_rows.append((token.lemma, token.root))
                        form = written_form(token.surface, token.built)
                        # By binyan too: a nif'al's forms have no say in its pi'el's table.
                        verb = (token.lemma, token.head, token.binyan or "")
                        verb_forms.setdefault(verb, []).append(form)
                        verb_said.setdefault(verb, []).append(
                            (form, token.feats or "", token.surface)
                        )
        said = said_roots(said_rows)
        if annotation is not None:
            for sid in section.segment_ids:
                tokens = annotation.tokens.get(sid)
                # A row the post's head stands in for is not on the page to tap.
                if not tokens or sid in post_covers:
                    continue
                rows: list[list[int]] = []
                # A Hebrew line, where a run in another alphabet is a name and not a word.
                hebrew_line = hebrew_script and bool(
                    _HEBREW_LETTER.search(as_written.get(sid, "") or "")
                )
                on_row = [
                    token
                    for token in chips(tokens)
                    if not (sid in unwordly and inside(token.start, token.end, unwordly[sid]))
                    and not (hebrew_line and _foreign_letters_only(token.surface))
                ]
                # Which preposition each verb takes here, and which verb each preposition
                # goes with (Hebrew's fourth hard spot, `annotate.governed`), said on the
                # row's grammar line so it rides the table the card already reads.
                said_with = _governed_lines(tokens)
                # And a Russian subject standing after its verb, for the word-order lens:
                # Russian's word-order hard spot (`annotate.word_order`).
                if ordered:
                    for key, line in _order_lines(as_written.get(sid, ""), tokens).items():
                        said_with[key] = "|".join(p for p in (said_with.get(key), line) if p)
                if french:
                    for key, line in _register_lines(as_written.get(sid, ""), tokens).items():
                        said_with[key] = "|".join(p for p in (said_with.get(key), line) if p)
                # And the Gemara's argument terms, each word with the move its term makes:
                # Aramaic's seventh hard spot (`annotate.aramaic_moves`).
                if gemara_at.get(sid, False) or sid in clauses_at:
                    for key, line in _move_lines(as_written.get(sid, ""), tokens).items():
                        said_with[key] = "|".join(p for p in (said_with.get(key), line) if p)
                heard: dict[int, str] = {}
                if pronouncing is not None:
                    heard = _said_here(
                        as_written.get(sid, ""),
                        on_row,
                        pronouncing,
                        said_marks,
                        sid,
                        bare[sid],
                        to_bare[sid],
                    )
                # A name of several words is one chip (targum-internal#149).
                after_of = {
                    id(one): next_one.surface
                    for one, next_one in zip(on_row, on_row[1:], strict=False)
                }
                next_of = {
                    id(one): next_one for one, next_one in zip(on_row, on_row[1:], strict=False)
                }
                for token in on_row:
                    tongue = _tongue_of(clauses_at.get(sid), token, segmented.language)
                    hebrew_here = hebrew_at.get(sid, False) if tongue is None else tongue == "he"
                    if has_clauses:
                        said_in = (
                            tongue
                            if tongue is not None
                            else ("he" if hebrew_at.get(sid) else segmented.language)
                        )
                        filed = said_in.split("-")[0].lower()
                    else:
                        filed = ""
                    word = (token.lemma, token.head, filed)
                    verb = (token.lemma, token.head, token.binyan or "")
                    if word not in lemma_at:
                        lemma_at[word] = len(lemmas)
                        lemmas.append(token.lemma)
                        heads.append(token.head)
                        row_languages.append(filed)
                        # Less the roots known to be wrong, and filled from the CC0
                        # table where the annotator gave none (`annotate.verb_roots`).
                        word_language = "he" if hebrew_here else segmented.language
                        roots.append(
                            root_for(
                                token.lemma,
                                token.root,
                                token.pos,
                                word_language,
                                said.get(token.lemma, ""),
                            )
                        )
                        word_code = word_language.split("-")[0].lower()
                        shapes.append(
                            hebrew_shape(token.lemma, token.pos, roots[-1])
                            if word_code == "he" and not not_vocabulary(token.pos, token.entity)
                            else 0
                        )
                        morphemes.append(
                            russian_shape(token.lemma, token.pos)
                            if word_code == "ru" and not not_vocabulary(token.pos, token.entity)
                            else 0
                        )
                        binyanim.append(token.binyan or "")
                        # The other verbs built on this one's root, each with its binyan
                        # (targum-internal#301). Worked out from the same CC0 table the
                        # conjugations come from, so nothing is fetched and nothing is
                        # bought; empty for every word that is not a verb with a root.
                        kin.append(_family_at(token, families, family_at))
                        registers.append(token.word_register or "")
                        paradigms.append(
                            _paradigm_at(
                                token,
                                tables,
                                table_at,
                                feature_at,
                                tuple(verb_forms.get(verb, ())),
                                tuple(verb_said.get(verb, ())),
                            )
                        )
                    uses.setdefault(lemma_at[word], []).append(
                        (token.pos or "", after_of.get(id(token), "").lower())
                    )
                    # Offsets arrive measured against the segment as ingested, which may
                    # itself be pointed. They ship measured against the bare form, the
                    # one coordinate system the reader keeps everything in. Where the
                    # source had no marks the map is the identity and this costs nothing.
                    sound = ("", 0)
                    if token.ipa:
                        said_as = as_written.get(sid, "")[token.start : token.end]
                        # A known qamats qatan said "o" (`pronounce.qatan`), here as
                        # well as at the reading, so a text read before the list
                        # existed says כָּל right without being annotated again.
                        ipa = qatan(said_as, token.ipa)
                        sound = (
                            ipa,
                            guessed(
                                said_as,
                                ipa,
                                pointed=_pointed_word(pointed, sid, token, to_bare, bare),
                            ),
                        )
                    elif token.start in heard:
                        sound = (heard[token.start], 0)
                    if sound not in sound_at:
                        sound_at[sound] = len(sounds)
                        sounds.append(sound[0])
                        guesses.append(sound[1])
                    if token.built and token.built not in built_at:
                        built_at[token.built] = len(builts)
                        builts.append(token.built)
                    aramaic = aramaic_at.get(sid, False) if tongue is None else tongue != "he"
                    line = "|".join(
                        part
                        for part in (
                            token.feats or "",
                            said_with.get(id(token), ""),
                            _vav_line(biblical, token, as_written.get(sid, "")),
                            _suffix_line(hebrew_here, token, as_written.get(sid, "")),
                            _state_line(
                                aramaic, token, as_written.get(sid, ""), next_of.get(id(token))
                            ),
                            _particle_line(aramaic, token),
                            _arc_suffix_line(aramaic, token, as_written.get(sid, "")),
                            _stem_line(aramaic, token, as_written.get(sid, "")),
                            _short_line(aramaic, token, as_written.get(sid, ""), shorts),
                            _participle_line(aramaic, token, as_written.get(sid, "")),
                        )
                        if part
                    )
                    if line and line not in grammar_at:
                        grammar_at[line] = len(grammar)
                        grammar.append(line)
                    start, end = js_span(bare[sid], *map_span(token.start, token.end, to_bare[sid]))
                    row = [
                        start,
                        end,
                        token.band,
                        1 if token.split else 0,
                        lemma_at[word],
                        sound_at[sound],
                        # A name or a number, which the reader can tap and mark but
                        # which is never counted as vocabulary.
                        kind_of(token.pos, token.entity),
                        built_at.get(token.built or "", 0),
                        grammar_at.get(line, 0),
                    ]
                    # What the NER called it — a person, a place, a date — on the rows
                    # that have one and no other, so a page without entities weighs
                    # what it did.
                    label = LABEL_COLUMN.get(entity_label(token.entity), 0)
                    if label:
                        row.append(label)
                    rows.append(row)
                    seen = pointed_form(token.surface, token.built) if token.pos == "VERB" else ""
                    pointed_here = bool(seen) and seen != unpointed(seen)
                    other_binyan = (
                        token.pos == "VERB" and (token.binyan or "") != binyanim[lemma_at[word]]
                    )
                    if other_binyan:
                        binyanim_here.setdefault(sid, []).append(
                            [len(rows) - 1, token.binyan or ""]
                        )
                    if pointed_here or other_binyan:
                        here = _paradigm_at(
                            token,
                            tables,
                            table_at,
                            feature_at,
                            tuple(verb_forms.get(verb, ())),
                            tuple(verb_said.get(verb, ())),
                            seen if pointed_here else "",
                        )
                        if here != paradigms[lemma_at[word]]:
                            paradigms_here.setdefault(sid, []).append([len(rows) - 1, here])
                    if token.stands_for and antecedents_shown():
                        placed = _stands_at(token, sid, before_of.get(sid), bare, to_bare)
                        if placed and placed[0] in section.segment_ids:
                            stands.setdefault(sid, []).append([len(rows) - 1, *placed])
                words[sid] = rows
        # One table of meanings per target language, each parallel to `lemmas`. A reader
        # holding an English and a Russian translation carries both and shows whichever
        # its picker is on; a reader with one carries one, which is what every text built
        # so far is. Empty tables are left out rather than shipped as a row of "".
        # Looked up by the headword where a row has one: a glossary files a meaning under
        # the word, and for a shared spelling the word is the pointed form.
        forms = [head or lemma for lemma, head in zip(lemmas, heads, strict=True)]
        glosses = {
            code: filled
            for code, book in (glossaries or {}).items()
            if (filled := [book.entries.get(form, "") for form in forms]) and any(filled)
        }
        # Facts about the source word itself — a verb's citation form, a lying plural —
        # which any glossary that holds them can supply: they do not vary by target.
        citations = [""] * len(lemmas)
        plurals = [""] * len(lemmas)
        for book in (glossaries or {}).values():
            for at, form in enumerate(forms):
                citations[at] = citations[at] or book.citations.get(form, "")
                plurals[at] = plurals[at] or book.plurals.get(form, "")
        # A Russian verb's aspect partner and a word whose stress moves, looked up in
        # OpenRussian where this machine has its tables (targum-internal#259). Facts about
        # the dictionary form, so they ride beside the lemmas like the root. Nothing is
        # said about a lemma the dictionary spells two ways.
        # The ending a French word has that tells a noun's gender, where it has one
        # (targum-internal#263). The card names it only for a noun whose gender agrees.
        endings: list[str] = []
        if segmented.language.split("-")[0].lower() == "fr":
            from ..annotate.endings import ending_of

            endings = [ending_of(lemma) for lemma in lemmas]
        # Which way a Russian verb of motion goes, and the other verb of its pair
        # (`annotate/motion.py`): идти and ходить are both imperfective, so the aspect
        # line cannot tell them apart.
        motions: list[str] = []
        if segmented.language.split("-")[0].lower() == "ru":
            from ..annotate.motion import motion_of

            motions = [motion_of(lemma) for lemma in lemmas]
        # And the English it looks like and does not mean, from targum's own list
        # (targum-internal#267), behind its switch until a person has read the list. The
        # card says it only while the text is read into English.
        friends: list[list[str]] = []
        from ..annotate.false_friends import friend_of, is_on

        if is_on() and segmented.language.split("-")[0].lower() == "fr":
            friends = [friend_of(lemma, uses.get(at, ())) for at, lemma in enumerate(lemmas)]
        # A verb's aspect partner, and apart from it the verbs that are not partners but
        # stand beside it — постоять for a while, заплакать begin (David, 2026-10-30).
        # targum's own list answers for the verbs it covers, a none included; OpenRussian
        # answers for the rest, where this machine has it (`annotate/aspect_partners.py`).
        partners: list[str] = []
        related: list[str] = []
        stresses: list[str] = []
        partners_quoted = False
        if segmented.language.split("-")[0].lower() == "ru":
            from ..annotate.aspect_partners import partner_line, related_line

            for lemma in lemmas:
                partner_names, from_tables = partner_line(lemma, lexicon, PARTNERS)
                partners.append(" · ".join(partner_names))
                partners_quoted = partners_quoted or from_tables
            related = [related_line(lemma) for lemma in lemmas]
        if lexicon is not None:
            stresses = [" · ".join(lexicon.stress_line(lemma)) for lemma in lemmas]
        extensions = {
            name: table
            for name, table in (
                ("roots", roots),
                ("shapes", shapes),
                ("morphemes", morphemes),
                ("binyanim", binyanim),
                ("siblings", kin),
                # The families themselves, and the empty row at 0 that `siblings` means
                # "none" by — the same shape `conjugations` uses, and for the same
                # reason: one verb's family is drawn for every occurrence of it.
                ("families", families),
                ("paradigms", paradigms),
                # The tables themselves, and the feature names they point into. Both
                # left out entirely where no word on the page is a verb with a paradigm,
                # which is every non-Hebrew page and most short ones.
                # Whole, including the empty row at 0: `paradigms` indexes into this,
                # and 0 means "no table". Slicing it off would shift every index by one.
                ("conjugations", tables),
                (
                    "features",
                    [name for name, _ in sorted(feature_at.items(), key=lambda kv: kv[1])],
                ),
                ("partners", partners),
                ("related", related),
                ("motion", motions),
                ("stress", stresses),
                ("friends", friends),
            )
            if any(table)
        }
        # The conjugation tables and the feature names they point into ride after
        # `reader.js` (targum-internal#503): a card draws them folded shut, and they were
        # twelve kilobytes gzipped in front of Ki Tavo's first tap. Which verb has a table
        # (`paradigms`) stays in front, so the fold is on the card from the first one.
        late_tables = {
            name: extensions.pop(name)
            for name in ("conjugations", "features")
            if name in extensions
        }
        # Only where a word actually moved. A rebuild that changed no name ships nothing,
        # which is every rebuild after the first. An added key rather than a changed one,
        # so `PAYLOAD_VERSION` stays where it is — a reader that predates this passes over
        # what it does not know, and migrates when it is next rebuilt.
        carried_moves = bool(moves and (moves.get("lemmas") or moves.get("surfaces")))
        # Who speaks each line and where it is said, for a dialogue. Empty for every
        # other text, and computed per section so a scene split across pages carries only
        # the spans its own page needs.
        #
        # A portion's section has two readings (targum-internal#412), each a file beside
        # the page; the first is the one the page opens on, and everything below that
        # knew one recording goes on asking it.
        aloud = [
            _carried(taken, out_dir, section.number)
            for taken in voices(document, segments, folder, beside=recordings_beside)
        ]
        aloud = [taken for taken in aloud if taken.audio]
        spoken = aloud[0] if aloud else SILENT
        # Hear a silent text (targum-internal#246): on a Hebrew section with no
        # recording, and only while the voice has a price, the door and what it costs
        # in the reader's own hours. Nothing where audio exists or the voice is unpriced.
        voice_offer: dict[str, Any] | None = None
        from ..speech import speaks

        if not spoken.audio and speaks(document.language):
            from ..chat.hebrew import seconds_for, words_in
            from ..speech import priced

            if priced():
                seconds = seconds_for(words_in(*(segment.text for segment in segments)))
                voice_offer = {
                    "section": section.number,
                    "seconds": round(seconds),
                    "minutes": max(1, round(seconds / 60)),
                }
        # Who said each line. A scene's or a recording's speakers come with its audio;
        # a text that is turns without a sound — a saved conversation, a chat
        # photographed off a phone (2026-09-07) — carries the name on the block, and
        # the reader shows it beside the line the same way.
        speakers = dict(spoken.speakers)
        named = {block.id: block.speaker for block in document.blocks if block.speaker}
        for segment in segments:
            if segment.id not in speakers and segment.block_id in named:
                speakers[segment.id] = str(named[segment.block_id])
        # The one file too heavy to ride inside the page. Copied beside the reader and
        # named by a relative address, so a folder that travels to a disk keeps its
        # picture and the page still fetches nothing from any network (design.md §12).
        spoken_video = ""
        if spoken.video:
            reel = Path(spoken.video)
            _copy_beside(reel, out_dir / "video" / reel.name)
            spoken_video = f"video/{reel.name}"
        # Whether this section is an imported recording's part still waiting for its
        # transcript. The page says which work is owed, and the button asks for it.
        audio_waiting = any(segment.ref.endswith(":waiting") for segment in segments)
        # A waiting part used to carry what transcribing it would use, a credit a minute
        # (copy audit, 2026-09-28). Since 2026-10-07 the press on the recording's quote
        # is consent to every part and took every part's credits, so the page says it is
        # already paid for (design.md §12, "One press gets the whole video, a part at a
        # time").
        # Whether this chapter has been translated at all. A book is bought a chapter
        # at a time and every chapter's page is written regardless, so one nobody has
        # paid for used to render as the source beside a column of empty paragraphs —
        # which is what a reader who followed the arrow from chapter one walked into.
        # The same rule `Library.chapters()` applies, so the contents page and the
        # chapter page cannot disagree about which chapters are waiting.
        # Any rendering counts: a book bought a chapter at a time in one language and
        # held whole in another is translated wherever either has it. Which ones have
        # anything for this section is also what the switch says — a button that
        # empties the column is a control that lies, so one with nothing here is
        # offered disabled.
        covering = [
            index
            for index, translation in enumerate(translations)
            if any(translation.segments.get(sid) for sid in section.segment_ids)
        ]
        translated = bool(covering)
        covered = {f"t{index}" for index in covering}
        # Which rendering the cells are written with. The first, as it has always been
        # — which one a text opens on is not decided here (targum-internal#199) — unless
        # the first has nothing for this section and another does: the alternative was
        # an empty column with a switch beside it, under a page that said "not
        # translated yet" about a chapter that is. The script reads the choice off the
        # switch rather than assuming the first, and the direction and language stamped
        # on the cells are this rendering's and nobody else's: Hebrew against Onkelos
        # runs right to left on both sides, and against English on one.
        drawn_at = covering[0] if covering else 0
        drawing = translations[drawn_at]
        # The words to know before this chapter (targum-internal#97), behind its switch.
        # Not on a post, which is not a chapter, and not where there is nothing to tap.
        preread = (
            chapter_words(section.segment_ids, annotation, glossaries, drawing, translations)
            if preread_on and words and post is None
            else []
        )
        target_direction = direction_for(drawing.target_language)
        # Where the language turns, said once at the row where it does — "Aramaic" over
        # Daniel 2:4, "Hebrew" over 8:1 — rather than on every row of a chapter. Counted
        # from the document's language at the top of each page, because a page is opened
        # on its own: chapter 3 is Aramaic from its first verse, and a reader who opened
        # on it was not there when chapter 2 switched. A heading is the book's, not the
        # text's, and is neither a switch nor the end of one.
        switches: dict[str, str] = {}
        standing = segmented.language
        for segment in segments:
            if segment.kind is BlockKind.heading:
                continue
            now = segment.language_in(segmented.language)
            if now != standing:
                switches[segment.id] = language_name(now)
                standing = now
        # This page's share of the rows in another language, for the payload.
        tongues = {sid: languages[sid] for sid in section.segment_ids if sid in languages}
        chanted = {sid: accents[sid] for sid in section.segment_ids if sid in accents}
        html = env.get_template("reader.html.j2").render(
            **shared,
            # The page's own words in the language it is read in (targum-internal#184),
            # and in every other interface language where they differ (`chromed`).
            t=pieces.words(page_words),
            # And its counted ones. The voice offer counted in raw English with a
            # hand-rolled `'' if n == 1 else 's'`, so the one line on this page telling
            # a reader what something costs was the one line not in their language
            # (2026-09-23).
            tn=pieces.counts(page_counts),
            page_language=pieces.each(lambda code: code),
            # Which language the page is written in, for what is decided once rather
            # than put in per reader: the chrome's face.
            chrome_base=pieces.base,
            # The chrome's Cyrillic cut, named for a reader whose interface is Russian on
            # a page written in another, and carried by nobody else.
            chrome_cyrillic=pieces.varied(
                {
                    code: {SHEET: "face-chrome-upright-cyrillic.css"}
                    if code == "ru"
                    else Markup("")
                    for code in pieces.languages
                }
            )
            if pieces.base != "ru"
            else Markup(""),
            # The reader's own sentences for its scripts (`reader.js`'s `t`), in a block
            # of their own so each interface language's can stand in for the page's.
            # The page's own, carried; every other language's, named (`chromed.WORDS`).
            strings_block=pieces.varied(
                {
                    code: carried_named({WORDS: code, "said": bool(said_marks)})
                    if code == pieces.base
                    else {WORDS: code, "said": bool(said_marks)}
                    for code in pieces.languages
                }
            ),
            section=section,
            translated=translated,
            # A Jewish text with no English by choice (targum-internal#774): nothing is
            # waiting, so the page says nothing is, and offers nothing to buy.
            withheld=not translated and any(is_withheld(t) for t in translations),
            audio_waiting=audio_waiting,
            # Words to tap: the Hebrew's, or Onkelos's beside it (targum-internal#202).
            words=bool(words)
            or any(
                translation.target_language in BESIDE
                and any(translation.segments.get(sid) for sid in section.segment_ids)
                for translation in translations
            )
            # And Rashi's, beside it (targum-internal#414).
            or any(
                with_companions and words_key(translation) in commentary_words_of
                for translation in translations
            ),
            # The case lens, on a page whose words carry a case — which is to say a
            # Russian one (targum-internal#261).
            cases=any("Case=" in line for line in grammar),
            # The prepositions lens, on a page whose verbs say what they take — a Hebrew
            # one with DICTA's syntax (design.md §12, "Lenses wait for a second read").
            # Not on a Biblical page, where the spot is declared out (targum-internal#454):
            # the few verses DICTA's fallback parsed would light a lens the register does
            # not claim.
            governs=not is_biblical(document.source) and any("Takes=" in line for line in grammar),
            # The word-order lens, on a Russian page with a subject after its verb
            # (design.md §12, "Subjects after their verb, on a lens").
            orders=any("Order=VS" in line for line in grammar),
            # The vav lens, on a Biblical page with a vav-consecutive on it
            # (targum-internal#449).
            vavs=any("Vav=Cons" in line for line in grammar),
            # The suffix lens, on a Hebrew page with a pronoun on the end of a word
            # (targum-internal#450).
            # And on a page of Aramaic, where it lights the ending alone (design.md §12,
            # "Aramaic's lenses").
            suffixes=any("Pron=" in line or "Ending=" in line for line in grammar),
            # The state lens, one state at a time, on a page of Aramaic with a word whose
            # form says its state (design.md §12, "Aramaic's lenses", 2026-10-25).
            states=[
                name
                for name in ("Emph", "Abs", "Cstr")
                if any(f"State={name}" in line.split("|") for line in grammar)
            ],
            # The particles lens, ד־ and ית one at a time, on a page of Aramaic that has
            # either (design.md §12, "Aramaic's lenses").
            particles=[
                name
                for name in ("D", "Yat")
                if any(f"Particle={name}" in line.split("|") for line in grammar)
            ],
            # The moves lens, one move at a time, on a page of the Gemara with an argument
            # term on it (design.md §12, "Aramaic's lenses").
            moves=[
                name
                for name in ("source", "question", "objection", "answer", "verdict")
                if any(f"Move={name}" in line.split("|") for line in grammar)
            ],
            # The daf: the Gemara with Rashi and Tosafot beside it, laid out as Vilna
            # printed it on a desk (design.md §12, 2026-12-01; targum-internal#775).
            daf=is_daf(document.source, translations),
            daf_nav=daf_nav,
            # CC BY asks to be named where the work is used, and the words are used in
            # the reader, so the naming goes in the reader rather than in a file about
            # the reader. Keyed off what actually ran: a text annotated before the swap
            # carries Stanza's name and gets no DICTA credit it did not earn.
            words_credit=bool(annotation and annotation.annotator.startswith("dicta/")),
            glosses_credit=glosses_credit,
            text_credit=text_credit,
            edition_credit=edition,
            layer_credits=layers,
            # Russian's words read here (annotate/russian.py), named the same way and on the
            # same key: the carve-out in LICENSING.md promised it, and OpenCorpora's
            # CC BY-SA asks it.
            russian_words_credit=bool(annotation and annotation.annotator.startswith("ru-local/")),
            # The vowel points likewise, and only where the model actually pointed a
            # word: a text its edition pointed throughout names the vocalizer that was
            # ready and never ran, and owes it nothing.
            pointing_credit=bool(
                vocalization
                and vocalization.machine
                and vocalization.vocalizer.startswith("dicta/")
            ),
            # The false friends' script, only where the page carries the table.
            false_friends="friends" in extensions,
            # CC BY-SA asks the same naming, on a page that quoted the tables — which the
            # stress marks do too, since every mark was confirmed against them.
            # A partner from targum's own list quotes nothing of theirs.
            lexicon_credit=partners_quoted
            or "stress" in extensions
            or bool(machine and segmented.language.split("-")[0].lower() == "ru"),
            # How the French is said (targum-internal#266): the switch, its script and its
            # style, and Morphalou's notice. Nothing of it where the switch is off.
            said=bool(said_marks),
            segments=[segment for segment in segments if segment.id not in post_covers],
            preread=preread,
            preread_shown=PREREAD_SHOWN,
            # The post's card, on the page that opens the text (a post is one page).
            post=post if section.number == 1 else None,
            heard_from=heard_from,
            # And where a film's caption starts, on whichever page it falls.
            post_caption=post["caption_from"] if post else "",
            verses=verses,
            numbers=numbers,
            letters=letters,
            plates=plates,
            first_plate=next((sid for sid in section.segment_ids if sid in plates), ""),
            ends=ends,
            continues=continues,
            captions=captions,
            pictures=pictures,
            dressing=dressing,
            languages=languages,
            switches=switches,
            bare=bare,
            pointed=pointed,
            unaccented=unaccented,
            machine=machine,
            speakers=speakers,
            # Every line either reading can say gets its control; pressed under the
            # reading that has no span for it, the control does nothing.
            spoken={sid: span for taken in reversed(aloud) for sid, span in taken.spans.items()},
            # The switch and the credits, where a section has two readings.
            voices=[
                {
                    "key": taken.voice,
                    "credit": taken.credit,
                    "credited": pieces.each(partial(_sound_said, taken.credited)),
                    "licence": taken.licence,
                    "licence_url": taken.licence_url,
                }
                for taken in aloud
            ]
            if len(aloud) > 1
            else [],
            # The player asks whether there is a recording; the per-line controls ask
            # whether there are spans. Prose has the first and not the second.
            spoken_audio=bool(spoken.audio),
            voice_offer=voice_offer,
            # A language no voice reads and no licensed recording of is on the shelf
            # (`stages.UNVOICED`, design.md §12, 2026-12-02): the line that says so, where
            # Listen would be. Never beside a recording or a film, which are the voice.
            unvoiced=_unvoiced(document.language) if not (spoken.audio or spoken_video) else "",
            spoken_video=spoken_video,
            # The cut's shape, so the frame is right before the film has loaded.
            spoken_frame=spoken.frame if spoken_video else [],
            # The video's home, for the one control that leaves the page. Where the
            # source was a file there is none, and the control is not drawn.
            spoken_home=spoken.home,
            # Whether this is a text somebody brought, which its owner may correct and
            # cut into parts (targum-internal#533). The script asks the server before it
            # draws the row; this keeps `correct.js` off every library text's page.
            correctable=own_source(document.source, spoken.home),
            # Which service, for the control's name; and whether its address takes a
            # time, which only YouTube's does — an Instagram reel opens at its start.
            spoken_home_named=video_hosts.named(spoken.home),
            spoken_home_timed=spoken.home.startswith(video_hosts.YOUTUBE.home),
            spoken_label=pieces.each(partial(_sound_said, spoken.label)),
            speech_credit=spoken.credit,
            speech_credited=pieces.each(partial(_sound_said, spoken.credited)),
            speech_licence=spoken.licence,
            speech_licence_url=spoken.licence_url,
            target_language=drawing.target_language,
            target_direction=target_direction,
            drawn_id=f"t{drawn_at}",
            covered=covered,
            primary=drawing.segments,
            # The drawn rendering's own shape: its references set as citations where the
            # text's edition sets its own, and its translator's footnotes (sefaria/6).
            tr_dressing={
                sid: cuts
                for sid in section.segment_ids
                if (
                    cuts := [
                        *(
                            shape.english_citations(drawing.segments.get(sid, ""))
                            if cites_its_own
                            else []
                        ),
                        *(
                            (note.at, note.at, f"note:{note.mark}")
                            for note in drawing.notes.get(sid, ())
                        ),
                        *((mark.start, mark.end, mark.kind) for mark in drawing.marks.get(sid, ())),
                    ]
                )
            },
            tr_notes={
                sid: drawing.notes[sid] for sid in section.segment_ids if drawing.notes.get(sid)
            },
            primary_coarse=set(drawing.coarse),
            # Whether the rendering beside the text is a commentary rather than a
            # translation (targum-internal#200). A verse of Rashi is several comments
            # joined with a newline, and a newline in a line of prose is whitespace: they
            # ran together and read as one comment. Scoped to the rendering rather than
            # set on every `.tr`, because a translation's line has no such structure and
            # a stray newline in one should go on collapsing.
            primary_commentary=_commentary_named(drawing.name),
            # The companions beside each verse (targum-internal#414): Onkelos, Rashi, Rashi
            # in English, each a cell of its own under the verse, in the order a printed
            # chumash sets them. Only those with something in this section.
            companions=[
                {
                    "id": f"t{index}",
                    "key": companion_key(translation, segmented.language, BESIDE),
                    "label": pieces.each(
                        partial(_companion_label, translation, segmented.language)
                    ),
                    "language": translation.target_language,
                    "direction": direction_for(translation.target_language),
                    "commented": _commentary_named(translation.name),
                    "on": companion_key(translation, segmented.language, BESIDE)
                    not in COMPANIONS_OFF,
                    "text": {
                        sid: line
                        for sid in section.segment_ids
                        if (line := translation.segments.get(sid, "")) and line.strip() != EMPTY
                    },
                    # A commentary's catchwords, bold as printed (sefaria/6).
                    "cuts": {
                        sid: [(mark.start, mark.end, mark.kind) for mark in marks]
                        for sid in section.segment_ids
                        if (marks := translation.marks.get(sid))
                    },
                }
                for index, translation in enumerate(translations)
                if with_companions
                and is_companion(translation, BESIDE)
                and index in covering
                and index != drawn_at
            ],
            # Rashi and the other commentaries beside the verse ride after `reader.js`
            # (targum-internal#409): a word in the verse answers a tap before their text
            # and word tables are parsed. The rendering drawn in the column never waits.
            data_late=embed_json(
                {
                    "translations": {
                        key: entry
                        for key, entry in payload.items()
                        if _rides_late(entry, key, drawn_at)
                    },
                    **({"extensions": late_tables} if late_tables else {}),
                    # This text's lemma renames, in the first block until targum-internal#503:
                    # a browser carries its marks across once, and every page after
                    # that had them in front of its first tap for nothing.
                    **({"moves": moves} if carried_moves else {}),
                }
            )
            if late_tables
            or carried_moves
            or any(_rides_late(entry, key, drawn_at) for key, entry in payload.items())
            else "",
            data=embed_json(
                {
                    "schemaVersion": PAYLOAD_VERSION,
                    "translations": {
                        key: entry
                        for key, entry in payload.items()
                        if not _rides_late(entry, key, drawn_at)
                    },
                    "words": words,
                    "lemmas": lemmas,
                    **({"heads": heads} if any(heads) else {}),
                    # Facts a language knows about its dictionary forms and the format
                    # does not: a Hebrew verb's root and binyan today; an Arabic root, a
                    # Japanese reading and its pitch, tomorrow. Each is a table parallel
                    # to the lemmas, named for the fact, and a reader draws the ones it
                    # understands and passes over the rest. Kept out of the top level so
                    # the top level stays the format — what every language carries — and
                    # left out wherever no word on the page had any of them. Two tables,
                    # not one, because a binyan can be tagged where a three-letter root
                    # could not honestly be had.
                    **({"extensions": extensions} if extensions else {}),
                    # Left out where the two registers agreed about every word on the
                    # page, and for every language the question is not asked of, rather
                    # than shipping a row of empty strings the reader would never read.
                    **({"registers": registers} if any(registers) else {}),
                    # Which register the reader is standing in, so the card can say the
                    # same fact from where they are: a word out of the Tanakh is
                    # ordinary in a Tanakh and an import in a newspaper.
                    "sourceRegister": "biblical" if is_biblical(document.source) else "modern",
                    # Left out entirely where nothing was read, rather than shipping a
                    # table holding one empty string in every reader that has no Hebrew.
                    **({"sounds": sounds} if len(sounds) > 1 else {}),
                    # The French "as said" switch's marks (targum-internal#266), left out
                    # wherever the switch is off, so a page without them is the page it was.
                    **({"said": said_marks} if said_marks else {}),
                    # Parallel to the sounds, and left out where nothing on the page was
                    # guessed — a pointed, accented Tanakh chapter says nothing more.
                    **({"guessed": guesses} if any(guesses) else {}),
                    # How split words are put together and how each occurrence is
                    # conjugated or declined, for the card's own lines. Left out, like
                    # the sounds, wherever an annotation written before they existed —
                    # or a language they say nothing about — gave the tables nothing.
                    **({"built": builts} if len(builts) > 1 else {}),
                    **({"grammar": grammar} if len(grammar) > 1 else {}),
                    # What each written-short word on the page stands for (`_short_line`).
                    **({"abbreviations": shorts} if shorts else {}),
                    # Whether a finite past is the passé simple, which only a text read
                    # wholly by a question that tells it from the imparfait can say
                    # (`model_lemma.tenses_apart`). Left out everywhere else, and the
                    # card then says "past", as it always did.
                    **(
                        {"tensesApart": True}
                        if annotation is not None and tenses_apart(annotation.annotator)
                        else {}
                    ),
                    **({"stands": stands} if stands else {}),
                    # An occurrence's own table where its pointing says another than the
                    # word's (targum-internal#307). Absent wherever it says nothing new.
                    **({"paradigmsHere": paradigms_here} if paradigms_here else {}),
                    **({"binyanimHere": binyanim_here} if binyanim_here else {}),
                    # A verb's citation form and a noun's lying plural, parallel to the
                    # lemmas. Left out while nothing on the page has either — which is
                    # every text glossed before they existed.
                    **({"citations": citations} if any(citations) else {}),
                    **({"plurals": plurals} if any(plurals) else {}),
                    **({"endings": endings} if any(endings) else {}),
                    "glosses": glosses,
                    # Which rows are in another language than the page's, by tag. Left
                    # out where none is, which is every text but two. The reader does
                    # not read it yet — those rows ship no tokens, so it has nothing to
                    # decide — but a row that says what it is beats one a script would
                    # have to infer from a missing table.
                    **({"languages": tongues} if tongues else {}),
                    # Which list each row's word is filed in, parallel to the lemmas, where
                    # the page changes language inside its segments: "he", "arc", or ""
                    # for none (targum-internal#779). Left out on every other page, whose
                    # rows are all in their segment's language.
                    **({"tongues": row_languages} if has_clauses else {}),
                    # Each word's ruling accent, [bareStart, bareEnd, key, disjunctive],
                    # on scripture that carries them; left out everywhere else.
                    **({"accents": chanted} if chanted else {}),
                    "levelNames": BAND_NAMES,
                    # The reader's own words ride in `strings_block` since 2026-11-03,
                    # where each interface language's can stand in for the page's.
                    # Which text this is. Lists are kept per document, not per
                    # language, so reading two articles does not pool their words.
                    "document": segmented.document_hash,
                    # Which part of it this file is. A targum finishes at the end of a
                    # chapter rather than at the end of a book (targum-internal#173), so
                    # what the reader marks finished is (document, section) — and the
                    # section number is the identity every other part of the build
                    # already uses for a section: the filename, the contents page's rows
                    # and the pager all name it, and a second notion of which part this
                    # is would be one more thing that can disagree.
                    "section": section.number,
                    # The book a portion was cut from, whose chapters finished in its own
                    # reader show this aliyah finished here (targum-internal#446). Read,
                    # never written: the finish was counted once, in the book.
                    **({"carriesFrom": carries_from} if carries_from else {}),
                    # How many there are, which is what tells the page whether a
                    # finished section is a finished document. A single-section text
                    # keeps the meaning its pre-2026-09-04 record had.
                    "sections": len(sections),
                    "title": document.title or "",
                    # For naming an export of the language's words, which the reader
                    # otherwise only knows by its tag.
                    "languageName": language_name(segmented.language),
                    # Whether the source carries its own phonetic layer, and so opens
                    # showing it. Nikkud and trope here — a Tanakh arrives pointed and
                    # someone chose it for that, where a newspaper's points are guessed
                    # — and furigana, harakat and pinyin are the same question.
                    "sourceMarked": source_pointed,
                    # Which target's meanings are on their way, if any. Words are looked
                    # up one at a time now, so most readers have none coming and must not
                    # sit asking for one for ten minutes — and a reader that switches to
                    # a language nobody bought a glossary for must not start asking
                    # either.
                    "glossPending": glossary_pending,
                    # A dialogue's audio and where each line sits in it. Absent for every
                    # other kind of text, rather than an empty table in every reader.
                    # On the audio, not the spans: prose has a recording and no spans,
                    # and keying this on spans left the player on the page with nothing
                    # behind it — a control that does nothing, which is worse than none.
                    **(
                        {
                            "speech": {
                                "audio": spoken.audio,
                                # The sidecar's relative address, never its bytes.
                                **({"video": spoken_video} if spoken_video else {}),
                                # Where the video lives and where this part starts in
                                # it, so the link home can open at the line being
                                # read. Only where there is a home to go to.
                                **(
                                    {"home": spoken.home, "offset": spoken.offset}
                                    if spoken.home
                                    else {}
                                ),
                                "spans": spoken.spans,
                                # Each written word's clock, char offsets mapped into
                                # the bare text like every token row, so the card can
                                # find the sound under a tapped word by overlap alone.
                                **(
                                    {"words": _word_clocks(spoken, bare, to_bare)}
                                    if spoken.words
                                    else {}
                                ),
                                # A portion's two readings, the first being the one
                                # above. Each its own file, spans and clocks, and its
                                # own credit, which the switch puts beside the player.
                                **(
                                    {
                                        "voices": [
                                            {
                                                "key": taken.voice,
                                                "audio": taken.audio,
                                                "spans": taken.spans,
                                                **(
                                                    {"words": _word_clocks(taken, bare, to_bare)}
                                                    if taken.words
                                                    else {}
                                                ),
                                            }
                                            for taken in aloud
                                        ]
                                    }
                                    if len(aloud) > 1
                                    else {}
                                ),
                            }
                        }
                        if spoken.audio
                        else {}
                    ),
                }
            ),
            previous=None if section.number == 1 else sections[section.number - 2],
            following=None if section.number == len(sections) else sections[section.number],
            # Whether the next chapter is translated already, by the same rule as this
            # one's `translated`: the reader asks for the next at 60% of this one, and a
            # page that says it is there asks nothing. A text off the shared shelf or a
            # portion is not the reader's to buy, so that asking was a 404 in the console
            # on every one of them (known issues 2026-10-12, m6).
            following_ready=section.number < len(sections)
            and (
                any(is_withheld(translation) for translation in translations)
                or any(
                    translation.segments.get(sid)
                    for translation in translations
                    for sid in sections[section.number].segment_ids
                )
            ),
            # An imported recording is made a part at a time, the next as the reader
            # opens the one before (2026-10-07, design.md §12, "One press gets the whole
            # video, a part at a time"): the page asks for it once, on opening, instead
            # of at 60% of the way through as a book's page does.
            by_part=by_part,
            by_aliyah=by_aliyah,
            standalone=single,
            # How many parts the text is in, for the line under a video (#422).
            section_count=len(sections),
            # A portion's first and last aliyah lead on to the portions either side of
            # it, in the order of the book (targum-internal#446). Not `previous` and
            # `following`: those are this text's own sections, whose number the page
            # buys ahead and counts known words in, and a neighbour is another text.
            beyond_before=(beyond or {}).get("before") if section.number == 1 else None,
            beyond_after=(beyond or {}).get("after") if section.number == len(sections) else None,
        )
        name = "index.html" if single else section.filename
        written.append(_write(out_dir / name, seal(html, pieces)))

    if not single:
        # Which chapters each file holds, so the contents page can send `#2:1` on to the
        # file that has chapter 2 in it. Not the section number: a range ingested from
        # chapter 12 puts chapter 12 in the first file, and only the refs know that.
        chapters = {
            section.number: " ".join(
                dict.fromkeys(
                    verses[sid].split(":")[0] for sid in section.segment_ids if sid in verses
                )
            )
            for section in sections
        }
        # And the first and last address each file holds, so a verse link can pick the
        # file that has the verse and not merely the chapter: a portion's files are
        # aliyot, and a chapter runs across them (targum-internal#142). Segment order
        # within a section is verse order, so first and last are positional.
        held = {
            section.number: [verses[sid] for sid in section.segment_ids if sid in verses]
            for section in sections
        }
        spans = {n: (a[0], a[-1]) if a else ("", "") for n, a in held.items()}
        groups = portion_groups(sections, chapters, verses, document.source)
        index = env.get_template("index.html.j2").render(
            **shared,
            t=page_words(chrome),
            tn=page_counts(chrome),
            page_language=_page_language(chrome),
            strings=script_strings(chrome, "contents."),
            # Words, not sentences, as the boards' contents count a part (design.md §12,
            # "A text is named in everyday words", 2026-10-09): the count and how it is
            # written, grouped as the page's language groups a thousand.
            section_words={
                number: (n, f"{n:,}".replace(",", "\u00a0" if chrome == "ru" else ","))
                for number, n in section_word_counts(sections, by_id).items()
            },
            chapters=chapters,
            groups=groups,
            spans=spans,
        )
        written.insert(0, _write(out_dir / "index.html", seal(index, pieces)))
        # What the server's contents page is drawn from (design.md §12, "A contents page
        # is a page of its own", 2026-10-09): data about the text, never about a reader,
        # so a page built once on the shared shelf is the same for everybody.
        _write(
            out_dir / CONTENTS,
            json.dumps(
                contents_manifest(
                    document,
                    sections,
                    by_id,
                    chapters=chapters,
                    spans=spans,
                    groups=groups,
                    section_parts=section_parts,
                    medium=medium,
                    biblical=biblical,
                    folder=folder,
                    cover=drawn if has_cover(covers, drawn) else "",
                    english=english_title(document, chrome),
                    language=segmented.language,
                ),
                ensure_ascii=False,
            ),
        )
    return written


#: The file a multi-part reader's contents page is drawn from, beside its pages.
CONTENTS = "contents.json"

#: Its shape, so the server can refuse one written by an older targum rather than misread
#: it. Bumped when a key changes meaning; a key added is not a bump.
CONTENTS_VERSION = 1

#: A heading that only says where a section falls — "Section 4", "Part 3", "VI", "פרק א",
#: "Глава 2", "חלק 2 · 10:01–24:38" — and not what it is about. On a contents page it stands
#: above the row as a kicker, and the first line is the row's title (David, 2026-10-08).
_LABEL = re.compile(
    r"^\s*(?:"
    r"(?:part|section|chapter|глава|часть|раздел|פרק|חלק|capitolo|chapitre)\s+\S{1,8}"
    r"|[IVXLCDM]{1,7}|\d{1,4}"
    r")\s*[.:]?\s*(?:[·•–—-].*)?$",
    re.IGNORECASE,
)

#: How much of a first line a row carries: a line, not a paragraph.
FIRST_LINE = 90


def is_label(title: str) -> bool:
    """Whether a section's heading is only a label (`_LABEL`), or none at all."""
    return not title.strip() or bool(_LABEL.match(title))


def first_line(text: str, most: int = FIRST_LINE) -> str:
    """The opening of a section, cut at a word and marked as cut where it is."""
    line = " ".join(text.split())
    if len(line) <= most:
        return line
    cut = line[:most].rsplit(" ", 1)[0].rstrip(" ,;:—–-")
    return (cut or line[:most]) + "…"


def contents_manifest(
    document: Document,
    sections: list[Section],
    by_id: Mapping[str, Segment],
    *,
    chapters: Mapping[int, str],
    spans: Mapping[int, tuple[str, str]],
    groups: list[dict[str, Any]],
    section_parts: Mapping[int, list[int]],
    medium: str,
    biblical: bool,
    folder: Path | None,
    cover: str,
    english: str,
    language: str,
) -> dict[str, Any]:
    """A multi-part text as its contents page draws it: each part's title, first line,
    length and place, and for a film each part's time and frame. Worked out at build time,
    from what the build already has, so serving the page reads one small file."""
    parts_kept: dict[int, Any] = {}
    frames: dict[int, str] = {}
    duration = 0.0
    if folder is not None and medium in ("watch", "listen"):
        from ..audio import manifest as manifest_module

        kept = manifest_module.load(folder)
        if kept is not None:
            parts_kept = {part.number: part for part in kept.parts}
            duration = kept.duration
            if medium == "watch":
                from ..video import poster

                frames = poster.part_frames(folder)
    words = section_word_counts(sections, by_id)
    minutes = section_minutes(sections, by_id)
    rows = []
    for section in sections:
        opening = next(
            (
                by_id[sid].text
                for sid in section.segment_ids
                if sid in by_id
                and by_id[sid].kind not in (BlockKind.heading, BlockKind.byline)
                # A part not made yet holds one placeholder line, its own time.
                and not by_id[sid].ref.endswith(":waiting")
            ),
            "",
        )
        numbers = list(section_parts.get(section.number, []))
        held = [parts_kept[n] for n in numbers if n in parts_kept]
        row: dict[str, Any] = {
            "number": section.number,
            "file": section.filename,
            "title": section.title,
            "label": is_label(section.title) or medium in ("watch", "listen"),
            "first": first_line(opening),
            "words": words.get(section.number, 0),
            "minutes": minutes.get(section.number, 1),
            "chapters": chapters.get(section.number, ""),
            "from": spans.get(section.number, ("", ""))[0],
            "to": spans.get(section.number, ("", ""))[1],
            "parts": numbers,
        }
        if held:
            row["start"] = min(part.start for part in held)
            row["end"] = max(part.end for part in held)
            row["frame"] = next((frames[n] for n in numbers if n in frames), "")
        rows.append(row)
    return {
        "version": CONTENTS_VERSION,
        "document": document.content_hash,
        "title": document.title or "",
        "english": english if english != document.title else "",
        "author": document.author or "",
        "source": document.source,
        "language": language,
        "medium": medium,
        "layout": "film" if medium == "watch" else "tanakh" if biblical else "book",
        "cover": cover,
        "seconds": round(duration),
        "sections": rows,
        "groups": [
            {
                "portion": group["portion"],
                "sections": [section.number for section in group["sections"]],
            }
            for group in groups
        ],
    }


def portion_groups(
    sections: list[Section],
    chapters: Mapping[int, str],
    verses: Mapping[str, str],
    source: str,
) -> list[dict[str, Any]]:
    """The chapter rows of a contents page, grouped under the portion each falls in.

    A reader who opens the Torah week to week thinks in portions — בראשית, נח, לך לך —
    and a book listed as fifty numbered chapters cannot take them there. For a book the
    weekly readings are cut from, each group is one portion: its name, its range, its
    own page, and the chapters that begin inside it. A chapter two portions share —
    Genesis 6, where בראשית ends at 6:8 and נח starts at 6:9 — is listed once, under the
    portion it starts in; the next portion's name links to its own first verse, in
    whichever file holds it.

    Every other text, and the five on a machine with no corpus, come back as one group
    with no portion, and the template draws the flat list it always drew. The layer is
    data, not a special case, and a reader fetches nothing: the portions are read off the
    corpus index here, at build time.
    """
    from ..parasha.build import portions_for

    starts = portions_for(source) if source.startswith("sefaria:") else []
    if not starts:
        return [{"portion": None, "sections": list(sections)}]

    # Which file holds each chapter — the contents page's own `data-chapters`, turned
    # round — so a portion's name can link to its first verse in the file that has it.
    holder: dict[str, Section] = {}
    for section in sections:
        for number in chapters.get(section.number, "").split():
            holder.setdefault(number, section)

    def opens_at(section: Section) -> tuple[int, int]:
        for sid in section.segment_ids:
            address = verses.get(sid, "")
            chapter, _, verse = address.partition(":")
            if chapter.isdigit() and verse.isdigit():
                return int(chapter), int(verse)
        return (0, 0)

    groups: list[dict[str, Any]] = []
    for section in sections:
        at = opens_at(section)
        placed = None
        for start in starts:
            if (start.chapter, start.verse) <= at:
                placed = start
            else:
                break
        key = placed.slug if placed is not None else None
        if not groups or groups[-1]["key"] != key:
            portion = None
            if placed is not None:
                holding = holder.get(str(placed.chapter))
                where = f"#{placed.chapter}:{placed.verse}"
                portion = {
                    "slug": placed.slug,
                    "name": placed.name,
                    "hebrew": placed.hebrew or placed.name,
                    # An en dash for the range: Hebcal writes a hyphen, and on a page
                    # this is a span of chapters, not a compound.
                    # The book's own range only: a week's line can carry a festival's
                    # extra reading after a semicolon ("…40:23; Numbers 7:1-17").
                    "summary": placed.summary.split(";")[0].strip().replace("-", "–"),
                    "href": holding.filename + where if holding is not None else where,
                }
            groups.append({"key": key, "portion": portion, "sections": []})
        groups[-1]["sections"].append(section)
    return groups


def clock(seconds: float) -> str:
    """A place in a film as a player writes it: 4:12, or 1:02:09 past the hour."""
    whole = max(0, int(seconds))
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def _grouped(n: int, language: str) -> str:
    """A count as the page's language groups a thousand: 24,387, or 24 387 in Russian."""
    return f"{n:,}".replace(",", "\u00a0" if language.split("-")[0] == "ru" else ",")


#: "Part 3", the heading a section is given where it has none (`split_sections`), said
#: again in the page's language rather than shown in the build's English.
_UNTITLED = re.compile(r"^Part (\d+)$")


def _era_of_source(source: str, language: str) -> str:
    """Which older Hebrew the catalogue text a build was made from is in, said
    ("Revival-era Hebrew, 1890s"), or "" where it is modern, the Tanakh, another
    language, or nobody's catalogue row (David, 2026-10-25; design.md §12, "An older
    Hebrew says which it is"). Asked of the catalogue when the page is drawn, so a text
    built before the label existed says it too."""
    from ..catalogue import era_said, matching

    if not source:
        return ""
    entry = matching(source)
    return era_said(entry, language) if entry is not None else ""


def contents_page(
    manifest: Mapping[str, Any],
    state: Mapping[str, Any],
    *,
    token: str = "",
    language: str = "en",
    mine: bool = True,
    picture: str = "",
) -> str:
    """A multi-part text's contents page, on the desk (design.md §12, "A contents page is
    a page of its own", 2026-10-09): drawn per request by the server from the build's
    `contents.json` and what it knows of the reader — `state` holds `place` (the account's,
    or None), `finished` (section numbers as strings) and `known` (by section number,
    running words and known ones, and the forms not yet met)."""
    from ..coverage import MAP_STEPS
    from ..strings import SOURCE
    from ..strings import catalogue as catalogue_of

    t = page_words(language)
    tn = page_counts(language)
    layout = str(manifest.get("layout") or "book")
    medium = str(manifest.get("medium") or "read")
    source_language = str(manifest.get("language") or "")
    source_direction = direction_for(source_language) if source_language else "ltr"
    place = state.get("place") or None
    finished = {str(n) for n in state.get("finished") or ()}
    known = state.get("known") or {}
    here = str(place.get("section") or "") if place else ""
    seconds_at = float(place.get("seconds") or 0) if place else 0.0

    def share(tokens: int, hits: int) -> int | None:
        return int(hits * 100 / tokens) if tokens else None

    rows: list[dict[str, Any]] = []
    for section in manifest.get("sections") or []:
        number = int(section["number"])
        title = str(section.get("title") or "")
        first = str(section.get("first") or "")
        untitled = _UNTITLED.match(title)
        part_name = str(t("parts.page.part", "Part {n}", n=number))
        kicker: str
        heading: str
        line: str
        if layout == "film":
            kicker, heading, line = "", part_name, first
        elif layout == "tanakh":
            # "בראשית י״ב": the book's name and the chapter's letters; the letters stand in
            # the margin and the first verse is the row.
            kicker, heading, line = (title.split()[-1] if title else ""), first or title, ""
        elif section.get("label"):
            kicker = part_name if untitled or not title else title
            heading, line = (first or kicker), ""
            if heading == kicker:
                kicker = ""
        else:
            kicker, heading, line = "", title, first
        counted = known.get(number) or known.get(str(number))
        tokens, hits, fresh = counted if counted else (0, 0, 0)
        start = section.get("start")
        end = section.get("end")
        rows.append(
            {
                "number": number,
                "file": section["file"],
                "kicker": kicker,
                "heading": heading,
                "line": line,
                # A label and a part's name are the page's words; a title and a first
                # line are the text's own.
                "heading_is_text": layout != "film" and heading != part_name,
                "words": int(section.get("words") or 0),
                "words_said": _grouped(int(section.get("words") or 0), language),
                "minutes": int(section.get("minutes") or 1),
                "chapters": section.get("chapters") or "",
                "from": section.get("from") or "",
                "to": section.get("to") or "",
                "parts": section.get("parts") or [],
                "known": share(tokens, hits),
                "fresh": fresh,
                "read": str(number) in finished,
                "here": str(number) == here,
                "frame": section.get("frame") or "",
                "time": f"{clock(start)}–{clock(end)}" if start is not None and end else "",
                "start": start,
            }
        )
    count = len(rows)
    all_words = sum(row["words"] for row in rows)
    all_minutes = sum(row["minutes"] for row in rows)
    tokens_all = sum((known.get(row["number"]) or (0, 0, 0))[0] for row in rows)
    hits_all = sum((known.get(row["number"]) or (0, 0, 0))[1] for row in rows)
    read_count = sum(1 for row in rows if row["read"])
    # The whole text's figure is the one every other page prints for it (design.md §12,
    # "A text's figure is our estimate until your marks settle it", 2026-11-04;
    # targum-internal#716 P1-1): the server's `coverage.state` of the whole build, our
    # estimate where that is it, said as ours. The parts' own lines stay their marks.
    whole = state.get("whole") or None
    known_all = share(tokens_all, hits_all)
    known_said = ""
    if isinstance(whole, Mapping) and isinstance(whole.get("known"), (int, float)):
        from ..level import known_percent

        estimated = whole.get("estimated")
        if isinstance(estimated, (int, float)):
            known_all = known_percent(float(estimated))
            # Its own key (targum-internal#716): the chooser's sentence, borrowed, ended
            # in a full stop the page had to strip, and moved whenever the chooser's did.
            known_said = str(
                t(
                    "parts.page.you-know-estimate",
                    "You know about {n}% of its words (our estimate)",
                    n=known_all,
                )
            )
        else:
            known_all = known_percent(float(whole["known"]))
    if known_all is not None and not known_said:
        known_said = str(t("parts.page.you-know", "You know {n}% of its words", n=known_all))

    # Continue, where the account knows the place; the medium's first verb where not
    # (§6). Signed out, the page's script reads this browser's own place instead.
    at_row = next((row for row in rows if row["here"]), None)
    if at_row is not None:
        if layout == "film" and seconds_at:
            go = t(
                "parts.page.continue-part-at",
                "Continue: part {n}, {time}",
                n=at_row["number"],
                time=clock(seconds_at),
            )
        elif layout == "film" or medium == "listen":
            go = t("parts.page.continue-part", "Continue: part {n}", n=at_row["number"])
        else:
            go = t("parts.page.continue-chapter", "Continue: chapter {n}", n=at_row["number"])
        go_href = at_row["file"]
    else:
        go = (
            t("contents.page.start-watching", "Start watching")
            if medium == "watch"
            else t("contents.page.start-listening", "Start listening")
            if medium == "listen"
            else t("contents.page.start-reading", "Start reading")
        )
        go_href = rows[0]["file"] if rows else ""

    source = str(manifest.get("source") or "")
    entry = _entry_of_source(source)
    filed = f"home.kind.{entry.kind.value}" if entry is not None else ""
    if layout == "film":
        kind = t("parts.page.kind-video", "Video")
    elif medium == "listen":
        kind = t("parts.page.kind-recording", "Recording")
    elif layout == "tanakh":
        kind = t("parts.page.kind-tanakh", "Tanakh")
    else:
        # A tractate is not a "Book" (beta review AS-10, 2026-11-03): a classical text
        # says what it is, by the shelf it stands on (`catalogue.shelf_of`).
        from ..catalogue import shelf_of

        shelf = shelf_of("prose", source, source_language)
        shelved: Markup | None = {
            "tanakh": t("parts.page.kind-tanakh", "Tanakh"),
            "mishnah": t("parts.page.kind-tractate", "Tractate"),
            "halakhah": t("parts.page.kind-mishneh-torah", "Mishneh Torah"),
            "targum": t("parts.page.kind-targum", "Aramaic translation"),
        }.get(shelf)
        kind = shelved or Markup("")
        # Else what the catalogue files it as, as the Library says it: a news article is
        # not a «Книга» (beta review 2026-11-03, R29). Not "prose", which the Library
        # calls Tanakh and which the shelves above have already said.
        if not kind and filed and filed != "home.kind.prose" and filed in catalogue_of(SOURCE):
            kind = t(filed, catalogue_of(SOURCE)[filed])
        kind = kind or t("parts.page.kind-book", "Book")
    # The title under the Hebrew in the reader's language where the catalogue names the
    # text in it; the build wrote its own language's (beta review 2026-11-03, R26).
    english = (english_of_source(source, language) if entry is not None else "") or str(
        manifest.get("english") or ""
    )

    by_number = {row["number"]: row for row in rows}
    groups = []
    for group in manifest.get("groups") or [{"portion": None, "sections": list(by_number)}]:
        members = [by_number[n] for n in group.get("sections") or [] if n in by_number]
        if members:
            groups.append({"portion": group.get("portion"), "rows": members})

    seconds = int(manifest.get("seconds") or 0)
    hero_frame = ""
    if layout == "film":
        lead = at_row or next((row for row in rows if row["frame"]), None)
        hero_frame = (lead or {}).get("frame", "") if lead else ""

    return (
        _environment()
        .get_template("contents.html.j2")
        .render(
            t=t,
            tn=tn,
            page_language=_page_language(language),
            strings=script_strings(language, "contents.", "parts."),
            languages=_language_names(language),
            token=token,
            manifest=manifest,
            layout=layout,
            medium=medium,
            source_language=source_language,
            source_direction=source_direction,
            rows=rows,
            groups=groups,
            count=count,
            all_words=_grouped(all_words, language),
            all_minutes=all_minutes,
            hours=all_minutes // 60,
            minutes_left=all_minutes % 60,
            film_minutes=max(1, round(seconds / 60)) if seconds else all_minutes,
            known_all=known_all,
            known_said=known_said,
            read_count=read_count,
            placed=at_row is not None,
            stopped=clock(seconds_at) if layout == "film" and at_row and seconds_at else "",
            go=go,
            go_href=go_href,
            kind=kind,
            english=english,
            era=_era_of_source(str(manifest.get("source") or ""), language),
            mine=mine,
            picture=picture,
            hero_frame=hero_frame,
            duration=clock(seconds) if seconds else "",
            has_audio=medium in ("watch", "listen"),
            signed_in=bool(state.get("signed_in")),
            # The Tanakh map's own steps, which a chapter's square is shaded by here too.
            steps=MAP_STEPS,
        )
    )


def _write(path: Path, html: str) -> Path:
    # Whole or not at all: the server hands this page to whoever opens it, and a page
    # read while it was being truncated and rewritten was served blank (beta-found,
    # 2026-11-06).
    return write_atomic(path, html)


def _pointed_word(
    pointed: Mapping[str, str],
    sid: str,
    token: Token,
    to_bare: Mapping[str, list[int]],
    bare: Mapping[str, str],
) -> str:
    """The word as the reader shows it pointed, for `pronounce.guessed`; "" where the
    segment has no pointing or the token falls outside it."""
    line = pointed.get(sid)
    if not line or sid not in to_bare:
        return ""
    start, end = map_span(token.start, token.end, to_bare[sid])
    positions = _positions(line, bare.get(sid, ""))
    if end >= len(positions):
        return ""
    first, last = map_span(start, end, positions)
    return line[first:last]


@lru_cache(maxsize=256)
def _positions(line: str, bare: str) -> list[int]:
    """Kept for the few lines being rendered now, not the whole shelf (the box is 7.7 GB).
    Aligned on the bare line, since a scene's pointed line may have fewer letters (#568)."""
    from ..vocalize import aligned_positions

    return aligned_positions(line, bare)
