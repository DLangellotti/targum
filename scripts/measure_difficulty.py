"""How hard each catalogue text is, measured off the text itself.

The library filters on difficulty, and a filter is only worth having if the number
behind it is true. So this counts rather than judges.

**What it counts:** the share of running words whose dictionary form is uncommon in the
language as it is written today — bands 4 to 6 of the reader's own six-band scale, which
is where a learner starts looking things up. Psalms comes out at 24%, Genesis at 12%,
Esther at 10%, and those are in the order any Hebrew reader would put them. (Those were
35, 23 and 17 under Stanza; the whole shelf was re-measured after the DICTA swap on
2026-09-03, and the numbers moved down, not the texts.)

**Scripture is read by the hand tagging or it is not read.** The Open Scriptures
morphology and the modern model are two different readings of the same book, they write
the same annotator name, and the modern one rates the Torah roughly twice as hard as it
is. Both the copy chosen off disk and the annotator built to measure a text afresh now
say which path they are on, and a biblical text that can only be read the modern way is
refused rather than guessed at — targum-internal#172, where the numbers are.

**One ruler for everything.** A Tanakh is banded against the Tanakh when it is read —
that is the honest question for someone reading scripture, and `annotate/biblical.py`
explains why. It is the wrong ruler here: a library that mixes Samuel with a news
article cannot rank them by two different scales and call the result a difficulty. So
this re-bands every text against modern frequency, and the library's register filter is
what says which Hebrew a text is in.

**Two things it does not measure.** Sentence length and syntax, both of which make
Brenner harder than his vocabulary suggests. The number is about words, and the library
says so.

**Every language, not only Hebrew.** A text is read the way a build reads it: split in
its own language, and its words taken from `lemma.for_text`, which sends French, Russian,
Italian and Yiddish to the model (`annotate/model_lemma.py`) and everything else to
`lemma.for_source` exactly as before — so no Hebrew number moves. The model is asked
nothing here: its lemmatizer reads the cache alone, and a text whose words were never
bought has nothing to count and says so. A text not yet in the catalogue, or one that
lives deeper than `<out>/<shelf>/<text>` — the Italian shelf keeps Global Voices a level
down — is measured by naming its built folder.

**And sentence length beside it** (targum-internal#382): mean words per sentence, off
the same segmentation, printed as `sentence=` and written into the catalogue as
`sentence`. The share cannot tell an easy text from a simplified one and this can — the
weekly learned that on its own editions — so the level map needs both. It costs nothing
the share has not already paid for: a built folder carries its `segments.json`, and a
text measured afresh has just been segmented.

Run when the catalogue changes; write what it prints into the catalogue. Kept out of
the package because it is minutes of work over a hundred thousand words, and no reader
should ever wait for it — but the counting itself moved into `annotate/difficulty.py`,
because the weekly measures an issue before publishing it and does that from the
installed package, which cannot import a script.

    uv run python scripts/measure_difficulty.py [--out targum-out] [--only <id>]
    uv run python scripts/measure_difficulty.py targum-out/italian/cenere [more folders]

**One language can be written straight in** (`--language arc --write`, 2026-12-02): every
row of that language measured is given its `difficulty` and `sentence` in the catalogue,
a row that could not be measured is left as it was, and a copy of the catalogue is kept
beside it first. It was made for the Aramaic shelf, whose 121 rows had never been
measured; the rest of the shelf is still written by hand from what this prints.

    uv run python scripts/measure_difficulty.py --language arc [--write]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from targum import ingest  # noqa: E402
from targum.annotate import Annotator, biblical, lemma  # noqa: E402
from targum.annotate.difficulty import hard_share, sentence_length  # noqa: E402
from targum.catalogue import CATALOGUE, Entry  # noqa: E402
from targum.models import (  # noqa: E402
    Annotation,
    SegmentedDocument,
    is_biblical,
    read_artifact,
)
from targum.segment import HebrewSegmenter, segment_document  # noqa: E402

#: The part of speech only the hand tagging emits. `annotate/scripture.py` maps the Open
#: Scriptures morphology onto targum's tagset and code `T` becomes `PART`; the modern path
#: is Universal Dependencies, which has no such tag for Hebrew and spells those words
#: ADP, SCONJ, DET or AUX instead. So a token tagged PART is proof the scripture path ran,
#: and its absence across a whole biblical text is proof it did not.
SCRIPTURE_TAG = "PART"


def by_scripture_path(annotation: Annotation) -> bool:
    """Whether this annotation came through the hand tagging rather than the model.

    The artifact answers this itself now: `scripture_share` records what the lookup
    actually covered, written by the annotator since targum-internal#180. Anything above
    nothing means the tagging read part of this text; `0.0` means the wrapper was in
    place and lined up with no verse at all, which is the `p4` copy of Genesis and is
    exactly the case a name could never distinguish.

    **The sniff stays for what was built before the field existed.** Both paths write
    the same `annotator` name and both band against the Tanakh, so `annotator` and
    `method` are identical on the two copies — verified on the three Genesis copies of
    2026-09-03 (targum-internal#172). On those, the tags are the only place they differ:
    `PART` is emitted only by `annotate/scripture.py`'s mapping of the Open Scriptures
    code `T`, and the modern path is Universal Dependencies, which has no such tag for
    Hebrew. Every artifact carrying the field is read from the field, so this narrows to
    the old shelf and goes away when the shelf is next rebuilt.
    """
    if annotation.scripture_share is not None:
        return annotation.scripture_share > 0
    return any(
        token.pos == SCRIPTURE_TAG for tokens in annotation.tokens.values() for token in tokens
    )


def on_disk(root: Path, source: str) -> tuple[Path, Annotation] | None:
    """An annotation a build already wrote, and the folder it lives in — the same lemmas,
    and the same segmentation, for free.

    The bands in it may have been counted against the Tanakh; only the lemmas are read
    here, and they are re-banded against one ruler above.

    **A text has several homes and the copies are not interchangeable.** The same source
    annotated through the scripture path and through the modern one are two different
    readings of the same book: on Genesis the first tags 1,958 particles and comes out at
    12, the second tags none and comes out at 17. Taking whichever copy the filesystem
    happened to hand back first made the number depend on directory order, and ten sources
    on this shelf had copies that disagreed (targum-internal#172).

    So: walk in sorted order, and for scripture prefer a copy that came through the hand
    tagging. `library/` breaks a remaining tie because that is the corpus the box ships.
    """
    candidates: list[tuple[Path, Annotation]] = []
    for document in sorted(root.glob("*/*/document.json")):
        try:
            if json.loads(document.read_text(encoding="utf-8")).get("source") != source:
                continue
        except (OSError, json.JSONDecodeError):
            continue
        annotation = read_artifact(Annotation, document.parent / "annotation.json")
        if annotation is not None:
            candidates.append((document.parent, annotation))
    if not candidates:
        return None

    def rank(candidate: tuple[Path, Annotation]) -> tuple[int, int]:
        home, annotation = candidate
        # Scripture read as scripture first, then the shipped corpus. Neither test says
        # anything about a text that is not scripture, where every copy is the same
        # reading and sorted order alone is enough to make the choice repeatable.
        wrong_path = is_biblical(source) and not by_scripture_path(annotation)
        return (int(wrong_path), 0 if home.parent.name == "library" else 1)

    return min(candidates, key=rank)


def hand_tagged(source: str, language: str) -> bool:
    """Whether a text is Hebrew scripture, which the guard below reads only by the hand
    tagging.

    Not an Aramaic one. Onkelos and the other Targums are `sefaria:` scripture by their
    address, but no Open Scriptures tagging of them exists: they are read by the Aramaic
    hand table (`annotate/aramaic.py`) whatever the box holds. Asked of them, the guard
    refused every Aramaic row on the shelf, and the Aramaic shelf stood at 0 at every
    level with all 121 rows unmeasured (2026-12-02).
    """
    return is_biblical(source) and (language or "").split("-")[0].lower() != "arc"


def sentences_in(folder: Path) -> float:
    """Mean words per sentence off a built folder's segmentation, or 0.0 where it has
    none. Segmentation does not depend on which annotator read the text, so the
    scripture question above does not arise: any copy of a text gives the same answer."""
    segmented = read_artifact(SegmentedDocument, folder / "segments.json")
    return sentence_length(segmented) if segmented is not None else 0.0


def measured(entry: Entry, root: Path) -> tuple[int | None, float, str]:
    """This text's difficulty and sentence length, the difficulty None where it cannot
    be measured honestly.

    Scripture read on the modern path comes out far too hard — the Torah portions moved
    11 to 21, 12 to 26, 15 to 29 — and writing those numbers into the catalogue would
    have silently undone targum#67. So a biblical text is measured through the hand
    tagging or it is not measured: the existing value is a better answer than a wrong new
    one (targum-internal#172).
    """
    scripture = hand_tagged(entry.source, entry.language)
    found = on_disk(root, entry.source)
    if found is not None:
        home, annotation = found
        if not (scripture and not by_scripture_path(annotation)):
            return hard_share(annotation, entry.language), sentences_in(home), "on disk"
    # Nothing built yet, or nothing built the right way: fetch it and read it here. No
    # spend — the network, the rule splitter and DICTA — though DICTA on a box without a
    # GPU is about a minute a text.
    #
    # In the entry's language. Left to the script, every Latin alphabet reads as English,
    # and an Italian novel was split by the English rules and lemmatized as English.
    # `HebrewSegmenter` is every language's splitter, the one a build uses: it routes by
    # the language it is handed, which is why the language has to be the right one.
    document = ingest.load(entry.source, language=entry.language)
    segmented = segment_document(document, HebrewSegmenter())
    # Built the way `rebuild` builds it (`cli.py`, the `annotate` closure). A bare
    # `Annotator()` is the modern path, so every biblical entry not already on disk was
    # measured as though it were a news article, deterministically and without a word of
    # complaint.
    sentence = sentence_length(segmented)
    annotation = Annotator(
        lemmatizer=lemma.for_text(document.source, entry.language),
        bands=biblical.for_source(document.source),
    ).annotate(segmented)
    if scripture and not by_scripture_path(annotation):
        # `lemma.for_source` wraps the scripture lookup only where the Open Scriptures
        # tagging is actually on disk, so a box without that data quietly returns the
        # modern reading under the same annotator name. Refusing is the whole point.
        return None, sentence, "refused — the hand tagging is not on this box"
    if not any(annotation.tokens.values()):
        # The model's lemmatizer reads the cache and buys nothing, so a text whose words
        # were never bought comes back empty — and 0 would read as the easiest text on
        # the shelf.
        return None, sentence, "no words read yet — build it with its words first"
    return hard_share(annotation, entry.language), sentence, "measured now"


def in_folder(folder: Path) -> tuple[int | None, float, str]:
    """A built folder's difficulty, off its own `annotation.json`, in its own language.

    For the texts the catalogue sweep cannot reach: one not catalogued yet, or one built
    somewhere `on_disk` does not look. The same refusal holds for scripture read the
    modern way, and for a folder with no words to count.
    """
    if folder.name == "annotation.json":
        folder = folder.parent
    sentence = sentences_in(folder)
    annotation = read_artifact(Annotation, folder / "annotation.json")
    if annotation is None:
        return None, sentence, "no annotation.json — build it with its words first"
    try:
        source = str(
            json.loads((folder / "document.json").read_text(encoding="utf-8")).get("source", "")
        )
    except (OSError, json.JSONDecodeError):
        source = ""
    if hand_tagged(source, annotation.language) and not by_scripture_path(annotation):
        return None, sentence, "refused — read the modern way, not by the hand tagging"
    if not any(annotation.tokens.values()):
        return None, sentence, "no words read yet"
    return hard_share(annotation, annotation.language), sentence, f"on disk, {annotation.language}"


def said(sentence: float) -> str:
    """The sentence half of a printed line, or nothing where there was nothing to count."""
    return f"sentence={sentence:4.1f}  " if sentence else ""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "folders", nargs="*", type=Path, help="Built folders to measure instead of the catalogue."
    )
    parser.add_argument("--out", type=Path, default=Path("targum-out"))
    parser.add_argument("--only", default="", help="One entry id, for a quick check.")
    parser.add_argument("--language", default="", help="Only the rows in this language.")
    parser.add_argument(
        "--write",
        action="store_true",
        help="With --language: write what was measured into the catalogue.",
    )
    args = parser.parse_args()
    if args.write and not args.language:
        raise SystemExit("--write needs --language: the rest of the shelf is written by hand")
    found: dict[str, tuple[int, float, int]] = {}

    if args.folders:
        for folder in args.folders:
            share, sentence, how = in_folder(folder)
            shown = "" if share is None else f"difficulty={share:3}  "
            print(f"{folder}  {shown}{said(sentence)}({how})", flush=True)
        return

    for entry in CATALOGUE:
        if args.only and entry.id != args.only:
            continue
        if args.language and entry.language != args.language:
            continue
        try:
            share, sentence, how = measured(entry, args.out)
        except Exception as error:  # a catalogue entry that will not fetch is not fatal
            print(f"{entry.id:22} — {error}", flush=True)
            continue
        if share is None:
            # Printed rather than skipped: a run that measures nothing and says nothing
            # reads exactly like a run that measured everything.
            print(
                f"{entry.id:22} keeping {entry.difficulty:3}  {said(sentence)}({how})", flush=True
            )
            continue
        print(
            f"{entry.id:22} difficulty={share:3}  {said(sentence)}"
            f"({how}, was {entry.difficulty}/{entry.sentence:g})",
            flush=True,
        )
        if args.write:
            found[entry.id] = (share, round(sentence, 1), entry.words or running_words(entry))
    if args.write:
        write(found)


def running_words(entry: Entry) -> int:
    """A row's running words, counted the way `promote` counts a new row's, for a row filed
    without them. The Aramaic passage sets were (`file_aramaic_twins.py` and its kin), so
    every one read 0 words and a minute, and no hard passage could be told from one too
    short to place (`levelmap.NATIVE_MIN_WORDS`)."""
    document = ingest.load(entry.source, language=entry.language)
    return sum(len(block.text.split()) for block in document.blocks)


def write(found: dict[str, tuple[int, float, int]]) -> None:
    """Each measured row's `difficulty` and `sentence`, and its `words` where it had none,
    into the catalogue, after a copy. A sentence length of 0 is not written over one."""
    from datetime import date

    from targum.catalogue import catalogue_path
    from targum.paths import write_atomic

    path = catalogue_path()
    if path is None:
        raise SystemExit("No catalogue: set TARGUM_CATALOGUE or put one at ~/.targum.")
    text = path.read_text(encoding="utf-8")
    kept = path.with_name(f"{path.stem}.before-measure-{date.today().isoformat()}.json")
    kept.write_text(text, encoding="utf-8")
    loaded = json.loads(text)
    changed = 0
    for row in loaded.get("entries") or []:
        if row.get("id") not in found:
            continue
        share, sentence, words = found[row["id"]]
        row["difficulty"] = share
        if sentence > 0:
            row["sentence"] = sentence
        if not row.get("words") and words:
            row["words"] = words
        changed += 1
    write_atomic(path, json.dumps(loaded, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {changed} rows into {path} (the catalogue as it was is {kept})")


if __name__ == "__main__":
    main()
