"""Tanakh from Sefaria, and the pairing that costs nothing.

Scripture is numbered by verse and its published translations are numbered the same way,
so the correspondence is stated rather than inferred. Everything here defends that: the
verse stays one unit, the licence is checked rather than assumed, and a disagreement
between the two sides stops the build instead of quietly mispairing scripture.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from targum.align import parallel
from targum.errors import TargumError
from targum.ingest.fetch import sefaria
from targum.models import BlockKind, is_biblical
from targum.segment import segment_document
from targum.vocalize.base import is_fully_pointed, wants_pointing

FIXTURES = Path(__file__).parent / "fixtures" / "sefaria"


def payload(language: str) -> dict[str, Any]:
    body = json.loads((FIXTURES / f"ruth.{language}.json").read_text(encoding="utf-8"))
    return {"edition": body["versions"][0], "body": body}


def document(language: str) -> Any:
    return sefaria.document_from_payload(payload(language), "Ruth", language)


# -- reading what Sefaria sends ----------------------------------------------


def test_a_book_comes_back_as_chapters_of_verses() -> None:
    for language, chapters, verses in (("he", 4, 85), ("en", 4, 85)):
        blocks = document(language).blocks
        assert sum(1 for b in blocks if b.kind is BlockKind.heading) == chapters
        assert sum(1 for b in blocks if b.kind is BlockKind.verse) == verses


def test_both_sides_count_the_same() -> None:
    """The whole basis on which a Tanakh pairs for nothing."""
    he = [b for b in document("he").blocks if b.kind is BlockKind.verse]
    en = [b for b in document("en").blocks if b.kind is BlockKind.verse]
    assert len(he) == len(en)


def test_a_range_that_starts_mid_chapter_keeps_its_verse_numbers() -> None:
    """`Genesis 1:20-2:3` is twelve verses of chapter 1 and three of chapter 2. Numbered
    from one, its first verse was called 1:1 (targum-internal#530)."""
    body = json.loads((FIXTURES / "onkelos-genesis-1-2.arc.json").read_text(encoding="utf-8"))
    edition = dict(body["versions"][0])
    edition["text"] = [edition["text"][0][19:], edition["text"][1][:3]]
    ranged = {**body, "sections": ["1", "20"], "toSections": ["2", "3"]}
    made = sefaria.document_from_payload(
        {"edition": edition, "body": ranged}, "Genesis 1:20-2:3", "arc"
    )
    refs = [block.ref for block in made.blocks if block.kind is BlockKind.verse]
    assert refs[0] == "Onkelos Genesis 1:20" and refs[11] == "Onkelos Genesis 1:31"
    assert refs[12:] == [f"Onkelos Genesis 2:{verse}" for verse in (1, 2, 3)]
    assert made.blocks[1].text.startswith("וַאֲמַר יְיָ יִרְחֲשׁוּן")


def test_chapters_are_numbered_in_the_language_they_are_in() -> None:
    """A Latin digit inside a Hebrew heading is the bidi mess `isolate()` exists for."""
    heads = [b.text for b in document("he").blocks if b.kind is BlockKind.heading]
    assert heads == ["רות א׳", "רות ב׳", "רות ג׳", "רות ד׳"]
    latin = [b.text for b in document("en").blocks if b.kind is BlockKind.heading]
    assert latin == ["Ruth 1", "Ruth 2", "Ruth 3", "Ruth 4"]


def test_no_markup_reaches_the_text() -> None:
    """Metsudah carries HTML where the Hebrew does not — 214 tags in Genesis alone."""
    for language in ("he", "en"):
        for block in document(language).blocks:
            assert "<" not in block.text and ">" not in block.text


@pytest.mark.parametrize(
    ("number", "written"),
    [(1, "א׳"), (5, "ה׳"), (11, "י״א"), (15, "ט״ו"), (16, "ט״ז"), (20, "כ׳"), (150, "ק״נ")],
)
def test_hebrew_numerals(number: int, written: str) -> None:
    """Fifteen and sixteen are ט״ו and ט״ז, never י״ה or י״ו, which spell the Name."""
    assert sefaria.hebrew_numeral(number) == written


@pytest.mark.parametrize(
    ("identifier", "expected"),
    [
        ("Ruth", ("he", "Ruth")),
        ("en:Ruth", ("en", "Ruth")),
        ("sefaria:Ruth", ("he", "Ruth")),
        ("sefaria:en:Ruth", ("en", "Ruth")),
        ("Genesis 1-11", ("he", "Genesis 1-11")),
        ("I_Samuel", ("he", "I Samuel")),
        ("sefaria:arc:Genesis", ("arc", "Genesis")),
    ],
)
def test_identifiers(identifier: str, expected: tuple[str, str]) -> None:
    assert sefaria.split_ref(identifier) == expected


def test_the_registry_knows_the_scheme() -> None:
    from targum.ingest import fetch

    assert fetch.is_identifier("sefaria:Ruth")
    assert not fetch.is_identifier("sefaria:")


# -- what is refused ----------------------------------------------------------


def test_a_noncommercial_edition_is_served_as_commons(monkeypatch: pytest.MonkeyPatch) -> None:
    """targum is a free commons for Jewish texts (David, 2026-12-01, targum-internal#759).

    NonCommercial bites on the offering, and reading one of these never needs a plan or
    credits (design.md §12, 2026-11-17). So exactly CC-BY-NC is served, and its licence
    travels on the document for the price rule to read.
    """
    body = json.loads((FIXTURES / "ruth.en.json").read_text(encoding="utf-8"))
    body["versions"][0]["license"] = "CC-BY-NC"
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(body))
    document = sefaria.SefariaFetcher().load("en:Ruth")
    assert document.blocks


@pytest.mark.parametrize("licence", ["CC-BY-NC-SA", "CC-BY-NC-ND", "CC-BY-ND", "unknown", ""])
def test_a_licence_outside_the_shelf_is_refused(
    monkeypatch: pytest.MonkeyPatch, licence: str
) -> None:
    """CC-BY-NC is admitted and nothing near it: ShareAlike would carry onto what a build
    derives, NoDerivatives forbids a build at all, and an unknown licence is not free."""
    body = json.loads((FIXTURES / "ruth.en.json").read_text(encoding="utf-8"))
    body["versions"][0]["license"] = licence
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(body))
    with pytest.raises(TargumError, match="may not serve"):
        sefaria.SefariaFetcher().load("en:Ruth")


