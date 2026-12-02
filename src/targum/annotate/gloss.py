"""Glosses: the dictionary form of a word and what it means here.

Generated once per lemma and cached across every text you process, because a text has
far fewer distinct lemmas than tokens and the second book in a language costs a
fraction of the first. The cache is keyed on the lemma and the language pair, not on
the document, so it is shared.

In-context definitions beat a wall of unranked senses, and coverage does not depend on
a dump existing for the language. The provider stays behind the same interface as
translation, so Wiktionary through Wiktextract can slot in beside it later.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Mapping
from typing import Any, NamedTuple, Protocol

from pydantic import BaseModel, ValidationError

from ..cache import Cache
from ..errors import ProviderError, TargumError
from ..models import MARKS, Annotation, Glossary
from ..translate.prompts import language_name
from . import aramaic, closed, oshb
from .base import is_named

BATCH_SIZE = 40
# Glosses are short, so a batch is cheap. Tokens per lemma, in and out, for the estimate
# shown before anything is spent. Measured Aug 27 2026 over 30,000 Hebrew lemmas: 22 in
# on every model, 35 out on Sonnet and 50 on Opus. The earlier guess of 12 and 24
# quoted half the bill; 40 out is the middle, and a cap that refuses a build is better
# fed a little high than a little low.
TOKENS_PER_LEMMA_IN = 22
TOKENS_PER_LEMMA_OUT = 40

Progress = Callable[[int], None]


class _Entry(BaseModel):
    lemma: str
    gloss: str
    part_of_speech: str = ""
    citation: str = ""
    plural: str = ""


class Sense(NamedTuple):
    """Everything a gloss can say about a dictionary form.

    `citation` and `plural` arrived 2026-08-31 and are empty on everything glossed
    before then. Deliberately: the provider name did not move, so nothing already paid
    for is bought again — the fields fill in lemma by lemma as words are looked up,
    the way contextual senses do.
    """

    gloss: str
    part: str = ""
    #: Verbs: the form a learner keeps — the infinitive, with the preposition the verb
    #: takes where it takes one. לְהִשְׁתַּמֵּשׁ בְּ־, not השתמש.
    citation: str = ""
    #: Nouns: the plural, only where it lies about the gender or changes the stem.
    #: מִלִּים beside מילה; nothing beside ספר.
    plural: str = ""
    #: Whether a sentence decided which sense came first. A gloss bought bare is a guess
    #: at which sense a reader will need — עם came back "people; nation", and the
    #: preposition never — so it stands only until a reader meets the word in a
    #: sentence, which buys it once more, grounded, and that one stands for good.
    #: Absent on everything glossed before 2026-09-02, which is the point: the
    #: catalogue's lemmas were bought without a sentence, and re-buying them all would
    #: only guess a different sentence.
    grounded: bool = False


class _Batch(BaseModel):
    entries: list[_Entry]


#: What meanings are bought on. Cheaper than the prose and good enough for a dictionary
#: line, and the cache is keyed on it: every reader, the quote, the build and a rebuild
#: filling a card from what is held must agree, or the same word is paid for twice.
GLOSS_MODEL = "claude-sonnet-5"


def gloss_provider_name(model: str = GLOSS_MODEL) -> str:
    return f"anthropic/{model}"


class GlossProvider(Protocol):
    @property
    def name(self) -> str: ...

    def gloss(
        self,
        lemmas: list[str],
        source_language: str,
        target_language: str,
        on_progress: Progress | None = None,
        contexts: Mapping[str, str] | None = None,
    ) -> Mapping[str, Any]: ...


SYSTEM = """You are writing a learner's glossary for {source} read by a {target} speaker.

For each {source} dictionary form you are given, return one short {target} gloss.

- Each entry is a dictionary form after `form:`, sometimes followed by the sentence the
  reader met it in after `in:`. Gloss the form, and return it exactly as it was given.
- A form may end in `(verb)`, `(preposition)`, `(noun)`, `(pronoun)`, `(adverb)`,
  `(adjective)`, `(determiner)`, `(number)`, `(particle)` or `(conjunction)`. It says
  which word a shared spelling is here: gloss that word, not another spelled the same,
  and return the form with the mark still on it.
- A form that ends in `(participle)` is a מ-word built on that verb, not the verb:
  either its present participle used as a noun or an adjective (`טיפל (participle)` is
  מטפל, "caregiver; treating") or a noun on the same root (`הכשיר (participle)` may be
  מכשיר, "device"). Gloss the one the sentence uses, and return the form with the mark
  still on it.
- Two to six words. The most common sense first — or, where a sentence is given, the
  sense the form has there — and a second sense only when the word is genuinely
  ambiguous, separated by a semicolon. The gloss is kept for every text, not this one.
- No transliteration, no grammatical explanation, no example sentences.
- Give the part of speech as one of: noun, verb, adjective, adverb, preposition,
  pronoun, conjunction, particle, other.
- For a verb, give citation: the form a learner would keep, in {source} — the
  infinitive, with the preposition the verb takes where it takes one. Otherwise leave
  citation empty.
- For a noun whose plural is irregular — the ending does not match the gender, or the
  stem changes — give plural: that plural form, in {source}. For a regular plural
  leave it empty.
