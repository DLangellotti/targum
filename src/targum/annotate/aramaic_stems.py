"""A verb's stem, read off the pointing: Aramaic's fifth hard spot (design.md §12, "Aramaic
has a hard-spot list", 2026-10-25), shown on the word card as Hebrew's binyan is.

Aramaic builds its verbs in stems as Hebrew does in binyanim, and a reader from Hebrew
half-knows them: the pael doubles its middle letter as the pi'el does, and the afel is the
hif'il with א for ה. Half-knowing is the trouble. The reflexive is אִתְ־, not הִתְ־, and is
also the passive (אִתְבְּרִי, "was created"), since Onkelos has nothing like the nif'al;
and the afel's אַ־ reads, to a Hebrew eye, like "I will".

**Six stems**, as a grammar of Onkelos names them: פְּעַל (peal), פַּעֵל (pael), אַפְעֵל
(afel), אִתְפְּעֵל (ithpeel), אִתְפַּעַל (ithpaal) and שַׁפְעֵל (shafel). Biblical Aramaic writes
the afel and the reflexives with ה (הַשְׁכַּח, הִתְגְּזֶרֶת), and the rules read both.

**Only where the word is a verb, and only where its form says which stem.** Onkelos's
annotator claims no part of speech, so a word is a verb here where:

- **The hand table knows it as one** (`closed.TARGUM`): one of its senses is "to …".
  Its headword is the verb's, not the stem's (יִתְקְטֵל is filed under קְטַל), so the stem is
  read off the occurrence.
- **Or its front is the reflexive's**, which no noun has: אִתְ־, יִתְ־, מִתְ־, לְאִתְ־, and
  the ת behind a sibilant (אִשְׁתְּאַר, יִסְתְּכֵי). Less אִתְּתָא, "woman".
- **Or it is one of the four shafels** the Targum has (שֵׁיזֵיב, שֵׁיצֵי, שַׁכְלֵיל, שַׁעְבֵּיד).

The stem is then the reflexive's or the shafel's, or else, for a verb the table knows:
afel where the first letter, or the first after the imperfect's or participle's prefix, is
אַ/הַ with a shva, a dagesh or ־וֹ behind it (אַשְׁכַּח, אַפֵּיק, אוֹלֵיד), or a hollow verb's
ִי/ֵי (אֲקִים); pael where the first root letter has a full patah and the second a dagesh
(מַלֵּיל, יְקַבֵּל), or a qamats before a guttural behind the prefix (מְבָרַךְ); and peal
otherwise. A peal imperfect of a guttural verb (תַּעְבֵּיד) has the afel's patah and is
read as the peal it nearly always is.

**Measured, not trusted.** `scripts/eval_aramaic_stems.py` scores it against Open
Scriptures' stem letter over the Aramaic of Daniel and Ezra, every word, so a noun given
a stem counts against it. Not held out: the rules were written reading that text.
"""

from __future__ import annotations

from .aramaic import key, look_up
from .vav_consecutive import pointed_letters

NAME = "arc-stems/1"

STEMS = ("Peal", "Pael", "Afel", "Ithpeel", "Ithpaal", "Shafel")

QAMATS = "ָ"
PATAH = "ַ"
SHVA = "ְ"
HATAF = frozenset({"ֱ", "ֲ", "ֳ"})
SHVAS = frozenset({SHVA, *HATAF})
HIRIQ = "ִ"
TSERE = "ֵ"
SEGOL = "ֶ"
HOLAM = "ֹ"
DAGESH = "ּ"
GUTTURALS = "אהחער"
SIBILANTS = "סשזצ"

#: The shafels the Targum has, as their letters after the ש.
SHAFELS = ("שיזב", "שיצ", "שכלל", "שעבד")

#: Peals whose imperfect takes the afel's patah: יַסְחֵי, "he will bathe".
PATAH_PEALS = frozenset({"סחא"})

