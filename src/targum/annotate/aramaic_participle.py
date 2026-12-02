"""The participle used as the present, read off the pointing: Aramaic's fourth hard spot
(design.md §12, "Aramaic has a hard-spot list", 2026-10-25), shown on the word card.

Aramaic has no present tense of its own. It says "he says", "they know" with the
participle, the form Hebrew keeps for "saying", "knowing": אָמַר is "he says" and not
"he said", which is אֲמַר, a qamats against a shva on the first letter and nothing else.
A reader from Hebrew reads the participle as a noun, or the perfect as a participle, and
the line goes wrong.

**The forms read**, behind ו or ד or both:

- **The peal**: a qamats on the first root letter. CָCֵC or CָCֵיC, "he does", with a
  patah before a last letter that is a guttural or ר (אָמַר), and the stative's CָCִC
  (נָחִת); CָCְCִין, "they do"; CָCְCָא or CָCְCָה, "she does"; CָCְCָן, "they (f.) do";
  CָCְCֵי, "the ones who do", bound to the word after it. The hollow verbs fit the same
  shapes (קָאֵם, קָיְמִין), and the verbs whose last letter is weak end in ־ֵא, ־ֵה or ־ֵי
  (עָנֵה, חָזֵי) and ־ַיִן.
- **The derived stems**: the prefix מְ־, מַ־ or מִתְ־ on a verb `aramaic_stems.stem` reads
  as pael, afel, ithpeel, ithpaal or shafel (מְמַלֵּל, מִתְקַטְּלִין); and, where the table
  does not know the verb, מְ־ before a doubled letter (מְשַׁבַּח), the haphel's מְהַ־, and the
  afel's מַ־ with a tsere or a hiriq in its singular (מַשְׁפִּיל).

**What is not**: a word the hand table knows as anything but a verb (עָלְמָא, "the
world", has the shape of a participle's feminine), a name, and the
words listed in `NOT_PARTICIPLE`, found reading Daniel and Ezra against the gold and
reading Onkelos. A ר in the middle with a tsere is left too, since the pael's perfect
gives up its doubling there and looks the same (בָּרֵיךְ, "he blessed"), and so is the
afel's perfect and imperfect of a hollow or doubled verb (וְאָעֵיל), where
`aramaic_stems.stem` says afel.

**Two things fused onto it, read where the participle is:**

- **An enclitic pronoun**, the subject written onto the end, as the later Targumim and
  the Talmud write it: ־נָא, "I" (יָדַעְנָא, "I know", in the Targum of Psalms); ־נַן, "we";
  ־תְּ, "you"; ־תּוּן or ־תּוּ, "you (pl.)". Daniel and Ezra write the pronoun as its own word.
- **קָא**, the Talmud's particle before a present that is going on, written onto it as
  קָ־ before a participle whose first letter is א, which the two then share (קָאָמַר).
  Only where what follows the קָ is a participle by the rules above, so קָאֵם,
  "standing", is the participle of קוּם and not קָ־ on anything.

**Measured, and not all of it.** `scripts/eval_aramaic_participle.py` scores the
participle against Open Scriptures' participle tags (`Vqrmsa`: r is the active
participle, s the passive) over every word of the Aramaic of Daniel and Ezra; not held
out, so the floor is a guard. Open Scriptures has no fused pronoun and no קָא, since
Biblical Aramaic writes neither, and no published tagging of Talmudic Aramaic is on hand:
the enclitic and the קָא are read by rule and are not yet measured. ling-arc's hand gold
on the Gemara is owed for them.
"""

from __future__ import annotations

from dataclasses import dataclass

from .aramaic import key, look_up
from .vav_consecutive import pointed_letters

NAME = "arc-participle/1"

QAMATS = "ָ"
PATAH = "ַ"
SHVA = "ְ"
HATAF = frozenset({"ֱ", "ֲ", "ֳ"})
SHVAS = frozenset({SHVA, *HATAF})
HIRIQ = "ִ"
TSERE = "ֵ"
HOLAM = "ֹ"
DAGESH = "ּ"
GUTTURALS = "אהחער"
BEGADKEFAT = "בגדכפת"

