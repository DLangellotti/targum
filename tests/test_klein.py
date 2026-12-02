"""A Tanakh word's meaning from Klein's dictionary (design.md §12, 2026-12-01).

David: "We want only orthodox jewish sources." STEP Bible's brief lexicon is gone, and a
card's brief meaning is the first sense of Rabbi Ernest Klein's entry, cut by rule.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from targum.annotate import klein, oshb
from targum.errors import TargumError


def _entry(headword: str, definition: str, lexicon: str = klein.LEXICON) -> dict[str, object]:
    return {
        "headword": headword,
        "parent_lexicon": lexicon,
        "content": {"senses": [{"definition": definition}]},
    }


@pytest.mark.parametrize(
    ("said", "cut"),
    [
        ("to create.", "to create"),
        ("king.", "king"),
        ("son.", "son"),
        ("doing, making, deed.", "doing, making, deed"),
        ("wanderer, wayfarer. 2 visitor, guest.", "wanderer, wayfarer"),
        ("purple (a hapax legomenon in the Bible, occurring <a href='/Ex'>Ex.</a>).", "purple"),
        ("to fly, glide (in the air).", "to fly, glide"),
        ("marjoram; others identify it with <i>hyssop</i>.", "marjoram"),
        ("a liquid measure (the sixth part of a <a>bath</a>).", "a liquid measure"),
        ("1. king", "king"),
        ("day, daytime, time — period", "day, daytime, time"),
        ("he made fat; he recovered (from illness).", "he made fat"),
        ("to stamp, to kick, to despise, to spurn.", "to stamp"),
        ("[Aram.] mother.", "mother"),
        ("see <a dir='rtl'>אָן</a>.", ""),
        ("PN Shem — the name of one of Noah’s sons.", ""),
        ("name of Jerusalem in Is. 29:1.", ""),
        ("", ""),
    ],
)
def test_a_definition_is_cut_to_its_first_sense_by_rule(said: str, cut: str) -> None:
    assert klein.cut(said) == cut


def test_only_klein_is_read_from_an_answer_and_only_its_first_definition() -> None:
    answer = [
        _entry("מֶלֶךְ", "king."),
        _entry("מֶלֶךְ", "a king; a ruler", lexicon="BDB Augmented Strong"),
        {
            "headword": "ברא ᴵ",
            "parent_lexicon": klein.LEXICON,
            "content": {
                "senses": [
                    {"senses": [{"definition": "to create."}]},
                    {"definition": "he created, shaped."},
                ]
            },
            "notes": "[cp. Aram., Syr. בּֽרָא (= to create)]",
        },
    ]
    assert klein.entries_of(answer) == [
        {"hw": "מֶלֶךְ", "def": "king."},
        {"hw": "ברא ᴵ", "def": "to create."},
    ]


def test_a_noun_takes_the_entry_pointed_as_the_lexicon_points_it() -> None:
    entries = [{"hw": "בְּרָא", "def": "son."}, {"hw": "ברא ᴵ", "def": "to create."}]
    assert klein.pick("בָּרָא", True, entries) == {"hw": "ברא ᴵ", "def": "to create."}
    king = [{"hw": "מֶלֶךְ ᴵ", "def": "king."}, {"hw": "מלך ᴵ", "def": "to reign."}]
    assert klein.pick("מֶלֶךְ", False, king) == {"hw": "מֶלֶךְ ᴵ", "def": "king."}
    assert klein.pick("מָלַךְ", True, king) == {"hw": "מלך ᴵ", "def": "to reign."}


def test_a_verb_takes_the_first_of_klein_s_roots_spelled_as_it_is() -> None:
    entries = [
        {"hw": "ברא ᴵ", "def": "to create."},
        {"hw": "ברא ᴵᴵ", "def": "to be fat."},
        {"hw": "בְּרָא", "def": "son."},
    ]
    assert klein.pick("בָּרָא", True, entries)["def"] == "to create."  # type: ignore[index]


def test_two_entries_and_no_way_to_say_which_is_nothing() -> None:
    entries = [{"hw": "אֵלָה", "def": "terebinth."}, {"hw": "אָלָה ᴵ", "def": "oath."}]
    assert klein.pick("אֵלֶּה", False, entries) is None
    assert klein.pick("אַלָּה", False, [{"hw": "אַלָּה", "def": "oak."}])["def"] == "oak."  # type: ignore[index]
    assert klein.pick("אֵל", False, [{"hw": "אַלָּה", "def": "oak."}]) is None


def test_cantillation_and_meteg_do_not_part_a_headword_from_its_entry() -> None:
    assert klein.headword_key("אוֹרֵֽחַ") == klein.headword_key("אוֹרֵחַ")
    assert klein.headword_key("ברא ᴵᴵ") == "ברא"
    assert klein.is_root("ברא ᴵ") and not klein.is_root("בְּרָא")


def test_verbs_are_the_numbers_the_tagging_reads_as_verbs() -> None:
    books = [
        [
            ["בָּרָא", ["בָּרָא"], ["1254 a"], ["Vqp3ms"], ""],
            ["בְּרֵאשִׁית", ["בְּ", "רֵאשִׁית"], ["b", "7225"], ["R", "Ncfsa"], ""],
        ]
    ]
    assert klein.verbs(books) == {"1254"}


def test_the_table_files_each_number_bare_and_says_nothing_it_cannot_name() -> None:
    headwords = {"1254": "בָּרָא", "1121": "בֵּן", "4428": "מֶלֶךְ", "424": "אֵלָה"}
    raw = {
        "ברא": [{"hw": "ברא ᴵ", "def": "to create."}, {"hw": "ברא ᴵᴵ", "def": "to be fat."}],
        "בן": [{"hw": "בֵּן", "def": "son, child."}],
        "מלך": [{"hw": "מֶלֶךְ", "def": "king."}],
        "אלה": [{"hw": "אָלָה", "def": "oath."}, {"hw": "אַלָּה", "def": "oak."}],
    }
    assert klein.table(headwords, raw, {"1254"}) == {
        "1254": "to create",
        "1121": "son, child",
        "4428": "king",
    }


def test_the_fetch_asks_once_per_spelling_and_resumes(tmp_path: Path) -> None:
    asked: list[str] = []
    answers = {
        "מלך": [_entry("מֶלֶךְ", "king."), _entry("מלך ᴵ", "to reign.")],
        "בן": [_entry("בֵּן", "son.")],
    }

    def get(url: str) -> object:
        asked.append(url)
        for spelling, answer in answers.items():
            if url == klein.SOURCE.format(word=__import__("urllib.parse").parse.quote(spelling)):
                return answer
        return []

    headwords = {"4428": "מֶלֶךְ", "4427": "מָלַךְ", "1121": "בֵּן"}
    assert klein.fetch(tmp_path, headwords, {"4427"}, get=get) == 3
    table = json.loads((tmp_path / klein.FILE).read_text(encoding="utf-8"))
    assert table == {"4428": "king", "4427": "to reign", "1121": "son"}
    assert len(asked) == 2, "one question a spelling"
    raw = json.loads((tmp_path / klein.RAW).read_text(encoding="utf-8"))
    assert set(raw) == {"מלך", "בן"}
    assert all(set(entry) == {"hw", "def"} for entries in raw.values() for entry in entries)
    klein.fetch(tmp_path, headwords, {"4427"}, get=get)
    assert len(asked) == 2, "what was asked before is not asked again"


def test_a_table_chosen_the_old_way_is_written_again_without_asking(tmp_path: Path) -> None:
    # A box keeps its table, so a better `pick` reached nobody until the file was
    # deleted by hand. The stamp says how it was chosen; a stale one is written again
    # from what Sefaria already answered.
    (tmp_path / klein.RAW).write_text(
        json.dumps(
            {
                "שבר": [
                    {"hw": "שׂבר ᴵ", "def": "to look out."},
                    {"hw": "שׁבר ᴵ", "def": "to break."},
                ]
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / klein.FILE).write_text(json.dumps({"7665": "to look out"}), encoding="utf-8")
    assert not klein.current(tmp_path), "no stamp: written before stamps"

    def get(url: str) -> object:
        raise AssertionError("nothing is asked again")

    klein.fetch(tmp_path, {"7665": "שָׁבַר"}, {"7665"}, get=get)
    assert klein.current(tmp_path)
    assert json.loads((tmp_path / klein.FILE).read_text(encoding="utf-8")) == {"7665": "to break"}
    (tmp_path / klein.STAMP).write_text("1", encoding="utf-8")
    assert not klein.current(tmp_path)


def test_a_card_reads_klein_with_targum_s_fixes_on_top(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TARGUM_MODEL_DIR", str(tmp_path / "models"))
    home = tmp_path / "models" / "oshb"
    home.mkdir(parents=True)
    (home / klein.FILE).write_text(json.dumps({"4428": "king", "6310": "lip"}), encoding="utf-8")
    oshb.forget()
    monkeypatch.setattr(klein, "_FIXES", {"6310": "mouth"})
    try:
        assert oshb.brief("4428") == "king"
        assert oshb.brief("H4428") == "king"
        assert oshb.brief("1254 a") == ""
        assert oshb.brief("6310") == "mouth"
        assert oshb.brief("") == ""
    finally:
        oshb.forget()


def test_the_change_note_names_klein_its_licence_and_nothing_of_step_bible() -> None:
    note = klein.CHANGES.read_text(encoding="utf-8")
    assert "Klein" in note and "CC BY-NC 4.0" in note and "Carta Jerusalem" in note
    assert "STEP" not in note and "Tyndale" not in note
    for line in note.splitlines():
        if line.strip() and not line.startswith("#"):
            fields = line.split("\t")
            assert len(fields) == 4 and fields[0].isdigit() and fields[2].strip(), line


def test_step_bible_is_gone_from_the_code_that_reads_or_credits_meanings() -> None:
    root = Path(klein.__file__).resolve().parent.parent
    for path in [
        root / "annotate" / "gloss.py",
        root / "render" / "builder.py",
        root / "render" / "templates" / "reader.html.j2",
        root / "render" / "templates" / "how.html.j2",
        root / "cli.py",
    ]:
        text = path.read_text(encoding="utf-8")
        assert "STEP" not in text.replace("_STEP", "").replace("STEPS", ""), path
        assert "tbesh" not in text.lower(), path
    assert not (root / "annotate" / "tbesh_changes.tsv").exists()


def test_a_spelling_sefaria_will_not_answer_is_asked_again_next_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A 504 once cut a whole fetch off. Each spelling is asked a few times; one that
    still fails leaves the table unwritten, so the next fetch asks for it alone."""
    monkeypatch.setattr(klein, "pause", lambda _seconds: None)
    tries: dict[str, int] = {}

    def get(url: str) -> object:
        tries[url] = tries.get(url, 0) + 1
        if "%D7%91%D7%9F" in url:  # בן never answers
            raise RuntimeError("504")
        if tries[url] < 3:
            raise RuntimeError("504")
        return [_entry("מֶלֶךְ", "king.")]

    headwords = {"4428": "מֶלֶךְ", "1121": "בֵּן"}
    with pytest.raises(TargumError, match="did not answer for 1 spellings"):
        klein.fetch(tmp_path, headwords, set(), get=get)
    assert not (tmp_path / klein.FILE).exists()
    assert set(json.loads((tmp_path / klein.RAW).read_text(encoding="utf-8"))) == {"מלך"}
    assert max(tries.values()) == klein.TRIES


