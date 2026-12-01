"""A Jewish text with no Orthodox English opens on its own text (David, 2026-12-01,
targum-internal#774).

`translations: []` on a Sefaria row is a state, not a gap: the row is built free, with its
words to tap and no English column, and nothing is bought for it — not at a press, not at
a seed, not at the reader's 60% asking for the next chapter.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from targum import catalogue
from targum.models import Translation, is_withheld, read_artifact
from targum.pipeline import WITHHELD_FILE, Build, withheld_english


def _rows(monkeypatch: pytest.MonkeyPatch, *raws: dict[str, Any]) -> None:
    entries = [catalogue._entry(raw) for raw in raws]
    monkeypatch.setattr(catalogue, "everything", lambda: entries)


def _row(entry_id: str, source: str, translations: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "id": entry_id,
        "title": entry_id,
        "language": "he",
        "source": source,
        "translations": translations,
        "licence": "Public Domain",
    }


def test_a_sefaria_row_with_no_english_withholds_it_and_no_other_does(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _rows(
        monkeypatch,
        _row("mishnah-kelim", "sefaria:Mishnah Kelim", []),
        _row(
            "mishnah-megillah",
            "sefaria:Mishnah Megillah",
            [
                {
                    "name": "William Davidson Edition - English",
                    "source": "sefaria:en:Mishnah Megillah",
                }
            ],
        ),
        _row("an-article", "https://example.org/a", []),
    )
    assert catalogue.english_withheld("sefaria:Mishnah Kelim")
    assert not catalogue.english_withheld("sefaria:Mishnah Megillah")
    assert not catalogue.english_withheld("https://example.org/a")
    # Not a row at all: a reader's own Sefaria link is priced as ever.
    assert not catalogue.english_withheld("sefaria:Mishnah Shabbat")
    # English only: a Russian reader is quoted for Russian as before.
    assert not catalogue.english_withheld("sefaria:Mishnah Kelim", "ru")


class _Refusing:
    """A provider that fails the test if anything asks it to translate or to price a
    translation. Reading what it has spent, nothing, is all a build may do with it."""

    name = "refusing"
    spent = None

    def available(self) -> tuple[bool, str]:
        return True, ""

    def _refuse(self, *_args: object, **_kwargs: object) -> Any:
        raise AssertionError("the build asked a model for a translation of a text with none")

    translate = translate_batch = estimate = estimate_soon = estimate_floor = _refuse


def _withheld_build(
    source: Path, out: Path, segmenter: object, monkeypatch: pytest.MonkeyPatch
) -> Build:
    monkeypatch.setattr(catalogue, "english_withheld", lambda _source, _target="en": True)
    made = Build(
        str(source),
        target_language="en",
        provider_name="null",
        out=out,
        segmenter=segmenter,  # type: ignore[arg-type]
    )
    made.provider = _Refusing()  # type: ignore[assignment]
    return made


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "kelim.md"
    path.write_text(
        "# כלים\n\nאבות הטומאות השרץ והשכבת זרע. וטמא מת והמצורע.\n\nלמעלה מהן כלים.\n",
        encoding="utf-8",
    )
    return path


def test_a_withheld_english_is_built_free_and_opens_on_the_text(
    source: Path, tmp_path: Path, fake_segmenter: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "out"
    made = _withheld_build(source, out, fake_segmenter, monkeypatch)
    assert made.english_withheld and not made.machine
    # The quote: nothing to buy.
    assert made.plan().estimated_cost == 0
    result = made.run()

    withheld = read_artifact(Translation, out / "translations" / WITHHELD_FILE)
    assert withheld is not None and is_withheld(withheld) and not withheld.segments
    assert [p.name for p in (out / "translations").glob("*.json")] == [WITHHELD_FILE]
    page = result.index.read_text(encoding="utf-8")
    assert 'class="src' in page
    assert 'class="tr' not in page, "an English column on a text with none"
    assert 'id="waiting-note"' not in page, "a Translate press on a text with no English"


def test_a_book_of_it_has_every_chapter_ready_so_nothing_asks_to_buy_one(tmp_path: Path) -> None:
    from targum.models import BlockKind, Segment, SegmentedDocument
    from targum.serve import Library

    folder = tmp_path / "book"
    segments = []
    for n in range(4):
        if n % 2 == 0:
            segments.append(
                Segment(
                    id=f"{n:04d}.head",
                    block_id=f"h{n}",
                    block_index=n,
                    index=len(segments),
                    kind=BlockKind.heading,
                    level=1,
                    text=f"פרק {n}",
                )
            )
        segments.append(
            Segment(
                id=f"{n:04d}.000",
                block_id=f"b{n}",
                block_index=n,
                index=len(segments),
                text="אבות הטומאות",
            )
        )
    segmented = SegmentedDocument(
        document_hash="h", language="he", segmenter="t/1", segments=segments
    )
    segmented.write(folder / "segments.json")
    withheld_english(segmented).write(folder / "translations" / WITHHELD_FILE)
    chapters = Library.chapters(folder, "en")
    assert len(chapters) == 2
    assert all(chapter["ready"] for chapter in chapters)


def test_an_english_this_build_has_takes_the_place_of_a_withheld_one(
    source: Path, tmp_path: Path, fake_segmenter: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "out"
    _withheld_build(source, out, fake_segmenter, monkeypatch).run()
    monkeypatch.setattr(catalogue, "english_withheld", lambda _source, _target="en": False)
    second = Build(
        str(source),
        target_language="en",
        provider_name="null",
        out=out,
        segmenter=fake_segmenter,  # type: ignore[arg-type]
    ).run()
    found = [read_artifact(Translation, path) for path in (out / "translations").glob("*.json")]
    assert any(t is not None and not is_withheld(t) for t in found)
    # The withheld file may stay on disk; what matters is that the page reads the English.
    page = second.index.read_text(encoding="utf-8")
    assert 'class="tr' in page
