"""Sefaria, by reference.

    targum build sefaria:Jonah
    targum build "sefaria:Genesis 1-11"
    targum build sefaria:en:Ruth
    targum build "sefaria:Mishneh Torah, Repentance"
    targum build "sefaria:en:Kuzari 1"
    targum build sefaria:arc:Genesis

Hebrew unless a language is named. `arc` is Targum Onkelos on a book of the Torah, or
another Aramaic targum by the title Sefaria files it under — `sefaria:arc:Targum Jonathan
on Joshua` — and nothing else: see `ONKELOS` and `TARGUMS`. One request per book: the
API returns a whole book as chapters of verses, and the largest of them is a fraction of
what `url.get` will carry, so looping over 150 chapters would be a hundred and fifty times
the traffic for the same answer.

**Anything shaped like chapters and verses reads through here.** A section of the Mishneh
Torah is chapters of halakhot and the Kuzari is parts of numbered speeches, which is the
same shape a book of the Tanakh arrives in and the same reason both sides pair for
nothing: the halakhah a translator numbered 3:4 is the halakhah the Hebrew numbers 3:4.
What is Tanakh-specific is not the reading, it is which edition to ask for, and that is
`ENGLISH` and `BEYOND_TANAKH` — see the note above each.

**`fill_in_missing_segments` is a licence hole, and must never be used.** It is the
API's own answer to a patchy translation: ask for a version and get the gaps filled in
from whatever else Sefaria holds. What comes back is still labelled with the version you
asked for and its licence, and the filled text is not that version at all. Asked for the
CC0 Community Translation of `Mishneh Torah, Damages to Property`, it returns 216 of 216
halakhot, says CC0, and hands over Touger's Moznaim translation, which is CC-BY-NC. The
licence check in `_payload` cannot see this, because the response lies to it. So the gaps
stay: an untranslated halakhah is an em dash in the reader, and that is the honest answer.

**Why this exists at all.** Hebrew Wikisource's Tanakh "books" are pages listing their
chapters rather than pages holding them, and the editions laid out as parallel tables
lose their bodies to `htmltext`, which strips tables. Sefaria hands over the text itself,
verse by verse, on both sides — which is also what lets a Tanakh pair for nothing at all.

**Versions are pinned, and the licence is checked rather than assumed.** Two reasons, and
neither is theoretical. `Metsudah Chumash, Metsudah Publications, 2009` is CC-BY while
`… 2009 [with Onkelos translation]` is CC-BY-NC, which a paid product may not use — they
differ by a bracketed suffix, so a name match would quietly ship the wrong one. And an
unpinned version can change what it points at without warning.

**The Hebrew is the accented edition, and the shorter name is a trap.** Sefaria also
carries `Tanach with Nikkud`, which sounds like precisely what a reader of vowels wants.
It is not an edition; it is this one with the accents deleted by machine, and that delete
is lossy. Unicode gives meteg and silluq one codepoint, U+05BD, so a program removing
te'amim takes the metagim with them — and meteg is what separates a qamats gadol from a
qamats qatan. The whole of Ruth in that version contains no U+05BD at all. Taking the
complete text and hiding the accents in the reader is the only way round it, so that is
what targum does. Do not shorten this name.
"""

from __future__ import annotations

import json
import re
import threading
from collections import OrderedDict
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from ...errors import TargumError
from ...ids import block_id
from ...models import Block, BlockKind, Document, Mark, Note, Tongue
from ..base import Paragraph, blocks_from_paragraphs, build_document, normalize
from ..url import get

if TYPE_CHECKING:
    from ...talmud.hebrew import Clause, Tagged

API = "https://www.sefaria.org/api/v3/texts/{ref}?version={version}"

#: `Rashi on Genesis` and its cousins, for the one thing this file does with them: say
#: plainly that it cannot read one, rather than refuse it for a missing edition.
_COMMENTARY_REF = re.compile(r"^(?P<who>[A-Z][A-Za-z]+) on (?P<book>[A-Z][A-Za-z ]+?)\s*$")

#: Any commentary's name, "Rashi on Genesis" or "Rashi on Genesis 1": whose bold is its
#: catchword (`marked`).
_A_COMMENTARY = re.compile(r"^[A-Z][A-Za-z]+ on \S")

DEFAULT_LANGUAGE = "he"

# What may be served commercially, with attribution where the licence asks for it.
# CC-BY-NC is deliberately absent: it forbids exactly what this product is.
#
# `PD` is here because Sefaria spells public domain two ways and means the same thing by
# both. Surveyed across twelve works, 85 editions said "Public Domain" and 5 said "PD" —
# and those five include the only modern-Hebrew Tanakh on the shelf (Miqra Mevoar) and
# the Kaufmann Mishnah. A set that knows one spelling refuses free texts on a typo.
#
# CC-BY-SA is deliberately still absent, and it is a real decision rather than an
# oversight: ShareAlike permits commercial use, so the CC-BY-NC reasoning does not reach
# it, but a build makes derivatives and ShareAlike would carry onto them. What it costs is
# the Ibn Tibbon Kuzari, the Wikisource Mishneh Torah and Shulchan Aruch, `Miqra according
# to the Masorah`, and a vocalized Orchot Tzadikim.
#
# It does not cost the Talmud, whatever the version list suggests. `language: "he"` on a
# Sefaria version means Hebrew *script*, not Hebrew: the Bavli is tagged `he` and is
# Aramaic. The index carries no language field at all — `era` and `categories` are the
# only signal, and `era` is `A` for Amoraim there against `T` for the Mishnah. Anything
# that starts trusting that `he` should read this line first.
USABLE = frozenset({"Public Domain", "PD", "CC0", "CC-BY"})

#: NonCommercial, admitted because targum is a free commons for Jewish texts (David,
#: 2026-12-01, targum-internal#759; design.md §12, "Gifts keep targum free, and a gift
#: unlocks nothing"). NonCommercial bites on the offering, and reading, building and
#: hearing one of these never needs a plan or credits (the 2026-11-17 entry). It is beside
#: `USABLE` and not inside it, so a reader of `USABLE` still means "may be sold". Exactly
#: CC-BY-NC: CC-BY-NC-SA stays out for the reason CC-BY-SA does (a build makes derivatives
#: and ShareAlike would carry onto them), and anything ND stays out because a build is a
#: derivative by construction. Only the refs this module already serves reach it, and
#: they are all Jewish texts, so no new shelf opens.
COMMONS = frozenset({"CC-BY-NC"})

#: What may go on the shelf at all.
SHELF = USABLE | COMMONS

# Exact titles, checked against the licence the API reports for each. Hebrew is one
# edition throughout; English is an Orthodox translation, because the sources for Jewish
# texts are Orthodox Jewish ones (David, 2026-12-01, targum-internal#774; design.md §12).
HEBREW = "Tanach with Ta'amei Hamikra"

#: The Koren Jerusalem Bible (Harold Fisch, Koren Publishers), CC-BY-NC, so served through
#: `COMMONS`. It replaced JPS 1917 on 2026-12-01 for every book that had it, the twenty
#: Metsudah and Silverstein leave. Measured that day against `HEBREW`, book by book: the
#: same chapters and the same number of verses in each, no markup, and no verse empty but
#: two in Joshua.
KOREN = "The Koren Jerusalem Bible"

# Metsudah covers Torah, the Five Megillot and part of Nevi'im; Silverstein's Rashi
# Ketuvim the Psalms, Proverbs, Job, Daniel and Ezra; Koren the rest.
ENGLISH: dict[str, str] = {
    "Genesis": "Metsudah Chumash, Metsudah Publications, 2009",
    "Exodus": "Metsudah Chumash, Metsudah Publications, 2009",
    "Leviticus": "Metsudah Chumash, Metsudah Publications, 2009",
    "Numbers": "Metsudah Chumash, Metsudah Publications, 2009",
    "Deuteronomy": "Metsudah Chumash, Metsudah Publications, 2009",
    "Ruth": "The Metsudah Five Megillot, Lakewood, N.J., 2001",
    "Esther": "The Metsudah Five Megillot, Lakewood, N.J., 2001",
    "Song of Songs": "The Metsudah Five Megillot, Lakewood, N.J., 2001",
    "Ecclesiastes": "The Metsudah Five Megillot, Lakewood, N.J., 2001",
    "Lamentations": "The Metsudah Five Megillot, Lakewood, N.J., 2001",
    "Judges": "The Metsudah Tanach series, Lakewood, N.J",
    "I Samuel": "The Metsudah Tanach series, Lakewood, N.J",
    "II Samuel": "The Metsudah Tanach series, Lakewood, N.J",
    "I Kings": "The Metsudah Tanach series, Lakewood, N.J",
    "Psalms": "The Rashi Ketuvim by Rabbi Shraga Silverstein",
    "Proverbs": "The Rashi Ketuvim by Rabbi Shraga Silverstein",
    "Job": "The Rashi Ketuvim by Rabbi Shraga Silverstein",
    # Silverstein covers these two whole — 357 and 280 verses, none empty — so they join
    # on the edition already here rather than on a new decision about which English.
    "Daniel": "The Rashi Ketuvim by Rabbi Shraga Silverstein",
    "Ezra": "The Rashi Ketuvim by Rabbi Shraga Silverstein",
    # Koren, for the twenty books neither of the above covers.
    **{
        book: KOREN
        for book in (
            "Joshua",
            "II Kings",
            "Isaiah",
            "Jeremiah",
            "Ezekiel",
            "Hosea",
            "Joel",
            "Amos",
            "Obadiah",
            "Jonah",
            "Micah",
            "Nahum",
            "Habakkuk",
            "Zephaniah",
            "Haggai",
            "Zechariah",
            "Malachi",
            "Nehemiah",
            "I Chronicles",
            "II Chronicles",
        )
    },  # fmt: skip
}


