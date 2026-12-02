"""File the Bible stories for beginners in Aramaic: the same 53 passages as
`file_bible_stories.py`, in the targum read beside each book (targum-internal#772).

David, 2026-12-01: "Onkelos twins of #772". A reader who has read the burning bush or
Jonah's fish in the Hebrew reads the same verses again in Aramaic, in the same four sets
and the same order, with the same English beside them. A Hebrew reader already knows
what every verse says, so each line points at how the Aramaic says it: the ־א that is
"the", ית for את, ד־ for "of", and where Hebrew ש, צ and ז are Aramaic ת, ע and ד.

Which targum: Onkelos for Genesis and Exodus (Torat Emet, CC-BY-NC, served through
`sefaria.COMMONS`), Targum Jonathan for I Samuel and Jonah, and the Aramaic targum to
Ruth, the last three from the Mikraot Gedolot (public domain). Each licence is asserted
again on every fetch (`sefaria._payload`), and every one of the 53 passages passed it on
2026-12-01, so no passage is left out. Each targum is numbered verse for verse as its
book is, so the row pairs with the book's own English by numbering (`parallel_key`).

Nothing is written. Aramaic is never written by a model (design.md §12, 2026-10-25): a
row is a range of the edition, and every Aramaic word a line names is a word of the
verse it is pinned to, as `tests/test_aramaic_twins.py` reads it in the saved edition.
The story in each line is the Hebrew row's own; the Russian is a draft for ling-ru.

The catalogue is private data, so this runs on the machine that holds it. It prints
what it would do unless given `--write`, and running it twice changes nothing.

    PYTHONPATH=src python scripts/file_aramaic_twins.py
    PYTHONPATH=src python scripts/file_aramaic_twins.py --write

`--fixture PATH` fetches the Aramaic of every passage from Sefaria (free) and saves it,
keyed by the Hebrew verse, which is how `tests/fixtures/sefaria/aramaic-twins.json` was
made.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))


def _hebrew_sets() -> ModuleType:
    """The Hebrew sets these are the twins of, from the script beside this one."""
    name = "file_bible_stories"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, Path(__file__).parent / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


hebrew = _hebrew_sets()

#: Book -> (how Sefaria titles its targum before the reference, its edition's credit,
#: its licence, the licence's address, the row's author line in Hebrew and in English).
TARGUM_OF: dict[str, tuple[str, str, str, str, str, str]] = {
    "Genesis": (
        "",
        "Targum Onkelos, Torat Emet, via Sefaria",
        "CC-BY-NC",
        "https://creativecommons.org/licenses/by-nc/4.0/",
        "תרגום אונקלוס",
        "Targum Onkelos",
    ),
    "Exodus": (
        "",
        "Targum Onkelos, Torat Emet, via Sefaria",
        "CC-BY-NC",
        "https://creativecommons.org/licenses/by-nc/4.0/",
        "תרגום אונקלוס",
        "Targum Onkelos",
    ),
    "I Samuel": (
        "Targum Jonathan on ",
        "Mikraot Gedolot, via Sefaria",
        "Public Domain",
        "https://www.sefaria.org/Targum_Jonathan_on_I_Samuel",
        "תרגום יונתן",
        "Targum Jonathan",
    ),
    "Jonah": (
        "Targum Jonathan on ",
        "Mikraot Gedolot, via Sefaria",
        "Public Domain",
        "https://www.sefaria.org/Targum_Jonathan_on_Jonah",
        "תרגום יונתן",
        "Targum Jonathan",
    ),
    "Ruth": (
        "Aramaic Targum to ",
        "Mikraot Gedolot, via Sefaria",
        "Public Domain",
        "https://www.sefaria.org/Aramaic_Targum_to_Ruth",
        "תרגום רות",
        "The Targum to Ruth",
    ),
}

#: Where the Hebrew row's line names no story before its first Hebrew word.
STORY_OF: dict[str, tuple[str, str]] = {
    "bible-exodus-david-2": (
        "God tells Moses his name and sends him to Pharaoh.",
        "Бог открывает Моше своё имя и посылает его к фараону.",
    ),
}

_SENTENCE = re.compile(r"(?<=[.?])\s+")
_HEBREW_LETTER = re.compile(r"[֐-׿]")


def story_of(line: str) -> str:
    """A Hebrew row's line up to its first sentence that names a Hebrew word: the story."""
    out: list[str] = []
    for sentence in _SENTENCE.split(line):
        if _HEBREW_LETTER.search(sentence):
            break
        out.append(sentence)
    return " ".join(out)


