"""One turn of conversation: the reader says something, the model answers, in a stream.

The loop is written out rather than taken from the SDK's tool runner, for three reasons
that are each enough: every other model call in the codebase is a plain call and the
runner is beta; the runner returns quietly on `pause_turn`, which a server-side search
produces and which has to be resumed; and the consent seam needs to look at a pending
`tool_use` before it runs, which is cleaner in a loop we own.

A turn runs on a worker thread of its own, off the request that asked for it, so the
page can leave and come back — the same reason a build does. What the worker writes is
fed to whoever is listening through a `Feed`, and written to the store as it goes, so a
tab that reconnects and a restart that lost the feed both find the same answer.
"""

from __future__ import annotations

import json
import os
import queue
import threading
import time
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .. import level as level_module
from ..translate.prompts import language_name
from ..usage import Usage
from . import (
    CHAT_MODEL,
    CHAT_WORKERS,
    EFFORT,
    MAX_STEPS,
    MAX_TOKENS,
    TURN_DEADLINE_S,
    TURN_RESERVE,
    TURN_TOO_LONG,
    prompts,
)
from . import exemplars as exemplars_module
from . import hebrew as hebrew_module
from . import quotes as quotes_module
from . import sources as sources_module
from . import tools as tools_module
from .record import Recorder, changed_words, outside_share, rewritten

if TYPE_CHECKING:
    from ..accounts import Person, Store
    from ..serve import Library


class Feed:
    """What one turn has said so far, for anyone tailing it.

    Append-only, with a condition variable so a tail can wait rather than poll. Kept
    small: text deltas, a note per tool call, and one closing event. The store holds the
    durable copy; this is the live one.
    """

    def __init__(self) -> None:
        self.events: list[tuple[str, str]] = []
        self.closed = False
        self._cond = threading.Condition()

    def put(self, kind: str, payload: dict[str, Any] | str) -> None:
        data = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        with self._cond:
            self.events.append((kind, data))
            self._cond.notify_all()

    def close(self) -> None:
        with self._cond:
            self.closed = True
            self._cond.notify_all()

    def wait(self, after: int, timeout: float) -> tuple[list[tuple[int, str, str]], bool]:
        """Events past `after`, waiting up to `timeout` for one; and whether it is over."""
        with self._cond:
            if len(self.events) <= after and not self.closed:
                self._cond.wait(timeout)
            fresh = [(i, k, d) for i, (k, d) in enumerate(self.events) if i >= after]
            return fresh, self.closed

    def text(self) -> str:
        return "".join(data for kind, data in self.events if kind == "text")


#: What the API takes back for each kind of block it sent. The SDK's objects carry more —
#: `parsed_output` on a text block, `citations: None` — and a block replayed with a field
#: the API does not know is a 400 on the second turn of every conversation, which is
#: exactly how the first one was found.
_REPLAYABLE: dict[str, tuple[str, ...]] = {
    "text": ("type", "text", "citations"),
    "thinking": ("type", "thinking", "signature"),
    "redacted_thinking": ("type", "data"),
    "tool_use": ("type", "id", "name", "input"),
    "server_tool_use": ("type", "id", "name", "input"),
}


