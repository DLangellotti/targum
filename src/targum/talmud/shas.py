"""The order of the Bavli, its amudim, and the Daf Yomi (David, 2026-12-02).

Two orders, kept apart because they disagree:

* **The corpus's**: the tractates Sefaria holds a Gemara for (`sefaria.TRACTATES`), in
  Sefaria's own order, each from its first amud to its last as Sefaria's index says. That
  is thirty-seven: Shekalim is not among them, because the Vilna Shas prints the
  Yerushalmi's Shekalim and Sefaria files it under the Jerusalem Talmud, not the
  William Davidson Edition; and Tamid opens on 25b.
* **The Daf Yomi's**: the cycle reads Shekalim's twenty-two dafim after Pesachim, as the
  Vilna count has them, and reads Kinnim, Tamid and Middot after Meilah, numbered on from
  it (Kinnim 23–25, Tamid 26–33, Middot 34–37), as the printed volume binds them.
  Kinnim and Middot are Mishnah alone, with no Gemara.

The Daf Yomi is worked out here, by arithmetic, and not asked of anybody: a cycle is
2,711 days, and the fifteenth began on 2020-01-05 at Berakhot 2. The numbers were checked
against Hebcal's calendar, and `tests/test_talmud_shas.py` holds them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

#: `2a` -> 3, `2b` -> 4: Sefaria's own count of amudim, which puts them in order.
_AMUD = re.compile(r"^(?P<daf>\d+)(?P<side>[ab])$")


def amud_index(amud: str) -> int:
    """`2a` -> 3, `2b` -> 4. Raises ValueError for anything that is not an amud."""
    found = _AMUD.match(amud.strip())
    if found is None:
        raise ValueError(f"{amud!r} is not an amud")
    return int(found["daf"]) * 2 - 1 + (found["side"] == "b")


def amud_at(index: int) -> str:
    """3 -> `2a`, 4 -> `2b`."""
    return f"{(index + 1) // 2}{'a' if index % 2 else 'b'}"


def slug(tractate: str) -> str:
    """How a tractate is written in an address and a folder: `Bava Kamma` -> `Bava_Kamma`,
    as Sefaria writes it in its own."""
    return tractate.replace(" ", "_")


def unslug(written: str) -> str:
    """`Bava_Kamma`, `Bava%20Kamma` already unquoted, or `bava kamma` -> `Bava Kamma`,
    whatever the case; "" for anything that is not a tractate of the corpus."""
    from ..ingest.fetch.sefaria import TRACTATES

    wanted = written.replace("_", " ").strip().casefold()
    return next((one for one in TRACTATES if one.casefold() == wanted), "")


@dataclass(frozen=True)
class Perek:
    """A chapter: where it starts, as (amud index, segment), and its name in Hebrew."""

    start: tuple[int, int]
    hebrew: str = ""


@dataclass(frozen=True)
class Tractate:
    """A tractate of the corpus, as Sefaria's index describes it."""

    name: str
    hebrew: str
    first: str
    last: str
    #: Sefaria's order, which is the Shas's: seder, then tractate.
    order: int = 0
    perakim: tuple[Perek, ...] = field(default_factory=tuple)

    def amudim(self) -> list[str]:
        """Every amud, first to last."""
        return [amud_at(i) for i in range(amud_index(self.first), amud_index(self.last) + 1)]

    def perek_of(self, amud: str) -> int:
        """Which chapter an amud opens in, from 1; 0 where the index named none."""
        at = (amud_index(amud), 1)
        found = 0
        for number, perek in enumerate(self.perakim, start=1):
            if perek.start <= at:
                found = number
        return found


_WHOLE = re.compile(r"(?P<amud>\d+[ab]):(?P<line>\d+)")


def tractate_from_index(index: dict[str, object]) -> Tractate:
    """A tractate out of Sefaria's raw index (`/api/v2/raw/index/<title>`): its Hebrew
    name, its chapters with theirs, and the last amud it has text on. Every Hebrew word
    here is Sefaria's."""
    schema = index.get("schema") or {}
    assert isinstance(schema, dict)
    name = str(index.get("title") or "")
    titles = schema.get("titles") or []
    hebrew = next(
        (
            str(one.get("text"))
            for one in titles
            if isinstance(one, dict) and one.get("lang") == "he" and one.get("primary")
        ),
        "",
    )
    structs = index.get("alt_structs") or {}
    assert isinstance(structs, dict)
    nodes = (structs.get("Chapters") or {}).get("nodes") or []
    perakim: list[Perek] = []
    first = ""
    for node in nodes:
        found = _WHOLE.search(str(node.get("wholeRef") or ""))
        if found is None:
            continue
        if not first:
            first = found["amud"]
        named = next(
            (str(one.get("text")) for one in node.get("titles") or [] if one.get("lang") == "he"),
            "",
        )
        perakim.append(Perek((amud_index(found["amud"]), int(found["line"])), named))
    lengths = schema.get("lengths") or []
    assert isinstance(lengths, list)
    if not first or not lengths:
        raise ValueError(f"Sefaria's index of {name or 'a tractate'} has no chapters or length")
    order = index.get("order") or [0]
    assert isinstance(order, list)
    return Tractate(
        name=name,
        hebrew=hebrew,
        first=first,
        last=amud_at(int(lengths[0])),
        order=int(order[0]),
        perakim=tuple(perakim),
    )


