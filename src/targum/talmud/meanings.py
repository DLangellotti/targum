"""Every word on a built amud with the meaning targum already holds for it (2026-12-03).

David, 2026-12-03, on Berakhot 2a: tapping הָאַשְׁמוּרָה in the Mishnah said "we found
nothing — write your own". "We should be able to find these words." The corpus was cut
with the edition's glossary alone (`gloss.edition_glossary`), which knows the Gemara's
Aramaic by Steinsaltz's bold spans and nothing else, so every Hebrew word on the daf —
the Mishnah, and Rashi, Tosafot and Steinsaltz's Hebrew in the margins — went without a
meaning: about one in a hundred had one.

This fills the reader each amud already has, from what is already held and costs nothing:

- **A Hebrew word** (a word of a segment the page reads as Hebrew, and every word of a
  commentary) takes targum's Talmud hand tables first (`closed.TALMUD_TERMS`, the
  abbreviations), then the meaning already bought for it in the shared cache, the same
  one a Hebrew card shows on any other text, then the edition's own, then Steinsaltz's
  meaning for the same word read on other amudim (`pool`). Nothing is bought.
- **A word of the Gemara** never takes the cache (design.md §12, 2026-12-02: "nothing is
  taken from the cache"): the hand tables, then the edition's own reading of this amud,
  then Steinsaltz's for the same word on other amudim.
- **A word written short** (`מתני׳`, `אע״ג`) is a word of the abbreviations table or of
  the edition, never the cache's: cut off at its mark, `מתני` is "my loins".

**Steinsaltz across the Bavli** (`pool`). Each amud's glossary holds what his bold spans
gave the words of that amud. Put together, the words he glosses on many amudim have a
meaning he gives most of the time (מאי "what", טעמא "the reason"), and a word met on an
amud whose own spans missed it takes that one. Only where it is his clear habit: at
least `POOL_AT_LEAST` amudim, and at least `POOL_SHARE` of the meanings he gives it,
because a single span read out of step is how של came to say "ostracism is".

**Read from what the amud kept.** The reader page carries every word table it needs, and
`glossary.en.json` the edition's meanings; nothing is annotated again and nothing is
fetched. The edition's glossary is left as the pipeline wrote it, so it stays the record
of what Steinsaltz said and the pool is never fed what the cache said.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..paths import write_atomic

#: The version of the fill, stamped into `built.json` as `meanings`.
VERSION = "1"

#: Where the Bavli-wide reading of Steinsaltz's meanings is kept, at the corpus's root.
POOL_FILE = "meanings-pool.json"
#: How many amudim must give a word the same meaning, and what share of the meanings
#: given it that one must be, before the other amudim take it.
POOL_AT_LEAST = 4
POOL_SHARE = 0.35

_DATA = re.compile(
    r'(<script type="application/json" id="(targum-data|targum-data-late)"[^>]*>)(.*?)(</script>)',
    re.S,
)
#: A mark that writes a word short: gershayim inside it, or a geresh after it.
_SHORT_INSIDE = re.compile(r"[א-ת][\"״”][א-ת]")
_SHORT_AFTER = re.compile(r"[א-ת]['׳’]$")
_EDGES = "\"“”'‘’()[]{}.,:;?!־-–—״׳"


# -- Steinsaltz across the Bavli ------------------------------------------------------------


def pool_from(glossaries: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Each word's meaning where Steinsaltz's spans give it one meaning most of the time,
    read from every amud's edition glossary. Said in lower case where he says it so
    anywhere (`What` and `what` are one meaning, and a card says "what")."""
    from ..annotate.gloss import EDITION

    votes: dict[str, Counter[str]] = {}
    shown: dict[str, dict[str, str]] = {}
    for book in glossaries:
        if book.get("provider", EDITION) != EDITION:
            continue
        for form, meaning in (book.get("entries") or {}).items():
            said = str(meaning).strip()
            if not said:
                continue
            folded = said.lower()
            votes.setdefault(form, Counter())[folded] += 1
            held = shown.setdefault(form, {})
            if folded not in held or said == folded:
                held[folded] = said
    out: dict[str, str] = {}
    for form, counted in votes.items():
        meaning, times = counted.most_common(1)[0]
        if times >= POOL_AT_LEAST and times / sum(counted.values()) >= POOL_SHARE:
            out[form] = shown[form][meaning]
    return out


