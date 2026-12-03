"""File more Bible stories in Aramaic: Onkelos on the Torah's best-known stories, Targum
Jonathan on the Prophets', and the Targum to Esther, a whole scene at a time.

The Aramaic shelf stood short of the reader's Alpha at every level but most at A2 (16 of
36 on 2026-12-03): its Onkelos passages were all short scenes, A1, and its long easy texts
were whole books. These are the stories most readers know and the twin sets do not
reach, each a complete scene, the same verses the story is read in in the Hebrew: Abraham
and his visitors, the binding of Isaac, Jacob and Esau, the golden calf, the spies,
Balaam's donkey, Gideon, Elijah on Carmel, Elisha and the Shunammite, and the Megillah a
chapter at a time. A whole chapter of Onkelos is long enough to be A2 and plain enough to
stay easy; the Targum to Esther tells the Megillah with the midrash in it, and comes out
at B1 and above.

Which targum: Onkelos for the Torah (Torat Emet, CC-BY-NC, served through
`sefaria.COMMONS`), Targum Jonathan for the Prophets and the Aramaic targum to Esther,
both from the Mikraot Gedolot (public domain). Each licence is asserted again on every
fetch (`sefaria._payload`), and every passage passed it on 2026-12-03. Each targum is
numbered verse for verse as its book is, so a row pairs with the book's own English by
numbering (`parallel_key`): Metsudah's (CC-BY) for the Torah, Judges, Samuel, Kings I and
Esther, and the Koren Jerusalem Bible (CC-BY-NC) for Joshua and Kings II, both Orthodox
(targum-internal#774).

Nothing is written. Aramaic is never written by a model (design.md §12, 2026-10-25): a
row is a range of the edition, and every Aramaic word a line names is a word of the
verse it is pinned to, as `tests/test_targum_stories.py` reads it in the saved edition.
The lines in Russian are drafts for ling-ru.

The catalogue is private data, so this runs on the machine that holds it. It prints
what it would do unless given `--write`, and running it twice changes nothing.

    PYTHONPATH=src python scripts/file_targum_stories.py
    PYTHONPATH=src python scripts/file_targum_stories.py --write

`--fixture PATH` fetches the Aramaic of every passage from Sefaria (free) and saves it,
keyed by the Hebrew verse, which is how `tests/fixtures/sefaria/targum-stories.json` was
made.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

CC_BY_NC = "https://creativecommons.org/licenses/by-nc/4.0/"

#: Book -> (how Sefaria titles its targum before the reference, its edition's credit, its
#: licence, the licence's address, the row's author line in Hebrew and in English).
TARGUM_OF: dict[str, tuple[str, str, str, str, str, str]] = {
    **{
        book: (
            "",
            "Targum Onkelos, Torat Emet, via Sefaria",
            "CC-BY-NC",
            CC_BY_NC,
            "תרגום אונקלוס",
            "Targum Onkelos",
        )
        for book in ("Genesis", "Exodus", "Numbers", "Deuteronomy")
    },
    **{
        book: (
            "Targum Jonathan on ",
            "Mikraot Gedolot, via Sefaria",
            "Public Domain",
            f"https://www.sefaria.org/Targum_Jonathan_on_{book.replace(' ', '_')}",
            "תרגום יונתן",
            "Targum Jonathan",
        )
        for book in ("Joshua", "Judges", "I Samuel", "I Kings", "II Kings")
    },
    "Esther": (
        "Aramaic Targum to ",
        "Mikraot Gedolot, via Sefaria",
        "Public Domain",
        "https://www.sefaria.org/Aramaic_Targum_to_Esther",
        "תרגום אסתר",
        "The Targum to Esther",
    ),
}

#: Each book's name as a Hebrew title and a Russian line give it.
BOOKS: dict[str, tuple[str, str]] = {
    "Genesis": ("בראשית", "Берешит"),
    "Exodus": ("שמות", "Шмот"),
    "Numbers": ("במדבר", "Бемидбар"),
    "Deuteronomy": ("דברים", "Дварим"),
    "Joshua": ("יהושע", "Йеошуа"),
    "Judges": ("שופטים", "Шофтим"),
    "I Samuel": ("שמואל א", "Шмуэль I"),
    "I Kings": ("מלכים א", "Млахим I"),
    "II Kings": ("מלכים ב", "Млахим II"),
    "Esther": ("אסתר", "Эстер"),
}

METSUDAH_NOTE = (
    "A linear translation, made to be read beside the Hebrew.",
    "Подстрочный перевод, чтобы читать его рядом с ивритом.",
)
KOREN_NOTE = (
    "Harold Fisch's translation for Koren, an Orthodox publisher in Jerusalem.",
    "Перевод Гарольда Фиша для «Корен», ортодоксального издательства в Иерусалиме.",
)
_METSUDAH_TANACH = ("Metsudah Publications, Lakewood N.J.", "CC-BY", METSUDAH_NOTE)
_KOREN = ("Koren Publishers Jerusalem, via Sefaria", "CC-BY-NC", KOREN_NOTE)
#: Book -> (publisher, licence, note in English and Russian): the English the book's own
#: row reads, which `sefaria.version_for` names.
ENGLISH_OF: dict[str, tuple[str, str, tuple[str, str]]] = {
    **{
        book: ("Metsudah Publications", "CC-BY", METSUDAH_NOTE)
        for book in ("Genesis", "Exodus", "Numbers", "Deuteronomy")
    },
    "Joshua": _KOREN,
    "Judges": _METSUDAH_TANACH,
    "I Samuel": _METSUDAH_TANACH,
    "I Kings": _METSUDAH_TANACH,
    "II Kings": _KOREN,
    "Esther": _METSUDAH_TANACH,
}

_RANGE = re.compile(
    r"^(?P<book>.+?) (?P<chapter>\d+):(?P<first>\d+)-(?:(?P<to_chapter>\d+):)?(?P<last>\d+)$"
)


def hebrew_number(number: int) -> str:
    """A chapter or verse as a printed Bible numbers it: 15 is טו and 16 is טז."""
    if number == 15:
        return "טו"
    if number == 16:
        return "טז"
    tens, ones = divmod(number, 10)
    return "יכלמנסעפצ"[tens - 1 : tens] * (tens > 0) + "אבגדהוזחט"[ones - 1 : ones] * (ones > 0)


#: How many verses each chapter a passage runs past has, so a range across a chapter's
#: end can name its verses. Only the chapters a passage leaves are here.
CHAPTER_ENDS: dict[tuple[str, int], int] = {
    ("Genesis", 32): 33,
    ("Exodus", 19): 25,
    ("Esther", 9): 32,
}


@dataclass(frozen=True)
class Passage:
    """One row: a story's verses in its targum, and the one line it is read with."""

    group: str
    number: int
    #: The verses as the Hebrew book numbers them: `Genesis 18:1-33`, `Genesis 32:4-33:20`.
    ref: str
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
        return f"{self.group}-{self.number}"

    @property
    def place(self) -> tuple[str, int, int, int, int]:
        """(book, first chapter, first verse, last chapter, last verse)."""
        found = _RANGE.match(self.ref)
        assert found is not None, self.ref
        chapter = int(found["chapter"])
        return (
            found["book"],
            chapter,
            int(found["first"]),
            int(found["to_chapter"] or chapter),
            int(found["last"]),
        )

    @property
    def book(self) -> str:
        return self.place[0]

    @property
    def targum_ref(self) -> str:
        """As Sefaria takes it: `Genesis 18:1-33`, `Targum Jonathan on Judges 4:1-24`."""
        return TARGUM_OF[self.book][0] + self.ref

    @property
    def span(self) -> str:
        _book, chapter, first, to_chapter, last = self.place
        if to_chapter == chapter:
            return f"{chapter}:{first}–{last}"
        return f"{chapter}:{first}–{to_chapter}:{last}"

    @property
    def citation(self) -> str:
        """The passage in Hebrew numbers: `בראשית יח, א-לג`, `בראשית לב, ד – לג, כ`."""
        book, chapter, first, to_chapter, last = self.place
        name = BOOKS[book][0]
        if to_chapter == chapter:
            return f"{name} {hebrew_number(chapter)}, {hebrew_number(first)}-{hebrew_number(last)}"
        return (
            f"{name} {hebrew_number(chapter)}, {hebrew_number(first)} – "
            f"{hebrew_number(to_chapter)}, {hebrew_number(last)}"
        )

    @property
    def title(self) -> str:
        """The story, and the targum and passage after it:
        `עקידת יצחק (תרגום אונקלוס, בראשית כב, א-יט)`."""
        return f"{STORY_HE[self.story]} ({TARGUM_OF[self.book][4]}, {self.citation})"

    @property
    def english(self) -> str:
        return f"{self.story} ({self.book} {self.span}), in Aramaic"

    @property
    def russian_name(self) -> str:
        return f"{self.story_ru} ({BOOKS[self.book][1]} {self.span}), по-арамейски"

    @property
    def verses(self) -> list[str]:
        book, chapter, first, to_chapter, last = self.place
        out: list[str] = []
        for at in range(chapter, to_chapter + 1):
            start = first if at == chapter else 1
            end = last if at == to_chapter else CHAPTER_ENDS[(book, at)]
            out.extend(f"{book} {at}:{verse}" for verse in range(start, end + 1))
        return out


