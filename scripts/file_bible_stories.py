"""File four sets of Bible stories a beginner likely knows already, in the Hebrew, a
short passage at a time and easiest first (targum-internal#772).

The Hebrew shelf held the Tanakh by book and the Torah by portion, and nothing a reader
starting on biblical Hebrew could finish in a sitting. These are the stories most
readers know from English: the Exodus and David and Goliath, the first stories of
Genesis, Joseph and his brothers, and Ruth and Jonah, in 53 passages of 4 to 14 verses.

Easiest first, by targum's own count (`easiest_first`): a passage's words are its
lemmas as the built Tanakh texts on this machine read them (`occurrences`), and a word
is known when it is among the 480 commonest lemmas of the Tanakh (`annotate/tanakh.json`,
bands 1 and 2, seventy per cent of its words) or was met in a story read before. The
sets, and the stories inside a set, go in the order that keeps the most words known; a
story's passages stay in the story's order. Measured on 2026-12-01 (`--measure`), as the
share of words known when each is reached:

    The Exodus, and David and Goliath  0.824   exodus 0.841, goliath 0.827
    Stories from Genesis               0.834   garden 0.858, cain 0.882, creation 0.836,
                                               flood 0.871, babel 0.833
    Joseph and his brothers            0.857
    Ruth and Jonah                     0.856   ruth 0.869, jonah 0.836

Nothing is written. A row is a range of the book as its own row reads it, the same
Hebrew edition (Tanach with Ta'amei Hamikra, public domain) and the same English: the
Metsudah translations (CC-BY) for the Torah, Samuel and Ruth, and the Koren Jerusalem
Bible (CC-BY-NC) for Jonah (targum-internal#774: Orthodox English only). Each line a row
is read with names words that are in it, and `tests/test_bible_stories.py` reads each one
in that verse of the saved edition. The
lines in Russian are drafts until ling-ru has read them.

The catalogue is private data, so this runs on the machine that holds it. It prints
what it would do unless given `--write`, and running it twice changes nothing.

    PYTHONPATH=src python scripts/file_bible_stories.py
    PYTHONPATH=src python scripts/file_bible_stories.py --write

`--fixture PATH` fetches the passages from Sefaria (free) and saves every verse, which is
how `tests/fixtures/sefaria/bible-stories.json` was made. `--measure` prints the counts
above from the built texts under `targum-out/library`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

#: Each book's name as its row, a Hebrew title and a Russian line give it.
BOOKS: dict[str, tuple[str, str]] = {
    "Genesis": ("בראשית", "Берешит"),
    "Exodus": ("שמות", "Шмот"),
    "I Samuel": ("שמואל א", "Шмуэль I"),
    "Jonah": ("יונה", "Йона"),
    "Ruth": ("רות", "Рут"),
}

#: Each English the passages are read beside, as the book's own row reads it.
METSUDAH_NOTE = (
    "A linear translation, made to be read beside the Hebrew.",
    "Подстрочный перевод, чтобы читать его рядом с ивритом.",
)
KOREN_NOTE = (
    "Harold Fisch's translation for Koren, an Orthodox publisher in Jerusalem.",
    "Перевод Гарольда Фиша для «Корен», ортодоксального издательства в Иерусалиме.",
)
#: Book -> (publisher, licence, note in English and Russian).
ENGLISH_OF: dict[str, tuple[str, str, tuple[str, str]]] = {
    "Genesis": ("Metsudah Publications", "CC-BY", METSUDAH_NOTE),
    "Exodus": ("Metsudah Publications", "CC-BY", METSUDAH_NOTE),
    "I Samuel": ("Metsudah Publications, Lakewood N.J.", "CC-BY", METSUDAH_NOTE),
    "Ruth": ("Metsudah Publications, Lakewood N.J.", "CC-BY", METSUDAH_NOTE),
    "Jonah": ("Koren Publishers Jerusalem, via Sefaria", "CC-BY-NC", KOREN_NOTE),
}

_RANGE = re.compile(r"^(?P<book>.+?) (?P<chapter>\d+):(?P<first>\d+)-(?P<last>\d+)$")


def hebrew_number(number: int) -> str:
    """A chapter or verse as a printed Bible numbers it: 15 is טו and 16 is טז."""
    if number == 15:
        return "טו"
    if number == 16:
        return "טז"
    tens, ones = divmod(number, 10)
    return "יכלמנסעפצ"[tens - 1 : tens] * (tens > 0) + "אבגדהוזחט"[ones - 1 : ones] * (ones > 0)


@dataclass(frozen=True)
class Passage:
    """One row: a range of a book, and the one line it is read with."""

    group: str
    number: int
    #: As Sefaria takes it, so it is the row's source and the English's too.
    ref: str
    story: str
    story_ru: str
    blurb: str
    #: The same line in Russian, quoting the same words and no others. A draft.
    russian: str
    #: The Hebrew words the line names, as (verse, word), spelled as the verse spells it.
    words: tuple[tuple[str, str], ...] = ()

    @property
    def id(self) -> str:
        return f"{self.group}-{self.number}"

    @property
    def tale(self) -> str:
        """The whole story a passage is part of, which is read in its own order."""
        return TALES.get(self.story, self.story)

    @property
    def place(self) -> tuple[str, int, int, int]:
        found = _RANGE.match(self.ref)
        assert found is not None, self.ref
        return (
            found["book"],
            int(found["chapter"]),
            int(found["first"]),
            int(found["last"]),
        )

    @property
    def book(self) -> str:
        return self.place[0]

    @property
    def span(self) -> str:
        _book, chapter, first, last = self.place
        return f"{chapter}:{first}–{last}"

    @property
    def citation(self) -> str:
        """The passage in Hebrew numbers: `בראשית ב, ח-יז`."""
        book, chapter, first, last = self.place
        return (
            f"{BOOKS[book][0]} {hebrew_number(chapter)}, "
            f"{hebrew_number(first)}-{hebrew_number(last)}"
        )

    @property
    def story_he(self) -> str:
        return STORY_HE[self.story]

    @property
    def title(self) -> str:
        """The story's name, and the passage after it: `גן עדן (בראשית ב, ח-יז)`."""
        return f"{self.story_he} ({self.citation})"

    @property
    def english(self) -> str:
        return f"{self.story} ({self.book} {self.span})"

    @property
    def russian_name(self) -> str:
        return f"{self.story_ru} ({BOOKS[self.book][1]} {self.span})"

    @property
    def verses(self) -> list[str]:
        book, chapter, first, last = self.place
        return [f"{book} {chapter}:{verse}" for verse in range(first, last + 1)]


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


