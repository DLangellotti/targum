"""Household words among "Words you may already know" (targum-internal#784): the list
`scripts/everyday_words.py` packs, set one slot in ten among the commonest words, and the
rest after them."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import test_serve
from test_serve import call

from targum import everyday
from targum.chat import hebrew

served = test_serve.served
postbox = test_serve.postbox


def test_one_slot_in_ten_is_a_household_word_and_the_rest_come_after() -> None:
    common = [f"c{n}" for n in range(1, 21)]
    mixed = everyday.mixed(common, ["c3", "fridge", "sink", "towel", "fridge"])
    assert mixed[9] == "fridge" and mixed[19] == "sink"
    assert mixed[-1] == "towel", "what the common words did not make room for comes after"
    assert mixed.count("fridge") == 1 and "c3" in mixed and mixed.count("c3") == 1
    assert everyday.mixed(common, []) == common


def test_the_list_is_read_from_its_file_and_absent_without_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    held = tmp_path / "everyday.json"
    monkeypatch.setenv("TARGUM_EVERYDAY", str(held))
    assert everyday.words() == ()
    held.write_text(json.dumps({"version": 1, "words": ["מקרר", " כיור ", ""]}), "utf-8")
    assert everyday.words() == ("מקרר", "כיור")
    held.write_text("not json", "utf-8")
    assert everyday.words() == ()


def test_the_claim_panel_offers_household_words_among_the_commonest(
    served: tuple[int, str, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    port, token, _ = served
    common = [f"מילה{n}" for n in range(1, 30)]
    monkeypatch.setattr(hebrew, "common_words", lambda n=0, language="he", claim=False: common[:n])
    held = tmp_path / "everyday.json"
    held.write_text(json.dumps({"words": ["מקרר", "מילה2", "כיור"]}), "utf-8")
    monkeypatch.setenv("TARGUM_EVERYDAY", str(held))

    status, body, _ = call(port, "GET", f"/words/common?language=he&offset=0&limit=10&k={token}")
    assert status == 200
    forms = [row["form"] for row in body["words"]]
    assert forms[9] == "מקרר" and "כיור" not in forms
    status, body, _ = call(port, "GET", f"/words/common?language=he&offset=10&limit=10&k={token}")
    forms = [row["form"] for row in body["words"]]
    assert forms[9] == "כיור", "the second page's tenth slot is the next household word"

    monkeypatch.delenv("TARGUM_EVERYDAY")
    monkeypatch.setattr(everyday, "path", lambda: None)
    status, body, _ = call(port, "GET", f"/words/common?language=he&offset=0&limit=10&k={token}")
    assert [row["form"] for row in body["words"]] == common[:10]