- For a grammatical word with no {target} equivalent, the gloss is a short note on
  what it does instead of a translation.
- If a form is not a word of {source}, return it with an empty gloss rather than
  guessing."""


#: The prompt when a word's meaning is asked for in its own language (targum-internal#538,
#: design.md §12, "Meanings in the language itself, bought a tap at a time", 2026-11-14).
#: Used only where source and target are one language, so every other pair's prompt, and
#: so every meaning already bought, is exactly what it was.
SYSTEM_ITSELF = """You are writing a learner's dictionary of {source}, in simple {source}, for
somebody learning {source} who can already read a definition in it.

For each {source} dictionary form you are given, return one short definition in {source}.

- Each entry is a dictionary form after `form:`, sometimes followed by the sentence the
  reader met it in after `in:`. Define the form, and return it exactly as it was given.
- A form may end in `(verb)`, `(preposition)`, `(noun)`, `(pronoun)`, `(adverb)`,
  `(adjective)`, `(determiner)`, `(number)`, `(particle)`, `(conjunction)` or
  `(participle)`. It says which word a shared spelling is here: define that word, not
  another spelled the same, and return the form with the mark still on it.
- Three to twelve everyday {source} words, simpler than the word itself. The sense the
  sentence gives first, where a sentence is given; a second sense after a semicolon
  only where the word is genuinely ambiguous.
- Never write the word itself anywhere in the definition: not as the explanation, not
  inflected, not with a prefix or a suffix, not inside a longer phrase. Nor a word of its
  own root or family where a plain word of another root says it: explain עצם with
  "גוף" or "דבר", never with "עצמו". Explain it with other words, as a dictionary for
  learners does. No transliteration, no translation into another language, no example
  sentence.
- The gloss is the word's sense and nothing else. No note on its grammar, its form, its
  register or the sentence it was met in: never "plural of…", "imperative", "here it
  means…" or "in this sentence…".
- A form that is inflected (an imperative, a conjugated verb, a function word with a
  pronoun ending) is defined as its dictionary form: קחו is defined as לקחת would be, and
  its citation is that dictionary form. If you cannot tell which dictionary form it is,
  return an empty gloss.
- For a grammatical word, say in {source} what it does, in plain words, not by naming
  its grammar.{unpointed}
- Give the part of speech as one of: noun, verb, adjective, adverb, preposition,
  pronoun, conjunction, particle, other.
- For a verb, give citation: the form a learner would keep, in {source} — the
  infinitive, with the preposition the verb takes where it takes one. Otherwise leave
  citation empty.
- For a noun whose plural is irregular — the ending does not match the gender, or the
  stem changes — give plural: that plural form, in {source}. For a regular plural
  leave it empty.
- If you cannot place a form (it is not a word of {source}, it looks misspelt or
  mis-heard, or you cannot tell which word it is), return it with an empty gloss. Never
  write a note about the form in the gloss, such as "unclear", "perhaps a typo" or what a
  phrase it belongs to means: whatever is in the gloss is shown as the meaning."""

#: Hebrew definitions go unpointed to start (Decision 3 on #538): whoever chooses them
#: reads unpointed Hebrew, and nikkud is the least sure part of a model's Hebrew.
_UNPOINTED = {
    "he": "\n- Write the definition without nikkud: plain letters only, as a newspaper does.",
}


def system_for(source_language: str, target_language: str) -> str:
    """The system prompt a batch is asked under: a translation glossary for a pair, and a
    learner's dictionary in the language itself where the two are one."""
    source = language_name(source_language)
    if _same(source_language, target_language):
        code = _base(source_language)
        return SYSTEM_ITSELF.format(source=source, unpointed=_UNPOINTED.get(code, ""))
    return SYSTEM.format(source=source, target=language_name(target_language))


#: The one-letter prefixes Hebrew writes on a word: and, the, in, to, from, that, as.
_HE_PREFIXES = "והבלמשכ"


def names_itself(form: str, definition: str, language: str) -> bool:
    """Whether a definition in the word's own language writes the word itself (#538:
    "יושב" defined as "נמצא במקום, יושב ולא זז", "עומק" as "מידת העומק של דבר"). A word
    of the definition counts as the headword where it is the headword, or in Hebrew a
    headword of three letters or more with one or two prefix letters on it, or with one
    of Hebrew's endings after it (עצם in «עצמו», ling-he 2026-11-19). Such a definition
    is dropped, and the card keeps the meaning in the reader's own language."""
    bare = form
    for mark in MARKS:
        if bare.endswith(mark):
            bare = bare[: -len(mark)]
            break
    if _base(language) == "he":
        head = _folded(_letters(bare))
        if len(head) < 2:
            return False
        for word in re.findall(r"[\u05d0-\u05ea\u0591-\u05c7]+", definition):
            letters = _folded(_letters(word))
            # A prefix or an ending is looked past only on a head of three letters or
            # more: ים is not in מים, nor in ימים.
            for cut in range(3 if len(head) >= 3 else 1):
                rest = letters[cut:]
                if rest == head:
                    return True
                if len(head) >= 3 and rest.startswith(head) and _an_ending(rest[len(head) :], head):
                    return True
                if cut >= len(letters) or letters[cut] not in _HE_PREFIXES:
                    break
        return False
    head = bare.strip().casefold()
    return len(head) > 1 and head in re.findall(r"\w+", definition.casefold())