#: Spellings that take a participle's shape and are not one: found against the gold in
#: Daniel and Ezra (`scripts/eval_aramaic_participle.py`), and reading Onkelos.
NOT_PARTICIPLE = frozenset(
    key(word)
    for word in (
        "להן",  # but, except
        # Nouns of the participle's shape: scribe, dominion, wisdom, enchanters, officials,
        # elders of, priest, their dwelling.
        "ספר",
        "ספרא",
        "שלטן",
        "חכמה",
        "אשפין",
        "סרכין",
        "סרכי",
        "שבי",
        "כהנה",
        "מדרהון",
        # And Onkelos's: throne, wisdom, corners, the hooks of, priest, wall.
        "כרסא",
        "כרסי",
        "כרסיא",
        "חכמא",
        "חכמתא",
        "זוין",
        "ווי",
        "כהן",
        "כתלא",
    )
)

Letters = list[tuple[str, frozenset[str]]]


@dataclass(frozen=True)
class Reading:
    """What the participle rule found on one word."""

    #: "1s", "1p", "2s" or "2p" for an enclitic pronoun on the end, or "".
    enclitic: str = ""
    #: Whether קָא is written onto the front.
    ka: bool = False


def _fronts(letters: Letters) -> list[int]:
    """How many letters could stand on the front: none, then ו or ד, then both. A root
    letter of a peal participle has a qamats, which neither has as a prefix."""
    out = [0]
    for at in (0, 1):
        if len(letters) <= at + 3:
            break
        letter, marks = letters[at]
        if letter == "ו" and not marks & (SHVAS | {PATAH, HIRIQ, DAGESH}):
            break
        if letter == "ד" and not marks & (SHVAS | {PATAH}):
            break  # דִּכְרִין, "rams": a ד with a hiriq is the root's
        if letter not in "וד":
            break
        out.append(at + 1)
    return out


def _singular(core: Letters) -> bool:
    """CָCֵC, CָCֵיC, CָCַC before a guttural or ר, the stative CָCִC, and the weak
    CָCֵא/ה/י: "he does"."""
    if len(core) == 4 and core[2][0] == "י" and TSERE in core[1][1] and not core[2][1]:
        if core[3][0] == "ת":
            return False  # חָטֵית, "I sinned": a weak verb's perfect
        core = [core[0], core[1], core[3]]  # יָתֵיב, the ־ֵי־ Onkelos writes
    if len(core) != 3 or QAMATS not in core[0][1]:
        return False
    second = core[1][1]
    if DAGESH in second or (core[2][0] == "ה" and DAGESH in core[2][1]):
        return False  # קָלֵהּ, "his voice": the ending is a pronoun
    if TSERE in second:
        # A ר in the middle gives up the pael's doubling and lengthens the vowel before
        # it, so the pael's perfect looks the same (בָּרֵיךְ, "he blessed"; סָרֵיב, "he
        # refused"). Left, less the weak verb's קָרֵא, "calling", which the pael has not.
        return core[1][0] != "ר" or core[2][0] in "אה"
    if HIRIQ in second:
        # נָחִת, "coming down"; not מָרִי, "my lord", or חָיִל, "strength".
        return core[2][0] not in "יךכ" and core[1][0] not in "וי"
    return PATAH in second and core[2][0] in GUTTURALS


def _plural(core: Letters) -> bool:
    """CָCְCִין and CָCְCָן, and the weak CָCַיִן: "they do"."""
    if len(core) < 4 or core[-1][0] != "ן" or QAMATS not in core[0][1]:
        return False
    if len(core) == 5 and core[-2][0] == "י" and HIRIQ in core[-3][1]:
        return _bound_second(core)
    if len(core) == 4 and core[2][0] == "י" and PATAH in core[1][1]:
        return True  # עָנַיִן, חָזַיִן
    if len(core) == 4 and QAMATS in core[2][1]:
        return _bound_second(core)
    return False


def _bound_second(core: Letters) -> bool:
    """The second root letter of a participle with an ending: a vocal shva, on the hollow
    verb's י or א too (אָמְרִין, דָּיְרִין, קָאְמִין), where פָּאתָא, "bread", has none.
    Vocal, so the letter after it takes no dagesh: תָקְפָּא, "strength", whose qamats is a
    short o, has one."""
    second, third = core[1], core[2]
    if "ֳ" in second[1]:
        return False  # אָחֳרָן, "another"
    if third[0] in BEGADKEFAT and DAGESH in third[1]:
        return False
    return bool(second[1] & SHVAS)


