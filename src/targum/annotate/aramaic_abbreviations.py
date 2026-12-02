"""A written-short word of the Gemara, written out: Aramaic's sixth hard spot (design.md
§12, "Aramaic has a hard-spot list" and "Abbreviations written out", 2026-10-25).

About one running word in twenty of Berakhot is written short — א״ר, א״ל, ת״ר, ר׳ — and a
reader who cannot open one cannot read the line. A word is written short when the print
says so: gershayim between its letters (א״ר) or a geresh on its end (ר׳, אפי׳). Its full
forms come from the hand table (`closed.TALMUD_ABBREVIATIONS`, from Mielziner's key of
1894), with any of `closed.ABBREVIATION_PREFIXES` the line wrote onto it put back on the
front: דא״ר is דאמר רבי. Where the table holds several full forms they are all given,
commonest first, and none is chosen: the sentence decides (ר״י is four rabbis).

Nothing is guessed. A form the table does not hold is given nothing, a word with no mark
is never asked, and no full form is written that the table does not have.

Read at render time off the text the page carries, so a text already on the shelf writes
its abbreviations out without being annotated again. The written-short word is still one
word, kept and counted under its own letters like any other.

Scored by `scripts/eval_aramaic_abbreviations.py` against the William Davidson Edition's
own expansions of the Vilna text's abbreviations (`evals/arc-abbreviations-gold.jsonl`).
"""

from __future__ import annotations

from .closed import written_out

NAME = "arc-abbreviations/1"

#: The marks a print ends a shortened word with, which the tokenizer leaves off the word:
#: the geresh, and the apostrophes a plain keyboard writes it as.
_END_MARKS = "׳'’`"


def span(text: str, start: int, end: int) -> tuple[int, int]:
    """A word's span with the geresh after it taken in: the tokenizer trims edge marks, so
    ר׳ arrives as ר and only the text says it was written short."""
    if end < len(text) and text[end] in _END_MARKS:
        return start, end + 1
    return start, end


def expansions(form: str) -> list[tuple[str, str]]:
    """Every full form a written-short word can stand for, with what each means, the
    prefix it was written with put back on: `[("דאמר רבי", "Rabbi [so-and-so] said"),
    ("דאמר רב", "Rav said")]` for `דא״ר`. Empty where the word is not written short, or the
    table does not know it."""
    found = written_out(form)
    if found is None:
        return []
    prefix, entry = found
    return [(prefix + full, sense) for full, sense in entry.readings]
