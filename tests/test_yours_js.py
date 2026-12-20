"""Your Words — the page behind the account (2026-09-11) — run rather than read.

The words you are learning, the commonest words you may already know, and your phrases,
on one page. These lists stood on Learn until 2026-09-11; the tests came with them.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import pytest
from test_arrival_js import reader, vocabulary, word

HARNESS = Path(__file__).resolve().parent / "js" / "yours.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def draw(stored: dict[str, str] | None = None, **options: Any) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as where:
        payload = Path(where) / "payload.json"
        payload.write_text(
            json.dumps({"stored": stored or {}, **options}, ensure_ascii=False), encoding="utf-8"
        )
        done = subprocess.run(
            ["node", str(HARNESS), str(payload)], capture_output=True, text=True, timeout=60
        )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_the_word_list_starts_on_what_you_are_still_learning() -> None:
    """Known words are the ones that need no more work. The list opens on the ones that
    do, which is what the markup's selected option says and what the page must obey."""
    drawn = draw(
        vocabulary(
            word("ספר", "book", status=9),
            word("דרך", "road", status=2),
            word("עיר", "city", status=0),
        )
    )
    assert drawn["shown"] and not drawn["nothing"]
    assert [row["term"] for row in drawn["words"]] == ["דרך"]


def test_every_word_is_there_when_that_is_what_was_asked_for() -> None:
    drawn = draw(
        vocabulary(word("ספר", "book", status=9), word("דרך", "road", status=2)), filter="all"
    )
    assert sorted(row["term"] for row in drawn["words"]) == ["דרך", "ספר"]


def test_a_search_looks_at_the_word_its_dictionary_form_and_its_meaning() -> None:
    """Three columns, because a reader who remembers only the English is the one most in
    need of the search."""
    kept = vocabulary(
        word("ספר", "book", status=2),
        word("הלך", "walked", status=2, surface="הולך"),
        word("עיר", "city", status=2),
    )
    assert [row["term"] for row in draw(kept, search="book")["words"]] == ["ספר"]
    assert [row["term"] for row in draw(kept, search="הלך")["words"]] == ["הולך"]
    assert (
        draw(kept, search="zzz")["wordsEmpty"]
        == "Nothing here matches that. Try another word or filter."
    )


def test_only_one_language_of_meanings_is_shown_and_it_says_which() -> None:
    """A reader of two languages has two answers for every word, and the page shows one:
    the language they last read this one into. The cell says so in its own markup."""
    stored = vocabulary(word("ספר", "book", status=2))
    stored["targum:meanings:he:ru"] = json.dumps(
        {"ספר": {"meaning": "книга", "note": "", "at": 0, "seen": 500}}, ensure_ascii=False
    )
    drawn = draw(stored)
    assert [w["meaning"] for w in drawn["words"]] == ["книга"]
    assert drawn["words"][0]["lang"] == "ru" and drawn["words"][0]["dir"] == "ltr"


def test_a_language_this_account_does_not_read_is_never_offered() -> None:
    """Somebody who tried Russian and then turned it off is not still shown a column of
    it: what the account said (`targum:reads`, mirrored by sync) decides."""
    stored = vocabulary(word("ספר", "book", status=2))
    stored["targum:meanings:he:ru"] = json.dumps(
        {"ספר": {"meaning": "книга", "note": "", "at": 0, "seen": 900}}, ensure_ascii=False
    )
    stored["targum:reads"] = json.dumps(["en"])
    drawn = draw(stored)
    assert [w["meaning"] for w in drawn["words"]] == ["book"]
    assert drawn["words"][0]["lang"] == "en"


def test_with_nobody_signed_in_nothing_is_hidden() -> None:
    stored = vocabulary(word("ספר", "book", status=2))
    stored["targum:meanings:he:ru"] = json.dumps(
        {"ספר": {"meaning": "книга", "note": "", "at": 0, "seen": 900}}, ensure_ascii=False
    )
    assert [w["meaning"] for w in draw(stored)["words"]] == ["книга"]


def test_a_meaning_in_a_language_you_are_not_reading_is_not_shown() -> None:
    stored = vocabulary(word("ספר", "book", status=2))
    stored["targum:meanings:he:ru"] = json.dumps(
        {"אור": {"meaning": "свет", "note": "", "at": 0, "seen": 500}}, ensure_ascii=False
    )
    assert [w["meaning"] for w in draw(stored)["words"]] == [""]


def test_your_own_meaning_is_the_one_shown() -> None:
    drawn = draw(vocabulary(word("ספר", "book", status=2, note="scroll")))
    assert drawn["words"][0]["meaning"] == "scroll"


def test_phrases_are_grouped_by_the_text_they_came_from() -> None:
    """A phrase out of its text is a string of words nobody can place."""
    stored = {
        "targum:docs": json.dumps({"h1": {"language": "he", "title": "אהבת ציון"}}),
        "targum:picked:h1": json.dumps({"s1": [{"text": "לב טוב", "meaning": "a good heart"}]}),
    }
    drawn = draw(stored)
    assert drawn["phrases"] == {"אהבת ציון": ["לב טוב"]}
    assert drawn["phrasesTitle"] == "Your Phrases (1)"


def test_every_row_offers_to_copy_its_word() -> None:
    stored = vocabulary(word("ספר", "book", status=2), word("דרך", "road", status=2))
    stored["targum:docs"] = json.dumps({"h1": {"language": "he", "title": "אהבת ציון"}})
    stored["targum:picked:h1"] = json.dumps({"s1": [{"text": "לב טוב", "meaning": "a good heart"}]})
    drawn = draw(stored)
    assert sorted(drawn["copies"]["words"]) == ["Copy דרך", "Copy ספר"]
    assert drawn["copies"]["phrases"] == ["Copy לב טוב"]


def test_nothing_offers_an_export_to_a_browser_with_no_account() -> None:
    drawn = draw(vocabulary(word("ספר", "book", status=2)))
    assert drawn["exports"] == {"words": True, "anki": True, "phrases": True}, "all hidden"


def test_an_ignored_word_does_not_blank_the_table() -> None:
    """Ignored is 0, and the status table has no 0: it is not a step on the ramp. It is
    drawn under its own tab, and All is what is on the list (QA 2026-10-11, D6)."""
    stored = vocabulary(word("ספר", "book", status=9), word("עיר", "city", status=0))
    rows = {row["term"]: row["stage"] for row in draw(stored, filter="0")["words"]}
    assert rows == {"עיר": 0}
    rows = {row["term"]: row["stage"] for row in draw(stored, filter="all")["words"]}
    assert rows == {"ספר": 9}


