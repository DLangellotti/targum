"""File three stories from Daniel, in the Aramaic Daniel tells them in, a short passage at a
time, for a reader with Hebrew and no Aramaic (targum-internal#757, step 2).

The Aramaic shelf held Daniel and Ezra whole, 5,486 and 3,531 words with the Hebrew and
the Aramaic mixed, and nothing a beginner could finish in a sitting. These are the
three stories everybody knows, the lions' den (Daniel 6), the fiery furnace (Daniel 3)
and the writing on the wall (Daniel 5), each in three passages of 7 to 14 verses, all
of them inside the Aramaic (`sefaria.BIBLICAL_ARAMAIC`). Daniel 6 comes first: of the
nine passages its three have the most words from the top of the Aramaic frequency list.

Nothing is written. A row is a range of the book as the `daniel` row reads it, the same
Hebrew edition and the same English (Silverstein, CC-BY), and its Aramaic is tagged by
Open Scriptures word by word (`annotate.oshb`), so a row costs nothing to build. Each
line a row is read with names words that are in it, and `tests/test_daniel_stories.py`
reads each one in that verse of the saved edition. The lines in Russian are drafts
until ling-ru has read them.

The catalogue is private data, so this runs on the machine that holds it, the same way
as `file_onkelos_starter.py`. It prints what it would do unless given `--write`, and
running it twice changes nothing.

    PYTHONPATH=src python scripts/file_daniel_stories.py
    PYTHONPATH=src python scripts/file_daniel_stories.py --write

`--fixture PATH` fetches the passages from Sefaria (free) and saves every verse, which is
how `tests/fixtures/sefaria/daniel-stories.json` was made.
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
SET = "daniel-stories"

#: The English the `daniel` row reads beside the Hebrew.
SILVERSTEIN = "The Rashi Ketuvim by Rabbi Shraga Silverstein"


@dataclass(frozen=True)
class Passage:
    """One row: a range of Daniel, and the one line it is read with."""

    number: int
    #: As Sefaria takes it, so it is the row's source and the English's too.
    ref: str
    #: The Hebrew citation, which is what the row shows.
    title: str
    story: str
    story_ru: str
    blurb: str
    #: The same line in Russian, quoting the same words and no others. A draft.
    russian: str
    #: The Aramaic words the line names, as (verse, word), spelled as the verse spells it.
    words: tuple[tuple[str, str], ...] = ()
    #: The Hebrew the line compares a word to. It is not in the passage, so it is named
    #: here, and nothing else in Hebrew letters may be quoted.
    hebrew: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return f"{SET}-{self.number}"

    @property
    def span(self) -> str:
        return self.ref.removeprefix("Daniel ").replace("-", "–")

    @property
    def english(self) -> str:
        return f"{self.story} · Daniel {self.span}"

    @property
    def russian_name(self) -> str:
        return f"{self.story_ru} · Даниэль {self.span}"


DEN, FURNACE, WALL = "The lions' den", "The fiery furnace", "The writing on the wall"
DEN_RU, FURNACE_RU, WALL_RU = "Львиный ров", "Огненная печь", "Надпись на стене"

PASSAGES: tuple[Passage, ...] = (
    Passage(
        1,
        "Daniel 6:1-10",
        "דניאל ו, א-י",
        DEN,
        DEN_RU,
        "The other officials look for a fault in Daniel and find none. מַלְכָּא is “the "
        "king” and מַלְכוּתָא “the kingdom”: the ־א at the end is “the”.",
        "Другие сановники ищут, в чём обвинить Даниэля, и ничего не находят. מַלְכָּא — "
        "«царь», а מַלְכוּתָא — «царство»: ־א на конце значит «этот, тот самый».",
        (("Daniel 6:3", "מַלְכָּא"), ("Daniel 6:2", "מַלְכוּתָא")),
    ),
    Passage(
        2,
        "Daniel 6:11-18",
        "דניאל ו, יא-יח",
        DEN,
        DEN_RU,
        "Daniel prays three times a day with his windows open toward Jerusalem. The decree "
        "is אֱסָר, and by the law of the Medes and Persians it cannot be changed: "
        "לָא לְהַשְׁנָיָה.",
        "Даниэль молится трижды в день у окон, открытых в сторону Иерусалима. Указ — "
        "это אֱסָר, и по закону мидийцев и персов его нельзя изменить: לָא לְהַשְׁנָיָה.",
        (("Daniel 6:13", "אֱסָר"), ("Daniel 6:16", "לְהַשְׁנָיָה"), ("Daniel 6:16", "לָא")),
    ),
    Passage(
        3,
        "Daniel 6:19-29",
        "דניאל ו, יט-כט",
        DEN,
        DEN_RU,
        "Morning at the den. אַרְיָוָתָא is “the lions”, Hebrew אֲרָיוֹת, and the king "
        "calls Daniel's God חַיָּא, “living”.",
        "Утро у рва. אַרְיָוָתָא — «львы», на иврите אֲרָיוֹת, а Бога Даниэля царь называет חַיָּא, «живой».",
        (("Daniel 6:20", "אַרְיָוָתָא"), ("Daniel 6:21", "חַיָּא")),
        ("אֲרָיוֹת",),
    ),
    Passage(
        4,
        "Daniel 3:1-7",
        "דניאל ג, א-ז",
        FURNACE,
        FURNACE_RU,
        "Nebuchadnezzar's golden statue, and two lists that come back again and again: the "
        "officials, then the instruments. דַּהֲבָא is “the gold”, Hebrew זָהָב with ד for ז.",
        "Золотая статуя Навуходоносора и два списка, которые повторяются снова и снова: "
        "сановники, потом инструменты. דַּהֲבָא — «золото», ивритское זָהָב, где вместо ז стоит ד.",
        (("Daniel 3:5", "דַּהֲבָא"),),
        ("זָהָב",),
    ),
    Passage(
        5,
        "Daniel 3:8-18",
        "דניאל ג, ח-יח",
        FURNACE,
        FURNACE_RU,
        "The three will not bow down to the statue: לָא סָגְדִין, “not bowing”. "
        "אִיתַי is יֵשׁ, “there is”.",
        "Трое не кланяются статуе: לָא סָגְדִין, «не кланяются». אִיתַי — это יֵשׁ, «есть».",
        (("Daniel 3:12", "סָגְדִין"), ("Daniel 3:12", "אִיתַי"), ("Daniel 3:12", "לָא")),
        ("יֵשׁ",),
    ),
    Passage(
        6,
        "Daniel 3:19-30",
        "דניאל ג, יט-ל",
        FURNACE,
        FURNACE_RU,
        "Into the fire and out of it. נוּרָא is “the fire”, and the king threw in three "
        "men, תְּלָתָא, but sees four, אַרְבְּעָה.",
        "В огонь и из огня. נוּרָא — «огонь»; царь бросил туда троих, תְּלָתָא, а видит четверых, אַרְבְּעָה.",
        (("Daniel 3:25", "נוּרָא"), ("Daniel 3:24", "תְּלָתָא"), ("Daniel 3:25", "אַרְבְּעָה")),
    ),
    Passage(
        7,
        "Daniel 5:1-9",
        "דניאל ה, א-ט",
        WALL,
        WALL_RU,
        "Belshazzar drinks from the Temple's gold vessels, and a hand writes on the wall. "
        "חַמְרָא is “the wine”, and כְּתָבָא “the writing”.",
        "Валтасар пьёт из золотых сосудов Храма, и рука пишет на стене. חַמְרָא — «вино», "
        "а כְּתָבָא — «надпись».",
        (("Daniel 5:1", "חַמְרָא"), ("Daniel 5:8", "כְּתָבָא")),
    ),
    Passage(
        8,
        "Daniel 5:10-16",
        "דניאל ה, י-טז",
        WALL,
        WALL_RU,
        "The queen remembers a man who can read it. פִּשְׁרֵהּ is “its meaning”: ־ֵהּ at the end is “its”.",
        "Царица вспоминает человека, который сможет её прочесть. פִּשְׁרֵהּ — "
        "«её смысл»: ־ֵהּ на конце значит «её, его».",
        (("Daniel 5:15", "פִּשְׁרֵהּ"),),
    ),
    Passage(
        9,
        "Daniel 5:17-30",
        "דניאל ה, יז-ל",
        WALL,
        WALL_RU,
        "Daniel reads the four words, מְנֵא מְנֵא תְּקֵל וּפַרְסִין: counted, weighed and "
        "divided. That night the king is killed.",
        "Даниэль читает четыре слова, מְנֵא מְנֵא תְּקֵל וּפַרְסִין: исчислено, взвешено и "
        "разделено. В ту же ночь царя убивают.",
        (
            ("Daniel 5:25", "מְנֵא"),
            ("Daniel 5:25", "תְּקֵל"),
            ("Daniel 5:25", "וּפַרְסִין"),
        ),
    ),
)

#: The set's name and line.
TITLE = "שלושה סיפורים מדניאל"
ENGLISH = "Three stories from Daniel"
RUSSIAN = "Три рассказа из книги Даниэля"
BLURB = (
    "The lions' den, the fiery furnace and the writing on the wall, in the Aramaic Daniel "
    "tells them in, a short passage at a time. For readers who know Hebrew and no Aramaic."
)
BLURB_RU = (
    "Львиный ров, огненная печь и надпись на стене на том арамейском, на котором их "
    "рассказывает книга Даниэля, по короткому отрывку. Для тех, кто знает иврит, но не арамейский."
)


def row(passage: Passage) -> dict[str, Any]:
    """A catalogue row for one passage."""
    return {
        "id": passage.id,
        "title": passage.title,
        "english": passage.english,
        "author": "דניאל",
        "language": "he",
        "source": f"sefaria:{passage.ref}",
        "blurb": passage.blurb,
        "named": {"ru": passage.russian_name},
        "blurbs": {"ru": passage.russian},
        "tags": ["tanakh"],
        "kind": "prose",
        "register": "biblical",
        "translations": [
            {
                "name": SILVERSTEIN,
                "source": f"sefaria:en:{passage.ref}",
                "note": "A linear translation, made to be read beside the Hebrew.",
                "notes": {"ru": "Подстрочный перевод, чтобы читать его рядом с ивритом."},
                "publisher": "Sefaria",
                "licence": "CC-BY",
            }
        ],
        "licence": "Public Domain",
        "credit": "Tanach with Ta'amei Hamikra, via Sefaria",
        "licence_url": "http://www.tanach.us/Tanach.xml",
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
        "members": [passage.id for passage in PASSAGES],
        "ordered": True,
        "door": "targum",
        "swipe": True,
    }


def fixture(path: Path) -> None:
    """Fetch every verse of the set from Sefaria, the Hebrew side, and save them."""
    from targum.ingest.fetch import sefaria

    saved: dict[str, dict[str, str]] = {}
    for passage in PASSAGES:
        document = sefaria.document_from_payload(
            sefaria._payload(passage.ref, "he"), passage.ref, "he"
        )
        for block in document.blocks:
            if block.ref:
                saved[block.ref] = {"he": block.text, "language": block.language or "he"}
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(saved)} verses saved to {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--write", action="store_true", help="merge into the catalogue")
    parser.add_argument("--fixture", type=Path, help="save the passages from Sefaria here")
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
    rows = [row(passage) for passage in PASSAGES]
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
