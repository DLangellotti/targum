"""The daf prototype for targum-internal#775: one page, and nothing from anybody else's origin."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "src" / "targum" / "render" / "assets" / "vendor" / "daf-renderer"


def _load() -> Any:
    path = ROOT / "scripts" / "daf_prototype.py"
    spec = importlib.util.spec_from_file_location("daf_prototype", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_vendored_renderer_is_mit_and_fetches_nothing() -> None:
    assert (VENDOR / "LICENSE").read_text(encoding="utf-8").startswith("MIT License")
    code = (VENDOR / "daf-renderer.min.js").read_text(encoding="utf-8")
    assert not re.search(r"fetch\(|XMLHttpRequest|https?://", code)


def test_the_page_carries_everything_and_loads_nothing() -> None:
    prototype = _load()
    page = prototype.build(json.loads(prototype.FIXTURE.read_text(encoding="utf-8")))
    assert not re.search(r"<(script|img|iframe)[^>]+src=|<link[^>]+href=", page)
    assert "@import" not in page


def test_gemara_words_go_to_the_aramaic_list_and_the_rest_to_the_hebrew() -> None:
    prototype = _load()
    data = json.loads(prototype.FIXTURE.read_text(encoding="utf-8"))
    cards: list[dict] = []
    prototype.render_segment(0, data["gemara"]["text"][0], True, cards)
    assert cards and {card["list"] for card in cards} == {"he"}
    cards = []
    prototype.render_segment(5, data["gemara"]["text"][5], False, cards)
    lists = {prototype.bare(card["form"]).strip("״"): card["list"] for card in cards}
    assert lists["תנא"] == "arc" and lists["מאימתי"] == "he"  # quoted from the Mishnah
    tanna = next(card for card in cards if prototype.bare(card["form"]) == "תנא")
    assert tanna["move"]["kind"] == "source"


def test_a_comment_is_on_the_line_sefaria_files_it_under() -> None:
    prototype = _load()
    data = json.loads(prototype.FIXTURE.read_text(encoding="utf-8"))
    _, notes = prototype.commentary_html("rashi", data["rashi"]["text"], [])
    assert notes[0]["seg"] == 0 and notes[0]["head"].startswith("מאימתי")
