"""Measure the Gemara's Hebrew tagger (`talmud.hebrew`) against what a person marked.

Two yardsticks, both read off Sefaria and neither written here:

* **The hand table**, `sefaria.HEBREW_IN_TALMUD`, over the segments the story passages
  cover (`scripts/file_talmud_stories.py` and `file_talmud_baraita.py`): the only
  segments a person has called Hebrew or Aramaic one by one. Precision is how many the
  tagger calls Hebrew that the table does too; recall is how many of the table's it finds.
* **What Steinsaltz's English says**, on any amudim asked for: his English opens a quoted
  Mishnah with "MISHNA" or "The mishna", and a baraita with "The Sages taught" or "It is
  taught in a baraita". Read as a signal of where a Hebrew quotation starts, not as a
  label of a whole segment: a baraita he introduces can still close in the Gemara's
  Aramaic, and those the tagger is right to leave.

    PYTHONPATH=src python scripts/measure_talmud_hebrew.py
    PYTHONPATH=src python scripts/measure_talmud_hebrew.py "Berakhot 2a" "Shabbat 31a"
    PYTHONPATH=src python scripts/measure_talmud_hebrew.py --clauses

And a third, for the clauses inside a segment (`hebrew.tag_clauses`, 2026-12-14): 349
clauses drawn at random from sixteen amudim and labelled by hand, word ranges into the
edition's own segments, in `tests/fixtures/talmud-clause-labels.json` beside the saved
segments in `tests/fixtures/sefaria/talmud-clauses.json`. Two draws: "tuning", which the
word lists were fitted to, and "held", drawn after from seven amudim the tuning never saw,
which is the one to quote. Scored by word, since a word is what goes to a list: right,
wrong (the other language's list), or unsure (neither list).

The responses are kept in `--cache` (default a folder in /tmp), so a second run asks
Sefaria for nothing.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
_RANGE = re.compile(
    r"^(?P<tractate>.+?) (?P<amud>\d+[ab]):(?P<first>\d+)"
    r"(?:-(?:(?P<to>\d+[ab]):)?(?P<last>\d+))?$"
)
_TAGS = re.compile(r"<[^>]+>")
_BARAITA_EN = re.compile(
    r"^(?:§\s*)?(?:The Sages taught|It is taught in a baraita|It was taught in a baraita|"
    r"It is taught in another baraita|And it is taught in a baraita|As it is taught in a baraita)"
)
_MISHNA_EN = re.compile(r"^(?:§\s*)?MISHNA\b")
#: Anywhere in a segment's English: it quotes a baraita or the Mishnah somewhere in it.
_QUOTATION_EN = re.compile(r"baraita|The Sages taught|[Tt]he mishna|Come and hear|We learned")


def arc_plain(segment: str) -> str:
    return re.sub(r"[\u0591-\u05c7]", "", _TAGS.sub("", segment))


def _load(name: str) -> Any:
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def labelled() -> dict[str, set[int]]:
    """Every segment a story passage covers, by amud: the hand table's universe."""
    from targum.ingest.fetch.sefaria import amud_after

    out: dict[str, set[int]] = {}
    for name in ("file_talmud_stories", "file_talmud_baraita"):
        for passage in _load(name).PASSAGES:
            match = _RANGE.match(passage.ref)
            assert match is not None, passage.ref
            tractate, amud = match["tractate"], match["amud"]
            first = int(match["first"])
            last = int(match["last"] or first)
            if match["to"] and match["to"] != amud:
                out.setdefault(f"{tractate} {amud}", set()).update(range(first, 200))
                amud = amud_after(amud)
                first = 1
            out.setdefault(f"{tractate} {amud}", set()).update(range(first, last + 1))
    return out


def segments(ref: str, language: str, cache: Path) -> list[str]:
    from targum.ingest.fetch import sefaria

    path = cache / f"{language}-{ref.replace(' ', '_')}.json"
    if path.is_file():
        payload = json.loads(path.read_text(encoding="utf-8"))
    else:
        payload = sefaria._payload(ref, language)
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    def flat(text: Any) -> list[str]:
        if isinstance(text, str):
            return [text]
        return [one for item in text or [] for one in flat(item)]

    return flat(payload["edition"]["text"])


FIXTURES = ROOT / "tests" / "fixtures"


def clause_words(text: str) -> list[re.Match[str]]:
    """A segment's words as the labels count them: the edition's text without markup."""
    from targum.talmud import hebrew

    return [
        found
        for found in hebrew._WORD.finditer(text)
        if hebrew.unpointed(found.group(0)).strip("׳״\"'")
    ]


