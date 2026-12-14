"""Word-level difficulty."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Mapping

from ..errors import TargumError
from ..models import Annotation, Segment, SegmentedDocument, Token, Vocalization
from ..vocalize.base import (
    aligned_positions,
    has_taamim,
    map_span,
    pointed_positions,
    strip_nikkud,
)
from . import register as register_module
from .base import (
    BAND_COUNT,
    BAND_NAMES,
    FOREIGN,
    HIGHLIGHT_LABELS,
    LANGUAGES,
    NEVER_A_VERB,
    NOT_A_WORD,
    UNRATED,
    Bands,
    Lemmatizer,
    Pronouncer,
    foreign_runs,
    highlight_levels,
    in_script,
    is_prefixed_foreign,
    is_stranded_prefix,
    method_label,
    not_vocabulary,
    unread,
)
from .biblical import METHOD as TANAKH_METHOD
from .dicta import mend_pointed, verb_shape
from .dictionary import Entry as DictionaryEntry
from .frequency import FrequencyBands
from .frequency import available as frequency_available
from .lemma import StanzaLemmatizer
from .moves import letters as _letters
from .moves import shared as _shared
from .pronounce import PAUSE, PhonikudPronouncer, as_prefixed
from .pronounce import supports as pronounceable
from .suffix_stress import GATE, gate

__all__ = [
    "BAND_COUNT",
    "BAND_NAMES",
    "HIGHLIGHT_LABELS",
    "Annotator",
    "Bands",
    "FrequencyBands",
    "Lemmatizer",
    "PhonikudPronouncer",
    "Pronouncer",
    "StanzaLemmatizer",
    "annotate",
    "frequency_available",
    "highlight_levels",
    "method_label",
    "pronounceable",
]


def _spells(root: str, surface: str) -> bool:
    """Whether a word actually writes the root it is about to be given.

    The radicals of a Hebrew root appear in order inside every form built on it, give or
    take the one a weak root drops. Two of three is the bar, which is the same screen
    `moves.same_word` uses for the same reason — a real derivation keeps its letters and
    a wrong word does not share them.
    """
    have = _letters(root)
    if not have:
        return False
    return _shared(root, surface) >= max(2, len(have) - 1)


def _reheaded(tokens: list[Token], kept_at: Mapping[int, int]) -> list[Token]:
    """Syntax heads renumbered onto the tokens kept, -1 where the head was read past.

    `Syntax.head` counts the lemmatizer's own list. Reading past an English name or an
    emoji shortens it, and every head beyond the gap then named the next word over, which
    put a preposition on the wrong verb (`governed`)."""
    out: list[Token] = []
    for token in tokens:
        syntax = token.syntax
        if syntax is None or syntax.head < 0:
            out.append(token)
            continue
        head = kept_at.get(syntax.head, -1)
        if head != syntax.head:
            token = token.model_copy(update={"syntax": syntax.model_copy(update={"head": head})})
        out.append(token)
    return out


def _unpointed(lemma: str) -> str:
    """A lemma without its nikkud, for comparing against a table written bare.

    Deliberately not `canonical.bare`, which keeps only Hebrew letters: that is right for
    comparing two Hebrew lemmas and catastrophic here, where it would empty every Russian
    and Italian lemma and drop the token with it.
    """
    stripped, _ = strip_nikkud(lemma or "")
    return stripped.strip()


class Annotator:
    """Lemmatize, then band. In that order, because the other way round misses most
    of the vocabulary in a morphologically rich language."""

    def __init__(
        self,
        lemmatizer: Lemmatizer | None = None,
        bands: Bands | None = None,
        pronouncer: Pronouncer | None = None,
        dictionary: Mapping[str, DictionaryEntry] | None = None,
        dictionary_name: str = "",
    ) -> None:
        # What a dictionary says about each form, where one has been bought. It answers
        # the facts that belong to the word rather than to the occurrence — the root and
        # the binyan — and it is a mapping rather than a provider because nothing here
        # may reach the network or spend: the entries are built before a text is
        # annotated and handed in. See `annotate/dictionary.py`.
        self.dictionary: Mapping[str, DictionaryEntry] = dictionary or {}
        self.dictionary_name = dictionary_name if self.dictionary else ""
        if lemmatizer is None:
            # DICTA for Hebrew, Stanza for the rest, the way `lemma.for_source` builds it
            # for a build. The bare default used to be Stanza alone, and four callers
            # that measure or gloss a text reached it — every one a way for a Hebrew word
            # to be read by the NonCommercial model the swap removed (targum-internal#146).
            from .dicta import DictaLemmatizer

            lemmatizer = DictaLemmatizer()
        self.lemmatizer: Lemmatizer = lemmatizer
        self.bands: Bands = bands or FrequencyBands()
        # No default. A machine without phonikud installed produces an annotation with no
        # readings and says so in its name, so the machine that has it redoes the text
        # rather than inheriting a silent gap.
        self.pronouncer = pronouncer

    @property
    def name(self) -> str:
        # The register is in here unconditionally, even for a language it has nothing to
        # say about. The name is the annotator's, not the document's, and an annotator
        # that would now record something it did not record before is a different one —
        # which is exactly what makes a text built before this get built again.
        # And so is the language rule, for the same reason: it is a fact about what this
        # annotator does to a block, not about whether any text on the shelf has one.
        base = f"{self.lemmatizer.name}+{self.bands.name}+{register_module.NAME}+{LANGUAGES}"
        if self._marks_foreign:
            base = f"{base}+{FOREIGN}"
        if self.dictionary_name:
            # A text read with a dictionary behind it carries facts the same text read
            # without one does not, so it is a different annotation and says so.
            base = f"{base}+{self.dictionary_name}"
        return base if self.pronouncer is None else f"{base}+{self.pronouncer.name}"

    @property
    def _marks_foreign(self) -> bool:
        """Whether this lemmatizer tags a foreign word X, so `foreign_runs` can be asked."""
        return bool(getattr(self.lemmatizer, "marks_foreign", False)) and frequency_available()

    @property
    def scripture(self) -> bool:
        """Whether the text being read is the Tanakh.

        Known from the bands rather than told separately: every caller already chooses
        the Tanakh word list by `is_biblical(source)`, and a text banded against the
        Tanakh is the Tanakh. The register line needs the same fact, because on that
        text "not in the Tanakh" is never an answer (targum-internal#156).
        """
        return self.bands.method == TANAKH_METHOD

    def annotate(
        self,
        segmented: SegmentedDocument,
        vocalization: Vocalization | None = None,
        prior: Mapping[str, list[Token]] | None = None,
    ) -> Annotation:
        """Every segment's words, banded.

        `prior` holds the words of segments read before and unchanged since, kept as they
        are and never handed to the lemmatizer again (`Build.annotate` decides which).
        """
        prior = prior or {}
        # Lemmatize the bare text, never the pointed text. The Hebrew models are trained
        # unpointed, and fed nikkud Stanza's returned lemmas that are not words:
        # נַּפְשִׁי comes back as נַּ'ְשִׁ, שׁוּבֵךְ as הוּבֵך. Every band, gloss and saved-word
        # grouping downstream is keyed to the lemma, so one pointed source poisons all
        # three. Offsets are mapped back onto the segment as ingested afterwards, which
        # keeps this invisible to every later stage.
        plain: list[Segment] = []
        to_source: dict[str, list[int]] = {}
        for segment in segmented.segments:
            if segment.id in prior:
                continue
            if unread(segment, segmented.language, self.lemmatizer):
                # Not the document's language, and this lemmatizer cannot read it, so
                # nothing here can do it honestly. Left without tokens rather than read
                # as Hebrew — see `unread`. Where the lemmatizer *can* read it, which is
                # the scripture path on Daniel's and Ezra's Aramaic, it falls through and
                # is looked up like the Hebrew around it.
                continue
            text, _ = strip_nikkud(segment.text)
            if text != segment.text:
                pointed = pointed_positions(segment.text)
                to_source[segment.id] = pointed
                bare: dict[str, object] = {"text": text}
                if segment.tongues:
                    # The clauses moved onto the bare text with it. A pointed index maps
                    # to the first bare letter at or after it, so a clause still starts
                    # on its word's first letter.
                    bare["tongues"] = [
                        tongue.model_copy(
                            update={
                                "start": bisect_left(pointed, tongue.start),
                                "end": bisect_left(pointed, tongue.end),
                            }
                        )
                        for tongue in segment.tongues
                    ]
                segment = segment.model_copy(update=bare)
            plain.append(segment)

        by_segment = self.lemmatizer.lemmas(plain, segmented.language)
        source_text = {segment.id: segment.text for segment in segmented.segments}
        banded: dict[str, list[Token]] = {}
        cache: dict[str, int] = {}
        # Beside the band cache and for the same reason: a text has far fewer distinct
        # lemmas than tokens, and both questions are asked of the dictionary form.
        registers: dict[str, str | None] = {}

        # Which blocks are in a language of their own, so their words are not rated
        # against a table built for the document's. The Tanakh band table and the
        # register are Hebrew: asked about Aramaic they answer that ordinary words are
        # rare, because they are rare *in Hebrew*. Before this, `חֱיִי` — Aramaic for
        # "live", in the sentence every reader of Daniel meets first — came out "very
        # hard", and 19.2% of the Aramaic landed in the top two bands. Unrated is the
        # honest answer, and the reader already has words for it: `Bands.supports`
        # false says "not rated, since this language has no frequency data".
        elsewhere = {
            segment.id
            for segment in segmented.segments
            if segment.language_in(segmented.language) != segmented.language
        }

        spoken = {
            segment.id: segment.language_in(segmented.language) for segment in segmented.segments
        }

        zipf = FrequencyBands().zipf() if self._marks_foreign else None
        for segment_id, tokens in by_segment.items():
            positions = to_source.get(segment_id)
            marked: list[Token] = []
            said_in = spoken.get(segment_id, segmented.language)
            english = foreign_runs(tokens, said_in, zipf) if zipf is not None else set()
            # Where each kept token now sits, so a syntax head counted over the
            # lemmatizer's list still names the same word once the ones read past are gone.
            kept_at: dict[int, int] = {}
            for at, token in enumerate(tokens):
                if not in_script(token.surface, said_in):
                    # An English name, a time, an emoji inside the Hebrew: read past,
                    # the way the reader reads past it. See `in_script`.
                    continue
                if at in english:
                    # The same, for English inside Italian or French, which shares the
                    # alphabet `in_script` asks about. See `foreign_runs`.
                    continue
                if is_prefixed_foreign(token.surface, said_in) or is_stranded_prefix(
                    token.surface, _next_word(tokens, at), said_in
                ):
                    # The Hebrew prefix on an English word — ה-AI, "ה AI" — belongs to
                    # the word it is read past with. See `PREFIXES`.
                    continue
                if str(token.lemma or "").strip() in NOT_A_WORD:
                    # The lemmatizer could not read it. Read past it the way an emoji or
                    # an English name is read past: the reader still sees the text, and
                    # `[unk]` never reaches a ledger as a word nobody knows
                    # (targum-internal#305).
                    continue
                if token.pos == "VERB" and _unpointed(token.lemma) in NEVER_A_VERB:
                    # `יש` is not a verb however often it is tagged one. The lemma is
                    # right and the ledger is fine; what is wrong is everything keyed to
                    # the part of speech, and a card offering its conjugations offers a
                    # table that does not exist.
                    token = token.model_copy(update={"pos": "AUX"})
                if positions is not None and said_in == "he":
                    # What only the marks settle, and only here are they still held: the
                    # lemmatizer was handed the bare text. Before the band, which is
                    # asked of the lemma. See `dicta.mend_pointed`.
                    start, end = map_span(token.start, token.end, positions)
                    lemma, pos = mend_pointed(
                        token.lemma,
                        token.pos,
                        source_text[segment_id][start:end],
                        token.feats,
                        token._standing,
                    )
                    if (lemma, pos) != (token.lemma, token.pos):
                        mended: dict[str, object] = {"lemma": lemma, "pos": pos}
                        if pos == "VERB" and lemma != token.lemma:
                            # A nif'al taken off a future: the binyan and root the lemma
                            # spells are new too.
                            binyan, root = verb_shape(lemma)
                            mended |= {"binyan": binyan, "root": root}
                        token = token.model_copy(update=mended)
                if segment_id in elsewhere:
                    # Read, and deliberately not rated. See `elsewhere` above.
                    band = UNRATED
                    in_register = None
                elif not_vocabulary(token.pos, token.entity):
                    # A name is rare in any corpus, and rating it would call every name
                    # in a chronicle "extremely hard". It has no difficulty: it is a
                    # token the reader can tap, not a word they have to learn. The same
                    # goes for its register — אחשורוש is not modern Hebrew for having
                    # stayed out of the Tanakh.
                    band = UNRATED
                    in_register = None
                else:
                    if token.lemma not in cache:
                        # A text has far fewer distinct lemmas than tokens.
                        cache[token.lemma] = self.bands.band(token.lemma, segmented.language)
                        registers[token.lemma] = register_module.of(
                            token.lemma, segmented.language, scripture=self.scripture
                        )
                    band = cache[token.lemma]
                    in_register = registers[token.lemma]
                update: dict[str, object] = {"band": band, "word_register": in_register}
                update |= self._from_dictionary(token)
                if positions is not None:
                    # Back into the segment's own coordinates, so a token still spans
                    # exactly its own text and carries the marks belonging to it.
                    start, end = map_span(token.start, token.end, positions)
                    update |= {
                        "start": start,
                        "end": end,
                        "surface": source_text[segment_id][start:end],
                    }
                kept_at[at] = len(marked)
                marked.append(token.model_copy(update=update))
            if len(marked) < len(tokens):
                marked = _reheaded(marked, kept_at)
            if marked:
                banded[segment_id] = marked

        banded = self._pronounce(banded, segmented, vocalization)
        if prior:
            # In the document's order, the kept beside the newly read.
            banded = {
                segment.id: banded.get(segment.id) or list(prior.get(segment.id) or [])
                for segment in segmented.segments
                if banded.get(segment.id) or prior.get(segment.id)
            }

        # A text whose words nothing here could read comes out with no tokens at all,
        # and until now said so nowhere. Both roads to it are deliberate: `unread` leaves
        # a block alone rather than let a Hebrew model at another language, and
        # `ScriptureLemmatizer` skips Aramaic the tagging cannot place rather than hand
        # it to the fallback, which is the same rule one layer down. Each is right about
        # its own block. Neither is right about a document where *every* block goes that
        # way — Targum Onkelos is exactly that shape (targum-internal#65) — and what gets
        # written then is a reader in which not one word can be tapped, from a build that
        # reported success.
        #
        # `ScriptureLemmatizer.reads` predicts it in as many words: a whole book "would
        # come out blank with nothing saying why". This is the something that says why,
        # and it says it where the Stanza path already refuses a language it has no
        # models for, in that path's own words.
        #
        # Asked of `by_segment` rather than of the tokens, because the two say different
        # things. A lemmatizer that answered — a key per segment, no words in them — read
        # the text and found nothing in it, which is a fact about the text and can be
        # true of a real one. A lemmatizer that answered *nothing at all* was never in a
        # position to read it: every segment was skipped before it, or it skipped them
        # itself. Only the second is this.
        if (
            not by_segment
            and not prior
            and segmented.segments
            and any(in_script(one.text, segmented.language) for one in segmented.segments)
        ):
            raise TargumError(
                f"No word of this '{segmented.language}' text could be read.",
                "Build it without --words to read it with the translation only.",
            )

        rated = self.bands.supports(segmented.language)
        return Annotation(
            document_hash=segmented.document_hash,
            language=segmented.language,
            annotator=self.name,
            method=self.bands.method if rated else "none",
            method_note=(
                self.bands.note
                if rated
                else f"No word frequency data exists for {segmented.language}, "
                "so words are not rated here."
            ),
            # Asked of the object rather than added to the `Lemmatizer` protocol: it is
            # true of one implementation and meaningless for every other, and a protocol
            # that carried it would have every lemmatizer answering None to be polite.
            scripture_share=getattr(self.lemmatizer, "scripture_share", None),
            tokens=banded,
        )

    def _from_dictionary(self, token: Token) -> dict[str, object]:
        """The root and the binyan a dictionary holds for this word, where it holds them.

        **Only fields that are not keys.** A reader's marked words and every bought gloss
        are filed under the lemma, so moving a lemma orphans both — 23.4% of real marks,
        measured (targum-internal#141). The root and the binyan are on the card and in
        nobody's storage, so they can be corrected on any build and cost nothing. The
        dictionary form the entry also carries is deliberately not applied here: it is
        the same migration, and it is taken once, deliberately, with a map built first.

        Nothing already found is overwritten. Scripture reads its binyan and root off the
        hand tagging, and a model does not get to overrule an editor.

        **And the root has to be spelled in the word it is shown on.** The dictionary
        answers about the form it was given, and the form it was given is whatever the
        tagger called this word — which for a verb is the wrong word 44% of the time.
        Ask it about `עשה` and it correctly says ע־שׂ־ה; put that on a card over `הייתה`
        and the reader is told a lie with a straight face, which is worse than the gap
        it replaces. So the radicals have to appear, in order, in the surface: two of
        three, because a weak root really does drop one — ניתן writes its נ once.
        Measured on the treebanks, this is what takes the roots that reach a card from
        91.7% right to 98%, at a cost of about a twentieth of the coverage.
        """
        entry = self.dictionary.get(token.lemma)
        if entry is None or token.pos != "VERB":
            return {}
        found: dict[str, object] = {}
        if entry.root and not token.root and _spells(entry.root, token.surface):
            found["root"] = entry.root
        if entry.binyan and not token.binyan and (not entry.root or "root" in found):
            # The binyan and the root are one answer about one word. Keeping the binyan
            # after refusing the root would say פיעל over a word the dictionary was
            # never really looking at.
            found["binyan"] = entry.binyan
        return found

    def _pronounce(
        self,
        banded: dict[str, list[Token]],
        segmented: SegmentedDocument,
        vocalization: Vocalization | None,
    ) -> dict[str, list[Token]]:
        """A reading for every token whose word has vowels above it.

        Runs on the pointed text rather than the bare text, which is the opposite of
        everything above it: the lemmatizer must not see nikkud and the phonemizer cannot
        work without it. The two coordinate systems are bridged the way the builder
        bridges them — through the bare form, which is the one thing both agree on.
        """
        if self.pronouncer is None or vocalization is None:
            return banded
        if not pronounceable(segmented.language):
            return banded

        source_text = {segment.id: segment.text for segment in segmented.segments}
        # The pointed word behind each token, in the order the tokens came in, so the
        # readings can be put back without matching on anything.
        surfaces: dict[str, list[str]] = {}
        distinct: set[str] = set()
        for segment_id, tokens in banded.items():
            pointed = vocalization.segments.get(segment_id)
            source = source_text.get(segment_id)
            # A segment with no marks at all never reaches the vocalization, and there is
            # nothing here to read.
            if pointed is None or source is None:
                continue
            # Token offsets are measured against the segment as ingested; the pointed
            # form may carry marks that segment never had. Both share a bare skeleton —
            # `splice` refuses anything else — so that is the way across.
            bare_source, to_bare = strip_nikkud(source)
            # A scene's pointed line may spell a word with fewer letters (#568).
            to_pointed = aligned_positions(pointed, bare_source)
            # A verse's last word, where the source carries the accents: its U+05BD is
            # silluq, the stress, and not a meteg (`pronounce.PAUSE`, grammar/8). Not in
            # Mishnah or modern text, which carry no accents and where it is a meteg.
            final = len(tokens) - 1 if has_taamim(source) else -1
            found: list[str] = []
            for at, token in enumerate(tokens):
                bare_start, bare_end = map_span(token.start, token.end, to_bare)
                if bare_end >= len(to_pointed):
                    found.append("")
                    continue
                start, end = map_span(bare_start, bare_end, to_pointed)
                word = pointed[start:end]
                # One letter of prefix, as DICTA cut it, is the one a shva can sit on:
                # לְ in לְהוֹסִיף is said, and the reading has to be told it is a prefix.
                if token.syntax is not None and token.syntax.lead == 1:
                    word = as_prefixed(word)
                # Asked per form and class, not per form: בָּנוּ "in us" and בָּנוּ "they
                # built" are pointed the same and stressed apart (targum-internal#500).
                word = f"{word}{GATE}{gate(token.pos, token.feats)}"
                if at == final:
                    word += PAUSE
                found.append(word)
                distinct.add(word)
            surfaces[segment_id] = found

        if not distinct:
            return banded
        # One reading per distinct form rather than one per token. Measured, phonikud
        # returns the same string for a word alone as for the same word inside its
        # sentence — the vowels have already settled everything the context could — so
        # this is a saving rather than a compromise.
        readings = self.pronouncer.say(sorted(distinct))
        if not readings:
            return banded

        said: dict[str, list[Token]] = {}
        for segment_id, tokens in banded.items():
            found = surfaces.get(segment_id, [])
            rows: list[Token] = []
            for index, token in enumerate(tokens):
                word = found[index] if index < len(found) else ""
                reading = readings.get(word)
                rows.append(token if reading is None else token.model_copy(update={"ipa": reading}))
            said[segment_id] = rows
        return said


def annotate(
    segmented: SegmentedDocument,
    annotator: Annotator | None = None,
    vocalization: Vocalization | None = None,
) -> Annotation:
    return (annotator or Annotator()).annotate(segmented, vocalization)


def _next_word(tokens: list[Token], at: int) -> str:
    """The surface of the next token with a letter in it, past a hyphen or a maqaf."""
    for token in tokens[at + 1 :]:
        if any(char.isalpha() for char in token.surface):
            return token.surface
        if token.surface.strip("-\u05be"):
            return ""
    return ""