@dataclass(frozen=True)
class Twin:
    """One row: a Hebrew passage's verses in its targum, and the line it is read with."""

    #: The Hebrew passage it is the twin of.
    of: Any
    #: What the Aramaic shows, in English and in Russian (a draft).
    note: str
    note_ru: str
    #: The Aramaic words the line names, as (verse, word), spelled as the verse spells it.
    words: tuple[tuple[str, str], ...]
    #: The Hebrew the line compares a word to. Nothing else in Hebrew letters is quoted.
    hebrew: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return f"aramaic-{self.of.id.removeprefix('bible-')}"

    @property
    def ref(self) -> str:
        """As Sefaria takes it: `Genesis 1:1-5`, `Targum Jonathan on Jonah 2:1-11`."""
        return TARGUM_OF[self.of.book][0] + self.of.ref

    @property
    def blurb(self) -> str:
        story = STORY_OF.get(self.of.id, (story_of(self.of.blurb), ""))[0]
        return f"{story} {self.note}"

    @property
    def russian(self) -> str:
        story = STORY_OF.get(self.of.id, ("", story_of(self.of.russian)))[1]
        return f"{story} {self.note_ru}"

    @property
    def title(self) -> str:
        """The Hebrew row's story, and the targum and passage after it:
        `יוסף ואחיו (תרגום אונקלוס, בראשית לז, א-יא)`."""
        return f"{self.of.story_he} ({TARGUM_OF[self.of.book][4]}, {self.of.citation})"

    @property
    def english(self) -> str:
        return f"{self.of.english}, in Aramaic"

    @property
    def russian_name(self) -> str:
        return f"{self.of.russian_name}, по-арамейски"


def _twins(group: str, rows: list[tuple[Any, ...]]) -> tuple[Twin, ...]:
    passages = next(g for g in hebrew.GROUPS if g.id == group).passages
    assert len(rows) == len(passages), group
    return tuple(Twin(p, *row) for p, row in zip(passages, rows, strict=True))


THE = "The ־א at the end is “the”."
THE_RU = "־א на конце значит «этот, тот самый»."
S_T = "where Hebrew has ש, Aramaic often has ת."
S_T_RU = "где в иврите ש, в арамейском часто ת."
TSADI_AYIN = "where Hebrew has צ, Aramaic often has ע."
TSADI_AYIN_RU = "где в иврите צ, в арамейском часто ע."
Z_D = "where Hebrew has ז, Aramaic often has ד."
Z_D_RU = "где в иврите ז, в арамейском часто ד."