#: The endings Hebrew puts on a noun, an adjective or a verb (his, her, my, their, the
#: plurals and the feminine), as the letters they are written in, final forms folded.
_HE_ENDINGS = frozenset(
    {
        "ו",
        "ה",
        "י",
        "ת",
        "מ",
        "נ",
        "כ",
        "ימ",
        "ות",
        "יו",
        "יה",
        "הו",
        "נו",
        "כמ",
        "כנ",
        "המ",
        "הנ",
        "תי",
        "תמ",
        "תנ",
        "ית",
        "יות",
        "ייה",
        "יהמ",
        "יהנ",
        "יכמ",
        "ינו",
    }
)
#: On a head of three letters only these one-letter endings count: a final מ, נ or כ
#: after three letters is as often another word (שלו, שלום) as an ending.
_HE_SHORT_ENDINGS = frozenset({"ו", "ה", "י", "ת"})
_FINALS = str.maketrans("ךםןףץ", "כמנפצ")


def _an_ending(rest: str, head: str) -> bool:
    """Whether what follows the headword in a word of the definition is an ending."""
    if len(rest) == 1 and len(head) == 3:
        return rest in _HE_SHORT_ENDINGS
    return rest in _HE_ENDINGS


def _folded(letters: str) -> str:
    """Hebrew letters with their final forms written as the plain ones (עצם and עצמו)."""
    return letters.translate(_FINALS)


def _letters(text: str) -> str:
    """The Hebrew letters of a word alone, points and marks dropped."""
    return "".join(ch for ch in text if "\u05d0" <= ch <= "\u05ea")


def _base(code: str) -> str:
    return str(code or "").split("-")[0].strip().lower()


def _same(source_language: str, target_language: str) -> bool:
    return bool(_base(source_language)) and _base(source_language) == _base(target_language)


#: The Hebrew points and accents, U+0591 to U+05C7 less the letters' own punctuation
#: (maqaf, paseq, sof pasuq, nun hafukha, which a definition may write).
_POINTS = {chr(c) for c in range(0x0591, 0x05C8)} - {"\u05be", "\u05c0", "\u05c3", "\u05c6"}


def unpointed(text: str) -> str:
    """A Hebrew definition with any nikkud the model wrote anyway taken off."""
    return "".join(ch for ch in text if ch not in _POINTS)


def filed_as(batch: list[str]) -> dict[str, str]:
    """What a returned form is filed under: itself, or — where the model was asked for
    `משנה (verb)` and handed back `משנה`, the one instruction it drops most — the marked
    form it was asked for. Only where that is unambiguous: a batch that asked for both
    the verb and the bare noun keeps the bare answer for the noun."""
    wanted = {form: form for form in batch}
    marked: dict[str, list[str]] = {}
    for form in batch:
        for mark in MARKS:
            if form.endswith(mark):
                marked.setdefault(form[: -len(mark)], []).append(form)
    for bare, forms in marked.items():
        # Two marked forms of one spelling (עם as preposition and as noun): a bare answer
        # could be either, so it is filed under neither.
        if len(forms) == 1:
            wanted.setdefault(bare, forms[0])
    return wanted


def answered_for(wanted: Mapping[str, str], returned: str) -> str | None:
    """The form a returned entry answers, from `filed_as`'s table: itself, or the bare
    form it was asked as where the model added a mark of its own (#538, 2026-11-18).

    The other way round from the dropped mark `filed_as` already catches: asked for עשה,
    the model answered `עשה (verb)`, because the prompt lists the marks. Seven of eleven
    common Hebrew words came back so in the in-language read, and each was paid for and
    then dropped, so a third of the read showed no meaning. Filed under the bare form
    only where the batch did not ask for that marked form itself."""
    asked = wanted.get(returned)
    if asked is not None:
        return asked
    for mark in MARKS:
        if returned.endswith(mark):
            bare = returned[: -len(mark)].strip()
            if wanted.get(bare) == bare:
                return bare
    return None


def entries_for(lemmas: list[str], contexts: Mapping[str, str] | None = None) -> str:
    """One entry per form, with the sentence it was met in where there is one.

    A gloss with no sentence behind it is a guess at which sense the reader needs — עם
    is "with" and "people", and a learner shown the wrong one is worse off than one
    shown neither. The sentence is what lets the model put the live sense first.
    """
    entries = []
    for lemma in lemmas:
        sentence = " ".join(((contexts or {}).get(lemma) or "").split())
        entries.append(f"form: {lemma}" + (f"\nin: {sentence}" if sentence else ""))
    return "\n\n".join(entries)