EXODUS_DAVID = "bible-exodus-david"
GENESIS = "bible-genesis"
JOSEPH = "bible-joseph"
RUTH_JONAH = "bible-ruth-jonah"

BUSH, PLAGUES, SEA, GOLIATH = (
    "The burning bush",
    "The plagues",
    "Crossing the sea",
    "David and Goliath",
)
BUSH_RU, PLAGUES_RU, SEA_RU, GOLIATH_RU = (
    "Неопалимая купина",
    "Казни египетские",
    "Переход через море",
    "Давид и Голиаф",
)


def _passages(group: str, rows: Iterable[tuple[Any, ...]]) -> tuple[Passage, ...]:
    return tuple(Passage(group, n, *row) for n, row in enumerate(rows, 1))


EXODUS_DAVID_PASSAGES = _passages(
    EXODUS_DAVID,
    [
        (
            "Exodus 3:1-6",
            BUSH,
            BUSH_RU,
            "Moses sees a bush that burns and is not burnt up. סְנֶה is the bush, and אֵשׁ is fire.",
            "Моше видит куст, который горит и не сгорает. סְנֶה — куст, а אֵשׁ — огонь.",
            (("Exodus 3:2", "סְנֶה"), ("Exodus 3:2", "אֵשׁ")),
        ),
        (
            "Exodus 3:7-15",
            BUSH,
            BUSH_RU,
            "God sends Moses to Pharaoh and tells him his name: אֶהְיֶה אֲשֶׁר אֶהְיֶה, “I "
            "will be what I will be”.",
            "Бог посылает Моше к фараону и называет ему своё имя: אֶהְיֶה אֲשֶׁר אֶהְיֶה, "
            "«Я буду тем, кем буду».",
            (("Exodus 3:14", "אֶהְיֶה"), ("Exodus 3:14", "אֲשֶׁר")),
        ),
        (
            "Exodus 7:14-25",
            PLAGUES,
            PLAGUES_RU,
            "Moses strikes the Nile, and its water turns to blood. דָּם is blood, and "
            "יְאֹר is the Nile.",
            "Моше ударяет по Нилу, и вода превращается в кровь. דָּם — кровь, а יְאֹר — Нил.",
            (("Exodus 7:17", "דָם"), ("Exodus 7:17", "יְאֹר")),
        ),
        (
            "Exodus 12:29-36",
            PLAGUES,
            PLAGUES_RU,
            "At midnight the firstborn of Egypt die, and Pharaoh tells the Israelites to "
            "go. בְּכוֹר is “firstborn”.",
            "В полночь умирают первенцы Египта, и фараон велит израильтянам уходить. "
            "בְּכוֹר — «первенец».",
            (("Exodus 12:29", "בְּכוֹר"),),
        ),
        (
            "Exodus 14:10-20",
            SEA,
            SEA_RU,
            "Pharaoh's army comes up behind them at the sea, and the people are afraid. "
            "Moses tells them not to be: תִּירָאוּ is “be afraid”.",
            "Войско фараона настигает их у моря, и народ в страхе. Моше говорит им не "
            "бояться: תִּירָאוּ — «бойтесь».",
            (("Exodus 14:13", "תִּירָאוּ"),),
        ),
        (
            "Exodus 14:21-31",
            SEA,
            SEA_RU,
            "The sea splits, Israel crosses on dry land, and the water comes back over the "
            "Egyptians. יַבָּשָׁה is dry land.",
            "Море расступается, Израиль проходит по суше, и вода возвращается на египтян. "
            "יַבָּשָׁה — суша.",
            (("Exodus 14:22", "יַּבָּשָׁה"),),
        ),
        (
            "I Samuel 17:1-11",
            GOLIATH,
            GOLIATH_RU,
            "The Philistines and Israel face each other across a valley, and Goliath comes "
            "out to challenge them. אִישׁ הַבֵּנַיִם is a champion, “the man between”.",
            "Филистимляне и Израиль стоят друг против друга через долину, и Голиаф выходит "
            "бросить им вызов. אִישׁ הַבֵּנַיִם — единоборец, «человек между».",
            (("I Samuel 17:4", "אִישׁ"), ("I Samuel 17:4", "הַבֵּנַיִם")),
        ),
        (
            "I Samuel 17:12-23",
            GOLIATH,
            GOLIATH_RU,
            "Jesse sends David, his youngest, to take food to his brothers in the army. "
            "הַקָּטָן is “the youngest”.",
            "Ишай посылает Давида, своего младшего, отнести еду братьям в войско. "
            "הַקָּטָן — «младший».",
            (("I Samuel 17:14", "הַקָּטָן"),),
        ),
        (
            "I Samuel 17:24-37",
            GOLIATH,
            GOLIATH_RU,
            "David tells Saul he has fought a lion and a bear while keeping his father's "
            "sheep. אֲרִי is a lion and דּוֹב is a bear.",
            "Давид рассказывает Шаулю, что бился со львом и медведем, когда пас отцовских "
            "овец. אֲרִי — лев, а דּוֹב — медведь.",
            (("I Samuel 17:34", "אֲרִי"), ("I Samuel 17:34", "דּוֹב")),
        ),
        (
            "I Samuel 17:38-47",
            GOLIATH,
            GOLIATH_RU,
            "David takes off Saul's armour and goes out with five smooth stones. אֲבָנִים "
            "is “stones”.",
            "Давид снимает доспехи Шауля и выходит с пятью гладкими камнями. אֲבָנִים — «камни».",
            (("I Samuel 17:40", "אֲבָנִים"),),
        ),
        (
            "I Samuel 17:48-54",
            GOLIATH,
            GOLIATH_RU,
            "The stone sinks into Goliath's forehead and he falls. וַיִּפֹּל is “and he fell”.",
            "Камень вонзается Голиафу в лоб, и он падает. וַיִּפֹּל — «и упал».",
            (("I Samuel 17:49", "וַיִּפֹּל"),),
        ),
    ],
)

