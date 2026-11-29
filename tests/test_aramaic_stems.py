"""An Aramaic verb's stem, read off its pointing (`annotate.aramaic_stems`)."""

from __future__ import annotations

import pytest

from targum.annotate.aramaic_stems import STEMS, stem
from targum.models import Token
from targum.render.builder import _stem_line


@pytest.mark.parametrize(
    ("word", "said"),
    [
        ("אֲמַר", "Peal"),  # he said
        ("וַאֲמַר", "Peal"),  # and he said, behind ו
        ("יְהַב", "Peal"),  # he gave: its ה is the root's, not the haphel's
        ("נְסֵיב", "Peal"),  # he took: ־ֵי־ is not a hollow verb's afel
        ("יְהֵי", "Peal"),  # let there be: הֲוָה's ו is a letter, and the verb not hollow
        ("תַּעְבֵּד", "Peal"),  # you will do: a guttural's patah, not the afel's
        ("וְיַסְחֵי", "Peal"),  # and he will bathe
        ("מַלֵּיל", "Pael"),  # he spoke: the table files it in the pael
        ("שַׁלַח", "Pael"),  # he sent away, the doubling unwritten
        ("מְפַקֵּד", "Pael"),  # commanding
        ("וְאַשְׁכַּח", "Afel"),  # and he found
        ("אַפֵּיק", "Afel"),  # he brought out: נפק's נ taken into the פ
        ("וְיַסֵק", "Afel"),  # and he will offer up
        ("אוֹלִיד", "Afel"),  # he begot: a root that starts with י
        ("אֲקִים", "Afel"),  # I will establish: a hollow verb's
        ("וְאָעֵיל", "Afel"),  # and he brought in: a doubled root's
        ("אִתְבְּרִי", "Ithpeel"),  # was created
        ("יִתְקְטֵל", "Ithpeel"),  # will be killed
        ("אִשְׁתְּאַר", "Ithpeel"),  # was left: the ת behind the ש
        ("מִתְקַבַּל", "Ithpaal"),  # being received
        ("וְאִסְתַּלַּק", "Ithpaal"),  # and it went up
        ("שֵׁיזֵיב", "Shafel"),  # he saved
        ("יְשֵׁיצֵי", "Shafel"),  # he will destroy
    ],
)
def test_a_verb_s_stem_is_read_off_its_pointing(word: str, said: str) -> None:
    assert stem(word) == said


@pytest.mark.parametrize(
    "word",
    [
        "מַלְכָּא",  # the king: a noun
        "אִתְּתָא",  # woman: אִתְּ־ and not the reflexive
        "מִתְּרֵין",  # from two: מִן's נ taken into the ת
        "יֵתְבוּן",  # they will sit, which is peal, and not a verb the table has
        "וְאִשְׁתִּיו",  # and they drank: שתי's own ש and ת
        "אִיתַי",  # there is, spelled as אַיְתִי, "to bring", is
        "לְמֵיתֵי",  # to come, spelled as a form of אַיְתִי
        "לָקֳבֵיל",  # opposite, which the table files under קַבֵּיל
        "חַיָּא",  # living: the emphatic
        "יִשְׁתֵּיצֵי",  # the shafel's reflexive, which the card has no name for
        "אמר",  # unpointed
    ],
)
def test_what_is_not_a_verb_or_does_not_say_is_given_no_stem(word: str) -> None:
    assert stem(word) == ""


def test_every_stem_has_a_name_the_card_knows() -> None:
    assert STEMS == ("Peal", "Pael", "Afel", "Ithpeel", "Ithpaal", "Shafel")


def test_the_build_writes_the_stem_and_never_on_a_name_or_a_hebrew_page() -> None:
    text = "וּמַלִּיל משֶׁה"
    verb = Token(start=0, end=8, surface="וּמַלִּיל", lemma="מַלֵּיל", band=0)
    name = Token(start=9, end=14, surface="משֶׁה", lemma="משה", band=0, pos="PROPN")
    assert _stem_line(True, verb, text) == "Stem=Pael"
    assert _stem_line(False, verb, text) == "", "not on a Hebrew page"
    assert _stem_line(True, name, text) == ""
