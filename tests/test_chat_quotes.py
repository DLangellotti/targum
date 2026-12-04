"""The chat quotes Aramaic and never writes it (`chat/quotes.py`; design.md §12, "Aramaic's
Alpha is a reader's, not a speaker's", 2026-12-02).

Replies here are recorded in the chat's shape, never asked of a model: every Aramaic word
in them is Onkelos on Genesis from the fixture already in the repository, and an invented
run is made from those words by reordering or joining them, so nothing here writes
Aramaic.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from targum import stages
from targum.chat import prompts, quotes
from targum.chat import quote_cases as cases_module
from targum.chat import session as session_module

TEXTS = cases_module.load_texts()
GEN_1_1 = TEXTS["Genesis 1:1"]["arc"]
GEN_1_3 = TEXTS["Genesis 1:3"]["arc"]
GEN_1_5 = TEXTS["Genesis 1:5"]["arc"]
HE_1_1 = TEXTS["Genesis 1:1"]["he"]


def words(text: str, first: int, last: int) -> str:
    return " ".join(text.split()[first - 1 : last])


def reversed_words(text: str, first: int, last: int) -> str:
    return " ".join(reversed(text.split()[first - 1 : last]))


def held(*texts: str) -> quotes.Sources:
    return quotes.Sources.of(texts or (GEN_1_1, GEN_1_3, GEN_1_5, HE_1_1))


def test_a_sourced_quote_is_kept_as_written() -> None:
    reply = f'The verse opens “{words(GEN_1_1, 1, 3)}”, "in the beginning the Lord created".'
    assert quotes.guarded(reply, held()) == (reply, [])


def test_a_quote_is_compared_without_its_points_and_with_its_spaces_made_single() -> None:
    bare = "".join(ch for ch in words(GEN_1_3, 1, 4) if not 0x0591 <= ord(ch) <= 0x05C7)
    spaced = words(GEN_1_3, 1, 2) + "   " + words(GEN_1_3, 3, 4)
    for quoted in (bare, spaced):
        reply = f"It reads “{quoted}”."
        assert quotes.guarded(reply, held())[0] == reply


def test_invented_aramaic_out_of_real_words_is_taken_out_and_said_so() -> None:
    invented = reversed_words(GEN_1_3, 1, 4)
    reply = f"An example of your own: “{invented}”. It means much the same."
    said, taken = quotes.guarded(reply, held())
    assert said == f"An example of your own: “{quotes.TAKEN_OUT}”. It means much the same."
    assert taken == [invented]


def test_two_real_phrases_joined_are_not_a_quote() -> None:
    joined = words(GEN_1_1, 1, 2) + " " + words(GEN_1_5, 10, 11)
    said, taken = quotes.guarded(f"So: “{joined}”.", held())
    assert taken == [joined] and joined not in said


def test_one_word_is_kept_only_where_the_text_has_it() -> None:
    kept = words(GEN_1_1, 1, 1)
    assert quotes.guarded(f'“{kept}” means "in the beginning".', held())[1] == []
    # A Hebrew gloss is held to the same check: nothing here tells it from Aramaic.
    said, taken = quotes.guarded("In Hebrew that is “מחשב”.", held())
    assert taken == ["מחשב"] and "מחשב" not in said


def test_the_hebrew_verse_beside_onkelos_may_be_quoted() -> None:
    reply = f"The Hebrew has “{words(HE_1_1, 1, 3)}”."
    assert quotes.guarded(reply, held())[0] == reply


def test_a_run_never_spans_two_texts() -> None:
    across = words(GEN_1_1, 6, 7) + " " + words(GEN_1_3, 1, 2)
    assert quotes.guarded(f"“{across}”", held(GEN_1_1, GEN_1_3))[1] == [across]


def test_a_sourced_run_glued_to_an_invented_one_goes_with_it() -> None:
    """A run is everything in Hebrew letters between two other characters, so real words
    run straight into invented ones go out together: the check never keeps half."""
    glued = words(GEN_1_3, 1, 2) + " " + reversed_words(GEN_1_5, 1, 3)
    assert quotes.guarded(glued, held())[1] == [glued]


def test_english_and_punctuation_pass_untouched() -> None:
    reply = "No Hebrew letters here: just English, 3 numbers and (brackets)."
    assert quotes.guarded(reply, quotes.Sources()) == (reply, [])


@pytest.mark.parametrize("size", [1, 2, 3, 7, 50])
def test_the_stream_says_what_the_whole_reply_says_wherever_it_breaks(size: int) -> None:
    invented = reversed_words(GEN_1_5, 2, 6)
    reply = f"Quote: “{words(GEN_1_1, 1, 4)}”, then “{invented}” and\n{words(GEN_1_3, 1, 3)}"
    whole, _ = quotes.guarded(reply, held())
    guard = quotes.Guard(held())
    streamed = "".join(guard.push(reply[at : at + size]) for at in range(0, len(reply), size))
    assert streamed + guard.close() == whole
    assert invented not in whole


# -- an explanation names pieces of words (2026-12-04) ----------------------------------

#: What the first live run (2026-12-04, 22 replies) took out of real replies, each the
#: model explaining the text: a letter twice, two prefixes, a root's letters, a stem.
LIVE_TAKEN = ("א", "לְ", "בְּ", "ד | ת | ד | ז", "וְאַרְע")


@pytest.mark.parametrize("piece", LIVE_TAKEN)
def test_what_the_live_run_took_out_of_an_explanation_is_kept(piece: str) -> None:
    reply = f"Look at “{piece}” in “{words(GEN_1_1, 7, 7)}”."
    assert quotes.guarded(reply, held(TEXTS["Genesis 1:2"]["arc"], GEN_1_1)) == (reply, [])


def test_letters_set_apart_by_spaces_are_a_list_and_kept() -> None:
    assert quotes.guarded("The root is “ז ר ע”.", held())[1] == []


def test_the_particles_are_the_annotator_s_own_prefix_letters() -> None:
    from targum.annotate.aramaic import PREFIXES
    from targum.annotate.closed import TARGUM

    assert set(PREFIXES) <= quotes.PARTICLES
    assert {"ול", "וב", "וד"} <= quotes.PARTICLES and "של" not in quotes.PARTICLES
    assert {"די", "ית"} <= set(TARGUM)
    for particle in ("קָא", "וּלְ", "דִּי"):
        assert quotes.guarded(f"“{particle}”", quotes.Sources())[1] == []


def test_an_ending_is_kept_where_a_word_in_the_texts_ends_in_it() -> None:
    assert quotes.guarded("“־הוֹן”", held("עובדיהון"))[1] == []
    assert quotes.guarded("“־הוֹן”", held("ממון"))[1] == ["־הוֹן"]


def test_a_stem_written_with_a_final_letter_is_the_front_of_its_word() -> None:
    assert quotes.guarded("The stem “מלך”.", held("מלכא"))[1] == []


def test_a_piece_begins_or_ends_a_word_or_follows_its_prefixes() -> None:
    near = held(GEN_1_1, TEXTS["Genesis 1:2"]["arc"], TEXTS["Genesis 1:9"]["arc"])
    for piece in ("שְׁמַי", "אַרְע", "וְאַרְע", "רְעָא", "כנשון"):
        assert quotes.guarded(f"“{piece}”", near)[1] == [], piece


def test_a_piece_from_inside_a_word_or_two_letters_long_is_taken_out() -> None:
    near = held(TEXTS["Genesis 1:7"]["arc"], TEXTS["Genesis 1:9"]["arc"])
    # כנש is inside יתכנשון; רע ends מלרע but is two letters and no particle.
    for invented in ("כְּנַשׁ", "רַע"):
        assert quotes.guarded(f"“{invented}”", near)[1] == [invented], invented


def test_pieces_of_words_together_are_a_run_and_must_stand_in_the_text() -> None:
    near = held(TEXTS["Genesis 1:2"]["arc"])
    for invented in ("וְאַרְע הֲוַ", "וְאַרְע ד"):
        assert quotes.guarded(f"“{invented}”", near)[1] == [invented]


def test_a_piece_is_cut_only_from_the_turn_s_own_texts_not_the_shelf() -> None:
    """A Torah's word-starts would pass most short words; the shelf is quoted whole."""
    shelf = quotes.Sources.of(["ויעשו מלאכת מחשבת"])
    turn = quotes.Sources.of([GEN_1_1])
    turn.extend(shelf, near=False)
    assert quotes.guarded("“מחשבת”", turn)[1] == []
    assert quotes.guarded("“מחשב”", turn)[1] == ["מחשב"]
    near = quotes.Sources.of([GEN_1_1])
    near.extend(shelf)
    assert quotes.guarded("“מחשב”", near)[1] == []