def test_names_and_numbers_the_finish_cleared_are_not_listed_as_words() -> None:
    """QA, 2026-10-12: "Done, and mark 79 words known" marked 119, and Known listed 2008,
    73, מכבי and חולון beside a head that said 79 known. The press clears names and
    numbers with the rest and never calls them words (design.md §12, "The foot is one
    block"), so the tabs list what the head counts. An ignored one is still found under
    Ignored, where it can be put back."""
    stored = vocabulary(
        word("ספר", "book", status=9),
        word("חולון", "Holon", status=9, band="name"),
        word("2008", "2008", status=9, band="number"),
        word("דרך", "road", status=2),
        word("מכבי", "Maccabi", status=0, band="name"),
    )
    known = draw(stored, filter="9")
    assert [row["term"] for row in known["words"]] == ["ספר"]
    assert "1 known" in known["summary"]
    every = draw(stored, filter="all")
    assert sorted(row["term"] for row in every["words"]) == ["דרך", "ספר"]
    assert "2 on your list" in every["summary"]
    ignored = draw(stored, filter="0")
    assert [row["term"] for row in ignored["words"]] == ["מכבי"]


def test_the_words_you_may_already_know_stand_on_this_page_and_feed_the_list() -> None:
    """The checklist lives here after the first visit (2026-09-11). Marking a page known
    puts the words on the ledger and the list is collected again, so the count in its
    title rises without a reload."""
    pages = {
        "0": {
            "words": [{"form": f, "meaning": "m", "band": "easy"} for f in ["של", "את", "הוא"]],
            "offset": 0,
            "next": None,
        }
    }
    drawn = draw(vocabulary(word("ספר", "book", status=2)), pages=pages)
    assert not drawn["claim"]["hidden"] and drawn["claim"]["rows"] == ["של", "את", "הוא"]
    # And what the server knows about the list, once, after the lists are drawn (design.md
    # §12, 2026-10-09). Asserted as the whole list rather than as a membership, so a page
    # that starts asking for something new has to say so here.
    # The common words after the account has had its say (#725 P2 3), so after the facts.
    # The record of corrected lines for the Phrases tab's count (#716 P2 20).
    assert drawn["asked"] == [
        "/account/words?language=he&into=en",
        "/words/common?offset=0&limit=50",
        "/slips?all=1",
    ]
    marked = draw(
        vocabulary(word("ספר", "book", status=2)),
        pages=pages,
        filter="all",
        do=[{"type": "all"}, {"type": "yes"}],
    )
    assert sorted(marked["ledger"]) == ["את", "הוא", "ספר", "של"]
    assert marked["claim"]["hidden"] and marked["claim"]["said"] == "That's the whole list."
    assert len(marked["words"]) == 4, "collected again, not drawn stale"


def test_a_browser_with_nothing_kept_gets_the_empty_list() -> None:
    """Your Words QA (2026-10-20): a reader with no words is given the page, with the
    line that says what fills it, rather than "Nothing here yet" in place of it."""
    drawn = draw({})
    assert drawn["shown"] and not drawn["nothing"]
    assert drawn["wordsEmpty"].startswith("Nothing yet. Tap a word as you go")
    signed = draw({}, who={"name": "David", "email": "d@example.com"})
    assert signed["shown"] and not signed["nothing"]


def test_an_account_never_reached_is_not_an_empty_list() -> None:
    """A refusal or a dropped connection on a browser holding nothing: the list is not
    known to be empty, so the page says it could not load rather than "Nothing yet"."""
    drawn = draw({}, who={"name": "David", "email": "d@example.com"}, unreached=True)
    assert drawn["nothing"] and not drawn["shown"]


# -- Your targums: the shelf rows (moved here from Learn on 2026-09-11) ---------------


def test_a_shelf_row_says_what_the_text_is_at_a_glance() -> None:
    """design.md §12, 2026-09-24: the picture, the title, one line of facts, the status,
    and two keys, Add to playlist and ⋯ for the rest. It was a row of columns under a
    heading, and a book's "4 of 7 translated" ran into its "4 days ago"."""
    drawn = draw(
        which="texts",
        readers=[
            reader(
                "genesis-he",
                "בראשית",
                entry="genesis",
                chapters=[{"number": n} for n in range(50)],
                readyChapters=50,
                minutes=12,
            )
        ],
    )
    (row,) = drawn["shelf"]
    assert row["title"] == "בראשית"
    assert row["cover"] is not None
    assert "12 min read" in row["facts"]
    assert "translated" not in row["facts"], "all of it bought: nothing to say"
    assert row["status"] == "New"
    assert row["controls"] == ["Add to playlist", "⋯"], "Chapters and Delete are under ⋯"


def test_a_text_with_one_part_has_the_same_two_keys() -> None:
    drawn = draw(which="texts", readers=[reader("article-he", "כתבה")])
    (row,) = drawn["shelf"]
    assert row["controls"] == ["Add to playlist", "⋯"]
    assert "translated" not in row["facts"]


def test_a_shelf_with_some_chapters_still_to_come_says_so() -> None:
    """ "2 of 4" is a fraction with nothing to say what it is a fraction of."""
    drawn = draw(
        which="texts",
        readers=[
            reader(
                "genesis-he",
                "בראשית",
                entry="genesis",
                chapters=[{"number": n} for n in range(4)],
                readyChapters=2,
            )
        ],
    )
    (row,) = drawn["shelf"]
    assert "2 of 4 chapters ready" in row["facts"]


def building(**extra: Any) -> dict[str, Any]:
    """One build in progress, as `/jobs` describes it."""
    row = {
        "id": "j1",
        "title": "ספר חדש",
        "english": "A new book",
        "language": "he",
        "stage": "working",
        "done": 3,
        "total": 10,
        "message": "Adding vowel points…",
        "error": "",
        "reader": "",
        "behind": 0,
    }
    row.update(extra)
    return row


def test_a_text_being_built_is_the_first_row_of_your_targums() -> None:
    """design.md §12, "Yours and everyone's" (2026-09-25). It was a card under the
    Library's Your uploads, and the wait page sent the reader here to find it."""
    drawn = draw(which="texts", readers=[reader("article-he", "כתבה")], jobs=[building()])
    first, second = drawn["shelf"]
    assert first["title"] == "ספר חדש"
    assert first["english"] == "A new book"
    assert "We're adding vowel points…" in first["facts"]
    assert "30% done" in first["facts"]
    assert first["status"] == "Building"
    assert first["controls"] == [], "nothing on a build can be pressed"
    assert second["title"] == "כתבה"


def test_a_build_waiting_its_turn_says_so_rather_than_looking_stuck() -> None:
    queued = building(stage="queued", behind=2, message="", total=0, done=0)
    (row,) = draw(which="texts", jobs=[queued])["shelf"]
    assert row["facts"].startswith("Waiting behind 2 other texts"), row["facts"]


def test_a_build_alone_is_a_shelf_and_not_an_empty_page() -> None:
    """The first thing a new reader builds is also the only thing they have."""
    drawn = draw(which="texts", jobs=[building()])
    assert drawn["shown"] and not drawn["nothing"]
    assert [row["title"] for row in drawn["shelf"]] == ["ספר חדש"]


