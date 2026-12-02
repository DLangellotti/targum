"""File four stories from the Talmud, in the Aramaic the Gemara tells them in, a short
passage at a time, for a reader who has started on Aramaic (targum-internal#761).

The Bavli could not be served pointed until the William Davidson Edition came onto the
shelf under `sefaria.COMMONS` (#759). These are four of the stories the Gemara tells in
its own Aramaic rather than quoting a baraita in Mishnaic Hebrew: Honi's seventy-year
sleep, Rabbi Akiva and Ben Kalba Savua's daughter, Rabbi Yochanan and Resh Lakish, and
Kamtza and Bar Kamtza. The better-known Hillel, the oven of Akhnai, Honi's rain and
Elazar ben Durdaya are baraitot, Hebrew with a few Aramaic phrases, and wait for a
Hebrew-into-Aramaic set of their own (David, 2026-12-01).

Nothing is written. A row is a range of a tractate as Sefaria numbers it, the Vocalized
Aramaic beside Steinsaltz's English, both CC-BY-NC, so a row costs nothing to fetch. Each
line a row is read with names words that are in it, and `tests/test_talmud_stories.py`
reads each one in that segment of the saved edition. The lines in Russian are drafts
until ling-ru has read them.

Some segments still carry Hebrew inside the Aramaic: a verse quoted, a line of a baraita
(Bava Metzia 84a:13). They are read as Aramaic, like the rest of the segment. A segment
that is Hebrew whole is read as Hebrew: Rabbi Yochanan's saying at Gittin 56a:5, marked
in `sefaria.HEBREW_IN_TALMUD`.

The catalogue is private data, so this runs on the machine that holds it, the same way
as `file_daniel_stories.py`. It prints what it would do unless given `--write`, and
running it twice changes nothing.

    PYTHONPATH=src python scripts/file_talmud_stories.py
    PYTHONPATH=src python scripts/file_talmud_stories.py --write

`--fixture PATH` fetches the passages from Sefaria (free) and saves every segment, both
sides, which is how `tests/fixtures/sefaria/talmud-stories.json` was made.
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
SET = "talmud-stories"

#: The English beside the Aramaic, as Sefaria titles it.
STEINSALTZ = "William Davidson Edition - English"


@dataclass(frozen=True)
class Passage:
    """One row: a range of a tractate, and the one line it is read with."""

    number: int
    #: As Sefaria takes it, so it is the row's source and the English's too.
    ref: str
    #: The passage in Hebrew, which the row's title gives after the story's name.
    citation: str
    story: str
    story_ru: str
    blurb: str
    #: The same line in Russian, quoting the same words and no others. A draft.
    russian: str
    #: The Aramaic words the line names, as (segment, word), spelled as the segment does.
    words: tuple[tuple[str, str], ...] = ()
    #: The Hebrew the line compares a word to. It is not in the passage, so it is named
    #: here, and nothing else in Hebrew letters may be quoted.
    hebrew: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return f"{SET}-{self.number}"

    @property
    def span(self) -> str:
        return self.ref.replace("-", "–")

    @property
    def title(self) -> str:
        """The story's name, and the passage after it."""
        return f"{STORY_HE[self.story]} ({self.citation})"

    @property
    def english(self) -> str:
        return f"{self.story} ({self.span})"

    @property
    def russian_name(self) -> str:
        return f"{self.story_ru} ({self.span})"


HONI, AKIVA = "Honi sleeps seventy years", "Rabbi Akiva and his wife"
YOCHANAN, KAMTZA = "Rabbi Yochanan and Resh Lakish", "Kamtza and Bar Kamtza"
HONI_RU, AKIVA_RU = "Хони спит семьдесят лет", "Рабби Акива и его жена"
YOCHANAN_RU, KAMTZA_RU = "Рабби Йоханан и Реш Лакиш", "Камца и Бар-Камца"

