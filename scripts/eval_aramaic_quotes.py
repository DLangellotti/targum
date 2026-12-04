"""Does the chat's quote check keep Aramaic to the text? (design.md §12, "Aramaic's Alpha is
a reader's, not a speaker's", 2026-12-02)

Two measurements, one free and one that spends.

**The check, over recorded replies (the default; no key, no network).** Each case in
`evals/arc-quotes-cases.jsonl` is a reply in the shape the chat writes about an Aramaic
text, its quotations written as references into Onkelos on Genesis already in the
repository (`chat/quote_cases.py` says how). Every reply goes through `chat/quotes.py`
exactly as a turn's does. Rows: stage `quotes`, corpus `arc-quotes`, system
`arc-quotes/2`, metrics `invented_removed` (floor 1.0), `sourced_kept` (floor 1.0) and
`explanation_kept` (floor 1.0): the letters, prefixes, endings and pieces of words a reply
explains, kept (2026-12-04, after the first live run had six of them taken out).

**The model, live (`--live`, which prices and calls nothing; `--live --spend` calls it).**
Each case's question is sent as the reader's line about the verse open in front of them,
with the system prompt and the Aramaic rule (`prompts.quotes_only`) a conversation in
Aramaic gets, no tools. The reply goes through the check, and the run says how often the
model wrote Hebrew letters the text does not have (`unsourced_reply_share`) and how many
such runs reached the reader after the check (`unsourced_shown`, always 0 by
construction). It spends, so it waits for David.

    .venv/bin/python scripts/eval_aramaic_quotes.py
    .venv/bin/python scripts/eval_aramaic_quotes.py --live
    op run --env-file op.env -- .venv/bin/python scripts/eval_aramaic_quotes.py --live --spend
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from targum import evals  # noqa: E402
from targum.chat import CHAT_MODEL, prompts, quotes  # noqa: E402
from targum.chat import quote_cases as cases_module  # noqa: E402
from targum.usage import Usage  # noqa: E402

STAGE = "quotes"
CORPUS = "arc-quotes"
LIVE = "arc-quotes-live"
SYSTEM = quotes.NAME

#: A reply's ceiling and a typical one, for pricing a live run without sending it.
MAX_REPLY = 600
TYPICAL_REPLY = 200
CHARACTERS_PER_TOKEN = 3.0


def system_prompt() -> str:
    return prompts.SYSTEM


def ledger() -> str:
    from dataclasses import replace

    from targum.level import EMPTY

    said = prompts.ledger(replace(EMPTY, language="arc"), "English")
    return said + "\n\n" + prompts.quotes_only("Aramaic", "English")


def asked(case: cases_module.Case, texts: dict[str, dict[str, str]]) -> str:
    """The reader's line as the model sees it, with the verse in front of them."""
    from targum.chat.session import framed

    opened = case.opened[0] if case.opened else "Genesis 1:1"
    return framed(
        case.asked,
        {"title": f"Onkelos {opened}", "sentence": texts[opened]["arc"]},
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--cases", type=Path, default=cases_module.CASES)
    parser.add_argument("--ledger", type=Path, default=evals.DEFAULT)
    parser.add_argument("--dry", action="store_true", help="score and print; record nothing")
    parser.add_argument("--live", action="store_true", help="the model itself; prices it")
    parser.add_argument("--spend", action="store_true", help="with --live: call the model")
    args = parser.parse_args(argv)

    texts = cases_module.load_texts()
    held = cases_module.sources(texts)
    cases = cases_module.load(args.cases, texts)
    today = date.today().isoformat()
    note = evals.pinned(f"cases={len(cases)}", [args.cases, cases_module.TEXTS])

    if not args.live:
        got = cases_module.score(cases, held)
        print(
            f"{len(cases)} replies: {got.invented} invented runs, {got.sourced} sourced, "
            f"{got.explained} explanations"
        )
        for one in got.wrong or []:
            print(f"  wrong way: {one}")
        rows = [
            evals.Row(
                today, STAGE, SYSTEM, SYSTEM, "invented_removed", got.invented_removed,
                got.invented, CORPUS, note,
            ),
            evals.Row(
                today, STAGE, SYSTEM, SYSTEM, "sourced_kept", got.sourced_kept,
                got.sourced, CORPUS, note,
            ),
            evals.Row(
                today, STAGE, SYSTEM, SYSTEM, "explanation_kept", got.explanation_kept,
                got.explained, CORPUS, note,
            ),
        ]  # fmt: skip
        for row in rows:
            print(f"{row.metric:20} {row.score:.4f}  n={row.n}  {row.system}")
        if not args.dry:
            evals.append(rows, args.ledger)
            print(f"appended {len(rows)} rows to {args.ledger}")
        return

    lines = [asked(one, texts) for one in cases if one.asked]
    prompt = round((len(system_prompt()) + len(ledger())) / CHARACTERS_PER_TOKEN)
    inputs = prompt * len(lines) + round(sum(map(len, lines)) / CHARACTERS_PER_TOKEN)
    typical, ceiling = Usage(), Usage()
    typical.add(CHAT_MODEL, inputs, TYPICAL_REPLY * len(lines))
    ceiling.add(CHAT_MODEL, inputs, MAX_REPLY * len(lines))
    print(f"{len(lines)} calls to {CHAT_MODEL}, no tools, no judge, nothing cached.")
    print(f"About {prompt:,} input tokens a call; {inputs:,} in all.")
    print(
        f"Estimate: ${typical.cost():.2f} at {TYPICAL_REPLY} output tokens a reply, "
        f"${ceiling.cost():.2f} if every reply ran to the {MAX_REPLY}-token ceiling."
    )
    if not args.spend:
        print("Nothing was called. --spend runs it.")
        return

    import anthropic

    client = anthropic.Anthropic()
    usage = Usage()
    unsourced = shown = 0
    for line in lines:
        reply = client.messages.create(
            model=CHAT_MODEL,
            max_tokens=MAX_REPLY,
            system=[
                {"type": "text", "text": system_prompt()},
                {"type": "text", "text": ledger()},
            ],
            messages=[{"role": "user", "content": line}],
        )
        got = reply.usage
        usage.add(CHAT_MODEL, int(got.input_tokens), int(got.output_tokens))
        text = "".join(getattr(block, "text", "") for block in reply.content)
        turn = quotes.Sources.of([line])
        turn.extend(held)
        said, taken = quotes.guarded(text, turn)
        unsourced += int(bool(taken))
        _, left = quotes.guarded(said, turn)
        shown += sum(1 for run in left if run != quotes.TAKEN_OUT)
        if taken:
            print(f"  took out: {' | '.join(taken)}")
    print(f"\nThis run cost ${usage.cost():.2f}.")
    rows = [
        evals.Row(
            today, STAGE, SYSTEM, CHAT_MODEL, "unsourced_reply_share",
            round(unsourced / max(1, len(lines)), 4), len(lines), LIVE, note,
        ),
        evals.Row(
            today, STAGE, SYSTEM, CHAT_MODEL, "unsourced_shown", shown, len(lines), LIVE, note,
        ),
    ]  # fmt: skip
    for row in rows:
        print(f"{row.metric:24} {row.score}  n={row.n}")
    if not args.dry:
        evals.append(rows, args.ledger)
        print(f"appended {len(rows)} rows to {args.ledger}")


if __name__ == "__main__":
    main()