def test_a_finished_or_failed_build_is_not_a_building_row() -> None:
    drawn = draw(
        which="texts",
        readers=[reader("article-he", "כתבה")],
        jobs=[building(stage="done"), building(id="j2", error="We lost that build.")],
    )
    assert [row["title"] for row in drawn["shelf"]] == ["כתבה"]


def test_a_refused_build_is_not_a_building_row() -> None:
    """QA 2026-10-11: a press the server refused (`stage: blocked`, no error) was drawn as
    "getting ready" at the head of Continue for good, one card for every press. Refused
    is settled, as the server's `SETTLED` says."""
    drawn = draw(
        which="texts",
        readers=[reader("article-he", "כתבה")],
        jobs=[
            building(stage="blocked", blocked="We can't get anything new ready right now."),
            building(id="j2", stage="failed"),
        ],
    )
    assert [row["title"] for row in drawn["shelf"]] == ["כתבה"]


def test_a_shared_text_is_yours_once_you_have_opened_it() -> None:
    """The shared shelf is the Library's until you open one of it (design.md §12,
    2026-09-25). After that it is something you started, with nothing to delete."""
    opened = {"targum:opened": json.dumps({"scene-1": 1000})}
    drawn = draw(
        opened,
        which="texts",
        readers=[reader("article-he", "כתבה")],
        shared=[
            reader("scene-1", "סצנה ראשונה", shared=True),
            reader("scene-2", "סצנה שנייה", shared=True),
        ],
    )
    titles = [row["title"] for row in drawn["shelf"]]
    assert titles == ["סצנה ראשונה", "כתבה"], "opened, and last read first"
    assert drawn["shelf"][0]["controls"] == ["⋯"], "no playlist key and no Delete"


def test_a_shared_text_you_also_built_is_one_row() -> None:
    opened = {"targum:opened": json.dumps({"scene-1": 1000})}
    drawn = draw(
        opened,
        which="texts",
        readers=[reader("scene-1", "סצנה ראשונה")],
        shared=[reader("scene-1", "סצנה ראשונה", shared=True)],
    )
    assert [row["title"] for row in drawn["shelf"]] == ["סצנה ראשונה"]


def test_a_text_read_while_it_was_built_keeps_its_place_on_recent() -> None:
    """2026-11-22: a video landing a chapter at a time gets a new hash with each chapter,
    so the chapters read last night were opened under hashes the shelf no longer carries,
    and the row sank to its build time under everything read since. The folder its places
    name is the same folder, in this browser's record and in the account's."""
    stored = {
        "targum:opened": json.dumps({"article-he": 2000, "video-old": 5000}),
        "targum:places": json.dumps(
            {"video-old": {"section": "4", "path": "/reader/video-he/reader/sec-0004.html"}}
        ),
    }
    drawn = draw(
        stored,
        which="texts",
        readers=[
            reader("article-he", "כתבה"),
            reader("video-he", "פודקאסט", document="video-new", built=1),
        ],
    )
    assert [row["title"] for row in drawn["shelf"]] == ["פודקאסט", "כתבה"]
    # Read on another device: the account's place, under the old hash, says the same.
    elsewhere = draw(
        {"targum:opened": json.dumps({"article-he": 2000})},
        which="texts",
        readers=[
            reader("article-he", "כתבה"),
            reader("video-he", "פודקאסט", document="video-new", built=1),
        ],
        places=[{"hash": "video-old", "path": "/reader/video-he/reader/sec-0002.html", "at": 6000}],
    )
    assert [row["title"] for row in elsewhere["shelf"]] == ["פודקאסט", "כתבה"]


def test_a_text_the_catalogue_never_heard_of_still_gets_a_row() -> None:
    """Covers are drawn on the project's budget, for the library's own texts. Most of a
    reader's shelf is their own, has no cover and never will, and a shelf of empty frames
    would be worse than a shelf of letters — so the tile rests on the text's own first
    letter instead."""
    drawn = draw(which="texts", readers=[reader("ynet-he", "כתבה על משהו")])
    (row,) = drawn["shelf"]
    assert row["title"] == "כתבה על משהו"
    assert row["cover"] is not None, "the row keeps its shape"
    assert row["cover"]["letter"] == "כ", "and rests on the text's own letter"


DAILY = "/tanakh-yomi/2026-10-12/reader/sec-0001.html"
NOACH = "/parasha/read/noach-he/reader/index.html"


def test_a_portion_you_read_is_on_recent_though_it_is_on_no_shelf() -> None:
    """known-issues 1.17: a Torah portion and a daily page are not library folders, so
    `/readers` never lists them and Recent left out the portion home said was finished.
    Their places name them, the account's row or this browser's record of the text."""
    stored = {
        "targum:opened": json.dumps({"article-he": 1000}),
        "targum:places": json.dumps(
            {
                "daily1": {"section": "1", "path": DAILY, "at": 3000},
                "gone1": {"section": "1", "path": "/reader/deleted-he/reader/index.html", "at": 9},
            }
        ),
        "targum:docs": json.dumps(
            {
                "noach1": {"title": "נֹחַ", "language": "he", "done": 5000, "sections": {"1": 5000}},
                "daily1": {"title": "יהושע א", "language": "he", "sections": {}},
            },
            ensure_ascii=False,
        ),
    }
    drawn = draw(
        stored,
        which="texts",
        readers=[reader("article-he", "כתבה")],
        places=[
            {
                "hash": "noach1",
                "section": "7",
                "path": "/parasha/read/noach-he/reader/sec-0007.html",
                "at": 5000,
                "title": "נֹחַ",
                "language": "he",
            }
        ],
    )
    rows = drawn["shelf"]
    assert [row["title"] for row in rows] == ["נֹחַ", "יהושע א", "כתבה"], "newest first"
    assert rows[0]["status"] == "Finished"
    assert rows[0]["href"].startswith("/parasha/read/noach-he/reader/sec-0007.html")
    assert rows[0]["controls"] == [], "nothing to add, buy or delete"
    assert rows[1]["status"] == "Started"
    assert "/account/places?limit=20" in drawn["asked"]


def test_a_portion_alone_is_a_shelf_and_not_an_empty_page() -> None:
    """A reader whose only reading so far is a portion has something under Recent."""
    stored = {
        "targum:docs": json.dumps({"noach1": {"title": "נֹחַ", "language": "he"}}, ensure_ascii=False)
    }
    places = [{"hash": "noach1", "section": "1", "path": NOACH, "at": 5}]
    drawn = draw(stored, which="texts", places=places)
    assert [row["title"] for row in drawn["shelf"]] == ["נֹחַ"]


