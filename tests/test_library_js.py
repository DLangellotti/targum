"""The library page's script, run rather than read.

Every other test of the reader's JavaScript checks that a line of source exists. That
caught nothing twice: two shipped bugs lived in this code, and a third — searching for
"herzl" matching nothing, because every title and byline in the catalogue is in Hebrew —
was found by running it. This runs it.

The harness is a stub document in `tests/js/`, not a browser. It cannot see a layout, a
style or an event, so nothing here asserts about appearance; what it asserts is what the
page decided: which rows, in which order, with which columns and which controls. That is
where the bugs were.

The catalogue comes from the package rather than a fixture, so the data these assertions
run against is the data a reader gets.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

HERE = Path(__file__).resolve().parent
HARNESS = HERE / "js" / "library.js"
ASSETS = HERE.parent / "src/targum/render/assets"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def shelf(entry_id: str, name: str, **extra: Any) -> dict[str, Any]:
    """A reader's own copy of a text, as `/readers` describes one."""
    row = {
        "name": name,
        "title": name,
        "language": "he",
        "document": "h",
        "words": 1000,
        "minutes": 8,
        "kind": "prose",
        "register": "modern",
        "difficulty": 20,
        "entry": entry_id,
        "drawn": False,
        "sections": 1,
        "chapters": [],
        "readyChapters": 0,
        "built": 0,
    }
    row.update(extra)
    return row


