"""The Bavli's corpus (`talmud.build`) and its address, `/daf/<Tractate>/<amud>`
(David, 2026-12-02).

The run is driven with a builder that writes a reader the way the pipeline does, so what
is under test is the run's own work: what it asks for, what it skips, the checkpoint, the
index and the route. The real `Build` is asked for nothing here; what it is handed is.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from targum.accounts import Store
from targum.errors import TargumError
from targum.mail import ConsoleMailer
from targum.serve import Handler, Library
from targum.talmud import build, shas
from targum.talmud import hebrew as talmud_hebrew


def raw_index(name: str, first: str, last: str, order: int) -> dict[str, Any]:
    return {
        "title": name,
        "order": [order, 1],
        "schema": {
            "titles": [{"lang": "he", "text": name.upper(), "primary": True}],
            "lengths": [shas.amud_index(last), 10],
        },
        "alt_structs": {
            "Chapters": {
                "nodes": [
                    {
                        "wholeRef": f"{name} {first}:1-{last}:5",
                        "titles": [{"lang": "he", "text": "P"}],
                    }
                ]
            }
        },
    }


SMALL = {
    "Berakhot": ("2a", "3b", 1),
    "Shabbat": ("2a", "2b", 2),
}


class Built:
    """Stands in for `pipeline.Build`: records what it was handed, writes a reader."""

    made: list[dict[str, Any]] = []
    fail: dict[str, int] = {}

    def __init__(self, source: str, **given: Any) -> None:
        self.source = source
        self.given = given
        Built.made.append({"source": source, **given})

    def run(self) -> Any:
        ref = self.source.removeprefix("sefaria:arc:")
        if Built.fail.get(ref, 0) > 0:
            Built.fail[ref] -= 1
            raise TargumError("Sefaria did not answer.", "")
        out = Path(self.given["out"])
        (out / "reader").mkdir(parents=True, exist_ok=True)
        (out / "reader" / "index.html").write_text(
            f"<html><body>{ref}</body></html>", encoding="utf-8"
        )
        (out / "annotation.json").write_text(json.dumps({"annotator": "test/1"}), "utf-8")
        return type("Result", (), {"out_dir": out})()


@pytest.fixture
def corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    root = tmp_path / "talmud"
    monkeypatch.setenv(build.ROOT_ENV, str(root))

    def fetch(name: str) -> dict[str, Any]:
        first, last, order = SMALL[name]
        return raw_index(name, first, last, order)

    from targum.ingest.fetch import sefaria

    monkeypatch.setattr(sefaria, "TRACTATES", frozenset(SMALL))
    build.tractates(refresh=True, fetch=fetch)
    # Rashi everywhere but Berakhot 3b; Tosafot nowhere on Shabbat.
    monkeypatch.setattr(
        build,
        "has_comments",
        lambda ref: ref != "Rashi on Berakhot 3b" and not ref.startswith("Tosafot on Shabbat"),
    )
    # Berakhot 2b ends inside a Mishnah, so 3a opens in one.
    monkeypatch.setattr(
        build,
        "aramaic_segments",
        lambda ref: ["<big><strong>x</strong></big> y"] if ref == "Berakhot 2b" else ["z"],
    )
    Built.made = []
    Built.fail = {}
    talmud_hebrew.OPENS_IN_MISHNAH.clear()
    yield root
    # A run fills it for the documents it reads; another test's documents are not its.
    talmud_hebrew.OPENS_IN_MISHNAH.clear()


def run(**given: Any) -> build.Report:
    return build.run(
        builder=Built, notify=lambda _line: None, pause=lambda _s: None, prefetch=False, **given
    )


def test_every_amud_is_cut_and_listed_in_order(corpus: Path) -> None:
    report = run()
    assert [stamp.amud for stamp in report.built] == ["2a", "2b", "3a", "3b", "2a", "2b"]
    index = json.loads((corpus / "index.json").read_text(encoding="utf-8"))
    listed = [(one["tractate"], one["amud"]) for one in index["amudim"]]
    assert listed == [
        ("Berakhot", "2a"),
        ("Berakhot", "2b"),
        ("Berakhot", "3a"),
        ("Berakhot", "3b"),
        ("Shabbat", "2a"),
        ("Shabbat", "2b"),
    ]
    last = index["amudim"][3]
    assert last["prev"] == "Berakhot/3a" and last["next"] == "Shabbat/2a", "across the end"
    assert index["amudim"][0]["prev"] is None and index["amudim"][-1]["next"] is None
    assert last["href"] == "/daf/Berakhot/3b" and last["perek"] == 1
    assert last["hebrew"] == "BERAKHOT" and last["amud_hebrew"]
    assert (corpus / "Berakhot" / "3b" / "built.json").is_file()


def test_nothing_is_bought_and_no_model_is_asked(corpus: Path) -> None:
    run(tractate="Berakhot", first="2a", last="2a")
    (made,) = Built.made
    assert made["provider_name"] == "null"
    assert made["gloss"] is False
    assert made["machine"] is None
    assert made["source_language"] == "arc"


def test_the_run_holds_no_model_key(corpus: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    seen: list[str | None] = []

    class Looks(Built):
        def run(self) -> Any:
            seen.append(os.environ.get("ANTHROPIC_API_KEY"))
            return super().run()

    build.run(
        builder=Looks,
        notify=lambda _line: None,
        prefetch=False,
        tractate="Shabbat",
        first="2a",
        last="2a",
    )
    assert seen == [None]
    assert os.environ.get("ANTHROPIC_API_KEY") == "sk-test", "put back after"


def test_an_amud_with_no_rashi_or_no_tosafot_is_read_without_it(corpus: Path) -> None:
    run(tractate="Berakhot", first="3b", last="3b")
    run(tractate="Shabbat", first="2a", last="2a")
    no_rashi, no_tosafot = (made["translations"] for made in Built.made)
    assert no_rashi == [
        "sefaria:en:Berakhot 3b",
        "sefaria:Steinsaltz on Berakhot 3b",
        "sefaria:Tosafot on Berakhot 3b",
    ]
    assert "sefaria:Tosafot on Shabbat 2a" not in no_tosafot
    assert "sefaria:Rashi on Shabbat 2a" in no_tosafot


def test_a_stopped_run_carries_on_where_it_was(corpus: Path) -> None:
    run(limit=3)
    assert len(Built.made) == 3
    Built.made = []
    report = run()
    assert report.skipped == 3
    assert [made["source"] for made in Built.made] == [
        "sefaria:arc:Berakhot 3b",
        "sefaria:arc:Shabbat 2a",
        "sefaria:arc:Shabbat 2b",
    ]
    # And `--again` builds what is current.
    Built.made = []
    assert len(run(resume=False).built) == 6


def test_an_amud_half_built_is_built_again(corpus: Path) -> None:
    run(tractate="Berakhot", first="2a", last="2a")
    (corpus / "Berakhot" / "2a" / "built.json").unlink()
    Built.made = []
    run(tractate="Berakhot", first="2a", last="2a")
    assert len(Built.made) == 1


def test_a_failed_fetch_is_tried_again_and_then_passed_over(corpus: Path) -> None:
    Built.fail = {"Berakhot 2a": 1, "Berakhot 2b": 5}
    report = run(tractate="Berakhot", first="2a", last="3a")
    assert [stamp.amud for stamp in report.built] == ["2a", "3a"]
    assert report.failed == [("Berakhot 2b", "Sefaria did not answer.")]
    index = json.loads((corpus / "index.json").read_text(encoding="utf-8"))
    assert [one["amud"] for one in index["amudim"]] == ["2a", "3a"]


def test_a_mishnah_that_turns_the_page_is_carried_into_the_next_amud(corpus: Path) -> None:
    run(tractate="Berakhot")
    assert "Berakhot 3a" in talmud_hebrew.OPENS_IN_MISHNAH
    assert "Berakhot 2b" not in talmud_hebrew.OPENS_IN_MISHNAH


def test_each_reader_carries_its_way_through_the_bavli(corpus: Path) -> None:
    run(tractate="Berakhot", first="3b", last="3b")
    nav = Built.made[0]["daf_nav"]
    assert nav["tractate"] == "Berakhot" and nav["amud"] == "3b"
    assert nav["prev"]["href"] == "/daf/Berakhot/3a"
    assert nav["next"]["href"] == "/daf/Shabbat/2a"
    assert [one["slug"] for one in nav["tractates"]] == ["Berakhot", "Shabbat"]
    assert ["Shekalim", 2, 22] in nav["yomi"]


def test_a_tractate_nobody_has_is_refused(corpus: Path) -> None:
    with pytest.raises(TargumError):
        run(tractate="Shekalim")


# -- the address ------------------------------------------------------------------------


@pytest.fixture
def serving(tmp_path: Path, corpus: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[int]:
    run()
    monkeypatch.setenv("TARGUM_PUBLIC_SHELVES", "1")
    out = tmp_path / "targum-out"
    out.mkdir(exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    server.RequestHandlerClass = type(
        "TestHandler",
        (Handler,),
        {
            "library": Library(out),
            "token": "test-key",
            "welcome": "<html>start</html>",
            "shelf": "<html>library</html>",
            "store": Store(tmp_path / "words.db"),
            "mailer": ConsoleMailer(),
            "address": f"http://127.0.0.1:{port}",
        },
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield port
    finally:
        server.shutdown()
        server.server_close()


def get(port: int, path: str) -> tuple[int, str, dict[str, str]]:
    conn = HTTPConnection("127.0.0.1", port)
    conn.request("GET", path)
    answer = conn.getresponse()
    body = answer.read().decode("utf-8", "replace")
    headers = {key.lower(): value for key, value in answer.getheaders()}
    conn.close()
    return answer.status, body, headers


def test_an_amud_is_read_at_its_address(serving: int) -> None:
    status, body, headers = get(serving, "/daf/Berakhot/3b")
    assert status == 200 and "Berakhot 3b" in body
    assert headers.get("x-robots-tag") == "noindex"


def test_an_amud_nobody_built_is_not_found(serving: int) -> None:
    assert get(serving, "/daf/Berakhot/9a")[0] == 404
    assert get(serving, "/daf/Shekalim/2a")[0] == 404
    # Not an amud's address at all: not ours to answer, like any other.
    assert get(serving, "/daf/Berakhot/2c")[0] in (403, 404)
    assert get(serving, "/daf/..%2F..%2Fetc/2a")[0] in (403, 404)


def test_a_tractate_opens_at_its_first_amud(serving: int) -> None:
    status, _, headers = get(serving, "/daf/Shabbat")
    assert status == 302 and headers["location"].endswith("/daf/Shabbat/2a")
    status, _, headers = get(serving, "/daf/shabbat/2b")
    assert status == 302 and headers["location"].endswith("/daf/Shabbat/2b")


def test_the_strips_form_goes_where_it_says(serving: int) -> None:
    status, _, headers = get(serving, "/daf?tractate=Berakhot&daf=3&side=b")
    assert status == 302 and headers["location"].endswith("/daf/Berakhot/3b")
    # A daf the tractate does not have opens its start rather than a page not there.
    status, _, headers = get(serving, "/daf?tractate=Shabbat&daf=99&side=a")
    assert status == 302 and headers["location"].endswith("/daf/Shabbat/2a")


def test_the_daf_yomi_is_sent_on_to_where_the_corpus_has_it(
    serving: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    status, _, headers = get(serving, "/daf/yomi")
    assert status == 302 and "/daf/" in headers["location"]


def test_with_no_corpus_the_daf_yomi_is_berakhots_row(
    tmp_path: Path, serving: int, corpus: Path
) -> None:
    (corpus / "index.json").unlink()
    status, _, headers = get(serving, "/daf/yomi")
    assert status == 302 and headers["location"].startswith("/open/daf-berakhot-2a-2b")
    assert get(serving, "/daf/Berakhot/2a")[0] == 404


# -- the preflight line -------------------------------------------------------------------


def test_preflight_says_how_much_of_the_bavli_is_there(
    corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from targum.preflight import check_talmud

    run(tractate="Berakhot")
    found = check_talmud(tmp_path)
    assert found.ok and found.detail == "4 of 6 amudim of the Bavli"
    (corpus / "Berakhot" / "2a" / "reader" / "index.html").unlink()
    assert not check_talmud(tmp_path).ok
    monkeypatch.setenv(build.ROOT_ENV, str(tmp_path / "nowhere"))
    assert check_talmud(tmp_path).detail.startswith("no Talmud corpus")


def test_meanings_are_filled_where_the_amudim_stand(corpus: Path) -> None:
    """`targum talmud build --meanings-only` (2026-12-03): every built amud's reader takes
    the meanings targum holds, and nothing is cut, read or fetched again."""
    from targum.render.builder import embed_json
    from targum.talmud import meanings

    run()
    made = len(Built.made)
    folder = build.amud_dir("Berakhot", "2a")
    data = {
        "lemmas": ["מאי"],
        "heads": [""],
        "words": {"s1": [[0, 3, 0, 0, 0, 0, 0, 0, 0]]},
    }
    (folder / "reader" / "index.html").write_text(
        f'<script type="application/json" id="targum-data">{embed_json(data)}</script>',
        encoding="utf-8",
    )
    (folder / "segments.json").write_text(
        json.dumps({"segments": [{"id": "s1", "text": "מאי"}]}), encoding="utf-8"
    )
    done = build.refill(notify=lambda _line: None)
    assert len(Built.made) == made, "nothing is built again"
    assert done.amudim == 6 and done.changed == 1
    page = (folder / "reader" / "index.html").read_text(encoding="utf-8")
    assert '"glosses": {"en": ["what?"]}' in page
    stamp = build.stamp_of("Berakhot", "2a")
    assert stamp is not None and stamp.meanings == meanings.VERSION
    assert build.current("Berakhot", "2a"), "still current: a stamp with a fill is a stamp"
    assert (corpus / meanings.POOL_FILE).is_file()
    again = build.refill(notify=lambda _line: None)
    assert again.changed == 0


def test_an_amud_already_built_takes_today_s_daf_layout_where_it_stands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The daf's columns drawn over each other (2026-12-03) were fixed in `daf.js` and
    `daf.css`, which every amud carries inline: `talmud relay` puts today's into the
    amudim already built, found by their place after daf-renderer's own, and leaves one
    already current, and a page with no daf layout, as they are."""
    from targum.render.builder import _asset
    from targum.talmud import build as corpus

    renderer_css = str(_asset("vendor/daf-renderer/daf-renderer.css"))
    renderer_js = str(_asset("vendor/daf-renderer/daf-renderer.min.js"))
    built = (
        f"<style>body{{}}</style><style>{renderer_css}.old-daf{{}}</style>"
        f"<p>the page</p><script>{renderer_js}</script><script>var old = 1;</script>"
        "<script>var after = 1;</script>"
    )
    laid = corpus.fresh_layout(built)
    assert ".old-daf" not in laid and "var old = 1;" not in laid
    assert f"{renderer_css}{_asset('daf.css')}</style>" in laid
    assert f"<script>{renderer_js}</script><script>{_asset('daf.js')}</script>" in laid
    assert "<script>var after = 1;</script>" in laid and "<p>the page</p>" in laid
    assert corpus.fresh_layout(laid) == laid
    plain = "<style>body{}</style><script>var nav = 1;</script>"
    assert corpus.fresh_layout(plain) == plain

    # And the reader's own two scripts, where marking in the margins was fixed
    # (2026-12-03): found by how each opens, today's in place of the one built.
    readers = built.replace(
        "<p>the page</p>",
        "<script>var targumReader = function () { stale_reader(); };</script><p>the page</p>"
        "<script>window.targumReaderRest = function (R) { stale_reader(); };</script>",
    )
    fresh = corpus.fresh_layout(readers)
    assert "stale_reader();" not in fresh
    assert f"<script>{_asset('reader.js')}</script><p>the page</p>" in fresh
    assert f"<script>{_asset('reader-rest.js')}</script>" in fresh
    assert corpus.fresh_layout(fresh) == fresh
    # A page with no daf layout keeps the scripts it was built with.
    reading = "<script>var targumReader = function () { stale_reader(); };</script>"
    assert corpus.fresh_layout(reading) == reading

    from types import SimpleNamespace

    berakhot = SimpleNamespace(name="Berakhot")
    places = [
        SimpleNamespace(tractate=berakhot, amud=amud, ref=f"Berakhot {amud}")
        for amud in ("2a", "2b", "3a")
    ]
    pages = {"2a": tmp_path / "2a.html", "2b": tmp_path / "2b.html"}
    pages["2a"].write_text(built, encoding="utf-8")
    pages["2b"].write_text(laid, encoding="utf-8")
    monkeypatch.setattr(corpus, "tractates", lambda: [])
    monkeypatch.setattr(corpus, "sequence", lambda found: places)
    monkeypatch.setattr(corpus, "chosen", lambda found, **asked: [0, 1, 2])
    # 3a is not built: no stamp, no reader.
    monkeypatch.setattr(corpus, "stamps", lambda found: {0: None, 1: None})
    monkeypatch.setattr(corpus, "reader_file", lambda tractate, amud: pages[amud])
    report = corpus.relay(notify=lambda line: None)
    assert (report.amudim, report.changed) == (2, 1)
    assert pages["2a"].read_text(encoding="utf-8") == laid
    assert corpus.relay(notify=lambda line: None).changed == 0