EXODUS_DAVID = _twins(
    hebrew.EXODUS_DAVID,
    [
        (
            f"אַסָנָא is “the bush”, Hebrew סְנֶה, and אֶשָׁתָא is its fire, Hebrew אֵשׁ. {THE}",
            f"אַסָנָא — «куст», на иврите סְנֶה, а אֶשָׁתָא — его огонь, на иврите אֵשׁ. {THE_RU}",
            (("Exodus 3:2", "אַסָנָא"), ("Exodus 3:2", "אֶשָׁתָא")),
            ("סְנֶה", "אֵשׁ"),
        ),
        (
            f"Onkelos keeps the name אֶהְיֶה in Hebrew. אַרְעָא is “the land”, Hebrew אֶרֶץ: {TSADI_AYIN}",
            f"Онкелос оставляет имя אֶהְיֶה на иврите. אַרְעָא — «земля», на иврите אֶרֶץ: {TSADI_AYIN_RU}",
            (("Exodus 3:14", "אֶהְיֶה"), ("Exodus 3:8", "אַרְעָא")),
            ("אֶרֶץ",),
        ),
        (
            "נַהֲרָא is “the river”, Hebrew יְאֹר, and מַיָא is “the water”, Hebrew מַיִם.",
            "נַהֲרָא — «река», на иврите יְאֹר, а מַיָא — «вода», на иврите מַיִם.",
            (("Exodus 7:15", "נַהֲרָא"), ("Exodus 7:15", "מַיָא")),
            ("יְאֹר", "מַיִם"),
        ),
        (
            "לֵילְיָא is “the night”, Hebrew הַלַּיְלָה, and בּוּכְרָא is “the firstborn”, Hebrew בְּכוֹר.",
            "לֵילְיָא — «ночь», на иврите הַלַּיְלָה, а בּוּכְרָא — «первенец», на иврите בְּכוֹר.",
            (("Exodus 12:29", "לֵילְיָא"), ("Exodus 12:29", "בּוּכְרָא")),
            ("הַלַּיְלָה", "בְּכוֹר"),
        ),
        (
            "יוֹמָא is “the day”, Hebrew הַיּוֹם, and עֲנָנָא is “the cloud”, Hebrew הֶעָנָן.",
            "יוֹמָא — «день», на иврите הַיּוֹם, а עֲנָנָא — «облако», на иврите הֶעָנָן.",
            (("Exodus 14:13", "יוֹמָא"), ("Exodus 14:19", "עֲנָנָא")),
            ("הַיּוֹם", "הֶעָנָן"),
        ),
        (
            "יַמָּא is “the sea”, Hebrew הַיָּם. וַחֲזָא is “and saw”: Aramaic sees with חֲזָא "
            "where Hebrew has רָאָה.",
            "יַמָּא — «море», на иврите הַיָּם. וַחֲזָא — «и увидел»: в арамейском «видеть» — "
            "חֲזָא, а в иврите רָאָה.",
            (("Exodus 14:21", "יַמָּא"), ("Exodus 14:31", "וַחֲזָא")),
            ("הַיָּם", "רָאָה"),
        ),
        (
            "גַבְרָא is “the man”, Hebrew אִישׁ, and מַלְכָּא is “the king”, Hebrew מֶלֶךְ.",
            "גַבְרָא — «человек, муж», на иврите אִישׁ, а מַלְכָּא — «царь», на иврите מֶלֶךְ.",
            (("I Samuel 17:4", "גַבְרָא"), ("I Samuel 17:8", "מַלְכָּא")),
            ("אִישׁ", "מֶלֶךְ"),
        ),
        (
            f"אֲזַל is “went”, Hebrew הָלַךְ, and תַב is “came back”, Hebrew שָׁב: {S_T}",
            f"אֲזַל — «пошёл», на иврите הָלַךְ, а תַב — «вернулся», на иврите שָׁב: {S_T_RU}",
            (("I Samuel 17:15", "אֲזַל"), ("I Samuel 17:15", "תַב")),
            ("הָלַךְ", "שָׁב"),
        ),
        (
            "עָנָא is the flock David kept, Hebrew צֹאן, and אֲבוּהִי is “his father”, Hebrew אָבִיו.",
            "עָנָא — стадо, которое пас Давид, на иврите צֹאן, а אֲבוּהִי — «его отец», на иврите אָבִיו.",
            (("I Samuel 17:28", "עָנָא"), ("I Samuel 17:25", "אֲבוּהִי")),
            ("צֹאן", "אָבִיו"),
        ),
        (
            "אַבְנַיָא are “the stones”, Hebrew אֲבָנִים. דִשְׁמַיָא is “of the heavens”: "
            "the ד at its front is “of”.",
            "אַבְנַיָא — «камни», на иврите אֲבָנִים. דִשְׁמַיָא — «небесный»: ד в начале "
            "слова значит «принадлежащий».",
            (("I Samuel 17:40", "אַבְנַיָא"), ("I Samuel 17:44", "דִשְׁמַיָא")),
            ("אֲבָנִים",),
        ),
        (
            "אַבְנָא is “the stone”. פְּלִשְׁתָּאָה is “the Philistine” and פְּלִשְׁתָּאֵי "
            "“the Philistines”: a people's name ends in ־אָה for one and ־אֵי for many.",
            "אַבְנָא — «камень». פְּלִשְׁתָּאָה — «филистимлянин», а פְּלִשְׁתָּאֵי — "
            "«филистимляне»: название народа кончается на ־אָה в единственном числе и на "
            "־אֵי во множественном.",
            (
                ("I Samuel 17:49", "אַבְנָא"),
                ("I Samuel 17:48", "פְּלִשְׁתָּאָה"),
                ("I Samuel 17:51", "פְּלִשְׁתָּאֵי"),
            ),
        ),
    ],
)

