"""The reader's script, run rather than read — the parts of it that need no browser.

Two of them shipped bugs, both found by a person looking at a screen, which is the
expensive way. Both are also decidable without one: where a card lands beside a word is
arithmetic, and whether a hover survives the keypress that marked the word under it is a
two-state machine.

The third is the word queue the arrow keys walk. It never shipped a bug because it is
new, and it is here for the same reason the other two are: it is settled entirely in the
chapter data and the vocabulary, without asking the page anything.

**What this does not cover.** Everything else in `reader.js` — marking words, rebuilding
a sentence's spans, the word list, and reaching a queued word once the queue has chosen
it — goes through `innerHTML` and a `TreeWalker`, and a stub document cannot honestly
pretend to be either. That half still wants a real browser, and the engineering notes
still say so. This is the part that can be had for free.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

HARNESS = Path(__file__).resolve().parent / "js" / "reader.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

#: The window a reader is most likely to be in, and a card with something in it — a verb
#: with its root, a note field, the levels row.
WINDOW = {"width": 1200, "height": 800}
CARD = {"width": 320, "height": 200}


def word(top: int, height: int = 24, left: int = 500, width: int = 60) -> dict[str, int]:
    return {"top": top, "bottom": top + height, "left": left, "width": width}


def run(
    words: list[dict[str, int]],
    card: dict[str, int] | None = None,
    **chapter: Any,
) -> dict[str, Any]:
    payload = {"window": WINDOW, "card": card or CARD, "words": words, **chapter}
    where = Path(subprocess.run(["mktemp"], capture_output=True, text=True).stdout.strip())
    where.write_text(json.dumps(payload), encoding="utf-8")
    try:
        done = subprocess.run(
            ["node", str(HARNESS), str(where)], capture_output=True, text=True, timeout=60
        )
    finally:
        where.unlink(missing_ok=True)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def placed(words: list[dict[str, int]], card: dict[str, int] | None = None) -> list[dict[str, Any]]:
    return [row["card"] for row in run(words, card)["placed"]]


def test_a_card_sits_below_a_word_with_room_under_it() -> None:
    (card,) = placed([word(60)])
    assert card["top"] > 84, "below the word, not on it"


def test_a_card_goes_above_a_word_near_the_bottom() -> None:
    (card,) = placed([word(700)])
    assert card["bottom"] <= 700, "clear of the word"


@pytest.mark.parametrize("top", [40, 200, 380, 500, 700])
def test_a_card_never_covers_the_word_it_is_about(top: int) -> None:
    """The bug, at every height a word can sit at.

    A card taller than the space above used to be pushed back down over the word by a
    floor of 8px — which is precisely the word you are looking at while you decide what
    to do with it.
    """
    tall = {"width": 320, "height": 600}
    (card,) = placed([word(top)], tall)
    here = word(top)
    overlaps = card["top"] < here["bottom"] and card["bottom"] > here["top"]
    assert not overlaps, f"card {card['top']}–{card['bottom']} over word {top}–{here['bottom']}"


def test_a_card_too_tall_for_either_side_is_capped_rather_than_moved() -> None:
    """Neither side can hold it, so it takes the roomier one and scrolls inside it.
    Covering the word is never the answer."""
    (card,) = placed([word(380)], {"width": 320, "height": 600})
    assert card["capped"], "it has to give somewhere, and height is where"
    assert card["height"] < 600
    assert 0 <= card["top"] and card["bottom"] <= WINDOW["height"], "and stays on screen"


@pytest.mark.parametrize("left", [0, 40, 600, 1140, 1190])
def test_a_card_stays_inside_the_window(left: int) -> None:
    """A word at the edge of an RTL page is at the right, and a card centred on it would
    hang off the side."""
    (card,) = placed([word(200, left=left)])
    assert card["left"] >= 12
    assert card["left"] + CARD["width"] <= WINDOW["width"] - 12 + 1


def test_hover_lets_go_of_a_word_marked_from_the_keyboard() -> None:
    """`:hover` does not end until the pointer moves, so a word marked known while the
    pointer sat on it stayed lit — known, and still highlighted as though it were being
    looked up."""
    hover = run([word(100)])["hover"]

    assert hover["started"] is True, "hovering is the ordinary state"
    assert hover["afterKey"] == {"hovering": False, "marked": True}, "the key turns it off"
    assert hover["afterMove"] == {"hovering": True, "marked": False}, "the pointer gives it back"


# --- the word queue the arrows walk ----------------------------------------------

#: A chapter is `{segment id: [[start, end, band, split, lemma index], ...]}`, which is
#: what `builder.py` embeds. Offsets are into the bare text of that one sentence.
KNOWN = 9
IGNORED = 0


def chapter(*sentences: list[str]) -> tuple[dict[str, list[list[int]]], list[str]]:
    """Sentences of words, written out as the reader receives them.

    The words are spelt rather than numbered, and their offsets follow from their
    lengths — so a test reads as a sentence and the arithmetic is nobody's job.
    """
    lemmas: list[str] = []
    words: dict[str, list[list[int]]] = {}
    for index, sentence in enumerate(sentences):
        rows: list[list[int]] = []
        at = 0
        for surface in sentence:
            if surface not in lemmas:
                lemmas.append(surface)
            rows.append([at, at + len(surface), 3, 0, lemmas.index(surface)])
            at += len(surface) + 1
        words[f"s{index}"] = rows
    return words, lemmas


def walk(
    *sentences: list[str],
    vocab: dict[str, int] | None = None,
    steps: Any = (),
    levels: Any = (),
) -> dict[str, Any]:
    words, lemmas = chapter(*sentences)
    kept = {lemma: {"status": status} for lemma, status in (vocab or {}).items()}
    return run([], chapter=words, lemmas=lemmas, vocab=kept, steps=list(steps), levels=list(levels))


def queued(*sentences: list[str], vocab: dict[str, int] | None = None) -> list[str]:
    return [item["lemma"] for item in walk(*sentences, vocab=vocab)["queue"]]


def test_the_queue_is_the_chapter_in_reading_order() -> None:
    assert queued(["a", "b"], ["c", "d"]) == ["a", "b", "c", "d"]


def test_a_word_is_asked_about_once_however_often_it_is_written() -> None:
    """A common word you leave at a level would otherwise stop you on every line of the
    chapter, and the count in the header would be counting appearances rather than
    words — a figure you could not act on."""
    assert queued(["the", "cat"], ["the", "dog", "the"]) == ["the", "cat", "dog"]


def test_a_word_is_asked_about_where_it_first_appears() -> None:
    """Still reading order, with the repeats taken out rather than the words reordered:
    walking the queue is walking the chapter."""
    queue = walk(["one", "two"], ["two", "three"])["queue"]
    (first,) = [item for item in queue if item["lemma"] == "two"]
    assert first["segment"] == "s0"
    assert first["start"] == 4


def test_what_you_have_finished_with_is_not_in_the_queue() -> None:
    assert queued(["a", "b", "c"], vocab={"a": KNOWN, "c": IGNORED}) == ["b"]


def test_what_you_are_still_learning_is() -> None:
    """The queue is everything you have not finished with, not only what is new. A word
    you met once and put at 1 is exactly the word worth being asked about again."""
    assert queued(["a", "b", "c"], vocab={"a": 1, "b": 3}) == ["a", "b", "c"]


def test_a_word_known_by_its_second_appearance_never_enters_by_its_first() -> None:
    """The first appearance is what claims the word, and it has to claim it whether or
    not the word is queued — or a word you know would go on being offered from every
    line before the one it was learnt in."""
    assert queued(["new", "old"], ["old", "new"], vocab={"old": KNOWN}) == ["new"]


def test_a_chapter_you_have_finished_has_no_queue() -> None:
    assert queued(["a", "b"], vocab={"a": KNOWN, "b": IGNORED}) == []


def test_a_chapter_with_no_words_has_no_queue() -> None:
    """A text with no annotation carries none, and the arrows go on meaning sentences
    there rather than doing nothing."""
    assert walk()["queue"] == []


def where(segment: str, start: int) -> dict[str, Any]:
    return {"segment": segment, "start": start}


def test_stepping_forward_and_back_from_a_word() -> None:
    ahead, behind = walk(
        ["one", "two", "three"],
        steps=[
            {"from": where("s0", 4), "forward": True},
            {"from": where("s0", 4), "forward": False},
        ],
    )["steps"]
    assert ahead["lemma"] == "three"
    assert behind["lemma"] == "one"


def test_going_back_reaches_a_word_you_have_already_marked() -> None:
    """The back key walks the chapter, not the queue. Marking a word takes it out of the
    queue, so a back key built on the queue stepped over everything the reader had just
    dealt with and landed somewhere earlier — walking back past their own work rather
    than retracing it. Forward still means "the next word I have not finished with"; the
    two arrows are not each other's mirror and the card says so."""
    ahead, behind = walk(
        ["one", "two", "three"],
        vocab={"two": KNOWN},
        steps=[
            {"from": where("s0", 8), "forward": True},
            {"from": where("s0", 8), "forward": False},
        ],
    )["steps"]
    # Forward skips the word that is finished with, which is the whole point of the queue.
    assert ahead is None or ahead["lemma"] != "two"
    # Back does not: "two" is exactly the word being stepped back to look at.
    assert behind["lemma"] == "two"


def test_going_back_is_the_word_before_this_one_whatever_you_said_about_it() -> None:
    """Every word on the page, in reading order, whether known, ignored or untouched."""
    behind = walk(
        ["one", "two", "three"],
        vocab={"one": KNOWN, "two": IGNORED},
        steps=[{"from": where("s0", 8), "forward": False}],
    )["steps"][0]
    assert behind["lemma"] == "two"


def test_stepping_across_a_sentence() -> None:
    (found,) = walk(
        ["one", "two"],
        ["three"],
        steps=[{"from": where("s0", 4), "forward": True}],
    )["steps"]
    assert found == {"segment": "s1", "lemma": "three", "start": 0}


def test_there_is_nothing_past_either_end() -> None:
    """Answered with nothing rather than with the other end. Wrapping round would put a
    reader back at the top of a chapter they had just finished, which reads as the page
    having lost their place."""
    last, first = walk(
        ["one", "two"],
        steps=[
            {"from": where("s0", 4), "forward": True},
            {"from": where("s0", 0), "forward": False},
        ],
    )["steps"]
    assert last is None
    assert first is None


def test_nothing_is_where_you_start_from() -> None:
    """No word open yet, so the arrows take the first or the last of the chapter."""
    first, last = walk(
        ["one", "two"],
        ["three"],
        steps=[{"from": None, "forward": True}, {"from": None, "forward": False}],
    )["steps"]
    assert first["lemma"] == "one"
    assert last["lemma"] == "three"


def test_saying_you_know_a_word_hands_you_the_next_one() -> None:
    """The whole of the loop: one key a word, and the queue is shorter for it."""
    (found,) = walk(
        ["one", "two", "three"],
        vocab={"two": KNOWN},
        steps=[{"from": where("s0", 4), "forward": True}],
    )["steps"]
    assert found["lemma"] == "three"


def test_saying_you_are_still_learning_a_word_also_hands_you_the_next_one() -> None:
    """A level leaves the word in the queue, so asking for the first word *past* where
    you were is what carries you over it. Asking for the first word still queued would
    hand you back the one you had just answered, for ever."""
    (found,) = walk(
        ["one", "two", "three"],
        vocab={"two": 2},
        steps=[{"from": where("s0", 4), "forward": True}],
    )["steps"]
    assert found["lemma"] == "three"


# --- the way back from the wrong key ------------------------------------------


def test_taking_back_a_level_puts_the_word_back_in_the_queue() -> None:
    """`k` is one key away from `1`, `2` and `3`, and it is the one that takes the word
    out of the queue the arrows walk — so a mis-keyed `k` had no way back to it from the
    keyboard at all. `u` puts the word back where it was, not at the end."""
    said = walk(
        ["one", "two", "three"],
        levels=[{"word": "two", "status": KNOWN}, {"undo": True}],
    )["said"]
    marked, taken_back = (state["queue"] for state in said)
    assert [item["lemma"] for item in marked] == ["one", "three"]
    assert [item["lemma"] for item in taken_back] == ["one", "two", "three"]


