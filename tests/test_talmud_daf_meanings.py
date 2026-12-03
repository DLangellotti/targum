"""Every word on a built amud has the meaning targum already holds (`talmud.meanings`).

David, 2026-12-03, on Berakhot 2a: the Mishnah's הָאַשְׁמוּרָה said "we found nothing —
write your own". The corpus was cut with the Gemara's edition glossary alone, so the
daf's Hebrew went without meanings. These pin the fill: Hebrew takes the hand tables and
the cache, the Gemara never takes the cache, a word written short is never looked up as
the word it spells, and nothing is bought.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from targum.annotate.gloss import EDITION, gloss_key, gloss_provider_name
from targum.cache import Cache
from targum.render.builder import embed_json
from targum.talmud import meanings
from targum.vocalize.base import strip_nikkud

MISHNAH = "מֵאֵימָתַי קוֹרִין עַד סוֹף הָאַשְׁמוּרָה מתני׳"
GEMARA = "מַאי שְׁמַע"
RASHI = "שמע ר' מאי"


def rows(text: str, words: list[tuple[str, int]], kind: int = 0) -> list[list[int]]:
    """Rows as the page carries them: each word's span in the bare text, and its lemma."""
    bare, _ = strip_nikkud(text)
    out = []
    at = 0
    for word, index in words:
        start = bare.index(word, at)
        out.append([start, start + len(word), 0, 0, index, 0, kind, 0, 0])
        at = start + len(word)
    return out


LEMMAS = ["מתי", "קרא", "עד", "סוף", "האשמורה", "מתני", "מאי", "שמע"]
HEADS = ["", "קרא (verb)", "", "", "", "", "", ""]


def page() -> str:
    data: dict[str, Any] = {
        "lemmas": LEMMAS,
        "heads": HEADS,
        "languages": {"s1": "he"},
        "words": {
            "s1": rows(
                MISHNAH,
                [("מאימתי", 0), ("קורין", 1), ("עד", 2), ("סוף", 3), ("האשמורה", 4), ("מתני", 5)],
            ),
            "s2": rows(GEMARA, [("מאי", 6), ("שמע", 7)]),
        },
        "glosses": {"en": ["", "", "", "", "", "", "", "listen"]},
        "translations": {"t0": {"text": {"s1": "x", "s2": "y"}, "language": "en"}},
    }
    late = {
        "translations": {
            "t1": {
                "text": {"s2": RASHI},
                "language": "he",
                "companion": "rashi-he",
                "tokens": {
                    "language": "he",
                    "own": False,
                    "lemmas": ["שמע", "ר", "מאי"],
                    "heads": ["", "", ""],
                    "words": {"s2": rows(RASHI, [("שמע", 0), ("ר", 1), ("מאי", 2)])},
                },
            }
        }
    }
    return (
        "<html><body>"
        f'<script type="application/json" id="targum-data">{embed_json(data)}</script>'
        "<script src=reader.js></script>"
        f'<script type="application/json" id="targum-data-late">{embed_json(late)}</script>'
        "</body></html>"
    )


SEGMENTS = {"s1": MISHNAH, "s2": GEMARA}


@pytest.fixture
def cache(tmp_path: Path) -> Cache:
    held = Cache(tmp_path / "cache")
    for form, said in {
        "מתי": "when",
        "קרא (verb)": "to read",
        "סוף": "end",
        "אשמורה": "night watch",
        "מתני": "my loins",
        "מאי": "May (month)",
        "שמע": "to hear",
        "עד": "witness",
    }.items():
        held.put(
            "gloss",
            gloss_key(held, form, "he", "en", gloss_provider_name()),
            {"gloss": said, "part": ""},
        )
    return held


def blocks(html: str) -> tuple[dict[str, Any], dict[str, Any]]:
    found = {m.group(2): json.loads(m.group(3)) for m in meanings._DATA.finditer(html)}
    return found["targum-data"], found["targum-data-late"]


def filled(cache: Cache, pool: dict[str, str] | None = None, edition: dict[str, str] | None = None):
    sources = meanings.Sources(pool=pool or {}, cache=cache)
    html, count = meanings.refill(page(), edition or {}, sources, SEGMENTS)
    data, late = blocks(html)
    main = dict(zip(LEMMAS, data["glosses"]["en"], strict=True))
    table = late["translations"]["t1"]["tokens"]
    rashi = dict(zip(table["lemmas"], table["glosses"]["en"], strict=True))
    return main, rashi, count, html


def test_a_word_of_the_mishnah_takes_the_meaning_already_held(cache: Cache) -> None:
    main, _, _, _ = filled(cache)
    assert main["מתי"] == "when"
    # Filed under its head, as a meaning is bought (`Token.glossed_as`).
    assert main["קרא"] == "to read"
    assert main["סוף"] == "end"