def draw(tmp_path: Path, **payload: Any) -> dict[str, Any]:
    """The page as a reader gets it, drawn as the **table**.

    The library is browsed as cards since 2026-09-17 (design.md §12) and the table is one
    press away. Almost everything asserted here is about a column — the kind, the
    register, the length, the two shares — and a column is a thing only the table has, so
    these ask for the table by name rather than testing a shape the page no longer opens
    in. What the cards draw is asserted by `browse()`, and which of the two a reader gets
    is asserted on its own.

    A first visit is the exception: there is no remembered view to carry the shape, which
    is the whole meaning of `firstVisit`, so those tests get the cards and say so.
    """
    from targum.catalogue import CATALOGUE, collections

    if not payload.get("firstVisit"):
        views = payload.setdefault("views", {}) if "views" in payload else None
        if views is not None:
            for one in views.values():
                one.setdefault("shape", "list")
        else:
            payload.setdefault("view", {}).setdefault("shape", "list")
    payload.setdefault("catalogue", [entry.state() for entry in CATALOGUE])
    # The real collections, for the same reason the catalogue is real: a fixture of them
    # would be a second copy of the thing under test.
    payload.setdefault("collections", [group.state() for group in collections()])
    payload.setdefault("readers", [])
    # Most of these tests are about what a row shows, not about which rows are folded
    # away. `unfolded` opens every collection, so each text is a row again and the
    # assertion is the one it always was.
    if payload.pop("unfolded", False):
        payload["opened"] = {group["id"]: True for group in payload["collections"]}
    where = tmp_path / "payload.json"
    where.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(
        ["node", str(HARNESS), str(where)], capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_every_hebrew_text_is_counted_whether_or_not_it_has_a_row(tmp_path: Path) -> None:
    """The tally counts texts; the list draws rows, and a collection is one row over many.

    It used to be able to assert both with one number. Once the shelf folded, "36 of 352"
    would have been counting two different things in one sentence and both of them true.
    """
    from targum.catalogue import CATALOGUE

    drawn = draw(tmp_path)

    hebrew = [entry for entry in CATALOGUE if entry.language.startswith("he")]
    assert drawn["tally"] == f"{len(hebrew)} texts · easiest first"
    assert len(drawn["rows"]) < len(hebrew), "the shelf is folded"
    assert drawn["columns"] == ["Text", "Length", "% known ↓"]


def test_the_page_says_its_words_in_the_readers_language(tmp_path: Path) -> None:
    """A Russian reader's library says Russian, down to the plural the count takes, and
    a word the catalogue has not filled is said in English rather than as its key
    (targum-internal#184)."""
    from targum.catalogue import CATALOGUE

    hebrew = len([entry for entry in CATALOGUE if entry.language.startswith("he")])
    drawn = draw(
        tmp_path,
        strings={
            "language": "ru",
            "strings": {
                "library.column.title": "Текст",
                "library.tally.all.one": "{n} текст",
                "library.tally.all.few": "{n} текста",
                "library.tally.all.many": "{n} текстов",
                "library.tally.all.other": "{n} текста",
            },
        },
    )
    assert drawn["columns"][:2] == ["Текст", "Length"]
    form = {"one": "текст", "few": "текста", "many": "текстов", "other": "текста"}
    last, tens = hebrew % 10, hebrew % 100
    rule = (
        "one"
        if last == 1 and tens != 11
        else "few"
        if 2 <= last <= 4 and not 12 <= tens <= 14
        else "many"
    )
    assert drawn["tally"] == f"{hebrew} {form[rule]} · easiest first"


# -- collections --------------------------------------------------------------


def test_a_collection_is_one_row_until_it_is_opened(tmp_path: Path) -> None:
    """The reason any of this exists: thirteen rows of `הלכות …` is not a shelf a reader
    can see past, and the Mishnah would be sixty-three of them."""
    shut = draw(tmp_path)
    folded = next(row for row in shut["rows"] if row["group"] == "tanakh")
    assert folded["title"] == "תנ״ך"
    assert folded["meta"] == "6 texts"
    assert folded["expanded"] == "false"
    assert not any(row["title"] == "רות" for row in shut["rows"])

    open_ = draw(tmp_path, opened={"tanakh": True})
    assert next(row for row in open_["rows"] if row["group"] == "tanakh")["expanded"] == "true"
    inside = [row for row in open_["rows"] if row["member"]]
    assert {"רות", "אסתר"} <= {row["title"] for row in inside}


def test_an_ordered_collection_keeps_its_own_order(tmp_path: Path) -> None:
    """A work read front to back does not rearrange itself under a column sort:
    Deuteronomy above Genesis because it measures easier is not a Torah."""
    for direction in (1, -1):
        drawn = draw(
            tmp_path,
            view={"sort": "minutes", "dir": direction},
            opened={"tanakh": True},
        )
        inside = [row["title"] for row in drawn["rows"] if row["member"]]
        assert inside == ["בראשית", "רות", "אסתר", "קהלת", "איוב", "תהילים"]


def test_the_portions_keep_the_order_of_the_year_under_every_sort(tmp_path: Path) -> None:
    """Fifty-four rows in one ordered collection, בראשית to וזאת הברכה whatever column
    the page is sorted on — and a title sort would otherwise put פרשה 10 before פרשה 2
    (targum-internal #145)."""
    ids = [f"parasha-p{n:02d}" for n in range(1, 55)]
    titles = [f"פרשה {n}" for n in range(1, 55)]
    catalogue = [
        {
            "id": entry_id,
            "title": title,
            "english": entry_id,
            "author": "בראשית",
            "language": "he",
            "source": f"sefaria:{entry_id}",
            "blurb": "",
            "words": 0,
            "minutes": (n * 13) % 40,
            "kind": "prose",
            "register": "biblical",
            "difficulty": (n * 7) % 50,
            "spoken": False,
            "tags": ["tanakh"],
            "translations": [],
        }
        for n, (entry_id, title) in enumerate(zip(ids, titles, strict=True), start=1)
    ]
    # A text outside the collection, because a list that is *only* one collection is
    # drawn as that collection — and the real shelf has four hundred others.
    catalogue.append({**catalogue[0], "id": "ruth", "title": "רות", "english": "Ruth"})
    group = {
        "id": "torah-portions",
        "title": "פרשות השבוע",
        "english": "The Torah, by portion",
        "blurb": "",
        "members": ids,
        "ordered": True,
    }
    for sort in ("title", "minutes", "difficulty"):
        for direction in (1, -1):
            drawn = draw(
                tmp_path,
                catalogue=catalogue,
                collections=[group],
                view={"sort": sort, "dir": direction},
                opened={"torah-portions": True},
            )
            inside = [row["title"] for row in drawn["rows"] if row["member"]]
            assert inside == titles, (sort, direction)
    shut = draw(tmp_path, catalogue=catalogue, collections=[group])
    assert [row["title"] for row in shut["rows"]] == ["רות", "פרשות השבוע"], (
        "one row, not fifty-four"
    )


def test_an_author_shelf_takes_the_readers_sort(tmp_path: Path) -> None:
    """The order a shelf of stories is in is the order somebody typed them in, and the
    reader's own question is the better one."""
    down = draw(tmp_path, view={"sort": "minutes", "dir": -1}, opened={"by-herzl": True})
    up = draw(tmp_path, view={"sort": "minutes", "dir": 1}, opened={"by-herzl": True})
    longest = [row["title"] for row in down["rows"] if row["member"]]
    shortest = [row["title"] for row in up["rows"] if row["member"]]
    assert longest == list(reversed(shortest))
    assert longest[0] == "תל־אביב", "sixty thousand words against twenty-five"


def test_a_list_that_is_one_collection_is_that_collection(tmp_path: Path) -> None:
    """Picking the Scenes chip and being shown a single row saying "Scenes · 100 texts"
    is the filter answering a question with the question."""
    drawn = draw(tmp_path, view={"kind": "dialogue"})
    assert not any(row["group"] for row in drawn["rows"])
    assert len(drawn["rows"]) == 4


def test_being_sent_to_a_text_opens_the_collection_holding_it(tmp_path: Path) -> None:
    """Opening one shelf is a smaller thing to do to a reader's page than lifting every
    filter they set, so it is tried first."""
    drawn = draw(tmp_path, hash="#ruth")
    assert drawn["pointed"] == ["רות"]


def test_a_collection_carries_what_its_texts_agree_on(tmp_path: Path) -> None:
    drawn = draw(tmp_path)
    tanakh = next(row for row in drawn["rows"] if row["group"] == "tanakh")
    assert tanakh["meta"] == "6 texts", "narrative and poetry agree about no kind"
    scenes = next(row for row in drawn["rows"] if row["group"] and row["title"] == "סצנות")
    assert scenes["meta"].startswith("Conversation · "), "dialogues agree, and say so"


def test_a_collection_is_as_long_as_its_texts_together(tmp_path: Path) -> None:
    """A row that says how much there is, so a reader can tell a shelf from a text."""
    drawn = draw(tmp_path)
    herzl = next(row for row in drawn["rows"] if row["group"] == "by-herzl")
    assert herzl["length"] == "85,000 words", "its texts' words, added up"


def test_a_row_carries_what_the_filters_sort_on(tmp_path: Path) -> None:
    """Whatever a row shows has to be the same vocabulary the catalogue is written in,
    or the filters and the rows are describing different things."""
    row = next(r for r in draw(tmp_path, unfolded=True)["rows"] if r["title"] == "תהילים")

    # Psalms stands with the Tanakh, not apart from it under Poetry (beta review AS-04,
    # 2026-11-03): the row says its shelf.
    assert row["meta"].startswith("Tanakh")
    assert row["kind"] == "Tanakh", "said again beside the length on a phone"
    assert row["length"].endswith("words"), "a text's length is its words (board SeeAllDesk)"
    assert row["known"] == "Not measured yet", "nothing measured is not 0%"


@pytest.mark.parametrize(
    ("view", "expected"),
    [
        ({"kind": "novel"}, {"ספר הקבצנים", "תל־אביב"}),
        ({"kind": "document"}, {"מגילת העצמאות", "הכרזת העצמאות של ארצות הברית"}),
    ],
)
def test_a_filter_narrows_to_what_it_says(
    tmp_path: Path, view: dict[str, str], expected: set[str]
) -> None:
    drawn = draw(tmp_path, view=view)
    assert {row["title"] for row in drawn["rows"]} == expected


def test_nothing_matching_says_so(tmp_path: Path) -> None:
    drawn = draw(tmp_path, view={"kind": "play", "register": "biblical"})
    assert drawn["rows"] == []
    assert drawn["empty"] == "Nothing here matches that. Try another search or fewer filters."


def test_shortest_first_is_shortest_first(tmp_path: Path) -> None:
    from targum.catalogue import CATALOGUE

    drawn = draw(tmp_path, view={"sort": "minutes", "dir": 1}, unfolded=True)
    titles = [row["title"] for row in drawn["rows"]]

    minutes = {entry.title: entry.minutes for entry in CATALOGUE}
    # Texts only, and only the ones the sort acts on: a collection is a row too, its
    # length is its members' added up, and inside it they keep their own order.
    titles = [row["title"] for row in drawn["rows"] if not row["group"] and not row["member"]]
    lengths = [minutes[title] for title in titles]
    assert lengths == sorted(lengths), "shortest first"
    # The shortest text in the catalogue is a twenty-word scene, and the scenes are one
    # row now. What leads the list is the shortest *row*, which may be a whole shelf.
    shortest = min(
        (entry for entry in CATALOGUE if entry.language.startswith("he")),
        key=lambda entry: entry.minutes,
    )
    assert shortest.title not in titles, "it is inside a collection"


def test_the_library_is_the_catalogue_and_nothing_else(tmp_path: Path) -> None:
    """Yours are on Your targums (design.md §12, "Yours and everyone's", 2026-09-25).
    The Library had a second tab, Your uploads, and the same texts were in both places,
    drawn two ways. A text you built from the catalogue is still its catalogue row."""
    both = [shelf("psalms", "תהילים-he"), shelf("", "my-article-he")]

    catalogue = {row["title"] for row in draw(tmp_path, readers=both, unfolded=True)["rows"]}
    assert "תהילים" in catalogue
    assert "my-article-he" not in catalogue, "an upload is not in the catalogue"

    # A view stored on the tab that is gone is on All texts.
    old = draw(tmp_path, readers=both, view={"where": "mine"}, unfolded=True)["rows"]
    assert "my-article-he" not in {row["title"] for row in old}
    assert "תהילים" in {row["title"] for row in old}


def test_a_view_stored_on_your_uploads_keeps_its_band_on_all_texts(tmp_path: Path) -> None:
    """Your uploads never had a band. The tab is gone, and the view it left behind is
    All texts, which does (2026-09-25)."""
    drawn = draw(tmp_path, view={"where": "mine", "fit": "now"})
    assert drawn["fitOn"] == "Read it now"


def test_a_text_you_have_opens_and_one_you_do_not_is_a_button(tmp_path: Path) -> None:
    """A link goes straight to the reader; a button is pressed, and pressing it spends."""
    drawn = draw(tmp_path, readers=[shelf("psalms", "תהילים-he")], unfolded=True)
    rows = {row["title"]: row for row in drawn["rows"]}

    assert rows["תהילים"]["opens"] == "a"
    assert rows["איוב"]["opens"] == "button"


def test_an_empty_filter_says_so(tmp_path: Path) -> None:
    filtered = draw(tmp_path, view={"kind": "play", "register": "biblical"})
    assert filtered["empty"] == "Nothing here matches that. Try another search or fewer filters."


def test_drawing_a_cover_is_offered_only_where_it_could_work(tmp_path: Path) -> None:
    """Three things have to hold: the server has a key, the text is on the shelf, and it
    has no cover yet. A page that offers what the server cannot do is worse than one that
    offers nothing."""
    on_shelf = [shelf("psalms", "תהילים-he")]

    assert draw(tmp_path, readers=on_shelf, covers=True, unfolded=True)["rows"]
    offered = {
        row["title"]: row["draws"]
        for row in draw(tmp_path, readers=on_shelf, covers=True, unfolded=True)["rows"]
    }
    assert offered["תהילים"] == "Draw cover"
    assert offered["איוב"] == "", "not on the shelf, so there is nothing to draw for"

    without = {
        row["title"]: row["draws"]
        for row in draw(tmp_path, readers=on_shelf, covers=False, unfolded=True)["rows"]
    }
    assert without["תהילים"] == "", "no key on the server, so nothing is offered"

    drawn_already = [shelf("psalms", "תהילים-he", drawn=True)]
    already = {
        row["title"]: row["draws"]
        for row in draw(tmp_path, readers=drawn_already, covers=True, unfolded=True)["rows"]
    }
    assert already["תהילים"] == "", "it already has one"


def test_the_list_opens_on_what_a_learner_can_read_now(tmp_path: Path) -> None:
    """The default sort used to be access, which ordered forty texts by who may read them
    — a fact about permission, not about whether this reader stands a chance. Somebody
    learning Hebrew is asking which of these they can read, so the list answers that
    first and the easiest one is at the top."""
    from targum.catalogue import CATALOGUE

    drawn = draw(tmp_path, unfolded=True)
    # The rows the sort actually acts on. A collection's members follow their own order
    # inside it, so the list as drawn interleaves two orders — see `within()`. With no
    # words marked, "% known, high to low" is the texts' own words standing in.
    hard = {entry.title: entry.difficulty for entry in CATALOGUE}
    loose = [row["title"] for row in drawn["rows"] if not row["member"] and not row["group"]]
    measured = [hard[title] for title in loose if hard[title] > 0]
    assert measured == sorted(measured), "easiest first"
    assert drawn["tally"].endswith("easiest first")


def test_the_hardest_column_says_what_it_counts(tmp_path: Path) -> None:
    """ "Looked up" is what the measurement is called, and "Hard words" was what it was
    called until the boards named it Level (design.md §12, "A text is named in everyday
    words", 2026-10-09): words rare in the language, not words new to this reader."""
    columns = draw(tmp_path)["columns"]
    # The board's three (SeeAllDesk); the sorted one carries its arrow.
    assert columns == ["Text", "Length", "% known ↓"], columns
    assert not any(name.startswith("Hard words") for name in columns), columns
    assert not any(name.startswith("Looked up") for name in columns), columns


def test_only_the_kinds_that_are_actually_there_are_offered(tmp_path: Path) -> None:
    """Seven chips where three of them find nothing is seven things to try and four dead
    ends — and one of the dead ends was "Documents", which nobody browses by. What is
    offered is what the rest of the filters leave standing."""
    from targum.catalogue import CATALOGUE

    kinds = draw(tmp_path)["kinds"]
    there = {entry.shelf for entry in CATALOGUE if entry.language.startswith("he")}
    assert len(kinds) == len(there) + 1, "All, and one a kind on the shelf"
    # Dialogues first — where a reader with no words starts — then the biggest ones.
    assert kinds[:4] == ["All", "Conversations", "Stories", "News"]
    assert "Plays" not in kinds or "play" in there


def test_a_kind_is_called_what_a_reader_would_call_it(tmp_path: Path) -> None:
    """ "Prose" is the catalogue's word for the narrative books of the Tanakh. Beside
    "Novels" and "Stories", which are also prose, it says nothing to anybody. And a row
    names one text, so its kind is singular: the plural is a shelf's name, and on a row
    "Talks · 1 min" read as the catalogue's id (design review, 2026-10-09)."""
    rows = draw(tmp_path, unfolded=True)["rows"]
    genesis = next(row for row in rows if row["title"] == "בראשית")
    # The boards' word, not the catalogue's (design.md §12, 2026-10-09).
    assert genesis["kind"] == "Tanakh", "not bare Narrative beside Novels and Stories"
    kinds = {row["kind"] for row in rows}
    assert "News" in kinds and "Conversation" in kinds
    assert not kinds & {
        "Prose",
        "Articles",
        "Scenes",
        "Talks",
        "Documents",
        "Bible narrative",
        "Bible story",
    }


def test_choosing_a_kind_does_not_hide_the_other_kinds(tmp_path: Path) -> None:
    """The row of chips is computed with its own filter lifted. Without that, choosing
    Stories would leave "All" and "Stories" and no way back to anything else."""
    chosen = draw(tmp_path, view={"kind": "story"})["kinds"]
    assert "News" in chosen and "Novels" in chosen


def test_a_row_keeps_the_cell_a_build_narrates_itself_in(tmp_path: Path) -> None:
    """`build()` writes "We're getting it ready…", then "We're lining it up…", then the
    progress into a `.row-state` cell. When the Public/Private word moved out of the rows
    and into the two tabs, that cell went with it and pressing any unbuilt row threw on a
    null."""
    row = draw(tmp_path)["rows"][0]
    assert row["state"] == "", "empty until there is something to say"

    source = (ASSETS / "library.js").read_text(encoding="utf-8")
    assert 'el("span", "row-state")' in source
    assert 'open.querySelector(".row-state")' in source, "and the build still looks for it"


def test_being_sent_to_a_text_lifts_a_filter_that_would_hide_it(tmp_path: Path) -> None:
    """Learn links here with the id in the hash, and the filters are remembered between
    visits. A reader who last narrowed the catalogue to poetry and is then sent to a
    document arrived at the top of a list the suggestion was not in, with nothing on the
    page to say why. Being sent is a stronger claim than a filter set on an earlier visit.
    """
    from targum.catalogue import CATALOGUE

    wanted = next(
        entry
        for entry in CATALOGUE
        if entry.language.startswith("he") and entry.kind.value != "poetry"
    )

    hidden = draw(tmp_path, view={"kind": "poetry"})
    assert wanted.title not in {row["title"] for row in hidden["rows"]}, (
        "the filter has to hide it, or this proves nothing"
    )

    sent = draw(tmp_path, view={"kind": "poetry"}, hash="#" + wanted.id)
    assert wanted.title in {row["title"] for row in sent["rows"]}
    assert sent["pointed"] == [wanted.title]


def test_a_filter_still_holds_when_nobody_was_sent(tmp_path: Path) -> None:
    """The lift is for an arrival with a hash and nothing else: a reader who set a filter
    themselves and came back to it should find it where they left it."""
    drawn = draw(tmp_path, view={"kind": "tanakh"})
    assert drawn["rows"], "the Tanakh should match something"
    assert all(row["kind"] == "Tanakh" for row in drawn["rows"])
    assert drawn["pointed"] == []


def test_a_text_on_the_shelf_says_how_much_of_it_is_yours(tmp_path: Path) -> None:
    """Plain words for a text you have no history against; your own share once you do.
    "Beginners cannot understand library listings" — a percentage of an abstract
    measurement is not something a beginner can act on."""
    drawn = draw(tmp_path, readers=[shelf("esther", "אסתר", known=0.82)], unfolded=True)
    by_title = {row["title"]: row for row in drawn["rows"]}
    assert by_title["אסתר"]["known"] == "82% known"
    assert by_title["אסתר"]["meter"], "over a bar (board SeeAllDesk)"
    others = {
        row["known"] for title, row in by_title.items() if title != "אסתר" and not row["group"]
    }
    assert others == {"Not measured yet"}, "and nothing is claimed for a text never measured"


def vocabulary(*lemmas: str) -> dict[str, str]:
    """A store with those words marked known, the shape the reader writes."""
    kept = {lemma: {"surface": lemma, "status": 9, "band": "moderate", "at": 0} for lemma in lemmas}
    return {"targum:vocab:he": json.dumps(kept, ensure_ascii=False)}


def test_a_long_text_nobody_measured_is_not_the_easiest(tmp_path: Path) -> None:
    """Rashi on Genesis is forty thousand words of medieval commentary and its row carries
    difficulty 0 because nobody measured it. It read "0% hard words" and stood first
    under Easiest (found 2026-09-27). It reads "—" and sorts last, in either direction."""
    from targum.catalogue import CATALOGUE

    catalogue = [entry.state() for entry in CATALOGUE]
    rashi = dict(next(row for row in catalogue if row["language"] == "he"))
    rashi.update(id="rashi-genesis", title='רש"י על בראשית', english="Rashi on Genesis")
    rashi.update(words=41636, difficulty=0, register="medieval", kind="prose", tags=["tanakh"])
    catalogue.append(rashi)
    collections = [{"id": "x", "title": "x", "english": "x", "members": []}]
    easiest = draw(
        tmp_path, view={"sort": "known", "dir": -1}, catalogue=catalogue, collections=collections
    )
    hardest = draw(
        tmp_path, view={"sort": "known", "dir": 1}, catalogue=catalogue, collections=collections
    )
    for drawn in (easiest, hardest):
        titles = [row["title"] for row in drawn["rows"]]
        assert titles[-1] == 'רש"י על בראשית', "unmeasured rows are at the end"
        assert drawn["rows"][-1]["known"] == "Not measured yet"


def test_a_first_visit_lands_on_the_shelves_with_the_first_scene_first(tmp_path: Path) -> None:
    """It used to open the list on the Scenes, with "Start at 1" over every control. The
    Library lands on its shelves since 2026-10-09 (design.md §12), and the same answer is
    the first card of Read it now: the next scene, saying Start here — one card for the
    whole collection, because a shelf of a hundred scenes is a shelf of one thing."""
    drawn = draw(tmp_path, firstVisit=True, shelves=True, shared=SCENES)
    assert drawn["shelving"] is True
    assert drawn["rows"] == [], "the list waits behind See all"
    # Hebrew's Start here shelf leads (design.md §12, 2026-10-27): tests below.
    assert drawn["shelves"][0]["band"] == "start"
    now = drawn["shelves"][1]
    assert now["band"] == "now"
    assert now["cards"][0]["title"] == "נעים מאוד"
    assert now["cards"][0]["chip"] == "Start here"
    # Its kind and length, never its scene number (design.md §12, 2026-10-09).
    assert now["cards"][0]["kind"] == "Conversation · 1 min"
    scenes = [card for card in now["cards"] if card["id"].startswith("scene-")]
    assert len(scenes) == 1


def test_a_remembered_view_does_not_keep_the_reader_off_the_shelves(tmp_path: Path) -> None:
    """A search or the Beit Midrash left open last time is not where the Library opens:
    each has its address, and the Library is its shelves."""
    drawn = draw(tmp_path, shelves=True, view={"find": "ruth", "where": "midrash"})
    assert drawn["shelving"] is True
    assert drawn["find"] == ""
    assert [door["id"] for door in drawn["kindDoors"]][-1] == "midrash"


def test_under_the_scenes_chip_the_list_is_in_scene_order(tmp_path: Path) -> None:
    """Their measured shares are noise at twenty words — scene 18 scores lower than
    scene 1 — and a numbered sequence has one order whatever column was last sorted."""
    drawn = draw(tmp_path, view={"kind": "dialogue", "sort": "difficulty", "dir": 1})
    assert [row["title"] for row in drawn["rows"]] == [
        "נעים מאוד",
        "בבית קפה",
        "איפה הרחוב",
        "שני קפה",
    ]
    by_minutes = draw(tmp_path, view={"kind": "dialogue", "sort": "minutes", "dir": -1})
    assert [row["title"] for row in by_minutes["rows"]] == [
        "נעים מאוד",
        "בבית קפה",
        "איפה הרחוב",
        "שני קפה",
    ]
    # The column says the list is in order, never "Scene number" (design.md §12,
    # "A text is named in everyday words", 2026-10-09).
    assert drawn["columns"][-1] == "In order"


def test_every_catalogue_row_carries_its_title_in_english(tmp_path: Path) -> None:
    """Under the Hebrew, in ink, with the byline after it. For the reader who cannot yet
    read the line above, this is the title."""
    drawn = draw(tmp_path, readers=[shelf("", "my-upload-he")], unfolded=True)
    by_title = {row["title"]: row for row in drawn["rows"]}
    assert by_title["רות"]["english"] == "Ruth · Ketuvim · Ruth" or by_title["רות"][
        "english"
    ].startswith("Ruth")
    assert by_title["נעים מאוד"]["english"].startswith("Nice to meet you")
    assert all(row["english"] for row in drawn["rows"]), "every catalogue row"


def test_sorting_by_title_sorts_by_the_english_where_there_is_one(tmp_path: Path) -> None:
    """For the reader this page is sorted for, the Hebrew titles are not yet in an order."""
    drawn = draw(tmp_path, view={"sort": "title", "dir": 1, "kind": "dialogue"})
    # Under Scenes the order is scene number (see above); sort by title on the catalogue:
    drawn = draw(tmp_path, view={"sort": "title", "dir": 1})
    english = [row["english"].split(" · ")[0] for row in drawn["rows"]]
    assert english == sorted(english, key=str.lower)


# --- the scenes as a path, in the list ----------------------------------------------


def seeded(entry_id: str, title: str, **extra: Any) -> dict[str, Any]:
    row = shelf(entry_id, title + "-he", shared=True, document=entry_id + "-h", **extra)
    row["title"] = title
    return row


SCENES = [
    seeded("scene-01-nice-to-meet-you", "נעים מאוד", kind="dialogue", difficulty=5),
    seeded("scene-02-in-a-cafe", "בבית קפה", kind="dialogue", difficulty=0),
    seeded("scene-03-which-way", "איפה הרחוב", kind="dialogue", difficulty=2),
    seeded("scene-18-two-coffees", "שני קפה", kind="dialogue", difficulty=0),
]


def test_a_shared_text_opens_and_offers_nothing_else(tmp_path: Path) -> None:
    """Seeded rows used to be invisible to this page, so a scene showed as an unbuilt
    button and pressing it built a personal copy. Now it opens, and nothing on it can be
    drawn, bought or trashed."""
    drawn = draw(tmp_path, shared=SCENES, covers=True, view={"kind": "dialogue"})
    rows = {row["title"]: row for row in drawn["rows"]}
    assert rows["נעים מאוד"]["opens"] == "a"
    assert rows["נעים מאוד"]["draws"] == "", "no cover drawn for what is not theirs"
    # In the course's order, and without the catalogue's number before each title: the
    # row's kind says it is a dialogue (design review, 2026-10-09).
    assert [row["title"] for row in drawn["rows"]] == [
        "נעים מאוד",
        "בבית קפה",
        "איפה הרחוב",
        "שני קפה",
    ]
    assert all(not row["title"].startswith("Scene") for row in drawn["rows"])


def test_the_next_scene_is_chipped_start_here_then_next(tmp_path: Path) -> None:
    drawn = draw(tmp_path, shared=SCENES, view={"kind": "dialogue"})
    assert [row["chip"] for row in drawn["rows"]] == ["Start here", "", "", ""]

    done = {"targum:docs": json.dumps({"scene-01-nice-to-meet-you-h": {"done": 9}})}
    later = draw(tmp_path, shared=SCENES, view={"kind": "dialogue"}, stored=done)
    assert [row["chip"] for row in later["rows"]] == ["", "Next", "", ""]
    assert [row["state"] for row in later["rows"]] == ["finished", "", "", ""]


def test_b1_scenes_newest_first_do_not_take_start_here(tmp_path: Path) -> None:
    """Hebrew's B1 conversations (`scene-he-NN`, 2026-10-27) number from 1 too, and
    `/readers` lists shared texts newest-built first, so B1's scene 1 took Start here
    from A1's. A fresh Hebrew reader starts on A1's scene 1."""
    b1 = [
        seeded("scene-he-01-the-lease", "שכירות", kind="dialogue", difficulty=20),
        seeded("scene-he-02-the-bank", "בנק", kind="dialogue", difficulty=22),
    ]
    drawn = draw(tmp_path, shared=b1 + SCENES, view={"kind": "dialogue"})
    chips = {row["title"]: row["chip"] for row in drawn["rows"]}
    assert chips["נעים מאוד"] == "Start here", chips
    assert chips.get("שכירות", "") == "", chips


def test_a_finished_text_says_so_in_its_state_column(tmp_path: Path) -> None:
    done = {"targum:docs": json.dumps({"h": {"done": 9}})}
    drawn = draw(tmp_path, readers=[shelf("esther", "אסתר")], stored=done, unfolded=True)
    rows = {row["title"]: row for row in drawn["rows"]}
    assert rows["אסתר"]["state"] == "finished"
    assert rows["רות"]["state"] == ""


def test_your_own_copy_wins_over_the_shared_one(tmp_path: Path) -> None:
    own = shelf("scene-01-nice-to-meet-you", "mine-he", known=0.5)
    drawn = draw(tmp_path, readers=[own], shared=SCENES, view={"kind": "dialogue"}, covers=True)
    first = drawn["rows"][0]
    assert first["known"] == "50% known"
    assert first["draws"] == "Draw cover", "theirs, so a cover can be drawn"


def media_shelf() -> list[dict[str, Any]]:
    """A lecture, a podcast and an essay, as catalogue rows (the Khan Academy videos are
    catalogue rows). They were uploads here until 2026-09-25, when the Library stopped
    listing a reader's own texts."""
    from targum.catalogue import CATALOGUE

    first = next(entry.state() for entry in CATALOGUE if entry.language == "he")
    return [
        {**first, "id": "lecture", "title": "lecture-he", "spoken": True, "video": True},
        {**first, "id": "podcast", "title": "podcast-he", "spoken": True, "video": False},
        {**first, "id": "essay", "title": "essay-he", "spoken": False, "video": False},
    ]


def test_a_video_is_told_apart_from_an_audio_one(tmp_path: Path) -> None:
    """A lecture with its slides and a podcast episode were the same row. One word
    beside the title now says which — and only one word, since a video can be
    listened to as well and "audio video" says less than "video" does."""
    rows = {
        row["title"]: row["media"]
        for row in draw(tmp_path, catalogue=media_shelf(), collections=[], view={"fit": ""})["rows"]
    }
    assert rows == {"lecture-he": "Video", "podcast-he": "Audio", "essay-he": ""}


# -- a view per language ---------------------------------------------------------------


def test_filters_set_on_one_language_stay_with_it(tmp_path: Path) -> None:
    """David, 2026-09-14: "If you set filters for one language in the library, those
    filters should not remain in another." Poetry chosen on the Hebrew shelf is a question
    about Hebrew texts; switching to Russian opens Russian's own view, and switching back
    finds Hebrew's where it was left."""
    russian = shelf("", "otets-sergiy-ru", language="ru", languages=["ru"], kind="story")
    hebrew = {"kind": "poetry", "level": "easy"}

    there = draw(tmp_path, readers=[russian], view=hebrew, switchTo="ru")
    assert there["kindOn"] != "Poetry", "the Hebrew chip did not follow"
    # And the Hebrew view is still in the store under its own language.
    assert there["views"]["he"]["kind"] == "poetry"
    assert there["views"]["ru"]["kind"] == ""

    views = {"he": {"kind": "poetry"}, "ru": {"kind": "story"}}
    back = draw(tmp_path, readers=[russian], views=views, language="ru", switchTo="he")
    assert back["kindOn"] == "Poetry"


def test_a_search_stored_from_before_narrows_nothing(tmp_path: Path) -> None:
    """The box is the one search since 2026-10-09 (design.md §12, "One search,
    everywhere"): a search a view kept from before it would narrow the list with nothing
    on the page saying so, so it is dropped."""
    drawn = draw(tmp_path, view={"find": "אסתר"})
    assert drawn["find"] == ""
    assert len(drawn["rows"]) > 1
    assert drawn["views"]["he"]["find"] == ""


def test_a_view_from_before_languages_had_their_own_is_hebrews(tmp_path: Path) -> None:
    """A store written before 2026-09-14 is one flat view. It was set on the Hebrew shelf,
    which is where it stays; Russian starts clean."""
    russian = shelf("", "otets-sergiy-ru", language="ru", languages=["ru"], kind="story")
    kept = draw(tmp_path, readers=[russian], view={"kind": "poetry"})
    assert kept["kindOn"] == "Poetry"
    assert set(kept["views"]) == {"he"}

    moved = draw(tmp_path, readers=[russian], view={"kind": "poetry"}, language="ru")
    assert moved["kindOn"] != "Poetry"
    assert moved["views"]["ru"]["kind"] == ""
    assert moved["views"]["he"]["kind"] == "poetry"


def test_the_aramaic_shelf_is_aramaic_texts_and_not_the_hebrew_torah(tmp_path: Path) -> None:
    """David, 2026-09-14: "why is it I just see hebrew tanakh in the aramaic library?" A
    Torah book with Onkelos as a column was filed under Aramaic. Under Aramaic the shelf is
    the targums, and Daniel for its Aramaic chapters; Genesis is Hebrew's."""
    from targum.catalogue import Entry, Kind, Register, Rendering

    def entry(id_: str, title: str, language: str, source: str, *renderings: str) -> Entry:
        return Entry(
            id=id_,
            title=title,
            author="",
            language=language,
            source=source,
            blurb="",
            english=title,
            words=1000,
            tags=frozenset(),
            translations=[Rendering(name="r", source=one) for one in renderings],
            kind=Kind.prose,
            register=Register.biblical if language == "he" else Register.none,
        )

    shelf_ = [
        entry(
            "genesis",
            "בראשית",
            "he",
            "sefaria:Genesis",
            "sefaria:en:Genesis",
            "sefaria:arc:Genesis",
        ),
        entry("daniel", "דניאל", "he", "sefaria:Daniel", "sefaria:en:Daniel"),
        entry("onkelos-genesis", "תרגום אונקלוס על בראשית", "arc", "sefaria:arc:Genesis"),
        entry(
            "targum-jonathan-jonah",
            "תרגום יונתן על יונה",
            "arc",
            "sefaria:arc:Targum Jonathan on Jonah",
            "sefaria:en:Targum Jonathan on Jonah",
        ),
    ]
    catalogue = [one.state() for one in shelf_]
    titles = {
        row["title"]
        for row in draw(tmp_path, catalogue=catalogue, collections=[], language="arc")["rows"]
    }
    assert titles == {"תרגום אונקלוס על בראשית", "תרגום יונתן על יונה", "דניאל"}
    hebrew = {row["title"] for row in draw(tmp_path, catalogue=catalogue, collections=[])["rows"]}
    assert hebrew == {"בראשית", "דניאל"}


# --- a title in the reader's own language (targum-internal#289) --------------------


def test_a_russian_reader_sees_a_russian_title_where_the_catalogue_has_one(
    tmp_path: Path,
) -> None:
    """The front door sells in Russian and the shelf behind it was entirely English."""
    entry = {
        "id": "ruth",
        "title": "רות",
        "english": "Ruth",
        "named": {"ru": "Руфь"},
        "author": "",
        "language": "he",
        "source": "sefaria:he:Ruth",
        "blurb": "A short book.",
        "blurbs": {"ru": "Короткая книга."},
        "words": 100,
        "minutes": 4,
        "kind": "prose",
        "register": "biblical",
        "difficulty": 20,
    }
    russian = draw(
        tmp_path,
        catalogue=[entry],
        collections=[],
        strings={"language": "ru", "strings": {}},
    )
    row = next(r for r in russian["rows"] if r["title"] == "רות")
    assert row["english"].startswith("Руфь")
    assert row["englishLang"] == "ru", "the cell claimed to be English"


def test_english_is_the_fallback_and_is_never_wrong_only_foreign(tmp_path: Path) -> None:
    """A row the catalogue has not drafted yet shows what it always showed."""
    entry = {
        "id": "ruth",
        "title": "רות",
        "english": "Ruth",
        "author": "",
        "language": "he",
        "source": "sefaria:he:Ruth",
        "blurb": "A short book.",
        "words": 100,
        "minutes": 4,
        "kind": "prose",
        "register": "biblical",
        "difficulty": 20,
    }
    russian = draw(
        tmp_path, catalogue=[entry], collections=[], strings={"language": "ru", "strings": {}}
    )
    row = next(r for r in russian["rows"] if r["title"] == "רות")
    assert row["english"].startswith("Ruth")
    assert row["englishLang"] == "en"


def test_an_english_reader_is_unaffected(tmp_path: Path) -> None:
    entry = {
        "id": "ruth",
        "title": "רות",
        "english": "Ruth",
        "named": {"ru": "Руфь"},
        "author": "",
        "language": "he",
        "source": "sefaria:he:Ruth",
        "blurb": "A short book.",
        "words": 100,
        "minutes": 4,
        "kind": "prose",
        "register": "biblical",
        "difficulty": 20,
    }
    drawn = draw(tmp_path, catalogue=[entry], collections=[])
    row = next(r for r in drawn["rows"] if r["title"] == "רות")
    assert row["english"].startswith("Ruth")
    assert row["englishLang"] == "en"


# --- the library is browsed (design.md §12, 2026-09-17) -----------------------------
#
# `draw()` above asks for the table, because almost everything it asserts is a column.
# These are about the shape a reader actually gets, and about the two controls the browse
# view is steered by: what a text is about, and how much of the library is in reach.
#
# They bring their own catalogue. The fixture is twenty-two texts with one subject among
# them, which cannot exercise a row of subject chips at all — and a test that leaned on
# the private catalogue instead would pass here and fail in CI, which has none.


def text(entry_id: str, title: str, **extra: Any) -> dict[str, Any]:
    """One catalogue entry, as the page receives it."""
    row = {
        "id": entry_id,
        "title": title,
        "english": entry_id.replace("-", " ").title(),
        "author": "",
        "language": "he",
        "source": f"wikisource:{entry_id}",
        "blurb": "",
        "words": 900,
        "minutes": 7,
        "kind": "story",
        "register": "modern",
        "difficulty": 18,
        "tags": [],
    }
    row.update(extra)
    return row


#: A shelf with enough shape to browse: three subjects, one text under two of them, and
#: a third of it filed under nothing — which is the catalogue's real proportion.
SHELF = [
    text("news-one", "ידיעה", kind="article", tags=["journalism"]),
    text("news-two", "ידיעה שנייה", kind="article", tags=["journalism"]),
    text("match", "משחק", kind="article", tags=["journalism", "sport"]),
    text("league", "ליגה", kind="article", tags=["sport"]),
    text("physics", "פיזיקה", kind="talk", tags=["science"], spoken=True, video=True),
    text("chemistry", "כימיה", kind="talk", tags=["science"], spoken=True),
    text("story-one", "סיפור", kind="essay"),
    text("story-two", "סיפור שני", kind="essay"),
    text("story-three", "סיפור שלישי", kind="essay"),
    text("story-four", "סיפור רביעי", kind="essay"),
]


def browse(tmp_path: Path, **payload: Any) -> dict[str, Any]:
    """The page as a reader gets it: cards, which is what it opens in."""
    view = dict(payload.pop("view", {}))
    view["shape"] = "cards"
    payload.setdefault("catalogue", SHELF)
    payload.setdefault("collections", [])
    return draw(tmp_path, view=view, **payload)


def test_see_all_is_one_table_with_two_menus(tmp_path: Path) -> None:
    """Board SeeAllDesk (design.md §12, "The Library stands on the ground"): one
    table whose heads sort it, and Kind and Language as menus beside the search. The
    band's Level menu went on 2026-10-29 (targum-internal#554). The Rows/Table switch, the
    subjects and the folded filters are gone, and a view that kept one of them lets it go
    rather than narrowing the list unseen."""
    fresh = draw(tmp_path, firstVisit=True)
    assert fresh["menus"] == ["kind", "language"]
    assert fresh["bandChip"] is None and fresh["fitOn"] == ""
    assert fresh["menusShown"] and fresh["seeing"]
    assert fresh["columns"] == ["Text", "Length", "% known ↓"]
    assert fresh["seeTitle"].startswith("All Hebrew texts")

    kept = draw(
        tmp_path,
        view={
            "shape": "cards",
            "subject": "science",
            "register": "rabbinic",
            "spoken": "video",
            "length": "long",
            "level": "hard",
        },
    )
    assert len(kept["rows"]) == len(fresh["rows"]), "nothing left narrowing it"
    for field in ("subject", "register", "spoken", "length", "level"):
        assert kept["views"]["he"][field] == ""


def test_a_text_under_two_subjects_is_found_under_both(tmp_path: Path) -> None:
    """A match report is journalism and sport at once. Tags are a list, not a value."""
    for subject in ("journalism", "sport"):
        titles = {row["title"] for row in browse(tmp_path, view={"subject": subject})["rows"]}
        assert "משחק" in titles, f"the match belongs under {subject}"


def test_a_text_filed_under_nothing_is_still_on_the_shelf(tmp_path: Path) -> None:
    """Nearly half the Hebrew shelf carries no subject at all. Subject as the page's one
    division would hide them; as a filter over everything it does not."""
    titles = {row["title"] for row in browse(tmp_path)["rows"]}
    assert "סיפור" in titles


def test_a_stranger_is_shown_everything_rather_than_a_guess(tmp_path: Path) -> None:
    """The fallback measure is the text's own hard-word share, which is a fact about the
    text and not about the reader. A page greeting somebody it knows nothing about with
    "showing the 358 you can read now" would be making a claim it cannot support."""
    drawn = browse(tmp_path, readers=[])
    assert drawn["fitOn"] == ""
    assert drawn["seeTitle"] == f"All Hebrew texts{len(SHELF)}"
    assert len(drawn["rows"]) == len(SHELF)


#: How much of SHELF a reader knows, one band each: three they can read now, three a
#: stretch, four hard for now.
BANDED = {
    **{row["id"]: {"known": 0.95} for row in SHELF[:3]},
    **{row["id"]: {"known": 0.8} for row in SHELF[3:6]},
    **{
        row["id"]: {"known": share}
        for row, share in zip(SHELF[6:], (0.3, 0.6, 0.5, 0.1), strict=True)
    },
}


def test_the_library_is_shelved_by_how_much_you_would_follow(tmp_path: Path) -> None:
    """design.md §12, 2026-10-09: Read it now (90% and up), A stretch (80–90% of running
    words since 2026-11-01), Hard for now — each band a shelf, with its own See all, said
    in the reader's own measure."""
    drawn = browse(tmp_path, shelves=True, catalogueKnown=BANDED)
    assert drawn["shelving"] is True
    assert drawn["backShown"] is False
    shelves = {one["band"]: one for one in drawn["shelves"]}
    assert [one["band"] for one in drawn["shelves"]] == ["now", "stretch", "hard"]
    assert [one["name"] for one in drawn["shelves"]] == ["Read it now", "A stretch", "Hard for now"]
    assert {card["id"] for card in shelves["now"]["cards"]} == {row["id"] for row in SHELF[:3]}
    assert {card["id"] for card in shelves["stretch"]["cards"]} == {row["id"] for row in SHELF[3:6]}
    assert shelves["now"]["note"] == "You know 90% or more of their words."
    assert all(one["seeAll"] for one in drawn["shelves"])
    # Leaf is earned: only what can be read now wears it.
    assert all(card["near"] for card in shelves["now"]["cards"])
    assert not any(card["near"] for card in shelves["stretch"]["cards"])
    assert shelves["now"]["cards"][0]["known"] == "95% known"
    # Nearest first, under Hard for now: the most of it known leads.
    assert [card["known"] for card in shelves["hard"]["cards"]] == [
        "60% known",
        "50% known",
        "30% known",
        "10% known",
    ]
    assert drawn["shelvesNote"] == "", "a reader with words is measured by them"


def test_every_card_on_a_shelf_is_its_picture_or_its_title_set(tmp_path: Path) -> None:
    """A shelf card asks the server for the text's own picture with `?bare=1`, which
    answers no content where there is none, and the card then sets the title as its cover
    (§12, "A text with no picture is its title, set", proposed 2026-12-02)."""
    drawn = browse(tmp_path, shelves=True, catalogueKnown=BANDED)
    cards = [card for one in drawn["shelves"] for card in one["cards"]]
    assert cards and all(card["pictures"] == 1 for card in cards)
    assert drawn["pictures"], "the cover asks the server"
    assert all("bare=1" in address for address in drawn["pictures"])


def test_see_all_is_the_list_under_that_band_and_back_is_the_shelves(tmp_path: Path) -> None:
    drawn = browse(tmp_path, shelves=True, catalogueKnown=BANDED, do=[{"see": "stretch"}])
    assert drawn["shelving"] is False
    assert drawn["backShown"] is True
    assert drawn["hash"] == "#see/stretch"
    assert drawn["fitOn"] == "A stretch"
    # Exactly the band: what can be read now is its own shelf, not part of this one.
    assert {row["id"] for row in drawn["rows"]} == {row["id"] for row in SHELF[3:6]}

    back = browse(
        tmp_path, shelves=True, catalogueKnown=BANDED, do=[{"see": "stretch"}, {"back": True}]
    )
    assert back["shelving"] is True
    assert back["hash"] == ""


def test_an_address_opens_a_see_all_list(tmp_path: Path) -> None:
    drawn = browse(tmp_path, hash="#see/hard", catalogueKnown=BANDED)
    assert drawn["shelving"] is False
    assert drawn["fitOn"] == "Hard for now"
    assert {row["id"] for row in drawn["rows"]} == {row["id"] for row in SHELF[6:]}


def test_a_touchstone_address_opens_that_kind_in_every_band(tmp_path: Path) -> None:
    """Your Progress's rungs link to `#see/kind/<kind>` (design.md §12, 2026-10-09): the
    See all list, narrowed to that kind of text and to no band."""
    drawn = browse(tmp_path, hash="#see/kind/article", catalogueKnown=BANDED)
    assert drawn["shelving"] is False
    assert drawn["fitOn"] == ""
    assert drawn["kindOn"] == "News"
    assert {row["id"] for row in drawn["rows"]} == {row["id"] for row in SHELF[:4]}

    unknown = browse(tmp_path, hash="#see/kind/sermon", catalogueKnown=BANDED)
    assert unknown["kindOn"] in ("", "All"), "a kind the Library has no word for is not chosen"


def test_a_ladder_row_with_a_count_opens_that_kind_under_read_it_now(tmp_path: Path) -> None:
    """design.md §12, "Your level leads with what you can read" (2026-10-28): a ladder row
    that counts texts opens `#see/now/kind/<kind>`, the kind under the one band, so the
    shelf holds exactly what the row counted. `#see/kind/<kind>` still opens every band."""
    drawn = browse(tmp_path, hash="#see/now/kind/article", catalogueKnown=BANDED)
    assert drawn["shelving"] is False
    assert drawn["fitOn"] == "Read it now"
    assert drawn["kindOn"] == "News"
    assert {row["id"] for row in drawn["rows"]} == {row["id"] for row in SHELF[:3]}

    every = browse(tmp_path, hash="#see/kind/article", catalogueKnown=BANDED)
    assert every["fitOn"] == "" and len(every["rows"]) == 4

    searched = browse(
        tmp_path, hash="#see/now/kind/article", catalogueKnown=BANDED, view={"find": "ליגה"}
    )
    assert len(searched["rows"]) == 3, "a search left from before does not narrow it"


#: SHELF with each text's own level, as the builder's shelf rows carry it (#553).
LEVELLED = [
    {**row, "cefr": level}
    for row, level in zip(
        SHELF, ("A1", "A1", "A2", "A2", "A1", "B1", "B1", "C1", "", "A2"), strict=True
    )
]


def test_a_level_row_with_a_count_opens_that_level_under_read_it_now(tmp_path: Path) -> None:
    """design.md §12, "Your level leads with what you can read" (2026-10-28): a Level row
    on Your Progress that counts texts opens `#see/now/level/<level>`, every kind at that
    level under the one band, with a chip that names the level."""
    drawn = browse(tmp_path, catalogue=LEVELLED, hash="#see/now/level/A1", catalogueKnown=BANDED)
    assert drawn["shelving"] is False
    assert drawn["fitOn"] == "Read it now"
    # news-one and news-two are A1 and readable; physics is A1 and a stretch.
    assert {row["id"] for row in drawn["rows"]} == {"news-one", "news-two"}
    assert drawn["seeTitle"].startswith("Beginner texts in Hebrew")
    assert drawn["levelChip"] == {
        "text": "Beginner · A1×",
        "label": "Remove the Beginner · A1 filter",
    }


def test_a_level_row_with_no_count_opens_every_text_at_its_level(tmp_path: Path) -> None:
    drawn = browse(tmp_path, catalogue=LEVELLED, hash="#see/level/B2%2B", catalogueKnown=BANDED)
    assert drawn["fitOn"] == ""
    assert {row["id"] for row in drawn["rows"]} == {"story-two"}
    assert drawn["seeTitle"].startswith("Texts at B2 and up in Hebrew")


def test_a_band_address_is_a_chip_not_a_menu(tmp_path: Path) -> None:
    """The band's menu is gone (David, 2026-10-29, targum-internal#554), and what links
    into a band still opens it: `#see/<band>` from a shelf's See all, and Your Progress's
    `#see/now/level/<level>`. The band says so as a chip beside the level's, and
    clearing it keeps the level."""
    banded = browse(tmp_path, hash="#see/stretch", catalogueKnown=BANDED)
    assert "level" not in banded["menus"]
    assert banded["bandChip"] == {"text": "A stretch×", "label": "Remove the A stretch filter"}
    assert {row["id"] for row in banded["rows"]} == {row["id"] for row in SHELF[3:6]}
    assert banded["seeTitle"].startswith("A stretch")

    both = browse(tmp_path, catalogue=LEVELLED, hash="#see/now/level/A1", catalogueKnown=BANDED)
    assert both["bandChip"]["text"] == "Read it now×"
    assert both["levelChip"]["text"] == "Beginner · A1×"

    cleared = browse(
        tmp_path,
        catalogue=LEVELLED,
        hash="#see/now/level/A1",
        catalogueKnown=BANDED,
        do=[{"clearBand": True}],
    )
    assert cleared["bandChip"] is None and cleared["fitOn"] == ""
    assert cleared["hash"] == "#see/level/A1"
    assert cleared["levelChip"]["text"] == "Beginner · A1×"
    # Every A1 text now, the stretch's physics with them.
    assert {row["id"] for row in cleared["rows"]} == {"news-one", "news-two", "physics"}


def test_the_menus_strings_are_gone() -> None:
    """Nothing says the band's menu any more, so its words went with it (#554)."""
    for language in ("en", "ru"):
        strings = json.loads(
            (ASSETS.parent.parent / "strings" / f"{language}.json").read_text(encoding="utf-8")
        )
        assert "library.menu.level" not in strings
        assert "library.filter.any" not in strings
    source = (ASSETS / "library.js").read_text(encoding="utf-8")
    assert "library.menu.level" not in source


def test_a_native_level_opens_its_own_texts(tmp_path: Path) -> None:
    """The text ruler split B2 and up (design.md §12, "Your level, v3", 2026-10-29): C1
    opens C1's texts, and B2, with none, opens none. `B2+` above still opens all four."""
    drawn = browse(tmp_path, catalogue=LEVELLED, hash="#see/level/C1", catalogueKnown=BANDED)
    assert {row["id"] for row in drawn["rows"]} == {"story-two"}
    assert drawn["seeTitle"].startswith("C1 texts in Hebrew")
    drawn = browse(tmp_path, catalogue=LEVELLED, hash="#see/level/B2", catalogueKnown=BANDED)
    assert drawn["rows"] == []
    drawn = browse(tmp_path, catalogue=LEVELLED, hash="#see/level/past-C2", catalogueKnown=BANDED)
    assert drawn["seeTitle"].startswith("Texts past C2 in Hebrew")


def test_the_level_chip_clears_the_level_and_keeps_the_band(tmp_path: Path) -> None:
    drawn = browse(
        tmp_path,
        catalogue=LEVELLED,
        hash="#see/now/level/A1",
        catalogueKnown=BANDED,
        do=[{"clearLevel": True}],
    )
    assert drawn["levelChip"] is None
    assert drawn["hash"] == "#see/now"
    assert {row["id"] for row in drawn["rows"]} == {row["id"] for row in SHELF[:3]}


def test_a_level_that_is_not_one_filters_nothing(tmp_path: Path) -> None:
    drawn = browse(tmp_path, catalogue=LEVELLED, hash="#see/level/C3", catalogueKnown=BANDED)
    assert drawn["levelChip"] is None and len(drawn["rows"]) == len(SHELF)


def test_a_level_left_in_the_view_does_not_follow_onto_the_shelves(tmp_path: Path) -> None:
    """The level lives in the address only: a stored view that carried one does not narrow
    the shelves or a plain See all."""
    drawn = browse(
        tmp_path, catalogue=LEVELLED, hash="#see", catalogueKnown=BANDED, view={"cefr": "B1"}
    )
    assert drawn["levelChip"] is None and len(drawn["rows"]) == len(SHELF)


def test_an_empty_level_under_read_it_now_says_so(tmp_path: Path) -> None:
    drawn = browse(tmp_path, catalogue=LEVELLED, hash="#see/now/level/B2%2B", catalogueKnown=BANDED)
    assert drawn["rows"] == []
    assert drawn["empty"].startswith("Nothing you can read now yet."), drawn["empty"]


def test_the_librarys_box_opens_the_one_search_held_to_the_library(tmp_path: Path) -> None:
    """design.md §12, "One search, everywhere" (2026-10-09): typing over the shelves opens
    the search, held to the Library and carrying what was typed. It narrowed the list in
    place until then, and the shelves stay as they were under it."""
    drawn = browse(tmp_path, shelves=True, catalogueKnown=BANDED, do=[{"type": "ליגה"}])
    assert drawn["searched"] == [{"on": True, "scope": "library", "q": "ליגה"}]
    assert drawn["find"] == "", "the box hands the line over"
    assert drawn["shelving"] is True, "and the Library is still its shelves"


def test_a_reader_who_has_marked_nothing_is_shelved_by_the_texts_own_words(
    tmp_path: Path,
) -> None:
    """Before anything is marked, the bands are the texts' hard-word share, and the page
    says so once rather than under every shelf."""
    catalogue = [
        {**row, "difficulty": share}
        for row, share in zip(SHELF, (12, 15, 18, 24, 26, 27, 33, 35, 36, 40), strict=True)
    ]
    drawn = browse(tmp_path, shelves=True, catalogue=catalogue)
    assert [one["band"] for one in drawn["shelves"]] == ["now", "stretch", "hard"]
    assert [len(one["cards"]) for one in drawn["shelves"]] == [3, 3, 4]
    assert all(one["note"] == "" for one in drawn["shelves"])
    assert drawn["shelvesNote"].startswith("Until you mark words you know")
    assert drawn["shelves"][0]["cards"][0]["id"] == "news-one", "the fewest hard words first"


def test_a_band_with_nothing_in_it_is_not_a_shelf(tmp_path: Path) -> None:
    """Somebody who has marked a dozen words honestly reads 2% known on every row. There
    is nothing to read now, and the page says so by drawing the nearest texts under Hard
    for now rather than an empty shelf above them."""
    barely = {row["id"]: {"known": 0.02} for row in SHELF}
    drawn = browse(tmp_path, shelves=True, catalogueKnown=barely)
    assert [one["band"] for one in drawn["shelves"]] == ["hard"]
    # One row of five, as the board stands a shelf; See all is the rest.
    assert len(drawn["shelves"][0]["cards"]) == 5


def test_the_tanakh_map_is_a_door_at_the_head_of_the_hebrew_shelves(tmp_path: Path) -> None:
    """It left Your Progress for the Library on 2026-10-09 (design.md §12, board
    LibraryTanakh): Hebrew's alone, so a Russian shelf has no door to it. The kinds
    beside it are doors to what the page already answers (board Library)."""
    drawn = browse(tmp_path, shelves=True, catalogueKnown=BANDED)
    assert drawn["kindDoors"][0] == {
        "id": "tanakh",
        "href": "/tanakh-map?k=k",
        "says": ["תנ״ך", "Tanakh map"],
    }
    assert [door["id"] for door in drawn["kindDoors"]] == ["tanakh", "article", "talk"]
    assert drawn["kindDoors"][1]["href"] == "#see/kind/article"
    russian = [{**row, "language": "ru"} for row in SHELF]
    elsewhere = browse(tmp_path, shelves=True, catalogue=russian, language="ru")
    assert elsewhere["shelving"] is True
    assert "tanakh" not in [door["id"] for door in elsewhere["kindDoors"]]


def test_a_kind_door_opens_see_all_under_that_kind(tmp_path: Path) -> None:
    """News is `#see/kind/article`: the whole list, every band, held to the news."""
    drawn = browse(tmp_path, shelves=True, catalogueKnown=BANDED, do=[{"kindDoor": "article"}])
    assert drawn["shelving"] is False and drawn["seeing"] is True
    assert drawn["hash"] == "#see/kind/article"
    assert drawn["kindOn"] == "News"
    assert {row["id"] for row in drawn["rows"]} == {"news-one", "news-two", "match", "league"}
    assert drawn["seeTitle"].startswith("News in Hebrew")


def test_targums_own_playlists_are_a_shelf_of_their_own(tmp_path: Path) -> None:
    """targum's swipe sets stand after A stretch, each the first four of what is built on
    the shared shelf, and nothing about them is offered that is not built."""
    sets = [
        {
            "id": "couples",
            "title": "זוגות",
            "english": "Couples and everyday life",
            "named": {},
            "members": ["news-one", "news-two", "match"],
            "swipe": True,
        },
        {
            "id": "nothing",
            "title": "כלום",
            "english": "Nothing built",
            "named": {},
            "members": ["league"],
            "swipe": True,
        },
    ]
    shared = [seeded("news-one", "ידיעה"), seeded("news-two", "ידיעה שנייה")]
    drawn = browse(tmp_path, shelves=True, catalogueKnown=BANDED, sets=sets, shared=shared)
    assert [one["band"] for one in drawn["shelves"]] == ["now", "stretch", "sets", "hard"]
    played = drawn["shelves"][2]
    assert played["name"] == "Playlists from targum"
    assert played["seeAll"] is False
    assert [card["id"] for card in played["cards"]] == ["couples"]
    assert played["cards"][0]["title"] == "Couples and everyday life"
    assert played["cards"][0]["kind"] == "2 texts"
    # Fewer than four is the playlist's own name set as its cover, not a mosaic.
    assert played["cards"][0]["pictures"] == 1
    assert played["cards"][0]["opens"] == "button", "opening one is a press, as on Your targums"


def test_a_reader_who_asks_for_a_band_gets_it_however_little_it_leaves(tmp_path: Path) -> None:
    """The self-correcting default is a greeting, not a rule. A chosen band is an answer,
    and an empty one is an answer too."""
    barely = {row["id"]: {"known": 0.02} for row in SHELF}
    drawn = browse(tmp_path, catalogueKnown=barely, view={"fit": "now"})
    assert drawn["fitOn"] == "Read it now"
    assert drawn["rows"] == []


def test_a_card_says_what_there_is_to_play_without_opening_anything(tmp_path: Path) -> None:
    """ "Without playing w/ checkboxes or dropdowns I want to see immediately what media is
    available." One mark, never two: a video can be listened to as well."""
    marks = {row["title"]: row["media"] for row in browse(tmp_path)["rows"]}
    assert marks["פיזיקה"] == "Video"
    assert marks["כימיה"] == "Audio"
    assert marks["סיפור"] == ""


def test_a_card_carries_the_facts_a_reader_chooses_by(tmp_path: Path) -> None:
    """What it is, how long it takes, how hard its words are — and what share of them
    this reader knows, which is the line the front door sells."""
    known = {"story-one": {"known": 0.72}}
    rows = browse(tmp_path, catalogueKnown=known)["rows"]
    one = next(row for row in rows if row["title"] == "סיפור")
    # Its kind and length; how much of it the reader knows is the line under it, and
    # "18% hard words" is gone (design.md §12, 2026-10-09).
    assert one["meta"] == "Essay"
    assert one["length"] == "900 words", "a text's length is its words (board SeeAllDesk)"
    assert "72%" in one["known"]
    two = next(row for row in rows if row["title"] == "סיפור שני")
    assert two["known"] == "Not measured yet", "never 0%, which is a claim about the reader"


def test_a_row_of_see_all_says_what_the_text_is(tmp_path: Path) -> None:
    """design.md §12, "See all says what each text is" (2026-10-09; board SeeAllDesk): the
    catalogue's own sentence under the facts, in the reader's language where it has one,
    and how much of it they would follow, in leaf only where they can read it now."""
    shelf_ = [
        text("story-one", "סיפור", blurb="A woman, and a whole life implied around her."),
        text(
            "story-two",
            "סיפור שני",
            blurb="One room and two doors.",
            blurbs={"ru": "Одна комната и две двери."},
        ),
        text("story-three", "סיפור שלישי"),
    ]
    known = {"story-one": {"known": 0.934}, "story-two": {"known": 0.8}}
    rows = {
        row["title"]: row
        for row in browse(tmp_path, catalogue=shelf_, catalogueKnown=known)["rows"]
    }
    assert rows["סיפור"]["blurb"] == "A woman, and a whole life implied around her."
    assert rows["סיפור"]["meta"] == "Story"
    assert rows["סיפור"]["length"] == "900 words"
    assert rows["סיפור"]["known"] == "93% known" and rows["סיפור"]["near"] is True
    assert rows["סיפור שני"]["known"] == "80% known" and rows["סיפור שני"]["near"] is False
    assert rows["סיפור שלישי"]["blurb"] == "", "nothing is invented where the file says nothing"

    from targum.render.builder import script_strings

    russian = {
        row["title"]: row
        for row in browse(
            tmp_path,
            catalogue=shelf_,
            catalogueKnown=known,
            strings=script_strings("ru", "library."),
        )["rows"]
    }
    assert russian["סיפור שני"]["blurb"] == "Одна комната и две двери."
    assert russian["סיפור שני"]["blurbLang"] == "ru"
    assert russian["סיפור"]["blurbLang"] == "en", "English is the fallback, and says so"


def test_hebrew_words_in_an_english_line_say_their_language(tmp_path: Path) -> None:
    """targum-internal#696 P2-13 (design.md §14.3): a blurb that names Hebrew words, and a
    byline with a Hebrew word in it, stood in one English run, so a screen reader said
    the Hebrew in English. The line keeps its language and each Hebrew run says its own;
    a line that is Hebrew from its first letter is still Hebrew whole."""
    shelf_ = [
        text(
            "story-one",
            "סיפור",
            blurb="Two verbs to build on: רוצה, יכול.",
            author="Omid Memarian, תרגם Gal Podjarny",
        ),
        text("story-two", "סיפור שני", blurb="A plain English line.", author="ויקימסע"),
    ]
    rows = {row["title"]: row for row in browse(tmp_path, catalogue=shelf_)["rows"]}
    one = rows["סיפור"]
    assert one["blurb"] == "Two verbs to build on: רוצה, יכול.", "the words are all still there"
    assert one["blurbLang"] == "en"
    assert one["blurbRuns"] == [["רוצה, יכול", "he", "rtl"]]
    assert one["by"] == "Omid Memarian, תרגם Gal Podjarny"
    assert one["byRuns"] == [["תרגם", "he", "rtl"]]
    two = rows["סיפור שני"]
    assert two["blurbRuns"] == [] and two["byRuns"] == [], "nothing to wrap, nothing wrapped"


def test_a_card_keeps_the_cell_a_build_narrates_itself_in(tmp_path: Path) -> None:
    """`build()` finds it with `open.querySelector`, so a state cell hung on the list item
    rather than inside the pressed element is one it throws on."""
    row = browse(tmp_path)["rows"][0]
    assert row["state"] == "", "empty until a build speaks"


def test_an_unbuilt_card_is_a_button_and_a_built_one_is_a_link(tmp_path: Path) -> None:
    """What pressing an unbuilt row does is start spending. A card must not quietly
    become a cheaper way to do that."""
    own = shelf("story-one", "mine-he")
    rows = browse(tmp_path, readers=[own])["rows"]
    opens = {row["title"]: row["opens"] for row in rows}
    assert opens["סיפור"] == "a", "a text this reader has built is a link"
    assert opens["סיפור שני"] == "button", "one they have not is pressed"


def test_being_sent_to_a_text_lifts_the_subject_and_the_band(tmp_path: Path) -> None:
    """Being sent is a stronger claim than a setting made earlier, and the one text
    somebody was sent for is exactly the one a "what you can read now" list may hide."""
    known = {row["id"]: {"known": 0.9} for row in SHELF[:7]}
    known.update({"story-four": {"known": 0.1}})
    drawn = browse(
        tmp_path,
        catalogueKnown=known,
        view={"subject": "journalism"},
        hash="#story-four",
    )
    assert drawn["pointed"] == ["סיפור רביעי"], drawn["pointed"]
    assert drawn["fitOn"] == ""


def test_a_collection_is_a_card_of_its_own_shape(tmp_path: Path) -> None:
    """A shelf, not a text: no cover, a caret, and a press that opens rather than reads.

    The first attempt reused the table's row here, and it looked exactly like what it was
    — a row of grid cells with no grid around them, stacked upright in the middle of a
    grid of cards. Found on the running page.
    """
    drawn = draw(tmp_path, view={"shape": "cards"})
    folded = next(row for row in drawn["rows"] if row["group"] == "tanakh")
    assert folded["opens"] == "button", "a collection is pressed open"
    assert folded["expanded"] == "false"
    assert folded["title"] == "תנ״ך"
    assert "6 texts" in folded["meta"], folded["meta"]
    assert folded["length"].endswith("words"), "its texts' words, added up"

    opened = draw(tmp_path, view={"shape": "cards"}, opened={"tanakh": True})
    shelf_row = next(row for row in opened["rows"] if row["group"] == "tanakh")
    assert shelf_row["expanded"] == "true"
    inside = {row["title"] for row in opened["rows"] if not row["group"]}
    assert {"רות", "אסתר"} <= inside, "and its texts are cards beside it"


def test_being_sent_to_build_a_text_lands_on_its_press(tmp_path: Path) -> None:
    """`/open/<id>` sends `#build:<id>` when this reader has not built the text yet
    (targum-internal#313). It means the same as a bare id and adds one thing: the row's
    own offer goes under the reader's hand, so they land one press from reading rather
    than on a marked line with nothing to press."""
    from targum.catalogue import CATALOGUE

    wanted = next(entry for entry in CATALOGUE if entry.language.startswith("he"))
    sent = draw(tmp_path, hash=f"#build:{wanted.id}")
    assert sent["pointed"] == [wanted.title], sent["pointed"]


def test_the_build_prefix_never_starts_a_build(tmp_path: Path) -> None:
    """An address is not consent. The row is marked and its press is focused; nothing is
    quoted and nothing is bought, which is the half of this that must not bend."""
    from targum.catalogue import CATALOGUE

    wanted = next(entry for entry in CATALOGUE if entry.language.startswith("he"))
    sent = draw(tmp_path, hash=f"#build:{wanted.id}")
    row = next(row for row in sent["rows"] if row["title"] == wanted.title)
    # Still the unpressed button it was: a build writes its own sentence into this cell.
    assert row["opens"] == "button"
    assert row["state"] == "", row["state"]


def test_a_text_that_arrived_lately_says_so_on_its_card(tmp_path: Path) -> None:
    """Answered by the card rather than by a sort, so it is true of the page whatever
    order the reader has it in."""
    import datetime

    today = datetime.date.today()
    shelf = [
        text("fresh", "טרי", added=(today - datetime.timedelta(days=2)).isoformat()),
        text("stale", "ישן", added=(today - datetime.timedelta(days=90)).isoformat()),
        text("undated", "ללא תאריך"),
    ]
    marks = {row["title"]: row["fresh"] for row in browse(tmp_path, catalogue=shelf)["rows"]}
    assert marks["טרי"] == "New"
    assert marks["ישן"] == "", "a text from three months ago is not news"
    assert marks["ללא תאריך"] == "", "and neither is one nobody dated"


def test_a_date_in_the_future_is_not_new_for_ever(tmp_path: Path) -> None:
    """A row dated tomorrow by a bad clock or a bad hand would otherwise sit marked
    New until somebody noticed, which is the kind of thing nobody notices."""
    import datetime

    ahead = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
    shelf = [text("ahead", "מחר", added=ahead), text("fine", "היום", added="2020-01-01")]
    marks = {row["title"]: row["fresh"] for row in browse(tmp_path, catalogue=shelf)["rows"]}
    assert marks["מחר"] == "", marks


# --- a build is on the shelf while it is building (design.md §12, 2026-09-17) ---------


def job(**extra):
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


def test_a_text_being_built_is_not_a_library_row(tmp_path: Path) -> None:
    """It is the first row of Your targums (design.md §12, 2026-09-25). It was a card
    under Your uploads, which made the Library and Your targums two places for one thing,
    and the wait page pointed at the one that did not have it."""
    for where in ("library", "mine"):
        drawn = browse(tmp_path, jobs=[job()], view={"where": where})
        assert not any(row["title"] == "ספר חדש" for row in drawn["rows"]), where


def test_a_text_inside_a_shut_shelf_that_a_filter_also_hides_is_still_reached(
    tmp_path: Path,
) -> None:
    """Two things stood between the reader and the text, and one flag covered both.

    `lifted` meant "I have opened a collection" and "I have lifted the filters" at once,
    so opening the collection spent the one chance to lift them: the second pass found
    nothing and gave up before it looked at the filters. Found on the running page
    following `/open/ruth`, which opens Ketuvim and then needs the band lifted too.
    """
    from targum.catalogue import CATALOGUE, collections

    inside = {member: group.id for group in collections() for member in group.members}
    wanted = next(
        entry for entry in CATALOGUE if entry.id in inside and entry.language.startswith("he")
    )
    sent = draw(
        tmp_path,
        # Shut, and narrowed to something this text is not.
        view={"kind": "dialogue", "register": "modern", "level": "hard"},
        hash=f"#build:{wanted.id}",
    )
    assert sent["pointed"] == [wanted.title], sent["pointed"]


# -- the Beit Midrash (targum-internal#340) ---------------------------------------------
#
# "It is time to build the 'Beit Midrash' section → another tab after Uploads… inspired by
# Sefaria navigation… someone who only studies Biblical Hebrew should be able to find what
# they are looking for right away." There was a Beit Midrash shelf once, and it was taken
# out because a reader had to know which room a text was in. So most of what these assert
# is that this one is not a room: it is the one list, asked where things stand.

TREE = {"he": {"where": "midrash", "shape": "cards"}}


def test_the_jewish_texts_are_a_door_and_hebrew_s_alone(tmp_path: Path) -> None:
    drawn = draw(tmp_path, shelves=True)
    assert "midrash" in [door["id"] for door in drawn["kindDoors"]]

    # No catalogue says which door anything stands behind: no door onto an empty tree.
    from targum.catalogue import CATALOGUE, collections

    bare = [{**group.state(), "door": ""} for group in collections()]
    plain = [{**entry.state(), "door": ""} for entry in CATALOGUE]
    doors = draw(tmp_path, shelves=True, collections=bare, catalogue=plain)["kindDoors"]
    assert "midrash" not in [door["id"] for door in doors]


def test_the_tab_opens_on_its_doors_with_what_stands_behind_each(tmp_path: Path) -> None:
    """Sefaria's shape: the top of the tree first, each door saying what it holds — a
    count, the way every chip on this page carries one (design.md §12). Only doors with
    something behind them: the fixture has no Mishnah, so there is no Mishnah door."""
    drawn = draw(tmp_path, views=TREE, hash="#bm")
    assert [door["id"] for door in drawn["doors"]] == ["tanakh", "targum"]
    assert drawn["doors"][0]["says"] == ["תנ״ך", "Tanakh", "6 texts"]
    assert drawn["doors"][1]["says"][1:] == ["Aramaic translations", "2 texts"]
    assert drawn["rows"] == [], "at the doors there is no list yet"
    assert drawn["crumbs"] == "", "and no trail of one step"
    assert drawn["hash"] == "#bm"


def test_a_biblical_student_is_two_presses_from_ruth(tmp_path: Path) -> None:
    """The tab, then Tanakh — and the books are there, open under their shelf, because a
    student looking for Ruth should not have to guess which shut row it is in."""
    drawn = draw(tmp_path, shelves=True, do=[{"tab": "Jewish texts"}, {"door": "tanakh"}])
    titles = [row["title"] for row in drawn["rows"]]
    assert "רות" in titles, titles
    assert drawn["crumbs"].startswith("Jewish texts") and "Tanakh" in drawn["crumbs"]
    assert drawn["hash"] == "#bm/tanakh"
    assert drawn["tally"] == "6 texts · in order", "counted against the door, not the library"


def test_the_level_band_does_not_cut_branches_off_the_tree(tmp_path: Path) -> None:
    """All texts opens on what a reader can read now. A tree that hid the Writings from a
    beginner would be a tree with branches missing: the reader came to see where things
    stand, and each row still says how much of it they know."""
    narrowed = {"he": {"where": "midrash", "door": "tanakh", "shape": "cards", "fit": "now"}}
    known = {"ruth": {"known": 0.95}, "job": {"known": 0.05}}
    drawn = draw(tmp_path, views=narrowed, catalogueKnown=known, hash="#bm/tanakh")
    titles = [row["title"] for row in drawn["rows"]]
    assert len(titles) == 6, titles


def test_the_targums_have_a_door_and_stay_aramaic(tmp_path: Path) -> None:
    """The one place the Hebrew shelf shows another language's rows (David, 2026-09-19):
    Sefaria files Targum under Tanakh, and a Torah student looks for Onkelos there. They
    are Aramaic rows still — under All texts they are on the Aramaic shelf and not here."""
    behind = draw(
        tmp_path,
        views={"he": {"where": "midrash", "door": "targum", "shape": "cards"}},
        hash="#bm/targum",
    )
    assert [row["title"] for row in behind["rows"]] == [
        "תרגום אונקלוס · בראשית",
        "תרגום אונקלוס · שמות",
    ]
    everywhere = draw(tmp_path, unfolded=True)
    assert not any("אונקלוס" in row["title"] for row in everywhere["rows"])


def test_it_is_the_one_list_and_not_a_second_room(tmp_path: Path) -> None:
    """The invariant the old shelf broke. Every Hebrew text behind a door is also a row
    under All texts, with the same id — one catalogue, one address per text."""
    everywhere = draw(tmp_path, unfolded=True, view={"fit": ""})
    all_ids = {row["id"] for row in everywhere["rows"]}
    behind = draw(
        tmp_path,
        views={"he": {"where": "midrash", "door": "tanakh", "shape": "list"}},
        hash="#bm/tanakh",
    )
    ids = {row["id"] for row in behind["rows"] if row["id"]}
    assert ids and ids <= all_ids, ids - all_ids


def test_the_way_back_is_the_trail_and_an_address_lands_inside(tmp_path: Path) -> None:
    back = draw(tmp_path, views=TREE, hash="#bm", do=[{"door": "tanakh"}, {"crumb": True}])
    assert [door["id"] for door in back["doors"]] == ["tanakh", "targum"] and back["hash"] == "#bm"

    landed = draw(tmp_path, hash="#bm/tanakh", view={"shape": "cards"})
    assert "רות" in [row["title"] for row in landed["rows"]]
    # A row's own address is still a row's: `#ruth` is not read as a door.
    assert draw(tmp_path, hash="#ruth")["doors"] == []


# -- the weekly portion (targum-internal#410, #411) --------------------------------------


def _portions_catalogue() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Four portions in their ordered collection, and a text outside it: enough of a year
    to see the shelf start in the middle and come round."""
    names = [("bereshit", "בְּרֵאשִׁית", "Bereshit"), ("noach", "נֹחַ", "Noach")]
    names += [("lech-lecha", "לֶךְ־לְךָ", "Lech-Lecha"), ("vayera", "וַיֵּרָא", "Vayera")]
    catalogue = [
        {
            "id": f"parasha-{slug}",
            "title": hebrew,
            "english": english,
            "author": "בראשית",
            "language": "he",
            "source": f"sefaria:{english}",
            "blurb": f"{english} blurb.",
            "blurbs": {"ru": f"{english} по-русски."},
            "named": {"ru": f"{english}-ru"},
            "words": 1000,
            "minutes": 10,
            "kind": "prose",
            "register": "biblical",
            "difficulty": 12,
            "spoken": False,
            "tags": ["tanakh"],
            "translations": [],
        }
        for slug, hebrew, english in names
    ]
    catalogue.append({**catalogue[0], "id": "ruth", "title": "רות", "english": "Ruth"})
    group = {
        "id": "torah-portions",
        "title": "פרשות השבוע",
        "english": "The Torah, by portion",
        "blurb": "",
        "members": [f"parasha-{slug}" for slug, _, _ in names],
        "ordered": True,
        "door": "portions",
    }
    return catalogue, group


def _shelf(week: dict[str, str], extra: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """What `/portions` answers, for the four above."""
    cards = [
        {
            "slug": slug,
            "id": f"parasha-{slug}",
            "name": slug.title(),
            "hebrew": slug,
            "summary": f"Genesis {n}:1-{n}:9",
            "numbers": [n],
            "href": f"/parasha/read/{slug}/reader/index.html",
            "listed": True,
        }
        for n, slug in enumerate(["bereshit", "noach", "lech-lecha", "vayera"], start=1)
    ]
    return {"shabbat": "2026-10-24", "week": week, "portions": cards + (extra or [])}


def test_a_portion_opens_its_reader_and_never_offers_a_build(tmp_path: Path) -> None:
    """#410: the portion's reader is built once for everybody, so the row is a link to it
    — in the table and among the cards — and pressing it spends nothing."""
    catalogue, group = _portions_catalogue()
    shelf_answer = _shelf({"diaspora": "noach"})
    for shape in ("list", "cards"):
        drawn = draw(
            tmp_path,
            catalogue=catalogue,
            collections=[group],
            portions=shelf_answer,
            view={"shape": shape},
            opened={"torah-portions": True},
        )
        rows = {row["id"]: row for row in drawn["rows"]}
        assert rows["parasha-noach"]["opens"] == "a", shape
        assert rows["parasha-noach"]["href"] == "/parasha/read/noach/reader/index.html?k=k"
        assert rows["ruth"]["opens"] == "button", "every other text is still built to be read"


def test_a_portion_nobody_built_stays_what_it_was(tmp_path: Path) -> None:
    """A row the box has no reader for is not turned into a link to a 404."""
    catalogue, group = _portions_catalogue()
    drawn = draw(
        tmp_path,
        catalogue=catalogue,
        collections=[group],
        portions={},
        opened={"torah-portions": True},
    )
    rows = {row["id"]: row for row in drawn["rows"]}
    assert rows["parasha-noach"]["opens"] == "button"
    assert drawn["portions"]["hidden"], "no shelf without portions to put on it"


def test_the_weekly_shelf_starts_this_shabbat_and_comes_round(tmp_path: Path) -> None:
    """#411: this week's portion first, then the year onward from it, round to the
    start. Each card opens the reader, and this week's says it is this week's."""
    catalogue, group = _portions_catalogue()
    drawn = draw(
        tmp_path,
        catalogue=catalogue,
        collections=[group],
        portions=_shelf({"diaspora": "lech-lecha"}),
        shelves=True,
    )
    shelf_drawn = drawn["portions"]
    assert not shelf_drawn["hidden"]
    assert [card["slug"] for card in shelf_drawn["cards"]] == [
        "lech-lecha",
        "vayera",
        "bereshit",
        "noach",
    ]
    first, second = shelf_drawn["cards"][:2]
    assert first["thisWeek"] and not second["thisWeek"]
    assert first["when"].startswith("This Shabbat · ")
    assert first["name"] == "lech-lecha" and first["english"] == "Lech-Lecha"
    assert first["span"] == "Lech-Lecha blurb.", "this week's card has room for the blurb"
    assert second["span"] == "Genesis 4:1-4:9", "the rest carry the range"
    assert all(card["tag"] == "a" for card in shelf_drawn["cards"])
    assert first["href"] == "/parasha/read/lech-lecha/reader/index.html?k=k"
    assert shelf_drawn["schedule"] == [], "one reading on both calendars is no choice"


def test_the_shelf_follows_the_calendar_the_reader_keeps(tmp_path: Path) -> None:
    """Where Israel and the diaspora read different portions the switch is drawn, the
    diaspora's is the default as on `/parasha`, and a press is kept for next time."""
    catalogue, group = _portions_catalogue()
    apart = _shelf({"diaspora": "noach", "israel": "lech-lecha"})
    drawn = draw(tmp_path, catalogue=catalogue, collections=[group], portions=apart)
    assert drawn["portions"]["cards"][0]["slug"] == "noach"
    assert drawn["portions"]["schedule"] == [
        {"text": "Diaspora", "on": True},
        {"text": "Israel", "on": False},
    ]

    pressed = draw(
        tmp_path,
        catalogue=catalogue,
        collections=[group],
        portions=apart,
        do=[{"schedule": "Israel"}],
    )
    assert pressed["portions"]["cards"][0]["slug"] == "lech-lecha"
    assert pressed["portions"]["kept"] == "israel"

    kept = draw(
        tmp_path,
        catalogue=catalogue,
        collections=[group],
        portions=apart,
        stored={"targum:schedule": "israel"},
    )
    assert kept["portions"]["cards"][0]["slug"] == "lech-lecha", "a kept calendar is used"
    assert [one["on"] for one in kept["portions"]["schedule"]] == [False, True]


def test_a_doubled_week_stands_first_and_its_halves_come_round_last(tmp_path: Path) -> None:
    """A doubled week is not on the cycle — its halves are — but it is what is read, so it
    leads; the halves wait at the end of the year, where they come round again."""
    catalogue, group = _portions_catalogue()
    doubled = {
        "slug": "noach-lech-lecha",
        "id": "parasha-noach-lech-lecha",
        "name": "Noach-Lech-Lecha",
        "hebrew": "נח-לך לך",
        "summary": "Genesis 2:1-3:9",
        "numbers": [2, 3],
        "href": "/parasha/read/noach-lech-lecha/reader/index.html",
        "listed": False,
    }
    drawn = draw(
        tmp_path,
        catalogue=catalogue,
        collections=[group],
        portions=_shelf({"diaspora": "noach-lech-lecha"}, [doubled]),
    )
    cards = drawn["portions"]["cards"]
    assert [card["slug"] for card in cards] == [
        "noach-lech-lecha",
        "vayera",
        "bereshit",
        "noach",
        "lech-lecha",
    ]
    assert cards[0]["english"] == "Noach-Lech-Lecha", "no catalogue row: its own name"


def test_the_weekly_shelf_is_hebrews_and_speaks_the_readers_language(tmp_path: Path) -> None:
    """Under another language the shelf is not this page's; in Russian a card carries the
    catalogue's Russian name, as the row does."""
    catalogue, group = _portions_catalogue()
    russian = {**catalogue[-1], "id": "voina", "language": "ru", "title": "Война"}
    elsewhere = draw(
        tmp_path,
        catalogue=[*catalogue, russian],
        collections=[group],
        portions=_shelf({"diaspora": "noach"}),
        readers=[shelf("voina", "voina-ru", language="ru")],
        language="ru",
        shelves=True,
    )
    assert elsewhere["portions"]["hidden"]

    from targum.render.builder import script_strings

    said = draw(
        tmp_path,
        catalogue=catalogue,
        collections=[group],
        portions=_shelf({"diaspora": "noach"}),
        strings=script_strings("ru", "library."),
    )
    first = said["portions"]["cards"][0]
    assert first["english"] == "Noach-ru"
    assert first["when"].startswith("В эту субботу")


# --- See all, a page at a time (design.md §12, "The Library stands on the ground",
# 2026-10-09; boards SeeAllDesk and SeeAllPhone) ---------------------------------------


def many(count: int) -> list[dict[str, Any]]:
    """A shelf longer than a page."""
    return [text(f"t-{n:03d}", f"טקסט {n}", difficulty=10 + n % 20) for n in range(count)]


def test_see_all_draws_fifty_rows_and_show_more_draws_fifty_more(tmp_path: Path) -> None:
    """726 rows on one page was 31,354px of desk and 37,515px of phone."""
    shelf_ = many(120)
    first = browse(tmp_path, catalogue=shelf_)
    assert len(first["rows"]) == 50
    assert first["more"] is True
    assert first["tally"] == "50 of 120 · easiest first"

    second = browse(tmp_path, catalogue=shelf_, do=[{"more": True}])
    assert len(second["rows"]) == 100

    last = browse(tmp_path, catalogue=shelf_, do=[{"more": True}, {"more": True}])
    assert len(last["rows"]) == 120
    assert last["more"] is False
    assert last["tally"] == "120 texts · easiest first"


def test_a_row_the_address_names_is_on_the_page_however_far_down(tmp_path: Path) -> None:
    shelf_ = many(120)
    drawn = browse(tmp_path, catalogue=shelf_, view={"sort": "title", "dir": 1}, hash="#t-119")
    assert drawn["pointed"] == ["טקסט 119"]
    assert len(drawn["rows"]) >= 100


def test_the_heads_sort_the_table(tmp_path: Path) -> None:
    """Text, Length and % known, as the board heads them; pressing one twice turns it."""
    shelf_ = [text("a", "א", words=300), text("b", "ב", words=100), text("c", "ג", words=200)]
    longest = browse(tmp_path, catalogue=shelf_, do=[{"sort": "minutes"}, {"sort": "minutes"}])
    shortest = browse(tmp_path, catalogue=shelf_, do=[{"sort": "minutes"}])
    assert shortest["columns"][1] == "Length ↑"
    assert longest["columns"][1] == "Length ↓"
    assert longest["tally"].endswith("longest first")
    known = {"a": {"known": 0.5}, "b": {"known": 0.9}, "c": {"known": 0.7}}
    by_known = browse(tmp_path, catalogue=shelf_, catalogueKnown=known)
    assert [row["id"] for row in by_known["rows"]] == ["b", "c", "a"]
    assert by_known["tally"].endswith("% known, high to low")


def test_the_kind_menu_chooses_a_kind(tmp_path: Path) -> None:
    """Kind is a menu of the desk's own, not a native select."""
    kind = browse(tmp_path, do=[{"menu": "kind", "pick": "talk"}])
    assert kind["kindOn"] == "Videos"
    assert {row["id"] for row in kind["rows"]} == {"physics", "chemistry"}
    assert kind["languageOn"] == "Hebrew"

    source = (ASSETS / "library.js").read_text(encoding="utf-8")
    assert 'el("select"' not in source, "no native select on the page"


def portion_shelf() -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    catalogue = [
        text("parasha-noach", "נח", kind="prose", register="biblical"),
        text("parasha-lech", "לך לך", kind="prose", register="biblical"),
        text("kan-one", "כאן", kind="talk", video=True),
        text("kan-two", "כאן שני", kind="talk", video=True),
        text("story-one", "סיפור", kind="essay"),
    ]
    groups = [
        {
            "id": "torah-portions",
            "title": "פרשות השבוע",
            "english": "The Torah, by portion",
            "members": ["parasha-noach", "parasha-lech"],
            "ordered": True,
            "door": "portions",
        },
        {
            "id": "kan",
            "title": "כאן ארכיון",
            "english": "Kan Archive",
            "members": ["kan-one", "kan-two"],
            "channel": "https://www.youtube.com/@kanarchive",
        },
    ]
    portions = {
        "week": {"diaspora": "noach", "israel": "noach"},
        "portions": [
            {
                "slug": "noach",
                "id": "parasha-noach",
                "href": "/parasha/read/noach/",
                "listed": True,
                "hebrew": "נח",
                "name": "Noach",
                "numbers": [2],
            },
            {
                "slug": "lech",
                "id": "parasha-lech",
                "href": "/parasha/read/lech/",
                "listed": True,
                "hebrew": "לך לך",
                "name": "Lech",
                "numbers": [3],
            },
        ],
    }
    return catalogue, groups, portions


def test_a_series_and_a_channel_are_subscribed_to_from_their_rows(tmp_path: Path) -> None:
    """design.md §12, "A subscription is the account's": subscribing happens on a Library
    row. A portion is the weekly portion, a collection the catalogue names a channel for is
    that channel — once a list, on the collection's row — and a stranger is offered none."""
    catalogue, groups, portions = portion_shelf()
    drawn = browse(
        tmp_path, catalogue=catalogue, collections=groups, portions=portions, signedIn=True
    )
    rows = {row["id"]: row for row in drawn["rows"]}
    assert rows["group:torah-portions"]["subscribe"]["kind"] == "series"
    assert rows["group:torah-portions"]["subscribe"]["given"] == "parasha"
    assert rows["group:kan"]["subscribe"] == {
        "kind": "channel",
        "given": "https://www.youtube.com/@kanarchive",
        "text": "Subscribe",
    }
    assert rows["story-one"]["subscribe"] is None, "a text that is no series offers nothing"
    assert drawn["columns"][-1] == "Subscribe"

    opened = browse(
        tmp_path,
        catalogue=catalogue,
        collections=groups,
        portions=portions,
        signedIn=True,
        opened={"kan": True},
    )
    members = [row for row in opened["rows"] if row["member"]]
    assert members and all(row["subscribe"] is None for row in members), "once a list"

    stranger = browse(tmp_path, catalogue=catalogue, collections=groups, portions=portions)
    assert all(row["subscribe"] is None for row in stranger["rows"])
    assert "Subscribe" not in stranger["columns"]


# -- which older Hebrew (David, 2026-10-25) -------------------------------------------


#: The same shelf with three texts in an older Hebrew, as the server sends them: the era
#: and the decade the byline dates it to, or none.
ERAS = [
    {**SHELF[0], "register": "revival", "era": "revival", "decade": 1890},
    {**SHELF[3], "register": "rabbinic", "era": "rabbinic", "decade": 0},
    {**SHELF[6], "register": "medieval", "era": "medieval", "decade": 1160},
    *SHELF[1:3],
    *SHELF[4:6],
    *SHELF[7:],
]


def test_a_text_in_an_older_hebrew_says_which_on_its_card(tmp_path: Path) -> None:
    """design.md §12, "An older Hebrew says which it is": each card under its kind,
    modern ones say nothing."""
    drawn = browse(tmp_path, catalogue=ERAS, shelves=True, catalogueKnown=BANDED)
    cards = {card["id"]: card for one in drawn["shelves"] for card in one["cards"]}
    assert cards["news-one"]["era"] == "Revival-era Hebrew, 1890s"
    assert cards["league"]["era"] == "Rabbinic Hebrew", "no decade where the byline has no year"
    assert cards["story-one"]["era"] == "Medieval Hebrew, 1160s"
    labelled = {"news-one", "league", "story-one"}
    assert all(card["era"] == "" for key, card in cards.items() if key not in labelled)


def test_a_row_in_an_older_hebrew_says_which_in_its_line_and_beside_its_length(
    tmp_path: Path,
) -> None:
    drawn = browse(tmp_path, catalogue=ERAS, hash="#see/hard", catalogueKnown=BANDED)
    rows = {row["id"]: row for row in drawn["rows"]}
    row = rows["story-one"]
    assert row["era"] == "Medieval Hebrew, 1160s"
    assert row["meta"].startswith("Essay · Medieval Hebrew, 1160s")
    assert row["kind"] == "Essay · Medieval Hebrew, 1160s", "on a phone, beside the length"
    assert all(one["era"] == "" for key, one in rows.items() if key != "story-one")


def test_the_era_is_said_in_the_readers_language(tmp_path: Path) -> None:
    drawn = browse(
        tmp_path,
        catalogue=ERAS,
        shelves=True,
        catalogueKnown=BANDED,
        strings={
            "language": "ru",
            "strings": {"library.era.revival-dated": "Иврит эпохи Возрождения, {decade}-е"},
        },
    )
    cards = {card["id"]: card for one in drawn["shelves"] for card in one["cards"]}
    assert cards["news-one"]["era"] == "Иврит эпохи Возрождения, 1890-е"


def scene_catalogue(*extra: str) -> list[dict[str, Any]]:
    """The fixture catalogue's Hebrew rows, and more scenes made from its first."""
    from targum.catalogue import CATALOGUE

    rows = [entry.state() for entry in CATALOGUE if entry.language == "he"]
    first = next(row for row in rows if row["id"] == "scene-01-nice-to-meet-you")
    return rows + [{**first, "id": id_, "title": id_, "source": "dialogue:" + id_} for id_ in extra]


def test_hebrew_has_a_start_here_shelf_in_the_scenes_order(tmp_path: Path) -> None:
    """design.md §12, "A Hebrew beginner's one card is their next scene" (2026-10-27): the
    scenes in their order — 1 to 240, then the B1 conversations — from the first one not
    finished, whatever each measures."""
    catalogue = scene_catalogue("scene-he-01-the-lease", "scene-101-arnona")
    drawn = draw(tmp_path, shelves=True, shared=SCENES, catalogue=catalogue)
    start = drawn["shelves"][0]
    assert start["band"] == "start" and start["name"] == "Start here"
    assert start["note"].startswith("Short conversations in the order to meet them")
    assert [card["id"] for card in start["cards"]] == [
        "scene-01-nice-to-meet-you",
        "scene-02-in-a-cafe",
        "scene-03-which-way",
        "scene-18-two-coffees",
        "scene-101-arnona",
    ]
    assert start["seeAll"] is False

    done = {
        "targum:docs": json.dumps(
            {"scene-01-nice-to-meet-you-h": {"done": 9}, "scene-02-in-a-cafe-h": {"done": 9}}
        )
    }
    later = draw(tmp_path, shelves=True, shared=SCENES, catalogue=catalogue, stored=done)
    assert [card["id"] for card in later["shelves"][0]["cards"]] == [
        "scene-03-which-way",
        "scene-18-two-coffees",
        "scene-101-arnona",
        "scene-he-01-the-lease",
    ]


RU_SCENES = [
    seeded(f"scene-ru-{n:02d}-{slug}", title, kind="dialogue", difficulty=6, language="ru")
    for n, slug, title in (
        (3, "kofe", "Кофе"),
        (1, "privet", "Привет"),
        (2, "apteka", "Где аптека?"),
    )
]


def ru_scene_catalogue() -> list[dict[str, Any]]:
    """The fixture catalogue, and Russian scene rows made from its first Hebrew scene."""
    rows = scene_catalogue()
    first = next(row for row in rows if row["id"] == "scene-01-nice-to-meet-you")
    return rows + [
        {
            **first,
            "id": one["entry"],
            "title": one["title"],
            "language": "ru",
            "languages": ["ru"],
            "source": "dialogue:" + one["entry"][len("scene-") :],
        }
        for one in RU_SCENES
    ]


def test_russian_has_a_start_here_shelf_of_its_own_scenes(tmp_path: Path) -> None:
    """targum-internal#630: Russian's scenes, in their own order, lead the Russian
    shelves; none of Hebrew's, and the Hebrew shelf is as it was."""
    catalogue = ru_scene_catalogue()
    shared = SCENES + RU_SCENES
    drawn = draw(tmp_path, shelves=True, shared=shared, catalogue=catalogue, language="ru")
    start = drawn["shelves"][0]
    assert start["band"] == "start" and start["name"] == "Start here"
    assert [card["id"] for card in start["cards"]] == [
        "scene-ru-01-privet",
        "scene-ru-02-apteka",
        "scene-ru-03-kofe",
    ]
    done = {"targum:docs": json.dumps({"scene-ru-01-privet-h": {"done": 9}})}
    later = draw(
        tmp_path, shelves=True, shared=shared, catalogue=catalogue, language="ru", stored=done
    )
    assert [card["id"] for card in later["shelves"][0]["cards"]] == [
        "scene-ru-02-apteka",
        "scene-ru-03-kofe",
    ]
    hebrew = draw(tmp_path, shelves=True, shared=shared, catalogue=catalogue)
    assert [card["id"] for card in hebrew["shelves"][0]["cards"]][0] == (
        "scene-01-nice-to-meet-you"
    )
    assert not any(c["id"].startswith("scene-ru-") for c in hebrew["shelves"][0]["cards"])


def test_a_russian_scene_is_chipped_start_here_then_next(tmp_path: Path) -> None:
    catalogue = ru_scene_catalogue()
    shared = SCENES + RU_SCENES
    drawn = draw(
        tmp_path, shared=shared, catalogue=catalogue, view={"kind": "dialogue"}, language="ru"
    )
    chips = {row["title"]: row["chip"] for row in drawn["rows"]}
    assert chips["Привет"] == "Start here" and chips["Где аптека?"] == "", chips
    done = {"targum:docs": json.dumps({"scene-ru-01-privet-h": {"done": 9}})}
    later = draw(
        tmp_path,
        shared=shared,
        catalogue=catalogue,
        view={"kind": "dialogue"},
        language="ru",
        stored=done,
    )
    chips = {row["title"]: row["chip"] for row in later["rows"]}
    assert chips["Где аптека?"] == "Next" and chips["Привет"] == "", chips


def test_a_shelf_with_no_scenes_has_no_start_here(tmp_path: Path) -> None:
    drawn = draw(tmp_path, shelves=True, catalogue=media_shelf(), collections=[])
    assert "start" not in [one["band"] for one in drawn["shelves"]]


def test_dialogues_is_a_door_among_browse_by_kind(tmp_path: Path) -> None:
    drawn = draw(tmp_path, shelves=True, shared=SCENES)
    ids = [door["id"] for door in drawn["kindDoors"]]
    assert "dialogue" in ids
    assert ids.index("dialogue") == (1 if ids[0] == "tanakh" else 0), "first after the Tanakh"
    door = drawn["kindDoors"][ids.index("dialogue")]
    assert door["href"] == "#see/kind/dialogue" and door["says"] == ["Conversations", "4 texts"]


BUILD_HARNESS = HERE / "js" / "library_build.js"


def press_and_follow(
    tmp_path: Path, jobs: list[dict[str, Any]], **press: Any
) -> list[dict[str, Any]]:
    """A row's build pressed and followed through `/job/<id>` answers given in order
    (targum-internal#696, P1-3): what the row says after each poll."""
    return list(press_row(tmp_path, jobs, **press)["ticks"])


def press_row(tmp_path: Path, jobs: list[dict[str, Any]], **press: Any) -> dict[str, Any]:
    """The harness's whole answer: the ticks, every address asked and, where the shelves
    were drawn again while the row asked, what the row drawn next carried."""
    from targum.catalogue import CATALOGUE, collections

    catalogue = [entry.state() for entry in CATALOGUE]
    first = next(row for row in catalogue if row["language"].startswith("he"))
    payload = {
        "catalogue": catalogue,
        "collections": [group.state() for group in collections()],
        "view": {"shape": "list"},
        "press": {
            "id": first["id"],
            "prepare": {"id": "j1", "estimate": 0.5, "total": 50},
            "jobs": jobs,
            **press,
        },
    }
    where = tmp_path / "press.json"
    where.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(
        ["node", str(BUILD_HARNESS), str(where)], capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0, done.stderr
    answer: dict[str, Any] = json.loads(done.stdout)
    return answer


def test_the_ask_survives_the_shelves_being_drawn_again(tmp_path: Path) -> None:
    """While another build was under way the page drew its shelves again every three
    seconds, and the row came back with "It takes a moment." and no Start reading: no
    book could be opened until the other build finished (2026-12-10)."""
    answer = press_row(
        tmp_path,
        [{"id": "j1", "stage": "queued", "behind": 0}],
        othersBuilding=True,
        redrawBeforeGo=True,
    )
    redraw = answer["redraw"]
    assert redraw["redrawn"], "the poll drew the row again"
    assert redraw["asks"], "Start reading and Not now are on the row drawn next"
    assert redraw["pressWaits"], "the row's own press waits while it asks"
    assert "/build" in answer["asked"], "Start reading on the redrawn row starts the build"
    assert not redraw["asksAfter"], "answered, the ask is gone"


def test_the_ask_lands_on_the_row_drawn_while_it_was_being_priced(tmp_path: Path) -> None:
    """Drawn again between the press and `/prepare`'s answer, the row on the page said
    "We're getting it ready…" and had no Start reading until the next draw: the ask went
    onto the row that had been pressed, which was no longer on the page (2026-12-14)."""
    late = press_row(
        tmp_path,
        [{"id": "j1", "stage": "queued", "behind": 0}],
        othersBuilding=True,
        prepareLate=True,
    )["late"]
    assert late["redrawn"], "the poll drew the row again while it was being priced"
    assert late["asks"], "Start reading is on the row the page shows"
    assert late["pressWaits"], "and that row's own press waits"
    assert late["says"] == "Ready in a couple of minutes.", "the row on the page says how long"


def test_a_pressed_build_in_line_says_how_many_are_ahead_and_offers_cancel(
    tmp_path: Path,
) -> None:
    """It said "Almost there…" whatever the build was doing, and had no Cancel, though
    Home's waiting card has had one since #694."""
    ticks = press_and_follow(
        tmp_path,
        [
            {"id": "j1", "stage": "queued", "behind": 2, "cancellable": True},
            {
                "id": "j1",
                "stage": "working",
                "said": "12 of 50 sentences ready.",
                "cancellable": True,
            },
        ],
        ticks=2,
    )
    assert ticks[0]["says"] == "Waiting behind 2 builds"
    assert ticks[0]["cancel"] == "Cancel", "Home's control, beside the row's press"
    assert ticks[0]["polling"] and not ticks[0]["pressable"]
    assert ticks[1]["says"] == "12 of 50 sentences ready.", (
        "the job's own line, as the bell says it"
    )


def test_a_cancelled_build_stops_polling_and_can_be_pressed_again(tmp_path: Path) -> None:
    """A build cancelled elsewhere (Home, the bell) said "Almost there…" for ever, with
    its press disabled: the watch knew no end but done and a failure."""
    ticks = press_and_follow(
        tmp_path,
        [
            {
                "id": "j1",
                "stage": "queued",
                "behind": 0,
                "said": "It's about to start.",
                "cancellable": True,
            },
            {"id": "j1", "stage": "cancelled", "said": "You cancelled it. Nothing was used."},
        ],
        ticks=3,
    )
    assert ticks[0]["says"] == "It's about to start."
    assert ticks[1] == {
        "says": "You cancelled it. Nothing was used.",
        "cancel": None,
        "polling": False,
        "pressable": True,
    }
    assert ticks[2] == ticks[1], "and nothing polls after it"


def test_cancel_on_the_row_cancels_and_ends_the_watch(tmp_path: Path) -> None:
    ticks = press_and_follow(
        tmp_path,
        [{"id": "j1", "stage": "queued", "behind": 1, "cancellable": True}],
        ticks=2,
        cancelAt=0,
        cancel={"cancelled": True},
    )
    after = ticks[1]
    assert after["pressed"] == "cancel"
    assert after["cancel"] == "Cancelled. Nothing was used."
    assert after["says"] == "", "said once, by the control"
    assert not after["polling"] and after["pressable"]


def test_see_alls_language_menu_names_the_shelf_on_show_and_offers_every_language(
    tmp_path: Path,
) -> None:
    """targum-internal#696, P1-4: "All Russian texts" stood over "Language: Hebrew", and
    the menu offered Hebrew alone to a reader learning Hebrew, Russian, Italian and
    French, because it listed only languages with a text built or words kept in this
    browser. It offers the languages the account says they learn."""
    names = {"he": "Hebrew", "ru": "Russian", "it": "Italian", "fr": "French"}
    drawn = draw(tmp_path, language="ru", learning=["he", "ru", "it", "fr"], names=names)
    assert drawn["languageValue"] == "Russian"
    assert drawn["languageOn"] == "Russian"
    assert sorted(drawn["languages"]) == ["French", "Hebrew", "Italian", "Russian"]

    alone = draw(tmp_path, language="fr", learning=["he"], names=names)
    assert alone["languageValue"] == "French", "the shelf on show, even where it is not offered"
    assert "French" in alone["languages"]


def test_our_estimates_figure_is_one_piece_beside_its_label(tmp_path: Path) -> None:
    """targum-internal#696, P2-9: the % column wrapped "About 93% (our estimate)" between
    "About" and "93%". The figure is its own element, which the stylesheet keeps whole,
    and the label after it may wrap."""
    from targum.catalogue import CATALOGUE

    first = next(entry for entry in CATALOGUE if entry.language.startswith("he"))
    drawn = draw(
        tmp_path,
        catalogueKnown={first.id: {"known": 0.93, "estimated": 0.93}},
        unfolded=True,
    )
    row = next(row for row in drawn["rows"] if row["title"] == first.title)
    assert row["known"] == "About 93% (our estimate)"
    assert row["knownFigure"].strip() == "About 93%"
    css = (ASSETS / "library.css").read_text(encoding="utf-8")
    assert ".estimate-figure { white-space: nowrap; }" in css


# -- Onkelos first, from the Aramaic side (targum-internal#770) -------------------------


def test_from_the_aramaic_side_a_portion_opens_onkelos_first(tmp_path: Path) -> None:
    """David, 2026-12-01: a portion opened from the Library's Aramaic side reads Onkelos
    as the text. Its row carries Onkelos, so it stands on that side, and its link tells
    the reader which side it was opened from; the same row on the Hebrew side does not."""
    catalogue, group = _portions_catalogue()
    for row in catalogue:
        row["languages"] = ["he", "arc"]
    onkelos = {
        **catalogue[0],
        "id": "onkelos-genesis",
        "title": "תרגום אונקלוס על בראשית",
        "language": "arc",
        "languages": ["arc"],
        "source": "sefaria:arc:Genesis",
        "opens": "/torah/Genesis?lead=arc",
    }
    catalogue.append(onkelos)
    shelf_answer = _shelf({"diaspora": "noach"})
    aramaic = draw(
        tmp_path,
        catalogue=catalogue,
        collections=[group],
        portions=shelf_answer,
        opened={"torah-portions": True},
        language="arc",
    )
    rows = {row["id"]: row for row in aramaic["rows"]}
    assert rows["parasha-noach"]["href"] == "/parasha/read/noach/reader/index.html?lead=arc&k=k"
    assert rows["onkelos-genesis"]["opens"] == "a", "never an offer to build the book"
    assert rows["onkelos-genesis"]["href"] == "/torah/Genesis?lead=arc&k=k"

    hebrew = draw(
        tmp_path,
        catalogue=catalogue,
        collections=[group],
        portions=shelf_answer,
        opened={"torah-portions": True},
        language="he",
    )
    rows = {row["id"]: row for row in hebrew["rows"]}
    assert rows["parasha-noach"]["href"] == "/parasha/read/noach/reader/index.html?k=k"


# -- the doors per language, and a text on every shelf it teaches (targum-internal#777) --
#
# The Library opens on big doors, then its shelves. Hebrew's Jewish texts lead and its
# modern kinds follow; Aramaic's doors are the Talmud, the Targumim, the Prayers and
# Daniel; every other language has its kinds. A text that teaches a language it is not
# written in stands on that shelf too, and says what of it is in that language.


def group(group_id: str, members: list[str], door: str = "", **extra: Any) -> dict[str, Any]:
    return {
        "id": group_id,
        "title": group_id,
        "english": group_id.replace("-", " ").title(),
        "blurb": "",
        "members": members,
        "ordered": True,
        "door": door,
        **extra,
    }


GEMARA = {"he": "gemara"}
EVERY_DOOR = [
    text("genesis", "בראשית", kind="tanakh"),
    text("berakhot-m", "ברכות", kind="mishnah"),
    text("shacharit", "שחרית", kind="liturgy"),
    text("bereshit-portion", "בראשית", kind="tanakh"),
    text("scene-1", "שלום", kind="dialogue"),
    text("news-one", "ידיעה", kind="article"),
    text("physics", "פיזיקה", kind="talk", video=True),
    text("novel-one", "רומן", kind="novel"),
    text("daf", "ברכות ב.", language="arc", languages=["arc", "he"], kind="prose", mix=GEMARA),
    text("honi", "חוני המעגל", language="arc", languages=["arc", "he"], kind="prose", mix=GEMARA),
    text("onkelos-genesis", "בראשית", language="arc", languages=["arc"], kind="targum"),
    text("kaddish", "קדיש", language="arc", languages=["arc"], kind="liturgy"),
    text("lions-den", "דניאל בגוב האריות", languages=["he", "arc"], kind="prose"),
    text("fr-news", "Nouvelles", language="fr", kind="article"),
    text("fr-novel", "Roman", language="fr", kind="novel"),
]
EVERY_GROUP = [
    group("torah", ["genesis"], door="tanakh"),
    group("mishnah-zeraim", ["berakhot-m"], door="mishnah"),
    group("siddur", ["shacharit"], door="liturgy"),
    group("torah-portions", ["bereshit-portion"], door="portions"),
    group("talmud-stories", ["honi"], door="targum"),
    group("targum-onkelos", ["onkelos-genesis"], door="targum"),
    group("aramaic-prayers", ["kaddish"], door="targum", swipe=True),
    group("daniel-stories", ["lions-den"], door="targum", swipe=True),
]
NAMES = {"he": "Hebrew", "arc": "Aramaic", "fr": "French", "ru": "Russian"}


def doors_of(tmp_path: Path, language: str, **extra: Any) -> dict[str, Any]:
    return browse(
        tmp_path,
        shelves=True,
        catalogue=EVERY_DOOR,
        collections=EVERY_GROUP,
        language=language,
        learning=["he", "arc", "fr"],
        names=NAMES,
        **extra,
    )


def test_hebrew_s_doors_lead_with_its_jewish_texts_then_its_modern_kinds(tmp_path: Path) -> None:
    drawn = doors_of(tmp_path, "he")
    assert [door["id"] for door in drawn["kindDoors"]] == [
        "tanakh",
        "mishnah",
        "siddur",
        "portions",
        "dialogue",
        "article",
        "talk",
        "books",
        "midrash",
    ]
    by_id = {door["id"]: door for door in drawn["kindDoors"]}
    assert by_id["tanakh"]["href"] == "/tanakh-map?k=k"
    assert by_id["mishnah"]["href"] == "#bm/mishnah"
    assert by_id["siddur"]["href"] == "#bm/liturgy"
    assert by_id["siddur"]["says"] == ["סידור", "Siddur", "1 text"]
    assert by_id["portions"]["href"] == "#bm/portions"
    assert by_id["books"]["href"] == "#see/kind/books"


def test_aramaic_s_doors_are_the_talmud_targumim_prayers_and_daniel(tmp_path: Path) -> None:
    drawn = doors_of(tmp_path, "arc")
    assert [door["id"] for door in drawn["kindDoors"]] == [
        "talmud",
        "targumim",
        "prayers",
        "daniel",
    ]
    by_id = {door["id"]: door for door in drawn["kindDoors"]}
    # The Talmud door opens the whole Bavli at its first amud (#1410).
    assert by_id["talmud"]["href"] == "/daf/Berakhot/2a?k=k"
    assert by_id["talmud"]["says"] == ["תלמוד", "Talmud", "2 texts"]
    assert by_id["daniel"]["says"][1:] == ["Daniel", "1 text"]


def test_another_language_has_its_kinds_and_no_jewish_doors(tmp_path: Path) -> None:
    drawn = doors_of(tmp_path, "fr")
    assert [door["id"] for door in drawn["kindDoors"]] == ["article", "books"]


def test_an_aramaic_door_opens_the_list_of_what_it_holds(tmp_path: Path) -> None:
    drawn = doors_of(tmp_path, "arc", do=[{"kindDoor": "daniel"}])
    assert drawn["hash"] == "#see/door/daniel"
    assert drawn["seeing"] is True
    assert drawn["seeTitle"].startswith("Daniel")
    assert {row["id"] for row in drawn["rows"]} == {"lions-den"}
    # And the Talmud's sets are a list of their own by address.
    talmud = doors_of(tmp_path, "arc", hash="#see/door/talmud", view={"shape": "list"})
    assert {row["id"] for row in talmud["rows"]} == {"daf", "honi"}


def test_the_gemara_stands_on_the_hebrew_shelf_saying_what_of_it_is_hebrew(tmp_path: Path) -> None:
    drawn = doors_of(tmp_path, "he", hash="#see", view={"shape": "list"})
    rows = {row["id"]: row for row in drawn["rows"]}
    assert "daf" in rows, "the Gemara teaches Hebrew, so it is on the Hebrew shelf"
    assert rows["daf"]["meta"].startswith("Gemara · its Hebrew: Mishnah and baraitot")
    # Onkelos is Aramaic alone: not on the Hebrew shelf's list.
    assert "onkelos-genesis" not in rows
    # And on its own shelf the Gemara is labelled by its kind, as everything else.
    own = doors_of(tmp_path, "arc", hash="#see", view={"shape": "list"})
    daf = next(row for row in own["rows"] if row["id"] == "daf")
    assert "Gemara" not in daf["meta"]


def test_a_hebrew_text_on_the_aramaic_shelf_says_the_mix(tmp_path: Path) -> None:
    drawn = doors_of(tmp_path, "arc", hash="#see", view={"shape": "list"})
    rows = {row["id"]: row for row in drawn["rows"]}
    assert rows["lions-den"]["meta"].startswith("Hebrew text, with Aramaic")


def test_the_talmud_s_list_answers_on_the_hebrew_shelf_too(tmp_path: Path) -> None:
    """Today's daf links to it from either side; on the Hebrew shelf it lists the Gemara,
    labelled, and nothing written in Aramaic alone."""
    drawn = doors_of(tmp_path, "he", hash="#see/door/talmud", view={"shape": "list"})
    assert {row["id"] for row in drawn["rows"]} == {"daf", "honi"}
    assert all(row["meta"].startswith("Gemara · its Hebrew") for row in drawn["rows"])