GARDEN, CAIN, CREATION, FLOOD, BABEL = (
    "The garden of Eden",
    "Cain and Abel",
    "The creation",
    "The flood",
    "The tower of Babel",
)
GARDEN_RU, CAIN_RU, CREATION_RU, FLOOD_RU, BABEL_RU = (
    "Эдемский сад",
    "Каин и Авель",
    "Сотворение мира",
    "Потоп",
    "Вавилонская башня",
)

GENESIS_PASSAGES = _passages(
    GENESIS,
    [
        (
            "Genesis 2:8-17",
            GARDEN,
            GARDEN_RU,
            "God plants a garden in Eden and puts the man there to work it and look after "
            "it. גַּן is “garden”, and עֵץ is “tree”.",
            "Бог насаждает сад в Эдене и поселяет там человека, чтобы он возделывал и "
            "хранил его. גַּן — «сад», а עֵץ — «дерево».",
            (("Genesis 2:8", "גַּן"), ("Genesis 2:9", "עֵץ")),
        ),
        (
            "Genesis 2:18-25",
            GARDEN,
            GARDEN_RU,
            "It is not good for the man to be alone, so God makes the woman. אִשָּׁה is "
            "“woman” and אִישׁ is “man”, and verse 23 puts them side by side.",
            "Нехорошо человеку быть одному, и Бог создаёт женщину. אִשָּׁה — «женщина», а "
            "אִישׁ — «мужчина», и стих 23 ставит их рядом.",
            (("Genesis 2:23", "אִשָּׁה"), ("Genesis 2:23", "אִישׁ")),
        ),
        (
            "Genesis 3:1-7",
            GARDEN,
            GARDEN_RU,
            "The snake talks the woman into eating from the tree, and the man eats too. "
            "נָחָשׁ is the snake, and וַיֹּאכַל is “and he ate”.",
            "Змей уговаривает женщину съесть плод с дерева, и мужчина тоже ест. נָחָשׁ — "
            "змей, а וַיֹּאכַל — «и он ел».",
            (("Genesis 3:1", "נָּחָשׁ"), ("Genesis 3:6", "וַיֹּאכַל")),
        ),
        (
            "Genesis 3:8-13",
            GARDEN,
            GARDEN_RU,
            "God calls to the man, and the man hides. אַיֶּכָּה is “where are you?”, one "
            "word in Hebrew.",
            "Бог зовёт человека, а тот прячется. אַיֶּכָּה — «где ты?», на иврите одно слово.",
            (("Genesis 3:9", "אַיֶּכָּה"),),
        ),
        (
            "Genesis 3:14-24",
            GARDEN,
            GARDEN_RU,
            "Each of them hears what will follow, and God sends the man out of the garden. "
            "אֲדָמָה is the ground, and אָדָם, the man, is named from it.",
            "Каждый слышит, что его ждёт, и Бог изгоняет человека из сада. אֲדָמָה — "
            "земля, и אָדָם, человек, назван по ней.",
            (("Genesis 3:17", "אֲדָמָה"), ("Genesis 3:17", "אָדָם")),
        ),
        (
            "Genesis 4:1-8",
            CAIN,
            CAIN_RU,
            "Cain and Abel bring offerings, and God accepts Abel's. Cain turns on his "
            "brother in the field. אָחִיו is “his brother”, and the story says it again "
            "and again.",
            "Каин и Авель приносят дары, и Бог принимает дар Авеля. Каин нападает на брата "
            "в поле. אָחִיו — «его брат», и рассказ повторяет это снова и снова.",
            (("Genesis 4:2", "אָחִיו"), ("Genesis 4:8", "אָחִיו")),
        ),
        (
            "Genesis 4:9-16",
            CAIN,
            CAIN_RU,
            "God asks Cain where his brother is. Cain answers הֲשֹׁמֵר אָחִי אָנֹכִי, “am I "
            "my brother's keeper?”",
            "Бог спрашивает Каина, где его брат. Каин отвечает: הֲשֹׁמֵר אָחִי אָנֹכִי, "
            "«разве я сторож брату моему?»",
            (
                ("Genesis 4:9", "הֲשֹׁמֵר"),
                ("Genesis 4:9", "אָחִי"),
                ("Genesis 4:9", "אָנֹכִי"),
            ),
        ),
        (
            "Genesis 1:1-5",
            CREATION,
            CREATION_RU,
            "In the beginning God creates the heavens and the earth, and then light. "
            "אֱלֹהִים is God, and אוֹר is light.",
            "В начале Бог творит небо и землю, а затем свет. אֱלֹהִים — Бог, а אוֹר — свет.",
            (("Genesis 1:1", "אֱלֹהִים"), ("Genesis 1:3", "אוֹר")),
        ),
        (
            "Genesis 1:6-13",
            CREATION,
            CREATION_RU,
            "The second and third days: the sky, then the sea and dry land, and plants. "
            "וַיְהִי כֵן, “and it was so”, follows what God says.",
            "Второй и третий дни: небесный свод, затем море и суша, и растения. וַיְהִי כֵן, "
            "«и стало так», следует за словами Бога.",
            (("Genesis 1:7", "וַיְהִי"), ("Genesis 1:7", "כֵן")),
        ),
        (
            "Genesis 1:14-23",
            CREATION,
            CREATION_RU,
            "The fourth and fifth days: lights in the sky, then fish and birds. יוֹם is "
            "“day” and לַיְלָה is “night”.",
            "Четвёртый и пятый дни: светила на небе, затем рыбы и птицы. יוֹם — «день», а "
            "לַיְלָה — «ночь».",
            (("Genesis 1:14", "יּוֹם"), ("Genesis 1:14", "לָּיְלָה")),
        ),
        (
            "Genesis 1:24-31",
            CREATION,
            CREATION_RU,
            "The sixth day: animals, and then people, made in God's image. אָדָם is a "
            "person, and the day ends טוֹב מְאֹד, “very good”.",
            "Шестой день: животные, а затем люди, созданные по образу Бога. אָדָם — "
            "человек, и день кончается словами טוֹב מְאֹד, «хорошо весьма».",
            (("Genesis 1:26", "אָדָם"), ("Genesis 1:31", "טוֹב"), ("Genesis 1:31", "מְאֹד")),
        ),
        (
            "Genesis 6:9-22",
            FLOOD,
            FLOOD_RU,
            "Noah is a righteous man, and God tells him to build an ark. תֵּבָה is the "
            "ark, and מַבּוּל is the flood.",
            "Ноах — праведный человек, и Бог велит ему построить ковчег. תֵּבָה — ковчег, "
            "а מַבּוּל — потоп.",
            (("Genesis 6:14", "תֵּבָה"), ("Genesis 6:17", "מַּבּוּל")),
        ),
        (
            "Genesis 7:1-10",
            FLOOD,
            FLOOD_RU,
            "Noah goes into the ark with his family and the animals. שְׁנַיִם is “two”, "
            "and verse 9 says it twice: two by two.",
            "Ноах входит в ковчег с семьёй и животными. שְׁנַיִם — «два», и стих 9 "
            "повторяет его дважды: по двое.",
            (("Genesis 7:9", "שְׁנַיִם"),),
        ),
        (
            "Genesis 7:11-24",
            FLOOD,
            FLOOD_RU,
            "Rain falls for forty days and forty nights, and the water covers the "
            "mountains. מַיִם is water, and this passage comes back to it again and again.",
            "Дождь идёт сорок дней и сорок ночей, и вода покрывает горы. מַיִם — вода, и "
            "этот отрывок возвращается к ней снова и снова.",
            (("Genesis 7:17", "מַּיִם"),),
        ),
        (
            "Genesis 8:1-14",
            FLOOD,
            FLOOD_RU,
            "The water goes down. Noah sends out a raven, and then a dove. יוֹנָה is the "
            "dove, the same word as Jonah's name.",
            "Вода спадает. Ноах выпускает ворона, а потом голубя. יוֹנָה — голубь, то же "
            "слово, что имя Йоны.",
            (("Genesis 8:8", "יּוֹנָה"),),
        ),
        (
            "Genesis 8:15-22",
            FLOOD,
            FLOOD_RU,
            "Noah leaves the ark and builds an altar, and God promises never again to "
            "curse the ground. צֵא is “go out”, the first word God says to him here.",
            "Ноах выходит из ковчега и строит жертвенник, и Бог обещает больше не "
            "проклинать землю. צֵא — «выйди», первое слово, которое Бог говорит ему здесь.",
            (("Genesis 8:16", "צֵא"),),
        ),
        (
            "Genesis 11:1-9",
            BABEL,
            BABEL_RU,
            "The whole earth speaks one language, and people set out to build a city and "
            "a tower. שָׂפָה is “language”, and הָבָה is “come, let us”.",
            "Вся земля говорит на одном языке, и люди начинают строить город и башню. "
            "שָׂפָה — «язык», а הָבָה — «давайте».",
            (("Genesis 11:1", "שָׂפָה"), ("Genesis 11:3", "הָבָה")),
        ),
    ],
)