class AnthropicGlosses:
    """Glosses from the same provider that does translation."""

    def __init__(self, model: str | None = None, *, batch_size: int = BATCH_SIZE) -> None:
        from ..translate.anthropic_provider import DEFAULT_MODEL, AnthropicProvider

        self._provider = AnthropicProvider(model or DEFAULT_MODEL)
        self.model = self._provider.model
        self.batch_size = batch_size

    @property
    def name(self) -> str:
        return gloss_provider_name(self.model)

    def available(self) -> tuple[bool, str]:
        return self._provider.available()

    def gloss(
        self,
        lemmas: list[str],
        source_language: str,
        target_language: str,
        on_progress: Progress | None = None,
        contexts: Mapping[str, str] | None = None,
    ) -> dict[str, Sense]:
        import anthropic

        from ..translate.anthropic_provider import output_config

        system = system_for(source_language, target_language)
        # A definition in Hebrew is kept unpointed (Decision 3 on #538); the citation and
        # the plural are a form to keep and stay as written.
        bare = _same(source_language, target_language) and _base(source_language) == "he"
        out: dict[str, Sense] = {}

        def ask(batch: list[str]) -> Any:
            """One request, and its parsed answer; raises on an answer that is not JSON."""
            try:
                response = self._provider.client().messages.parse(
                    model=self.model,
                    max_tokens=8000,
                    system=system,
                    messages=[{"role": "user", "content": entries_for(batch, contexts)}],
                    output_format=_Batch,
                    **output_config(self.model, "low"),
                )
            except anthropic.APIStatusError as exc:
                raise ProviderError(
                    f"Anthropic API error {exc.status_code} while glossing.", exc.message
                ) from exc
            # Word meanings are a real share of a build — measured, about half of it
            # before glossing became on-demand — so they are counted like everything
            # else rather than treated as incidental.
            self._provider.spent.add(
                self.model or "",
                int(getattr(response.usage, "input_tokens", 0) or 0),
                int(getattr(response.usage, "output_tokens", 0) or 0),
            )
            return response.parsed_output

        def answered(batch: list[str], tries: int = 2) -> list[tuple[list[str], Any]]:
            """Each part of the batch with its answer, the unanswerable left out.

            An answer that is not valid JSON — cut off mid-string, 189 characters in,
            with 8,000 tokens allowed (the box, 2026-09-28) — used to raise out of
            `messages.parse` and end the whole rebuild, every text after it unbuilt.
            Now it is asked again, then in halves, the way the translator answers a
            refused batch; a single word that still comes back broken is skipped, and
            its meaning is bought on demand like any word never glossed.
            """
            for _ in range(tries):
                try:
                    return [(batch, ask(batch))]
                except ValidationError:
                    continue
            if len(batch) == 1:
                return []
            half = len(batch) // 2
            return answered(batch[:half], 1) + answered(batch[half:], 1)

        for start in range(0, len(lemmas), self.batch_size):
            batch = lemmas[start : start + self.batch_size]
            for part, parsed in answered(batch):
                if isinstance(parsed, _Batch):
                    wanted = filed_as(part)
                    for entry in parsed.entries:
                        returned = entry.lemma.strip()
                        asked = answered_for(wanted, returned)
                        said = entry.gloss.strip()
                        if bare:
                            said = unpointed(said).strip()
                        # A form filed by taking off a mark the model added is a fallback:
                        # it never overwrites an answer already filed, and an exact answer
                        # arriving after it replaces it (qa on targum#1325).
                        if asked and asked in out and returned not in wanted:
                            continue
                        # A definition that writes the word itself explains nothing; the
                        # card keeps the meaning in the reader's language (#538).
                        if (
                            asked
                            and said
                            and _same(source_language, target_language)
                            and names_itself(asked, said, source_language)
                        ):
                            continue
                        if asked and said:
                            out[asked] = Sense(
                                said,
                                entry.part_of_speech.strip(),
                                entry.citation.strip(),
                                entry.plural.strip(),
                            )
            if on_progress:
                on_progress(len(batch))
        return out


#: Word classes a hand-written dictionary entry reads as a gloss for. Deliberately not
#: the closed classes: Strong's is at its best on a noun and its worst on a particle,
#: where the entry is the list of words the King James translators reached for rather
#: than a definition — `דִּי` occurs 344 times in Daniel and its entry is a paragraph.
#: A reader tapping one of those already learns what it is from the grammar line, and a
#: thicket of renderings under it would be noise where the card is meant to be an answer.
#: Decided 2026-09-05; widen it once readers have said what they are missing.
CONTENT_WORDS = frozenset({"NOUN", "VERB", "ADJ", "ADV"})

#: How the tagging's part of speech is said in a glossary, matching what the provider
#: already writes there.
_SAID_AS = {"NOUN": "noun", "VERB": "verb", "ADJ": "adjective", "ADV": "adverb"}