ONKELOS, JONATHAN, ESTHER = "onkelos-stories", "jonathan-stories", "esther-targum"

#: Each story: its name in English, in Russian (a draft) and in Hebrew, as a row's title
#: gives it before the passage.
STORIES: dict[str, tuple[str, str]] = {
    "Abraham and the three visitors": ("Авраам и три гостя", "אברהם ושלושת המלאכים"),
    "The destruction of Sodom": ("Гибель Содома", "הפיכת סדום"),
    "The binding of Isaac": ("Связывание Ицхака", "עקידת יצחק"),
    "Rebecca at the well": ("Ривка у колодца", "רבקה ליד הבאר"),
    "Isaac's blessing": ("Благословение Ицхака", "ברכת יצחק"),
    "Jacob's ladder": ("Лестница Яакова", "סולם יעקב"),
    "Jacob and Rachel": ("Яаков и Рахель", "יעקב ורחל"),
    "Jacob leaves Laban": ("Яаков уходит от Лавана", "יעקב בורח מלבן"),
    "Jacob meets Esau": ("Встреча Яакова и Эсава", "פגישת יעקב ועשו"),
    "The butler and the baker": ("Виночерпий и пекарь", "שר המשקים ושר האופים"),
    "Benjamin goes down to Egypt": ("Биньямин идёт в Египет", "בנימין יורד מצרימה"),
    "The silver goblet": ("Серебряная чаша", "גביע הכסף"),
    "The birth of Moses": ("Рождение Моше", "הולדת משה"),
    "The manna": ("Манна", "ירידת המן"),
    "At Mount Sinai": ("У горы Синай", "מעמד הר סיני"),
    "The golden calf": ("Золотой телец", "חטא העגל"),
    "The second tablets": ("Вторые скрижали", "הלוחות השניים"),
    "The quails": ("Перепела", "השליו"),
    "The spies": ("Разведчики", "חטא המרגלים"),
    "Korah": ("Корах", "מחלוקת קרח"),
    "Balaam's donkey": ("Ослица Билама", "אתון בלעם"),
    "The death of Moses": ("Смерть Моше", "פטירת משה"),
    "The walls of Jericho": ("Стены Иерихона", "חומות יריחו"),
    "Deborah and Barak": ("Двора и Барак", "דבורה וברק"),
    "Gideon": ("Гидеон", "גדעון"),
    "Samson and Delilah": ("Шимшон и Далила", "שמשון ודלילה"),
    "Hannah's prayer": ("Молитва Ханы", "תפילת חנה"),
    "Samuel is called": ("Шмуэль слышит зов", "שמואל נקרא לנבואה"),
    "Saul and the lost donkeys": ("Шауль и пропавшие ослицы", "שאול והאתונות"),
    "The judgement of Solomon": ("Суд Шломо", "משפט שלמה"),
    "Elijah on Mount Carmel": ("Элияу на горе Кармель", "אליהו בהר הכרמל"),
    "Elisha and the Shunammite": ("Элиша и шунамитянка", "אלישע והשונמית"),
    "Naaman": ("Нааман", "נעמן ואלישע"),
    "The Book of Esther": ("Книга Эстер", "מגילת אסתר"),
}

#: Each story's name in Hebrew, by its English.
STORY_HE: dict[str, str] = {story: names[1] for story, names in STORIES.items()}


def _passages(group: str, rows: list[tuple[Any, ...]]) -> tuple[Passage, ...]:
    """A set's rows, numbered in reading order: (ref, story, line, Russian line, words,
    Hebrew named)."""
    return tuple(
        Passage(group, n, ref, story, STORIES[story][0], *rest)
        for n, (ref, story, *rest) in enumerate(rows, start=1)
    )


S_T = "where Hebrew has ש, Aramaic often has ת."
S_T_RU = "где в иврите ש, в арамейском часто ת."
TSADI_AYIN = "where Hebrew has צ, Aramaic often has ע."
TSADI_AYIN_RU = "где в иврите צ, в арамейском часто ע."
Z_D = "where Hebrew has ז, Aramaic often has ד."
Z_D_RU = "где в иврите ז, в арамейском часто ד."