Letters = list[tuple[str, frozenset[str]]]


def _table_verb(word: str) -> tuple[str, str, int]:
    """The verb's headword as the table points it and its letters, where the hand table
    knows the word as a verb ("" where not), and how many prefix letters it took off the
    front to find it."""
    from .closed import TARGUM_GLOSSES

    found = look_up(word)
    if found is None or found.name:
        return "", "", 0
    gloss = TARGUM_GLOSSES.get(found.headword, "")
    if not any(sense.strip().startswith("to ") for sense in gloss.split(";")):
        return "", "", 0
    return found.headword, key(found.headword), len(found.prefixes)


def _is_hollow(root: str) -> bool:
    """קוּם, מִית, תָּב: a root whose middle letter is ו or י, or is not written. Not הֲוָה,
    "to be", whose ו is a letter like any other and whose last is weak."""
    if len(root) == 2:
        return True
    return len(root) == 3 and root[1] in "וי" and root[2] not in "האי"


def _front(letters: Letters) -> int:
    """How many of ו and ד stand on the front, at most two, leaving three letters."""
    at = 0
    while at < 2 and len(letters) > at + 3 and letters[at][0] in "וד":
        at += 1
    return at


def _reflexive(letters: Letters, at: int) -> str:
    """Ithpeel or Ithpaal where the letters from `at` start as the reflexive does, or ""."""
    if len(letters) < at + 4:
        return ""
    if letters[at][0] == "ל" and letters[at + 1][0] == "א":
        at += 1  # לְאִתְקַבָּלָא, the infinitive
    first, second = letters[at], letters[at + 1]
    if first[0] not in "אהיתנמ" or not first[1] & {HIRIQ, SEGOL}:
        return ""  # not יֵתְבוּן, "they will sit"
    if first[0] == "מ" and second[0] == "ת" and DAGESH in second[1]:
        return ""  # מִתְּרֵין, "from two": the נ of מִן taken into the ת
    if second[0] == "ת":
        if letters[at + 2][0] == "ת":
            return ""  # אִתְּתָא, "woman"
        if not second[1] & ({SHVA, DAGESH} | HATAF):
            return ""
        if DAGESH in second[1] and letters[at + 2][0] == "נ":
            return ""  # יִתְּנִנַּהּ, "he will give it": the נ of נתן taken into the ת
        own, after = letters[at + 2], letters[at + 3] if len(letters) > at + 3 else None
    elif (
        second[0] in SIBILANTS
        and SHVA in second[1]
        and letters[at + 2][0] in "תטד"
        and len(letters) > at + 3
    ):
        # אִשְׁתְּאַר: the ת goes behind a sibilant, and carries the first root letter's vowel.
        own, after = letters[at + 2], letters[at + 3]
        if after[0] in "וי":
            # וְאִשְׁתִּיו, "and they drank", and מִשְׁתְּיָא, "the feast": שתי's own ש and ת.
            return ""
        if DAGESH in after[1]:
            return "Ithpaal"
        return "Ithpaal" if PATAH in own[1] and after[0] not in GUTTURALS else "Ithpeel"
    else:
        return ""
    if after is not None and DAGESH in after[1] and after[0] not in "בגדכפת":
        return "Ithpaal"
    if after is not None and DAGESH in after[1] and own[1] & {PATAH, QAMATS}:
        return "Ithpaal"
    if QAMATS in own[1] and after is not None and after[0] in GUTTURALS:
        return "Ithpaal"  # מִתְעָרַב: a guttural takes no dagesh, and the vowel before it grows
    return "Ithpeel"


def _shafel(word: str, front: int) -> bool:
    """One of `SHAFELS`, behind the imperfect's or participle's prefix or not, its ־י־
    written or not: שֵׁיזֵיב, יְשֵׁיזְבִנְּכוֹן."""
    folded = key(word)[front:].replace("י", "")
    for cut in (0, 1):
        rest = folded[cut:]
        if any(rest.startswith(root.replace("י", "")) for root in SHAFELS):
            return True
    return False


