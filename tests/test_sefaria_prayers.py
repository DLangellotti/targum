"""The Aramaic said in prayer, one node of a siddur or the Haggadah (targum-internal#757).

A prayer comes back from Sefaria as a single run of segments, not chapters of verses,
with its instructions printed small inside it. What a reader gets is the prayer itself,
paired line for line with its English, the way a verse is.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from targum.align import parallel
from targum.errors import TargumError
from targum.ingest.fetch import sefaria
from targum.models import BlockKind
from targum.segment import segment_document

KADDISH = "Siddur Ashkenaz, Weekday, Shacharit, Concluding Prayers, Mourner's Kaddish"
LACHMA = "Pesach Haggadah, Magid, Ha Lachma Anya"


def body(ref: str, he_ref: str, text: Any, licence: str, start: int = 1) -> dict[str, Any]:
    return {
        "ref": ref,
        "heRef": he_ref,
        "textDepth": 1,
        "sections": [str(start)],
        "versions": [{"text": text, "license": licence, "versionTitle": "x"}],
    }


def load(found: dict[str, Any], ref: str, language: str) -> Any:
    payload = {"edition": found["versions"][0], "body": found}
    return sefaria.document_from_payload(payload, ref, language)


KADDISH_HE = [
    "<b>יִתְגַּדַּל</b> וְיִתְקַדַּשׁ שְׁמֵהּ רַבָּא (<b>אָמֵן</b>)",
    "בְּעָלְמָא דִּי־בְרָא כִרְעוּתֵהּ וְאִמְרוּ <b>אָמֵן</b>:",
    "<b>יְהֵא שְׁמֵהּ רַבָּא מְבָרַךְ לְעָלַם וּלְעָלְמֵי עָלְמַיָּא</b>",
    "יִתְבָּרַךְ וְיִשְׁתַּבַּח שְׁמֵהּ דְקוּדְשָׁא <b>בְּרִיךְ הוּא</b>",
    'לְעֵלָּא מִן־כָּל־ (<small>בעשי"ת</small> לְעֵלָּא לְעֵלָּא מִכָּל) בִּרְכָתָא',
    "יְהֵא שְׁלָמָא רַבָּא מִן־שְׁמַיָּא וְאִמְרוּ <b>אָמֵן</b>:",
    'עוֹשֶׂה שָׁלוֹם (<small>בעשי"ת</small> הַשָּׁלוֹם) בִּמְרוֹמָיו וְאִמְרוּ <b>אָמֵן</b>:',
]
KADDISH_EN = [
    'Exalted and sanctified<sup class="footnote-marker">1</sup><i class="footnote">A note.'
    "</i> be His great Name",
    "in the world which He created according to His will",
    "May His great Name be blessed forever and for all eternity.",
    "Blessed and praised be the Name of the Holy One, blessed is He;",
    "above (<i>Ten Days of Penitence:</i> far above) all the blessings",
    "May there be abundant peace from heaven, —and say Amein.",
    "He Who makes peace (<i>Ten Days of Penitence:</i> the peace) in His high heavens",
]


def kaddish(language: str) -> Any:
    text = KADDISH_EN if language == "en" else KADDISH_HE
    found = body(
        f"{KADDISH} 1-7",
        "סידור אשכנז, ימי חול, תפילת שחרית, סיום תפילה, קדיש יתום א׳-ז׳",
        text,
        "CC-BY",
    )
    return load(found, f"{KADDISH} 1-7", language)


def test_one_segment_is_one_line_not_a_line_per_letter() -> None:
    """Sefaria hands a single segment over bare, as a string, not a list of one."""
    line = "הָא לַחְמָא עַנְיָא דִּי אֲכָלוּ אַבְהָתָנָא בְּאַרְעָא דְמִצְרָיִם."
    found = body(f"{LACHMA} 3", "הגדה של פסח, מגיד, הא לחמא עניא ג׳", line, "Public Domain", 3)
    document = load(found, f"{LACHMA} 3", "arc")
    verses = [block for block in document.blocks if block.kind is BlockKind.verse]
    assert [block.text for block in verses] == [line]
    assert verses[0].ref == f"{LACHMA} 3"


def test_a_prayer_is_headed_by_its_own_name() -> None:
    """Not `הא לחמא עניא ג׳` and not the whole address: the name a reader knows it by."""
    found = body(f"{LACHMA} 3", "הגדה של פסח, מגיד, הא לחמא עניא ג׳", "הָא לַחְמָא", "PD", 3)
    document = load(found, f"{LACHMA} 3", "arc")
    assert document.blocks[0].kind is BlockKind.heading
    assert document.blocks[0].text == "הא לחמא עניא"
    assert kaddish("en").blocks[0].text == "Mourner's Kaddish"
    assert kaddish("arc").blocks[0].text == "קדיש יתום"


def test_what_is_said_on_other_days_is_taken_out_of_both_sides() -> None:
    aramaic = [block.text for block in kaddish("arc").blocks]
    english = [block.text for block in kaddish("en").blocks]
    assert not any("בעשי" in line or "(" in line and "לְעֵלָּא מִכָּל" in line for line in aramaic)
    assert not any("Penitence" in line for line in english)
    assert any(line.startswith("לְעֵלָּא מִן־כָּל־") for line in aramaic)


def test_the_footnotes_stay_out_of_the_english() -> None:
    assert kaddish("en").blocks[1].text == "Exalted and sanctified be His great Name"


def test_the_kaddish_s_hebrew_line_says_it_is_hebrew() -> None:
    """עוֹשֶׂה שָׁלוֹם is Hebrew, and the Aramaic table would read it wrong or not at all."""
    verses = [block for block in kaddish("arc").blocks if block.kind is BlockKind.verse]
    assert [block.language for block in verses] == [None] * 6 + ["he"]
    english = [block for block in kaddish("en").blocks if block.kind is BlockKind.verse]
    assert all(block.language is None for block in english)


class _WholeBlocks:
    """A segmenter that keeps every block whole, so this needs no Stanza."""

    name = "whole/1"

    def split(self, texts: list[str], language: str) -> list[list[str]]:
        return [[text] for text in texts]


def test_the_two_sides_pair_line_for_line() -> None:
    aramaic, english = kaddish("arc"), kaddish("en")
    assert parallel.parallel_key(aramaic) == parallel.parallel_key(english)
    alignment = parallel.pair(
        segment_document(aramaic, _WholeBlocks()),
        segment_document(english, _WholeBlocks()),
        "kaddish",
    )
    assert all(link.target for link in alignment.links)


@pytest.mark.parametrize(
    ("work", "hebrew", "english"),
    [
        ("Pesach Haggadah", "Pesach Haggadah", "Sefaria Edition"),
        (
            "Siddur Ashkenaz",
            "The Metsudah siddur, 1981",
            "Translation based on the Metsudah linear siddur, by Avrohom Davis, 1981",
        ),
    ],
)
def test_each_work_pins_both_its_sides(work: str, hebrew: str, english: str) -> None:
    ref = f"{work}, Some, Node 2-4"
    assert sefaria.version_for("arc", ref) == hebrew
    assert sefaria.version_for("he", ref) == hebrew
    assert sefaria.version_for("en", ref) == english


def test_a_work_named_alone_is_not_a_prayer() -> None:
    """The whole Haggadah is a complex work Sefaria will not hand over in one answer."""
    assert sefaria.prayer_of("Pesach Haggadah") is None
    assert sefaria.prayer_of("Genesis 1:1-5") is None


def test_a_single_run_that_is_not_a_prayer_is_still_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    found = body("Ruth 1:1", "רות א׳:א׳", "וַיְהִי", "Public Domain")
    found["versions"][0]["versionTitle"] = sefaria.HEBREW
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(found))
    with pytest.raises(TargumError, match="chapters-and-verses"):
        sefaria.SefariaFetcher().load("Ruth 1:1")


def test_a_refrain_printed_small_is_kept_and_a_note_printed_small_is_not() -> None:
    """Yah Ribon prints its refrain small each time it comes back; the English prints
    "refrain." small at the end of the line before it."""
    he = [
        "שְׁפַר קֳדָמָךְ לְהַחֲוָיָא:",
        "<small>יָהּ רִבּוֹן עָלַם וְעָלְמַיָּא. אַנְתְּ הוּא מַלְכָּא:</small>",
    ]
    en = [
        "it is fitting to declare before You. <small>refrain.</small>",
        "<small>God, Master of all worlds, You are the King.</small>",
    ]
    ref = "Siddur Ashkenaz, Shabbat, Shabbat Evening, Zemirot for Shabbat Evening, Yah Ribon"
    aramaic = load(body(f"{ref} 4-5", "יה ריבון ד׳-ה׳", he, "CC-BY", 4), f"{ref} 4-5", "arc")
    english = load(body(f"{ref} 4-5", "יה ריבון ד׳-ה׳", en, "CC-BY", 4), f"{ref} 4-5", "en")
    lines = [block.text for block in aramaic.blocks if block.kind is BlockKind.verse]
    assert lines[1].startswith("יָהּ רִבּוֹן עָלַם")
    said = [block.text for block in english.blocks if block.kind is BlockKind.verse]
    assert said == [
        "it is fitting to declare before You.",
        "God, Master of all worlds, You are the King.",
    ]