ONKELOS_STORIES = _passages(
    ONKELOS,
    [
        (
            "Genesis 18:1-33",
            "Abraham and the three visitors",
            "Abraham runs to meet three guests and feeds them, and then pleads with God for "
            "Sodom. אִילָנָא is “the tree” they eat under, Hebrew הָעֵץ, and Abraham bargains "
            "down from חַמְשִׁין, “fifty”, to עַשְׂרָא, “ten”.",
            "Авраам выбегает навстречу трём гостям и кормит их, а потом просит Бога пощадить "
            "Содом. אִילָנָא — «дерево», под которым они едят, на иврите הָעֵץ, а Авраам "
            "торгуется от חַמְשִׁין, «пятидесяти», до עַשְׂרָא, «десяти».",
            (("Genesis 18:4", "אִילָנָא"), ("Genesis 18:24", "חַמְשִׁין"), ("Genesis 18:32", "עַשְׂרָא")),
            ("הָעֵץ",),
        ),
        (
            "Genesis 19:1-29",
            "The destruction of Sodom",
            "Two angels come to Sodom, Lot takes them in, and the city is overturned. "
            "מַלְאָכַיָּא are “the angels” and קַרְתָּא is “the city”, Hebrew עִיר. Lot's wife "
            "becomes קָמָא דְּמִלְחָא, “a pillar of salt”.",
            "Два ангела приходят в Содом, Лот принимает их, и город уничтожен. מַלְאָכַיָּא — "
            "«ангелы», а קַרְתָּא — «город», на иврите עִיר. Жена Лота становится קָמָא "
            "דְּמִלְחָא, «соляным столпом».",
            (
                ("Genesis 19:1", "מַלְאָכַיָּא"),
                ("Genesis 19:4", "קַרְתָּא"),
                ("Genesis 19:26", "קָמָא"),
                ("Genesis 19:26", "דְּמִלְחָא"),
            ),
            ("עִיר",),
        ),
        (
            "Genesis 22:1-19",
            "The binding of Isaac",
            "God tests Abraham, who takes Isaac up the mountain. Isaac asks where אִימְרָא is, "
            "“the lamb”, Hebrew הַשֶּׂה. Abraham takes סַכִּינָא, “the knife”, and in the end "
            "offers דִּכְרָא, “the ram”, Hebrew אַיִל.",
            "Бог испытывает Авраама, и тот ведёт Ицхака на гору. Ицхак спрашивает, где "
            "אִימְרָא, «ягнёнок», на иврите הַשֶּׂה. Авраам берёт סַכִּינָא, «нож», а в конце "
            "приносит в жертву דִּכְרָא, «барана», на иврите אַיִל.",
            (("Genesis 22:7", "אִימְרָא"), ("Genesis 22:6", "סַכִּינָא"), ("Genesis 22:13", "דִּכְרָא")),
            ("הַשֶּׂה", "אַיִל"),
        ),
        (
            "Genesis 24:1-67",
            "Rebecca at the well",
            "Abraham's servant waits at the spring with ten camels, and Rebecca gives water to "
            "him and to all of them. עֵינָא is “the spring”, Hebrew עַיִן, מַיָּא “the water”, "
            "and גַּמְלַיָּא “the camels”, Hebrew גְּמַלִּים.",
            "Раб Авраама ждёт у источника с десятью верблюдами, и Ривка поит его и всех "
            "верблюдов. עֵינָא — «источник», на иврите עַיִן, מַיָּא — «вода», а גַּמְלַיָּא — "
            "«верблюды», на иврите גְּמַלִּים.",
            (("Genesis 24:13", "עֵינָא"), ("Genesis 24:13", "מַיָּא"), ("Genesis 24:11", "גַּמְלַיָּא")),
            ("עַיִן", "גְּמַלִּים"),
        ),
        (
            "Genesis 27:1-45",
            "Isaac's blessing",
            "Rebecca dresses Jacob as Esau, and blind Isaac blesses him. Esau was sent out for "
            "צֵידָא, “game”, Hebrew צַיִד, and Isaac says קָלָא קָלָא דְיַעֲקֹב, “the voice is "
            "Jacob's voice”.",
            "Ривка одевает Яакова как Эсава, и слепой Ицхак благословляет его. Эсава послали "
            "за צֵידָא, «дичью», на иврите צַיִד, а Ицхак говорит: קָלָא קָלָא דְיַעֲקֹב, «голос "
            "— голос Яакова».",
            (("Genesis 27:3", "צֵידָא"), ("Genesis 27:22", "קָלָא"), ("Genesis 27:22", "דְיַעֲקֹב")),
            ("צַיִד",),
        ),
        (
            "Genesis 28:10-22",
            "Jacob's ladder",
            "Jacob sleeps on the road and dreams of a ladder with angels on it. סֻלְמָא is "
            "“the ladder”, Hebrew סֻלָּם, מַלְאָכַיָּא are “the angels”, and in the morning he "
            "sets up אַבְנָא, “the stone”.",
            "Яаков ночует в дороге, и ему снится лестница с ангелами. סֻלְמָא — «лестница», "
            "на иврите סֻלָּם, מַלְאָכַיָּא — «ангелы», а утром он ставит אַבְנָא, «камень».",
            (
                ("Genesis 28:12", "סֻלְמָא"),
                ("Genesis 28:12", "מַלְאָכַיָּא"),
                ("Genesis 28:18", "אַבְנָא"),
            ),
            ("סֻלָּם",),
        ),
        (
            "Genesis 29:1-35",
            "Jacob and Rachel",
            "Jacob meets Rachel at the well and works seven years for her, and Laban gives him "
            "Leah. בֵירָא is “the well”, Hebrew בְּאֵר, עָנָא “the flock”, Hebrew צֹאן, and "
            "שְׁנִין “years”, with ־ין where Hebrew has ־ים.",
            "Яаков встречает Рахель у колодца и служит за неё семь лет, а Лаван отдаёт ему "
            "Лею. בֵירָא — «колодец», на иврите בְּאֵר, עָנָא — «стадо», на иврите צֹאן, а "
            "שְׁנִין — «годы», с ־ין там, где в иврите ־ים.",
            (("Genesis 29:2", "בֵירָא"), ("Genesis 29:3", "עָנָא"), ("Genesis 29:20", "שְׁנִין")),
            ("בְּאֵר", "צֹאן"),
        ),
        (
            "Genesis 31:1-54",
            "Jacob leaves Laban",
            "Jacob slips away from Laban, Rachel hides her father's idols, and the two men "
            "make a pact over a heap of stones. צַלְמָנַיָּא are “the idols”, and Laban calls "
            "the heap יְגַר שָׂהֲדוּתָא, the two Aramaic words the Hebrew Torah itself keeps "
            "in this verse.",
            "Яаков тайно уходит от Лавана, Рахель прячет идолов отца, и двое заключают союз "
            "над грудой камней. צַלְמָנַיָּא — «идолы», а груду Лаван называет יְגַר "
            "שָׂהֲדוּתָא — эти два арамейских слова есть в этом стихе и в самой Торе на иврите.",
            (
                ("Genesis 31:19", "צַלְמָנַיָּא"),
                ("Genesis 31:47", "יְגַר"),
                ("Genesis 31:47", "שָׂהֲדוּתָא"),
            ),
        ),
        (
            "Genesis 32:4-33:20",
            "Jacob meets Esau",
            "Jacob sends gifts ahead, wrestles through the night, and meets Esau, who runs to "
            "embrace him. Esau comes with אַרְבַּע מְאָה גֻּבְרִין, “four hundred men”, and the "
            "one who wrestles with Jacob asks him מָה שְׁמָךְ, “what is your name”.",
            "Яаков посылает вперёд дары, всю ночь борется и встречает Эсава, который бежит "
            "обнять его. Эсав идёт с אַרְבַּע מְאָה גֻּבְרִין, «четырьмя сотнями человек», а "
            "тот, кто боролся с Яаковом, спрашивает его: מָה שְׁמָךְ, «как тебя зовут».",
            (
                ("Genesis 33:1", "אַרְבַּע"),
                ("Genesis 33:1", "מְאָה"),
                ("Genesis 33:1", "גֻּבְרִין"),
                ("Genesis 32:28", "מָה"),
                ("Genesis 32:28", "שְׁמָךְ"),
            ),
        ),
        (
            "Genesis 40:1-23",
            "The butler and the baker",
            "In prison Joseph hears the dreams of Pharaoh's butler and baker. חֶלְמָא is “the "
            "dream”, Hebrew חֲלוֹם, the butler holds כַּסָּא, “the cup”, Hebrew כּוֹס, and the "
            "baker carries תְּלָתָא סַלִּין, “three baskets”.",
            "В темнице Йосеф слушает сны виночерпия и пекаря фараона. חֶלְמָא — «сон», на "
            "иврите חֲלוֹם, виночерпий держит כַּסָּא, «чашу», на иврите כּוֹס, а пекарь несёт "
            "תְּלָתָא סַלִּין, «три корзины».",
            (
                ("Genesis 40:5", "חֶלְמָא"),
                ("Genesis 40:11", "כַּסָּא"),
                ("Genesis 40:16", "תְּלָתָא"),
                ("Genesis 40:16", "סַלִּין"),
            ),
            ("חֲלוֹם", "כּוֹס"),
        ),
        (
            "Genesis 43:1-34",
            "Benjamin goes down to Egypt",
            "The famine is heavy, and Jacob lets Benjamin go down to Egypt with his brothers. "
            "עִיבוּרָא is “the grain”, כַּסְפָּא “the silver”, Hebrew כֶּסֶף, and at Joseph's "
            "table they eat לַחְמָא, “bread”, Hebrew לֶחֶם.",
            "Голод тяжёл, и Яаков отпускает Биньямина в Египет с братьями. עִיבוּרָא — "
            "«зерно», כַּסְפָּא — «серебро», на иврите כֶּסֶף, а за столом Йосефа едят "
            "לַחְמָא, «хлеб», на иврите לֶחֶם.",
            (("Genesis 43:2", "עִיבוּרָא"), ("Genesis 43:12", "כַּסְפָּא"), ("Genesis 43:32", "לַחְמָא")),
            ("כֶּסֶף", "לֶחֶם"),
        ),
        (
            "Genesis 44:1-34",
            "The silver goblet",
            "Joseph's goblet is found in Benjamin's sack, and Judah offers himself in his "
            "place. כַּלִּידָא is “the goblet”, Hebrew גָּבִיעַ, עַבְדָּא is “a servant”, "
            "Hebrew עֶבֶד, and אָבוּנָא is “our father”.",
            "Чашу Йосефа находят в мешке Биньямина, и Йеуда предлагает себя вместо него. "
            "כַּלִּידָא — «чаша», на иврите גָּבִיעַ, עַבְדָּא — «раб», на иврите עֶבֶד, а "
            "אָבוּנָא — «наш отец».",
            (("Genesis 44:2", "כַּלִּידָא"), ("Genesis 44:10", "עַבְדָּא"), ("Genesis 44:25", "אָבוּנָא")),
            ("גָּבִיעַ", "עֶבֶד"),
        ),
        (
            "Exodus 2:1-25",
            "The birth of Moses",
            "Moses is hidden by the river and found by Pharaoh's daughter, and grows up and "
            "flees to Midian. תֵּבוּתָא is “the basket”, Hebrew תֵּבָה, רַבְיָא “the child”, "
            "Hebrew הַיֶּלֶד, and נַהֲרָא “the river”.",
            "Моше прячут у реки, его находит дочь фараона, а выросши, он бежит в Мидьян. "
            "תֵּבוּתָא — «корзина», на иврите תֵּבָה, רַבְיָא — «ребёнок», на иврите הַיֶּלֶד, "
            "а נַהֲרָא — «река».",
            (("Exodus 2:3", "תֵּבוּתָא"), ("Exodus 2:3", "רַבְיָא"), ("Exodus 2:3", "נַהֲרָא")),
            ("תֵּבָה", "הַיֶּלֶד"),
        ),
        (
            "Exodus 16:1-36",
            "The manna",
            "Israel is hungry in the desert, and bread comes down from heaven every morning "
            "but the seventh. לַחְמָא is “bread”, Hebrew לֶחֶם, the people call it מַנָא, and "
            "the seventh day is שַׁבְּתָא, “the Sabbath”.",
            "Израиль голодает в пустыне, и каждое утро, кроме седьмого, с неба падает хлеб. "
            "לַחְמָא — «хлеб», на иврите לֶחֶם, народ называет его מַנָא, а седьмой день — "
            "שַׁבְּתָא, «суббота».",
            (("Exodus 16:4", "לַחְמָא"), ("Exodus 16:15", "מַנָא"), ("Exodus 16:25", "שַׁבְּתָא")),
            ("לֶחֶם",),
        ),
        (
            "Exodus 19:1-20:23",
            "At Mount Sinai",
            "Israel camps before the mountain, and on the third day God speaks the Ten "
            "Commandments. טוּרָא is “the mountain”, Hebrew הַר, and שׁוֹפָרָא “the shofar”. "
            "In the commandments לָא is “not”: לָא תִגְנוּב, “do not steal”.",
            "Израиль стоит станом у горы, и на третий день Бог произносит Десять заповедей. "
            "טוּרָא — «гора», на иврите הַר, а שׁוֹפָרָא — «шофар». В заповедях לָא значит "
            "«не»: לָא תִגְנוּב, «не кради».",
            (
                ("Exodus 19:2", "טוּרָא"),
                ("Exodus 19:16", "שׁוֹפָרָא"),
                ("Exodus 20:13", "לָא"),
                ("Exodus 20:13", "תִגְנוּב"),
            ),
            ("הַר",),
        ),
        (
            "Exodus 32:1-35",
            "The golden calf",
            "While Moses is on the mountain the people make a golden calf, and he breaks the "
            f"tablets. עֵגֶל keeps its Hebrew name, but its gold is דַהֲבָא, Hebrew זָהָב: {Z_D} "
            "לוּחַיָא are “the tablets”.",
            "Пока Моше на горе, народ делает золотого тельца, и Моше разбивает скрижали. "
            "עֵגֶל сохраняет ивритское имя, но его золото — דַהֲבָא, на иврите זָהָב: "
            f"{Z_D_RU} לוּחַיָא — «скрижали».",
            (("Exodus 32:4", "עֵגֶל"), ("Exodus 32:24", "דַהֲבָא"), ("Exodus 32:19", "לוּחַיָא")),
            ("זָהָב",),
        ),
        (
            "Exodus 34:1-35",
            "The second tablets",
            "Moses carves two new tablets and goes up again, and comes down with his face "
            "shining. לוּחֵי אַבְנַיָא are “tablets of stone”, Hebrew לֻחֹת אֲבָנִים, and he "
            "stays on the mountain אַרְבְּעִין יְמָמִין, “forty days”.",
            "Моше вытёсывает две новые скрижали, снова поднимается на гору и спускается с "
            "сияющим лицом. לוּחֵי אַבְנַיָא — «каменные скрижали», на иврите לֻחֹת אֲבָנִים, "
            "а на горе он пробыл אַרְבְּעִין יְמָמִין, «сорок дней».",
            (
                ("Exodus 34:1", "לוּחֵי"),
                ("Exodus 34:1", "אַבְנַיָא"),
                ("Exodus 34:28", "אַרְבְּעִין"),
                ("Exodus 34:28", "יְמָמִין"),
            ),
            ("לֻחֹת", "אֲבָנִים"),
        ),
        (
            "Numbers 11:1-35",
            "The quails",
            "The people cry for meat, Moses cannot carry them alone, and God sends quail. "
            "בִּשְׂרָא is “meat”, Hebrew בָּשָׂר, the manna is מַנָא, and the wind brings "
            "שְׂלָיו, the quail, by its Hebrew name.",
            "Народ плачет о мясе, Моше не может нести его один, и Бог посылает перепелов. "
            "בִּשְׂרָא — «мясо», на иврите בָּשָׂר, манна — מַנָא, а ветер приносит שְׂלָיו, "
            "перепелов, под ивритским именем.",
            (("Numbers 11:4", "בִּשְׂרָא"), ("Numbers 11:9", "מַנָא"), ("Numbers 11:31", "שְׂלָיו")),
            ("בָּשָׂר",),
        ),
        (
            "Numbers 13:1-33",
            "The spies",
            "Twelve spies go into Canaan and come back with a huge cluster of grapes, and most "
            "of them are afraid. אִתְכָּלָא is “the cluster”, Hebrew אֶשְׁכּוֹל, the land "
            "flows with חֲלַב וּדְבַשׁ, “milk and honey”, and in it are גִבָּרַיָא, “giants”.",
            "Двенадцать разведчиков идут в Кнаан и приносят огромную гроздь винограда, и "
            "большинство из них боится. אִתְכָּלָא — «гроздь», на иврите אֶשְׁכּוֹל, земля "
            "течёт חֲלַב וּדְבַשׁ, «молоком и мёдом», а в ней живут גִבָּרַיָא, «великаны».",
            (
                ("Numbers 13:24", "אִתְכָּלָא"),
                ("Numbers 13:27", "חֲלַב"),
                ("Numbers 13:27", "וּדְבַשׁ"),
                ("Numbers 13:33", "גִבָּרַיָא"),
            ),
            ("אֶשְׁכּוֹל",),
        ),
        (
            "Numbers 14:1-45",
            "The spies",
            "The people weep and want to go back to Egypt, and God decrees that this "
            "generation will die in the desert. בְּמַדְבְּרָא is “in the desert”, Hebrew "
            "בַּמִּדְבָּר, where they will wander אַרְבְּעִין שְׁנִין, “forty years”.",
            "Народ плачет и хочет вернуться в Египет, и Бог решает, что это поколение умрёт в "
            "пустыне. בְּמַדְבְּרָא — «в пустыне», на иврите בַּמִּדְבָּר, где они будут "
            "скитаться אַרְבְּעִין שְׁנִין, «сорок лет».",
            (
                ("Numbers 14:33", "בְּמַדְבְּרָא"),
                ("Numbers 14:33", "אַרְבְּעִין"),
                ("Numbers 14:33", "שְׁנִין"),
            ),
            ("בַּמִּדְבָּר",),
        ),
        (
            "Numbers 16:1-35",
            "Korah",
            "Korah and his band rise against Moses and Aaron, and the earth swallows them. "
            f"אַרְעָא is “the earth”, Hebrew אֶרֶץ: {TSADI_AYIN} It opens פּוּמָהּ, “its "
            "mouth”, Hebrew פִּיהָ.",
            "Корах и его сообщники восстают против Моше и Аарона, и земля поглощает их. "
            f"אַרְעָא — «земля», на иврите אֶרֶץ: {TSADI_AYIN_RU} Она открывает פּוּמָהּ, «свои "
            "уста», на иврите פִּיהָ.",
            (("Numbers 16:32", "אַרְעָא"), ("Numbers 16:32", "פּוּמָהּ")),
            ("אֶרֶץ", "פִּיהָ"),
        ),
        (
            "Numbers 22:2-41",
            "Balaam's donkey",
            "Balak sends for Balaam to curse Israel, and on the road Balaam's donkey sees an "
            "angel that he cannot. אֲתָּנָא is “the donkey”, Hebrew אָתוֹן, מַלְאָכָא “the "
            "angel”, and the donkey asks מָה עֲבָדִית לָךְ, “what have I done to you”.",
            "Балак зовёт Билама проклясть Израиль, и в пути ослица Билама видит ангела, "
            "которого он сам не видит. אֲתָּנָא — «ослица», на иврите אָתוֹן, מַלְאָכָא — "
            "«ангел», а ослица спрашивает: מָה עֲבָדִית לָךְ, «что я тебе сделала».",
            (
                ("Numbers 22:23", "אֲתָּנָא"),
                ("Numbers 22:23", "מַלְאָכָא"),
                ("Numbers 22:28", "מָה"),
                ("Numbers 22:28", "עֲבָדִית"),
                ("Numbers 22:28", "לָךְ"),
            ),
            ("אָתוֹן",),
        ),
        (
            "Deuteronomy 34:1-12",
            "The death of Moses",
            "Moses sees the land from the mountain and dies there, and nobody knows where he "
            "is buried. He was בַּר מְאָה וְעַשְׂרִין שְׁנִין, “a hundred and twenty years "
            "old”, and no נְבִיָא, “prophet”, rose like him again.",
            "Моше видит землю с горы и умирает там, и никто не знает, где он похоронен. Ему "
            "было בַּר מְאָה וְעַשְׂרִין שְׁנִין, «сто двадцать лет», и не было больше נְבִיָא, "
            "«пророка», подобного ему.",
            (
                ("Deuteronomy 34:7", "בַּר"),
                ("Deuteronomy 34:7", "מְאָה"),
                ("Deuteronomy 34:7", "וְעַשְׂרִין"),
                ("Deuteronomy 34:7", "שְׁנִין"),
                ("Deuteronomy 34:10", "נְבִיָא"),
            ),
        ),
    ],
)

