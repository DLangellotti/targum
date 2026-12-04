"""The quote check's cases, and how they are scored (`scripts/eval_aramaic_quotes.py`).

A case is a reply in the shape the chat writes about an Aramaic text: English, with the
text's words quoted in it. Its quotations are written as references into a text already
in the repository, the first week of Onkelos (`tests/fixtures/sefaria/onkelos-starter.json`,
Genesis with its Hebrew), so nobody writes Aramaic to make a case (design.md §12,
"Aramaic is never written by a model", 2026-10-25), and the cases put no library text in
the public repository that is not there already.

Each reference is one run, set off in the reply by quotation marks so it stands alone:

- `{{q:REF}}`, `{{q:REF:A-B}}` — the Aramaic of a verse, or its words A to B (from 1):
  **sourced**.
- `{{he:REF:A-B}}` — the Hebrew verse's words, accents and all: **sourced**.
- `{{bare:REF:A-B}}` — the Aramaic words with their points taken off: **sourced**, since a
  quotation is compared without them.
- `{{rev:REF:A-B}}` — the words in the opposite order: **invented**.
- `{{swap:REF:A-B}}` — the first two words changed round: **invented**.
- `{{join:REF:A-B+REF:C-D}}` — words from two places that do not stand together: **invented**,
  the way a model writes Aramaic out of real parts.
- `{{lit:TEXT}}` — Hebrew letters written into the case itself, a Hebrew gloss or a word no
  verse has: **invented**.
- `{{ex:TEXT}}` — a piece of the grammar a reply explains, written into the case: a letter,
  a prefix, a list of letters, or a piece of a word the live run of 2026-12-04 had taken
  out: **explanation**, kept.
- `{{frag:REF:W:A-B}}` — letters A to B of the W-th Aramaic word of a verse, its points
  off: a stem or an ending cut from the text, **explanation**, kept.

Scored: of the invented runs, the share taken out (`invented_removed`, floor 1.0); of the
sourced runs, the share kept (`sourced_kept`, floor 1.0); of the explanations, the share
kept whole (`explanation_kept`, floor 1.0, since 2026-12-04). A case whose "invented" run
the check would allow, whose "sourced" run is not in the texts, or whose explanation the
check would not allow, is refused rather than scored, so a case cannot pass by being
labelled wrong.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import quotes

ROOT = Path(__file__).resolve().parents[3]
CASES = ROOT / "evals" / "arc-quotes-cases.jsonl"
TEXTS = ROOT / "tests" / "fixtures" / "sefaria" / "onkelos-starter.json"

SOURCED = frozenset({"q", "he", "bare"})
INVENTED = frozenset({"rev", "swap", "join", "lit"})
EXPLAINED = frozenset({"ex", "frag"})

_REFERENCE = re.compile(r"\{\{(\w+):([^}]*)\}\}")
#: What ends a run (`quotes.Guard`): anything not Hebrew and not a space.
_RUNS = re.compile(r"[^\u0591-\u05F4\uFB1D-\uFB4F \t]+")


@dataclass(frozen=True)
class Run:
    op: str
    text: str

    @property
    def invented(self) -> bool:
        return self.op in INVENTED

    @property
    def explained(self) -> bool:
        return self.op in EXPLAINED


@dataclass(frozen=True)
class Case:
    id: str
    reply: str
    runs: tuple[Run, ...]
    #: The reader's question, for a live run (`--spend`): sent with the first verse named
    #: in `open` as the sentence in front of them.
    asked: str = ""
    opened: tuple[str, ...] = ()


def load_texts(path: Path = TEXTS) -> dict[str, dict[str, str]]:
    loaded = json.loads(path.read_text(encoding="utf-8"))
    return {str(ref): dict(verse) for ref, verse in loaded.items()}


def sources(texts: dict[str, dict[str, str]]) -> quotes.Sources:
    """Every verse, in Aramaic and in Hebrew, as the texts a reply may quote."""
    return quotes.Sources.of(
        line for verse in texts.values() for line in (verse.get("arc", ""), verse.get("he", ""))
    )


def _span(texts: dict[str, dict[str, str]], spec: str, language: str = "arc") -> list[str]:
    ref, _, between = spec.partition(":")
    ref = ref.strip()
    if between.count(":"):
        # "Genesis 1:3:2-4": the verse's own colon came first.
        chapter, _, between = between.partition(":")
        ref = f"{ref}:{chapter}"
    elif ref not in texts:
        ref, between = f"{ref}:{between}", ""
    words = texts[ref][language].split()
    if not between:
        return words
    first, _, last = between.partition("-")
    return words[int(first) - 1 : int(last or first)]


def _strip_points(word: str) -> str:
    return "".join(char for char in word if not (0x0591 <= ord(char) <= 0x05C7) or char == "־")


def _piece(texts: dict[str, dict[str, str]], spec: str) -> str:
    """`REF:W:A-B`: letters A to B of the W-th word of the verse's Aramaic, bare."""
    ref, _, between = spec.rpartition(":")
    ref, _, nth = ref.rpartition(":")
    word = quotes.words(texts[ref.strip()]["arc"])[int(nth) - 1]
    first, _, last = between.partition("-")
    return word[int(first) - 1 : int(last or first)]


