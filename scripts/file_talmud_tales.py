"""File more stories from the Talmud in its own Aramaic, a short passage at a time: the fall
of Jerusalem, and tales of the sages (the Aramaic shelf's B2+ floor, 2026-12-03).

`file_talmud_stories.py` filed four stories the Gemara tells in Aramaic and ends on
Kamtza and Bar Kamtza. The first set here goes on from where that leaves off, Gittin 56a
to 56b: the siege, the hunger in the city and Martha bat Boethus, and Rabban Yochanan ben
Zakkai carried out in a coffin to ask Vespasian for Yavneh. Nakdimon ben Gurion is one of
its three rich men. The second is the sages: Rabbi Shimon bar Yochai in the cave, Honi's
grandson Abba Hilkiah, Rabbi Hanina ben Dosa, Rabbi Yochanan at the sickbed, and the day
Rabbi Yehuda HaNasi died. Each is Aramaic-led: the Gemara telling, with a verse or a
saying in Hebrew inside it. Hillel on the roof (Yoma 35b) and Nakdimon's rain (Taanit
19b-20a) are baraitot, Mishnaic Hebrew from end to end, and are left for a set like
`file_talmud_baraita.py`.

Nothing is written. A row is a range of a tractate as Sefaria numbers it, the Vocalized
Aramaic beside Steinsaltz's English, both CC-BY-NC (the William Davidson Edition, served
through `sefaria.COMMONS`), so a row costs nothing to fetch. Each line a row is read with
names words that are in it, and `tests/test_talmud_tales.py` reads each one in that
segment of the saved edition. The lines in Russian are drafts until ling-ru has read them.

A segment Sefaria breaks across two amudim comes back as one, under its first number:
`Gittin 56a:18-56b:2` is 56a:18, with 56b:1 inside it, and 56b:2.

The catalogue is private data, so this runs on the machine that holds it. It prints what
it would do unless given `--write`, and running it twice changes nothing.

    PYTHONPATH=src python scripts/file_talmud_tales.py
    PYTHONPATH=src python scripts/file_talmud_tales.py --write

`--fixture PATH` fetches the passages from Sefaria (free) and saves every segment, both
sides, which is how `tests/fixtures/sefaria/talmud-tales.json` was made.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

#: The two sets' ids in the catalogue file.
CHURBAN, SAGES = "talmud-churban", "talmud-sages"

#: The English beside the Aramaic, as Sefaria titles it.
STEINSALTZ = "William Davidson Edition - English"


@dataclass(frozen=True)
class Passage:
    """One row: a range of a tractate, and the one line it is read with."""

    group: str
    number: int
    #: As Sefaria takes it, so it is the row's source and the English's too.
    ref: str
    #: The passage in Hebrew, which the row's title gives after the story's name.
    citation: str
    story: str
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
        return f"{self.group}-{self.number}"

    @property
    def span(self) -> str:
        return self.ref.replace("-", "–")

    @property
    def title(self) -> str:
        """The story's name, and the passage after it."""
        return f"{STORIES[self.story][1]} ({self.citation})"

    @property
    def english(self) -> str:
        return f"{self.story} ({self.span})"

    @property
    def russian_name(self) -> str:
        return f"{STORIES[self.story][0]} ({self.span})"


#: Each story: its name in English, in Russian (a draft) and in Hebrew.
STORIES: dict[str, tuple[str, str]] = {
    "The siege of Jerusalem": ("Осада Иерусалима", "המצור על ירושלים"),
    "Martha bat Boethus": ("Марта бат Бойтус", "מרתא בת בייתוס"),
    "Rabban Yochanan ben Zakkai and Vespasian": (
        "Рабан Йоханан бен Закай и Веспасиан",
        "רבן יוחנן בן זכאי ואספסיינוס",
    ),
    "Rabbi Shimon bar Yochai in the cave": (
        "Рабби Шимон бар Йохай в пещере",
        "רבי שמעון בר יוחאי במערה",
    ),
    "Abba Hilkiah, Honi's grandson": ("Абба Хилкия, внук Хони", "אבא חלקיה נכד חוני המעגל"),
    "Rabbi Hanina ben Dosa": ("Рабби Ханина бен Доса", "רבי חנינא בן דוסא"),
    "Rabbi Yochanan visits the sick": ("Рабби Йоханан навещает больных", "רבי יוחנן מבקר חולים"),
    "The death of Rabbi Yehuda HaNasi": ("Смерть рабби Йеуды ха-Наси", "פטירת רבי"),
}

