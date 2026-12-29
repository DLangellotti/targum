"""The yardsticks and the coverage measured on them (targum-internal#579, for #575).

Every row is synthetic: placeholder lemmas made of Hebrew letters, no sentence of any
text, no reader. The snapshot files go to a temporary directory, never the real one.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from targum import level
from targum.cli import app
from targum.tables import yardstick
from targum.tables.store import Contribution, Store

LETTERS = "אבגדהוזחטיכלמנסעפצקרשת"


def _lemma(index: int) -> str:
    """A distinct made-up lemma for each index, three letters long."""
    a, rest = divmod(index, len(LETTERS) ** 2)
    b, c = divmod(rest, len(LETTERS))
    return LETTERS[a % len(LETTERS)] + LETTERS[b] + LETTERS[c]


def _counts(lemmas: int, *, scale: int = 1000) -> dict[tuple[str, str], int]:
    """A Zipf-shaped register: lemma i counted scale*… / (i+1) times, as nouns, plus a
    function word and a name that are counted but never weighed."""
    counts = {(_lemma(i), "NOUN"): max(1, scale * 100 // (i + 1)) for i in range(lemmas)}
    counts[("של", "ADP")] = scale * 500
    counts[("<NAME>", "PROPN")] = scale * 300
    return counts


def _store(tmp_path: Path, register: str = "news", lemmas: int = 400, scale: int = 1000) -> Store:
    store = Store(tmp_path / "corpus.db")
    store.write(
        Contribution(
            table="words",
            register=register,
            unit=f"unit-{register}-{scale}",
            source=f"synthetic:{register}",
            licence="CC0",
            tool="test/1",
            rule="words/1",
        ),
        _counts(lemmas, scale=scale),
    )
    return store


NOW = datetime(2026, 10, 30, 12, tzinfo=UTC)


def test_a_snapshot_is_the_registers_content_lemmas_weighted_to_one(tmp_path: Path) -> None:
    store = _store(tmp_path)
    done = yardstick.write(store, "news", tmp_path / "tables", now=NOW)
    assert done.outcome == "written" and done.version == 1
    assert done.file == tmp_path / "tables" / "yardstick-news-v1.json"
    raw = json.loads(done.file.read_text(encoding="utf-8"))
    assert raw["register"] == "news" and raw["version"] == 1 and raw["rule"] == yardstick.RULE
    assert abs(sum(raw["weights"].values()) - 1) < 1e-9
    assert "של" not in raw["weights"], "a function word is counted, never weighed"
    assert "<NAME>" not in raw["weights"], "and a name is no word to know"
    assert raw["provenance"][0]["licence"] == "CC0"
    assert raw["provenance"][0]["sources"] == ["synthetic:news"]


def test_known_top_lemmas_give_their_share_and_a_function_word_moves_nothing(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    yardstick.write(store, "news", tmp_path / "tables", now=NOW)
    stick = yardstick.load("news", tmp_path / "tables")
    assert stick is not None
    counts = {key: n for (key, pos), n in _counts(400).items() if pos == "NOUN"}
    total = sum(counts.values())
    top = [_lemma(i) for i in range(10)]
    expected = sum(counts[one] for one in top) / total
    share = level.coverage_on("news", top, tmp_path / "tables")
    assert share == pytest.approx(expected)
    assert level.coverage_on("news", [*top, "של"], tmp_path / "tables") == share
    assert level.coverage_on("news", [], tmp_path / "tables") == 0
    everything = [_lemma(i) for i in range(400)]
    assert level.coverage_on("news", everything, tmp_path / "tables") == pytest.approx(1)


def test_a_pointed_headword_meets_the_lists_bare_lemma(tmp_path: Path) -> None:
    store = _store(tmp_path)
    yardstick.write(store, "news", tmp_path / "tables", now=NOW)
    pointed = _lemma(0)[0] + "ָ" + _lemma(0)[1:]
    assert level.coverage_on("news", [pointed], tmp_path / "tables") == level.coverage_on(
        "news", [_lemma(0)], tmp_path / "tables"
    )


def test_a_register_with_no_snapshot_is_absent_not_nought(tmp_path: Path) -> None:
    store = _store(tmp_path)
    yardstick.write_all(store, tmp_path / "tables", now=NOW)
    assert level.coverage_on("bible", [_lemma(0)], tmp_path / "tables") is None
    assert level.coverage_days("bible", [], began=0, where=tmp_path / "tables") is None
    assert level.coverage_on("scenes", [_lemma(0)], tmp_path / "tables") is None


def test_a_register_under_the_floor_gets_no_list(tmp_path: Path) -> None:
    store = _store(tmp_path, lemmas=5, scale=1)
    done = yardstick.write(store, "news", tmp_path / "tables", now=NOW)
    assert done.outcome == "short" and done.file is None
    assert yardstick.versions("news", tmp_path / "tables") == []


def test_scenes_and_the_weekly_are_never_a_yardstick(tmp_path: Path) -> None:
    store = _store(tmp_path, register="scenes")
    _store(tmp_path, register="weekly")
    done = yardstick.write_all(store, tmp_path / "tables", now=NOW)
    assert {one.register for one in done} == {
        "news",
        "bible",
        "literature",
        "conversation",
        "social",
        "video",
        "television",
        "podcasts",
        "everyday",
        "imports",
        "ru:conversation",
        "ru:news",
        "fr:conversation",
        "fr:news",
    }
    assert all(one.outcome == "short" for one in done), "they are all empty here"


def test_what_learners_bring_is_offered_once_its_pool_crosses_the_floor(tmp_path: Path) -> None:
    """design.md §12, "What learners bring is counted in the tables, never kept"
    (2026-11-01): the imports pool gets a list, and so a place in the picker, by the same
    50,000-word floor as any register; every row of it already stands on ten readers."""
    from targum.tables import imports

    store = Store(tmp_path / "corpus.db")
    where = tmp_path / "tables"
    made = [imports._contribution("words")]
    store.replace_pool(made, {made[0].id: _counts(20, scale=10)})
    assert yardstick.write(store, "imports", where, now=NOW).outcome == "short"
    assert yardstick.load("imports", where) is None, "absent from the picker, never 0%"
    store.replace_pool(made, {made[0].id: _counts(400)})
    assert yardstick.write(store, "imports", where, now=NOW).outcome == "written"
    stick = yardstick.load("imports", where)
    assert stick is not None and "של" not in stick.weights


def test_a_list_stands_until_the_month_turns(tmp_path: Path) -> None:
    store = _store(tmp_path)
    where = tmp_path / "tables"
    assert yardstick.write(store, "news", where, now=NOW).outcome == "written"
    # More counts arrive the same month: the list a reader is measured on stays put.
    _store(tmp_path, scale=2000)
    later = datetime(2026, 10, 31, 2, tzinfo=UTC)
    assert yardstick.write(store, "news", where, now=later).outcome == "held"
    turned = datetime(2026, 11, 1, 2, 30, tzinfo=UTC)
    done = yardstick.write(store, "news", where, now=turned)
    assert done.outcome == "written" and done.version == 2
    assert yardstick.load("news", where).version == 2  # type: ignore[union-attr]
    # Nothing new by December: the same list is never written twice.
    december = datetime(2026, 12, 1, 2, 30, tzinfo=UTC)
    assert yardstick.write(store, "news", where, now=december).outcome == "unchanged"
    assert [v for v, _ in yardstick.versions("news", where)] == [1, 2]


def test_force_writes_now(tmp_path: Path) -> None:
    store = _store(tmp_path)
    where = tmp_path / "tables"
    yardstick.write(store, "news", where, now=NOW)
    _store(tmp_path, scale=3000)
    assert yardstick.write(store, "news", where, force=True, now=NOW).outcome == "written"


DAY = 86_400_000
BEGAN = int(datetime(2026, 10, 1, tzinfo=UTC).timestamp() * 1000)


def test_history_is_base_plus_gains_and_recomputes_to_the_same_numbers(tmp_path: Path) -> None:
    store = _store(tmp_path)
    where = tmp_path / "tables"
    yardstick.write(store, "news", where, now=NOW)
    dated: list[tuple[str, int | None]] = [(_lemma(i), None) for i in range(5)]
    dated += [(_lemma(5), BEGAN + 2 * DAY), (_lemma(6), BEGAN + 2 * DAY + 5)]
    dated += [(_lemma(7), BEGAN + 9 * DAY), ("של", BEGAN + 9 * DAY)]
    got = level.coverage_days("news", dated, began=BEGAN, where=where)
    assert got is not None
    assert got["base"] == pytest.approx(
        level.coverage_on("news", [_lemma(i) for i in range(5)], where)
    )
    assert [day["day"] for day in got["days"]] == ["2026-10-03", "2026-10-10"]
    # Each day's point is the share of the words known by then, measured afresh.
    by_then = got["base"] + got["days"][0]["gain"]
    assert by_then == pytest.approx(level.coverage_on("news", [_lemma(i) for i in range(7)], where))
    assert got["share"] == pytest.approx(by_then + got["days"][1]["gain"])
    assert got["share"] == pytest.approx(
        level.coverage_on("news", [one for one, _ in dated], where)
    )
    again = level.coverage_days("news", list(reversed(dated)), began=BEGAN, where=where)
    assert again == got, "the same snapshot gives the same points"


def test_a_word_known_before_the_record_began_is_in_the_base(tmp_path: Path) -> None:
    store = _store(tmp_path)
    where = tmp_path / "tables"
    yardstick.write(store, "news", where, now=NOW)
    got = level.coverage_days("news", [(_lemma(0), BEGAN - DAY)], began=BEGAN, where=where)
    assert got is not None and got["days"] == [] and got["base"] == got["share"] > 0


def test_the_snapshot_command_writes_and_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = _store(tmp_path)
    monkeypatch.setenv("TARGUM_LEDGER", str(store.file))
    result = CliRunner().invoke(app, ["tables", "snapshot", "--out", str(tmp_path / "out")])
    assert result.exit_code == 0, result.output
    assert "news: wrote v1" in result.output
    assert "bible: not yet" in result.output
    assert (tmp_path / "out" / "yardstick-news-v1.json").is_file()


def test_the_directory_follows_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TARGUM_TABLES_DIR", str(tmp_path / "here"))
    assert yardstick.directory() == tmp_path / "here"


def test_the_account_gives_each_known_word_with_its_date(tmp_path: Path) -> None:
    from targum.accounts import Store as Accounts

    store = Accounts(tmp_path / "db")
    person, _ = store.finish_sign_in(store.start_sign_in("r@example.com"))  # type: ignore[misc]
    began = store.began()

    def word(lemma: str, status: int, seen: int, band: str = "") -> dict[str, object]:
        return {
            "language": "he",
            "lemma": lemma,
            "status": status,
            "at": seen,
            "seen": seen,
            "band": band,
        }

    store.push(
        person,
        {
            "words": [
                word("ים", 9, began - DAY),
                word("ספר", 9, began + 10),
                word("בית", 2, began + 20),
                word("משה", 9, began + 30, band="name"),
            ]
        },
    )
    assert sorted(store.known_dated(person.id, "he")) == sorted([("ים", None), ("ספר", began + 10)])
    assert store.known_dated(None, "he") == []


def _pool(store: Store, counts: dict[tuple[str, str], int], register: str = "news") -> None:
    from targum.tables import imports

    one = imports._contribution("words", register)
    store.replace_pool([one], {one.id: counts})


def test_the_news_readers_bring_is_blended_into_news_past_its_floor(tmp_path: Path) -> None:
    """David, 2026-11-01: past 200,000 content words the news readers brought is mixed into
    the news list, by its share of the two together, and never more than half of it."""
    store = _store(tmp_path, register="news")
    _store(tmp_path, register="literature")
    alone = yardstick.build(store, "news")
    assert alone is not None and "blend" not in alone

    # A pool under the floor changes nothing, not even the digest.
    _pool(store, {("פול", "NOUN"): yardstick.BLEND_FLOOR - 1})
    under = yardstick.build(store, "news")
    assert under is not None and under["digest"] == alone["digest"]
    assert "פול" not in under["weights"]

    # Past it, the pool's words come into the list at its share, capped at half.
    _pool(store, {("פול", "NOUN"): yardstick.BLEND_FLOOR * 100})
    blended = yardstick.build(store, "news")
    assert blended is not None
    assert blended["blend"]["imports_share"] == yardstick.BLEND_CAP
    assert blended["weights"]["פול"] == pytest.approx(0.5)
    assert sum(blended["weights"].values()) == pytest.approx(1.0)
    assert blended["digest"] != alone["digest"]
    assert any(row["tool"].startswith("imports/") for row in blended["provenance"])

    # Literature, the Bible and conversation are never blended, and what readers brought
    # that sorts into no register never reaches news.
    literature = yardstick.build(store, "literature")
    assert literature is not None and "פול" not in literature["weights"]
    assert "blend" not in literature
    _pool(store, {("זרזיר", "NOUN"): yardstick.BLEND_FLOOR * 100}, register="imports")
    news = yardstick.build(store, "news")
    assert news is not None and "זרזיר" not in news["weights"] and "blend" not in news


def test_the_modern_registers_are_what_readers_brought_of_each(tmp_path: Path) -> None:
    """Social, video, podcasts and everyday are lists of their own, made of what readers
    brought of each, and appear by the same 50,000-word floor."""
    store = Store(tmp_path / "corpus.db")
    where = tmp_path / "tables"
    _pool(store, _counts(20, scale=10), register="social")
    assert yardstick.write(store, "social", where, now=NOW).outcome == "short"
    _pool(store, _counts(400), register="video")
    assert yardstick.write(store, "video", where, now=NOW).outcome == "written"
    assert yardstick.load("social", where) is None
    video = yardstick.load("video", where)
    assert video is not None and "של" not in video.weights
    # The pool is made again each night: social's rows went with last night's.
    assert yardstick.build(store, "podcasts") is None


def test_television_is_a_list_of_its_own_and_online_video_takes_it_in(tmp_path: Path) -> None:
    """David, 2026-12-29: the broadcasters' news and series are television, and stay
    online video too, so the video list did not shrink when television got its own."""
    store = _store(tmp_path, register="television")
    where = tmp_path / "tables"
    assert yardstick.write(store, "television", where, now=NOW).outcome == "written"
    television = yardstick.load("television", where)
    assert television is not None and television.weights
    video = yardstick.build(store, "video")
    assert video is not None, "online video holds the television counts too"
    assert set(video["weights"]) == set(television.weights)
    assert any("synthetic:television" in row["sources"] for row in video["provenance"]), (
        "and says so in its provenance"
    )
    assert yardstick.build(store, "podcasts") is None


def test_a_small_pool_is_blended_by_its_size() -> None:
    assert yardstick.blend_share(1_000_000, yardstick.BLEND_FLOOR - 1) == 0.0
    assert yardstick.blend_share(800_000, 200_000) == pytest.approx(0.2)
    assert yardstick.blend_share(100_000, 900_000) == yardstick.BLEND_CAP
    assert yardstick.blend_share(0, 900_000) == 0.0


def test_another_languages_list_is_its_own_file_and_its_own_counts(tmp_path: Path) -> None:
    """targum-internal#752: Russian conversation is filed `ru:conversation` and written
    to `yardstick-ru-conversation-v1.json`; it reads none of Hebrew's counts, and
    Hebrew's list reads none of its."""
    from targum.tables import registers

    store = _store(tmp_path, register="ru:conversation")
    _store(tmp_path, register="conversation", lemmas=5, scale=1)
    where = tmp_path / "tables"
    done = yardstick.write(store, "ru:conversation", where, now=NOW)
    assert done.outcome == "written"
    assert done.file == where / "yardstick-ru-conversation-v1.json"
    assert yardstick.write(store, "conversation", where, now=NOW).outcome == "short"
    assert yardstick.versions("conversation", where) == []
    assert [v for v, _ in yardstick.versions("ru:conversation", where)] == [1]
    stick = yardstick.load("ru:conversation", where)
    assert stick is not None and stick.register == "ru:conversation"
    assert yardstick.load("conversation", where) is None
    assert level.coverage_on("ru:conversation", [_lemma(0)], where) == pytest.approx(
        stick.weights[_lemma(0)]
    )
    assert registers.picker("ru") == ("ru:conversation", "ru:news")
    assert registers.picker("fr-FR") == ("fr:conversation", "fr:news")
    assert registers.picker("it") == ()
    assert registers.picker("he") == registers.PICKER
    assert registers.bare_register("ru:news") == "news"
    assert registers.bare_register("imports:news") == "imports:news"
    assert yardstick.load("it:conversation", where) is None, "no picker, no list"


