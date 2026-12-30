"""Hebrew words heard right and spelled wrong, put right by what they sound like.

A transcriber writes what it hears, and Hebrew spells several sounds more than one way:
א and ע, ח and כ, כ and ק, ט and ת, ס and ש, and a ה or a ו or a י that is written but
not heard. So whisper-1 gave a reader "שהימין מאשן" for "the right smokes" (מעשן) and
"מה זה השנה" for "what the hatred is" (השנאה), on the same screen (2026-12-30). Each is
a word a learner looks up and finds the wrong meaning for, or none.

The model is asked which words are spelled wrong for what the sentence says, and gives
each as a number, the word and its spelling. It is not trusted to have changed only
that. A change is kept only where the two spellings sound alike: with the letters that
share a sound folded into one and the letters that may go unheard left out, they are the
same word (`sounds_alike`). Anything else, a word it would rather have heard or a
grammar it would rather have read, keeps the heard spelling. A word keeps its clock and
its place; nothing is added, removed, split or merged, so every span still holds.

Hebrew only, and only a hearing: a written track is a person's spelling, not a guess at
one, and it is never sent here.
"""

from __future__ import annotations

import os
import re
import unicodedata
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from ...usage import Usage
from ..models import Word
from .punctuate import _chunks

NAME = "respell/1"
MODEL = "claude-opus-5"
TIMEOUT = 120.0

#: How many requests one part runs at once.
WORKERS = 4

#: Tokens per Hebrew word sent, with its number, and the share of words that come back
#: changed, each change costing a line of about a dozen tokens. For the estimate, on the
#: high side: a 1,643-word talk (2026-12-30) sent 7.6 a word and came back with 994
#: tokens, $0.087 at claude-opus-5, under half a cent a minute.
TOKENS_PER_WORD_IN = 8.0
CHANGED_SHARE = 0.05
TOKENS_PER_CHANGE = 12.0

#: The letters a Hebrew speaker does not hear, or hears only as a vowel the spelling
#: may or may not write.
UNHEARD = frozenset("אעהוי")

#: Letters that sound alike, each to the one that stands for its group.
SAME_SOUND = {
    "ח": "כ",
    "ק": "כ",
    "ת": "ט",
    "ס": "ש",
}

#: Final forms, to the letter they end a word as.
FINALS = str.maketrans("ךםןףץ", "כמנפצ")

_HEBREW = re.compile(r"[א-ת]")
_LINE = re.compile(r"^\s*(\d+)\s+(\S+)\s+(\S+)\s*$")

ASK = """Below is a speech-to-text transcript in Hebrew. Each word has its number before it.

The transcriber heard the sounds right but often chose the wrong letters for them, because \
Hebrew writes the same sound more than one way: א and ע, ח and כ, כ and ק, ט and ת, ס and ש, \
and ה, ו, י or א written or left out where they are not heard. So "מאשן" is written where the \
speaker said "מעשן", and "השנה" where they said "השנאה".

Find every word whose spelling is wrong for what the speaker is saying, by the sentence \
around it. Change letters only: the corrected word must sound the same as the written one. \
Do not change a word to a different word, do not fix grammar, word order or a word that \
was misheard, and leave names and slang as they are. When a spelling could be right, leave it.

Answer with one line for each word you correct: its number, the word as written, and \
the corrected word, separated by spaces, like this:
17 מאשן מעשן

Answer with nothing else. If no word needs correcting, answer with nothing.

<transcript>
{text}
</transcript>"""

#: One request: the prompt in, and the answer with its input and output tokens out.
Ask = Callable[[str], tuple[str, int, int]]


def fold(word: str) -> str:
    """What a word sounds like, as far as its letters say: the Hebrew letters alone, with
    final forms as plain ones, unheard letters left out, and each sound to one letter."""
    letters = "".join(
        character for character in unicodedata.normalize("NFD", word) if _HEBREW.match(character)
    ).translate(FINALS)
    return "".join(SAME_SOUND.get(letter, letter) for letter in letters if letter not in UNHEARD)


def letters_of(word: str) -> str:
    return "".join(character for character in word if _HEBREW.match(character))


def sounds_alike(heard: str, written: str) -> bool:
    """Whether a correction changed spelling only: both Hebrew, different letters, and the
    same once each is folded to its sound. A word that folds to nothing — ה, או, אי —
    has no sound left to compare, and is never changed."""
    one, other = letters_of(heard), letters_of(written)
    if not one or not other or one == other:
        return False
    sound = fold(heard)
    return bool(sound) and sound == fold(written)