def replayable(blocks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Content blocks trimmed to what the API accepts back, and nothing set to null."""
    out: list[dict[str, Any]] = []
    for block in blocks:
        kind = str(block.get("type") or "")
        keep = _REPLAYABLE.get(kind)
        kept = {
            key: value
            for key, value in block.items()
            if value is not None and (keep is None or key in keep)
        }
        out.append(kept)
    return out


#: A byte-level tokenizer can emit a byte that is not a character, and the API hands it
#: back decoded as U+FFFD. It happens rarely and it happened in pointed Hebrew: one turn
#: on 2026-09-07 wrote מָסָךְ שֶ�ל, the shin dot dropped and a black diamond left in its
#: place. Nothing downstream survives it — the annotator lemmatised the word as `[unk]`
#: and banded it 6, so it entered the reader's ledger as a word nobody knows, and the
#: transcript would have carried the diamond into any targum built from the conversation.
#: The mark is dropped rather than guessed: `שֶל` is a real word missing a point, and
#: putting the point back would be inventing what the model did not write.
BROKEN = "�"


def written(text: str) -> str:
    """Model-written text, with what is not a character taken out."""
    return text.replace(BROKEN, "") if BROKEN in text else text


def _content(reply: Any) -> list[dict[str, Any]]:
    """A reply's content blocks as plain dicts, exactly as they must be replayed.

    Verbatim in what matters — tool-use blocks have to go back as they came, and a
    thinking block passed back changed is a 400 — and trimmed of what the SDK adds for
    its own use, which the API refuses.
    """
    dump = getattr(reply, "model_dump", None)
    if callable(dump):
        blocks = replayable([dict(block) for block in dump()["content"]])
    else:
        out: list[dict[str, Any]] = []
        for block in reply.content:
            out.append(dict(block) if isinstance(block, dict) else dict(vars(block)))
        blocks = replayable(out)
    for block in blocks:
        # Only a text block. A thinking block is signed and a tool-use block is replayed
        # as it came; neither is ours to touch.
        if block.get("type") == "text" and isinstance(block.get("text"), str):
            block["text"] = written(block["text"])
    return blocks


def _said(blocks: list[dict[str, Any]]) -> str:
    return "".join(str(block.get("text") or "") for block in blocks if block.get("type") == "text")


ClientFactory = Callable[[], Any]


class TurnTooLong(Exception):
    """A turn past its deadline (`TURN_DEADLINE_S`).

    Raised at the top of a step or while a reply streams, never between a tool call and
    its result: the transcript is replayed to the API on the next turn, and a `tool_use`
    kept without its `tool_result` would be a 400 on every turn after it.
    """


#: The one kind of cache breakpoint the API takes.
CACHED = {"type": "ephemeral"}


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The messages as sent, with a cache breakpoint on the last block of the last one
    (targum-internal#239): the API caches a prefix, and marking the end of the history
    is what lets the next turn read all of it back rather than pay for it again. A copy
    of that one message, never the stored one — the store holds the conversation as the
    API saw it, and a marker is not part of what was said."""
    if not messages:
        return messages
    last = dict(messages[-1])
    content = last.get("content")
    if isinstance(content, str):
        last["content"] = [{"type": "text", "text": content, "cache_control": CACHED}]
    elif isinstance(content, list) and content:
        blocks = [dict(block) for block in content]
        blocks[-1]["cache_control"] = CACHED
        last["content"] = blocks
    return [*messages[:-1], last]


def _answered_in(ctx: tools_module.Ctx) -> str:
    """The language a find-mode reply is written in, by the rule the `= ` lines follow.

    One rule rather than two: `hebrew.gloss_language` is what decides a conversation's
    glosses and a build's target, and a reader who gets Russian meanings and an English
    answer in the same thread is being told the product has not decided.
    """
    return language_name(ctx.language)


def run_turn(
    client: Any,
    ctx: tools_module.Ctx,
    history: list[dict[str, Any]],
    feed: Feed,
    keep: Callable[[str, list[dict[str, Any]], str], None],
    *,
    web_search: bool = False,
    contract: str = "",
    ledger: str = "",
    deadline_s: float = TURN_DEADLINE_S,
    quotes: quotes_module.Sources | None = None,
) -> Usage:
    """Answer the last user message in `history`, streaming into `feed`.

    `keep(role, content, said)` is called for every API message this turn produces, in
    order, so the store holds the conversation as the API will need to see it again.
    `contract` is a stable block added to the system prompt (the Hebrew mode's rules);
    `ledger` is the per-reader block, or the plain one where none is given. Returns
    what the turn cost. Raises `TurnTooLong` once `deadline_s` has passed.

    `quotes`, for a conversation in a language the chat only quotes (`stages.QUOTES_ONLY`),
    is what its replies may quote: every run of Hebrew letters the texts do not have is
    taken out of the reply as it streams and as it is kept (`chat/quotes.py`), and what
    targum's tools hand the model during the turn joins the texts it may quote.
    """
    usage = ctx.usage
    messages = list(history)
    stable = prompts.SYSTEM + ("\n\n" + contract if contract else "")
    ends = time.monotonic() + deadline_s
    # The tool calls the page has been told about already, as their blocks began.
    announced: set[str] = set()
    for _ in range(MAX_STEPS):
        if time.monotonic() > ends:
            raise TurnTooLong()
        try:
            reply = _stream_step(
                client,
                ctx,
                messages,
                feed,
                stable,
                ledger,
                web_search,
                ends,
                announced,
                quotes=quotes,
            )
        except TurnTooLong:
            raise
        except Exception as error:
            # A read that timed out because the turn had no time left is the deadline,
            # not a fault of the API's.
            if time.monotonic() > ends:
                raise TurnTooLong() from error
            raise
        _count(usage, reply)
        blocks = _checked(_content(reply), quotes, ctx.chat_id)
        # A search the API ran on the turn's behalf is billed per search, not per token,
        # so it is counted on its own axis and priced with the rest of the receipt.
        for block in blocks:
            if block.get("type") == "server_tool_use" and block.get("name") == "web_search":
                usage.add_search()
                _announce(feed, announced, block)
        messages.append({"role": "assistant", "content": blocks})
        keep("assistant", blocks, _said(blocks))
        stop = getattr(reply, "stop_reason", "end_turn")
        if stop == "pause_turn":
            # A server-side tool paused the turn; sending the same conversation back
            # resumes it. Nothing for us to run.
            continue
        if stop != "tool_use":
            break
        results: list[dict[str, Any]] = []
        for block in blocks:
            if block.get("type") != "tool_use":
                continue
            name = str(block.get("name") or "")
            _announce(feed, announced, block)
            text, failed = tools_module.run(name, dict(block.get("input") or {}), ctx)
            if quotes is not None and not failed:
                # A tool's answer is targum's own text, so a line it handed over may be
                # quoted back in the same turn.
                quotes.add_result(text)
            if name in ("quote_build", "quote_conversation") and not failed:
                # The page draws the card from the quote itself, not from what the
                # model says about it: the number of sentences, the hours, the button.
                quoted = json.loads(text).get("quote")
                if quoted:
                    feed.put("quote", quoted)
            if name == "quote_set" and not failed:
                # A set is drawn as a card of its own: its texts and their credits, and
                # its button to the page where it is confirmed (targum-internal#735). It
                # was a lone "See the set" link the model then called a card.
                drawn = _set_card(text)
                if drawn:
                    feed.put("set", drawn)
            if name == "search_sources" and not failed:
                # What the search turned up, for a page that draws the results itself
                # rather than reading them out of the model's prose (Add's description
                # box, targum-internal#253). Free by construction: nothing here has been
                # fetched, priced or claimed — a row is a title, a link and what the
                # feed's own hook says about it, and the price arrives only when the
                # reader chooses one and `/prepare` looks at it.
                #
                # Put on the feed and never returned to the model differently: the model
                # sees exactly what it always saw. This is the same rows, carried to the
                # page as well.
                found = _found_rows(text)
                if found:
                    feed.put("found", {"items": found})
            if name == "describe_source":
                # A film we could not fetch: the address is remembered by the page, so a
                # video the reader downloads and drops into the `+` still links home to
                # the post it came from (targum-internal#331). The link the reader gave,
                # not one the model wrote: `_builder` keeps it only in the host table's
                # own shape, and anything else reduces to "" there.
                refused = _refused_video(text, dict(block.get("input") or {}))
                if refused:
                    feed.put("refused", {"url": refused})
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": str(block.get("id") or ""),
                    "content": text,
                    "is_error": failed,
                }
            )
        # All of them in one message. Split across several, the model learns that
        # parallel calls do not come back together and stops making them.
        messages.append({"role": "user", "content": results})
        keep("user", results, "")
    else:
        # Out of steps on a tool call (targum-internal#279). The loop used to end here,
        # after the results and before any answer, and the reader was left with cards
        # and no words: 2 of 11 replayed turns on 2026-09-15. One more round trip, with
        # the tools still defined — the history holds tool calls, and the prefix stays
        # cached — and none of them allowed, so what was found is said.
        if messages and messages[-1].get("role") == "user":
            if time.monotonic() > ends:
                raise TurnTooLong()
            # And told so. With tools refused and nothing said, the model spent the step
            # thinking and wrote no text in 2 of 28 replays on 2026-09-15 (#236). Said
            # only to this call: the transcript keeps the results as they were.
            last = dict(messages[-1])
            content = last.get("content")
            blocks = (
                list(content)
                if isinstance(content, list)
                else [{"type": "text", "text": str(content)}]
            )
            last["content"] = [*blocks, {"type": "text", "text": NO_STEPS_LEFT}]
            reply = _stream_step(
                client,
                ctx,
                [*messages[:-1], last],
                feed,
                stable,
                ledger,
                web_search,
                ends,
                announced,
                tool_choice={"type": "none"},
                quotes=quotes,
            )
            _count(usage, reply)
            # Words only. A call this late would have no step left to answer it, and a
            # call kept without its result is a 400 on every turn after it.
            words = [
                block
                for block in _checked(_content(reply), quotes, ctx.chat_id)
                if block.get("type") == "text"
            ]
            if words:
                messages.append({"role": "assistant", "content": words})
                keep("assistant", words, _said(words))
    return usage


def _checked(
    blocks: list[dict[str, Any]], quotes: quotes_module.Sources | None, chat_id: str
) -> list[dict[str, Any]]:
    """A reply's text blocks as the reader was shown them: with every run of Hebrew
    letters its texts do not have taken out, where the conversation only quotes
    (`chat/quotes.py`). The same check the stream made, so the kept reply and the one the
    page drew agree, and the next turn replays what the reader saw."""
    if quotes is None:
        return blocks
    for block in blocks:
        if block.get("type") == "text" and isinstance(block.get("text"), str):
            block["text"], taken = quotes_module.guarded(block["text"], quotes)
            quotes_module.note(chat_id, taken)
    return blocks