@dataclass(frozen=True)
class Pair:
    """The two editions one text is read in. An empty side means there is not one."""

    hebrew: str
    english: str


#: Rashi on the five books (targum-internal#200), in the Metsudah Rashi Chumash on both
#: sides (targum-internal#414, David, 2026-10-04). CC-BY, the same publisher and licence
#: as the English already on the verses, and one edition on both sides, so a verse's
#: Hebrew comments and its English ones are the same comments in the same order.
#:
#: It replaced Silbermann's (1929-1934, public domain), which is complete too but whose
#: English opens each comment with the catchword in capitals, and whose Hebrew is filed
#: under two titles, Numbers apart. Measured against the v3 endpoint on 2026-10-04: all
#: five books on both sides, Genesis 2,011 Hebrew comments against 2,007 English, the rest
#: within three. The comments are joined a verse at a time (`document_from_payload`), so a
#: verse where one side splits a comment the other keeps whole still pairs.
#:
#: **The Hebrew is unpointed**, apart from the verses it quotes. A rendering is never
#: vocalized, so it reads as Metsudah printed it.
_METSUDAH_RASHI = "Rashi Chumash, Metsudah Publications, 2009"
RASHI_TORAH: dict[str, Pair] = {
    book: Pair(_METSUDAH_RASHI, _METSUDAH_RASHI)
    for book in ("Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy")
}


# Everything that is not Tanakh, keyed by the reference's own name. Pinned the same way
# and for the same reasons as `ENGLISH`, and arrived at the same way: fetch both sides,
# count the words, and only then write it down.
#
# **Two extra checks, because outside the Tanakh a version list flatters itself.**
#
# The first is shape. `align/parallel.py` pairs chapter by chapter and refuses a
# translation with more units in a chapter than the source, because pairing through a
# disagreement is a durable, silent mistranslation. Outside the Tanakh that refusal bites
# constantly: an editor who splits one long halakhah in two has made an edition that
# cannot be paired, however good it is. Hyamson's Repentance is complete and excellent and
# runs one paragraph long in chapter 10, so Glazer is here instead. The rule for adding a
# section is therefore: the English that fits, then the English that covers most.
#
# The second is emptiness. `Sefaria Community Translation` is a crowd translation and its
# Mishneh Torah is mostly chapter-shaped holes — `Damages to Property` has two translated
# halakhot in two hundred and sixteen, and the API reports it as a version of the section
# like any other. Coverage has to be measured, never assumed from the version list. Only
# `Rest on the Tenth of Tishrei` is complete enough to be here.
#
# What that leaves is thirteen of the Mishneh Torah's eighty-eight sections — the whole of
# Sefer HaMadda, two of Sefer Ahavah, six of Sefer Zemanim, and three others. The other
# seventy-five have no usable Hebrew, no English that fits, or an English that is a stub.
# `scripts/survey_sefaria.py` is what measured this; run it again before adding a section.
#: The Mishnah: one pair of editions for the whole of it, which is why it is a rule rather
#: than sixty-three rows. Torat Emet 357 is public domain and pointed throughout (0.76 to
#: 0.85 marks per letter, measured across all sixty-three), and Joshua Kulp's is CC-BY,
#: complete, and segmented one unit to one mishnah. Every tractate pairs: identical chapter
#: counts, no English chapter longer than its Hebrew, and not one untranslated mishnah in
#: four thousand one hundred and eighty-seven.
#:
#: Pinning by prefix pins the same thing a row would — the edition — and the licence is
#: still asserted per fetch in `_payload`. What it does not do is offer sixty-three chances
#: to mistype a version title that is the same on all of them.
#:
#: The two editions this passes over are worth knowing about. `Mishnah, ed. Romm, Vilna
#: 1913` is public domain and the standard printing, and carries no vowels at all. Dan
#: Be'eri's edition of the Kaufmann manuscript is public domain, pointed, and the better
#: text — and it re-divides the mishnayot, sets them stichometrically, and prints their
#: numerals inside the text, so it cannot pair with an English numbered to the printed
#: division. Bikkurim is the exception that proves it: see the note in the catalogue.
MISHNAH = Pair("Torat Emet 357", "")

#: The Mishnah's English, tractate by tractate, Orthodox only (David, 2026-12-01,
#: targum-internal#774). Kulp's Mishnah Yomit (Conservative Yeshiva) was beside all
#: sixty-three and came off that day. Each tractate takes the first of these that fits
#: Torat Emet 357 unit for unit — the same chapters, no English chapter longer than its
#: Hebrew, not one mishnah missing or empty — measured against the API that day:
#:
#: * the William Davidson Edition's English (Koren, Steinsaltz), CC-BY-NC, the English the
#:   Gemara on the shelf already reads; it fits all thirty-eight tractates it covers;
#: * Rabbi Shraga Silverstein's Mishna with Bartenura, CC-BY, whose English carries
#:   Bartenura's explanation in brackets;
#: * Sola and Raphall's Eighteen Treatises (London, 1843), public domain.
#:
#: Twenty-two have none of them: Bikkurim, Challah, Demai, Kelim, Kilayim, Kinnim,
#: Maaser Sheni, Maasrot, Makhshirin, Middot, Mikvaot, Negaim, Oholot, Oktzin, Orlah,
#: Parah, Peah, Sheviit, Tahorot, Terumot, Tevul Yom, Zavim. Those have no English, and
#: a tractate with none is not translated by a machine at a deploy either (`cli.seed`);
#: a reader who presses Build is quoted for one as for any untranslated text.
_DAVIDSON = "William Davidson Edition - English"
_SILVERSTEIN = "The Mishna with Obadiah Bartenura by Rabbi Shraga Silverstein"
_SOLA = "Eighteen Treatises from the Mishna"
MISHNAH_ENGLISH: dict[str, str] = {
    "Mishnah Arakhin": _DAVIDSON,
    "Mishnah Avodah Zarah": _DAVIDSON,
    "Mishnah Bava Batra": _DAVIDSON,
    "Mishnah Bava Kamma": _DAVIDSON,
    "Mishnah Bava Metzia": _DAVIDSON,
    "Mishnah Beitzah": _DAVIDSON,
    "Mishnah Bekhorot": _DAVIDSON,
    "Mishnah Berakhot": _DAVIDSON,
    "Mishnah Chagigah": _DAVIDSON,
    "Mishnah Chullin": _DAVIDSON,
    "Mishnah Eduyot": _SILVERSTEIN,
    "Mishnah Eruvin": _DAVIDSON,
    "Mishnah Gittin": _DAVIDSON,
    "Mishnah Horayot": _DAVIDSON,
    "Mishnah Keritot": _DAVIDSON,
    "Mishnah Ketubot": _DAVIDSON,
    "Mishnah Kiddushin": _DAVIDSON,
    "Mishnah Makkot": _DAVIDSON,
    "Mishnah Megillah": _DAVIDSON,
    "Mishnah Meilah": _DAVIDSON,
    "Mishnah Menachot": _DAVIDSON,
    "Mishnah Moed Katan": _DAVIDSON,
    "Mishnah Nazir": _DAVIDSON,
    "Mishnah Nedarim": _DAVIDSON,
    "Mishnah Niddah": _DAVIDSON,
    "Mishnah Pesachim": _DAVIDSON,
    "Mishnah Rosh Hashanah": _DAVIDSON,
    "Mishnah Sanhedrin": _DAVIDSON,
    "Mishnah Shabbat": _DAVIDSON,
    "Mishnah Shekalim": _DAVIDSON,
    "Mishnah Shevuot": _DAVIDSON,
    "Mishnah Sotah": _DAVIDSON,
    "Mishnah Sukkah": _DAVIDSON,
    "Mishnah Ta'anit": _DAVIDSON,
    "Mishnah Tamid": _DAVIDSON,
    "Mishnah Temurah": _DAVIDSON,
    "Mishnah Yadayim": _SOLA,
    "Mishnah Yevamot": _DAVIDSON,
    "Mishnah Yoma": _DAVIDSON,
    "Mishnah Zevachim": _DAVIDSON,
    "Pirkei Avot": _SILVERSTEIN,
}


def is_mishnah(book: str) -> bool:
    """Whether a reference names a tractate of the Mishnah.

    `Mishnah Berakhot`, and `Pirkei Avot`, which Sefaria files under its own name rather
    than as `Mishnah Avot` — the one tractate whose index title does not say what it is.
    A commentary reads `Bartenura on Mishnah Berakhot` and is not one of these; the
    Mishneh Torah is `Mishneh`, not `Mishnah`, and is a different word.
    """
    return book.startswith("Mishnah ") or book == "Pirkei Avot"


#: The two vocalized mussar works, both pinned in the same shape as the Mishneh Torah's
#: sections: one row per unit a reader opens, both sides named, licences asserted per
#: fetch like everything else here.
#:
#: **Mesillat Yesharim is one row** because Sefaria files its twenty-six chapters under
#: the index's default node, so the work's own name addresses them. Its author's
#: introduction is a node beside them and is a run of paragraphs rather than chapters, so
#: it is not here: the shelf carries the book, not the front matter.
#:
#: **The Duties of the Heart is eight rows and has ten treatises.** The Second and the
#: Third have no English in the Sebag translation at all — measured 2026-09-08, both
#: sides asked treatise by treatise: eight pair exactly, chapter for chapter, and those
#: two answer with an edition and nothing in it. A row for either would fail at build
#: with a pairing error, so they wait for an English rather than pretending to have one.
#: The author's introduction is the same shape as Mesillat Yesharim's and is left out for
#: the same reason.
#:
#: **Both spellings of Mesillat Yesharim are pinned.** Sefaria answers to `Mesilat
#: Yesharim` and to `Mesillat Yesharim`, and its index now returns the double-`l` as the
#: book's title — so a ref written the way Sefaria spells it today missed this pin and
#: fell through to the default, whose message is *"Sefaria has no 'Tanach with Ta'amei
#: Hamikra' of Mesillat Yesharim"*. That reads like a missing text rather than a missing
#: pin, which is the wrong thing to be told about a book that is there.
MUSSAR: dict[str, Pair] = {
    **{
        spelling: Pair("Sefaria Vocalized Edition", "Path of the Just. Trans. Rabbi Yosef Sebag")
        for spelling in ("Mesilat Yesharim", "Mesillat Yesharim")
    },
    **{
        f"Chovot HaLevavot, {treatise}": Pair(
            "Vocalized Edition", "Duties of the Heart, trans. Rabbi Yosef Sebag"
        )
        for treatise in (
            "First Treatise on Unity",
            "Fourth Treatise on Trust",
            "Fifth Treatise on Devotion",
            "Sixth Treatise on Submission",
            "Seventh Treatise on Repentance",
            "Eighth Treatise on Examining the Soul",
            "Ninth Treatise on Abstinence",
            "Tenth Treatise on Devotion to God",
        )
    },
}