def from_the_tagging(annotation: Annotation) -> dict[str, Sense]:
    """Meanings the hand tagging already knows, for nothing.

    Every word of the Hebrew Bible carries the number of its lexeme, and the lexicon
    those numbers index carries a definition. So for a scripture text the meaning of a
    content word is a lookup rather than a purchase — exact, because a number is not a
    spelling: `בַּיִת` is three entries under one pointed form and the number says which
    (targum-internal#64).

    Self-gating on the data. Only the scripture path records a lexeme, so a modern text
    gets nothing here and cannot be handed a biblical sense for a word that has since
    changed its meaning.

    English only, because Strong's is. A Russian reader still buys their glossary.

    Measured over Daniel and Ezra, whose Aramaic had no meanings at all until it became
    readable: this carries them from 21% of words glossed to 72%, and every content word
    with a lexeme gets an entry.
    """
    found: dict[str, Sense] = {}
    for tokens in annotation.tokens.values():
        for token in tokens:
            key = token.glossed_as
            if key in found:
                continue
            if token.lexeme and token.lexeme.startswith(aramaic.HAND):
                # A word of a Targum the hand table answered, whatever it is: the table
                # holds particles and nouns alike and claims no part of speech for either.
                said = aramaic.sense(token.lexeme)
            elif token.pos in CONTENT_WORDS and token.lexeme:
                # Klein's brief gloss first (design.md §12, 2026-12-01), and Strong's
                # where Klein's entry cannot be named or the box has not fetched it yet.
                said = oshb.brief(token.lexeme) or oshb.sense(token.lexeme)
            else:
                # The closed class, written by hand because the lexicon is worst exactly
                # where a reader taps most. Asked for every word the lexicon is not asked
                # for, including the pronominal suffixes the tagging gives no number.
                said = closed.gloss_for(token.lexeme, key)
            if said:
                found[key] = Sense(gloss=said, part=_SAID_AS.get(token.pos or "", ""))
    return found


def from_klein(annotation: Annotation | None, entries: Mapping[str, str]) -> bool:
    """Whether a glossary shows at least one of Klein's brief glosses.

    What the reader's credit keys on: CC BY-NC asks for the naming where the work is used,
    and a glossary that bought or grounded every meaning it shows used none of it. So
    this asks the glossary, not the text: a content word whose entry is the brief gloss
    its number has.
    """
    if annotation is None or not entries:
        return False
    for tokens in annotation.tokens.values():
        for token in tokens:
            if token.pos not in CONTENT_WORDS or not token.lexeme:
                continue
            said = oshb.brief(token.lexeme)
            if said and entries.get(token.glossed_as) == said:
                return True
    return False


def unique_lemmas(
    annotation: Annotation, *, min_band: int = 1, only: Collection[str] | None = None
) -> list[str]:
    """Every distinct lemma worth glossing, rarest-first so a cut list keeps the useful end.

    `only` narrows it to a set of segments — the chapters a build is actually buying.
    Meanings are the expensive half of a build, and looking them up for a whole novel
    when one chapter of it was bought is how a long book came to cost more than the cap
    allowed and could never be opened at all.

    "Lemma" here is the form a meaning is filed under, which is the lemma except where
    two words share a spelling and the token says which — see `Token.glossed_as`. אֵלֶּה
    and אָלָה are one lemma and two entries, because they are two words.
    """
    best: dict[str, int] = {}
    for segment_id, tokens in annotation.tokens.items():
        if only is not None and segment_id not in only:
            continue
        for token in tokens:
            if is_named(token.entity):
                # A person or a place the NER named is labelled on the card, not glossed
                # (targum-internal#149). The same spelling met as a word is still looked
                # up from that occurrence: דוד the uncle is not David.
                continue
            # An unrated word is still a word worth looking up.
            if token.band >= min_band or (token.band == 0 and min_band <= 1):
                form = token.glossed_as
                best[form] = max(best.get(form, 0), token.band)
    return [lemma for lemma, _ in sorted(best.items(), key=lambda item: (-item[1], item[0]))]


def gloss_key(cache: Cache, lemma: str, source: str, target: str, provider: str) -> str:
    """One place the cache key is spelled, so pricing and paying cannot disagree."""
    return cache.key("gloss", lemma=lemma, source=source, target=target, provider=provider)


def unpaid(
    lemmas: Collection[str],
    source_language: str,
    target_language: str,
    provider: str,
    cache: Cache | None = None,
) -> list[str]:
    """The lemmas nobody has looked up yet.

    Glosses are cached per lemma across every text, so most of a second Hebrew book is
    already bought. An estimate that counts them anyway quotes a price for work that is
    about to be free, which is the difference between a book opening and a book being
    refused.
    """
    cache = cache or Cache()
    missing: list[str] = []
    for lemma in lemmas:
        stored = cache.get(
            "gloss", gloss_key(cache, lemma, source_language, target_language, provider)
        )
        if not (isinstance(stored, dict) and stored.get("gloss")):
            missing.append(lemma)
    return missing


def estimate(lemma_count: int, model: str) -> float:
    from ..translate.anthropic_provider import DEFAULT_MODEL, PRICES

    in_price, out_price = PRICES.get(model, PRICES[DEFAULT_MODEL])
    return (
        lemma_count * TOKENS_PER_LEMMA_IN * in_price
        + lemma_count * TOKENS_PER_LEMMA_OUT * out_price
    ) / 1_000_000


def one_word_estimate(source_language: str, target_language: str, model: str) -> float:
    """What one tapped word can cost, as the claim reserves it before the buy (targum#1335
    qa, David 2026-11-19: every paid `/gloss` buy through the rails). A single word's
    call is mostly its system prompt, so that is counted, at a token for every three
    characters, with the word, its sentence and a long answer beside it. A ceiling
    rather than a guess: the claim is settled to what was spent once the answer is in."""
    from ..translate.anthropic_provider import DEFAULT_MODEL, PRICES

    in_price, out_price = PRICES.get(model, PRICES[DEFAULT_MODEL])
    system = len(system_for(source_language, target_language)) // 3
    asked = system + TOKENS_PER_LEMMA_IN + 200
    answered = TOKENS_PER_LEMMA_OUT * 4
    return (asked * in_price + answered * out_price) / 1_000_000


