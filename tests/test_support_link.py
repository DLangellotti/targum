"""A Support link in the foot and on /about, and never in a reader (targum-internal#759;
design.md §12, "Gifts keep targum free, and a gift unlocks nothing", 2026-12-01)."""

from __future__ import annotations

from pathlib import Path

import pytest

from targum.render import builder
from targum.render.builder import about_page, shelf_page

GIFT = "https://www.buymeacoffee.com/example"
TEMPLATES = Path(builder.__file__).resolve().parent / "templates"


def test_unset_draws_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TARGUM_DONATE_URL", raising=False)
    for page in (shelf_page(), about_page()):
        assert "Support targum" not in page
        assert "sf-support" not in page


def test_set_draws_it_in_the_foot_and_once_more_on_about(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TARGUM_DONATE_URL", GIFT)
    shelf = shelf_page()
    assert shelf.count(f'href="{GIFT}"') == 1
    assert 'class="sf-support"' in shelf
    about = about_page()
    assert about.count(f'href="{GIFT}"') == 2, "the foot and the page's own section"


def test_only_an_https_address_is_drawn(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TARGUM_DONATE_URL", "javascript:alert(1)")
    assert builder.donate_url() == ""
    assert "javascript:" not in shelf_page()


def test_a_reader_never_carries_it() -> None:
    """The foot is the only way the link is drawn, and a reader does not include it, so a
    reader fetches and links nothing new (CLAUDE.md, "A reader fetches nothing")."""
    reader = (TEMPLATES / "reader.html.j2").read_text(encoding="utf-8")
    assert "_site_foot" not in reader
    assert "donate_url" not in reader
    drawing = [p.name for p in TEMPLATES.glob("*.j2") if "donate_url" in p.read_text("utf-8")]
    assert sorted(drawing) == ["_site_foot.html.j2", "about.html.j2"]