#: Rabbi Eliyahu Touger's Mishneh Torah (Moznaim; Chabad), CC-BY-NC through `COMMONS`. It
#: replaced Meszler's Gifts to the Poor and the Community Translation of Rest on the Tenth
#: on 2026-12-01 (targum-internal#774). Both fit Torat Emet 363 unit for unit, 200 of 200
#: and 28 of 28; its footnotes are notes beside the line (`marked`), not words of it.
TOUGER = "Mishneh Torah, trans. by Eliyahu Touger. Jerusalem, Moznaim Pub. c1986-c2007"

BEYOND_TANAKH: dict[str, Pair] = {
    **MUSSAR,
    # The Kuzari's English is Hirschfeld's, and there is no Hebrew here on purpose:
    # Sefaria's Ibn Tibbon is Ben-Yehuda's and CC-BY-SA. The vocalized Zifroni text of the
    # same translation is on Hebrew Wikisource, so the Hebrew side is
    # `wikisource:he:ספר הכוזרי מאמר ראשון (אבן תיבון)` and the two are aligned by
    # embeddings rather than by number.
    "Kuzari": Pair("", "Kitab al Khazari, translated by Hartwig Hirschfeld, 1905"),
    # Sefer Madda
    "Mishneh Torah, Foundations of the Torah": Pair(
        "Torat Emet 363",
        "Mishnah Torah, Yod ha-hazakah, trans. by Simon Glazer, 1927",
    ),
    "Mishneh Torah, Human Dispositions": Pair(
        "Torat Emet 363",
        "Mishnah Torah, Yod ha-hazakah, trans. by Simon Glazer, 1927",
    ),
    "Mishneh Torah, Torah Study": Pair(
        "Torat Emet 363",
        "Mishnah Torah, Yod ha-hazakah, trans. by Simon Glazer, 1927",
    ),
    "Mishneh Torah, Foreign Worship and Customs of the Nations": Pair(
        "Torat Emet 363",
        "The Mishneh Torah by Maimonides. trans. by Moses Hyamson, 1937-1949",
    ),
    "Mishneh Torah, Repentance": Pair(
        "Torat Emet 363",
        "Mishnah Torah, Yod ha-hazakah, trans. by Simon Glazer, 1927",
    ),
    # Sefer Ahavah. The other five sections have no Hebrew edition Sefaria will name a
    # licence for — `Torat Emet 370` is the same digitizer as 363 and is tagged `unknown`
    # on them, which is almost certainly a metadata gap and is still not something to
    # guess at.
    "Mishneh Torah, Reading the Shema": Pair(
        "Torat Emet 370",
        "The Mishneh Torah by Maimonides. trans. by Moses Hyamson, 1937-1949",
    ),
    "Mishneh Torah, Prayer and the Priestly Blessing": Pair(
        "Torat Emet 370",
        "The Mishneh Torah by Maimonides. trans. by Moses Hyamson, 1937-1949",
    ),
    # Sefer Zemanim
    "Mishneh Torah, Sabbath": Pair(
        "Torat Emet 363",
        "Sefaria Edition. Translated by R. Francis Nataf, 2019",
    ),
    "Mishneh Torah, Rest on the Tenth of Tishrei": Pair("Torat Emet 363", TOUGER),
    "Mishneh Torah, Shofar, Sukkah and Lulav": Pair(
        "Torat Emet 363",
        "Sefaria Edition. Translated by R. Francis Nataf, 2019",
    ),
    "Mishneh Torah, Fasts": Pair(
        "Torat Emet 363",
        "Sefaria Edition. Translated by R. Francis Nataf, 2019",
    ),
    # Sefer Zeraim, Sefer Shoftim
    "Mishneh Torah, Gifts to the Poor": Pair("Torat Emet 363", TOUGER),
    "Mishneh Torah, Kings and Wars": Pair(
        "Torat Emet 363",
        "Laws of Kings and Wars. trans. Reuven Brauner, 2012",
    ),
}


#: The languages a reference may name, and what Sefaria calls each when a version is
#: asked for. Aramaic is `hebrew` there because a Sefaria version's language is its
#: script, not its language (see `USABLE`), and Onkelos is written in Hebrew letters.
_TAG = {"he": "hebrew", "en": "english", "arc": "hebrew"}

#: The one language of the Tanakh that is not Hebrew, and where it is.
ARAMAIC = "arc"

#: Targum Onkelos, the Aramaic translation of the Torah read beside it, keyed by the book it
#: translates (targum-internal#65). `sefaria:arc:Genesis` asks for it, and it is fetched
#: as the index Sefaria files it under, `Onkelos Genesis`.
#:
#: **One edition per book: Torat Emet.** It is the text the shelf was built from in
#: September, when Sefaria titled it `Onkelos Genesis` (and so on) and labelled it public
#: domain. Sefaria's export of 2026-12-01 renamed the same file `Torat Emet`, credited
#: toratemetfreeware.com, and relabelled it CC-BY-NC: only the title changed, so nothing
#: built from it changed (targum-internal#758). It is served under `COMMONS`. `Targum
#: Onkelos, vocalized according to the Yemenite Taj` is CC-BY-SA, and `Sifsei Chachomim
#: Chumash` (Metsudah, 2009) is CC-BY-NC with different pointing in 24 of the starter's 83
#: verses, so it is not the text the shelf reads. The licence is still asserted per fetch,
#: in `_payload`, like every other edition.
#:
#: **It pairs for nothing.** Measured 2026-09-13 against `Tanach with Ta'amei Hamikra`,
#: all five books: the same chapter count, the same verse count in every one of the 187
#: chapters, not one empty verse and no markup. Onkelos translates verse for verse, so the
#: correspondence is stated in the numbering, the same as a published English, and
#: `parallel_key` reads `sefaria:arc:Genesis` as the same text as `sefaria:Genesis`.
#:
#: **It arrives pointed, and nothing may point it again.** The Hebrew vocalizer guesses
#: Hebrew vowels, and a guessed Hebrew vowel on an Aramaic word is wrong in a way a reader
#: learning the Aramaic cannot see. It is a rendering and not a source, and a rendering is
#: never vocalized.
ONKELOS: dict[str, str] = {
    book: "Torat Emet" for book in ("Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy")
}

_TORAH = ("Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy")
_PROPHETS = (
    "Joshua", "Judges", "I Samuel", "II Samuel", "I Kings", "II Kings", "Isaiah", "Jeremiah",
    "Ezekiel", "Hosea", "Joel", "Amos", "Obadiah", "Jonah", "Micah", "Nahum", "Habakkuk",
    "Zephaniah", "Haggai", "Zechariah", "Malachi",
)  # fmt: skip
_WRITINGS = (
    "Psalms", "Proverbs", "Job", "Song of Songs", "Ruth", "Lamentations", "Ecclesiastes",
    "Esther",
)  # fmt: skip

#: The rest of the Aramaic Tanakh Sefaria holds, by the index it is filed under, pinned to
#: the one edition of each that may be served (2026-09-14). David asked where the Aramaic
#: texts were, and the Aramaic shelf had nothing of its own: Onkelos only as a column
#: beside the Hebrew, and Daniel and Ezra as Hebrew books with Aramaic chapters.
#:
#: Surveyed that day over every index in Sefaria's Targum category. Each one here is
#: public domain, chapters of verses, and not one verse empty except six in Targum
#: Jonathan on Genesis. Left out, and why: Targum Neofiti and Targum Sheni on Esther say
#: "unknown", which `USABLE` reads as no; Targum Jerusalem is fragments, not a book's
#: chapters; Tafsir Rasag is Arabic. Targum Jonathan on the Torah (Pseudo-Jonathan) is its
#: own edition per book; the Prophets and the Writings are the Mikraot Gedolot; Chronicles
#: is the Wikisource text.
#:
#: They pair with the Hebrew they translate by numbering, the way Onkelos does, but they are
#: not offered as a column beside it: that is Onkelos's place (targum-internal#65), and a
#: Hebrew book with three Aramaic columns is a choice nobody asked for.
TARGUMS: dict[str, str] = {
    **{f"Targum Jonathan on {book}": f"Targum Jonathan on {book}" for book in _TORAH},
    **{f"Targum Jonathan on {book}": "Mikraot Gedolot" for book in _PROPHETS},
    **{f"Aramaic Targum to {book}": "Mikraot Gedolot" for book in _WRITINGS},
    "Targum of I Chronicles": "Wikisource Aramaic Targum to Chronicles",
    "Targum of II Chronicles": "Wikisource Aramaic Targum to Chronicles",
}