#: What the last round trip of a turn out of steps is told (targum-internal#279).
NO_STEPS_LEFT = (
    "No more tools this turn. Answer the reader now, in words, with what you have found."
)


def _count(usage: Usage, reply: Any) -> None:
    """What one round trip cost, read off its reply."""
    got = getattr(reply, "usage", None)
    if got is not None:
        usage.add(
            CHAT_MODEL,
            int(getattr(got, "input_tokens", 0) or 0),
            int(getattr(got, "output_tokens", 0) or 0),
            cache_read=int(getattr(got, "cache_read_input_tokens", 0) or 0),
            cache_write=int(getattr(got, "cache_creation_input_tokens", 0) or 0),
        )


#: What a found row carries to the page. Named rather than passed whole, so a field
#: added to `search_sources` for the model's benefit does not silently start reaching a
#: browser — and so the page's card is a contract rather than whatever the tool returned
#: that day (targum-internal#253).
FOUND_FIELDS = (
    "title",
    "link",
    "publisher",
    "kind",
    "published",
    "seconds",
    "licence",
    "known_share",
    "known_estimated",
)

#: How many results a description draws. The card asks for "two or three": more than a
#: handful is a search-results page, which is the thing Add is not.
MOST_FOUND = 3


def _found_rows(text: str) -> list[dict[str, Any]]:
    """The rows `search_sources` turned up, cut to what a card draws.

    A row that has no link is dropped rather than drawn: Choose posts the link, so a
    card without one is a button that cannot do anything.
    """
    try:
        items = json.loads(text).get("items") or []
    except (ValueError, AttributeError):
        return []
    rows = []
    for item in items:
        if not isinstance(item, dict) or not str(item.get("link") or "").strip():
            continue
        rows.append({field: item.get(field) for field in FOUND_FIELDS})
        if len(rows) >= MOST_FOUND:
            break
    return rows


def _set_card(text: str) -> dict[str, Any] | None:
    """What a set's card draws, from a `quote_set` result: its id, its name, each text's
    title and credits, the whole set's credits, and the page it is confirmed on. None
    for a result that made no set."""
    try:
        made = json.loads(text)
    except ValueError:
        return None
    held = made.get("set") if isinstance(made, dict) else None
    if not isinstance(held, dict) or not held.get("id"):
        return None
    return {
        "id": held["id"],
        "name": str(held.get("name") or ""),
        "items": [
            {
                "title": str(one.get("title") or ""),
                "credits": int(one.get("credits") or 0),
                "language": str(one.get("language") or ""),
            }
            for one in held.get("items") or []
            if isinstance(one, dict)
        ],
        "credits": int(held.get("credits") or 0),
        "open": str(made.get("open") or f"/set/{held['id']}"),
    }


def _refused_video(text: str, given: dict[str, Any]) -> str:
    """The address `describe_source` was asked about, where what it found was a film it
    could not fetch — and "" for anything else, including a refusal that is not a film's.

    A post of pictures is not refused and an article is not a film: only `kind: video`
    with an error is a link whose video the reader may bring by hand.
    """
    try:
        found = json.loads(text)
    except ValueError:
        return ""
    if not isinstance(found, dict) or found.get("kind") != "video" or not found.get("error"):
        return ""
    return str(given.get("url") or "").strip()


def _announce(feed: Feed, announced: set[str], block: Any) -> None:
    """Tell the page a tool is being used, once per call.

    As its block begins in the stream where the stream says so (targum-internal#271):
    a server-side search runs inside the model's own reply, and told only after the reply
    was whole, the page sat through every search with nothing to say. A stream that does
    not say is told after, as before.
    """
    ident = str(_field(block, "id") or "")
    if ident and ident in announced:
        return
    if ident:
        announced.add(ident)
    feed.put("tool", {"name": str(_field(block, "name") or "")})


def _field(block: Any, key: str) -> Any:
    """A block's field, whether the block is a stored dict or the SDK's object."""
    return block.get(key) if isinstance(block, dict) else getattr(block, key, None)


def _stream_step(
    client: Any,
    ctx: tools_module.Ctx,
    messages: list[dict[str, Any]],
    feed: Feed,
    stable: str,
    ledger: str,
    web_search: bool,
    ends: float,
    announced: set[str],
    tool_choice: dict[str, str] | None = None,
    quotes: quotes_module.Sources | None = None,
) -> Any:
    """One round trip to the model, streamed into `feed`; the reply, whole.

    With `quotes`, each text block's words pass through a `quotes.Guard` on the way to
    the page: a run of Hebrew letters is held until it ends and taken out if its texts do
    not have it, so the reader never sees unsourced words, even for a moment."""
    guard = quotes_module.Guard(quotes) if quotes is not None else None

    def flush() -> None:
        if guard is not None:
            held = guard.close()
            if held:
                feed.put("text", held)

    with client.messages.stream(
        model=CHAT_MODEL,
        max_tokens=MAX_TOKENS,
        system=[
            # Three breakpoints (targum-internal#239). The stable half first, so a
            # reader marking one word does not throw the whole prefix away; the
            # ledger after it, cached too, now that it holds still for a whole
            # conversation; and the last message, so the next turn reads this
            # turn's history from the cache rather than sending it again.
            {"type": "text", "text": stable, "cache_control": CACHED},
            {
                "type": "text",
                # Find mode has no contract of its own, so this is where it learns which
                # language to answer in (targum-internal#286, item 2).
                "text": ledger or prompts.ledger(ctx.level, _answered_in(ctx)),
                "cache_control": CACHED,
            },
        ],
        output_config={"effort": EFFORT},
        tools=tools_module.anthropic_tools(web_search=web_search),
        **({"tool_choice": tool_choice} if tool_choice else {}),
        messages=marked(messages),
        # No longer than the turn has left: a stream that goes quiet is the deadline.
        timeout=max(0.1, ends - time.monotonic()),
    ) as stream:
        for event in stream:
            if time.monotonic() > ends:
                # Nothing of this step is kept, so the transcript still ends where
                # the API can take it up again.
                raise TurnTooLong()
            kind = getattr(event, "type", "")
            if kind == "content_block_delta":
                delta = getattr(event, "delta", None)
                if getattr(delta, "type", "") == "text_delta":
                    said = written(str(getattr(delta, "text", "")))
                    if guard is not None:
                        said = guard.push(said)
                    if said:
                        feed.put("text", said)
            elif kind == "content_block_start":
                flush()
                block = getattr(event, "content_block", None)
                if getattr(block, "type", "") in ("tool_use", "server_tool_use"):
                    _announce(feed, announced, block)
            elif kind == "content_block_stop":
                flush()
        flush()
        return stream.get_final_message()


@dataclass
class Asked:
    """One turn waiting to be answered."""

    chat_id: str
    n: int
    person: Person | None
    home: Path
    admin: bool
    #: Seconds of the reader's own voice this turn came from, already metered by the
    #: request that heard it. Zero for a typed line.
    heard_seconds: float = 0.0
    #: The language the reader's page speaks, for what a refusal or a failure says back
    #: (targum-internal#184). The answer itself is the conversation's.
    ui: str = "en"