# --- the practice card (design.md §12, "Your Words is one table and a practice card",
#     2026-10-09) ----------------------------------------------------------------------
#
# It replaces the fold that stood over the table (What to work on, targum-internal#103)
# and keeps its rule — Dmitry Z, 2026-09-16: "if smth gonna ping me or bother me like
# duolingo I'll fucking delete it". Pull and never push: nothing due, nothing counted.

SIGNED = {"name": "David", "email": "d@example.com"}


def line(lemma: str, said: str, text: str, **more: Any) -> dict[str, Any]:
    """One line of `/account/words`'s `practise`: `said` is the word as it stands in
    `text`."""
    start = text.index(said)
    return {
        "lemma": lemma,
        "line": text,
        "start": start,
        "end": start + len(said),
        "word": said,
        "translation": more.pop("translation", ""),
        "title": more.pop("title", "רות"),
        "chapter": more.pop("chapter", 2),
        "name": "ruth",
        "language": "he",
        "case": more.pop("case", ""),
    }


def facts(**more: Any) -> dict[str, Any]:
    return {"signedIn": True, "met": {}, "often": 2, "practise": [], "notes": {}, **more}


def test_the_practice_card_is_a_word_in_a_line_you_have_read() -> None:
    """Board WordsDesk: where the line is from, the line with the word marked, what the
    word means, the line's translation, and the stage — "1 of 2"."""
    drawn = draw(
        vocabulary(word("מודע", "kinsman", status=2), word("קציר", "harvest", status=1)),
        facts=facts(
            met={"מודע": 3, "קציר": 2},
            practise=[
                line("מודע", "מוֹדַע", "וּלְנָעֳמִי מוֹדַע לְאִישָׁהּ", translation="Naomi had a kinsman"),
                line("קציר", "קְצִיר", "בִּתְחִלַּת קְצִיר שְׂעֹרִים"),
            ],
        ),
    )
    card = drawn["practise"]
    assert card["count"] == "1 of 2"
    assert card["from"] == "From רות · chapter 2"
    assert card["word"] == "מוֹדַע" and card["line"] == "וּלְנָעֳמִי מוֹדַע לְאִישָׁהּ"
    assert card["lang"] == "he"
    assert card["meaning"] == "kinsman"
    assert card["translation"] == "Naomi had a kinsman"
    assert card["stage"] == 2
    assert card["next"] and card["coming"] == ["קְצִיר"]


def test_a_stage_said_on_the_card_is_written_and_the_word_stays_until_next() -> None:
    """The one ledger, as the table writes it; and the card does not jump under the
    hand — the word marked known is still the one shown, its stage on it."""
    stored = vocabulary(word("מודע", "kinsman", status=2), word("קציר", "harvest", status=1))
    answer = facts(
        met={"מודע": 3, "קציר": 2},
        practise=[line("מודע", "מוֹדַע", "מוֹדַע לְאִישָׁהּ"), line("קציר", "קְצִיר", "קְצִיר שְׂעֹרִים")],
    )
    drawn = draw(stored, facts=answer, do=[{"type": "practise", "value": 9}])
    assert drawn["ledger"]["מודע"]["status"] == 9
    assert drawn["practise"]["word"] == "מוֹדַע" and drawn["practise"]["stage"] == 9
    moved = draw(stored, facts=answer, do=[{"type": "next"}])
    assert moved["practise"]["word"] == "קְצִיר" and moved["practise"]["count"] == "2 of 2"
    assert not moved["practise"]["next"], "nothing after the last"
    went = draw(stored, facts=answer, do=[{"type": "go", "at": 0}])
    assert went["practise"]["word"] == "קְצִיר"


def test_no_line_is_no_card() -> None:
    """Signed out, or nothing met yet: no card, not an empty one."""
    stored = vocabulary(word("מודע", "kinsman", status=2))
    assert draw(stored)["practise"] is None
    assert draw(stored, facts=facts())["practise"] is None
    # A line for a word no longer on this browser's list is not offered.
    gone = draw(stored, facts=facts(practise=[line("קציר", "קְצִיר", "קְצִיר שְׂעֹרִים")]))
    assert gone["practise"] is None


def test_a_russian_line_says_the_case_the_word_is_in_there() -> None:
    stored = vocabulary(word("событие", "event", status=1))
    drawn = draw(
        stored,
        facts=facts(practise=[line("событие", "событие", "случилось событие", case="Nom")]),
    )
    assert drawn["practise"]["note"] == "Here: nominative"


# --- Met in, Met often, and what a row says beside its meaning ------------------------


def test_the_table_says_where_each_word_was_met_most_met_first() -> None:
    """The Met in column and its order come from the server; the table drawn before it
    answers is the newest first, with no column."""
    stored = vocabulary(
        word("ספר", "book", status=2, at=100),
        word("דרך", "road", status=2, at=200),
        word("עיר", "city", status=2, at=300),
    )
    before = draw(stored)
    assert [row["term"] for row in before["words"]] == ["עיר", "דרך", "ספר"]
    assert before["order"] == "Newest first" and not before["hasMet"]

    drawn = draw(stored, facts=facts(met={"ספר": 4, "דרך": 1}))
    assert [row["term"] for row in drawn["words"]] == ["ספר", "דרך", "עיר"]
    assert [row["met"] for row in drawn["words"]] == ["4 texts", "1 text", ""]
    assert drawn["order"] == "Most met first" and drawn["hasMet"]
    assert drawn["words"][0]["status"] == "Still learning", "the stage by name"


def test_met_often_keeps_to_the_words_met_in_two_texts_or_more() -> None:
    stored = vocabulary(word("ספר", "book", status=2), word("דרך", "road", status=9))
    assert "Met often" not in draw(stored)["chips"], "not before the server has said"
    drawn = draw(
        stored,
        facts=facts(met={"ספר": 1, "דרך": 3}),
        do=[{"type": "chip", "stage": "all"}, {"type": "chip", "stage": "often"}],
    )
    assert drawn["chips"][-1] == "Met often"
    assert [row["term"] for row in drawn["words"]] == ["דרך"]


def test_a_french_row_says_how_it_is_said_and_what_it_is_not() -> None:
    drawn = draw(
        vocabulary(word("actuellement", "currently", status=1)),
        facts=facts(
            notes={
                "actuellement": {
                    "said": "aktyɛləmɑ̃",
                    "friend": {"looks": "actually", "means": "currently"},
                }
            }
        ),
    )
    row = drawn["words"][0]
    assert row["said"] == "/aktyɛləmɑ̃/"
    assert row["notes"] == ["False friend not “actually”"]


def test_a_russian_row_says_the_case_it_is_mostly_met_in() -> None:
    drawn = draw(
        vocabulary(word("рука", "hand", status=2)),
        facts=facts(notes={"рука": {"case": "Ins", "form": "рукой"}}),
    )
    assert drawn["words"][0]["notes"] == ["Often in the instrumental: рукой"]


# --- corrected lines (targum-internal#290), on Your Phrases ---------------------------