def test_a_verb_is_its_root_before_a_noun_pointed_as_it_is() -> None:
    """רָאָה is to see, not Klein's רָאָה a kite; עָלָה to go up, not a lactating animal."""
    entries = [{"hw": "רָאָה", "def": "kite."}, {"hw": "ראה", "def": "to see."}]
    assert klein.pick("רָאָה", True, entries)["def"] == "to see."  # type: ignore[index]
    assert klein.pick("רָאָה", False, entries)["def"] == "kite."  # type: ignore[index]


def test_a_shuruk_is_a_vowel_and_a_shin_dot_is_not() -> None:
    """שׁוּב again is not the root שׁוב to return; שׁמע is a root."""
    assert klein.is_root("שׁמע") and klein.is_root("עשׂה ᴵ")
    assert not klein.is_root("שׁוּב")
    entries = [{"hw": "שׁוּב", "def": "again."}, {"hw": "שׁוב", "def": "to return."}]
    assert klein.pick("שׁוּב", True, entries)["def"] == "to return."  # type: ignore[index]


def test_a_shin_is_not_a_sin() -> None:
    """שָׁבַע is to swear, not Klein's שׂבע to be sated, though `bare` spells them alike."""
    raw = {
        "שבע": [
            {"hw": "שׁבע ᴵ", "def": "to swear."},
            {"hw": "שֽׂבַע", "def": "plenty."},
            {"hw": "שׂבע", "def": "to be sated."},
        ],
        "שבר": [{"hw": "שׁבר ᴵ", "def": "to break."}, {"hw": "שׂבר", "def": "to look."}],
        "שאר": [{"hw": "שׂאר", "def": "to leaven."}, {"hw": "שׁאר ᴵ", "def": "to remain."}],
    }
    headwords = {"7650": "שָׁבַע", "7665": "שָׁבַר", "7604": "שָׁאַר"}
    assert klein.table(headwords, raw, {"7650", "7665", "7604"}) == {
        "7650": "to swear",
        "7665": "to break",
        "7604": "to remain",
    }
    assert klein.shin_dots("שָׁבַע") == "1" and klein.shin_dots("שׂבע") == "2"
    # Where Klein dots none of them as the headword is dotted, the old reading stands.
    assert klein.pick("שָׁבַע", True, [{"hw": "שבע", "def": "seven."}])["def"] == "seven."  # type: ignore[index]


