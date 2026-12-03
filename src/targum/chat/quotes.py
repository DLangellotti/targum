"""The chat quotes a language it never writes (design.md §12, "Aramaic's Alpha is a
reader's, not a speaker's", 2026-12-02, and "Aramaic is never written by a model",
2026-10-25).

In a conversation held in a language of `stages.QUOTES_ONLY`, the model explains in the
reader's own language and quotes the text. The prompt says so (`prompts.quotes_only`), and
this is what holds it when the prompt does not: every run of Hebrew letters in a reply is
read against the texts the reply may quote, and a run they do not have is taken out before
the reader sees it.

**A run** is Hebrew letters and their points, with the spaces and maqafs between words:
anything else (a Latin letter, a comma, a quotation mark, a line break) ends it. It is
compared with its points and accents taken off and its spaces made single, word for word.

- **Two words or more** are kept only where they stand in that order, one after the other,
  in one of the texts. Words each found somewhere but not together are how a model writes
  Aramaic out of real parts, which is the pastiche the rule exists for.
- **One word** is kept only where one of the texts has it.

**Hebrew is held to the same check** (decided here, 2026-12-03). A Hebrew gloss would be
allowed by the letter of the rule, which is about Aramaic, but nothing here can tell a run
of Hebrew from a run of Aramaic reliably: they share the alphabet and much of the
vocabulary, and a model writing Aramaic writes it in Hebrew spellings. So any run in
Hebrew letters that the texts do not have is unsourced, whatever language it is. The
prompt tells the model to gloss in the reader's language, and a Hebrew word the text has
(the Hebrew verse beside Onkelos, say) is still quoted freely.

**The texts a reply may quote** (`for_turn`):
- what the reader sent and what the page said they were reading, which carries the
  sentence in front of them;
- what targum's own tools handed the model, during the turn as well as before it;
- the text the reader has open, found by the document the page named;
- the shelf's published text in the language: every built text on the shared shelf in it,
  and the Torah portions' own text with their Onkelos (`shelf`).

The model's own earlier replies are never a source: a reply cannot vouch for itself.

**Nothing here spends.** No model is asked whether a run is real: the check is a lookup,
the same answer every time, and a run taken out is logged with the conversation's id.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..serve import Library
    from .tools import Ctx

log = logging.getLogger(__name__)

#: What a run taken out is replaced with: the mark for words left out of a quotation,
#: which says the same in every language a reader reads.
TAKEN_OUT = "[…]"

#: The version the eval is recorded under (`scripts/eval_aramaic_quotes.py`).
NAME = "arc-quotes/1"

_MAQAF = "־"


def _hebrew(char: str) -> bool:
    """A letter, point, accent or mark of the Hebrew block, or a presentation form."""
    code = ord(char)
    return 0x0591 <= code <= 0x05F4 or 0xFB1D <= code <= 0xFB4F


def _letter(char: str) -> bool:
    code = ord(char)
    return 0x05D0 <= code <= 0x05EA or 0x05F0 <= code <= 0x05F2


def words(text: str) -> list[str]:
    """A text's words in Hebrew letters, bare: points and accents off, a maqaf read as the
    space it joins across, and anything that is not a letter dropped."""
    out: list[str] = []
    for chunk in unicodedata.normalize("NFD", text).replace(_MAQAF, " ").split():
        bare = "".join(char for char in chunk if _letter(char))
        if bare:
            out.append(bare)
    return out


@dataclass
class Sources:
    """The texts a reply may quote, held as their bare words.

    Each text is kept as one line of its words with a space at either end, so a run is
    found by looking for its words the same way, and never across two texts."""

    _lines: list[str] = field(default_factory=list)
    _words: set[str] = field(default_factory=set)
    _seen: set[str] = field(default_factory=set)

    @classmethod
    def of(cls, texts: Iterable[str]) -> Sources:
        made = cls()
        for text in texts:
            made.add(text)
        return made

    def add(self, text: str) -> None:
        bare = words(text)
        if not bare:
            return
        line = " " + " ".join(bare) + " "
        if line in self._seen:
            return
        self._seen.add(line)
        self._lines.append(line)
        self._words.update(bare)

    def add_result(self, text: str) -> None:
        """A tool's answer: every string in it where it is JSON, whose escapes would
        otherwise hide its Hebrew letters, and the text as it is where it is not."""
        try:
            loaded = json.loads(text)
        except ValueError:
            self.add(text)
            return
        for one in _strings_in(loaded):
            self.add(one)

    def extend(self, other: Sources) -> None:
        for line in other._lines:
            if line not in self._seen:
                self._seen.add(line)
                self._lines.append(line)
        self._words.update(other._words)

    def has(self, run: Sequence[str]) -> bool:
        """Whether these bare words stand in one of the texts: one word anywhere, two or
        more one after the other."""
        if not run:
            return True
        if len(run) == 1:
            return run[0] in self._words
        if any(word not in self._words for word in run):
            return False
        wanted = " " + " ".join(run) + " "
        return any(wanted in line for line in self._lines)

    def __len__(self) -> int:
        return len(self._lines)


def _strings_in(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for one in value.values():
            yield from _strings_in(one)
    elif isinstance(value, list):
        for one in value:
            yield from _strings_in(one)


class Guard:
    """A reply's text checked as it streams: what is not Hebrew passes at once, and a run
    of Hebrew letters is held until it ends, then kept or taken out.

    Fed a character at a time in effect, so the answer does not depend on where the
    stream's pieces happened to break: `guarded` on the whole text is the same check."""

    def __init__(self, sources: Sources) -> None:
        self.sources = sources
        self.run = ""
        self.taken: list[str] = []

    def push(self, text: str) -> str:
        out: list[str] = []
        for char in text:
            if _hebrew(char):
                self.run += char
            elif self.run and char in (" ", "\t", " "):
                self.run += char
            else:
                if self.run:
                    out.append(self._settle())
                out.append(char)
        return "".join(out)

    def close(self) -> str:
        return self._settle() if self.run else ""

    def _settle(self) -> str:
        held, self.run = self.run, ""
        body = held.rstrip(" \t ")
        tail = held[len(body) :]
        bare = words(body)
        if not bare or self.sources.has(bare):
            return held
        self.taken.append(body)
        return TAKEN_OUT + tail