#: The English beside an Aramaic targum, where one is complete, may be served, and is
#: Jewish. Etheridge's Pseudo-Jonathan (1862, a Methodist minister) and the 1871 "Chaldee
#: Paraphrase" of Isaiah (C. W. H. Pauli, a missionary) came off on 2026-12-01 (David,
#: targum-internal#774), and nothing replaces them: Metsudah's Yalkut, the one Orthodox
#: English Sefaria files beside Targum Jonathan on the Torah, fills 6% to 12% of its
#: verses. So the Torah's Targum Jonathan and Isaiah's read with no English, as the
#: Psalms Targum already did. Jonah's is the Community Translation, complete.
TARGUM_ENGLISH: dict[str, str] = {
    "Targum Jonathan on Jonah": "Sefaria Community Translation",
}

#: The Aramaic said aloud in prayer, by the work Sefaria files it in, and the one edition
#: of each side that may be served (targum-internal#757, 2026-11-30). The Aramaic shelf
#: was all whole books, and a reader starting from zero already knows some of these by
#: ear: the Kaddish, Brikh Shmei, Ha Lachma Anya and Chad Gadya.
#:
#: A row asks for one node and the segments of it that are the prayer itself, e.g.
#: `sefaria:arc:Pesach Haggadah, Magid, Ha Lachma Anya 3`. The node's other segments are
#: its heading and its instructions, printed small (`<small>מגלה את המצות…</small>`),
#: and a heading cannot be told by its markup: Metsudah bolds the heart of the Kaddish,
#: יְהֵא שְׁמֵהּ רַבָּא, the same way the Haggadah bolds מַגִּיד. The range says which is which.
#:
#: A whole weekday service is `siddur:` (`siddur.py`), which walks the tree leaf by leaf
#: in Hebrew; this is one leaf, or part of one, read as Aramaic.
#:
#: Surveyed that day. The Haggadah is public domain beside the CC0 Sefaria Edition;
#: Metsudah's siddur is CC-BY on both sides. The Daat siddur is public domain too, but its
#: Kaddish has no English that may be served (a transliteration licensed "unknown"), and
#: Yekum Purkan has none in either edition, so it waits.
PRAYERS: dict[str, Pair] = {
    "Pesach Haggadah": Pair("Pesach Haggadah", "Sefaria Edition"),
    "Siddur Ashkenaz": Pair(
        "The Metsudah siddur, 1981",
        "Translation based on the Metsudah linear siddur, by Avrohom Davis, 1981",
    ),
}

#: The Gemara of the Babylonian Talmud, pointed, with an English made to be read beside
#: it: Sefaria's William Davidson Edition, CC-BY-NC on both sides and so on the shelf under
#: `COMMONS` (targum-internal#761, 2026-12-01). Before it the only Bavli that could be
#: served was the Vilna page, unpointed, and pointing it meant paying for OCR (#192).
#:
#: Counted that day: all 37 tractates carry `Vocalized Aramaic`, `Aramaic` and `English`,
#: 5,349 amudim and 81,793 segments, and the two sides number their segments alike
#: (Berakhot 2a is 14 on each), so a row pairs by numbering the way Onkelos does. There is
#: no Steinsaltz Hebrew among Sefaria's versions, whatever the edition's name suggests.
#:
#: Asked for as `sefaria:arc:Shabbat 31a:5-9`: an amud and, if it is not the whole amud,
#: its segments. `sefaria:Berakhot 2a` is still the daf (`daf.py`), public domain or
#: nothing, because there the Gemara shares a page with Rashi and Tosafot.
#:
#: The English is Steinsaltz's: the literal rendering of the Aramaic in bold, his
#: explanation around it in roman. The bold is dropped with the rest of the markup for
#: now, so a row reads the explained English whole.
TALMUD = Pair("William Davidson Edition - Vocalized Aramaic", "William Davidson Edition - English")

#: The tractates of the Bavli that have a Gemara, by the titles Sefaria indexes them under.
TRACTATES = frozenset({
    "Berakhot", "Shabbat", "Eruvin", "Pesachim", "Rosh Hashanah", "Yoma", "Sukkah",
    "Beitzah", "Taanit", "Megillah", "Moed Katan", "Chagigah", "Yevamot", "Ketubot",
    "Nedarim", "Nazir", "Sotah", "Gittin", "Kiddushin", "Bava Kamma", "Bava Metzia",
    "Bava Batra", "Sanhedrin", "Makkot", "Shevuot", "Avodah Zarah", "Horayot", "Zevachim",
    "Menachot", "Chullin", "Bekhorot", "Arakhin", "Temurah", "Keritot", "Meilah", "Tamid",
    "Niddah",
})  # fmt: skip

#: `Shabbat 31a:5-9`, `Bava Metzia 59b`, `Taanit 23a:14-23b:2`: a tractate, an amud, and
#: perhaps segments and a second amud.
_AMUD_REF = re.compile(
    r"^(?P<tractate>.+?)\s+(?P<amud>\d+[ab])(?::\d+)?(?:-(?:\d+[ab]:?)?\d*)?\s*$"
)


def tractate_of(ref: str) -> str | None:
    """`Shabbat 31a:5-9` -> `Shabbat`; None for anything that is not an amud of the Bavli."""
    match = _AMUD_REF.match(ref.strip())
    if match is None or match.group("tractate") not in TRACTATES:
        return None
    return match.group("tractate")


#: What is read beside an amud on the daf (targum-internal#775), each in the one edition
#: the daf carries: Rashi and Tosafot as Vilna printed them, public domain, and Rabbi
#: Steinsaltz's Hebrew explanation from the William Davidson Edition, CC-BY-NC, so on the
#: shelf through `COMMONS` only. Each is numbered by the Gemara's own segments (`Rashi on
#: Berakhot 2a:3:1` is a comment on `Berakhot 2a:3`), so it keys as the amud and pairs
#: with it by numbering (`align.parallel`), as Rashi on the Torah pairs with its verse.
TALMUD_COMMENTARIES: dict[str, str] = {
    "Rashi": "Vilna Edition",
    "Tosafot": "Vilna Edition",
    "Steinsaltz": "William Davidson Edition - Hebrew",
}

_TALMUD_COMMENTARY = re.compile(r"^(?P<who>Rashi|Tosafot|Steinsaltz) on (?P<amud>.+)$")


def talmud_commentary_of(ref: str) -> tuple[str, str] | None:
    """`Rashi on Berakhot 2a-2b` -> ("Rashi", "Berakhot"); None for anything else, Rashi on
    the Torah included."""
    match = _TALMUD_COMMENTARY.match(ref.strip())
    if match is None:
        return None
    tractate = tractate_of(match.group("amud"))
    return (match.group("who"), tractate) if tractate is not None else None


def print_head(segment: str) -> str:
    """The word a segment opens with in large print, unpointed: "גמ׳", "מתני׳", or "".

    The William Davidson Edition sets `<big><strong>גְּמָ׳</strong></big>` to open the
    Gemara and any other word so to open a Mishnah (מתני׳, or a chapter's first word),
    and nests the two tags the other way round about two times in five: read either way
    since 2026-12-02 (`talmud.hebrew.print_head`), when a Gemara head set
    `<strong><big>` had left the Gemara after it read as the Mishnah's Hebrew."""
    from ...talmud.hebrew import print_head as head

    return head(segment)


_DIBBUR = re.compile(r"^(?P<head>[^<–]+?)\s+–\s+")


def catchword_marked(comment: str) -> str:
    """A Vilna comment with its opening words, up to the dash, set in bold as Sefaria
    sets a catchword where it marks one (`Rashi on Genesis`): the daf's Rashi and Tosafot
    say what they explain by quoting it, and the dash is where the quotation ends
    (targum-internal#775). A comment already bold, or with no dash, is left as it is."""
    if "<b>" in comment:
        return comment
    found = _DIBBUR.match(comment)
    if found is None:
        return comment
    return f"<b>{found.group('head')}</b>{comment[len(found.group('head')) :]}"


def amud_after(amud: str) -> str:
    """`31a` -> `31b`, `31b` -> `32a`: the next side of the page."""
    page, side = int(amud[:-1]), amud[-1]
    return f"{page}b" if side == "a" else f"{page + 1}a"


def amud_hebrew(amud: str) -> str:
    """`31a` -> `ל״א.`, `31b` -> `ל״א:`, the way a printed Gemara names its pages: the daf
    in letters, then a dot for the first side and a colon for the second."""
    return f"{hebrew_numeral(int(amud[:-1]))}{'.' if amud.endswith('a') else ':'}"


#: The lines of a prayer that are Hebrew, not Aramaic, by the node and the segment
#: Sefaria numbers them by. The Kaddish ends in Hebrew, עוֹשֶׂה שָׁלוֹם בִּמְרוֹמָיו, and
#: looked up in the Aramaic table its words would be either missed or matched wrong.
HEBREW_IN_PRAYERS: dict[str, frozenset[int]] = {
    "Siddur Ashkenaz, Weekday, Shacharit, Concluding Prayers, Mourner's Kaddish": frozenset({7}),
    "Siddur Ashkenaz, Weekday, Shacharit, Preparatory Prayers, Korbanot, Kaddish DeRabbanan": (
        frozenset({9})
    ),
}