def test_taking_back_a_level_restores_the_one_it_replaced() -> None:
    """Undo is not "unmarked". A word you had at 2 and then said you knew goes back to
    2, because that is what the key replaced."""
    said = walk(
        ["one", "two"],
        vocab={"two": 2},
        levels=[{"word": "two", "status": KNOWN}, {"undo": True}],
    )["said"]
    assert [item["lemma"] for item in said[0]["queue"]] == ["one"]
    # Back in the queue at a level, rather than out of the vocabulary altogether.
    assert [item["lemma"] for item in said[1]["queue"]] == ["one", "two"]
    assert said[1]["spoken"] == "two, still learning. 2 left."


def test_undo_goes_back_as_many_words_as_you_answered() -> None:
    """A reader sweeping a chapter notices the wrong key a word or two later, not at
    once. One step of undo would be a fix that only works when you are already looking."""
    said = walk(
        ["one", "two", "three"],
        levels=[
            {"word": "one", "status": KNOWN},
            {"word": "two", "status": KNOWN},
            {"word": "three", "status": KNOWN},
            {"undo": True},
            {"undo": True},
            {"undo": True},
        ],
    )["said"]
    assert [item["lemma"] for item in said[2]["queue"]] == []
    assert [item["lemma"] for item in said[-1]["queue"]] == ["one", "two", "three"]


def test_a_level_says_what_it_did_and_how_much_is_left() -> None:
    """Marking a word from the keyboard moved a ring and a number in the opposite corner
    of the bar, and announced neither. Working the queue by keyboard alone is exactly the
    case where nothing else confirms the key landed."""
    said = walk(
        ["one", "two", "three"],
        levels=[{"word": "one", "status": KNOWN}, {"word": "two", "status": 1}],
    )["said"]
    assert said[0]["spoken"] == "one, known. 2 left."
    assert said[1]["spoken"] == "two, new to you. 2 left."


def test_saying_a_level_a_word_already_has_changes_nothing() -> None:
    """QA 2026-10-11, decision D8: the level a word has, said again, is no change. It
    used to take the mark off, so a confirmation silently un-marked the word."""
    said = walk(
        ["one", "two"],
        vocab={"one": KNOWN},
        levels=[{"word": "one", "status": KNOWN}],
    )["said"]
    assert said[0]["spoken"] == "", "nothing changed, so nothing is announced"
    assert [item["lemma"] for item in said[0]["queue"]] == ["two"], "still known"


# -- the list beside the text ---------------------------------------------------


def listed(
    *sentences: list[str], vocab: dict[str, int] | None = None, **rest: Any
) -> list[dict[str, Any]]:
    words, lemmas = chapter(*sentences)
    kept = {lemma: {"status": status} for lemma, status in (vocab or {}).items()}
    return run([], chapter=words, lemmas=lemmas, vocab=kept, **rest)["list"]


def test_the_last_word_you_saved_is_at_the_top() -> None:
    """ "The last word you saved should go to the top of the list on the left." It went to
    the bottom, which in a list longer than the panel was off the screen."""
    rows = listed(
        ["a", "b", "c"],
        levels=[{"word": "a", "status": 1}, {"word": "b", "status": 2}, {"word": "c", "status": 1}],
    )
    assert [row["lemma"] for row in rows] == ["c", "b", "a"]


def test_a_word_saved_as_known_stays_in_sight() -> None:
    """The list is what you are still working on, so a known word is not on it — except
    the one you finished with just now. A word that vanished the moment you said you knew
    it read as a save that had failed."""
    rows = listed(
        ["a", "b", "c"],
        vocab={"c": 9},
        levels=[{"word": "a", "status": 1}, {"word": "b", "status": 1}, {"word": "a", "status": 9}],
    )
    assert [(row["lemma"], row["status"], row["done"]) for row in rows] == [
        ("b", 1, False),
        ("a", 9, True),
    ], "the finished word keeps its place; the one known before you came is not listed"


def test_a_word_you_ignore_stays_in_sight_too() -> None:
    rows = listed(["a", "b"], levels=[{"word": "a", "status": 0}])
    assert [(row["lemma"], row["status"], row["done"]) for row in rows] == [("a", 0, True)]


# -- the first time ---------------------------------------------------------------


def test_the_first_time_says_what_to_do() -> None:
    """A reader who has never marked a word is told the one thing the page is for, and
    the first word they mark turns that into the keys. Then it is gone for good."""
    words, lemmas = chapter(["a", "b"])
    before = run([], chapter=words, lemmas=lemmas, vocab={})["first"]
    assert before == {"hidden": False, "text": "Tap a word to say how well you know it."}

    after = run([], chapter=words, lemmas=lemmas, vocab={}, levels=[{"word": "a", "status": 1}])
    assert after["first"]["hidden"] is False
    assert after["first"]["text"].startswith("k known · 1 2 3")


def test_a_reader_with_words_already_is_not_told_how_to_mark_one() -> None:
    words, lemmas = chapter(["a", "b"])
    drawn = run([], chapter=words, lemmas=lemmas, vocab={"c": {"status": 2}})["first"]
    assert drawn["hidden"] is True


# -- the offer at the foot of a part ---------------------------------------------


def test_the_marking_press_says_both_halves_and_does_both() -> None:
    """design.md §12, "Done marks nothing; knowing them all is a choice" (2026-10-13). The
    press says Done and marks nothing; the words you never marked are offered under it, in
    a quiet press that says both halves before it is pressed — offered, never done for
    you. The ones you are working on are left alone."""
    words, lemmas = chapter(["a", "b", "c"])
    before = run([], chapter=words, lemmas=lemmas, vocab={}, levels=[{"word": "a", "status": 2}])
    assert before["foot"] == {
        "press": "Done",
        "pressHidden": False,
        "mark": "Done, and mark 2 words known",
        "stay": "",
        "finished": False,
    }
    after = run(
        [],
        chapter=words,
        lemmas=lemmas,
        vocab={},
        levels=[{"word": "a", "status": 2}],
        presses=[True],
    )
    assert [item["lemma"] for item in after["queue"]] == ["a"], "still learning a; b and c known"
    assert after["finished"]["at"] > 0, "and the section is finished by the same press"
    assert after["foot"]["finished"] is True and after["foot"]["pressHidden"] is True


def test_done_finishes_without_marking() -> None:
    words, lemmas = chapter(["a", "b"])
    done = run([], chapter=words, lemmas=lemmas, vocab={}, presses=[False])
    assert done["finished"]["at"] > 0
    assert [item["lemma"] for item in done["queue"]] == ["a", "b"], "nothing was marked"


def test_one_undo_takes_back_the_finish_and_the_words() -> None:
    words, lemmas = chapter(["a", "b", "c", "d"])
    done = run([], chapter=words, lemmas=lemmas, vocab={}, presses=[True, "undo"])
    assert [item["lemma"] for item in done["queue"]] == ["a", "b", "c", "d"]
    assert done["finished"]["at"] == 0
    assert done["foot"]["mark"] == "Done, and mark 4 words known"


def test_a_finish_confirms_the_say_so_words_met_and_not_looked_up() -> None:
    """design.md §12, "Hebrew's level counts common words, and a word ticked off counts half
    until it is met again" (2026-12-14). A word known on the reader's say-so when the page
    opened, met in the section and not looked up, is confirmed at the finish. One looked
    up is not; one learned needs nothing; one marked known by this very press never
    confirms itself."""
    words, lemmas = chapter(["a", "b", "c", "d"])
    vocab = {
        "a": {"surface": "a", "status": 9, "band": "easy", "learned": 0, "at": 1},
        "b": {"surface": "b", "status": 9, "band": "easy", "learned": 1, "at": 2},
        "c": {"surface": "c", "status": 9, "band": "easy", "learned": 0, "at": 3},
    }
    done = run([], chapter=words, lemmas=lemmas, vocab=vocab, looked=[2], presses=[True])
    kept = done["stores"]["he"]
    assert kept["a"].get("confirmed") == 1, "met again and not looked up"
    assert not kept["b"].get("confirmed"), "learned through the steps already counts whole"
    assert not kept["c"].get("confirmed"), "looked up this time"
    assert kept["d"]["status"] == 9 and not kept["d"].get("confirmed"), "marked by this press"


def test_the_batch_still_has_its_own_undo() -> None:
    words, lemmas = chapter(["a", "b", "c", "d"])
    done = run([], chapter=words, lemmas=lemmas, vocab={}, markRest=True, undoAfter=True)
    assert [item["lemma"] for item in done["queue"]] == ["a", "b", "c", "d"]


def test_the_press_takes_the_names_with_it_but_never_counts_them() -> None:
    """The whole point is a clean page, so a name is marked with the rest — and it still
    counts for nothing, so the press does not call it a word."""
    rows = {"s0": [[0, 1, 3, 0, 0, 0, 0], [2, 3, 0, 0, 1, 0, 1], [4, 5, 3, 0, 2, 0, 0]]}
    before = run([], chapter=rows, lemmas=["a", "Name", "c"], vocab={})
    assert before["foot"]["mark"] == "Done, and mark 2 words known"
    done = run([], chapter=rows, lemmas=["a", "Name", "c"], vocab={}, presses=[True])
    assert done["queue"] == [], "nothing left lit"
    assert done["list"] == [], "and nothing on the list"


def test_the_press_never_marks_a_word_of_onkelos() -> None:
    """Marking the rest known at the foot is the Torah's words only. Onkelos's words, read
    beside the verse with a table of their own, are marked one at a time or not at all
    (David, 2026-10-12, targum-internal#446)."""
    words, lemmas = chapter(["a", "b"])
    onkelos = {
        "t1": {
            "text": {"s0": "אמר"},
            "language": "arc",
            "direction": "rtl",
            "beside": True,
            "tokens": {
                "language": "arc",
                "words": {"s0": [[0, 3, 1, 0, 0, 0, 0]]},
                "lemmas": ["אמר"],
            },
        }
    }
    done = run([], chapter=words, lemmas=lemmas, vocab={}, translations=onkelos, presses=[True])
    assert done["queue"] == [], "the Torah's words are all known"
    assert set(done["stores"]["he"]) == {"a", "b"}
    assert done["stores"]["arc"] == {}, "and nothing of Onkelos's was marked with them"


def test_chapters_finished_in_the_book_show_the_aliyah_finished_and_write_nothing() -> None:
    """A portion's page reads its book's own finishes (targum-internal#446): an aliyah all
    of whose chapters were finished in the book stands finished, as of the last of them.
    Never written, because the ledger counted each of them once already."""
    words, lemmas = chapter(["a"])
    book = {"genesis-book": {"sections": {"12": 100, "13": 200}}}
    both = run(
        [],
        chapter=words,
        lemmas=lemmas,
        docs=book,
        carriesFrom="genesis-book",
        verseIds=["12:14", "12:20", "13:1"],
    )
    assert both["finished"]["at"] == 200
    assert both["finished"]["sections"] == {}, "nothing written under the portion"
    half = run(
        [],
        chapter=words,
        lemmas=lemmas,
        docs=book,
        carriesFrom="genesis-book",
        verseIds=["13:18", "14:1"],
    )
    assert half["finished"]["at"] == 0, "a chapter not finished in the book is not finished here"


def test_nothing_left_to_mark_is_plain_done() -> None:
    words, lemmas = chapter(["a"])
    done = run([], chapter=words, lemmas=lemmas, vocab={"a": {"status": 9}})
    assert done["foot"]["press"] == "Done" and done["foot"]["mark"] == ""


def test_one_word_left_is_asked_as_the_word() -> None:
    words, lemmas = chapter(["a", "b"])
    done = run([], chapter=words, lemmas=lemmas, vocab={"a": {"status": 9}})
    assert done["foot"]["press"] == "Done" and done["foot"]["mark"] == "Done, I know it"
    nexts = run([], chapter=words, lemmas=lemmas, vocab={"a": {"status": 9}}, footWay="next")
    assert nexts["foot"]["press"] == "Next" and nexts["foot"]["mark"] == "Next, I know it"