def write_pool(root: Path) -> dict[str, str]:
    """Read every amud's edition glossary under `root` and keep the pool beside them."""
    books = []
    for path in sorted(root.glob("*/*/glossary.en.json")):
        try:
            books.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    pool = pool_from(books)
    write_atomic(root / POOL_FILE, json.dumps(pool, ensure_ascii=False, sort_keys=True) + "\n")
    return pool


def read_pool(root: Path) -> dict[str, str]:
    try:
        loaded = json.loads((root / POOL_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): str(v) for k, v in loaded.items()} if isinstance(loaded, dict) else {}


# -- the sources --------------------------------------------------------------------------


def _unmarked(form: str) -> str:
    from ..models import MARKS

    for mark in MARKS:
        if form.endswith(mark):
            return form[: -len(mark)]
    return form


def hand(form: str) -> str:
    """targum's Talmud hand tables: an argument term of one word, or a short form."""
    from ..annotate import closed

    plain = _unmarked(form)
    term = closed.TALMUD_TERMS.get(plain)
    if term is not None:
        return term.gloss
    return short_form(plain)


def short_form(word: str) -> str:
    """What a word written short stands for, from the abbreviations table: every full
    form's meaning, commonest first, as a card says several senses."""
    from ..annotate import closed

    found = closed.abbreviation(word)
    if found is None:
        return ""
    return "; ".join(dict.fromkeys(meaning for _, meaning in found.readings[:3]))


@dataclass
class Sources:
    """What a meaning may come from, held for a run: the cache's answers are asked once
    a word, whatever amud it is met on."""

    pool: Mapping[str, str] = field(default_factory=dict)
    cache: Any = None
    _held: dict[str, str] = field(default_factory=dict)

    def cached(self, form: str) -> str:
        """The meaning bought for a Hebrew word in any text, or "". Never buys."""
        if form in self._held:
            return self._held[form]
        from ..annotate.gloss import cached_gloss, gloss_provider_name
        from ..cache import Cache

        if self.cache is None:
            self.cache = Cache()
        held = cached_gloss(form, "he", "en", gloss_provider_name(), cache=self.cache)
        said = held.gloss if held is not None else ""
        self._held[form] = said
        return said

    def hebrew(self, form: str, edition: str, short: str | None, article: bool = False) -> str:
        if short is not None:
            return short_form(short) or edition
        found = hand(form) or self.cached(form)
        if not found and article and form == _unmarked(form) and len(form) > 2:
            # The article left on the lemma (הָאַשְׁמוּרָה filed as האשמורה): the word is
            # the rest, and the pointing says the ה is the article.
            found = self.cached(form[1:])
        return found or edition or self.pool.get(form, "")

    def aramaic(self, form: str, edition: str, short: str | None) -> str:
        if short is not None:
            return short_form(short) or edition
        return hand(form) or edition or self.pool.get(form, "")


# -- one page -----------------------------------------------------------------------------


def _word_at(text: str, start: int, end: int) -> str:
    """The whole written word a token stands in, from space to space."""
    left = text.rfind(" ", 0, start) + 1
    right = text.find(" ", end)
    return text[left : right if right >= 0 else len(text)]


def written_short(text: str, start: int, end: int) -> str | None:
    """The word a token is part of, where that word is written short, else None."""
    if not text or end > len(text):
        return None
    word = _word_at(text, start, end).strip(" \t\n.,:;?!()[]{}")
    word = word.lstrip("\"“”'‘’")
    if _SHORT_INSIDE.search(word) or _SHORT_AFTER.search(word.rstrip('"“”.,:;?!')):
        return word.rstrip('"“”.,:;?!')
    return None


@dataclass
class Count:
    """Words on a page, and how many of them have a meaning, by what they are."""

    words: Counter[str] = field(default_factory=Counter)
    meant: Counter[str] = field(default_factory=Counter)

    def add(self, other: Count) -> None:
        self.words.update(other.words)
        self.meant.update(other.meant)


def _bare(text: str) -> tuple[str, list[int]]:
    """The bare text, and for each bare index where it starts in `text`."""
    from ..vocalize.base import strip_nikkud

    bare, to_bare = strip_nikkud(text)
    starts = [0] * (len(bare) + 1)
    for at in range(len(to_bare) - 1, -1, -1):
        starts[to_bare[at]] = at
    starts[len(bare)] = len(text)
    return bare, starts


