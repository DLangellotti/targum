"""File four more stories from the Talmud, the ones it quotes in the Hebrew of the
Mishnah, a short passage at a time, for a reader who has read the first four
(targum-internal#771).

Honi's rain, Elazar ben Durdaya, Hillel and the convert and the oven of Akhnai are the
best known stories in the Bavli, and the Gemara quotes most of each as a baraita, in
Mishnaic Hebrew, turning to Aramaic where it tells or asks something of its own. They
were left out of the first set for that (David, 2026-12-01: "Both, Aramaic set first").

A segment is Hebrew or Aramaic whole, as `sefaria.HEBREW_IN_TALMUD` marks it: Hebrew
where it is Hebrew but for a formula word or two, Aramaic where an Aramaic sentence is in
it. A Hebrew segment is read as Hebrew and its words are saved to the Hebrew list; an
Aramaic one is read by the Aramaic table and saved to the Aramaic list. The order runs
from the all-Hebrew Honi to Akhnai, which ends in Aramaic.

Nothing is written. A row is a range of a tractate as Sefaria numbers it, the Vocalized
Aramaic edition beside Steinsaltz's English, both CC-BY-NC. Each line a row is read with
names words that are in it, and `tests/test_talmud_baraita.py` reads each one in that
segment of the saved edition. The lines in Russian are drafts until ling-ru has read them.

    PYTHONPATH=src python scripts/file_talmud_baraita.py
    PYTHONPATH=src python scripts/file_talmud_baraita.py --write

`--fixture PATH` fetches the passages from Sefaria (free) and saves every segment, both
sides, which is how `tests/fixtures/sefaria/talmud-baraita.json` was made.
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
SET = "talmud-baraita"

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
    #: The words the line names, as (segment, word), spelled as the segment does: Hebrew
    #: in a Hebrew segment and Aramaic in an Aramaic one.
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


HONI, ELAZAR = "Honi's rain", "Elazar ben Durdaya"
HILLEL, AKHNAI = "Hillel and the convert", "The oven of Akhnai"
HONI_RU, ELAZAR_RU = "Хони и дождь", "Элазар бен Дурдая"
HILLEL_RU, AKHNAI_RU = "Гилель и прозелит", "Печь Ахная"

#: Each story's name in Hebrew, as a row's title gives it before the passage.
STORY_HE: dict[str, str] = {
    HONI: "חוני המעגל והגשם",
    ELAZAR: "אלעזר בן דורדיא",
    HILLEL: "הלל והגר",
    AKHNAI: "תנורו של עכנאי",
}

PASSAGES: tuple[Passage, ...] = (
    Passage(
        1,
        "Taanit 23a:4-5",
        "תענית כג.",
        HONI,
        HONI_RU,
        "No rain has come by the end of Adar, so they send for Honi. The whole story is "
        "in the Hebrew of the Mishnah: גְּשָׁמִים is “rain”, and עָג עוּגָה is “he drew a "
        "circle”.",
        "К концу месяца адар дождя всё нет, и за Хони посылают. Весь рассказ на иврите "
        "Мишны: גְּשָׁמִים — «дождь», а עָג עוּגָה — «он начертил круг».",
        (
            ("Taanit 23a:4", "גְּשָׁמִים"),
            ("Taanit 23a:4", "עָג"),
            ("Taanit 23a:4", "עוּגָה"),
        ),
    ),
    Passage(
        2,
        "Taanit 23a:6-8",
        "תענית כג.",
        HONI,
        HONI_RU,
        "First the rain pours, too hard. Honi asks for גִּשְׁמֵי רָצוֹן, “rains of "
        "goodwill”, and they fall כְּתִיקְנָן, “as they should”, until the people have to "
        "climb the Temple Mount.",
        "Сначала дождь льёт слишком сильно. Хони просит גִּשְׁמֵי רָצוֹן, «дождей "
        "благоволения», и они идут כְּתִיקְנָן, «как положено», пока народу не приходится "
        "подняться на Храмовую гору.",
        (
            ("Taanit 23a:7", "גִּשְׁמֵי"),
            ("Taanit 23a:7", "רָצוֹן"),
            ("Taanit 23a:7", "כְּתִיקְנָן"),
        ),
    ),
    Passage(
        3,
        "Taanit 23a:9-10",
        "תענית כג.",
        HONI,
        HONI_RU,
        "Shimon ben Shetach tells Honi that anyone else would have been put under a ban. "
        "Honi is like a son who says אַבָּא, “father”, and is given what he asks for, "
        "even אֱגוֹזִים, “nuts”.",
        "Шимон бен Шетах говорит Хони, что любого другого он бы отлучил. Хони похож на "
        "сына, который говорит אַבָּא, «папа», и получает всё, что просит, даже אֱגוֹזִים, "
        "«орехи».",
        (("Taanit 23a:10", "אַבָּא"), ("Taanit 23a:10", "אֱגוֹזִים")),
    ),
    Passage(
        4,
        "Avodah Zarah 17a:12-14",
        "עבודה זרה יז.",
        ELAZAR,
        ELAZAR_RU,
        "Elazar ben Durdaya has spent his life with prostitutes, and one of them tells him "
        "he can never come back. He asks the mountains and the hills, הָרִים וּגְבָעוֹת: "
        "בַּקְּשׁוּ עָלַי רַחֲמִים, “ask for mercy for me”.",
        "Элазар бен Дурдая провёл жизнь с блудницами, и одна из них говорит ему, что "
        "пути назад у него нет. Он просит горы и холмы, הָרִים וּגְבָעוֹת: בַּקְּשׁוּ עָלַי "
        "רַחֲמִים, «просите за меня милости».",
        (
            ("Avodah Zarah 17a:13", "הָרִים"),
            ("Avodah Zarah 17a:13", "וּגְבָעוֹת"),
            ("Avodah Zarah 17a:13", "בַּקְּשׁוּ"),
            ("Avodah Zarah 17a:13", "עָלַי"),
            ("Avodah Zarah 17a:13", "רַחֲמִים"),
        ),
    ),
    Passage(
        5,
        "Avodah Zarah 17a:15-16",
        "עבודה זרה יז.",
        ELAZAR,
        ELAZAR_RU,
        "Elazar weeps until he dies, and a voice from heaven, בַּת קוֹל, says he has a "
        "place in the world to come. Rabbi weeps too: some earn their world בְּשָׁעָה "
        "אַחַת, “in one hour”.",
        "Элазар плачет, пока не умирает, и голос с небес, בַּת קוֹל, говорит, что ему "
        "уготован будущий мир. Рабби тоже плачет: иные обретают свой мир בְּשָׁעָה אַחַת, "
        "«за один час».",
        (
            ("Avodah Zarah 17a:15", "בַּת"),
            ("Avodah Zarah 17a:15", "קוֹל"),
            ("Avodah Zarah 17a:16", "בְּשָׁעָה"),
            ("Avodah Zarah 17a:16", "אַחַת"),
        ),
    ),
    Passage(
        6,
        "Shabbat 31a:5",
        "שבת לא.",
        HILLEL,
        HILLEL_RU,
        "A man who wants to convert will accept only the written Torah. Shammai sends him "
        "away and Hillel takes him in. The story starts in Hebrew, and Hillel's first "
        "lesson is told in Aramaic: יוֹמָא קַמָּא is “the first day”.",
        "Человек, который хочет принять иудаизм, признаёт только Письменную Тору. Шаммай "
        "прогоняет его, а Гилель принимает. Рассказ начинается на иврите, а первый урок "
        "Гилеля рассказан по-арамейски: יוֹמָא קַמָּא — «в первый день».",
        (("Shabbat 31a:5", "יוֹמָא"), ("Shabbat 31a:5", "קַמָּא")),
    ),
    Passage(
        7,
        "Shabbat 31a:6",
        "שבת לא.",
        HILLEL,
        HILLEL_RU,
        "Another man wants the whole Torah while he stands on one foot. Hillel answers in "
        "Aramaic: דַּעֲלָךְ סְנֵי לְחַבְרָךְ לָא תַּעֲבֵיד, “what is hateful to you, do "
        "not do to your friend”. Then זִיל גְּמוֹר, “go and learn”.",
        "Другой хочет выучить всю Тору, стоя на одной ноге. Гилель отвечает по-арамейски: "
        "דַּעֲלָךְ סְנֵי לְחַבְרָךְ לָא תַּעֲבֵיד, «что ненавистно тебе, не делай ближнему». "
        "А потом: זִיל גְּמוֹר, «иди и учи».",
        (
            ("Shabbat 31a:6", "דַּעֲלָךְ"),
            ("Shabbat 31a:6", "סְנֵי"),
            ("Shabbat 31a:6", "לְחַבְרָךְ"),
            ("Shabbat 31a:6", "לָא"),
            ("Shabbat 31a:6", "תַּעֲבֵיד"),
            ("Shabbat 31a:6", "זִיל"),
            ("Shabbat 31a:6", "גְּמוֹר"),
        ),
    ),
    Passage(
        8,
        "Shabbat 31a:7-9",
        "שבת לא.",
        HILLEL,
        HILLEL_RU,
        "A third man wants to convert so that he can be high priest, כֹּהֵן גָּדוֹל. "
        "Hillel sends him to study, and he reads וְהַזָּר הַקָּרֵב יוּמָת, “the outsider "
        "who comes near shall die”, and works it out for himself.",
        "Третий хочет принять иудаизм, чтобы стать первосвященником, כֹּהֵן גָּדוֹל. Гилель "
        "отправляет его учиться, и тот читает וְהַזָּר הַקָּרֵב יוּמָת, «посторонний, "
        "который приблизится, будет предан смерти», и сам всё понимает.",
        (
            ("Shabbat 31a:7", "כֹּהֵן"),
            ("Shabbat 31a:7", "גָּדוֹל"),
            ("Shabbat 31a:8", "וְהַזָּר"),
            ("Shabbat 31a:8", "הַקָּרֵב"),
            ("Shabbat 31a:8", "יוּמָת"),
        ),
    ),
    Passage(
        9,
        "Bava Metzia 59a:12-59b:3",
        "בבא מציעא נט. – נט:",
        AKHNAI,
        AKHNAI_RU,
        "Rabbi Eliezer stands alone against the sages over an oven. He says אִם הֲלָכָה "
        "כְּמוֹתִי, “if the law is as I say”, and a carob tree, חָרוּב, moves from its "
        "place. The sages are not moved.",
        "Рабби Элиэзер один против всех мудрецов в споре о печи. Он говорит: אִם הֲלָכָה "
        "כְּמוֹתִי, «если закон по-моему», и рожковое дерево, חָרוּב, сходит с места. "
        "Мудрецов это не убеждает.",
        (
            ("Bava Metzia 59b:2", "אִם"),
            ("Bava Metzia 59b:2", "הֲלָכָה"),
            ("Bava Metzia 59b:2", "כְּמוֹתִי"),
            ("Bava Metzia 59b:2", "חָרוּב"),
        ),
    ),
    Passage(
        10,
        "Bava Metzia 59b:4-5",
        "בבא מציעא נט:",
        AKHNAI,
        AKHNAI_RU,
        "A voice from heaven sides with Rabbi Eliezer, and Rabbi Yehoshua answers לֹא "
        "בַשָּׁמַיִם הִיא, “it is not in heaven”. Asked in Aramaic what God did then, Elijah "
        "says קָא חָיֵיךְ, “He was smiling”.",
        "Голос с небес встаёт на сторону рабби Элиэзера, а рабби Йеошуа отвечает: לֹא "
        "בַשָּׁמַיִם הִיא, «не на небесах она». Когда Элиягу спрашивают по-арамейски, что "
        "делал тогда Всевышний, он отвечает: קָא חָיֵיךְ, «улыбался».",
        (
            ("Bava Metzia 59b:5", "לֹא"),
            ("Bava Metzia 59b:5", "בַשָּׁמַיִם"),
            ("Bava Metzia 59b:5", "הִיא"),
            ("Bava Metzia 59b:5", "קָא"),
            ("Bava Metzia 59b:5", "חָיֵיךְ"),
        ),
    ),
    Passage(
        11,
        "Bava Metzia 59b:6-7",
        "בבא מציעא נט:",
        AKHNAI,
        AKHNAI_RU,
        "The sages burn everything Rabbi Eliezer declared pure and put him under a ban. "
        "Rabbi Akiva goes to tell him, dressed in black, שְׁחוֹרִים, and sits אַרְבַּע "
        "אַמּוֹת, “four cubits”, away.",
        "Мудрецы сжигают всё, что рабби Элиэзер признал чистым, и отлучают его. Рабби "
        "Акива идёт сказать ему об этом, одетый в чёрное, שְׁחוֹרִים, и садится в אַרְבַּע "
        "אַמּוֹת, «четырёх локтях», от него.",
        (
            ("Bava Metzia 59b:7", "שְׁחוֹרִים"),
            ("Bava Metzia 59b:7", "אַרְבַּע"),
            ("Bava Metzia 59b:7", "אַמּוֹת"),
        ),
    ),
    Passage(
        12,
        "Bava Metzia 59b:8-9",
        "בבא מציעא נט:",
        AKHNAI,
        AKHNAI_RU,
        "Wherever Rabbi Eliezer looks, things burn. At sea a wave, נַחְשׁוֹל, rises to "
        "drown Rabban Gamliel, who prays that he acted לִכְבוֹדְךָ, “for Your honour”, "
        "and the sea goes still.",
        "Куда бы ни взглянул рабби Элиэзер, всё сгорает. В море поднимается волна, "
        "נַחְשׁוֹל, чтобы потопить рабана Гамлиэля, и он молится, что поступил так "
        "לִכְבוֹדְךָ, «ради Твоей славы», и море стихает.",
        (("Bava Metzia 59b:9", "נַחְשׁוֹל"), ("Bava Metzia 59b:9", "לִכְבוֹדְךָ")),
    ),
    Passage(
        13,
        "Bava Metzia 59b:10-11",
        "בבא מציעא נט:",
        AKHNAI,
        AKHNAI_RU,
        "Imma Shalom keeps her husband from falling on his face in prayer, until the day "
        "she does not. The end is told in Aramaic: דְּבֵיתְהוּ is “his wife”, and "
        "אֲחָתֵיהּ “his sister”.",
        "Има Шалом не даёт мужу падать ниц в молитве, пока однажды не упускает этого. "
        "Конец рассказан по-арамейски: דְּבֵיתְהוּ — «его жена», а אֲחָתֵיהּ — «его сестра».",
        (("Bava Metzia 59b:10", "דְּבֵיתְהוּ"), ("Bava Metzia 59b:10", "אֲחָתֵיהּ")),
    ),
)

#: The set's name and line.
TITLE = "עוד ארבעה סיפורים מן הגמרא"
ENGLISH = "Four more stories from the Talmud"
RUSSIAN = "Ещё четыре рассказа из Талмуда"
BLURB = (
    "Honi's rain, Elazar ben Durdaya, Hillel and the convert, and the oven of Akhnai. "
    "The Talmud quotes most of each in the Hebrew of the Mishnah and tells the rest in "
    "Aramaic, and each word is saved in its own language. Best read after Four stories "
    "from the Talmud."
)
BLURB_RU = (
    "Хони и дождь, Элазар бен Дурдая, Гилель и прозелит, печь Ахная. Большую часть "
    "каждого рассказа Талмуд приводит на иврите Мишны, а остальное рассказывает "
    "по-арамейски, и каждое слово сохраняется на своём языке. Лучше читать после «Четырёх "
    "рассказов из Талмуда»."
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
    """The set, in reading order, behind the Aramaic door, after `talmud-stories`."""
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