S_T = "where Hebrew has ש, Aramaic often has ת."
S_T_RU = "где в иврите ש, в арамейском часто ת."

PASSAGES: tuple[Passage, ...] = (
    Passage(
        CHURBAN,
        1,
        "Gittin 56a:8-10",
        "גיטין נו.",
        "The siege of Jerusalem",
        "Vespasian besieges Jerusalem, three rich men, Nakdimon ben Gurion among them, offer "
        "to feed the city for years, and the zealots burn the stores. תְּלָת שְׁנֵי is "
        f"“three years”, Hebrew שָׁלֹשׁ שָׁנִים: {S_T} The rabbis want שְׁלָמָא, “peace”, and "
        "the zealots קְרָבָא, “battle”.",
        "Веспасиан осаждает Иерусалим, три богача, среди них Накдимон бен Гурион, готовы "
        "кормить город годами, а зелоты сжигают запасы. תְּלָת שְׁנֵי — «три года», на иврите "
        f"שָׁלֹשׁ שָׁנִים: {S_T_RU} Мудрецы хотят שְׁלָמָא, «мира», а зелоты — קְרָבָא, «битвы».",
        (
            ("Gittin 56a:8", "תְּלָת"),
            ("Gittin 56a:8", "שְׁנֵי"),
            ("Gittin 56a:10", "שְׁלָמָא"),
            ("Gittin 56a:10", "קְרָבָא"),
        ),
        ("שָׁלֹשׁ", "שָׁנִים"),
    ),
    Passage(
        CHURBAN,
        2,
        "Gittin 56a:11-14",
        "גיטין נו.",
        "Martha bat Boethus",
        "The richest woman in Jerusalem sends her servant for flour, and every time it is "
        "sold before he gets there. סְמִידָא is “fine flour”, and each time he comes back "
        "with לֵיכָּא, “there is none”, and אִיכָּא, “there is”, something coarser.",
        "Самая богатая женщина Иерусалима посылает слугу за мукой, и каждый раз её "
        "раскупают до его прихода. סְמִידָא — «тонкая мука», и каждый раз он возвращается с "
        "לֵיכָּא, «нет», и אִיכָּא, «есть» — что-то погрубее.",
        (
            ("Gittin 56a:11", "סְמִידָא"),
            ("Gittin 56a:11", "לֵיכָּא"),
            ("Gittin 56a:11", "אִיכָּא"),
        ),
    ),
    Passage(
        CHURBAN,
        3,
        "Gittin 56a:15-17",
        "גיטין נו.",
        "Rabban Yochanan ben Zakkai and Vespasian",
        "Rabban Yochanan ben Zakkai asks his nephew, the zealots' leader, how to get out, and "
        "is carried from the city in a coffin. עַד אֵימַת is “how long”, and בְּכַפְנָא is "
        "“by hunger”: the zealots are killing the city with it.",
        "Рабан Йоханан бен Закай спрашивает племянника, главу зелотов, как ему выбраться, и "
        "его выносят из города в гробу. עַד אֵימַת — «до каких пор», а בְּכַפְנָא — «голодом»: "
        "им зелоты убивают город.",
        (
            ("Gittin 56a:15", "עַד"),
            ("Gittin 56a:15", "אֵימַת"),
            ("Gittin 56a:15", "בְּכַפְנָא"),
        ),
    ),
    Passage(
        CHURBAN,
        4,
        "Gittin 56a:18-56b:2",
        "גיטין נו. – נו:",
        "Rabban Yochanan ben Zakkai and Vespasian",
        "Out of the city, he greets Vespasian as king, and the general asks why he came only "
        "now. שְׁלָמָא עֲלָךְ מַלְכָּא is “peace be upon you, king”, and Vespasian answers "
        "לָאו מַלְכָּא אֲנָא, “I am not the king”.",
        "Выбравшись из города, он приветствует Веспасиана как царя, а полководец спрашивает, "
        "почему он пришёл только теперь. שְׁלָמָא עֲלָךְ מַלְכָּא — «мир тебе, царь», а "
        "Веспасиан отвечает: לָאו מַלְכָּא אֲנָא, «я не царь».",
        (
            ("Gittin 56a:18", "שְׁלָמָא"),
            ("Gittin 56a:18", "עֲלָךְ"),
            ("Gittin 56a:18", "מַלְכָּא"),
            ("Gittin 56a:18", "לָאו"),
            ("Gittin 56a:18", "אֲנָא"),
        ),
    ),
    Passage(
        CHURBAN,
        5,
        "Gittin 56b:3-6",
        "גיטין נו:",
        "Rabban Yochanan ben Zakkai and Vespasian",
        "A messenger brings word from Rome, and Vespasian offers a gift: Rabban Yochanan asks "
        "for Yavneh and its sages. The messenger says דְּמִית לֵיהּ קֵיסָר, “the emperor is "
        "dead”, and Vespasian says מֵיזָל אָזֵילְנָא, “I am going”.",
        "Гонец приносит весть из Рима, и Веспасиан предлагает дар: рабан Йоханан просит "
        "Явне и её мудрецов. Гонец говорит: דְּמִית לֵיהּ קֵיסָר, «император умер», а "
        "Веспасиан: מֵיזָל אָזֵילְנָא, «я ухожу».",
        (
            ("Gittin 56b:3", "דְּמִית"),
            ("Gittin 56b:3", "לֵיהּ"),
            ("Gittin 56b:3", "קֵיסָר"),
            ("Gittin 56b:5", "מֵיזָל"),
            ("Gittin 56b:5", "אָזֵילְנָא"),
        ),
    ),
    Passage(
        SAGES,
        1,
        "Shabbat 33b:5-7",
        "שבת לג:",
        "Rabbi Shimon bar Yochai in the cave",
        "Sentenced to death for speaking against Rome, Rabbi Shimon and his son hide in a cave "
        "for twelve years, fed by a carob tree and a spring. בִּמְעָרְתָּא is “in the cave”, "
        "Hebrew בַּמְּעָרָה, and חָרוּבָא וְעֵינָא דְמַיָּא are “a carob tree and a spring of "
        "water”.",
        "Приговорённые к смерти за слова против Рима, рабби Шимон и его сын двенадцать лет "
        "прячутся в пещере, где их кормят рожковое дерево и источник. בִּמְעָרְתָּא — «в "
        "пещере», на иврите בַּמְּעָרָה, а חָרוּבָא וְעֵינָא דְמַיָּא — «рожковое дерево и "
        "источник воды».",
        (
            ("Shabbat 33b:6", "בִּמְעָרְתָּא"),
            ("Shabbat 33b:6", "חָרוּבָא"),
            ("Shabbat 33b:6", "וְעֵינָא"),
            ("Shabbat 33b:6", "דְמַיָּא"),
        ),
        ("בַּמְּעָרָה",),
    ),
    Passage(
        SAGES,
        2,
        "Shabbat 33b:8-10",
        "שבת לג:",
        "Rabbi Shimon bar Yochai in the cave",
        "They come out on a Friday evening and see an old man running with myrtle for the "
        "Sabbath, and Rabbi Pinchas ben Yair weeps over his son-in-law's wounds. תְּרֵי "
        "מַדָּאנֵי אָסָא are “two bundles of myrtle”, and the old man says they are לִכְבוֹד "
        "שַׁבָּת, “in honour of the Sabbath”, in Hebrew.",
        "Они выходят в пятницу вечером и видят старика, который бежит с миртом к субботе, а "
        "рабби Пинхас бен Яир плачет над ранами зятя. תְּרֵי מַדָּאנֵי אָסָא — «два пучка "
        "мирта», и старик говорит, что они לִכְבוֹד שַׁבָּת, «в честь субботы», на иврите.",
        (
            ("Shabbat 33b:8", "תְּרֵי"),
            ("Shabbat 33b:8", "מַדָּאנֵי"),
            ("Shabbat 33b:8", "אָסָא"),
            ("Shabbat 33b:8", "לִכְבוֹד"),
            ("Shabbat 33b:8", "שַׁבָּת"),
        ),
    ),
    Passage(
        SAGES,
        3,
        "Taanit 23a:18-23b:2",
        "תענית כג. – כג:",
        "Abba Hilkiah, Honi's grandson",
        "The rabbis send two scholars to ask Honi's grandson for rain, and find him hoeing a "
        "field; he goes up to the roof with his wife to pray. מִיטְרָא is “rain”, Hebrew "
        "מָטָר, and לְאִיגָּרָא is “to the roof”, Hebrew לַגַּג.",
        "Мудрецы посылают двух учёных просить внука Хони о дожде и находят его на мотыжении "
        "поля; он поднимается с женой на крышу молиться. מִיטְרָא — «дождь», на иврите מָטָר, "
        "а לְאִיגָּרָא — «на крышу», на иврите לַגַּג.",
        (("Taanit 23a:18", "מִיטְרָא"), ("Taanit 23b:2", "לְאִיגָּרָא")),
        ("מָטָר", "לַגַּג"),
    ),
    Passage(
        SAGES,
        4,
        "Taanit 23b:3-7",
        "תענית כג:",
        "Abba Hilkiah, Honi's grandson",
        "The scholars ask why he did each strange thing on the way, and he answers every one. "
        "מַאי טַעְמָא is “what is the reason”, and the clouds rose first over the corner where "
        "דְּבֵיתְהוּ, “his wife”, stood.",
        "Учёные спрашивают, почему он делал в дороге каждую странную вещь, и он отвечает на "
        "все вопросы. מַאי טַעְמָא — «по какой причине», а тучи сначала поднялись над тем "
        "углом, где стояла דְּבֵיתְהוּ, «его жена».",
        (
            ("Taanit 23b:3", "מַאי"),
            ("Taanit 23b:3", "טַעְמָא"),
            ("Taanit 23b:7", "דְּבֵיתְהוּ"),
        ),
    ),
    Passage(
        SAGES,
        5,
        "Taanit 24b:14-25a:4",
        "תענית כד: – כה.",
        "Rabbi Hanina ben Dosa",
        "Rabbi Hanina ben Dosa is so poor that his wife heats the empty oven every Friday so "
        "the neighbours will not know, and a miracle fills it with bread. תַּנּוּרָא is “the "
        "oven”, Hebrew תַּנּוּר, לַחְמָא is “bread”, and from heaven comes כַּרְעָא "
        "דְּפָתוּרָא דְּדַהֲבָא, “a leg of a golden table”.",
        "Рабби Ханина бен Доса так беден, что жена каждую пятницу топит пустую печь, чтобы "
        "соседи не узнали, и чудо наполняет её хлебом. תַּנּוּרָא — «печь», на иврите תַּנּוּר, "
        "לַחְמָא — «хлеб», а с неба приходит כַּרְעָא דְּפָתוּרָא דְּדַהֲבָא, «ножка "
        "золотого стола».",
        (
            ("Taanit 24b:14", "תַּנּוּרָא"),
            ("Taanit 25a:2", "לַחְמָא"),
            ("Taanit 25a:3", "כַּרְעָא"),
            ("Taanit 25a:3", "דְּפָתוּרָא"),
            ("Taanit 25a:3", "דְּדַהֲבָא"),
        ),
        ("תַּנּוּר",),
    ),
    Passage(
        SAGES,
        6,
        "Taanit 25a:5-7",
        "תענית כה.",
        "Rabbi Hanina ben Dosa",
        "His daughter lights the Sabbath lamp with vinegar and it burns all day, his goats "
        "come home with bears on their horns, and a neighbour's beams grow long enough. "
        "עִיזֵּי are “goats”, Hebrew עִזִּים, דּוּבֵּי “bears”, Hebrew דֻּבִּים, and כְּשׁוּרֵי "
        "“beams”.",
        "Его дочь зажигает субботний светильник уксусом, и он горит весь день, его козы "
        "приводят домой медведей на рогах, а балки соседки вырастают до нужной длины. "
        "עִיזֵּי — «козы», на иврите עִזִּים, דּוּבֵּי — «медведи», на иврите דֻּבִּים, а "
        "כְּשׁוּרֵי — «балки».",
        (
            ("Taanit 25a:6", "עִיזֵּי"),
            ("Taanit 25a:6", "דּוּבֵּי"),
            ("Taanit 25a:7", "כְּשׁוּרֵי"),
        ),
        ("עִזִּים", "דֻּבִּים"),
    ),
    Passage(
        SAGES,
        7,
        "Berakhot 5b:10-16",
        "ברכות ה:",
        "Rabbi Yochanan visits the sick",
        "Rabbi Yochanan visits a sick student, falls ill himself and is visited by Rabbi "
        "Hanina, and weeps with Rabbi Elazar in a dark room. חֲלַשׁ is “he fell ill”, and each "
        "visit ends הַב לִי יְדָךְ, “give me your hand”.",
        "Рабби Йоханан навещает больного ученика, сам заболевает, и его навещает рабби "
        "Ханина, а с рабби Элазаром они плачут вместе в тёмной комнате. חֲלַשׁ — «заболел», а "
        "каждый визит кончается словами הַב לִי יְדָךְ, «дай мне руку».",
        (
            ("Berakhot 5b:10", "חֲלַשׁ"),
            ("Berakhot 5b:10", "הַב"),
            ("Berakhot 5b:10", "לִי"),
            ("Berakhot 5b:10", "יְדָךְ"),
        ),
    ),
    Passage(
        SAGES,
        8,
        "Ketubot 104a:2-5",
        "כתובות קד.",
        "The death of Rabbi Yehuda HaNasi",
        "On the day Rabbi Yehuda HaNasi dies, the rabbis pray without stopping, until his "
        "maidservant throws a jar from the roof. כּוּזָא is “a jar”, Hebrew כַּד, she throws it "
        "מֵאִיגָּרָא, “from the roof”, and נָח נַפְשֵׁיהּ is “his soul rested”: he has died.",
        "В день смерти рабби Йеуды ха-Наси мудрецы молятся не переставая, пока его служанка "
        "не бросает с крыши кувшин. כּוּזָא — «кувшин», на иврите כַּד, она бросает его "
        "מֵאִיגָּרָא, «с крыши», а נָח נַפְשֵׁיהּ — «упокоилась его душа»: он умер.",
        (
            ("Ketubot 104a:4", "כּוּזָא"),
            ("Ketubot 104a:4", "מֵאִיגָּרָא"),
            ("Ketubot 104a:5", "נָח"),
            ("Ketubot 104a:5", "נַפְשֵׁיהּ"),
        ),
        ("כַּד",),
    ),
)