SLIP = {
    "id": 7,
    "wrote": "אני הלך אתמול",
    "recast": "אֲנִי הָלַכְתִּי אֶתְמוֹל",
    "changed": ["הָלַכְתִּי"],
    "why": "Past tense: הָלַכְתִּי, not הָלַךְ.",
    "language": "he",
    "at": 50,
}


def with_phrase(
    stored: dict[str, str], text: str, status: int = 1, at: int = 0, meaning: str = ""
) -> dict[str, str]:
    """`stored` with one phrase kept from a text, at a level on the ladder. The phrase's
    meaning is merged into the words' own meanings store rather than written over it."""
    meanings = json.loads(stored.get("targum:meanings:he:en", "{}"))
    meanings["phrase:p1"] = {"meaning": meaning, "note": "", "at": 0, "seen": 1}
    return {
        **stored,
        "targum:docs": json.dumps({"h1": {"language": "he", "title": "אהבת ציון"}}),
        "targum:picked:h1": json.dumps(
            {"s1": [{"id": "p1", "text": text, "status": status, "at": at}]}
        ),
        "targum:meanings:he:en": json.dumps(meanings, ensure_ascii=False),
    }


def test_the_record_of_corrected_lines_stands_under_your_phrases() -> None:
    """Every line, with the words they did not write marked and the model's reason."""
    drawn = draw(vocabulary(word("ספר", "book", status=2, at=100)), slips=[SLIP], which="phrases")
    assert not drawn["rewrote"]["hidden"]
    row = drawn["rewrote"]["rows"][0]
    assert row["wrote"] == "אני הלך אתמול"
    assert row["changed"] == ["הָלַכְתִּי"], "the word they did not write is marked"
    assert row["why"].startswith("Past tense")
    assert row["known"], "still to go over, so it carries its answer"


def test_a_line_already_known_is_in_the_record_without_an_answer() -> None:
    drawn = draw(
        vocabulary(word("ספר", "book", status=2, at=100)), slips=[SLIP], queue=[], which="phrases"
    )
    assert not drawn["rewrote"]["rows"][0]["known"]


def test_knowing_a_corrected_line_is_said_to_the_account() -> None:
    """The slip lives on the account, so that is where "I know this" goes. The record
    keeps the line; only its answer goes."""
    drawn = draw(
        vocabulary(word("ספר", "book", status=9, at=100)),
        slips=[SLIP],
        which="phrases",
        do=[{"type": "slip", "id": 7}],
    )
    assert drawn["told"] == [{"url": "/slips/7", "body": {"known": True}}]
    assert drawn["rewrote"]["rows"][0]["wrote"] == SLIP["wrote"]
    assert not drawn["rewrote"]["rows"][0]["known"]


def test_a_corrected_line_the_account_refused_gets_its_answer_back() -> None:
    drawn = draw(
        vocabulary(word("ספר", "book", status=9, at=100)),
        slips=[SLIP],
        refuse=True,
        which="phrases",
        do=[{"type": "slip", "id": 7}],
    )
    assert drawn["rewrote"]["rows"][0]["known"]


def test_no_corrected_lines_is_no_heading() -> None:
    drawn = draw(vocabulary(word("ספר", "book", status=2, at=100)), which="phrases")
    assert drawn["rewrote"]["hidden"] and drawn["rewrote"]["rows"] == []


def anki(drawn: dict[str, Any]) -> tuple[dict[str, str], list[list[str]]]:
    """The one saved file, split into its header lines and its notes."""
    assert len(drawn["saved"]) == 1, "one press, one file"
    file = drawn["saved"][0]
    head: dict[str, str] = {}
    notes: list[list[str]] = []
    for line in file["text"].split("\n"):
        if not line:
            continue
        if line.startswith("#"):
            key, _, value = line[1:].partition(":")
            head[key] = value
        else:
            notes.append(line.split("\t"))
    return head, notes


def test_the_anki_export_names_its_deck_and_its_notetype() -> None:
    """Anki 2.1.55 and later reads these five lines, which is the difference between a
    file that imports as a named deck of Basic notes and a file the reader has to
    configure a mapping for before a single card exists."""
    drawn = draw(
        vocabulary(word("ספר", "book", status=2, at=100)),
        do=[{"type": "export", "which": "anki"}],
    )
    head, _ = anki(drawn)
    assert head["separator"] == "tab"
    assert head["notetype"] == "Basic"
    assert head["deck"] == "targum Hebrew", "the language as the reader's page names it"
    assert head["tags column"] == "3"
    assert head["html"] == "false", "a meaning with a < in it reads as <"


def test_an_anki_note_is_the_word_what_it_means_and_where_it_came_from() -> None:
    """Three fields, and the third is tags because Basic has only two. The dictionary
    form joins the back when it is not already the face of the card — a note showing
    ספר and then ספר underneath would be teaching nothing."""
    drawn = draw(
        vocabulary(word("ספר", "books", surface="ספרים", status=3, at=100)),
        do=[{"type": "export", "which": "anki"}],
    )
    _, notes = anki(drawn)
    assert len(notes) == 1
    front, back, tags = notes[0]
    assert front == "ספרים"
    assert "books" in back
    assert "ספר" in back, "the dictionary form, since it is not the front"
    assert tags.split() == ["targum", "targum::he", "targum::level-3"]


def test_the_anki_tag_carries_the_level_as_a_number() -> None:
    """The level names are translated. A tag built from one would put a reader who
    switched the interface to Russian into a second, silently separate deck."""
    drawn = draw(
        vocabulary(word("ספר", "book", status=1, at=100), word("דרך", "road", status=2, at=200)),
        do=[{"type": "export", "which": "anki"}],
    )
    _, notes = anki(drawn)
    levels = sorted(note[2].split()[-1] for note in notes)
    assert levels == ["targum::level-1", "targum::level-2"]


def test_a_reader_s_own_note_travels_with_the_card() -> None:
    """It is the part of the back they wrote, so it is the part they will recognise, so
    it goes before the dictionary form rather than after it."""
    drawn = draw(
        vocabulary(word("ספרר", "book", surface="ספר", status=2, at=100, note="as in a scroll")),
        do=[{"type": "export", "which": "anki"}],
    )
    _, notes = anki(drawn)
    back = notes[0][1]
    assert "as in a scroll" in back
    assert back.index("as in a scroll") < back.index("ספרר")


def test_a_tab_in_a_meaning_does_not_become_a_second_field() -> None:
    """Tabs and newlines are the format itself. A meaning carrying one would have split
    into two fields or two notes, and the reader would have found out by importing a
    deck with a card missing its back."""
    drawn = draw(
        vocabulary(word("ספר", "a book\tor a scroll\nsometimes", status=2, at=100)),
        do=[{"type": "export", "which": "anki"}],
    )
    _, notes = anki(drawn)
    assert len(notes) == 1, "one word, one note"
    assert len(notes[0]) == 3, "one word, three fields"
    assert "a book or a scroll sometimes" in notes[0][1]