#: The segments of the Gemara that are Hebrew, not Aramaic, by amud and the segment
#: Sefaria numbers them by (targum-internal#771). A baraita, the Gemara quoting the
#: Mishnaic Hebrew of the Tannaim, is Hebrew: Honi's rain is Hebrew from end to end, and
#: so is most of Hillel and the convert, the oven of Akhnai and Elazar ben Durdaya, and
#: Rabbi Yochanan's saying at the end of Kamtza and Bar Kamtza (Gittin 56a:5).
#: Marked here rather than detected, for the reason Daniel's Aramaic is (`BIBLICAL_ARAMAIC`),
#: and Hebrew in the Gemara opens the Hebrew card, "a baraita where its ends are sure"
#: (design.md §12, "The daf is the Gemara", 2026-10-25).
#:
#: **A segment is Hebrew only when it is Hebrew but for a formula word or two**: גַּיְירֵיהּ
#: after a Hebrew sentence (Shabbat 31a:7), תָּנָא (Bava Metzia 59b:8), the וְהָתַנְיָא that
#: opens Avodah Zarah 17a:12. **A segment with an Aramaic sentence in it stays Aramaic**,
#: however much Hebrew is round it: Hillel's דַּעֲלָךְ סְנֵי לְחַבְרָךְ לָא תַּעֲבֵיד (31a:6),
#: Elijah's answer (Bava Metzia 59b:5), the Gemara's question after Elazar's death (Avodah
#: Zarah 17a:15). A segment is one block, and a block has one language. Read as Aramaic,
#: its Hebrew words are answered by the hand table only where they are spelled as an
#: Aramaic word is, and otherwise left unanswered; read as Hebrew, its Aramaic sentence
#: would be read by a Hebrew model, and a wrong card is worse than none.
HEBREW_IN_TALMUD: dict[str, frozenset[int]] = {
    "Shabbat 31a": frozenset({7, 8, 9}),
    "Bava Metzia 59a": frozenset({12}),
    "Bava Metzia 59b": frozenset({2, 3, 4, 6, 7, 8, 9}),
    "Taanit 23a": frozenset({4, 5, 6, 7, 8, 9, 10}),
    "Avodah Zarah 17a": frozenset({12, 13, 14, 16}),
    "Gittin 56a": frozenset({5}),
}

#: What a prayer says differently on some days, printed in brackets after a small-printed
#: note of when: `(<small>בעשי"ת</small> הַשָּׁלוֹם)`, and in the English `(<i>Ten Days of
#: Penitence:</i> the peace)`. Left in, the Aramaic line reads its word twice and the
#: abbreviation is a word the card cannot read. Taken out on both sides alike.
_ALTERNATE = re.compile(r"\(\s*<(?:small|i)>[^<]*</(?:small|i)>[^)]*\)\s*")
#: An instruction printed small inside a line (`<small>אבל:</small>`), said by nobody.
#: A whole line printed small is a refrain and is kept (`document_from_payload`).
_RUBRIC = re.compile(r"<small>.*?</small>", re.S)


_HEBREW_SEGMENT = re.compile(r"\s+[\u05D0-\u05EA]{1,3}[\u05F3\u05F4]\s*$")


def prayer_of(ref: str) -> str | None:
    """`Pesach Haggadah, Magid, Ha Lachma Anya 3` -> `Pesach Haggadah`, the work it is
    pinned under, or None for anything that is not a prayer on `PRAYERS`."""
    work = ref.split(",", 1)[0].strip()
    return work if work in PRAYERS and "," in ref else None


#: The languages written in Hebrew letters, whose chapter headings are Hebrew numerals.
_HEBREW_SCRIPT = frozenset({"he", ARAMAIC})

#: The Aramaic of the Tanakh, by book, as closed verse ranges `(from, to)` in
#: `(chapter, verse)`. Daniel 2:4b to 7:28 and Ezra 4:8 to 6:18 and 7:12 to 26, which
#: every introduction to either book states and which is the whole of the biblical Aramaic
#: that fills a verse. Marked here rather than detected from the text: the two languages
#: share a script, a lexicon and most of a grammar, and a detector that told them apart on
#: a single verse would be guessing at the one thing this exists to stop guessing at.
#:
#: **Daniel 2:4 is split mid-verse.** The Chaldeans are introduced in Hebrew and answer in
#: Aramaic — "and the Chaldeans spoke to the king in Aramaic: O king, live forever" —
#: and the switch is inside the verse. A block is a verse, and a verse is the boundary the
#: granularity allows, so 2:4 is Aramaic whole: eight of its words are, and the Hebrew
#: seven are the ones that say the Aramaic is coming.
#:
#: **Two places are left Hebrew on purpose.** Jeremiah 10:11 is one Aramaic verse inside a
#: Hebrew chapter, and Genesis 31:47 holds two Aramaic words, יְגַר שָׂהֲדוּתָא, inside a
#: Hebrew verse that translates them in the same breath. Both are below the block: a
#: verse-sized mark on Genesis 31:47 would un-gloss the thirteen Hebrew words around the
#: two Aramaic ones, and a mark on Jeremiah 10:11 alone would be right about one verse and
#: teach the reader that the surrounding chapter had been checked, which it has not.
#: Both are Hebrew until a block can carry a span, and the reader is told nothing false
#: by that: a Hebrew card on יְגַר is wrong in the way a card on any loanword is.
BIBLICAL_ARAMAIC: dict[str, tuple[tuple[tuple[int, int], tuple[int, int]], ...]] = {
    "Daniel": (((2, 4), (7, 28)),),
    "Ezra": (((4, 8), (6, 18)), ((7, 12), (7, 26))),
}


def language_of(book: str, chapter: int, verse: int) -> str | None:
    """The language of one verse where it is not the document's, or None.

    None is the ordinary answer — every verse of thirty-seven books, and most of these
    two — and means "the document's", which is what `Block.language` means by it too.
    """
    for first, last in BIBLICAL_ARAMAIC.get(book, ()):
        if first <= (chapter, verse) <= last:
            return ARAMAIC
    return None


_MARKUP = re.compile(r"<[^>]+>")
# Whether a verse carries an apparatus rather than only formatting. Cheap enough to ask
# of every verse, and it keeps the Tanakh — which carries neither — on the regex path.
_APPARATUS = re.compile(r'class="(?:footnote|footnote-marker)"')


def plain(text: str) -> str:
    """The words, with the publisher's notes taken out.

    Metsudah's siddur prints its commentary as footnotes, and the API hands them over
    inline: `<sup class="footnote-marker">1</sup><i class="footnote">…</i>` sits inside
    the sentence it annotates. Stripping tags and keeping what is between them — which is
    what every other edition on this shelf needs — glues a paragraph of Avudraham into the
    middle of the blessing, and it is three times the words of the prayer. So a verse that
    says it has an apparatus is parsed rather than scrubbed, and the notes are dropped
    whole. They are worth reading; they are not what the Hebrew beside them says.
    """
    if not _APPARATUS.search(text):
        return _MARKUP.sub("", text)
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(text, "html.parser")
    for tag in soup.select("sup.footnote-marker, i.footnote, .footnote"):
        tag.decompose()
    return soup.get_text()


@dataclass(frozen=True, slots=True)
class Marked:
    """What one verse's markup sets apart, as text to find in the verse once it is
    read: citations, catchwords, and footnotes with the words before them."""

    cites: tuple[str, ...] = ()
    catches: tuple[str, ...] = ()
    notes: tuple[tuple[str, str, str], ...] = ()  # (the words before, its numeral, the note)


_SMALL = re.compile(r"<small>(.*?)</small>", re.S)
_BOLD = re.compile(r"<b>(.*?)</b>", re.S)
_FOOTNOTE = re.compile(r'<sup class="footnote-marker">(.*?)</sup>\s*<i class="footnote">', re.S)
_ITALIC = re.compile(r"<i\b[^>]*>|</i>")


def _note_end(html: str, start: int) -> tuple[str, int]:
    """A footnote's own markup from just inside its `<i class="footnote">`, and where it
    ends. Counted rather than matched lazily: Touger's notes italicise inside the note
    (`the mitzvah of <i>pe'ah</i>`), and the first `</i>` is not the note's."""
    depth = 1
    for tag in _ITALIC.finditer(html, start):
        depth += -1 if tag.group(0) == "</i>" else 1
        if depth == 0:
            return html[start : tag.start()], tag.end()
    return html[start:], len(html)


def marked(html: str, commentary: bool) -> Marked:
    """What a verse's markup sets apart (design.md §12, "A text keeps the shape its
    edition gives it", 2026-11-04).

    Read off the markup `plain` strips, and only ever as text to look for afterwards:
    the verse itself is read exactly as it always was, so nothing here can change a
    character of it. A citation is what the edition prints small and in brackets — Torat
    Emet's `<small>(דברים ו ה)</small>` — and nothing else it prints small, which in the
    Tanakh is a single small letter inside a word. A catchword is what a commentary
    prints bold; nothing else is bold that means it. A footnote keeps the words before
    it, which is how its place is found in the verse once its own text is gone.
    """
    if not html or "<" not in html:
        return Marked()
    cites = tuple(
        found
        for found in (normalize(plain(piece)).strip() for piece in _SMALL.findall(html))
        if found.startswith("(") and found.endswith(")") and " " in found
    )
    catches = (
        tuple(
            found
            for found in (normalize(plain(piece)).strip() for piece in _BOLD.findall(html))
            if found
        )
        if commentary
        else ()
    )
    notes: list[tuple[str, str, str]] = []
    at = 0
    while (match := _FOOTNOTE.search(html, at)) is not None:
        inside, at = _note_end(html, match.end())
        before = normalize(plain(html[: match.start()])).strip()
        note = normalize(plain(inside)).strip()
        numeral = normalize(plain(match.group(1))).strip()
        if note:
            notes.append((before, numeral, note))
    return Marked(cites=cites, catches=catches, notes=tuple(notes))


def place(text: str, found: Marked) -> tuple[list[Mark], list[Note]]:
    """Where in the verse as read each thing the markup set apart stands.

    Looked for in order, each after the last, so a citation printed twice in one verse
    is marked twice and in the right places. What cannot be found is left unmarked
    rather than marked somewhere it is not.
    """
    marks: list[Mark] = []
    for kind, pieces in (("cite", found.cites), ("catch", found.catches)):
        cursor = 0
        for piece in pieces:
            at = text.find(piece, cursor)
            if at < 0:
                continue
            marks.append(Mark(start=at, end=at + len(piece), kind=kind))
            cursor = at + len(piece)
    notes: list[Note] = []
    cursor = 0
    for before, numeral, note in found.notes:
        at = -1
        # The words just before the note, longest first: what `normalize` and the
        # spacing repair do at the edge of a cut can differ by a space.
        for width in (32, 20, 12, 6):
            tail = before[-width:].strip()
            if not tail:
                at = 0
                break
            spot = text.find(tail, cursor)
            if spot >= 0:
                at = spot + len(tail)
                break
        if at < 0:
            at = len(text)
        notes.append(Note(at=at, mark=numeral, text=note))
        cursor = at
    marks.sort(key=lambda mark: (mark.start, mark.end))
    return marks, notes