def _home(headword: str) -> str:
    """The stem a verb's headword is itself in, where it is not the peal: the table files
    a verb Onkelos has only in the afel or the pael under that stem (אַשְׁכַּח, "to find";
    מַלֵּיל, "to speak"), and every form of it is in it."""
    letters = pointed_letters(headword)
    if len(letters) < 3:
        return ""
    first, second = letters[0], letters[1]
    if first[0] in "אה" and PATAH in first[1] and second[1] & (SHVAS | {DAGESH}):
        return "Afel"
    if PATAH in first[1] and DAGESH in second[1]:
        return "Pael"
    return ""


def _causative(letters: Letters, at: int, root: str) -> bool:
    """The afel: אַ or הַ, or a prefix and then הַ, with a shva, a dagesh or ־וֹ behind it."""
    if len(letters) < at + 3:
        return False
    first, second = letters[at], letters[at + 1]
    # תְּהַחֲוֺן, לְהַחֲוָיָה: Biblical Aramaic keeps the ה behind the imperfect's prefix.
    if (
        first[0] in "יתנמל"
        and first[1] & SHVAS
        and second[0] == "ה"
        and PATAH in second[1]
        and "ה" not in root  # יְהַב, "he gave", is the peal
    ):
        return True
    if first[0] in "אהיתנמ" and second[0] == "ו" and HOLAM in second[1] and root[:1] == "י":
        return True  # אוֹלֵיד, הוֹדַע: a verb whose root starts with י
    if first[0] not in "אהיתנמ" or PATAH not in first[1]:
        return False
    if first[0] == root[:1]:
        return False  # מַלֵּיל, "he spoke": the מ is the root's
    if root in PATAH_PEALS and first[0] in "אינת":
        return False
    if second[0] in GUTTURALS and first[0] in "אינת":
        return False  # תַּעְבֵּיד, "you will do": the peal of a guttural
    # A patah on the prefix is the afel's before any other letter: אַשְׁכַּח, and יַסֵּק,
    # "he will bring up", whether or not the text doubles its ס.
    return second[0] not in GUTTURALS or bool(second[1] & SHVAS)


def _doubled(letters: Letters, at: int, root: str) -> bool:
    """A doubled root's afel, or a hollow one's: אָעֵיל, "he brought in", אָתֵיב, a qamats on
    an א or ה that is not the root's, and the root's first letter after it. The peal's
    participle (עָלֵל) has the qamats on the root's own first letter."""
    if len(letters) < at + 3:
        return False
    first, second = letters[at], letters[at + 1]
    return (
        first[0] in "אה" and QAMATS in first[1] and first[0] != root[:1] and second[0] == root[:1]
    )


def _hollow(letters: Letters, at: int) -> bool:
    """A hollow verb's afel: a prefix and then the root's first letter and י (אֲקִים, אָקֵים,
    אַתֵיב), where the peal has ו (יְקוּם)."""
    if len(letters) < at + 3:
        return False
    first, second, third = letters[at], letters[at + 1], letters[at + 2]
    if first[0] not in "אהיתנמ" or second[0] in "ויא":
        return False  # not מָאִית, "dying", the peal's participle
    return third[0] == "י" and bool(second[1] & {HIRIQ, TSERE})