JONATHAN_STORIES = _passages(
    JONATHAN,
    [
        (
            "Joshua 6:1-27",
            "The walls of Jericho",
            "Israel walks round Jericho for seven days, the priests blow their horns, and the "
            "wall falls. שׁוּרָא is “the wall”, Hebrew חוֹמָה, שׁוֹפָרַיָא are “the horns”, "
            "Hebrew שׁוֹפָרוֹת, and קַרְתָּא is “the city”.",
            "Израиль семь дней обходит Иерихон, священники трубят в рога, и стена падает. "
            "שׁוּרָא — «стена», на иврите חוֹמָה, שׁוֹפָרַיָא — «рога», на иврите שׁוֹפָרוֹת, а "
            "קַרְתָּא — «город».",
            (("Joshua 6:5", "שׁוּרָא"), ("Joshua 6:4", "שׁוֹפָרַיָא"), ("Joshua 6:3", "קַרְתָּא")),
            ("חוֹמָה", "שׁוֹפָרוֹת"),
        ),
        (
            "Judges 4:1-24",
            "Deborah and Barak",
            "Deborah the prophetess sends Barak to fight Sisera, and Yael kills Sisera in her "
            "tent. נְבִיאֲתָא is “a prophetess”, Hebrew נְבִיאָה, Barak gathers his men "
            "בְּטוּרָא דְתָבוֹר, “on Mount Tabor”, and סִכְּתָא is the tent peg.",
            "Пророчица Двора посылает Барака сражаться с Сисрой, и Яэль убивает Сисру в своём "
            "шатре. נְבִיאֲתָא — «пророчица», на иврите נְבִיאָה, Барак собирает людей "
            "בְּטוּרָא דְתָבוֹר, «на горе Тавор», а סִכְּתָא — шатровый колышек.",
            (
                ("Judges 4:4", "נְבִיאֲתָא"),
                ("Judges 4:6", "בְּטוּרָא"),
                ("Judges 4:6", "דְתָבוֹר"),
                ("Judges 4:21", "סִכְּתָא"),
            ),
            ("נְבִיאָה",),
        ),
        (
            "Judges 6:11-40",
            "Gideon",
            "An angel finds Gideon threshing wheat in hiding and sends him to save Israel, and "
            "Gideon asks for a sign with a fleece. טַלָא is “the dew”, Hebrew טַל, and the "
            "fleece is גִזְתָא דְעִמְרָא, “a fleece of wool”, Hebrew צֶמֶר: "
            f"{TSADI_AYIN}",
            "Ангел находит Гидеона, тайком обмолачивающего пшеницу, и посылает его спасти "
            "Израиль, а Гидеон просит знамения с руном. טַלָא — «роса», на иврите טַל, а руно — "
            "גִזְתָא דְעִמְרָא, «овечья шерсть», на иврите צֶמֶר: "
            f"{TSADI_AYIN_RU}",
            (("Judges 6:37", "טַלָא"), ("Judges 6:37", "גִזְתָא"), ("Judges 6:37", "דְעִמְרָא")),
            ("טַל", "צֶמֶר"),
        ),
        (
            "Judges 7:1-25",
            "Gideon",
            "God sends most of Gideon's army home, and three hundred men with horns and jars "
            "rout the Midianites. תְּלַת מְאָה is “three hundred”, Hebrew שְׁלֹשׁ מֵאוֹת: "
            f"{S_T} They carry שׁוֹפָרַיָא, “horns”.",
            "Бог отправляет большую часть войска Гидеона по домам, и триста человек с рогами "
            "и кувшинами обращают мидьянитян в бегство. תְּלַת מְאָה — «триста», на иврите "
            f"שְׁלֹשׁ מֵאוֹת: {S_T_RU} Они несут שׁוֹפָרַיָא, «рога».",
            (("Judges 7:6", "תְּלַת"), ("Judges 7:6", "מְאָה"), ("Judges 7:16", "שׁוֹפָרַיָא")),
            ("שְׁלֹשׁ", "מֵאוֹת"),
        ),
        (
            "Judges 16:4-31",
            "Samson and Delilah",
            "Delilah learns the secret of Samson's strength, the Philistines blind him, and "
            "he brings their temple down on them. פְּלִשְׁתָּאֵי are “the Philistines”, "
            "שְׂעַר רֵישֵׁיהּ is “the hair of his head”, and עַמוּדַיָא are “the pillars”.",
            "Далила узнаёт тайну силы Шимшона, филистимляне ослепляют его, и он обрушивает на "
            "них их храм. פְּלִשְׁתָּאֵי — «филистимляне», שְׂעַר רֵישֵׁיהּ — «волосы его "
            "головы», а עַמוּדַיָא — «колонны».",
            (
                ("Judges 16:5", "פְּלִשְׁתָּאֵי"),
                ("Judges 16:22", "שְׂעַר"),
                ("Judges 16:22", "רֵישֵׁיהּ"),
                ("Judges 16:25", "עַמוּדַיָא"),
            ),
        ),
        (
            "I Samuel 1:1-28",
            "Hannah's prayer",
            "Hannah prays at Shiloh for a son, Eli the priest takes her for drunk, and she "
            "gives the child Samuel to God's service. Hannah is וּמְצַלְיָא, “and praying”, "
            "before Eli the כַהֲנָא, “priest”, Hebrew כֹּהֵן, and she bears בַּר, “a son”, "
            "Hebrew בֵּן.",
            "Хана молится в Шило о сыне, священник Эли принимает её за пьяную, а она отдаёт "
            "сына Шмуэля на служение Богу. Хана וּמְצַלְיָא, «и молится», перед Эли, "
            "כַהֲנָא, «священником», на иврите כֹּהֵן, и рождает בַּר, «сына», на иврите בֵּן.",
            (
                ("I Samuel 1:10", "וּמְצַלְיָא"),
                ("I Samuel 1:9", "כַהֲנָא"),
                ("I Samuel 1:20", "בַּר"),
            ),
            ("כֹּהֵן", "בֵּן"),
        ),
        (
            "I Samuel 3:1-21",
            "Samuel is called",
            "The boy Samuel hears his name in the night and runs to Eli, until Eli understands "
            "that God is calling him. Samuel answers הָא אֲנָא, “here I am”, Hebrew הִנְנִי, "
            "and Eli says לָא קְרֵיתִי בְרִי, “I did not call, my son”.",
            "Мальчик Шмуэль слышит ночью своё имя и бежит к Эли, пока Эли не понимает, что "
            "его зовёт Бог. Шмуэль отвечает הָא אֲנָא, «вот я», на иврите הִנְנִי, а Эли "
            "говорит: לָא קְרֵיתִי בְרִי, «я не звал, сын мой».",
            (
                ("I Samuel 3:4", "הָא"),
                ("I Samuel 3:4", "אֲנָא"),
                ("I Samuel 3:6", "לָא"),
                ("I Samuel 3:6", "קְרֵיתִי"),
                ("I Samuel 3:6", "בְרִי"),
            ),
            ("הִנְנִי",),
        ),
        (
            "I Samuel 9:1-27",
            "Saul and the lost donkeys",
            "Saul goes looking for his father's lost donkeys and finds Samuel, who will anoint "
            "him king. אֲתָנַיָא are “the donkeys”, Hebrew אֲתֹנוֹת, and the one once called "
            "חֶזְוַיָא, “the seer”, is now called לִנְבִיָא, “the prophet”.",
            "Шауль ищет пропавших ослиц отца и находит Шмуэля, который помажет его на царство. "
            "אֲתָנַיָא — «ослицы», на иврите אֲתֹנוֹת, а того, кого прежде звали חֶזְוַיָא, "
            "«провидцем», теперь зовут לִנְבִיָא, «пророком».",
            (
                ("I Samuel 9:3", "אֲתָנַיָא"),
                ("I Samuel 9:9", "חֶזְוַיָא"),
                ("I Samuel 9:9", "לִנְבִיָא"),
            ),
            ("אֲתֹנוֹת",),
        ),
        (
            "I Kings 3:16-28",
            "The judgement of Solomon",
            "Two women come before Solomon with one living baby, and he calls for a sword. "
            "מַלְכָּא is “the king”, חַרְבָּא is “the sword”, Hebrew חֶרֶב, and רַבְיָא is "
            "“the child”.",
            "Две женщины приходят к Шломо с одним живым младенцем, и он велит подать меч. "
            "מַלְכָּא — «царь», חַרְבָּא — «меч», на иврите חֶרֶב, а רַבְיָא — «ребёнок».",
            (("I Kings 3:16", "מַלְכָּא"), ("I Kings 3:24", "חַרְבָּא"), ("I Kings 3:25", "רַבְיָא")),
            ("חֶרֶב",),
        ),
        (
            "I Kings 18:20-46",
            "Elijah on Mount Carmel",
            "Elijah challenges the prophets of Baal on Mount Carmel, fire falls on his altar, "
            "and then the rain comes. אֶשְׁתָּא is “the fire”, Hebrew אֵשׁ, and after it "
            "comes מִטְרָא, “rain”, Hebrew מָטָר, out of עֲנָנָא, “the cloud”.",
            "Элияу бросает вызов пророкам Баала на горе Кармель, огонь падает на его "
            "жертвенник, а потом приходит дождь. אֶשְׁתָּא — «огонь», на иврите אֵשׁ, а после "
            "него приходит מִטְרָא, «дождь», на иврите מָטָר, из עֲנָנָא, «облака».",
            (
                ("I Kings 18:38", "אֶשְׁתָּא"),
                ("I Kings 18:41", "מִטְרָא"),
                ("I Kings 18:44", "עֲנָנָא"),
            ),
            ("אֵשׁ", "מָטָר"),
        ),
        (
            "II Kings 4:8-37",
            "Elisha and the Shunammite",
            "A woman of Shunem makes a room for Elisha, he promises her a son, and when the boy "
            "dies Elisha brings him back to life. עֲלִיַת כָּתְלָא is the walled upper room she "
            "builds, רַבְיָא is “the boy”, Hebrew הַנַּעַר, and בְרָא is “a son”.",
            "Женщина из Шунема устраивает комнату для Элиши, он обещает ей сына, а когда "
            "мальчик умирает, Элиша возвращает его к жизни. עֲלִיַת כָּתְלָא — комната наверху "
            "с каменными стенами, которую она строит, רַבְיָא — «мальчик», на иврите הַנַּעַר, "
            "а בְרָא — «сын».",
            (
                ("II Kings 4:10", "עֲלִיַת"),
                ("II Kings 4:10", "כָּתְלָא"),
                ("II Kings 4:18", "רַבְיָא"),
                ("II Kings 4:16", "בְרָא"),
            ),
            ("הַנַּעַר",),
        ),
        (
            "II Kings 5:1-27",
            "Naaman",
            "Naaman, the general of Aram, comes to Elisha to be healed of leprosy and is told "
            "to bathe in the Jordan. He must dip שְׁבַע זִמְנִין בְּיַרְדְנָא, “seven times in "
            "the Jordan”: זִמְנִין is “times”, Hebrew פְּעָמִים.",
            "Нааман, военачальник Арама, приходит к Элише исцелиться от проказы, и ему велят "
            "окунуться в Иордан. Он должен окунуться שְׁבַע זִמְנִין בְּיַרְדְנָא, «семь раз в "
            "Иордане»: זִמְנִין — «раз», на иврите פְּעָמִים.",
            (("II Kings 5:10", "שְׁבַע"), ("II Kings 5:10", "זִמְנִין"), ("II Kings 5:10", "בְּיַרְדְנָא")),
            ("פְּעָמִים",),
        ),
    ],
)