def test_the_anki_file_carries_no_byte_order_mark() -> None:
    """The CSV has one so a spreadsheet opens Hebrew. Anki reads UTF-8 and would put the
    mark inside the first field of the first note, where it is invisible and permanent."""
    drawn = draw(
        vocabulary(word("ספר", "book", status=2, at=100)),
        do=[{"type": "export", "which": "anki"}],
    )
    file = drawn["saved"][0]
    assert not file["text"].startswith("﻿")
    assert file["text"].startswith("#separator:tab")
    assert file["name"] == "targum Hebrew words.txt"
    assert file["type"].startswith("text/plain")


def test_the_anki_button_appears_with_the_others_or_not_at_all() -> None:
    """An export is the account's: a file assembled out of whatever is in this browser is
    a subset with no sign that anything is missing. Signed out, none of the three."""
    drawn = draw(vocabulary(word("ספר", "book", status=2, at=100)))
    assert drawn["exports"] == {"words": True, "anki": True, "phrases": True}
    signed = draw(
        vocabulary(word("ספר", "book", status=2, at=100)),
        who={"name": "David", "email": "d@example.com"},
    )
    # Hidden, each of these, and none over an empty list (Your Words QA, 2026-10-20): a
    # reader with no phrases is not offered a CSV of none.
    assert signed["exports"] == {"words": False, "anki": False, "phrases": True}


def test_the_anki_deck_is_what_the_filter_is_showing() -> None:
    """So what you exported is what you were looking at — the same rule as the CSV, and
    the reason both buttons sit in the row with the filter rather than under the table."""
    drawn = draw(
        vocabulary(
            word("ספר", "book", status=2, at=100),
            word("דרך", "road", status=9, at=200),
        ),
        do=[{"type": "export", "which": "anki"}],
    )
    _, notes = anki(drawn)
    assert [note[0] for note in notes] == ["ספר"], "known words are not on screen"


# --- a row's card (2026-09-18) ---------------------------------------------------------


def test_a_word_in_the_fold_opens_its_card() -> None:
    """ "When I click on a word or phrase on any list, I want to be able to open up its
    card, and interact with it." The word, its dictionary form, its meaning and the
    level scale, as the reader's card has them."""
    drawn = draw(
        vocabulary(word("הלך", "walked", status=2, surface="הולך", at=100)),
        do=[{"type": "open", "in": "word-rows", "term": "הולך"}],
    )
    card = drawn["card"]
    assert card is not None and card["role"] == "dialog"
    assert card["head"] == "הולך"
    assert "הלך" in card["form"], "the dictionary form, where it differs"
    assert card["meaning"].startswith("walked")
    assert card["levels"]


def test_a_level_said_on_the_card_is_written_and_the_card_goes() -> None:
    drawn = draw(
        vocabulary(word("ספר", "book", status=2, at=100)),
        do=[{"type": "open", "in": "word-rows", "term": "ספר"}, {"type": "level", "value": 9}],
    )
    assert drawn["ledger"]["ספר"]["status"] == 9
    assert drawn["card"] is None, "said, and put away, as in the reader"
    assert drawn["words"] == [], "and the table is drawn again from the store"


def test_a_row_of_the_word_table_opens_the_same_card() -> None:
    drawn = draw(
        vocabulary(word("ספר", "book", status=2, at=100)),
        do=[{"type": "open", "in": "word-rows", "term": "ספר"}],
    )
    assert drawn["card"]["head"] == "ספר" and drawn["card"]["levels"]


def test_a_kept_phrase_opens_its_card_with_the_text_it_came_from() -> None:
    stored = with_phrase(
        vocabulary(word("ספר", "book", status=9, at=100)), "לב טוב", meaning="a good heart"
    )
    for where in ("phrase-list",):
        drawn = draw(stored, do=[{"type": "open", "in": where, "term": "לב טוב"}])
        card = drawn["card"]
        assert card["head"] == "לב טוב", where
        assert card["meaning"].startswith("a good heart")
        assert card["form"] == "Kept from אהבת ציון"
        assert card["levels"]


def test_a_corrected_line_opens_to_what_it_should_have_been() -> None:
    """The recast first, since that is the thing to learn; what they wrote under it. No
    scale: a sentence has no level."""
    for where in ("rewrote-rows",):
        drawn = draw(
            vocabulary(word("ספר", "book", status=9, at=100)),
            slips=[SLIP],
            which="phrases",
            do=[{"type": "open", "in": where, "term": SLIP["recast"]}],
        )
        card = drawn["card"]
        assert card["head"] == SLIP["recast"], where
        assert SLIP["wrote"] in card["form"]
        assert not card["levels"]


def test_a_word_with_no_meaning_says_so_and_offers_the_field() -> None:
    drawn = draw(
        vocabulary(word("ספר", "", status=2, at=100)),
        do=[{"type": "open", "in": "word-rows", "term": "ספר"}],
    )
    assert drawn["card"]["meaning"] == "No meaning yet. Write your own below."


# -- Your Words, by stage (design.md §12, "Your Words is reached from Your Progress, by
#    stage", 2026-10-09) ---------------------------------------------------------------


def test_the_head_says_what_the_list_adds_up_to_and_counts_each_tab() -> None:
    drawn = draw(
        vocabulary(
            word("ספר", "book", status=9),
            word("דרך", "road", status=2),
            word("עיר", "city", status=1),
        )
    )
    assert drawn["summary"] == "3 on your list · 1 known"
    assert drawn["counts"]["words"] == "3"


def test_the_stages_are_chips_and_the_table_opens_on_what_to_work_on() -> None:
    drawn = draw(vocabulary(word("ספר", "book", status=9), word("דרך", "road", status=2)))
    assert drawn["chips"] == [
        "To work on",
        "New to you",
        "Still learning",
        "Almost known",
        "Known",
        "All",
    ]
    assert drawn["chipOn"] == "To work on"

    known = draw(
        vocabulary(word("ספר", "book", status=9), word("דרך", "road", status=2)),
        do=[{"type": "chip", "stage": "9"}],
    )
    assert known["chipOn"] == "Known"
    assert [row["term"] for row in known["words"]] == ["ספר"]


def test_every_row_carries_the_five_stages_and_a_press_moves_the_word() -> None:
    """Never Known / Learning buttons: the row is the same five-step control the card is
    (vocab.js `steps()`), and a press on it writes the word's stage."""
    drawn = draw(
        vocabulary(word("דרך", "road", status=2)),
        do=[{"type": "stage", "word": "דרך", "value": 3}],
    )
    assert json.loads(drawn["stored"])["דרך"]["status"] == 3
    assert drawn["words"][0]["stage"] == 3