#: The letters the article takes a qamats or a patah before, with no dagesh to follow.
_GUTTURALS = "אהחער"


def pointed_article(word: str) -> bool:
    """Whether a pointed word opens with the article: ה with a patah and a dagesh in the
    next letter (הַכֹּהֵן), or a qamats or patah before a guttural (הָאִישׁ, הֶחָג aside).
    Unpointed, nothing can say, and the answer is no."""
    import unicodedata

    text = unicodedata.normalize("NFD", word or "")
    if not text.startswith("ה"):
        return False
    at = 1
    marks = ""
    while at < len(text) and unicodedata.combining(text[at]):
        marks += text[at]
        at += 1
    if at >= len(text) or not ("\u05b7" in marks or "\u05b8" in marks):
        return False
    letter = text[at]
    after = ""
    at += 1
    while at < len(text) and unicodedata.combining(text[at]):
        after += text[at]
        at += 1
    if letter in _GUTTURALS:
        return True
    return "\u05b7" in marks and "\u05bc" in after


def _fill_table(
    lemmas: list[str],
    heads: list[str],
    rows_by: Mapping[str, list[list[int]]],
    text_of: Callable[[str], str],
    hebrew_of: Callable[[str], bool],
    edition: Mapping[str, str],
    sources: Sources,
    count: Count,
    what: Callable[[str], str],
) -> list[str]:
    """A word table's meanings, parallel to its lemmas."""
    tongues: list[set[bool]] = [set() for _ in lemmas]
    shorts: list[Counter[str]] = [Counter() for _ in lemmas]
    articles: list[int] = [0] * len(lemmas)
    seen: list[int] = [0] * len(lemmas)
    for sid, rows in rows_by.items():
        text = text_of(sid)
        bare, starts = _bare(text)
        hebrew = hebrew_of(sid)
        for row in rows:
            at = row[4]
            if not 0 <= at < len(lemmas):
                continue
            tongues[at].add(hebrew)
            seen[at] += 1
            short = written_short(bare, row[0], row[1])
            if short is not None:
                shorts[at][short] += 1
            if row[1] <= len(bare) and pointed_article(text[starts[row[0]] : starts[row[1]]]):
                articles[at] += 1
    meanings: list[str] = []
    for at, lemma in enumerate(lemmas):
        form = (heads[at] if at < len(heads) else "") or lemma
        short_counted = shorts[at].most_common(1)
        short = (
            short_counted[0][0]
            if short_counted and short_counted[0][1] * 2 > max(seen[at], 1)
            else None
        )
        given = str(edition.get(form, "") or "")
        # A lemma the page files in the Hebrew list: every place it is met is Hebrew. One
        # met in the Gemara as well is the Gemara's (`reader.js`, `tongueOfLemma`).
        if tongues[at] == {True}:
            article = articles[at] * 2 > max(seen[at], 1)
            meanings.append(sources.hebrew(form, given, short, article))
        else:
            meanings.append(sources.aramaic(form, given, short))
    for sid, rows in rows_by.items():
        for row in rows:
            at = row[4]
            if not 0 <= at < len(lemmas) or (len(row) > 6 and row[6] != 0):
                continue
            kind = what(sid)
            count.words[kind] += 1
            count.meant[kind] += bool(meanings[at])
    return meanings


def _text_in(texts: Mapping[str, Any]) -> Callable[[str], str]:
    def text_of(sid: str) -> str:
        return str(texts.get(sid, "") or "")

    return text_of


def _named(name: str) -> Callable[[str], str]:
    def kind(_sid: str) -> str:
        return name

    return kind


def _always(_sid: str) -> bool:
    return True