def would_buy(
    lemma: str,
    source_language: str,
    target_language: str,
    provider: str,
    context: str = "",
    cache: Cache | None = None,
) -> bool:
    """Whether `gloss_one` would ask the model about this word now, read off the cache
    alone: nothing held, or held bare and a sentence has come. A meaning in the language
    itself that was asked for and could not be given (`NO_MEANING`) is not asked again.
    The serve side claims against the rails only where this is true, so a cached tap
    makes no job row. Never spends."""
    cache = cache or Cache()
    stored = cache.get("gloss", gloss_key(cache, lemma, source_language, target_language, provider))
    if isinstance(stored, dict) and stored.get("gloss"):
        return bool(context) and not bool(stored.get("grounded"))
    if (
        _same(source_language, target_language)
        and isinstance(stored, dict)
        and stored.get(NO_MEANING)
        and (stored.get("grounded") or not context)
    ):
        return False
    return True


def cached_gloss(
    lemma: str,
    source_language: str,
    target_language: str,
    provider: str,
    cache: Cache | None = None,
) -> Sense | None:
    """The sense already held for a word, or None. Never spends.

    A function word written by hand is held already, ahead of the cache
    (targum-internal#712), so every reader of a held meaning — Your Progress, the
    commonest words, the words to learn first, a conversation's lines — says what the
    reader's glossary says, never the one sentence a meaning was grounded on."""
    written = closed.function_gloss(source_language, lemma, target_language)
    if written:
        return Sense(written, "", grounded=True)
    cache = cache or Cache()
    stored = cache.get("gloss", gloss_key(cache, lemma, source_language, target_language, provider))
    if isinstance(stored, dict) and stored.get("gloss"):
        return _sense_of(stored)
    return None


def _sense_of(stored: dict[str, Any]) -> Sense:
    return Sense(
        str(stored["gloss"]),
        str(stored.get("part_of_speech", "")),
        str(stored.get("citation", "")),
        str(stored.get("plural", "")),
        bool(stored.get("grounded", False)),
    )


def _record(sense: Sense, *, grounded: bool) -> dict[str, Any]:
    """What is written to the cache for one sense — one place, so a sense bought by the
    build and one bought at a tap are read back by the same code."""
    return {
        "gloss": sense.gloss,
        "part_of_speech": sense.part,
        "citation": sense.citation,
        "plural": sense.plural,
        "grounded": grounded,
    }


class _Held:
    """A provider that only ever answers from the cache, for filling without buying."""

    def __init__(self, model: str = GLOSS_MODEL) -> None:
        self.name = gloss_provider_name(model)

    def gloss(self, *args: Any, **kwargs: Any) -> dict[str, Sense]:
        raise TargumError("Nothing is bought here.")


#: The provider a glossary names when its every meaning is the edition's own or a hand
#: table's, never bought and never taken from the cache (targum-internal#775): the daf.
EDITION = "edition/steinsaltz-1"


def edition_glossary(
    annotation: Annotation, target_language: str, given: Mapping[str, str]
) -> Glossary:
    """A glossary of what the text's own edition and targum's hand tables say, and
    nothing else: no cache, no purchase (David, 2026-12-01, targum-internal#775: "No model
    writes meanings"). `given` is the edition's meaning for each glossary key, Steinsaltz's
    bold spans on the daf (`annotate.talmud_meanings`). A hand table answers first, because
    it was written for the word rather than read off one sentence."""
    entries: dict[str, str] = {}
    parts: dict[str, str] = {}
    tagged = from_the_tagging(annotation) if target_language == "en" else {}
    for lemma in unique_lemmas(annotation):
        written = closed.function_gloss(annotation.language, lemma, target_language)
        if written:
            entries[lemma] = written
            parts[lemma] = ""
        elif lemma in tagged:
            entries[lemma] = tagged[lemma].gloss
            parts[lemma] = tagged[lemma].part
        elif lemma in given and target_language == "en":
            entries[lemma] = given[lemma]
            parts[lemma] = ""
    return Glossary(
        source_language=annotation.language,
        target_language=target_language,
        provider=EDITION,
        entries=entries,
        parts_of_speech=parts,
    )