GENESIS = _twins(
    hebrew.GENESIS,
    [
        (
            f"The third river is תְּלִיתָאָה, Hebrew הַשְּׁלִישִׁי: {S_T}",
            f"Третья река — תְּלִיתָאָה, на иврите הַשְּׁלִישִׁי: {S_T_RU}",
            (("Genesis 2:14", "תְּלִיתָאָה"),),
            ("הַשְּׁלִישִׁי",),
        ),
        (
            "אִתְּתָא is “the woman”, Hebrew אִשָּׁה, with the same ש→ת.",
            "אִתְּתָא — «женщина», на иврите אִשָּׁה, с той же заменой ש→ת.",
            (("Genesis 2:22", "אִתְּתָא"),),
            ("אִשָּׁה",),
        ),
        (
            "חִוְיָא is “the snake”: Aramaic has its own word for Hebrew נָחָשׁ.",
            "חִוְיָא — «змей»: у арамейского своё слово для ивритского נָחָשׁ.",
            (("Genesis 3:1", "חִוְיָא"),),
            ("נָחָשׁ",),
        ),
        (
            "אֲנָא is “I”, Hebrew אָנֹכִי, and עִמִּי is “with me”, Hebrew עִמָּדִי.",
            "אֲנָא — «я», на иврите אָנֹכִי, а עִמִּי — «со мной», на иврите עִמָּדִי.",
            (("Genesis 3:10", "אֲנָא"), ("Genesis 3:12", "עִמִּי")),
            ("אָנֹכִי", "עִמָּדִי"),
        ),
        (
            "לַחְמָא is “bread”, Hebrew לֶחֶם, and אִמָּא is “mother”, Hebrew אֵם.",
            "לַחְמָא — «хлеб», на иврите לֶחֶם, а אִמָּא — «мать», на иврите אֵם.",
            (("Genesis 3:19", "לַחְמָא"), ("Genesis 3:20", "אִמָּא")),
            ("לֶחֶם", "אֵם"),
        ),
        (
            f"Abel keeps עָנָא, Hebrew צֹאן: {TSADI_AYIN} אֲחוֹהִי is “his brother”, Hebrew אָחִיו.",
            f"Авель пасёт עָנָא, на иврите צֹאן: {TSADI_AYIN_RU} אֲחוֹהִי — «его брат», на иврите אָחִיו.",
            (("Genesis 4:2", "עָנָא"), ("Genesis 4:2", "אֲחוֹהִי")),
            ("צֹאן", "אָחִיו"),
        ),
        (
            "וִיתֵיב is “and he settled”, Hebrew וַיֵּשֶׁב, with ש→ת again.",
            "וִיתֵיב — «и поселился», на иврите וַיֵּשֶׁב, снова с ש→ת.",
            (("Genesis 4:16", "וִיתֵיב"),),
            ("וַיֵּשֶׁב",),
        ),
        (
            f"שְׁמַיָּא is “the heavens” and אַרְעָא “the earth”, Hebrew הַשָּׁמַיִם and הָאָרֶץ. {THE}",
            f"שְׁמַיָּא — «небо», а אַרְעָא — «земля», на иврите הַשָּׁמַיִם и הָאָרֶץ. {THE_RU}",
            (("Genesis 1:1", "שְׁמַיָּא"), ("Genesis 1:1", "אַרְעָא")),
            ("הַשָּׁמַיִם", "הָאָרֶץ"),
        ),
        (
            "וַעֲבַד is “and made”, Hebrew וַיַּעַשׂ, and יָת is Hebrew אֵת, before the thing made.",
            "וַעֲבַד — «и сделал», на иврите וַיַּעַשׂ, а יָת — ивритское אֵת перед тем, что сделано.",
            (("Genesis 1:7", "וַעֲבַד"), ("Genesis 1:7", "יָת")),
            ("וַיַּעַשׂ", "אֵת"),
        ),
        (
            "נְהוֹרַיָּא are “the lights”, Hebrew מְאֹרֹת, and לֵילְיָא is “the night”.",
            "נְהוֹרַיָּא — «светила», на иврите מְאֹרֹת, а לֵילְיָא — «ночь».",
            (("Genesis 1:16", "נְהוֹרַיָּא"), ("Genesis 1:14", "לֵילְיָא")),
            ("מְאֹרֹת",),
        ),
        (
            f"דְּכַר is “male”, Hebrew זָכָר: {Z_D}",
            f"דְּכַר — «мужской пол», на иврите זָכָר: {Z_D_RU}",
            (("Genesis 1:27", "דְּכַר"),),
            ("זָכָר",),
        ),
        (
            f"תֵבוֹתָא is “the ark”, Hebrew תֵּבָה. Its length is תְּלַת hundred cubits, Hebrew שְׁלֹשׁ: {S_T}",
            f"תֵבוֹתָא — «ковчег», на иврите תֵּבָה. Его длина — תְּלַת сотни локтей, на "
            f"иврите שְׁלֹשׁ: {S_T_RU}",
            (("Genesis 6:15", "תֵבוֹתָא"), ("Genesis 6:15", "תְּלַת")),
            ("תֵּבָה", "שְׁלֹשׁ"),
        ),
        (
            "בְּעִירָא is “the animals”, Hebrew בְּהֵמָה, and דְּכַר is “male” again.",
            "בְּעִירָא — «скот», на иврите בְּהֵמָה, а דְּכַר — снова «мужской пол».",
            (("Genesis 7:2", "בְּעִירָא"), ("Genesis 7:2", "דְּכַר")),
            ("בְּהֵמָה",),
        ),
        (
            "טוֹפָנָא is “the flood”, Hebrew מַבּוּל, and טוּרַיָּא are “the mountains”, Hebrew הֶהָרִים.",
            "טוֹפָנָא — «потоп», на иврите מַבּוּל, а טוּרַיָּא — «горы», на иврите הֶהָרִים.",
            (("Genesis 7:17", "טוֹפָנָא"), ("Genesis 7:19", "טוּרַיָּא")),
            ("מַבּוּל", "הֶהָרִים"),
        ),
        (
            "עוֹרְבָא is “the raven”, Hebrew הָעֹרֵב. The dove keeps its Hebrew name, יוֹנָה.",
            "עוֹרְבָא — «ворон», на иврите הָעֹרֵב. Голубь сохраняет ивритское имя יוֹנָה.",
            (("Genesis 8:7", "עוֹרְבָא"), ("Genesis 8:8", "יוֹנָה")),
            ("הָעֹרֵב",),
        ),
        (
            f"מַדְבְּחָא is “the altar”, Hebrew מִזְבֵּחַ: {Z_D}",
            f"מַדְבְּחָא — «жертвенник», на иврите מִזְבֵּחַ: {Z_D_RU}",
            (("Genesis 8:20", "מַדְבְּחָא"),),
            ("מִזְבֵּחַ",),
        ),
        (
            "קַרְתָּא is “the city”, Hebrew עִיר, and מַגְדְּלָא is “the tower”, Hebrew מִגְדָּל.",
            "קַרְתָּא — «город», на иврите עִיר, а מַגְדְּלָא — «башня», на иврите מִגְדָּל.",
            (("Genesis 11:4", "קַרְתָּא"), ("Genesis 11:4", "מַגְדְּלָא")),
            ("עִיר", "מִגְדָּל"),
        ),
    ],
)

