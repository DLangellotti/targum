"""An Aramaic participle, which Aramaic uses as its present, read off its pointing
(`annotate.aramaic_participle`). Every form here is quoted from a text: Daniel and Ezra as
Open Scriptures has them, Onkelos and the later Targumim as Sefaria has them, and the
Talmud's three forms as ling-arc's plan names them."""

from __future__ import annotations

import pytest

from targum.annotate.aramaic_participle import Reading, participle, reading
from targum.models import Token
from targum.render.builder import _participle_line


@pytest.mark.parametrize(
    "word",
    [
        "עָנֵה",  # answering (Daniel): a weak verb's
        "וְאָמַר",  # and saying: a patah before the ר
        "וְאָמְרִין",  # and saying, plural
        "יָדַע",  # knowing
        "שָׁאֵל",  # asking
        "קָאֵם",  # standing: a hollow verb's, and not קָ־ on anything
        "דָיְרִין",  # dwelling, plural: the hollow verb's י with its shva
        "נָחִת",  # coming down: the stative's hiriq
        "יָתֵיב",  # sitting (Onkelos): the ־ֵי־ Onkelos writes
        "דְּאָכְלִין",  # who eat, behind ד
        "סָלְקָן",  # going up, feminine plural
        "יָדְעֵי",  # the ones who know, bound to the word after it
        "יָקִדְתָּא",  # burning, the stative's feminine with "the"
        "מִתְקַטְּלִין",  # being killed: the reflexive's מִתְ־
        "מְשַׁבַּח",  # praising: the pael's doubled letter
        "מְעָרַב",  # mixed: the pael's qamats before a guttural
        "מְהוֹדְעִין",  # making known: the haphel's מְהוֹ־
        "מַשְׁפִּיל",  # bringing low: the afel's hiriq
        "מַהְלְכִין",  # walking: the afel of a guttural, plural
    ],
)
def test_a_participle_is_read_off_its_pointing(word: str) -> None:
    assert participle(word), word


@pytest.mark.parametrize(
    "word",
    [
        "אֲמַר",  # he said: the perfect, a shva on the first letter
        "וַאֲמַר",  # and he said
        "מַלְכָּא",  # the king
        "מַלְכִין",  # kings: the afel's plural to the eye
        "מַדְבַּח",  # altar: the afel's singular has no patah
        "עָלְמָא",  # the world, which the hand table knows as a noun
        "תָקְפָּא",  # strength: a dagesh after the shva, so the qamats is short
        "פָּאתָא",  # bread: the א has no shva
        "סָפְרָא",  # the scribe
        "לָהֵן",  # but
        "קָלֵהּ",  # his voice: the ending is a pronoun
        "בָּרֵיךְ",  # he blessed: the pael, its doubling given up before ר
        "חָטֵית",  # I sinned: a weak verb's perfect
        "וְאָעֵיל",  # and he brought in: the afel's perfect
        "וּמְנָעִית",  # and I withheld
        "מַחְשְׁבַת",  # the thought of
        "קָדָשֵׁי",  # the holy things of: no קָ־ before a letter that is not א
        "דִּכְרִין",  # rams: a ד with a hiriq is the root's
        "אמר",  # unpointed
    ],
)
def test_what_is_not_a_participle_is_not_read_as_one(word: str) -> None:
    assert not participle(word), word


@pytest.mark.parametrize(
    ("word", "said"),
    [
        ("יָדַעְנָא", Reading("1s")),  # I know (the Targum of Psalms)
        ("יָדְעִיתוּן", Reading("2p")),  # you know (the later Targumim)
        ("אָמְרִינַן", Reading("1p")),  # we say (the Talmud)
        ("קָאָמַר", Reading("", ka=True)),  # he is saying: קָא and אָמַר share the א
        ("אָמַר", Reading()),
    ],
)
def test_the_pronoun_fused_on_and_ka_are_read_where_the_participle_is(
    word: str, said: Reading
) -> None:
    assert reading(word) == said


def test_the_build_writes_the_participle_and_never_on_a_name_or_a_hebrew_page() -> None:
    text = "יָדַעְנָא קָאָמַר רָחֵל"
    knows = Token(start=0, end=9, surface="יָדַעְנָא", lemma="ידע", band=0)
    says = Token(start=10, end=17, surface="קָאָמַר", lemma="אמר", band=0)
    name = Token(start=18, end=23, surface="רָחֵל", lemma="רחל", band=0, pos="PROPN")
    assert _participle_line(True, knows, text) == "Ptc=Pres|Encl=1s"
    assert _participle_line(True, says, text) == "Ptc=Pres|Ka=Yes"
    assert _participle_line(False, knows, text) == "", "not on a Hebrew page"
    assert _participle_line(True, name, text) == "", "Rachel is a name"


def test_the_hard_spot_is_covered() -> None:
    """Computed, on the card, and held to a floor against Open Scriptures."""
    from targum import stages

    assert stages.facts("arc").covered["the participle as present, its enclitics and קא"]