def fill_from_cache(
    annotation: Annotation,
    glossaries: dict[str, Glossary],
    targets: Collection[str],
    cache: Cache | None = None,
    provider: GlossProvider | None = None,
) -> dict[str, Glossary]:
    """Every glossary this text can have for free: what it has, plus whatever the cache
    holds for its words in each language somebody reads. Returns only the ones that
    changed, so a rebuild writes nothing where nothing changed.

    A lemma the glossary already has is taken from the cache too where the two differ:
    the cache is the later word, because a reader met the word in a sentence and the
    sense was bought again with that sentence in hand, and the file should catch up.

    `provider`, given, buys what the cache lacks as well. Free is the default because a
    rebuild is; but a word can come to be filed under a key nobody has bought yet — the
    pointed headwords of `oshb/2` reached the box with 92 of 200 rows of Judges empty —
    and a shelf full of "look it up" buttons on everyday words is not a state a rebuild
    should leave a reader in. Bought bare, the way a build buys them, so the first tap
    grounds each one.
    """
    cache = cache or Cache()
    grown: dict[str, Glossary] = {}
    for target in sorted(set(targets) | set(glossaries)):
        have_now = glossaries.get(target)
        if have_now is not None and have_now.provider == EDITION:
            # The daf's meanings are its edition's and the hand tables' alone: nothing
            # bought or cached is added to them, by a rebuild or anything else.
            continue
        if any(g.provider == EDITION for g in glossaries.values()):
            continue
        if provider is None:
            held, _ = build_glossary(annotation, target, _Held(), cache=cache, buy=False)
        else:
            held, _ = build_glossary(annotation, target, provider, cache=cache)
        have = glossaries.get(target)
        entries = dict(have.entries) if have else {}
        parts = dict(have.parts_of_speech) if have else {}
        citations = dict(have.citations) if have else {}
        plurals = dict(have.plurals) if have else {}
        new = {lemma: gloss for lemma, gloss in held.entries.items() if entries.get(lemma) != gloss}
        if not new:
            continue
        entries |= new
        parts |= {lemma: held.parts_of_speech.get(lemma, "") for lemma in new}
        citations |= {lemma: held.citations[lemma] for lemma in new if lemma in held.citations}
        plurals |= {lemma: held.plurals[lemma] for lemma in new if lemma in held.plurals}
        grown[target] = Glossary(
            source_language=annotation.language,
            target_language=target,
            provider=have.provider if have else held.provider,
            entries=entries,
            parts_of_speech=parts,
            citations=citations,
            plurals=plurals,
        )
    return grown


#: The cache's mark for a meaning in the language itself that was asked for and could not
#: be given (qa on targum#1328). Its record has an empty `gloss`, so nothing shows it.
NO_MEANING = "no_meaning"


def gloss_one(
    lemma: str,
    source_language: str,
    target_language: str,
    provider: GlossProvider,
    *,
    cache: Cache | None = None,
    context: str = "",
    on_grounded: Grounded | None = None,
) -> Sense | None:
    """One word, looked up because someone asked for it.

    The whole-text pass is the expensive half of a build and most of what it buys is
    never read: you look up the handful of words you actually stumble on. This is that
    handful, one at a time, through the same cache — so a word looked up while reading
    one article is free in the next.

    `context` is the sentence it was tapped in. The answer is still filed under the
    lemma alone — the cache is what makes the second book cheap, and a key that carried
    the sentence would make every word cost again in every text — so the sentence
    decides which sense comes first, and the other common sense rides after it for
    whoever meets the word elsewhere.

    A sense held without a sentence behind it is bought once more the first time a
    sentence arrives, and never after: the catalogue's lemmas were all bought bare, and
    this is how each one gets its sentence — the sentence a reader was actually in,
    at the moment they asked, for the price of one lookup. Re-buying all of them at
    once would cost the same per word and guess the sentence.
    """
    cache = cache or Cache()
    key = cache.key(
        "gloss",
        lemma=lemma,
        source=source_language,
        target=target_language,
        provider=provider.name,
    )
    stored = cache.get("gloss", key)
    held = _sense_of(stored) if isinstance(stored, dict) and stored.get("gloss") else None
    if held is not None and (held.grounded or not context):
        return held
    itself = _same(source_language, target_language)
    # Asked already, and no meaning came back that could be shown (qa on targum#1328):
    # answered as nothing, never asked again, so a word the model cannot define in its
    # own language costs once and not on every tap. Bare, it is asked once more with a
    # sentence, as a bare sense is grounded.
    if (
        itself
        and held is None
        and isinstance(stored, dict)
        and stored.get(NO_MEANING)
        and (stored.get("grounded") or not context)
    ):
        return None

    try:
        if context:
            fresh = provider.gloss(
                [lemma], source_language, target_language, None, contexts={lemma: context}
            )
        else:
            fresh = provider.gloss([lemma], source_language, target_language, None)
    except TargumError:
        # A word that already has a meaning does not lose it because grounding it
        # failed just now; the next sentence will try again. A word with nothing is
        # a failure the reader has to be told about.
        if held is not None:
            return held
        raise
    found = fresh.get(lemma)
    if not found:
        if itself and held is None:
            # The model left it empty, or `names_itself` dropped what it wrote: kept as
            # "asked, no meaning", which no reader of the cache shows (each wants a
            # `gloss`), so the card keeps the meaning in the reader's language.
            cache.put("gloss", key, {"gloss": "", NO_MEANING: True, "grounded": bool(context)})
        return held
    sense = Sense(*found)._replace(grounded=bool(context))
    cache.put("gloss", key, _record(sense, grounded=sense.grounded))
    # A grounding is a judgement with a sentence behind it, and the store keeps those
    # (targum-internal#164): what stood bare, what stands grounded, and the line.
    if context and on_grounded is not None:
        on_grounded(held, sense, context)
    return sense


#: What a grounding tells whoever asked to be told: the sense that stood before, if one
#: did, the sense that stands now, and the sentence that decided it.
Grounded = Callable[[Sense | None, Sense, str], None]


def _held(cache: Cache, key: str) -> Sense | None:
    stored = cache.get("gloss", key)
    return _sense_of(stored) if isinstance(stored, dict) and stored.get("gloss") else None