# Hebrew numerals for chapter headings. A Latin digit inside a Hebrew heading is the
# bidi mess `isolate()` exists to paper over, and there is no reason to create it here.
_ONES = " אבגדהוזחטי"
_TENS = " יכלמנסעפצ"
_HUNDREDS = " קרשת"


def hebrew_numeral(number: int) -> str:
    """1 -> א, 15 -> ט״ו, 150 -> ק״נ.

    Fifteen and sixteen are written ט״ו and ט״ז rather than י״ה and י״ו, which would
    spell the Name. Everybody who reads this shelf would notice.
    """
    if number <= 0:
        return str(number)
    letters = ""
    rest = number
    hundreds, rest = divmod(rest, 100)
    while hundreds > 4:  # 500 and up are written as repeated ת
        letters += "ת"
        hundreds -= 4
    if hundreds:
        letters += _HUNDREDS[hundreds]
    if rest == 15:
        letters += "טו"
    elif rest == 16:
        letters += "טז"
    else:
        tens, ones = divmod(rest, 10)
        if tens:
            letters += _TENS[tens]
        if ones:
            letters += _ONES[ones]
    if len(letters) == 1:
        return letters + "׳"
    return letters[:-1] + "״" + letters[-1]


def split_ref(identifier: str) -> tuple[str, str]:
    """`sefaria:en:Ruth` -> ("en", "Ruth"). Hebrew when no language is named.

    Only the two languages this shelf has, spelled out, rather than wikisource's looser
    "any short lowercase head is a language" rule — Sefaria book names are capitalised,
    so a wrong guess would be a confusing error rather than an obvious one.
    """
    rest = identifier
    if rest.lower().startswith("sefaria:"):
        # The registry hands the fetcher what follows the scheme, but a Document's own
        # `source` keeps the whole thing, and both end up here.
        rest = rest.split(":", 1)[1]
    head, sep, tail = rest.partition(":")
    if sep and head.lower() in _TAG:
        return head.lower(), tail.replace("_", " ").strip()
    return DEFAULT_LANGUAGE, rest.replace("_", " ").strip()


#: A range of chapters written in Hebrew numerals — `א׳-ג׳` — which is how `heRef` comes
#: back for a ranged reference. Only a range: `שמואל א` is the name of a book of the Tanakh
#: and its last word is not a chapter number, so nothing without a hyphen is touched.
_HEBREW_RANGE = re.compile(
    r"\s+[\u05D0-\u05EA]{1,3}[\u05F3\u05F4\"']?[\u05D0-\u05EA]{0,2}"
    r"\s*[-\u2013]\s*"
    r"[\u05D0-\u05EA]{1,3}[\u05F3\u05F4\"']?[\u05D0-\u05EA]{0,2}\s*$"
)


def book_of(ref: str) -> str:
    """`Genesis 1-11` -> `Genesis`. What decides which translation covers it.

    And what a chapter heading is written under, which is why the Hebrew form is here
    too: `heRef` for a ranged reference comes back as `משנה ביכורים א׳-ג׳`, and a heading
    built on that reads "משנה ביכורים א׳-ג׳ א׳".
    """
    without = re.sub(r"\s+\d+(?:[:.]\d+)?(?:-\d+(?:[:.]\d+)?)?\s*$", "", ref).strip()
    return _HEBREW_RANGE.sub("", without).strip()


def version_for(language: str, ref: str) -> str:
    """The pinned edition for this side of this text.

    The Tanakh answers from `HEBREW` and `ENGLISH`; everything else from
    `BEYOND_TANAKH`, which pins both sides because outside the Tanakh there is no one
    Hebrew edition covering the shelf.
    """
    book = book_of(ref)
    on_the_daf = talmud_commentary_of(ref)
    if on_the_daf is not None:
        return TALMUD_COMMENTARIES[on_the_daf[0]]
    commented = _COMMENTARY_REF.match(ref.strip())
    if commented is not None and commented.group("who") == "Rashi":
        # One edition on both sides: see `RASHI_TORAH` (targum-internal#200, #414).
        pinned = RASHI_TORAH.get(commented.group("book").strip())
        if pinned is None:
            raise TargumError(
                f"targum reads Rashi on the five books of the Torah, not on "
                f"{commented.group('book').strip()}.",
                f"It reads: {', '.join(RASHI_TORAH)}.",
            )
        return pinned.hebrew if language == "he" else pinned.english
    prayer = prayer_of(ref)
    if prayer is not None:
        return PRAYERS[prayer].english if language == "en" else PRAYERS[prayer].hebrew
    if language in (ARAMAIC, "en") and tractate_of(ref) is not None:
        return TALMUD.hebrew if language == ARAMAIC else TALMUD.english
    if language == ARAMAIC:
        if book in ONKELOS:
            return ONKELOS[book]
        if book in TARGUMS:
            return TARGUMS[book]
        raise TargumError(
            f"targum has no Aramaic edition of {book}.",
            "The Aramaic on the shelf is Targum Onkelos on the Torah (sefaria:arc:Genesis) "
            "and the targums by their Sefaria titles "
            "(sefaria:arc:Targum Jonathan on Joshua, sefaria:arc:Aramaic Targum to Ruth).",
        )
    if language == "en" and book in TARGUM_ENGLISH:
        return TARGUM_ENGLISH[book]
    if language == "en" and book in TARGUMS:
        raise TargumError(
            f"targum has no English edition of {book}.",
            "No complete English of it may be served. Build the Aramaic alone and it is "
            "translated, at a price quoted first.",
        )
    if is_mishnah(book):
        if language == "he":
            return MISHNAH.hebrew
        if book not in MISHNAH_ENGLISH:
            raise TargumError(
                f"targum has no English edition of {book}.",
                "Its English is Orthodox only, and none Sefaria holds for this tractate "
                "fits the Hebrew unit for unit.",
            )
        return MISHNAH_ENGLISH[book]
    beyond = BEYOND_TANAKH.get(book)
    if beyond is not None:
        chosen = beyond.hebrew if language == "he" else beyond.english
        if not chosen:
            raise TargumError(
                f"targum has no {_TAG.get(language, language)} edition of {book}.",
                "Every edition Sefaria holds is licensed in a way this shelf may not "
                "serve. Where the text itself is old enough to be free, Wikisource "
                "often has it: try wikisource:he: and the page title.",
            )
        return chosen
    if language == "he":
        return HEBREW
    if book not in ENGLISH:
        raise TargumError(
            f"targum has no English edition for {book}.",
            "The shelf carries only translations that may be served commercially. "
            f"Books with one: {', '.join(sorted(ENGLISH))}.",
        )
    return ENGLISH[book]


def asked_as(ref: str, language: str) -> str:
    """The reference Sefaria files this side under. The same one, except for Onkelos:
    `Genesis 1-11` in Aramaic is `Onkelos Genesis 1-11`, an index of its own. Every other
    targum is already asked for by its own index's name."""
    return f"Onkelos {ref}" if language == ARAMAIC and book_of(ref) in ONKELOS else ref


#: What Sefaria answered, by address, while a run that asks for the same text more than
#: once holds it (`holding`): the corpus builder reads an amud's Gemara, English and
#: Steinsaltz for the document and again for its meanings, and fetches the next amud
#: while this one is read. None outside such a run, when every ask is a fetch.
_held: OrderedDict[str, str] | None = None
_held_lock = threading.Lock()
_fetching: dict[str, threading.Lock] = {}


@contextmanager
def holding() -> Iterator[None]:
    """Keep the last answers (`_get`) for the length of the block, and drop them after."""
    global _held
    with _held_lock:
        _held = OrderedDict()
    try:
        yield
    finally:
        with _held_lock:
            _held = None
            _fetching.clear()


def _get(url: str, size: int = 96) -> str:
    """`get`, answered from what is held where a run holds it. One fetch an address: a
    second asker waits for the first rather than knocking again."""
    if _held is None:
        return get(url)
    with _held_lock:
        if _held is not None and url in _held:
            _held.move_to_end(url)
            return _held[url]
        gate = _fetching.setdefault(url, threading.Lock())
    with gate:
        with _held_lock:
            if _held is not None and url in _held:
                return _held[url]
        text = get(url)
        with _held_lock:
            if _held is not None:
                _held[url] = text
                while len(_held) > size:
                    _held.popitem(last=False)
            _fetching.pop(url, None)
        return text


