"""Home's Continue — what it holds, run rather than read (`home.js`, 2026-10-08).

One text, one card. A place is matched to its text by the hash it was left under, and by
the folder its address names when that hash is gone: a rebuild gives a text a new hash,
and every place left before it keeps the old one.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import pytest

HARNESS = Path(__file__).resolve().parent / "js" / "home.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def gather(**payload: Any) -> list[dict[str, Any]]:
    with tempfile.TemporaryDirectory() as where:
        written = Path(where) / "payload.json"
        written.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        done = subprocess.run(
            ["node", str(HARNESS), str(written)], capture_output=True, text=True, timeout=60
        )
    assert done.returncode == 0, done.stderr
    result: list[dict[str, Any]] = json.loads(done.stdout)
    return result


def video(document: str = "now") -> dict[str, Any]:
    return {
        "name": "da0mnhlnbhk-he",
        "document": document,
        "title": "שיחה על הבוקר",
        "language": "he",
        "video": True,
        "sections": 6,
        "built": 1,
    }


def place(hash_: str, at: int, part: int, **fields: Any) -> dict[str, Any]:
    return {
        "hash": hash_,
        "at": at,
        "section": str(part),
        "path": f"/reader/da0mnhlnbhk-he/reader/sec-{part:04d}.html",
        "seconds": 0,
        "title": "",
        "language": "",
        **fields,
    }


def test_places_left_before_a_rebuild_are_one_card_with_its_text() -> None:
    """What David saw on 2026-10-11: one video, six parts, three cards — two of them a
    thumbnail, "Text" and no title, because their hashes were from before a rebuild."""
    cards = gather(
        readers=[video("now")],
        places=[
            place("cd3e", 300, 2),
            place("2fac", 200, 2),
            place("2ffe", 100, 1, title="שיחה על הבוקר", language="he"),
        ],
    )
    assert len(cards) == 1
    assert cards[0]["reader"] == "now", "the card carries the text on the shelf"
    assert cards[0]["place"]["path"].endswith("sec-0002.html"), "the newest place leads"


def test_a_place_under_the_current_hash_is_not_drawn_twice() -> None:
    cards = gather(readers=[video("now")], places=[place("old", 300, 3), place("now", 200, 2)])
    assert [card["reader"] for card in cards] == ["now"]
    assert cards[0]["place"]["hash"] == "old"


def test_a_place_with_no_text_and_no_title_is_left_out() -> None:
    """A card with nothing to say what it is helps nobody back to it."""
    stranger = place("gone", 300, 2)
    stranger["path"] = "/reader/elsewhere/reader/sec-0002.html"
    titled = place("kept", 200, 1, title="Ruth", language="he")
    titled["path"] = "/reader/ruth/reader/sec-0001.html"
    cards = gather(readers=[], places=[stranger, titled])
    assert [card["place"]["hash"] for card in cards] == ["kept"]


def article(chapters: int = 4) -> dict[str, Any]:
    return {
        "name": "hapoel-he",
        "document": "hapoel",
        "title": "הפועל חולון",
        "language": "he",
        "built": 1,
        "chapters": [
            {"number": n, "file": f"sec-{n:04d}.html", "ready": True}
            for n in range(1, chapters + 1)
        ],
    }


def next_part(reader: dict[str, Any], place: dict[str, Any], docs: dict[str, Any]) -> Any:
    with tempfile.TemporaryDirectory() as where:
        written = Path(where) / "payload.json"
        written.write_text(
            json.dumps({"next": {"reader": reader, "place": place, "docs": docs}}),
            encoding="utf-8",
        )
        done = subprocess.run(
            ["node", str(HARNESS), str(written)], capture_output=True, text=True, timeout=60
        )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_a_finished_chapter_is_not_where_the_card_picks_up() -> None:
    """QA, 2026-10-12: "Pick up at chapter 1" under the line that said chapter 1 was just
    finished, and still after reloads. A finish leaves the place where Done was pressed,
    so the record of finished parts says the place is behind them: the card goes on to
    the next part not finished."""
    here = {"section": "1", "path": "/reader/hapoel-he/reader/sec-0001.html"}
    finished = {"hapoel": {"sections": {"1": 1000}}}
    assert next_part(article(), here, finished) == {
        "n": 2,
        "path": "/reader/hapoel-he/reader/sec-0002.html",
    }
    # Part 2 already finished too: on to 3.
    both = {"hapoel": {"sections": {"1": 1000, "2": 900}}}
    assert next_part(article(), here, both)["n"] == 3
    # Not finished: the place stands.
    assert next_part(article(), here, {}) is None
    # The last part finished: nothing ahead, the place stands.
    last = {"section": "4", "path": "/reader/hapoel-he/reader/sec-0004.html"}
    assert next_part(article(), last, {"hapoel": {"sections": {"4": 1}}}) is None


def portion_place(at: int, **fields: Any) -> dict[str, Any]:
    return {
        "section": "1",
        "path": "/parasha/read/noach/reader/sec-0001.html",
        "segment": "",
        "seconds": 0,
        "at": at,
        **fields,
    }


def test_a_portion_read_here_heads_continue() -> None:
    """QA, 2026-10-12: Noach read from the Library, and no card carried it. A portion is
    not on the shelf, so its card is named by its place, and this browser's place carries
    no title: the reader writes the part, not the name. The name comes from this
    browser's own record of the text, or the account's row. (Once the record says the
    portion is done, it leaves Continue: the test after the next.)"""
    stored = {
        "targum:places": json.dumps({"noach": portion_place(5000)}),
        "targum:docs": json.dumps({"noach": {"title": "נֹחַ", "language": "he"}}),
    }
    cards = gather(readers=[video("now")], opened={"now": 100}, stored=stored, account=[])
    assert cards[0]["place"] == {
        "hash": "noach",
        "path": "/parasha/read/noach/reader/sec-0001.html",
        "title": "נֹחַ",
    }
    # Named only by the account: its row is older than this browser's place, and still
    # gives the card its name.
    named = {"targum:places": json.dumps({"noach": portion_place(500)})}
    account = [{"hash": "noach", **portion_place(400), "title": "נֹחַ", "language": "he"}]
    cards = gather(readers=[], stored=named, account=account)
    assert [card["place"]["title"] for card in cards] == ["נֹחַ"]


def test_continue_holds_only_what_is_not_finished() -> None:
    """David, 2026-11-20 (targum-internal#695, #703 P2-16): a finished text leaves
    Continue. It said "Pick up at chapter 4" over a text finished at chapter 4 of 4.
    Finished is what the shelf's row says Finished: every part in `targum:docs`, or the
    whole marked done."""
    done = {"name": "ruth-he", "document": "ruth", "title": "רות", "language": "he", "sections": 4}
    reading = {**article(), "built": 0}
    docs = {
        "ruth": {"sections": {"1": 1, "2": 2, "3": 3, "4": 4}},
        "hapoel": {"sections": {"1": 1}},
    }
    one = {"targum:docs": json.dumps(docs)}
    places = [
        {**place("ruth", 300, 4), "path": "/reader/ruth-he/reader/sec-0004.html"},
        {**place("hapoel", 200, 1), "path": "/reader/hapoel-he/reader/sec-0001.html"},
    ]
    cards = gather(readers=[done, reading], places=places, stored=one)
    assert [card["reader"] for card in cards] == ["hapoel"]
    # Opened with no place, and finished: no card either.
    cards = gather(readers=[done, reading], opened={"ruth": 500, "hapoel": 100}, stored=one)
    assert [card["reader"] for card in cards] == ["hapoel"]
    # Everything finished: Continue is empty, and the suggestion stands alone.
    docs["hapoel"] = {"sections": {"1": 1}, "done": 9}
    every = {"targum:docs": json.dumps(docs)}
    assert gather(readers=[done, reading], places=places, stored=every) == []


def test_a_finished_portion_leaves_continue() -> None:
    """A portion is not on the shelf, so its own record says it is finished, as the
    shelf's row for it does."""
    stored = {
        "targum:places": json.dumps({"noach": portion_place(5000)}),
        "targum:docs": json.dumps({"noach": {"title": "נֹחַ", "language": "he", "done": 6000}}),
    }
    cards = gather(readers=[video("now")], opened={"now": 100}, stored=stored, account=[])
    assert [card["reader"] for card in cards] == ["now"]


# -- Your path (targum-internal#777, step 4) ------------------------------------------------


def where_on(path: dict[str, Any], finished: list[str], level: dict[str, Any] | None = None) -> Any:
    with tempfile.TemporaryDirectory() as where:
        written = Path(where) / "payload.json"
        written.write_text(
            json.dumps({"pathNext": {"path": path, "finished": finished, "level": level}}),
            encoding="utf-8",
        )
        done = subprocess.run(
            ["node", str(HARNESS), str(written)], capture_output=True, text=True, timeout=60
        )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def a_set(set_id: str, n: int) -> dict[str, Any]:
    return {
        "id": set_id,
        "kind": "set",
        "name": set_id,
        "members": [{"id": f"{set_id}-{i}", "title": f"{set_id} {i}"} for i in range(1, n + 1)],
    }


ARAMAIC = {
    "id": "aramaic",
    "steps": [a_set("onkelos-starter", 3), a_set("aramaic-prayers", 2), a_set("daf-berakhot", 1)],
}
MODERN = {
    "id": "modern",
    "steps": [
        a_set("scenes", 4),
        {"id": "level-A1", "kind": "level", "level": "A1"},
        {"id": "level-A2", "kind": "level", "level": "A2"},
        {"id": "level-B1", "kind": "level", "level": "B1"},
    ],
}


def test_next_is_the_first_unfinished_text_of_the_first_unfinished_set() -> None:
    fresh = where_on(ARAMAIC, [])
    assert fresh == {
        "step": "onkelos-starter",
        "next": "onkelos-starter-1",
        "read": 0,
        "of": 3,
        "after": "aramaic-prayers",
        "done": False,
    }
    # Finished out of order: the next is still the first one not finished.
    skipped = where_on(ARAMAIC, ["onkelos-starter-1", "onkelos-starter-3"])
    assert (skipped["next"], skipped["read"]) == ("onkelos-starter-2", 2)


def test_a_finished_set_passes_to_the_next_and_the_last_says_nothing_after() -> None:
    finished = ["onkelos-starter-1", "onkelos-starter-2", "onkelos-starter-3"]
    on = where_on(ARAMAIC, finished)
    assert (on["step"], on["next"], on["after"]) == (
        "aramaic-prayers",
        "aramaic-prayers-1",
        "daf-berakhot",
    )
    last = where_on(ARAMAIC, [*finished, "aramaic-prayers-1", "aramaic-prayers-2"])
    assert (last["step"], last["next"], last["after"]) == ("daf-berakhot", "daf-berakhot-1", None)
    done = where_on(
        ARAMAIC, [*finished, "aramaic-prayers-1", "aramaic-prayers-2", "daf-berakhot-1"]
    )
    assert done["done"] is True and done["step"] is None


def test_the_modern_path_leaves_the_scenes_at_b1_and_starts_at_the_readers_level() -> None:
    assert where_on(MODERN, [])["step"] == "scenes"
    assert where_on(MODERN, [], {"letter": "ב", "cefr": "A2"})["step"] == "scenes"
    # From gimel the scenes are behind the reader (`PAST_THE_SCENES`), and the levels below
    # theirs too.
    past = where_on(MODERN, [], {"letter": "ג", "cefr": "B1"})
    assert (past["step"], past["after"]) == ("level-B1", None)
    # Every scene read: the first level, or the reader's own.
    scenes = [f"scenes-{i}" for i in range(1, 5)]
    assert where_on(MODERN, scenes)["step"] == "level-A1"
    assert where_on(MODERN, scenes, {"letter": "ב+", "cefr": "A2+"})["step"] == "level-A2"


# -- Continue follows the taps (targum-internal#777, step 5) -------------------------------


def daf(document: str = "daf") -> dict[str, Any]:
    return {
        "name": "daf-berakhot-arc",
        "document": document,
        "title": "ברכות ב.",
        "language": "arc",
        "entry": "daf-berakhot-2a-2b",
        "sections": 2,
        "built": 1,
    }


def test_a_text_comes_under_a_language_once_its_words_were_tapped_there() -> None:
    places = [
        {
            "hash": "daf",
            "at": 300,
            "section": "1",
            "path": "/reader/daf-berakhot-arc/reader/sec-0001.html",
            "seconds": 0,
            "title": "",
            "language": "arc",
        }
    ]
    # On the Aramaic side, as before.
    assert [card["reader"] for card in gather(readers=[daf()], places=places, code="arc")] == [
        "daf"
    ]
    # Not on the Hebrew side until a word of it was looked up or saved in Hebrew.
    assert gather(readers=[daf()], places=places, code="he") == []
    tapped = {"targum:tapped": json.dumps({"daf": {"he": 1700000000000}})}
    cards = gather(readers=[daf()], places=places, code="he", stored=tapped)
    assert [card["reader"] for card in cards] == ["daf"]
    # A tap in Aramaic says nothing about Hebrew.
    only_arc = {"targum:tapped": json.dumps({"daf": {"arc": 1700000000000}})}
    assert gather(readers=[daf()], places=places, code="he", stored=only_arc) == []
