"""What a word of the Tanakh means, in a word or two, from Rabbi Ernest Klein's dictionary.

David, 2026-12-01: "We want only orthodox jewish sources." The brief glosses a Tanakh
word's card showed came from STEP Bible (Tyndale House, Cambridge), and they are gone.
These replace them: *A Comprehensive Etymological Dictionary of the Hebrew Language for
Readers of English* by Rabbi Dr. Ernest Klein (Carta Jerusalem, 1987), which Sefaria
publishes under CC BY-NC 4.0 (design.md §12, 2026-12-01).

**How a word finds its entry.** The tagging already says which lexeme every word of the
Tanakh is, by its Strong's number, and the lexicon says that lexeme's pointed headword
(`oshb.headword`). Klein files a noun under its pointed form (`מֶלֶךְ`) and a verb under
its bare root with a numeral where roots are spelled alike (`ברא ᴵ`, `ברא ᴵᴵ`). So:

1. A Klein headword pointed exactly as the lexicon points it is the word.
2. Otherwise, a verb (by the tagging's own morphology) takes the first of Klein's roots
   spelled as it is, the root's commonest sense coming first in Klein as it does in use.
3. Otherwise, a spelling Klein files once is that entry.
4. Otherwise nothing: two entries and no way to say which is the honest answer, and a
   card says nothing rather than the wrong word's meaning.

**What is kept of an entry.** Only the first definition, cut to a word or two by rule
(`cut`): no etymology, no notes, no later senses. A model writes none of it. targum's
hand fixes go on top, from `klein_changes.tsv`, which is also the note of what targum
changed.

**Where it is kept.** Fetched from Sefaria once, on the machine that builds (`fetch`),
never in the repository: a word list licensed NC is not ours to ship in an AGPL tree.
"""

from __future__ import annotations

import html
import json
import re
import threading
import unicodedata
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import quote

from ..errors import TargumError
from ..paths import write_atomic

#: Sefaria's lexicon lookup, every dictionary's entries for one spelling; only Klein's
#: are read. `never_split` keeps it to the spelling asked, without prefixes taken off.
SOURCE = "https://www.sefaria.org/api/words/{word}?never_split=1"
LEXICON = "Klein Dictionary"

#: The brief glosses, by Strong's number (bare, as a meaning is filed).
FILE = "klein.json"
#: What Klein answered for each spelling: its headwords and each one's first definition.
#: Kept so a fetch that stops is picked up where it stopped, and the table rebuilt from it
#: without asking Sefaria again.
RAW = "klein-raw.json"
#: Which way `pick` chose between Klein's headwords when the table was written. A box
#: writes the table once and keeps it, so a better choice reached nobody until the file
#: was deleted by hand (shin and sin told apart, 2026-12-02). When the stamp beside the
#: table is not this, the next fetch writes the table again from `RAW`, asking Sefaria
#: nothing it was asked before.
PICKER = "2"
STAMP = "klein.picker"


def current(home: Path) -> bool:
    """Whether the table at `home` is there and was chosen the way `pick` chooses now —
    or is there with nothing to choose it again from: written again only from `RAW`,
    never by asking Sefaria for all of it a second time."""
    stamp = home / STAMP
    if not (home / FILE).is_file():
        return False
    if not (home / RAW).is_file():
        return True
    return stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == PICKER


CREDIT = "Klein's Comprehensive Etymological Dictionary of the Hebrew Language"
PUBLISHER = "Carta Jerusalem"
LINK = "https://www.sefaria.org/Klein_Dictionary"
LICENCE = "CC BY-NC 4.0"
LICENCE_URL = "https://creativecommons.org/licenses/by-nc/4.0/"
#: The change note and the hand fixes, in one file beside this one.
CHANGES = Path(__file__).with_name("klein_changes.tsv")

#: How many lookups are in flight at once. Polite: Sefaria is a nonprofit's server.
WORKERS = 6
#: How often one spelling is asked before the fetch gives up on it for this run.
TRIES = 4


def pause(seconds: float) -> None:
    """Wait before asking again; a seam for the tests."""
    import time

    time.sleep(seconds)


#: Klein's homograph numerals, ᴵ ᴵᴵ ᴵᴵᴵ ᴵⱽ ⱽ ⱽᴵ.
_NUMERAL = re.compile(r"[ᴵⱽᵛ]+")
#: Hebrew points and cantillation: everything combining in the Hebrew block.
_POINTS = re.compile(r"[֑-ׇ]")
_CANTILLATION = re.compile(r"[֑-ֽֿ֯׀׃ׅׄ׆]")
_TAG = re.compile(r"<[^>]+>")


