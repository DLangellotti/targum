"""The Gemara's argument terms and the move each makes, against the William Davidson
English (design.md §12, "Aramaic has a hard-spot list", 2026-10-25).

`annotate/aramaic_moves.moves` marks each argument term the hand table holds, and the card
names its move. The gold is what a published human translation says the words do. The
William Davidson Edition's English (Steinsaltz's, CC-BY-NC, on Sefaria) renders these terms
in a fixed house style, the literal rendering in bold and the explanation around it: תא
שמע is "Come and hear", מיתיבי "raised an objection", תיובתא "a conclusive refutation", מאי
טעמא "What is the reason?", לא קשיא "This is not difficult". So a term counts as made in a
segment as many times as both the Aramaic has it and the English of the same segment
renders it so (`RENDERED`), and no more. Nothing is written by hand or by a model: the
gold is built mechanically from the two published sides, and `--fetch` builds it again.

- **Precision** is the share of the terms the page marks that the English renders as that
  term. A term marked where the English says something else counts against it, and so
  does a term rendered in words no pattern here knows, so the number is a floor on the
  truth, not an estimate of it.
- **Recall** is the share of the terms the English renders that the page marks, counted
  over every term with a pattern, shown or not. The terms left unmarked as ambiguous
  (`aramaic_moves.AMBIGUOUS`) count against it wherever the English renders them.
- **Left out of the gold**, not guessed: the terms whose rendering does not say their move
  (אלא "rather" or "but", מאי "what", קשיא raised or left standing, הא, השתא, אמרי), and
  the frame terms (גופא, בשלמא), which are not shown. The move is the hand table's, by
  term (`closed.TALMUD_TERMS`, ling-arc with Mielziner); what this checks is that the
  words are the term, here.
- **Held out.** The patterns and the ambiguous list were written reading Berakhot 2a–30b.
  31a–64a was scored once they were fixed, and is reported on its own.

All of Berakhot, 2a–64a, both sides numbered alike, less the three amudim where Sefaria's
two sides do not number their segments alike (34b, 53b, 64a). Only the segments where the
Aramaic has a term of the table are kept (`evals/arc-moves-gold.jsonl`), the Aramaic with
its points taken off and, per term, how many times the English renders it.

    .venv/bin/python scripts/eval_aramaic_moves.py
    .venv/bin/python scripts/eval_aramaic_moves.py --fetch   # rebuild the gold, free

No key, and no network unless `--fetch`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from targum import evals  # noqa: E402
from targum.annotate import aramaic  # noqa: E402
from targum.annotate.aramaic_moves import NAME, moves, shown  # noqa: E402
from targum.annotate.closed import TALMUD_TERMS  # noqa: E402
from targum.models import Segment  # noqa: E402

STAGE = "moves"
CORPUS = "davidson-berakhot"
HELD_OUT = "davidson-berakhot-31-64"
GOLD = ROOT / "evals" / "arc-moves-gold.jsonl"

#: The amudim scored, and the first held out.
LAST, FIRST_HELD_OUT = 64, 31
#: Where Sefaria's two sides do not number their segments alike, so a segment cannot be
#: paired with its English.
UNPAIRED = frozenset({"34b", "53b", "64a"})

_A = "['’]"

#: How the William Davidson English renders each term, as patterns over the segment's
#: English with its markup taken off. Matched without regard to case; each match is one
#: rendering.
RENDERED: dict[str, str] = {
    # source
    "שנאמר": (
        r"\bas (it is|it was) (stated|said|written|alluded)\b|\bit is stated\b|\bas it says\b"
        r"|\bthe verse\b"
    ),
    "דכתיב": r"\b(is|was) written\b|\bas it is stated\b|\bit is stated\b|\bthe verse\b",
    "תנו רבנן": r"\bthe (Sages|Rabbis) taught\b",
    "תניא": r"\bit (was|is) taught\b|\btaught in a baraita\b",
    "תנן": r"\bwe (did not |didn['’]t )?learn",
    "איתמר": r"\b(was|were|is) (stated|said)\b",
    "תני": r"\btaught\b|\brecite",
    "תנא": r"\btanna\b|\btaught\b",
    "מתניתין": r"\bour mishna\b|\bthe mishna\b",
    "תא שמע": r"\bcome and hear\b|\bcome,? hear\b",
    # question
    "מאי טעמא": r"\bwhat is the reason\b|\bwhy\b",
    "מהו": r"\bwhat\b|\?",
    "היכי דמי": r"\bwhat are the circumstances\b|\bhow so\b|\bwhat is the case\b",
    "איבעיא להו": r"\bdilemma\b",
    "בעי": r"\b(raised|asked|raises|asks) a (dilemma|question)\b",
    "מנא הני מילי": r"\bfrom where\b",
    "מנלן": r"\bfrom where\b",
    "מאי בינייהו": r"\bdifference between them\b",
    "למאי נפקא מינה": r"\bpractical difference\b|\bdifference\b",
    "מאי שנא": r"\bdifferent\b|\bdifference\b|\bdistinguish",
    "הכא במאי עסקינן": r"\bdealing\b",
    "מאי קאמר": r"\bwhat is (he|it) saying\b",
    # objection
    "מיתיבי": r"\brais(e|es|ed) an objection\b|\bobject(s|ed)\b",
    "איתיביה": r"\brais(e|es|ed) an objection\b|\bobject(s|ed)\b",
    "והתניא": rf"\b(isn|wasn){_A}t it taught\b|\bbut it (is|was) taught\b|\btaught in a baraita\b",
    "והאמר": rf"\bdidn{_A}t\b|\bbut\b.{{0,60}}\bsaid\b",
    "והא": rf"\b(isn|didn|aren|doesn|wasn|weren|don|hasn|haven){_A}t\b",
    "ורמינהו": r"\bcontradict",
    "אמאי": r"\bwhy\b",
    "פשיטא": r"\bobvious",
    "לימא": r"\b(let us|shall we|shall I|let’s|let's) say\b|\bis it to say\b",
    "אי הכי": r"\bif so\b|\bif that is so\b",
    "ותיפוק ליה": r"\bderive",
    "מתקיף לה": r"\bobject(s|ed)\b",
    "איני": r"\bis (that|it|this) so\b|\bis that the case\b|\breally\b",
    "והתנן": r"\bwe learned\b",
    "ודילמא": r"\bperhaps\b|\bmaybe\b",
    "וליטעמיך": r"\byour reasoning\b",
    # answer
    "הכי קאמר": r"\bthis is what\b|\bas follows\b|\bhe means\b|\bmeant\b",
    "לא קשיא": r"\bnot difficult\b|\bno difficulty\b",
    "כאן": r"\bhere\b",
    "לעולם": r"\bactually\b|\bin fact\b|\breally\b",
    "איבעית אימא": r"\bif you wish\b|\bif you want\b",
    "חסורי מחסרא": r"\bincomplete\b|\blacking\b|\bmissing\b",
    "מהו דתימא": (
        r"\b(you might|you may|one might) have said\b|\blest you say\b"
        r"|\bit might enter your mind\b|\byou might say\b"
    ),
    "צריכא": r"\bnecessary\b",
    "לא צריכא": r"\bnecessary\b",
    "שאני": r"\bdifferent\b",
    "אין הכי נמי": r"\bindeed\b|\byes\b|\bso it is\b",
    "תנינא": r"\bwe (already )?learned\b",
    "תרגמה": r"\binterpreted\b|\bexplained\b",
    "קא משמע לן": r"\bteach(es)? us\b|\bit teaches\b|\bit is teaching\b",
    "אלא מחוורתא": r"\bclear\b",
    # verdict
    "תיובתא": r"\brefut",
    "שמע מינה": r"\blearn from\b|\bconclude\b|\bconclusion\b|\bderive from\b",
    "תיקו": r"\bunresolved\b",
    "הלכתא": r"\bhalakha\b",
    "והלכתא": r"\bhalakha\b",
    "קיימא לן": r"\bwe maintain\b|\bwe hold\b|\bestablished\b",
    "מסתברא": r"\bstands to reason\b|\breasonable\b|\blogical\b",
    "דיקא נמי": r"\bprecise\b|\blanguage\b|\bwording\b",
}  # fmt: skip


def _terms(text: str, every: bool) -> Counter[str]:
    """How many times each term starts in a segment's Aramaic, as the reader finds it."""
    segment = Segment(id="s", block_id="s", block_index=0, index=0, text=text, ref="")
    found = moves(text, [(t.start, t.end) for t in aramaic.tokens(segment)], every=every)
    out: Counter[str] = Counter()
    for k, (move, term) in enumerate(found):
        if move and not (k and found[k - 1][1] == term and " " in term):
            out[term] += 1
    return out