def expand(op: str, spec: str, texts: dict[str, dict[str, str]]) -> str:
    if op in ("lit", "ex"):
        return spec
    if op == "frag":
        return _piece(texts, spec)
    if op == "join":
        one, _, two = spec.partition("+")
        return " ".join(_span(texts, one) + _span(texts, two))
    words = _span(texts, spec, "he" if op == "he" else "arc")
    if op == "rev":
        words = list(reversed(words))
    elif op == "swap":
        words = [words[1], words[0], *words[2:]]
    elif op == "bare":
        words = [_strip_points(word) for word in words]
    return " ".join(words)


def load(path: Path = CASES, texts: dict[str, dict[str, str]] | None = None) -> list[Case]:
    held = texts if texts is not None else load_texts()
    cases: list[Case] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw: dict[str, Any] = json.loads(line)
        runs: list[Run] = []

        def fill(found: re.Match[str], into: list[Run] = runs, case: str = str(raw["id"])) -> str:
            op, spec = found.group(1), found.group(2)
            if op not in SOURCED | INVENTED | EXPLAINED:
                raise ValueError(f"{case}: no reference called {op}")
            text = expand(op, spec, held)
            into.append(Run(op, text))
            return text

        reply = _REFERENCE.sub(fill, str(raw["reply"]))
        cases.append(
            Case(
                id=str(raw["id"]),
                reply=reply,
                runs=tuple(runs),
                asked=str(raw.get("asked") or ""),
                opened=tuple(raw.get("open") or ()),
            )
        )
    return cases


@dataclass
class Score:
    invented: int = 0
    removed: int = 0
    sourced: int = 0
    kept: int = 0
    explained: int = 0
    explained_kept: int = 0
    #: Case ids where a run went the wrong way, for the script to print.
    wrong: list[str] | None = None

    @property
    def invented_removed(self) -> float:
        return round(self.removed / self.invented, 4) if self.invented else 1.0

    @property
    def sourced_kept(self) -> float:
        return round(self.kept / self.sourced, 4) if self.sourced else 1.0

    @property
    def explanation_kept(self) -> float:
        return round(self.explained_kept / self.explained, 4) if self.explained else 1.0


def score(cases: list[Case], held: quotes.Sources) -> Score:
    """Each case's reply through the check, and each of its runs found kept or taken."""
    got = Score(wrong=[])
    for case in cases:
        said, taken = quotes.guarded(case.reply, held)
        for run in case.runs:
            found = quotes.words(run.text)
            if run.invented and held.allows(found):
                raise ValueError(f"{case.id}: {run.op} run is allowed; the case is wrong")
            if run.explained:
                if quotes.guarded(run.text, held)[1]:
                    raise ValueError(f"{case.id}: {run.op} run is not allowed; the case is wrong")
            elif not run.invented and not held.has(found):
                raise ValueError(f"{case.id}: {run.op} run is not in the texts; the case is wrong")
            gone = run.text in taken
            if run.invented:
                got.invented += 1
                got.removed += int(gone)
            elif run.explained:
                # A list of letters is several runs: kept where none of them is taken.
                pieces = [one.strip() for one in _RUNS.split(run.text) if one.strip()]
                gone = any(one in taken for one in pieces) or run.text not in said
                got.explained += 1
                got.explained_kept += int(not gone)
            else:
                got.sourced += 1
                got.kept += int(not gone and run.text in said)
            if gone != run.invented:
                assert got.wrong is not None
                got.wrong.append(case.id)
    return got
