"""File the Aramaic of the prayers: five short texts from the siddur and the Haggadah, for a
reader with Hebrew and no Aramaic (targum-internal#757, step 1).

The Aramaic shelf was 41 whole books and one week of Onkelos, and nothing on it was short.
These are the shortest real Aramaic texts there are, and a reader starting from zero has
often heard them already: the Kaddish, Brikh Shmei as the Torah is taken out, Ha Lachma
Anya over the matzah and Chad Gadya at the end of the seder. One of targum's own
playlists (`"swipe": true`), shortest and plainest first.

Nothing is written: every Aramaic word is the edition's own (design.md §12, "Aramaic is
never written by a model", 2026-10-25), and a row is one node of the edition, or the
segments of it that are the prayer, never edited. Each line a row is read with names
words that are in it, and `tests/test_aramaic_prayers.py` reads each one in that segment
of the saved edition. A row costs nothing to build: both sides are published and pair by
their segment numbers (`sefaria.PRAYERS`).

The catalogue is private data, so this runs on the machine that holds it, the same way as
`file_onkelos_starter.py`, and through the same door. It prints what it would do unless
given `--write`, and running it twice changes nothing.

    PYTHONPATH=src python scripts/file_aramaic_prayers.py
    PYTHONPATH=src python scripts/file_aramaic_prayers.py --write

`--fixture PATH` fetches the rows from Sefaria (free) and saves both sides of every
segment, which is how `tests/fixtures/sefaria/aramaic-prayers.json` was made.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

#: The set's id in the catalogue file.
SET = "aramaic-prayers"

HAGGADAH = "Pesach Haggadah"
SIDDUR = "Siddur Ashkenaz, Weekday, Shacharit"


@dataclass(frozen=True)
class Prayer:
    """One row of the set: a node of the edition, the segments that are the prayer, and the
    one line it is read with."""

    id: str
    #: The node and its segments as Sefaria takes them, so it is both sides' source.
    ref: str
    title: str
    english: str
    author: str
    blurb: str
    #: The same line for a reader whose interface is Russian (`Entry.blurbs`), quoting the
    #: same words and no others. A draft until ling-ru has read it.
    russian: str
    russian_name: str
    #: The words the line names, as (segment, word), each spelled as that segment spells
    #: it, with its vowels.
    words: tuple[tuple[int, str], ...] = ()
    #: The Hebrew the line compares a word to (לֶחֶם for לַחְמָא). It is not in the
    #: prayer, so it is named here, and nothing else in Hebrew letters may be quoted.
    hebrew: tuple[str, ...] = ()

    @property
    def work(self) -> str:
        return self.ref.split(",", 1)[0]

    @property
    def node(self) -> str:
        """The address without its segments: `… Ha Lachma Anya 3` -> `… Ha Lachma Anya`."""
        head, _, last = self.ref.rpartition(" ")
        return head if last.replace("-", "").isdigit() else self.ref


PRAYERS: tuple[Prayer, ...] = (
    Prayer(
        "aramaic-prayers-ha-lachma-anya",
        f"{HAGGADAH}, Magid, Ha Lachma Anya 3",
        "הא לחמא עניא",
        "Ha Lachma Anya",
        "הגדה של פסח",
        "The bread of affliction, said over the matzah. לַחְמָא is לֶחֶם with the ־א "
        "that means “the”, and דִּי does the work of אֲשֶׁר.",
        "Хлеб бедствия, его произносят над мацой. לַחְמָא — это לֶחֶם с окончанием ־א, "
        "которое значит «этот, тот самый», а דִּי работает как אֲשֶׁר.",
        "Ха лахма анья",
        ((3, "לַחְמָא"), (3, "דִּי")),
        ("לֶחֶם", "אֲשֶׁר"),
    ),
    Prayer(
        "aramaic-prayers-chad-gadya",
        f"{HAGGADAH}, Nirtzah, Chad Gadya 1-10",
        "חד גדיא",
        "Chad Gadya",
        "הגדה של פסח",
        "One kid, and everything that came after it. Each verse says the last one again, "
        "so the ד־ that means “that” comes back on every line: דְּזַבִּין אַבָּא, "
        "“that father bought”.",
        "Один козлёнок и всё, что было потом. Каждый куплет повторяет предыдущий, "
        "поэтому ד־ в значении «который» встречается в каждой строке: דְּזַבִּין אַבָּא, "
        "«которого купил отец».",
        "Хад гадья",
        ((1, "דְּזַבִּין"), (1, "אַבָּא")),
    ),
    Prayer(
        "aramaic-prayers-yah-ribon",
        "Siddur Ashkenaz, Shabbat, Shabbat Evening, Zemirot for Shabbat Evening, Yah Ribon 1-25",
        "יה ריבון",
        "Yah Ribon",
        "סידור נוסח אשכנז",
        "A song for the Shabbat table, Aramaic from the first line to the last, with a refrain "
        "after every verse. אַנְתְּ הוּא מַלְכָּא is “You are the King”.",
        "Песня для субботнего стола, по-арамейски от первой строки до последней, с припевом "
        "после каждого куплета. אַנְתְּ הוּא מַלְכָּא — «Ты — Царь».",
        "Ях рибон",
        ((2, "אַנְתְּ"), (2, "הוּא"), (2, "מַלְכָּא")),
    ),
    Prayer(
        "aramaic-prayers-mourners-kaddish",
        f"{SIDDUR}, Concluding Prayers, Mourner's Kaddish 1-7",
        "קדיש יתום",
        "Mourner's Kaddish",
        "סידור נוסח אשכנז",
        "All Aramaic but its last line, which is Hebrew. שְׁמֵהּ רַבָּא is “His great "
        "name”: ־ֵהּ is “his”, and רַבָּא is “the great”.",
        "Весь по-арамейски, кроме последней строки на иврите. שְׁמֵהּ רַבָּא — "
        "«Его великое имя»: ־ֵהּ значит «его», а רַבָּא — «великое».",
        "Кадиш скорбящего",
        ((1, "שְׁמֵהּ"), (1, "רַבָּא")),
    ),
    Prayer(
        "aramaic-prayers-kaddish-derabbanan",
        f"{SIDDUR}, Preparatory Prayers, Korbanot, Kaddish DeRabbanan 2-9",
        "קדיש דרבנן",
        "Kaddish DeRabbanan",
        "סידור נוסח אשכנז",
        "The Kaddish said after learning, with a line for the teachers and their students, "
        "רַבָּנָן and תַלְמִידֵיהוֹן. ־הוֹן is “their”.",
        "Кадиш, который читают после учёбы, со строкой об учителях и их учениках: "
        "רַבָּנָן и תַלְמִידֵיהוֹן. ־הוֹן значит «их».",
        "Кадиш дерабанан",
        ((7, "רַבָּנָן"), (7, "תַלְמִידֵיהוֹן")),
    ),
    Prayer(
        "aramaic-prayers-brikh-shmei",
        f"{SIDDUR}, Torah Reading, Removing the Torah from Ark, Berich Shmei 2",
        "בריך שמה",
        "Brikh Shmei",
        "סידור נוסח אשכנז",
        "From the Zohar, said as the Torah is taken out. בְּרִיךְ is בָּרוּךְ, and ־ָךְ is "
        "“your”: כִּתְרָךְ וְאַתְרָךְ, “your crown and your place”.",
        "Из книги Зоар, её читают, когда выносят свиток Торы. בְּרִיךְ — это בָּרוּךְ, "
        "а ־ָךְ значит «твой»: כִּתְרָךְ וְאַתְרָךְ, «Твой венец и Твоё место».",
        "Брих шмей",
        ((2, "בְּרִיךְ"), (2, "כִּתְרָךְ"), (2, "וְאַתְרָךְ")),
        ("בָּרוּךְ",),
    ),
)

#: The set's name and line.
TITLE = "ארמית שבתפילה"
ENGLISH = "Aramaic in the prayers"
RUSSIAN = "Арамейский в молитвах"
BLURB = (
    "Six short Aramaic texts from the siddur and the Haggadah, the plainest first, each "
    "beside its English. For readers who know Hebrew and no Aramaic."
)
BLURB_RU = (
    "Шесть коротких арамейских текстов из сидура и Агады, от самого простого, "
    "каждый рядом с английским переводом. Для тех, кто знает иврит, но не арамейский."
)

#: Each work's English, and what the row says it is.
TRANSLATION = {
    HAGGADAH: {
        "name": "Sefaria Edition",
        "note": "Sefaria's own English of the Haggadah.",
        "notes": {"ru": "Английский перевод Агады, сделанный Sefaria."},
        "publisher": "Sefaria",
        "licence": "CC0",
    },
    "Siddur Ashkenaz": {
        "name": "Translation based on the Metsudah linear siddur, by Avrohom Davis, 1981",
        "note": "A linear translation, made to be read beside the Hebrew.",
        "notes": {"ru": "Подстрочный перевод, чтобы читать его рядом с ивритом."},
        "publisher": "Metsudah Publications",
        "licence": "CC-BY",
    },
}

#: Each work's own edition, as its rows credit it.
EDITION = {
    HAGGADAH: {
        "licence": "Public Domain",
        "credit": "Pesach Haggadah, via Sefaria",
        "licence_url": "http://www.daat.ac.il/daat/shabat/pesach/hagada-2.htm",
    },
    "Siddur Ashkenaz": {
        "licence": "CC-BY",
        "credit": "The Metsudah siddur, 1981, via Sefaria",
        "licence_url": "https://www.nli.org.il/he/books/NNL_ALEPH002211687",
    },
}


def row(prayer: Prayer) -> dict[str, Any]:
    """A catalogue row for one prayer."""
    return {
        "id": prayer.id,
        "title": prayer.title,
        "english": prayer.english,
        "author": prayer.author,
        "language": "arc",
        "source": f"sefaria:arc:{prayer.ref}",
        "blurb": prayer.blurb,
        "named": {"ru": prayer.russian_name},
        "blurbs": {"ru": prayer.russian},
        "tags": ["judaica"],
        "kind": "liturgy",
        "register": "",
        "translations": [{**TRANSLATION[prayer.work], "source": f"sefaria:en:{prayer.ref}"}],
        **EDITION[prayer.work],
    }


def collection() -> dict[str, Any]:
    """The set itself, in reading order, behind the Aramaic door."""
    return {
        "id": SET,
        "title": TITLE,
        "english": ENGLISH,
        "blurb": BLURB,
        "named": {"ru": RUSSIAN},
        "blurbs": {"ru": BLURB_RU},
        "members": [prayer.id for prayer in PRAYERS],
        "ordered": True,
        "door": "targum",
        "swipe": True,
    }


def fixture(path: Path) -> None:
    """Fetch every row from Sefaria, both sides, and save each segment."""
    from targum.ingest.fetch import sefaria

    saved: dict[str, dict[str, str]] = {}
    for prayer in PRAYERS:
        for language in ("arc", "en"):
            document = sefaria.document_from_payload(
                sefaria._payload(prayer.ref, language), prayer.ref, language
            )
            for block in document.blocks:
                if block.ref:
                    saved.setdefault(block.ref, {})[language] = block.text
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(saved)} segments saved to {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--write", action="store_true", help="merge into the catalogue")
    parser.add_argument("--fixture", type=Path, help="save the rows from Sefaria here")
    args = parser.parse_args()
    if args.fixture:
        fixture(args.fixture)
        return

    from targum import catalogue as catalogue_module
    from targum.paths import write_atomic
    from targum.promote import merge_into_catalogue

    path = catalogue_module.catalogue_path()
    if path is None:
        raise SystemExit("No catalogue: set TARGUM_CATALOGUE or put one at ~/.targum.")
    rows = [row(prayer) for prayer in PRAYERS]
    print(f"{len(rows)} rows and the {SET!r} set")
    for one in rows:
        print(f"  {one['id']}  {one['source']}")
    if not args.write:
        print("Nothing written. Add --write to merge into", path)
        return
    for one in rows:
        merge_into_catalogue(one)
    loaded = json.loads(path.read_text(encoding="utf-8"))
    groups = list(loaded.get("collections") or [])
    at = next((n for n, g in enumerate(groups) if g.get("id") == SET), None)
    if at is None:
        groups.append(collection())
    else:
        groups[at] = {**groups[at], **collection()}
    loaded["collections"] = groups
    write_atomic(path, json.dumps(loaded, ensure_ascii=False, indent=2) + "\n")
    print(f"Merged {len(rows)} rows and the set into {path}.")


if __name__ == "__main__":
    main()