def _feminine(core: Letters) -> bool:
    """CָCְCָא or CָCְCָה: "she does"."""
    return (
        len(core) == 4
        and QAMATS in core[0][1]
        and core[-1][0] in "אה"
        and QAMATS in core[-2][1]
        and DAGESH not in core[-1][1]
        and _bound_second(core)
    )


def _feminine_emphatic(core: Letters) -> bool:
    """The stative's feminine with "the", CָCִCְתָּא: יָקִדְתָּא, "burning"."""
    return (
        len(core) == 5
        and QAMATS in core[0][1]
        and HIRIQ in core[1][1]
        and SHVA in core[2][1]
        and core[3][0] == "ת"
        and QAMATS in core[3][1]
        and core[4][0] == "א"
    )


def _construct(core: Letters) -> bool:
    """CָCְCֵי, "the ones who do", bound to the word after it (יָדְעֵי, דָּיְרֵי), and
    not the plural with "the", CָCְCַיָּא, which the nouns of the shape CָCֹC share
    (סָרְכַיָּא, "the officials")."""
    return (
        len(core) == 4
        and core[-1][0] == "י"
        and TSERE in core[-2][1]
        and QAMATS in core[0][1]
        and _bound_second(core)
    )


def _peal(core: Letters) -> bool:
    """The peal's participle in any of its shapes."""
    return (
        _singular(core)
        or _plural(core)
        or _feminine(core)
        or _feminine_emphatic(core)
        or _construct(core)
    )


def _derived_form(letters: Letters, at: int) -> bool:
    """The derived stems' participle by its form alone: מְ־ and a doubled letter (מְשַׁבַּח),
    or a qamats before a guttural (מְעָרַב), the pael's; מְהַ־, מְהָ־ or מְהוֹ־, the haphel's;
    and the afel's מַ־ (below)."""
    if len(letters) < at + 4:
        return False
    first, second, third = letters[at], letters[at + 1], letters[at + 2]
    if first[0] != "מ":
        return False
    if first[1] & SHVAS:
        if second[0] == "ה" and second[1] & {PATAH, QAMATS, HOLAM}:
            return True
        if second[0] == "ה" and len(letters) > at + 2 and letters[at + 2][0] == "ו":
            return True  # מְהוֹדְעִין, the holam on the ו
        if PATAH in second[1] and DAGESH in third[1] and third[0] not in "וי":
            return True
        return QAMATS in second[1] and third[0] in GUTTURALS
    if PATAH not in first[1] or SHVA not in second[1]:
        return False
    # The afel's: מַשְׁפִּיל, מַהְלְכִין, מַחְצְפָה. Its singular has a tsere or a hiriq where
    # the nouns of its shape have a patah (מַדְבַּח, "altar"; מַמְלַל, "speech").
    tail = letters[at + 3 :]
    if len(tail) == 2 and tail[0][0] == "י" and not tail[0][1]:
        tail = tail[1:]
    if len(tail) == 1:
        return bool(third[1] & {TSERE, HIRIQ}) and tail[0][0] not in "ךכןנםמיאה"
    if second[0] not in "החע":
        return False  # not מַלְכִּין, "kings", the afel's plural to the eye
    ending = "".join(letter for letter, _ in tail[1:])  # after the last root letter
    return ending in ("ין", "ן", "א", "ה") and DAGESH not in tail[-1][1]


def _derived(word: str, letters: Letters, at: int) -> bool:
    """מְ־, מַ־ or מִתְ־ on a verb whose stem is not the peal."""
    if len(letters) < at + 3 or letters[at][0] != "מ":
        return False
    last = letters[-1]
    if last[0] in "תו" or (last[0] == "ה" and DAGESH in last[1]):
        return False  # וּמְנָעִית, "and I withheld", מַחְשְׁבַת, "the thought of"
    if _derived_form(letters, at):
        return True
    from .aramaic_stems import _table_verb, stem

    said = stem(word)
    if not said or said == "Peal":
        return False
    _headword, root, _taken = _table_verb(word)
    if root[:1] == "מ":
        return False  # מַלֵּיל, "he spoke": the מ is the root's
    first, second = letters[at], letters[at + 1]
    if said in ("Ithpeel", "Ithpaal"):
        return second[0] in "תשסזצ"
    return bool(first[1] & (SHVAS | {PATAH}))