def _intensive(letters: Letters, at: int, root: str) -> bool:
    """The pael: the first root letter with a full patah and the second doubled, or a
    prefix and a qamats before a guttural."""
    if len(letters) < at + 2:
        return False
    first = letters[at]
    prefixed = (
        first[0] in "יתנאמל"
        and bool(first[1] & SHVAS)
        and len(letters) > at + 2
        and first[0] != root[:1]  # יְדַעְתָּ, "you knew": the י is the root's
    )
    one = at + 1 if prefixed else at
    if len(letters) < one + 2:
        return False
    root1, root2 = letters[one], letters[one + 1]
    if one + 2 == len(letters) - 1 and letters[-1][0] == "א" and QAMATS in root2[1]:
        return False  # חַיָּא, "living": the emphatic, as יַמָּא is
    # שַׁלַח, מַלִיל: a full patah on the first root letter with nothing before it, and a
    # vowel on the second, is the pael's, whether or not the text doubles the second
    # (Sefaria's Onkelos often does not). The peal's perfect has a shva on the first, its
    # participle a qamats, and its עַבְדֵת, "I made", a shva on the second.
    if (
        not prefixed
        and PATAH in root1[1]
        and root1[0] == root[:1]
        and root1[0] not in "אהחע"  # וַאַמַר, as some of Sefaria's Onkelos points וַאֲמַר
        and len(root) >= 3
        and root2[1] & {PATAH, QAMATS, TSERE, HIRIQ, SEGOL}
    ):
        return True
    if PATAH in root1[1] and DAGESH in root2[1]:
        return True
    if prefixed and PATAH in root1[1] and root2[1] & ({TSERE, PATAH, QAMATS} | SHVAS):
        return root2[0] not in "וי" or DAGESH in root2[1]
    return prefixed and QAMATS in root1[1] and root2[0] in GUTTURALS


def stem(word: str) -> str:
    """The stem of a pointed Aramaic verb, one of `STEMS`, or "" where the word is not
    known to be a verb or its form does not say."""
    letters = pointed_letters(word)
    if len(letters) < 2 or not any(marks for _, marks in letters):
        return ""
    front = _front(letters)
    if any(stem in key(word) for stem in ("שתיצ", "שתיזב", "שתצ", "שתזב")):
        return ""  # יִשְׁתֵּיצֵי, the shafel's own reflexive, which the card has no name for
    headword, root, _taken = _table_verb(word)
    # שְׁתָא, "to drink": its ש and ת are the root's, and וְאִשְׁתִּיו is "and they drank".
    own_st = len(root) > 1 and root[0] in SIBILANTS and root[1] in "תטד"
    reflexive = "" if own_st else _reflexive(letters, front)
    if reflexive:
        # יִשְׁתֵּצֵי, the shafel's own reflexive, is a stem the card has no name for.
        return "" if _shafel(word.replace("ת", "", 1), front) else reflexive
    if _shafel(word, front):
        return "Shafel"
    if not root:
        return ""
    # Behind ו and ד only: the table also takes מ, ל and ב off the front, which on a
    # verb are the participle's and the infinitive's own (מַגְלֵי, לְמֵימַר).
    at = front
    if not own_st and _reflexive(letters, at):
        return _reflexive(letters, at)
    home = _home(headword)
    if home == "Afel":
        # The afel's prefix has a patah or a shva (אַיְתִי, מַיְתֵי, יְהוֹדַע); a hiriq or a
        # tsere is another word spelled like it: אִיתַי, "there is", לְמֵיתֵי, "to come",
        # לְמִדְכַּר, "to remember".
        for letter, marks in letters[at : at + 2]:
            if letter in "אהמיתנ":
                if marks & {HIRIQ, TSERE}:
                    return ""
                break
    if home == "Pael" and letters[at][1] & {QAMATS, "ֳ"}:
        return ""  # לָקֳבֵיל, "opposite", which the table files under קַבֵּיל
    if home:
        return home
    if (
        _causative(letters, at, root)
        or _doubled(letters, at, root)
        or (_is_hollow(root) and _hollow(letters, at))
    ):
        return "Afel"
    if _intensive(letters, at, root):
        return "Pael"
    if (
        len(letters) == at + 3
        and PATAH in letters[at][1]
        and letters[-1][0] == "א"
        and QAMATS in letters[-2][1]
    ):
        return ""  # חַיָּא, "living", is the emphatic, as יַמָּא is: no verb is CַCָא
    return "Peal"