def test_the_change_note_fixes_the_shin_roots_whatever_klein_answers() -> None:
    fixes = klein.changes()
    assert fixes["7650"] == "to swear"
    assert fixes["7665"] == "to break"
    assert fixes["7604"] == "to remain, be left"


def test_homographs_are_taken_in_klein_s_order_whatever_order_sefaria_answers_in() -> None:
    entries = [
        {"hw": "רַב ᴵᴵᴵ", "def": "lord, chief."},
        {"hw": "רַב ᴵ", "def": "much, many."},
        {"hw": "רַב ᴵᴵ", "def": "enough."},
    ]
    assert klein.pick("רַב", False, entries)["def"] == "much, many."  # type: ignore[index]


def test_a_dagesh_klein_leaves_off_does_not_part_a_word_from_its_entry() -> None:
    entries = [{"hw": "בֶּֽגֶד ᴵᴵ", "def": "betrayal."}, {"hw": "בֶֽגֶד ᴵ", "def": "garment."}]
    assert klein.pick("בֶּגֶד", False, entries)["def"] == "garment."  # type: ignore[index]


def test_a_holam_klein_writes_as_a_meteg_is_matched_loosely_where_only_one_fits() -> None:
    month = [{"hw": "חָדָשׁ", "def": "new."}, {"hw": "חֽדֶשׁ", "def": "new moon, month."}]
    assert klein.pick("חֹדֶשׁ", False, month)["def"] == "new moon, month."  # type: ignore[index]
    fat = [{"hw": "חָלָב", "def": "milk."}, {"hw": "חֵֽלֶב", "def": "fat."}]
    assert klein.pick("חֶלֶב", False, fat) is None, "segol is not tsere: milk is not fat"