def refill(
    page: str,
    edition: Mapping[str, str],
    sources: Sources,
    segment_text: Mapping[str, str] | None = None,
) -> tuple[str, Count]:
    """A reader page with every word's meaning filled, and the count of what it has.

    `edition` is the amud's own glossary (`glossary.en.json`), `segment_text` the
    Gemara's segments as the page has them (`segments.json`), for the marks that write a
    word short."""
    count = Count()
    blocks = {match.group(2): match for match in _DATA.finditer(page)}
    if "targum-data" not in blocks:
        return page, count
    data = json.loads(blocks["targum-data"].group(3))
    late = json.loads(blocks["targum-data-late"].group(3)) if "targum-data-late" in blocks else {}
    texts = segment_text or {}
    languages = data.get("languages") or {}

    def hebrew_segment(sid: str) -> bool:
        return str(languages.get(sid, "")).split("-")[0] == "he"

    filled = _fill_table(
        list(data.get("lemmas") or []),
        list(data.get("heads") or []),
        data.get("words") or {},
        lambda sid: texts.get(sid, ""),
        hebrew_segment,
        edition,
        sources,
        count,
        lambda sid: "hebrew" if hebrew_segment(sid) else "gemara",
    )
    glosses = dict(data.get("glosses") or {})
    glosses["en"] = filled
    data["glosses"] = glosses
    for block in (data, late):
        for entry in (block.get("translations") or {}).values():
            table = entry.get("tokens") if isinstance(entry, dict) else None
            if not isinstance(table, dict) or not table.get("words"):
                continue
            if str(table.get("language", "")).split("-")[0] != "he":
                continue
            said = entry.get("text") or {}
            name = str(entry.get("companion") or "commentary").removesuffix("-he")
            meant = _fill_table(
                list(table.get("lemmas") or []),
                list(table.get("heads") or []),
                table["words"],
                _text_in(said),
                _always,
                edition,
                sources,
                count,
                _named(name),
            )
            table_glosses = dict(table.get("glosses") or {})
            if any(meant):
                table_glosses["en"] = meant
            else:
                table_glosses.pop("en", None)
            if table_glosses:
                table["glosses"] = table_glosses
            else:
                table.pop("glosses", None)
    from ..render.builder import embed_json

    replaced = {"targum-data": str(embed_json(data))}
    if "targum-data-late" in blocks:
        replaced["targum-data-late"] = str(embed_json(late))

    def put(match: re.Match[str]) -> str:
        return match.group(1) + replaced[match.group(2)] + match.group(4)

    return _DATA.sub(put, page), count


def measure(page: str) -> Count:
    """What a page's words have now, without filling anything."""
    count = Count()
    blocks = {match.group(2): match for match in _DATA.finditer(page)}
    if "targum-data" not in blocks:
        return count
    data = json.loads(blocks["targum-data"].group(3))
    late = json.loads(blocks["targum-data-late"].group(3)) if "targum-data-late" in blocks else {}
    languages = data.get("languages") or {}

    def tally(table: Mapping[str, Any], kind: Callable[[str], str]) -> None:
        meant = (table.get("glosses") or {}).get("en") or []
        for sid, rows in (table.get("words") or {}).items():
            for row in rows:
                if len(row) > 6 and row[6] != 0:
                    continue
                count.words[kind(sid)] += 1
                count.meant[kind(sid)] += bool(row[4] < len(meant) and meant[row[4]])

    tally(
        data,
        lambda sid: "hebrew" if str(languages.get(sid, "")).split("-")[0] == "he" else "gemara",
    )
    for block in (data, late):
        for entry in (block.get("translations") or {}).values():
            table = entry.get("tokens") if isinstance(entry, dict) else None
            if isinstance(table, dict) and table.get("words"):
                name = str(entry.get("companion") or "commentary").removesuffix("-he")
                tally(table, _named(name))
    return count


# -- one amud -----------------------------------------------------------------------------


def refresh(folder: Path, sources: Sources) -> Count | None:
    """Fill an amud's reader where it stands. None where the amud has no reader."""
    reader = folder / "reader" / "index.html"
    try:
        page = reader.read_text(encoding="utf-8")
    except OSError:
        return None
    edition: dict[str, str] = {}
    try:
        book = json.loads((folder / "glossary.en.json").read_text(encoding="utf-8"))
        edition = {str(k): str(v) for k, v in (book.get("entries") or {}).items()}
    except (OSError, ValueError):
        pass
    texts: dict[str, str] = {}
    try:
        cut = json.loads((folder / "segments.json").read_text(encoding="utf-8"))
        texts = {str(one["id"]): str(one.get("text") or "") for one in cut.get("segments") or []}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    filled, count = refill(page, edition, sources, texts)
    if filled != page:
        write_atomic(reader, filled)
    return count