BROTHERS, DREAMS, EGYPT = (
    "Joseph and his brothers",
    "Pharaoh's dreams",
    "The brothers in Egypt",
)
BROTHERS_RU, DREAMS_RU, EGYPT_RU = ("Йосеф и его братья", "Сны фараона", "Братья в Египте")

JOSEPH_PASSAGES = _passages(
    JOSEPH,
    [
        (
            "Genesis 37:1-11",
            BROTHERS,
            BROTHERS_RU,
            "Joseph dreams that his brothers will bow down to him, and they hate him for "
            "it. חֲלוֹם is “dream”.",
            "Йосефу снится, что братья поклонятся ему, и они ненавидят его за это. חֲלוֹם — «сон».",
            (("Genesis 37:5", "חֲלוֹם"),),
        ),
        (
            "Genesis 37:12-24",
            BROTHERS,
            BROTHERS_RU,
            "Joseph goes to find his brothers at their flocks. They see him coming and "
            "throw him into a pit. בּוֹר is the pit.",
            "Йосеф идёт искать братьев у стад. Они видят его издалека и бросают в яму. בּוֹר — яма.",
            (("Genesis 37:24", "בּוֹר"),),
        ),
        (
            "Genesis 37:25-36",
            BROTHERS,
            BROTHERS_RU,
            "The brothers sell Joseph to traders bound for Egypt, and bring his coat back "
            "to their father. מִצְרַיִם is Egypt, and כְּתֹנֶת is the coat.",
            "Братья продают Йосефа торговцам, идущим в Египет, и приносят отцу его рубашку. "
            "מִצְרַיִם — Египет, а כְּתֹנֶת — рубашка.",
            (("Genesis 37:36", "מִצְרָיִם"), ("Genesis 37:31", "כְּתֹנֶת")),
        ),
        (
            "Genesis 41:1-13",
            DREAMS,
            DREAMS_RU,
            "Years later Joseph is in prison in Egypt. Pharaoh dreams of seven fat cows "
            "and seven thin ones, and nobody can explain it. שֶׁבַע is “seven”.",
            "Прошли годы, и Йосеф в египетской тюрьме. Фараону снятся семь тучных коров и "
            "семь тощих, и никто не может это растолковать. שֶׁבַע — «семь».",
            (("Genesis 41:2", "שֶׁבַע"),),
        ),
        (
            "Genesis 41:14-24",
            DREAMS,
            DREAMS_RU,
            "Pharaoh sends for Joseph and tells him the dreams. פַּרְעֹה is Pharaoh, and "
            "וַיֹּאמֶר is “and he said”.",
            "Фараон посылает за Йосефом и рассказывает ему сны. פַּרְעֹה — фараон, а "
            "וַיֹּאמֶר — «и сказал».",
            (("Genesis 41:14", "פַּרְעֹה"), ("Genesis 41:15", "וַיֹּאמֶר")),
        ),
        (
            "Genesis 41:25-36",
            DREAMS,
            DREAMS_RU,
            "Joseph explains: seven years of plenty, then seven years of hunger. רָעָב is famine.",
            "Йосеф объясняет: семь лет изобилия, а потом семь лет голода. רָעָב — голод.",
            (("Genesis 41:27", "רָעָב"),),
        ),
        (
            "Genesis 41:37-46",
            DREAMS,
            DREAMS_RU,
            "Pharaoh puts Joseph over the whole land of Egypt. כָּל is “all”.",
            "Фараон ставит Йосефа над всей землёй Египта. כָּל — «весь, все».",
            (("Genesis 41:41", "כָּל"),),
        ),
        (
            "Genesis 42:1-8",
            EGYPT,
            EGYPT_RU,
            "The famine reaches Canaan, and Jacob sends his sons to Egypt for grain. "
            "Joseph knows them, and they do not know him. וַיַּכִּרֵם is “and he knew "
            "them”.",
            "Голод доходит до Ханаана, и Яаков посылает сыновей в Египет за зерном. Йосеф "
            "узнаёт их, а они его не узнают. וַיַּכִּרֵם — «и узнал их».",
            (("Genesis 42:7", "וַיַּכִּרֵם"),),
        ),
        (
            "Genesis 45:1-8",
            EGYPT,
            EGYPT_RU,
            "Joseph can hold back no longer and tells his brothers who he is. אֲנִי יוֹסֵף "
            "is “I am Joseph”.",
            "Йосеф больше не может сдерживаться и открывается братьям. אֲנִי יוֹסֵף — «я Йосеф».",
            (("Genesis 45:3", "אֲנִי"), ("Genesis 45:3", "יוֹסֵף")),
        ),
        (
            "Genesis 45:9-15",
            EGYPT,
            EGYPT_RU,
            "Joseph sends for his father and weeps with his brothers. אָבִי is “my father”.",
            "Йосеф посылает за отцом и плачет вместе с братьями. אָבִי — «мой отец».",
            (("Genesis 45:9", "אָבִי"),),
        ),
    ],
)