def test_in_a_playlist_the_press_is_next_and_on_the_last_item_finish() -> None:
    words, lemmas = chapter(["a", "b"])
    middle = run([], chapter=words, lemmas=lemmas, vocab={}, footWay="next")["foot"]
    assert middle["press"] == "Next"
    assert middle["mark"] == "Next, and mark 2 words known"
    last = run([], chapter=words, lemmas=lemmas, vocab={}, footWay="finish")["foot"]
    assert last["press"] == "Finish"
    assert last["mark"] == "Finish, and mark 2 words known"
    # Finished, the press is still the way on in a playlist, and marks nothing.
    finished = run([], chapter=words, lemmas=lemmas, vocab={}, footWay="next", presses=[False])
    assert finished["foot"]["press"] == "Next" and finished["foot"]["pressHidden"] is False


def test_in_a_playlist_a_third_press_marks_the_rest_and_stays() -> None:
    """targum-internal#657; design.md §12, "Marking the rest can stay on the lesson"
    (2026-11-07). Under Next and "Next, and mark", in a playlist: "Mark 2 words known".
    It marks the words left and finishes the item by the same path, the reader stays, the
    ink block says how many with its Undo, and Next is still the way on."""
    words, lemmas = chapter(["a", "b"])
    offered = run([], chapter=words, lemmas=lemmas, vocab={}, footWay="next")["foot"]
    assert offered["press"] == "Next"
    assert offered["mark"] == "Next, and mark 2 words known"
    assert offered["stay"] == "Mark 2 words known"

    stayed = run([], chapter=words, lemmas=lemmas, vocab={}, footWay="next", presses=["stay"])
    assert stayed["finished"]["sections"], "the item is finished"
    assert {lemma: record["status"] for lemma, record in stayed["stores"]["he"].items()} == {
        "a": 9,
        "b": 9,
    }, "and its words are known"
    assert stayed["foot"]["press"] == "Next" and stayed["foot"]["pressHidden"] is False
    assert stayed["foot"]["mark"] == "" and stayed["foot"]["stay"] == "", "nothing left to mark"
    assert stayed["foot"]["finished"] is True
    assert "2 words marked known" in stayed["finished"]["said"]

    undone = run(
        [], chapter=words, lemmas=lemmas, vocab={}, footWay="next", presses=["stay", "undo"]
    )
    assert undone["finished"]["sections"] == {}, "Undo takes back the finish"
    assert undone["stores"]["he"] == {}, "and the words with it"
    assert undone["foot"]["stay"] == "Mark 2 words known", "and the press is offered again"
    assert "marked known" not in undone["finished"]["said"]


def test_the_three_presses_in_a_playlist_each_finish() -> None:
    words, lemmas = chapter(["a", "b"])
    for press, known in ((False, 0), (True, 2), ("stay", 2)):
        done = run([], chapter=words, lemmas=lemmas, vocab={}, footWay="next", presses=[press])
        assert done["finished"]["sections"], press
        assert len(done["stores"]["he"]) == known, press
    # Only the staying press says what it marked on the ink block: the other two leave.
    marked = run([], chapter=words, lemmas=lemmas, vocab={}, footWay="next", presses=[True])
    assert "marked known" not in marked["finished"]["said"]


def test_one_word_left_the_staying_press_says_word() -> None:
    words, lemmas = chapter(["a", "b"])
    one = run([], chapter=words, lemmas=lemmas, vocab={"a": {"status": 9}}, footWay="next")
    assert one["foot"]["stay"] == "Mark 1 word known"
    stayed = run(
        [],
        chapter=words,
        lemmas=lemmas,
        vocab={"a": {"status": 9}},
        footWay="next",
        presses=["stay"],
    )
    assert "1 word marked known" in stayed["finished"]["said"]


def test_no_staying_press_alone_on_the_last_item_or_with_none_left() -> None:
    words, lemmas = chapter(["a", "b"])
    alone = run([], chapter=words, lemmas=lemmas, vocab={})["foot"]
    assert alone["press"] == "Done" and alone["stay"] == "", "a text on its own keeps its pair"
    last = run([], chapter=words, lemmas=lemmas, vocab={}, footWay="finish")["foot"]
    assert last["stay"] == "", "the last item's press already stays, for the end card"
    known = {"a": {"status": 9}, "b": {"status": 9}}
    none = run([], chapter=words, lemmas=lemmas, vocab=known, footWay="next")["foot"]
    assert none["mark"] == "" and none["stay"] == ""
    # And on a page that is not in a playlist the press does nothing at all.
    pressed = run([], chapter=words, lemmas=lemmas, vocab={}, presses=["stay"])
    assert pressed["finished"]["sections"] == {} and pressed["stores"]["he"] == {}


# -- pages, not a scroll ----------------------------------------------------------


def pages(
    tops: list[int],
    heights: list[int],
    room: int,
    opens: list[bool] | None = None,
    glue: list[bool] | None = None,
) -> list[list[int]]:
    words, lemmas = chapter(["a"])
    return run(
        [],
        chapter=words,
        lemmas=lemmas,
        pages={"tops": tops, "heights": heights, "room": room, "opens": opens, "glue": glue},
    )["pages"]


def test_a_page_is_the_pairs_that_fit_the_room() -> None:
    """A page is a contiguous run of pairs, decided from where each starts and how tall
    it is — margins included, since the next pair's top carries them. Nothing is fixed
    at build time: how many fit depends on the window, the type and the vowels."""
    assert pages([0, 100, 200, 300, 400], [90, 90, 90, 90, 90], 250) == [[0, 1], [2, 3], [4, 4]]


def test_a_pair_too_tall_for_the_room_is_a_page_of_its_own() -> None:
    """Rather than a page nobody can turn to. That page scrolls, which is honest."""
    assert pages([0, 500, 560], [480, 50, 50], 250) == [[0, 0], [1, 2]]


def test_a_section_starts_a_page() -> None:
    """The weekly is one long targum with five sections in it, and its section links
    turned to the page a section was *in* — which can begin halfway through the one
    before it, so "take me to sport" landed the reader near sport rather than on it.

    A section opening a page is what a paper does anyway. Nothing else in the library is
    affected: a book's chapters are separate files, so only the weekly has a top-level
    heading part-way down one.
    """
    tall = [0, 100, 200, 300, 400]
    short = [90, 90, 90, 90, 90]
    assert pages(tall, short, 1000) == [[0, 4]], "everything fits, so one page"
    assert pages(tall, short, 1000, [False, False, True, False, False]) == [[0, 1], [2, 4]]


def test_the_first_pair_never_opens_a_page_on_its_own() -> None:
    """It is already the top of the first page; forcing a break there would make an
    empty page in front of it."""
    assert pages([0, 100], [90, 90], 1000, [True, False]) == [[0, 1]]


def test_no_pairs_is_no_pages() -> None:
    assert pages([], [], 250) == []


def test_a_heading_never_ends_a_page() -> None:
    """A chapter's plate is a promise about what follows; a page that ends on one sends
    the reader forward to find out what it promised. The cut walks back so the plate
    opens the page its text is on. Found on a landscape phone, where the shrunken room
    made 'Reactions' a page of its own — '1 of 15', and the first said only the title."""
    tops = [0, 40, 230, 270]
    heights = [30, 180, 30, 190]
    glue = [False, False, True, False]
    # Without glue the first page ends on the heading at index 2; with it, the cut
    # walks back and the heading opens the page its paragraph is on.
    assert pages(tops, heights, 260) == [[0, 2], [3, 3]]
    assert pages(tops, heights, 260, None, glue) == [[0, 1], [2, 3]]


def test_a_page_of_nothing_but_plates_overflows_instead() -> None:
    """When the plate and its first paragraph together are taller than the room, the
    page keeps them both and scrolls — the same honesty as a single pair too tall for
    the room. A title alone is never a page."""
    tops = [0, 40, 640]
    heights = [30, 590, 90]
    glue = [True, False, False]
    assert pages(tops, heights, 250, None, glue) == [[0, 1], [2, 2]]


def test_which_page_a_pair_is_on() -> None:
    words, lemmas = chapter(["a"])
    laid = [[0, 1], [2, 3], [4, 4]]
    for index, page in ((0, 0), (1, 0), (2, 1), (4, 2)):
        found = run([], chapter=words, lemmas=lemmas, pageFor={"index": index, "pages": laid})
        assert found["pageFor"] == page, index


# -- finished with the text --------------------------------------------------------


def test_done_is_said_once_however_often_it_is_pressed() -> None:
    """targum-internal#112. One press at the foot of the last part finishes the text and
    says when; pressing again takes it back. Finished twice is finished once, so the
    count on the progress page can only ever move by one."""
    words, lemmas = chapter(["a"])
    fresh = run([], chapter=words, lemmas=lemmas)["finished"]
    assert fresh["at"] == 0 and fresh["said"] == ""
    assert fresh["button"] == "Done", "the press marks nothing, so it says only Done"
    assert fresh["shown"] is False, "the ink block waits for the finish"

    done = run([], chapter=words, lemmas=lemmas, finish=[True])["finished"]
    assert done["at"] > 0 and done["record"] == done["at"], "written where the sync reads it"
    assert done["shown"] is True, "the ink block, with its Undo"
    assert done["said"].startswith("Finished · #1"), "and how many so far"

    back = run([], chapter=words, lemmas=lemmas, finish=[True, False])["finished"]
    assert back["at"] == 0 and back["shown"] is False


def test_a_chapter_of_a_book_is_finished_on_its_own() -> None:
    """targum-internal#173. Genesis is one document, so the Done stood at the foot of
    chapter fifty and a reader three chapters in had finished nothing — the ledger
    agreed with them, and that is most of what "feels like work" means.

    Marked per section now, and the whole-document field is left alone: one chapter of
    fifty is not a claim about the book, and `done` is what the library row, the next
    unread scene and the monthly measures all read."""
    words, lemmas = chapter(["a"])
    done = run([], chapter=words, lemmas=lemmas, section=3, sections=50, finish=[True])["finished"]
    assert done["at"] > 0, "the chapter is finished"
    assert done["sections"] == {"3": done["at"]}, "and it is the chapter that is recorded"
    assert done["record"] == 0, "the book is not finished by one chapter of it"
    assert done["tally"] == 1, "and it is worth one finished targum"
    assert done["said"].startswith("Finished · #1")

    back = run([], chapter=words, lemmas=lemmas, section=3, sections=50, finish=[True, False])[
        "finished"
    ]
    assert back["at"] == 0 and back["sections"] == {}, "and taking it back takes it back"


def test_the_next_section_is_offered_once_this_one_is_finished() -> None:
    """ "Next is one tap from the foot of a finished section, and it goes to the next
    section, not back to the library. The library is a menu; a reader who has just
    finished something should not have to shop."

    Once finished and not before: the pager at the foot already carries the next
    section's name, and two controls a hand's width apart saying the same thing is the
    shape this codebase calls one control nobody presses."""
    words, lemmas = chapter(["a"])
    fresh = run([], chapter=words, lemmas=lemmas, section=1, sections=3)["finished"]
    assert fresh["onward"] is False, "the pager is enough while there is nothing to say"

    done = run([], chapter=words, lemmas=lemmas, section=1, sections=3, finish=[True])["finished"]
    assert done["onward"] is True, "and now there is: this is what a reader does next"

    back = run([], chapter=words, lemmas=lemmas, section=1, sections=3, finish=[True, False])[
        "finished"
    ]
    assert back["onward"] is False, "taken back, and the offer goes with it"


# -- the third moment: being remembered (targum-internal#335) ------------------------


