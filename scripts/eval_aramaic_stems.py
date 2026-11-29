"""The verb-stem rule against Open Scriptures' stem letter (design.md §12, "Aramaic has a
hard-spot list", 2026-10-25).

`annotate/aramaic_stems.stem` names a verb's stem off its pointing, for the verbs the hand
table knows and the reflexives and shafels whose front says so. Open Scriptures tags the
stem of every Aramaic verb in Daniel and Ezra by hand (`Vpp3ms`: p is pael), so it is the
gold, as it is for the state lens.

Every word of every Aramaic verse is scored. A stem given to a word Open Scriptures does
not tag as a verb counts against precision, and so does the wrong stem. Biblical Aramaic's
stems map onto the six Onkelos has: peal and its passive peil to peal, haphel and aphel to
afel, hithpeel and ithpeel to ithpeel, hithpaal and ithpaal to ithpaal, shaphel to shafel.
The rest (the hophal, the ishtaphal and the polel family, 22 verbs) are not scored either
way: Onkelos's grammar has no name on the card for them.

**Not held out.** The rules were written reading this text and Onkelos Genesis and Exodus.
The floor guards against getting worse; it is not an estimate on unseen text.

    .venv/bin/python scripts/eval_aramaic_stems.py

No key and no network; OSHB must be on disk (`targum models fetch scripture`).
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from eval_aramaic_state import CODES, aramaic  # noqa: E402

from targum import evals  # noqa: E402
from targum.annotate import oshb  # noqa: E402
from targum.annotate.aramaic_stems import NAME, stem  # noqa: E402
from targum.ingest.fetch.sefaria import BIBLICAL_ARAMAIC  # noqa: E402

STAGE = "lemma"
CORPUS = "oshb-aramaic"

#: Open Scriptures' Aramaic stem letters, as the stems Onkelos names.
GOLD = {
    "q": "Peal",
    "Q": "Peal",
    "p": "Pael",
    "h": "Afel",
    "a": "Afel",
    "u": "Ithpeel",
    "i": "Ithpeel",
    "M": "Ithpaal",
    "P": "Ithpaal",
    "e": "Shafel",
}


def gold(word: oshb.Word) -> str | None:
    """The stem Open Scriptures tagged on a verb of this word, "" for no verb, and None for
    a verb in a stem that is not scored."""
    for code in word.morph:
        if code and code[0] == "V" and len(code) > 1:
            return GOLD.get(code[1])
    return ""


def score(book: str) -> tuple[Counter[str], Counter[str]]:
    counts: Counter[str] = Counter()
    wrong: Counter[str] = Counter()
    for name, words in oshb.verses(CODES[book]):
        if not aramaic(book, name):
            continue
        for word in words:
            truth = gold(word)
            # A name is never given a stem on the page (the builder skips names), and the
            # ones a verb is part of (עֲבֵד נְגוֹ) are not scored.
            if truth is None or any(code.startswith("Np") for code in word.morph if code):
                continue
            said = stem(word.text)
            if truth:
                counts["gold"] += 1
            if not said:
                continue
            counts["said"] += 1
            if said == truth:
                counts["right"] += 1
            else:
                wrong[f"{said:8} {oshb.bare(word.text)} {'/'.join(word.morph)}"] += 1
    return counts, wrong


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path, default=evals.DEFAULT)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--wrong", type=int, default=12, help="how many misses to print")
    args = parser.parse_args(argv)

    if not oshb.available():
        raise SystemExit("OSHB is not on disk; run `targum models fetch scripture` first")
    counts: Counter[str] = Counter()
    wrong: Counter[str] = Counter()
    for book in BIBLICAL_ARAMAIC:
        each, missed = score(book)
        counts += each
        wrong += missed
    for line, n in wrong.most_common(args.wrong):
        print(f"  {n:3} {line}")
    precision = round(counts["right"] / max(1, counts["said"]), 4)
    recall = round(counts["right"] / max(1, counts["gold"]), 4)
    note = evals.pinned(
        f"books={len(BIBLICAL_ARAMAIC)} {dict(sorted(counts.items()))}",
        [oshb.root() / f"{CODES[book]}.json" for book in BIBLICAL_ARAMAIC],
    )
    today = date.today().isoformat()
    rows = [
        evals.Row(
            today, STAGE, NAME, NAME, "stem_precision", precision, counts["said"], CORPUS, note
        ),
        evals.Row(today, STAGE, NAME, NAME, "stem_recall", recall, counts["gold"], CORPUS, note),
    ]
    for row in rows:
        print(f"{row.metric:16} {row.score:.4f}  n={row.n}  {row.system}", flush=True)
    if not args.dry:
        evals.append(rows, args.ledger)
        print(f"appended {len(rows)} rows to {args.ledger}")


if __name__ == "__main__":
    main()
