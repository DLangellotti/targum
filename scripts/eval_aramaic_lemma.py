"""The Aramaic lemmatiser against Open Scriptures' lexemes (the stage standard's lemma floor
for Aramaic, design.md §12, "A badge is a promise, checked", 2026-10-12).

`annotate/aramaic.py` (`aramaic/2`) answers an Aramaic word from the hand table or leaves
it unanswered; it never guesses. Open Scriptures tags every word of the Aramaic of Daniel
and Ezra with a Strong's number by hand, so it is the gold, as it is for the hard spots.
Each word is read the way the build reads it (`annotate.aramaic.tokens`), one Open
Scriptures word at a time.

**Two numbers.** `lemma_precision`: of the words the table gave a headword, the share
whose headword is Open Scriptures' lexeme. `lemma_recall`: of every word that is not a
name, the share given the right headword, so an unanswered word counts against it. Names
are left out of recall's count because the table leaves them unanswered on purpose (in
Onkelos the verse's own names answer them, and Daniel and Ezra have no Hebrew verse
beside them); a name the table *does* answer counts against precision.

**How a headword is held against a Strong's number.** The table files a word under its
Onkelos headword, mostly the emphatic state (מַלְכָּא, אַרְעָא), and Strong's spells the
same lexeme in the absolute (מֶלֶךְ, אֲרַע). So both are reduced the same way, by
`reduced`: the letters alone, a final ה read as א, ו and י after the first letter dropped,
and one final א, ת and נ taken off in that order while three letters remain. That
reduction is loose, and two lexemes can share one (מִן "from" and מַן "who" are both מן).
So every pairing of a table headword with a Strong's number that the scoring meets was
read, and the ones the reduction gets wrong are written down: `DIFFERENT` for pairs it
called the same that are not (עִם "with" against עַם "people"), and `SAME` for pairs it
called different that are one lexeme spelled two ways (עַסְרָא and עֲשַׂר, "ten"). Read by
Claude on 2026-12-02 from the glosses on both sides, and owed to ling-arc's check: a pair
moved from one list to the other moves the number, and the lists are where to look.

**Nearly held out.** The hand table was written from Onkelos (targum-internal#64, the
2026-11-24 fill) and the prayers (#1380), not from Daniel or Ezra; Biblical Aramaic is
older and spells differently, so this is a fair test of the table and a hard one.

    .venv/bin/python scripts/eval_aramaic_lemma.py [--dry]

No key and no network; OSHB must be on disk (`targum models fetch scripture`).
"""

from __future__ import annotations

import argparse
import re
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
from targum.annotate.aramaic import NAME, key, tokens  # noqa: E402
from targum.ingest.fetch.sefaria import BIBLICAL_ARAMAIC  # noqa: E402
from targum.models import Segment  # noqa: E402

STAGE = "lemma"
CORPUS = "oshb-aramaic"
SYSTEM = NAME

#: Open Scriptures' letter for a prefix that is the whole word (`לֵהּ` is `l` + a suffix,
#: with no number between), as the letter the table files it under.
LETTERS = {"l": "ל", "b": "ב", "k": "כ", "m": "מ", "d": "ד", "c": "ו"}

#: Pairs `reduced` calls one lexeme that are two: (the table's headword, letters only;
#: the Strong's number). Read 2026-12-02; see the module docstring.
DIFFERENT: frozenset[tuple[str, str]] = frozenset(
    {
        ("מנ", "4479"),  # "from", against מַן "who"
        ("מנ", "4483"),  # "from", against מְנָא "to number" (Daniel 5:25)
        ("עמ", "5972"),  # "with", against עַם "people"
        ("אתונ", "861"),  # "you" (plural), against אַתּוּן "furnace"
        ("הוא", "1934"),  # "he", against הֲוָא "to be"
        ("איתי", "383"),  # "to bring", against אִיתַי "there is"
        ("אמר", "563"),  # "to say", against אִמַּר "lamb"
        ("שתא", "8133"),  # "year", against שְׁנָא "to change"
        ("על", "5931"),  # "on", against עִלָּה "pretext"
        ("דינ", "1780"),  # "this", against דִּין "judgment"
        ("מלא", "4406"),  # "to fill", against מִלָּה "word"
        ("דמא", "1821"),  # "blood", against דְּמָה "to be like"
        ("מלכא", "4431"),  # "king", against מְלַךְ "counsel"
        ("בת", "956"),  # "daughter", against בּוּת "to spend the night"
        ("שמא", "7761"),  # "name", against שׂוּם "to set"
        ("תקיפ", "8632"),  # "to be strong", against תְּקֹף "strength"
        ("קימ", "7011"),  # "covenant", against קַיָּם "enduring"
        ("עלמ", "5962"),  # "ever", against עַלְמִי "Elamites"
        ("עבד", "5649"),  # "to do", against עֲבַד "servant"
        ("תלתא", "8531"),  # "three", against תְּלַת "third in rank"
    }
)