def test_the_first_finish_asks_targum_how_much_of_the_next_one_is_known() -> None:
    """At the first finished foot, the offer under it says how many of its words the
    reader already knows. The page cannot count it — a shared page is built once for
    everybody — so it asks targum's own server, naming this page and the offer, and
    sends the words of this page it holds as known, the press's among them. Only a
    number comes back (David on targum#476). Once: the flag is set, and a page that finds
    it does not ask."""
    words, lemmas = chapter(["a", "b", "c"])
    before = run([], chapter=words, lemmas=lemmas, ask={"known": 3})
    assert before["finished"]["ahead"] == "", "never on load"
    assert not [q for q in before["asked"] if "/known-ahead" in q["url"]], "nor asked on load"
    done = run(
        [],
        chapter=words,
        lemmas=lemmas,
        section=1,
        sections=3,
        vocab={"c": {"status": 2}},
        ask={"known": 3},
        presses=[True],
    )
    (question,) = [q["body"] for q in done["asked"] if "/known-ahead" in q["url"]]
    assert question["document"] == "a-chapter"
    assert question["section"] == 1 and question["next"] == 2, "the next section of this text"
    # a and b marked by the press just now; c is still being learned, and is not sent.
    assert sorted(question["known"]) == ["a", "b"]
    assert "lemmas" not in question and "words" not in question
    assert done["finished"]["ahead"] == "You already know 3 words in this one."
    assert done["finished"]["told"], "and it is said once in a browser"
    again = run(
        [],
        chapter=words,
        lemmas=lemmas,
        section=1,
        sections=3,
        ask={"known": 3},
        presses=[True],
        stored={"targum:taught-the-share": "1"},
    )
    assert again["finished"]["ahead"] == "", "not on the next finish"
    # Still asked, once a page: the same answer says whether to offer the connector,
    # which is said at every finish while it is true (2026-09-28).
    assert len([q for q in again["asked"] if "/known-ahead" in q["url"]]) == 1


def test_every_finish_offers_the_connector_where_targum_says_to() -> None:
    """At a finished foot, under the count, the way into Claude and ChatGPT (design.md
    §12, "The connector is met on the way in"). Not once: at every finish while the
    server says so — open, and a reader with no connection (David, 2026-09-28: "why
    can't we have it always?"). It does not wait on the count, which is still said once,
    and nothing is kept in the browser to put it away."""
    words, lemmas = chapter(["a", "b"])
    offered = run(
        [], chapter=words, lemmas=lemmas, ask={"known": 2, "connect": True}, presses=[True]
    )["finished"]
    assert offered["connect"] == {
        "said": "Practise the words you marked, in Claude or ChatGPT. ",
        "link": "Connect",
        "href": "/connect#install",
    }
    assert offered["ahead"] == "You already know 2 words in this one.", "beside the count"
    assert offered["toldConnect"] == "", "nothing kept: the server says when it is over"

    later = run(
        [],
        chapter=words,
        lemmas=lemmas,
        ask={"known": 2, "connect": True},
        presses=[True],
        stored={"targum:taught-the-share": "1"},
    )["finished"]
    assert later["connect"] is not None and later["ahead"] == "", "said again; the count is not"

    nothing = run(
        [], chapter=words, lemmas=lemmas, ask={"known": 0, "connect": True}, presses=[True]
    )["finished"]
    assert nothing["connect"] is not None and nothing["ahead"] == "", "it does not wait on it"

    for no in ({"known": 2, "connect": False}, {"known": 2}):
        quiet = run([], chapter=words, lemmas=lemmas, ask=no, presses=[True])["finished"]
        assert quiet["connect"] is None
    before = run([], chapter=words, lemmas=lemmas, ask={"known": 2, "connect": True})
    assert before["finished"]["connect"] is None, "never on load"


@pytest.mark.parametrize(
    "answer",
    [{"known": 0}, {"known": None}, {"signedIn": False, "status": 401}, "fail"],
    ids=["nought", "not-measured", "signed-out", "offline"],
)
def test_the_line_waits_for_a_finish_with_something_to_say(answer: Any) -> None:
    """Nought known of the next one is not the first thing worth being told, and nor is
    anything said where targum cannot measure the offer, the reader is signed out, or the
    question never arrived. The moment waits for a finish that has something to say."""
    words, lemmas = chapter(["a"])
    done = run([], chapter=words, lemmas=lemmas, ask=answer, presses=[True])["finished"]
    assert done["ahead"] == "" and done["told"] == ""


def test_undo_while_the_question_is_out_says_nothing() -> None:
    """Taken back before the answer came, the count would have the press's words in it."""
    words, lemmas = chapter(["a", "b"])
    back = run([], chapter=words, lemmas=lemmas, ask={"known": 2}, presses=[True, "undo"])
    assert back["finished"]["ahead"] == "" and back["finished"]["told"] == ""


def test_a_playlist_press_leaves_the_line_unsaid() -> None:
    """In a playlist the press moves on, so the line would be said to a page nobody is on
    — and the flag with it, and the moment lost."""
    words, lemmas = chapter(["a"])
    moved = run([], chapter=words, lemmas=lemmas, ask={"known": 1}, footWay="next", presses=[True])
    assert moved["finished"]["ahead"] == "" and moved["finished"]["told"] == ""
    assert not [q for q in moved["asked"] if "/known-ahead" in q["url"]]


def test_the_last_chapter_finishes_the_book_as_well() -> None:
    """`done` goes on meaning what it always meant, so a one-chapter book behaves exactly
    as a scene and an article do — and the library row, which asks about a whole text and
    not about a chapter, is right about both."""
    words, lemmas = chapter(["a"])
    one = run([], chapter=words, lemmas=lemmas, section=1, sections=1, finish=[True])["finished"]
    assert one["record"] > 0, "one part, so finishing the part finishes the text"
    assert one["tally"] == 1, "and it is worth one, not two"

    part = run([], chapter=words, lemmas=lemmas, section=1, sections=2, finish=[True])["finished"]
    assert part["record"] == 0, "the first of two is not the text"


def test_a_page_that_names_no_section_is_its_own_single_section() -> None:
    """Every page built before 2026-09-04 says neither which part it is nor how many
    there are, and every one of them is one whole text. Reading such a page has to keep
    writing the record it always wrote, or the library rows of every text already built
    quietly stop saying finished."""
    words, lemmas = chapter(["a"])
    done = run([], chapter=words, lemmas=lemmas, finish=[True])["finished"]
    assert done["record"] > 0, "the whole-document field, as before"
    assert done["sections"] == {"1": done["at"]}, "and its one section beside it"
    assert done["tally"] == 1, "worth one, never two"


def test_finishing_names_the_language_on_a_record_born_without_one() -> None:
    """The sync sweeps opened texts before a word is kept, and a row made that way has
    no language. The progress page drops a finish it cannot place — so the celebration
    said "your 1st" while the ledger said 0. Finishing writes the page's own language
    onto whatever record is already there."""
    words, lemmas = chapter(["a"])
    nameless = {"a-chapter": {"title": "", "language": "", "updated": 5, "done": 0}}
    done = run([], chapter=words, lemmas=lemmas, docs=nameless, finish=[True])["finished"]
    assert done["at"] > 0 and done["record"] == done["at"]
    assert done["language"] == "he", "the ledger can place it now"


def test_the_count_of_finished_targums_is_this_languages() -> None:
    """A first Italian text said "Your 17th" because sixteen Hebrew ones were finished.
    The foot's words are this language's and Your Progress counts finished targums per
    language, so the celebration counts this language's too (2026-09-14)."""
    words, lemmas = chapter(["a"])
    others = {
        "hebrew-one": {"language": "he", "done": 1},
        "hebrew-two": {"language": "he", "done": 1},
        "italian-one": {"language": "it", "done": 1},
        "placeless": {"language": "", "done": 1},
    }
    done = run([], chapter=words, lemmas=lemmas, language="it", docs=others, finish=[True])[
        "finished"
    ]
    assert done["tally"] == 2, "the Italian one before it and this one, not the Hebrew"
    assert done["said"].startswith("Finished · #2")


def test_finishing_survives_everything_else_the_reader_writes() -> None:
    """`updateDocs` rewrites the text's record on every change to a word."""
    words, lemmas = chapter(["a", "b"])
    kept = run(
        [], chapter=words, lemmas=lemmas, finish=[True], levels=[{"word": "a", "status": 9}]
    )["finished"]
    assert kept["record"] > 0


def grammar(*lines: str | list[str], language: str = "he") -> list[str]:
    """The card's part-of-speech line, as each grammar string comes out in words."""
    return run([], grammarLines=list(lines), language=language)["grammar"]


def test_a_verb_is_parsed_in_plain_words() -> None:
    """ "past · I" reads to a novice and is unambiguous to a student, on either shelf —
    never "1cs perfect"."""
    assert grammar("UPOS=VERB|Person=1|Gender=Fem|Number=Sing|Tense=Past|VerbForm=Fin") == [
        "past · I"
    ]
    assert grammar("UPOS=VERB|Person=3|Gender=Fem|Number=Sing|Tense=Fut|VerbForm=Fin") == [
        "future · she"
    ]
    assert grammar("UPOS=VERB|VerbForm=Inf") == ["infinitive"]
    # The beinoni: tagged as a participle, met as the present tense.
    assert grammar("UPOS=VERB|Gender=Masc|Number=Plur|VerbForm=Part|Person=3") == ["present · they"]


def test_the_register_is_said_from_where_the_reader_stands() -> None:
    """The table holds a code only where the two registers disagree, so every line is
    news — and the same word is ordinary in a Tanakh and an import in a newspaper, so
    the line depends on which the reader is looking at (targum-internal#140)."""
    lines = run(
        [],
        registerLines=[
            ["biblical", "biblical"],
            ["biblical", "modern"],
            ["modern", "modern"],
            ["modern", "biblical"],
            ["", "modern"],
        ],
    )["registers"]
    assert lines == [
        "biblical · rare today",
        "biblical · an import here",
        "modern · not in the Tanakh",
        "modern · not in the Tanakh",
        "",
    ]


def test_a_noun_declares_its_gender_and_state() -> None:
    assert grammar("UPOS=NOUN|Gender=Fem|Number=Plur") == ["noun · f · pl."]
    assert grammar("UPOS=NOUN|Gender=Masc|Number=Sing|Definite=Cons") == ["noun · m · construct"]
    assert grammar("UPOS=NOUN") == [""], "a bare noun line says nothing"


def test_an_adjective_declares_its_agreement() -> None:
    assert grammar("UPOS=ADJ|Gender=Fem|Number=Plur") == ["adjective · f · pl."]
    assert grammar("UPOS=ADJ|Gender=Masc|Number=Sing") == ["adjective"]


def test_function_words_say_only_what_they_are() -> None:
    assert grammar("UPOS=ADP", "UPOS=PART", "UPOS=CCONJ", "UPOS=SCONJ") == [
        "preposition",
        "particle",
        "conjunction",
        "conjunction",
    ]
    # An adverb needs nothing, so it gets nothing — and an empty or unknown line too.
    assert grammar("UPOS=ADV", "", "UPOS=X") == ["", "", ""]


def test_a_russian_word_says_its_case() -> None:
    """The case is the fact a Russian learner taps a word to find, and it goes last on
    the line; a Hebrew line, which never carries one, is unchanged (targum-internal#258)."""
    assert grammar("UPOS=NOUN|Case=Acc|Gender=Fem|Number=Sing|Animacy=Inan") == [
        "noun · f · accusative"
    ]
    assert grammar("UPOS=NOUN|Case=Loc|Gender=Neut|Number=Plur") == [
        "noun · n · pl. · prepositional"
    ]
    assert grammar("UPOS=ADJ|Case=Gen|Gender=Masc|Number=Sing") == ["adjective · m · genitive"]
    assert grammar("UPOS=ADJ|Case=Ins|Number=Plur") == ["adjective · pl. · instrumental"]
    assert grammar("UPOS=PRON|Case=Dat|Person=1|Number=Sing") == ["I · dative"]
    assert grammar("UPOS=PRON|Case=Gen") == ["pronoun · genitive"]
    assert grammar("UPOS=DET|Case=Acc") == ["determiner · accusative"]
    assert grammar("UPOS=NUM|Case=Gen") == ["number · genitive"]


def test_a_russian_short_form_and_comparative_say_so() -> None:
    """A short form takes no case, and a comparative no gender, number or case: the card
    says which it is where the case would stand (targum-internal#708)."""
    assert grammar("UPOS=ADJ|Gender=Fem|Number=Sing|Variant=Short") == [
        "adjective · short form · f"
    ]
    assert grammar("UPOS=ADJ|Number=Plur|Variant=Short") == ["adjective · short form · pl."]
    assert grammar("UPOS=ADJ|Degree=Cmp") == ["adjective · comparative"]
    assert grammar(
        "UPOS=VERB|Aspect=Perf|Gender=Fem|Number=Sing|Tense=Past|VerbForm=Part|Variant=Short"
    ) == ["past participle · perfective · f"]