ESTHER_TARGUM = _passages(
    ESTHER,
    [
        (
            "Esther 1:1-22",
            "The Book of Esther",
            "Ahasuerus holds a great feast in Shushan, and Queen Vashti will not come when he "
            "calls; the Targum has Mordecai praying all week. מִשְׁתְּיָא is “the feast”, "
            "Hebrew מִשְׁתֶּה, and מַלְכְּתָא is “the queen”, Hebrew הַמַּלְכָּה.",
            "Ахашверош устраивает в Шушане большой пир, а царица Вашти не приходит на его "
            "зов; в таргуме Мордехай всю неделю молится. מִשְׁתְּיָא — «пир», на иврите "
            "מִשְׁתֶּה, а מַלְכְּתָא — «царица», на иврите הַמַּלְכָּה.",
            (("Esther 1:5", "מִשְׁתְּיָא"), ("Esther 1:9", "מַלְכְּתָא")),
            ("מִשְׁתֶּה", "הַמַּלְכָּה"),
        ),
        (
            "Esther 2:1-23",
            "The Book of Esther",
            "Esther is taken to the palace and the king loves her above all the women, and "
            "Mordecai uncovers a plot against the king. עוּלֵימְתָּא is “the young woman”, "
            "Hebrew נַעֲרָה, and what the king sets on Esther's head is דְדַהֲבָא, “of gold”, "
            f"Hebrew זָהָב: {Z_D}",
            "Эстер забирают во дворец, и царь любит её больше всех женщин, а Мордехай "
            "раскрывает заговор против царя. עוּלֵימְתָּא — «девушка», на иврите נַעֲרָה, а "
            "то, что царь возлагает на голову Эстер, — דְדַהֲבָא, «из золота», на иврите "
            f"זָהָב: {Z_D_RU}",
            (("Esther 2:3", "עוּלֵימְתָּא"), ("Esther 2:17", "דְדַהֲבָא")),
            ("נַעֲרָה", "זָהָב"),
        ),
        (
            "Esther 3:1-15",
            "The Book of Esther",
            "Haman is raised high, Mordecai will not bow to him, and Haman casts lots for the "
            "day to destroy the Jews. The lot is פּוּרָא, and the Targum explains it: הוּא "
            "עַדְבָא, “that is, the lot”. יְהוּדָאֵי are “the Jews”.",
            "Аман возвышен, Мордехай не кланяется ему, и Аман бросает жребий о дне, когда "
            "истребить иудеев. Жребий — פּוּרָא, и таргум объясняет: הוּא עַדְבָא, «то есть "
            "жребий». יְהוּדָאֵי — «иудеи».",
            (
                ("Esther 3:7", "פּוּרָא"),
                ("Esther 3:7", "הוּא"),
                ("Esther 3:7", "עַדְבָא"),
                ("Esther 3:6", "יְהוּדָאֵי"),
            ),
        ),
        (
            "Esther 4:1-17",
            "The Book of Esther",
            "Mordecai tears his clothes and puts on sackcloth, and Esther agrees to go to the "
            "king unasked. He wears לְבוּשָׁא דְשַׂק, “a garment of sackcloth”, and puts "
            "קִיטְמָא, “ashes”, Hebrew אֵפֶר, on his head.",
            "Мордехай разрывает одежды и надевает вретище, а Эстер соглашается идти к царю без "
            "зова. Он надевает לְבוּשָׁא דְשַׂק, «одежду из вретища», и посыпает голову "
            "קִיטְמָא, «пеплом», на иврите אֵפֶר.",
            (("Esther 4:1", "לְבוּשָׁא"), ("Esther 4:1", "דְשַׂק"), ("Esther 4:1", "קִיטְמָא")),
            ("אֵפֶר",),
        ),
        (
            "Esther 5:1-14",
            "The Book of Esther",
            "Esther comes before the king, he holds out his sceptre, and she asks him and Haman "
            "to a banquet; Haman puts up a gallows for Mordecai. תִּגְדָא is “the sceptre”, "
            "Hebrew שַׁרְבִיט, and צְלִיבָא is “the gallows”.",
            "Эстер входит к царю, он протягивает ей скипетр, и она зовёт его и Амана на пир; "
            "Аман ставит виселицу для Мордехая. תִּגְדָא — «скипетр», на иврите שַׁרְבִיט, а "
            "צְלִיבָא — «виселица».",
            (("Esther 5:2", "תִּגְדָא"), ("Esther 5:14", "צְלִיבָא")),
            ("שַׁרְבִיט",),
        ),
        (
            "Esther 6:1-14",
            "The Book of Esther",
            "The king cannot sleep, hears how Mordecai once saved him, and has Haman lead "
            "Mordecai through the city on the king's horse. שִׁינְתָא is “sleep”, Hebrew "
            "שְׁנָה, and סוּסְיָא is “the horse”, Hebrew סוּס.",
            "Царю не спится, он узнаёт, как Мордехай когда-то спас его, и велит Аману провести "
            "Мордехая по городу на царском коне. שִׁינְתָא — «сон», на иврите שְׁנָה, а "
            "סוּסְיָא — «конь», на иврите סוּס.",
            (("Esther 6:1", "שִׁינְתָא"), ("Esther 6:10", "סוּסְיָא")),
            ("שְׁנָה", "סוּס"),
        ),
        (
            "Esther 7:1-10",
            "The Book of Esther",
            "At Esther's second banquet she names her enemy, and Haman is hanged on what he "
            "built for Mordecai. She names הָמָן, and קֵיסָא is “the tree” he is hanged on, "
            "Hebrew עֵץ.",
            "На втором пиру Эстер называет своего врага, и Амана вешают на том, что он "
            "приготовил для Мордехая. Она называет הָמָן, а קֵיסָא — «дерево», на котором его "
            "вешают, на иврите עֵץ.",
            (("Esther 7:6", "הָמָן"), ("Esther 7:9", "קֵיסָא")),
            ("עֵץ",),
        ),
        (
            "Esther 8:1-17",
            "The Book of Esther",
            "The king gives Haman's ring to Mordecai, and new letters let the Jews defend "
            "themselves. דְעִזְקָתָא is “of the ring”, Hebrew טַבַּעַת, and Mordecai goes out "
            "בִּלְבוּשָׁא דְמַלְכוּתָא, “in royal clothing”.",
            "Царь отдаёт перстень Амана Мордехаю, и новые письма позволяют иудеям защищаться. "
            "דְעִזְקָתָא — «перстня», на иврите טַבַּעַת, а Мордехай выходит בִּלְבוּשָׁא "
            "דְמַלְכוּתָא, «в царской одежде».",
            (
                ("Esther 8:2", "דְעִזְקָתָא"),
                ("Esther 8:15", "בִּלְבוּשָׁא"),
                ("Esther 8:15", "דְמַלְכוּתָא"),
            ),
            ("טַבַּעַת",),
        ),
        (
            "Esther 9:1-10:3",
            "The Book of Esther",
            "The Jews prevail on the thirteenth of Adar, and Mordecai and Esther write that the "
            "days of Purim are to be kept every year. The month turns מִדָוָנָא לְחֶדְוָא, "
            "“from sorrow to joy”, Hebrew מִיָּגוֹן לְשִׂמְחָה, and the days are called "
            "פּוּרַיָא.",
            "Иудеи побеждают тринадцатого адара, и Мордехай и Эстер пишут, чтобы дни Пурима "
            "соблюдали каждый год. Месяц обращается מִדָוָנָא לְחֶדְוָא, «из скорби в радость», "
            "на иврите מִיָּגוֹן לְשִׂמְחָה, а эти дни называют פּוּרַיָא.",
            (
                ("Esther 9:22", "מִדָוָנָא"),
                ("Esther 9:22", "לְחֶדְוָא"),
                ("Esther 9:26", "פּוּרַיָא"),
            ),
            ("מִיָּגוֹן", "לְשִׂמְחָה"),
        ),
    ],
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
    passages: tuple[Passage, ...]


#: The three sets, in the order of the books.
GROUPS: tuple[Group, ...] = (
    Group(
        ONKELOS,
        "סיפורי התורה בתרגום אונקלוס",
        "Torah stories in Onkelos",
        "Истории Торы в переводе Онкелоса",
        "Twenty-three stories from the Torah, each a whole scene, in Targum Onkelos beside "
        "Metsudah's English: Abraham's visitors and the binding of Isaac, Jacob and Esau, "
        "the golden calf, the spies and Balaam's donkey. Best read after the shorter "
        "Onkelos passages.",
        "Двадцать три истории из Торы, каждая — целая сцена, в таргуме Онкелоса рядом с "
        "английским переводом «Мецуда»: гости Авраама и связывание Ицхака, Яаков и Эсав, "
        "золотой телец, разведчики и ослица Билама. Лучше читать после коротких отрывков "
        "Онкелоса.",
        ONKELOS_STORIES,
    ),
    Group(
        JONATHAN,
        "סיפורי הנביאים בתרגום יונתן",
        "Stories from the Prophets in Targum Jonathan",
        "Истории из Пророков в таргуме Йонатана",
        "Twelve stories from the Prophets, each a whole scene, in Targum Jonathan: the walls "
        "of Jericho, Deborah, Gideon, Samson, Hannah and Samuel, Solomon's judgement, Elijah "
        "on Carmel, and Elisha.",
        "Двенадцать историй из Пророков, каждая — целая сцена, в таргуме Йонатана: стены "
        "Иерихона, Двора, Гидеон, Шимшон, Хана и Шмуэль, суд Шломо, Элияу на Кармеле и "
        "Элиша.",
        JONATHAN_STORIES,
    ),
    Group(
        ESTHER,
        "מגילת אסתר בתרגום",
        "The Book of Esther in Aramaic",
        "Книга Эстер по-арамейски",
        "The Megillah a chapter at a time, in the Aramaic targum read beside it, which tells "
        "the story with the midrash woven in. Longer and harder than the Torah's targum.",
        "Мегила по главе, в арамейском таргуме, который читают рядом с ней и который "
        "рассказывает историю, вплетая в неё мидраш. Длиннее и труднее таргума Торы.",
        ESTHER_TARGUM,
    ),
)

#: Every row of every set, in reading order.
ALL: tuple[Passage, ...] = tuple(p for group in GROUPS for p in group.passages)


def row(passage: Passage) -> dict[str, Any]:
    """A catalogue row for one passage in Aramaic."""
    from targum.ingest.fetch import sefaria

    _prefix, credit, licence, licence_url, _author, author_en = TARGUM_OF[passage.book]
    publisher, english_licence, (note, note_ru) = ENGLISH_OF[passage.book]
    return {
        "id": passage.id,
        "title": passage.title,
        "english": passage.english,
        "author": f"{author_en} · {passage.book}",
        "language": "arc",
        "source": f"sefaria:arc:{passage.targum_ref}",
        "blurb": passage.blurb,
        "named": {"ru": passage.russian_name},
        "blurbs": {"ru": passage.russian},
        "tags": ["tanakh"],
        "kind": "prose",
        "register": "",
        "translations": [
            {
                "name": sefaria.version_for("en", passage.ref),
                "source": f"sefaria:en:{passage.ref}",
                "note": note,
                "notes": {"ru": note_ru},
                "publisher": publisher,
                "licence": english_licence,
            }
        ],
        "licence": licence,
        "credit": credit,
        "licence_url": licence_url,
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
    """Fetch the Aramaic of every passage from Sefaria and save it, by Hebrew verse, with
    the edition and licence each side was served under."""
    from targum.ingest.fetch import sefaria

    saved: dict[str, Any] = {"verses": {}, "editions": {}}
    for passage in ALL:
        for language, ref in (("arc", passage.targum_ref), ("en", passage.ref)):
            payload = sefaria._payload(ref, language)
            saved["editions"][f"{language}:{passage.book}"] = [
                payload["version"],
                payload["licence"],
            ]
            document = sefaria.document_from_payload(payload, ref, language)
            verses = [block for block in document.blocks if block.ref]
            if len(verses) != len(passage.verses):
                raise SystemExit(f"{ref}: {len(verses)} verses, not {len(passage.verses)}")
            if language == "arc":
                for verse, block in zip(passage.verses, verses, strict=True):
                    saved["verses"][verse] = block.text
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(saved['verses'])} verses saved to {path}")


def merge(rows: list[dict[str, Any]], groups: list[dict[str, Any]]) -> Path:
    """Merge rows and sets into the private catalogue, and say where it is."""
    from targum import catalogue as catalogue_module
    from targum.paths import write_atomic
    from targum.promote import merge_into_catalogue

    path = catalogue_module.catalogue_path()
    if path is None:
        raise SystemExit("No catalogue: set TARGUM_CATALOGUE or put one at ~/.targum.")
    for one in rows:
        merge_into_catalogue(one)
    loaded = json.loads(path.read_text(encoding="utf-8"))
    held = list(loaded.get("collections") or [])
    for group in groups:
        at = next((n for n, g in enumerate(held) if g.get("id") == group["id"]), None)
        if at is None:
            held.append(group)
        else:
            held[at] = {**held[at], **group}
    loaded["collections"] = held
    write_atomic(path, json.dumps(loaded, ensure_ascii=False, indent=2) + "\n")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--write", action="store_true", help="merge into the catalogue")
    parser.add_argument("--fixture", type=Path, help="save the passages from Sefaria here")
    args = parser.parse_args()
    if args.fixture:
        fixture(args.fixture)
        return

    rows = [row(passage) for passage in ALL]
    print(f"{len(rows)} rows in {len(GROUPS)} sets")
    for one in rows:
        print(f"  {one['id']}  {one['source']}")
    if not args.write:
        print("Nothing written. Add --write to merge into the catalogue.")
        return
    path = merge(rows, [collection(group) for group in GROUPS])
    print(f"Merged {len(rows)} rows and {len(GROUPS)} sets into {path}.")


if __name__ == "__main__":
    main()