# -- the Daf Yomi -------------------------------------------------------------------------

#: The cycle's tractates in its order, each with the first and last daf it reads.
DAF_YOMI: tuple[tuple[str, int, int], ...] = (
    ("Berakhot", 2, 64),
    ("Shabbat", 2, 157),
    ("Eruvin", 2, 105),
    ("Pesachim", 2, 121),
    ("Shekalim", 2, 22),
    ("Yoma", 2, 88),
    ("Sukkah", 2, 56),
    ("Beitzah", 2, 40),
    ("Rosh Hashanah", 2, 35),
    ("Taanit", 2, 31),
    ("Megillah", 2, 32),
    ("Moed Katan", 2, 29),
    ("Chagigah", 2, 27),
    ("Yevamot", 2, 122),
    ("Ketubot", 2, 112),
    ("Nedarim", 2, 91),
    ("Nazir", 2, 66),
    ("Sotah", 2, 49),
    ("Gittin", 2, 90),
    ("Kiddushin", 2, 82),
    ("Bava Kamma", 2, 119),
    ("Bava Metzia", 2, 119),
    ("Bava Batra", 2, 176),
    ("Sanhedrin", 2, 113),
    ("Makkot", 2, 24),
    ("Shevuot", 2, 49),
    ("Avodah Zarah", 2, 76),
    ("Horayot", 2, 14),
    ("Zevachim", 2, 120),
    ("Menachot", 2, 110),
    ("Chullin", 2, 142),
    ("Bekhorot", 2, 61),
    ("Arakhin", 2, 34),
    ("Temurah", 2, 34),
    ("Keritot", 2, 28),
    ("Meilah", 2, 22),
    ("Kinnim", 23, 25),
    ("Tamid", 26, 33),
    ("Middot", 34, 37),
    ("Niddah", 2, 73),
)

#: The first day of the fifteenth cycle, and every cycle's length in days.
CYCLE_START = date(2020, 1, 5)
CYCLE_DAYS = sum(last - first + 1 for _, first, last in DAF_YOMI)
#: Since the eighth cycle (1975-06-24) Shekalim has been read as the Vilna's twenty-two
#: dafim, so every cycle since is this one's length and the arithmetic reaches back to it.
EARLIEST = date(1975, 6, 24)


def daf_yomi(day: date) -> tuple[str, int]:
    """The tractate and daf the Daf Yomi reads on `day`."""
    if day < EARLIEST:
        raise ValueError("the Daf Yomi's count is the Vilna's from 1975-06-24 on")
    left = (day - CYCLE_START).days % CYCLE_DAYS
    for tractate, first, last in DAF_YOMI:
        span = last - first + 1
        if left < span:
            return tractate, first + left
        left -= span
    raise AssertionError("a day past the end of the cycle")  # pragma: no cover


def opens(tractate: str, daf: int, corpus: list[Tractate]) -> tuple[str, str]:
    """Where a daf of the Daf Yomi opens in the corpus, as (tractate, amud).

    Its first amud where the corpus has it, or its second where the tractate starts on
    the daf's second side (Tamid 25b). A daf with no Gemara (Shekalim, Kinnim, Middot)
    opens the first amud after it that has one, in the cycle's order.
    """
    by_name = {one.name: one for one in corpus}
    held = by_name.get(tractate)
    if held is not None:
        for amud in (f"{daf}a", f"{daf}b"):
            if amud_index(held.first) <= amud_index(amud) <= amud_index(held.last):
                return held.name, amud
    names = [name for name, _, _ in DAF_YOMI]
    at = names.index(tractate) if tractate in names else -1
    for name in names[at + 1 :] + names[: at + 1]:
        onward = by_name.get(name)
        if onward is not None:
            return onward.name, onward.first
    raise ValueError("the corpus has no tractate")
