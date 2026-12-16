"""/how: the hard parts of Hebrew, each solved on a real text (targum-internal#401).

The page's rules are the issue's: every section has an example, the examples are what
the pipeline made (`scripts/how_examples.py` copies them into `how.json`), and the page
impresses without confessing — no model, no prompt, no shortfall. These hold the page to
the half of that a test can see.
"""

from __future__ import annotations

import re

import pytest
from markupsafe import escape

from targum.render.builder import about_page, how_examples, how_page

#: Section ids, one per hard part the issue names, in its order.
PARTS = ("vowels", "spelling", "prefixes", "roots", "speech", "media", "aramaic")

#: What the page must never name: the models and vendors behind a stage, and the words
#: a page uses when it is admitting a stage falls short. The credits name DICTA, whose
#: licence asks for it, and only as DICTA.
UNSAID = (
    "dictabert",
    "menaked",
    "nakdimon",
    "whisper",
    "openai",
    "anthropic",
    "claude",
    "sonnet",
    "opus",
    "stanza",
    "prompt",
    "least sure",
    "accuracy",
    "error rate",
    "unreliable",
    "less reliable",
)


@pytest.fixture(scope="module")
def page() -> str:
    return how_page(address="https://targum.page")


def test_every_hard_part_has_its_section_and_its_example(page: str) -> None:
    for part in PARTS:
        section = re.search(rf'<section class="part" id="{part}">(.*?)</section>', page, re.S)
        assert section, f"no section for {part}"
        assert 'class="example' in section.group(1), f"{part} shows no example"
        assert 'lang="he"' in section.group(1) or 'lang="arc"' in section.group(1), part


def test_the_page_names_no_model_and_confesses_nothing(page: str) -> None:
    visible = re.sub(r"<style>.*?</style>", " ", page, flags=re.S).lower()
    for word in UNSAID:
        assert word not in visible, f"/how says {word!r}"


def test_the_examples_are_the_ones_written_down() -> None:
    """The page draws `how.json` and nothing typed into the template: each example's
    Hebrew is on the page as the script copied it."""
    examples = how_examples()
    page = how_page()
    assert str(escape(examples["vowels"]["pointed"])) in page
    assert str(escape(examples["vowels"]["plain"])) in page
    for pair in examples["homographs"]:
        letters = {card["letters"] for card in pair}
        assert len(letters) == 1, "a pair is two readings of the same letters"
        assert len({card["kind"] + card["meaning"] for card in pair}) == 2
    for word in examples["prefixes"]:
        assert word["parts"], f"{word['surface']} lost nothing"
        assert word["word"] in page
    patterns = [row["pattern"] for row in examples["roots"]["rows"]]
    assert len(patterns) >= 3, "one root across its patterns"
    wheres = {use["where"] for row in examples["roots"]["rows"] for use in row["uses"]}
    assert "weekly" in wheres and any(w.startswith("Genesis") for w in wheres)
    for line in examples["speech"]["sentences"]:
        times = [w["at"] for w in line["words"]]
        assert times == sorted(times), "a word is timed after the one before it"
    assert not re.search(r"[.,?!]", examples["speech"]["heard"]), "heard has no marks"
    assert examples["media"]["reel"]["tall"]
    assert examples["media"]["reel"]["poster"].startswith("data:image/webp;base64,")
    assert any(word["meaning"] for word in examples["aramaic"]["words"])


def test_the_page_fetches_nothing_and_needs_no_script(page: str) -> None:
    """Like every public page. And no `style=""`: the policy drops inline attributes."""
    assert "<script src" not in page
    assert not re.search(r'<img[^>]+src="http', page)
    assert not re.search(r'<[^>]+\sstyle="', page), "inline style attributes will not apply"
    assert 'type="checkbox" id="how-points"' in page, "the vowel switch works with no script"


def test_it_names_its_address_in_each_language(page: str) -> None:
    assert '<link rel="canonical" href="https://targum.page/how">' in page
    assert 'hreflang="ru" href="https://targum.page/how?lang=ru"' in page
    russian = how_page("ru", address="https://targum.page")
    assert '<html lang="ru"' in russian
    assert "Как targum читает иврит" in russian


def test_the_licences_that_ask_for_a_name_get_one(page: str) -> None:
    credits = re.search(r'<section class="part credits".*?</section>', page, re.S)
    assert credits
    for name in ("DICTA", "Open Scriptures", "Metsudah Chumash", "Vegan Friendly"):
        assert name in credits.group(0), name


def test_it_is_reached_from_about_and_not_the_foot(page: str) -> None:
    # Off the foot since 2026-10-09 (David: "I don't need this in the footer"); About
    # still links to it, and the page itself stays.
    assert 'href="/how"' in about_page()
    foot = re.search(r"<footer.*?</footer>", page, re.S)
    assert foot and 'href="/how"' not in foot.group(0)


@pytest.mark.parametrize("language", ["en", "ru"])
def test_the_vowels_open_as_a_pointed_by_us_text_opens(language: str) -> None:
    """targum-internal#477. A text whose points are mostly ours opens bare, and the reader
    turns them on (`sourceMarked` in reader.js); only one whose source brought them opens
    pointed. The example is the weekly's, pointed by us, so it opens bare too, and the line
    above it no longer says the reader takes the points off."""
    page = how_page(language)
    section = re.search(r'<section class="part" id="vowels">(.*?)</section>', page, re.S)
    assert section
    switch = re.search(r'<input[^>]*id="how-points"[^>]*>', section.group(1))
    assert switch and "checked" not in switch.group(0), "the example opens pointed"
    said = re.search(r"<p>(.*?)</p>", section.group(1), re.S)
    assert said
    line = said.group(1)
    if language == "en":
        assert "turn them on" in line and "take the points off" not in line
    else:
        assert "включаете" in line and "убрать" not in line


def test_the_count_is_explained_with_the_ladder_the_level_climbs(page: str) -> None:
    """The Reading level card links here (2026-12-16; design.md §12, "How you got here has
    a Today"): the section shows the reader's own ladder, read off `level.ULPAN_KNOWN`,
    so the page and the card cannot disagree."""
    from targum.level import ULPAN_KNOWN

    section = re.search(r'<section class="part" id="counting">(.*?)</section>', page, re.S)
    assert section, "no section on how words are counted"
    rows = re.findall(
        r"<tr>\s*<th scope=\"row\">(.*?)</th>\s*<td>(.*?)</td>\s*<td>(.*?)</td>",
        section.group(1),
        re.S,
    )
    assert len(rows) == len(ULPAN_KNOWN)
    for (head, at, deeper), rung in zip(rows, ULPAN_KNOWN, strict=True):
        assert rung.letter in head and rung.cefr in head
        assert at == f"{rung.at:,}"
        assert deeper == (f"{rung.deeper:,}" if rung.deeper else "")
    assert "5,000" in section.group(1)


def test_the_count_groups_its_thousands_in_russian() -> None:
    russian = how_page(language="ru", address="https://targum.page")
    section = re.search(r'<section class="part" id="counting">(.*?)</section>', russian, re.S)
    assert section and "2 400" in section.group(1) and "2,400" not in section.group(1)
