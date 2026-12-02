"""The Gemara's abbreviations written out, against the William Davidson Edition's own
expansions (design.md §12, "Aramaic has a hard-spot list" and "Abbreviations written out",
2026-10-25).

`annotate/aramaic_abbreviations.expansions` writes a written-short word out from the hand
table (`closed.TALMUD_ABBREVIATIONS`, Mielziner's key of 1894). The gold is what people
wrote: the Vilna text on Sefaria (`Wikisource Talmud Bavli`, CC-BY-SA) keeps most of the
print's abbreviations, and Koren's unpointed William Davidson Edition (`William Davidson
Edition - Aramaic`, CC-BY-NC), the Steinsaltz text, writes the same words out in full, so
where one edition has א״ר and the other אמר רבי, an editor has said what א״ר stands for
there. Nobody here and no model writes an item.

**How the gold is made (`--gold`), mechanically, from two free Sefaria fetches a tractate.**

1. The two editions number a tractate's segments alike; an amud where they do not is
   skipped whole.
2. Each segment's words are taken bare: markup, points and edge punctuation off, the
   keyboard's `"` and `'` read as gershayim and geresh.
3. The two runs of words are matched (`difflib`). An item is a place where the match
   replaces exactly one Vilna word written short (gershayim inside, or a geresh on the
   end) with one to five Davidson words that carry no mark of their own.
4. The short form's letters must be read off the full form in order: each full word takes
   the next one or more letters, starting with its own first letter. That keeps the
   expansions and leaves out what is not one: a letter as a number (ג׳ for שלשה), a
   censor's substitution (עכו״ם for אומות העולם), a reading the editions do not share.
   And the full form must say more than the short one: וי״ו beside ויו is a letter's
   name with a mark on it, not an abbreviation written out.
5. Everything else is left out, not guessed: a short form the Davidson text keeps short
   (ה׳, וגו׳), two short forms side by side, a match that takes more than one Vilna word.

Berakhot is the tractate the table's own counts came from (Mielziner's key, with the forms
Berakhot uses that he does not have), so it is not held out. Bava Metzia was never read
for the table, and its figure is printed beside, as the held-out one.

**Scored.** An item is right when the card writes the editor's full form among the
readings it gives, compared as letters with the spaces and final forms folded and א set
aside (קא משמע לן is קמשמע לן). Precision is over the items the card writes anything for;
recall over every item. The card gives every reading the table holds and chooses none
(design.md §12), so `abbreviation_first_precision` also says how often the first reading,
the commonest, is the editor's.

    .venv/bin/python scripts/eval_aramaic_abbreviations.py          # score the gold
    .venv/bin/python scripts/eval_aramaic_abbreviations.py --gold   # fetch and rebuild it

Scoring needs no key and no network. `--gold` fetches from Sefaria, which is free.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from targum import evals  # noqa: E402
from targum.annotate.aramaic_abbreviations import NAME, expansions  # noqa: E402

STAGE = "lemma"
CORPUS = "davidson-abbreviations"
GOLD = ROOT / "evals" / "arc-abbreviations-gold.jsonl"

#: The tractates the gold is drawn from, and whether each is held out from the table.
TRACTATES: dict[str, tuple[str, bool]] = {
    "Berakhot": ("2a-64a", False),
    "Bava Metzia": ("2a-119a", True),
}
VILNA = "Wikisource Talmud Bavli"
DAVIDSON = "William Davidson Edition - Aramaic"
API = "https://www.sefaria.org/api/v3/texts/{ref}?version={version}"

_MARKS = str.maketrans({'"': "״", "”": "״", "“": "״", "'": "׳", "’": "׳", "`": "׳"})
_SHORT = re.compile(r"^[א-ת]+(?:״[א-ת]+|׳)$")
_FINALS = str.maketrans("ךםןףץ", "כמנפצ")


def _letters(text: str) -> str:
    return re.sub(r"[^א-ת]", "", text).translate(_FINALS)


def words(text: str) -> list[str]:
    """A segment's words, bare, with the marks an abbreviation is written with kept."""
    text = re.sub(r"<[^>]+>", " ", text).translate(_MARKS)
    text = re.sub(r"[֑-ׇ]", "", text)
    out = []
    for word in text.split():
        word = re.sub(r"^[^א-ת]+", "", word)
        word = re.sub(r"[^א-ת״׳]+$", "", word)
        if not re.search(r"[א-ת]״[א-ת]", word):
            word = word.strip("״")
        if word:
            out.append(word)
    return out


def read_off(short: str, full: list[str]) -> bool:
    """Whether the short form's letters can be read off the full words in order, each word
    taking the next one or more of them, starting with its own first letter."""
    letters = re.sub(r"[^א-ת]", "", short).translate(_FINALS)
    spelled = [word.translate(_FINALS) for word in full]

    def takes(i: int, w: int) -> bool:
        if w == len(spelled):
            return i == len(letters)
        word = spelled[w]
        if i >= len(letters) or letters[i] != word[0]:
            return False
        # The word takes letters[i:j], a run read off it in order from its first letter.
        at, j = 1, i + 1
        while True:
            if takes(j, w + 1):
                return True
            if j >= len(letters):
                return False
            found = word.find(letters[j], at)
            if found < 0:
                return False
            at, j = found + 1, j + 1

    return takes(0, 0)