JOSEPH = _twins(
    hebrew.JOSEPH,
    [
        (
            "חֶלְמָא is “the dream”, Hebrew חֲלוֹם. In the second dream שִׁמְשָׁא is the sun.",
            "חֶלְמָא — «сон», на иврите חֲלוֹם. Во втором сне שִׁמְשָׁא — солнце.",
            (("Genesis 37:5", "חֶלְמָא"), ("Genesis 37:9", "שִׁמְשָׁא")),
            ("חֲלוֹם",),
        ),
        (
            "גֻבָּא is “the pit”, Hebrew בּוֹר, and לֵית is “there is not”, Hebrew אֵין: לֵית בֵּהּ מַיָּא.",
            "גֻבָּא — «яма», на иврите בּוֹר, а לֵית — «нет», на иврите אֵין: לֵית בֵּהּ מַיָּא.",
            (("Genesis 37:24", "גֻבָּא"), ("Genesis 37:24", "לֵית")),
            ("בּוֹר", "אֵין"),
        ),
        (
            "כִּתּוּנָא is “the coat”, Hebrew כְּתֹנֶת, and דְמָא is the blood they dip it in, Hebrew דָּם.",
            "כִּתּוּנָא — «рубашка», на иврите כְּתֹנֶת, а דְמָא — кровь, в которую её окунают, на иврите דָּם.",
            (("Genesis 37:31", "כִּתּוּנָא"), ("Genesis 37:31", "דְמָא")),
            ("כְּתֹנֶת", "דָּם"),
        ),
        (
            f"תּוֹרָן are the cows: the word is Hebrew שׁוֹר, “ox”, and {S_T}",
            f"תּוֹרָן — коровы: это ивритское שׁוֹר, «бык»; {S_T_RU}",
            (("Genesis 41:2", "תּוֹרָן"),),
            ("שׁוֹר",),
        ),
        (
            "חֶלְמָא is the dream again, and וַאֲנָא is “and I”, Hebrew וַאֲנִי.",
            "חֶלְמָא — снова сон, а וַאֲנָא — «а я», на иврите וַאֲנִי.",
            (("Genesis 41:15", "חֶלְמָא"), ("Genesis 41:15", "וַאֲנָא")),
            ("וַאֲנִי",),
        ),
        (
            "כַפְנָא is “the famine”, Hebrew רָעָב, and עִיבוּרָא is the grain stored up for it.",
            "כַפְנָא — «голод», на иврите רָעָב, а עִיבוּרָא — зерно, запасённое на это время.",
            (("Genesis 41:27", "כַפְנָא"), ("Genesis 41:35", "עִיבוּרָא")),
            ("רָעָב",),
        ),
        (
            "Where the Hebrew cries אַבְרֵךְ before Joseph, Onkelos reads אַבָּא לְמַלְכָּא, "
            "“father to the king”.",
            "Там, где на иврите перед Йосефом кричат אַבְרֵךְ, Онкелос читает אַבָּא לְמַלְכָּא — «отец царю».",
            (("Genesis 41:43", "אַבָּא"), ("Genesis 41:43", "לְמַלְכָּא")),
            ("אַבְרֵךְ",),
        ),
        (
            "Ten brothers go down: עַסְרָא is “ten”, Hebrew עֲשָׂרָה.",
            "Десять братьев спускаются в Египет: עַסְרָא — «десять», на иврите עֲשָׂרָה.",
            (("Genesis 42:3", "עַסְרָא"),),
            ("עֲשָׂרָה",),
        ),
        (
            "אֲנָא יוֹסֵף is “I am Joseph”, Hebrew אֲנִי יוֹסֵף, and אַבָּא is “my father”, Hebrew אָבִי.",
            "אֲנָא יוֹסֵף — «я Йосеф», на иврите אֲנִי יוֹסֵף, а אַבָּא — «мой отец», на иврите אָבִי.",
            (("Genesis 45:3", "אֲנָא"), ("Genesis 45:3", "יוֹסֵף"), ("Genesis 45:3", "אַבָּא")),
            ("אֲנִי", "אָבִי"),
        ),
        (
            "Joseph weeps on the neck of אֲחוּהִי, “his brother”, Hebrew אָחִיו.",
            "Йосеф плачет на шее у אֲחוּהִי, «своего брата», на иврите אָחִיו.",
            (("Genesis 45:14", "אֲחוּהִי"),),
            ("אָחִיו",),
        ),
    ],
)