@dataclass(frozen=True)
class Group:
    """One set, in the order it is read."""

    id: str
    title: str
    english: str
    russian: str
    blurb: str
    blurb_ru: str

    @property
    def passages(self) -> tuple[Passage, ...]:
        return tuple(p for p in PASSAGES if p.group == self.id)


GROUPS: tuple[Group, ...] = (
    Group(
        CHURBAN,
        "חורבן ירושלים",
        "The fall of Jerusalem",
        "Падение Иерусалима",
        "The siege of Jerusalem in the Talmud's own Aramaic, from where Kamtza and Bar Kamtza "
        "leaves off: the hunger in the city, Martha bat Boethus, and Rabban Yochanan ben "
        "Zakkai's escape to Vespasian. Best read after Four stories from the Talmud.",
        "Осада Иерусалима на арамейском языке самого Талмуда, с того места, где кончается "
        "история Камцы и Бар-Камцы: голод в городе, Марта бат Бойтус и бегство рабана "
        "Йоханана бен Закая к Веспасиану. Лучше читать после «Четырёх рассказов из Талмуда».",
    ),
    Group(
        SAGES,
        "מעשי חכמים",
        "Tales of the sages",
        "Рассказы о мудрецах",
        "Rabbi Shimon bar Yochai in the cave, Honi's grandson Abba Hilkiah, Rabbi Hanina ben "
        "Dosa, Rabbi Yochanan at the sickbed and the day Rabbi Yehuda HaNasi died, in the "
        "Talmud's own Aramaic, a short passage at a time.",
        "Рабби Шимон бар Йохай в пещере, внук Хони Абба Хилкия, рабби Ханина бен Доса, рабби "
        "Йоханан у постели больного и день смерти рабби Йеуды ха-Наси — на арамейском языке "
        "самого Талмуда, по короткому отрывку.",
    ),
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


def collection(group: Group) -> dict[str, Any]:
    """One set, in reading order, behind the Aramaic door."""
    return {
        "id": group.id,
        "title": group.title,
        "english": group.english,
        "blurb": group.blurb,
        "named": {"ru": group.russian},
        "blurbs": {"ru": group.blurb_ru},
        "members": [passage.id for passage in group.passages],
        "ordered": True,
        "door": "targum",
        "swipe": True,
    }


def fixture(path: Path) -> None:
    """Fetch every segment of both sets from Sefaria, both sides, and save them."""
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
    print(f"{len(rows)} rows in {len(GROUPS)} sets")
    for one in rows:
        print(f"  {one['id']}  {one['source']}")
    if not args.write:
        print("Nothing written. Add --write to merge into", path)
        return
    for one in rows:
        merge_into_catalogue(one)
    loaded = json.loads(path.read_text(encoding="utf-8"))
    held = list(loaded.get("collections") or [])
    for group in (collection(g) for g in GROUPS):
        at = next((n for n, g in enumerate(held) if g.get("id") == group["id"]), None)
        if at is None:
            held.append(group)
        else:
            held[at] = {**held[at], **group}
    loaded["collections"] = held
    write_atomic(path, json.dumps(loaded, ensure_ascii=False, indent=2) + "\n")
    print(f"Merged {len(rows)} rows and {len(GROUPS)} sets into {path}.")


if __name__ == "__main__":
    main()