def test_a_russian_verb_says_its_aspect() -> None:
    """Aspect after the tense, and a past says its gender, since сказал is "m" whoever
    said it; a perfective present form is tagged future, and the card says so."""
    assert grammar("UPOS=VERB|Gender=Masc|Number=Sing|Aspect=Perf|Tense=Past|VerbForm=Fin") == [
        "past · perfective · m"
    ]
    assert grammar("UPOS=VERB|Number=Plur|Aspect=Imp|Tense=Past|VerbForm=Fin") == [
        "past · imperfective · pl."
    ]
    assert grammar("UPOS=VERB|Number=Sing|Person=3|Aspect=Perf|Tense=Fut|VerbForm=Fin") == [
        "future · perfective · he/she"
    ]
    assert grammar("UPOS=VERB|Aspect=Imp|VerbForm=Inf") == ["infinitive · imperfective"]
    assert grammar("UPOS=VERB|Aspect=Perf|Mood=Imp|Number=Sing|Person=2|VerbForm=Fin") == [
        "imperative · perfective · you"
    ]
    assert grammar("UPOS=VERB|Aspect=Imp|VerbForm=Conv") == ["verbal adverb · imperfective"]
    # A participle declines, and the case is what tells it from the beinoni.
    assert grammar(
        "UPOS=VERB|Case=Gen|Gender=Fem|Number=Sing|Aspect=Perf|Tense=Past|VerbForm=Part"
    ) == ["past participle · perfective · f · genitive"]
    assert grammar("UPOS=VERB|Gender=Masc|Number=Plur|VerbForm=Part|Person=3") == ["present · they"]


def test_a_french_verb_says_its_mood_and_its_participle() -> None:
    """The tagger gives a conditional the present tense, and "present" is the one thing
    *mangerait* is not; a past participle agrees like an adjective and has no person, so
    *mangées* reads "past participle · f · pl.", not "past · f" (targum-internal#263)."""
    assert grammar("UPOS=VERB|Number=Sing|Tense=Pres|Person=3|VerbForm=Fin|Mood=Cnd") == [
        "conditional · he/she"
    ]
    assert grammar("UPOS=VERB|Number=Plur|Tense=Pres|Person=1|VerbForm=Fin|Mood=Sub") == [
        "subjunctive · we"
    ]
    assert grammar("UPOS=VERB|Gender=Fem|Number=Plur|Tense=Past|VerbForm=Part") == [
        "past participle · f · pl."
    ]
    assert grammar("UPOS=VERB|Gender=Masc|Number=Sing|Tense=Past|VerbForm=Part") == [
        "past participle"
    ]
    # The tagger leaves the tense off about half the participles it reads: in French that
    # is still a past participle, and in Hebrew it is still the beinoni.
    bare = "UPOS=VERB|Gender=Fem|Number=Sing|VerbForm=Part"
    assert grammar(bare, language="fr") == ["past participle · f"]
    assert grammar(bare, language="it") == ["past participle · f"]
    assert grammar(bare, language="he") == ["present"]
    # A Russian short participle keeps its aspect and says its gender.
    assert grammar("UPOS=VERB|Gender=Neut|Number=Sing|Aspect=Perf|Tense=Past|VerbForm=Part") == [
        "past participle · perfective · n"
    ]
    assert grammar("UPOS=AUX|Number=Sing|Tense=Pres|Person=3|VerbForm=Fin|Mood=Ind") == [
        "present · he/she"
    ]


def test_an_article_says_the_gender_it_hides() -> None:
    """*l'* and *les* hide the gender that the article is the only place to see. Told by
    the dictionary form, since the features cannot tell an article from *ce*; a Russian
    determiner and a Hebrew line are unchanged."""
    assert grammar(
        ["UPOS=DET|Gender=Fem|Number=Sing", "le"],
        ["UPOS=DET|Number=Plur", "le"],
        ["UPOS=DET|Gender=Masc|Number=Sing", "un"],
        ["UPOS=DET|Gender=Masc|Number=Sing", "il"],
        ["UPOS=DET|Gender=Masc|Number=Sing", "ce"],
        ["UPOS=DET|Case=Acc", "этот"],
        ["UPOS=DET|Gender=Masc|Number=Sing", "\u05d4"],
    ) == [
        "article · f",
        "article · pl.",
        "article · m",
        "article · m",
        "",
        "determiner · accusative",
        "",
    ]
    # A Hebrew verb is where it was: the beinoni and a past form.
    assert grammar("UPOS=VERB|Gender=Masc|Number=Plur|VerbForm=Part|Person=3") == ["present · they"]
    assert grammar("UPOS=VERB|Person=1|Gender=Fem|Number=Sing|Tense=Past|VerbForm=Fin") == [
        "past · I"
    ]


def test_a_pronoun_is_its_person() -> None:
    assert grammar("UPOS=PRON|Person=2|Gender=Masc|Number=Plur") == ["you (m, pl)"]
    assert run([], personLines=["Person=1|Number=Plur", "Person=3|Gender=Fem|Number=Sing"])[
        "persons"
    ] == ["we", "she"]


# --- the Anki deck -------------------------------------------------------------------
#
# Anki reads a text file with its own header lines, and what those lines say decides
# whether the deck imports as it is or lands on a dialog asking which column is which.
# The file is written by one pure function, so the file is what is held here; what goes
# on the cards is read off a real page and belongs to `test_reader_browser.py`.


def deck(*cards: dict[str, str], name: str = "A chapter") -> list[str]:
    text = run([], deck={"name": name, "cards": list(cards)})["deck"]
    assert text.endswith("\n"), "the last card has no line end, so Anki drops it"
    return text.rstrip("\n").split("\n")


WORD = {
    "front": "\u05e9\u05b8\u05c1\u05dc\u05d5\u05b9\u05dd",
    "meaning": "peace",
    "sentence": "\u05e9\u05b8\u05c1\u05dc\u05d5\u05b9\u05dd \u05dc\u05b8\u05da\u05b0",
    "root": "\u05e9\u05dc\u05dd",
    "binyan": "",
}


def test_the_file_says_what_it_is_before_the_first_card() -> None:
    """Anki's own header lines: separator, HTML on, the note type and the deck, and
    which column carries the tags. With these the file imports on one click."""
    lines = deck(WORD)
    assert lines[:6] == [
        "#separator:tab",
        "#html:true",
        "#notetype:Basic",
        "#deck:targum::A chapter",
        "#columns:Front\tBack\tTags",
        "#tags column:3",
    ]
    assert len(lines) == 7


def test_front_back_tags_in_that_order() -> None:
    front, back, tags = deck(WORD)[6].split("\t")
    assert front == WORD["front"]
    assert back.startswith("peace<br>")
    assert tags == "targum targum::A-chapter"


def test_the_sentence_is_on_the_back_in_its_own_language() -> None:
    """The point of the deck: a word is learned in the sentence it was met in."""
    back = deck(WORD)[6].split("\t")[1]
    assert '<span lang="he" dir="auto">' + WORD["sentence"] + "</span>" in back


def test_a_verb_carries_its_root_and_binyan() -> None:
    verb = dict(WORD, root="\u05db\u05ea\u05d1", binyan="\u05e4\u05b8\u05bc\u05e2\u05b7\u05dc")
    back = deck(verb)[6].split("\t")[1]
    # Spaced the way a root is written, so it reads as three letters and not a word.
    assert back.endswith("root \u05db\u05be\u05ea\u05be\u05d1 \u00b7 " + verb["binyan"])


def test_a_phrase_is_a_card_with_no_root_line() -> None:
    phrase = {
        "front": "\u05e9\u05b8\u05c1\u05dc\u05d5\u05b9\u05dd \u05dc\u05b8\u05da\u05b0",
        "meaning": "peace be with you",
        "sentence": WORD["sentence"],
        "root": "",
        "binyan": "",
    }
    back = deck(phrase)[6].split("\t")[1]
    assert back.count("<br>") == 1, "a phrase has a meaning and a sentence and nothing else"
    assert "root" not in back


def test_a_meaning_cannot_break_out_of_its_field() -> None:
    """HTML is on, so a meaning with markup in it is text and not markup; a tab or a
    line break in one would be read as the next field or the next card."""
    odd = dict(WORD, meaning='<b>bold</b>\tand "quoted"\nand more')
    lines = deck(odd)
    assert len(lines) == 7, "a line break in a meaning became a second card"
    back = lines[6].split("\t")[1]
    assert "&lt;b&gt;bold&lt;/b&gt; and &quot;quoted&quot;<br>and more" in back


def test_a_deck_name_cannot_nest_deeper_than_the_text() -> None:
    """`::` is how Anki nests decks, and a title with it in would file the text two
    levels down."""
    assert deck(WORD, name="Genesis::1")[3] == "#deck:targum::Genesis:1"


# --- what the section came to ---------------------------------------------------------
#
# design.md §12, "The finished box is three figures" (2026-09-25), after #174 and #175:
# "Finished · #N", then three figures of equal weight — words that became known here,
# the share known in this part ("this text" in one part), and words looked up here. A zero is a 0.


def _days(*ago: int) -> dict[str, int]:
    from datetime import date, timedelta

    return {(date.today() - timedelta(days=n)).isoformat(): 1 for n in ago}


def test_the_box_says_three_figures_for_this_text() -> None:
    words, lemmas = chapter(["a", "b"])
    done = run(
        [],
        chapter=words,
        lemmas=lemmas,
        levels=[{"word": "a", "status": 9}],
        looked=[1],
        finish=[True],
    )["finished"]
    said = done["said"]
    assert said.startswith("Finished · #1")
    assert "+1word known" in said, "the word that became known while it was read"
    assert "50%known in this text" in said, "the header's own share, after the press"
    assert "1word looked up" in said
    for standing in ("known ·", "saved", "reading", "running"):
        assert standing not in said, f"{standing!r} is a standing, and it lives on Progress"


def test_a_zero_is_said_as_zero_so_the_figures_never_move() -> None:
    words, lemmas = chapter(["a"])
    said = run(
        [],
        chapter=words,
        lemmas=lemmas,
        vocab={"x": {"status": 9, "surface": "x", "at": 1}},
        stored={"targum:days": json.dumps(_days(0))},
        finish=[True],
    )["finished"]["said"]
    assert "+0words known" in said and "0%known in this text" in said and "0words looked up" in said


def test_the_press_that_marks_counts_its_words_as_known() -> None:
    """The words the press marks are marked before the finish is written, so they are
    among the known — "Done, and mark 2 words known" says +2."""
    words, lemmas = chapter(["a", "b"])
    said = run([], chapter=words, lemmas=lemmas, presses=[True])["finished"]["said"]
    assert "+2words known" in said and "100%known in this text" in said


def test_no_run_and_no_word_list_is_said() -> None:
    words, lemmas = chapter(["a", "b", "c"])
    said = run(
        [],
        chapter=words,
        lemmas=lemmas,
        stored={
            "targum:days": json.dumps(_days(1, 2)),
            "targum:cards:he": json.dumps({"a": {"n": 5, "at": 1}, "c": {"n": 3, "at": 1}}),
        },
        looked=[0, 1, 1],
        finish=[True],
    )["finished"]["said"]
    assert "2words looked up" in said, "distinct words, not taps"
    for gone in ("running", "reading", "Looked up here", "without a look-up", "Keep on your"):
        assert gone not in said


def test_taking_the_finish_back_takes_the_figures_with_it() -> None:
    words, lemmas = chapter(["a"])
    back = run(
        [],
        chapter=words,
        lemmas=lemmas,
        levels=[{"word": "a", "status": 9}],
        finish=[True, False],
    )["finished"]
    assert back["said"] == "" and back["shown"] is False


def test_a_name_looked_up_is_not_a_word_looked_up() -> None:
    words, lemmas = chapter(["a", "Tom"])
    # A name, marked the way the annotator marks one: the seventh column says so.
    for rows in words.values():
        for row in rows:
            if lemmas[row[4]] == "Tom":
                row.extend([0, 1])
    said = run([], chapter=words, lemmas=lemmas, looked=[1], finish=[True])["finished"]["said"]
    assert "0words looked up" in said


# --- the switch between renderings (targum-internal#199) ------------------------