def framed(text: str, about: dict[str, str] | None, brought: dict[str, Any] | None = None) -> str:
    """The reader's line as the model sees it: their note of where they are, or of
    what they have just brought, then what they asked. The page shows only what they
    asked (`said`); this is `content`."""
    if brought:
        return "\n".join([*brought_note(brought), "Their line:", text])
    if not about:
        return text
    where = []
    if about.get("document"):
        named = about["document"]
        if about.get("title"):
            named = f"{about['title']} ({about['document']})"
        where.append(f"the text {named}")
    if about.get("section"):
        where.append(f"section {about['section']}")
    lines = [
        "The reader is reading " + ", ".join(where) + "." if where else "The reader is reading."
    ]
    if about.get("surface"):
        word = f"They tapped the word {about['surface']}"
        if about.get("lemma") and about["lemma"] != about["surface"]:
            word += f" (dictionary form {about['lemma']})"
        lines.append(word + ".")
    if about.get("sentence"):
        lines.append(f"The sentence: {about['sentence']}")
    if about.get("meaning"):
        # The card's own line, so a reader who disputes it is answered about it. The
        # model cannot change it — a meaning is corrected by hand (`targum correct`) —
        # and it is told so, so it neither promises to nor pretends it did.
        lines.append(
            f"The card shows the meaning: {about['meaning']}. If that is the wrong word "
            "for this sentence, say so plainly; you cannot change the card, and the "
            "reader can write their own meaning under it."
        )
    if about.get("grammar"):
        # An explanation tied to a concrete fact is right far more often than one the
        # model reads off the sentence itself (Song et al. 2024), so the card's own tag
        # is the fact. It can be wrong, and the model is told to say so rather than to
        # explain a case the word is not in (targum-internal#258).
        lines.append(
            f"The card tags the form: {about['grammar']}. Explain why the word is in that "
            "form here from the sentence. If the tag is wrong for this sentence, say so "
            "plainly and say what it is."
        )
        if "perfective" in about["grammar"]:
            # Aspect is settled by the context far more often than by a rule, so the
            # answer that teaches it is two real sentences side by side (Janda & Reynolds
            # 2019; targum-internal#259).
            lines.append(
                "If they ask about the aspect, name the verb's partner and call "
                "sentences_with for it, then set one sentence where they read the partner "
                "beside this one and say what in each sentence decides the aspect."
            )
    lines.append("Their question:")
    lines.append(text)
    return "\n".join(lines)


def what_was_sent(brought: dict[str, Any]) -> str:
    """The thing the reader sent, named as what it was — so the model, which was told
    it had been given words, stops telling a reader who sent a screenshot that no
    picture arrived (2026-09-07)."""
    pages = int(brought.get("pages") or 0)
    kind = str(brought.get("from") or "text")
    if kind == "pictures":
        if brought.get("conversation"):
            return (
                "a screenshot of a messaging conversation, read into its messages with "
                "the names the app shows"
            )
        count = f"{pages} pictures" if pages > 1 else "a picture"
        return f"{count} (a screenshot or a photograph), read into words before it reached you"
    if kind == "pdf":
        return "a PDF, its text read off its pages"
    if kind == "recording":
        return "a recording, to be written down"
    if kind == "link":
        return "a link"
    return "a text"


def brought_note(brought: dict[str, Any]) -> list[str]:
    """What the reader sent with their line, said to the model as a fact it can use:
    what it was, its name, its size, its first lines, and whether it is already
    building — so it never asks for a file it has been given (2026-09-07)."""
    title = str(brought.get("title") or "a text")
    facts = []
    if brought.get("pages") and brought.get("from") not in ("pictures",):
        facts.append(f"{brought['pages']} pages")
    if brought.get("segments"):
        facts.append(f"{brought['segments']} sentences")
    lines = [
        f"The reader has just sent {what_was_sent(brought)} through the box with this "
        f"line. It is called: {title}" + (f" ({', '.join(facts)})" if facts else "") + "."
    ]
    excerpt = [str(line) for line in brought.get("excerpt") or [] if str(line).strip()]
    if excerpt:
        lines.append("Its first lines, as read: " + " / ".join(excerpt))
    doubtful = int(brought.get("doubtful") or 0)
    if doubtful:
        lines.append(f"{doubtful} lines could not be read clearly and are marked in the text.")
    stage = str(brought.get("stage") or "")
    if stage in ("working", "done"):
        lines.append(
            "It is getting ready now and will open from the strip at the top of their "
            "page when it is. They do not need to send it again, and you cannot open it."
        )
    elif brought.get("blocked") or brought.get("error"):
        lines.append(
            "It could not be made ready: " + str(brought.get("blocked") or brought.get("error"))
        )
    else:
        lines.append("Its card is on the page, waiting on their press.")
    return lines


def _conversing_in(learning: set[str]) -> str:
    """Which of a reader's languages the conversation is held in.

    Hebrew wherever it is one of them, because that is what the chat is for: the contract
    is Hebrew, the record is Hebrew, and the ledger it grades against is the reader's
    Hebrew. Anything else is a fallback for a reader who is not learning Hebrew at all.

    This was `sorted(...)[0]`, which is alphabetical and therefore arbitrary. Since the
    scripture path learned to read Daniel and Ezra, a reader who opens either is learning
    `arc` as well as `he` — and `arc` sorts first. Their conversations were held in
    Aramaic: banded against a frequency table that does not exist, which raised inside the
    worker rather than being answered (targum-internal#228).
    """
    if not learning:
        return "he"
    return "he" if "he" in learning else sorted(learning)[0]


def mode_for(language: str, talks: bool) -> str:
    """What a new conversation in a language is for.

    `talk` — held in the language, graded to the reader — in Hebrew for a reader with
    modern Hebrew to hold it in (`Library.talks`), and in every other language
    conversation has been built for, which is `hebrew.TALKED`: Italian since 2026-09-15
    (targum-internal#280), and French, Russian and Yiddish since 2026-09-23 (#281 to
    #283). `talks` is about which Hebrew a shelf holds, so it decides nothing for any of
    them. Aramaic stays out on purpose (#284), so it opens in the English find mode
    (2026-09-13), as does any language with no contract in `hebrew.CONTRACTS`.
    """
    code = (language or "he").split("-")[0].lower()
    if code == "he":
        return "talk" if talks else "find"
    return "talk" if code in hebrew_module.TALKED else "find"


def talking(opened: Mapping[str, Any], language: str) -> bool:
    """Whether a conversation already opened is held in the talk shape.

    As it was stored, except that a conversation stored as `find` only because its
    language had no talk mode yet is held in it now: an Italian conversation opened on
    2026-09-14 is answered in Italian from its next turn. A Hebrew one stored as `find`
    was stored so for its shelf, and stays."""
    code = (language or "he").split("-")[0].lower()
    if code not in hebrew_module.TALKED:
        return False
    return opened.get("mode") != "find" or code != "he"


