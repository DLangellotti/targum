"""The rules the daf is read by (targum-internal#775): what is beside an amud and in which
edition, where its Mishnah is Hebrew, what a comment quotes, a line's address, the moves
lens, and the row the catalogue files."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path
from typing import Any

import pytest

from targum.ingest.fetch import sefaria
from targum.models import Token
from targum.render import builder

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "src" / "targum" / "render" / "assets" / "vendor" / "daf-renderer"


@pytest.mark.parametrize(
    ("ref", "found"),
    [
        ("Rashi on Berakhot 2a-2b", ("Rashi", "Berakhot")),
        ("Tosafot on Berakhot 2a", ("Tosafot", "Berakhot")),
        ("Steinsaltz on Shabbat 31a:5-9", ("Steinsaltz", "Shabbat")),
        ("Rashi on Genesis", None),
        ("Rashi on Genesis 1", None),
        ("Ramban on Berakhot 2a", None),
    ],
)
def test_a_commentary_beside_an_amud_is_known_by_name(ref: str, found: Any) -> None:
    assert sefaria.talmud_commentary_of(ref) == found


def test_each_is_read_in_the_one_edition_the_daf_carries() -> None:
    assert sefaria.version_for("he", "Rashi on Berakhot 2a-2b") == "Vilna Edition"
    assert sefaria.version_for("he", "Tosafot on Berakhot 2a-2b") == "Vilna Edition"
    assert (
        sefaria.version_for("he", "Steinsaltz on Berakhot 2a-2b")
        == "William Davidson Edition - Hebrew"
    )
    # Rashi on the Torah is untouched.
    assert sefaria.version_for("he", "Rashi on Genesis") != "Vilna Edition"


def test_one_amud_of_comments_is_one_chapter_not_fourteen() -> None:
    payload = {
        "edition": {"text": [["a", "b"], [], ["c"]]},
        "body": {"sections": ["2a"], "textDepth": 3, "isSpanning": False},
    }
    assert sefaria.chapters(payload) == [[["a", "b"], [], ["c"]]]
    # Two amudim asked for come back as two, each its lines of comments.
    spanning = {
        "edition": {"text": [[["a"], ["b"]], [["c"]]]},
        "body": {"sections": ["2a"], "textDepth": 3, "isSpanning": True},
    }
    assert sefaria.chapters(spanning) == [[["a"], ["b"]], [["c"]]]


def test_a_comment_s_catchword_is_its_opening_words_up_to_the_dash() -> None:
    said = "משעה שהכהנים נכנסים – כהנים שנטמאו"
    assert sefaria.catchword_marked(said) == "<b>משעה שהכהנים נכנסים</b> – כהנים שנטמאו"
    assert sefaria.catchword_marked("<b>already</b> – marked") == "<b>already</b> – marked"
    assert sefaria.catchword_marked("no dash here") == "no dash here"


def test_the_mishnah_runs_from_its_print_head_to_the_gemara_s() -> None:
    assert sefaria.print_head("<big><strong>גְּמָ׳</strong></big> תַּנָּא") == "גמ׳"
    assert sefaria.print_head("<big><strong>מֵאֵימָתַי</strong></big> קוֹרִין") == "מאימתי"
    assert sefaria.print_head("וַחֲכָמִים אוֹמְרִים") == ""
    payload = {
        "edition": {
            "text": [
                "<big><strong>מֵאֵימָתַי</strong></big> קוֹרִין",
                "וַחֲכָמִים אוֹמְרִים",
                "<big><strong>גְּמָ׳</strong></big> תַּנָּא הֵיכָא קָאֵי",
                "וְתוּ מַאי שְׁנָא",
            ]
        },
        "body": {"sections": ["2a"], "textDepth": 2, "heIndexTitle": "ברכות"},
    }
    document = sefaria.document_from_payload(payload, "Berakhot 2a", "arc")
    said = [(b.ref, b.language) for b in document.blocks if b.ref]
    assert said == [
        ("Berakhot 2a:1", "he"),
        ("Berakhot 2a:2", "he"),
        ("Berakhot 2a:3", None),
        ("Berakhot 2a:4", None),
    ]


def test_an_amud_s_line_answers_to_its_address() -> None:
    assert builder.verse_address("Berakhot 2a:3") == "2a:3"
    assert builder.verse_address("Ruth 2:1") == "2:1"
    assert builder.verse_address("Berakhot 2a") == ""


def _token(text: str, word: str, at: int) -> Token:
    start = text.index(word, at)
    return Token(start=start, end=start + len(word), surface=word, lemma=word, band=3)


def test_the_moves_lens_lights_a_term_whole_and_nothing_after_it() -> None:
    text = "מאי טעמא דרבי מיתיבי תניא"
    tokens, at = [], 0
    for word in text.split():
        tokens.append(_token(text, word, at))
        at = tokens[-1].end
    moves = builder._move_lines(text, tokens)
    lit = {tokens[n].surface: moves.get(id(tokens[n])) for n in range(len(tokens))}
    assert lit == {
        "מאי": "Move=question|Term=מאי טעמא",
        "טעמא": "Move=question|Term=מאי טעמא",
        "דרבי": None,
        "מיתיבי": "Move=objection|Term=מיתיבי",
        "תניא": "Move=source|Term=תניא",
    }


def test_a_text_is_read_as_the_daf_only_with_rashi_or_tosafot_beside_it() -> None:
    class Rendering:
        def __init__(self, name: str) -> None:
            self.name = name

    rashi = [Rendering("Berakhot 2"), Rendering("Rashi on Berakhot 2a-2b")]
    assert builder.is_daf("sefaria:arc:Berakhot 2a-2b", rashi)
    assert not builder.is_daf("sefaria:arc:Taanit 23a:14-15", [Rendering("Taanit 23a")])
    assert not builder.is_daf("sefaria:Genesis", rashi)


def _filer() -> Any:
    spec = importlib.util.spec_from_file_location("file_daf", ROOT / "scripts" / "file_daf.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_catalogue_row_reads_the_gemara_with_its_four_sides() -> None:
    from targum import catalogue

    filer = _filer()
    row = filer.row(*filer.RANGES[0])
    entry = catalogue._entry(row)
    assert entry.source == "sefaria:arc:Berakhot 2a-2b" and entry.language == "arc"
    assert [t.source for t in entry.translations] == [
        "sefaria:en:Berakhot 2a-2b",
        "sefaria:Steinsaltz on Berakhot 2a-2b",
        "sefaria:Rashi on Berakhot 2a-2b",
        "sefaria:Tosafot on Berakhot 2a-2b",
    ]
    assert entry.licence in sefaria.COMMONS and not entry.model
    group = catalogue._collection(filer.collection())
    assert list(group.members) == [row["id"]]


def test_the_vendored_renderer_is_mit_injects_nothing_and_fetches_nothing() -> None:
    assert (VENDOR / "LICENSE").read_text(encoding="utf-8").startswith("MIT License")
    code = (VENDOR / "daf-renderer.min.js").read_text(encoding="utf-8")
    assert not re.search(r"fetch\(|XMLHttpRequest|https?://", code)
    # Its stylesheet is carried as a file of its own: a page whose styles are hashed may
    # not have a <style> made for it.
    assert 'createElement("style")' not in code
    assert ".styles_dafRoot__" in (VENDOR / "daf-renderer.css").read_text(encoding="utf-8")
