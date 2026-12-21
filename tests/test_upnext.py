"""Up next after a whole text: three texts at the reader's own level (design.md §12,
"Up next is three texts at the reader's own level", 2026-12-21). David was offered "The
easiest text in the library" after an upload he knew 79% of (2026-12-17)."""

from __future__ import annotations

from pathlib import Path

import pytest
import test_serve
from test_reading_line import built, word
from test_serve import Postbox, call, sign_in

from targum import catalogue, coverage, upnext
from targum.catalogue import Entry, Register

KNOWN = 9
served = test_serve.served
postbox = test_serve.postbox

#: A hundred words the reader knows, shared by every text, and a pool each text draws
#: its unknown words from, so a text's share is set by how many it draws.
COMMON = [f"מילה{i:03d}" for i in range(100)]


def text(unknown: int, tag: str, extra: list[str] | None = None) -> list[str]:
    return COMMON + [f"{tag}{i:03d}" for i in range(unknown)] + list(extra or [])


def entry(entry_id: str, register: Register = Register.modern, words: int = 400) -> Entry:
    return Entry(
        id=entry_id,
        title=entry_id,
        author="",
        language="he",
        source=f"test:{entry_id}",
        blurb="",
        words=words,
        register=register,
    )


def marks() -> dict[str, int]:
    return dict.fromkeys(COMMON, KNOWN)


def world() -> tuple[list[Entry], coverage.Index]:
    # Shares, distinct words: 100 known of (100 + unknown).
    shapes = {
        "easy": text(2, "א"),  # 98%: too easy, offered as nothing
        "middle": text(17, "ב"),  # 85.5%: the level
        "high": text(12, "ג"),  # 89.3%: in range
        "playground": text(20, "ד", ["מגרש", "נדנדה", "מגלשה"]),  # 81.3%, alike
        "stretch": text(30, "ה"),  # 76.9%: the stretch
        "hard": text(40, "ו"),  # 71.4%: under the floor
    }
    index = coverage.build_index(shapes)
    return [entry(name) for name in shapes], index


def test_three_slots_each_a_different_text_in_its_own_range() -> None:
    entries, index = world()
    got = upnext.picks(
        entries,
        index,
        marks(),
        language="he",
        mine=[*COMMON, "מגרש", "נדנדה", "מגלשה", "כדור"],
    )
    assert [(pick.slot, pick.entry.id) for pick in got] == [
        ("like", "playground"),
        ("level", "middle"),
        ("stretch", "stretch"),
    ]
    for pick in got:
        assert pick.share >= upnext.FLOOR
    assert upnext.LOW <= got[0].share <= upnext.HIGH


def test_nothing_shared_is_no_like_slot_and_too_easy_is_never_offered() -> None:
    entries, index = world()
    got = upnext.picks(entries, index, marks(), language="he", mine=COMMON)
    assert [pick.slot for pick in got] == ["level", "stretch"], (
        "words every text has are not a likeness"
    )
    assert "easy" not in {pick.entry.id for pick in got}, "98% is way too easy (David)"


def test_finished_skipped_and_older_hebrew_are_left_out() -> None:
    entries, index = world()
    entries = [entry("middle", Register.biblical) if one.id == "middle" else one for one in entries]
    got = upnext.picks(
        entries,
        index,
        marks(),
        language="he",
        finished=entry("high"),
        skip=["stretch"],
    )
    ids = {pick.entry.id for pick in got}
    assert "middle" not in ids, "an older Hebrew waits for a reader who opened it"
    assert "high" not in ids and "stretch" not in ids
    opened = upnext.picks(entries, index, marks(), language="he", opened=frozenset({"biblical"}))
    assert "middle" in {pick.entry.id for pick in opened}


def test_a_reader_with_nothing_in_range_is_offered_nothing_rather_than_the_easiest() -> None:
    entries, index = world()
    assert upnext.picks(entries, index, {}, language="he") == []


def test_said_rounds_the_share_as_the_page_does() -> None:
    entries, index = world()
    (pick, *_) = upnext.picks(entries, index, marks(), language="he")
    from targum import level

    shown = upnext.said(pick, percent=level.known_percent)
    assert shown["slot"] == "level" and shown["known"] == 85 and shown["id"] == "middle"
    assert set(shown) == {"slot", "id", "title", "english", "minutes", "known"}


def test_the_finish_asks_the_server_for_this_reader(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    port, token, out = served
    entries, index = world()
    path = out / "lemmas.json"
    coverage.write_index(path, index)
    monkeypatch.setenv("TARGUM_CATALOGUE_LEMMAS", str(path))
    monkeypatch.setattr(catalogue, "everything", lambda: entries)
    built(out / "shared" / "upload", {1: [[word(lemma) for lemma in COMMON[:20]]]})
    cookie = sign_in(port, postbox)
    status, answer, _ = call(port, "POST", f"/up-next?k={token}", {"document": "book"})
    assert status == 401, "signed out, there is nobody to measure for"
    status, answer, _ = call(
        port, "POST", f"/up-next?k={token}", {"document": "book"}, cookie=cookie
    )
    assert status == 200 and answer == {"picks": []}, "nothing marked: nothing in range"
    call(
        port,
        "POST",
        f"/sync?k={token}",
        {
            "words": [
                {"language": "he", "lemma": lemma, "status": KNOWN, "at": 1, "seen": 1}
                for lemma in COMMON[20:]
            ]
        },
        cookie=cookie,
    )
    # The first twenty were just pressed on this page and are not synced yet.
    ask = {"document": "book", "known": COMMON[:20], "skip": ["stretch"]}
    status, answer, _ = call(port, "POST", f"/up-next?k={token}", ask, cookie=cookie)
    assert status == 200
    assert [(one["slot"], one["id"]) for one in answer["picks"]] == [("level", "middle")]
    assert answer["picks"][0]["known"] == 85
    status, answer, _ = call(
        port, "POST", f"/up-next?k={token}", {"document": "elsewhere"}, cookie=cookie
    )
    assert status == 200 and answer == {"picks": []}


def test_a_text_the_reader_finished_on_any_device_is_not_offered_again(
    served: tuple[int, str, Path], postbox: Postbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    port, token, out = served
    entries, index = world()
    path = out / "lemmas.json"
    coverage.write_index(path, index)
    monkeypatch.setenv("TARGUM_CATALOGUE_LEMMAS", str(path))
    monkeypatch.setattr(catalogue, "everything", lambda: entries)
    built(out / "shared" / "upload", {1: [[word(lemma) for lemma in COMMON[:20]]]})
    read = built(out / "shared" / "middle-he", {1: [[word("ב001")]]})
    (read / "document.json").write_text(
        json.dumps(
            {"title": "middle", "language": "he", "content_hash": "mid", "source": "test:middle"}
        ),
        encoding="utf-8",
    )
    cookie = sign_in(port, postbox)
    words = [
        {"language": "he", "lemma": lemma, "status": KNOWN, "at": 1, "seen": 1} for lemma in COMMON
    ]
    docs = [{"hash": "mid", "title": "middle", "language": "he", "opened": 5, "done": 6, "seen": 6}]
    status, said, _ = call(
        port, "POST", f"/sync?k={token}", {"words": words, "docs": docs}, cookie=cookie
    )
    assert status == 200, said
    status, answer, _ = call(
        port, "POST", f"/up-next?k={token}", {"document": "book"}, cookie=cookie
    )
    assert status == 200
    assert "middle" not in {one["id"] for one in answer["picks"]}
    assert [one["slot"] for one in answer["picks"]] == ["level", "stretch"]
