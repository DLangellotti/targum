"""Onkelos relabelled as Torat Emet's, CC BY-NC, in the catalogue (targum-internal#759)."""

from __future__ import annotations

import importlib.util
import json
from datetime import date
from pathlib import Path
from typing import Any

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "relicense_onkelos.py"


def _script() -> Any:
    spec = importlib.util.spec_from_file_location("relicense_onkelos", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _catalogue() -> dict[str, Any]:
    onkelos_side = {"name": "Targum Onkelos", "source": "sefaria:arc:Genesis 1:1-5"}
    return {
        "entries": [
            {
                "id": "onkelos-genesis",
                "source": "sefaria:arc:Genesis",
                "licence": "Public Domain",
                "credit": "Onkelos Genesis, via Sefaria",
                "translations": [],
            },
            {
                "id": "onkelos-starter-1",
                "source": "sefaria:Genesis 1:1-5",
                "licence": "Public Domain",
                "translations": [
                    {"name": "Metsudah", "source": "sefaria:en:Genesis 1:1-5", "licence": "CC-BY"},
                    {**onkelos_side, "publisher": "Sefaria", "licence": "Public Domain"},
                ],
            },
            # Not Onkelos: a targum on the Prophets and an Aramaic prayer.
            {"id": "jonathan", "source": "sefaria:arc:Targum Jonathan on Joshua", "licence": "x"},
            {"id": "kaddish", "source": "sefaria:arc:Siddur Ashkenaz, Kaddish", "licence": "y"},
        ]
    }


def test_rows_and_columns_are_relabelled_and_nothing_else() -> None:
    script = _script()
    catalogue = _catalogue()
    assert script.relicense(catalogue) == (1, 1)
    book, starter, jonathan, kaddish = catalogue["entries"]
    assert book["licence"] == "CC-BY-NC"
    assert "Torat Emet" in book["credit"]
    assert book["licence_url"] == "https://creativecommons.org/licenses/by-nc/4.0/"
    english, onkelos = starter["translations"]
    assert onkelos["licence"] == "CC-BY-NC" and "Torat Emet" in onkelos["publisher"]
    assert english["licence"] == "CC-BY", "the English beside it is not Onkelos"
    assert starter["licence"] == "Public Domain", "the Hebrew row itself is the Tanakh"
    assert (jonathan["licence"], kaddish["licence"]) == ("x", "y")


def test_a_second_run_changes_nothing() -> None:
    script = _script()
    catalogue = _catalogue()
    script.relicense(catalogue)
    assert script.relicense(catalogue) == (0, 0)


def test_the_backup_never_overwrites_one_already_taken(tmp_path: Path) -> None:
    script = _script()
    catalogue = tmp_path / "catalogue.json"
    catalogue.write_text(json.dumps(_catalogue()), encoding="utf-8")
    today = date(2026, 12, 1)
    first = script.backup_path(catalogue, today)
    assert first.name == "catalogue.2026-12-01-before-relicense-onkelos.json"
    first.write_text("{}", encoding="utf-8")
    assert script.backup_path(catalogue, today).name.endswith("-onkelos-2.json")