#: Two renderings of two lines, as the builder ships them: a published English and
#: Onkelos, disagreeing about which line was paired coarsely.
RENDERINGS = {
    "t0": {
        "text": {"a": "In the beginning", "b": "And the earth"},
        "coarse": ["b"],
        "language": "en",
        "direction": "ltr",
    },
    "t1": {
        "text": {"a": "בְּקַדְמִין", "b": "וְאַרְעָא"},
        "coarse": ["a"],
        "language": "arc",
        "direction": "rtl",
    },
}
#: The pairs as the template writes them, with the first rendering in the cells.
PAIRS = [
    {"id": "a", "src": "בראשית", "tr": "In the beginning"},
    {"id": "b", "src": "והארץ", "tr": "And the earth", "coarse": True},
]
SWITCH = {"drawn": "t0", "ids": ["t0", "t1"]}


def renderings(**more: Any) -> dict[str, Any]:
    return run([], translations=RENDERINGS, pairs=PAIRS, switch=SWITCH, **more)["rendering"]


def test_switching_rendering_rewrites_only_the_translation_cells() -> None:
    """The switch writes the translation cells — text, language, direction — and nothing
    else. The source cells, which every mark and offset is measured against, are as they
    were, so switching cannot move a saved phrase."""
    said = renderings(switchTo="t1")
    opened, switched = said["opened"], said["switched"]

    assert opened["showing"] == "t0" and opened["pressed"] == ["t0"]
    assert [cell["tr"] for cell in opened["cells"]] == ["In the beginning", "And the earth"]
    assert {(cell["lang"], cell["dir"]) for cell in opened["cells"]} == {("en", "ltr")}

    assert switched["showing"] == "t1" and switched["pressed"] == ["t1"]
    assert [cell["tr"] for cell in switched["cells"]] == ["בְּקַדְמִין", "וְאַרְעָא"]
    assert {(cell["lang"], cell["dir"]) for cell in switched["cells"]} == {("arc", "rtl")}
    assert [cell["src"] for cell in switched["cells"]] == [cell["src"] for cell in opened["cells"]]


def test_coarse_marks_follow_the_rendering_on_show() -> None:
    """Each rendering is aligned on its own, so which lines are paired coarsely is a
    fact about the rendering, and the marks change with it."""
    said = renderings(switchTo="t1")
    assert [cell["coarse"] for cell in said["opened"]["cells"]] == [False, True]
    assert [cell["coarse"] for cell in said["switched"]["cells"]] == [True, False]


def test_a_rendering_is_remembered_per_text_and_reopens_on_it() -> None:
    """Kept per document, the way the vowels are — an id is a position, and `t1` is
    Onkelos in one book and Russian in the next — and the next page of the same text
    opens on it without a press."""
    said = renderings(switchTo="t1")
    assert said["opened"]["kept"] == {}
    assert said["switched"]["kept"] == {"a-chapter": "t1"}

    again = renderings(prefs={"translationBy": {"a-chapter": "t1"}})["opened"]
    assert again["showing"] == "t1" and again["pressed"] == ["t1"]
    assert [cell["tr"] for cell in again["cells"]] == ["בְּקַדְמִין", "וְאַרְעָא"]
    assert {cell["dir"] for cell in again["cells"]} == {"rtl"}


def test_the_language_read_into_picks_the_opening_rendering() -> None:
    """`targum:into` is the language a reader said they read into, on the library or the
    words page. A text with no choice made on it yet opens on a rendering in that
    language when it carries one, and on the one it was drawn with when it does not."""
    assert renderings(into="arc")["opened"]["showing"] == "t1"
    assert renderings(into="fr")["opened"]["showing"] == "t0"
    # A choice made on the text itself outranks it.
    kept = renderings(into="arc", prefs={"translationBy": {"a-chapter": "t0"}})
    assert kept["opened"]["showing"] == "t0"


#: The same two, as the builder ships Onkelos: read beside the Torah, not into a language.
BESIDE = {**RENDERINGS, "t1": {**RENDERINGS["t1"], "beside": True}}


def test_onkelos_changes_the_column_and_not_the_language_of_the_meanings() -> None:
    """Targum Onkelos is read beside the Hebrew, and nobody reads a Hebrew word's meaning
    in Aramaic (targum-internal#65). Switching to it rewrites the cells in Aramaic, right
    to left — and leaves the cards, the lookups and the sentence a phrase is read against
    in the English they were in, because a word looked up "into Aramaic" is bought."""
    said = run([], translations=BESIDE, pairs=PAIRS, switch=SWITCH, switchTo="t1")["rendering"]
    switched = said["switched"]
    assert [cell["tr"] for cell in switched["cells"]] == ["בְּקַדְמִין", "וְאַרְעָא"]
    assert {(cell["lang"], cell["dir"]) for cell in switched["cells"]} == {("arc", "rtl")}
    assert switched["meanings"] == {
        "language": "en",
        "direction": "ltr",
        "text": "In the beginning",
    }
    assert said["opened"]["meanings"] == switched["meanings"]


def test_a_page_that_opens_on_onkelos_means_words_in_the_other_rendering() -> None:
    """Kept from last time, Onkelos is what the page opens on. The meanings were never in
    any language on this page yet, and they take the first rendering that is not read
    beside rather than the one on show."""
    said = run(
        [],
        translations=BESIDE,
        pairs=PAIRS,
        switch=SWITCH,
        prefs={"translationBy": {"a-chapter": "t1"}},
    )["rendering"]["opened"]
    assert said["showing"] == "t1"
    assert {cell["lang"] for cell in said["cells"]} == {"arc"}
    assert said["meanings"]["language"] == "en"


def test_a_second_language_still_moves_the_meanings() -> None:
    """The rule is about a rendering read beside, not about the second button: English
    beside Russian is two languages to read into, and the meanings follow the switch."""
    words = {"a": "В начале", "b": "И земля"}
    russian = {**RENDERINGS, "t1": {**RENDERINGS["t0"], "language": "ru", "text": words}}
    said = run([], translations=russian, pairs=PAIRS, switch=SWITCH, switchTo="t1")["rendering"]
    assert said["switched"]["meanings"] == {
        "language": "ru",
        "direction": "ltr",
        "text": "В начале",
    }


def test_a_rendering_with_nothing_for_this_page_is_never_opened_on() -> None:
    """A book bought a chapter at a time in one language and held whole in another has
    pages one rendering does not cover. Neither a kept choice, the language read into,
    nor a press opens on an empty column."""
    empty = {**RENDERINGS, "t1": {**RENDERINGS["t1"], "text": {"a": "", "b": ""}}}
    kept = run(
        [],
        translations=empty,
        pairs=PAIRS,
        switch=SWITCH,
        switchTo="t1",
        prefs={"translationBy": {"a-chapter": "t1"}},
        into="arc",
    )["rendering"]
    assert kept["opened"]["showing"] == "t0"
    assert kept["switched"]["showing"] == "t0"
    assert [cell["tr"] for cell in kept["switched"]["cells"]] == [
        "In the beginning",
        "And the earth",
    ]


# --- shnayim mikra (targum-internal#202) ----------------------------------------------

#: Three verses of a section, against English and against Onkelos.
PRACTICE_RENDERINGS = {
    "t0": {
        "text": {"a": "In the beginning", "b": "And the earth", "c": "And God said"},
        "coarse": [],
        "language": "en",
        "direction": "ltr",
    },
    "t1": {
        "text": {"a": "בְּקַדְמִין", "b": "וְאַרְעָא", "c": "וַאֲמַר"},
        "coarse": [],
        "language": "arc",
        "direction": "rtl",
        "beside": True,
    },
}
PRACTICE_PAIRS = [
    {"id": "a", "src": "בראשית", "tr": "In the beginning", "verse": True},
    {"id": "b", "src": "והארץ", "tr": "And the earth", "verse": True},
    {"id": "c", "src": "ויאמר", "tr": "And God said", "verse": True},
]


def practising(*presses: str, **more: Any) -> dict[str, Any]:
    return run(
        [],
        translations=PRACTICE_RENDERINGS,
        pairs=PRACTICE_PAIRS,
        switch=SWITCH,
        practice=list(presses),
        **more,
    )["practice"]


def test_a_text_opens_on_reading_and_offers_the_practice() -> None:
    opened = practising()["opened"]
    assert opened["offered"] and opened["kind"] == ""
    assert not opened["hebrewOnly"] and opened["showing"] == "t0"


def test_no_onkelos_beside_it_means_no_practice() -> None:
    """The haftarah is read once and with no targum (#203), and a text that carries no
    Onkelos has nothing to be read once in. Neither offers it, whatever was chosen."""
    english_only = {"t0": PRACTICE_RENDERINGS["t0"]}
    said = run(
        [],
        translations=english_only,
        pairs=PRACTICE_PAIRS,
        practice=["verse"],
        prefs={"practice": "verse"},
    )["practice"]
    assert not said["opened"]["offered"]
    assert said["after"][0]["kind"] == "" and not said["after"][0]["hebrewOnly"]


def test_by_verse_each_verse_is_read_twice_in_hebrew_then_once_in_onkelos() -> None:
    steps = practising("verse", "next", "next", "next", "next", "next", "next")["after"]
    walk = [(s["verse"] or "a", s["step"], s["onkelos"], s["practised"]) for s in steps]
    assert walk == [
        ("a", 0, "", []),
        ("a", 1, "", []),
        ("a", 2, "בְּקַדְמִין", []),
        ("b", 0, "", ["a"]),
        ("b", 1, "", ["a"]),
        ("b", 2, "וְאַרְעָא", ["a"]),
        ("c", 0, "", ["a", "b"]),
    ]
    assert all(s["hebrewOnly"] for s in steps), "the column is not read in the verse walk"
    assert all(s["showing"] == "t0" for s in steps), "the walk never takes the column over"


def test_the_last_verse_ends_the_walk_and_says_so_at_the_foot() -> None:
    presses = ["verse"] + ["next"] * 9
    steps = practising(*presses)["after"]
    ended = steps[-1]
    assert ended["verse"] == "done" and ended["practised"] == ["a", "b", "c"]
    assert ended["foot"] == "Every verse, twice in Hebrew and once in Onkelos"
    again = practising(*presses, "next")["after"][-1]
    assert (again["verse"], again["step"], again["practised"]) == ("a", 0, [])


def test_by_section_the_whole_of_it_twice_then_its_onkelos_in_the_column() -> None:
    steps = practising("section", "next", "next", "next")["after"]
    assert [(s["pass"], s["hebrewOnly"], s["showing"], s["foot"]) for s in steps] == [
        (1, True, "t0", "First reading, in Hebrew"),
        (2, True, "t0", "Second reading, in Hebrew"),
        (3, False, "t1", "Once in Onkelos"),
        (1, True, "t0", "First reading, in Hebrew"),
    ]


def test_onkelos_in_the_column_for_a_reading_is_not_the_reader_s_choice() -> None:
    """The third reading borrows the column and gives it back: leaving the practice puts
    the English the reader had there back, and nothing is remembered as chosen."""
    said = run(
        [],
        translations=PRACTICE_RENDERINGS,
        pairs=PRACTICE_PAIRS,
        switch=SWITCH,
        practice=["section", "next", "next", ""],
    )
    third, left = said["practice"]["after"][2], said["practice"]["after"][3]
    assert third["showing"] == "t1"
    assert left["showing"] == "t0" and left["kind"] == "" and not left["hebrewOnly"]
    assert said["rendering"]["switched"]["kept"] == {}


def test_switching_between_the_two_ways_loses_neither_place() -> None:
    """Each way keeps its own place in the section, so trying the other and coming back
    finds the verse and the reading where they were."""
    said = practising("verse", "next", "next", "next", "section", "next", "verse", "section")
    after = said["after"]
    assert (after[6]["kind"], after[6]["verse"], after[6]["step"]) == ("verse", "b", 0)
    assert (after[7]["kind"], after[7]["pass"]) == ("section", 2)
    assert said["kept"]["a-chapter#1"] == {"pass": 2, "step": 0, "verse": "b"}
    assert said["prefs"] == "section", "the way it is kept is remembered across pages"


def test_the_place_is_where_the_page_opens_next_time() -> None:
    kept = {"a-chapter#1": {"pass": 1, "step": 2, "verse": "b"}}
    opened = practising(stored={"targum:practice": json.dumps(kept)}, prefs={"practice": "verse"})[
        "opened"
    ]
    assert (opened["kind"], opened["verse"], opened["step"]) == ("verse", "b", 2)
    assert opened["practised"] == ["a"] and opened["onkelos"] == "וְאַרְעָא"