def fetch(path: Path) -> None:
    """Fetch Berakhot from Sefaria, both sides, and keep what the gold needs."""
    from targum.ingest.fetch import sefaria
    from targum.vocalize.base import strip_nikkud

    rows = []
    for page in range(2, LAST + 1):
        for side in "ab":
            amud = f"{page}{side}"
            if amud in UNPAIRED or (page == LAST and side == "b"):
                continue
            ref = f"Berakhot {amud}"
            arc = sefaria._payload(ref, "arc")["edition"]["text"]
            english = sefaria._payload(ref, "en")["edition"]["text"]
            assert len(arc) == len(english), ref
            for n, (said, rendered) in enumerate(zip(arc, english, strict=True), start=1):
                text, _ = strip_nikkud(said)
                held = _terms(text, every=True)
                if not held:
                    continue
                plain = re.sub(r"<[^>]+>", "", rendered)
                counts = {
                    term: min(times, len(re.findall(RENDERED[term], plain, re.IGNORECASE)))
                    for term, times in sorted(held.items())
                    if term in RENDERED
                }
                rows.append({"ref": f"{ref}:{n}", "arc": text, "rendered": counts})
            print(ref, flush=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )
    print(f"{len(rows)} segments saved to {path}")


def _page(ref: str) -> int:
    found = re.search(r" (\d+)[ab]:", ref)
    assert found, ref
    return int(found.group(1))