RUTH, JONAH = "Ruth", "Jonah"
RUTH_RU, JONAH_RU = "Рут", "Йона"

RUTH_JONAH_PASSAGES = _passages(
    RUTH_JONAH,
    [
        (
            "Ruth 1:1-7",
            RUTH,
            RUTH_RU,
            "A famine drives a family from Bethlehem to Moab. The father and both sons "
            "die, and Naomi is left with two daughters-in-law. Bethlehem is בֵּית לֶחֶם, "
            "“house of bread”.",
            "Голод уводит семью из Бейт-Лехема в Моав. Отец и оба сына умирают, и у Наоми "
            "остаются две невестки. Бейт-Лехем — בֵּית לֶחֶם, «дом хлеба».",
            (("Ruth 1:1", "בֵּית"), ("Ruth 1:1", "לֶחֶם")),
        ),
        (
            "Ruth 1:8-14",
            RUTH,
            RUTH_RU,
            "Naomi tells her daughters-in-law to go home. Orpah kisses her goodbye, and "
            "Ruth stays. שֹׁבְנָה is “go back”.",
            "Наоми велит невесткам возвращаться домой. Орпа прощается с ней поцелуем, а Рут "
            "остаётся. שֹׁבְנָה — «возвращайтесь».",
            (("Ruth 1:8", "שֹּׁבְנָה"),),
        ),
        (
            "Ruth 1:15-22",
            RUTH,
            RUTH_RU,
            "Ruth will not leave Naomi: where you go, I will go. עַמֵּךְ עַמִּי is “your "
            "people is my people”.",
            "Рут не покидает Наоми: куда ты пойдёшь, туда и я пойду. עַמֵּךְ עַמִּי — "
            "«твой народ — мой народ».",
            (("Ruth 1:16", "עַמֵּךְ"), ("Ruth 1:16", "עַמִּי")),
        ),
        (
            "Ruth 2:1-7",
            RUTH,
            RUTH_RU,
            "Ruth goes out to glean behind the harvesters, and the field she comes to "
            "belongs to Boaz. שָׂדֶה is “field”.",
            "Рут идёт собирать колосья за жнецами, и поле, на которое она приходит, "
            "принадлежит Боазу. שָׂדֶה — «поле».",
            (("Ruth 2:2", "שָּׂדֶה"),),
        ),
        (
            "Ruth 2:8-16",
            RUTH,
            RUTH_RU,
            "Boaz tells Ruth to stay in his field, and tells his workers to leave grain "
            "for her. Ruth asks why he is kind to a נָכְרִיָּה, a foreigner.",
            "Боаз велит Рут оставаться на его поле, а работникам — оставлять для неё "
            "колосья. Рут спрашивает, почему он добр к נָכְרִיָּה, чужеземке.",
            (("Ruth 2:10", "נָכְרִיָּה"),),
        ),
        (
            "Ruth 2:17-23",
            RUTH,
            RUTH_RU,
            "Ruth comes home with about an ephah of barley, and Naomi learns whose field "
            "it was. שְׂעֹרִים is barley.",
            "Рут приносит домой около эфы ячменя, и Наоми узнаёт, чьё это было поле. "
            "שְׂעֹרִים — ячмень.",
            (("Ruth 2:17", "שְׂעֹרִים"),),
        ),
        (
            "Ruth 3:1-7",
            RUTH,
            RUTH_RU,
            "Naomi sends Ruth down to the threshing floor at night, where Boaz will sleep. "
            "גֹּרֶן is the threshing floor.",
            "Наоми посылает Рут ночью на гумно, где будет спать Боаз. גֹּרֶן — гумно.",
            (("Ruth 3:2", "גֹּרֶן"),),
        ),
        (
            "Ruth 3:8-18",
            RUTH,
            RUTH_RU,
            "Boaz wakes at midnight and finds Ruth at his feet. He will marry her if the "
            "nearer relative will not. גֹאֵל is the redeemer, the relative who steps in.",
            "Боаз просыпается в полночь и находит Рут у своих ног. Он женится на ней, если "
            "не захочет более близкий родственник. גֹאֵל — выкупающий, родственник, "
            "который берёт на себя долг.",
            (("Ruth 3:9", "גֹאֵל"),),
        ),
        (
            "Ruth 4:1-10",
            RUTH,
            RUTH_RU,
            "At the city gate the other relative gives up his right, and Boaz takes the "
            "land and Ruth. נַעֲלוֹ is “his sandal”, which seals the deal.",
            "У городских ворот другой родственник отказывается от своего права, и Боаз "
            "берёт землю и Рут. נַעֲלוֹ — «его сандалия», которой скрепляют сделку.",
            (("Ruth 4:7", "נַעֲלוֹ"),),
        ),
        (
            "Ruth 4:11-22",
            RUTH,
            RUTH_RU,
            "Ruth and Boaz have a son, Obed, the grandfather of David. בֵּן is “son”.",
            "У Рут и Боаза рождается сын Овед, дед Давида. בֵּן — «сын».",
            (("Ruth 4:13", "בֵּן"),),
        ),
        (
            "Jonah 1:1-6",
            JONAH,
            JONAH_RU,
            "God sends Jonah to Nineveh, and Jonah runs the other way, onto a ship. A "
            "storm hits the sea. קוּם is “get up”.",
            "Бог посылает Йону в Ниневию, а Йона бежит в другую сторону, на корабль. На "
            "море поднимается буря. קוּם — «встань».",
            (("Jonah 1:2", "קוּם"),),
        ),
        (
            "Jonah 1:7-16",
            JONAH,
            JONAH_RU,
            "The sailors cast lots, the lot falls on Jonah, and they throw him into the "
            "sea. יָם is the sea.",
            "Моряки бросают жребий, жребий падает на Йону, и они бросают его в море. יָם — море.",
            (("Jonah 1:9", "יָּם"),),
        ),
        (
            "Jonah 2:1-11",
            JONAH,
            JONAH_RU,
            "A great fish swallows Jonah, and he prays from inside it. דָּג is fish. This "
            "is a poem, and harder than the rest.",
            "Большая рыба проглатывает Йону, и он молится из её чрева. דָּג — рыба. Это "
            "стихи, и они труднее остального.",
            (("Jonah 2:1", "דָּג"),),
        ),
        (
            "Jonah 3:1-10",
            JONAH,
            JONAH_RU,
            "This time Jonah goes to Nineveh. The city fasts and turns back, and God does "
            "not destroy it. עִיר is “city”.",
            "На этот раз Йона идёт в Ниневию. Город постится и раскаивается, и Бог не "
            "губит его. עִיר — «город».",
            (("Jonah 3:2", "עִיר"),),
        ),
        (
            "Jonah 4:1-11",
            JONAH,
            JONAH_RU,
            "Jonah is angry, and God answers him with a plant that grows up and dies in a "
            "night. קִיקָיוֹן is that plant.",
            "Йона гневается, и Бог отвечает ему растением, которое вырастает и гибнет за "
            "одну ночь. קִיקָיוֹן — это растение.",
            (("Jonah 4:6", "קִיקָיוֹן"),),
        ),
    ],
)