def forget_gloss(
    lemma: str,
    source_language: str,
    target_language: str,
    provider_name: str,
    *,
    cache: Cache | None = None,
) -> Sense | None:
    """The author's hand on a wrong gloss: take it out, so the next look-up buys it
    again. Returns what stood, for the record. Deleting the cache file by hand was how
    this was done until 2026-09-07, and it left no trace of the decision."""
    cache = cache or Cache()
    key = cache.key(
        "gloss",
        lemma=lemma,
        source=source_language,
        target=target_language,
        provider=provider_name,
    )
    held = _held(cache, key)
    cache.drop("gloss", key)
    return held


def set_gloss(
    lemma: str,
    source_language: str,
    target_language: str,
    provider_name: str,
    sense: Sense,
    *,
    cache: Cache | None = None,
) -> Sense | None:
    """The author's hand on a gloss: this is what the word means, and it stands for
    good — written grounded, so no sentence buys it again. Returns what stood."""
    cache = cache or Cache()
    key = cache.key(
        "gloss",
        lemma=lemma,
        source=source_language,
        target=target_language,
        provider=provider_name,
    )
    held = _held(cache, key)
    cache.put("gloss", key, _record(sense, grounded=True))
    return held


def build_glossary(
    annotation: Annotation,
    target_language: str,
    provider: GlossProvider,
    *,
    min_band: int = 1,
    only: Collection[str] | None = None,
    cache: Cache | None = None,
    on_progress: Progress | None = None,
    on_batch: Callable[[Glossary], None] | None = None,
    buy: bool = True,
) -> tuple[Glossary, int]:
    """Returns the glossary and how many lemmas had to be paid for.

    `buy=False` hands over what the cache already holds and buys nothing: the count
    that comes back is then what it *would* have cost, in lemmas.

    `on_batch` is handed the glossary so far after every batch that is paid for. The
    reader opens before any of this has run and polls for the file, so writing it once
    at the end meant every word showed a blank card for as long as the whole run took.
    """
    cache = cache or Cache()
    if _same(annotation.language, target_language):
        # Meanings in the language itself are bought a tap at a time and never by a build,
        # a rebuild or a pass over the catalogue (design.md §12, 2026-11-14, #538).
        buy = False
    wanted = unique_lemmas(annotation, min_band=min_band, only=only)

    entries: dict[str, str] = {}
    parts: dict[str, str] = {}
    citations: dict[str, str] = {}
    plurals: dict[str, str] = {}

    def keep(lemma: str, sense: Sense) -> None:
        entries[lemma] = sense.gloss
        parts[lemma] = sense.part
        # Only where there is something to say: most words have neither, and a
        # glossary of thirty thousand lemmas must not carry that many empty strings.
        if sense.citation:
            citations[lemma] = sense.citation
        if sense.plural:
            plurals[lemma] = sense.plural

    # What the tagging knows, which is free and needs no cache. Consulted after the
    # cache and before the provider: a sense somebody bought was bought with a sentence
    # in hand and is the better answer, and a sense the lexicon holds is better than
    # paying for one it would have agreed with.
    free = from_the_tagging(annotation) if target_language == "en" else {}

    missing: list[str] = []
    for lemma in wanted:
        # A function word written by hand, ahead of anything bought: its senses are the
        # constructions it builds, and the one sentence its meaning was bought or grounded
        # on decided it for every text (targum-internal#712: every как "however").
        written = closed.function_gloss(annotation.language, lemma, target_language)
        if written:
            keep(lemma, Sense(gloss=written, part=""))
            continue
        key = gloss_key(cache, lemma, annotation.language, target_language, provider.name)
        stored = cache.get("gloss", key)
        if isinstance(stored, dict) and stored.get("gloss"):
            keep(lemma, _sense_of(stored))
        elif lemma in free:
            keep(lemma, free[lemma])
        else:
            missing.append(lemma)

    def assembled() -> Glossary:
        return Glossary(
            source_language=annotation.language,
            target_language=target_language,
            provider=provider.name,
            entries=dict(entries),
            parts_of_speech=dict(parts),
            citations=dict(citations),
            plurals=dict(plurals),
        )

    # Handed over a batch at a time rather than all at once, so a partial glossary can
    # be published while the rest is still being looked up. The provider batches
    # internally too; asking for one batch at a time makes each call one request.
    if not buy:
        return assembled(), len(missing)

    size = max(1, int(getattr(provider, "batch_size", 0)) or len(missing) or 1)
    for start in range(0, len(missing), size):
        chunk = missing[start : start + size]
        fresh = provider.gloss(chunk, annotation.language, target_language, on_progress)
        for lemma, found in fresh.items():
            # `Sense(*found)` reads a bare (gloss, part) pair as readily as a full
            # sense, so a provider that says less still fits.
            sense = Sense(*found)
            keep(lemma, sense)
            # Bought bare — the whole text at once, no sentence per word — so it
            # says so, and the first reader to meet the word in a sentence grounds it.
            cache.put(
                "gloss",
                gloss_key(cache, lemma, annotation.language, target_language, provider.name),
                _record(sense, grounded=False),
            )
        if on_batch:
            on_batch(assembled())

    return assembled(), len(missing)
