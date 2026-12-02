"""Bring each built copy's English into line with the catalogue (targum-internal#774).

A text is built once and read for years, and its English is copied into its folder when
it is built (`translations/aligned.<name>.en.json`). The catalogue says which English a
text reads, and the reader's credit is drawn from the catalogue when the page is written
(`builder.layer_credits`), so when the catalogue's English changes — JPS 1917 to Koren on
2026-12-01, Kulp's Mishnah to the William Davidson Edition or to none — a copy built
before it shows one English under the other's name, or, where the English came off,
an English with no credit at all.

`refresh` is the one free way back: for a Sefaria text whose catalogue row names its
English, fetch that English again, pair it with the Hebrew by the numbering both sides
were published with, and write it over what the copy holds where the two differ. For a
row that names none, take the copy's published English away and leave the English
withheld (`models.WITHHELD`). The Hebrew, its segments, its annotation and its pointing
are never touched, and no model is asked anything: an English that does not pair by its
numbering is left as it is and said so, rather than matched by a model.

The page itself is written again by `targum rebuild` afterwards, which reads these files.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from .models import (
    Alignment,
    Document,
    SegmentedDocument,
    Translation,
    is_withheld,
    read_artifact,
)

#: An English, fetched: what `ingest.load` hands back for `sefaria:en:<ref>`.
Fetch = Callable[[str], Document]


@dataclass
class Refreshed:
    """What `refresh` did to one built copy."""

    folder: Path
    #: "written" (a new English), "withheld" (its English came off), "kept" (already in
    #: line), or "skipped" (with `why`).
    outcome: str
    why: str = ""
    removed: list[str] = field(default_factory=list)


def _own_row(source: str) -> object | None:
    from . import catalogue as catalogue_module

    key = catalogue_module._key(source)
    if not key:
        return None
    return next(
        (e for e in catalogue_module.everything() if catalogue_module._key(e.source) == key),
        None,
    )


def wanted_english(entry: object) -> list[str]:
    """The published English a catalogue row reads, commentaries apart."""
    from .renderings import commentary_ref

    return [
        rendering.source
        for rendering in getattr(entry, "translations", ())
        if rendering.language.split("-")[0] == "en" and not commentary_ref(rendering.source)
    ]


def _main_english(folder: Path) -> list[tuple[Path, Translation]]:
    """The copy's published English on disk: aligned, into English, and not a commentary.
    A machine's English and a withheld one are not published and are not here."""
    from .renderings import commentator

    out: list[tuple[Path, Translation]] = []
    for path in sorted((folder / "translations").glob("*.json")):
        translation = read_artifact(Translation, path)
        if translation is None or is_withheld(translation):
            continue
        if translation.kind != "aligned" or translation.target_language.split("-")[0] != "en":
            continue
        if commentator(translation.name):
            continue
        out.append((path, translation))
    return out


def _withheld_files(folder: Path) -> list[Path]:
    return [
        path
        for path in sorted((folder / "translations").glob("*.json"))
        if (found := read_artifact(Translation, path)) is not None and is_withheld(found)
    ]


def refresh(folder: Path, *, fetch: Fetch | None = None, dry_run: bool = False) -> Refreshed:
    """Bring one built copy's English into line with its catalogue row. Free: a fetch of
    a published English and a pairing by its numbering, nothing else."""
    from . import ingest
    from .align import parallel, to_translation
    from .ids import slug
    from .pipeline import WITHHELD_FILE, withheld_english
    from .segment import HebrewSegmenter, segment_document

    document = read_artifact(Document, folder / "document.json")
    segmented = read_artifact(SegmentedDocument, folder / "segments.json")
    if document is None or segmented is None:
        return Refreshed(folder, "skipped", "not built")
    if not document.source.startswith("sefaria:"):
        return Refreshed(folder, "skipped", "not a Sefaria text")
    entry = _own_row(document.source)
    if entry is None:
        return Refreshed(folder, "skipped", "no catalogue row of its own")

    held = _main_english(folder)
    wanted = wanted_english(entry)
    if not wanted:
        # Its English came off, and nothing Orthodox fits: the copy reads its own text.
        if not held and _withheld_files(folder):
            return Refreshed(folder, "kept")
        removed = [path.name for path, _ in held]
        if not dry_run:
            for path, translation in held:
                path.unlink()
                (folder / "alignments" / f"{slug(translation.name)}.en.json").unlink(
                    missing_ok=True
                )
            others = [
                path
                for path in (folder / "translations").glob("*.json")
                if (t := read_artifact(Translation, path)) is not None
                and t.target_language.split("-")[0] == "en"
                and not is_withheld(t)
            ]
            if not others:
                withheld_english(segmented).write(folder / "translations" / WITHHELD_FILE)
        return Refreshed(folder, "withheld", removed=removed)

    load = fetch or (lambda source: ingest.load(source))
    mine = parallel.parallel_key(document)
    named: dict[str, str] = {}
    made: list[tuple[str, Translation, Alignment]] = []
    for source in wanted:
        english = load(source)
        theirs = parallel.parallel_key(english)
        if mine is None or mine != theirs:
            # Pairing anything else is a model's work, and this asks none.
            return Refreshed(folder, "skipped", f"{source} does not pair by its numbering")
        target = segment_document(english, HebrewSegmenter())
        name = english.title or source
        alignment = parallel.pair(segmented, target, name)
        made.append(
            (
                f"aligned.{slug(name)}.{target.language}.json",
                to_translation(alignment, target, document=english),
                alignment,
            )
        )
        named[f"aligned.{slug(name)}.{target.language}.json"] = (
            f"{slug(name)}.{target.language}.json"
        )

    names = {file for file, _, _ in made}
    on_disk = {path.name: translation for path, translation in held}
    same = names == set(on_disk) and all(
        on_disk[file].segments == translation.segments for file, translation, _ in made
    )
    if same and not _withheld_files(folder):
        return Refreshed(folder, "kept")
    removed = sorted(set(on_disk) - names) + [path.name for path in _withheld_files(folder)]
    if not dry_run:
        for file, translation, alignment in made:
            translation.write(folder / "translations" / file)
            alignment.write(folder / "alignments" / named[file])
        aligned = set(named.values())
        for path, old in held:
            if path.name not in names:
                path.unlink()
                # Its pairing goes with it, as it does where the English is withheld:
                # left behind, it is an alignment for an English the copy no longer has.
                pairing = f"{slug(old.name)}.en.json"
                if pairing not in aligned:
                    (folder / "alignments" / pairing).unlink(missing_ok=True)
        for path in _withheld_files(folder):
            path.unlink()
    return Refreshed(folder, "written", removed=removed)


def refresh_all(
    folders: Iterable[Path], *, fetch: Fetch | None = None, dry_run: bool = False
) -> list[Refreshed]:
    """`refresh` over every copy, fetching each English once however many homes hold it."""
    from . import ingest

    fetched: dict[str, Document] = {}

    def once(source: str) -> Document:
        if source not in fetched:
            fetched[source] = (fetch or ingest.load)(source)
        return fetched[source]

    out: list[Refreshed] = []
    for folder in folders:
        try:
            out.append(refresh(folder, fetch=once, dry_run=dry_run))
        except Exception as error:  # noqa: BLE001 - one copy that cannot be reached is one line
            out.append(Refreshed(folder, "skipped", f"{type(error).__name__}: {error}"))
    return out