RUTH_JONAH = _twins(
    hebrew.RUTH_JONAH,
    [
        (
            "כַּפְנָא is “the famine”, Hebrew רָעָב, and לַחְמָא is the bread in the name "
            "Bethlehem, Hebrew לֶחֶם.",
            "כַּפְנָא — «голод», на иврите רָעָב, а לַחְמָא — хлеб в названии Бейт-Лехем, на иврите לֶחֶם.",
            (("Ruth 1:1", "כַּפְנָא"), ("Ruth 1:1", "לַחְמָא")),
            ("רָעָב", "לֶחֶם"),
        ),
        (
            "אִתְּתָא is “woman”, Hebrew אִשָּׁה, with ש→ת.",
            "אִתְּתָא — «женщина», на иврите אִשָּׁה, с заменой ש→ת.",
            (("Ruth 1:8", "אִתְּתָא"),),
            ("אִשָּׁה",),
        ),
        (
            "The targum of Ruth says more than the Hebrew: Naomi tells Ruth what she will "
            "have to keep, starting with שַׁבַּיָּא, the Sabbaths. קַרְתָּא is “the town”, "
            "Hebrew עִיר.",
            "Таргум к книге Рут говорит больше, чем иврит: Наоми рассказывает Рут, что ей "
            "придётся соблюдать, начиная с שַׁבַּיָּא — суббот. קַרְתָּא — «город», на иврите "
            "עִיר.",
            (("Ruth 1:16", "שַׁבַּיָּא"), ("Ruth 1:19", "קַרְתָּא")),
            ("עִיר",),
        ),
        (
            "חַקְלָא is “the field”, Hebrew שָׂדֶה.",
            "חַקְלָא — «поле», на иврите שָׂדֶה.",
            (("Ruth 2:2", "חַקְלָא"),),
            ("שָׂדֶה",),
        ),
        (
            "לַחְמָא is the bread Boaz shares and מַיָּא the water, Hebrew לֶחֶם and מַיִם.",
            "לַחְמָא — хлеб, которым делится Боаз, а מַיָּא — вода, на иврите לֶחֶם и מַיִם.",
            (("Ruth 2:14", "לַחְמָא"), ("Ruth 2:9", "מַיָּא")),
            ("לֶחֶם", "מַיִם"),
        ),
        (
            "סִעוֹרִין is barley, Hebrew שְׂעֹרִים: the Aramaic plural ends in ־ין where Hebrew has ־ים.",
            "סִעוֹרִין — ячмень, на иврите שְׂעֹרִים: арамейское множественное число "
            "кончается на ־ין там, где в иврите ־ים.",
            (("Ruth 2:17", "סִעוֹרִין"),),
            ("שְׂעֹרִים",),
        ),
        (
            "בְּלֵילְיָא is “at night”, Hebrew הַלָּיְלָה, and בְּחַקְלָא “in the field”.",
            "בְּלֵילְיָא — «ночью», на иврите הַלָּיְלָה, а בְּחַקְלָא — «в поле».",
            (("Ruth 3:2", "בְּלֵילְיָא"), ("Ruth 3:2", "בְּחַקְלָא")),
            ("הַלָּיְלָה",),
        ),
        (
            "אֲנָא רוּת is “I am Ruth”, Hebrew אָנֹכִי רוּת.",
            "אֲנָא רוּת — «я Рут», на иврите אָנֹכִי רוּת.",
            (("Ruth 3:9", "אֲנָא"), ("Ruth 3:9", "רוּת")),
            ("אָנֹכִי",),
        ),
        (
            "וִיתֵיב is “and he sat”, Hebrew וַיֵּשֶׁב, with ש→ת, at the gate of קַרְתָּא, the town.",
            "וִיתֵיב — «и сел», на иврите וַיֵּשֶׁב, с заменой ש→ת, у ворот קַרְתָּא, города.",
            (("Ruth 4:1", "וִיתֵיב"), ("Ruth 4:2", "קַרְתָּא")),
            ("וַיֵּשֶׁב",),
        ),
        (
            "לְאִנְתּוּ is “as a wife”, Hebrew לְאִשָּׁה.",
            "לְאִנְתּוּ — «в жёны», на иврите לְאִשָּׁה.",
            (("Ruth 4:13", "לְאִנְתּוּ"),),
            ("לְאִשָּׁה",),
        ),
        (
            "אִילְפָא is “the ship”, Hebrew אֳנִיָּה, and יַמָא is “the sea”.",
            "אִילְפָא — «корабль», на иврите אֳנִיָּה, а יַמָא — «море».",
            (("Jonah 1:3", "אִילְפָא"), ("Jonah 1:3", "יַמָא")),
            ("אֳנִיָּה",),
        ),
        (
            "Jonah says he fears the God דִשְׁמַיָא, “of the heavens”: the ד at its front is “of”.",
            "Йона говорит, что боится Бога דִשְׁמַיָא, «небесного»: ד в начале слова "
            "значит «принадлежащий».",
            (("Jonah 1:9", "דִשְׁמַיָא"),),
        ),
        (
            "נוּנָא is “the fish”, Hebrew דָּג, and תְּלָתָא is “three”, Hebrew שְׁלֹשָׁה.",
            "נוּנָא — «рыба», на иврите דָּג, а תְּלָתָא — «три», на иврите שְׁלֹשָׁה.",
            (("Jonah 2:1", "נוּנָא"), ("Jonah 2:1", "תְּלָתָא")),
            ("דָּג", "שְׁלֹשָׁה"),
        ),
        (
            "קַרְתָּא is “the city”, Hebrew עִיר, and מַלְכָּא is the king of Nineveh.",
            "קַרְתָּא — «город», на иврите עִיר, а מַלְכָּא — царь Ниневии.",
            (("Jonah 3:2", "קַרְתָּא"), ("Jonah 3:6", "מַלְכָּא")),
            ("עִיר",),
        ),
        (
            "קִיקָיוֹן keeps its Hebrew name, and שִׁמְשָׁא is “the sun”, Hebrew שֶׁמֶשׁ, that "
            "beats on Jonah's head.",
            "קִיקָיוֹן сохраняет ивритское имя, а שִׁמְשָׁא — «солнце», на иврите שֶׁמֶשׁ, "
            "которое печёт Йоне голову.",
            (("Jonah 4:6", "קִיקָיוֹן"), ("Jonah 4:8", "שִׁמְשָׁא")),
            ("שֶׁמֶשׁ",),
        ),
    ],
)