#: Each story's name in Hebrew, as a row's title gives it before the passage.
STORY_HE: dict[str, str] = {
    HONI: "חוני המעגל ישן שבעים שנה",
    AKIVA: "רבי עקיבא ורחל",
    YOCHANAN: "רבי יוחנן וריש לקיש",
    KAMTZA: "קמצא ובר קמצא",
}

PASSAGES: tuple[Passage, ...] = (
    Passage(
        1,
        "Taanit 23a:14-15",
        "תענית כג.",
        HONI,
        HONI_RU,
        "Honi meets a man planting a carob tree that will take seventy years to bear "
        "fruit. יוֹמָא חַד is “one day”, Hebrew יוֹם אֶחָד, and שִׁבְעִין שְׁנִין is "
        "“seventy years”, with ין where Hebrew has ים.",
        "Хони встречает человека, который сажает рожковое дерево: плодов придётся ждать "
        "семьдесят лет. יוֹמָא חַד — «однажды», на иврите יוֹם אֶחָד, а שִׁבְעִין שְׁנִין — "
        "«семьдесят лет», с ין там, где в иврите ים.",
        (
            ("Taanit 23a:15", "יוֹמָא"),
            ("Taanit 23a:15", "חַד"),
            ("Taanit 23a:15", "שִׁבְעִין"),
            ("Taanit 23a:15", "שְׁנִין"),
        ),
        ("יוֹם", "אֶחָד", "ין", "ים"),
    ),
    Passage(
        2,
        "Taanit 23a:16-17",
        "תענית כג.",
        HONI,
        HONI_RU,
        "Honi falls asleep and wakes seventy years later, and nobody believes him. נִים "
        "is “he slept”, and בַּר בְּרֵיהּ is “his son's son”. It ends on a saying: אוֹ "
        "חַבְרוּתָא אוֹ מִיתוּתָא, “company or death”.",
        "Хони засыпает и просыпается через семьдесят лет, и никто ему не верит. נִים — "
        "«он уснул», а בַּר בְּרֵיהּ — «сын его сына». В конце поговорка: אוֹ חַבְרוּתָא "
        "אוֹ מִיתוּתָא, «или товарищи, или смерть».",
        (
            ("Taanit 23a:16", "נִים"),
            ("Taanit 23a:16", "בַּר"),
            ("Taanit 23a:16", "בְּרֵיהּ"),
            ("Taanit 23a:17", "אוֹ"),
            ("Taanit 23a:17", "חַבְרוּתָא"),
            ("Taanit 23a:17", "מִיתוּתָא"),
        ),
    ),
    Passage(
        3,
        "Ketubot 62b:15-63a:1",
        "כתובות סב: – סג.",
        AKIVA,
        AKIVA_RU,
        "Akiva is a shepherd, רָעֲיָא, Hebrew רוֹעֶה. A rich man's daughter will marry "
        "him if he goes to study, and he says אִין, “yes”. He is gone תְּרֵי סְרֵי שְׁנִין, "
        "“twelve years”.",
        "Акива — пастух, רָעֲיָא, на иврите רוֹעֶה. Дочь богача выйдет за него, если он "
        "пойдёт учиться, и он отвечает אִין, «да». Его нет תְּרֵי סְרֵי שְׁנִין, «двенадцать лет».",
        (
            ("Ketubot 62b:15", "רָעֲיָא"),
            ("Ketubot 62b:15", "אִין"),
            ("Ketubot 62b:15", "תְּרֵי"),
            ("Ketubot 62b:15", "סְרֵי"),
            ("Ketubot 62b:15", "שְׁנִין"),
        ),
        ("רוֹעֶה",),
    ),
    Passage(
        4,
        "Ketubot 63a:2",
        "כתובות סג.",
        AKIVA,
        AKIVA_RU,
        "Her father comes to the great man to undo his vow, and Akiva says אֲנָא הוּא, "
        "“I am he”. The saying at the end: רְחֵילָא בָּתַר רְחֵילָא אָזְלָא, “a ewe follows a "
        "ewe”. רְחֵילָא is Hebrew רָחֵל.",
        "Её отец приходит к великому человеку, чтобы тот снял с него обет, и Акива говорит "
        "אֲנָא הוּא, «это я». Поговорка в конце: רְחֵילָא בָּתַר רְחֵילָא אָזְלָא, «овца идёт "
        "за овцой». רְחֵילָא — ивритское רָחֵל.",
        (
            ("Ketubot 63a:2", "אֲנָא"),
            ("Ketubot 63a:2", "הוּא"),
            ("Ketubot 63a:2", "רְחֵילָא"),
            ("Ketubot 63a:2", "בָּתַר"),
            ("Ketubot 63a:2", "אָזְלָא"),
        ),
        ("רָחֵל",),
    ),
    Passage(
        5,
        "Bava Metzia 84a:12-14",
        "בבא מציעא פד.",
        YOCHANAN,
        YOCHANAN_RU,
        "Rabbi Yochanan meets a bandit in the Jordan and makes him a scholar. חֵילָךְ "
        "לְאוֹרָיְיתָא is “your strength for the Torah”, and later the two of them argue "
        "over when a sword is finished.",
        "Рабби Йоханан встречает в Иордане разбойника и делает из него мудреца. חֵילָךְ "
        "לְאוֹרָיְיתָא — «твою силу — Торе», а потом они спорят о том, когда меч считается готовым.",
        (("Bava Metzia 84a:12", "חֵילָךְ"), ("Bava Metzia 84a:12", "לְאוֹרָיְיתָא")),
    ),
    Passage(
        6,
        "Bava Metzia 84a:15-18",
        "בבא מציעא פד.",
        YOCHANAN,
        YOCHANAN_RU,
        "Resh Lakish dies, and Rabbi Yochanan misses the twenty-four objections, עֶשְׂרִין "
        "וְאַרְבַּע, his friend raised to everything he said. הֵיכָא אַתְּ is “where are you”.",
        "Реш Лакиш умирает, и рабби Йоханану не хватает двадцати четырёх возражений, "
        "עֶשְׂרִין וְאַרְבַּע, которые друг выдвигал на каждое его слово. הֵיכָא אַתְּ — «где ты».",
        (
            ("Bava Metzia 84a:17", "עֶשְׂרִין"),
            ("Bava Metzia 84a:17", "וְאַרְבַּע"),
            ("Bava Metzia 84a:18", "הֵיכָא"),
            ("Bava Metzia 84a:18", "אַתְּ"),
        ),
    ),
    Passage(
        7,
        "Gittin 55b:16-56a:1",
        "גיטין נה: – נו.",
        KAMTZA,
        KAMTZA_RU,
        "A man tells his servant זִיל אַיְיתִי לִי קַמְצָא, “go bring me Kamtza”, and the "
        "servant brings his enemy, Bar Kamtza. To every offer the host says לָא, “no”.",
        "Человек велит слуге: זִיל אַיְיתִי לִי קַמְצָא, «пойди приведи мне Камцу», а слуга "
        "приводит его врага, Бар-Камцу. На каждое предложение хозяин отвечает לָא, «нет».",
        (
            ("Gittin 55b:17", "זִיל"),
            ("Gittin 55b:17", "אַיְיתִי"),
            ("Gittin 55b:17", "לִי"),
            ("Gittin 55b:17", "קַמְצָא"),
            ("Gittin 56a:1", "לָא"),
        ),
    ),
    Passage(
        8,
        "Gittin 56a:2-5",
        "גיטין נו.",
        KAMTZA,
        KAMTZA_RU,
        "Bar Kamtza goes to the emperor, קֵיסָר, and says מְרַדוּ בָּךְ יְהוּדָאֵי, “the Jews "
        "have rebelled against you”. The calf sent for the altar is the trap.",
        "Бар-Камца идёт к императору, קֵיסָר, и говорит: מְרַדוּ בָּךְ יְהוּדָאֵי, «иудеи "
        "восстали против тебя». Ловушкой становится телёнок, присланный для жертвенника.",
        (
            ("Gittin 56a:2", "קֵיסָר"),
            ("Gittin 56a:2", "מְרַדוּ"),
            ("Gittin 56a:2", "בָּךְ"),
            ("Gittin 56a:2", "יְהוּדָאֵי"),
        ),
    ),
)