def guarded(text: str, sources: Sources) -> tuple[str, list[str]]:
    """The text with every unsourced run taken out, and the runs taken."""
    guard = Guard(sources)
    said = guard.push(text) + guard.close()
    return said, guard.taken


def note(chat_id: str, taken: list[str]) -> None:
    """Write down what was taken out of a reply, so a run the check stops is seen."""
    if taken:
        log.warning(
            "quote check: took %d unsourced run(s) out of a reply in chat %s: %s",
            len(taken),
            chat_id,
            " | ".join(taken),
        )


# -- the texts a reply may quote ------------------------------------------------------

#: How long the shelf's index is trusted before its files are looked at again. A text
#: joining the shelf is quotable within this; nothing else waits on it.
SHELF_FRESH_S = 600.0

_shelf_lock = threading.Lock()
_shelf_kept: dict[tuple[str, str], tuple[float, tuple[tuple[str, int], ...], Sources]] = {}


def _read(path: Path) -> dict[str, Any]:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def folder_texts(folder: Path, language: str, *, whole: bool = False) -> list[str]:
    """A built folder's text in the language: its document's blocks where the document is
    in it (or `whole`, for a document the reader has open), and any rendering into it
    beside the document (Onkelos beside a Torah portion)."""
    texts: list[str] = []
    document = _read(folder / "document.json")
    code = str(document.get("language") or "").split("-")[0].lower()
    if document and (whole or code == language):
        for block in document.get("blocks") or []:
            if isinstance(block, dict) and block.get("text"):
                texts.append(str(block["text"]))
    renderings = folder / "translations"
    if renderings.is_dir():
        for path in sorted(renderings.glob("*.json")):
            rendering = _read(path)
            into = str(rendering.get("target_language") or "").split("-")[0].lower()
            if into != language:
                continue
            segments = rendering.get("segments") or {}
            if isinstance(segments, Mapping):
                texts.extend(str(one) for one in segments.values() if one)
    return texts


