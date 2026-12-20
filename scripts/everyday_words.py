"""Hebrew's everyday words: the household and errand words a frequency count misses
(targum-internal#784).

`common_lemmas.json` ranks lemmas by how often running text uses them, so a word every
adult knows and few texts use (fridge, sink, toothbrush, laundry) sits far down the list
or off it. Italian's Nuovo Vocabolario di Base keeps a layer of these "high availability"
words for that reason; Hebrew has no published one. This builds one by asking the model,
domain by domain, in rounds that see the words so far, and checks it against DICTA and
the commonest-words table. Four steps, each resumable:

    op run --env-file op.env -- .venv/bin/python scripts/everyday_words.py ask
    .venv/bin/python scripts/everyday_words.py lemmatize
    .venv/bin/python scripts/everyday_words.py report     # counts, and a sample to check
    .venv/bin/python scripts/everyday_words.py pack       # into ~/.targum/everyday.json

`ask` is the only step that spends. Every answer is written to `answers.jsonl` as it is
bought, before anything parses it, with its cost; a run that stops resumes at the next
domain and round, and refuses to start a call once `CAP_USD` is spent. Everything stays
outside the repository and the wheel: the steps work in `--into` (default
`~/.targum/everyday`), and `pack` writes the file `targum.everyday` reads, which is copied
to the box beside the Tatoeba pool (`/etc/targum/everyday.json`).

`pack` keeps the model's own word, never DICTA's lemma for it: the claim panel shows and
saves word forms, and a lemma can be a slip (אבזם, a buckle, came back as מיזם). DICTA's
part is the filter: a word it could not parse, a name or a function word is left out.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

MODEL = "claude-sonnet-5-5"
CAP_USD = 5.0
#: Rounds per domain: the second sees the first's words and fills the gaps.
ROUNDS = 2
PER_ROUND = 80
SAMPLE = 100

DOMAINS = (
    "kitchen and cooking",
    "food and drink",
    "bathroom and hygiene",
    "bedroom and sleep",
    "living room, furniture and the home",
    "cleaning and laundry",
    "clothes and shoes",
    "the body and health",
    "shopping, money and errands",
    "transport and the street",
    "school and children",
    "the office and paperwork",
    "weather and seasons",
    "family and people",
    "tools, repairs and the yard",
)

INSTRUCTIONS = (
    "List Hebrew words an adult native speaker in Israel uses at home and in everyday "
    "errands, in this domain: {domain}. Common, concrete, everyday words that a learner "
    "might not meet in books or the news: objects, actions, places, substances. Nouns, "
    "verbs and adjectives. Give each in its dictionary form, unpointed: a noun in the "
    "singular without the article, a verb in the past third person masculine singular. "
    "No names, no brands, no slang, no phrases of more than one word. Give up to {count} "
    "words that are not already in this list: {already}. Answer with a JSON array of "
    "strings and nothing else."
)

HEBREW_WORD = re.compile(r"^[א-ת\"'״׳]+$")


def into_default() -> Path:
    return Path.home() / ".targum" / "everyday"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def append(path: Path, row: dict[str, Any]) -> None:
    """One row, flushed and synced, so a stop loses no answer already bought."""
    import os

    with path.open("a", encoding="utf-8") as out:
        out.write(json.dumps(row, ensure_ascii=False) + "\n")
        out.flush()
        os.fsync(out.fileno())


def words_in(text: str) -> list[str]:
    """The Hebrew words in one answer: a JSON array where the model kept to it, and any
    Hebrew word on a line of its own where it did not."""
    found: list[str] = []
    try:
        start, end = text.index("["), text.rindex("]") + 1
        parsed = json.loads(text[start:end])
        found = [str(one).strip() for one in parsed if isinstance(one, str)]
    except ValueError:
        found = [line.strip(" -•,\"'") for line in text.splitlines()]
    return [word for word in found if HEBREW_WORD.match(word)]


def spent(rows: list[dict[str, Any]]) -> float:
    return sum(float(row.get("usd") or 0) for row in rows)


def cost(input_tokens: int, output_tokens: int) -> float:
    from targum.topics import PRICES

    inward, outward = PRICES[MODEL]
    return (input_tokens * inward + output_tokens * outward) / 1_000_000


Asker = Callable[[str], tuple[str, int, int]]


def model_asker() -> Asker:
    import anthropic

    client = anthropic.Anthropic()

    def ask(prompt: str) -> tuple[str, int, int]:
        reply = client.messages.create(
            model=MODEL, max_tokens=4000, messages=[{"role": "user", "content": prompt}]
        )
        text = "".join(getattr(part, "text", "") for part in reply.content)
        return text, reply.usage.input_tokens, reply.usage.output_tokens

    return ask


def ask_all(into: Path, ask: Asker, cap: float = CAP_USD) -> int:
    """Every domain, `ROUNDS` rounds each, skipping what `answers.jsonl` already holds.
    Returns how many calls it made. Stops before a call once `cap` is spent."""
    path = into / "answers.jsonl"
    rows = read_jsonl(path)
    done = {(row["domain"], row["round"]) for row in rows}
    made = 0
    for domain in DOMAINS:
        for round_ in range(1, ROUNDS + 1):
            if (domain, round_) in done:
                continue
            if spent(rows) >= cap:
                print(f"stopped at the ${cap:.2f} cap, ${spent(rows):.2f} spent", file=sys.stderr)
                return made
            already = sorted({w for row in rows if row["domain"] == domain for w in row["words"]})
            prompt = INSTRUCTIONS.format(
                domain=domain, count=PER_ROUND, already=", ".join(already) or "(none yet)"
            )
            text, inward, outward = ask(prompt)
            row = {
                "domain": domain,
                "round": round_,
                "raw": text,
                "words": words_in(text),
                "usd": round(cost(inward, outward), 5),
            }
            append(path, row)
            rows.append(row)
            made += 1
            print(f"{domain} {round_}: {len(row['words'])} words, ${spent(rows):.2f} so far")
    return made


def lemmatize_all(into: Path) -> int:
    """Each distinct word through DICTA, one word to a segment. Keeps the lemma and its
    part of speech; a word DICTA gives no lemma, or reads as a name, is dropped."""
    from targum.annotate import lemma
    from targum.models import Segment

    words = sorted({w for row in read_jsonl(into / "answers.jsonl") for w in row["words"]})
    path = into / "lemmas.jsonl"
    have = {row["word"] for row in read_jsonl(path)}
    todo = [word for word in words if word not in have]
    reader = lemma.for_source("everyday")
    for start in range(0, len(todo), 50):
        batch = todo[start : start + 50]
        segments = [
            Segment(id=f"s{n}", block_id="everyday", block_index=0, index=n, text=word)
            for n, word in enumerate(batch)
        ]
        read = reader.lemmas(segments, "he")
        for n, word in enumerate(batch):
            tokens = read.get(f"s{n}", [])
            first = tokens[0] if len(tokens) == 1 else None
            append(
                path,
                {
                    "word": word,
                    "lemma": first.lemma if first is not None else "",
                    "pos": (first.pos or "") if first is not None else "",
                },
            )
    return len(todo)


def kept(into: Path) -> list[dict[str, str]]:
    """The list as it ships: one row per lemma, names and unparsed words out."""
    from targum.annotate.base import NOT_VOCABULARY

    out: dict[str, dict[str, str]] = {}
    for row in read_jsonl(into / "lemmas.jsonl"):
        if row["lemma"] and row["pos"] not in NOT_VOCABULARY and row["pos"] != "PROPN":
            out.setdefault(row["lemma"], {"lemma": row["lemma"], "word": row["word"]})
    return sorted(out.values(), key=lambda row: row["lemma"])


def report(into: Path) -> dict[str, Any]:
    from targum import level

    rows = kept(into)
    common = [row for row in rows if level.is_common(row["lemma"], "", "he")]
    deeper = [row for row in rows if level.is_deeper(row["lemma"], "", "he")]
    beyond = len(rows) - len(common) - len(deeper)
    sample = random.Random(784).sample(rows, min(SAMPLE, len(rows)))
    (into / "sample.txt").write_text(
        "\n".join(f"{row['lemma']}\t{row['word']}" for row in sample) + "\n", encoding="utf-8"
    )
    said = {
        "lemmas": len(rows),
        "in_top_5000": len(common),
        "in_5001_to_10000": len(deeper),
        "past_10000": beyond,
        "spent_usd": round(spent(read_jsonl(into / "answers.jsonl")), 2),
        "sample": str(into / "sample.txt"),
    }
    print(json.dumps(said, ensure_ascii=False, indent=2))
    return said


def pack(into: Path, out: Path) -> int:
    """Write the words the claim panel offers into `out`, commonest first by wordfreq so
    the first pages get the likeliest: `{"version": 1, "words": [...]}`."""
    from targum.chat.hebrew import claimable

    try:
        from wordfreq import zipf_frequency
    except ImportError:  # pragma: no cover - the difficulty extra is installed here

        def zipf_frequency(word: str, lang: str) -> float:
            return 0.0

    words = sorted(
        # A word wordfreq has never met is left out: the eight it caught on 2026-12-20
        # were verbs the model made up (הזדחץ, התחלד, התפרקד), and nobody read the list
        # before it shipped. A rare real word (גיהץ, התגרד) has been met, and stays.
        {
            row["word"]
            for row in kept(into)
            if claimable(row["word"], "he") and zipf_frequency(row["word"], "he") > 0
        },
        key=lambda word: (-zipf_frequency(word, "he"), word),
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps({"version": 1, "words": words}, ensure_ascii=False, indent=0) + "\n",
        encoding="utf-8",
    )
    return len(words)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("step", choices=("ask", "lemmatize", "report", "pack"))
    parser.add_argument("--into", type=Path, default=into_default())
    parser.add_argument("--cap", type=float, default=CAP_USD)
    parser.add_argument("--out", type=Path, default=Path.home() / ".targum" / "everyday.json")
    args = parser.parse_args(argv)
    args.into.mkdir(parents=True, exist_ok=True)
    if args.step == "ask":
        ask_all(args.into, model_asker(), args.cap)
    elif args.step == "lemmatize":
        print(f"{lemmatize_all(args.into)} words lemmatized")
    elif args.step == "report":
        report(args.into)
    else:
        print(f"{pack(args.into, args.out)} words packed into {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