def headword_key(written: str) -> str:
    """A headword as compared: no numeral, no cantillation or meteg, no spaces, and no
    dagesh but a vav's shuruk — Klein writes `בֶֽגֶד` garment where the lexicon has
    `בֶּגֶד`, and `בֶּֽגֶד` is his betrayal."""
    text = _NUMERAL.sub("", unicodedata.normalize("NFD", written or ""))
    text = _CANTILLATION.sub("", text)
    text = re.sub(r"(?<!ו)\u05bc", "", text)
    return unicodedata.normalize("NFC", re.sub(r"\s+", "", text))


#: Where Klein's pointing and the lexicon's part for the same word: a hataf for its full
#: vowel (`זֶרֲע` for זֶרַע), qamats qatan for qamats, and a holam Klein writes as a meteg
#: or leaves off (`חֽדֶשׁ` for חֹדֶשׁ). Only used where it finds exactly one entry.
_LOOSE = str.maketrans(
    {"\u05b2": "\u05b7", "\u05b1": "\u05b6", "\u05b3": "\u05b8", "\u05c7": "\u05b8"}
)


def loose_key(written: str) -> str:
    """A headword compared loosely: `headword_key` with hatafs as full vowels and no
    holam, meteg or dagesh."""
    text = unicodedata.normalize("NFD", headword_key(written)).translate(_LOOSE)
    return unicodedata.normalize("NFC", re.sub(r"[\u05b9\u05ba\u05bd\u05bc]", "", text))


def bare(written: str) -> str:
    """Letters only."""
    return re.sub(r"[^א-ת]", "", _POINTS.sub("", unicodedata.normalize("NFC", written or "")))


#: The vowel points, which a root as Klein files it has none of: its shin and sin dots
#: (`שׁמע`, `עשׂה`) do not make it a pointed word, and a dagesh, which a root never
#: has, does — so the shuruk of `שׁוּב` again is not the root שׁוב to return.
_VOWELS = re.compile(r"[\u05b0-\u05bc\u05c7]")


_NUMERALS = {"ᴵ": 1, "ᴵᴵ": 2, "ᴵᴵᴵ": 3, "ᴵⱽ": 4, "ⱽ": 5, "ⱽᴵ": 6, "ⱽᴵᴵ": 7}


def numeral(entry: Mapping[str, str]) -> int:
    """A homograph's number in Klein, 0 where it has none."""
    found = _NUMERAL.search(entry.get("hw", ""))
    return _NUMERALS.get(found.group(0), 9) if found else 0


def is_root(written: str) -> bool:
    """Whether Klein filed this headword as a bare root: letters with no vowels."""
    return not _VOWELS.search(_NUMERAL.sub("", written or ""))


def first_definition(content: Mapping[str, Any]) -> str:
    """The first definition in an entry, however deep its senses nest."""

    def walk(senses: Iterable[Any]) -> str:
        for sense in senses:
            if not isinstance(sense, Mapping):
                continue
            said = str(sense.get("definition") or "").strip()
            # A definition that is only a comma, a reference or a bracket once its markup
            # is gone is the tail of a construction, not a meaning: the next one is.
            if re.search(r"[A-Za-z]", re.sub(r"\([^)]*\)", "", _TAG.sub("", said))):
                return said
            deeper = walk(sense.get("senses") or [])
            if deeper:
                return deeper
        return ""

    return walk(content.get("senses") or [])


#: What a definition that only points elsewhere starts with.
_POINTER = re.compile(r"^(?:see|v\.|=|cp\.|cf\.|pl\. of|f\. of|form of)\b", re.IGNORECASE)
#: Klein's abbreviations for where a sense is from, which say nothing to a learner.
_REGISTER = re.compile(r"\b(?:PBH|MH|NH|BH|Aram\.|Syr\.|Arab\.|Akka\.|Ugar\.|Phoen\.)\s*", re.I)