@dataclass(frozen=True)
class Group:
    """One set, the twin of a Hebrew one."""

    of: Any
    twins: tuple[Twin, ...]

    @property
    def id(self) -> str:
        return f"aramaic-{self.of.id.removeprefix('bible-')}"

    @property
    def title(self) -> str:
        return f"{self.of.title}, בתרגום"

    @property
    def english(self) -> str:
        return f"{self.of.english}, in Aramaic"

    @property
    def russian(self) -> str:
        return f"{self.of.russian}, по-арамейски"

    @property
    def blurb(self) -> str:
        return (
            f"The passages of {self.of.english}, in the Aramaic targum read beside each "
            "book, with the same English. Read each one in the Hebrew first, then here, "
            "and look for how the Aramaic says the same verse."
        )

    @property
    def blurb_ru(self) -> str:
        return (
            f"Отрывки сборника «{self.of.russian}» в арамейском таргуме, который читают "
            "рядом с каждой книгой, с тем же английским переводом. Прочтите каждый сначала "
            "на иврите, потом здесь, и посмотрите, как тот же стих звучит по-арамейски."
        )


#: The four sets, in the order of the Hebrew ones.
GROUPS: tuple[Group, ...] = tuple(
    Group(of, twins)
    for of, twins in zip(hebrew.GROUPS, (EXODUS_DAVID, GENESIS, JOSEPH, RUTH_JONAH), strict=True)
)