def test_a_word_is_kept_in_the_language_of_the_row_it_is_met_in() -> None:
    """Daniel turns into Aramaic at 2:4 (2026-09-13). A word met on the page only in an
    Aramaic row goes into the Aramaic list, so Aramaic has a count and a level of its own;
    a word met in a Hebrew row stays Hebrew; and a word the Hebrew list already held stays
    there whatever row it is met in, rather than leave a list it is counted in."""
    words, lemmas = chapter(["שנה", "מלך"], ["מלכא", "חיי", "מלך"])
    walked = run(
        [],
        chapter=words,
        lemmas=lemmas,
        languages={"s1": "arc"},
        vocab={"מלך": {"status": 2}},
        stored={"targum:vocab:arc": json.dumps({"דניאל": {"status": 9}})},
        levels=[
            {"word": "שנה", "status": KNOWN},
            {"word": "מלכא", "status": KNOWN},
            {"word": "מלך", "status": KNOWN},
        ],
    )
    hebrew, aramaic = walked["stores"]["he"], walked["stores"]["arc"]
    assert set(hebrew) == {"שנה", "מלך"}, "a Hebrew row's word, and one already Hebrew"
    assert "מלכא" in aramaic and "מלכא" not in hebrew
    assert "דניאל" in aramaic, "the Aramaic list's other words are left where they are"
    assert [item["lemma"] for item in walked["list"] if item["lemma"] == "מלכא"], (
        "and the page shows the one list either way"
    )


def test_a_page_in_one_language_keeps_one_list_as_it_did() -> None:
    walked = walk(["one", "two"], levels=[{"word": "two", "status": KNOWN}])
    assert set(walked["stores"]["he"]) == {"two"} and walked["stores"]["arc"] == {}


def test_the_reader_speaks_the_language_it_was_built_for() -> None:
    """A key the page's language has filled is said in it, counts take that language's own
    plural forms (Russian's few and many), and a key it has not filled is English — never
    the key's name (targum-internal#184)."""
    ru = {
        "reader.finish.done": "Готово",
        "reader.rest.mark.one": "Отметить {n} слово как известное",
        "reader.rest.mark.few": "Отметить {n} слова как известные",
        "reader.rest.mark.many": "Отметить {n} слов как известные",
    }
    said = run(
        [],
        strings=ru,
        stringsLanguage="ru",
        sayings=[
            ["reader.finish.done", "Done"],
            ["reader.finish.undo", "Undo"],
            ["reader.rest.mark", 1, "Mark {n} word as known", "Mark {n} words as known"],
            ["reader.rest.mark", 3, "Mark {n} word as known", "Mark {n} words as known"],
            ["reader.rest.mark", 5, "Mark {n} word as known", "Mark {n} words as known"],
        ],
    )["sayings"]
    assert said == [
        "Готово",
        "Undo",
        "Отметить 1 слово как известное",
        "Отметить 3 слова как известные",
        "Отметить 5 слов как известные",
    ]
    english = run(
        [],
        sayings=[
            ["reader.rest.mark", 1, "Mark {n} word as known", "Mark {n} words as known"],
            ["reader.rest.mark", 2, "Mark {n} word as known", "Mark {n} words as known"],
        ],
    )["sayings"]
    assert english == ["Mark 1 word as known", "Mark 2 words as known"]


PARTICIPLE = "UPOS=VERB|Gender=Fem|Number=Plur|Tense=Past|VerbForm=Part"


def test_a_french_participle_says_the_compound_tense_its_auxiliary_makes() -> None:
    """*ont mangé* is the passé composé and *avaient mangé* the pluperfect; *sont
    arrivées* takes être and agrees; *sont mangées* is the passive, which is what
    "passé composé" would get wrong; and a reflexive takes être for any verb
    (targum-internal#263)."""
    present = "UPOS=AUX|Number=Plur|Person=3|Tense=Pres|VerbForm=Fin|Mood=Ind"
    past = "UPOS=AUX|Number=Plur|Person=3|Tense=Past|VerbForm=Fin|Mood=Ind"
    future = "UPOS=AUX|Number=Plur|Person=3|Tense=Fut|VerbForm=Fin|Mood=Ind"
    conditional = "UPOS=AUX|Number=Plur|Person=3|Tense=Pres|VerbForm=Fin|Mood=Cnd"
    infinitive = "UPOS=AUX|VerbForm=Inf"
    said = run(
        [],
        language="fr",
        compoundLines=[
            [PARTICIPLE, "manger", present, "avoir", False],
            [PARTICIPLE, "manger", past, "avoir", False],
            [PARTICIPLE, "manger", future, "avoir", False],
            [PARTICIPLE, "manger", conditional, "avoir", False],
            [PARTICIPLE, "manger", infinitive, "avoir", False],
            [PARTICIPLE, "arriver", present, "être", False],
            [PARTICIPLE, "manger", present, "être", False],
            [PARTICIPLE, "laver", present, "être", True],
            [PARTICIPLE, "manger", present, "pouvoir", False],
        ],
    )["compounds"]
    assert said == [
        "passé composé · with avoir · f · pl.",
        "pluperfect · with avoir · f · pl.",
        "future perfect · with avoir · f · pl.",
        "past conditional · with avoir · f · pl.",
        "past infinitive · with avoir · f · pl.",
        "passé composé · with être · f · pl.",
        "passive · with être · f · pl.",
        "passé composé · with être · f · pl.",
        "",
    ]
    # Italian's essere takes far more verbs than a list can hold, so it is left alone.
    assert run(
        [], language="it", compoundLines=[[PARTICIPLE, "mangiare", present, "avere", False]]
    )["compounds"] == [""]


def test_a_french_noun_is_kept_with_its_article() -> None:
    """*l'école* hides the gender, so the Anki card keeps *une école*; a noun with no
    gender, a verb, and a Russian noun keep the form they were met in."""
    said = run(
        [],
        language="fr",
        articleLines=[
            ["école", "UPOS=NOUN|Gender=Fem|Number=Sing"],
            ["livre", "UPOS=NOUN|Gender=Masc|Number=Plur"],
            ["gens", "UPOS=NOUN|Number=Plur"],
            ["manger", "UPOS=VERB|VerbForm=Inf"],
        ],
    )["articles"]
    assert said == ["une école", "un livre", "", ""]
    assert run([], language="ru", articleLines=[["книга", "UPOS=NOUN|Gender=Fem"]])["articles"] == [
        ""
    ]


def test_a_french_verb_shows_its_forms_and_asks_with_its_tag() -> None:
    """ "here also as" and the ask's grammar tag were for a word with a case or an
    aspect; a French verb's endings are the paradigm a reader of French meets
    (targum-internal#263). A French noun and a Hebrew verb are unchanged."""
    lines = [
        "UPOS=VERB|Number=Sing|Person=3|Tense=Pres|VerbForm=Fin",
        "UPOS=NOUN|Gender=Fem|Number=Sing",
        "UPOS=NOUN|Case=Gen|Gender=Fem",
    ]
    assert run([], language="fr", inflectLines=lines)["inflecting"] == [True, False, True]
    assert run([], language="he", inflectLines=lines)["inflecting"] == [False, False, True]


def test_a_french_noun_says_the_ending_that_tells_its_gender() -> None:
    """ "f · like most nouns in -tion", and only where the noun agrees: *la couleur*
    ends like most masculine nouns, and a rule the word breaks is not said
    (targum-internal#263)."""
    said = run(
        [],
        language="fr",
        endingLines=[
            ["UPOS=NOUN|Gender=Fem|Number=Sing", "f:tion"],
            ["UPOS=NOUN|Gender=Fem|Number=Sing", "m:eur"],
            ["UPOS=NOUN|Gender=Masc|Number=Plur", "m:age"],
            ["UPOS=ADJ|Gender=Fem|Number=Sing", "f:tion"],
            ["UPOS=NOUN|Gender=Fem|Number=Sing", ""],
        ],
    )["endingLines"]
    assert said == ["like most nouns in -tion", "", "like most nouns in -age", "", ""]


def test_the_card_says_its_grammar_in_the_pages_language_and_asks_in_english() -> None:
    """A Russian page's card reads «сущ. · ж · родительный»; the tag an ask
    sends is still "noun · f · genitive", because the conversation's prompt reads it
    in English (targum-internal#184). A word the catalogue lacks is said in English."""
    strings = {
        "reader.grammar.noun": "существительное",
        "reader.grammar.f": "ж",
        "reader.grammar.genitive": "родительный",
        "reader.grammar.perfective": "совершенный",
    }
    line = "UPOS=NOUN|Case=Gen|Gender=Fem|Number=Sing"
    verb = "UPOS=VERB|Gender=Masc|Number=Sing|Aspect=Perf|Tense=Past|VerbForm=Fin"
    said = run(
        [],
        language="ru",
        strings=strings,
        stringsLanguage="ru",
        grammarLines=[line, verb],
        tagLines=[line, verb],
    )
    assert said["grammar"] == ["существительное · ж · родительный", "past · совершенный · m"]
    assert said["tags"] == ["noun · f · genitive", "past · perfective · m"]


def test_a_split_words_pieces_are_said_in_the_pages_language() -> None:
    """The annotation stores "ו and + ל to + בית + his"; a Russian page says the glue in
    Russian, and an English page says what it always did (targum-internal#287)."""
    built = ["ו and + ל to + בית + his", "מ from + ה the + ספר + with a pronoun on the end"]
    english = run([], builtLines=built)["builts"]
    assert english == built
    russian = run(
        [],
        builtLines=built,
        strings={
            "reader.built.and": "и",
            "reader.built.to": "к",
            "reader.built.his": "его",
            "reader.built.from": "из",
            "reader.built.the": "артикль",
        },
        stringsLanguage="ru",
    )["builts"]
    assert russian == [
        "ו и + ל к + בית + его",
        "מ из + ה артикль + ספר + with a pronoun on the end",
    ]


def test_a_word_left_whole_names_the_word_it_comes_from() -> None:
    """DICTA left the Aramaic ־הוֹן on תַּלְמִידֵיהוֹן, so its pieces were itself plus a
    pronoun and the card said the word came from itself (Boaz, 2026-10-06). The piece
    that is the whole word again says the dictionary form; a real split is untouched."""
    said = run(
        [],
        builtLines=[
            ["תַּלְמִידֵיהוֹן + with a pronoun on the end", "תלמידיהון", "תלמיד"],
            ["ו and + ל to + בית + his", "ולביתו", "בית"],
            ["ספרו + with a pronoun on the end", "ספרו", "ספרו"],
        ],
    )["builts"]
    assert said == [
        "תלמיד + with a pronoun on the end",
        "ו and + ל to + בית + his",
        "ספרו + with a pronoun on the end",
    ]


def test_a_french_noun_is_kept_on_the_list_with_its_article() -> None:
    """targum-internal#263, change 4: the list and the file store the form a word was met
    in, so a noun met as *l'école* is kept with no way to see it is feminine — and the
    article is the only place its gender shows.

    The Anki cards already named it; the list beside the text and the CSV did not, which
    is where a reader actually looks at their own words.
    """
    # One sentence, three words, each token pointing at its own grammar line: the ninth
    # field is the index into the table the builder ships.
    words = {
        "s0": [
            [0, 6, 3, 0, 0, 0, 0, 0, 0],
            [7, 12, 3, 0, 1, 0, 0, 0, 1],
            [13, 19, 3, 0, 2, 0, 0, 0, 2],
        ]
    }
    lemmas = ["école", "livre", "manger"]
    grammar = [
        "UPOS=NOUN|Gender=Fem|Number=Sing",
        "UPOS=NOUN|Gender=Masc|Number=Sing",
        "UPOS=VERB|VerbForm=Inf",
    ]
    rows = run(
        [],
        language="fr",
        chapter=words,
        lemmas=lemmas,
        grammar=grammar,
        vocab={lemma: {"status": 2} for lemma in lemmas},
    )["list"]

    shown = {row["lemma"]: row["shown"] for row in rows}
    assert shown["école"] == "une école", "the gender l' and les hide"
    assert shown["livre"] == "un livre"
    assert shown["manger"] == "manger", "a verb keeps the form it was met in"


