"""ingest -> segment -> translate -> render.

Every stage writes its artifact and reads the one before it, so a rerun redoes only
what changed. A hand-edited artifact is left alone: fixing a bad extraction by editing
document.json and rerunning is a supported way to work, not a trick.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import Future
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import align as align_module
from . import annotate as annotate_module
from . import ingest, render
from . import vocalize as vocalize_module
from .cache import Cache
from .errors import OffHere, TargumError, UnsupportedSource
from .ids import slug
from .models import (
    WITHHELD,
    Alignment,
    Annotation,
    BlockKind,
    Document,
    Glossary,
    Segment,
    SegmentedDocument,
    Style,
    Token,
    Translation,
    Vocalization,
    glossaries_in,
    glossary_path,
    is_biblical,
    is_withheld,
    keeps_its_own_pointing,
    read_artifact,
    read_from_pictures,
)
from .renderings import commentary_ref, with_commentaries
from .segment import HebrewSegmenter, Segmenter, segment_document
from .translate import build as build_provider
from .usage import Usage

Notify = Callable[[str], None]
Progress = Callable[[int], None]
# Called once the reader can be read, before the word meanings are looked up.
Ready = Callable[["Result"], None]


def talmud_ref(source: str) -> str | None:
    """`sefaria:arc:Berakhot 2a-2b` -> `Berakhot 2a-2b`: an amud range of the Gemara in
    Aramaic, whose meanings are the edition's own (targum-internal#775); None otherwise."""
    if not source.startswith("sefaria:arc:"):
        return None
    from .ingest.fetch.sefaria import tractate_of

    ref = source.removeprefix("sefaria:arc:")
    return ref if tractate_of(ref) is not None else None


@dataclass(slots=True)
class AudioPlan:
    """The audio half of a plan: parts, seconds, and dollars, before a cent is spent."""

    duration: float = 0.0
    parts: int = 0
    buying_parts: list[int] = field(default_factory=list)
    buying_seconds: float = 0.0
    # Transcription priced from the clock, translation guessed from a speech rate —
    # the words do not exist yet, and the page says "about" for exactly this reason.
    transcription: float = 0.0
    translation_guess: float = 0.0


@dataclass(slots=True)
class Plan:
    """What a build will do, decided before anything is spent."""

    document: Document
    segmented: SegmentedDocument | None = None
    cached_translation: Translation | None = None
    #: English the text brings with it — a dialogue's, written line by line against the
    #: Hebrew, or a curated video's, bought once by the operator and shipped beside it.
    #: Decided here rather than at the moment of writing, because everything downstream
    #: turns on it: nothing is estimated, nothing is bought, and no provider has to be
    #: ready. A build of one of these works with no key at all.
    carried: Translation | None = None
    estimated_cost: float = 0.0
    # How the text divides, and how much of it this estimate covers. A book is priced a
    # chapter at a time, so the two differ and the page needs both to say anything true.
    chapters: int = 1
    buying: int = 0
    # The segments that number counts. Kept rather than recomputed, so what the page
    # prices and what the build buys cannot come apart.
    buying_segments: list[Segment] = field(default_factory=list)
    # For an imported recording: what this build will hear, and what hearing costs.
    audio: AudioPlan | None = None
    #: The translation's price, still being counted (`plan(soon=True)`, 2026-10-06):
    #: `estimated_cost` leaves it out until `settle` adds it. `floor` is the same price at
    #: the local rate, for a caller deciding whether to start its own work early.
    counting: Future[float] | None = None
    floor: float = 0.0

    @property
    def needs_payment(self) -> bool:
        return self.cached_translation is None and self.estimated_cost > 0

    def settle(self) -> None:
        """Wait for the count, if one is going, and add it to `estimated_cost`."""
        if self.counting is not None:
            self.estimated_cost += self.counting.result()
            self.counting = None
            self.floor = 0.0


@dataclass(slots=True)
class Result:
    out_dir: Path
    document: Document
    segmented: SegmentedDocument
    translation: Translation
    translations: list[Translation] = field(default_factory=list)
    annotation: Annotation | None = None
    glossary: Glossary | None = None
    vocalization: Vocalization | None = None
    pages: list[Path] = field(default_factory=list)
    reused: list[str] = field(default_factory=list)
    # What this build really cost, from the API's own numbers rather than the estimate.
    spent: Usage = field(default_factory=Usage)

    @property
    def index(self) -> Path:
        return self.pages[0]


def named_in(source: Document, segmented: SegmentedDocument) -> dict[str, str]:
    """Segments whose English is known, and must not be bought or guessed at.

    One case so far: the weekly's byline. It is the product's own name written in
    Hebrew — חובר בידי צוות תרגום — and תרגום is also the ordinary word for a
    translation, so a translator did the reasonable thing and rendered it "Compiled by
    the translation team". A name is not a thing to translate, and the English for this
    one was decided when it was written.

    Module-level rather than a method of Build, because a build is not the only thing
    that renders a page from these artifacts. The correction is applied in memory and the
    translation on disk keeps the model's wording, so `targum rebuild` reading that file
    put "the translation team" back on the page — which it did, on the box, for as long as
    the weekly was rebuilt at all. Anything that renders a weekly has to apply this.
    """
    if not source.source.startswith("weekly:"):
        return {}
    from .weekly.entries import BYLINE_WAS, BYLINES_HE

    return {
        segment.id: BYLINE_WAS
        for segment in segmented.segments
        if segment.kind is BlockKind.byline
        and segment.text.strip() in {line.strip() for line in BYLINES_HE}
    }


#: Where an English paragraph is cut into sentences, to meet a story's sentences one for
#: one: after a stop, a question or an exclamation (a closing quote may follow it), before
#: whatever starts the next sentence.
_ENGLISH_SENTENCE = re.compile(r"(?<=[.!?…])[\"”’)]*\s+(?=[\"“‘(A-Z0-9])")


def _story_english(source: Document, segmented: SegmentedDocument) -> Translation | None:
    """A story's English, which the scene loop wrote paragraph by paragraph beside its
    French (`ingest/fetch/story.py`), so a build never buys one (builder-2's note on the
    French A2 ship, 2026-11-19: `story:` fell through to the machine).

    A paragraph is one block and may be several sentences. Where its English cuts into as
    many sentences as the French did, they go one to one; where it does not, the whole
    paragraph's English goes with its first sentence and the rest carry none, which reads
    as a paragraph's gloss rather than as a wrong line. None where the file holds no
    English at all, so nothing changes for a story that has none."""
    from .ingest.fetch import story as story_module

    paragraphs = [
        paragraph
        for paragraph in story_module.read(source.source.split(":", 1)[1])["paragraphs"]
        if str(paragraph.get("text", "")).strip()
    ]
    english = {f"b{n:04d}": str(p.get("english") or "").strip() for n, p in enumerate(paragraphs)}
    if not any(english.values()):
        return None
    by_block: dict[str, list[str]] = {}
    for segment in segmented.segments:
        by_block.setdefault(segment.block_id, []).append(segment.id)
    segments: dict[str, str] = {}
    for block, ids in by_block.items():
        said = english.get(block, "")
        if not said:
            continue
        cut = [one.strip() for one in _ENGLISH_SENTENCE.split(said) if one.strip()]
        if len(cut) == len(ids):
            segments.update(zip(ids, cut, strict=True))
        else:
            segments[ids[0]] = said
            segments.update({one: "" for one in ids[1:]})
    if not segments:
        return None
    return Translation(
        name=source.title or "a story",
        document_hash=segmented.document_hash,
        source_language=segmented.language,
        target_language="en",
        provider="authored",
        kind="authored",
        segments=segments,
    )


#: The file an English withheld by choice is written to (targum-internal#774).
WITHHELD_FILE = "withheld.en.json"


def withheld_english(segmented: SegmentedDocument, target_language: str = "en") -> Translation:
    """The English a Jewish text has none of, by choice (targum-internal#774): a
    rendering with no lines, so the reader opens on the text alone and says nothing is
    owed, and `rebuild`, which reads this directory, still finds the text built."""
    return Translation(
        name="",
        document_hash=segmented.document_hash,
        source_language=segmented.language,
        target_language=target_language,
        provider=WITHHELD,
        kind=WITHHELD,
        segments={},
    )


def reading_fingerprint(segment: Segment, vocalization: Vocalization | None) -> str:
    """What a segment was when its words were read: its text and its pointing, hashed.

    The pointing is in it because the words are read from both: a pronunciation is
    made from the vowels, and a pointed source's marks settle some lemmas.
    """
    pointed = vocalization.segments.get(segment.id, "") if vocalization is not None else ""
    said = f"{segment.language or ''}\x00{segment.text}\x00{pointed}"
    return hashlib.sha256(said.encode("utf-8")).hexdigest()[:16]