#: Stories told in more than one part, each read through in its own order.
TALES: dict[str, str] = {
    BUSH: "The Exodus",
    PLAGUES: "The Exodus",
    SEA: "The Exodus",
    BROTHERS: "Joseph",
    DREAMS: "Joseph",
    EGYPT: "Joseph",
}

#: Each story's name in Hebrew, as a row's title gives it before the passage.
STORY_HE: dict[str, str] = {
    BUSH: "הסנה הבוער",
    PLAGUES: "עשר המכות",
    SEA: "קריעת ים סוף",
    GOLIATH: "דוד וגלית",
    GARDEN: "גן עדן",
    CAIN: "קין והבל",
    CREATION: "בריאת העולם",
    FLOOD: "המבול",
    BABEL: "מגדל בבל",
    BROTHERS: "יוסף ואחיו",
    DREAMS: "חלומות פרעה",
    EGYPT: "האחים במצרים",
    RUTH: "מגילת רות",
    JONAH: "יונה הנביא",
}

#: The four sets, easiest first.
GROUPS: tuple[Group, ...] = (
    Group(
        EXODUS_DAVID,
        "יציאת מצרים, ודוד וגלית",
        "The Exodus, and David and Goliath",
        "Исход, и Давид и Голиаф",
        "The burning bush, the plagues, the sea, and David and Goliath, in the Hebrew, a "
        "short passage at a time. The first of four sets of Bible stories for readers "
        "starting on biblical Hebrew, and the one with the most common words.",
        "Неопалимая купина, казни, море, и Давид и Голиаф на иврите, по короткому "
        "отрывку. Первый из четырёх сборников библейских рассказов для тех, кто начинает "
        "читать библейский иврит, и в нём больше всего частых слов.",
        EXODUS_DAVID_PASSAGES,
    ),
    Group(
        GENESIS,
        "סיפורים מבראשית",
        "Stories from Genesis",
        "Рассказы из книги Берешит",
        "The garden of Eden, Cain and Abel, the creation, the flood and the tower of "
        "Babel, a short passage at a time. Best read after The Exodus, and David and "
        "Goliath.",
        "Эдемский сад, Каин и Авель, сотворение мира, потоп и Вавилонская башня, по "
        "короткому отрывку. Лучше читать после сборника «Исход, и Давид и Голиаф».",
        GENESIS_PASSAGES,
    ),
    Group(
        JOSEPH,
        "יוסף ואחיו",
        "Joseph and his brothers",
        "Йосеф и его братья",
        "Joseph's dreams, the pit, Pharaoh's dreams and the brothers in Egypt, a short "
        "passage at a time. Best read after Stories from Genesis.",
        "Сны Йосефа, яма, сны фараона и братья в Египте, по короткому отрывку. Лучше "
        "читать после «Рассказов из книги Берешит».",
        JOSEPH_PASSAGES,
    ),
    Group(
        RUTH_JONAH,
        "רות ויונה",
        "Ruth and Jonah",
        "Рут и Йона",
        "Two short books whole, a passage at a time: Ruth, who stays with Naomi, and "
        "Jonah, who runs from God. Best read after Joseph and his brothers.",
        "Две короткие книги целиком, по отрывку: Рут, которая остаётся с Наоми, и Йона, "
        "который бежит от Бога. Лучше читать после сборника «Йосеф и его братья».",
        RUTH_JONAH_PASSAGES,
    ),
)