def _shelf_folders(shared: Path, corpus: Path) -> list[tuple[Path, bool]]:
    """The folders the shelf's text in a language may be in: each built text on the
    shared shelf, and each Torah portion's built text, whose Hebrew is the open text of
    anybody reading Onkelos beside it."""
    found: list[tuple[Path, bool]] = []
    if shared.is_dir():
        found.extend((folder, False) for folder in sorted(shared.iterdir()) if folder.is_dir())
    read = corpus / "read"
    if read.is_dir():
        for portion in sorted(read.iterdir()):
            built = portion / "print"
            if built.is_dir():
                found.append((built, True))
    return found


def _stamp(folders: list[tuple[Path, bool]]) -> tuple[tuple[str, int], ...]:
    stamps: list[tuple[str, int]] = []
    for folder, _ in folders:
        for path in (folder / "document.json", folder / "translations"):
            try:
                stamps.append((str(path), path.stat().st_mtime_ns))
            except OSError:
                continue
    return tuple(stamps)


def shelf(shared: Path, corpus: Path, language: str) -> Sources:
    """The shelf's published text in a language, kept between turns and read again when
    a file under it changes, or after `SHELF_FRESH_S`."""
    key = (f"{shared}|{corpus}", language)
    now = time.monotonic()
    with _shelf_lock:
        kept = _shelf_kept.get(key)
        if kept is not None and now - kept[0] < SHELF_FRESH_S:
            return kept[2]
    folders = _shelf_folders(shared, corpus)
    stamp = _stamp(folders)
    with _shelf_lock:
        kept = _shelf_kept.get(key)
        if kept is not None and kept[1] == stamp:
            _shelf_kept[key] = (now, stamp, kept[2])
            return kept[2]
    made = Sources()
    for folder, whole in folders:
        for text in folder_texts(folder, language, whole=whole):
            made.add(text)
    with _shelf_lock:
        _shelf_kept[key] = (now, stamp, made)
    return made


#: The document a reader's page names, as `session.framed` writes it into their line.
_NAMED = re.compile(r"\b([0-9a-f]{64})\b")


def _strings(content: Any) -> list[str]:
    """The words in a message's content that are not the model's: plain text, text
    blocks, and tool results, a JSON result read for the strings inside it."""
    if isinstance(content, str):
        return [content]
    out: list[str] = []
    if isinstance(content, list):
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and isinstance(block.get("text"), str):
                out.append(block["text"])
            elif block.get("type") == "tool_result":
                for text in _strings(block.get("content")):
                    try:
                        out.extend(_strings_in(json.loads(text)))
                    except ValueError:
                        out.append(text)
    return out


def from_history(history: Sequence[Mapping[str, Any]]) -> tuple[list[str], list[str]]:
    """What the reader and targum's tools put into the conversation, and the documents the
    reader's page named. The model's own replies are left out."""
    texts: list[str] = []
    named: list[str] = []
    for message in history:
        if message.get("role") != "user":
            continue
        for text in _strings(message.get("content")):
            texts.append(text)
            if text.startswith("The reader is reading"):
                named.extend(_NAMED.findall(text))
    return texts, named


def open_texts(
    library: Library, homes: list[Path], named: Iterable[str], language: str
) -> list[str]:
    """The text of each document the reader's page named, from their own shelf or the
    shared one."""
    texts: list[str] = []
    for hash_ in dict.fromkeys(named):
        found = library.document_folder(homes, hash_)
        if found is not None:
            texts.extend(folder_texts(found[0], language, whole=True))
    return texts


def for_turn(ctx: Ctx, history: Sequence[Mapping[str, Any]], language: str) -> Sources:
    """Every text a reply in this turn may quote (see the module's docstring)."""
    from ..parasha.calendar import root as corpus_root

    texts, named = from_history(history)
    made = Sources.of(texts)
    homes = [ctx.home, ctx.library.shared]
    made.extend(Sources.of(open_texts(ctx.library, homes, named, language)))
    made.extend(shelf(ctx.library.shared, corpus_root(), language))
    return made