def test_a_hebrew_list_past_its_first_version_still_loads(tmp_path: Path) -> None:
    """qa-claude on targum#1343: the file pattern that takes `ru-conversation` still takes
    every Hebrew name, past v9 too."""
    where = tmp_path / "tables"
    where.mkdir()
    for name in ("yardstick-news-v12.json", "yardstick-imports-v3.json"):
        (where / name).write_text(
            json.dumps({"made_at": "2026-11-01", "weights": {"ספר": 1.0}}), encoding="utf-8"
        )
    news = yardstick.load("news", where)
    assert news is not None and news.version == 12
    imports = yardstick.load("imports", where)
    assert imports is not None and imports.version == 3
    assert yardstick.load("ru:news", where) is None


def _sourced(tmp_path: Path, register: str, source: str, scale: int = 1000) -> Store:
    """A ledger holding one register's counts from one named source."""
    store = Store(tmp_path / "corpus.db")
    store.write(
        Contribution(
            table="words",
            register=register,
            unit=f"unit-{source}-{scale}",
            source=source,
            licence="CC0",
            tool="test/1",
            rule="words/1",
        ),
        _counts(400, scale=scale),
    )
    return store


TURNED = datetime(2026, 12, 1, 2, 30, tzinfo=UTC)


def test_a_list_is_kept_where_this_ledger_lacks_one_of_its_sources(tmp_path: Path) -> None:
    """qa-claude on targum#1343 and #1345: a list made on the laptop from an outside
    corpus, copied to a box whose ledger never held the corpus, is kept at the month's
    turn rather than rebuilt without it."""
    where = tmp_path / "tables"
    laptop = _sourced(tmp_path / "laptop", "ru:conversation", "opus-ru")
    assert yardstick.write(laptop, "ru:conversation", where, now=NOW).outcome == "written"
    box = _sourced(tmp_path / "box", "ru:conversation", "box-own", scale=3000)
    kept = yardstick.write(box, "ru:conversation", where, now=TURNED)
    assert kept.outcome == "kept" and kept.version == 1
    assert yardstick.missing_sources(box, "ru:conversation", _last(where)) == ["opus-ru"]
    assert [v for v, _ in yardstick.versions("ru:conversation", where)] == [1]