#: Every row of every set, in reading order.
ALL: tuple[Passage, ...] = tuple(p for group in GROUPS for p in group.passages)


# -- the measure ---------------------------------------------------------------------

#: The bands of the Tanakh's own table counted as known from the start: the 480
#: commonest lemmas, seventy per cent of its words.
KNOWN_BANDS = 2


def known_share(lemmas: Sequence[str], seen: set[str], bands: Mapping[str, int]) -> float:
    """The share of a run of words a reader knows: a common lemma or one met already."""
    if not lemmas:
        return 0.0
    known = sum(1 for lemma in lemmas if bands.get(lemma, 99) <= KNOWN_BANDS or lemma in seen)
    return known / len(lemmas)


def easiest_first(
    groups: Mapping[str, Mapping[str, Sequence[str]]],
    bands: Mapping[str, int],
) -> list[tuple[str, float, list[tuple[str, float]]]]:
    """The sets, and the stories inside each, in the order that keeps the most words known.

    `groups` is set -> story -> the story's lemmas, in reading order. Each step takes the
    set (and then the story) with the largest share known given everything read before
    it, so the path climbs as gently as the stories allow. A story stays whole.
    """
    seen: set[str] = set()
    out: list[tuple[str, float, list[tuple[str, float]]]] = []
    left = {name: dict(stories) for name, stories in groups.items()}
    while left:
        name = max(
            left,
            key=lambda g: known_share([w for s in left[g].values() for w in s], seen, bands),
        )
        stories = left.pop(name)
        share = known_share([w for s in stories.values() for w in s], seen, bands)
        order: list[tuple[str, float]] = []
        while stories:
            story = max(stories, key=lambda s: known_share(stories[s], seen, bands))
            order.append((story, known_share(stories[story], seen, bands)))
            seen.update(stories.pop(story))
        out.append((name, share, order))
    return out