def test_a_text_seen_first_on_the_shelf_is_near_once_the_turn_has_it() -> None:
    made = quotes.Sources()
    made.extend(quotes.Sources.of(["ויעשו מלאכת מחשבת"]), near=False)
    made.add("ויעשו מלאכת מחשבת")
    assert made.allows(["מחשב"])


def test_every_recorded_case_goes_the_way_it_is_labelled() -> None:
    """The eval CI holds to its floors: every invented run out, every sourced run kept,
    every explanation kept."""
    got = cases_module.score(cases_module.load(texts=TEXTS), cases_module.sources(TEXTS))
    assert got.invented >= 10 and got.sourced >= 10 and got.explained >= 10
    assert got.invented_removed == 1.0 and got.sourced_kept == 1.0, got.wrong
    assert got.explanation_kept == 1.0, got.wrong


def test_the_live_run_s_pieces_are_all_in_the_cases() -> None:
    reply = " ".join(case.reply for case in cases_module.load(texts=TEXTS))
    for piece in LIVE_TAKEN:
        assert f"“{piece}”" in reply, piece


def test_a_case_labelled_explanation_that_is_taken_out_is_refused(tmp_path: Path) -> None:
    wrong = tmp_path / "cases.jsonl"
    wrong.write_text(json.dumps({"id": "x", "reply": "“{{ex:גְּזַר}}”"}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="the case is wrong"):
        cases_module.score(cases_module.load(wrong, TEXTS), cases_module.sources(TEXTS))


def test_a_case_labelled_invented_that_is_in_the_text_is_refused(tmp_path: Path) -> None:
    wrong = tmp_path / "cases.jsonl"
    wrong.write_text(
        json.dumps({"id": "x", "reply": "“{{lit:" + words(GEN_1_1, 1, 2) + "}}”"}) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="the case is wrong"):
        cases_module.score(cases_module.load(wrong, TEXTS), cases_module.sources(TEXTS))


# -- what a reply may quote ------------------------------------------------------------


def test_the_reader_s_lines_and_tool_results_are_sources_and_the_model_s_are_not() -> None:
    history = [
        {"role": "user", "content": f"The reader is reading.\nThe sentence: {GEN_1_1}"},
        {"role": "assistant", "content": [{"type": "text", "text": GEN_1_3}]},
        {
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": "t", "content": GEN_1_5}],
        },
    ]
    texts, _ = quotes.from_history(history)
    made = quotes.Sources.of(texts)
    assert made.has(quotes.words(GEN_1_1)) and made.has(quotes.words(GEN_1_5))
    assert not made.has(quotes.words(GEN_1_3))


def test_the_document_the_page_names_is_found_in_the_reader_s_line() -> None:
    named = "ab" * 32
    line = session_module.framed("What is this?", {"document": named, "title": "Onkelos"})
    assert quotes.from_history([{"role": "user", "content": line}])[1] == [named]


def _built(folder: Path, language: str, lines: list[str], rendering: dict[str, str]) -> None:
    folder.mkdir(parents=True)
    blocks = [{"id": f"b{n}", "text": line} for n, line in enumerate(lines)]
    (folder / "document.json").write_text(
        json.dumps({"language": language, "blocks": blocks}), encoding="utf-8"
    )
    if rendering:
        (folder / "translations").mkdir()
        (folder / "translations" / "arc.json").write_text(
            json.dumps({"target_language": "arc", "segments": rendering}), encoding="utf-8"
        )


def test_the_shelf_s_aramaic_and_the_portions_with_their_onkelos_are_quotable(
    tmp_path: Path,
) -> None:
    shared, corpus = tmp_path / "shared", tmp_path / "parasha"
    _built(shared / "a-arc", "arc", [GEN_1_3], {})
    _built(shared / "b-he", "he", ["שלום עולם"], {})
    _built(corpus / "read" / "bereshit" / "print", "he", [HE_1_1], {"v1": GEN_1_1})
    made = quotes.shelf(shared, corpus, "arc")
    assert made.has(quotes.words(GEN_1_3))
    assert made.has(quotes.words(GEN_1_1)) and made.has(quotes.words(HE_1_1))
    # A Hebrew text on the shared shelf is not the shelf's Aramaic.
    assert not made.has(quotes.words("שלום עולם"))


# -- in a turn -------------------------------------------------------------------------


def test_a_turn_streams_and_keeps_the_reply_with_the_invented_run_taken_out(
    tmp_path: Path,
) -> None:
    from test_chat_session import Script, context, reply, world

    library, store = world(tmp_path)
    invented = reversed_words(GEN_1_3, 1, 4)
    text = f"The text says “{words(GEN_1_3, 1, 4)}”. A line like it: “{invented}”."
    client = Script([reply([{"type": "text", "text": text}])])
    feed = session_module.Feed()
    kept: list[tuple[str, list[dict[str, Any]], str]] = []
    session_module.run_turn(
        client,
        context(library, store),
        [{"role": "user", "content": "Explain it."}],
        feed,
        lambda role, content, said: kept.append((role, content, said)),
        quotes=held(),
    )
    shown = f"The text says “{words(GEN_1_3, 1, 4)}”. A line like it: “{quotes.TAKEN_OUT}”."
    assert feed.text().strip() == shown
    assert kept[-1][2] == shown and kept[-1][1][0]["text"] == shown


def test_a_tool_s_lines_may_be_quoted_in_the_same_turn(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from test_chat_session import Script, context, reply, world

    from targum.chat import tools

    monkeypatch.setattr(
        tools, "run", lambda name, args, ctx: (json.dumps({"lines": [GEN_1_5]}), False)
    )
    library, store = world(tmp_path)
    quoted = words(GEN_1_5, 10, 13)
    client = Script(
        [
            reply(
                [{"type": "tool_use", "id": "t1", "name": "open_library_text", "input": {}}],
                stop="tool_use",
            ),
            reply([{"type": "text", "text": f"It ends “{quoted}”."}]),
        ]
    )
    feed = session_module.Feed()
    session_module.run_turn(
        client,
        context(library, store),
        [{"role": "user", "content": "How does it end?"}],
        feed,
        lambda *_: None,
        quotes=quotes.Sources(),
    )
    assert quoted in feed.text()


def test_without_quotes_a_turn_is_not_checked(tmp_path: Path) -> None:
    from test_chat_session import Script, context, reply, world

    library, store = world(tmp_path)
    text = f"Hebrew is talked here: “{reversed_words(GEN_1_3, 1, 4)}”."
    feed = session_module.Feed()
    session_module.run_turn(
        Script([reply([{"type": "text", "text": text}])]),
        context(library, store),
        [{"role": "user", "content": "Hi"}],
        feed,
        lambda *_: None,
    )
    assert feed.text().strip() == text


# -- the rule the model is told ---------------------------------------------------------


def test_the_aramaic_rule_says_explain_and_quote_and_never_write() -> None:
    said = prompts.quotes_only("Aramaic", "Russian")
    assert "Explain in Russian" in said
    assert "never write Aramaic of your own" in said
    assert "quoted exactly" in said and "not in Hebrew" in said
    assert "!" not in said


def test_aramaic_is_quoted_and_never_talked() -> None:
    from targum.chat.hebrew import TALKED

    assert "arc" in stages.QUOTES_ONLY and "arc" not in TALKED
    assert session_module.mode_for("arc", talks=True) == "find"


def test_an_aramaic_conversation_is_told_the_rule_and_held_to_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Through `Chats.answer`, as a reader's line from an Onkelos verse arrives: the
    Aramaic rule rides with the ledger, the verse in front of the reader may be quoted,
    and a line made of its words in another order is taken out before it is shown."""
    from test_chat_session import Script, reply

    from targum.accounts import Store
    from targum.parasha import calendar
    from targum.serve import Library

    monkeypatch.setattr(calendar, "root", lambda: tmp_path / "no-corpus")
    out = tmp_path / "out"
    out.mkdir()
    store = Store(tmp_path / "words.db")
    library = Library(out, store=store)
    invented = reversed_words(GEN_1_3, 1, 4)
    script = Script([reply([{"type": "text", "text": f"It says “{GEN_1_3}”, not “{invented}”."}])])
    chats = session_module.Chats(library, store, client_factory=lambda: script)
    asked = chats.say(
        None,
        library.home(None),
        "",
        "What does this mean?",
        admin=True,
        language="arc",
        about={"sentence": GEN_1_3},
    )
    chats.answer(chats.queue.get())
    system = " ".join(block["text"] for block in script.requests[0]["system"])
    assert prompts.quotes_only("Aramaic", "English") in system
    feed = chats.feed_for(asked.chat_id, asked.n)
    assert feed is not None
    assert feed.text().strip() == f"It says “{GEN_1_3}”, not “{quotes.TAKEN_OUT}”."


def test_a_hebrew_conversation_is_not_held_to_the_aramaic_rule(tmp_path: Path) -> None:
    from test_chat_session import Script, reply

    from targum.accounts import Store
    from targum.serve import Library

    out = tmp_path / "out"
    out.mkdir()
    store = Store(tmp_path / "words.db")
    library = Library(out, store=store)
    script = Script([reply([{"type": "text", "text": "שָׁלוֹם"}])])
    chats = session_module.Chats(library, store, client_factory=lambda: script)
    asked = chats.say(None, library.home(None), "", "hi", admin=True, language="he")
    chats.answer(chats.queue.get())
    system = " ".join(block["text"] for block in script.requests[0]["system"])
    assert "never write Aramaic of your own" not in system
    feed = chats.feed_for(asked.chat_id, asked.n)
    assert feed is not None and "שָׁלוֹם" in feed.text()