def test_names_take_no_gloss() -> None:
    books = [[["שָׁאוּל", ["שָׁאוּל"], ["7586"], ["Npm"], ""]]]
    assert klein.names(books) == {"7586"}
    raw = {"שאול": [{"hw": "שָׁאוּל", "def": "borrowed."}]}
    assert klein.table({"7586": "שָׁאוּל"}, raw, set(), {"7586"}) == {}
    assert klein.table({"7586": "שָׁאוּל"}, raw, set()) == {"7586": "borrowed"}


@pytest.mark.parametrize(
    ("said", "cut"),
    [
        (", אַרְבָּעָה m. adj. four.", "four"),
        ("(dual שְׁנָתַיִם, pl. שָׁנִים) year.", "year"),
        ("ten (m. עֲשָׂרָה, pl. עֲשָׂרוֹת).", "ten"),
        (
            "the mark of the accusative. Usually prefixed only to a definite noun.",
            "the mark of the accusative",
        ),
        ("(dual עֵינַיִם)", ""),
    ],
)
def test_grammar_and_other_forms_before_a_meaning_are_left_out(said: str, cut: str) -> None:
    assert klein.cut(said) == cut


def test_a_definition_that_is_only_a_comma_is_passed_over_for_the_next() -> None:
    content = {"senses": [{"definition": ", <a>אַרְבָּעָה</a>"}, {"definition": "four."}]}
    assert klein.first_definition(content) == "four."
    assert (
        klein.first_definition({"senses": [{"definition": "(dual עֵינַיִם)"}, {"definition": "eye."}]})
        == "eye."
    )


def test_the_scripture_fetch_writes_a_stale_table_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The books on disk are not the whole of it: a table chosen the old way sends the
    fetch on, to write it again from its raw answers (2026-12-02, the box kept the table
    `pick` chose before shin and sin were told apart)."""
    from typer.testing import CliRunner

    from targum import cli
    from targum.annotate import oshb

    called: list[bool] = []
    monkeypatch.setattr(oshb, "available", lambda: True)
    monkeypatch.setattr(oshb, "root", lambda: tmp_path)
    monkeypatch.setattr(klein, "current", lambda home: False)
    monkeypatch.setattr(oshb, "fetch", lambda **kwargs: called.append(True) or 39)
    result = CliRunner().invoke(cli.app, ["models", "fetch", "scripture"])
    assert result.exit_code == 0, result.output
    assert called, result.output
    called.clear()
    monkeypatch.setattr(klein, "current", lambda home: True)
    assert CliRunner().invoke(cli.app, ["models", "fetch", "scripture"]).exit_code == 0
    assert not called