def test_a_browser_just_signed_in_is_not_told_it_has_nothing_before_the_account_answers() -> None:
    """David, 2026-10-10: signed in on a browser that had just been emptied, his account
    looked deleted. The words were on their way; "nothing yet" is said only once the
    account has answered with nothing."""
    who = {"email": "reader@example.com", "reads": ["en"]}
    waiting = draw(which="words", who=who, arriving=True)
    assert not waiting["nothing"], "not while the account is still answering"
    brought = draw(which="words", who=who, brought=True)
    assert not brought["nothing"], "and not when it brought something: the page reloads"
    empty = draw(which="words", who=who)
    # Said once the account answered with nothing, as the empty list itself since Your
    # Words QA (2026-10-20), with the line that says what fills it.
    assert empty["shown"] and not empty["nothing"]
    assert empty["wordsEmpty"].startswith("Nothing yet")
    assert not waiting["shown"], "and not drawn empty while the account is answering"


@pytest.mark.parametrize(
    ("deck", "said"),
    [
        (
            {"state": "ready", "silent": 0},
            "Your deck is ready, with a sound for every word.",
        ),
        (
            {"state": "ready", "silent": 2, "capped": True},
            "Your deck is ready. 2 words have no sound. "
            "You've used this month's sounds for decks, so the rest have none.",
        ),
        (
            {"state": "ready", "silent": 1, "refused": True},
            "Your deck is ready. 1 word has no sound. "
            "We couldn't make new sounds for them just now.",
        ),
        (
            {"state": "ready", "silent": 3, "stopped": True},
            "Your deck is ready. 3 words have no sound. "
            "We stopped at the sounds we'd set aside for this deck, so the rest have none.",
        ),
    ],
)
def test_the_anki_deck_says_why_words_have_no_sound(deck: dict[str, Any], said: str) -> None:
    """targum-internal#496, the page's half (qa on #854): the server's deck is saved as an
    `.apkg`, and the line under the exports says why any word came out silent."""
    drawn = draw(
        # Two saved, one filtered out by the list's opening stage (known): the deck asks
        # for the one on screen only (qa on #868).
        vocabulary(word("ספר", "book", status=2, at=100), word("דרך", "road", status=9, at=90)),
        do=[{"type": "export", "which": "anki"}],
        anki=deck,
    )
    assert [file["type"] for file in drawn["saved"]] == ["application/octet-stream"]
    assert drawn["exportSaid"] == said
    posted = [one["body"] for one in drawn["told"] if one["url"].startswith("/account/anki")]
    assert posted and posted[0]["lemmas"] == ["ספר"], "the words on screen"


# --- known by ear (targum-internal#536) ------------------------------------------------
#
# design.md §12, "A word can be known by ear, and only the reader says so" (2026-11-14):
# Your Words counts both, filters by ear, and carries the toggle under each row's stages.


def _eared() -> dict[str, str]:
    return vocabulary(
        word("ספר", "book", status=9, at=100, ear=1),
        word("דרך", "road", status=2, at=200),
        word("שמע", "hear", status=None, at=0, ear=1),
        word("עיר", "city", status=9, at=300),
    )


def test_the_head_counts_known_and_known_by_ear_and_says_nothing_new_before_one() -> None:
    """The ear count goes on the end of the head line, once there is one (design's §14
    pass on #1243): a second counts line under the tabs said "known" twice."""
    drawn = draw(_eared())
    # The word known by ear alone is on no list: the head's other figures are the
    # reading ones, and the ear count is its own.
    assert drawn["summary"] == "3 on your list · 2 known · 2 known by ear"
    assert draw(vocabulary(word("ספר", "book", status=9)))["summary"] == "1 on your list · 1 known"


TIP = "Know a word when you hear it but not when you read it? Open the word and press Known by ear."


def test_your_words_says_how_to_mark_a_word_known_by_ear_until_one_is() -> None:
    """David, 2026-11-18: the tip moved here from Your Progress, a quiet note under the
    head while no word is known by ear, and gone once one is, when the head counts it."""
    assert draw(vocabulary(word("ספר", "book", status=9)))["earTip"] == TIP
    assert draw(_eared())["earTip"] == ""
    one = vocabulary(word("ספר", "book", status=9, ear=1), word("דרך", "road", status=2))
    assert draw(one)["earTip"] == ""
    # The first press takes it away without a reload.
    pressed = draw(
        vocabulary(word("דרך", "road", status=2)), filter="all", do=[{"type": "ear", "word": "דרך"}]
    )
    assert pressed["earTip"] == ""


def test_russian_says_the_known_by_ear_tip_with_the_buttons_own_name() -> None:
    from targum import strings

    russian = strings.catalogue("ru")
    keys = {key: text for key, text in russian.items() if key.startswith(("lists.", "vocab."))}
    drawn = draw(
        vocabulary(word("ספר", "book", status=9)), strings={"strings": keys, "language": "ru"}
    )
    assert drawn["earTip"] == (
        "Узнаёте слово на слух, но не на письме? Откройте его карточку и нажмите «Знаю на слух»."
    )
    assert russian["vocab.ear"] == "Знаю на слух"


def test_known_by_ear_is_a_filter_across_the_stages() -> None:
    drawn = draw(_eared(), do=[{"type": "chip", "stage": "all"}, {"type": "chip", "stage": "ear"}])
    assert drawn["chips"][-1] == "Known by ear"
    assert sorted(row["term"] for row in drawn["words"]) == ["ספר", "שמע"]
    known = draw(_eared(), do=[{"type": "chip", "stage": "9"}, {"type": "chip", "stage": "ear"}])
    assert [row["term"] for row in known["words"]] == ["ספר"], "known both ways"
    # No word known by ear yet, no chip.
    assert "Known by ear" not in draw(vocabulary(word("ספר", "book", status=9)))["chips"]


def test_progress_opens_the_list_with_the_filter_on() -> None:
    drawn = draw(_eared(), locationSearch="?ear=1")
    assert drawn["chipOn"] in {"All", "Known by ear"}
    assert sorted(row["term"] for row in drawn["words"]) == ["ספר", "שמע"]


def test_a_word_known_by_ear_alone_says_not_marked_and_has_no_stage_lit() -> None:
    drawn = draw(_eared(), filter="all")
    row = next(one for one in drawn["words"] if one["term"] == "שמע")
    assert row["status"] == "Not marked"
    assert row["stage"] is None
    assert row["ear"] == "true"


def test_the_by_ear_column_writes_the_mark_alone_and_a_second_press_takes_it_back() -> None:
    drawn = draw(_eared(), filter="all", do=[{"type": "ear", "word": "דרך"}])
    assert drawn["ledger"]["דרך"]["ear"] == 1
    assert drawn["ledger"]["דרך"]["status"] == 2, "the stage never moves"
    back = draw(_eared(), filter="all", do=[{"type": "ear", "word": "ספר"}])
    assert "ear" not in back["ledger"]["ספר"] and back["ledger"]["ספר"]["status"] == 9
    gone = draw(_eared(), filter="all", do=[{"type": "ear", "word": "שמע"}])
    assert "שמע" not in gone["ledger"], "a word with no stage and no ear mark is no record"