def _not_a_verb(word: str, at: int) -> bool:
    """Whether the hand table knows the word, with the same letters off the front, as
    anything but a verb."""
    from .closed import TARGUM_GLOSSES

    found = look_up(word)
    if found is None or len(found.prefixes) != at:
        return False
    if found.name:
        return True
    gloss = TARGUM_GLOSSES.get(found.headword, "")
    return not any(sense.strip().startswith("to ") for sense in gloss.split(";"))


def _enclitic(core: Letters) -> tuple[Letters, str]:
    """The participle without a pronoun fused onto its end, and the pronoun's person."""
    spelled = "".join(letter for letter, _ in core)
    if len(core) >= 5 and spelled.endswith("נא") and QAMATS in core[-2][1]:
        return core[:-2], "1s"
    if len(core) >= 6 and spelled.endswith("ינן") and PATAH in core[-2][1]:
        return [*core[:-2], ("ן", frozenset())], "1p"
    if len(core) >= 6 and spelled.endswith("יתון"):
        return [*core[:-3], ("ן", frozenset())], "2p"
    if len(core) >= 5 and spelled.endswith("יתו") and DAGESH in core[-1][1]:
        return [*core[:-2], ("ן", frozenset())], "2p"
    if len(core) >= 4 and spelled.endswith("ת") and DAGESH in core[-1][1]:
        return core[:-1], "2s"
    return core, ""


def _bound(rest: Letters) -> str:
    """The enclitic's person where the letters are a peal participle with one fused on,
    or ""."""
    core, who = _enclitic(rest)
    if not who or len(core) < 3 or QAMATS not in core[0][1]:
        return ""
    if who == "1s":
        # יָדַעְנָא: the last root letter takes a shva, or ־ֵי־ stands before the ־נָא.
        if len(core) == 3 and core[1][1] & {TSERE, PATAH} and core[2][1] & SHVAS:
            return who
        if len(core) == 3 and TSERE in core[1][1] and core[2][0] == "י" and not core[2][1]:
            return who  # אָמֵינָא, "I say", and a weak verb's חָזֵינָא
        return who if len(core) == 4 and _singular(core) and core[2][0] == "י" else ""
    if who == "2s":
        # אָמְרַתְּ: the singular's second vowel falls before the ־תְּ.
        return who if len(core) == 3 and _bound_second(core) and PATAH in core[2][1] else ""
    return who if _plural(core) else ""


def _read(word: str, letters: Letters, at: int) -> Reading | None:
    """The reading with `at` letters taken off the front as ו or ד."""
    rest = letters[at:]
    if key("".join(letter for letter, _ in rest)) in NOT_PARTICIPLE:
        return None
    ka = False
    # קָ־ on a participle whose first letter is א, which קָא and the verb then share:
    # קָאָמַר. Only where what is left is one by itself. Before any other letter the Talmud
    # writes קָא as a word of its own.
    if (
        len(rest) >= 4
        and rest[0][0] == "ק"
        and QAMATS in rest[0][1]
        and rest[1][0] == "א"
        and (_peal(rest[1:]) or _bound(rest[1:]))
    ):
        ka, rest = True, rest[1:]
    if not ka and _not_a_verb(word, at):
        return None
    if not ka and rest[0][0] in "אהיתנ" and QAMATS in rest[0][1]:
        from .aramaic_stems import stem

        if stem(word) == "Afel":
            # וְאָעֵיל, "and he brought in", and וְיָעֵל, "and he will bring in": the
            # afel's perfect and imperfect of a hollow or doubled verb.
            return None
    if _peal(rest):
        return Reading("", ka)
    who = _bound(rest)
    if who:
        return Reading(who, ka)
    if not ka and _derived(word, letters, at):
        return Reading("", ka)
    return None


def reading(word: str) -> Reading | None:
    """The participle reading of a pointed Aramaic word, or None where it is not one."""
    letters = pointed_letters(word)
    if len(letters) < 3 or not any(marks for _, marks in letters):
        return None
    for at in _fronts(letters):
        found = _read(word, letters, at)
        if found is not None:
            return found
    return None


def participle(word: str) -> bool:
    """Whether a pointed Aramaic word is a participle, which Aramaic uses as its present."""
    return reading(word) is not None