def test_onkelos_is_torat_emet_in_every_book() -> None:
    """The edition the shelf was built from, under the title Sefaria gives it since
    2026-12-01 (targum-internal#758)."""
    assert set(sefaria.ONKELOS.values()) == {"Torat Emet"}
    assert len(sefaria.ONKELOS) == 5


def test_pd_is_public_domain_by_another_name(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sefaria spells public domain two ways and means the same by both.

    Surveyed across twelve works, 85 editions said "Public Domain" and 5 said "PD" — and
    those five carry the only modern-Hebrew Tanakh on the shelf and the Kaufmann Mishnah.
    A set that knows one spelling refuses a free text over a typo, so both are in it.
    """
    body = json.loads((FIXTURES / "ruth.he.json").read_text(encoding="utf-8"))
    body["versions"][0]["license"] = "PD"
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(body))
    document = sefaria.SefariaFetcher().load("Ruth")
    assert document.blocks, "a PD edition is public domain and must be served"


def test_sharealike_stays_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """A decision, not an oversight.

    ShareAlike permits commercial use, so the CC-BY-NC reasoning does not reach it — but a
    build makes derivatives and ShareAlike would carry onto them. Refusing it costs the
    Ibn Tibbon Kuzari and the Wikisource Mishneh Torah, not the Talmud: that is Aramaic,
    and `he` on a Sefaria version means Hebrew script rather than Hebrew. Change this test
    only when the ShareAlike trade is made deliberately.
    """
    body = json.loads((FIXTURES / "ruth.he.json").read_text(encoding="utf-8"))
    body["versions"][0]["license"] = "CC-BY-SA"
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(body))
    with pytest.raises(TargumError, match="may not serve"):
        sefaria.SefariaFetcher().load("Ruth")


def test_a_missing_edition_says_what_is_on_offer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sefaria,
        "get",
        lambda url: json.dumps({"versions": [], "available_versions": [{"versionTitle": "Other"}]}),
    )
    with pytest.raises(TargumError, match="has no"):
        sefaria.SefariaFetcher().load("Ruth")


def test_a_shape_this_does_not_read_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Talmud and the commentaries are shaped differently; a wrong shape would put
    headings over the wrong things rather than fail."""
    body = json.loads((FIXTURES / "ruth.he.json").read_text(encoding="utf-8"))
    body["textDepth"] = 3
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(body))
    with pytest.raises(TargumError, match="chapters-and-verses"):
        sefaria.SefariaFetcher().load("Ruth")