def test_a_stage_press_leaves_the_ear_mark_alone() -> None:
    drawn = draw(_eared(), filter="all", do=[{"type": "stage", "word": "ספר", "value": 2}])
    assert drawn["ledger"]["ספר"]["status"] == 2 and drawn["ledger"]["ספר"]["ear"] == 1


def test_a_stage_given_to_a_word_known_by_ear_alone_saves_it() -> None:
    drawn = draw(_eared(), filter="all", do=[{"type": "stage", "word": "שמע", "value": 1}])
    word_ = drawn["ledger"]["שמע"]
    assert word_["status"] == 1 and word_["ear"] == 1 and word_["at"] > 0


def test_the_word_card_carries_the_toggle_and_a_phrase_card_does_not() -> None:
    drawn = draw(_eared(), filter="all", do=[{"type": "open", "in": "word-rows", "term": "ספר"}])
    assert drawn["card"]["ear"] == "true"
    pressed = draw(
        _eared(),
        filter="all",
        do=[{"type": "open", "in": "word-rows", "term": "דרך"}, {"type": "card-ear"}],
    )
    assert pressed["ledger"]["דרך"]["ear"] == 1
    assert pressed["card"] is not None, "the card stays open"
    stored = with_phrase(vocabulary(word("ספר", "book", status=9, at=100)), "לב טוב")
    phrase = draw(stored, do=[{"type": "open", "in": "phrase-list", "term": "לב טוב"}])
    assert phrase["card"]["levels"] and phrase["card"]["ear"] is None


def test_practise_these_carries_the_toggle_under_its_stage() -> None:
    stored = vocabulary(word("מודע", "kinsman", status=2, ear=1))
    drawn = draw(
        stored, facts=facts(met={"מודע": 3}, practise=[line("מודע", "מוֹדַע", "מוֹדַע לְאִישָׁהּ")])
    )
    assert drawn["practise"]["ear"] == "true"


def test_the_anki_text_deck_tags_by_ear_and_never_writes_level_null() -> None:
    drawn = draw(_eared(), filter="all", do=[{"type": "export", "which": "anki"}])
    _, notes = anki(drawn)
    tags = {note[0]: note[2].split() for note in notes}
    assert tags["ספר"] == ["targum", "targum::he", "targum::level-9", "targum::ear"]
    assert tags["שמע"] == ["targum", "targum::he", "targum::ear"]
    assert tags["דרך"] == ["targum", "targum::he", "targum::level-2"]


def test_the_csv_has_a_known_by_ear_column() -> None:
    drawn = draw(_eared(), filter="all", do=[{"type": "export", "which": "words"}])
    text = next(file["text"] for file in drawn["saved"] if "csv" in file["type"])
    rows = [line_.split(",") for line_ in text.lstrip("﻿").splitlines()]
    assert rows[0][-1] == "known by ear"
    by_word = {row[0]: row for row in rows[1:]}
    assert by_word["ספר"][-1] == "yes" and by_word["דרך"][-1] == ""
    assert by_word["שמע"][-1] == "yes"


def test_the_phrases_tab_counts_the_corrected_lines_it_shows() -> None:
    """targum-internal#716, P2 20: the tab said 0 over a list of three corrections. It
    counts what the phrases list shows, saved phrases and this language's corrections,
    on both pages."""
    other = {**SLIP, "id": 8, "language": "ru"}
    for which in ("phrases", "words"):
        drawn = draw(
            vocabulary(word("ספר", "book", status=2, at=100)),
            slips=[SLIP, {**SLIP, "id": 9}, other],
            which=which,
        )
        assert drawn["counts"]["phrases"] == "2", which
    kept = with_phrase(vocabulary(word("ספר", "book", status=2, at=100)), "בית ספר")
    drawn = draw(kept, slips=[SLIP], which="phrases")
    assert drawn["counts"]["phrases"] == "2"
    assert draw(kept, which="phrases")["counts"]["phrases"] == "1"


def test_a_saved_word_shows_what_it_came_with_after_it() -> None:
    """A verb with the preposition it took where it was saved, a noun with its gender,
    and a word with neither as it always was (targum-internal#782)."""
    drawn = draw(
        vocabulary(
            word("חיכה", "wait", status=2, frame="Takes=ל"),
            word("דיבר", "speak", status=2, frame="Takes=עם,על"),
            word("שולחן", "table", status=2, frame="Gender=Masc"),
            word("ספר", "book", status=2),
        )
    )
    shown = {row["term"]: row["frame"] for row in drawn["words"]}
    assert shown == {"חיכה": "ל־", "דיבר": "עם · על", "שולחן": "(m)", "ספר": ""}


ONE_NEW = [
    {
        "id": 1,
        "text": "אני מחכה לאוטובוס",
        "said": "I'm waiting for the bus.",
        "by": "fekundulo",
        "link": "https://tatoeba.org/sentences/show/1",
    }
]


def test_a_word_card_shows_sentences_where_it_is_the_one_new_word() -> None:
    """Tatoeba sentences the account picked, each with its gloss and its credit, on the
    card of a word still being learned (targum-internal#783)."""
    drawn = draw(
        vocabulary(word("אוטובוס", "bus", status=2, at=100)),
        facts={"signedIn": True},
        oneNew=ONE_NEW,
        do=[{"type": "open", "in": "word-rows", "term": "אוטובוס"}],
    )
    assert drawn["card"]["oneNew"] == [
        {
            "text": "אני מחכה לאוטובוס",
            "said": "I'm waiting for the bus.",
            "credit": "Tatoeba, by fekundulo",
            "link": "https://tatoeba.org/sentences/show/1",
        }
    ]
    asked = [url for url in drawn["asked"] if url.startswith("/account/word/sentences")]
    assert asked and "lemma=%D7%90%D7%95%D7%98%D7%95%D7%91%D7%95%D7%A1" in asked[0]


def test_no_sentences_are_asked_for_signed_out_or_drawn_when_there_are_none() -> None:
    signed_out = draw(
        vocabulary(word("אוטובוס", "bus", status=2, at=100)),
        oneNew=ONE_NEW,
        do=[{"type": "open", "in": "word-rows", "term": "אוטובוס"}],
    )
    assert signed_out["card"]["oneNew"] == []
    assert not [url for url in signed_out["asked"] if "/account/word/sentences" in url]
    none = draw(
        vocabulary(word("אוטובוס", "bus", status=2, at=100)),
        facts={"signedIn": True},
        do=[{"type": "open", "in": "word-rows", "term": "אוטובוס"}],
    )
    assert none["card"]["oneNew"] == []
