"""Hebrew spelled the way it sounds: a hearing's sound-alike letters put right, and
nothing else about it changed."""

from __future__ import annotations

from targum.transcribe.models import Refined, RefinedParagraph, Transcript, Word
from targum.transcribe.refine.punctuate import Punctuator
from targum.transcribe.refine.respell import Respeller, corrections, fold, sounds_alike
from targum.transcribe.refine.rules import RuleRefiner

#: The screen that asked for this (2026-12-30): "smokes" heard as מאשן, "the hatred" as
#: השנה.
HEARD = "מה זה השנה זה שהימין מאשן זה לא מאפשר לו להציע אלטרנטיבה"


def heard(text: str) -> list[Word]:
    return [Word(text=piece, start=n, end=n + 0.8) for n, piece in enumerate(text.split())]


def stub(answer: str) -> tuple[list[str], object]:
    prompts: list[str] = []

    def ask(prompt: str) -> tuple[str, int, int]:
        prompts.append(prompt)
        return answer, 100, 10

    return prompts, ask


def test_letters_that_share_a_sound_fold_into_one() -> None:
    assert fold("מאשן") == fold("מעשן")
    assert fold("השנה") == fold("השנאה")
    assert fold("עלבון") == fold("אלבון")
    assert fold("למעט") == fold("למהט")
    assert fold("לחול") == fold("לכל")
    assert fold("העיתוי") == fold("העיטוי")
    assert fold("כשהגמרא") == fold("כשהגמרה")


def test_only_a_change_of_spelling_sounds_alike() -> None:
    assert sounds_alike("מאשן", "מעשן")
    assert sounds_alike("מאשן.", "מעשן"), "a mark around the word is not a letter"
    assert not sounds_alike("מעשן", "מעשן"), "no change is no correction"
    assert not sounds_alike("מאשן", "מעשנים"), "a different word is not a spelling"
    assert not sounds_alike("הביטו", "הווטו"), "ב and ו are not folded"
    assert not sounds_alike("או", "אי"), "a word with no sound left is never changed"
    assert not sounds_alike("smoke", "smoked")


def test_a_correction_must_name_the_word_it_corrects() -> None:
    words = HEARD.split()
    answer = "\n".join(
        [
            "3 השנה השנאה",
            "6 מאשן מעשן",
            "8 מאפשר מאפשרת",  # a different word, not a spelling
            "2 השנה השנאה",  # the wrong number for that word
            "99 מאשן מעשן",  # no such word
            "here is my answer",
        ]
    )
    assert corrections(words, answer) == {2: "השנאה", 5: "מעשן"}


def test_a_hearing_keeps_its_words_and_clocks_and_gains_spelling() -> None:
    prompts, ask = stub("3 השנה השנאה\n6 מאשן מעשן\n")
    respeller = Respeller(ask=ask)  # type: ignore[arg-type]
    words = heard(HEARD)
    fixed = respeller.fix(words, "he")
    assert [w.text for w in fixed] == HEARD.replace("השנה", "השנאה").replace("מאשן", "מעשן").split()
    assert [(w.start, w.end) for w in fixed] == [(w.start, w.end) for w in words]
    assert "6 מאשן" in prompts[0], "each word goes with its number"
    assert respeller.spent.calls == 1


def test_a_language_other_than_hebrew_is_never_sent() -> None:
    prompts, ask = stub("1 smoke smokes")
    words = heard("the right smoke")
    assert Respeller(ask=ask).fix(words, "en") == words  # type: ignore[arg-type]
    assert prompts == []


def test_a_failed_request_leaves_the_stretch_as_heard() -> None:
    def ask(prompt: str) -> tuple[str, int, int]:
        raise RuntimeError("overloaded")

    words = heard(HEARD)
    assert Respeller(ask=ask).fix(words, "he") == words  # type: ignore[arg-type]


def test_the_rules_respell_before_they_punctuate_and_count_both() -> None:
    _, spell = stub("6 מאשן מעשן")
    seen: list[str] = []

    def punctuate(prompt: str) -> tuple[str, int, int]:
        seen.append(prompt)
        return "", 50, 5

    refiner = RuleRefiner(
        Punctuator(ask=punctuate),  # type: ignore[arg-type]
        Respeller(ask=spell),  # type: ignore[arg-type]
    )
    assert refiner.name == "rules/3+respell/1+punctuate/1"
    text = " ".join([HEARD] * 2)
    refined = refiner.refine(Transcript(provider="test", language="he", words=heard(text)))
    assert "מעשן" in refined.paragraphs[0].text
    assert "מעשן" in seen[0], "the punctuator reads the corrected words"
    assert refiner.spent.calls == 2


def test_a_part_refined_before_the_check_stands() -> None:
    """New hearings only (David, 2026-12-30): a part already read stays as it was, so its
    translation, its reader's place and its corrections are not bought or moved again."""
    _, ask = stub("")
    refiner = RuleRefiner(
        Punctuator(ask=ask),  # type: ignore[arg-type]
        Respeller(ask=ask),  # type: ignore[arg-type]
    )
    text = "זה משפט אחד שלם. והנה משפט שני, שנמשך עוד קצת. " * 4
    kept = Refined(
        refiner="rules/3+punctuate/1",
        paragraphs=[RefinedParagraph(text=text, words=heard(text))],
    )
    assert refiner.keeps(kept)


def test_a_minute_costs_under_a_cent_to_check() -> None:
    assert 0 < Respeller().dollars_per_minute() < 0.01