def measure(lemmas_of: Callable[[str], list[str]]) -> None:
    """Print `easiest_first` over the four sets, from the built texts."""
    from targum.annotate.biblical import _table

    bands, _ = _table()
    groups: dict[str, dict[str, list[str]]] = {}
    for group in GROUPS:
        stories = groups.setdefault(group.id, {})
        for passage in group.passages:
            words = stories.setdefault(passage.tale, [])
            for verse in passage.verses:
                words.extend(lemmas_of(verse))
    for name, share, stories in easiest_first(groups, bands):
        print(f"{name:20} {share:.3f}")
        for story, known in stories:
            print(f"    {story:28} {known:.3f}")


def _built_lemmas(library: Path) -> Callable[[str], list[str]]:
    """Each verse's lemmas, read off the built texts of the five books (`occurrences`)."""
    from targum.occurrences import text_occurrences

    folders = {
        "Genesis": "בראשית-he",
        "Exodus": "שמות-he",
        "I Samuel": "שמואל-א-he",
        "Jonah": "יונה-he",
        "Ruth": "רות-he",
    }
    by_verse: dict[str, list[str]] = {}
    for folder in folders.values():
        counted = text_occurrences(library / folder)
        if counted is None:
            raise SystemExit(f"{library / folder} is not built here.")
        refs = [ref for _section, ref in counted.places]
        for lemma, flat in counted.lemmas.items():
            for place, times in zip(flat[0::2], flat[1::2], strict=True):
                if place < len(refs) and refs[place]:
                    by_verse.setdefault(refs[place], []).extend([lemma] * times)
    return lambda verse: by_verse.get(verse, [])


# -- the rows ------------------------------------------------------------------------


def row(passage: Passage) -> dict[str, Any]:
    """A catalogue row for one passage."""
    from targum.ingest.fetch import sefaria

    publisher, licence, (note, note_ru) = ENGLISH_OF[passage.book]
    return {
        "id": passage.id,
        "title": passage.title,
        "english": passage.english,
        "author": BOOKS[passage.book][0],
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
                "name": sefaria.version_for("en", passage.ref),
                "source": f"sefaria:en:{passage.ref}",
                "note": note,
                "notes": {"ru": note_ru},
                "publisher": publisher,
                "licence": licence,
            }
        ],
        "licence": "Public Domain",
        "credit": "Tanach with Ta'amei Hamikra, via Sefaria",
        "licence_url": "http://www.tanach.us/Tanach.xml",
    }


def collection(group: Group) -> dict[str, Any]:
    """One set, in reading order, behind the Tanakh door."""
    return {
        "id": group.id,
        "title": group.title,
        "english": group.english,
        "blurb": group.blurb,
        "named": {"ru": group.russian},
        "blurbs": {"ru": group.blurb_ru},
        "members": [passage.id for passage in group.passages],
        "ordered": True,
        "door": "tanakh",
        "swipe": True,
    }


def fixture(path: Path) -> None:
    """Fetch every verse of every set from Sefaria, both sides, and save them."""
    from targum.ingest.fetch import sefaria

    saved: dict[str, dict[str, str]] = {}
    for passage in ALL:
        for language in ("he", "en"):
            document = sefaria.document_from_payload(
                sefaria._payload(passage.ref, language), passage.ref, language
            )
            for block in document.blocks:
                if block.ref:
                    saved.setdefault(block.ref, {})[language] = block.text
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(saved)} verses saved to {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--write", action="store_true", help="merge into the catalogue")
    parser.add_argument("--fixture", type=Path, help="save the passages from Sefaria here")
    parser.add_argument(
        "--measure",
        type=Path,
        nargs="?",
        const=Path("targum-out/library"),
        help="print the easiest-first counts from the built texts in this library",
    )
    args = parser.parse_args()
    if args.fixture:
        fixture(args.fixture)
        return
    if args.measure:
        measure(_built_lemmas(args.measure))
        return

    from targum import catalogue as catalogue_module
    from targum.paths import write_atomic
    from targum.promote import merge_into_catalogue

    path = catalogue_module.catalogue_path()
    if path is None:
        raise SystemExit("No catalogue: set TARGUM_CATALOGUE or put one at ~/.targum.")
    rows = [row(passage) for passage in ALL]
    print(f"{len(rows)} rows in {len(GROUPS)} sets")
    for one in rows:
        print(f"  {one['id']}  {one['source']}")
    if not args.write:
        print("Nothing written. Add --write to merge into", path)
        return
    for one in rows:
        merge_into_catalogue(one)
    loaded = json.loads(path.read_text(encoding="utf-8"))
    groups = list(loaded.get("collections") or [])
    for group in (collection(g) for g in GROUPS):
        at = next((n for n, g in enumerate(groups) if g.get("id") == group["id"]), None)
        if at is None:
            groups.append(group)
        else:
            groups[at] = {**groups[at], **group}
    loaded["collections"] = groups
    write_atomic(path, json.dumps(loaded, ensure_ascii=False, indent=2) + "\n")
    print(f"Merged {len(rows)} rows and {len(GROUPS)} sets into {path}.")


if __name__ == "__main__":
    main()
