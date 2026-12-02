"""`targum english`: every built copy's English in line with the catalogue, for nothing
(targum-internal#774).

A copy built before the catalogue's English changed holds the old English under the new
one's credit, or, where the English came off, an English with no credit at all. The
refresh fetches the published English again, pairs it by numbering and writes it where it
differs; where the row names none it takes the copy's English away. No model is asked
anything, the Hebrew is never touched, and a second run changes nothing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from targum import catalogue
from targum import english as english_module
from targum.align import parallel, to_translation
from targum.ingest.fetch import sefaria
from targum.models import Document, Translation, is_withheld, read_artifact
from targum.pipeline import WITHHELD_FILE
from targum.segment import HebrewSegmenter, segment_document

SAVED = Path(__file__).parent / "fixtures" / "sefaria" / "ketubot-62b-63a.json"
KETUBOT: dict[str, dict[str, Any]] = json.loads(SAVED.read_text(encoding="utf-8"))
REF = "Ketubot 62b:15-63a:1"
SOURCE = f"sefaria:arc:{REF}"
ENGLISH = f"sefaria:en:{REF}"


def load(language: str) -> Document:
    found = KETUBOT[language]
    return sefaria.document_from_payload(
        {"edition": found["versions"][0], "body": found}, REF, language
    )


def _rows(monkeypatch: pytest.MonkeyPatch, translations: list[dict[str, str]]) -> None:
    entry = catalogue._entry(
        {
            "id": "ketubot-story",
            "title": "Ketubot",
            "language": "arc",
            "source": SOURCE,
            "translations": translations,
            "licence": "CC-BY-NC",
        }
    )
    monkeypatch.setattr(catalogue, "everything", lambda: [entry])


@pytest.fixture(autouse=True)
def no_model(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nothing here may reach a model: building a provider at all fails the test."""
    import targum.translate as translate

    def refused(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("the refresh asked for a translation provider")

    monkeypatch.setattr(translate, "build", refused)


def _built(tmp_path: Path, english_says: str = "") -> Path:
    """A copy as a build leaves one, with its English as it was then."""
    folder = tmp_path / "shared" / "ketubot-arc"
    aramaic, english = load("arc"), load("en")
    segmented = segment_document(aramaic, HebrewSegmenter())
    aramaic.write(folder / "document.json")
    segmented.write(folder / "segments.json")
    target = segment_document(english, HebrewSegmenter())
    then = to_translation(parallel.pair(segmented, target, english.title or ENGLISH), target)
    if english_says:
        first = next(iter(then.segments))
        then.segments[first] = english_says
    then.write(folder / "translations" / "aligned.old-english.en.json")
    (folder / "annotation.json").write_text('{"kept": true}', encoding="utf-8")
    return folder


def _hebrew(folder: Path) -> dict[str, bytes]:
    return {
        name: (folder / name).read_bytes()
        for name in ("document.json", "segments.json", "annotation.json")
    }


def fetch(source: str) -> Document:
    assert source == ENGLISH
    return load("en")


def test_an_english_that_changed_is_written_and_the_old_one_taken_away(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _rows(monkeypatch, [{"name": "William Davidson Edition - English", "source": ENGLISH}])
    folder = _built(tmp_path, english_says="The English of another edition.")
    hebrew = _hebrew(folder)

    done = english_module.refresh(folder, fetch=fetch)
    assert done.outcome == "written"
    assert done.removed == ["aligned.old-english.en.json"]
    files = sorted(p.name for p in (folder / "translations").glob("*.json"))
    assert len(files) == 1 and files[0] != "aligned.old-english.en.json"
    now = read_artifact(Translation, folder / "translations" / files[0])
    assert now is not None and now.kind == "aligned"
    assert all("another edition" not in text for text in now.segments.values())
    assert _hebrew(folder) == hebrew, "the Hebrew and its words are never touched"

    again = english_module.refresh(folder, fetch=fetch)
    assert again.outcome == "kept", "a second run changes nothing"


def test_an_english_replaced_by_another_takes_its_alignment_with_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _rows(monkeypatch, [{"name": "William Davidson Edition - English", "source": ENGLISH}])
    folder = _built(tmp_path)
    old_path = folder / "translations" / "aligned.old-english.en.json"
    old = read_artifact(Translation, old_path)
    assert old is not None
    old.name = "An Old English"
    old.write(old_path)
    stale = folder / "alignments" / "an-old-english.en.json"
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_text("{}", encoding="utf-8")

    assert english_module.refresh(folder, fetch=fetch).outcome == "written"
    assert not stale.exists(), "the old English's alignment went with it"
    left = sorted(p.name for p in (folder / "alignments").glob("*.json"))
    assert len(left) == 1 and left[0].endswith(".en.json")


def test_a_dry_run_says_what_it_would_do_and_does_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _rows(monkeypatch, [{"name": "William Davidson Edition - English", "source": ENGLISH}])
    folder = _built(tmp_path, english_says="Another.")
    before = sorted(p.name for p in (folder / "translations").glob("*.json"))
    assert english_module.refresh(folder, fetch=fetch, dry_run=True).outcome == "written"
    assert sorted(p.name for p in (folder / "translations").glob("*.json")) == before


def test_an_english_that_came_off_is_taken_away_and_withheld(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _rows(monkeypatch, [])
    folder = _built(tmp_path)
    hebrew = _hebrew(folder)

    def no_fetch(source: str) -> Document:
        raise AssertionError(f"fetched {source} for a row with no English")

    done = english_module.refresh(folder, fetch=no_fetch)
    assert done.outcome == "withheld" and done.removed == ["aligned.old-english.en.json"]
    left = [read_artifact(Translation, p) for p in (folder / "translations").glob("*.json")]
    assert [p.name for p in (folder / "translations").glob("*.json")] == [WITHHELD_FILE]
    assert all(t is not None and is_withheld(t) for t in left)
    assert _hebrew(folder) == hebrew
    assert english_module.refresh(folder, fetch=no_fetch).outcome == "kept"


def test_an_english_withheld_gives_way_when_the_row_names_one_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _rows(monkeypatch, [])
    folder = _built(tmp_path)
    english_module.refresh(folder, fetch=fetch)
    _rows(monkeypatch, [{"name": "William Davidson Edition - English", "source": ENGLISH}])
    done = english_module.refresh(folder, fetch=fetch)
    assert done.outcome == "written" and WITHHELD_FILE in done.removed
    assert not (folder / "translations" / WITHHELD_FILE).exists()


def test_what_is_not_a_catalogue_sefaria_text_is_left_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _rows(monkeypatch, [{"name": "William Davidson Edition - English", "source": ENGLISH}])
    folder = tmp_path / "home" / "article"
    Document(source="https://example.org/a", language="he", title="A").write(
        folder / "document.json"
    )
    segment_document(
        Document(source="https://example.org/a", language="he", title="A"), HebrewSegmenter()
    ).write(folder / "segments.json")
    assert english_module.refresh(folder, fetch=fetch).outcome == "skipped"


def test_an_english_that_does_not_pair_by_its_numbering_is_left_for_a_person(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _rows(monkeypatch, [{"name": "William Davidson Edition - English", "source": ENGLISH}])
    folder = _built(tmp_path, english_says="Another.")

    def unnumbered(_source: str) -> Document:
        found = load("en")
        return found.model_copy(update={"ingester": "url/1"})

    done = english_module.refresh(folder, fetch=unnumbered)
    assert done.outcome == "skipped" and "numbering" in done.why
    assert (folder / "translations" / "aligned.old-english.en.json").exists()


def test_every_copy_of_one_english_is_fetched_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _rows(monkeypatch, [{"name": "William Davidson Edition - English", "source": ENGLISH}])
    one = _built(tmp_path / "a", english_says="Old.")
    two = _built(tmp_path / "b", english_says="Old.")
    asked: list[str] = []

    def counting(source: str) -> Document:
        asked.append(source)
        return load("en")

    done = english_module.refresh_all([one, two], fetch=counting)
    assert [d.outcome for d in done] == ["written", "written"]
    assert asked == [ENGLISH]
