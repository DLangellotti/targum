"""The participle rule against Open Scriptures' participle tags (design.md §12, "Aramaic
has a hard-spot list", 2026-10-25).

`annotate/aramaic_participle.participle` reads a participle, which Aramaic uses as its
present, off the pointing. Open Scriptures tags every Aramaic verb in Daniel and Ezra by
hand, and a participle's third letter says so (`Vqrmsa`: r is the active participle, s the
passive), so it is the gold, as it is for the state lens and the stems.

Every word of every Aramaic verse is scored. A word read as a participle that Open
Scriptures does not tag as one counts against precision. Proper names are left out, since
the builder never reads one.

**Only the participle.** The enclitic pronoun and קָא are read by the same module and are
not scored here: Biblical Aramaic writes the pronoun as its own word and has no קָא, and no
published tagging of the Talmud's Aramaic is on hand. ling-arc's hand gold is owed.

**Not held out.** The rules were written reading this text and Onkelos Genesis. The floor
guards against getting worse; it is not an estimate on unseen text.

    .venv/bin/python scripts/eval_aramaic_participle.py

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
from targum.annotate.aramaic_participle import NAME, participle  # noqa: E402
from targum.ingest.fetch.sefaria import BIBLICAL_ARAMAIC  # noqa: E402

STAGE = "lemma"
CORPUS = "oshb-aramaic"


def gold(word: oshb.Word) -> bool:
    """Whether Open Scriptures tagged a piece of this word as a participle."""
    return any(code and code[0] == "V" and len(code) > 2 and code[2] in "rs" for code in word.morph)


def score(book: str) -> tuple[Counter[str], Counter[str]]:
    counts: Counter[str] = Counter()
    wrong: Counter[str] = Counter()
    for name, words in oshb.verses(CODES[book]):
        if not aramaic(book, name):
            continue
        for word in words:
            if any(code.startswith("Np") for code in word.morph if code):
                continue
            truth = gold(word)
            said = participle(word.text)
            counts["gold"] += truth
            counts["said"] += said
            counts["right"] += truth and said
            if said != truth:
                kind = "extra" if said else "missed"
                wrong[f"{kind:6} {oshb.bare(word.text)} {word.text} {'/'.join(word.morph)}"] += 1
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
            today,
            STAGE,
            NAME,
            NAME,
            "participle_precision",
            precision,
            counts["said"],
            CORPUS,
            note,
        ),
        evals.Row(
            today, STAGE, NAME, NAME, "participle_recall", recall, counts["gold"], CORPUS, note
        ),
    ]
    for row in rows:
        print(f"{row.metric:22} {row.score:.4f}  n={row.n}  {row.system}", flush=True)
    if not args.dry:
        evals.append(rows, args.ledger)
        print(f"appended {len(rows)} rows to {args.ledger}")


if __name__ == "__main__":
    main()