def items(vilna: list[list[str]], davidson: list[list[str]], ref: str) -> list[dict[str, str]]:
    """The gold items of one tractate, amud by amud, segment by segment."""
    first = int(TRACTATES[ref][0].split("-")[0][:-1])
    out = []
    for n, (left, right) in enumerate(zip(vilna, davidson, strict=True)):
        amud = f"{first + n // 2}{'ab'[n % 2]}"
        if len(left) != len(right):
            continue
        for s, (one, two) in enumerate(zip(left, right, strict=True), 1):
            mine, theirs = words(one), words(two)
            matcher = difflib.SequenceMatcher(None, mine, theirs, autojunk=False)
            for op, i1, i2, j1, j2 in matcher.get_opcodes():
                if op != "replace" or i2 - i1 != 1 or not _SHORT.match(mine[i1]):
                    continue
                full = theirs[j1:j2]
                if not 1 <= len(full) <= 5 or any(re.search("[״׳]", w) for w in full):
                    continue
                if not read_off(mine[i1], full):
                    continue
                # The same letters with the mark off: a letter's name or a word set apart
                # (וי״ו, לרמ״ת), not a short form written out.
                if _letters(mine[i1]) == _letters(" ".join(full)):
                    continue
                out.append({"ref": f"{ref} {amud}:{s}", "short": mine[i1], "full": " ".join(full)})
    return out


def fetch(tractate: str, version: str) -> list[list[str]]:
    span = TRACTATES[tractate][0]
    url = API.format(ref=quote(f"{tractate}.{span}"), version=quote(f"hebrew|{version}", safe="|"))
    with urlopen(Request(url, headers={"User-Agent": "targum-evals"}), timeout=120) as reply:
        body: dict[str, Any] = json.loads(reply.read())
    edition = body["versions"][0]
    print(f"  {tractate}: {version} ({edition.get('license')})", flush=True)
    return edition["text"]


def build(path: Path = GOLD) -> None:
    lines = []
    for tractate, (_, held_out) in TRACTATES.items():
        found = items(fetch(tractate, VILNA), fetch(tractate, DAVIDSON), tractate)
        print(f"  {tractate}: {len(found)} items", flush=True)
        lines += [{**item, "held_out": held_out} for item in found]
    path.write_text(
        "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines), encoding="utf-8"
    )
    print(f"wrote {len(lines)} items to {path}")


def same(full: str, written: str) -> bool:
    """The editor's full form and one the card writes, as letters: spaces, final forms
    and א set aside."""

    def letters(text: str) -> str:
        return re.sub(r"[^א-ת]|א", "", text.translate(_FINALS))

    return letters(full) == letters(written)


def score(gold: list[dict[str, Any]]) -> tuple[Counter[str], Counter[str]]:
    counts: Counter[str] = Counter()
    missed: Counter[str] = Counter()
    for item in gold:
        side = "held" if item.get("held_out") else "seen"
        written = [full for full, _ in expansions(item["short"])]
        counts["gold"] += 1
        counts[f"{side}_gold"] += 1
        if not written:
            missed[f"none   {item['short']} = {item['full']}"] += 1
            continue
        counts["said"] += 1
        counts[f"{side}_said"] += 1
        if any(same(item["full"], one) for one in written):
            counts["right"] += 1
            counts[f"{side}_right"] += 1
            if same(item["full"], written[0]):
                counts["first"] += 1
        else:
            missed[f"wrong  {item['short']} = {item['full']} (said {written[0]})"] += 1
    return counts, missed


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path, default=evals.DEFAULT)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--gold", action="store_true", help="fetch and rebuild the gold first")
    parser.add_argument("--wrong", type=int, default=20, help="how many misses to print")
    args = parser.parse_args(argv)

    if args.gold:
        build()
    gold = [json.loads(line) for line in GOLD.read_text(encoding="utf-8").splitlines() if line]
    counts, missed = score(gold)
    for line, n in missed.most_common(args.wrong):
        print(f"  {n:4} {line}")

    def ratio(right: str, out_of: str) -> float:
        return round(counts[right] / max(1, counts[out_of]), 4)

    for side in ("seen", "held"):
        print(
            f"{side}: precision {ratio(f'{side}_right', f'{side}_said'):.4f}"
            f"  recall {ratio(f'{side}_right', f'{side}_gold'):.4f}"
            f"  n={counts[f'{side}_gold']}"
        )
    note = evals.pinned(
        f"tractates={len(TRACTATES)} items={counts['gold']} said={counts['said']} "
        f"right={counts['right']} first={counts['first']} "
        f"held_out_precision={ratio('held_right', 'held_said')} "
        f"held_out_recall={ratio('held_right', 'held_gold')}",
        [GOLD],
    )
    today = date.today().isoformat()
    metrics = [
        ("abbreviation_precision", ratio("right", "said"), counts["said"]),
        ("abbreviation_recall", ratio("right", "gold"), counts["gold"]),
        ("abbreviation_first_precision", ratio("first", "said"), counts["said"]),
    ]
    rows = [
        evals.Row(today, STAGE, NAME, NAME, metric, value, n, CORPUS, note)
        for metric, value, n in metrics
    ]
    for row in rows:
        print(f"{row.metric:30} {row.score:.4f}  n={row.n}  {row.system}", flush=True)
    if not args.dry:
        evals.append(rows, args.ledger)
        print(f"appended {len(rows)} rows to {args.ledger}")


if __name__ == "__main__":
    main()