def test_the_article_left_on_a_lemma_is_read_off_the_pointing(cache: Cache) -> None:
    main, _, _, _ = filled(cache)
    assert main["האשמורה"] == "night watch"
    assert meanings.pointed_article("הָאַשְׁמוּרָה")
    assert meanings.pointed_article("הַכֹּהֲנִים")
    assert not meanings.pointed_article("הֵימֶנָּה")
    assert not meanings.pointed_article("האשמורה"), "unpointed, nothing says it is the article"


def test_a_word_written_short_is_never_the_word_it_spells(cache: Cache) -> None:
    main, rashi, _, _ = filled(cache)
    assert main["מתני"] == "our Mishnah", "מתני׳ is our Mishnah, never 'my loins'"
    assert rashi["ר"] == "Rabbi; Rav"
    assert meanings.written_short("אמר ר' יוחנן", 4, 5) == "ר'"
    assert meanings.written_short('אע"ג דאמר', 0, 2) == 'אע"ג'
    assert meanings.written_short('"מאימתי" קורין', 1, 7) is None, "quoted is not short"


def test_a_word_of_the_gemara_never_takes_the_cache(cache: Cache) -> None:
    main, _, _, _ = filled(cache, edition={"שמע": "listen"})
    assert main["מאי"] == "what?", "the hand table's, never the cache's 'May'"
    assert main["שמע"] == "listen", "the edition's own"
    bare, _, _, _ = filled(cache)
    assert bare["שמע"] == "", "nothing from the cache, whatever it holds"
    pooled, _, _, _ = filled(cache, pool={"שמע": "hear"})
    assert pooled["שמע"] == "hear", "Steinsaltz's, read on other amudim"


def test_a_lemma_met_in_the_gemara_as_well_is_the_gemaras(cache: Cache) -> None:
    sources = meanings.Sources(pool={}, cache=cache)
    out = meanings._fill_table(
        ["שמע"],
        [""],
        {"he": [[0, 3, 0, 0, 0, 0, 0, 0, 0]], "arc": [[0, 3, 0, 0, 0, 0, 0, 0, 0]]},
        lambda _sid: "שמע",
        lambda sid: sid == "he",
        {},
        sources,
        meanings.Count(),
        lambda sid: sid,
    )
    assert out == [""]


def test_a_commentarys_words_are_hebrew(cache: Cache) -> None:
    _, rashi, _, _ = filled(cache)
    assert rashi["שמע"] == "to hear"
    assert rashi["מאי"] == "what?", "the Talmud's hand table answers first"


def test_the_hand_table_answers_before_the_cache(cache: Cache) -> None:
    main, _, _, _ = filled(cache)
    assert main["עד"] == "witness", "no hand entry for עד: the cache's"
    assert meanings.hand("מאי") == "what?"
    assert meanings.hand("ת״ר").startswith("the rabbis taught")


def test_nothing_is_bought_and_the_cache_is_not_written(cache: Cache) -> None:
    before = sorted(cache.root.rglob("*.json"))
    filled(cache)
    assert sorted(cache.root.rglob("*.json")) == before


def test_a_second_fill_changes_nothing(cache: Cache) -> None:
    sources = meanings.Sources(cache=cache)
    once, _ = meanings.refill(page(), {}, sources, SEGMENTS)
    twice, _ = meanings.refill(once, {}, sources, SEGMENTS)
    assert once == twice


def test_the_page_around_the_data_is_left_as_it_was(cache: Cache) -> None:
    _, _, _, html = filled(cache)
    assert html.startswith("<html><body>")
    assert "<script src=reader.js></script>" in html


def test_the_count_says_what_has_a_meaning(cache: Cache) -> None:
    _, _, count, _ = filled(cache)
    assert count.words == {"hebrew": 6, "gemara": 2, "rashi": 3}
    assert count.meant["hebrew"] == 6
    assert count.meant["gemara"] == 1, "מאי by the hand table; שמע has nothing free"
    before = meanings.measure(page())
    assert before.meant["hebrew"] == 0


def test_steinsaltz_across_the_bavli_is_his_habit_not_one_span() -> None:
    books = [
        {"provider": EDITION, "entries": {"מאי": said, "של": "of"}}
        for said in ["What", "what", "what", "What", "What is", "from where"]
    ]
    books.append({"provider": EDITION, "entries": {"של": "ostracism is"}})
    books.append({"provider": "anthropic/x", "entries": {"נמי": "also"}})
    pool = meanings.pool_from(books)
    assert pool["מאי"] == "what", "said in lower case where he says it so"
    assert pool["של"] == "of"
    assert "נמי" not in pool, "a bought glossary is not his"
    few = meanings.pool_from([{"provider": EDITION, "entries": {"טעמא": "reason"}}] * 3)
    assert few == {}, "three amudim are not a habit"