#: The set's name and line.
TITLE = "ארבעה סיפורים מן הגמרא"
ENGLISH = "Four stories from the Talmud"
RUSSIAN = "Четыре рассказа из Талмуда"
BLURB = (
    "Honi's long sleep, Rabbi Akiva and his wife, Rabbi Yochanan and Resh Lakish, and "
    "Kamtza and Bar Kamtza, in the Talmud's own Aramaic, a short passage at a time. Best "
    "read after Three stories from Daniel."
)
BLURB_RU = (
    "Долгий сон Хони, рабби Акива и его жена, рабби Йоханан и Реш Лакиш, Камца и "
    "Бар-Камца на арамейском языке самого Талмуда, по короткому отрывку. Лучше читать "
    "после «Трёх рассказов из книги Даниэля»."
)

#: Who made each side, and under what. The Koren Noé Talmud is the print edition the
#: William Davidson Edition is digitised from.
EDITION = {
    "licence": "CC-BY-NC",
    "credit": "William Davidson Edition, Koren Noé Talmud, via Sefaria",
    "licence_url": "https://creativecommons.org/licenses/by-nc/4.0/",
}
TRANSLATION = {
    "name": STEINSALTZ,
    "note": "Rabbi Adin Even-Israel Steinsaltz's English: the Aramaic word for word, "
    "with his explanation around it.",
    "notes": {
        "ru": "Английский перевод рабби Адина Эвен-Исраэля Штайнзальца: арамейский текст "
        "слово в слово, с его пояснениями вокруг."
    },
    "publisher": "Koren Publishers, via Sefaria",
    "licence": "CC-BY-NC",
}