def _payload(ref: str, language: str) -> dict[str, Any]:
    version = version_for(language, ref)
    ref = asked_as(ref, language)
    url = API.format(ref=quote(ref), version=quote(f"{_TAG[language]}|{version}", safe="|"))
    try:
        body = json.loads(_get(url))
    except json.JSONDecodeError as error:
        raise TargumError(
            f"Sefaria sent something that is not JSON for {ref}.", str(error)
        ) from error

    # Sefaria's own complaint about the reference, said in its words. Without this it
    # arrives as "Sefaria has no '<edition>' of <ref>", which blames the edition for a
    # reference the API never resolved — and the message it actually sends is the useful
    # one: a complex work asked for whole answers "please pass a more specific ref".
    if body.get("error"):
        raise TargumError(f"Sefaria would not read {ref}.", str(body["error"]))
    editions = body.get("versions") or []
    if not editions:
        offered = [v.get("versionTitle", "") for v in (body.get("available_versions") or [])][:5]
        raise TargumError(
            f"Sefaria has no '{version}' of {ref}.",
            f"It offers: {', '.join(offered)}" if offered else "Check the reference.",
        )
    edition = editions[0]

    licence = (edition.get("license") or "").strip()
    if licence not in SHELF:
        raise TargumError(
            f"'{version}' is licensed {licence or 'unclearly'}, which targum may not serve.",
            "Only public domain, CC0, CC-BY and CC-BY-NC editions go on the shelf.",
        )
    # Talmud and the commentaries are shaped differently, and a wrong shape here would
    # produce headings over the wrong things rather than an error. The depth of what came
    # back is what decides that: two is chapters of verses, which is the only shape the
    # rest of this file lays out.
    #
    # `isComplex` used to be refused beside it and is not, since 2026-09-08. It is a fact
    # about the *index* a reference belongs to, not about the answer: a section of the
    # Mishneh Torah is its own index and reads false, while a treatise of the Duties of
    # the Heart is a node of one and reads true — and the two are the same shape, ten
    # chapters of paragraphs. Refusing on it cost the two vocalized mussar works this
    # shelf was told it could have, and cost them for a reason that was never about them
    # (targum-internal#120). What it was guarding against is guarded still: a complex work
    # asked for whole is refused by Sefaria itself, which answers "please pass a more
    # specific ref" and is surfaced above.
    # Chapters of verses is depth two. A commentary is depth three — a chapter of verses,
    # a verse of comments — and is read since targum-internal#200, joined one unit to a
    # verse by `said_in`. Nothing deeper, and nothing shallower: a depth-one work is a
    # single run of text with no verses to pair against.
    depth = body.get("textDepth")
    # A prayer is one node of a siddur or the Haggadah, a single run of segments: depth
    # one, read as one chapter (`chapters`).
    if depth == 1 and prayer_of(ref) is not None:
        pass
    elif depth != 2 and not (
        depth == 3 and (_COMMENTARY_REF.match(ref.strip()) or talmud_commentary_of(ref))
    ):
        raise TargumError(
            f"{ref} is not a plain chapters-and-verses text.",
            "This reads chapters of verses, and a commentary of comments on them. "
            "Other shapes need their own handling.",
        )
    return {"edition": edition, "body": body, "licence": licence, "version": version}


def said_in(verse: Any) -> str:
    """One verse's text, whether the edition gives one string or several.

    A commentary is three deep — a chapter of verses, a verse of comments — and Rashi on
    Genesis 1 carries about sixty comments across thirty-one verses (targum-internal#200).
    They have to arrive as one unit all the same: `align/parallel.pair` raises where a
    chapter's translation has more units than its source, and it is right to, because a
    rendering with more verses than the text would misalign everything after the first
    gap.

    So the comments on a verse are joined with a newline. Not invented punctuation and
    not run together: a newline is what separates them in every other text on the shelf,
    it survives JSON and the alignment, and a verse with no comment at all — about a
    fifth of them — comes out empty, which is exactly what an unremarked verse should be.

    **What this does not yet do is mark the catchword.** Rashi opens each comment with the
    words he is commenting on, and Sefaria bolds them; `plain` strips that, as it strips
    every other tag. David chose on 2026-09-22 that the catchword should read as its own
    mark, and a translation reaches the page as an escaped string, so that is a change to
    how a paired line is drawn rather than to what is ingested here. Until it lands the
    catchword is simply the comment's opening words, which is what it is in print.
    """
    if isinstance(verse, list):
        return "\n".join(str(comment) for comment in verse if str(comment).strip())
    return str(verse or "")


def chapters(payload: dict[str, Any]) -> list[list[str]]:
    """The text as chapters of verses, whatever shape one chapter came back in."""
    text = payload["edition"].get("text") or []
    if isinstance(text, str):
        return [[text]]  # one segment of a prayer arrives bare, not in a list
    if text and isinstance(text[0], str):
        return [list(text)]  # a single chapter arrives flat
    # A commentary asked for one chapter, or one amud, arrives as that chapter's verses,
    # each a list of comments, not as a list of chapters: `Rashi on Berakhot 2a` is
    # fourteen lines of comments, not fourteen amudim.
    body = payload["body"]
    sections = body.get("sections") or []
    if body.get("textDepth") == 3 and len(sections) == 1 and not body.get("isSpanning"):
        return [list(text)]
    return [list(chapter) for chapter in text]


def first_chapter(payload: dict[str, Any]) -> int:
    """Where the numbering starts, so a range is labelled with its real chapters."""
    sections = payload["body"].get("sections") or []
    if payload["body"].get("textDepth") == 1:
        return 1  # a prayer is one run, and its section is the segment it starts at
    if sections and str(sections[0]).isdigit():
        return int(sections[0])
    return 1


def first_verse(payload: dict[str, Any]) -> int:
    """Where the first chapter's verses start: 1, unless the reference began mid-chapter.

    `Genesis 1:20-2:3` arrives as twelve verses of chapter 1 and three of chapter 2, and
    numbered from one the first of them was called 1:1 (targum-internal#530, the Onkelos
    starter's passages). Sefaria says where it began in `sections`, chapter then verse.
    """
    sections = payload["body"].get("sections") or []
    if payload["body"].get("textDepth") == 1:
        return int(sections[0]) if sections and str(sections[0]).isdigit() else 1
    if len(sections) > 1 and str(sections[1]).isdigit():
        return int(sections[1])
    return 1


def _hebrew_segments(
    amudim: list[list[Any]], tractate: str, first_amud: str, opening: int
) -> dict[str, Tagged]:
    """Whether each segment of the Gemara asked for is Hebrew, and why, by its address.

    An amud the hand table has (`HEBREW_IN_TALMUD`) is read as it always was: the table's
    segments, and the Mishnah from its print head to the Gemara's. Every other amud is
    read by rule (`talmud.hebrew.tag`). A Mishnah that turns the page is carried over from
    the amud before where both are asked for, and from `OPENS_IN_MISHNAH` where the amud
    is asked for alone (the corpus builder fills it).
    """
    from ...talmud import hebrew

    found: dict[str, Tagged] = {}
    amud = first_amud
    carried = f"{tractate} {amud}" in hebrew.OPENS_IN_MISHNAH
    for offset, verses in enumerate(amudim):
        said = [said_in(verse) for verse in verses]
        page = f"{tractate} {amud}"
        hand = HEBREW_IN_TALMUD.get(page)
        rules = () if hand is not None else hebrew.RULES
        tagged = hebrew.tag(said, in_mishnah=carried, rules=rules)
        for count, one in enumerate(tagged, start=opening if offset == 0 else 1):
            by_hand = hand is not None and count in hand and not one.hebrew
            found[f"{page}:{count}"] = hebrew.Tagged("hand") if by_hand else one
        carried = hebrew.ends_in_mishnah(said, in_mishnah=carried)
        amud = amud_after(amud)
    return found