def score(rows: list[dict], wrong: Counter[str]) -> Counter[str]:
    counts: Counter[str] = Counter()
    for row in rows:
        said = _terms(row["arc"], every=False)
        rendered: dict[str, int] = row["rendered"]
        for term, times in said.items():
            right = min(times, rendered.get(term, 0))
            counts["said"] += times
            counts["right"] += right
            if right < times:
                wrong[f"marked, not rendered: {term}"] += times - right
        for term, times in rendered.items():
            counts["gold"] += times
            missed = times - min(times, said.get(term, 0))
            if missed:
                wrong[f"rendered, not marked: {term}"] += missed
    return counts


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--ledger", type=Path, default=evals.DEFAULT)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--fetch", action="store_true", help="rebuild the gold from Sefaria")
    parser.add_argument("--wrong", type=int, default=12, help="how many misses to print")
    args = parser.parse_args(argv)

    # Every term the page marks has a rendering to be checked against.
    assert all(term in RENDERED for term in TALMUD_TERMS if shown(term))
    if args.fetch:
        fetch(GOLD)
    rows = [json.loads(line) for line in GOLD.read_text(encoding="utf-8").splitlines()]
    wrong: Counter[str] = Counter()
    later = [row for row in rows if _page(row["ref"]) >= FIRST_HELD_OUT]
    every = score(rows, wrong)
    held = score(later, Counter())
    for line, n in wrong.most_common(args.wrong):
        print(f"  {n:3} {line}")
    today = date.today().isoformat()
    out = []
    for corpus, counts, scored in ((CORPUS, every, rows), (HELD_OUT, held, later)):
        precision = round(counts["right"] / max(1, counts["said"]), 4)
        recall = round(counts["right"] / max(1, counts["gold"]), 4)
        note = evals.pinned(f"segments={len(scored)} {dict(sorted(counts.items()))}", [GOLD])
        out += [
            evals.Row(
                today, STAGE, NAME, NAME, "move_precision", precision, counts["said"], corpus, note
            ),
            evals.Row(
                today, STAGE, NAME, NAME, "move_recall", recall, counts["gold"], corpus, note
            ),
        ]
    for row in out:
        print(f"{row.corpus:24} {row.metric:15} {row.score:.4f}  n={row.n}", flush=True)
    if not args.dry:
        evals.append(out, args.ledger)
        print(f"appended {len(out)} rows to {args.ledger}")


if __name__ == "__main__":
    main()
