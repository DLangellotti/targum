"""The order of the Bavli and the Daf Yomi (David, 2026-12-02): `talmud.shas`.

The Daf Yomi is worked out by arithmetic on the box and in the page, so it is held here to
dates read off Hebcal's calendar on 2026-12-02, the ends of the cycle and the stretch
after Meilah where Kinnim, Tamid and Middot are numbered on from it among them.
"""

from __future__ import annotations

from datetime import date

import pytest

from targum.talmud import build, shas

#: What Hebcal's calendar says the Daf Yomi reads, by date (fetched 2026-12-02).
HEBCAL = [
    ("2020-01-05", "Berakhot", 2),
    ("2020-03-08", "Shabbat", 2),
    ("2021-06-15", "Yoma", 65),
    ("2022-02-01", "Moed Katan", 20),
    ("2023-07-20", "Gittin", 65),
    ("2024-05-12", "Bava Metzia", 74),
    ("2025-03-03", "Sanhedrin", 76),
    ("2025-11-01", "Zevachim", 48),
    ("2026-12-02", "Arakhin", 15),
    ("2027-01-15", "Temurah", 26),
    ("2027-03-12", "Meilah", 22),
    ("2027-03-13", "Kinnim", 23),
    ("2027-03-15", "Kinnim", 25),
    ("2027-03-16", "Tamid", 26),
    ("2027-03-23", "Tamid", 33),
    ("2027-03-24", "Middot", 34),
    ("2027-03-27", "Middot", 37),
    ("2027-03-28", "Niddah", 2),
    ("2027-06-07", "Niddah", 73),
    ("2027-06-08", "Berakhot", 2),
    # The two cycles before, which read the same count.
    ("2013-10-01", "Pesachim", 103),
    ("2017-05-01", "Bava Batra", 99),
]


@pytest.mark.parametrize(("day", "tractate", "daf"), HEBCAL)
def test_the_daf_yomi_is_hebcals(day: str, tractate: str, daf: int) -> None:
    assert shas.daf_yomi(date.fromisoformat(day)) == (tractate, daf)


def test_a_cycle_is_2711_days_with_shekalim_its_22() -> None:
    assert shas.CYCLE_DAYS == 2711
    assert ("Shekalim", 2, 22) in shas.DAF_YOMI


def test_before_the_vilna_count_the_arithmetic_says_so() -> None:
    with pytest.raises(ValueError):
        shas.daf_yomi(date(1970, 1, 1))


# -- amudim ------------------------------------------------------------------------------


def test_an_amud_and_its_place_are_one_count() -> None:
    assert shas.amud_index("2a") == 3 and shas.amud_index("2b") == 4
    assert shas.amud_index("64a") == 127
    for at in range(3, 400):
        assert shas.amud_index(shas.amud_at(at)) == at
    with pytest.raises(ValueError):
        shas.amud_index("2c")


def test_a_tractate_is_named_in_an_address_as_sefaria_names_it() -> None:
    assert shas.slug("Bava Kamma") == "Bava_Kamma"
    assert shas.unslug("Bava_Kamma") == "Bava Kamma"
    assert shas.unslug("bava kamma") == "Bava Kamma"
    assert shas.unslug("Shekalim") == "", "the corpus has no Shekalim"
    assert shas.unslug("../etc") == ""


def index(
    name: str, hebrew: str, chapters: list[str], length: int, order: int
) -> dict[str, object]:
    """A tractate's raw index, in Sefaria's shape, as much of it as is read."""
    return {
        "title": name,
        "order": [order, 1],
        "schema": {
            "titles": [{"lang": "he", "text": hebrew, "primary": True}],
            "lengths": [length, 100],
        },
        "alt_structs": {
            "Chapters": {
                "nodes": [
                    {
                        "wholeRef": f"{name} {one}",
                        "titles": [{"lang": "he", "text": f"{hebrew}{n}"}],
                    }
                    for n, one in enumerate(chapters, start=1)
                ]
            }
        },
    }


def test_a_tractate_is_read_off_its_index() -> None:
    tamid = shas.tractate_from_index(
        index("Tamid", "T", ["25b:1-28b:7", "28b:8-30a:4", "33b:1-12"], 66, 36)
    )
    assert (tamid.first, tamid.last, tamid.order) == ("25b", "33b", 36)
    assert tamid.amudim()[:2] == ["25b", "26a"] and tamid.amudim()[-1] == "33b"
    assert len(tamid.amudim()) == 66 - 50 + 1
    assert tamid.perek_of("25b") == 1 and tamid.perek_of("28b") == 1, "opens in the first"
    assert tamid.perek_of("29a") == 2 and tamid.perek_of("33b") == 3


def two_tractates() -> list[shas.Tractate]:
    return [
        shas.Tractate("Meilah", "M", "2a", "22a", order=35),
        shas.Tractate("Tamid", "T", "25b", "33b", order=36),
        shas.Tractate("Niddah", "N", "2a", "73a", order=38),
    ]


def test_the_amud_after_the_last_of_a_tractate_is_the_next_tractates_first() -> None:
    places = build.sequence(two_tractates())
    at = next(n for n, p in enumerate(places) if p.ref == "Meilah 22a")
    before, after = build.neighbours(places, at)
    assert before is not None and before.ref == "Meilah 21b"
    assert after is not None and after.ref == "Tamid 25b"
    first = next(n for n, p in enumerate(places) if p.ref == "Niddah 2a")
    assert build.neighbours(places, first)[0].ref == "Tamid 33b"  # type: ignore[union-attr]
    assert build.neighbours(places, 0)[0] is None
    assert build.neighbours(places, len(places) - 1)[1] is None


def test_a_daf_with_no_gemara_opens_the_next_that_has_one() -> None:
    corpus = two_tractates()
    assert shas.opens("Tamid", 26, corpus) == ("Tamid", "26a")
    assert shas.opens("Kinnim", 23, corpus) == ("Tamid", "25b")
    assert shas.opens("Middot", 35, corpus) == ("Niddah", "2a")
    # A side the tractate does not start on is the other side of the same daf.
    assert shas.opens("Tamid", 25, corpus) == ("Tamid", "25b")