class Build:
    def __init__(
        self,
        source: str,
        *,
        target_language: str,
        source_language: str | None = None,
        # What to call it, where the source will not say. Ben Yehuda's plain-text
        # downloads put the title and the author in the first line as prose, so nothing
        # parses one out and a book lands on a shelf named after its file.
        title: str = "",
        style: Style = Style.natural,
        provider_name: str = "anthropic",
        model: str | None = None,
        owner: str = "",
        out: Path | None = None,
        out_root: Path | None = None,
        # The library this build writes into, for the corpus ledger's one question of it:
        # is the folder a reader's home (targum-internal#162)? Only where `out_root` is not
        # already the library — a command-line build names its own folder with `out`.
        library: Path | None = None,
        force: bool = False,
        batch_size: int = 20,
        effort: str = "medium",
        segmenter: Segmenter | None = None,
        # A file on disk, or anything ingest reads: a catalogue text's published
        # translation is a wikisource: or gutenberg: name, not something downloaded
        # by hand first.
        translations: Sequence[Path | str] = (),
        machine: bool | None = None,
        difficulty: bool = False,
        gloss: bool = False,
        gloss_model: str | None = None,
        aligner: align_module.Aligner | None = None,
        annotator: annotate_module.Annotator | None = None,
        # Or only the lemmatizer, shared across builds: the Stanza models it holds are
        # most of a build's memory, and a run that builds a hundred texts with one each
        # is a run the box kills. The annotator itself stays per build — whether a text
        # gets readings depends on what that text has.
        lemmatizer: annotate_module.Lemmatizer | None = None,
        vocalizer: vocalize_module.Vocalizer | None = None,
        # Which languages whoever this build is for reads. A translation into any other
        # is left out of the reader — see `render`. None asks nobody, which is the command
        # line and a machine somebody runs themselves.
        reads: Sequence[str] | None = None,
        # The weekly's chrome: other levels of the same issue, and the line saying how
        # it was made. Both ride into `render` untouched; nothing else in the pipeline
        # looks at them.
        siblings: list[dict[str, str]] | None = None,
        whole: bool = False,
        # Audio import: which transcriber turns the recording into words, and a
        # transcript the reader already has — an .srt or .vtt whose timings are used
        # as given. Both ignored for every source that is not audio.
        transcriber_name: str = "",
        # Or the transcriber itself, the way a segmenter or annotator can arrive
        # already built: what the tests hand in, and what a server could share.
        transcriber: Any = None,
        transcript: Path | str | None = None,
        # Whether a video source keeps its pictures. Off, the import is the audio one
        # exactly — for whoever wants the talk, not the talking head.
        video: bool = True,
        # Whether an Instagram post of pictures has its pictures read too. Off, the post
        # is its caption, which costs nothing to read — the hosted card's default.
        pictures: bool = False,
        # The daf's way through the Bavli, for an amud cut into the corpus
        # (`talmud.build`): where it stands, its neighbours and the tractates. Rides into
        # `render` untouched, like `siblings`.
        daf_nav: Mapping[str, Any] | None = None,
        notify: Notify | None = None,
    ) -> None:
        self.source = source
        #: Where a fetched recording lives, when it was fetched from somewhere that is
        #: its home rather than a file: `_adopt_audio` sets it for a YouTube address
        #: and the manifest carries it, so the reader can hand the video back.
        self.home = ""
        #: Called with the reader's folder and the document just before the first page is
        #: written, for whatever the source keeps beside the reader (a post's `post.json`).
        #: Set by the server; None for every other build.
        self.beside: Callable[[Path, Document], None] | None = None
        #: What the author typed under a reel or a TikTok, which the door read at the
        #: quote. Kept beside the recording for the ingester, which puts it after the
        #: transcript as its own paragraphs (targum-internal#158). Set by the server.
        self.caption = ""
        self.target_language = target_language
        self.source_language = source_language
        self.style = style
        self.provider_name = provider_name
        self.title = title
        self.force = force
        self.notify = notify or (lambda _message: None)
        self.cache = Cache()
        self.segmenter: Segmenter = segmenter or HebrewSegmenter()
        self.translation_files: list[Path | str] = list(translations)
        # Supplying a published translation is a reason not to pay for a machine one,
        # unless the point is to compare them.
        self.machine = (not self.translation_files) if machine is None else machine
        # A Jewish text with no English by choice (targum-internal#774) opens in its own
        # language alone, and nothing is bought for it: not at a press, not at a seed.
        # Asked only where nobody said otherwise, so `--machine` still reaches a machine.
        from . import catalogue as catalogue_module

        self.english_withheld = (
            machine is None
            and not self.translation_files
            and catalogue_module.english_withheld(source, target_language)
        )
        if self.english_withheld:
            self.machine = False
        self._aligner = aligner
        # Glosses need the same lemmas difficulty does, so asking for one implies the other.
        self.siblings = siblings
        self.daf_nav = daf_nav
        self.whole = whole
        self.difficulty = difficulty or gloss
        self.gloss = gloss
        # Meanings may be bought on a cheaper model than the prose; hosted, they are.
        self.gloss_model = gloss_model
        self._annotator = annotator
        self._lemmatizer = lemmatizer
        # The lemmatizer the last annotation ran with, so what it spent is on the receipt.
        self._reading: object | None = None
        self._vocalizer = vocalizer
        self.provider: Any = build_provider(
            provider_name, model=model, batch_size=batch_size, effort=effort
        )
        self.model = getattr(self.provider, "model", None)
        # Whose build this is. Only used to scope the cache for a text that is not
        # public, so one person's upload is never re-served to another.
        self.owner = owner
        self.reads = set(reads) if reads is not None else None
        self._glosser: Any = None
        self.transcriber_name = transcriber_name
        self.transcript = Path(transcript) if transcript else None
        #: True when a recording's supplied transcript was read as `DEFAULT_LANGUAGE`
        #: because nothing named its language. Nothing hears it to check, so the command
        #: line says so rather than letting Italian arrive segmented as Hebrew.
        self.language_assumed = False
        self.video = video
        self.pictures = pictures
        self._episode: Any = None
        self._transcriber: Any = transcriber
        #: The refiner this build ran, once it has run one: what it bought — the
        #: punctuation a hearing came back without — is on the receipt.
        self._refiner_used: Any = None
        self._out = out
        self._out_root = out_root
        self._library = library
        self._resolved_out: Path | None = None
        self.reused: list[str] = []
        # What this build's words used to be called, when it re-annotated a text that had
        # already been annotated by something else. None until that happens, which is
        # every build but the one after an annotator changes (targum-internal#141).
        self.moves: dict[str, object] | None = None

    # -- locations ---------------------------------------------------------

    def out_dir(self, document: Document) -> Path:
        if self._resolved_out is None:
            # A file is known by its name; anything fetched by link or identifier is
            # known by its title, since "wikisource:he:..." makes a poor folder.
            path = Path(self.source)
            name = slug(
                path.stem if path.is_file() else (self.title or document.title or path.stem)
            )
            root = self._out_root or (Path.cwd() / "targum-out")
            self._resolved_out = self._out or (root / f"{name}-{document.language}")
        return self._resolved_out

    @property
    def covers(self) -> Path:
        """Where drawn covers live: one directory for the library, not one per text.

        A cover belongs to a text rather than to a build of it, and two readers of the
        same book share the drawing the same way they share its English.
        """
        return (self._out_root or (Path.cwd() / "targum-out")) / "thumbs"

    @property
    def resolved_out(self) -> Path:
        if self._resolved_out is None:
            raise RuntimeError("out_dir is resolved during ingest")
        return self._resolved_out

    def translation_path(self, out: Path) -> Path:
        return (
            out
            / "translations"
            / f"{self.provider_name}.{self.style.value}.{self.target_language}.json"
        )

    # -- stages ------------------------------------------------------------

    def ingest(self) -> Document:
        from urllib.parse import urlparse

        # Before anything asks whether this is a film: a `/p/` address is one only if the
        # post says so, and a post of pictures leaves here as a text.
        self._adopt_post()
        if not self.is_recording_source and urlparse(str(self.source)).scheme in ("http", "https"):
            # An episode page or a feed resolves to its audio before anything is read
            # as an article. One extra fetch for a page that turns out to be prose —
            # against silently reading a podcast's show notes as the text, cheap.
            from .audio import episode as episode_module

            found = None
            try:
                found = episode_module.find(str(self.source))
            except UnsupportedSource:
                # A platform that keeps its audio to itself is refused by name —
                # reading its page as an article would import the show notes.
                raise
            except TargumError:
                found = None
            if found is not None:
                self._episode = found
                self.source = found.audio_url
                if self.title == "" and found.title:
                    self.title = found.title
        if self.is_recording_source:
            self._adopt_audio()
        fresh = ingest.load(self.source, language=self.source_language)
        # Where the source will not name itself, the caller may. Only ever as a fallback:
        # a title parsed out of the text is the text's own and beats anything passed in.
        if self.title and not fresh.title:
            fresh.title = self.title
        path = self.out_dir(fresh) / "document.json"
        if not self.force:
            existing = read_artifact(Document, path)
            if existing is not None:
                # The stored hash may predate a hand edit. Recompute from the blocks.
                actual = existing.recompute_hash()
                if actual != existing.content_hash:
                    existing.content_hash = actual
                    existing.write(path)
            if (
                existing is not None
                and fresh.source_hash
                and existing.source_hash
                and existing.source_hash != fresh.source_hash
            ):
                # The file itself changed, so the artifact describes a different text.
                existing = None
            if existing is not None and existing.ingester != fresh.ingester:
                # targum reads this format differently now, so the old extraction is
                # stale rather than edited. Re-ingest.
                existing = None
            if existing is not None and existing.content_hash != fresh.content_hash:
                # Someone edited the extraction by hand. Their version wins.
                self.notify(f"Using the edited {path.name}")
                self.reused.append("document (edited)")
                if self.source_language:
                    existing.language = self.source_language
                return existing
            if existing is not None and self.title and not existing.title:
                # A name is not part of the text, so an artifact written before anyone
                # knew the name is not stale — it is nameless. Five books were built from
                # plain .txt files this way and opened with nothing at the top of the
                # page; re-ingesting to fix that would change nothing but the metadata
                # and would risk the translation keyed to it.
                existing.title = self.title
                existing.write(path)
            if existing is not None:
                self.reused.append("document")
                return existing
        # A reader's corrections, put back into a text read again from its source: a
        # recording grows by being ingested whole again (targum-internal#533).
        from . import correct as correct_module

        if correct_module.replay_document(path.parent, fresh):
            fresh.content_hash = fresh.recompute_hash()
        fresh.write(path)
        # An article's pictures, kept beside the reader now, so no page ever fetches one
        # (design.md §12, "A text keeps the shape its edition gives it", 2026-11-04).
        if any(block.picture for block in fresh.blocks):
            from . import figures

            figures.keep(fresh, path.parent)
        return fresh

    def segment(self, document: Document) -> SegmentedDocument:
        from .refs import refuse_refless

        path = self.out_dir(document) / "segments.json"
        if not self.force:
            existing = read_artifact(SegmentedDocument, path)
            if existing is not None and existing.document_hash == document.content_hash:
                # A Tanakh text kept from before refs is refused before it is read again
                # (#507): everything a build does after this reads these segments.
                refuse_refless(document, existing)
                self.reused.append("segments")
                return existing
        segmented = segment_document(document, self.segmenter)
        # And where the reader cut it into parts, at the lines that are still there.
        from . import correct as correct_module

        correct_module.replay_breaks(path.parent, segmented)
        if not segmented.segments:
            # The file's own name, never the path it was written to on this disk: an
            # upload's path is the server's, and a reader was being shown it.
            named = Path(self.source).name if Path(self.source).exists() else self.source
            raise TargumError(
                f"We couldn't find any text to read in {named}.", key="file.no-text", name=named
            )
        refuse_refless(document, segmented)
        segmented.write(path)
        return segmented

    # Sources whose text is public, and whose translation may therefore be shared.
    # A translation is expensive and identical for everybody, so two subscribers reading
    # the same Gutenberg novel should pay for it once between them. An uploaded file is
    # somebody's own and is not shared, which is the position A7 has to take anyway —
    # and it costs almost nothing, because the overlap that makes sharing worth having
    # happens precisely where texts are public. Two people uploading the same private
    # file is not a thing that happens.
    PUBLIC_SOURCES = (
        "gutenberg:",
        "wikisource:",
        "sefaria:",
        "http://",
        "https://",
        "catalogue:",
        # An issue of the weekly is one public text that everybody reads. Its English
        # is bought once and shared, like a Gutenberg novel's.
        "weekly:",
        # A dialogue likewise, and more simply: its English is written with the scene,
        # so there is nothing to buy at all.
        "dialogue:",
        # And a story targum wrote (`fetch/story.py`): one public text, its English
        # bought once and shared.
        "story:",
        # And a curated video, which is a dialogue's arrangement with a different
        # author: the operator bought the English once, on a laptop, and shipped it
        # beside the video. Public here so the key is the key everybody arrives at —
        # the same text under an owner's key would be a second copy nobody can reach.
        "video:",
    )

    def shared_source(self) -> bool:
        return str(self.source).startswith(self.PUBLIC_SOURCES)

    def cache_key(self, segmented: SegmentedDocument, segments: list[Segment] | None = None) -> str:
        """The key for a run of segments — a chapter, or the whole text.

        Keyed on the segments' own text rather than on the document, so a book that was
        translated as far as chapter four keeps those four chapters when the fifth is
        asked for, and so two readers of the same book share every chapter they have both
        reached. Keyed on the document, as it was, a part-translated book cached under a
        key nothing would ever ask for again.
        """
        run = segments if segments is not None else segmented.segments
        return self.cache.key(
            "translate",
            source=segmented.language,
            target=self.target_language,
            provider=self.provider_name,
            model=self.model,
            style=self.style.value,
            # The text itself, so identical prose keys the same wherever it came from.
            text=[segment.text for segment in run],
            # Private texts get a key nobody else can arrive at.
            owner="" if self.shared_source() else self.owner,
        )

    def cached(self, segmented: SegmentedDocument) -> Translation | None:
        if self.force:
            return None
        on_disk = read_artifact(Translation, self.translation_path(self.resolved_out))
        if on_disk is not None and on_disk.document_hash == segmented.document_hash:
            self.reused.append("translation")
            # The label is cosmetic and not part of the cache key, so keep it current
            # rather than invalidating paid-for work over a rename.
            on_disk.name = self._translation_name()
            return on_disk
        # The shared cache is not consulted here any more. It holds runs of segments — a
        # chapter at a time — rather than whole documents, so it is read in `_translated`
        # where the run is known. What is left here is this build's own artifact.
        return None

    def translate(
        self,
        segmented: SegmentedDocument,
        on_progress: Progress | None = None,
        only: list[Segment] | None = None,
    ) -> Translation:
        """Translate the whole text, or one run of it.

        `only` is a chapter. A book is translated a chapter at a time — nobody reads a
        novel the week they open it, and paying up front for chapters a reader will
        never reach is the single largest avoidable cost in the product.
        """
        cached = self.cached(segmented)
        if cached is not None and only is None:
            return cached

        run = only if only is not None else segmented.segments
        # An imported recording's untranscribed parts sit in the text as placeholders —
        # a clock range each — so a heading can open their section. A clock is not a
        # sentence anybody should pay to translate.
        run = [segment for segment in run if not segment.ref.endswith(":waiting")]
        mapping = dict(cached.segments) if cached is not None else {}

        # Whatever this run already has, from a previous sitting or from somebody else
        # who read the same book. Only the rest is paid for.
        owed = [segment for segment in run if segment.id not in mapping]
        if owed:
            mapping |= self._translated(segmented, owed, on_progress)
        translation = Translation(
            name=self._translation_name(),
            document_hash=segmented.document_hash,
            source_language=segmented.language,
            target_language=self.target_language,
            provider=self.provider_name,
            model=self.model,
            style=self.style,
            segments=mapping,
        )
        translation.write(self.translation_path(self.resolved_out))
        if only is not None:
            # A chapter bought after the reader was built (the server's Translate):
            # the build's own pass below never sees it. Off unless `TARGUM_LEDGER` is set.
            from . import ledger as ledger_module

            ledger_module.mirror_translations(self.resolved_out, self._library or self._out_root)
        return translation

    def _first_chapters(
        self, segmented: SegmentedDocument, count: int, also: Sequence[int] = ()
    ) -> list[Segment] | None:
        """What this build will translate now: the first `count` sections, and anything
        already paid for.

        A text that does not divide into chapters is translated whole: the machinery for
        paying by the chapter is worth nothing on an article, which costs five cents.

        The rationing is about money, so it only applies to chapters that cost something.
        A book whose English is already in the shared cache — the prose canon, bought once
        — arrives whole, rather than opening at chapter one with a row of Translate
        buttons against work that has been done and paid for.
        """
        from .render.builder import split_sections

        sections = split_sections(segmented)
        if len(sections) < 2:
            return None
        wanted = {sid for section in sections[:count] for sid in section.segment_ids}
        if also:
            # The named parts of an imported recording, wherever their sections landed.
            # By ref rather than by number: a long part can split into two sections.
            by_id = {segment.id: segment for segment in segmented.segments}
            names = {f"part {n}" for n in also}
            for section in sections:
                refs = {by_id[sid].ref.split(":", 1)[0] for sid in section.segment_ids}
                if refs & names:
                    wanted |= set(section.segment_ids)
        if not self.force:
            for section in sections[count:]:
                run = self.chapter_segments(segmented, section.number)
                if self.bought(segmented, run):
                    wanted |= set(section.segment_ids)
        return [segment for segment in segmented.segments if segment.id in wanted]

    def chapter_segments(self, segmented: SegmentedDocument, number: int) -> list[Segment]:
        """One chapter's segments, by its number on the contents page."""
        from .render.builder import split_sections

        for section in split_sections(segmented):
            if section.number == number:
                ids = set(section.segment_ids)
                return [segment for segment in segmented.segments if segment.id in ids]
        return []

    def _translated(
        self,
        segmented: SegmentedDocument,
        owed: list[Segment],
        on_progress: Progress | None,
    ) -> dict[str, str]:
        """One run of segments, from the cache where possible and the API where not.

        The cache is consulted per run rather than per document, so a book stopped at
        chapter four keeps those four when the fifth is asked for. Each run is written
        back under its own key, which is also what makes a build resumable: an
        interrupted chapter costs a chapter, not a book.
        """
        key = self.cache_key(segmented, owed)
        # `force` means force: it has to reach past the shared cache too, or "redo this
        # properly" quietly hands back the same answer that was being questioned.
        held = self.held_for(segmented, owed)
        wanted = [segment for segment in owed if segment.id not in held]

        if not wanted:
            self.reused.append("translation (cache)")
            if on_progress:
                on_progress(len(owed))
            return held

        if held:
            # A run that died partway is money already spent, and it is written down.
            # Only the rest is bought. The sentences either side of a batch are its
            # context, so a resumed run has slightly less of it than a fresh one — which
            # is a smaller price than translating the first eighty per cent again.
            self.notify(f"{len(held)} of {len(owed)} sentences were already translated.")
            if on_progress:
                on_progress(len(held))

        def keep(done: dict[str, str]) -> None:
            """Write down every batch as it lands, under the key for the whole run."""
            self.cache.put("translate", key, {"segments": held | done})

        # Positionally, as every other call to a provider here is: a double in a test
        # implements this protocol too, and naming the arguments would make its parameter
        # names part of the contract. Only the new one is a keyword.
        fresh: dict[str, str] = self.provider.translate(
            wanted,
            segmented.language,
            self.target_language,
            self.style,
            on_progress,
            on_batch=keep,
        )
        whole = held | fresh
        self.cache.put("translate", key, {"segments": whole})
        # And under each chapter's own key. A run of several chapters — the first part
        # of a recording plus the one somebody asked for — caches under the key of its
        # combined text, which no later run ever recomputes; `held_for` asks by the
        # chapter, so the chapter is where the money must be findable.
        from .render.builder import split_sections

        sections = split_sections(segmented)
        if len(sections) >= 2:
            translated = set(whole)
            for section in sections:
                ids = set(section.segment_ids)
                if not (ids & translated):
                    continue
                chapter = [segment for segment in segmented.segments if segment.id in ids]
                section_key = self.cache_key(segmented, chapter)
                if section_key == key:
                    continue
                kept = self.held(section_key)
                mine = {sid: whole[sid] for sid in ids if sid in whole}
                self.cache.put("translate", section_key, {"segments": kept | mine})
        return whole

    def held_for(self, segmented: SegmentedDocument, run: list[Segment]) -> dict[str, str]:
        """Every sentence of this run already paid for, under whichever key it was bought.

        A chapter bought on its own sits under its own key, a book bought whole under
        the document's, and a run of several chapters under theirs. A run that spans
        chapters bought one at a time matches none of them by its own key alone, and
        would buy every one of them again. `force` still means force: it reaches past
        the shared cache too, or "redo this properly" hands back the answer in question.
        """
        if self.force:
            return {}
        wanted = {segment.id for segment in run}
        keys = [self.cache_key(segmented, run), self.cache_key(segmented)]
        from .render.builder import split_sections

        sections = split_sections(segmented)
        if len(sections) >= 2:
            for section in sections:
                ids = set(section.segment_ids)
                if ids & wanted:
                    chapter = [segment for segment in segmented.segments if segment.id in ids]
                    keys.append(self.cache_key(segmented, chapter))
        found: dict[str, str] = {}
        for key in dict.fromkeys(keys):
            for sid, text in self.held(key).items():
                if sid in wanted and sid not in found:
                    found[sid] = text
            if len(found) == len(wanted):
                break
        return found

    def held(self, key: str) -> dict[str, str]:
        """What has been translated for this run so far, whole or in part.

        A partial entry is the ordinary shape of an interrupted build: batches are
        written down as they finish, so what is here is what has been paid for.
        """
        stored = self.cache.get("translate", key)
        if isinstance(stored, dict) and isinstance(stored.get("segments"), dict):
            return {str(k): str(v) for k, v in stored["segments"].items()}
        return {}

    def bought(self, segmented: SegmentedDocument, run: list[Segment]) -> bool:
        """Whether every sentence of this run is already paid for.

        Not "is there an entry": since a dying run leaves a partial one, an entry alone
        no longer means a chapter is free, and treating it as free is how a reader gets
        charged for something a page told them they already had.
        """
        held = self.held_for(segmented, run)
        return bool(run) and all(segment.id in held for segment in run)

    @property
    def aligner(self) -> align_module.Aligner:
        if self._aligner is None:
            self._aligner = align_module.Aligner()
        return self._aligner

    def already_here(self, made: list[Translation]) -> list[Translation]:
        """Translations the folder already holds that this build did not make.

        Building the same text into a second language used to take the first one away:
        the reader was rendered from this run's translations alone, so `--to ru` left a
        text that could no longer be read in English — with the English still sitting in
        the folder, paid for, unreachable. A build adds a language rather than replacing
        one, and the reader's picker is where the two meet.

        This run's own work wins, matched on the three things that name a translation, so
        a rebuild of the same pair replaces rather than duplicates it.
        """
        theirs = {(t.provider, t.style, t.target_language) for t in made}
        out: list[Translation] = []
        for path in sorted((self.resolved_out / "translations").glob("*.json")):
            translation = read_artifact(Translation, path)
            if translation is None:
                continue
            if (translation.provider, translation.style, translation.target_language) in theirs:
                continue
            if is_withheld(translation) and any(
                t.target_language == translation.target_language for t in made
            ):
                # An English withheld gives way to one this build has.
                continue
            out.append(translation)
        return out

    def aligned(self, source: Document, segmented: SegmentedDocument) -> list[Translation]:
        """Ingest, segment and align every supplied translation."""
        from .align import parallel

        out: list[Translation] = []
        mine = parallel.parallel_key(source)
        for path in self.translation_files:
            document = ingest.load(str(path))
            target = segment_document(document, self.segmenter)
            # A commentary is named by its reference, which says what it is on both
            # sides: Sefaria titles the Hebrew of Rashi in Hebrew (targum-internal#414).
            name = (
                commentary_ref(document.source)
                or document.title
                or (path.stem if isinstance(path, Path) else str(path))
            )

            # Some pairs do not need matching: both sides were published against the same
            # verse numbering, so the correspondence is stated rather than inferred. Both
            # must say so and say the same thing — never guessed from the shapes.
            theirs = parallel.parallel_key(document)
            declared = mine is not None and mine == theirs
            if mine is not None and theirs is not None and mine != theirs:
                self.notify(f"{name} covers a different range; matching it instead.")

            # A matched alignment points at the translation's segment ids, and those are
            # drawn fresh on every build, not reused from disk. So the thing that drew
            # them is part of the key: when the English stopped being split by Stanza
            # (2026-09-13), an alignment keyed on the document alone would have been
            # found, pointed at ids that no longer exist, and rendered blank rows. A
            # declared pairing never splits prose, and its key is left as it was.
            drawn = {} if declared else {"segmenter": target.segmenter}
            key = self.cache.key(
                "align",
                document=segmented.document_hash,
                translation=target.document_hash,
                aligner=parallel.NAME if declared else self.aligner.name,
                **drawn,
            )
            stored = self.cache.get("align", key)
            if isinstance(stored, dict):
                alignment = Alignment.model_validate(stored)
                self.reused.append(f"alignment ({name})")
            elif declared:
                # No embeddings, no model, nothing downloaded: the publisher already
                # numbered both sides and this copies that down.
                alignment = parallel.pair(segmented, target, name)
                self.cache.put("align", key, alignment.model_dump(mode="json"))
            else:
                self.notify(f"Matching {name} to the source…")
                alignment = self.aligner.align(segmented, target, name)
                self.cache.put("align", key, alignment.model_dump(mode="json"))
            alignment.write(
                self.resolved_out / "alignments" / f"{slug(name)}.{target.language}.json"
            )
            projected = align_module.to_translation(alignment, target, document=document)
            # The projection goes to disk beside a machine translation, not only into
            # this run's memory. The alignment alone cannot be re-rendered later: it
            # holds links, not text, and the published translation's segments are not
            # kept anywhere. Without this, `targum rebuild` reports a catalogue reader
            # as "never translated" and skips it — so the readers that cost nothing to
            # build were the only ones a design change could never reach.
            projected.write(
                self.resolved_out / "translations" / f"aligned.{slug(name)}.{target.language}.json"
            )
            out.append(projected)
        return out

    def named(self, source: Document, segmented: SegmentedDocument) -> dict[str, str]:
        """Segments whose English is known, and must not be bought or guessed at.

        See `named_in`, which is where this lives so that `targum rebuild` can apply the
        same corrections without standing a whole Build up to ask.
        """
        return named_in(source, segmented)

    def authored(self, source: Document, segmented: SegmentedDocument) -> Translation | None:
        """English that arrives with the text and is never bought.

        The catalogue's rule, applied to two texts targum carries rather than fetches:
        where a translation already exists, no model is asked for one.

        A dialogue goes further than a catalogue pair — there is nothing to align
        either, because the English was written line by line against the Hebrew and the
        correspondence is a fact of the file rather than something to infer from shapes.
        One turn is one block is one segment, which is what `UNSPLIT` guarantees.

        A curated video's English was not written by hand here; it was bought once by
        the operator, or aligned from the video's own published track, before the video
        was shipped. So it arrives as it was made — provider, model and `kind` all kept,
        because a machine translation that stops saying so at the shelf is the one thing
        this must not do. What it saves is the box buying, per video, an English that
        has already been paid for.
        """
        if source.source.startswith("video:"):
            from .video import store as video_store

            held = video_store.english(source.source.split(":", 1)[1])
            # Keyed by segment id, and the ids are the ones this document segments to —
            # deterministic and blind to the source, which is what lets an English cut
            # on a laptop go on fitting a document re-segmented on the box. A store
            # whose text has moved under its translation fits nothing, and says so by
            # matching no segment rather than by mispairing.
            if held is None or not (set(held.segments) & {s.id for s in segmented.segments}):
                return None
            held.document_hash = segmented.document_hash
            return held
        if source.source.endswith(".chat"):
            # A conversation the chat wrote down: every line came with its English, by
            # the contract in `chat/hebrew.py`, and `ingest/transcript.py` numbers the
            # blocks the same way it reads them here. Nothing is bought.
            from .ingest import transcript as transcript_ingest

            english = transcript_ingest.english_by_block(Path(source.source))
            segments = {
                segment.id: english[segment.block_id]
                for segment in segmented.segments
                if segment.block_id in english
            }
            if not segments:
                return None
            return Translation(
                name=source.title or "a conversation",
                document_hash=segmented.document_hash,
                source_language=segmented.language,
                # In the language its lines were written in: Russian for an account that
                # reads Russian and not English, which was labelled English until
                # 2026-09-15 (targum-internal#287).
                target_language=transcript_ingest.into_of(Path(source.source)),
                provider="authored",
                kind="authored",
                segments=segments,
            )
        if source.source.startswith("story:"):
            return _story_english(source, segmented)
        if not source.source.startswith("dialogue:"):
            return None
        from .dialogue import index as dialogue_index

        scene = dialogue_index.load(source.source.split(":", 1)[1])
        english = {f"b{n:04d}": turn.english for n, turn in enumerate(scene.turns) if turn.english}
        segments = {
            segment.id: english[segment.block_id]
            for segment in segmented.segments
            if segment.block_id in english
        }
        if not segments:
            return None
        return Translation(
            name=scene.english or scene.id,
            document_hash=segmented.document_hash,
            source_language=segmented.language,
            target_language="en",
            provider="authored",
            kind="authored",
            segments=segments,
        )

    def _dictionary(self, language: str) -> dict[str, Any]:
        """What the dictionary already holds, for the annotator to fill roots from.

        Cache only, and deliberately: a build must not discover halfway through that it
        owes money for a field, and the root and binyan are an improvement on a card
        rather than a thing a reader is waiting for. `targum dictionary` buys them; this
        picks up whatever has been bought. A box that has bought nothing annotates
        exactly as before, down to the annotator's name.
        """
        from .annotate import dictionary as dictionary_module

        return dictionary_module.for_language(language, self.cache)

    @staticmethod
    def _words_owed(
        existing: Annotation, segmented: SegmentedDocument, only: list[Segment] | None
    ) -> bool:
        """Whether a paid-for annotation lacks words this build is buying.

        A text the model reads is annotated a chapter at a time, so an annotation with the
        right name can still be missing the chapters bought since. Only for those
        languages: every other annotator reads the whole text for nothing, and asking
        would re-read a shelf to answer a question it never had.
        """
        from .annotate import model_lemma

        if not model_lemma.reads(segmented.language):
            return False
        wanted = only or segmented.segments
        return any(
            segment.id not in existing.tokens and any(ch.isalpha() for ch in segment.text)
            for segment in wanted
        )

    def annotate(
        self,
        segmented: SegmentedDocument,
        vocalization: Vocalization | None = None,
        only: list[Segment] | None = None,
    ) -> Annotation | None:
        """Difficulty bands, when asked for, and how each word is said where that can be had."""
        if not self.difficulty:
            return None
        path = self.resolved_out / "annotation.json"
        self.notify("Finding each word's dictionary form…")
        # A Tanakh is banded against the Tanakh. wordfreq's Hebrew is contemporary
        # Israeli media, which asks the wrong question of scripture and answers it
        # confidently: vocabulary that is everywhere in Torah but has left modern usage
        # would show as "very hard" to somebody for whom it is the first thing to learn.
        # `for_source` returns None for everything else, and `Annotator` then takes its
        # own default, so no other text is affected.
        from .annotate import biblical, lemma

        # A reading needs vowels above the word and phonikud installed to turn them into
        # sounds. Where either is missing the annotation is made without readings and
        # named for that, so a machine with both redoes the text instead of inheriting
        # the gap — which costs nothing, since this runs here.
        pronouncer: annotate_module.Pronouncer | None = None
        if vocalization is not None and annotate_module.pronounceable(segmented.language):
            candidate = annotate_module.PhonikudPronouncer()
            if candidate.available()[0]:
                pronouncer = candidate

        # A language the model reads is paid for, so this build reads only what it is
        # buying: the chapters it translates, and whatever an earlier build already read.
        allowed = {segment.id for segment in only} if only else None
        annotator = self._annotator or annotate_module.Annotator(
            lemmatizer=lemma.for_language(
                self._lemmatizer
                or lemma.for_text(self.source, segmented.language, buy=True, allowed=allowed),
                segmented.language,
            ),
            bands=biblical.for_source(self.source),
            pronouncer=pronouncer,
            **self._dictionary(segmented.language),
        )
        self._reading = getattr(annotator, "lemmatizer", None)
        existing = read_artifact(Annotation, path)
        if not self.force:
            # Same text, and made by the same annotator that would run now. Naming
            # the annotator is what lets a new word-level feature reach texts already
            # built: a file from before it names something else, so it is redone.
            # Redoing one is free — Stanza runs here, so nothing is fetched or spent.
            if (
                existing is not None
                and existing.document_hash == segmented.document_hash
                and existing.annotator == annotator.name
                and not self._words_owed(existing, segmented, only)
            ):
                self.reused.append("difficulty")
                # Nothing moved this time, and what moved before still has to reach a
                # reader who has not opened this targum since it did.
                from .annotate import moves as moves_module

                self.moves = moves_module.carried(path.parent) or None
                return existing
        prior = self._words_kept(existing, annotator, segmented, vocalization)
        try:
            if prior:
                annotation = annotator.annotate(segmented, vocalization, prior=prior)
            else:
                annotation = annotator.annotate(segmented, vocalization)
        except TargumError as error:
            # Losing word help is worth saying out loud; it is not worth losing the
            # reader over, since the translation is the greater part of the work.
            self.notify(f"{error.message} Building without it.")
            self.gloss = False
            return None
        self._say_how_much_the_morphology_read(segmented)
        # What the words used to be called, worked out here because this is the one
        # moment both annotations exist: the reader's marks are filed by lemma, and a
        # lemma that moved takes a reader's word out of their list without saying so
        # (targum-internal#141). Read from the file that is about to be overwritten, and
        # kept beside it: a build that moves nothing still has to hand the reader what
        # earlier builds moved.
        if existing is not None and existing.document_hash == segmented.document_hash:
            from .annotate import moves as moves_module

            self.moves = moves_module.keep(path.parent, moves_module.between(existing, annotation))
        annotation.fingerprints = {
            segment.id: reading_fingerprint(segment, vocalization) for segment in segmented.segments
        }
        annotation.write(path)
        # The corpus ledger's `tokens` stage (targum-internal#162): annotation has no cache,
        # so the file is the value and this is its second copy, keyed by the text and the
        # annotator that read it. Off unless `TARGUM_LEDGER` is set; never fails a build.
        # Only a pass over the whole text: a language the model reads is annotated a
        # chapter at a time, per reader, and a partial pass under the shared key would
        # stand in for the whole one and add a copy for every chapter bought (review,
        # 2026-10-08).
        if not self._words_owed(annotation, segmented, None):
            from . import ledger as ledger_module

            ledger_module.mirror_put(
                "tokens",
                f"{annotation.document_hash}:{annotation.annotator}",
                annotation.model_dump(mode="json"),
            )
        return annotation

    def _words_kept(
        self,
        existing: Annotation | None,
        annotator: Any,
        segmented: SegmentedDocument,
        vocalization: Vocalization | None,
    ) -> dict[str, list[Token]]:
        """The words of every segment read before and unchanged since.

        A recording grows a part at a time and its document hash moves with each, so
        every new part had the whole text read again: on the box, DICTA over two hours
        of podcast for each eleven-minute part (2026-11-23). Kept only from the same
        annotator, for a segment whose text and pointing hash as they did when it was
        read. Never for scripture, whose morphology share is a fact about the whole pass.
        """
        from .annotate import biblical

        if self.force or existing is None or not existing.fingerprints:
            return {}
        if existing.annotator != getattr(annotator, "name", None):
            return {}
        if biblical.for_source(self.source) is not None:
            return {}
        kept: dict[str, list[Token]] = {}
        for segment in segmented.segments:
            tokens = existing.tokens.get(segment.id)
            if tokens and existing.fingerprints.get(segment.id) == reading_fingerprint(
                segment, vocalization
            ):
                kept[segment.id] = tokens
        return kept

    #: Under this share of a Tanakh text read from the morphology, the build says so.
    SCRIPTURE_SHARE_FLOOR = 0.5

    def _say_how_much_the_morphology_read(self, segmented: SegmentedDocument) -> None:
        """A Tanakh text the morphology mostly could not place, said by name (#507).

        Refs are checked before the build reads anything (`refs.refuse_refless`); this is
        the other way a verse misses, a different edition's numbering, which refs cannot
        fix. A chapter heading never lines up, so a share a little under one is ordinary.
        """
        share = getattr(self._reading, "scripture_share", None)
        if share is None or share >= self.SCRIPTURE_SHARE_FLOOR:
            return
        if not any(segment.kind is BlockKind.verse for segment in segmented.segments):
            return
        self.notify(
            f"Only {share:.0%} of {self.source} was read from the morphology; "
            "the rest was guessed by the model. Check its verse numbering."
        )

    def annotate_commentaries(
        self, segmented: SegmentedDocument, translations: list[Translation]
    ) -> dict[str, Annotation]:
        """The words of each commentary read in the text's own language — Rashi beside
        the Torah — so a word of it can be tapped like a word of the Hebrew
        (targum-internal#414).

        Read here, at build time, by the annotator the Hebrew has: DICTA, which runs on
        this machine and spends nothing. Not at render, the way Onkelos's words are,
        because Onkelos is read by a hand table and Rashi by a model a second a verse
        long. Kept beside the rendering (`renderings.words_path`) under the rendering's
        own text, so the portion cut carries it and a rebuild reads it again only when
        the edition changes or the annotator does.

        A commentary in another language — Rashi in English — has no words to tap here,
        any more than a translation does.
        """
        from .annotate import lemma
        from .renderings import (
            as_segmented,
            is_commentary,
            rendering_hash,
            words_key,
            words_path,
        )

        found: dict[str, Annotation] = {}
        if not self.difficulty:
            return found
        own = segmented.language.split("-")[0]
        for translation in translations:
            if not is_commentary(translation.name):
                continue
            # In the text's own language, or Hebrew beside the Gemara's Aramaic: Rashi and
            # Tosafot on the daf are Hebrew, read by the Hebrew annotator, and their words
            # go to the Hebrew list (targum-internal#775).
            said_in = translation.target_language.split("-")[0]
            if said_in != own and not (own == "arc" and said_in == "he"):
                continue
            text = as_segmented(translation, segmented)
            if not text.segments:
                continue
            annotator = annotate_module.Annotator(
                # Not the Torah's chain: scripture is looked up in the Open Scriptures
                # tagging by verse, and a verse of Rashi is not that verse. Its source is
                # the commentary's, which `is_biblical` reads as rabbinic.
                lemmatizer=lemma.for_text(f"sefaria:{translation.name}", said_in),
                bands=None,
            )
            path = words_path(self.resolved_out, translation)
            existing = read_artifact(Annotation, path)
            if (
                not self.force
                and existing is not None
                and existing.document_hash == rendering_hash(translation)
                and existing.annotator == annotator.name
            ):
                self.reused.append(f"words ({translation.name})")
                found[words_key(translation)] = existing
                continue
            self.notify(f"Finding the words of {translation.name}…")
            try:
                words = annotator.annotate(text)
            except TargumError as error:
                self.notify(f"{error.message} {translation.name} is drawn without its words.")
                continue
            words.document_hash = rendering_hash(translation)
            words.write(path)
            found[words_key(translation)] = words
        return found

    def vocalize(
        self, segmented: SegmentedDocument, *, read_from_pictures: bool = False
    ) -> Vocalization | None:
        """The pointed form of each segment, for the reader's vowel toggle.

        Not asked for and not switched off: a Hebrew text gets the toggle, and one in any
        other language has nothing to toggle. The source's own pointing is used wherever
        it exists, so a Tanakh or a pointed poem needs no diacritizer at all.
        """
        # The daf's Gemara is the William Davidson Edition's own pointing: the vowels
        # switch shows it and hides it, and nothing guesses a mark it lacks (David,
        # 2026-12-01, targum-internal#775: "pointed by default, with an unpointed switch").
        talmud = talmud_ref(str(self.source)) is not None
        if not vocalize_module.supports(segmented.language) and not talmud:
            return None
        self.notify("Adding vowel points…")
        path = self.resolved_out / "vocalization.json"
        if str(self.source).startswith("dialogue:") and segmented.language.startswith("he"):
            # A scene carries its own pointed lines, in standard ktiv menukad beside the
            # full spelling of its text (targum-internal#568). Read from the scene every
            # build, uncached: it is a file read and a normaliser pass, and a corrected
            # pointing with the text unchanged must still reach the page.
            from .dialogue import index as dialogue_index
            from .dialogue import spelling

            try:
                scene = dialogue_index.load(str(self.source).removeprefix("dialogue:"))
                vocalization = spelling.vocalization(scene, segmented)
            except TargumError as error:
                self.notify(f"{error.message} {error.hint} Building without vowel points.")
                return None
            vocalization.write(path)
            return vocalization

        engine = self._vocalizer
        only_bare = False
        if keeps_its_own_pointing(self.source) or talmud:
            # Not merely unused: never loaded. A diacritizer has nothing to offer a text
            # it must not touch, and the ONNX model costs a second and a few hundred
            # megabytes to open for the privilege of being ignored.
            engine = None
        elif engine is None and vocalize_module.wants_pointing(segmented.segments):
            # By register, and by what this machine has: the menaked for modern Hebrew
            # where its weights are on disk, Nakdimon otherwise. Chosen but not loaded —
            # loading is the engine's own business and happens only if it runs.
            engine = vocalize_module.for_source(self.source, notify=self.notify)
        elif (
            engine is None
            and read_from_pictures
            and any(vocalize_module.wholly_bare(segment) for segment in segmented.segments)
        ):
            # Mostly pointed, and still with whole sentences bare, in a text a model read
            # off photographs: a reading that lost its marks, not a page printed without
            # them. A photographed children's book came back with one page's five
            # paragraphs bare, and they stayed bare, because a text this pointed was
            # taken to have been published so (2026-11-23). Those sentences, and only
            # those, are pointed; the page's own marks are never touched. A text read
            # from its own file keeps a bare line as the file has it: there, as in an
            # edition, it is somebody's choice.
            engine = vocalize_module.for_source(self.source, notify=self.notify)
            only_bare = True
        if not self.force:
            # Same text, and pointed by the same vocalizer that would run now. The name
            # is what lets a better diacritizer reach a text already built: a file that
            # names another is redone, which costs no money since the model runs here.
            # A rename is a scheduled operation, not a side effect of a deploy — see
            # CLAUDE.md — because "redone" is every modern Hebrew text on the box.
            existing = read_artifact(Vocalization, path)
            if (
                existing is not None
                and existing.document_hash == segmented.document_hash
                and existing.vocalizer == (engine.name if engine else vocalize_module.SOURCE_ONLY)
            ):
                self.reused.append("nikkud")
                return existing
        key = self.cache.key(
            "vocalize",
            document=segmented.document_hash,
            vocalizer=engine.name if engine else vocalize_module.SOURCE_ONLY,
            model=engine.model if engine else None,
        )
        stored = self.cache.get("vocalize", key)
        if isinstance(stored, dict) and not self.force:
            vocalization = Vocalization.model_validate(stored)
            self.reused.append("nikkud (cache)")
        else:
            known, known_machine = self._pointing_kept(path, segmented, engine)
            try:
                vocalization = vocalize_module.vocalize_document(
                    segmented,
                    engine,
                    source=str(self.source),
                    known=known,
                    known_machine=known_machine,
                    only_bare=only_bare,
                )
            except TargumError as error:
                # Vowels are a reading aid on top of a translation someone has already
                # paid for. Losing them is worth saying; it is not worth losing the build.
                self.notify(f"{error.message} Building without vowel points.")
                return None
            self.cache.put("vocalize", key, vocalization.model_dump(mode="json"))
        if vocalization.rejected:
            self.notify(
                f"Kept the source text for {len(vocalization.rejected)} sentence(s): "
                "the diacritizer changed letters, not just marks."
            )
        # A pointed edition arriving unpointed means the edition changed, and on this
        # shelf nothing fills the gap. Said out loud so a degraded upstream is caught in
        # a build log rather than by a reader. The threshold is `wants_pointing`'s own,
        # so a ketiv or two — bare on purpose — never triggers it.
        if is_biblical(self.source) and vocalize_module.wants_pointing(segmented.segments):
            self.notify(
                "Most of this text arrived without vowel points. Nothing was guessed; "
                "check the edition."
            )
        vocalization.write(path)
        return vocalization

    def _pointing_kept(
        self, path: Path, segmented: SegmentedDocument, engine: Any
    ) -> tuple[dict[str, str], set[str]]:
        """What the last build's diacritizer said about sentences that have not changed.

        A recording grows a part at a time, and its document hash moves with every part,
        so the whole text missed the cache and was pointed again: part 8 of a two-hour
        podcast spent nineteen minutes on the box redoing parts 1 to 7 (2026-11-23).

        Kept only from the same engine and model, and only for a sentence that came bare
        and whose pointed form, marks taken off, is that sentence letter for letter.
        Nikkud only adds marks, so that is the whole of what the engine was asked. A
        sentence with marks of its own is asked again: its marks may have moved.
        """
        if engine is None or self.force:
            return {}, set()
        existing = read_artifact(Vocalization, path)
        if existing is None or existing.vocalizer != engine.name:
            return {}, set()
        if existing.model != getattr(engine, "model", None):
            return {}, set()
        from .vocalize.base import has_nikkud, strip_nikkud

        kept: dict[str, str] = {}
        for segment in segmented.segments:
            pointed = existing.segments.get(segment.id)
            if pointed is None or has_nikkud(segment.text):
                continue
            if strip_nikkud(pointed)[0] == segment.text:
                kept[segment.id] = pointed
        return kept, set(existing.machine) & set(kept)

    def stress(
        self, segmented: SegmentedDocument, annotation: Annotation | None
    ) -> Vocalization | None:
        """Russian stress marks, for the reader's toggle (targum-internal#260).

        After the words rather than before, the way round from Hebrew's vowels: a
        homograph's stress is settled by the case and number the tagger gave it. Nothing
        is spent — silero runs here and OpenRussian is a table — and a machine without
        either builds the reader it always did, and says so.
        """
        from .vocalize import russian

        if not russian.supports(segmented.language):
            return None
        engine = self._vocalizer if isinstance(self._vocalizer, russian.StressVocalizer) else None
        engine = engine or russian.StressVocalizer()
        usable, why = engine.available()
        if not usable:
            self.notify(f"{why} Building without stress marks.")
            return None
        self.notify("Adding stress marks…")
        path = self.resolved_out / "vocalization.json"
        if not self.force and russian.current(
            read_artifact(Vocalization, path), segmented.document_hash, engine, annotation
        ):
            self.reused.append("stress")
            return read_artifact(Vocalization, path)
        key = self.cache.key(
            "vocalize",
            document=segmented.document_hash,
            vocalizer=engine.name,
            model=russian.settled_by(engine, annotation),
        )
        stored = self.cache.get("vocalize", key)
        if isinstance(stored, dict) and not self.force:
            vocalization = Vocalization.model_validate(stored)
            self.reused.append("stress (cache)")
        else:
            try:
                vocalization = russian.mark_document(
                    segmented, engine, annotation, str(self.source)
                )
            except TargumError as error:
                self.notify(f"{error.message} Building without stress marks.")
                return None
            self.cache.put("vocalize", key, vocalization.model_dump(mode="json"))
        vocalization.write(path)
        return vocalization

    def glossary(
        self, annotation: Annotation | None, only: list[Segment] | None = None
    ) -> Glossary | None:
        """What the words mean, for the part of the text that was bought.

        `only` is the same run the translation was bought for. Meanings are the expensive
        half of a build and were looked up for the whole document however little of it
        had been paid for, so a novel bought a chapter at a time was glossed twenty times
        over in advance — Altneuland priced its first chapter at $0.21 and its meanings at
        $4.23, and the cap then refused the pair and the book could not be opened at all.
        The rest arrives as the rest is bought, and a lemma already looked up is free.
        """
        if annotation is None:
            return None
        from .annotate.gloss import AnthropicGlosses, build_glossary, unique_lemmas

        wanted = {segment.id for segment in only} if only is not None else None

        # The Gemara's meanings are Steinsaltz's own bold spans and targum's hand tables,
        # and nothing is bought or taken from the cache for it (David, 2026-12-01,
        # targum-internal#775: "No model writes meanings").
        talmud = talmud_ref(str(self.source))
        if talmud is not None:
            return self._edition_glossary(annotation, talmud)

        provider = AnthropicGlosses(self.gloss_model or self.model)
        if not self.gloss:
            # Nothing is bought, but what is already held is still handed over: a
            # meaning looked up in another text, or bought for this one by somebody
            # else, costs nothing to show, and a card should open with it rather than
            # with a button.
            held, _ = build_glossary(
                annotation, self.target_language, provider, cache=self.cache, buy=False
            )
            if not held.entries:
                return None
            held.write(glossary_path(self.resolved_out, self.target_language))
            self.reused.append("glossary (cache)")
            return held
        # Kept so what the meanings cost is counted with the rest. Glossing runs on its
        # own provider instance, so without this its spend is simply invisible.
        self._glosser = provider
        # By far the longest stage on a real article: one lookup per distinct dictionary
        # form, six hundred of them on a news piece. Said out loud and counted as it
        # goes, because a progress bar that stopped moving several minutes ago is
        # indistinguishable from a hang.
        total = len(unique_lemmas(annotation, only=wanted))
        done = 0
        self.notify(f"Looking up {total} word meanings…")

        def progress(step: int) -> None:
            nonlocal done
            done += step
            self.notify(f"Looking up word meanings… {min(done, total)} of {total}")

        # Published as it goes. The reader is already open and asking for this file
        # every few seconds, so holding it back until the last lemma meant every word
        # someone tapped showed a blank card for the length of the whole run.
        destination = glossary_path(self.resolved_out, self.target_language)

        def publish(partial: Glossary) -> None:
            partial.write(destination)

        glossary, paid = build_glossary(
            annotation,
            self.target_language,
            provider,
            only=wanted,
            cache=self.cache,
            on_progress=progress,
            on_batch=publish,
        )
        if paid:
            self.notify(f"{paid} word meanings looked up")
        else:
            self.reused.append("glossary")
        glossary.write(destination)
        return glossary

    def _edition_glossary(self, annotation: Annotation, ref: str) -> Glossary | None:
        from .annotate import talmud_meanings
        from .annotate.gloss import edition_glossary

        try:
            by_form = talmud_meanings.for_ref(ref)
        except TargumError as error:
            # Without the edition's meanings the hand tables still answer: a card with
            # fewer meanings, never a bought one.
            self.notify(f"Steinsaltz's meanings could not be read: {error}")
            by_form = {}
        tokens = [token for items in annotation.tokens.values() for token in items]
        glossary = edition_glossary(
            annotation, self.target_language, talmud_meanings.glossed(tokens, by_form)
        )
        if not glossary.entries:
            return None
        glossary.write(glossary_path(self.resolved_out, self.target_language))
        self.reused.append("glossary (the edition's)")
        return glossary

    def _translation_name(self) -> str:
        from .translate.prompts import language_name

        # The whole label is built here, so the reader template just prints it.
        return f"{language_name(self.target_language)} (machine, {self.style.value})"

    # -- audio -------------------------------------------------------------

    @property
    def is_audio_source(self) -> bool:
        from urllib.parse import urlparse

        from .audio import is_audio

        source = str(self.source)
        if urlparse(source).scheme in ("http", "https"):
            from .audio.episode import sounds_like_audio

            return sounds_like_audio(source)
        return is_audio(source)

    @property
    def is_video_source(self) -> bool:
        from urllib.parse import urlparse

        from .video import is_video
        from .video.facebook import is_facebook
        from .video.instagram import is_reel
        from .video.tiktok import is_tiktok
        from .video.youtube import is_youtube

        source = str(self.source)
        parsed = urlparse(source)
        if parsed.scheme in ("http", "https"):
            # A direct link to a video file is a video, the same way a direct link
            # to an mp3 sounds like audio — left out, it fell through to the article
            # path and read raw mp4 bytes as a page.
            return (
                is_youtube(source)
                or is_reel(source)
                or is_tiktok(source)
                or is_facebook(source)
                or is_video(parsed.path)
            )
        return is_video(source)

    @property
    def is_recording_source(self) -> bool:
        """Audio or video: everything the recording pipeline runs on. Video *is* the
        audio import with pictures kept — one flag decides the routing, the other only
        what the probe may accept."""
        return self.is_audio_source or self.is_video_source

    @property
    def transcriber(self) -> Any:
        if self._transcriber is None:
            from .transcribe import build as build_transcriber
            from .transcribe import default_name

            self._transcriber = build_transcriber(self.transcriber_name or default_name())
        return self._transcriber

    def _adopt_post(self) -> None:
        """An Instagram `/p/` post of pictures, as the text the hosted door writes
        (`Library._prepare_post`, targum-internal#330).

        `is_reel` is true of every `/p/` address, and only the post can say which it is.
        A film, or a page that would not say, keeps the reel's door and its own refusal.
        Pictures become the caption, bylined with the account, and the words in the
        pictures follow it only where `pictures` asked for them: that reading is the one
        part of this that spends.
        """
        from .video import instagram as instagram_module

        address = str(self.source)
        if not instagram_module.is_post(address):
            return
        post = instagram_module.backup(address)
        if post is None or post.video:
            return
        wanted = self.pictures and bool(post.pictures)
        if not post.caption.strip() and not wanted:
            raise TargumError(
                "That post's words are all in its pictures.",
                "Pass --pictures to read them." if post.pictures else None,
            )
        root = self._out_root or (Path.cwd() / "targum-out")
        folder = (self._out.parent if self._out else root) / "posts" / post.code
        text = instagram_module.caption_text(post)
        if wanted:
            from . import vision
            from .usage import Usage

            self.notify("Reading the pictures…")
            paths = instagram_module.pictures_into(post, folder / "pictures")
            reads = vision.read_pages(paths, usage=Usage())
            text = "\n\n".join([text.rstrip(), *(read.text for read in reads)]) + "\n"
        target = folder / f"{post.code}.txt"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        self.home = address
        self.source = str(target)

    def _audio_workspace(self) -> Path:
        return self.resolved_out / "audio"

    def _audio_file(self, workspace: Path) -> Path | None:
        return next(iter(sorted(workspace.glob("source.*"))), None)

    def _adopt_audio(self) -> None:
        """The recording, inside its own folder, with its probe and part plan beside it.

        Runs before ingest, because the ingester reads what this writes. Adoption
        resolves the folder from the file's name and the declared language — the
        document does not exist yet, and the folder is where everything else lands.
        """
        from urllib.parse import unquote, urlparse

        from .audio import DEFAULT_LANGUAGE, ffmpeg_available
        from .audio import parts as parts_module
        from .audio import probe as probe_module
        from .video.facebook import is_facebook
        from .video.instagram import is_reel
        from .video.tiktok import is_tiktok
        from .video.youtube import is_youtube

        if not self.source_language:
            self.source_language = self._named_language() or None
            # A recording with no transcript is heard before a part is bought, and the
            # hearing names the language. One with a transcript is never heard at all.
            self.language_assumed = self.source_language is None and self.transcript is not None

        address = ""
        watching = False
        reel = False
        if urlparse(str(self.source)).scheme in ("http", "https"):
            address = str(self.source)
            watching = is_youtube(address)
            reel = not watching and is_reel(address)
            tok = not watching and not reel and is_tiktok(address)
            book = not watching and not reel and not tok and is_facebook(address)
            if book:
                from .video.hosts import video_id as book_id

                self.home = address
                stem = book_id(address) or "facebook"
                suffix = ".mp4"
            elif tok:
                from .video.hosts import video_id as tok_id

                self.home = address
                stem = tok_id(address) or "tiktok"
                suffix = ".mp4"
            elif reel:
                # The reel's own id for the folder, and the address as its home — the
                # page reduces it to the one shape its allowlist pins.
                from .video.hosts import video_id

                self.home = address
                stem = video_id(address) or "reel"
                suffix = ".mp4"
            elif watching:
                self.home = address
                # The video id, not the path's stem — every watch page's stem is "watch".
                from urllib.parse import parse_qs

                asked = parse_qs(urlparse(address).query).get("v") or [""]
                stem = asked[0] or Path(urlparse(address).path).stem or "video"
                suffix = ".mp4"
            else:
                stem = Path(unquote(urlparse(address).path)).stem or "episode"
                suffix = Path(urlparse(address).path).suffix.lower() or ".mp3"
            name = slug(str(self.title) or stem)
        else:
            name = slug(Path(self.source).stem)
            suffix = ""
        if self._resolved_out is None:
            language = self.source_language or DEFAULT_LANGUAGE
            root = self._out_root or (Path.cwd() / "targum-out")
            self._resolved_out = self._out or (root / f"{name}-{language}")
        workspace = self._audio_workspace()
        if self.caption:
            from .ingest.audio import write_caption

            write_caption(workspace, self.caption)
        if address:
            from .ingest.url import download

            target = workspace / f"source{suffix}"
            if not target.is_file() or probe_module.load(workspace) is None:
                usable, hint = ffmpeg_available()
                if not usable:
                    raise OffHere("ffmpeg is not installed.", hint)
                if watching:
                    # Through the YouTube door, not `download()` — see video/youtube.
                    # The door names the file; taking its answer keeps that knowledge
                    # in one module.
                    from .video import youtube as youtube_module

                    self.notify("Fetching the video…")
                    target = youtube_module.fetch(address, workspace)
                elif reel:
                    from .video import instagram as instagram_module

                    self.notify("Fetching the video…")
                    target = instagram_module.fetch(address, workspace)
                elif tok:
                    from .video import tiktok as tiktok_module

                    self.notify("Fetching the video…")
                    target = tiktok_module.fetch(address, workspace)
                elif book:
                    from .video import facebook as facebook_module

                    self.notify("Fetching the video…")
                    target = facebook_module.fetch(address, workspace)
                else:
                    self.notify("Fetching the recording…")
                    download(address, target)
                probe_module.adopt(target, workspace, allow_video=self.is_video_source)
            self.source = str(target)
            # The episode's own name, written down where the ingester reads names —
            # over the file's tag, not only into its absence: a podcast export's tag
            # is an internal name ("Osim Historia_Altalena - V3"), and the page the
            # reader pasted names the episode the way its own feed does.
            if self.title:
                found_probe = probe_module.load(workspace)
                if found_probe is not None and found_probe.title != str(self.title):
                    found_probe.title = str(self.title)
                    from .paths import write_atomic

                    write_atomic(
                        workspace / probe_module.PROBE,
                        found_probe.model_dump_json(indent=2) + "\n",
                    )
            self._fetch_episode_transcript(workspace)
            if watching:
                self._fetch_youtube_transcript(workspace, address)
        source = Path(self.source)

        target = workspace / f"source{source.suffix.lower()}"
        if source.resolve() != target.resolve() or probe_module.load(workspace) is None:
            usable, hint = ffmpeg_available()
            if not usable:
                raise OffHere("ffmpeg is not installed.", hint)
            adopted = probe_module.adopt(source, workspace, allow_video=self.is_video_source)
            self.source = str(adopted)
        else:
            self.source = str(target)

        found = probe_module.load(workspace)
        assert found is not None
        drafted = parts_module.load(workspace)
        if drafted is None:
            drafted = parts_module.plan(found, language=self.source_language or "")
            parts_module.write(workspace, drafted)

        if self.transcript is not None:
            self._write_subtitle_refinements(workspace, drafted)

    def _named_language(self) -> str:
        """The language a recording's own files state, where `--from` did not.

        The transcript's name first — `talk.it.vtt` — then yt-dlp's sidecar beside a
        local video. Both are the files saying what they are, which is not a guess;
        where neither says, this answers "" and the build keeps `DEFAULT_LANGUAGE`.
        """
        from urllib.parse import urlparse

        from .ingest.base import named_language
        from .video.youtube import info_language

        if self.transcript is not None and (named := named_language(self.transcript)):
            return named
        if urlparse(str(self.source)).scheme in ("http", "https"):
            return ""
        return info_language(Path(self.source))

    def _fetch_youtube_transcript(self, workspace: Path, address: str) -> None:
        """The subtitle track somebody wrote for this video, if there is one.

        Free, and it is the difference between twenty cents and two dollars on a
        ten-minute lesson: with a written track nothing is transcribed at all, and the
        import costs only its English. The twenty curated videos were all built this way
        from the command line, where the operator passed `--transcript` by hand; a reader
        pasting an address cannot, so the door looks for it on their behalf.

        Manual only. `fetch_subtitles` does not pass `--write-auto-subs`, because a track
        YouTube guessed is not a transcript anybody checked — and one that is wrong in
        the way a guess is wrong would be paired to the Hebrew line by line, which is
        worse than paying to hear it properly.

        Quiet on failure. A video with no written track is the ordinary case, not an
        error, and the build carries on to transcribe it.
        """
        if self.transcript is not None:
            return
        from .video import youtube as youtube_module

        # Hebrew in both spellings YouTube files it under, and the language the reader
        # named if they named a different one — this reader is a Hebrew one, but nothing
        # here needs to assume it.
        wanted: tuple[str, ...] = ("he", "iw")
        asked = (self.source_language or "").split("-")[0].lower()
        if asked and asked not in wanted:
            wanted = (asked, *wanted)
        try:
            self.transcript = youtube_module.fetch_subtitles(address, workspace, wanted)
        except Exception:  # noqa: BLE001 - no track is the ordinary case
            self.transcript = None

    def _fetch_episode_transcript(self, workspace: Path) -> None:
        """The transcript the feed pointed at, saved beside the recording.

        Only SRT and VTT: they carry timings, which is what makes them worth a fetch.
        A JSON or HTML transcript is a different project and is left where it is.
        """
        if self.transcript is not None or self._episode is None:
            return
        url = getattr(self._episode, "transcript_url", "")
        kind = getattr(self._episode, "transcript_type", "").lower()
        if not url:
            return
        from urllib.parse import urlparse

        suffix = Path(urlparse(url).path).suffix.lower()
        if suffix not in (".srt", ".vtt"):
            suffix = {"application/x-subrip": ".srt", "text/vtt": ".vtt"}.get(kind, "")
        if not suffix:
            return
        from .ingest.url import fetch

        try:
            got = fetch(url)
        except TargumError:
            return
        kept = workspace / f"transcript{suffix}"
        kept.write_text(got.text, encoding="utf-8")
        self.transcript = kept

    def _write_subtitle_refinements(self, workspace: Path, drafted: Any) -> None:
        """A supplied SRT or VTT, written down as every part's refinement.

        The timings are the file's own, so nothing is transcribed and nothing is paid.
        Boundaries that still wanted a pause settle on the largest gap between cues —
        the transcript already says where the voice stopped, so no audio is scanned.
        """
        from .audio import PAD
        from .audio import parts as parts_module
        from .ingest.audio import refined_path
        from .ingest.subtitles import load_cues, refined_from
        from .transcribe.models import write as write_model

        assert self.transcript is not None
        if self.transcript.suffix.lower() not in {".srt", ".vtt"}:
            return self._write_aligned_refinements(workspace, drafted)
        cues = load_cues(self.transcript)

        if not drafted.settled:
            for index, span in enumerate(drafted.parts):
                if not span.snap_start:
                    continue
                before = drafted.parts[index - 1]
                low = max(before.start, span.start - parts_module.WINDOW_S)
                high = min(span.end, span.start + parts_module.WINDOW_S)
                gaps = [
                    (a.end, b.start)
                    for a, b in zip(cues, cues[1:], strict=False)
                    if low <= a.end and b.start <= high and b.start > a.end
                ]
                if gaps:
                    a, b = max(gaps, key=lambda pair: pair[1] - pair[0])
                    seam = round((a + b) / 2, 3)
                    before.end = seam
                    span.start = seam
                span.snap_start = False
            drafted.settled = True
            parts_module.write(workspace, drafted)

        for span in drafted.parts:
            path = refined_path(workspace, span.number)
            if path.exists():
                continue
            mine = [cue for cue in cues if span.start <= cue.start < span.end]
            offset = max(0.0, span.start - PAD)
            write_model(path, refined_from(mine, language=drafted.language, offset=offset))

    def _write_aligned_refinements(self, workspace: Path, drafted: Any) -> None:
        """A text transcript, timed against the recording by the forced aligner.

        Free and local, cached by the audio and the text, and cut per part with a
        cursor so a mismatched opening does not derail a chapter. Words the aligner
        scored below the floor are trimmed at the edges; a part whose mean score sits
        below the match floor keeps no spans, and the build says so once.
        """
        from .audio import PAD
        from .audio import parts as parts_module
        from .audio import probe as probe_module
        from .audio.align import MATCH_FLOOR, CtcAligner, match_score
        from .ingest.audio import refined_path
        from .transcribe.models import Refined, RefinedParagraph, Word
        from .transcribe.models import write as write_model

        assert self.transcript is not None
        found = probe_module.load(workspace)
        recording = self._audio_file(workspace)
        if found is None or recording is None:
            return
        if all(refined_path(workspace, span.number).exists() for span in drafted.parts):
            return

        # In the recording's language where one is known: the script alone reads every
        # Latin alphabet as English, and the aligner's model is chosen by this.
        written = ingest.load(str(self.transcript), language=self.source_language)
        # The model is the language's, so the language is known before the aligner is.
        aligner = CtcAligner(written.language or drafted.language)
        usable, hint = aligner.available()
        if not usable:
            self.notify(f"{hint}. The recording plays without following along.")
            return
        flowing = [block for block in written.blocks if block.kind not in (BlockKind.byline,)]
        words = [piece for block in flowing for piece in block.text.split()]
        if not drafted.settled:
            drafted = parts_module.settle(recording, drafted, self.notify)
            parts_module.write(workspace, drafted)

        key = self.cache.key(
            "speech-align",
            audio=found.sha256,
            text=written.content_hash,
            aligner=aligner.name,
            parts=[[round(p.start, 3), round(p.end, 3)] for p in drafted.parts],
        )
        stored = self.cache.get("speech-align", key)
        if isinstance(stored, list):
            timed = [(float(a), float(b), float(c)) for a, b, c in stored]
        else:
            self.notify("Lining the text up with the recording…")
            timed = aligner.align(recording, words, written.language or drafted.language)
            self.cache.put("speech-align", key, [list(row) for row in timed])
        if len(timed) != len(words):
            self.notify(
                "The text and the recording do not match closely. The recording "
                "plays without following along."
            )
            return

        # Walk the text and the clock together: each part takes the words whose start
        # falls inside it, kept as the blocks they came from.
        for span in drafted.parts:
            path = refined_path(workspace, span.number)
            if path.exists():
                continue
            offset = max(0.0, span.start - PAD)
            paragraphs: list[RefinedParagraph] = []
            at = 0
            heard: list[str] = []
            scores: list[float] = []
            for block in flowing:
                mine = block.text.split()
                rows = timed[at : at + len(mine)]
                at += len(mine)
                inside = [
                    Word(
                        text=piece,
                        start=round(max(0.0, start - offset), 3),
                        end=round(max(0.0, end - offset), 3),
                        confidence=score,
                    )
                    for piece, (start, end, score) in zip(mine, rows, strict=True)
                    if span.start <= start < span.end
                ]
                if not inside:
                    continue
                heard.extend(word.text for word in inside)
                scores.extend(word.confidence for word in inside)
                paragraphs.append(
                    RefinedParagraph(
                        text=" ".join(word.text for word in inside),
                        speaker=block.speaker or "",
                        words=inside,
                    )
                )
            matched = match_score(heard, scores, written.language or drafted.language)
            if matched is not None and matched < MATCH_FLOOR:
                self.notify(
                    "The text and the recording do not match closely. The recording "
                    "plays without following along."
                )
                return
            write_model(
                path,
                Refined(
                    refiner=aligner.name,
                    provider="aligned",
                    language=written.language or drafted.language,
                    paragraphs=paragraphs,
                ),
            )
            if written.language and drafted.language != written.language:
                drafted.language = written.language
                parts_module.write(workspace, drafted)

    def _needs_hearing(self, workspace: Path, number: int) -> bool:
        """Whether this part still owes work: never heard, or refined by a stage that
        has since been replaced. The transcript underneath is cached, so a better
        refiner redoes its half for the price of its own tokens and nothing else."""
        from .ingest.audio import refined_path
        from .transcribe.models import Refined, load

        kept = load(Refined, refined_path(workspace, number))
        if kept is None:
            return True
        if kept.provider == "subtitles":
            # A written track is the source, not a refinement of a hearing. What it may
            # still owe is its full stops, and those are asked by `_owes_marks`.
            return False
        if kept.provider == "aligned":
            # A supplied text is the source; there is nothing better to redo it with.
            return False
        refiner = self._refiner()
        if kept.refiner == refiner.name:
            return False
        # A refiner may say which of its forerunners stand without redoing: the rules
        # that cut long paragraphs did not re-cut, and re-buy, every hearing made before
        # them (2026-09-14), and the rules that punctuate redo only what has none.
        keeps = getattr(refiner, "keeps", None)
        return not (callable(keeps) and keeps(kept))

    def _owes_marks(self, workspace: Path, number: int) -> bool:
        """Whether this build buys the full stops a written track part came without
        (targum-internal#727): only where it may buy punctuation at all (`_refiner`),
        only for a part written fresh and never sent before (`owes_punctuation`), and —
        `_parts_owed` sees to it — only for a part inside what this run was priced for."""
        from .ingest.audio import refined_path
        from .ingest.subtitles import owes_punctuation
        from .transcribe.models import Refined, load

        kept = load(Refined, refined_path(workspace, number))
        if kept is None or kept.provider != "subtitles" or not owes_punctuation(kept):
            return False
        return getattr(self._refiner(), "punctuator", None) is not None

    def _refiner(self) -> Any:
        """The refiner for this build's hearings. Punctuation is bought only for a hearing
        that was bought: the free test transcriber has none worth marking, and a suite
        that happens to run with a key exported must not reach for the model."""
        from .transcribe.refine import build as build_refiner

        try:
            paid = bool(self.transcriber.price_per_minute())
        except TargumError:
            paid = False
        return build_refiner(punctuate=paid)

    def _parts_owed(self, chapters: int | None, also: Sequence[int] = ()) -> list[int]:
        """Which parts this run buys: the first `chapters` still unheard, plus `also`.

        None means all of them, which is what the command line asks and what a short
        recording — one part — needs.
        """
        from .audio import parts as parts_module

        workspace = self._audio_workspace()
        drafted = parts_module.load(workspace)
        if drafted is None:
            return []
        waiting = {
            span.number for span in drafted.parts if self._needs_hearing(workspace, span.number)
        }
        every = [span.number for span in drafted.parts]
        # A written track's marks are bought only for the parts this run was priced for:
        # the parts pressed, or on a first build its first `chapters`. A part built
        # before is never re-marked by a press for another one — its sentences would
        # change and its English be bought again, on a claim that priced neither.
        priced = self._priced_parts(every, chapters, also)
        marks = {n for n in priced if self._owes_marks(workspace, n)}
        if chapters is None:
            return sorted(waiting | marks)
        # The first `chapters` parts of the recording — not the first still waiting,
        # or asking for part nine would quietly buy part two as well.
        first = every[:chapters]
        return sorted(
            {*(n for n in first if n in waiting), *(n for n in also if n in waiting), *marks}
        )

    @staticmethod
    def _priced_parts(every: list[int], chapters: int | None, also: Sequence[int]) -> list[int]:
        """The parts a run was priced for: those pressed, or on a first build its first
        `chapters` (all of them from the command line)."""
        return list(also) if also else every if chapters is None else every[:chapters]

    def _settle_unmarked(self, chapters: int | None, also: Sequence[int]) -> None:
        """A bare track part built by a run that could not buy marks (no key, or the free
        transcriber) is translated as it stands, so it is written down as settled: a
        later run must not re-mark it and re-buy its English on a quote for something
        else. The words and paragraphs are untouched, so no segment moves."""
        from .audio import parts as parts_module
        from .ingest.audio import refined_path
        from .ingest.subtitles import UNMARKED, owes_punctuation
        from .transcribe.models import Refined, load
        from .transcribe.models import write as write_model

        workspace = self._audio_workspace()
        drafted = parts_module.load(workspace)
        if drafted is None or getattr(self._refiner(), "punctuator", None) is not None:
            return
        every = [span.number for span in drafted.parts]
        for number in self._priced_parts(every, chapters, also):
            path = refined_path(workspace, number)
            kept = load(Refined, path)
            if kept is not None and kept.provider == "subtitles" and owes_punctuation(kept):
                write_model(path, kept.model_copy(update={"refiner": f"{kept.refiner}+{UNMARKED}"}))

    def transcribe_parts(self, wanted: Sequence[int]) -> bool:
        """Hear the named parts, and write down what was said. True if anything new was.

        Cached by the audio's own hash and the part's exact span, so a part is never
        paid for twice — not across rebuilds, not across a worker dying mid-book.
        """
        from .audio import PAD, tools
        from .audio import parts as parts_module
        from .audio import probe as probe_module
        from .ingest.audio import refined_path, transcript_path
        from .transcribe.models import Refined, Transcript
        from .transcribe.models import load as load_model
        from .transcribe.models import write as write_model

        if not wanted:
            return False
        workspace = self._audio_workspace()
        found = probe_module.load(workspace)
        drafted = parts_module.load(workspace)
        recording = self._audio_file(workspace)
        if found is None or drafted is None or recording is None:
            return False
        owed = [
            n for n in wanted if self._needs_hearing(workspace, n) or self._owes_marks(workspace, n)
        ]
        if not owed:
            return False

        if not drafted.settled:
            drafted = parts_module.settle(recording, drafted, self.notify)
            parts_module.write(workspace, drafted)

        nothing_heard_yet = not any(
            refined_path(workspace, span.number).exists() for span in drafted.parts
        )
        if nothing_heard_yet and not self.source_language and self.transcriber.price_per_minute():
            drafted = self._probe_language(recording, found, drafted, workspace)

        refiner = self._refiner()
        self._refiner_used = refiner
        by_number = {span.number: span for span in drafted.parts}
        heard = False
        said_nothing: list[int] = []
        for number in owed:
            span = by_number.get(number)
            if span is None:
                continue
            written = load_model(Refined, refined_path(workspace, number))
            if written is not None and written.provider == "subtitles":
                # Owed only its full stops: the words are the track's, never heard.
                write_model(refined_path(workspace, number), self._marked(written, refiner))
                heard = True
                continue
            self.notify(f"Transcribing part {number} of {len(drafted.parts)}…")
            piece = workspace / "parts" / f"part-{number:03d}.mp3"
            start = max(0.0, span.start - PAD)
            end = min(drafted.duration, span.end + PAD)
            if not piece.exists():
                tools.cut(recording, piece, start, end)
            key = self.cache.key(
                "transcribe",
                audio=found.sha256,
                span=[round(start, 3), round(end, 3)],
                provider=self.transcriber.name,
                model=self.transcriber.model,
                language=drafted.language,
            )
            stored = self.cache.get("transcribe", key)
            # A part refined before is being refined again, not heard again: the hearing
            # beside it is the one it was refined from, whichever transcriber this box
            # names today — a changed default must not re-buy a part to punctuate it.
            beside = (
                load_model(Transcript, transcript_path(workspace, number))
                if refined_path(workspace, number).exists()
                else None
            )
            if beside is not None and beside.words:
                transcript = beside
                self.reused.append(f"transcript (part {number})")
            elif isinstance(stored, dict):
                transcript = Transcript.model_validate(stored)
                self.reused.append(f"transcript (part {number})")
            else:
                transcript = self.transcriber.transcribe(
                    piece, drafted.language, hint=self.title or found.title
                )
                self.cache.put("transcribe", key, transcript.model_dump(mode="json"))
            write_model(transcript_path(workspace, number), transcript)
            refined = self._refined(transcript, refiner)
            write_model(refined_path(workspace, number), refined)
            if not refined.paragraphs:
                said_nothing.append(number)
            heard = True

        if said_nothing and len(said_nothing) == len(
            [n for n in by_number if refined_path(workspace, n).exists()]
        ):
            # Every part heard so far came back empty. Music, or silence — either way
            # an honest sentence beats a reader with nothing on its pages.
            minutes = max(1, round(sum(by_number[n].end - by_number[n].start for n in owed) / 60))
            raise TargumError(
                f"We didn't hear anyone speak in the first {minutes} minutes.",
                "Check that it's the recording you meant.",
                key="recording.no-speech",
                minutes=minutes,
            )
        return heard

    def _probe_language(self, recording: Path, found: Any, drafted: Any, workspace: Path) -> Any:
        """A minute is heard before a part is bought, to learn what language this is.

        A recording in a language targum does not read is refused for a cent, not a
        chapter — and one in a language it does read has its parts read as that
        language from here on, so the folder's plan is written back.
        """
        from .audio import LANGUAGE_PROBE_S, PAD
        from .audio import parts as parts_module
        from .translate.prompts import READING, language_name

        first = drafted.parts[0]
        start = max(0.0, first.start - PAD)
        end = min(drafted.duration, start + LANGUAGE_PROBE_S)
        clip = workspace / "parts" / "probe.mp3"
        key = self.cache.key(
            "transcribe",
            audio=found.sha256,
            span=[round(start, 3), round(end, 3)],
            provider=self.transcriber.name,
            model=self.transcriber.model,
            language="",
        )
        stored = self.cache.get("transcribe", key)
        if isinstance(stored, dict):
            spoken = str(stored.get("language") or "")
        else:
            from .audio import tools

            tools.cut(recording, clip, start, end)
            transcript = self.transcriber.transcribe(clip)
            self.cache.put("transcribe", key, transcript.model_dump(mode="json"))
            spoken = transcript.language
        code = spoken.split("-")[0].lower()
        readable = {tag for tag, _ in READING}
        if code and code not in readable:
            names = ", ".join(language_name(tag) for tag, _ in READING)
            # The list of what is read is the log's; the reader's sentence names only the
            # language heard, in the case their own language puts it in.
            raise TargumError(
                f"This recording is in {language_name(code)}. We can read {names}.",
                key="recording.wrong-language",
                language=language_name(code),
            )
        if code and code != drafted.language:
            drafted.language = code
            parts_module.write(workspace, drafted)
        return drafted

    def _marked(self, written: Any, refiner: Any) -> Any:
        """A written track part with its full stops, bought once per track and not per
        folder: cached on its words and the punctuator, like a hearing's refinement, so
        the same video pasted again after a trash pays nothing. An answer that cost
        nothing (every request failed) is not kept, so a later build may try again."""
        from .ingest.subtitles import punctuated
        from .transcribe.models import Refined

        punctuator = refiner.punctuator
        key = self.cache.key(
            "punctuate",
            words=[
                [w.text, w.start, w.end, w.speaker] for p in written.paragraphs for w in p.words
            ],
            refiner=written.refiner,
            punctuator=punctuator.name,
            model=punctuator.model,
            language=written.language,
        )
        stored = self.cache.get("punctuate", key)
        if isinstance(stored, dict):
            try:
                self.reused.append("punctuation")
                return Refined.model_validate(stored)
            except Exception:  # noqa: BLE001 - a malformed entry is a miss
                pass
        self.notify("Punctuating the subtitles…")
        before = punctuator.spent.calls
        done = punctuated(written, punctuator)
        if punctuator.spent.calls > before:
            self.cache.put("punctuate", key, done.model_dump(mode="json"))
        return done

    def _refined(self, transcript: Any, refiner: Any) -> Any:
        """One transcript, refined, and never re-refined while nothing changed.

        Keyed on the transcript and the refiner's name, so renaming a better refiner
        redoes this everywhere for nothing — the hearing it reads is already paid for.
        """
        from .transcribe.models import Refined, transcript_hash

        key = self.cache.key("refine", transcript=transcript_hash(transcript), refiner=refiner.name)
        stored = self.cache.get("refine", key)
        if isinstance(stored, dict):
            try:
                return Refined.model_validate(stored)
            except Exception:  # noqa: BLE001 - a malformed entry is a miss
                pass
        refined = refiner.refine(transcript)
        self.cache.put("refine", key, refined.model_dump(mode="json"))
        return refined

    def _write_audio_manifest(self, segmented: SegmentedDocument) -> None:
        """The manifest the renderer reads: parts, spans and speakers, per segment id.

        Spans are derived here at every build, from the word timings each refinement
        kept, so a re-split or an edited transcript re-maps for nothing. Cut files are
        made for any heard part still missing one — cutting is free.
        """
        from .audio import PAD, tools
        from .audio import manifest as manifest_module
        from .audio import parts as parts_module
        from .audio import probe as probe_module
        from .audio.spans import part_timings
        from .ingest.audio import refined_path
        from .transcribe.models import Refined
        from .transcribe.models import load as load_model

        workspace = self._audio_workspace()
        found = probe_module.load(workspace)
        drafted = parts_module.load(workspace)
        if found is None or drafted is None:
            return
        recording = self._audio_file(workspace)

        entries: list[manifest_module.ManifestPart] = []
        for span in drafted.parts:
            entry = manifest_module.ManifestPart(
                number=span.number, title=span.title, start=span.start, end=span.end
            )
            refined = load_model(Refined, refined_path(workspace, span.number))
            if refined is not None:
                piece = workspace / "parts" / f"part-{span.number:03d}.mp3"
                start = max(0.0, span.start - PAD)
                end = min(drafted.duration, span.end + PAD)
                if not piece.exists() and recording is not None:
                    tools.cut(recording, piece, start, end)
                if found.has_video and self.video:
                    # The same start and end as the mp3, so one set of spans times
                    # both files. Transcoding is minutes, not free — only once.
                    reel = workspace / "parts" / f"part-{span.number:03d}.mp4"
                    if not reel.exists() and recording is not None:
                        self.notify(f"Cutting the video for part {span.number}…")
                        try:
                            tools.cut_video(recording, reel, start, end)
                        except TargumError:
                            # The pictures are optional — `--no-video` says as much —
                            # and the transcription above is already paid for. Said
                            # out loud and carried on: the part plays sound alone,
                            # and the next build tries the cut again.
                            self.notify(
                                f"The video for part {span.number} could not be cut — "
                                "the page will play audio alone."
                            )
                    if reel.exists():
                        entry.video = str(reel.relative_to(self.resolved_out))
                        # Measured every build, not only when the cut is made: the
                        # manifest is written afresh here each time, and a part cut
                        # before this was recorded gets its shape on the next build
                        # without being cut again.
                        entry.frame = tools.frame(reel)
                if piece.exists():
                    entry.audio = str(piece.relative_to(self.resolved_out))
                    entry.transcribed = True
                    entry.provider = refined.provider
                    entry.refiner = refined.refiner
                    entry.spans, entry.words, entry.speakers = part_timings(
                        segmented.segments, span.number, refined.paragraphs
                    )
            entries.append(entry)

        # A later part is built from the file already beside the reader, which has no
        # address of its own; the home the first sitting found is kept, not forgotten.
        before = manifest_module.load(self.resolved_out)
        manifest_module.write(
            self.resolved_out,
            manifest_module.AudioManifest(
                source=str(self.source),
                home=self.home or (before.home if before is not None else ""),
                sha256=found.sha256,
                duration=found.duration,
                language=drafted.language,
                parts=entries,
            ),
        )
        # A video import's picture for the shelf, from its own first cut.
        from .video import poster

        poster.ensure(self.resolved_out)

    # -- driving -----------------------------------------------------------

    @property
    def spent(self) -> Usage:
        """What this build has really cost so far, across every provider it used."""
        total = getattr(self.provider, "spent", None) or Usage()
        glossing = getattr(self._glosser, "spent", None) if self._glosser else None
        if glossing:
            total = total + glossing
        heard = getattr(self._transcriber, "spent", None) if self._transcriber else None
        if heard:
            total = total + heard
        # Reading a French or Russian text's words is bought from the model too.
        read = getattr(self._reading, "spent", None) if self._reading is not None else None
        if isinstance(read, Usage) and read.calls:
            total = total + read
        # And the punctuation a hearing came back without.
        marks = getattr(self._refiner_used, "spent", None)
        if isinstance(marks, Usage) and marks.calls:
            total = total + marks
        return total

    def plan(self, chapters: int | None = None, *, soon: bool = False) -> Plan:
        """Ingest, segment, and price what a build would actually spend.

        `chapters` is what the build will buy, and so what the estimate is for. Pricing
        the whole book when only the first chapter is bought is not a rounding error: a
        novel prices at $7.58 against a real $0.38, the cap refuses it, and a book can
        never be opened at all — which is what happened when the chapter engine was
        built and the estimate was left alone.

        `soon` returns while the translation is still being counted, on a provider that
        can count on a thread (`estimate_soon`): `estimated_cost` then leaves it out until
        `Plan.settle`. For the quote, which has the words to look up meanwhile
        (2026-10-06); the number it settles on is the same exact count.
        """
        document = self.ingest()
        plan = Plan(document=document)
        plan.segmented = self.segment(document)
        plan.carried = self.authored(document, plan.segmented)
        plan.cached_translation = (
            self.cached(plan.segmented) if self.machine and plan.carried is None else None
        )
        if (
            self.machine
            and plan.carried is None
            and plan.cached_translation is None
            and hasattr(self.provider, "estimate")
        ):
            from .render.builder import split_sections

            buying = (
                self._first_chapters(plan.segmented, chapters) if chapters else None
            ) or plan.segmented.segments
            # Priced net of the shared cache, the way the build will actually spend. A
            # book bought once — the prose canon — quoted at full price here, and the
            # cap refused a text that would have cost nothing to open.
            paid = self.held_for(plan.segmented, buying)
            owed = [segment for segment in buying if segment.id not in paid]
            language = plan.segmented.language
            if soon and hasattr(self.provider, "estimate_soon"):
                plan.counting = self.provider.estimate_soon(
                    owed, language, self.target_language, self.style
                )
                plan.floor = self.provider.estimate_floor(owed, language)
            else:
                plan.estimated_cost = self.provider.estimate(
                    owed, language, self.target_language, self.style
                )
            plan.chapters = len(split_sections(plan.segmented))
            plan.buying = len(buying)
            plan.buying_segments = list(buying)
        if self.difficulty and plan.segmented is not None:
            plan.estimated_cost += self._words_estimate(plan.segmented, chapters)
        if self.is_recording_source:
            plan.audio = self._audio_plan(chapters)
            if plan.audio is not None:
                plan.estimated_cost += plan.audio.transcription + plan.audio.translation_guess
        return plan

    def _words_estimate(self, segmented: SegmentedDocument, chapters: int | None) -> float:
        """What reading this build's words will cost, where the model reads them.

        Nothing for every language a local model reads. For French, Russian, Italian and
        Yiddish it is part of the price the card shows, priced for the chapters being
        bought and net of every sentence already read — so the press that starts the
        build is the consent to it, the rule every other spend here keeps.
        """
        from .annotate import model_lemma

        if not model_lemma.reads(segmented.language) or self._lemmatizer is not None:
            return 0.0
        buying = (
            self._first_chapters(segmented, chapters) if chapters else None
        ) or segmented.segments
        owed = model_lemma.unpaid(
            buying, segmented.language, model_lemma.provider_name(), self.cache
        )
        return model_lemma.estimate(owed, segmented.language)

    def annotate_chapter(
        self, segmented: SegmentedDocument, wanted: list[Segment]
    ) -> Annotation | None:
        """Read the words of chapters bought after the first build, into its annotation.

        Only where the model reads the language: everywhere else the first build read the
        whole text for nothing and there is nothing to add. What is read is merged into
        the annotation already on disk, under the same annotator's name.
        """
        from .annotate import model_lemma

        path = self.resolved_out / "annotation.json"
        existing = read_artifact(Annotation, path)
        if not self.difficulty or not model_lemma.reads(segmented.language):
            return existing
        if existing is not None and existing.document_hash == segmented.document_hash:
            if not self._words_owed(existing, segmented, wanted):
                return existing
            fresh = self.annotate_segments(segmented, wanted)
            if fresh is None:
                return existing
            existing.tokens.update(fresh.tokens)
            existing.annotator = model_lemma.merged(existing.annotator, fresh.annotator)
            existing.write(path)
            return existing
        fresh = self.annotate_segments(segmented, wanted)
        if fresh is not None:
            fresh.write(path)
        return fresh

    def annotate_segments(
        self, segmented: SegmentedDocument, wanted: list[Segment]
    ) -> Annotation | None:
        """An annotation of some of a document's segments, under the whole document's hash."""
        from .annotate import biblical, lemma

        run = SegmentedDocument(
            document_hash=segmented.document_hash,
            language=segmented.language,
            segmenter=segmented.segmenter,
            segments=wanted,
        )
        annotator = annotate_module.Annotator(
            lemmatizer=lemma.for_text(
                self.source,
                segmented.language,
                buy=True,
                allowed={segment.id for segment in wanted},
            ),
            bands=biblical.for_source(self.source),
            **self._dictionary(segmented.language),
        )
        self._reading = annotator.lemmatizer
        try:
            return annotator.annotate(run)
        except TargumError as error:
            self.notify(f"{error.message} The chapter is there without its words.")
            return None

    def _audio_plan(self, chapters: int | None) -> AudioPlan | None:
        """What hearing the recording will cost, priced from its clock.

        Transcription is by the minute at the transcriber's own price; the translation
        of words nobody has heard yet is guessed from a speech rate, on the arithmetic
        the real estimate uses, and said with "about" wherever it is shown.
        """
        import math

        from .audio import SPEECH_WORDS_PER_MINUTE, TOKENS_PER_SPOKEN_WORD, WORDS_PER_SENTENCE
        from .audio import parts as parts_module

        drafted = parts_module.load(self._audio_workspace())
        if drafted is None:
            return None
        from .ingest.audio import refined_path
        from .transcribe.models import Refined
        from .transcribe.models import load as load_model

        workspace = self._audio_workspace()
        owed = set(self._parts_owed(chapters, ()))
        by_number = {span.number: span for span in drafted.parts}
        # A written track owes only its full stops: its words are on the page already,
        # so neither a hearing nor a guess at their English is priced for it.
        written = {
            n
            for n in owed
            if (kept := load_model(Refined, refined_path(workspace, n))) is not None
            and kept.provider == "subtitles"
        }
        marked = sum(by_number[n].end - by_number[n].start for n in written if n in by_number)
        seconds = sum(
            by_number[n].end - by_number[n].start for n in owed - written if n in by_number
        )
        priced = AudioPlan(
            duration=drafted.duration,
            parts=len(drafted.parts),
            buying_parts=sorted(owed),
            buying_seconds=seconds + marked,
        )
        punctuator = getattr(self._refiner(), "punctuator", None)
        if marked and punctuator is not None:
            priced.transcription = marked / 60 * punctuator.dollars_per_minute()
        if not seconds:
            return priced
        try:
            rate = float(self.transcriber.price_per_minute())
        except TargumError:
            rate = 0.0
        priced.transcription += seconds / 60 * rate
        if rate and punctuator is not None:
            # Priced as though the hearing will come back without a mark, which whisper's
            # Hebrew does; a hearing that punctuates settles for less.
            priced.transcription += seconds / 60 * punctuator.dollars_per_minute()
        respeller = getattr(self._refiner(), "respeller", None)
        if rate and respeller is not None:
            # And as though it is Hebrew, whose spelling is checked; other languages are not.
            priced.transcription += seconds / 60 * respeller.dollars_per_minute()
        if self.machine and hasattr(self.provider, "estimate_from_counts"):
            words = seconds / 60 * SPEECH_WORDS_PER_MINUTE
            sentences = max(1.0, words / WORDS_PER_SENTENCE)
            batch_count = max(1, math.ceil(sentences / getattr(self.provider, "batch_size", 20)))
            priced.translation_guess = self.provider.estimate_from_counts(
                words * TOKENS_PER_SPOKEN_WORD, batch_count
            )
        return priced

    def _withhold_if_private(self, plan: Plan) -> None:
        """A source is private unless its kind is listed public (targum-internal#653):
        such a text is never in the corpus ledger, so before any stage can put a row of it
        there, every row of it is kept out, by each hash it has. Asked of what
        `document.json` will say, as every other guard asks it."""
        from . import ledger as ledger_module
        from .kinds import private_source

        if not private_source(plan.document.source or str(self.source), plan.document.ingester):
            return
        ledger_module.withhold(plan.document.content_hash)
        if plan.segmented is not None:
            ledger_module.withhold(plan.segmented.document_hash)

    def run(
        self,
        plan: Plan | None = None,
        on_progress: Progress | None = None,
        on_ready: Ready | None = None,
        chapters: int | None = None,
        also: Sequence[int] = (),
    ) -> Result:
        """Build the reader, then keep filling it in.

        `on_ready` fires the moment there is something worth reading — translated, banded
        and vowelled — and before the long wait for word meanings. Looking those up is
        most of the calls a build makes and none of what you need to start, so it happens
        afterwards, into a reader that is already open.
        """
        plan = plan or self.plan()
        assert plan.segmented is not None
        segmented = plan.segmented
        self._withhold_if_private(plan)

        # An imported recording is heard before anything else happens: the transcript
        # is the text, and every stage below reads the text. What was heard lands on
        # disk, so the re-plan that follows is a re-read, not a re-purchase.
        if self.is_recording_source and self.transcribe_parts(self._parts_owed(chapters, also)):
            plan = self.plan(chapters=chapters)
            assert plan.segmented is not None
            segmented = plan.segmented
            # What was heard is a new text with a new hash: withheld too, or every row
            # the stages below write of it would reach the ledger (qa-claude on #1122).
            self._withhold_if_private(plan)
        if self.is_recording_source and self._resolved_out is not None:
            self._settle_unmarked(chapters, also)

        # How much of a book to pay for now. `chapters=1` translates the first section
        # and leaves the rest waiting, which is what stops a reader who opens a novel and
        # reads one chapter from buying nineteen they will never reach. None means all of
        # it, which is what the command line does and what a single-section text needs.
        only = self._first_chapters(segmented, chapters, also) if chapters else None

        translations: list[Translation] = []
        # Before anything is bought: a dialogue carries its own English, so a build of one
        # spends nothing and needs no network.
        written = (
            plan.carried if plan.carried is not None else self.authored(plan.document, segmented)
        )
        if written is not None:
            # Named for what it is. A dialogue's English was written by hand and lands as
            # `authored.en.json`; a curated video's was bought from a model and lands
            # under that model's name, the way a translation bought here would — so the
            # file on disk does not claim a person wrote it, and `warm` and `rebuild`,
            # which both read this directory and sort by provider, go on being right.
            name = (
                "authored.en.json"
                if written.kind == "authored"
                else f"{written.provider}.{written.style.value}.{written.target_language}.json"
            )
            written.write(self.resolved_out / "translations" / name)
            translations.append(written)
        # An English that came with the text answers a build *into English*, and nothing
        # else (targum-internal#288). A dialogue's English is written with the scene and a
        # curated video's was bought once; either way `authored` hands one back without
        # ever looking at what this build was asked for, so `--to ru` wrote the English,
        # skipped the buy, and produced a Russian build with no Russian in it.
        #
        # The authored English is still written — it costs nothing and a reader may hold
        # both — but it no longer stands in for a language it is not.
        wants_buying = written is None or written.target_language != self.target_language
        if self.machine and wants_buying:
            # A translation on disk is whole only when the build wants the whole text.
            # Buying by the chapter, it is where `translate` starts from rather than
            # where it stops: a heard part's page whose English was never bought matched
            # the document hash, was taken as it stood, and Transcribe reloaded onto the
            # same card however often it was pressed (2026-09-15). What it already holds
            # costs nothing to ask for again.
            translations.append(
                self.translate(segmented, on_progress, only=only)
                if only is not None
                else plan.cached_translation or self.translate(segmented, on_progress)
            )
        translations.extend(self.aligned(plan.document, segmented))
        if not translations and self.english_withheld:
            withheld = withheld_english(segmented, self.target_language)
            withheld.write(self.resolved_out / "translations" / WITHHELD_FILE)
            translations.append(withheld)
        if not translations:
            raise TargumError("Nothing to render.", "Pass --translation, or drop --no-machine")
        # After every source of English and before anything is written: a name the build
        # already knows beats whatever a translator made of it.
        known = self.named(plan.document, segmented)
        for rendering in translations:
            if rendering.target_language == "en":
                rendering.segments.update(known)
        translations.extend(self.already_here(translations))

        # Where each line sits in its part's audio, before any page is written: the
        # renderer reads the manifest, and a page built first would be silent.
        if self.is_recording_source:
            self._write_audio_manifest(segmented)
        # The corpus ledger's `texts` row (targum-internal#162): here, once the manifest
        # a recording's licence is read from is written, and before the stages whose rows
        # copy its export bits. Off unless `TARGUM_LEDGER` is set; never fails a build.
        from . import ledger as ledger_module

        ledger_module.mirror_text(self.resolved_out, self._library or self._out_root)
        ledger_module.mirror_translations(self.resolved_out, self._library or self._out_root)

        # Vowels first. The bands do not need them, but the reading of each word is
        # worked out from them, and a stage cannot use what has not run yet.
        vocalization = self.vocalize(
            segmented, read_from_pictures=read_from_pictures(plan.document.ingester)
        )
        annotation = self.annotate(segmented, vocalization, only=only)
        if annotation is not None:
            # The lemmas the page will show, so the meanings bought for it are theirs: a
            # lemma the word does not spell is put right here, and the file on disk keeps
            # what the annotator said (`annotate.lemma_check`).
            from .annotate.lemma_check import mended

            annotation = mended(annotation, segmented)
        # And the words of a commentary beside it, so Rashi is tapped like the Torah is.
        commentary_words = self.annotate_commentaries(segmented, translations)
        # Russian's marks come the other way round: after the words, which settle a
        # homograph's stress. Hebrew's vowels are None here only for a language without
        # them, so this is never a second pointing of one text.
        if vocalization is None:
            vocalization = self.stress(segmented, annotation)

        def build_reader(glossary: Glossary | None, *, clean: bool) -> list[Path]:
            self.notify("Building the reader…")
            # Every target the folder holds, not only the one this build bought. A text
            # read in two languages keeps a glossary for each, and a reader carrying only
            # the newest would have nothing to say about the words of the other
            # translation — or, before the files were named for their language, would
            # have said it in the wrong one.
            books = glossaries_in(self.resolved_out)
            if glossary is not None:
                books[self.target_language] = glossary
            written = render.render(
                plan.document,
                segmented,
                translations,
                self.resolved_out / "reader",
                annotation=annotation,
                glossaries=books,
                vocalization=vocalization,
                clean=clean,
                # The target whose meanings are still coming, and only on the first pass
                # of a build that ordered them.
                glossary_pending=(self.target_language if self.gloss and glossary is None else ""),
                covers=self.covers,
                reads=self.reads,
                siblings=self.siblings,
                whole=self.whole,
                folder=self.resolved_out,
                moves=self.moves,
                commentary_words=commentary_words,
                daf_nav=self.daf_nav,
            )
            if talmud_ref(str(self.source)) is not None:
                # The daf's Hebrew words take the meanings targum already holds, and the
                # Gemara's Steinsaltz's from across the Bavli (`talmud.meanings`). Free:
                # read from the cache and the corpus, never bought.
                from .talmud import build as corpus
                from .talmud import meanings

                meanings.refresh(
                    self.resolved_out, meanings.Sources(pool=meanings.read_pool(corpus.root()))
                )
            return written

        # Anything a source keeps beside the reader for the page to draw, before the
        # first page is written for the same reason as the audio manifest above: a post's
        # `post.json` (targum-internal#158) written after it would be missing from the
        # reader somebody opens first.
        if self.beside is not None:
            self.beside(self.resolved_out, plan.document)
        # And the text's own picture, where it brought one: an article's lead image, a
        # book's cover, a PDF's first page (targum-internal#429). Here rather than at
        # ingest, which a quote runs too: a picture is fetched for a text being built,
        # never for one only priced. Never a library text's — see `thumbs.capture`. A
        # podcast episode's is its feed's artwork, fetched here for the same reason.
        from . import thumbs

        thumbs.capture(
            str(self.source),
            self.resolved_out,
            artwork=getattr(self._episode, "artwork_url", ""),
            feed=getattr(self._episode, "feed_url", ""),
        )

        result = Result(
            out_dir=self.resolved_out,
            document=plan.document,
            segmented=segmented,
            translation=translations[0],
            translations=translations,
            annotation=annotation,
            vocalization=vocalization,
            pages=build_reader(None, clean=True),
            reused=self.reused,
            spent=self.spent,
        )
        if on_ready:
            on_ready(result)

        try:
            result.glossary = self.glossary(
                with_commentaries(annotation, commentary_words, only), only=only
            )
        except TargumError as error:
            # The reader is already written and, where this is serving a page, already
            # open. Losing the meanings is worth saying; it is not worth taking back a
            # book someone is reading.
            self.notify(f"{error.message} Building without word meanings.")
            result.spent = self.spent
            return result
        if result.glossary is not None:
            # Bake them into the files too, so opening this reader again does not depend
            # on a server being there to hand them over.
            result.pages = build_reader(result.glossary, clean=False)
        result.spent = self.spent
        return result
