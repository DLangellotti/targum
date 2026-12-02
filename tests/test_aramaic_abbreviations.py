"""A word the Gemara writes short, written out (`annotate.aramaic_abbreviations`), and its
gold (`scripts/eval_aramaic_abbreviations.py`, `evals/arc-abbreviations-gold.jsonl`)."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType

import pytest

from targum import evals, stages
from targum.annotate.aramaic_abbreviations import NAME, expansions, span
from targum.models import Token
from targum.render.builder import _short_line

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "eval_aramaic_abbreviations.py"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("eval_aramaic_abbreviations", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_short_form_is_written_out_with_every_reading_and_its_prefix() -> None:
    assert expansions("ת״ר") == [("תנו רבנן", "the rabbis taught [a baraita]")]
    # Two readings, both given, the commonest first; the prefix put back on each.
    assert [full for full, _ in expansions("דא״ר")] == ["דאמר רבי", "דאמר רב"]
    # The keyboard's quote marks are the print's.
    assert [full for full, _ in expansions('וא"ר')] == ["ואמר רבי", "ואמר רב"]
    assert [full for full, _ in expansions("ר׳")] == ["רבי", "רב"]


@pytest.mark.parametrize("word", ["אמר", "ר", "רַבִּי״", "״עַד", "קק״ק", ""])
def test_a_word_with_no_mark_or_not_in_the_table_is_given_nothing(word: str) -> None:
    assert expansions(word) == []


def test_the_geresh_the_tokenizer_trims_is_taken_back_in() -> None:
    text = "אָמַר ר׳ יוֹחָנָן"
    assert span(text, 6, 7) == (6, 8)
    assert span(text, 0, 5) == (0, 5)
    assert span("ר", 0, 1) == (0, 1)


def test_the_build_writes_the_short_form_out_on_an_aramaic_page_only() -> None:
    text = "וְא״ר ר׳ יוֹחָנָן"
    said = Token(start=0, end=5, surface="וא״ר", lemma="ואר", band=0)
    rabbi = Token(start=6, end=7, surface="ר", lemma="ר", band=0)
    name = Token(start=9, end=17, surface="יוחנן", lemma="יוחנן", band=0)
    shorts: dict[str, list[list[str]]] = {}
    assert _short_line(True, said, text, shorts) == "Short=וא״ר"
    assert _short_line(True, rabbi, text, shorts) == "Short=ר׳"
    assert _short_line(True, name, text, shorts) == ""
    assert shorts["וא״ר"][0] == ["ואמר רבי", "Rabbi [so-and-so] said"]
    assert [full for full, _ in shorts["ר׳"]] == ["רבי", "רב"]
    elsewhere: dict[str, list[list[str]]] = {}
    assert _short_line(False, said, text, elsewhere) == "" and not elsewhere


def test_the_gold_reads_a_short_form_off_its_full_form_or_leaves_it_out() -> None:
    script = _script()
    assert script.read_off("א״ר", ["אמר", "רבי"])
    assert script.read_off("הקב״ה", ["הקדוש", "ברוך", "הוא"])
    assert script.read_off("קמ״ל", ["קמשמע", "לן"])
    assert script.read_off("אפי׳", ["אפילו"])
    assert not script.read_off("ג׳", ["שלשה"]), "a letter as a number"
    assert not script.read_off("עכו״ם", ["אומות", "העולם"]), "a censor's substitution"
    assert not script.read_off("א״ר", ["רבי", "יוחנן"]), "another word"


def test_the_gold_is_what_the_ledger_was_scored_on() -> None:
    script = _script()
    lines = script.GOLD.read_text(encoding="utf-8").splitlines()
    gold = [json.loads(line) for line in lines]
    assert len(gold) > 4000
    assert {item["held_out"] for item in gold} == {True, False}
    assert all(re.fullmatch(r"[א-ת]+(?:״[א-ת]+|׳)", item["short"]) for item in gold)
    rows = [
        row
        for row in evals.read(ROOT / "evals" / "ledger.jsonl")
        if row.system == NAME and row.corpus == script.CORPUS
    ]
    assert rows and rows[-1].note.endswith(f"gold={evals.fingerprint([script.GOLD])}")
    # Scored again here, with no network: the floors hold on the committed gold.
    counts, _ = script.score(gold)
    floors = {
        row["metric"]: row["at_least"]
        for row in json.loads((ROOT / "evals" / "floors.json").read_text(encoding="utf-8"))
        if row["system"] == NAME
    }
    assert counts["right"] / counts["said"] >= floors["abbreviation_precision"]
    assert counts["right"] / counts["gold"] >= floors["abbreviation_recall"]
    assert counts["first"] / counts["said"] >= floors["abbreviation_first_precision"]


def test_the_abbreviations_are_a_covered_aramaic_hard_spot() -> None:
    assert stages.facts("arc").covered["abbreviations and roshei teivot"]
