"""The Gemara, pointed, from the William Davidson Edition (targum-internal#761).

An amud of the Bavli is asked for as `sefaria:arc:Shabbat 31a:5-9`, numbered by its page
and side rather than by a chapter, and paired segment for segment with Steinsaltz's
English. The edition is CC-BY-NC, so it is on the shelf only through `COMMONS`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from targum.align import parallel
from targum.errors import TargumError
from targum.ingest.fetch import sefaria
from targum.models import BlockKind
from targum.segment import segment_document

SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "ketubot-62b-63a.json"
KETUBOT: dict[str, dict[str, Any]] = json.loads(SAVED.read_text(encoding="utf-8"))
REF = "Ketubot 62b:15-63a:1"


def load(language: str) -> Any:
    found = KETUBOT[language]
    return sefaria.document_from_payload(
        {"edition": found["versions"][0], "body": found}, REF, language
    )


class _WholeBlocks:
    """A segmenter that keeps every block whole, so this needs no Stanza."""

    name = "whole/1"

    def split(self, texts: list[str], language: str) -> list[list[str]]:
        return [[text] for text in texts]


@pytest.mark.parametrize(
    ("ref", "tractate"),
    [
        ("Shabbat 31a:5-9", "Shabbat"),
        ("Bava Metzia 84a", "Bava Metzia"),
        ("Ketubot 62b:15-63a:1", "Ketubot"),
        ("Rosh Hashanah 2a:1", "Rosh Hashanah"),
        ("Genesis 1:1-5", None),
        ("Mishnah Berakhot 1", None),
        ("Rashi on Berakhot 2a", None),
        ("Shabbat", None),
    ],
)
def test_an_amud_of_the_bavli_names_its_tractate(ref: str, tractate: str | None) -> None:
    assert sefaria.tractate_of(ref) == tractate


def test_there_are_37_tractates_with_a_gemara() -> None:
    assert len(sefaria.TRACTATES) == 37


def test_the_amud_after_turns_the_page() -> None:
    assert sefaria.amud_after("31a") == "31b"
    assert sefaria.amud_after("31b") == "32a"


def test_an_amud_is_named_the_way_a_printed_gemara_names_it() -> None:
    assert sefaria.amud_hebrew("31a") == "ל״א."
    assert sefaria.amud_hebrew("62b") == "ס״ב:"


def test_both_sides_are_the_william_davidson_edition() -> None:
    assert sefaria.version_for("arc", REF) == sefaria.TALMUD.hebrew
    assert sefaria.version_for("en", REF) == sefaria.TALMUD.english
    assert sefaria.TALMUD.hebrew == "William Davidson Edition - Vocalized Aramaic"
    # Onkelos is untouched.
    assert sefaria.version_for("arc", "Genesis 1:1-5") == "Torat Emet"


def test_the_aramaic_is_headed_by_amud_in_hebrew_letters() -> None:
    document = load("arc")
    headings = [b.text for b in document.blocks if b.kind is BlockKind.heading]
    # A passage cut from the Gemara is headed once, at its start: the page turn in the
    # middle of Rabbi Akiva's story is not a new page of the reader (2026-12-02).
    assert headings == ["כתובות ס״ב:"]
    refs = [b.ref for b in document.blocks if b.kind is BlockKind.verse]
    # And the sentence the page turn cut (`עד כמה | קא מדברת`) is one segment again.
    assert refs == ["Ketubot 62b:15"]
    assert "עַד כַּמָּה קָא מִדַּבְּרַתְּ אַלְמְנוּת חַיִּים" in document.blocks[-1].text
    # Read its own way, so a copy built before the join is read again, not kept.
    assert document.ingester == f"{sefaria.SefariaFetcher.name}+pages+hebrew"
    assert document.source == f"sefaria:arc:{REF}"


def test_the_english_is_headed_by_amud_and_drops_its_markup() -> None:
    document = load("en")
    headings = [b.text for b in document.blocks if b.kind is BlockKind.heading]
    assert headings == ["Ketubot 62b"]
    verses = [b for b in document.blocks if b.kind is BlockKind.verse]
    assert [b.ref for b in verses] == ["Ketubot 62b:15"]
    assert all("<" not in b.text for b in verses)
    assert verses[0].text.startswith("The Gemara further relates: Rabbi Akiva")


def test_the_two_sides_pair_segment_for_segment() -> None:
    aramaic, english = load("arc"), load("en")
    assert parallel.parallel_key(aramaic) == parallel.parallel_key(english)
    alignment = parallel.pair(
        segment_document(aramaic, _WholeBlocks()),
        segment_document(english, _WholeBlocks()),
        "ketubot",
    )
    assert alignment.links and all(link.target for link in alignment.links)


def test_the_edition_is_served_under_the_commons(monkeypatch: pytest.MonkeyPatch) -> None:
    found = KETUBOT["arc"]
    assert found["versions"][0]["license"] in sefaria.COMMONS
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(found))
    document = sefaria.SefariaFetcher().load(f"arc:{REF}")
    assert [b.ref for b in document.blocks if b.ref] == ["Ketubot 62b:15"]


@pytest.mark.parametrize("licence", ["CC-BY-NC-SA", "CC-BY-SA", "unknown", ""])
def test_any_other_licence_on_the_gemara_is_refused(
    monkeypatch: pytest.MonkeyPatch, licence: str
) -> None:
    found = json.loads(json.dumps(KETUBOT["arc"]))
    found["versions"][0]["license"] = licence
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(found))
    with pytest.raises(TargumError, match="which targum may not serve"):
        sefaria.SefariaFetcher().load(f"arc:{REF}")


def test_a_hebrew_segment_across_the_page_from_an_aramaic_one_stays_apart() -> None:
    """Both sides read the join off the Hebrew table, never the text, so they join alike;
    a Mishnah line in Hebrew is not run into the Aramaic after it (Akhnai, 59a:12)."""
    from targum.ingest.fetch.sefaria import HEBREW_IN_TALMUD

    assert 12 in HEBREW_IN_TALMUD["Bava Metzia 59a"]
    assert 1 not in HEBREW_IN_TALMUD.get("Bava Metzia 59b", frozenset())