def cut(definition: str) -> str:
    """A Klein definition as a card says it: the first sense in a word or two.

    Its markup and anything in brackets or parentheses go, a numbering goes, it stops
    before a second numbered sense, at the first semicolon and at a dash, and where what
    is left is longer than four words it stops at the first comma as well. A definition
    that only points to another entry, or names a person or place, says nothing.
    """
    text = html.unescape(_TAG.sub("", definition or ""))
    text = re.sub(r"\[[^\]]*\]", "", text)
    text = re.sub(r"\s*\([^)]*\)?", "", text).strip()
    text = _REGISTER.sub("", text)
    # A definition that opens with the word's other forms and their grammar — ", אַרְבָּעָה
    # m. adj. four." — keeps only what it says the word means.
    text = re.sub(r"[\u0590-\u05ff]+[\u0590-\u05ff\s־]*", " ", text)
    text = re.sub(r"(?:^|\s)(?:m|f|pl|adj|n|dual|sing|du|c)\.(?=\s|$)", " ", text)
    text = re.sub(r"^[\s,.;:]+", "", text)
    text = re.sub(r"^\s*(?:\d+[.)]?|[a-z][.)])\s+", "", text).strip()
    if not text or _POINTER.match(text) or _NAME.match(text):
        return ""
    text = re.split(r"\.?\s+\d+[.)]?\s", text)[0]
    text = re.split(r"\.\s+(?=[A-Z])", text)[0]
    text = re.split(r"\s+[—–]\s+", text.split(";")[0])[0]
    if len(text.split()) > 4:
        text = text.split(",")[0]
    return re.sub(r"\s+", " ", text).strip(" .,:;—-")


#: A definition that names a person or a place rather than saying what a word means.
_NAME = re.compile(r"^(?:PN\b|name of\b|n\. ?pr\.)", re.IGNORECASE)


def shin_dots(written: str) -> str:
    """The dot over each ש in a word, in order: `1` a shin, `2` a sin, `0` neither.
    `bare` takes them off with the vowels, and they are the difference between two words:
    שׁבע to swear and שׂבע to be sated."""
    text = unicodedata.normalize("NFD", written or "")
    out: list[str] = []
    for at, letter in enumerate(text):
        if letter != "ש":
            continue
        dot = "0"
        for mark in text[at + 1 :]:
            if not unicodedata.combining(mark):
                break
            if mark in "\u05c1\u05c2":
                dot = "1" if mark == "\u05c1" else "2"
        out.append(dot)
    return "".join(out)


def _same_dots(head: str, entry: str) -> bool:
    """Whether every ש the headword dots carries the same dot in the entry."""
    want, have = shin_dots(head), shin_dots(entry)
    return len(want) == len(have) and all(w in ("0", h) for w, h in zip(want, have, strict=True))


def pick(head: str, verb: bool, entries: Sequence[Mapping[str, str]]) -> Mapping[str, str] | None:
    """Which of Klein's entries spelled as `head` is the word the lexicon means by it."""
    # In Klein's own order, ᴵ before ᴵᴵ: Sefaria's answer is in no order of its own.
    spelled = sorted((entry for entry in entries if bare(entry["hw"]) == bare(head)), key=numeral)
    if not spelled:
        return None
    # A shin is not a sin: where the headword dots its ש, only Klein's entries dotted the
    # same are the word, unless Klein dots none of them so.
    if "1" in shin_dots(head) or "2" in shin_dots(head):
        dotted = [entry for entry in spelled if _same_dots(head, entry["hw"])]
        spelled = dotted or spelled
    # A verb is its root first: Klein files a noun pointed exactly as the verb's citation
    # form too (`רָאָה` a kite, beside the root ראה to see).
    if verb:
        roots = [entry for entry in spelled if is_root(entry["hw"])]
        if roots:
            return roots[0]
    key = headword_key(head)
    exact = [entry for entry in spelled if headword_key(entry["hw"]) == key]
    if exact:
        return exact[0]
    if not verb:
        loose = [entry for entry in spelled if loose_key(entry["hw"]) == loose_key(head)]
        if len(loose) == 1:
            return loose[0]
    return spelled[0] if len(spelled) == 1 else None


def entries_of(answer: Iterable[Mapping[str, Any]]) -> list[dict[str, str]]:
    """Klein's entries in one Sefaria answer, as (headword, first definition) and nothing
    more: the rest of an entry is never kept."""
    found: list[dict[str, str]] = []
    for entry in answer:
        if not isinstance(entry, Mapping) or entry.get("parent_lexicon") != LEXICON:
            continue
        content = entry.get("content")
        found.append(
            {
                "hw": str(entry.get("headword") or ""),
                "def": first_definition(content) if isinstance(content, Mapping) else "",
            }
        )
    return found


def verbs(books: Iterable[Iterable[list[object]]]) -> set[str]:
    """The Strong's numbers the tagging reads as verbs more often than not."""
    return _most(books, "V")


def names(books: Iterable[Iterable[list[object]]]) -> set[str]:
    """The Strong's numbers the tagging reads as names more often than not: Saul is not
    Klein's שָׁאוּל borrowed, and a name's card says the name."""
    return _most(books, "Np")