#: Every row of every set, in reading order.
ALL: tuple[Twin, ...] = tuple(t for group in GROUPS for t in group.twins)


def row(twin: Twin) -> dict[str, Any]:
    """A catalogue row for one passage in Aramaic."""
    from targum.ingest.fetch import sefaria

    passage = twin.of
    _prefix, credit, licence, licence_url, author, author_en = TARGUM_OF[passage.book]
    publisher, english_licence, (note, note_ru) = hebrew.ENGLISH_OF[passage.book]
    return {
        "id": twin.id,
        "title": twin.title,
        "english": twin.english,
        "author": f"{author_en} · {passage.book}",
        "language": "arc",
        "source": f"sefaria:arc:{twin.ref}",
        "blurb": twin.blurb,
        "named": {"ru": twin.russian_name},
        "blurbs": {"ru": twin.russian},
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
        "members": [twin.id for twin in group.twins],
        "ordered": True,
        "door": "targum",
        "swipe": True,
    }


def fixture(path: Path) -> None:
    """Fetch the Aramaic of every passage from Sefaria and save it, by Hebrew verse."""
    from targum.ingest.fetch import sefaria

    saved: dict[str, str] = {}
    for twin in ALL:
        document = sefaria.document_from_payload(sefaria._payload(twin.ref, "arc"), twin.ref, "arc")
        verses = [block for block in document.blocks if block.ref]
        if len(verses) != len(twin.of.verses):
            raise SystemExit(f"{twin.ref}: {len(verses)} verses, not {len(twin.of.verses)}")
        for verse, block in zip(twin.of.verses, verses, strict=True):
            saved[verse] = block.text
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
    rows = [row(twin) for twin in ALL]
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
