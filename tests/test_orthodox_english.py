"""The English beside the Jewish texts is Orthodox, or none (targum-internal#774).

David, 2026-12-01: only Orthodox Jewish sources. `scripts/orthodox_english.py` rewrites a
catalogue's rows to the English `sefaria.version_for` now pins; `cli.seed` builds none of
them with a machine's English instead; and a Touger footnote is read whole.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from targum.cli import unbought_english
from targum.ingest.fetch import sefaria

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "orthodox_english.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("orthodox_english", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


script = _load()


def _row(entry_id: str, source: str, name: str) -> dict[str, Any]:
    return {
        "id": entry_id,
        "source": source.replace("sefaria:en:", "sefaria:"),
        "language": "he",
        "translations": [{"name": name, "source": source, "licence": "Public Domain"}],
    }


JPS = "The Holy Scriptures: A New Translation (JPS 1917)"
KULP = "Mishnah Yomit by Dr. Joshua Kulp"


def test_each_retired_english_becomes_the_pinned_orthodox_one_or_none() -> None:
    rows = [
        _row("jonah", "sefaria:en:Jonah", JPS),
        _row("bible-ruth-jonah-11", "sefaria:en:Jonah 1:1-6", JPS),
        _row("mishnah-megillah", "sefaria:en:Mishnah Megillah", KULP),
        _row("mishnah-kelim", "sefaria:en:Mishnah Kelim", KULP),
        _row("mishnah-bikkurim", "sefaria:en:Mishnah Bikkurim 1-3", KULP),
        _row(
            "targum-jonathan-genesis",
            "sefaria:en:Targum Jonathan on Genesis",
            "J. W. Etheridge, The Targum of Jonathan ben Uzziel, London, 1862",
        ),
        _row(
            "targum-jonathan-isaiah",
            "sefaria:en:Targum Jonathan on Isaiah",
            "The Chaldee Paraphrase on the Prophet Isaiah, London, 1871",
        ),
        _row(
            "mt-rest",
            "sefaria:en:Mishneh Torah, Rest on the Tenth of Tishrei",
            "Sefaria Community Translation",
        ),
        _row(
            "mt-gifts",
            "sefaria:en:Mishneh Torah, Gifts to the Poor",
            "Gifts for the Poor, Trans. by Joseph B. Meszler, Williamsburg, Virginia, 2003",
        ),
        # Kept: Orthodox already, and the one Community Translation that stays.
        _row("psalms", "sefaria:en:Psalms", "The Rashi Ketuvim by Rabbi Shraga Silverstein"),
        _row(
            "targum-jonathan-jonah",
            "sefaria:en:Targum Jonathan on Jonah",
            "Sefaria Community Translation",
        ),
    ]
    out, changes = script.rewrite(rows)
    english = {row["id"]: [t["name"] for t in row["translations"]] for row in out}
    assert english["jonah"] == english["bible-ruth-jonah-11"] == [sefaria.KOREN]
    assert english["mishnah-megillah"] == ["William Davidson Edition - English"]
    assert english["mishnah-kelim"] == english["mishnah-bikkurim"] == []
    assert english["targum-jonathan-genesis"] == english["targum-jonathan-isaiah"] == []
    assert english["mt-rest"] == english["mt-gifts"] == [sefaria.TOUGER]
    assert english["psalms"] == ["The Rashi Ketuvim by Rabbi Shraga Silverstein"]
    assert english["targum-jonathan-jonah"] == ["Sefaria Community Translation"]
    assert len(changes) == 9
    koren = next(row for row in out if row["id"] == "jonah")["translations"][0]
    assert koren["licence"] == "CC-BY-NC" and koren["source"] == "sefaria:en:Jonah"
    assert koren["notes"]["ru"]


def test_a_row_already_rewritten_is_left_alone() -> None:
    once, _ = script.rewrite([_row("jonah", "sefaria:en:Jonah", JPS)])
    twice, changes = script.rewrite(once)
    assert twice == once and changes == []


def test_every_english_it_can_put_on_has_a_name_and_a_licence_the_shelf_serves() -> None:
    for version, (publisher, licence, note, note_ru) in script.EDITIONS.items():
        assert licence in {"Public Domain", "CC0", "CC-BY", "CC-BY-NC"}, version
        assert publisher and note and note_ru, version
    for book in sefaria.MISHNAH_ENGLISH.values():
        assert book in script.EDITIONS


class _Row:
    def __init__(self, source: str, translations: tuple[str, ...]) -> None:
        self.source = source
        self.translations = translations


def test_seed_buys_no_english_for_a_jewish_text_that_has_none() -> None:
    assert not unbought_english(_Row("sefaria:Mishnah Kelim", ()))
    assert unbought_english(_Row("sefaria:Mishnah Megillah", ("sefaria:en:Mishnah Megillah",)))
    # Not a Sefaria text, or not into English: as before.
    assert unbought_english(_Row("dialogue:scene-1", ()))
    assert unbought_english(_Row("sefaria:Mishnah Kelim", ()), to="ru")


def test_a_touger_footnote_with_italics_inside_is_read_whole() -> None:
    verse = (
        'he should leave a small portion<sup class="footnote-marker">1</sup>'
        '<i class="footnote">I.e., the mitzvah of <i>pe\'ah</i> is fulfilled so.</i>'
        " of the standing grain."
    )
    found = sefaria.marked(verse, commentary=False)
    assert found.notes == (
        ("he should leave a small portion", "1", "I.e., the mitzvah of pe'ah is fulfilled so."),
    )
    assert sefaria.plain(verse) == "he should leave a small portion of the standing grain."