def _last(where: Path) -> dict[str, Any]:
    return json.loads(yardstick.versions("ru:conversation", where)[-1][1].read_text("utf-8"))


def test_force_writes_over_a_missing_source(tmp_path: Path) -> None:
    where = tmp_path / "tables"
    yardstick.write(
        _sourced(tmp_path / "a", "ru:conversation", "opus-ru"), "ru:conversation", where, now=NOW
    )
    box = _sourced(tmp_path / "b", "ru:conversation", "box-own", scale=1500)
    assert yardstick.write(box, "ru:conversation", where, now=TURNED).outcome == "kept"
    done = yardstick.write(box, "ru:conversation", where, force=True, now=TURNED)
    assert done.outcome == "written" and done.version == 2


def test_a_changed_rule_writes_over_a_missing_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    where = tmp_path / "tables"
    yardstick.write(
        _sourced(tmp_path / "a", "ru:conversation", "opus-ru"), "ru:conversation", where, now=NOW
    )
    monkeypatch.setattr(yardstick, "RULE", "yardstick/2")
    box = _sourced(tmp_path / "b", "ru:conversation", "box-own")
    assert yardstick.write(box, "ru:conversation", where, now=TURNED).outcome == "written"


def test_a_fixed_corpus_that_shrinks_after_a_rule_change_gets_the_new_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Hebrew's Bible, literature and conversation are fixed corpora: a rule or annotator
    change that lowers their counted words still gives them the new list, since every
    source is still here."""
    where = tmp_path / "tables"
    store = _sourced(tmp_path, "bible", "oshb", scale=2000)
    first = yardstick.write(store, "bible", where, now=NOW)
    assert first.outcome == "written"
    smaller = _sourced(tmp_path / "re", "bible", "oshb", scale=1000)
    done = yardstick.write(smaller, "bible", where, now=TURNED)
    assert done.outcome == "written" and done.tokens < first.tokens
    monkeypatch.setattr(yardstick, "RULE", "yardstick/2")
    again = yardstick.write(
        _sourced(tmp_path / "re2", "bible", "oshb", scale=500), "bible", where, now=TURNED
    )
    assert again.outcome == "written"


def test_a_list_made_of_what_readers_bring_may_shrink(tmp_path: Path) -> None:
    from targum.tables import imports

    where = tmp_path / "tables"
    store = Store(tmp_path / "corpus.db")
    made = [imports._contribution("words")]
    store.replace_pool(made, {made[0].id: _counts(400, scale=2000)})
    assert yardstick.write(store, "imports", where, now=NOW).outcome == "written"
    store.replace_pool(made, {made[0].id: _counts(400, scale=1000)})
    turned = datetime(2026, 12, 1, 2, 30, tzinfo=UTC)
    assert yardstick.write(store, "imports", where, now=turned).outcome == "written"


def test_write_all_keeps_a_list_whose_counts_fall_under_the_floor(tmp_path: Path) -> None:
    where = tmp_path / "tables"
    yardstick.write(
        _store(tmp_path / "a", register="ru:conversation"), "ru:conversation", where, now=NOW
    )
    few = _store(tmp_path / "b", register="ru:conversation", lemmas=5, scale=1)
    turned = datetime(2026, 12, 1, 2, 30, tzinfo=UTC)
    done = {one.register: one for one in yardstick.write_all(few, where, now=turned)}
    assert done["ru:conversation"].outcome == "short"
    stick = yardstick.load("ru:conversation", where)
    assert stick is not None and stick.version == 1, "the list stands; nothing is written"


def test_a_dialogue_dash_is_not_part_of_a_lemma(tmp_path: Path) -> None:
    """Subtitles open a line of dialogue with a dash, and 43 Russian lemmas kept it."""
    store = _store(tmp_path, register="ru:conversation")
    store.write(
        Contribution(
            table="words",
            register="ru:conversation",
            unit="unit-dashes",
            source="synthetic:dashes",
            licence="CC0",
            tool="test/1",
            rule="words/1",
        ),
        {("-знать", "VERB"): 30_000, ("знать", "VERB"): 10_000, ("\u2014", "NOUN"): 5},
    )
    done = yardstick.write(store, "ru:conversation", tmp_path / "tables", now=NOW)
    raw = json.loads(done.file.read_text(encoding="utf-8"))  # type: ignore[union-attr]
    assert "-знать" not in raw["weights"] and "" not in raw["weights"]
    assert raw["weights"]["знать"] == pytest.approx(40_000 / raw["tokens"])


def test_a_push_carries_another_languages_corpus_counts(tmp_path: Path) -> None:
    """The way a laptop-counted list reaches the box is `tables push`: its counts travel,
    so the box's own snapshot makes the same list."""
    laptop = _store(tmp_path / "laptop", register="ru:conversation")
    box = Store(tmp_path / "box" / "corpus.db")
    result = box.import_rows(laptop.export("laptop"))
    assert result.added == 1 and result.refused == 0
    mine = yardstick.build(laptop, "ru:conversation")
    theirs = yardstick.build(box, "ru:conversation")
    assert mine is not None and theirs is not None
    assert mine["digest"] == theirs["digest"]