#: Pairs `reduced` calls two lexemes that are one, spelled two ways. Read 2026-12-02.
SAME: frozenset[tuple[str, str]] = frozenset(
    {
        ("בר", "1123"),  # "son": Strong's files the plural בְּנִין under בֵּן
        ("את", "607"),  # "you": אַנְתָּה
        ("שתא", "8140"),  # "year": שְׁנָה
        ("חיותא", "2423"),  # "beast": חֵיוָא
        ("עסרא", "6236"),  # "ten": עֲשַׂר
        ("לקבל", "6903"),  # "before, because of": קְבֵל with its ל
        ("בסרא", "1321"),  # "flesh": בְּשַׂר
        ("תליתאה", "8523"),  # "third": תְּלִיתַי
        ("תמהא", "8540"),  # "wonder": תְּמַהּ
        ("מנא", "3984"),  # "vessel": מָאן
        ("חיינ", "2417"),  # "life": חַי
        ("רחמינ", "7359"),  # "mercy": רְחֵם
        ("רב", "7260"),  # "great": the reduplicated plural רַבְרְבִין
        ("הלא", "3809"),  # "is it not": the question's ה on לָא
        ("כמה", "4101"),  # "how": מָה with its כ
        ("למה", "4101"),  # "why": מָה with its ל
        ("למה", "3964"),  # "why": מָא with its ל
        ("הלכ", "1946"),  # "to go": Biblical Aramaic's imperfect from הוּךְ
    }
)


def reduced(text: str) -> str:
    """A spelling cut down to what a headword and a Strong's entry share (see above)."""
    letters = key(text)
    if letters.endswith("ה"):
        letters = letters[:-1] + "א"
    letters = letters[:1] + re.sub("[וי]", "", letters[1:])
    for end in "אתנ":
        if len(letters) > 2 and letters.endswith(end):
            letters = letters[:-1]
    return letters


def number(lexeme: str) -> str:
    """A Strong's number without Open Scriptures' sense letter or join mark."""
    stripped = lexeme.strip()
    return re.sub(r"[^0-9]", "", stripped) or stripped


def same(headword: str, lexeme: str) -> bool:
    """Whether the table's headword is Open Scriptures' lexeme."""
    said = key(headword)
    if lexeme.strip() in LETTERS:
        return said == LETTERS[lexeme.strip()]
    pair = (said, number(lexeme))
    if pair in SAME:
        return True
    if pair in DIFFERENT:
        return False
    return reduced(headword) == reduced(oshb.headword(lexeme.strip()))


def score(book: str) -> tuple[Counter[str], Counter[str]]:
    counts: Counter[str] = Counter()
    wrong: Counter[str] = Counter()
    for name, words in oshb.verses(CODES[book]):
        if not aramaic(book, name):
            continue
        for word in words:
            if not word.lexeme:
                continue
            named = word.code.startswith("Np")
            if not named:
                counts["words"] += 1
            segment = Segment(
                id="w", block_id="w", block_index=0, index=0, text=word.text, language="arc"
            )
            answered = [token for token in tokens(segment) if token.headword]
            if not answered:
                continue
            counts["answered"] += 1
            if not named and any(same(token.headword or "", word.lexeme) for token in answered):
                counts["right"] += 1
            else:
                gold = oshb.headword(word.lexeme.strip()) or word.lexeme
                wrong[f"{oshb.bare(word.text)}: {answered[0].headword}, gold {gold}"] += 1
    return counts, wrong


def rates(counts: Counter[str]) -> tuple[float, float]:
    right = counts["right"]
    return (
        round(right / max(1, counts["answered"]), 4),
        round(right / max(1, counts["words"]), 4),
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path, default=evals.DEFAULT)
    parser.add_argument("--dry", action="store_true")
    args = parser.parse_args(argv)

    if not oshb.available():
        raise SystemExit("OSHB is not on disk; run `targum models fetch scripture` first")
    counts: Counter[str] = Counter()
    wrong: Counter[str] = Counter()
    for book in BIBLICAL_ARAMAIC:
        each, missed = score(book)
        precision, recall = rates(each)
        print(f"({book}: precision {precision}, recall {recall})")
        counts += each
        wrong += missed
    precision, recall = rates(counts)
    for line, n in wrong.most_common(15):
        print(f"  {n:3} {line}")
    note = evals.pinned(
        f"books={len(BIBLICAL_ARAMAIC)} words={counts['words']} answered={counts['answered']} "
        f"right={counts['right']}",
        [oshb.root() / f"{CODES[book]}.json" for book in BIBLICAL_ARAMAIC],
    )
    today = date.today().isoformat()
    rows = [
        evals.Row(
            today, STAGE, SYSTEM, SYSTEM, "lemma_precision", precision,
            counts["answered"], CORPUS, note,
        ),
        evals.Row(
            today, STAGE, SYSTEM, SYSTEM, "lemma_recall", recall,
            counts["words"], CORPUS, note,
        ),
    ]  # fmt: skip
    for row in rows:
        print(f"{row.metric:16} {row.score:.4f}  n={row.n}  {row.system}", flush=True)
    if not args.dry:
        evals.append(rows, args.ledger)
        print(f"appended {len(rows)} rows to {args.ledger}")


if __name__ == "__main__":
    main()