def row(passage: Passage) -> dict[str, Any]:
    """A catalogue row for one passage."""
    return {
        "id": passage.id,
        "title": passage.title,
        "english": passage.english,
        "author": "תלמוד בבלי",
        "language": "arc",
        "source": f"sefaria:arc:{passage.ref}",
        "blurb": passage.blurb,
        "named": {"ru": passage.russian_name},
        "blurbs": {"ru": passage.russian},
        "tags": ["judaica"],
        "kind": "prose",
        "register": "",
        "translations": [{**TRANSLATION, "source": f"sefaria:en:{passage.ref}"}],
        **EDITION,
    }


def collection() -> dict[str, Any]:
    """The set, in reading order, behind the Aramaic door."""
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
    """Fetch every segment of the set from Sefaria, both sides, and save them."""
    from targum.ingest.fetch import sefaria

    saved: dict[str, dict[str, str]] = {}
    for passage in PASSAGES:
        for language in ("arc", "en"):
            document = sefaria.document_from_payload(
                sefaria._payload(passage.ref, language), passage.ref, language
            )
            for block in document.blocks:
                if block.ref:
                    saved.setdefault(block.ref, {})[language] = block.text
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(saved)} segments saved to {path}")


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
    group = collection()
    at = next((n for n, g in enumerate(groups) if g.get("id") == group["id"]), None)
    if at is None:
        groups.append(group)
    else:
        groups[at] = {**groups[at], **group}
    loaded["collections"] = groups
    write_atomic(path, json.dumps(loaded, ensure_ascii=False, indent=2) + "\n")
    print(f"Merged {len(rows)} rows and the set into {path}.")


if __name__ == "__main__":
    main()