def score_clauses(draw: str) -> dict[str, int]:
    """Words right, wrong and unsure in one draw of the labelled clauses; and, for the
    yardstick, how many the segment rule alone files in the wrong language."""
    from targum.talmud import hebrew

    saved: dict[str, list[str]] = json.loads(
        (FIXTURES / "sefaria" / "talmud-clauses.json").read_text(encoding="utf-8")
    )
    labels = json.loads((FIXTURES / "talmud-clause-labels.json").read_text(encoding="utf-8"))
    read: dict[str, tuple[list[str], list[list[Any]], list[Any]]] = {}
    for amud, raw in saved.items():
        texts = [_TAGS.sub("", one) for one in raw]
        tagged = hebrew.tag(raw)
        read[amud] = (texts, hebrew.tag_clauses(texts, tagged), tagged)
    out = {"right": 0, "wrong": 0, "unsure": 0, "segment_wrong": 0}
    for amud, number, first, count, label in labels[draw]:
        if label not in ("he", "arc"):
            continue
        texts, clauses, tagged = read[amud]
        words = clause_words(texts[number - 1])[first : first + count]
        whole = "he" if tagged[number - 1].hebrew else "arc"
        for word in words:
            said = next(
                (
                    one.language
                    for one in clauses[number - 1]
                    if one.start <= word.start() < one.end
                ),
                "",
            )
            out["right" if said == label else "unsure" if not said else "wrong"] += 1
            out["segment_wrong"] += whole != label
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("amudim", nargs="*", help="amudim to read Steinsaltz's English on")
    parser.add_argument("--cache", type=Path, default=Path("/tmp/talmud-hebrew-cache"))
    parser.add_argument(
        "--rules", default="", help="comma-separated, e.g. baraita,continued,clear; default RULES"
    )
    parser.add_argument("--clauses", action="store_true", help="score the clauses, and stop")
    args = parser.parse_args()
    if args.clauses:
        for draw in ("tuning", "held"):
            found = score_clauses(draw)
            words = found["right"] + found["wrong"] + found["unsure"]
            print(
                f"{draw}: {words} words; right {found['right'] / words:.1%}, "
                f"wrong {found['wrong'] / words:.1%}, unsure {found['unsure'] / words:.1%}; "
                f"by segment alone, wrong {found['segment_wrong'] / words:.1%}"
            )
        return
    args.cache.mkdir(parents=True, exist_ok=True)

    from targum.ingest.fetch.sefaria import HEBREW_IN_TALMUD
    from targum.talmud import hebrew

    rules = tuple(args.rules.split(",")) if args.rules else hebrew.RULES
    print(f"Rules: {', '.join(rules)}")
    universe = labelled()
    tp = fp = fn = tn = 0
    misses: list[str] = []
    for amud, covered in sorted(universe.items()):
        arc = segments(amud, "arc", args.cache)
        tagged = hebrew.tag(arc, rules=rules)
        gold = HEBREW_IN_TALMUD.get(amud, frozenset())
        for number in sorted(covered):
            if number > len(arc):
                continue
            said = tagged[number - 1].hebrew
            truth = number in gold
            tp += said and truth
            fp += said and not truth
            fn += truth and not said
            tn += not said and not truth
            if said != truth:
                ours, theirs = ("he" if said else "arc"), ("he" if truth else "arc")
                misses.append(f"  {amud}:{number} tagger={ours} table={theirs}")
    print(f"Against the hand table, {tp + fp + fn + tn} segments the story passages cover:")
    print(f"  Hebrew by both {tp}, the tagger only {fp}, the table only {fn}, neither {tn}")
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    print(f"  precision {precision:.1%}, recall {recall:.1%}")
    print("\n".join(misses))

    if not args.amudim:
        return
    print("\nAgainst Steinsaltz's English:")
    signalled = agreed = tagged_baraita = tagged_backed = 0
    for amud in args.amudim:
        arc = segments(amud, "arc", args.cache)
        english = [_TAGS.sub("", one).strip() for one in segments(amud, "en", args.cache)]
        tagged = hebrew.tag(arc, rules=rules)
        for number, (one, said) in enumerate(zip(tagged, english, strict=False), start=1):
            baraita = bool(_BARAITA_EN.match(said))
            if baraita:
                signalled += 1
                agreed += one.why == "baraita"
                if one.why != "baraita":
                    left = arc_plain(arc[number - 1])[:90]
                    print(f"  {amud}:{number} the English opens a baraita; left Aramaic: {left}")
            if one.why == "baraita":
                tagged_baraita += 1
                quoted = bool(_QUOTATION_EN.search(said))
                tagged_backed += quoted
                if not quoted:
                    print(f"  {amud}:{number} tagged baraita; the English opens: {said[:70]}")
            if _MISHNA_EN.match(said) and one.why != "mishnah":
                print(f"  {amud}:{number} the English says MISHNA; tagged {one.why or 'arc'}")
    print(f"  baraitot the English introduces: {signalled}, tagged Hebrew: {agreed}")
    print(f"  tagged baraita: {tagged_baraita}, whose English names a quotation: {tagged_backed}")


if __name__ == "__main__":
    main()