def document_from_payload(payload: dict[str, Any], ref: str, language: str) -> Document:
    """A Document of verse blocks under chapter headings.

    Separated from the fetching so every structural rule here is testable against a
    saved response rather than against the network.
    """
    body = payload["body"]
    start = first_chapter(payload)
    opening = first_verse(payload)
    # Onkelos is titled in English, like the English beside it: the title is what names a
    # rendering on the reader's switch, where "Onkelos Genesis" says which one it is and
    # the Hebrew name would say only that it is not the English. Its chapter headings are
    # the Hebrew ones, because they sit in a column of Hebrew letters.
    named = body.get("heRef") if language == "he" else body.get("ref")
    title = str(named or ref)
    headed = book_of(str(body.get("heRef") or title)) if language == ARAMAIC else book_of(title)

    # The English book name, whatever language the text is in: a ref is an address, and
    # an address has to be the same one the recording and Sefaria itself use. The Hebrew
    # title is what the reader sees; it is not what a verse is called.
    named_in_english = book_of(str(body.get("ref") or ref))
    # A prayer is headed by its own name, the last part of the node's address (הא לחמא
    # עניא, Chad Gadya), with no numeral: it is one run, not a chapter of a book.
    prayer = prayer_of(ref)
    if prayer is not None:
        title = (headed if language in _HEBREW_SCRIPT else named_in_english).split(",")[-1]
        # One segment of a node comes back as `הא לחמא עניא ג׳`, a numeral with no range
        # for `book_of` to find.
        title = _HEBREW_SEGMENT.sub("", title).strip()
        headed = title
    hebrew_lines = HEBREW_IN_PRAYERS.get(named_in_english, frozenset())
    # An amud of the Bavli is numbered by its page and side, `31a`, not by a chapter
    # number: headed `שבת ל״א.` in the Aramaic and `Shabbat 31a` in the English, and each
    # segment's ref is `Shabbat 31a:5`, Sefaria's own address for it.
    tractate = tractate_of(ref)
    beside_the_daf = talmud_commentary_of(ref)
    if beside_the_daf is not None:
        tractate = beside_the_daf[1]
    sections = body.get("sections") or []
    amud = str(sections[0]) if tractate is not None and sections else ""
    if tractate is not None:
        named_in_english = tractate
        headed = (
            str(body.get("heIndexTitle") or tractate) if language in _HEBREW_SCRIPT else tractate
        )

    paragraphs: list[Paragraph] = []
    # A commentary by its name, with or without a chapter after the book.
    commentary = bool(_A_COMMENTARY.match(ref.strip()))
    # What each verse's markup set apart, by its place in the list, found in the verse
    # once the document is built (`place`).
    sets_apart: dict[int, Marked] = {}
    # Which verse each paragraph is, by its place in the list. Kept beside the paragraphs
    # rather than inside them: `Paragraph` is the shape every ingester builds, and only a
    # numbered text has anything to put here.
    refs: dict[int, str] = {}
    # And which verses are not in the document's language. Only the Hebrew side: the
    # English of Daniel 2 is English, whatever the Hebrew beside it is.
    languages: dict[int, str] = {}
    # A passage cut from the Gemara by segment, as against a whole amud: see the page turn
    # below.
    cut = tractate is not None and ":" in ref
    # Which segments of the Gemara are Hebrew, by address (`talmud.hebrew`): the hand
    # table where it has the amud, with the Mishnah's print heads beside it as before; the
    # rule everywhere else, the Mishnah and a baraita where its Hebrew is sure.
    tagged_at: dict[str, Tagged] = {}
    if language == ARAMAIC and tractate is not None and beside_the_daf is None:
        tagged_at = _hebrew_segments(chapters(payload), tractate, amud, opening)
    hebrew_at = {where: one.hebrew for where, one in tagged_at.items()}
    for offset, verses in enumerate(chapters(payload)):
        number = start + offset
        label = hebrew_numeral(number) if language in _HEBREW_SCRIPT else str(number)
        if prayer is not None:
            label = ""
        if tractate is not None:
            label = amud_hebrew(amud) if language in _HEBREW_SCRIPT else amud
        # A passage cut from the middle of the Gemara crosses its page where the printer
        # turned it, often mid-sentence: Rabbi Akiva's story broke at `עד כמה | קא מדברת`
        # under a heading of its own, a new page in the reader (2026-12-02). Headed once,
        # at its start. A whole amud asked for (`Berakhot 2a-2b`) keeps a heading each.
        if not (cut and offset > 0):
            paragraphs.append((BlockKind.heading, 2, f"{headed} {label}".strip()))
        for count, verse in enumerate(verses, start=opening if offset == 0 else 1):
            # An empty verse still takes a place. Dropping it would shorten one side of a
            # pairing that only works because both sides count the same.
            if beside_the_daf is not None and isinstance(verse, list):
                verse = [catchword_marked(str(comment)) for comment in verse]
            raw = said_in(verse)
            if prayer is not None:
                raw = _ALTERNATE.sub("", raw)
                # A line printed small from end to end is said, not an instruction: Yah
                # Ribon prints its refrain that way each time it comes back. An
                # instruction is a line's beginning (`אבל:`), or a segment the row's
                # range leaves out.
                whole = _RUBRIC.fullmatch(raw.strip())
                raw = _MARKUP.sub("", raw) if whole else _RUBRIC.sub("", raw)
            clean = normalize(plain(raw)).strip()
            apart_here = marked(raw, commentary)
            # And the sentence the page turn cut is one segment again: a new amud's first
            # segment joins the last one before it, on both sides alike, so the pairing
            # by number holds. Read by the table, never the text, so the two sides
            # decide the same: a Hebrew segment beside an Aramaic one stays apart.
            if (
                cut
                and offset > 0
                and count == 1
                and paragraphs
                and paragraphs[-1][0] is BlockKind.verse
            ):
                before = len(paragraphs) - 1

                hebrew_before = hebrew_at.get(refs.get(before, ""), False)
                hebrew_here = hebrew_at.get(f"{tractate} {amud}:{count}", False)
                if hebrew_before == hebrew_here:
                    kind, level, text = paragraphs[before]
                    paragraphs[before] = (kind, level, f"{text} {clean}".strip())
                    if apart_here != Marked():
                        was = sets_apart.get(before, Marked())
                        sets_apart[before] = Marked(
                            was.cites + apart_here.cites,
                            was.catches + apart_here.catches,
                            was.notes + apart_here.notes,
                        )
                    continue
            if apart_here != Marked():
                sets_apart[len(paragraphs)] = apart_here
            refs[len(paragraphs)] = (
                f"{named_in_english} {count}"
                if prayer is not None
                else f"{tractate} {amud}:{count}"
                if tractate is not None
                else f"{named_in_english} {number}:{count}".strip()
            )
            if language == ARAMAIC and count in hebrew_lines:
                languages[len(paragraphs)] = DEFAULT_LANGUAGE
            # The Mishnah on the amud is Hebrew, from its print head to the Gemara's, and so
            # is a baraita where the rule is sure: its words open the Hebrew card and go to
            # the Hebrew list (design.md §12, "The daf is the Gemara", 2026-10-25;
            # targum-internal#775; `talmud.hebrew`).
            if hebrew_at.get(f"{tractate} {amud}:{count}"):
                languages[len(paragraphs)] = DEFAULT_LANGUAGE
            if language == DEFAULT_LANGUAGE:
                found = language_of(named_in_english, number, count)
                if found is not None:
                    languages[len(paragraphs)] = found
            paragraphs.append((BlockKind.verse, None, clean or "—"))
        if tractate is not None:
            amud = amud_after(amud)

    blocks = blocks_from_paragraphs(paragraphs)
    # By id rather than by position: `blocks_from_paragraphs` drops an empty paragraph and
    # numbers what is left by its original index, so zipping the two lists would silently
    # slide every ref after the first gap onto the wrong verse.
    by_id = {block_id(index): text for index, text in refs.items()}
    spoken_in = {block_id(index): tag for index, tag in languages.items()}
    for block in blocks:
        block.ref = by_id.get(block.id, "")
        block.language = spoken_in.get(block.id)

    document = build_document(
        f"sefaria:{ref}" if language == DEFAULT_LANGUAGE else f"sefaria:{language}:{ref}",
        blocks,
        # Its own reading for a cut passage, so a copy built before the page turns were
        # joined is read again rather than kept as if somebody had edited it; every other
        # Sefaria text keeps the reading it was built with.
        # And the Gemara its own since the Hebrew in it is read by rule (2026-12-02), so a
        # copy built before is read again; nothing in the text changed.
        ingester=(
            f"{SefariaFetcher.name}+pages+hebrew"
            if cut
            else f"{SefariaFetcher.name}+hebrew"
            if hebrew_at
            else SefariaFetcher.name
        ),
        language=language,
        title=title,
    )
    # Found in each verse as it was finally read, after every repair `build_document`
    # makes, so a mark stands on the characters a reader's page carries.
    apart = {block_id(index): one for index, one in sets_apart.items()}
    for block in document.blocks:
        set_apart = apart.get(block.id)
        if set_apart is None:
            continue
        marks, notes = place(block.text, set_apart)
        block.marks = marks or None
        block.notes = notes or None
    if tagged_at:
        _set_tongues(document, tagged_at)
    return document


def _set_tongues(document: Document, tagged_at: Mapping[str, Tagged]) -> None:
    """Each Gemara block's clauses and their languages (targum-internal#779), read off the
    text the block finally carries, so a tongue's offsets land on the reader's words.

    A block whose every clause is in its own language carries none: that is every plain
    Aramaic segment and every Mishnah, and nothing about them changes."""
    from ...talmud import hebrew

    pages: dict[str, list[Block]] = {}
    for block in document.blocks:
        if block.ref in tagged_at:
            pages.setdefault(block.ref.rsplit(":", 1)[0], []).append(block)
    for blocks in pages.values():
        found = hebrew.tag_clauses(
            [block.text for block in blocks], [tagged_at[block.ref] for block in blocks]
        )
        for block, clauses in zip(blocks, found, strict=True):
            own = "he" if block.language == DEFAULT_LANGUAGE else "arc"
            block.tongues = tongues_of(block.text, clauses, own)


def tongues_of(text: str, clauses: Sequence[Clause], own: str) -> list[Tongue] | None:
    """Clauses as runs of one language each, covering the whole text: the space between
    two clauses belongs to the first. None where every clause is in the block's own."""
    if not clauses or all(one.language == own for one in clauses):
        return None
    runs: list[Tongue] = []
    for one in clauses:
        if runs and runs[-1].language == one.language:
            runs[-1].end = one.end
            continue
        if runs:
            runs[-1].end = one.start
        runs.append(Tongue(start=one.start if runs else 0, end=one.end, language=one.language))
    runs[-1].end = len(text)
    return runs


class SefariaFetcher:
    # A version, so a change to any rule above re-ingests rather than looking like
    # somebody hand-edited the document on disk. 2: the accented Hebrew edition. 3: every
    # verse carries its ref. 4: works beyond the Tanakh, and footnotes dropped rather than
    # inlined. 5: the Aramaic of Daniel and Ezra says so. 6: what the edition sets apart
    # is kept beside the text — its small-printed citations, a commentary's bold
    # catchwords, a translator's footnotes (2026-11-04). Free to bump — the hash a
    # document is keyed by is its text, and the text has not changed, so nothing
    # downstream is bought again; `test_sefaria_marks` pins that.
    name = "sefaria/6"

    def load(self, identifier: str) -> Document:
        language, ref = split_ref(identifier)
        if not ref:
            raise TargumError("No book named.", "Try: sefaria:Ruth")
        # The Hebrew of a daf — the Mishnah in the daf's own edition, Rashi, Tosafot —
        # is shaped and licensed differently and has a module of its own (#193).
        # Imported here because that module reads this one.
        from . import daf as daf_module

        if language == DEFAULT_LANGUAGE:
            found = daf_module.load(ref)
            if found is not None:
                return found
            # A commentary the daf module declined: Rashi on the Chumash rather than on
            # a tractate. Refused here in its own words, because everything below reads
            # chapters of verses and a commentary is three deep — a verse carries
            # several comments — so it would otherwise be turned away for a missing
            # edition of a book that has one (targum-internal#200).
            commentary = _COMMENTARY_REF.match(ref.strip())
            if commentary is not None and commentary.group("who") != "Rashi":
                raise TargumError(
                    f"targum does not read {commentary.group('who')} on the Tanakh yet.",
                    "Commentaries on the Talmud it does read: try "
                    "'sefaria:Rashi on Berakhot'. On a book of the Tanakh a commentary "
                    "is a comment or several on each verse, which needs its own reader.",
                )
        return document_from_payload(_payload(ref, language), ref, language)
