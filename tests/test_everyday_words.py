"""The everyday-words run (targum-internal#784): resumable, capped, and every answer kept
before it is parsed. Nothing here calls a model; the asker is a stand-in."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "everyday_words.py"


def _script() -> Any:
    spec = importlib.util.spec_from_file_location("everyday_words", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_an_answer_is_read_as_json_or_line_by_line() -> None:
    words_in = _script().words_in
    assert words_in('Here: ["מקרר", "כיור", "fridge", "מברשת שיניים"]') == ["מקרר", "כיור"]
    assert words_in("- מקרר\n- כיור\nnot a word") == ["מקרר", "כיור"]


def test_the_run_keeps_every_answer_resumes_and_stops_at_the_cap(tmp_path: Path) -> None:
    script = _script()
    calls: list[str] = []

    def ask(prompt: str) -> tuple[str, int, int]:
        calls.append(prompt)
        return json.dumps(["מקרר", "כיור"], ensure_ascii=False), 1000, 100_000

    # A call at 100k output tokens is $1 at the table's Sonnet price: three fit under $3.
    made = script.ask_all(tmp_path, ask, cap=2.5)
    assert made == 3
    rows = script.read_jsonl(tmp_path / "answers.jsonl")
    assert len(rows) == 3 and rows[0]["raw"].startswith("[")
    assert rows[1]["domain"] == rows[0]["domain"] and rows[1]["round"] == 2
    assert "מקרר" in calls[1], "the second round sees the first's words"

    again = script.ask_all(tmp_path, ask, cap=3.5)
    assert again == 1, "resumes at the next domain and round, and stops at the cap"
    assert len(script.read_jsonl(tmp_path / "answers.jsonl")) == 4