class Chats:
    """The workers that answer turns, and the feeds their answers stream through."""

    def __init__(
        self,
        library: Library,
        store: Store | None,
        *,
        usable: bool = True,
        client_factory: ClientFactory | None = None,
        web_search: bool | None = None,
        recorder: Recorder | None = None,
        exemplars: list[exemplars_module.Exemplar] | None = None,
    ) -> None:
        self.library = library
        self.store = store
        #: What reads a turn's Hebrew as a text is read, so the page can draw the record
        #: as it forms (`chat/record.py`). Its model is warmed when the workers start.
        self.recorder = recorder or Recorder()
        #: Sentences a Hebrew speaker wrote, for the idiom (`chat/exemplars.py`). Read
        #: once from the pool on the box; a box without one has none.
        self.exemplars = exemplars if exemplars is not None else exemplars_module.load()
        #: Whether the server-side search rides along. On unless the box says not
        #: (`TARGUM_WEB_SEARCH=0`): a reader who asks for something online and is told
        #: the box cannot look is being told the product is smaller than it is
        #: (2026-09-06). What it may look at is still the publishers' hosts and the
        #: public ones (`chat/sources.py`), three searches a turn at most, each counted
        #: (`Usage.searches`) and inside the same rails every turn is.
        self.web_search = (
            web_search
            if web_search is not None
            else os.environ.get("TARGUM_WEB_SEARCH", "").strip().lower()
            not in ("0", "false", "no", "off")
        )
        #: Whether anything can be asked at all — false with no API key, and the page is
        #: told so before it tries rather than after.
        self.usable = usable
        self._client_factory = client_factory or self._anthropic
        self._client: Any = None
        self.feeds: dict[tuple[str, int], Feed] = {}
        self.queue: queue.Queue[Asked] = queue.Queue()
        self._workers: list[threading.Thread] = []
        self.lock = threading.Lock()

    @staticmethod
    def _anthropic() -> Any:
        import anthropic

        return anthropic.Anthropic()

    def client(self) -> Any:
        with self.lock:
            if self._client is None:
                self._client = self._client_factory()
            return self._client

    def context(
        self, person: Person | None, home: Path, chat_id: str, admin: bool, language: str = ""
    ) -> tools_module.Ctx:
        """Who is asking and what the server knows about them — the same `Ctx` a turn
        runs its tools against, for anything else that reads a conversation as its
        owner (the save door, for one).

        In the conversation's own language where there is one, then the language the
        page asked in, then the one the switcher shows (2026-09-13)."""
        if self.store is None:
            raise RuntimeError("a chat needs a store")
        from ..translate.prompts import INTO, READING

        store = self.store
        person_id = person.id if person else None
        opened = store.chat_owned(person_id, chat_id) if chat_id else None
        if opened and opened.get("language"):
            language = str(opened["language"])
        elif not language:
            language = store.language(person_id) if person_id else "he"
        # The same sets `Handler._reads` and `_learning` compute: everything where there
        # is nobody to ask, the account's own answer where there is.
        into = {code for code, _ in INTO}
        reading = {code for code, _ in READING}
        return tools_module.Ctx(
            person=person,
            home=home,
            library=self.library,
            store=store,
            chat_id=chat_id,
            level=level_module.snapshot(store, person_id, language),
            reads=(store.reads(person_id) & into) if person else into,
            said_reads=store.reads(person_id) if person else None,
            learning=(store.learning(person_id) & reading) if person else reading,
            admin=admin,
        )

    #: How far back "new words" reaches for the chip that brings them back, in the
    #: milliseconds the ledger keeps `at` in: a fortnight.
    NEW_WORDS_MS = 14 * 24 * 3600 * 1000

    def chips(
        self, person: Person | None, home: Path, language: str = "", ui: str = "en"
    ) -> list[dict[str, str]]:
        """The things most readers ask, as buttons (targum-internal#240, from the notes
        of 2026-09-10: "most prompts will be nearly identical"). Drawn from the record,
        never a static list: each stands only where its condition holds, and the first
        never reaches the model at all — `suggest` answers it from `suggest_next` with
        no turn and no spend. This reverses the cut of starter chips on 2026-09-06;
        design.md §12 records why.

        In one language: the conversation's, which is the switcher's. Drawn from the whole
        record, the Italian side offered Continue on a Hebrew text and counted new and
        known words from the Hebrew ledger, and a press put the reader back in Hebrew
        (2026-09-15).

        Each chip is labelled in `ui`, the language the page speaks to this reader in
        (targum-internal#184); what a press says to the model is the page's own."""
        from .. import strings

        def said(chip: str) -> str:
            return strings.text(f"chat.chip.{chip}", ui)

        chips: list[dict[str, str]] = [{"id": "read", "line": said("read")}]
        store = self.store
        spoken = (language or "he").split("-")[0].lower()
        if store is not None and person is not None:
            # The text in progress: the most recently opened, not yet finished (the
            # carry card's own question, answered off the same clocks).
            ctx = self.context(person, home, "", False, language)
            spoken = ctx.level.language.split("-")[0].lower()
            times = store.read_times(person.id)
            mine, shared = tools_module._shelf(ctx)
            opened = sorted(
                (
                    (times[str(row.get("document") or "")]["opened"], row)
                    for row in [*mine, *shared]
                    if str(row.get("document") or "") in times
                    and not times[str(row.get("document") or "")].get("finished")
                    and str(row.get("language") or "").split("-")[0].lower() == spoken
                ),
                key=lambda pair: -pair[0],
            )
            if opened:
                row = opened[0][1]
                chips.append(
                    {
                        "id": "continue",
                        "line": said("continue"),
                        # The title rides on its own, so the page can cut it short where
                        # a chip would run out of its card (2026-09-11).
                        "title": str(row["title"]),
                        # And its language, so the title is marked as what it is
                        # written in rather than the page's (#472 B10).
                        "language": str(row.get("language") or "").split("-")[0].lower(),
                        "reader": str(row["reader"]),
                    }
                )
            since = int(time.time() * 1000) - self.NEW_WORDS_MS
            fresh = store.db.execute(
                "SELECT COUNT(*) AS n FROM word WHERE person = ? AND gone = 0"
                " AND language = ? AND status IS NOT NULL AND status < 9 AND status > 0"
                " AND at >= ?",
                (person.id, spoken, since),
            ).fetchone()
            if int(fresh["n"]) > 0:
                chips.append({"id": "words", "line": said("words")})
            known = store.db.execute(
                "SELECT COUNT(*) AS n FROM word WHERE person = ? AND gone = 0 AND language = ?"
                " AND status = 9",
                (person.id, spoken),
            ).fetchone()
            if int(known["n"]) > 0:
                chips.append({"id": "know", "line": said("know")})
        # Today's news from a publisher in this language: Hebrew, and since 2026-10-06
        # Russian too, which `search_sources` holds to the conversation's language.
        if any(
            one.feed and one.language.split("-")[0].lower() == spoken
            for one in sources_module.load()
        ):
            chips.append({"id": "news", "line": said("news")})
        chips.append({"id": "stuck", "line": said("stuck")})
        return chips

    #: What the page says for the reader when the first chip is pressed, and what
    #: targum says back — fixed lines, pointed as the contract asks, because no model
    #: writes this turn. The English carries the reason the text was chosen.
    SUGGEST_ASKED = "Find me something to read"
    #: "Here is a suggestion for reading": הִנֵּה מַשֶּׁהוּ לִקְרוֹא read as the English put
    #: into Hebrew word for word (2026-09-14), and the Russian had the same trouble.
    SUGGEST_SAID = "הִנֵּה הַצָּעָה לִקְרִיאָה."
    #: The same line in every language a conversation is held in (`hebrew.TALKED`).
    SUGGEST_SAID_IN = {"he": SUGGEST_SAID, "it": "Ecco qualcosa da leggere."}
    #: Its "= " line, in the languages the account may read (targum-internal#243).
    SUGGEST_LINES = {"en": "Here's something to read.", "ru": "Вот что почитать."}

    def suggest(
        self,
        person: Person | None,
        home: Path,
        chat_id: str,
        *,
        admin: bool,
        skip: Sequence[str] = (),
        language: str = "",
        ui: str = "en",
    ) -> dict[str, Any]:
        """ "Something to read", answered without the model (targum-internal#240).

        The one line most readers will press, and the answer to it is `suggest_next` and
        a card: the same card the model's own `quote_build` hands the page, priced and
        not started. No turn is run, no `job` of kind `chat` is written and nothing is
        spent — the press is the ask, the card's button is still the build's press. A
        text already on a shelf gets the card a finished build draws, with Open it. The
        exchange is written into the conversation so the thread reads back whole.
        `skip` names texts already offered, for "Another". Returns what the page draws,
        or `{"error", "status"}`.
        """
        from .. import catalogue as catalogue_module
        from .. import strings

        if self.store is None:
            raise RuntimeError("a chat needs a store")
        store = self.store
        person_id = person.id if person else None
        ctx = self.context(person, home, chat_id, admin, language)
        found = tools_module.suggest_next(ctx, {"limit": 10})
        left = {str(one) for one in skip}
        rows = [row for row in found.get("suggestions", []) if row["id"] not in left]
        if not rows:
            return {"error": strings.text("chat.suggest.out", ui), "status": 404}
        top = rows[0]
        quoted = tools_module.quote_build(ctx, {"catalogue_id": top["id"]})
        quote = quoted.get("quote")
        if quote is None and quoted.get("already_built") and quoted.get("reader"):
            # On a shelf already, theirs or the shared one: the best answer there is,
            # because reading it costs nothing. It used to come back as "we can't get
            # that one ready" (2026-10-11), because only a priced quote counted. The
            # card is the one a finished build draws — "It's ready to read." and Open
            # it — from a job's state at `done`; no job is made and nothing is claimed.
            entry = catalogue_module.by_id(str(top["id"]))
            folder = tools_module._folder_of(str(quoted["reader"]))
            quote = {
                "id": "",
                "stage": "done",
                "reader": f"{folder}/reader/index.html",
                "title": str(top.get("title") or (entry.title if entry else "") or folder),
                "english": str(top.get("english") or (entry.english if entry else "")),
                "language": entry.language if entry else ctx.level.language,
                "source": entry.source if entry else "",
            }
        if quote is None:
            return {
                "error": quoted.get("error") or strings.text("chat.suggest.cannot", ui),
                "status": 409,
            }
        if not chat_id:
            spoken = ctx.level.language
            mode = mode_for(spoken, self.library.talks(home, person_id))
            chat_id = store.chat_open(person_id, language=spoken, mode=mode)
        into = ctx.language
        # In the language of the line it rides in, not the English the model reads
        # (targum-internal#287).
        because = tools_module.because_in(top, into).strip()
        line = self.SUGGEST_LINES.get(into, self.SUGGEST_LINES["en"])
        # The line in the conversation's own language where it is held in one, with its
        # translation under it; a Hebrew sentence at the head of an Italian conversation
        # said it was a Hebrew one. A language with no talk mode is answered in the
        # language the reader reads.
        own = self.SUGGEST_SAID_IN.get(ctx.level.language.split("-")[0].lower())
        if own:
            said = f"{own}\n= {line} {because}".rstrip()
        else:
            said = f"{line} {because}".rstrip()
        # The press, written in the words of the chip that was pressed.
        asked = strings.text("chat.chip.read", ui)
        n = store.chat_say(chat_id, "user", asked, asked)
        store.chat_say(chat_id, "assistant", [{"type": "text", "text": said}], said)
        return {
            "chat": chat_id,
            "turn": n,
            "said": said,
            "asked": asked,
            "quote": quote,
            "offered": [top["id"]],
            "more": len(rows) > 1,
        }

    def start_workers(self, count: int = CHAT_WORKERS) -> None:
        for _ in range(count):
            worker = threading.Thread(target=self._drain, daemon=True)
            worker.start()
            self._workers.append(worker)
        # The record's model, loaded now rather than under the first reader's turn.
        threading.Thread(target=self.recorder.warm, daemon=True).start()

    def _drain(self) -> None:
        # A pool thread lives as long as the process, so its one store connection is
        # not the leak `Handler.finish` closes: that was a connection per dying thread.
        while True:
            asked = self.queue.get()
            try:
                self.answer(asked)
            except Exception as error:  # noqa: BLE001 - a worker outlives the turn it lost
                # `answer` guards the model call and nothing before it, so anything the
                # ledger block raises arrives here — and here used to be nowhere. The
                # thread died, the turn stayed `working` for ever with no error against
                # it, and the reader watched three dots that were never going to stop.
                # Worse, the pool is four threads: four such turns and the chat is gone
                # for everybody until the service restarts. That is what a conversation
                # in Aramaic did on 2026-09-08 (targum-internal#228).
                self._collapsed(asked, error)
            finally:
                self.queue.task_done()

    def _collapsed(self, asked: Asked, error: Exception) -> None:
        """A turn that failed where `answer` was not watching.

        Says the same sentence to the reader that `answer` says, marks the turn failed so
        the page stops waiting, and writes the traceback where the operator will find it.
        Every step is guarded: this runs because something already went wrong, and a
        handler that raises takes the worker with it after all.
        """
        from ..serve import said_in

        traceback.print_exc()
        said = said_in(
            asked.ui, "chat.could-not-carry-on", "We couldn't answer that. Try asking another way."
        )
        try:
            if self.store is not None:
                self.store.chat_turn_update(asked.chat_id, asked.n, stage="failed", error=said)
        except Exception:  # noqa: BLE001 - the store is the thing that may be broken
            pass
        try:
            if (incidents := getattr(self.library, "incidents", None)) is not None:
                from .. import incidents as incidents_module

                incidents_module.record(incidents, "chat:turn", error)
        except Exception:  # noqa: BLE001
            pass
        try:
            if (feed := self.feeds.get((asked.chat_id, asked.n))) is not None:
                feed.put("error", {"message": said, "detail": type(error).__name__})
                feed.close()
        except Exception:  # noqa: BLE001
            pass

    # -- asking -----------------------------------------------------------------

    def say(
        self,
        person: Person | None,
        home: Path,
        chat_id: str,
        text: str,
        *,
        admin: bool,
        heard_seconds: float = 0.0,
        about: dict[str, str] | None = None,
        brought: dict[str, Any] | None = None,
        language: str = "",
        ui: str = "en",
    ) -> Asked:
        """Write the reader's turn down and hand it to a worker. Returns at once.

        `about` is where the reader is — the text, the section, the sentence, and, from
        a word's card, the word. It rides in the turn the model sees and not in what the
        page shows back, and it decides what the answer is about — the form, the
        sentence — and never its language: the conversation is in Hebrew at their level
        wherever it is held (2026-09-11), and only a scripture-only shelf opens it in
        English (`Library.talks`).
        `brought` is the text the reader sent with the line, from its own job: it rides
        the same way, and the conversation keeps its language.
        """
        if self.store is None:
            raise RuntimeError("a chat needs a store")
        person_id = person.id if person else None
        if not chat_id:
            # One conversation, in Hebrew, for a reader with modern Hebrew to hold it in;
            # a scripture-only reader is answered in English, about the text. The same
            # question the page asks (`talk` on `/chat/list`), answered the same way.
            # A note of where the reader is — a word's card, the drawer in a reader —
            # changes what the answer is about and never its language (2026-09-11: "the
            # chat with the reader should be in Hebrew at your level ... a general rule").
            # Each language has a conversation of its own (2026-09-13): opened in the
            # language the page is in, which is the switcher's.
            spoken = language or (self.store.language(person_id) if person_id else "he")
            mode = mode_for(spoken, self.library.talks(home, person_id))
            chat_id = self.store.chat_open(person_id, language=spoken, mode=mode)
        n = self.store.chat_say(
            chat_id, "user", framed(text, about, brought), text, stage="working"
        )
        feed = Feed()
        self.feeds[(chat_id, n)] = feed
        asked = Asked(chat_id, n, person, home, admin, heard_seconds, ui)
        self.queue.put(asked)
        return asked

    def feed_for(self, chat_id: str, n: int) -> Feed | None:
        return self.feeds.get((chat_id, n))

    # -- answering --------------------------------------------------------------

    def answer(self, asked: Asked) -> None:
        from ..serve import Job, said_in

        store = self.store
        feed = self.feeds.get((asked.chat_id, asked.n)) or Feed()
        if store is None:
            feed.close()
            return
        person_id = asked.person.id if asked.person else None
        ctx = self.context(asked.person, asked.home, asked.chat_id, asked.admin)
        level = ctx.level
        language = level.language
        asked_text = next(
            (str(row["said"]) for row in store.chat_turns(asked.chat_id) if row["n"] == asked.n),
            "",
        )
        # The turn's place on the rails: a job row of its own kind, claimed before the
        # first token and settled to the receipt after the last. Never enqueued —
        # `Library.queue` is the build queue. Its seconds are the words asked plus a
        # reply's worth at the conversational rate, settled to the words said: the same
        # allowance a recording's hour comes out of, in the same sum.
        job = Job(
            id=f"chat-{asked.chat_id}-{asked.n}",
            source=f"chat:{asked.chat_id}",
            title="",
            estimate=TURN_RESERVE,
            # A spoken line was metered by the request that heard it, so a turn that
            # came from the microphone counts the reply alone.
            seconds=hebrew_module.seconds_for(
                (0 if asked.heard_seconds else hebrew_module.words_in(asked_text))
                + hebrew_module.ASSUMED_REPLY_WORDS
            ),
            stage="working",
            owner=person_id,
            home=asked.home,
            admin=asked.admin,
            kind="chat",
            ui=asked.ui,
        )
        self.library.jobs[job.id] = job
        self.library.remember(job)
        refused = self.library.claim_turn(job)
        if refused:
            job.stage = "blocked"
            job.blocked = refused
            self.library.remember(job)
            store.chat_turn_update(asked.chat_id, asked.n, stage="failed", error=refused)
            # With what its panel draws beside it, where the refusal carries that
            # (`serve.Refusal`, design.md §12, 2026-10-09).
            feed.put(
                "error",
                {
                    "message": refused,
                    "fact": getattr(refused, "fact", ""),
                    "act": getattr(refused, "act", ""),
                },
            )
            feed.close()
            return
        # The whole conversation so far, as the API needs to see it again: the reader's
        # lines, the answers, and the tool traffic between them, in order.
        # Trimmed on the way out as well as on the way in, so a conversation written
        # down before the trim existed still replays.
        history = [
            {
                "role": row["role"],
                "content": replayable(row["content"])
                if isinstance(row["content"], list)
                else row["content"],
            }
            for row in store.chat_turns(asked.chat_id)
        ]

        def keep(role: str, content: list[dict[str, Any]], said: str) -> None:
            store.chat_say(asked.chat_id, role, content, said, stage="done")

        # Every conversation is in Hebrew, whatever the reader writes in (decided
        # 2026-09-06: a reader who asked in English was answered in English, and a
        # conversation that is not in Hebrew leaves no record worth keeping). The
        # contract rides in the cached block, the reader's own words after it. The one
        # exception, decided the same day: a reader whose every text is scripture is
        # not written Hebrew at — the conversation was opened as "find", and it stays in
        # English, about the text (`Library.talks`).
        opened = store.chat_owned(person_id, asked.chat_id) or {}
        # The "= " lines in the language the account reads (targum-internal#243).
        into = ctx.language
        code = language.split("-")[0].lower()
        contract = (
            hebrew_module.contract_for(code, language_name(into))
            if talking(opened, language)
            else ""
        )
        known = hebrew_module.known_words(store, person_id, language)
        common = hebrew_module.common_words(language=language)
        # The reader's own words come back into a conversation in Hebrew, and only
        # there: a question about a text is answered about the text. By status, and a
        # different slice of the ledger on every turn.
        # One slice of the ledger and one draw of exemplars for the whole conversation
        # (targum-internal#239): the block sits after the breakpoint and before the
        # history, so a block that changed every turn cost the cache the history.
        seed = exemplars_module.conversation_seed(asked.chat_id)
        returning = (
            hebrew_module.bring_back(store, person_id, language, seed=seed) if contract else None
        )
        # And what they keep getting wrong (targum-internal#290): at most three rules,
        # as context for the model's own sentences and never as something it says.
        rules = hebrew_module.recurring(
            self.store.slips(person_id, language=language, limit=hebrew_module.SLIPS_READ)
            if self.store is not None
            else []
        )
        ledger = hebrew_module.ledger_block(level, known, common, returning, rules)
        if contract and self.exemplars and code == "he":
            # A few sentences a Hebrew speaker wrote inside this reader's words, after
            # the breakpoint with the ledger: the idiom to write in, drawn afresh each
            # turn. Only where the conversation is in Hebrew.
            picked = exemplars_module.pick(
                self.exemplars,
                set(known) | set(common),
                returning.words() if returning else (),
                seed=seed,
            )
            if picked:
                ledger = ledger + "\n\n" + exemplars_module.block(picked, into)
        # Where the fetch door was refused. After the breakpoint with the ledger, because
        # it changes as the box knocks, and a changing block before the breakpoint would
        # throw the cached prefix away every time it learned something.
        shut = prompts.shut_hosts(store.closed())
        if shut:
            ledger = ledger + "\n\n" + shut
        # A language the chat explains and only quotes (design.md §12, 2026-12-02): told so
        # with the ledger, and held to it by the check on every reply (`chat/quotes.py`).
        from ..stages import QUOTES_ONLY

        # By the conversation's own language, which a visitor's level does not carry
        # (`level.snapshot` is Hebrew's empty one for nobody).
        held_in = (str(opened.get("language") or "") or language).split("-")[0].lower()
        quotes: quotes_module.Sources | None = None
        if held_in in QUOTES_ONLY and not contract:
            ledger += "\n\n" + prompts.quotes_only(language_name(held_in), language_name(into))
            quotes = quotes_module.for_turn(ctx, history, held_in)
        try:
            spent = run_turn(
                self.client(),
                ctx,
                history,
                feed,
                keep,
                web_search=self.web_search,
                contract=contract,
                ledger=ledger,
                quotes=quotes,
            )
            if contract:
                # The record forming: the reply's lines read as a text is read, before the
                # page is told the turn is done, so the words land with the lines. Before
                # the turn is settled, because a language the model reads is bought here,
                # and what that cost is this turn's.
                self._record(
                    asked,
                    feed,
                    language,
                    set(known) | set(common) | set(returning.words() if returning else []),
                    target=into,
                    spent=spent,
                )
            job.spent = spent.cost()
            job.cached = (spent.cache_read_tokens, spent.cache_write_tokens, spent.cache_cost())
            job.seconds = hebrew_module.seconds_for(
                hebrew_module.words_in(feed.text())
                if asked.heard_seconds
                else hebrew_module.words_in(asked_text, feed.text())
            )
            job.stage = "done"
            self.library.settle(job)
            store.chat_turn_update(asked.chat_id, asked.n, stage="done", spent=job.spent)
            store.chat_add_spent(asked.chat_id, job.spent)
            feed.put(
                "done",
                {
                    "text": feed.text(),
                    "spent": round(job.spent, 4),
                    # How long this conversation has run, in the seconds it is metered
                    # in — the clock the page shows at the foot.
                    "seconds": round(store.chat_seconds(asked.chat_id), 1),
                },
            )
        except Exception as error:  # noqa: BLE001 - said to the reader, not raised at them
            # The reader gets one sentence; the operator gets the traceback, in the
            # terminal, the way a build's failure is printed. Swallowing it silently is
            # how a 400 on every second turn looked like a shrug. A turn that ran out of
            # time is not a fault, and says so in its own words.
            timed_out = isinstance(error, TurnTooLong)
            if not timed_out:
                traceback.print_exc()
            job.stage = "failed"
            # A provider out of credit is said as that, and the operator is told
            # (known issues 1.10): "We couldn't answer that" for a day of empty balance
            # reads as the chat being broken, and nobody would have known why.
            from ..alerts import out_of_credit
            from ..serve import ran_out

            detail = f"{error} {error.__cause__ or ''}"
            job.error = (
                said_in(asked.ui, "chat.too-long", TURN_TOO_LONG)
                if timed_out
                else ran_out(asked.ui, detail)
                if out_of_credit(detail)
                else said_in(
                    asked.ui,
                    "chat.could-not-carry-on",
                    "We couldn't answer that. Try asking another way.",
                )
            )
            self.library.release(job)
            store.chat_turn_update(asked.chat_id, asked.n, stage="failed", error=job.error)
            feed.put("error", {"message": job.error, "detail": type(error).__name__})
        finally:
            self.library.remember(job)
            feed.close()

    def _slip(self, asked: Asked, said: list[Any], language: str) -> None:
        """Keep the line the reader got wrong, where they got one wrong.

        "anki srs is kinda dumb in the sense it doesnt really know what you get wrong
        beyond what you tell it" — Dmitry Z, 2026-09-16. A scheduler knows what you type
        into it. This is the one place a mistake is visible without anybody typing
        anything: the reader writes a line of Hebrew, the model rewrites it, and until
        now that correction was shown once and thrown away.

        Only where the recast actually changed their Hebrew. A correct line writes
        nothing, so the table is a record of mistakes and not a log of turns — and the
        comparison is made without vowel points, because the model points every word and
        the reader almost never does, so a naive string compare would call every line a
        mistake. The one thing this must never do is keep a correction that did not
        happen.

        Signed out, nothing is kept: a slip belongs to a person and there is nobody to
        belong to. It is the reader's own material about themselves, so it never reaches
        the `correction` table, never reaches the corpus, and goes with the account.
        """
        if self.store is None or asked.person is None:
            return
        recast = next((pair for pair in said if getattr(pair, "recast", False)), None)
        if recast is None or not recast.hebrew.strip():
            return
        wrote = self.store.chat_said(asked.chat_id, asked.n)
        if not wrote.strip():
            return
        if not rewritten(wrote, recast.hebrew):
            return
        self.store.slip(
            asked.person.id,
            wrote=wrote,
            recast=recast.hebrew,
            changed=changed_words(wrote, recast.hebrew),
            language=language,
            chat=asked.chat_id,
            turn=asked.n,
            why=getattr(recast, "why", "") or "",
        )

    def _record(
        self,
        asked: Asked,
        feed: Feed,
        language: str,
        allowed: set[str],
        target: str = "en",
        spent: Usage | None = None,
    ) -> None:
        """Read the answer's lines and hand the page their words.

        Kept on the reader's turn, as the words of its answer, and put on the feed as
        its own event. A failure here is the operator's to read and costs the reader
        nothing but the states: the answer is written and its lines already drawn.
        What reading the words cost, where the model reads them, is added to `spent`,
        the turn's own usage, and settled with it.
        """
        if self.store is None:
            return
        try:
            said = hebrew_module.pairs(feed.text(), language)
            lines = [pair.hebrew for pair in said]
            words = self.recorder.annotate(lines, language, target, spent=spent)
            payload = {
                "lines": [{"he": he, "words": read} for he, read in zip(lines, words, strict=True)],
                "outside": round(outside_share(words, allowed), 3),
            }
            self.store.chat_turn_update(
                asked.chat_id, asked.n, words=json.dumps(payload, ensure_ascii=False)
            )
            self._slip(asked, said, language)
            feed.put("words", payload)
        except Exception:  # noqa: BLE001 - the states are a courtesy; the turn stands
            traceback.print_exc()