def test_a_treatise_of_a_complex_work_is_read_like_any_other_chapters_of_verses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`isComplex` is a fact about the index a reference belongs to, not about the answer.

    A section of the Mishneh Torah is its own index and reads false; a treatise of the
    Duties of the Heart is a node of one and reads true — and the two come back the same
    shape, chapters of paragraphs. Refusing on it cost the two vocalized mussar works for
    a reason that was never about them (targum-internal#120).
    """
    body = json.loads((FIXTURES / "ruth.he.json").read_text(encoding="utf-8"))
    body["isComplex"] = True
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(body))
    assert sefaria.SefariaFetcher().load("Ruth").blocks


def test_sefarias_own_complaint_about_a_reference_is_the_one_repeated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A complex work asked for whole is refused by Sefaria, which says to name a part.
    Read as a missing edition it blamed the edition for a reference that never
    resolved."""
    monkeypatch.setattr(
        sefaria,
        "get",
        lambda url: json.dumps({"error": "You passed 'Duties of the Heart', please pass a ref"}),
    )
    with pytest.raises(TargumError, match="would not read") as caught:
        sefaria.SefariaFetcher().load("Chovot HaLevavot")
    assert "please pass a ref" in (caught.value.hint or "")


def test_the_two_vocalized_mussar_works_name_both_their_sides() -> None:
    """Measured against Sefaria on 2026-09-08, treatise by treatise: the Hebrew is
    Public Domain and vocalized, the English is CC-BY, and eight of the ten Duties of the
    Heart treatises pair chapter for chapter. The Second and the Third have no English in
    that translation at all, so they are not pinned — a row for either would fail at
    build with a pairing error instead of saying what is missing."""
    assert sefaria.version_for("he", "Mesilat Yesharim 1") == "Sefaria Vocalized Edition"
    assert "Path of the Just" in sefaria.version_for("en", "Mesilat Yesharim")
    # Sefaria answers to both spellings and its index now returns the double-`l` as the
    # title, so a ref written the way Sefaria spells it today must find the same pin.
    # Written the other way it fell through to the Tanakh default and was refused with
    # "Sefaria has no 'Tanach with Ta'amei Hamikra' of Mesillat Yesharim", which reads
    # like a missing book rather than a missing pin.
    assert sefaria.version_for("he", "Mesillat Yesharim 1") == "Sefaria Vocalized Edition"
    assert "Path of the Just" in sefaria.version_for("en", "Mesillat Yesharim")
    unity = "Chovot HaLevavot, First Treatise on Unity"
    assert sefaria.version_for("he", f"{unity} 3") == "Vocalized Edition"
    assert "Sebag" in sefaria.version_for("en", unity)
    assert len(sefaria.MUSSAR) == 10, "one work under two spellings, and eight treatises"
    # The other half of the pairing this shelf keeps: a work in `BEYOND_TANAKH` and not
    # in `BEYOND_SCRIPTURE` is banded against the Tanakh, which on a mussar text would
    # hand a reader an unrated word wherever a rabbinic one appears.
    for name in sefaria.MUSSAR:
        assert not is_biblical(f"sefaria:{name}"), name
    for name in ("Second Treatise on Examination", "Third Treatise on Service of God"):
        assert f"Chovot HaLevavot, {name}" not in sefaria.BEYOND_TANAKH, "no English yet"


def test_a_book_with_no_chosen_english_is_refused() -> None:
    """Every text on the shelf names the edition its English comes from, and one that
    names none is refused rather than quietly missing from a list.

    The example has moved twice, which is the point of writing it down. It was Jonah
    while Jonah's only Orthodox English was CC-BY-NC; it became Jeremiah when Jonah went
    on the shelf in JPS 1917; and Jeremiah went on the same way on 2026-09-01, with the
    eight other books that finished the Tanakh. Since 2026-12-01 every one of the twenty
    reads Koren (CC-BY-NC, through the commons). So there is no book of the Tanakh left
    to use, and the example is a text outside it.
    """
    with pytest.raises(TargumError, match="no English edition"):
        sefaria.version_for("en", "Zohar")


def test_every_book_of_the_tanakh_now_names_one() -> None:
    """Thirty-nine, which is all of them as Sefaria divides them. Nach Yomi reads a
    chapter of the Prophets and the Writings every day and walks all thirty-four of
    those, so a gap anywhere in them is a daily page that stops."""
    assert len(sefaria.ENGLISH) == 39
    for book in ("Jeremiah", "Ezekiel", "Hosea", "Micah", "Nehemiah", "II Chronicles"):
        assert sefaria.version_for("en", book)


#: The English that came off on 2026-12-01 (targum-internal#774): not Orthodox, or not
#: Jewish. None of them may be pinned again.
RETIRED = (
    "The Holy Scriptures: A New Translation (JPS 1917)",
    "Mishnah Yomit by Dr. Joshua Kulp",
    "The Targum of Jonathan ben Uzziel, trans. J. W. Etheridge, London, 1862",
    'London "Chaldee Paraphrase," 1871',
    "Gifts for the Poor, Trans. by Joseph B. Meszler, Williamsburg, Virginia, 2003",
)


def test_no_english_that_came_off_is_pinned_anywhere() -> None:
    pinned = {
        *sefaria.ENGLISH.values(),
        *sefaria.MISHNAH_ENGLISH.values(),
        *sefaria.TARGUM_ENGLISH.values(),
        *(pair.english for pair in sefaria.BEYOND_TANAKH.values()),
        sefaria.MISHNAH.english,
    }
    assert not pinned & set(RETIRED)
    # The Community Translation stays only beside Targum Jonathan on Jonah.
    assert sefaria.BEYOND_TANAKH["Mishneh Torah, Rest on the Tenth of Tishrei"].english == (
        sefaria.TOUGER
    )


def test_the_prophets_jps_held_read_koren() -> None:
    """Measured 2026-12-01: every one of the twenty has Koren's verses one for one."""
    for book in ("Joshua", "Isaiah", "Jonah", "Malachi", "Nehemiah", "II Chronicles"):
        assert sefaria.version_for("en", book) == sefaria.KOREN == "The Koren Jerusalem Bible"
    assert sefaria.version_for("en", "Jonah 1:1-6") == sefaria.KOREN
    # Metsudah and Silverstein are where they were.
    assert sefaria.version_for("en", "I Samuel").startswith("The Metsudah Tanach")
    assert "Silverstein" in sefaria.version_for("en", "Psalms")


# -- works that are not Tanakh ------------------------------------------------


def test_a_work_beyond_the_tanakh_pins_both_its_sides() -> None:
    """The Tanakh has one Hebrew edition and this does not.

    `HEBREW` is a constant because one edition covers all twenty-four books. Nothing
    outside the Tanakh is like that — the Mishneh Torah's Hebrew is Torat Emet 363 for
    most sections and 370 for two of them — so both sides are pinned per text.
    """
    assert sefaria.version_for("he", "Mishneh Torah, Repentance") == "Torat Emet 363"
    assert sefaria.version_for("he", "Mishneh Torah, Reading the Shema") == "Torat Emet 370"
    assert "Glazer" in sefaria.version_for("en", "Mishneh Torah, Repentance")


def test_a_reference_with_a_part_number_still_finds_its_edition() -> None:
    """`Kuzari 1` is the first ma'amar; the edition is the Kuzari's."""
    assert sefaria.version_for("en", "Kuzari 1") == sefaria.version_for("en", "Kuzari 5")


def test_the_hebrew_kuzari_is_not_taken_from_sefaria() -> None:
    """The one side of the shelf that ShareAlike actually costs.

    Sefaria's Ibn Tibbon is Project Ben-Yehuda's and CC-BY-SA, and the Even Shmuel is a
    1973 translation Sefaria will not name a licence for. The vocalized Zifroni text of
    the same Ibn Tibbon is on Hebrew Wikisource, so the refusal points there rather than
    reading as "targum does not have the Kuzari".
    """
    with pytest.raises(TargumError, match="no hebrew edition") as caught:
        sefaria.version_for("he", "Kuzari 1")
    assert "wikisource" in (caught.value.hint or "").lower()


def test_every_pinned_english_edition_is_named() -> None:
    """A half-filled row would fail at fetch time with a confusing message."""
    for name, pair in sefaria.BEYOND_TANAKH.items():
        assert pair.english, f"{name} names no English edition"


def test_nothing_beyond_the_tanakh_is_treated_as_scripture() -> None:
    """`sefaria:` stopped meaning the Tanakh, and four places in the code read it.

    Scripture's words are banded against a table counted from the Tanakh itself. Banding
    the Mishneh Torah against it would hand a reader an unrated word wherever a rabbinic
    one appears, which on that shelf is where it matters most. This is what binds
    `models.BEYOND_SCRIPTURE` to `BEYOND_TANAKH`: add a work to one and forget the other,
    and this fails rather than quietly calling it scripture.
    """
    for name in sefaria.BEYOND_TANAKH:
        assert not is_biblical(f"sefaria:{name}"), name
        assert not is_biblical(f"sefaria:en:{name}"), name


def test_the_tanakh_is_still_scripture() -> None:
    """However it is addressed — a book, a range, a side."""
    for source in (
        "sefaria:Ruth",
        "sefaria:en:Ruth",
        "sefaria:Genesis 1-11",
        # What `parasha/cut.py` writes: Hebcal's own range line, which carries a colon.
        "sefaria:Deuteronomy 29:9-31:30",
    ):
        assert is_biblical(source), source


def test_the_mishnah_s_hebrew_is_one_edition_and_its_english_is_orthodox_or_none() -> None:
    """One Hebrew edition covers the whole work. The English is chosen tractate by
    tractate since Kulp's came off (2026-12-01, targum-internal#774): the first Orthodox
    English that fits Torat Emet unit for unit, and none where nothing fits."""
    for ref in ("Mishnah Berakhot", "Mishnah Kelim", "Mishnah Bikkurim 1-3"):
        assert sefaria.version_for("he", ref) == "Torat Emet 357"
    assert sefaria.version_for("en", "Mishnah Berakhot") == "William Davidson Edition - English"
    assert "Silverstein" in sefaria.version_for("en", "Mishnah Eduyot")
    assert sefaria.version_for("en", "Mishnah Yadayim") == "Eighteen Treatises from the Mishna"
    for ref in ("Mishnah Kelim", "Mishnah Bikkurim 1-3", "Mishnah Peah"):
        with pytest.raises(TargumError, match="no English edition"):
            sefaria.version_for("en", ref)
    assert len(sefaria.MISHNAH_ENGLISH) == 41
    assert all(sefaria.is_mishnah(book) for book in sefaria.MISHNAH_ENGLISH)


def test_the_one_tractate_that_is_not_called_mishnah_something() -> None:
    """Sefaria files Avot under its own name, and it is the most read of the sixty-three:
    a prefix rule that missed it would miss the one that matters."""
    assert sefaria.is_mishnah("Pirkei Avot")
    assert sefaria.version_for("he", "Pirkei Avot") == "Torat Emet 357"


@pytest.mark.parametrize(
    "book",
    [
        # A word apart, and two works six hundred years apart.
        "Mishneh Torah, Repentance",
        # A commentary on a tractate is not the tractate.
        "Bartenura on Mishnah Berakhot",
        "Genesis",
    ],
)
def test_what_the_mishnah_rule_does_not_reach(book: str) -> None:
    assert not sefaria.is_mishnah(book)


def test_a_hebrew_chapter_range_is_not_part_of_the_book_s_name() -> None:
    """`heRef` for a ranged reference comes back as `משנה ביכורים א׳-ג׳`, and a heading
    built on that reads "משנה ביכורים א׳-ג׳ א׳"."""
    assert sefaria.book_of("משנה ביכורים א׳-ג׳") == "משנה ביכורים"
    assert sefaria.book_of("בראשית א׳-י״א") == "בראשית"


def test_a_book_whose_name_ends_in_a_letter_keeps_it() -> None:
    """`שמואל א` is the name of a book of the Tanakh and its last word is not a chapter
    number. Only a range — which has a hyphen in it — is ever taken off."""
    assert sefaria.book_of("שמואל א") == "שמואל א"
    assert sefaria.book_of("מלכים ב") == "מלכים ב"
    assert sefaria.book_of("רות") == "רות"


def test_a_footnote_is_dropped_rather_than_glued_into_the_sentence() -> None:
    """Metsudah's siddur prints its commentary inline, and it is three times the prayer.

    Stripping tags and keeping what is between them — which is what every other edition
    on this shelf wants — puts a paragraph of Avudraham in the middle of the blessing.
    """
    raw = (
        'Blessed<sup class="footnote-marker">1</sup>'
        '<i class="footnote">The word is similar to <i>merciful</i>.—<i>Avudraham</i></i>'
        " are You, Adonoy"
    )
    assert sefaria.plain(raw) == "Blessed are You, Adonoy"


def test_an_edition_with_no_apparatus_is_left_exactly_as_it_was() -> None:
    """The Tanakh carries no footnotes, and must not start round-tripping through a
    parser that could normalise something."""
    assert sefaria.plain("In the <b>beginning</b>") == "In the beginning"
    assert sefaria.plain("א[ב]ג") == "א[ב]ג"


# -- the verse stays one unit -------------------------------------------------


class _AlwaysSplits:
    """Cuts every text it is given in half.

    Deliberately brutal. A segmenter that splits on full stops would leave Hebrew verses
    alone — they end in sof pasuq — and the test would pass without proving anything.
    """

    name = "always-splits/1"

    def split(self, texts: list[str], language: str) -> list[list[str]]:
        return [[text[: len(text) // 2], text[len(text) // 2 :]] for text in texts]


def test_a_verse_is_never_split() -> None:
    """Let the segmenter cut one verse in two and the 1:1 correspondence is gone —
    along with the only reason a Tanakh pairs for nothing."""
    segmented = segment_document(document("he"), _AlwaysSplits())
    verses = [s for s in segmented.segments if s.kind is BlockKind.verse]
    assert len(verses) == 85, "a verse was split"

    # And the guard is doing the work: this segmenter really does cut anything it is
    # allowed to. Without that check the test would pass on a segmenter that split
    # nothing, and prove nothing.
    from targum.models import Block, Document

    ordinary = Document(
        source="x",
        language="he",
        blocks=[Block(id="b1", kind=BlockKind.paragraph, text="אחת שתיים שלוש ארבע")],
    )
    cut = segment_document(ordinary, _AlwaysSplits())
    assert len(cut.segments) == 2, "the segmenter is not splitting, so the test is empty"


# -- the Aramaic ---------------------------------------------------------------


#: Verses per chapter, as the Masoretic text divides them. Real counts rather than round
#: ones, so a boundary in the table below is checked against the chapter it actually
#: closes: Daniel 7 has 28 verses and the Aramaic ends at the last of them.
DANIEL = [21, 49, 33, 34, 30, 29, 28, 27, 27, 21, 45, 13]
EZRA = [11, 70, 13, 24, 17, 22, 28, 36, 15, 44]


def scripture(book: str, chapters: list[int]) -> dict[str, Any]:
    """A response shaped like Sefaria's, with a placeholder for every verse."""
    text = [[f"פסוק {c + 1}:{v + 1}" for v in range(n)] for c, n in enumerate(chapters)]
    return {
        "edition": {"text": text, "license": "Public Domain"},
        "body": {"ref": book, "heRef": book, "sections": [1], "textDepth": 2},
    }


@pytest.mark.parametrize(
    ("book", "chapter", "verse", "expected"),
    [
        ("Daniel", 2, 3, None),
        ("Daniel", 2, 4, "arc"),
        ("Daniel", 7, 28, "arc"),
        ("Daniel", 8, 1, None),
        ("Ezra", 4, 7, None),
        ("Ezra", 4, 8, "arc"),
        ("Ezra", 6, 18, "arc"),
        ("Ezra", 6, 19, None),
        ("Ezra", 7, 11, None),
        ("Ezra", 7, 12, "arc"),
        ("Ezra", 7, 26, "arc"),
        ("Ezra", 7, 27, None),
    ],
)
def test_the_aramaic_begins_and_ends_where_the_books_say(
    book: str, chapter: int, verse: int, expected: str | None
) -> None:
    """Daniel 2:4b to 7:28, Ezra 4:8 to 6:18 and 7:12 to 26, each end checked from both
    sides. A boundary off by one verse is a verse glossed in the wrong language."""
    assert sefaria.language_of(book, chapter, verse) == expected


def test_the_verses_below_the_block_stay_hebrew() -> None:
    """Jeremiah 10:11 and Genesis 31:47 hold Aramaic inside a Hebrew chapter and a Hebrew
    verse, and a block is a verse. Marking Genesis 31:47 would un-gloss thirteen Hebrew
    words to be right about two; both are Hebrew until a block can carry a span, and the
    module says why beside the table."""
    assert sefaria.language_of("Jeremiah", 10, 11) is None
    assert sefaria.language_of("Genesis", 31, 47) is None


def test_daniel_s_aramaic_is_marked_verse_by_verse() -> None:
    """Every verse from 2:4 to 7:28 and no other. Two hundred of them, which is 2:4 to
    the end of its chapter and five whole chapters after it."""
    document = sefaria.document_from_payload(scripture("Daniel", DANIEL), "Daniel", "he")
    by_ref = {b.ref: b.language for b in document.blocks if b.kind is BlockKind.verse}
    assert by_ref["Daniel 2:3"] is None
    assert by_ref["Daniel 2:4"] == "arc"
    assert by_ref["Daniel 7:28"] == "arc"
    assert by_ref["Daniel 8:1"] is None
    assert sum(1 for tag in by_ref.values() if tag == "arc") == (49 - 3) + 33 + 34 + 30 + 29 + 28
    # A chapter heading is the book's and stays in the book's language.
    assert all(b.language is None for b in document.blocks if b.kind is BlockKind.heading)


def test_ezra_s_two_aramaic_spans_are_marked_and_nothing_between_them() -> None:
    document = sefaria.document_from_payload(scripture("Ezra", EZRA), "Ezra", "he")
    by_ref = {b.ref: b.language for b in document.blocks if b.kind is BlockKind.verse}
    assert by_ref["Ezra 4:8"] == "arc" and by_ref["Ezra 6:18"] == "arc"
    assert by_ref["Ezra 7:12"] == "arc" and by_ref["Ezra 7:26"] == "arc"
    assert by_ref["Ezra 6:19"] is None and by_ref["Ezra 7:11"] is None
    assert sum(1 for tag in by_ref.values() if tag == "arc") == 17 + 17 + 18 + 15


def test_the_english_side_is_english_whatever_the_hebrew_beside_it_is() -> None:
    document = sefaria.document_from_payload(scripture("Daniel", DANIEL), "Daniel", "en")
    assert all(b.language is None for b in document.blocks)


def test_a_book_with_no_aramaic_marks_nothing() -> None:
    assert all(b.language is None for b in document("he").blocks)


def test_the_marking_costs_a_re_ingest_and_not_a_re_translation() -> None:
    """Every Daniel and Ezra on the shelf was ingested before this. The ingester's name
    is what makes them be read again, and the text they hash to has not changed."""
    assert int(sefaria.SefariaFetcher.name.split("/")[1]) >= 5
    marked = sefaria.document_from_payload(scripture("Daniel", DANIEL), "Daniel", "he")
    for block in marked.blocks:
        block.language = None
    assert (
        marked.recompute_hash()
        == sefaria.document_from_payload(
            scripture("Daniel", DANIEL), "Daniel", "he"
        ).recompute_hash()
    )


# -- the edition -------------------------------------------------------------


def test_the_hebrew_is_the_accented_edition() -> None:
    """`Tanach with Nikkud` is not an edition; it is this one with the accents deleted
    by machine, and that delete is lossy. Pinned here so the shorter name cannot creep
    back in as a simplification."""
    assert sefaria.HEBREW == "Tanach with Ta'amei Hamikra"


def test_the_edition_carries_its_accents() -> None:
    """Every test below about the trope is vacuous on an unaccented fixture, so the
    fixture is checked rather than trusted."""
    text = "".join(verse for chapter in payload("he")["edition"]["text"] for verse in chapter)
    assert any(0x0591 <= ord(char) <= 0x05AF for char in text), "no accents in the fixture"


def test_no_meteg_was_lost_on_the_way_in() -> None:
    """The bug this edition exists to undo, held as a number.

    Unicode gives meteg and silluq one codepoint, so a program stripping accents takes
    the metagim with them — and meteg is what separates a qamats gadol from a qamats
    qatan. The accent-stripped edition has none at all in the whole of Ruth.
    """
    document = sefaria.document_from_payload(payload("he"), "Ruth", "he")
    text = "".join(block.text for block in document.blocks)
    assert text.count("\u05bd") > 100, "the accented edition lost its metagim"


def test_both_sides_of_the_shelf_count_their_verses_the_same() -> None:
    """`parallel.pair` matches by position inside a chapter, so an edition that numbered
    its verses differently would shift the pairing of a whole book without saying so."""
    hebrew = [len(chapter) for chapter in payload("he")["edition"]["text"]]
    english = [len(chapter) for chapter in payload("en")["edition"]["text"]]
    assert hebrew == english


# -- pointing -----------------------------------------------------------------


def test_the_source_keeps_its_own_pointing() -> None:
    """A Tanakh is published pointed. Nothing here should want a model."""
    segmented = segment_document(document("he"), _WholeBlocks())
    assert not wants_pointing(segmented.segments)


def test_ketiv_and_qere_are_not_treated_as_missing_vowels() -> None:
    """The Masoretic text carries a written form left deliberately consonantal beside
    the pointed form it is read as — `מידע [מוֹדַע]` at Ruth 2:1.

    Counting those as gaps would have a diacritizer invent vowels for the one form
    tradition insists is unvowelled, and print the guess as if it were the text.
    """
    segmented = segment_document(document("he"), _WholeBlocks())
    prose = [s for s in segmented.segments if s.kind is BlockKind.verse]
    bare = [s for s in prose if not is_fully_pointed(s.text)]
    assert bare, "Ruth carries ketiv/qere; this test is pointless without it"
    assert len(bare) / len(prose) < 0.5
    assert not wants_pointing(segmented.segments)


# -- pairing ------------------------------------------------------------------


def test_two_sides_of_one_book_claim_each_other() -> None:
    assert parallel.parallel_key(document("he")) == parallel.parallel_key(document("en"))


def test_nothing_else_claims_parallelism() -> None:
    """Declared, never inferred. Two unrelated texts that happen to line up must not
    be paired silently, and silence is the failure that matters on scripture."""

    class Elsewhere:
        source = "wikisource:he:something"
        ingester = "wikisource/1"

    assert parallel.parallel_key(Elsewhere()) is None


def test_different_ranges_do_not_pair() -> None:
    class Ref:
        def __init__(self, source: str) -> None:
            self.source, self.ingester = source, "sefaria/1"

    assert parallel.parallel_key(Ref("sefaria:Genesis")) != parallel.parallel_key(
        Ref("sefaria:en:Genesis 1-11")
    )


def test_the_pairing_is_one_to_one_at_full_confidence() -> None:
    source = segment_document(document("he"), _WholeBlocks())
    target = segment_document(document("en"), _WholeBlocks())
    alignment = parallel.pair(source, target, "Ruth")

    assert alignment.aligner == "parallel/1", "the artifact must not claim LaBSE made it"
    assert alignment.coverage() == 1.0
    assert len(alignment.links) == len(source.segments)
    assert all(len(link.source) == 1 and len(link.target) == 1 for link in alignment.links)
    assert all(link.confidence == 1.0 and not link.coarse for link in alignment.links)
    assert alignment.length_ratio > 1, "descriptive, but it should be real"


def test_a_translation_may_stop_short_of_a_chapter() -> None:
    """Silverstein's Psalm 82 has seven verses to the Hebrew's eight, and 82:8 has no
    English at all. One missing verse should not cost the shelf a hundred and fifty
    psalms.

    Safe only because of how Sefaria writes a gap: a verse it has no text for in the
    middle of a chapter is an empty string *in place* — Psalms 30:7, 41:9 and 73:5 are
    all like that — so a genuinely shorter chapter is the end falling off, and the end
    falling off shifts nothing before it.
    """
    source = segment_document(document("he"), _WholeBlocks())
    target = segment_document(document("en"), _WholeBlocks())
    object.__setattr__(target, "segments", target.segments[:-1])

    alignment = parallel.pair(source, target, "Ruth")
    orphans = [link for link in alignment.links if not link.target]
    assert len(orphans) == 1, "the untranslated verse should be recorded, not dropped"
    assert orphans[0].source == [source.segments[-1].id]
    assert alignment.coverage() < 1.0, "and coverage should say so"


def test_everything_before_a_gap_is_still_paired_correctly() -> None:
    """The property that makes the allowance safe at all.

    A gap that shifted the verses after it would be far worse than a missing verse: it
    would put the wrong English under Hebrew, silently, forever.
    """
    source = segment_document(document("he"), _WholeBlocks())
    target = segment_document(document("en"), _WholeBlocks())
    whole = {
        link.source[0]: link.target[0]
        for link in parallel.pair(source, target, "Ruth").links
        if link.target
    }

    object.__setattr__(target, "segments", target.segments[:-1])
    gapped = {
        link.source[0]: link.target[0]
        for link in parallel.pair(source, target, "Ruth").links
        if link.target
    }
    assert gapped == {k: v for k, v in whole.items() if k in gapped}


def test_a_chapter_count_disagreement_stops_the_build() -> None:
    """Pairing chapter n against chapter n+1 would be a quiet, durable mistranslation of
    scripture. Refusing to build is the smaller harm by a long way."""
    source = segment_document(document("he"), _WholeBlocks())
    target = segment_document(document("en"), _WholeBlocks())
    trimmed = [s for s in target.segments if not s.text.startswith("Ruth 4")]
    object.__setattr__(target, "segments", trimmed[: trimmed.index(trimmed[-1])])
    with pytest.raises(TargumError, match="chapters against"):
        parallel.pair(source, target, "Ruth")


def test_a_translation_with_more_verses_than_the_text_is_refused() -> None:
    """Not a gap but a different numbering, and pairing through it would misalign the
    rest of the chapter."""
    source = segment_document(document("he"), _WholeBlocks())
    target = segment_document(document("en"), _WholeBlocks())
    object.__setattr__(source, "segments", source.segments[:-1])
    with pytest.raises(TargumError, match="23 units to 22 in the source"):
        parallel.pair(source, target, "Ruth")


def test_empty_verses_past_the_end_of_a_chapter_are_dropped() -> None:
    """Metsudah's Rashi on Exodus 38 runs twelve empty verses past the chapter's
    thirty-one (targum-internal#419). They pair with nothing and shift nothing, so they
    must not cost the book its Rashi."""
    source = segment_document(document("he"), _WholeBlocks())
    target = segment_document(document("en"), _WholeBlocks())
    whole = parallel.pair(source, target, "Ruth").links
    blank = target.segments[-1].model_copy(update={"id": "padding", "text": "—"})
    object.__setattr__(target, "segments", [*target.segments, blank, blank])

    assert parallel.pair(source, target, "Ruth").links == whole


def test_a_unit_with_text_past_the_end_is_still_refused() -> None:
    """Only blank padding is dropped. A comment past the last verse is a different
    numbering, and pairing through it would misplace it."""
    source = segment_document(document("he"), _WholeBlocks())
    target = segment_document(document("en"), _WholeBlocks())
    blank = target.segments[-1].model_copy(update={"id": "padding", "text": "—"})
    worded = target.segments[-1].model_copy(update={"id": "worded"})
    object.__setattr__(target, "segments", [*target.segments, worded, blank])
    with pytest.raises(TargumError, match="units to"):
        parallel.pair(source, target, "Ruth")


def test_a_sefaria_build_is_shared_between_readers() -> None:
    """Without this every Tanakh is cached per person and the second reader pays."""
    from targum.pipeline import Build

    assert "sefaria:" in Build.PUBLIC_SOURCES


# -- Targum Onkelos (targum-internal#65) ----------------------------------------------


def genesis(language: str) -> Any:
    """Genesis 1–2 as Sefaria sent it on 2026-09-13: the accented Hebrew, or Onkelos."""
    name = "genesis-1-2.he.json" if language == "he" else "onkelos-genesis-1-2.arc.json"
    body = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    return sefaria.document_from_payload(
        {"edition": body["versions"][0], "body": body}, "Genesis 1-2", language
    )


def test_onkelos_is_pinned_to_the_one_edition_that_may_be_served() -> None:
    """Several Onkelos texts on Sefaria and one the shelf reads, Torat Emet's. The pin is
    the edition and not a name match, so the CC-BY-SA Yemenite text and the Metsudah text,
    pointed differently, cannot be reached by a title that happens to contain the word."""
    for book in ("Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"):
        assert sefaria.version_for("arc", book) == "Torat Emet"
        assert sefaria.version_for("arc", f"{book} 3-4") == "Torat Emet"
    assert sefaria.asked_as("Genesis 1-2", "arc") == "Onkelos Genesis 1-2"
    assert sefaria.asked_as("Genesis 1-2", "he") == "Genesis 1-2"


def test_there_is_no_aramaic_of_a_book_onkelos_did_not_translate() -> None:
    with pytest.raises(TargumError, match="no Aramaic edition of Isaiah"):
        sefaria.version_for("arc", "Isaiah")
    with pytest.raises(TargumError, match="no Aramaic edition of Targum Neofiti"):
        sefaria.version_for("arc", "Targum Neofiti")


# -- the other targums (2026-09-14) -----------------------------------------------------


def test_every_other_targum_is_asked_for_by_its_own_index_and_pinned() -> None:
    """Where the Aramaic texts were, David asked. The public-domain targums on Sefaria are
    each pinned to the one edition surveyed, and asked for under their own index — only
    Onkelos, which is addressed by the book it translates, is renamed on the way."""
    assert sefaria.version_for("arc", "Targum Jonathan on Joshua") == "Mikraot Gedolot"
    assert sefaria.version_for("arc", "Targum Jonathan on Genesis 1-3") == (
        "Targum Jonathan on Genesis"
    )
    assert sefaria.version_for("arc", "Aramaic Targum to Ruth") == "Mikraot Gedolot"
    assert sefaria.version_for("arc", "Targum of II Chronicles") == (
        "Wikisource Aramaic Targum to Chronicles"
    )
    assert sefaria.asked_as("Targum Jonathan on Joshua 1-2", "arc") == (
        "Targum Jonathan on Joshua 1-2"
    )
    assert len(sefaria.TARGUMS) == 36, "5 Pseudo-Jonathan, 21 Prophets, 8 Writings, 2 Chronicles"


def test_a_targum_has_english_only_where_a_complete_jewish_one_may_be_served() -> None:
    """The Community Translation of Jonah is whole. Etheridge's Pseudo-Jonathan and the
    1871 Isaiah were whole too, and came off on 2026-12-01 because neither translator was
    Jewish (targum-internal#774); Metsudah's Yalkut fills 6% to 12% of Pseudo-Jonathan's
    verses, so nothing replaces them. Every other English is mostly holes, and the reader
    would be an em dash on most lines, so it is refused and the Aramaic is built alone."""
    for ref in (
        "Targum Jonathan on Numbers",
        "Targum Jonathan on Genesis",
        "Targum Jonathan on Isaiah",
    ):
        with pytest.raises(TargumError, match="no English edition"):
            sefaria.version_for("en", ref)
    assert sefaria.version_for("en", "Targum Jonathan on Jonah") == "Sefaria Community Translation"
    with pytest.raises(TargumError, match="no English edition of Aramaic Targum to Psalms"):
        sefaria.version_for("en", "Aramaic Targum to Psalms")
    # The Hebrew book is still the Hebrew book's English, whatever the targums hold.
    assert sefaria.version_for("en", "Isaiah") == sefaria.ENGLISH["Isaiah"]


def test_a_targum_and_its_english_pair_by_their_numbering() -> None:
    """The two sides are the same index in two languages, so `parallel_key` calls them one
    text and the verses pair for nothing."""

    class Ref:
        ingester = sefaria.SefariaFetcher.name

        def __init__(self, source: str) -> None:
            self.source = source

    aramaic = Ref("sefaria:arc:Targum Jonathan on Genesis")
    english = Ref("sefaria:en:Targum Jonathan on Genesis")
    assert parallel.parallel_key(aramaic) == parallel.parallel_key(english)
    assert parallel.parallel_key(aramaic) != parallel.parallel_key(Ref("sefaria:Genesis"))


def test_onkelos_is_asked_for_as_its_own_index_in_hebrew_letters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A Sefaria version's language is its script: Onkelos is `hebrew|Onkelos Genesis`,
    under the index `Onkelos Genesis`, and the licence it reports is asserted like any
    other edition's."""
    body = (FIXTURES / "onkelos-genesis-1-2.arc.json").read_text(encoding="utf-8")
    asked: list[str] = []

    def get(url: str) -> str:
        asked.append(url)
        return body

    monkeypatch.setattr(sefaria, "get", get)
    document = sefaria.SefariaFetcher().load("arc:Genesis 1-2")
    assert asked == [
        "https://www.sefaria.org/api/v3/texts/Onkelos%20Genesis%201-2?version=hebrew|Torat%20Emet"
    ]
    assert document.language == "arc"
    assert document.source == "sefaria:arc:Genesis 1-2"


@pytest.mark.parametrize("licence", ["CC-BY-SA", "CC-BY-NC-SA", "CC-BY-NC-ND", "unknown", ""])
def test_an_onkelos_under_a_licence_the_shelf_refuses_is_refused(
    monkeypatch: pytest.MonkeyPatch, licence: str
) -> None:
    """Asserted at fetch, not assumed from the pin: an edition can change what it points
    at. The Taj Onkelos is CC-BY-SA; CC-BY-NC is Torat Emet's own and is served
    (targum-internal#759)."""
    body = json.loads((FIXTURES / "onkelos-genesis-1-2.arc.json").read_text(encoding="utf-8"))
    body["versions"][0]["license"] = licence
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(body))
    with pytest.raises(TargumError, match="may not serve"):
        sefaria.SefariaFetcher().load("arc:Genesis 1-2")


def test_onkelos_reads_as_aramaic_verses_under_hebrew_headings() -> None:
    """Named in English, the way the English beside it is, because the name is what the
    reader's switch calls it. Headed in Hebrew numerals, because the headings sit in a
    column of Hebrew letters. Every verse carries its own ref, and the text arrives
    pointed, as Onkelos is printed."""
    document = genesis("arc")
    assert document.title == "Onkelos Genesis 1-2"
    heads = [b.text for b in document.blocks if b.kind is BlockKind.heading]
    assert heads == ["תרגום אונקלוס על בראשית א׳", "תרגום אונקלוס על בראשית ב׳"]
    verses = [b for b in document.blocks if b.kind is BlockKind.verse]
    assert len(verses) == 56
    assert verses[0].ref == "Onkelos Genesis 1:1" and verses[-1].ref == "Onkelos Genesis 2:25"
    assert verses[0].text == "בְּקַדְמִין בְּרָא יְיָ יָת שְׁמַיָּא וְיָת אַרְעָא"
    assert all(block.language is None for block in document.blocks), (
        "the document is Aramaic, so no verse needs to say it is"
    )


def test_onkelos_and_the_hebrew_claim_each_other_and_pair_verse_for_verse() -> None:
    """The whole reason Onkelos costs nothing: it translates verse for verse, so the
    pairing is the numbering, exactly as it is for a published English."""
    hebrew, onkelos = genesis("he"), genesis("arc")
    assert parallel.parallel_key(hebrew) == parallel.parallel_key(onkelos)

    source = segment_document(hebrew, _WholeBlocks())
    target = segment_document(onkelos, _WholeBlocks())
    alignment = parallel.pair(source, target, onkelos.title)
    assert alignment.target_language == "arc"
    assert alignment.coverage() == 1.0
    assert all(link.confidence == 1.0 and not link.coarse for link in alignment.links)
    by_id = {segment.id: segment for segment in target.segments}
    first = next(link for link in alignment.links if link.source[0] == source.segments[1].id)
    assert by_id[first.target[0]].text.startswith("בְּקַדְמִין")


class _WholeBlocks:
    """A segmenter that keeps every block whole, so these tests need no Stanza."""

    name = "whole/1"

    def split(self, texts: list[str], language: str) -> list[list[str]]:
        return [[text] for text in texts]


def test_fill_in_missing_segments_is_never_asked_for(monkeypatch: pytest.MonkeyPatch) -> None:
    """targum-internal#200, acceptance 5. `daf.py` has had this guard since it was
    written; this path only had the warning in its docstring.

    It matters more here than anywhere, because the failure is silent and the licence
    check cannot catch it. Ask Sefaria to fill a patchy version's gaps and it answers
    with text from whatever else it holds, still labelled with the version — and the
    licence — you asked for. Asked for the CC0 Community Translation of `Mishneh Torah,
    Damages to Property` it returns 216 of 216 halakhot, says CC0, and hands over
    Touger's Moznaim translation, which is CC-BY-NC and which a paid product may not
    serve. `_payload`'s licence assertion reads the label and passes.

    So the gaps stay: an untranslated halakhah is an em dash in the reader, and that is
    the honest answer. This asserts the request, not the response, because the response
    is the thing that lies.
    """
    asked: list[str] = []

    def answering(url: str) -> str:
        asked.append(url)
        return json.dumps(json.loads((FIXTURES / "ruth.he.json").read_text(encoding="utf-8")))

    monkeypatch.setattr(sefaria, "get", answering)
    sefaria.SefariaFetcher().load("Ruth")

    assert asked, "nothing was fetched, so the guard proved nothing"
    for url in asked:
        assert "fill_in_missing_segments" not in url, url
        assert "fill_in" not in url, f"a spelling of the gap-filler reached the API: {url}"


# -- Rashi on the Torah (targum-internal#200) -------------------------------------------


def test_rashi_is_metsudahs_on_both_sides_in_all_five_books() -> None:
    """targum-internal#414: the Metsudah Rashi Chumash, CC-BY, Hebrew and English. One
    edition on both sides is what makes a verse's Hebrew comments and its English ones the
    same comments in the same order, and it is filed under one title in every book, so
    the Numbers trap Silbermann's set is gone with it."""
    assert set(sefaria.RASHI_TORAH) == {"Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"}
    for book in sefaria.RASHI_TORAH:
        hebrew = sefaria.version_for("he", f"Rashi on {book}")
        assert hebrew == "Rashi Chumash, Metsudah Publications, 2009"
        assert sefaria.version_for("en", f"Rashi on {book}") == hebrew


def test_rashi_outside_the_torah_is_refused_by_name() -> None:
    with pytest.raises(TargumError, match="five books of the Torah"):
        sefaria.version_for("he", "Rashi on Isaiah")


def test_a_verses_comments_arrive_as_one_unit_and_an_unremarked_verse_is_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A commentary is three deep — a chapter of verses, a verse of comments — and it has
    to arrive one unit to a verse all the same: `align.parallel.pair` raises where a
    chapter's translation has more units than its source, and a rendering with more
    verses than the text would misalign everything after the first gap.

    The fixture is Genesis 1:1-3 as Sefaria really sends it: three comments, five, and
    none. That third verse is the case this card exists to get right — about a fifth of
    verses carry no comment, and it must read as an ordinary verse rather than as a gap.
    """
    body = json.loads((FIXTURES / "rashi-genesis-1.he.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(sefaria, "get", lambda url: json.dumps(body))
    document = sefaria.SefariaFetcher().load("Rashi on Genesis")

    verses = [block for block in document.blocks if block.kind is not BlockKind.heading]
    assert len(verses) == 3, "one unit a verse, whatever the comments number"
    # The ref is the unit's address in its *own* work, which is "Rashi on Genesis 1:1" and
    # not "Genesis 1:1". The pairing does not read it — `parallel.pair` links by position
    # within a chapter — so naming it after the verse it comments on would be a claim
    # nothing checks and something would eventually believe.
    assert [block.ref for block in verses] == [
        "Rashi on Genesis 1:1",
        "Rashi on Genesis 1:2",
        "Rashi on Genesis 1:3",
    ]

    assert verses[0].text.count("\n") == 2, "three comments, two boundaries between them"
    assert verses[1].text.count("\n") == 4, "and five comments, four"
    # An unremarked verse keeps its place with the same placeholder every empty verse on
    # this shelf gets — the count is what makes the pairing work at all. **Whether that
    # reads as ordinary rather than as a gap is acceptance 3**, and it is a question for
    # the reader rather than for the ingest: what arrives here is a verse that is present
    # and says nothing, which is the truth about it.
    assert verses[2].text == "—", "it keeps its place"

    # The catchword is the comment's opening words, as it is in print. Marking it is a
    # change to how a paired line is drawn and is not done here.
    assert verses[0].text.startswith("בראשית")