def test_a_noun_outside_french_keeps_the_form_it_was_met_in() -> None:
    """The article is French's alone: a Hebrew or Russian noun is left exactly as it was,
    and nothing on those pages pays for the lookup."""
    words = {"s0": [[0, 4, 3, 0, 0, 0, 0, 0, 0]]}
    for language, lemma in (("he", "ספר"), ("ru", "книга")):
        rows = run(
            [],
            language=language,
            chapter=words,
            lemmas=[lemma],
            grammar=["UPOS=NOUN|Gender=Fem|Number=Sing"],
            vocab={lemma: {"status": 2}},
        )["list"]
        assert [row["shown"] for row in rows] == [lemma], language


def test_a_french_verb_says_the_imparfait_and_the_passe_simple() -> None:
    """Prompt 3 tells the imparfait from the passé simple (targum-internal#264, carried
    from #263). A finite past is the passé simple only on a page whose tenses were all read
    apart; on a text still holding prompt 2's reading it is "past", as it always was, and
    Italian's past is left alone."""
    imparfait = "UPOS=VERB|Number=Sing|Tense=Imp|Person=3|VerbForm=Fin|Mood=Ind"
    passe_simple = "UPOS=VERB|Number=Sing|Tense=Past|Person=3|VerbForm=Fin|Mood=Ind"
    apart = run(
        [], grammarLines=[imparfait, passe_simple, PARTICIPLE], language="fr", tensesApart=True
    )
    assert apart["grammar"] == [
        "imperfect · he/she",
        "simple past · literary · he/she",
        "past participle · f · pl.",
    ]
    assert grammar(imparfait, passe_simple, language="fr") == [
        "imperfect · he/she",
        "past · he/she",
    ]
    assert run([], grammarLines=[passe_simple], language="it", tensesApart=True)["grammar"] == [
        "past · he/she"
    ]


def test_a_french_auxiliary_in_the_imparfait_or_the_passe_simple_names_its_tense() -> None:
    """*avait mangé* is the pluperfect and *eut mangé* the past anterior, where the page
    can tell the auxiliary's tenses apart; where it cannot, a past auxiliary is still read
    as the pluperfect (targum-internal#264)."""
    imparfait = "UPOS=AUX|Number=Sing|Person=3|Tense=Imp|VerbForm=Fin|Mood=Ind"
    past = "UPOS=AUX|Number=Sing|Person=3|Tense=Past|VerbForm=Fin|Mood=Ind"
    asks = [
        [PARTICIPLE, "manger", imparfait, "avoir", False],
        [PARTICIPLE, "manger", past, "avoir", False],
    ]
    assert run([], language="fr", compoundLines=asks, tensesApart=True)["compounds"] == [
        "pluperfect · with avoir · f · pl.",
        "past anterior · with avoir · f · pl.",
    ]
    assert run([], language="fr", compoundLines=asks)["compounds"] == [
        "pluperfect · with avoir · f · pl.",
        "pluperfect · with avoir · f · pl.",
    ]


def test_a_french_object_pronoun_says_its_role() -> None:
    """An object *le* read "he", and *en* and *y* read nothing. The role now, with the
    agreement a third-person pronoun keeps of what it stands for; a subject pronoun and a
    Russian one are unchanged (targum-internal#264)."""
    assert grammar(
        "UPOS=PRON|Gender=Fem|Number=Sing|Person=3|Role=Obj",
        "UPOS=PRON|Number=Plur|Person=3|Role=Iobj",
        "UPOS=PRON|Role=En",
        "UPOS=PRON|Role=Y",
        "UPOS=PRON|Person=3|Role=Refl",
        "UPOS=PRON|Number=Sing|Person=1|Role=Obj",
        "UPOS=PRON|Gender=Fem|Number=Sing|Person=3",
        language="fr",
    ) == [
        "direct object · f",
        "indirect object · pl.",
        "of it / some",
        "there / to it",
        "reflexive",
        "direct object",
        "she",
    ]
    assert grammar("UPOS=PRON|Case=Acc|Gender=Fem|Number=Sing|Person=3", language="ru") == [
        "she · accusative"
    ]


def test_a_pronoun_says_what_it_stands_for_only_where_the_page_carries_it() -> None:
    """The page carries what a pronoun stands for only once it is measured right nine
    times in ten; where it does, the card reads the words out of the segment named, and
    where it does not the card has nothing to add to the role (targum-internal#264)."""
    chapter = {"s1": [[0, 5, 0, 0, 0, 0, 0, 0, 0]], "s2": [[3, 5, 0, 0, 1, 0, 0, 0, 1]]}
    texts = {"s1": "Paul a le livre.", "s2": "Il le lit."}
    carried = run(
        [],
        language="fr",
        chapter=chapter,
        texts=texts,
        lemmas=["Paul", "le"],
        grammar=["", "UPOS=PRON|Role=Obj"],
        stands={"s2": [[0, "s1", 7, 15]]},
        standingAsks=[["s2", 0], ["s1", 0]],
    )["standing"]
    assert carried == [{"segment": "s1", "words": "le livre"}, None]
    bare = run([], language="fr", chapter=chapter, texts=texts, standingAsks=[["s2", 0]])
    assert bare["standing"] == [None]


# -- the rung named on arrival marks nothing (design.md §12, 2026-10-12) ---------------

#: The builder's band names by a token's third field.
BANDS = {"1": "easy", "2": "fairly easy", "3": "moderate", "4": "hard"}


def banded(declared: str = "", **chapter: Any) -> dict[str, Any]:
    """`a` is easy, `b` fairly easy, `c` moderate and `d` hard, in one sentence."""
    rows = {"s0": [[0, 1, 1, 0, 0], [2, 3, 2, 0, 1], [4, 5, 3, 0, 2], [6, 7, 4, 0, 3]]}
    chapter.setdefault("vocab", {})
    return run(
        [],
        chapter=rows,
        lemmas=["a", "b", "c", "d"],
        levelNames=BANDS,
        stored={"targum:declared": declared} if declared else {},
        **chapter,
    )


def test_an_advanced_reader_is_asked_about_every_word_too() -> None:
    """The commonest bands were once drawn plain for a reader who named a high rung
    (2026-10-07); David took that out on 2026-10-12. A word is known when it is marked."""
    for declared in ("", "aleph", "dalet", "vav"):
        done = banded(declared)
        assert [item["lemma"] for item in done["queue"]] == ["a", "b", "c", "d"], declared
        assert done["counted"]["bar"].startswith("0 of 4 known"), done["counted"]
        assert done["foot"]["mark"] == "Done, and mark 4 words known"


def test_a_hebrew_third_person_pronoun_says_nothing_bare() -> None:
    """הוא is "he" already, and DICTA files האלה under the third person too, so a bare
    "they" read as the meaning of "these" (targum-internal#489). Only Hebrew's, and only
    where no case comes with it."""
    assert grammar("UPOS=PRON|Number=Plur|Person=3") == [""]
    assert grammar("UPOS=PRON|Gender=Masc|Number=Sing|Person=3") == [""]
    assert grammar("UPOS=PRON|Person=1|Number=Plur") == ["we"]


# -- learned on targum -------------------------------------------------------------


def learned_after(was: int | None, now: int) -> int:
    """The flag the reader writes on a word that held `was` (None: never marked) when the
    reader says `now`. The Progress tile counts known words that carry it."""
    walked = walk(
        ["a", "b"],
        vocab={} if was is None else {"a": was},
        levels=[{"word": "a", "status": now}],
    )
    return int(walked["stores"]["he"]["a"].get("learned", 0))


def test_a_word_carried_from_learning_to_known_was_learned_here() -> None:
    """David, 2026-10-24: any stage other than known that becomes known counts, not only
    a word saved as new."""
    assert learned_after(2, KNOWN) == 1
    assert learned_after(3, KNOWN) == 1


def test_a_word_carried_from_new_to_known_was_learned_here() -> None:
    assert learned_after(1, KNOWN) == 1


def test_a_word_carried_from_ignored_to_known_was_learned_here() -> None:
    """Ignored is a stage it held on targum too, and "anything other than known" is
    David's own phrase."""
    assert learned_after(IGNORED, KNOWN) == 1


def test_a_word_first_marked_known_was_not_learned_here() -> None:
    """Opened in a text and said known at once: the reader had it already."""
    assert learned_after(None, KNOWN) == 0


def test_a_word_known_before_and_marked_again_was_not_learned_here() -> None:
    """Known already — ticked off, or imported from "Words you may already know" — and
    put to another stage keeps no flag on the way down."""
    assert learned_after(KNOWN, 2) == 0


def _pc_imparfait_eval() -> Any:
    import importlib.util
    import sys

    where = Path(__file__).resolve().parent.parent / "scripts" / "eval_pc_imparfait.py"
    spec = importlib.util.spec_from_file_location("eval_pc_imparfait", where)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["eval_pc_imparfait"] = module
    spec.loader.exec_module(module)
    return module


#: What the card's line opens with, as the eval's label for it.
_LABELS = {
    "passé composé": "PC",
    "pluperfect": "PQP",
    "past anterior": "PA",
    "future perfect": "FUTP",
    "past conditional": "COND",
    "past subjunctive": "OTHER",
    "past infinitive": "OTHER",
    "perfect participle": "OTHER",
    "passive": "PASSIVE",
}


def test_the_passe_compose_eval_names_compounds_as_reader_js_does() -> None:
    """`scripts/eval_pc_imparfait.py` scores a Python port of reader.js's compound naming
    (targum-internal#644). The same participles, auxiliaries and reflexives go through
    both, and the port must say what the card says, so the floor never measures a copy
    that has drifted. The port's tables are reader.js's own, read off its source."""
    from targum.models import Token

    port = _pc_imparfait_eval()
    source = (
        Path(__file__).resolve().parent.parent / "src/targum/render/assets/reader.js"
    ).read_text(encoding="utf-8")
    opens = source.index("var ETRE_VERBS = {};")
    block = source[opens : source.index('.split(" ")', opens)]
    etre = set(" ".join(re.findall(r'"([^"]*)"', block)).split())
    assert etre == port.ETRE_VERBS
    reflexives = re.search(r"var REFLEXIVES = \{([^}]*)\}", source)
    assert reflexives is not None
    assert set(re.findall(r'"?([a-zé\']+)"?:\s*true', reflexives.group(1))) == port.REFLEXIVES
    reach = re.search(r"var AUXILIARY_REACH = (\d+);", source)
    assert reach is not None and int(reach.group(1)) == port.AUXILIARY_REACH

    def aux(**feats: str) -> str:
        return "|".join(["UPOS=AUX", *(f"{key}={value}" for key, value in feats.items())])

    lines = [
        aux(Tense="Pres", VerbForm="Fin", Mood="Ind"),
        aux(Tense="Imp", VerbForm="Fin", Mood="Ind"),
        aux(Tense="Past", VerbForm="Fin", Mood="Ind"),
        aux(Tense="Fut", VerbForm="Fin", Mood="Ind"),
        aux(Tense="Pres", VerbForm="Fin", Mood="Cnd"),
        aux(Tense="Pres", VerbForm="Fin", Mood="Sub"),
        aux(VerbForm="Inf"),
        aux(Tense="Past", VerbForm="Part"),
    ]
    asks: list[list[Any]] = []
    expected: list[str] = []
    for line in lines:
        for helper in ("avoir", "être"):
            for verb in ("manger", "arriver", "laver", "naître"):
                for reflexive in (False, True):
                    asks.append([PARTICIPLE, verb, line, helper, reflexive])
                    words = (["se"] if reflexive else []) + [helper, verb]
                    text = " ".join(words)
                    tokens, at = [], 0
                    for one in words:
                        tokens.append(
                            Token(
                                start=at,
                                end=at + len(one),
                                surface=one,
                                lemma=one,
                                band=0,
                                feats=line
                                if one == helper
                                else (PARTICIPLE if one == verb else ""),
                            )
                        )
                        at += len(one) + 1
                    expected.append(port.named(text, tokens, len(tokens) - 1))
    said = run([], language="fr", compoundLines=asks, tensesApart=True)["compounds"]
    assert [_LABELS[line.split(" · ")[0]] for line in said] == expected