def _most(books: Iterable[Iterable[list[object]]], code: str) -> set[str]:
    seen: dict[str, list[int]] = {}
    for words in books:
        for word in words:
            lexemes = word[2] if isinstance(word[2], list) else []
            morphs = word[3] if len(word) > 3 and isinstance(word[3], list) else []
            for lexeme, morph in zip(lexemes, morphs, strict=False):
                number = str(lexeme).strip().split(" ")[0]
                if not number.isdigit():
                    continue
                tally = seen.setdefault(str(int(number)), [0, 0])
                tally[0 if str(morph).startswith(code) else 1] += 1
    return {number for number, (verb, other) in seen.items() if verb > other}


def table(
    headwords: Mapping[str, str],
    raw: Mapping[str, list[dict[str, str]]],
    verb_numbers: set[str],
    name_numbers: Collection[str] = (),
) -> dict[str, str]:
    """Each Strong's number's brief gloss from Klein, where its entry can be named. A name
    takes none."""
    out: dict[str, str] = {}
    for number, head in headwords.items():
        if not number.isdigit():
            continue
        key = str(int(number))
        if key in out or key in name_numbers:
            continue
        entry = pick(head, key in verb_numbers, raw.get(bare(head), []))
        said = cut(entry["def"]) if entry else ""
        if said:
            out[key] = said
    return out


_FIXES: dict[str, str] | None = None


def changes() -> dict[str, str]:
    """targum's hand fixes to Klein's brief glosses, by bare Strong's number."""
    global _FIXES
    if _FIXES is None:
        found: dict[str, str] = {}
        for line in CHANGES.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            fields = line.split("\t")
            number = fields[0].strip().lstrip("H")
            if number.isdigit() and len(fields) >= 3 and fields[2].strip():
                found[str(int(number))] = fields[2].strip()
        _FIXES = found
    return _FIXES


def fetch(
    home: Path,
    headwords: Mapping[str, str],
    verb_numbers: set[str],
    notify: Callable[[str], None] | None = None,
    get: Callable[[str], Any] | None = None,
    name_numbers: Collection[str] = (),
) -> int:
    """Ask Sefaria for every spelling the lexicon has, keep Klein's entries, and write the
    table. Resumable: what was asked before is in `RAW` and is not asked again. Returns
    how many numbers have a gloss."""
    say = notify or (lambda _message: None)
    if get is None:
        import httpx

        client = httpx.Client(timeout=60.0, follow_redirects=True)

        def get(url: str) -> Any:
            answer = client.get(url)
            answer.raise_for_status()
            return answer.json()

    raw_path = home / RAW
    raw: dict[str, list[dict[str, str]]] = {}
    if raw_path.is_file():
        try:
            raw = json.loads(raw_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = {}
    wanted = sorted({bare(head) for head in headwords.values() if bare(head)} - set(raw))
    if wanted:
        say(f"Asking Sefaria for Klein's entries for {len(wanted)} spellings…")
    lock = threading.Lock()
    done = 0
    failed: list[str] = []

    def one(spelling: str) -> None:
        nonlocal done
        answer: Any = None
        for attempt in range(TRIES):
            try:
                answer = get(SOURCE.format(word=quote(spelling)))
                break
            except Exception:  # noqa: BLE001 - a 504 or a dropped connection: ask again
                if attempt + 1 < TRIES:
                    pause(2.0 * (attempt + 1))
        else:
            with lock:
                failed.append(spelling)
            return
        found = entries_of(answer if isinstance(answer, list) else [])
        with lock:
            raw[spelling] = found
            done += 1
            if done % 250 == 0:
                write_atomic(raw_path, json.dumps(raw, ensure_ascii=False))
                say(f"  {done} of {len(wanted)}")

    try:
        with ThreadPoolExecutor(WORKERS) as pool:
            list(pool.map(one, wanted))
    finally:
        write_atomic(raw_path, json.dumps(raw, ensure_ascii=False))
    if failed:
        # The table is not written, so the next fetch asks again for exactly these.
        raise TargumError(
            f"Sefaria did not answer for {len(failed)} spellings; run the fetch again.",
            ", ".join(failed[:10]),
        )
    glosses = table(headwords, raw, verb_numbers, name_numbers)
    write_atomic(home / FILE, json.dumps(glosses, ensure_ascii=False, sort_keys=True))
    write_atomic(home / STAMP, PICKER)
    return len(glosses)