def respelled(heard: str, letters: str) -> str:
    """The heard token with its Hebrew letters replaced by `letters`, keeping whatever
    stood before and after them: a mark the transcriber gave, a bracket."""
    first = next((i for i, c in enumerate(heard) if _HEBREW.match(c)), None)
    if first is None:
        return heard
    last = max(i for i, c in enumerate(heard) if _HEBREW.match(c))
    return heard[:first] + letters + heard[last + 1 :]


def is_hebrew(language: str) -> bool:
    return language.split("-")[0].lower() in ("he", "iw", "heb")


class Respeller:
    name = NAME

    def __init__(self, model: str | None = None, ask: Ask | None = None) -> None:
        self.model = model or MODEL
        self.spent = Usage()
        self._ask = ask

    def available(self) -> tuple[bool, str]:
        if self._ask is not None:
            return True, self.model
        if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
            return True, self.model
        return False, "set ANTHROPIC_API_KEY in .env"

    def dollars_per_minute(self) -> float:
        """What a minute of Hebrew speech costs to check, on the high side."""
        from ...audio import SPEECH_WORDS_PER_MINUTE
        from ...translate.anthropic_provider import DEFAULT_MODEL, PRICES

        in_price, out_price = PRICES.get(self.model, PRICES[DEFAULT_MODEL])
        words = SPEECH_WORDS_PER_MINUTE
        sent = words * TOKENS_PER_WORD_IN * in_price
        back = words * CHANGED_SHARE * TOKENS_PER_CHANGE * out_price
        return (sent + back) / 1_000_000

    def fix(self, words: list[Word], language: str) -> list[Word]:
        """The same words, each kept where it was, with the spellings the model put right
        and that sound like what was heard. Not Hebrew, or nothing to check: as they came."""
        if not is_hebrew(language):
            return list(words)
        tokens = [(index, token) for index, word in enumerate(words) for token in word.text.split()]
        if not tokens:
            return list(words)
        chunks = _chunks(words, tokens)
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            answers = list(pool.map(lambda chunk: self._one(chunk, tokens), chunks))
        texts = [token for _, token in tokens]
        for (start, _), (changed, used) in zip(chunks, answers, strict=True):
            if used is not None:
                # Counted here rather than in the workers: `Usage` is not a lock.
                self.spent.add(self.model, *used)
            for offset, text in changed.items():
                texts[start + offset] = text
        joined: dict[int, list[str]] = {}
        for (index, _), text in zip(tokens, texts, strict=True):
            joined.setdefault(index, []).append(text)
        return [
            word.model_copy(update={"text": " ".join(joined[index])}) if index in joined else word
            for index, word in enumerate(words)
        ]

    def _one(
        self, chunk: tuple[int, int], tokens: list[tuple[int, str]]
    ) -> tuple[dict[int, str], tuple[int, int] | None]:
        start, end = chunk
        heard = [token for _, token in tokens[start:end]]
        prompt = ASK.format(text=" ".join(f"{n} {token}" for n, token in enumerate(heard, 1)))
        try:
            written, used_in, used_out = (self._ask or self._request)(prompt)
        except Exception as error:  # noqa: BLE001 - one stretch as heard, not a failed part
            import logging

            logging.getLogger(__name__).warning("spelling check skipped a stretch: %s", error)
            return {}, None
        return corrections(heard, written), (used_in, used_out)

    def _request(self, prompt: str) -> tuple[str, int, int]:
        import anthropic

        client = anthropic.Anthropic(timeout=TIMEOUT)
        answer = client.messages.create(
            model=self.model,
            max_tokens=4096,
            thinking={"type": "disabled"},
            messages=[{"role": "user", "content": prompt}],
        )
        written = "".join(str(getattr(block, "text", "")) for block in answer.content)
        usage = answer.usage
        return written, usage.input_tokens, usage.output_tokens


def corrections(heard: list[str], written: str) -> dict[int, str]:
    """Token offset to its corrected token, for each line of the answer that names a
    heard word by its number and its letters and respells it so it sounds the same."""
    changed: dict[int, str] = {}
    for line in written.splitlines():
        found = _LINE.match(line)
        if found is None:
            continue
        number, was, now = int(found.group(1)), found.group(2), found.group(3)
        if not 1 <= number <= len(heard):
            continue
        token = heard[number - 1]
        if letters_of(token) != letters_of(was) or not sounds_alike(token, now):
            continue
        changed[number - 1] = respelled(token, letters_of(now))
    return changed
