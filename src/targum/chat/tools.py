"""The tools the chat may call, declared once.

Each tool is a name, a description, a JSON schema, four flags and a function. The same
list is handed to the Anthropic SDK, served over stdio to a client on this machine, and
mounted on the remote connector (targum-internal #80) — so nothing here knows which of
the three is asking.

Two rules hold the whole surface up.

**Ownership comes from `Ctx`, never from an argument.** Every tool reads whose shelf,
whose words and whose builds from the context the server built out of the session; an
argument naming an owner is not a thing that exists. That is what makes the registry
safe to expose to a client the server does not control.

**Only a person spends, and the chat holds nothing that does.** `anthropic_tools` —
the list this conversation's model is given — leaves out anything with `spends` set, so
the rule below is unchanged for the surface it was written for. One tool in the registry
does spend (`record_turn`, for a conversation held somewhere else), and it is reachable
only through a connector whose reader granted the scope that consented to it: design.md
§12, "A scope is a press that lasts", 2026-09-22.

`quote_build` prices a text for
nothing — `Library.prepare` is the free half of the quote-then-consent seam — and hands
the page a card; the card's button posts to `/build`, the same route the Add page's
button posts to, and `Handler._build` is then the only path to `Library.claim`. The
model never holds a tool that could press. `spends` and `needs_consent` stay on `Tool`
for a surface where that is not so (a client the server does not control), so the seam
is drawn before the first tool needs it.

**And a scope decides what a connector may even see.** `scope` says which of
`oauth.SCOPES` a remote client must have been granted before a tool is listed to it at
all: the library's by default, `record` for anything that reads the reader's own words,
`chat` for the one that prices a text. Over the Anthropic SDK and over stdio there is
no token and no scope, and the whole registry stands — the reader is the person who
started the process. See `connector.exposed`.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import math
import re
import secrets
import sqlite3
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Iterable, Iterator, Mapping
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import wait as wait_for
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from functools import partial
from itertools import islice
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import quote, unquote, urlparse

from .. import catalogue as catalogue_module
from .. import choose as choose_module
from .. import coverage as coverage_module
from .. import estimate as estimate_module
from .. import learning as learning_module
from .. import level as level_module
from .. import parts as parts_module
from .. import remembered as remembered_module
from .. import sentence_level, touchstones
from .. import units as units_module
from ..level import Level
from ..translate.prompts import INTO, language_name
from ..usage import Usage
from . import check as check_module
from . import hebrew as hebrew_module
from . import rail as rail_module
from . import sources as sources_module

log = logging.getLogger(__name__)

if TYPE_CHECKING:
    from ..accounts import Person, Store
    from ..serve import Library


#: What every build the chat starts asks for, on top of where the text comes from and
#: what it is translated into.
#:
#: `words` is the whole of it, and it was missing. `serve._prepare` reads
#: `difficulty=bool(options.get("words"))` and `Pipeline.annotate` opens with
#: `if not self.difficulty: return None` — so a build quoted here wrote no
#: `annotation.json`, and the reader that came back had no word a reader could tap and no
#: control to govern them. Silently: the job reported `done`, nothing was logged, and the
#: page simply had no marks on it.
#:
#: The Add page has always sent it, and says why in a comment this borrows:
#: "Being able to tap a word is most of what this is for, and a checkbox asking whether
#: you want that is a question nobody should have to answer."
#:
#: A constant rather than a literal at each door because there are two — a link or a
#: catalogue id through `quote_build`, and a conversation read back through
#: `save_conversation` — and both had forgotten. A third would have too, and did: the
#: part and chapter doors in `serve` write their own options and never carried it, so
#: buying a recording's second part rebuilt the reader without a word to tap. Since
#: then `_builder` reads `options.get("words", True)`, so a door that says nothing
#: gets words; this constant stays as the chat's way of saying so out loud.
#:
#: `gloss` is deliberately not here. It is about half of what a build costs and most of
#: it is never read; a word is bought from the card when somebody actually wants it.
BUILD_OPTIONS: dict[str, Any] = {"words": True}


@dataclass
class Ctx:
    """Who is asking, and what the server knows about them."""

    person: Person | None
    home: Path
    library: Library
    store: Store | None
    chat_id: str
    level: Level
    usage: Usage = field(default_factory=Usage)
    #: Which languages this account reads into and is learning — the same sets
    #: `Handler._reads` and `_learning` hand `/prepare`, so a quote made here is refused
    #: on exactly the grounds the Add page would refuse it.
    reads: set[str] = field(default_factory=set)
    learning: set[str] = field(default_factory=set)
    #: Whether the per-account rails apply. Read once from the session, carried on the
    #: job the quote makes, never taken from an argument.
    admin: bool = False
    #: What this reader *said* they read, or `None` where nobody is signed in. Not the
    #: same thing as `reads`, which answers "everything" for a visitor because it is a
    #: permission rather than a preference — feeding that to a rule which picks one
    #: language makes a signed-out conversation Russian, `INTO` holding exactly English
    #: and Russian (targum-internal#286, item 1).
    said_reads: set[str] | None = None
    #: How to reach targum's own model, for the one tool that spends (#80). A callable
    #: rather than a client, so nothing here decides when one is made and a test can
    #: hand over a script. `None` where there is no model to reach — the command line,
    #: a box with no key — and `record_turn` says so rather than failing inside.
    #:
    #: The chat does not set it: a turn there already has a client and buys its own
    #: reply. This is for a surface where the conversation is somebody else's and only
    #: the judgement is ours.
    ask: Callable[[], Any] | None = None
    #: Where a press lives, for a caller that has no page of ours to draw a card on.
    #: Empty in the chat, which draws the card itself and posts `/build` from it; the
    #: public address over the connector, where the quote has to come back carrying a
    #: link to the page the button is on (targum-internal#80). Either way the press is
    #: the reader's own, on targum, and the model cannot make it.
    press_at: str = ""
    #: Whether this caller may read the reader's record — their words and their slips.
    #: Always, in the chat and over stdio; over the connector, only where the token was
    #: granted `record`. Read by the one tool that is offered without that scope and
    #: carries the record when it has it (`how_to_talk`).
    sees_record: bool = True
    #: Which surface the conversation came in through: "connector" over the remote or
    #: stdio connector, empty in targum's own chat. Unlike `press_at` it survives a set
    #: quoting its items `alone`, so a job made through a host says so on its own row
    #: (targum-internal#408) and is counted from there, not from a second counter.
    via: str = ""

    @property
    def person_id(self) -> int | None:
        return self.person.id if self.person else None

    @property
    def language(self) -> str:
        """The language this conversation is written to the reader in — its meanings, its
        `= ` lines, and the name a build made from it is given. One rule with the chrome's
        (`strings.reading_language`), which it disagreed with until 2026-09-22."""
        from ..strings import reading_language

        return reading_language(self.said_reads)


Run = Callable[[Ctx, dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    schema: dict[str, Any]
    run: Run
    spends: bool = False
    needs_consent: bool = False
    #: Whether this tool has anything to say to nobody. Everything that reads the
    #: reader's own shelf, ledger or builds does not: over stdio, where `Ctx.person` is
    #: None because the machine has one signed-out reader, listing it would be offering
    #: a tool that can only answer emptily. Remote, the token names a person and this is
    #: always satisfied — see `connector.exposed`.
    needs_account: bool = False
    #: Which scope a connector must have been granted to see this at all
    #: (targum-internal#80). Empty means the library's, which is what a tool that asks
    #: nothing of the reader's record needs. The one tool that spends carries
    #: `oauth.SPENDING_SCOPE`, and that pairing is the whole of what design.md §12's
    #: "A scope is a press that lasts" allows.
    scope: str = ""
    #: For a conversation held somewhere else, where the host writes the replies
    #: (targum-internal#80). Never offered to targum's own chat, which already holds its
    #: conversation to the contract and recasts every line itself — see `anthropic_tools`.
    elsewhere: bool = False
    #: The other way round: offered to targum's own chat and not listed to a connector,
    #: where `find_text` stands for it (design.md §12, "The connector finds with one
    #: tool", 2026-10-06). The chat's page draws these results by the tool's name, so the
    #: chat keeps them; a host was choosing between three tools for one question. Still
    #: callable by a host that listed it before, under the same scopes (`connector.exposed`).
    here_only: bool = False
    #: Arguments only a host somewhere else is offered, taken out of the schema targum's
    #: own chat is handed (`anthropic_tools`). `check_job`'s `wait_seconds` is one: a
    #: host follows a build between replies, and a turn here that held for it would hold
    #: the reader's own conversation still for up to half a minute (2026-10-06).
    elsewhere_args: tuple[str, ...] = ()
    #: What a host shows a person in place of the name (MCP's `title`). Claude prints a
    #: tool's name in its own interface, and "Quote build" or "My hours" is this
    #: registry's vocabulary said to a reader. The name stays, because hosts already
    #: connected call tools by it; the title is what somebody reads.
    title: str = ""
    #: Whether calling it changes anything the reader has: a playlist, a job waiting on
    #: their press, a line kept. Everything else only reads (MCP's `readOnlyHint`).
    writes: bool = False
    #: Whether it reaches past targum to the web (MCP's `openWorldHint`).
    open_world: bool = False
    #: Whether calling it twice with the same arguments does no more than once
    #: (MCP's `idempotentHint`, which only means something for a tool that writes).
    idempotent: bool = False
    #: The `ui://` resource a host that draws MCP Apps shows beside this tool's result,
    #: or nothing (design.md §12, "A card in someone else's chat", 2026-10-06).
    #: `check_job` has the build card; `find_text` and `open_library_text` the text
    #: card. A third card needs an entry in §12 before it gets one.
    #: The text result does not change for it: a host that draws no card reads exactly
    #: what it read before.
    card: str = ""

    def hints(self) -> dict[str, bool]:
        """The tool's MCP annotations. None of them deletes or overwrites anything."""
        said = {
            "readOnlyHint": not self.writes,
            "destructiveHint": False,
            "openWorldHint": self.open_world,
        }
        if self.writes:
            said["idempotentHint"] = self.idempotent
        return said


def _schema(properties: dict[str, Any], required: tuple[str, ...] = ()) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(required),
        "additionalProperties": False,
    }


def reader_url(name: str, at: str = "") -> str:
    """Where a built text opens. The same shape `Library.tell` mails out.

    `at` is the public address, and it is the whole difference between a link and a piece
    of text. targum's own chat draws these into its own page, where a path is right and
    an origin would be noise. A host is not on targum: Claude was handed
    `/reader/%D7%A9.../reader/index.html` and printed it as words, because a relative path
    resolves against *its* origin and no client will guess ours (2026-09-23). So over the
    connector it carries the scheme and host, which is what makes it clickable — and
    clicking it is the only way anything targum offers gets opened.
    """
    return f"{at.rstrip('/')}/reader/{quote(name)}/reader/index.html"


def short_key(name: str) -> str:
    """Eight letters that name a reader folder in a short link, `/r/<key>`.

    A digest of the folder's name rather than a row anywhere: the same name always gives
    the same key, so nothing has to be written when a text is built and nothing goes
    stale when one is deleted, and `serve` finds the folder again by hashing the names it
    already has. Forty bits, base32 and lower case — no letter a host might mistake for
    another, and a collision among a reader's few hundred folders is a one-in-billions
    chance. Not a secret: it opens only what the signed-in reader could open by name.
    """
    digest = hashlib.sha256(name.encode("utf-8")).digest()[:5]
    return base64.b32encode(digest).decode("ascii").lower()


#: A page of a built reader at its full address: the folder, then the file. The folder
#: is percent-encoded by `reader_url`, so it has no slash, quote or space of its own.
_LONG_READER = r"/reader/([^/\s\"?#\\]+)/reader/([a-z0-9-]{1,40})\.html"


def shorten(text: str, at: str) -> str:
    """Every reader link in a tool's answer as its short form, `/r/<key>[/<page>]`.

    For the connector only (2026-10-06). A Hebrew folder name percent-encodes to six
    characters a letter, and a link to one was about 250 characters the host had to
    write out in its reply, a token at a time — measured live, the slowest part of an
    answer that offered three texts — and a long run of `%D7%...` is exactly what a model
    copies wrong (`Handler._serve_reader` already forgives one misspelling of a final
    letter). Rewritten here, on the way out, rather than in `reader_url`: inside the
    tools a reader link is also data — `_folder_of` reads the folder back out of it and
    playlists compare them — and targum's own chat draws the long path as a door on its
    own page, where nobody has to type it. `serve` turns the short form back into the
    long one with a redirect, so a reader opens exactly what they opened before.
    """
    if not at:
        return text
    origin = at.rstrip("/")

    def short(found: re.Match[str]) -> str:
        page = found.group(2)
        tail = "" if page == "index" else f"/{page}"
        return f"{origin}/r/{short_key(unquote(found.group(1)))}{tail}"

    return re.sub(re.escape(origin) + _LONG_READER, short, text)


# -- worked out once a change ------------------------------------------------------


class Kept:
    """Answers worked out from a reader's record, kept until the record changes.

    A host waits on every call, and on 2026-10-06 `how_to_talk` and the shelf's
    measurements were worked out from the store on each one, though the record behind
    them changes only when the reader marks a word, finishes a part or is corrected. So
    they are kept here, in this process, under a key that names whose record it is and
    `Store.ledger_stamp` — which moves on every write to it — and so cannot be read
    across a change or by anybody else: a changed record is a new key, and the old
    answer is simply never asked for again. Bounded, oldest out first; the lock guards
    the dictionary, never the work, so two threads that miss together both work it out
    and the second write is the same answer.

    What goes in must not be changed by whoever takes it out: a frozen dataclass, a
    tuple, a number.
    """

    def __init__(self, most: int) -> None:
        self._held: OrderedDict[tuple[Any, ...], Any] = OrderedDict()
        self._most = most
        self._lock = threading.Lock()

    def get(self, key: tuple[Any, ...], work: Callable[[], Any]) -> Any:
        with self._lock:
            if key in self._held:
                self._held.move_to_end(key)
                return self._held[key]
        value = work()
        with self._lock:
            self._held[key] = value
            self._held.move_to_end(key)
            while len(self._held) > self._most:
                self._held.popitem(last=False)
        return value

    def clear(self) -> None:
        with self._lock:
            self._held.clear()


#: Enough for every text on a few dozen shelves and a ledger each, in a few megabytes.
KEPT = Kept(8192)

#: What a reader knows of each feed item `search_sources` turned up (2026-10-06). Its
#: own, because a search measures some 250 items at a time and a reader who marks a word
#: makes all of them new keys: in `KEPT` a few searches would push the shelf out.
FEED_KNOWN = Kept(4096)


def _whose(store: Store | None, person_id: int | None) -> tuple[Any, ...] | None:
    """The part of a key that says whose record, as it stands now; None to keep nothing.

    The store's own path is in it so two stores in one process — every test — never
    share a person id. Read before the work it keys, never after: a write that lands in
    between is then kept under the stamp before it, which the next call will not ask for.
    """
    if store is None or person_id is None:
        return None
    stamp = store.ledger_stamp(person_id)
    if stamp is None:
        return None
    return (str(store.path), person_id, stamp)


def snapshot(store: Store | None, person_id: int | None, language: str) -> Level:
    """`level.snapshot`, kept until the record changes or the day does (2026-10-06).

    The connector builds every call's context with one, so every call paid for reading
    the whole ledger. The day is in the key because the streak is counted to today.
    """
    if store is None or person_id is None:
        return level_module.EMPTY
    whose = _whose(store, person_id)
    if whose is None:
        return level_module.snapshot(store, person_id, language)
    day = date.today().isoformat()
    level: Level = KEPT.get(
        ("level", *whose, language, day),
        lambda: level_module.snapshot(store, person_id, language),
    )
    return level


# -- the shelf, measured -----------------------------------------------------------


def _marked(ctx: Ctx, language: str, cache: dict[str, dict[str, int]]) -> dict[str, int]:
    if ctx.store is None or ctx.person is None:
        return {}
    if language not in cache:
        marked = ctx.store.marked(ctx.person, language)
        # A multiword unit the reader kept as a phrase and marked known is known under its
        # key, for the running counts alone (design.md §12, "An idiom is one word to
        # know", 2026-11-05).
        if language.split("-")[0] in units_module.LANGUAGES:
            known = getattr(ctx.store, "known_phrases", None)
            if known is not None:
                marked = units_module.with_phrases(marked, known(ctx.person_id), language)
        cache[language] = marked
    return cache[language]


def _measure(ctx: Ctx, home: Path, rows: list[dict[str, Any]]) -> None:
    """Say how much of each built text the reader already knows — `Handler._measure`'s
    rule, applied to a list a tool is about to return.

    Each text's answer is kept (`KEPT`) under the reader's record as it stands and the
    files the count is read from — the annotation, and the segments and post a post's
    names are found in, as `coverage.lemmas` reads them — so it is counted again only
    when either changes (2026-10-06). The ledger is asked for once a call, and only if
    some text has to be counted.
    """
    from ..ingest import post as post_module

    cache: dict[str, dict[str, int]] = {}
    estimates: dict[str, Any] = {}
    whose = _whose(ctx.store, ctx.person_id)
    for row in rows:
        language = str(row.get("language") or "")
        name = str(row.get("name") or "")
        if not language or not name:
            continue
        folder = home / name
        if language not in estimates:
            estimates[language] = _estimate(ctx, language)
        known = estimates[language]

        def count(folder: Path = folder, language: str = language, known: Any = known) -> Any:
            # Running words, as the Library and Home count them (design.md §12, "The
            # Library's bands count running words", 2026-11-01), and our estimate beside
            # them, as `Handler._measure` sends it (2026-11-04).
            return coverage_module.running_against(folder, _marked(ctx, language, cache), known)

        if whose is None:
            measured = count()
        else:
            files = tuple(
                tuple(mark)
                for mark in remembered_module.stamp(
                    [
                        folder / coverage_module.ANNOTATION,
                        folder / "segments.json",
                        folder / post_module.NAME,
                    ]
                )
            )
            theta = None if known is None else round(known.theta, 4)
            measured = KEPT.get(
                ("measure-running", *whose, language, theta, str(folder), files), count
            )
        if measured is not None:
            row.update(measured.state())


def _estimate(ctx: Ctx, language: str) -> Any:
    """This reader's `estimate.Estimate` in a language, as the chooser fits it: None for
    nobody, or a store that keeps none of it."""
    if ctx.store is None or ctx.person_id is None:
        return None
    code = (language or "he").split("-")[0].lower()
    level = ctx.level if (ctx.level.language or "he").split("-")[0].lower() == code else None
    try:
        return estimate_module.for_reader(ctx.store, ctx.person_id, code, level)
    except AttributeError:
        return None


def _sourced(home: Path, rows: list[dict[str, Any]]) -> None:
    """Put each text's source on its row, read here rather than from `Library.readers`.

    The shelf's own rows leave it out on purpose — an upload's source can be a path on
    the server, which a browser has no business being told — and this list never
    leaves the server: it is what lets a catalogue entry be matched to the folder that
    already holds it.
    """
    for row in rows:
        document = home / str(row.get("name") or "") / "document.json"
        try:
            row["source"] = str(
                json.loads(document.read_text(encoding="utf-8")).get("source") or ""
            )
        except (OSError, json.JSONDecodeError, AttributeError):
            row["source"] = ""


def _shelf(ctx: Ctx, measured: bool = True) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The reader's own texts and the shared starter shelf, each with a reader link.

    `measured=False` leaves out each row's source and how much of it the reader knows,
    which are a file read and a coverage count per text: for a caller that cuts the
    list down first and measures only what it keeps (`search_my_shelf`).
    """
    mine = ctx.library.readers(ctx.home)
    shared = ctx.library.readers(ctx.library.shared)
    for row in shared:
        row["shared"] = True
    if measured:
        _sourced(ctx.home, mine)
        _measure(ctx, ctx.home, mine)
        _sourced(ctx.library.shared, shared)
        _measure(ctx, ctx.library.shared, shared)
    for row in [*mine, *shared]:
        row["reader"] = reader_url(str(row["name"]), ctx.press_at)
    return mine, shared


def _by_source(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {catalogue_module._key(str(row.get("source") or "")): row for row in rows}


def _collections() -> dict[str, str]:
    """Each catalogue text's collection title, by entry id, worked out once a call.

    `catalogue.collection_of` works out every collection afresh each time it is asked,
    and a search asking it once an entry asked it about 600 times — measured
    2026-10-06, half of what `search_library` took. Once a call, not kept: the weekly
    joins the catalogue from its own file, so what is on the shelf can change between
    calls.
    """
    return {
        member: collection.title
        for collection in catalogue_module.collections()
        for member in collection.members
    }


def _copy_figure(row: dict[str, Any]) -> tuple[float, bool] | None:
    """A built copy's own figure, from the row `_entry_row` made of it, and whether it is
    our estimate: what `Handler._built_shares` reads off the same copy. None where no
    copy is on the shelf, or it was not measured."""
    share = row.get("estimated", row.get("known_share"))
    if isinstance(share, (int, float)) and not isinstance(share, bool):
        return float(share), "estimated" in row
    return None


def _entry_row(
    entry: catalogue_module.Entry,
    built: dict[str, Any] | None,
    collections: dict[str, str] | None = None,
) -> dict[str, Any]:
    if collections is None:
        collection = catalogue_module.collection_of(entry.id)
        titled = collection.title if collection else ""
    else:
        titled = collections.get(entry.id, "")
    row: dict[str, Any] = {
        "id": entry.id,
        "title": entry.title,
        "english": entry.english,
        "author": entry.author,
        "kind": entry.kind.value,
        # The Library shelf it stands on — Tanakh, Mishnah, Halakhah, the targums — which
        # is its kind for everything else (`catalogue.shelf_of`). The card names a row by it.
        "shelf": entry.shelf,
        "register": entry.register.value,
        # Named for what it measures on the library page — how much of it a learner
        # looks up — rather than "difficulty", which promises more than it counts.
        "looked_up_percent": entry.difficulty,
        "minutes": entry.minutes,
        "words": entry.words,
        "has_published_translation": bool(entry.translations),
        "collection": titled,
        "on_shelf": built is not None,
        "reader": str(built["reader"]) if built else "",
    }
    if built is not None and "known" in built:
        row["known_share"] = built["known"]
        row["words_not_met"] = built["fresh"]
        if "estimated" in built:
            row["estimated"] = built["estimated"]
    # Which older Hebrew, said, for a text in one (David, 2026-10-25; design.md §12, "An
    # older Hebrew says which it is"): a host passes the label on, and the card draws it in
    # the page's language from `era_of`. Left off every other row, which reads as before.
    era = catalogue_module.era_of(entry)
    if era is not None:
        row["era"] = catalogue_module.era_said(entry)
        row["era_of"] = {"register": era.value, "decade": catalogue_module.decade_of(entry)}
    return row


def _matches(entry: catalogue_module.Entry, query: str) -> bool:
    if not query:
        return True
    haystack = " ".join(
        (
            entry.title,
            entry.english,
            entry.author,
            entry.blurb,
            entry.kind.value,
            entry.register.value,
            entry.also_called,
        )
    ).lower()
    return all(word in haystack for word in query.lower().split())


# -- the tools ---------------------------------------------------------------------


#: What a search in one language also finds. Aramaic sits on the Hebrew shelf — Onkelos
#: beside its verse, the Gemara beside its Mishnah — and nobody learning Hebrew searching
#: for either means "not that one".
_FAMILY: dict[str, set[str]] = {"he": {"he", "arc"}}


def _language_asked(ctx: Ctx, args: dict[str, Any]) -> str:
    """The language a search is held to: the one named, or the conversation's own; ""
    for "all"."""
    said = str(args.get("language") or "").strip()
    if said.lower() in ("all", "any", "*"):
        return ""
    return (language_code(said) or ctx.level.language or "he").split("-")[0].lower()


def search_library(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    query = str(args.get("query") or "")
    register = str(args.get("register") or "")
    kind = str(args.get("kind") or "")
    ceiling = args.get("max_looked_up_percent")
    if ceiling is None:
        # The reader's own ceiling when the model names none (targum-internal#244):
        # by the rung the ledger reaches, from `level.LOOKED_UP_CEILING`.
        ceiling = level_module.ceiling_for(ctx.level)
    minutes = args.get("max_minutes")
    limit = max(1, min(int(args.get("limit") or 10), 20))
    # The conversation's language unless another is named (2026-09-24: an Italian talk
    # came back for a Hebrew reader). "all" is every language.
    language = _language_asked(ctx, args)
    mine, shared = _shelf(ctx)
    built = _by_source([*mine, *shared])
    collections = _collections()
    found: list[dict[str, Any]] = []
    for entry in catalogue_module.everything():
        if language and entry.language.split("-")[0].lower() not in _FAMILY.get(
            language, {language}
        ):
            continue
        if register and entry.register.value != register:
            continue
        if kind and entry.kind.value != kind:
            continue
        if ceiling is not None and entry.difficulty and entry.difficulty > int(ceiling):
            continue
        if minutes is not None and entry.minutes > int(minutes):
            continue
        if not _matches(entry, query):
            continue
        found.append(_entry_row(entry, built.get(catalogue_module._key(entry.source)), collections))
    # Gentlest first, which is the order the register ramp is meant to be climbed in;
    # unmeasured texts sort after measured ones rather than pretending to be easy.
    found.sort(key=lambda row: (row["looked_up_percent"] or 999, row["minutes"]))
    if not found and query and ctx.store is not None:
        # What the shelf could not answer is what the operator most wants to know.
        ctx.store.want(query, "")
    out: dict[str, Any] = {
        "count": len(found),
        "language": language or "all",
        "texts": found[:limit],
    }
    if ceiling is not None and args.get("max_looked_up_percent") is None:
        out["ceiling_applied"] = int(ceiling)
    return out


def _not_ready_yet(ctx: Ctx, entry_id: str) -> str:
    """How to get a library text that is not on the reader's shelf yet.

    Conditional on what the caller holds, because `quote_build` is offered only where the
    chat scope was granted and this tool is offered to every connector: telling a host
    with the library alone to call a tool it does not have is a dead end.
    """
    page = f"{ctx.press_at.rstrip('/')}/library/{quote(entry_id)}"
    return (
        f"Not on the reader's shelf yet. If quote_build is among your tools, call it with "
        f"this id; otherwise send them this library link, on a line of its own: {page}"
    )


def _too_many_playlists(ctx: Ctx) -> str:
    from ..accounts import MOST_PLAYLISTS

    return (
        f"The reader has {MOST_PLAYLISTS} playlists, the most we keep. Ask them to delete one "
        "on targum first."
    )


def _read_for_everybody(ctx: Ctx, entry: catalogue_module.Entry) -> str:
    """Where a library text opens without being anybody's to build, or "": a portion's
    reader, which the box keeps for everybody (targum-internal#410), and a Torah book,
    which is read as its portions (targum-internal#446)."""
    from ..parasha import build as corpus
    from ..render.builder import read_as_portions, read_in_aramaic

    at = ctx.press_at.rstrip("/")
    if read_in_aramaic(entry):
        return at + read_in_aramaic(entry)
    if read_as_portions(entry):
        return f"{at}/torah/{quote(entry.source.removeprefix('sefaria:'))}"
    if not entry.id.startswith("parasha-"):
        return ""
    index = corpus.load()
    portion = index.portions.get(entry.id.removeprefix("parasha-"))
    if portion is None or portion.folder not in corpus.readable(index):
        return ""
    return at + corpus.reader_href(portion)


def _torah_verse(ctx: Ctx, query: str) -> dict[str, Any] | None:
    """A query that is a verse of the Torah — "Genesis 12:1", "בראשית יב א", "Lech
    Lecha", a sefaria.org link — as the row of the portion that reads it, its `reader`
    open at that verse (targum-internal#446). None for any other query, which is searched
    as words."""
    from ..parasha import build as corpus
    from ..torahref import parse

    ref = parse(query)
    place = corpus.locate(ref.book, ref.chapter, ref.verse) if ref is not None else None
    entry = catalogue_module.by_id(f"parasha-{place.slug}") if place is not None else None
    if ref is None or entry is None:
        return None
    row = _entry_row(entry, None)
    row["on_shelf"] = True
    row["reader"] = f"{ctx.press_at.rstrip('/')}/torah/{ref.book}.{ref.chapter}.{ref.verse}"
    row["verse"] = f"{ref.book} {ref.chapter}:{ref.verse}"
    return row


#: How many lines of a text `open_library_text` hands a connector at once: a few
#: lines at a time is how read-with-me reads, and a page of them is a reply's worth.
LINES_AT_ONCE = 8

#: Said beside `lines` (targum-internal#527): on 2026-10-23 Claude, asked to read
#: Genesis with the reader, said it was "locating the opening verse of Genesis from
#: memory" and read its own, though targum's text was one call away.
READ_FROM_LINES = "Read from `lines`, never from memory. Ask with from_line for more."


def _lines(folder: Path, start: int) -> dict[str, Any]:
    """`LINES_AT_ONCE` of a built text's sentences from line `start`, as its
    `segments.json` has them, each pointed where the text was built with vowels, and
    `next_line` while there are more. Nothing where the folder has no sentences."""
    from ..vocalize.base import supports as vocalize_supports

    segments = _json(folder / "segments.json").get("segments") or []
    if not isinstance(segments, list) or not segments:
        return {}
    vocalized = _json(folder / "vocalization.json")
    pointing: dict[str, Any] = {}
    if vocalize_supports(str(vocalized.get("language") or "")):
        pointing = vocalized.get("segments") or {}
    start = max(1, min(start, len(segments)))
    out: list[dict[str, Any]] = []
    for n, segment in enumerate(segments[start - 1 : start - 1 + LINES_AT_ONCE], start=start):
        text = str(segment.get("text") or "") if isinstance(segment, dict) else ""
        one: dict[str, Any] = {"n": n, "text": text}
        pointed = _pointed(text, pointing.get(str(segment.get("id") or "")), len(text))
        if pointed:
            one["pointed"] = pointed
        out.append(one)
    said: dict[str, Any] = {"lines": out, "how_to_read": READ_FROM_LINES}
    if start - 1 + LINES_AT_ONCE < len(segments):
        said["next_line"] = start + LINES_AT_ONCE
    return said


def _everybody_folder(entry: catalogue_module.Entry) -> Path | None:
    """The built text of a portion the box keeps for everybody, or None.

    A portion is cut into `read/<folder>/`, with its readers in `reader/` and
    `reader-ru/` and the build itself, `segments.json` and its neighbours, in `print/`,
    which is how `ship-parasha.sh` leaves it on the box. The folder above `print/` holds
    no sentences, so pointing there gave a host no `lines` (qa-claude on #527).
    """
    from ..parasha import build as corpus
    from ..parasha.calendar import root

    if not entry.id.startswith("parasha-"):
        return None
    portion = corpus.load().portions.get(entry.id.removeprefix("parasha-"))
    return root() / "read" / portion.folder / "print" if portion is not None else None


def _start(args: dict[str, Any]) -> int:
    try:
        return int(args.get("from_line") or 1)
    except (TypeError, ValueError):
        return 1


def open_library_text(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """One library text by id, and its lines where it opens now.

    The lines are for read-with-me (targum-internal#527): a host that has nothing of
    targum's to read from reads from memory. `sentences_with` already hands a host
    sentences of the same texts; this hands them in order, a few at a time. The
    reader's own copy is read only where they shared their record.
    """
    entry = catalogue_module.by_id(str(args.get("id") or ""))
    if entry is None:
        return {"error": "No text in the library has that id."}
    everybody = _read_for_everybody(ctx, entry)
    if everybody:
        row = _entry_row(entry, None)
        row.update(on_shelf=True, reader=everybody, blurb=entry.blurb)
        row["how_to_open"] = "Give the reader the link in `reader`."
        folder = _everybody_folder(entry)
        if folder is not None:
            row.update(_lines(folder, _start(args)))
        return row
    mine, shared = _shelf(ctx)
    built = _by_source([*mine, *shared]).get(catalogue_module._key(entry.source))
    row = _entry_row(entry, built)
    row["blurb"] = entry.blurb
    row["how_to_open"] = (
        "Give the reader the link in `reader`." if built else _not_ready_yet(ctx, entry.id)
    )
    if built:
        homes = (ctx.home, ctx.library.shared) if ctx.sees_record else (ctx.library.shared,)
        name = str(built.get("name") or "")
        folder = next(
            (home / name for home in homes if name and (home / name / "segments.json").is_file()),
            None,
        )
        if folder is not None:
            row.update(_lines(folder, _start(args)))
    return row


def _when(clock: int) -> str:
    """A page's millisecond clock as a date and time the model can read and count from."""
    return datetime.fromtimestamp(clock / 1000, tz=UTC).isoformat(timespec="minutes")


#: How many sentences `sentences_with` hands back, and how long one may be.
SENTENCES_WITH = 5
SENTENCE_CHARS = 300


def _json(path: Path) -> dict[str, Any]:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _lemma(token: object) -> str:
    return str(token.get("lemma") or "").lower() if isinstance(token, dict) else ""


def _pointed(text: str, pointed: object, most: int = SENTENCE_CHARS) -> str:
    """A sentence as the reader's own text points it, cut where `text` is cut, or "".

    From the text's `vocalization.json`, written when it was built (the vowel toggle's),
    and never worked out here: a host asked for nikkud adds it itself, slowly and often
    wrongly, and the pointing targum already has is the edition's or a diacritizer's
    that ran once at build time (2026-10-06). "" where there is none, where it says
    nothing `text` does not, or where its letters are not `text`'s — a text rebuilt with
    different words and an old file beside it — because a pointed sentence that is not
    the sentence is worse than none.
    """
    from ..vocalize.base import is_mark, strip_nikkud

    if not isinstance(pointed, str) or not pointed or pointed == text:
        return ""
    bare, _ = strip_nikkud(text)
    if strip_nikkud(pointed)[0] != bare:
        return ""
    if len(text) <= most:
        return pointed
    # Cut after as many letters as `text[:most]` keeps, with the last letter's marks.
    want = len(strip_nikkud(text[:most])[0])
    out: list[str] = []
    letters = 0
    for char in pointed:
        if not is_mark(char, out[-1] if out else ""):
            if letters == want:
                break
            letters += 1
        out.append(char)
    return "".join(out)


def sentences_in(
    shelves: Iterable[tuple[Path, list[dict[str, Any]]]], lemma: str, language: str = ""
) -> Iterator[dict[str, Any]]:
    """Every sentence on `shelves` — (home, rows) pairs — where a dictionary form comes
    round, in shelf order, each with the forms it takes there, its text's title and
    folder name, its id and its pointing where there is one.

    Read off each text's own annotation, by dictionary form, so every inflected form is
    found. A generator, so a caller that wants five stops at five and one that counts
    (search's "texts with this word", design.md §12, 2026-10-09) reads on."""
    from ..vocalize.base import supports as vocalize_supports

    for home, rows in shelves:
        for row in rows:
            if language and str(row.get("language") or "").split("-")[0] != language:
                continue
            folder = home / str(row.get("name") or "")
            tokens = _json(folder / "annotation.json").get("tokens") or {}
            wanted = {
                sid: sorted({str(t.get("surface") or "") for t in words if _lemma(t) == lemma})
                for sid, words in tokens.items()
                if isinstance(words, list) and any(_lemma(t) == lemma for t in words)
            }
            if not wanted:
                continue
            segments = _json(folder / "segments.json").get("segments") or []
            # The pointed form of each sentence, where the text was built with one
            # (`_pointed`); Hebrew-script languages only, because the same file carries a
            # Russian text's stress marks, which are not what "pointed" means to a host.
            vocalized = _json(folder / "vocalization.json")
            pointing: dict[str, Any] = {}
            if vocalize_supports(str(vocalized.get("language") or "")):
                pointing = vocalized.get("segments") or {}
            guessed = set(vocalized.get("machine") or [])
            for segment in segments:
                sid = str(segment.get("id") or "")
                if sid not in wanted:
                    continue
                text = str(segment.get("text") or "")
                one: dict[str, Any] = {
                    "sentence": text[:SENTENCE_CHARS],
                    "forms": [form for form in wanted[sid] if form],
                    "title": str(row.get("title") or ""),
                    "name": str(row.get("name") or ""),
                    "segment": sid,
                    "row": row,
                }
                pointed = _pointed(text, pointing.get(sid))
                if pointed:
                    one["pointed"] = pointed
                    # A diacritizer's vowels are 55-73% right on classical Hebrew; the
                    # reader marks them, and a host is told the same.
                    one["pointed_by"] = "machine" if sid in guessed else "edition"
                yield one


def sentences_with(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Sentences from the reader's own shelf, and the shared one, where a word appears.

    For the contrast a Russian aspect question wants (targum-internal#259): aspect is
    decided by context far more often than by rule, so the useful answer to "why сказал
    and not говорил?" sets a sentence with one beside a sentence with the other — from
    texts the reader has, which the model cannot otherwise see into. Read off each text's
    own annotation, by dictionary form, so every inflected form is found. Spends nothing.
    """
    lemma = str(args.get("lemma") or "").strip().lower().replace("\u0301", "")
    language = str(args.get("language") or "")
    if not lemma:
        return {"error": "Name the word by its dictionary form."}
    # Unmeasured: nothing here says how much of a text the reader knows (2026-10-06).
    mine, shared = _shelf(ctx, measured=False)
    found: list[dict[str, str]] = []
    for hit in islice(
        sentences_in(((ctx.home, mine), (ctx.library.shared, shared)), lemma, language),
        SENTENCES_WITH,
    ):
        one = {
            "sentence": hit["sentence"],
            "as": " ".join(hit["forms"]),
            "title": hit["title"],
            "reader": str(hit["row"].get("reader") or ""),
        }
        # Beside `sentence` rather than in its place: `as` is spelled the way `sentence`
        # is, and a host that never learned the new field still reads exactly what it
        # read before.
        if "pointed" in hit:
            one["pointed"] = hit["pointed"]
            one["pointed_by"] = hit["pointed_by"]
        found.append(one)
    return {"lemma": lemma, "count": len(found), "sentences": found}


#: How many texts `search_my_shelf` answers with unless asked for more, and the most it
#: will. Ten is a reply's worth: a host offers two or three of them.
SHELF_LIMIT = 10
SHELF_MOST = 50


def search_my_shelf(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    query = str(args.get("query") or "").lower()
    # A language named holds both halves to it. None named: the reader's own texts are
    # all theirs and all listed, and the shared shelf is held to the conversation's
    # language, which is where an Italian talk reached a Hebrew reader.
    named = str(args.get("language") or "").strip()
    language = _language_asked(ctx, args) if named else ""
    starter = _language_asked(ctx, args)
    limit = max(1, min(int(args.get("limit") or SHELF_LIMIT), SHELF_MOST))
    # Unmeasured, then measured once cut (2026-10-06). The connector was handed all 397
    # texts of David's shelf in one answer, 177,358 characters, and every one was counted
    # against his words first. Nothing below picks or orders by what is measured, so the
    # rows that come back say exactly what they said before.
    mine, shared = _shelf(ctx, measured=False)
    # When each text was last opened and finished, from the reader's own sync. The
    # model answered "what was the last targum I read?" with "the list does not keep
    # times" (2026-09-08) — the store always had, and the tool left them out. Newest
    # opened first, so the answer to that question is the first row.
    times = ctx.store.read_times(ctx.person.id) if ctx.store and ctx.person else {}
    now = int(datetime.now(tz=UTC).timestamp() * 1000)
    rows = []
    ordered = sorted(
        [*mine, *shared],
        key=lambda row: -times.get(str(row.get("document") or ""), {}).get("opened", 0),
    )
    for row in ordered:
        written = str(row.get("language") or "").split("-")[0].lower()
        if language and written != language:
            continue
        if (
            row.get("shared")
            and starter
            and written
            and written not in _FAMILY.get(starter, {starter})
        ):
            continue
        text = " ".join(str(row.get(k) or "") for k in ("title", "author", "name")).lower()
        if query and not all(word in text for word in query.split()):
            continue
        rows.append(row)
    kept = rows[:limit]
    _measure(ctx, ctx.home, [row for row in kept if not row.get("shared")])
    _measure(ctx, ctx.library.shared, [row for row in kept if row.get("shared")])
    texts = []
    for row in kept:
        texts.append(
            {
                "name": row["name"],
                "title": row["title"],
                "author": row.get("author", ""),
                "language": row.get("language", ""),
                "reads_into": row.get("targets", []),
                "reader": row["reader"],
                "shared": bool(row.get("shared")),
                "chapters_ready": row.get("readyChapters", 0),
                "chapters": len(row.get("chapters") or []),
                "known_share": row.get("known"),
                "words_not_met": row.get("fresh"),
                "words": row.get("words", 0),
                **_read_when(times.get(str(row.get("document") or "")), now),
            }
        )
    # `count` is every text that matched, so a host shown ten knows there are more and
    # can ask again with a query or a higher limit.
    return {"count": len(rows), "now": _when(now), "texts": texts}


def _read_when(clocks: dict[str, int] | None, now: int) -> dict[str, Any]:
    """`last_opened`, `days_since_opened` and `finished` for one row; a text never
    opened on any device says so rather than dating itself."""
    if not clocks or not clocks.get("opened"):
        return {"last_opened": "", "days_since_opened": None, "finished": ""}
    opened = clocks["opened"]
    return {
        "last_opened": _when(opened),
        "days_since_opened": max(0, (now - opened) // 86_400_000),
        "finished": _when(clocks["finished"]) if clocks.get("finished") else "",
    }


def my_vocabulary(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    language = str(args.get("language") or ctx.level.language)
    limit = max(1, min(int(args.get("limit") or 20), 50))
    if ctx.store is None or ctx.person is None:
        return {"language": language, "known": 0, "learning": 0, "by_ear": 0, "recent": []}
    words = ctx.store.words_with_bands(ctx.person.id, language)
    # Known by ear (targum-internal#536): the reader's own press, counted beside the
    # reading marks and never folded into them. A word known by ear alone has no stage.
    ear = ctx.store.ear_words(ctx.person.id, language)
    by_status: dict[str, int] = {"known": 0, "learning": 0, "ignored": 0}
    for _, status, band, _ in words:
        if band in ("name", "number"):
            continue
        if status == 9:
            by_status["known"] += 1
        elif status in (1, 2, 3):
            by_status["learning"] += 1
        elif status == 0:
            by_status["ignored"] += 1
    recent = sorted(words, key=lambda w: w[3], reverse=True)[:limit]
    return {
        "language": language,
        **by_status,
        "by_ear": sum(1 for status in ear.values() if status != 0),
        "recent": [
            {
                "lemma": lemma,
                "status": _STATUS.get(-1 if status is None else status, "learning"),
                "band": band,
                "by_ear": lemma in ear,
            }
            for lemma, status, band, _ in recent
            if band not in ("name", "number")
        ],
    }


#: A word's status as a word rather than the store's number: 9 known, 1 to 3 learning,
#: 0 ignored. A host handed "status": 2 guesses what it means, and says the guess.
_STATUS: dict[int, str] = {9: "known", 1: "learning", 2: "learning", 3: "learning", 0: "ignored"}


#: How many words one page of `my_words` holds at most, by how much each word carries
#: (targum-internal#785). A brief word is about forty characters and a full one about
#: two hundred, so a brief page of 1,000 and a full page of 250 are each about the size
#: of one `search_my_shelf` answer; a sentence apiece is a shelf read per word.
MY_WORDS_MOST = {"brief": 1000, "full": 250, "sentences": 100}
MY_WORDS_STATUSES = ("known", "learning", "ignored", "unmarked", "any")
MY_WORDS_SORTS = ("marked", "frequency", "alphabetical")


def _gloss_cache() -> Any:
    """One gloss cache for a whole page, rather than one opened per word."""
    try:
        from ..cache import Cache

        return Cache()
    except Exception:  # noqa: BLE001 - a gloss is a courtesy; the list stands without it
        return None


def _status_of(row: Mapping[str, Any]) -> str | None:
    status = row.get("status")
    if status is None:
        # Marked by ear alone, or kept with a meaning and no stage: no reading status.
        return None
    return _STATUS.get(int(status))


def my_words(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Every word the reader keeps, or the whole of one frequency list, a page at a time
    (targum-internal#785). `my_vocabulary` says the counts and fifty recent words; this
    hands out the rest, for a model building study material from the whole list.

    With a `register`, the page walks that list in rank order and holds every word on it
    the reader does not know yet, marked or not. Without one it walks the reader's own
    list. The cursor is an offset into an order that ties on the lemma, so a word marked
    while a model pages moves at most one word between pages. Read only; spends nothing.
    """
    from ..tables import yardstick
    from ..tables.registers import bare_register, in_language, picker

    language = (str(args.get("language") or "") or str(ctx.level.language)).split("-")[0]
    language = language.lower()
    detail = "full" if str(args.get("detail") or "") == "full" else "brief"
    sentences = bool(args.get("sentences"))
    most = MY_WORDS_MOST["sentences" if sentences else detail]
    limit = max(1, min(int(args.get("limit") or most), most))
    try:
        offset = max(0, int(str(args.get("cursor") or "0")))
    except ValueError:
        return {"error": "Pass back the next_cursor of the page before, or nothing."}
    status = str(args.get("status") or "").strip().lower()
    sort = str(args.get("sort") or "").strip().lower()
    named = str(args.get("register") or "").strip()
    if status and status not in MY_WORDS_STATUSES:
        return {"error": "no such status", "statuses": list(MY_WORDS_STATUSES)}
    if sort and sort not in MY_WORDS_SORTS:
        return {"error": "no such sort", "sorts": list(MY_WORDS_SORTS)}
    lists = [one for one in picker(language) if yardstick.load(one) is not None]
    filed = in_language(bare_register(named), language) if named else ""
    if named and filed not in lists:
        return {"error": "no such list", "registers": [bare_register(one) for one in lists]}
    store, person = ctx.store, ctx.person
    kept = store.word_rows(person.id, language) if store is not None and person else []
    by_bare: dict[str, dict[str, Any]] = {}
    for row in kept:
        by_bare.setdefault(yardstick.bare(str(row["lemma"])), row)
    ranks: dict[str, dict[str, int]] = {}
    for register in lists:
        stick = yardstick.load(register)
        for rank, lemma in enumerate(_ranked(stick), 1):
            ranks.setdefault(lemma, {})[bare_register(register)] = rank

    def rank_of(lemma: str) -> dict[str, int]:
        return ranks.get(yardstick.bare(lemma), {})

    if filed:
        # The list's own order, every word not known: a word known only by ear is not
        # known when read, and stays, as `how_much_i_understand` counts it.
        wanted = status or "any"
        order: list[tuple[str, dict[str, Any] | None]] = []
        for lemma in _ranked(yardstick.load(filed)):
            held = by_bare.get(lemma)
            said = _status_of(held) if held is not None else None
            if said == "known":
                continue
            if wanted == "unmarked" and said is not None:
                continue
            if wanted not in ("any", "unmarked") and said != wanted:
                continue
            order.append((lemma, held))
        sort = "frequency"
    else:
        wanted = status or "any"
        rows = [
            row
            for row in kept
            if wanted == "any"
            or (wanted == "unmarked" and _status_of(row) is None)
            or _status_of(row) == wanted
        ]
        sort = sort or "marked"
        if sort == "marked":
            rows.sort(key=lambda row: (-int(row["at"] or 0), str(row["lemma"])))
        elif sort == "alphabetical":
            rows.sort(key=lambda row: str(row["lemma"]))
        else:
            far = 10**9
            rows.sort(
                key=lambda row: (
                    min(rank_of(str(row["lemma"])).values(), default=far),
                    str(row["lemma"]),
                )
            )
        order = [(str(row["lemma"]), row) for row in rows]
    page = order[offset : offset + limit]
    target = ctx.language if ctx.language in ("en", "ru") else "en"
    cache = _gloss_cache()
    found = _first_sentences(ctx, [lemma for lemma, _ in page], language) if sentences else {}
    words = [
        _one_word(lemma, row, rank_of(lemma), detail, target, language, found.get(lemma), cache)
        for lemma, row in page
    ]
    after = offset + len(page)
    return {
        "language": language,
        "register": bare_register(filed) if filed else None,
        "status": wanted,
        "sort": sort,
        "detail": detail,
        "total": len(order),
        "from": offset,
        "count": len(words),
        "next_cursor": str(after) if after < len(order) else None,
        "words": words,
    }


def _one_word(
    lemma: str,
    row: Mapping[str, Any] | None,
    ranks: Mapping[str, int],
    detail: str,
    target: str,
    language: str,
    sentence: dict[str, Any] | None,
    cache: Any = None,
) -> dict[str, Any]:
    """One word as `my_words` says it. The reader's own meaning where they wrote one,
    else the one targum holds, else None: never a meaning made up here."""
    mine = str((row or {}).get("meaning") or "") or None
    held = _held_gloss(lemma, target, language, cache) if detail == "full" or not mine else None
    one: dict[str, Any] = {
        "lemma": lemma,
        "status": _status_of(row) if row is not None else None,
        "gloss": mine or held,
    }
    if detail == "full":
        row = row or {}
        stage = row.get("status")
        one.update(
            {
                "meaning_written_by_reader": mine,
                "targum_gloss": held,
                "saved_as": str(row.get("surface") or "") or None,
                "note": str(row.get("note") or "") or None,
                "frame": str(row.get("frame") or "") or None,
                "by_ear": bool(row.get("ear")),
                "marked": _when(int(row["at"])) if row.get("at") else None,
                "known_since": _when(int(row["known_at"])) if row.get("known_at") else None,
                "first_met": _when(int(row["met"])) if row.get("met") else None,
                "ticked_as_already_known": str(row.get("source") or "") == "claimed",
                "practice": {
                    # Learning steps 1 to 3; None once known, ignored or never marked.
                    "step": int(stage) if stage in (1, 2, 3) else None,
                    "came_through_learning": bool(row.get("learned")),
                    "met_again_after_marking_known": bool(row.get("confirmed")),
                },
                "ranks": dict(ranks),
            }
        )
    elif ranks:
        one["rank"] = min(ranks.values())
    if sentence is not None:
        one["sentence"] = sentence
    return one


def _first_sentences(ctx: Ctx, lemmas: list[str], language: str) -> dict[str, dict[str, Any]]:
    """For each lemma, the first sentence on the reader's shelf where it comes round,
    their own texts first, newest opened first, then the shared shelf; each text read
    once for the whole page rather than once per word. targum keeps no record of which
    sentence a word was saved from, so this is a sentence the word is in, and says so."""
    from ..vocalize.base import strip_nikkud

    wanted = {strip_nikkud(lemma)[0]: lemma for lemma in lemmas}
    out: dict[str, dict[str, Any]] = {}
    if not wanted:
        return out
    mine, shared = _shelf(ctx, measured=False)
    times = ctx.store.read_times(ctx.person.id) if ctx.store and ctx.person else {}
    mine.sort(key=lambda row: -times.get(str(row.get("document") or ""), {}).get("opened", 0))
    for home, rows in ((ctx.home, mine), (ctx.library.shared, shared)):
        for row in rows:
            if len(out) == len(wanted):
                return out
            if str(row.get("language") or "").split("-")[0] != language:
                continue
            folder = home / str(row.get("name") or "")
            tokens = _json(folder / "annotation.json").get("tokens") or {}
            hits: dict[str, str] = {}
            for sid, words in tokens.items():
                if not isinstance(words, list):
                    continue
                for token in words:
                    key = strip_nikkud(_lemma(token))[0]
                    if key in wanted and wanted[key] not in out and wanted[key] not in hits:
                        hits[wanted[key]] = str(sid)
            if not hits:
                continue
            segments = {
                str(segment.get("id") or ""): str(segment.get("text") or "")
                for segment in _json(folder / "segments.json").get("segments") or []
            }
            for lemma, sid in hits.items():
                text = segments.get(sid)
                if text:
                    out[lemma] = {
                        "sentence": text[:SENTENCE_CHARS],
                        "title": str(row.get("title") or ""),
                        "reader": str(row.get("reader") or ""),
                    }
    return out


def my_progress(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Real counts, and nothing a model could say back as a placement or a streak.

    `Level.state()` carries the current streak and the rung the ledger reaches, for the
    page's own use. Neither goes to a model: the current streak is refused outright
    (design.md §12, "The streak is the longest one, and the current one is refused"),
    and a rung handed to a host is a level said to a reader — which is the one thing
    every contract forbids, on a surface where nothing of ours can stop it being said.
    """
    state = ctx.level.state()
    by_ear = (
        ctx.store.ear_count(ctx.person, state["language"])
        if ctx.store is not None and ctx.person is not None
        else 0
    )
    return {
        "language": state["language"],
        "known": state["known"],
        # Words the reader marked known by ear (targum-internal#536), a count of its own.
        "known_by_ear": by_ear,
        "learning": state["learning"],
        "days": state["days"],
        "longest_run_of_days": state["longest"],
        "sections": state["sections"],
        "texts": state["texts"],
        "ladder": {"name": state["ladder"]["name"], "note": state["ladder"]["note"]},
    }


#: How much of each yardstick a reader's model is told about (targum-internal#750,
#: design.md §12, "The yardstick figures reach the reader's own model", 2026-11-18).
UNDERSTAND_WORDS = 25
UNDERSTAND_WEEKS = 26
UNDERSTAND_TOPS = (1000, 2000)
UNDERSTAND_STEPS = (500, 1000, 2000, 3000)
#: The yardstick whose words and weeks are sent when no register is named: the card's
#: default. Every other list then sends its figure alone, so the answer stays small.
UNDERSTAND_DEFAULT = "news"
_DAY_MS = 86_400_000
#: Each snapshot's lemmas, heaviest first, ties by lemma: sorted once per snapshot.
#: Keyed by register, holding the snapshot it was sorted from: `yardstick.load` hands
#: back the same object until the file changes, so a new object is a new snapshot.
_RANKED: dict[str, tuple[Any, list[str]]] = {}


def _ranked(stick: Any) -> list[str]:
    held = _RANKED.get(stick.register)
    if held is None or held[0] is not stick:
        ranked = sorted(stick.weights.items(), key=lambda it: (-it[1], it[0]))
        held = (stick, [lemma for lemma, _ in ranked])
        _RANKED[stick.register] = held
    return held[1]


def _held_gloss(lemma: str, target: str, language: str = "he", cache: Any = None) -> str | None:
    """The meaning already held for a yardstick's lemma, or None. Never spends.

    Meanings are filed under `Token.glossed_as` (`models.filed_under`): the bare lemma for
    most words, a part-of-speech mark for the spellings in `SPLIT_BY_POS` (עם, שום), and
    `lemma (verb)` for every verb. A yardstick counts a spelling, not a part of speech, so
    every meaning held for it is said: משנה is a noun and a verb."""
    try:
        from .. import models
        from ..annotate.gloss import GLOSS_MODEL, AnthropicGlosses, cached_gloss

        provider = AnthropicGlosses(GLOSS_MODEL).name
        marks = dict.fromkeys(models.SPLIT_BY_POS.get(lemma, {}).values())
        keys = [lemma, *(lemma + mark for mark in marks)]
        held = [cached_gloss(key, language, target, provider, cache) for key in keys]
        verb = cached_gloss(lemma + models.VERB_MARK, language, target, provider, cache)
    except Exception:  # noqa: BLE001 - a gloss is a courtesy; the figures stand without it
        return None
    said = list(dict.fromkeys(one.gloss for one in held if one is not None and one.gloss))
    senses = {sense.strip() for gloss in said for sense in gloss.split(";")}
    if verb is not None and verb.gloss:
        # A verb whose senses are all said already adds nothing: נשא's noun key and
        # verb key both held "to lift; to carry", once in each order (2026-11-19).
        if not {sense.strip() for sense in verb.gloss.split(";")} <= senses:
            said.append(f"as a verb, {verb.gloss}" if said else verb.gloss)
    return "; ".join(said) if said else None


def _weekly(got: dict[str, Any], began: int, now_ms: int) -> list[dict[str, Any]]:
    """The coverage at the end of each week (Monday to Sunday, UTC) from the week `began`
    falls in to this one, the latest `UNDERSTAND_WEEKS` of them. A week's point counts every
    word known by its Sunday; this week's is today's."""
    from datetime import timedelta

    from .. import level as level_module

    first = datetime.fromtimestamp(began / 1000, tz=UTC).date()
    last = datetime.fromtimestamp(now_ms / 1000, tz=UTC).date()
    monday = first - timedelta(days=first.weekday())
    gains = sorted((str(day["day"]), float(day["gain"])) for day in got["days"])
    share = float(got["base"])
    out: list[dict[str, Any]] = []
    index = 0
    while monday <= last:
        sunday = (monday + timedelta(days=6)).isoformat()
        while index < len(gains) and gains[index][0] <= sunday:
            share += gains[index][1]
            index += 1
        out.append(
            {"week": monday.isoformat(), "percent": level_module.known_percent(min(1.0, share))}
        )
        monday += timedelta(days=7)
    return out[-UNDERSTAND_WEEKS:]


def _one_register(
    register: str,
    dated: list[tuple[str, int | None]],
    began: int,
    now_ms: int,
    full: bool,
    target: str = "en",
    language: str = "he",
) -> dict[str, Any] | None:
    """One yardstick's figures. `full` adds its weeks and its next words. `register` is
    as the tables file it (`ru:news`); the answer names it bare (`news`)."""
    from .. import level as level_module
    from ..tables import yardstick
    from ..tables.registers import bare_register

    stick = yardstick.load(register)
    got = level_module.coverage_days(register, dated, began=began)
    if stick is None or got is None:
        return None
    known = {yardstick.bare(lemma) for lemma, _ in dated}
    unknown = [(rank, lemma) for rank, lemma in enumerate(_ranked(stick), 1) if lemma not in known]
    share = float(got["share"])
    curve: list[dict[str, Any]] = []
    for step in UNDERSTAND_STEPS:
        if step > len(unknown):
            break
        more = math.fsum(stick.weights[lemma] for _, lemma in unknown[:step])
        curve.append({"next": step, "percent": level_module.known_percent(min(1.0, share + more))})
    out: dict[str, Any] = {
        "register": bare_register(register),
        "version": stick.version,
        "percent": level_module.known_percent(share),
        "unknown_in_top": {
            str(top): sum(1 for rank, _ in unknown if rank <= top) for top in UNDERSTAND_TOPS
        },
        "if_learned": curve,
    }
    if full:
        out["history"] = _weekly(got, began, now_ms) if dated else []
        out["next_words"] = [
            {"lemma": lemma, "gloss": _held_gloss(lemma, target, language), "rank": rank}
            for rank, lemma in unknown[:UNDERSTAND_WORDS]
        ]
    return out


def _measured_language(ctx: Ctx, asked: str = "") -> str:
    """The language this reader is measured in: the one asked for where a model names
    one; else Hebrew where they learn it; else the first language they learn that has a
    list (targum-internal#752), so a reader of French and Russian is measured in Russian
    while French has none; else the first they learn. The connector builds every
    reader's ledger for Hebrew, so the reader's own learning languages decide, where any
    are known."""
    from ..tables import yardstick
    from ..tables.registers import picker

    named = asked.split("-")[0].strip().lower()
    if named:
        return named
    language = str(ctx.level.state()["language"]).split("-")[0]
    learning = sorted({code.split("-")[0] for code in ctx.learning})
    if language != "he" or not learning or "he" in learning:
        return language
    for code in learning:
        if any(yardstick.load(register) is not None for register in picker(code)):
            return code
    return learning[0]


def how_much_i_understand(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """How much of the language they learn the reader understands, measured on the fixed
    yardsticks (targum-internal#750, design.md §12, "The yardstick figures reach the
    reader's own model", 2026-11-18). Facts only: the percentage Your Progress shows, by
    week, the commonest words not known yet, and what knowing the next ones would make it.
    Nothing here forecasts; a model may estimate from `pace`, and is told to say so.

    Hebrew, and Russian and French on their own lists (targum-internal#752). A language
    with no list yet is not measured, never 0%."""
    from datetime import timedelta

    from ..tables import yardstick
    from ..tables.registers import bare_register, in_language, picker

    language = _measured_language(ctx, str(args.get("language") or ""))
    lists = picker(language)
    if language != "he" and not any(yardstick.load(one) is not None for one in lists):
        return {"language": language, "measured": False}
    store, person = ctx.store, ctx.person
    dated = store.known_dated(person.id, language) if store is not None and person else []
    began = store.began() if store is not None else 0
    now_ms = int(time.time() * 1000)
    target = ctx.language if ctx.language in ("en", "ru") else "en"
    named = str(args.get("register") or "").strip()
    filed = in_language(bare_register(named), language) if named else ""
    if named and (filed not in lists or yardstick.load(filed) is None):
        return {
            "error": "no such list",
            "registers": [bare_register(one) for one in lists if yardstick.load(one) is not None],
        }
    default = in_language(UNDERSTAND_DEFAULT, language)
    registers = []
    for register in [filed] if filed else list(lists):
        one = _one_register(
            register,
            dated,
            began,
            now_ms,
            full=bool(filed) or register == default,
            target=target,
            language=language,
        )
        if one is not None:
            registers.append(one)
    # The 30 calendar days ending today, UTC: today and the 29 before it.
    today = datetime.fromtimestamp(now_ms / 1000, tz=UTC).date()
    start = today - timedelta(days=29)
    since = int(datetime(start.year, start.month, start.day, tzinfo=UTC).timestamp() * 1000)
    readings = store.readings(person.id, language) if store is not None and person else []
    return {
        "language": language,
        "measured": True,
        "pace": {
            "known_last_30_days": sum(1 for _, at in dated if at is not None and at >= since),
            "days_read_last_30": len(
                {int(row["at"]) // _DAY_MS for row in readings if int(row["at"]) >= since}
            ),
        },
        "registers": registers,
    }


#: Where the chooser's candidates come from, each a name and what it offers for a
#: reader (targum-internal#612): the shelf, the catalogue, today. A fresh find of the
#: day's news or a video (#619) is another source added here, scored the same way, and
#: its rows say `origin: find`; `suggest_next` itself does not change.
CandidateSource = Callable[["Ctx"], Iterable[catalogue_module.Entry]]
CANDIDATE_SOURCES: list[tuple[str, CandidateSource]] = [
    ("shelf", lambda ctx: catalogue_module.everything()),
]


#: Sources whose candidates are not catalogue texts and arrive already measured for this
#: reader: a web find (targum-internal#619, design.md §12, "A web find is a pasted link
#: targum found", 2026-10-31). Each answers (running share, row) pairs; the chooser ranks
#: them by the same `choose.key` as the shelf, and their rows say their origin. Asked only
#: where the caller says so (`finds`): Home's Read next, whose card can open one. The
#: chat, the connector and a playlist's next set name catalogue ids and are not offered
#: them.
RowSource = Callable[
    [
        "Ctx",
        str,
        Mapping[str, int],
        list[dict[str, Any]],
        set[str],
        "estimate_module.Estimate",
        "Teach | None",
    ],
    Iterable[tuple[float, dict[str, Any]]],
]


@dataclass(frozen=True)
class Teach:
    """What a found page's learning value and topics are worked out with (`learning.
    bag_value`, targum-internal#614): the reader's met words and liked topics, the topic
    lexicon, and how useful each word is."""

    useful: Any
    met: frozenset[str] = frozenset()
    liked: tuple[str, ...] = ()
    lexicon: Any = None


def _finds(
    ctx: Ctx,
    language: str,
    marked: Mapping[str, int],
    mine: list[dict[str, Any]],
    skip: set[str],
    known: estimate_module.Estimate | None = None,
    teach: Teach | None = None,
) -> list[tuple[float, dict[str, Any]]]:
    """The pool's finds this reader may be offered (`finds.provider.offered`), with
    nothing fetched: the rows near their rung, scored against the marks already loaded,
    and chosen on the estimate where there is one, as a shelf text is. Where `teach` is
    given each row carries its learning value (`learn`) and its topics (`about`)."""
    from ..finds import provider
    from ..weekly.feeds import link_key

    if ctx.store is None or ctx.person is None:
        return []
    code = language.split("-")[0].lower()
    here = ctx.level.here or level_module.seed(ctx.level)
    rung = _rung(ctx.level) if code == "he" and here is not None else None
    built = {
        link_key(str(row.get("source") or ""))
        for row in mine
        if str(row.get("source") or "").startswith(("http://", "https://"))
    }
    found = provider.offered(
        ctx.store,
        code,
        marked,
        rung=rung,
        credits_left=_credits_left(ctx),
        built=built,
        skip=skip,
        estimate=known,
    )
    out = []
    for one in found:
        row = provider.row(one)
        if teach is not None and known is not None:
            from .. import learning
            from ..finds import interests

            find = one.find
            row["learn"] = round(
                learning.bag_value(
                    find.bag,
                    find.tokens,
                    known.p_known,
                    teach.useful,
                    met=teach.met,
                    liked=teach.liked,
                    lexicon=teach.lexicon,
                ),
                3,
            )
            if teach.lexicon is not None:
                about = interests.about(find.bag, find.tokens, teach.lexicon)
                row["about"] = sorted(about, key=lambda code: (-about[code], code))
        out.append((one.chosen_on, row))
    return out


def started_parts(
    ctx: Ctx,
    mine: list[dict[str, Any]],
    opened: Iterable[str] = (),
    collections: dict[str, str] | None = None,
) -> list[parts_module.Part]:
    """The numbered parts this reader has opened (design.md §12, "A suggestion never
    starts a series in the middle", 2026-11-03): every text on their own shelf, a
    catalogue text there or among `opened` (the catalogue ids the page says are finished
    or in Continue), and what the pool knows of the links they built, where it still
    holds them."""
    from ..finds import pool
    from ..weekly.feeds import link_key

    out: list[parts_module.Part] = []
    titled = _collections() if collections is None else collections
    ids = set(opened)
    own = {catalogue_module._key(str(row.get("source") or "")) for row in mine}
    for entry in catalogue_module.everything():
        if entry.id in ids or catalogue_module._key(entry.source) in own:
            part = parts_module.of_entry(entry.english, entry.title, titled.get(entry.id, ""))
            if part is not None:
                out.append(part)
    for row in mine:
        part = parts_module.of_title(str(row.get("title") or ""))
        if part is not None:
            out.append(part)
    if ctx.store is not None:
        links = [
            link_key(str(row.get("source") or ""))
            for row in mine
            if str(row.get("source") or "").startswith(("http://", "https://"))
        ]
        if links:
            out += pool.parts_at(ctx.store, links)
    return out


def _credits_left(ctx: Ctx) -> int | None:
    """The reader's credits left this month, or None where no allowance holds them."""
    from .. import plans
    from ..serve import SECONDS_A_CREDIT

    if ctx.store is None or ctx.person is None or ctx.admin:
        return None
    allowed = ctx.library.allowance(
        paid_plan=plans.paid(ctx.person), owner=ctx.person.id if ctx.person else None
    )
    if allowed is None:
        return None
    used = ctx.store.hours_used(ctx.person.id, ctx.library.month_from_for(ctx.person.id))
    return max(0, int((allowed - used) // SECONDS_A_CREDIT))


ROW_SOURCES: list[tuple[str, RowSource]] = [("find", _finds)]


def _candidates(ctx: Ctx) -> Iterator[tuple[str, catalogue_module.Entry]]:
    """Every candidate from every source, with the source's name; a text two sources
    offer is taken from the first."""
    seen: set[str] = set()
    for origin, source in CANDIDATE_SOURCES:
        for entry in source(ctx):
            if entry.id in seen:
                continue
            seen.add(entry.id)
            yield origin, entry


@dataclass(frozen=True)
class Taught:
    """One reader's learning-value context for one choice (`teaching`)."""

    teach: Teach
    who: Any = None
    useful: Any = None
    narrow: Any = None

    def of(self, index: Any, entry_id: str, fits: bool | str) -> tuple[float | None, int]:
        """A text's learning value, where it fits (`choose.BAND`) and was counted, and
        its interest: 1 on a topic the reader likes or continuing what they started."""
        if fits != choose_module.BAND or self.who is None or self.useful is None:
            return None, 0
        about = learning_module.text_topics(index, entry_id, self.teach.lexicon)
        continuing = self.narrow is not None and entry_id in self.narrow.continuing
        learn = learning_module.value(
            index,
            entry_id,
            self.who,
            self.useful,
            following=self.narrow.following.get(entry_id, ()) if self.narrow else (),
            topics=about,
            lexicon=self.teach.lexicon,
            continuing=continuing,
        )
        interest = int(continuing or bool(set(about) & set(self.teach.liked)))
        return learn, interest


def teaching(
    store: Any,
    person_id: int | None,
    language: str,
    index: Any,
    statuses: Mapping[int, int],
    chances: Any,
    own: Mapping[str, Any],
    finished: set[str],
) -> Taught:
    """What the chooser needs to weigh what each text would teach this reader: the words
    they met and the topics their reading suggests (`finds.interests`), how useful each
    word is, and where they stand in the collections (`learning.narrow`). `own` is the
    catalogue keys (`catalogue._key`) of the texts on their shelf and `finished` the
    catalogue ids the page says they finished; both count as read. A reader with no
    account gets usefulness and the collections alone. Home's card and Your Progress's
    list both ask this, so they weigh alike."""
    from ..finds import interests

    code = language.split("-")[0].lower()
    lexicon = interests.lexicon() if code == "he" else None
    useful = learning_module.usefulness(code)
    met: set[str] = set()
    liked: tuple[str, ...] = ()
    knowledge = getattr(store, "knowledge", None)
    if knowledge is not None and person_id is not None:
        words, _, met = knowledge(person_id, code)
        if lexicon is not None:
            liked = tuple(one.topic for one in interests.inferred(words, met, lexicon))
    teach = Teach(useful=useful, met=frozenset(met), liked=liked, lexicon=lexicon)
    if not index.counts:
        return Taught(teach)
    read = set(finished)
    if own:
        for entry in catalogue_module.everything():
            if catalogue_module._key(str(getattr(entry, "source", "") or "")) in own:
                read.add(str(entry.id))
    narrow = learning_module.narrow(
        ((one.members, one.ordered) for one in catalogue_module.collections()), read
    )
    who = learning_module.reader(index, statuses, chances, met, liked)
    return Taught(teach, who, learning_module.useful_table(index, useful), narrow)


def opened_registers(
    ctx: Ctx, read: Iterable[str] = (), opened: Iterable[str] = ()
) -> frozenset[str]:
    """The older Hebrew registers this reader has asked for (`choose.opened`): "Torah and
    Judaism" on arrival, the registers in `read` (their own texts', or one asked for by
    name), and those of the catalogue texts in `opened` (what the page says they opened or
    finished)."""
    store = getattr(ctx, "store", None)
    person_id = getattr(ctx, "person_id", None)
    asked = getattr(store, "interest", None)
    interests: tuple[str, ...] = ()
    if asked is not None and person_id is not None:
        try:
            interests = tuple(asked(person_id))
        except Exception:  # noqa: BLE001 - a store without the column asks nothing
            interests = ()
    ids = set(opened)
    seen = {entry.register.value for entry in catalogue_module.everything() if entry.id in ids}
    return choose_module.opened(interests, {*read, *seen})


#: The most texts under the floor `suggest_next` answers when asked for them (`under`).
UNDER_MOST = 200


def suggest_next(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """What to read next, chosen by `choose.key` (design.md §12, "What to read next is
    chosen on running words", 2026-10-31): the texts whose running words the reader knows
    90% of and up, the nearest the 94–97% aim first and a real text before a scene; then,
    where nothing fits, the nearest under the floor; then the gentlest not measured.
    Among texts that fit as well, the one whose new words come back first, then one on
    the reader's topics or continuing what they started (design.md §12, "What to read
    next teaches words that come back", 2026-11-01; `teaching`, `learning.py`).

    `instead_of`, a catalogue id, is Home's "Something else": that text is set aside and
    the pick is the next best, of another kind or collection, and topic, where one is as
    good (`choose.alternative`).

    `finds`, where true, adds the pool's web finds (`ROW_SOURCES`, targum-internal#619),
    ranked by the same key; only Home's Read next asks for them.

    `under`, where true, answers only the real texts under the floor, as many as
    `UNDER_MOST`, nearest the floor first: what Home's "Show me something harder" ranks
    from (`finds.button.harder`; design.md §12, 2026-11-02). Nothing else asks for them.
    """
    from .. import choose

    language = str(args.get("language") or ctx.level.language)
    register = str(args.get("register") or "")
    minutes = args.get("max_minutes")
    under = bool(args.get("under"))
    limit = max(1, min(int(args.get("limit") or 5), UNDER_MOST if under else 10))
    # Catalogue ids to leave out — what the page says the reader has finished, which
    # only the browser knows (2026-09-11: the top ten were all finished scenes, and
    # skipping after the cut left nothing). Applied before the cut, so the next one
    # that fits is always in reach.
    skip = {str(one) for one in (args.get("skip") or []) if str(one)}
    # What the page says is finished or in Continue, before "Something else" adds the
    # text it set aside: the parts a reader has opened (`started_parts`).
    opened_ids = set(skip)
    instead_of = str(args.get("instead_of") or "")
    if instead_of:
        skip.add(instead_of)
    mine, shared = _shelf(ctx)
    own = _by_source(mine)
    built = _by_source([*mine, *shared])
    # The reader's interests, as far as the shelf says them: the registers of the
    # texts they brought in themselves. A text in one of those is ranked a little ahead
    # of an equal text in another (2026-09-11: "a text that fits your level and
    # interests, without needing to chat").
    liked = {str(row.get("register") or "") for row in mine if row.get("register")}
    # The older registers this reader has asked for (design.md §12, "An older Hebrew waits
    # until it is asked for", 2026-11-03): the rest wait behind every modern text, because
    # the estimate reads Esther as if it were a modern story.
    registers = opened_registers(ctx, liked | {register}, opened_ids)
    # Where one is kept, how hard each sentence is (targum-internal#320), so a text too
    # hard as a whole can still be offered by the one section that reads at the reader's
    # rung. Hebrew only: the answers are on the ulpan ladder.
    rung = _rung(ctx.level) if language.split("-")[0] == "he" else None
    levels = sentence_level.load() if rung is not None else {}
    # Every catalogue text measured in running words against the reader's marks, from the
    # lemma index's counts; the walk is over small integers (`Index.statuses`).
    index = coverage_module.read_index(catalogue_module.lemmas_path())
    marked = _marked(ctx, language.split("-")[0], {})
    statuses = index.statuses(marked) if index.counts else {}
    # The chooser's own number is the share of running words the reader is *estimated*
    # to know: their marks, and a chance for each word they have not marked (design.md
    # §12, "The chooser estimates the words you have not marked", 2026-11-01). The card
    # still says the marked share.
    known = estimate_module.for_reader(ctx.store, ctx.person_id, language, ctx.level)
    chances = known.chances(index) if index.counts else None
    # What each text would teach this reader (design.md §12, "What to read next teaches
    # words that come back", 2026-11-01; targum-internal#614): its new words that come
    # back, worked out only for the texts that fit, and what it is about.
    taught = teaching(
        ctx.store, ctx.person_id, language, index, statuses, chances, own, skip - {instead_of}
    )
    # Where inside the band this reader's aim sits today, learned from what they finished
    # and set aside (design.md §12, "The aim moves with what you finish", 2026-11-05).
    offset = choose.offset_for(ctx.store, ctx.person_id, language)
    candidates: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    opened_parts: list[parts_module.Part] = []
    collections = _collections()
    shown: tuple[str, str] | None = None
    shown_topic = ""
    for origin, entry in _candidates(ctx):
        key = catalogue_module._key(entry.source)
        # On the language's shelf by any of the languages it is written in, as Your
        # Progress lists it (`touchstones.in_language`; targum-internal#664).
        if not touchstones.in_language(entry, language.split("-")[0]):
            continue
        if instead_of and entry.id == instead_of:
            shown = choose.cluster(_entry_row(entry, None, collections))
            shown_topic = learning_module.main_topic(
                learning_module.text_topics(index, entry.id, taught.teach.lexicon)
            )
        if key in own or entry.id in opened_ids:
            # A part the reader has opened, which lets the part after it be offered.
            done_part = parts_module.of_entry(
                entry.english, entry.title, collections.get(entry.id, "")
            )
            if done_part is not None:
                opened_parts.append(done_part)
        if key in own or entry.id in skip:
            continue
        if register and entry.register.value != register:
            continue
        if minutes is not None and entry.minutes > int(minutes):
            continue
        row = _entry_row(entry, built.get(key), collections)
        # Where the candidate came from, which a recommendation's record will carry
        # (targum-internal#612, #619): the shelf today, a fresh find later.
        row["origin"] = origin
        part = parts_module.of_entry(entry.english, entry.title, collections.get(entry.id, ""))
        if part is not None and not catalogue_module.scene_number(entry.id):
            row[parts_module.FIELD] = part.row()
        tilt = entry.register.value in liked
        running = index.running(entry.id, marked, statuses)
        share: float | None = running.known if running is not None else None
        expected: float | None = None
        if running is not None:
            row["running_share"] = round(running.known, 4)
            if chances is not None:
                expected = index.expected(entry.id, statuses, chances)
        if expected is not None:
            row["expected_share"] = round(expected, 4)
        chosen_on = share if expected is None else expected
        # The one figure every page prints for this text (design.md §12, "A text's figure
        # is our estimate until your marks settle it", 2026-11-04): what the reader marked
        # where that settles it, else our estimate, labelled.
        figure, estimated = estimate_module.shown(share, expected)
        # A copy on the shelf is measured on its own words (`_measure`), and that is the
        # figure the Library prints and Your Progress counts and lists the text by
        # (`Handler._built_shares`; targum-internal#664), so it is the one chosen on here.
        copy = _copy_figure(row)
        if copy is not None:
            chosen_on = figure = copy[0]
            estimated = copy[1]
        medium = choose.medium_of(entry.kind.value, source=entry.source)
        row["fit"] = choose.fit(chosen_on, medium)
        learn, interest = taught.of(index, entry.id, running is not None and row["fit"])
        if learn is not None:
            row["learn"] = round(learn, 3)
        about = learning_module.text_topics(index, entry.id, taught.teach.lexicon)
        if about:
            row["about"] = sorted(about, key=lambda code: (-about[code], code))
        row.pop("estimated", None)
        if figure is not None and estimated and figure > 0:
            percent = level_module.known_percent(figure) or 0
            row["estimated"] = True
            row["known_line"] = level_module.estimated_line(figure)
            row["because"] = row["known_line"]
            row["reason"] = {"key": "suggest.estimated", "share": percent}
        elif figure is not None and (figure > 0 or not entry.difficulty):
            row["known_line"] = level_module.known_line(figure)
            # Said the way the card says it, because a host repeats `because` (prompts.py).
            # `reason` keeps the number for the page's own line, which `because_in` draws.
            row["because"] = row["known_line"] or f"You know {round(figure * 100)}% of its words."
            row["reason"] = {
                "key": "suggest.known",
                "share": level_module.known_percent(figure) or 0,
            }
        elif entry.difficulty:
            # Which Hebrew only for Hebrew: every other language's catalogue rows carry
            # the modern register too, and "modern Hebrew" was said of an Italian talk
            # (2026-09-15). No minutes: the card already says them beside this line.
            which = ""
            if language.split("-")[0] == "he" and entry.register.value in ("modern", "biblical"):
                which = f" {entry.register.value.capitalize()} Hebrew."
            row["because"] = f"{entry.difficulty}% of its words are rare in everyday use.{which}"
            row["reason"] = {
                "key": "suggest.looked-up",
                "share": entry.difficulty,
                "register": which.strip() and entry.register.value,
            }
        else:
            row["because"] = "Not measured yet."
            row["reason"] = {"key": "suggest.unmeasured"}
        waits = choose.held(entry.register.value, registers)
        if waits:
            row["held"] = True
        rank = choose.key(
            chosen_on,
            scene=bool(catalogue_module.scene_number(entry.id)),
            gentle=int(entry.difficulty or 0),
            liked=tilt,
            medium=medium,
            learn=learn or 0.0,
            interest=interest,
            waits=waits,
            offset=offset,
        )
        if under and (row["fit"] != choose.UNDER or catalogue_module.scene_number(entry.id)):
            continue
        # A recording's sections are its parts, cut by targum ("One press gets the whole
        # video, a part at a time", 2026-10-07): a passage there would open part N with
        # part 1 unseen (design.md §12, 2026-11-03), so only a text offers one.
        texted = medium == choose.TEXT
        if levels and rung is not None and key in built and row["on_shelf"] and texted:
            _passage(ctx, row, built[key], rung, levels)
        candidates.append((rank, row))
    started = [*opened_parts, *started_parts(ctx, mine, opened_ids, collections)]
    if under:
        candidates.sort(key=lambda pair: pair[0])
        gated = parts_module.gate([row for _, row in candidates], started)
        return {"suggestions": gated[:limit]}
    if args.get("finds"):
        from ..finds import provider

        if instead_of.startswith(provider.PREFIX):
            shown = provider.CLUSTER
        now = int(time.time() * 1000)
        for origin, row_source in ROW_SOURCES:
            for share, row in row_source(ctx, language, marked, mine, skip, known, taught.teach):
                row["origin"] = origin
                medium = choose.medium_of(str(row.get("kind") or ""))
                row["fit"] = choose.fit(share, medium)
                on_topic = bool(set(row.get("about") or ()) & set(taught.teach.liked))
                rank = choose.key(
                    share,
                    medium=medium,
                    learn=float(row.get("learn") or 0.0),
                    interest=int(on_topic),
                    fresh=choose.freshness(int(row.get("published") or 0), now),
                    offset=offset,
                )
                candidates.append((rank, row))
    candidates.sort(key=lambda pair: pair[0])
    # Never the middle of a series (David, 2026-11-03; design.md §12): a later part only
    # after the part before it, and part 1 in its place where part 1 is here to offer.
    ranks = {id(row): rank for rank, row in candidates}
    candidates = [
        (ranks[id(row)], row) for row in parts_module.gate([row for _, row in candidates], started)
    ]
    if instead_of and candidates:
        at = choose.alternative(candidates, shown, shown_topic)
        candidates.insert(0, candidates.pop(at))
    chosen = [row for _, row in candidates[:limit]]
    # One slot for a passage. A hard book whose third chapter reads at the reader's rung
    # would never reach the cut on its whole-text number — which is the point of asking
    # per sentence. Where nothing chosen carries a passage and something further down
    # does, the best of those takes the last place.
    if len(chosen) > 1 and not any("passage" in row for row in chosen):
        waiting = [row for _, row in candidates[limit:] if "passage" in row]
        if waiting:
            chosen[-1] = max(waiting, key=lambda row: row["passage"]["readable"])
    # Beside the running share, the distinct-form share the Library still shows, for the
    # comparison the change was made on (targum-internal#612): on the chosen rows only.
    for row in chosen:
        distinct = index.against(str(row["id"]), marked)
        if distinct is not None:
            row["distinct_share"] = round(distinct.known, 4)
    return {"suggestions": chosen}


#: The declared rungs that make a Hebrew reader a beginner whose one card is their next
#: scene (design.md §12, "A Hebrew beginner's one card is their next scene", 2026-10-27):
#: aleph or bet, or nothing said at all (bet added by David, 2026-10-28).
SCENE_DECLARED = frozenset({"", "aleph", "bet"})
#: The measured rung at which the scenes are behind a reader: B1, the level of the last
#: series of them. Measured, it outvotes what they said (`level.seed`). Per language, on
#: that language's own ladder: gimel on the ulpan's, B1 on the CEFR's for Russian, whose
#: 114 scenes are A1 and A2 (targum-internal#630, 2026-11-05).
PAST_THE_SCENES = "gimel"
SCENES_PAST: dict[str, str] = {"he": PAST_THE_SCENES, "ru": "B1"}
#: Which series are a language's scenes on home and the Start here shelf, in order: for
#: Hebrew the unprefixed A1 path then the B1 conversations; for Russian its one series.
SCENE_SERIES: dict[str, tuple[str, ...]] = {"he": ("", "he"), "ru": ("ru",)}
#: A scene a reader would follow this much of from their own known words is skipped.
SCENE_KNOWN_ENOUGH = 0.95


def _scene_language(level: Level) -> str:
    return (level.language or "he").split("-")[0].lower()


def scene_reader(level: Level) -> bool:
    """Whether this reader's one card on home is their next scene: Hebrew and Russian,
    the two languages with scenes (targum-internal#630).

    A measured rung decides when there is one: below the language's `SCENES_PAST`, the
    scenes are still ahead. Without one, what they said on arrival does. In Hebrew that
    is aleph, bet, or nothing. The rung a person names is an ulpan rung, which says
    nothing of their Russian, so in Russian only a CEFR rung said below B1 counts, and
    anything else is nothing said."""
    code = _scene_language(level)
    past = SCENES_PAST.get(code)
    ladder = level_module.ladder_for(code)
    if past is None or ladder is None:
        return False
    names = [rung.name for rung in ladder.rungs]
    if level.here is not None:
        here = names.index(level.here.name) if level.here.name in names else 0
        return here < names.index(past)
    if code == "he":
        return level.declared in SCENE_DECLARED
    said = level.declared.upper()
    return said not in names or names.index(said) < names.index(past)


def _scene_order(entry: catalogue_module.Entry) -> tuple[int, int, str]:
    """Scenes 1–100, then 101–240 (one series, numbered on), then the B1 conversations,
    a series of their own (targum#953): numbers never cross a series."""
    series = catalogue_module.scene_series(entry.id)
    return (0 if series == "" else 1, catalogue_module.scene_number(entry.id), entry.id)


def next_scene(ctx: Ctx, skip: Iterable[str] = ()) -> dict[str, Any] | None:
    """A beginner's next scene in the language of `ctx.level`: the first in order not
    finished, not among `skip` (what the page says is finished or already in Continue),
    and not one they would follow `SCENE_KNOWN_ENOUGH` of from their own known words.
    None when every scene is behind them. The row is `suggest_next`'s, with `scene`
    saying whether it is the first.
    """
    left_out = {str(one) for one in skip if str(one)}
    code = _scene_language(ctx.level)
    series = SCENE_SERIES.get(code, ())
    scenes = sorted(
        (
            entry
            for entry in catalogue_module.everything()
            if entry.language.split("-")[0] == code
            and catalogue_module.scene_number(entry.id)
            and catalogue_module.scene_series(entry.id) in series
        ),
        key=_scene_order,
    )
    if not scenes:
        return None
    mine, shared = _shelf(ctx)
    built = _by_source([*mine, *shared])
    collections = _collections()
    for entry in scenes:
        if entry.id in left_out:
            continue
        row = _entry_row(entry, built.get(catalogue_module._key(entry.source)), collections)
        known = row.get("known_share")
        if known is not None and float(known) >= SCENE_KNOWN_ENOUGH:
            continue
        # "Start here" until any scene is finished or under way; "Your next scene" after.
        row["scene"] = {"first": not left_out & {each.id for each in scenes}}
        return row
    return None


#: How many texts `find_text` answers with unless asked, and the most it will.
FIND_LIMIT = 10
FIND_MOST = 20

#: What `find_text` says when it is asked for the reader's own texts on a connection that
#: was not granted the record: a sentence a host can pass on, and what to do instead.
FIND_NOT_SHARED = (
    "This connection doesn't share the reader's own texts. Search without where to look in "
    "the library, or the reader can allow their texts when they connect targum again."
)


def _from(where: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"from": where, **row} for row in rows]


def find_text(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """The connector's one way to find something to read (design.md §12, "The connector
    finds with one tool", 2026-10-06).

    A host handed `search_library`, `search_my_shelf` and `suggest_next` had to pick one
    before it knew what the reader meant, and picked wrong first often enough to be the
    slowest part of "find me X". This answers the question once, by calling those three
    and copying none of their logic, so every row reads exactly as it did from the tool
    it came from, with `from` added to say which half it is.

    - No query: `suggest_next`, ranked for this reader; or, with `where` mine,
      `search_my_shelf`, newest opened first. With `kind`, which `suggest_next` does not
      take, the library's own order instead, gentlest first.
    - A query: the reader's shelf first, then the library, and a library text whose link
      is a shelf row's already shown is left out, because it is the same text twice. Not
      held to the reader's ceiling: a text asked for by name is the one wanted, and
      `search_library` dropping it as too hard answered "we don't have it".

    The record decides the rest. Without it (`Ctx.sees_record`) the reader's shelf is not
    this caller's to see, so `mine` is refused, `both` is the library alone, and nothing
    is ranked by what the reader has read: `suggest_next` was a record tool too.

    targum's own chat is never offered this (`elsewhere`): its page draws each of the
    three results by the tool's name.
    """
    query = " ".join(str(args.get("query") or "").split())
    where = str(args.get("where") or "both").strip().lower()
    if where not in ("mine", "library", "both"):
        where = "both"
    if not ctx.sees_record:
        if where == "mine":
            return {"error": FIND_NOT_SHARED}
        where = "library"
    limit = max(1, min(int(args.get("limit") or FIND_LIMIT), FIND_MOST))
    language = str(args.get("language") or "").strip()
    said = {"language": language} if language else {}
    narrowed = {
        key: args[key] for key in ("register", "kind", "max_minutes") if args.get(key) is not None
    }
    if not query:
        if where == "mine":
            shelf = search_my_shelf(ctx, {**said, "limit": limit})
            return {
                "count": shelf["count"],
                "now": shelf["now"],
                "texts": _from("mine", shelf["texts"]),
            }
        if ctx.sees_record and "kind" not in narrowed:
            # `suggest_next` reads a language as a code and has no "all": leaving it out
            # is the reader's own language, which is what "all" asked of it before.
            named = {} if language.lower() in ("all", "any", "*") else said
            suggested = suggest_next(ctx, {**narrowed, **named, "limit": limit})["suggestions"]
            return {"count": len(suggested), "texts": _from("library", suggested)}
        found = search_library(ctx, {**narrowed, **said, "limit": limit})
        return {"count": found["count"], "texts": _from("library", found["texts"])}
    # A verse of the Torah is a place, not words to match (targum-internal#446): the
    # portion that reads it comes first, open at the verse, and only once.
    verse = _torah_verse(ctx, query) if where != "mine" else None
    out: dict[str, Any] = {"count": 0, "texts": []}
    shown: set[str] = set()
    if where in ("mine", "both"):
        shelf = search_my_shelf(ctx, {"query": query, **said, "limit": limit})
        out["count"] = shelf["count"]
        out["now"] = shelf["now"]
        out["texts"] = _from("mine", shelf["texts"])
        shown = {str(row["reader"]) for row in shelf["texts"] if row.get("reader")}
    if where in ("library", "both"):
        # Asked even when the shelf filled the answer, so `count` still says how many
        # matched in all and a host shown ten knows to narrow.
        found = search_library(
            ctx, {"query": query, **narrowed, **said, "max_looked_up_percent": 100, "limit": limit}
        )
        fresh = [row for row in found["texts"] if not (row["reader"] and row["reader"] in shown)]
        out["count"] += found["count"] - (len(found["texts"]) - len(fresh))
        out["texts"] = [*out["texts"], *_from("library", fresh)][:limit]
    if verse is not None:
        rest = [row for row in out["texts"] if row.get("id") != verse["id"]]
        out["count"] += 1 - (len(out["texts"]) - len(rest))
        out["texts"] = [*_from("library", [verse]), *rest][:limit]
    return out


def _rung(level: Level) -> int:
    """The reader's rung on the ulpan ladder as an index: measured, else the one they said
    on arrival (`level.seed`), else the first."""
    here = level.here or level_module.seed(level)
    if here is None:
        return 0
    names = [one.name for one in level_module.ULPAN]
    return names.index(here.name) if here.name in names else 0


def _passage(
    ctx: Ctx,
    row: dict[str, Any],
    built: dict[str, Any],
    rung: int,
    levels: dict[str, sentence_level.Level],
) -> None:
    """Give a suggestion the section of it that reads at `rung`, where the whole does not.

    Counted here, off the kept per-sentence answers: how many of a section's sentences a
    reader at this rung follows. The model was only ever asked about one sentence at a
    time. `because` says it without a number, the way every suggestion's reason is said.
    """
    folder = ctx.library.shared / str(built.get("name") or "")
    found = sentence_level.best_passage(folder, rung, levels)
    if found is None:
        return
    best, whole = found
    reader = str(row.get("reader") or "")
    row["passage"] = {
        "section": best.number,
        "title": best.title,
        "reader": reader.rsplit("/", 1)[0] + "/" + best.file if reader else "",
        # Shares for the page and the ranking, never for `because`.
        "readable": round(best.share, 2),
        "whole": round(whole, 2),
    }
    row["because"] = f"Try {best.title} first. It's easier than the text as a whole."
    row["reason"] = {"key": "suggest.passage", "title": best.title}


def because_in(row: dict[str, Any], language: str) -> str:
    """A suggestion's reason in `language`, for the reader (targum-internal#287). The
    English `because` stays on the row for the model, which reads the tool's output."""
    from ..serve import said_in

    reason = row.get("reason") or {}
    key = str(reason.get("key") or "")
    if key == "suggest.known":
        return said_in(
            language, "suggest.known", "You know {share}% of its words.", share=reason["share"]
        )
    if key == "suggest.estimated":
        return said_in(
            language,
            "suggest.estimated",
            "You know about {share}% of its words (our estimate).",
            share=reason["share"],
        )
    if key == "suggest.looked-up":
        said = said_in(
            language,
            "suggest.looked-up",
            "{share}% of its words are rare in everyday use.",
            share=reason["share"],
        )
        register = str(reason.get("register") or "")
        if register == "modern":
            said += " " + said_in(language, "suggest.modern-hebrew", "Modern Hebrew.")
        elif register == "biblical":
            said += " " + said_in(language, "suggest.biblical-hebrew", "Biblical Hebrew.")
        return said
    if key == "suggest.passage":
        return said_in(
            language,
            "suggest.passage",
            "Try {title} first. It's easier than the text as a whole.",
            title=reason.get("title") or "",
        )
    if key == "suggest.unmeasured":
        return said_in(language, "suggest.unmeasured", "Not measured yet.")
    return str(row.get("because") or "")


def language_code(value: str) -> str:
    """The code for a language the model named, however it named it.

    The model sends what the refusal said back to it: "English", then "english", then
    "en". Each refusal was a whole model round trip on a turn the reader was waiting on
    (targum-internal#270, a "tech news" turn on 2026-09-14), so a name, a code in any
    case and a regional tag all mean the code. Anything else comes back as it was, and
    the refusal still names what is offered.
    """
    said = value.strip()
    if not said:
        return ""
    code = said.replace("_", "-").split("-")[0].lower()
    if language_name(code) != code:
        return code
    by_name = {language_name(tag).lower(): tag for tag, _ in INTO}
    return by_name.get(said.lower(), said)


#: The fields of `Job.state()` that are dollars. The page never draws them as money, and
#: a host would: it paraphrases whatever it is handed, and "there is no money anywhere
#: inside the product" (design.md §12, "A cost is credits") covers what a host says on
#: targum's behalf. So they stay on the in-app card's state and never leave for a host.
DOLLAR_FIELDS = ("estimate", "meanings", "translation", "transcription")


def _for_host(state: dict[str, Any]) -> dict[str, Any]:
    """A job's state as a host may have it: no dollars, and the credits it uses."""
    out = {key: value for key, value in state.items() if key not in DOLLAR_FIELDS}
    out["credits"] = credits_for(float(state.get("seconds") or 0)) if state.get("audio") else 0
    return out


def quote_build(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Price a text for nothing, and leave a job the reader can press to start.

    The same door `/prepare` opens for the Add page, with the same refusals in the same
    words: the pair of languages has to be one an upload has been taken end to end in,
    and one this account said it reads. What comes back is `Job.state()` verbatim —
    the page draws its card from that, and the card's button posts `/build`.
    """
    wanted, refused = _wanted_language(ctx, args)
    if refused:
        return {"error": refused}

    payload: dict[str, Any] = {**BUILD_OPTIONS, "to": wanted}
    if ctx.via:
        payload["via"] = ctx.via
    catalogue_id = str(args.get("catalogue_id") or "").strip()
    source = str(args.get("source") or "").strip()
    if catalogue_id:
        entry = catalogue_module.by_id(catalogue_id)
        if entry is None:
            return {"error": "No text in the library has that id."}
        mine, shared = _shelf(ctx)
        built = _by_source([*mine, *shared]).get(catalogue_module._key(entry.source))
        if built is not None:
            return {
                "already_built": True,
                "reader": built["reader"],
                "note": "It is on their shelf already. Give the reader the link in `reader`.",
            }
        source = entry.source
        payload.update(
            {
                "source": source,
                "from": entry.language,
                "translations": [rendering.source for rendering in entry.translations],
            }
        )
    elif source:
        # A link or a fetcher's identifier (`gutenberg:…`, `wikisource:…`). Anything else
        # would be read as a file on the server — including a path with a colon in it,
        # which the looser check this replaced let through. `ingest.fetchable` is the
        # one rule the Add page's door keeps too.
        from ..ingest import fetchable

        if not fetchable(source) and catalogue_module.matching(source) is None:
            if urlparse(source).scheme in ("http", "https"):
                return {"error": "That link has no address in it."}
            return {"error": "Give a link, or a library text's id."}
        already = catalogue_module.matching(source)
        if already is not None and already.translations:
            mine, shared = _shelf(ctx)
            built = _by_source([*mine, *shared]).get(catalogue_module._key(already.source))
            row = _entry_row(already, built)
            row["note"] = (
                "In the library already, with a translation somebody published — better "
                "than a machine one. Quote it by catalogue_id instead."
            )
            return {"in_library": row}
        payload["source"] = source
    else:
        return {"error": "Say what to build: a link, or a library text's id."}
    return _quote(ctx, source, payload)


def _wanted_language(ctx: Ctx, args: dict[str, Any]) -> tuple[str, str]:
    """The language a quote translates into, or why not: `quote_build`'s own rule."""
    offered = {code for code, _ in INTO}
    reads = (ctx.reads & offered) or offered
    wanted = language_code(str(args.get("to") or "")) or (
        "en" if "en" in reads else sorted(reads)[0]
    )
    if wanted not in offered:
        names = ", ".join(f"{language_name(code)} ({code})" for code in sorted(offered))
        return "", f"targum translates into {names}."
    if wanted not in reads:
        return "", (
            f"{language_name(wanted)} isn't one of the reader's languages. They "
            "can add it on targum, under Your languages."
        )
    return wanted, ""


def _quote(ctx: Ctx, source: str, payload: dict[str, Any]) -> dict[str, Any]:
    """A job for `source`, priced and left for the reader to press. Never claimed here."""
    from ..serve import Job

    job = Job(
        id=secrets.token_hex(8),
        source=source,
        options=payload,
        owner=ctx.person_id,
        admin=ctx.admin,
        home=ctx.home,
    )
    ctx.library.jobs[job.id] = job
    ctx.library.remember(job)
    ctx.library.prepare(job)
    ctx.library.remember(job)
    state = job.state()
    if ctx.press_at:
        # No page of ours to draw a card on, so the press comes back as a link to one
        # (targum-internal#80). The seam is unchanged: `/build/<id>` shows the quote and
        # one button, `Handler._build` is still the only path to `Library.claim`, and
        # what the model holds is a URL rather than a way to spend.
        state = _for_host(state)
        state["open"] = f"{ctx.press_at}/build/{job.id}"
        return {
            "quote": state,
            "note": (
                "Give the reader the link in `open`, on a line of its own, and say in ONE "
                "sentence what the text is. If `credits` is more than 0, say it uses that "
                "many credits; never say money. If `parts` is more than 1, those credits "
                "are the whole of it, and each part is made as they reach it. They confirm "
                "it on targum's own page, and you cannot. Don't describe the page, don't "
                "tell them to press anything, and don't call this a quote, a price or a "
                "build."
                if state["stage"] == "ready"
                else "We can't get this text ready now. Tell the reader why in one plain "
                "sentence, from `error` or `blocked`."
            ),
        }
    return {
        "quote": state,
        # One sentence, because the card says the rest (targum-internal#236). Asked to say
        # what the text is and how long it takes, the model narrated the card beside it —
        # its length, the share the reader knows, "press it" — and a reply that handed
        # over a text ran to three sentences and 58 Hebrew words on 2026-09-15.
        "note": (
            "The page shows the reader a card from this with a button; pressing it gets "
            "the text ready, and you cannot press it. The card already shows how long it "
            "is and how much of it the reader knows. Introduce it in ONE sentence — what "
            "the text is, in their time if you say how long, never in money, never as a "
            "build — and stop: do not repeat the card or tell them to press it. One card "
            "in a reply."
            if state["stage"] == "ready"
            else (
                "This cannot be made ready now; the card says why. Tell the reader plainly, "
                "in one sentence."
            )
        ),
    }


#: The most a reader may paste into a host for one text, in characters: about a long
#: chapter. Longer goes in as a file on targum's own Add page, where it is read in parts.
MOST_PASTED = 60_000
#: The fewest worth a text of its own. Less is a phrase, and `how_to_talk` is for that.
FEWEST_PASTED = 40


def build_from_text(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Text the reader pasted into the host, made a text of theirs (targum-internal#406).

    The Add page's pasted door, with the host as the hand that carries the words: they are
    written as a file in the reader's own uploads, exactly where a dropped file lands, and
    quoted the way `quote_build` quotes a link. Nothing is spent here. The quote comes back
    as a link to targum's own page, and the reader presses there or not at all.

    The words are the reader's own import, kept in their home and never shared or put on
    a shelf, so a pasted page somebody owns stays theirs to read and nobody else's.
    """
    if ctx.person is None:
        return {"error": "Pasted text needs an account: it becomes one of the reader's texts."}
    text = str(args.get("text") or "").strip()
    if len(text) < FEWEST_PASTED:
        return {"error": "That's too short to make a text of. Paste a paragraph or more."}
    if len(text) > MOST_PASTED:
        return {
            "error": "That's longer than targum takes through a chat. The reader can save it "
            "as a .txt file and add it on targum's own Add page."
        }
    wanted, refused = _wanted_language(ctx, args)
    if refused:
        return {"error": refused}

    title = " ".join(str(args.get("title") or "").split())[:80]
    # The file's name becomes the text's title, so it is a name and never a path.
    named = " ".join(re.sub(r"[^\w\s.-]", "", title).split()).strip(" .") or "Pasted text"
    folder = ctx.home / "uploads" / secrets.token_hex(8)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{named}.txt"
    path.write_text(text + "\n", encoding="utf-8")
    payload: dict[str, Any] = {**BUILD_OPTIONS, "to": wanted, "source": str(path)}
    if ctx.via:
        payload["via"] = ctx.via
    return _quote(ctx, str(path), payload)


def _own_folder(ctx: Ctx, given: str) -> tuple[str, Path] | None:
    """One of the reader's own texts, named the way a tool hands it over: its shelf
    name, its reader link, or the short link the connector wrote (`shorten`)."""
    name = given.strip()
    short = re.search(r"/r/([a-z0-9]{8})(?:/|$|\?)", name)
    if "/reader/" in name:
        name = _folder_of(name[name.index("/reader/") :])
    elif short is not None:
        try:
            names = sorted(child.name for child in ctx.home.iterdir() if child.is_dir())
        except OSError:
            names = []
        name = next((one for one in names if short_key(one) == short.group(1)), "")
    if not name:
        return None
    from ..serve import Library

    folder = Library.within(ctx.home, name)
    return (name, folder) if folder is not None else None


def quote_voice(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Audio of one section of a text, as a link (targum-internal#407).

    Decided by David on 2026-10-07: quote and press, in credits, the same as a build. So
    nothing is made here and nothing is claimed. The link opens the section on targum
    with its own "Hear this section" offer showing what it uses, and the reader's press
    there is `/voice`, the door the reader has had since targum-internal#246: claimed
    through `Library.claim_turn`, inside the box ceiling, settled to the clip's seconds.
    A section that has audio already is just a link to it.
    """
    from .. import speech
    from ..audio import manifest as manifest_module
    from ..models import SegmentedDocument
    from ..models import read_artifact as read
    from ..render import split_sections
    from ..serve import SECONDS_A_CREDIT

    if ctx.person is None:
        return {"error": "Hearing a text needs an account: it is one of the reader's texts."}
    found = _own_folder(ctx, str(args.get("text") or ""))
    if found is None:
        return {
            "error": "That isn't one of the reader's own texts. Texts on the shared shelf "
            "come with their recording, or without one."
        }
    name, folder = found
    segmented = read(SegmentedDocument, folder / "segments.json")
    if segmented is None:
        return {"error": "That text isn't ready yet."}
    if not speech.speaks(segmented.language):
        return {"error": "targum can't read this language aloud yet."}
    sections = split_sections(segmented)
    try:
        number = int(args.get("section") or 1)
    except (TypeError, ValueError):
        number = 1
    section = next((one for one in sections if one.number == number), None)
    if section is None:
        return {"error": f"That text has sections 1 to {len(sections)}."}
    page = "index.html" if len(sections) == 1 else section.filename
    link = f"{ctx.press_at}/reader/{quote(name)}/reader/{page}"
    kept = manifest_module.load(folder)
    part = kept.part_for(section.segment_ids) if kept is not None else None
    if part is not None and part.audio:
        return {
            "recorded": True,
            "open": link,
            "note": "That section has its audio already. Give the reader the link in "
            "`open`, on a line of its own.",
        }
    if not speech.priced():
        return {"error": "targum can't read aloud right now."}
    wanted = set(section.segment_ids)
    seconds = hebrew_module.seconds_for(
        hebrew_module.words_in(
            *(segment.text for segment in segmented.segments if segment.id in wanted)
        )
    )
    return {
        "voice": {
            "title": section.title,
            "section": number,
            # Rounded up: a credit is a minute, and part of one is still one used.
            "credits": max(1, math.ceil(seconds / SECONDS_A_CREDIT)),
            "open": f"{link}?hear=1",
        },
        "note": (
            "Give the reader the link in `open`, on a line of its own, and say in ONE "
            "sentence that it is this section read aloud and uses about that many "
            "credits; never say money. They confirm it on targum's own page, and you "
            "cannot. Don't describe the page or tell them to press anything."
        ),
    }


def quote_rewrite(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """One of the reader's own texts written again at their level, as a link
    (targum-internal#535).

    Nothing is priced, made or claimed here, the way `quote_voice` makes nothing: the
    link opens the text on targum with its "Rewrite at my level" offer open, saying the
    level and what it uses, and the reader's press there is `/text/rewrite`, claimed
    through `Library.press`. The model never spends.
    """
    from .. import correct as correct_module
    from .. import rewrite as rewrite_module
    from ..models import Document
    from ..models import read_artifact as read

    if ctx.person is None:
        return {"error": "Rewriting a text needs an account: it is one of the reader's texts."}
    found = _own_folder(ctx, str(args.get("text") or ""))
    if found is None or not correct_module.own_folder(found[1]):
        return {
            "error": "That isn't one of the reader's own texts. targum rewrites only texts "
            "the reader brought."
        }
    name, folder = found
    document = read(Document, folder / "document.json")
    if document is None:
        return {"error": "That text isn't ready yet."}
    if not rewrite_module.rewrites(document.language):
        return {"error": "targum rewrites texts in Hebrew, French, Russian and Italian."}
    if rewrite_module.refused(rewrite_module.licence_of(folder)):
        return {"error": "That text's licence doesn't allow changing it."}
    written = rewrite_module.for_reader(ctx.level)
    return {
        "rewrite": {
            "title": document.title or name,
            "level": rewrite_module.label(written, ctx.language),
            "credits": 0,
            "open": f"{ctx.press_at}/reader/{quote(name)}/reader/index.html?rewrite=1",
        },
        "note": (
            "Give the reader the link in `open`, on a line of its own, and say in ONE "
            "sentence that it writes this text again at their level as a new text of "
            "theirs, and uses none of their credits. They confirm it on targum's own "
            "page, and you cannot. Don't describe the page or tell them to press anything."
        ),
    }


#: How many texts one set may hold: design.md §12's cap, and the playlist's own.
MOST_IN_SET = 20
#: How many texts one set may hold: design.md §12's cap, and the playlist's own.
MOST_IN_SET = 20


def _folder_of(reader: str) -> str:
    """A reader's folder name from its address, `/reader/<name>/reader/index.html`."""
    return unquote(reader.removeprefix("/reader/").split("/")[0])


def _quote_item(
    ctx: Ctx, alone: Ctx, item: dict[str, Any], titles: dict[str, str]
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Quote one text for a playlist, the way `quote_set` quotes each of its items and
    `add_to_playlist` quotes one that is not made yet: an item to hold, or a refusal
    with its reason. `alone` is `ctx` with no press link, because the set's page is the
    only press. Nothing is claimed.

    A text already on a shelf is kept under its own title, not its folder's name: the
    model sends what it was shown, and "במעלית-he" reached /set and /playlists live
    (2026-09-24). `titles` is the shelf's, read once per call and only if some item turns
    out to be built already."""
    from ..render.builder import credits_of

    asked = {key: item[key] for key in ("source", "catalogue_id", "to") if item.get(key)}
    said = quote_build(alone, asked)
    if "in_library" in said:
        # A published translation beats a machine one; quote that instead.
        said = quote_build(alone, {**asked, "catalogue_id": said["in_library"]["id"]})
    title = " ".join(str(item.get("title") or "").split())
    if said.get("already_built"):
        folder = _folder_of(str(said.get("reader") or ""))
        if not titles:
            mine, shared = _shelf(ctx)
            titles.update(
                {
                    str(row["name"]): str(row.get("title") or "")
                    for row in [*shared, *mine]
                    if row.get("title") and row.get("title") != row.get("name")
                }
            )
            # Marks the shelf as read, so a shelf with no titles is not read again.
            titles.setdefault("", "")
        entry = catalogue_module.by_id(str(asked.get("catalogue_id") or ""))
        given = "" if title == folder else title
        real = titles.get(folder) or given or (entry.title if entry else "") or folder
        return {"title": real, "reader": folder}, {}
    quote = said.get("quote")
    if not quote or quote.get("stage") != "ready":
        why = said.get("error") or (quote or {}).get("error") or (quote or {}).get("blocked")
        return None, {"source": asked.get("source") or asked.get("catalogue_id") or "", "why": why}
    credits = credits_of(float(quote.get("seconds") or 0)) if quote.get("audio") else 0
    return (
        {
            "title": title or str(quote.get("title") or ""),
            "job": str(quote["id"]),
            "known_line": quote.get("known_line") or "",
            "seconds": quote.get("seconds") or 0,
            "audio": bool(quote.get("audio")),
            "credits": credits,
        },
        {},
    )


def quote_set(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Price a named set of texts as one, and leave one press for all of them (#365).

    design.md §12, "A playlist is swiped, and one press takes the set": each item is an
    ordinary quote — `quote_build`, with its refusals in its words — and the set is a
    playlist holding their jobs. The press is `/set/<id>` on a page of ours, and it claims
    every text or none. A playlist or channel *address* is still refused item by item by
    its door's own guard; a set is a list somebody wrote out, never somebody else's list.
    """
    if ctx.person is None or ctx.store is None:
        return {"error": "A set needs an account."}
    items = args.get("items") or []
    if not isinstance(items, list) or not items:
        return {"error": "Give the texts for the set: a link or a library id each."}
    if len(items) > MOST_IN_SET:
        return {"error": f"A set holds at most {MOST_IN_SET} texts. Send fewer."}
    name = " ".join(str(args.get("name") or "").split()) or "Playlist"
    # Each item quoted as the chat quotes one, with no press link of its own: the set's
    # is the only press.
    alone = replace(ctx, press_at="")
    titles: dict[str, str] = {}
    held: list[dict[str, Any]] = []
    refused: list[dict[str, Any]] = []
    # The same text named twice in one set is held once, and priced once (2026-09-25).
    seen: set[object] = set()
    for raw in items:
        item = raw if isinstance(raw, dict) else {"source": str(raw)}
        one, why = _quote_item(ctx, alone, item, titles)
        if one is None:
            refused.append(why)
            continue
        key = one.get("reader") or (_text_of(ctx, str(one["job"])) or ("", "", one["job"]))[:2]
        if key in seen:
            continue
        seen.add(key)
        # A playlist keeps to one language (David, 2026-10-12): the set's is its first
        # text's, and a text in another is refused with its reason.
        if not ctx.library.fits_playlist(
            ctx.home, {"items": held}, one.get("reader"), one.get("job")
        ):
            refused.append(
                {
                    "source": item.get("source") or item.get("catalogue_id") or one["title"],
                    "why": "It is in another language from the set's first text, and a "
                    "playlist holds texts in one language.",
                }
            )
            continue
        held.append(one)
    if not held:
        return {"error": "Nothing in that set can be made now.", "refused": refused}
    made = ctx.store.make_playlist(
        ctx.person.id, name, made_by="connector" if ctx.press_at else "chat"
    )
    if made is None:
        return {"error": _too_many_playlists(ctx)}
    for one in held:
        ctx.store.add_to_playlist(
            ctx.person.id,
            int(made["id"]),
            one["title"],
            reader=one.get("reader"),
            job=one.get("job"),
        )
    link = f"{ctx.press_at}/set/{made['id']}"
    note = (
        "Give the reader the link in `open`, on a line of its own, and say in ONE "
        "sentence what the set is. They press it on targum's own page, where every "
        "text is listed and they can untick any; you cannot press it. Name anything "
        "in `refused` in one short sentence, with its reason."
    )
    if not ctx.via and not ctx.press_at:
        # targum's own chat draws the set as a card of its own — its texts, their
        # credits and its button — so the model says what it is and nothing more
        # (targum-internal#735: it called a bare link "the card", then sent the reader
        # looking for it at the top of the chat).
        note = (
            "The page shows the reader this set as a card listing its texts and their "
            "credits, with its own button to the page where they confirm it; you cannot "
            "press it. Say in ONE sentence what the set is, and do not write its link or "
            "list its texts again. Name anything in `refused` in one short sentence, with "
            "its reason."
        )
    return {
        "set": {
            "id": made["id"],
            "name": made["name"],
            "items": held,
            "credits": sum(int(one.get("credits") or 0) for one in held),
            "refused": refused,
        },
        "open": link,
        "note": note,
    }


def quote_conversation(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Write this conversation down and price reading it back — the same card as a build.

    Always this conversation, from `ctx`, never one named in an argument. The file lands
    in the reader's own home under `chats/`, addressed by path so its cache key carries
    the owner (`chat/transcript.py` says why that matters), and the quote is `Library.
    prepare` on it like any other text: the English is carried, so nothing is bought
    for translation; the words are glossed like any text's. The reader presses.
    """
    from ..serve import Job
    from . import transcript

    if ctx.store is None:
        return {"error": "No store to read the conversation from."}
    reader = "you"
    if ctx.person is not None:
        reader = str(ctx.store.profile(ctx.person).get("name") or "") or "you"
    # In the conversation's own language (targum-internal#280): `ctx.level` is read in the
    # language the conversation was opened in (`Chats.context`).
    held_in = (ctx.level.language or "he").split("-")[0].lower()
    into = ctx.language
    path, kept, dropped = transcript.write(ctx.store, ctx.home, ctx.chat_id, reader, held_in, into)
    if kept < 2:
        return {
            "error": f"Nothing to read back yet. Talk a little first, in {language_name(held_in)}.",
            "lines": kept,
        }
    job = Job(
        id=secrets.token_hex(8),
        source=str(path),
        # Into the language the reader reads (targum-internal#243): the "= " lines
        # were written in it, and the pipeline carries them whole.
        options={
            **BUILD_OPTIONS,
            "to": into,
            "from": held_in,
        },
        owner=ctx.person_id,
        admin=ctx.admin,
        home=ctx.home,
    )
    ctx.library.jobs[job.id] = job
    ctx.library.remember(job)
    ctx.library.prepare(job)
    ctx.library.remember(job)
    ctx.store.chat_saved(ctx.chat_id, job.id)
    state = job.state()
    note = (
        f"The page shows the reader a card for {kept} lines; the reader presses it, and the "
        "conversation opens on their shelf as a text with every word tappable. Say so in "
        "ONE sentence, in their time, never in money, and stop: the card says the rest."
    )
    if dropped:
        note += (
            f" {dropped} of their turns had no {language_name(held_in)} recast and are not in "
            "the record; "
            "say so plainly."
        )
    return {"quote": state, "lines": kept, "dropped": dropped, "note": note}


def credits_for(seconds: float) -> int:
    """Seconds of audio or video in the unit the reader is told: a credit is a minute
    (design.md §12, "A cost is credits, and a credit is a minute")."""
    from ..serve import SECONDS_A_CREDIT

    return round(max(0.0, float(seconds or 0)) / SECONDS_A_CREDIT)


#: What a balance is said beside, wherever one is: the rate, so a credit is never a
#: number somebody has to convert from memory.
CREDIT_RATE = (
    "One credit is one minute of audio or video: {month} credits a month is {hours} hours. "
    "Chatting and reading text are included."
)


def my_hours(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """The month's credits, in the only unit a reader is ever told about.

    Named `my_hours` because hosts already connected call it by that name; what it says
    is credits (design.md §12, 2026-09-23), and its title says so too.
    """
    from .. import plans

    allowed = ctx.library.allowance(
        paid_plan=plans.paid(ctx.person), owner=ctx.person.id if ctx.person else None
    )
    used = (
        ctx.store.hours_used(ctx.person_id, ctx.library.month_from_for(ctx.person_id))
        if ctx.store is not None
        else 0.0
    )
    month = None if allowed is None else credits_for(allowed)
    return {
        "credits_used": credits_for(used),
        "credits_a_month": month,
        "credits_left": None if allowed is None else credits_for(max(0.0, allowed - used)),
        "month_ends": ctx.library.month_ends_for("en", ctx.person_id),
        "note": (
            "No monthly limit on this account."
            if allowed is None
            else CREDIT_RATE.format(month=month, hours=f"{allowed / 3600:g}")
        )
        + " Say it in credits, never in money.",
    }


# -- playlists (targum-internal#364) ---------------------------------------------------


def _playlist_link(ctx: Ctx, playlist_id: int, items: list[dict[str, Any]]) -> str:
    """Where a playlist opens: its first ready text, carrying the list and its place in
    it so the reader swipes on to the next (`playlists.js`'s `listed`), or the playlists
    page while nothing in it is ready. Absolute over the connector, like every link."""
    first = next((one for one in items if one.get("reader") and not one.get("failed")), None)
    if first is None:
        return f"{ctx.press_at.rstrip('/')}/playlists"
    at = reader_url(str(first["reader"]), ctx.press_at)
    return f"{at}?list={playlist_id}&at={int(first.get('position') or 0)}"


def quote_subscription(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """What subscribing to something would be, and the link to targum's page where the
    reader confirms it (design.md §12, "A monthly cap is the second press that lasts" and
    "A third card, the offer", 2026-10-09).

    A series, a news topic, one outlet, a YouTube channel or a podcast. It reads the
    source — a channel through the Data API, a podcast through its feed — and writes
    nothing: no row, no cap, no job. The cap is chosen on the confirm page by the reader,
    and the model cannot choose it, press it, raise it or resume anything.
    """
    from urllib.parse import urlencode

    from .. import plans
    from .. import subscriptions as subscriptions_module
    from ..accounts import SUB_BUILDS, SUB_KINDS
    from ..errors import TargumError

    if ctx.person is None or ctx.store is None:
        return {"error": "Subscribing needs an account."}
    kind = str(args.get("kind") or "").strip()
    given = str(args.get("source") or args.get("key") or "").strip()
    if kind not in SUB_KINDS or not given:
        return {
            "error": "Say what to subscribe to: kind, and a source (a channel's or a "
            "podcast's address) or a key (a series' id, a topic or an outlet)."
        }
    language = (
        language_code(str(args.get("language") or ""))
        or (ctx.level.language or "he").split("-")[0].lower()
    )
    try:
        offer = subscriptions_module.describe(
            kind, given, language=language, ui=ctx.language or "en"
        )
    except TargumError as refusal:
        return {"error": refusal.message}
    except Exception:  # noqa: BLE001 - a source that would not answer
        return {"error": "We couldn't reach it just now. Try again in a moment."}
    held = ctx.store.subscription_for(ctx.person.id, offer["kind"], offer["key"])
    if held is not None and held["state"] != "off":
        return {
            "subscribed": True,
            "open": f"{ctx.press_at}/subscriptions/{int(held['id'])}",
            "note": "The reader is subscribed already. Give them the link in `open`, on a "
            "line of its own; it is where they change it.",
        }
    if offer["kind"] in SUB_BUILDS and not plans.builds_by_itself(ctx.person):
        return {"error": "Channels and podcasts come with a plan. Series and news are free."}
    field = "source" if offer["kind"] in SUB_BUILDS else "key"
    query = {
        "kind": offer["kind"],
        field: offer["source"] if field == "source" else offer["key"],
        "via": "connector" if ctx.press_at else "chat",
    }
    if offer["kind"] == "topic":
        query["language"] = offer["language"]
    shown = {
        "kind": offer["kind"],
        "name": offer["name"] or offer["key"],
        "language": offer["language"],
        "per_week": offer["perWeek"],
        "credits_each": offer["creditsEach"],
        "builds": offer["builds"],
        "free": not offer["builds"],
    }
    if offer["kind"] == "topic":
        shown["outlets"] = offer["outlets"]
    return {
        "subscription": shown,
        "open": f"{ctx.press_at}/subscribe?{urlencode(query)}",
        "note": (
            "Give the reader the link in `open`, on a line of its own, and say in ONE "
            "sentence what it is and how often something new comes out. "
            + (
                "If `credits_each` is more than 0, say a new one usually uses about that many "
                "credits and that they choose a monthly cap; never say money. "
                if offer["builds"]
                else "It is free. "
            )
            + "They confirm it on targum's own page, and you cannot."
        ),
    }


def my_playlists(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """The reader's playlists, and what is in each, in order, each with its own link."""
    if ctx.store is None or ctx.person is None:
        return {"error": "This needs an account."}
    out = []
    for row in ctx.store.playlists(ctx.person.id):
        found = ctx.store.playlist(ctx.person.id, int(row["id"])) or {}
        items = list(found.get("items") or [])
        out.append(
            {
                "name": row["name"],
                "open": _playlist_link(ctx, int(row["id"]), items),
                "texts": [
                    {
                        "title": item["title"],
                        "reader": (
                            reader_url(str(item["reader"]), ctx.press_at)
                            if item.get("reader")
                            else None
                        ),
                        "ready": bool(item.get("reader")) and not item.get("failed"),
                    }
                    for item in items
                ],
            }
        )
    return {"count": len(out), "playlists": out}


def _text_of(ctx: Ctx, job_id: str) -> tuple[str, str, str] | None:
    """What a quoted job is a job *for*: its source's key, the language it goes into, and
    the folder it was built into if it has been. None for a job this box no longer
    holds, which cannot then be compared and is left alone."""
    job = ctx.library.jobs.get(job_id)
    if job is None:
        return None
    into = str((job.options or {}).get("to") or "")
    return catalogue_module._key(job.source), into, _folder_of(job.reader or "")


def _already_in(ctx: Ctx, playlist_id: int, one: dict[str, Any]) -> dict[str, Any] | None:
    """The answer when the text is in that playlist already, or None when it is not.

    Asked twice for the same link, a model quoted it twice and the playlist held it twice
    (2026-09-25): each quote is a new job, so the store's own check — which knows readers,
    not jobs — let both in. A text is the same text when it is the same folder, or the same
    source going into the same language, whether the one already there is still waiting,
    being made, or made. Nothing is added and nothing is quoted again."""
    assert ctx.store is not None and ctx.person is not None
    found = ctx.store.playlist(ctx.person.id, playlist_id) or {}
    items = list(found.get("items") or [])
    new = _text_of(ctx, str(one["job"])) if one.get("job") else None
    for item in items:
        same = bool(one.get("reader")) and item.get("reader") == one["reader"]
        if not same and item.get("job") and not item.get("failed"):
            old = _text_of(ctx, str(item["job"]))
            if old is not None:
                if new is not None:
                    same = old[:2] == new[:2]
                elif one.get("reader"):
                    same = bool(old[2]) and old[2] == one["reader"]
        if same:
            waiting = bool(item.get("job")) and not item.get("reader")
            return {
                "playlist": found.get("name") or "",
                "already_in": item.get("title") or one.get("title") or "",
                "open": (
                    f"{ctx.press_at}/set/{playlist_id}"
                    if waiting
                    else _playlist_link(ctx, playlist_id, items)
                ),
                "note": "It is in that playlist already, so nothing was added. Say so in "
                "one sentence and give the link in `open`.",
            }
    return None


def add_to_playlist(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Put a text into one of the reader's playlists, making the playlist if there is
    none by that name.

    The text is one of three things: `text`, a name from the reader's shelf, which costs
    nothing; or `source` / `catalogue_id`, a text that may not be made yet, quoted the way
    an item of a set is (design.md §12, amended 2026-09-25). A quoted text joins the list
    unclaimed, and the set's page, `/set/<id>`, is where the reader presses it — the press
    there claims only what is still waiting, so nothing already made is charged again.
    Nothing here claims or spends."""
    if ctx.store is None or ctx.person is None:
        return {"error": "This needs an account."}
    wanted = " ".join(str(args.get("playlist") or "").split())
    text = str(args.get("text") or "").strip()
    source = str(args.get("source") or "").strip()
    catalogue_id = str(args.get("catalogue_id") or "").strip()
    if not wanted:
        return {"error": "Name the playlist."}
    if sum(1 for one in (text, source, catalogue_id) if one) != 1:
        return {
            "error": "Give exactly one of: text (the name of a text on their shelf), source "
            "(a link) or catalogue_id."
        }
    one: dict[str, Any]
    if text:
        mine, shared = _shelf(ctx)
        # Only what is on this reader's shelf, by the name its shelf row gave it: the
        # model cannot put somebody else's text into a list by naming it.
        row = next((found for found in [*mine, *shared] if str(found["name"]) == text), None)
        if row is None:
            return {
                "error": "That text isn't on the reader's shelf. Find its name among their own "
                "texts, or pass it as source or catalogue_id."
            }
        one = {"title": str(row.get("title") or text), "reader": text}
    else:
        item = {
            key: args[key] for key in ("source", "catalogue_id", "title", "to") if args.get(key)
        }
        held, refused = _quote_item(ctx, replace(ctx, press_at=""), item, {})
        if held is None:
            return {"error": refused.get("why") or "That text can't be added now."}
        one = held
    person = ctx.person.id
    existing = next(
        (found for found in ctx.store.playlists(person) if found["name"].lower() == wanted.lower()),
        None,
    )
    if existing is not None:
        there = _already_in(ctx, int(existing["id"]), one)
        if there is not None:
            return there
        # A playlist keeps to one language (David, 2026-10-12).
        found = ctx.store.playlist(person, int(existing["id"])) or {}
        if not ctx.library.fits_playlist(ctx.home, found, one.get("reader"), one.get("job")):
            from ..translate.prompts import language_name

            language = language_name(ctx.library.playlist_language(ctx.home, found))
            return {
                "error": f"{existing['name']} is in {language}, and a playlist holds texts "
                "in one language. Add it to a playlist in its own language, or start one."
            }
    from ..accounts import MOST_IN_PLAYLIST

    # Twenty, or the whole course for a course's own playlist (design.md §12, 2026-11-07):
    # the one rule the page and targum's own sets use. A new playlist's first text is
    # under either.
    most = MOST_IN_PLAYLIST
    if existing is not None:
        most = ctx.library.playlist_most(ctx.home, found, one.get("reader"), one.get("job"))
    if existing is None:
        existing = ctx.store.make_playlist(
            person, wanted, made_by="connector" if ctx.press_at else "chat"
        )
        if existing is None:
            return {"error": _too_many_playlists(ctx)}
    added = ctx.store.add_to_playlist(
        person,
        int(existing["id"]),
        one["title"],
        reader=one.get("reader"),
        job=one.get("job"),
        most=most,
    )
    if added is None:
        return {"error": f"That playlist holds {most} texts, the most it can. Start another."}
    if one.get("job"):
        return {
            "playlist": existing["name"],
            "added": one["title"],
            "known_line": one.get("known_line") or "",
            "credits": one.get("credits") or 0,
            "open": f"{ctx.press_at}/set/{existing['id']}",
            "note": (
                "Give the reader the link in `open`, on a line of its own, and say in ONE "
                "sentence that it's in the playlist and that pressing Confirm there gets "
                "only this text ready; what is already made is not charged again. You "
                "cannot press it."
            ),
        }
    found = ctx.store.playlist(person, int(existing["id"])) or {}
    return {
        "playlist": existing["name"],
        "added": one["title"],
        "open": _playlist_link(ctx, int(existing["id"]), list(found.get("items") or [])),
    }


# -- finding things out there -----------------------------------------------------------

#: Hebrew letters, for saying how much of a page is Hebrew before anybody pays to read it.
_HEBREW = frozenset(chr(code) for code in range(0x05D0, 0x05EB))

#: How many searches one turn may make. Three was "a question answered; more is
#: browsing", and it was also what a reader called stingy (2026-09-08): a Hebrew question
#: on the whole web is often two searches to find the ground and two more to find the
#: text. Six is a cent apiece at most, inside the turn's own meter.
WEB_SEARCH_USES = 6

#: Where the search would stand if it could, and it cannot.
#:
#: The search wants to look from Israel: an unlocalised search run from a server in
#: Germany answers a Hebrew question with the English-language coverage of Israel rather
#: than with Israeli writing about the thing asked about. `user_location` is the API's
#: setting for exactly that, and **it does not take Israel.** Measured against the live
#: endpoint on 2026-09-08:
#:
#:     IL  400  Country code IL is not supported.
#:     CY  400  Country code CY is not supported.
#:     EG  400  Country code EG is not supported.
#:     US  200      GB  200      DE  200      (none)  200
#:
#: So this is not a value to correct, it is a door that is shut. Sending `IL` is a 400 on
#: *every* turn — the whole conversation, not the search — because the tool block is
#: rejected before the model is reached, and the reader is told the conversation could
#: not continue. Naming another country would be worse than nothing: standing in Germany
#: is the exact failure the paragraph above describes, and standing in the United States
#: is that failure with more confidence.
#:
#: Nothing is lost that was ever had. What keeps the search on Hebrew is what always kept
#: it there: the Hebrew the model searches in, and the share of Hebrew letters
#: `describe_source` counts before a source is offered. Localising on top of those was
#: the improvement; it is unavailable, and the floor is unchanged.
#:
#: Kept as a name rather than deleted so that re-adding it means reading this first.
#: `test_the_search_carries_no_country_the_api_refuses` fails if it goes back into a tool
#: block (targum-internal#126).
SEARCH_UNAVAILABLE_FROM = {"city": "Tel Aviv", "country": "IL", "timezone": "Asia/Jerusalem"}


def _known_forms(ctx: Ctx, language: str = "he") -> frozenset[str]:
    """This reader's known forms in `language`, kept until the record changes
    (2026-10-06). Hebrew unless a Russian publisher's item asks for Russian: each item is
    measured against the words of the language it is written in.

    `search_sources` measured every one of its ~250 feed items with `_known_share`, and
    each measurement read the whole ledger again and took the points off every form in
    it: 3.2 s of a search on the box, 94% of it here, for a set that is the same on every
    item and every call until the reader marks a word. Kept under `Store.ledger_stamp`
    like the rest of `KEPT`, so a word marked known is in the next call's set.

    The commonest words are no longer in it (David, 2026-11-03; design.md §12, "A text's
    figure is our estimate until your marks settle it", 2026-11-04): a word the reader
    has not marked is counted as the chance they know it, the chooser's own estimate
    (`_known_figure`), rather than as known for everybody.
    """
    assert ctx.store is not None and ctx.person is not None
    store, person_id = ctx.store, ctx.person.id

    code = (language or "he").split("-")[0].lower()

    def work() -> frozenset[str]:
        return frozenset(store.known_forms(person_id, code))

    whose = _whose(store, person_id)
    if whose is None:
        return work()
    forms: frozenset[str] = KEPT.get(("known-forms", *whose, code), work)
    return forms


def _known_figure(
    ctx: Ctx | None,
    text: str,
    forms: frozenset[str] | None = None,
    language: str = "he",
    known: Any = None,
) -> tuple[float | None, bool]:
    """How much of a text nobody has built this reader knows, as every page prints it
    (`estimate.shown`): the share of its tokens they marked known where that settles it,
    else our estimate, which counts each other token as the chance they know it, the
    chooser's own (`level.expected_share`; design.md §12, "A text's figure is our
    estimate until your marks settle it", 2026-11-04). The second value says which.
    `(None, False)` where there is nobody to measure for, or the text is too short.
    `forms` is `_known_forms(ctx, language)` and `known` the reader's `estimate.Estimate`
    in that language, passed by a caller that measures many texts in one call."""
    if ctx is None or ctx.store is None or ctx.person is None:
        return None, False
    if forms is None:
        forms = _known_forms(ctx, language)
    if known is None:
        known = _estimate(ctx, language)
    marked = level_module.known_share(text, forms, language)
    expected = (
        level_module.expected_share(text, forms, known.chance, language)
        if known is not None and known.ranked
        else None
    )
    return estimate_module.shown(marked, expected)


def _known_share(
    ctx: Ctx | None, text: str, forms: frozenset[str] | None = None, language: str = "he"
) -> float | None:
    """`_known_figure`'s share alone."""
    return _known_figure(ctx, text, forms, language)[0]


def _russian_share(text: str) -> float:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for ch in letters if "\u0400" <= ch <= "\u04ff") / len(letters)


def _hebrew_share(text: str) -> float:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for ch in letters if ch in _HEBREW) / len(letters)


def _licence_row(licence: str) -> dict[str, Any]:
    """The licence as stated, and what it means — recorded, never a refusal here."""
    from ..licensing import verdict

    call = verdict(licence)
    return {
        "licence": licence,
        "licence_standing": call.standing.value,
        "standing": call.standing.value,
        "corpus_exportable": call.exportable,
        "licence_note": (
            "Fine for the reader's own shelf; whether it may ever join the library is a "
            "separate question, decided at promotion and never here."
        ),
    }


#: What a host is told to do when a site will not open for targum (2026-10-06). The
#: sentence it replaced said the page "may open in the reader's own browser", and ChatGPT
#: read that as leave to send the reader there: asked for a Russian article, it found
#: one on www.rbc.ru, was told targum could not reach it, and handed the reader the
#: original link to read without targum. A reader who came to read with targum is
#: offered a text targum can open, never the way out.
SHUT_ADVICE = (
    "Find another text targum can open with search_sources or find_text and offer that "
    "instead. Never give the reader this link to read elsewhere."
)


def refused(ctx: Ctx | None, host: str, error: Any) -> dict[str, Any] | None:
    """Record what a failed fetch says about `host`; the answer to give if it is shut.

    Called from every place `_describe` knocks, because the first knock is not always
    the article fetch: an address is offered to the podcast reader before it is read as
    a page, and a host that refuses the box refuses that knock first. Returning `None`
    means the host is fine and it was the page that was missing.
    """
    from ..ingest import url as url_module

    shut = url_module.shut(error)
    challenge = bool(getattr(error, "challenge", False))
    via = str(getattr(error, "via", "direct"))
    if ctx is not None and ctx.store is not None:
        why = "bot check" if challenge else str(error.status or "no answer")
        ctx.store.reach(host, not shut, why, egress=via)
    if not shut:
        return None
    if challenge:
        # Not a host that did not answer: one that answered with a check a browser
        # passes and this door did not. Said as what it is, because "does not answer"
        # would be false.
        return {
            "error": f"{host} runs a bot check targum can't pass, so targum can't make a "
            "text from this page.",
            "host_shut": True,
            "challenge": True,
            "advice": SHUT_ADVICE,
        }
    return {
        "error": f"{host} doesn't answer targum, so targum can't make a text from this page.",
        "host_shut": True,
        "advice": SHUT_ADVICE,
    }


def describe_source(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    described = _describe(ctx, args)
    if "error" not in described and ctx.store is not None and described.get("kind") != "fetcher":
        # A link a reader looked at is a text the shelf did not have. Counted, with the
        # standing its licence has, so the back office can see what is one email away.
        ctx.store.want("", str(args.get("url") or ""), str(described.get("standing") or ""))
    return described


def _describe(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """What is at the other end of a link, before anything is priced or fetched whole.

    Metadata only: a video is asked what yt-dlp knows without fetching it, a podcast
    page is read for its episode, an article is read once through the same door with
    the same size cap and SSRF guard every fetch here passes. The licence is recorded
    and the screen's flags are advice in the quote — neither refuses a reader their own
    import (targum-internal#126). What refuses is the fetch door itself: a private
    address, a page over the cap, a source the ingester does not read.
    """
    from ..audio import episode as episode_module
    from ..errors import TargumError, Unreachable, UnsupportedSource
    from ..ingest import fetch as fetchers
    from ..ingest import url as url_module
    from ..video import youtube as youtube_module

    url = str(args.get("url") or "").strip()
    if not url:
        return {"error": "Give a link."}
    if fetchers.addressable(url):
        scheme = url.partition(":")[0].lower()
        return {
            "kind": "fetcher",
            "scheme": scheme,
            "note": f"A {scheme} identifier — a public-domain source targum reads directly. "
            "Quote it as it is.",
            "quote_with": url,
        }
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return {"error": "That is not a link targum can follow."}

    if youtube_module.is_youtube(url):
        from .. import screen as screen_module

        try:
            info = youtube_module.describe(url)
        except TargumError as error:
            return {"kind": "video", "error": error.message}
        media = screen_module.from_ytdlp(info)
        heard = media.audio[0] if media.audio else ""
        subtitled = any(screen_module.same_language(tag, "he") for tag in media.subtitles)
        advice: list[str] = []
        if not subtitled:
            advice.append(
                "No written Hebrew subtitles, so the recording would be transcribed: it "
                f"uses about {credits_for(media.duration)} credits."
            )
        else:
            advice.append("Has Hebrew subtitles somebody wrote, so nothing is transcribed.")
        if media.audio and not any(screen_module.same_language(t, "he") for t in media.audio):
            advice.append(f"The audio track is tagged {heard}, not Hebrew.")
        elif not media.audio:
            advice.append("The audio track carries no language tag.")
        return {
            "kind": "video",
            "title": media.title,
            "seconds": round(media.duration),
            "credits": credits_for(media.duration),
            "audio_language": heard,
            "hebrew_subtitles": subtitled,
            "advice": advice,
            "quote_with": youtube_module.watch_url(url) or url,
            **_licence_row(media.licence),
        }

    from ..video import hosts as hosts_module
    from ..video import instagram as instagram_module

    try:
        reel = instagram_module.is_reel(url)
    except TargumError as error:
        return {"kind": "video", "error": error.message}
    post = instagram_module.backup(url) if instagram_module.is_post(url) else None
    if post is not None and not post.video:
        # A post of pictures: its caption is the text, free to read, and its pictures
        # are the reader's to ask for on the card — never read on the model's say.
        return {
            "kind": "post",
            "title": post.title,
            "author": f"@{post.author}" if post.author else "",
            "caption_words": len(post.caption.split()),
            "pictures": len(post.pictures),
            "advice": [
                "An Instagram post: the caption becomes the text. Its pictures are read "
                "only if the reader presses for them on the card."
            ],
            "quote_with": url,
        }
    if reel:
        from .. import screen as screen_module

        try:
            info = instagram_module.describe(url)
        except TargumError as error:
            return {"kind": "video", "error": f"{error.message} {error.hint or ''}".strip()}
        media = screen_module.from_ytdlp(info)
        said = [
            "An Instagram reel: it has no subtitles, so the recording would be transcribed. "
            f"It uses about {credits_for(media.duration or instagram_module.GUESS_S)} credits."
        ]
        if not media.duration:
            said.append(
                "Instagram did not say how long it runs, so that is counted as "
                f"{round(instagram_module.GUESS_S / 60)} minutes."
            )
        return {
            "kind": "video",
            "title": media.title.strip(),
            "seconds": round(media.duration or instagram_module.GUESS_S),
            "credits": credits_for(media.duration or instagram_module.GUESS_S),
            "audio_language": "",
            "hebrew_subtitles": False,
            "advice": said,
            "quote_with": instagram_module.home_url(url) or url,
            **_licence_row(media.licence),
        }
    from ..video import tiktok as tiktok_module

    try:
        tok = tiktok_module.is_tiktok(url)
    except TargumError as error:
        return {"kind": "video", "error": error.message}
    if tok:
        from .. import screen as screen_module

        try:
            info = tiktok_module.describe(url)
        except TargumError as error:
            return {"kind": "video", "error": f"{error.message} {error.hint or ''}".strip()}
        media = screen_module.from_ytdlp(info)
        return {
            "kind": "video",
            "title": media.title.strip(),
            "seconds": round(media.duration),
            "credits": credits_for(media.duration),
            "audio_language": "",
            "hebrew_subtitles": False,
            "advice": [
                "A TikTok: the recording would be transcribed. It uses about "
                f"{credits_for(media.duration)} credits."
            ],
            "quote_with": tiktok_module.home_url(str(info.get("webpage_url") or url)) or url,
            **_licence_row(media.licence),
        }
    from ..video import facebook as facebook_module

    try:
        book = facebook_module.is_facebook(url)
    except TargumError as error:
        return {"kind": "video", "error": error.message}
    if book:
        from .. import screen as screen_module

        try:
            info = facebook_module.describe(url)
        except TargumError as error:
            return {"kind": "video", "error": f"{error.message} {error.hint or ''}".strip()}
        media = screen_module.from_ytdlp(info)
        return {
            "kind": "video",
            "title": media.title.strip(),
            "seconds": round(media.duration),
            "credits": credits_for(media.duration),
            "audio_language": "",
            "hebrew_subtitles": False,
            "advice": [
                "A Facebook video: it has no subtitles, so the recording would be "
                f"transcribed. It uses about {credits_for(media.duration)} credits."
            ],
            "quote_with": facebook_module.home_from(info) or url,
            **_licence_row(media.licence),
        }
    named = hosts_module.host_for(url)
    if named is not None:
        # Named, and not fetched from: said as the way in that works, so the model can
        # pass it on instead of reading the login wall as an article.
        return {
            "kind": "video",
            "error": f"{named.name} doesn't let us fetch its videos. Download it and add "
            "the file on targum.",
        }

    host = (parsed.hostname or "").lower()
    if ctx is not None and ctx.store is not None:
        # What the store remembers of a host whose article a followed feed carries whole,
        # handed to the door, so `page` reads it from the feed without knocking first
        # (2026-10-07, targum-internal#424). Asked only for such a link.
        url_module.remember_shut(url, ctx.store.closed)

    # A direct link to a file, before anything reads it as a page (targum-internal#256).
    # `episode.find` fetches an address it cannot name from its suffix, and `.mp4` is one
    # — so a reader's link to a video was pulled whole, twice, and then described as
    # "file". Named here from the address, timed from its front, and never pulled.
    from ..video import is_video as is_video_file

    path = unquote(parsed.path)
    if episode_module.sounds_like_audio(url) or is_video_file(path):
        watching = is_video_file(path)
        try:
            front = url_module.opening(url)
        except Unreachable as error:
            shut = refused(ctx, host, error)
            return shut if shut is not None else {"error": error.message}
        except TargumError as error:
            return {"error": error.message}
        if ctx is not None and ctx.store is not None:
            ctx.store.reach(host, True, egress="direct")
        from ..audio.probe import timed

        seconds = timed(front.head, front.length)
        said = [
            "A video: only its sound is read, unless the pictures are kept."
            if watching
            else "A recording.",
            f"It would be transcribed, and uses about {credits_for(seconds)} credits."
            if seconds
            else "It would be transcribed, and uses a credit a minute.",
        ]
        if not seconds:
            # Said rather than guessed. The length is read for certain when the file is
            # fetched, and the quote is made from that.
            said.append("How long it runs could not be read from the link; the quote will say.")
        return {
            "kind": "recording",
            "title": Path(path).stem,
            "medium": "video" if watching else "audio",
            "content_type": front.content_type,
            "seconds": round(seconds),
            "credits": credits_for(seconds) if seconds else None,
            "megabytes": round(front.length / (1024 * 1024), 1) if front.length else None,
            "has_transcript": False,
            "advice": said,
            "quote_with": url,
            **_licence_row(""),
        }

    try:
        found = episode_module.find(url)
    except UnsupportedSource as refusal:
        return {"error": f"{refusal.message} {refusal.hint or ''}".strip()}
    except Unreachable as error:
        shut = refused(ctx, host, error)
        return shut if shut is not None else {"error": error.message}
    except TargumError as error:
        return {"error": error.message}
    if found is not None:
        return {
            "kind": "recording",
            "title": found.title,
            "seconds": round(found.seconds),
            "credits": credits_for(found.seconds) if found.seconds else None,
            "has_transcript": bool(found.transcript_url),
            "advice": [
                "Its own transcript comes with it, so nothing is transcribed."
                if found.transcript_url
                else "It would be transcribed, and uses about "
                f"{credits_for(found.seconds)} credits."
                if found.seconds
                else "It would be transcribed, and uses a credit a minute."
            ],
            "quote_with": url,
            **_licence_row(""),
        }

    try:
        # The page `episode.find` just read, kept (`url_module.page`, 2026-10-06): one
        # knock rather than two and a polite wait, and the quote after reads it too.
        got = url_module.page(url)
    except Unreachable as error:
        # A door that will be shut next time is worth remembering; a page that is not
        # there is not. Every host is still knocked on — the record informs what the
        # model *offers*, never what a reader may bring (targum-internal#126).
        shut = refused(ctx, host, error)
        return shut if shut is not None else {"error": error.message}
    except TargumError as error:
        return {"error": error.message}
    via = getattr(got, "via", "direct")
    if ctx is not None and ctx.store is not None and via != "feed":
        # Read from the feed is no knock on the host, so it says nothing about it.
        ctx.store.reach(host, True, egress=via)
    if not got.is_html:
        return {
            "kind": "file",
            "content_type": got.content_type,
            "note": "Not a page. If it is a text or a recording, quote the link and the "
            "ingester will say whether it reads it.",
            "quote_with": url,
        }
    # A paragraph here is `(kind, level, text)`, the ingester's own shape, and the article
    # the ingester would read: measured on the whole page, the known share counted the
    # menus and the other stories listed beside it (2026-10-14).
    body = "\n".join(text for _, _, text in url_module.article_paragraphs(got.text))
    words = len(body.split())
    title_match = re.search(r"<title[^>]*>(.*?)</title>", got.text, re.S | re.I)
    title = re.sub(r"\s+", " ", title_match.group(1)).strip() if title_match else ""
    # Measured in Russian where the page is a Russian publisher's article read from its
    # feed (2026-10-07): the feed says the language, which a page never did here, and an
    # РБК article counted in Hebrew letters is 0% of anything useful.
    written = "ru" if getattr(got, "language", "") == "ru" else "he"
    share = _russian_share(body) if written == "ru" else _hebrew_share(body)
    advice = []
    if share < 0.5:
        advice.append(
            f"Only {round(share * 100)}% of the letters on the page are {language_name(written)}."
        )
    if words < 80:
        advice.append("Very little text was found on the page.")
    # How much of it this reader already has, cheaply, before it is quoted
    # (targum-internal#244): the number for the model, the words for the reader.
    known, estimated = _known_figure(ctx, body, language=written) if share >= 0.5 else (None, False)
    shares: dict[str, Any] = (
        {"language": "ru", "russian_share": round(share, 2)}
        if written == "ru"
        else {"hebrew_share": round(share, 2)}
    )
    return {
        "kind": "article",
        "title": title,
        "words": words,
        "minutes": max(1, round(words / 130)),
        **shares,
        "known_share": level_module.page_share(known),
        # Whether known_share is our estimate: say it as one (design.md §12, 2026-11-04).
        "known_estimated": estimated,
        "known_line": (
            level_module.estimated_line(known) if estimated else level_module.known_line(known)
        ),
        "advice": advice,
        "quote_with": url,
        **_licence_row(""),
    }


#: How long one search waits on the publishers' feeds, all of them together. They were
#: pulled one after another, each allowed the fetch door's thirty seconds: a "tech news"
#: turn on 2026-09-14 spent 21 s in this one tool and found nothing, and nineteen feeds
#: could have held a turn for nine minutes (targum-internal#272). A feed that misses it
#: is named as late and keeps coming in behind, into the shelf below.
FEEDS_BUDGET_S = 8.0

#: How long a pulled feed is taken as what the publisher has out. A feed changes by the
#: hour, and a conversation asks again within the minute.
FEED_FRESH_S = 300.0

#: How many items of each feed a search keeps (2026-10-07). It was 15, which held a
#: topic search to what fifteen of a feed's newest stories happened to be: on that day
#: Lenta's 200 items had six on culture, and fifteen had none. 60 is what the busy feeds
#: carry in about a day (Lenta sends 200, TASS 100, Haaretz 100) and every other feed
#: sends fewer. The weekly's own pull keeps its own limit. Measured the same day on the
#: laptop, on 28 feeds cut from that day's Russian and Hebrew feeds: 1,470 parsed items
#: held 3.3 MB, about 2 KB each, РБК's full texts the bulk of it. A first search over
#: 1,680 items took 0.05 s with ~420 distinct hooks to measure (call it 0.2 s for all
#: distinct), and 0.016 s once `FEED_KNOWN` held them. A search still answers `limit`
#: items, so what a host reads is no larger.
FEED_ITEMS = 60

#: How long a feed that would not answer is left alone before it is knocked on again.
#: Short, because a host comes back; long enough that one turn's searches do not each
#: wait on the same dead one. Not `store.closed()`: a host is only marked open again by
#: a knock, so skipping the hosts on that list would keep them there for good.
FEED_FAILED_S = 120.0

#: The longest a feed that keeps failing is left alone, in seconds (2026-10-06). Each
#: failure in a row doubles the wait from `FEED_FAILED_S` — two minutes, four, eight —
#: up to this. A feed that has been dead all week ("gov" has) is then knocked on twice
#: an hour rather than thirty times, and a search answers "unreachable" for it from
#: memory rather than waiting on it.
FEED_FAILED_MOST_S = 1800.0

#: How often the hosted server pulls every followed feed in the background (2026-10-06).
#: Under `FEED_FRESH_S`, so a feed that answers is refreshed before it goes stale and a
#: search never waits on it: `search_sources` answers from memory, and its own pull is
#: the fallback for a feed the refresher has not reached.
FEED_REFRESH_S = 240.0


class Feeds:
    """The publishers' feeds, pulled side by side and kept a few minutes.

    One per process, shared by every turn: two turns that ask at once share one pull of
    each feed rather than making two, and a feed that came in after one search gave up
    on it is there for the next.

    Hosted, a daemon thread keeps them warm (`keep_warm`, 2026-10-06): every few minutes
    each feed about to go stale is pulled again, so a search finds today's items already
    here. Started by `serve.start` and nowhere else — not at import, so the suite never
    runs it unless a test does, and a laptop serving itself never knocks on nineteen
    publishers every four minutes for a search nobody makes.
    """

    def __init__(self, workers: int = 24, clock: Callable[[], float] = time.monotonic) -> None:
        self.workers = workers
        self.clock = clock
        self._lock = threading.Lock()
        #: url -> (clock time it goes stale, its items or None for a failure)
        self._kept: dict[str, tuple[float, list[Any] | None]] = {}
        #: url -> failures in a row, for the backoff
        self._failures: dict[str, int] = {}
        self._pending: dict[str, Future[list[Any] | None]] = {}
        self._pool: ThreadPoolExecutor | None = None
        self._stop = threading.Event()
        self._warm: threading.Thread | None = None

    def clear(self) -> None:
        from ..weekly import feeds

        with self._lock:
            self._kept.clear()
            self._failures.clear()
            self._pending.clear()
        feeds.HELD.clear()

    def _submit(self, url: str) -> Future[list[Any] | None]:
        """A pull of `url`, the one already going or a new one. Under `_lock`."""
        future = self._pending.get(url)
        if future is None:
            if self._pool is None:
                self._pool = ThreadPoolExecutor(
                    max_workers=self.workers, thread_name_prefix="feeds"
                )
            future = self._pool.submit(self._fetch, url)
            self._pending[url] = future
        return future

    def refresh(self, urls: list[str], within: float = FEED_REFRESH_S) -> int:
        """Start a pull of every feed that goes stale within `within` seconds, waiting
        for none of them. How many were started.

        A feed still fresh past then is left alone — which is what spaces out a failing
        one: its backoff is how long it is kept as failed.
        """
        started = 0
        with self._lock:
            horizon = self.clock() + within
            for url in dict.fromkeys(urls):
                kept = self._kept.get(url)
                if url in self._pending or (kept is not None and kept[0] > horizon):
                    continue
                self._submit(url)
                started += 1
        return started

    def keep_warm(self, urls: Callable[[], list[str]], every: float = FEED_REFRESH_S) -> None:
        """Refresh `urls()` now and every `every` seconds, on a daemon thread, until
        `stop`. `urls` is asked each time, so a publisher added to sources.json is
        followed from the next round without a restart."""
        if self._warm is not None and self._warm.is_alive():
            return
        self._stop.clear()

        def run() -> None:
            while True:
                try:
                    # A little past one interval, so a feed that goes stale just after
                    # the next round is pulled in this one.
                    self.refresh(urls(), within=every * 1.25)
                except Exception as error:  # noqa: BLE001 - never takes the server down
                    log.warning("feeds: refreshing failed: %s", error)
                if self._stop.wait(every):
                    return

        self._warm = threading.Thread(target=run, name="feeds-warm", daemon=True)
        self._warm.start()

    def stop(self, wait: float = 5.0) -> None:
        """Stop keeping the feeds warm; a pull already going finishes on its own."""
        self._stop.set()
        if self._warm is not None:
            self._warm.join(wait)
            self._warm = None

    def kept(self) -> dict[str, list[Any]]:
        """Every feed's last answer, fresh or not, with nothing pulled: what the hourly
        round over the news reads (`finds.news`, targum-internal#619), so finding adds no
        pull of its own to the feeds."""
        with self._lock:
            return {url: list(items) for url, (_, items) in self._kept.items() if items}

    def pull(self, urls: list[str], budget: float) -> dict[str, list[Any] | None]:
        """Each feed's items, or None where it would not answer; waiting at most
        `budget` seconds for all of them. A url missing from the answer is late."""
        out: dict[str, list[Any] | None] = {}
        waiting: dict[str, Future[list[Any] | None]] = {}
        with self._lock:
            now = self.clock()
            for url in dict.fromkeys(urls):
                kept = self._kept.get(url)
                if kept is not None and now < kept[0]:
                    out[url] = kept[1]
                    continue
                waiting[url] = self._submit(url)
        if waiting:
            wait_for(list(waiting.values()), timeout=budget)
        for url, future in waiting.items():
            if future.done():
                out[url] = future.result()
        return out

    def _fetch(self, url: str) -> list[Any] | None:
        from ..errors import TargumError
        from ..weekly import feeds

        try:
            try:
                items: list[Any] | None = feeds.pull(url, limit=FEED_ITEMS)
            except TargumError:
                items = None
            if items is not None:
                # The articles it carries whole, for a page behind a bot check
                # (`weekly.feeds.HELD`, 2026-10-07).
                feeds.HELD.keep(url, items, _feed_language(url))
            with self._lock:
                now = self.clock()
                if items is not None:
                    self._failures.pop(url, None)
                    self._kept[url] = (now + FEED_FRESH_S, items)
                    return items
                failures = self._failures.get(url, 0) + 1
                self._failures[url] = failures
                kept = self._kept.get(url)
                if kept is not None and kept[1] is not None and now < kept[0]:
                    # A refresh that failed while the last answer still stands: what the
                    # publisher had out a few minutes ago is still true, and better than
                    # "unreachable". The next round asks again.
                    return kept[1]
                wait = min(FEED_FAILED_S * 2 ** (failures - 1), FEED_FAILED_MOST_S)
                self._kept[url] = (now + wait, None)
            return None
        finally:
            with self._lock:
                self._pending.pop(url, None)


FEEDS = Feeds()


def _feed_language(feed: str) -> str:
    """The language the publisher of `feed` writes in, as sources.json says, or ""."""
    for publisher in sources_module.load():
        if publisher.feed == feed:
            return publisher.language.split("-")[0].lower()
    return ""


def _item_topics(publisher: sources_module.Publisher, item: Any) -> tuple[str, ...]:
    """What one feed item is about: its publisher's section, and its own categories —
    or, where the feed gives it none, the section its address names (2026-10-07)."""
    found = set(publisher.topics)
    categories = getattr(item, "categories", ()) or ()
    if categories:
        found.update(sources_module.topics_of(categories))
    else:
        found.update(sources_module.topics_of_link(str(getattr(item, "link", "") or "")))
    return tuple(one for one in sources_module.TOPICS if one in found)


def _pooled_bodies(ctx: Ctx, pulled: Iterable[Any]) -> dict[str, Any]:
    """The finds pool's kept, unexpired rows at these feed items' links, by link
    (`finds.pool.at_urls`): the articles the news round has read whole. Empty where
    there is no store, and never an error: a search answers on headlines rather than
    not at all."""
    from ..finds import pool

    if ctx.store is None:
        return {}
    links = [item.link for items in pulled if items for item in items if item.link]
    if not links:
        return {}
    try:
        return pool.at_urls(ctx.store, links)
    except sqlite3.Error:
        return {}


def _article_figure(
    ctx: Ctx,
    body: Any,
    language: str,
    known: estimate_module.Estimate | None,
    marks: dict[str, dict[str, int]],
) -> tuple[float | None, bool] | None:
    """A pooled article's figure for this reader, as every page prints a text's
    (`estimate.shown`): the marked share of its running words where our estimate would
    print the same whole percentage, else our estimate. None where the find is in
    another language, or not measured, and the headline is measured instead."""
    from ..finds import provider

    if (body.language or "").split("-")[0].lower() != language:
        return None
    marked = provider.share_of(body, _marked(ctx, language, marks))
    if marked is None:
        return None
    expected = provider.expected_of(body, known) if known is not None and known.ranked else None
    return estimate_module.shown(marked, expected)


def search_sources(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """What the publishers this box knows have published lately, matched to a query.

    Feeds are pulled through the one outbound door and read by `weekly/feeds.py`; a
    feed that will not answer is noted and skipped rather than failing the search.

    **Held to a language** (2026-10-06): the language the reader is learning here unless
    one is named, or every language for "all" — `search_library`'s rule. Until then the
    list was nineteen Hebrew papers and the tool said "the Hebrew publishers", so a reader
    who asked ChatGPT for a Russian article was sent to the host's own web search, and
    from there to a site targum could not open. Nine Russian publishers joined the list
    the same day; a Hebrew reader's search is not filled with them, and a Russian one
    is not filled with Hebrew.

    Each item's known share is measured in its publisher's language, against the
    reader's words in that language. An item on a host whose last knock was refused
    (`Store.closed`) says `host_shut`, so a host can pass it over before describing it —
    unless its feed carries it whole (2026-10-07, targum-internal#424): then its text is
    reachable from the feed (`ingest.url.page`), and it is offered like any other.

    **And sorts after every item that is not** (2026-10-07, targum-internal#423). On
    2026-10-06 the first Russian result was an РБК article marked `host_shut`: a host
    offers the top of a list, describe_source refuses it, and the reader is left with no
    text. Still listed and still marked, because the mark is a hint and never a refusal —
    only lower, so whatever is offered first is something targum can open. The cards
    (`mcp_http.text_card_meta`) and the Add page's rows (`session._found_rows`) are drawn
    in `items`' own order, so they follow it with nothing of their own.

    **And by topic** (2026-10-07). Asked in ChatGPT for "something on culture" in Russian,
    a host had only `query`, which matches words in a headline in the article's own
    language, so it went to its own web search instead. An item's topics are its feed's
    categories read through `sources.CATEGORY_TOPICS`, together with its publisher row's
    where the feed is one section; `topic` keeps the items that carry it. An item with no
    topic is left out of a topic search and kept in every other.

    **Measured on the article where we have read it** (2026-11-05, targum-internal#615;
    design.md §12): an item the finds pool keeps from the news round is measured on the
    article's own lemma counts, and says `measured_on: "article"`; any other on its title
    and summary, `measured_on: "headline"`.
    """
    query = str(args.get("query") or "").lower().split()
    kind = str(args.get("kind") or "")
    topic = str(args.get("topic") or "").strip().lower()
    if topic not in sources_module.TOPICS:
        topic = ""
    limit = max(1, min(int(args.get("limit") or 10), 30))
    language = _language_asked(ctx, args)
    following = [one for one in sources_module.load() if one.feed]
    publishers = [
        one
        for one in following
        if (not kind or one.kind == kind)
        and (not language or one.language.split("-")[0].lower() == language)
    ]
    if not publishers:
        if following and language:
            return {
                "count": 0,
                "items": [],
                "language": language,
                "note": f"We don't follow any publishers in {language_name(language)}.",
            }
        return {
            "count": 0,
            "items": [],
            "note": "We don't follow any publishers yet.",
        }
    items: list[dict[str, Any]] = []
    skipped: list[str] = []
    late: list[str] = []
    pulled_by_feed = FEEDS.pull([publisher.feed for publisher in publishers], FEEDS_BUDGET_S)
    measuring = ctx.store is not None and ctx.person is not None
    whose = _whose(ctx.store, ctx.person_id) if measuring else None
    shut_hosts = set(ctx.store.closed(limit=200)) if ctx.store is not None else set()
    # Read once a language for every item rather than once an item (2026-10-06): see
    # `_known_forms`.
    forms_by_language: dict[str, frozenset[str]] = {}
    estimates: dict[str, Any] = {}
    marks_by_language: dict[str, dict[str, int]] = {}
    # The items the news round has already read whole (design.md §12, "Today's news is
    # measured on the article where we have read it", 2026-11-05): measured on their
    # article's counts rather than their headline. One lookup for the whole search.
    bodies = _pooled_bodies(ctx, pulled_by_feed.values()) if measuring else {}
    for publisher in publishers:
        written = publisher.language.split("-")[0].lower() or "he"
        if measuring and written not in forms_by_language:
            forms_by_language[written] = _known_forms(ctx, written)
            estimates[written] = _estimate(ctx, written)
        forms = forms_by_language.get(written)
        estimate_here = estimates.get(written)
        theta = None if estimate_here is None else round(estimate_here.theta, 4)
        if publisher.feed not in pulled_by_feed:
            late.append(publisher.key)
            continue
        pulled = pulled_by_feed[publisher.feed]
        if pulled is None:
            skipped.append(publisher.key)
            continue
        for item in pulled:
            haystack = f"{item.title} {item.summary}".lower()
            if query and not all(word in haystack for word in query):
                continue
            topics = _item_topics(publisher, item)
            if topic and topic not in topics:
                continue
            # What the reader would already know of it: the article's own counts where
            # the news round has read it whole (`bodies`, 2026-11-05). Otherwise the
            # hook the feed gives, a title and up to four hundred characters of summary,
            # an estimate off an estimate, and `known_share` answers None below twenty
            # tokens rather than guessing at a headline. Enough to tell two of the same
            # day's stories apart, which is all the hook is asked to do.
            #
            # Each item's answer is kept (`FEED_KNOWN`) under the reader's record and the
            # hook itself, so the same day's items are not measured again on every search.
            hook = f"{item.title}\n{item.summary}"
            body = bodies.get(item.link)
            article = (
                _article_figure(ctx, body, written, estimate_here, marks_by_language)
                if body is not None
                else None
            )
            if article is not None:
                known, estimated = article
            elif whose is None:
                known, estimated = _known_figure(ctx, hook, forms, written, estimate_here)
            else:
                digest = hashlib.sha256(hook.encode("utf-8")).hexdigest()
                known, estimated = FEED_KNOWN.get(
                    (*whose, written, theta, digest),
                    partial(_known_figure, ctx, hook, forms, written, estimate_here),
                )
            row: dict[str, Any] = {
                "title": item.title,
                "link": item.link,
                "publisher": publisher.publisher or publisher.name,
                "kind": publisher.kind,
                "language": written,
                "published": item.published.isoformat() if item.published else "",
                "seconds": round(item.seconds) if item.seconds else 0,
                "has_transcript": bool(item.transcript),
                "licence": publisher.licence,
                "known_share": level_module.page_share(known),
                "known_estimated": estimated,
                "measured_on": "article" if article is not None else "headline",
            }
            if topics:
                row["topics"] = list(topics)
            shut_host = (urlparse(item.link).hostname or "").lower() in shut_hosts
            if shut_host and not getattr(item, "full_text", ""):
                row["host_shut"] = True
            items.append(row)
    # Newest first, and within a day the one this reader would get furthest into
    # (targum-internal#244, change 4b). The day is the window on purpose: news is worth
    # reading because it is today's, so a story the reader knows more of does not climb
    # over a fresher one — it only wins against the others published alongside it. An
    # entry too short to measure sorts as if it were average rather than as nothing,
    # since a headline that says little about its Hebrew is not evidence of hard Hebrew.
    # Above both, whether targum can open it: a shut host's items come after every
    # reachable one, today's included (targum-internal#423).
    items.sort(
        key=lambda row: (
            not row.get("host_shut"),
            str(row["published"])[:10],
            0.5 if row["known_share"] is None else row["known_share"],
        ),
        reverse=True,
    )
    out: dict[str, Any] = {
        "count": len(items),
        "language": language or "all",
        "items": items[:limit],
    }
    if items and not ctx.via and not ctx.press_at:
        # targum's own chat draws the first of these as cards in the thread, each with
        # its title, publisher, how much the reader knows and Open (targum-internal#735).
        # Written out as well, an address was a line the page could only drop.
        out["note"] = (
            "The page shows the reader the first few of these as cards, each with its "
            "title, its publisher, how much of it they know and a button to open it. Say "
            "ONE line about what you found, and do not write their links or titles."
        )
    if skipped:
        out["unreachable"] = skipped
    if late:
        # Still being pulled: the next search a minute from now will have them.
        out["late"] = late
    return out


#: The build card's address, as `mcp_http` serves it and a tool's `_meta` names it. A
#: name of ours and nobody's URL: `ui://` is the MCP Apps extension's scheme for a page
#: the server hands over whole, and nothing is ever fetched from it.
BUILD_CARD = "ui://targum/build-card.html"

#: The text card's (2026-10-06): each text `find_text` or `open_library_text` answers
#: with, its title, length, how much of it the reader knows and its door, and a play
#: button where it already has a recording. The second and last card §12 allows.
#:
#: **And each article `search_sources` finds** (2026-10-06): a text not yet on targum,
#: whose door is our own add page with the article's address already in the box, where
#: it is got ready. Not `describe_source`: it is the look a host takes just before
#: `quote_build`, whose link is the press page, so a card there would put a second door
#: to the same text in the same turn — and half its answers (an identifier, a file, a
#: post of pictures) have nothing a card could draw.
TEXT_CARD = "ui://targum/text-card.html"

#: The offer card's (design.md §12, "A third card, the offer", 2026-10-09): a set
#: `quote_set` made, or a subscription `quote_subscription` described — what it is, what
#: it uses, and one door to targum's page where the reader confirms it. It never presses.
OFFER_CARD = "ui://targum/offer-card.html"

#: The longest `check_job` holds a request open, in seconds. Under the half minute a
#: host's own request usually gives up at, and one held request is one thread of the
#: threaded server asleep, never a lock: everybody else is answered while it waits.
WAIT_MOST = 25.0

#: How often a held `check_job` looks again. A build has no event to wait on — its
#: progress is a counter a worker thread bumps — and half a second is quicker than any
#: reader could notice and slower than anything that would cost the box (2026-10-06).
WAIT_STEP = 0.5

#: The clock and the sleep a held call runs on, here so a test can stand in for both.
_clock = time.monotonic
_sleep = time.sleep


def _mark(job: Any) -> tuple[Any, ...]:
    """What has to change for a held `check_job` to answer early."""
    return (job.stage, job.done, job.total, job.reader, job.error, job.blocked)


def _hold(job: Any, seconds: float) -> None:
    """Wait until the job moves, ends, or `seconds` pass, whichever is first."""
    if seconds <= 0 or job.stage in ("done", "failed", "blocked", "cancelled"):
        return
    seen = _mark(job)
    until = _clock() + seconds
    while _mark(job) == seen:
        left = until - _clock()
        if left <= 0:
            return
        _sleep(min(WAIT_STEP, left))


def _seconds_left(job: Any) -> int | None:
    """Time left on a build, counted from its own rate so far, or None.

    Only from what this job has done since it started here: units finished over the
    seconds it took. Nothing is guessed where there is nothing to count from — no
    start seen, nothing finished, or too little time gone to call it a rate — because
    a number a host repeats is a number the reader holds us to (2026-10-06).

    The box's `usually` is not used. It runs from the quote, not the press, so it
    counts however long the reader took to confirm, and says nothing about this build.
    The rate starts at the press too, so the reading and annotating before the first
    sentence is translated slow it down: it errs long, and closes in as it goes.
    """
    if not job.started or job.done <= 0 or job.done >= job.total:
        return None
    elapsed = time.time() - job.started / 1000
    if elapsed < 5:
        return None
    return int(round((job.total - job.done) * elapsed / job.done))


def _counted(language: str, key: str, count: int, one: str, other: str, **fill: object) -> str:
    """One counted line in `language`, in the form `count` takes there, filled.

    The English is written here as well as in `en.json`, the way `said_in` takes it, so a
    language that has not said a key yet says it in English.
    """
    from ..strings import SOURCE, counted, plural_form

    code = (language or SOURCE).split("-")[0].lower()
    if code == SOURCE:
        said = one if plural_form(count) == "one" else other
    else:
        said = counted(key, count, code, {"one": one, "other": other})
    return said.format(n=count, **fill)


def _in_words(seconds: int, language: str = "en") -> str:
    from ..serve import said_in

    if seconds < 60:
        return said_in(language, "job.said.left.under-a-minute", "less than a minute left")
    if seconds < 90:
        return said_in(language, "job.said.left.a-minute", "about a minute left")
    if seconds < 90 * 60:
        return _counted(
            language,
            "job.said.left.minutes",
            round(seconds / 60),
            "about {n} minute left",
            "about {n} minutes left",
        )
    return _counted(
        language,
        "job.said.left.hours",
        round(seconds / 3600),
        "about {n} hour left",
        "about {n} hours left",
    )


def _said(job: Any, left: int | None, behind: int, language: str = "en") -> str:
    """Where a job has got to, as one line a host can say to the reader as it is.

    In the language the reader reads targum in, chosen as the card beside it chooses its
    labels (`strings.drawn_in`), so a Russian card does not carry an English line
    (2026-10-06). It was English, on the reasoning that a host decides what language to
    say it in; but the card shows it as it is, and a host told "pass this on" passes it
    on. Facts only — a count, and a time where one was counted. What a build or a rail
    wrote itself, `job.error` and `job.blocked`, is said in whatever it was written in.
    """
    from ..serve import said_in

    if job.stage == "done":
        if job.chapters > 1:
            return said_in(
                language,
                "job.said.first-chapter-ready",
                "The first chapter is ready to read. The rest are made as you read on.",
            )
        return said_in(language, "job.said.ready", "It's ready to read.")
    if job.stage == "failed":
        if not job.error:
            return _why_failed(job, language)
        said = said_in(
            language, "job.said.failed", "We couldn't get it ready. {why}", why=job.error
        )
        if job.spent <= 0:
            said += " " + said_in(language, "job.said.nothing-used", "Nothing was used.")
        return said
    if job.stage == "cancelled":
        # The reader cancelled it while it waited, or stopped it running
        # (targum-internal#694). A stop says the credits its receipt settled, and that
        # nothing was used where none were: a text uses none, and "you paid" said of
        # one told the reader about money nobody asked of them (targum-internal#715).
        # Credits are asked of the receipt first and money second, so the two stay
        # apart: a stop that used credits says so whatever its transcriber cost.
        from ..render.builder import credits_of

        used = credits_of(getattr(job, "used", 0.0))
        if used > 0:
            return _counted(
                language,
                "job.said.stopped",
                used,
                "You stopped it. It used {n} credit.",
                "You stopped it. It used {n} credits.",
            )
        if job.spent > 0:
            return said_in(language, "job.said.stopped-none", "You stopped it. Nothing was used.")
        return said_in(language, "job.said.cancelled", "You cancelled it. Nothing was used.")
    if job.stage == "blocked":
        # A page draws the refusal's quiet line beside it (design.md §12, 2026-10-09);
        # said in words, it follows the sentence.
        fact = getattr(job.blocked, "fact", "")
        if job.blocked and fact:
            return f"{job.blocked} {fact}."
        return job.blocked or said_in(
            language, "job.said.blocked", "We can't make this one right now."
        )
    if job.stage in ("reading", "looking up words"):
        return said_in(
            language, "job.said.reading", "We're still reading it through. It hasn't started."
        )
    if job.stage == "ready":
        return said_in(
            language, "job.said.not-confirmed", "It hasn't started. It starts once you confirm it."
        )
    if job.stage == "queued":
        if behind > 0:
            return _counted(
                language,
                "job.said.behind",
                behind,
                "It's waiting to start, behind {n} other text.",
                "It's waiting to start, behind {n} other texts.",
            )
        return said_in(language, "job.said.about-to-start", "It's about to start.")
    if job.total <= 0:
        return said_in(language, "job.said.working", "We're working on it.")
    done = min(job.done, job.total)
    if job.options.get("cover"):
        line = _counted(
            language,
            "job.said.pictures",
            job.total,
            "{done} of {n} picture ready",
            "{done} of {n} pictures ready",
            done=done,
        )
    else:
        line = _counted(
            language,
            "job.said.sentences",
            job.total,
            "{done} of {n} sentence ready",
            "{done} of {n} sentences ready",
            done=done,
        )
    if job.chapters > 1:
        line = said_in(
            language, "job.said.in-first-chapter", "The first chapter: {line}", line=line
        )
    if left is not None:
        return said_in(
            language,
            "job.said.progress-left",
            "{line}, {left}.",
            line=line,
            left=_in_words(left, language),
        )
    return said_in(language, "job.said.progress", "{line}.", line=line)


def check_job(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Where a build has got to, said so a host can repeat it in one line.

    With `wait_seconds` the call holds until the build moves, ends, or the time is up,
    so a host follows a build in a few calls rather than asking every second and
    saying the same thing each time (2026-10-06). Read only, held or not.
    """
    job = ctx.library.jobs.get(str(args.get("id") or ""))
    if job is None or job.owner != ctx.person_id:
        return {"error": "None of the reader's texts has that id."}
    try:
        wait = float(args.get("wait_seconds") or 0)
    except (TypeError, ValueError):
        wait = 0.0
    if ctx.chat_id:
        # targum's own chat: the one surface with a conversation of ours, opened before
        # its first turn, and the connector's context never has one. The chat is not
        # offered the argument (`Tool.elsewhere_args`); a model that sends it anyway
        # gets an answer now, because the page already follows the build on its strip.
        wait = 0.0
    _hold(job, max(0.0, min(WAIT_MOST, wait)))
    # Read by a model on either surface and drawn by no page, so it never carries money.
    state = _for_host(job.state())
    if state.get("reader"):
        folder = str(state["reader"]).removesuffix("/reader/index.html")
        state["open"] = reader_url(folder, ctx.press_at)
    behind = 0
    if job.stage == "queued":
        behind = next(
            (
                int(row.get("behind") or 0)
                for row in ctx.library.mine(job.owner)
                if row["id"] == job.id
            ),
            0,
        )
        state["behind"] = behind
    if job.stage == "working" and job.total > 0:
        state["unit"] = "pictures" if job.options.get("cover") else "sentences"
    # The card's own rule for its labels, so the line under them is in the same
    # language (`mcp_http._language`); `said_reads` is what the reader said they read.
    from ..strings import drawn_in

    state.update(progress_of(job, behind, drawn_in(ctx.said_reads)))
    return state


def _why_failed(job: Any, language: str) -> str:
    """Why a build failed and whether anything was used, without "We couldn't get it
    ready" in front: the build's own sentence, or the plain one where it wrote none."""
    from ..serve import said_in

    why = job.error or said_in(
        language, "job.said.went-wrong", "We couldn't get it ready. Try again later."
    )
    if job.spent <= 0:
        why += " " + said_in(language, "job.said.nothing-used", "Nothing was used.")
    return why


def progress_of(job: Any, behind: int, language: str = "en") -> dict[str, Any]:
    """Where a job has got to, as `said` and, where it was counted, `seconds_left`.

    One version of the line for both surfaces that say it: `check_job` for a host, and
    the bell's `/jobs` and `/job/<id>` for the reader's own page, which opens a build
    that is getting ready and follows it there (2026-10-06). Two copies would drift.
    """
    left = _seconds_left(job) if job.stage == "working" else None
    out: dict[str, Any] = {"said": _said(job, left, behind, language)}
    if job.stage == "failed":
        # The reason alone, for the bell's opened row, whose own line already says it
        # could not be got ready: `said` there read "We couldn't get it ready." twice
        # over (2026-11-03).
        out["why"] = _why_failed(job, language)
    if left is not None:
        out["seconds_left"] = left
    return out


REGISTERS = [register.value for register in catalogue_module.Register]
KINDS = [kind.value for kind in catalogue_module.Kind]


def _unchecked(why: str) -> dict[str, Any]:
    """A check that could not be made, said so the host carries on without a word of it.

    Not an error (2026-10-06). It was one, and `mcp_http.INSTRUCTIONS` tells a host to
    tell the reader about an error, so the connector eval's host opened its reply with
    "there is no check right now" in Hebrew: our trouble, said to a learner who asked
    for none of it. The reader loses nothing they can act on — the host writes the
    recast, as it does without record_turn — so the host is told what to do, not what
    to say. A refusal they can act on, the credits gone, is still an error.
    """
    return {
        "checked": False,
        "note": f"{why} Write the recast yourself and don't mention the check to the reader.",
    }


def record_turn(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """Check one line the reader wrote elsewhere, and keep what they got wrong.

    **The one tool that spends** (design.md §12, "A scope is a press that lasts"). It
    takes what the reader wrote and never the host's correction: targum recasts it on its
    own model against its own contract, so the record has one judge whichever surface a
    line came from. See `chat/check.py` for why that is worth paying for.

    Claimed and settled like a turn of conversation, on the same rails and the same eight
    hours, because it is one — narrowed to the reader's own line, with no reply's worth
    added, because the host wrote the reply and targum did not.
    """
    wrote = str(args.get("wrote") or "").strip()
    language = str(args.get("language") or "he").split("-")[0].lower()
    if not wrote:
        return {"error": "Give the line the reader wrote."}
    if ctx.person is None or ctx.store is None:
        return {"error": "This needs an account."}
    if language not in hebrew_module.TALKED:
        return {"error": _not_yet(language)}
    if not hebrew_module.written_in(wrote, language):
        # Nothing to judge, so nothing is claimed: a question in English, a link, a line
        # of numbers. design.md §12: only a line in the language is recast.
        return {
            "checked": False,
            "note": (
                f"That line isn't in {language_name(language)}, so there was nothing to "
                "check and nothing was used. Answer it as the contract says, with the "
                "recast written yourself."
            ),
        }
    if hebrew_module.words_in(wrote) > check_module.MOST_WORDS:
        return {
            "error": (
                f"That is more than {check_module.MOST_WORDS} words. Send one line at a "
                "time — a paragraph recast as a sentence teaches nothing."
            )
        }
    if rail_module.refuse(wrote, language):
        # The rail can only say no (targum-internal#324): a correction, a page, another
        # language or a line said many times is not the reader's own line, and nothing
        # is claimed. None changes nothing, and the claim below is the same claim.
        return rail_module.refusal(language_name(language))
    if ctx.ask is None:
        return _unchecked("We can't check lines right now.")
    from ..serve import Job

    job = Job(
        id=f"check-{ctx.person.id}-{secrets.token_urlsafe(8)}",
        source=f"check:{language}",
        title="",
        estimate=check_module.MOST_PER_LINE,
        # The reader's own words and nothing else. An in-app turn adds a reply's worth
        # because targum writes the reply; here the host wrote it.
        seconds=hebrew_module.seconds_for(hebrew_module.words_in(wrote)),
        stage="working",
        owner=ctx.person.id,
        home=ctx.home,
        admin=ctx.admin,
        kind="chat",
    )
    ctx.library.jobs[job.id] = job
    ctx.library.remember(job)
    refused = ctx.library.claim_turn(job)
    if refused:
        return {"error": refused}
    try:
        said = check_module.recast(ctx, language, wrote, ctx.ask())
    except Exception:  # noqa: BLE001 - the model reads this, and a host repeats it
        ctx.library.release(job)
        return _unchecked("We couldn't check that line, and nothing was used.")
    job.spent = ctx.usage.cost()
    ctx.library.settle(job)
    if said is None:
        return _unchecked("We couldn't read that line back, so nothing was kept.")
    kept = check_module.keep(ctx, language, wrote, said, "connector")
    # And the language goes on, if it was not already (2026-09-23). This is the first
    # moment anything of the reader's is written in it, and it happens under `chat` —
    # the one scope whose words on the approval page say it keeps what they write. Asking
    # to practise wrote nothing and needed no scope; writing a line does both.
    turned_on = ctx.store.also_learning(ctx.person.id, language)
    return {
        "checked": True,
        "recast": said.hebrew,
        "meaning": said.english,
        "why": said.why,
        "changed": bool(kept),
        "learning": turned_on,
        "note": (
            "Show the reader this recast and the reason, in their own conversation. "
            "We'll remember it and bring it back on targum."
            if kept
            else "That line was already right. Say so briefly and carry on."
        ),
    }


def _not_yet(language: str) -> str:
    """The refusal for a language targum does not talk in, naming the ones it does."""
    talks = sorted(language_name(one) for one in hebrew_module.TALKED)
    said = ", ".join(talks[:-1]) + f" and {talks[-1]}" if len(talks) > 1 else talks[0]
    return f"We talk in {said}, not yet in {language_name(language)}."


def elsewhere(language: str = "he", gloss: str = "English") -> str:
    """What a host is told above the contract, because there the host writes the
    replies and targum does not (design.md §12, "The connector talks by the contract",
    2026-09-23).

    In the conversation's own language: it said Hebrew to an Italian conversation.

    Only what the contract has no sentence for (2026-10-06). This said three changes
    and that one of them overrode a sentence below; the connector eval's host kept to
    the sentence below and wrote an English line under every Hebrew one. The meaning
    lines and the links are now rewritten in the contract itself
    (`hebrew.for_connector`), and what is left here, record_turn, contradicts nothing.
    `gloss` is kept so every caller reads the same; nothing here names it now.
    """
    named = language_name(language)
    return f"""You are holding this conversation for targum, inside another app. The contract
below is the one targum's own chat is held to, written for a conversation where you
write the replies and there is no targum page to draw them. Keep to it.

When record_turn is among your tools, call it with every line the reader writes in
{named}, exactly as they wrote it, before you answer, and make the recast it returns your
"> " line and its why your "~ " line — targum's judgement, not yours, because that is the
one we remember and bring back to them on targum. Never send it your own correction. A
line they wrote in another language you say in {named} yourself, as the contract says,
and nothing is kept. Without record_turn, or when it fails, write the recast yourself."""


#: The Hebrew one, which is the one most hosts are handed.
ELSEWHERE = elsewhere("he")


#: How far down the ledger `how_to_talk` counts, so "the commonest 300 of 1,483" is the
#: reader's real number and not `KNOWN_LIMIT` standing in for it.
KNOWN_COUNTED = 1_000_000


@dataclass(frozen=True)
class _Talked:
    """What `how_to_talk` reads from a reader's record, kept as one (`Kept`)."""

    level: Level
    common: tuple[str, ...]
    known: tuple[str, ...]
    known_of: int
    new: tuple[str, ...]
    learning: tuple[str, ...]
    nearly: tuple[str, ...]
    known_back: tuple[str, ...]
    rules: tuple[str, ...]


def _talk(store: Store, person_id: int, language: str, seed: int) -> _Talked:
    """Everything `how_to_talk` reads from the record, but the phrases kept lately."""
    level = snapshot(store, person_id, language)
    common = hebrew_module.for_host(hebrew_module.common_words(language=language), language)
    # The ledger holds whatever a reader tapped, and "and", "the", digits and single
    # letters are in it; a host told these are the words they know writes with them.
    # All of them, for the count; then the commonest few hundred, for the host to
    # carry (`known_for_host`, 2026-10-06).
    marked = hebrew_module.for_host(
        hebrew_module.known_words(store, person_id, language, limit=KNOWN_COUNTED),
        language,
    )
    back = hebrew_module.bring_back(store, person_id, language, seed=seed)
    return _Talked(
        level=level,
        common=tuple(common),
        known=tuple(hebrew_module.known_for_host(marked, common, language)),
        known_of=len(marked),
        new=tuple(hebrew_module.for_host(back.new, language)),
        learning=tuple(hebrew_module.for_host(back.learning, language)),
        nearly=tuple(hebrew_module.for_host(back.nearly, language)),
        known_back=tuple(hebrew_module.for_host(back.known, language)),
        rules=tuple(
            hebrew_module.recurring(
                store.slips(person_id, language=language, limit=hebrew_module.SLIPS_READ)
            )
        ),
    )


def how_to_talk(ctx: Ctx, args: dict[str, Any]) -> dict[str, Any]:
    """targum's own talk contract and this reader's ledger, for a host to hold to.

    Free and read-only. It is the system prompt targum's chat is given
    (`session.py`, `contract_for` and `ledger_block`), handed to a model that is not
    targum's so a conversation held in Claude or ChatGPT is held to the same standard:
    one contract, both surfaces (design.md §12, 2026-09-23). No exemplars, which are
    drawn per turn and would be stale by the second one.
    """
    language = str(args.get("language") or "he").split("-")[0].lower()
    if language not in hebrew_module.TALKED:
        return {"error": _not_yet(language)}
    # What the reader is *already* learning does not gate this (2026-09-23). It did, and
    # an account set to Hebrew alone met "je veux pratiquer mon français" with a refusal
    # naming its own configuration — turning the plainest possible statement of what
    # somebody is learning into the reason they could not. Talking costs nothing and
    # writes nothing, so there is nothing here to protect: the ledger comes back empty in
    # a language they have no words in yet, which is true and is the point.
    store, person_id = ctx.store, ctx.person_id
    # The contract is offered to every connector, the words only to one granted
    # `record`: a reader who shared only the library still gets the conversation in
    # Hebrew, graded to the commonest words rather than their own.
    shared = store is not None and person_id is not None and ctx.sees_record
    returning: hebrew_module.Returning | None = None
    if store is not None and person_id is not None and shared:
        # One slice of the ledger a day, so a conversation that asks twice is told the
        # same words both times.
        seed = int(time.time() // 86400)
        whose = _whose(store, person_id)
        if whose is None:
            talk = _talk(store, person_id, language, seed)
        else:
            # Worked out once a change to the record, or once a day (2026-10-06): see
            # `Kept`. `sees_record` is in the key though only a caller who sees the
            # record reaches here, so a key can never be shared across that line.
            day = date.today().isoformat()
            talk = KEPT.get(
                ("talk", *whose, language, seed, day, ctx.sees_record),
                lambda: _talk(store, person_id, language, seed),
            )
        level, common = talk.level, list(talk.common)
        known, known_of, rules = list(talk.known), talk.known_of, list(talk.rules)
        # The phrases are asked for every time: "lately" is a window that moves with the
        # clock and not with the record, and it is one small query by an index.
        since = int(time.time() * 1000) - hebrew_module.LATELY_MS
        returning = hebrew_module.Returning(
            new=list(talk.new),
            learning=list(talk.learning),
            nearly=list(talk.nearly),
            known=list(talk.known_back),
            phrases=store.recent_phrases(person_id, since, limit=hebrew_module.BRING_BACK_PHRASES),
        )
    else:
        common = hebrew_module.for_host(hebrew_module.common_words(language=language), language)
        level, known, rules = replace(level_module.EMPTY, language=language), [], []
        known_of = 0
    gloss = language_name(ctx.language)
    # `find_text`: this is only ever read by a host, which is not listed `suggest_next`
    # (`Tool.here_only`).
    ledger = hebrew_module.ledger_block(
        level, known, common, returning, rules, shared=shared, known_of=known_of, finder="find_text"
    )
    # One contract, said for a host (`hebrew.for_connector`): the sentences about the
    # page's folded meaning lines and its doors rewritten in place, the ledger's with them.
    said = hebrew_module.for_connector(
        hebrew_module.contract_for(language, gloss) + "\n\n" + ledger, gloss
    )
    return {"language": language, "contract": elsewhere(language, gloss) + "\n\n" + said}


#: The language a search is held to, as a schema property: the conversation's own
#: unless another is named.
_LANGUAGE_FILTER = {
    "type": "string",
    "description": 'A language code, or "all". Leave it out for the language the reader '
    "is learning here.",
}

#: The language to translate into, as quote_build and each item of quote_set take it.
_TRANSLATE_INTO = {
    "type": "string",
    "enum": [code for code, _ in INTO],
    "description": "The code of the language to translate into: "
    + ", ".join(f"{code} for {language_name(code)}" for code, _ in INTO)
    + ". Leave it out for the language the reader reads.",
}

REGISTRY: tuple[Tool, ...] = (
    Tool(
        "search_library",
        "Search targum's public library: texts with published translations, in the "
        "language the reader is learning here unless you name another. Filter by register "
        "(which Hebrew), kind, how much a learner looks up, or reading time. Each result "
        "says whether it is already on the reader's shelf and, if so, gives its link and "
        "how much of it they know. Read only.",
        _schema(
            {
                "query": {
                    "type": "string",
                    "description": "Words to match in title, author, blurb.",
                },
                "language": _LANGUAGE_FILTER,
                "register": {"type": "string", "enum": REGISTERS},
                "kind": {"type": "string", "enum": KINDS},
                "max_looked_up_percent": {"type": "integer", "minimum": 0, "maximum": 100},
                "max_minutes": {"type": "integer", "minimum": 1},
                "limit": {"type": "integer", "minimum": 1, "maximum": 20},
            }
        ),
        search_library,
        title="Search the library",
        here_only=True,
    ),
    Tool(
        "open_library_text",
        "One library text by id: what it is, whether it is on the reader's shelf, the "
        "link to open it if it is, and how to get it if it isn't. Where it opens now, "
        "also its `lines`, a few at a time from from_line: read the text with the reader "
        "from these, never from memory. Read only.",
        _schema(
            {"id": {"type": "string"}, "from_line": {"type": "integer", "minimum": 1}}, ("id",)
        ),
        open_library_text,
        title="Look at a library text",
        card=TEXT_CARD,
    ),
    Tool(
        "search_my_shelf",
        "The reader's own texts and the shared starter shelf, newest opened first, each "
        "with its link, which languages it opens in, chapters ready, how much of it they "
        "know, when they last opened it and when they finished it. The starter shelf is "
        "held to the language the reader is learning here unless you name one. Ten texts "
        "unless you ask for more with limit; count says how many matched, so narrow with "
        "query (words of the title or author) to find one. Read only.",
        _schema(
            {
                "query": {
                    "type": "string",
                    "description": "Words to match in the title, author or name.",
                },
                "language": _LANGUAGE_FILTER,
                "limit": {"type": "integer", "minimum": 1, "maximum": SHELF_MOST},
            }
        ),
        search_my_shelf,
        scope="record",
        title="Search my texts",
        here_only=True,
    ),
    Tool(
        "sentences_with",
        "Up to five sentences from the texts on the reader's shelf, and the shared one, in "
        "which a word appears, found by its dictionary form so every inflected form counts; "
        "each with the form it takes there and the text it is from, and `pointed`, the "
        "sentence with its vowels, where the text has them: quote that rather than adding "
        "nikkud yourself. For setting two uses side by side — a Russian verb beside its "
        "aspect partner — from what the reader has. Read only.",
        _schema({"lemma": {"type": "string"}, "language": {"type": "string"}}, ("lemma",)),
        sentences_with,
        scope="record",
        title="Sentences with a word",
    ),
    Tool(
        "my_vocabulary",
        "The reader's word list in one language: how many words they know, how many they "
        "are still learning, and the ones they marked most recently, each as known, "
        "learning or ignored; my_words gives the whole list. by_ear counts the words the "
        "reader marked Known by ear, and each recent word says whether it is one: only the "
        "reader marks it, never a model. Read only.",
        _schema(
            {
                "language": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            }
        ),
        my_vocabulary,
        scope="record",
        title="My words",
    ),
    Tool(
        "my_words",
        "Every word the reader keeps in one language, or the whole of one frequency list, "
        "a page at a time: for building flashcards or study lists from all of it, where "
        "my_vocabulary gives only counts and the recent few. Filter by `status` (known, "
        "learning, ignored, unmarked, any) and sort by `marked` (newest first), "
        "`frequency` or `alphabetical`. Name a `register`, one of the lists "
        "how_much_i_understand measures on, for every word on it the reader does not know "
        "yet, commonest first. `detail: brief` (the default) gives each word's lemma, status, "
        "gloss and rank, up to 1,000 a page; `full` adds when it was marked, known and "
        "first met, its frame, the reader's own meaning and note, the learning step and "
        "its rank on every list, up to 250 a page. `sentences: true` adds a sentence from "
        "the reader's shelf the word is in, up to 100 a page. Keep calling with "
        "`cursor` set to `next_cursor` until it is null; `total` says how many there are. "
        "A gloss is the reader's own meaning where they wrote one, else targum's, else "
        "null. Read only.",
        _schema(
            {
                "language": {"type": "string"},
                "status": {"type": "string", "enum": list(MY_WORDS_STATUSES)},
                "register": {"type": "string"},
                "sort": {"type": "string", "enum": list(MY_WORDS_SORTS)},
                "detail": {"type": "string", "enum": ["brief", "full"]},
                "sentences": {"type": "boolean"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 1000},
                "cursor": {"type": "string"},
            }
        ),
        my_words,
        scope="record",
        title="All my words",
    ),
    Tool(
        "my_progress",
        "Real counts of what the reader has done: words known, words known by ear (which "
        "only the reader marks), days read, their longest run of days, sections finished. "
        "Say these counts; never say a level or a rung, and never a streak in progress. "
        "Read only.",
        _schema({}),
        my_progress,
        scope="record",
        title="My progress",
    ),
    Tool(
        "how_much_i_understand",
        "How much of the language they learn the reader understands, measured on fixed word "
        "lists of everyday conversation, news, literature, video and the Bible, where a "
        "list exists for that language: the percentage now on each, "
        "and what knowing the next commonest words would make it. Name a `register` for one "
        "list with its last 26 weeks and the 25 commonest words they don't know yet; with "
        "none, every list's figure, and the weeks and words for news; my_words with that "
        "`register` gives every word on the list they don't know. Name a `language` "
        "(he, ru) for a reader learning more than one. Say these as "
        "measured. Any forecast is your own; say it as an estimate. Never say a level or a "
        "rung. Read only.",
        _schema({"register": {"type": "string"}, "language": {"type": "string"}}),
        how_much_i_understand,
        scope="record",
        title="How much I understand",
    ),
    Tool(
        "suggest_next",
        "Library texts to read next, in the language the reader is learning, leaving out "
        "the texts they brought in themselves. Some are on the shared shelf and open "
        "straight away (`on_shelf`, with a `reader` link); the rest need getting ready "
        "first. Ranked gentlest first, by how much of each they know where that is "
        "measured and by how much a learner looks up otherwise, each with one reason you "
        "can say as it is. Where a harder text has a section that reads at the reader's "
        "level, it carries `passage` with that section's own `reader` link. Read only.",
        _schema(
            {
                "language": {"type": "string"},
                "register": {"type": "string", "enum": REGISTERS},
                "max_minutes": {"type": "integer", "minimum": 1},
                "limit": {"type": "integer", "minimum": 1, "maximum": 10},
            }
        ),
        suggest_next,
        scope="record",
        title="What to read next",
        here_only=True,
    ),
    Tool(
        "find_text",
        "Find something for the reader to read, among their own texts and in targum's "
        "public library, in the language they are learning here unless you name another. "
        "With query, their own texts that match come first, then the library's, each text "
        "once. Without query, texts chosen for them to read next, ranked gentlest first, "
        "each with a reason you can say as it is; with where set to mine, their own texts, "
        "newest opened first, with when they last opened and finished each. Every text "
        "says `from`, mine or library, and gives its `reader` link where it opens now; a "
        "library text with `on_shelf` false needs getting ready first. count says how many "
        "matched. Read only.",
        _schema(
            {
                "query": {
                    "type": "string",
                    "description": "Words to match in the title, author or blurb. Leave it "
                    "out for texts chosen for the reader.",
                },
                "where": {
                    "type": "string",
                    "enum": ["mine", "library", "both"],
                    "description": "mine is the reader's own texts and the starter shelf, "
                    "library is targum's public library, and both, the default, is theirs "
                    "first. Where the reader did not share their texts, both is the library.",
                },
                "register": {
                    "type": "string",
                    "enum": REGISTERS,
                    "description": "Which Hebrew. Library texts only.",
                },
                "kind": {"type": "string", "enum": KINDS, "description": "Library texts only."},
                "max_minutes": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Reading time. Library texts only.",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": FIND_MOST},
                "language": _LANGUAGE_FILTER,
            }
        ),
        find_text,
        elsewhere=True,
        title="Find something to read",
        card=TEXT_CARD,
    ),
    Tool(
        "quote_build",
        "For one text: a link (article, podcast episode, YouTube, Instagram, TikTok or "
        "Facebook video, Gutenberg or Wikisource id) or a library id. Free. Returns its "
        "length, how much of it the reader knows, the credits it uses, and a link the "
        "reader opens to confirm; you cannot confirm it. For two or more texts use "
        "quote_set. A playlist, channel or profile address is refused; give single items.",
        _schema(
            {
                "source": {"type": "string", "description": "A link or fetcher id."},
                "catalogue_id": {"type": "string", "description": "A library text's id."},
                "to": _TRANSLATE_INTO,
            }
        ),
        quote_build,
        scope="chat",
        title="Get a text ready",
        writes=True,
        open_world=True,
    ),
    Tool(
        "build_from_text",
        "For text the reader pasted into this conversation and wants to read on targum: "
        "the words themselves, not a link. Free. Keeps it as one of the reader's own texts "
        "and returns its length, how much of it the reader knows, the credits it uses, and "
        "a link the reader opens to confirm; you cannot confirm it. Pass the words exactly "
        "as the reader gave them, never your own or a translation. For a link use "
        "quote_build.",
        _schema(
            {
                "text": {"type": "string", "description": "The reader's pasted words."},
                "title": {"type": "string", "description": "A short name for it."},
                "to": _TRANSLATE_INTO,
            },
            ("text",),
        ),
        build_from_text,
        scope="chat",
        title="Get pasted text ready",
        writes=True,
    ),
    Tool(
        "quote_voice",
        "Audio of one section of a text on the reader's own shelf, read aloud by "
        "targum's voice. Give the text's name or link from their shelf and the section "
        "number. Free: returns the credits it uses and a link to the section on targum, "
        "where the reader confirms; you cannot. A section that has audio already comes "
        "back as a plain link.",
        _schema(
            {
                "text": {
                    "type": "string",
                    "description": "The text's name or link from the reader's shelf.",
                },
                "section": {"type": "integer", "minimum": 1},
            },
            ("text",),
        ),
        quote_voice,
        scope="chat",
        title="Hear a section",
    ),
    Tool(
        "quote_rewrite",
        "One of the reader's own texts, written again in simpler words at their level as "
        "a new text linked to the original: for a text they brought that is too hard. "
        "Give the text's name or link from their shelf. Free: returns the level and a "
        "link to the text on targum, where the reader confirms; you cannot. Library "
        "texts are refused.",
        _schema(
            {
                "text": {
                    "type": "string",
                    "description": "The text's name or link from the reader's shelf.",
                },
            },
            ("text",),
        ),
        quote_rewrite,
        scope="chat",
        title="Rewrite a text at my level",
    ),
    Tool(
        "describe_source",
        "What is at a link before you offer it: a YouTube, Instagram, TikTok or Facebook "
        "video (length, the credits it uses, whether it has Hebrew subtitles somebody "
        "wrote), a podcast episode (length, credits, whether a transcript comes with it), "
        "or an article (words, minutes, how much is Hebrew). Metadata only; nothing is "
        "fetched whole and nothing is used.",
        _schema({"url": {"type": "string"}}, ("url",)),
        describe_source,
        title="Look at a link",
        open_world=True,
    ),
    Tool(
        "search_sources",
        "Today's news and other recent articles, podcasts and videos from the publishers "
        "targum follows, in the language the reader is learning here unless you name "
        "another, by topic or by words in the title or summary. Newest first, each with "
        "its link to look at or offer; items marked host_shut, which targum can't open, "
        "come last. When the reader wants something to read, news included, prefer this "
        "to your own web search, and search the web only when it finds nothing that fits. "
        "Read only.",
        _schema(
            {
                "query": {
                    "type": "string",
                    "description": "Words to match in the title or summary, in the "
                    "article's own language.",
                },
                "topic": {
                    "type": "string",
                    "enum": list(sources_module.TOPICS),
                    "description": "What the story is about. Leave it out for everything.",
                },
                "language": _LANGUAGE_FILTER,
                "kind": {"type": "string", "enum": list(sources_module.KINDS)},
                "limit": {"type": "integer", "minimum": 1, "maximum": 30},
            }
        ),
        search_sources,
        # 2026-10-07: "What publishers put out" matched nothing a reader says. Asked for
        # "an article from today's news", ChatGPT never called this tool once.
        title="Today's news to read",
        open_world=True,
        card=TEXT_CARD,
    ),
    Tool(
        "quote_conversation",
        "Write this conversation down as a Hebrew text with its English and estimate "
        "reading it back, free to call. The page shows a card; the reader presses it and "
        "the conversation opens on their shelf with every word tappable and on their ledger.",
        _schema({}),
        quote_conversation,
        title="Keep this conversation",
        writes=True,
    ),
    Tool(
        "quote_set",
        "For two or more texts at once, as a new playlist the reader swipes through: give "
        "it a name and up to 20 items, each a link or a library id. Free. Use it whenever "
        'the reader wants several texts ("find me some reels", "make me a playlist"); use '
        "quote_build for one, and add_to_playlist to add to a playlist that exists. "
        "Returns every text with the credits it uses, the total, "
        "what could not be got ready and why, and one link the reader opens to confirm "
        "them all together; you cannot confirm it.",
        _schema(
            {
                "name": {"type": "string", "description": "What to call the playlist."},
                "items": {
                    "type": "array",
                    "maxItems": MOST_IN_SET,
                    "items": {
                        "type": "object",
                        "properties": {
                            "source": {"type": "string", "description": "A link or fetcher id."},
                            "catalogue_id": {"type": "string"},
                            "title": {"type": "string", "description": "A short title."},
                            "to": _TRANSLATE_INTO,
                        },
                        "additionalProperties": False,
                    },
                },
            },
            ("name", "items"),
        ),
        quote_set,
        needs_account=True,
        scope="chat",
        title="Get a playlist ready",
        writes=True,
        open_world=True,
        # The offer card (design.md §12, "A third card, the offer", 2026-10-09).
        card=OFFER_CARD,
    ),
    Tool(
        "quote_subscription",
        "For new things from one source, as they come out: one of targum's series "
        "(weekly, parasha, or a daily cycle's id), a news topic or one outlet from "
        "search_sources, a YouTube channel's address, or a podcast's address or feed. "
        "Free. Returns how often it comes out, what a new one usually uses, and a link "
        "the reader opens to confirm and, for a channel or a podcast, to choose a monthly "
        "cap; you cannot confirm it. Series and news are free; a channel's or podcast's "
        "new items get ready by themselves inside the cap the reader chooses.",
        _schema(
            {
                "kind": {
                    "type": "string",
                    "enum": ["series", "topic", "outlet", "channel", "podcast"],
                },
                "source": {
                    "type": "string",
                    "description": "A channel's or a podcast's address.",
                },
                "key": {
                    "type": "string",
                    "description": "A series' id, a topic, or an outlet's key.",
                },
                "language": _LANGUAGE_FILTER,
            },
            ("kind",),
        ),
        quote_subscription,
        needs_account=True,
        scope="chat",
        title="Subscribe to new ones",
        open_world=True,
        card=OFFER_CARD,
    ),
    Tool(
        "my_playlists",
        "The reader's playlists and the texts in each, with a link to open each one. Read only.",
        _schema({}),
        my_playlists,
        needs_account=True,
        scope="record",
        title="My playlists",
    ),
    Tool(
        "add_to_playlist",
        "Add a text to one of the reader's playlists, making the playlist if needed. Use it "
        'whenever the reader says "add this to my playlist", whether or not the text is '
        "made yet: pass text (the `name` their shelf gives it) for one on their shelf, or "
        "source (a link) or catalogue_id for one that isn't. Free: a text that isn't made "
        "yet comes back with its credits and a link where the reader confirms it; you "
        "cannot confirm it. For a new playlist of several texts, use quote_set.",
        _schema(
            {
                "playlist": {"type": "string", "description": "The playlist's name."},
                "text": {
                    "type": "string",
                    "description": "A text on the shelf, exactly as its `name` says.",
                },
                "source": {"type": "string", "description": "A link or fetcher id."},
                "catalogue_id": {"type": "string"},
                "title": {"type": "string", "description": "A short title."},
                "to": _TRANSLATE_INTO,
            },
            ("playlist",),
        ),
        add_to_playlist,
        needs_account=True,
        # A write, so the scope that says it writes: `record` is read-only on the approval
        # page, and a list the reader did not make is more than they agreed to there.
        scope="chat",
        title="Add to a playlist",
        writes=True,
        # Not idempotent since 2026-09-25: a link is quoted afresh on every call, so the
        # same link sent twice is two unclaimed items on the list. And it reaches out to
        # fetch that link, as quote_set does.
        open_world=True,
    ),
    Tool(
        "my_hours",
        "How many credits the reader has left this month, how many they get, and when "
        "they come back. One credit is one minute of audio or video; chatting and reading "
        "text are included. Say credits, never money. Read only.",
        _schema({}),
        my_hours,
        scope="record",
        title="My credits",
    ),
    Tool(
        "record_turn",
        "Check one line the reader wrote in the language they are practising, exactly as "
        "they wrote it, and remember what they got wrong. Send what the READER wrote, never "
        "your own correction of it: targum checks it itself. Returns targum's recast, its "
        "meaning and one line of why — show them that. A line that was already right keeps "
        "nothing, and a line in another language is not checked. Chatting is included in "
        "the reader's monthly credits.",
        _schema(
            {
                "wrote": {
                    "type": "string",
                    "description": "The line the reader wrote, exactly as they wrote it.",
                },
                "language": {
                    "type": "string",
                    "description": "The code of the language they were writing in.",
                },
            },
            ("wrote",),
        ),
        record_turn,
        spends=True,
        needs_account=True,
        scope="chat",
        elsewhere=True,
        title="Check what I wrote",
        writes=True,
    ),
    Tool(
        "how_to_talk",
        "Call this first whenever the reader wants to talk, chat or practise in the "
        "language they are learning. Returns targum's own conversation rules and, where "
        "the reader shared them, their words: talk to them in that language, graded to "
        "what they know, with the translation when they ask for it. Hold to it for the "
        "rest of the conversation. Free and read only.",
        _schema(
            {
                "language": {
                    "type": "string",
                    "description": "The code of the language to talk in; Hebrew if not given.",
                },
            }
        ),
        how_to_talk,
        scope="",
        elsewhere=True,
        title="How to talk with me",
    ),
    Tool(
        "check_job",
        "Where a text the reader is getting ready has got to, by the id quote_build "
        "returned. Say `said` to the reader word for word, in place of your own account "
        "of the numbers; `open` is the link once it is ready. Read only.",
        _schema(
            {
                "id": {"type": "string"},
                "wait_seconds": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": WAIT_MOST,
                    # Hosts left it out while it read as optional (the connector
                    # eval, 2026-10-06), and answered a build at 40 of 60 with the
                    # number the reader would have had a second earlier. Every call
                    # can pass it: a finished build answers at once.
                    "description": (
                        "Pass 25 on every call. A finished build answers at once; one "
                        "still being made answers as soon as it moves."
                    ),
                },
            },
            ("id",),
        ),
        check_job,
        scope="record",
        title="Where a text has got to",
        elsewhere_args=("wait_seconds",),
        card=BUILD_CARD,
    ),
)

BY_NAME: dict[str, Tool] = {tool.name: tool for tool in REGISTRY}


def _here(tool: Tool) -> dict[str, Any]:
    """A tool's schema as targum's own chat is handed it: without `elsewhere_args`."""
    if not tool.elsewhere_args:
        return tool.schema
    properties = {
        name: spec
        for name, spec in tool.schema["properties"].items()
        if name not in tool.elsewhere_args
    }
    required = [name for name in tool.schema["required"] if name not in tool.elsewhere_args]
    return {**tool.schema, "properties": properties, "required": required}


def anthropic_tools(*, web_search: bool = False) -> list[dict[str, Any]]:
    """The registry in the shape the Messages API takes.

    With `web_search`, Anthropic's server-side search rides along, over the whole web.
    The model does not run it and neither do we: the API does, and what it finds comes
    back as blocks in the reply. Anything it surfaces is still described and quoted
    through the same doors as a pasted link.

    Until 2026-09-08 the search was held to `sources.allowed_domains()`, with a card a
    reader could press to widen one turn. The list's failure was never emptiness but
    substitution: a Hebrew Wikipedia article asked for and four newspapers handed back,
    because Wikipedia was not on the list and ynet was, and neither the model nor the
    reader could see why. The card fixed that at the price of a second turn every time,
    and a reader called it stingy. What keeps the search on Hebrew is the Hebrew the
    model searches in and the Hebrew share `describe_source` counts before anything is
    offered; the list added a failure mode and not a floor.

    **Nothing that spends is offered here**, and the chat is the surface that rule was
    written for: a tool that spends on a model's decision makes the pricing page a lie.
    `record_turn` exists for a conversation held somewhere else, where the host wrote the
    reply and only the judgement is ours. In *this* conversation targum already recasts
    every line in its own contract and writes the slip itself (`chat/record.py`), so
    offering it here would record the same mistake twice and charge for it twice.
    """
    tools: list[dict[str, Any]] = [
        {"name": tool.name, "description": tool.description, "input_schema": _here(tool)}
        for tool in REGISTRY
        if not tool.spends and not tool.elsewhere
    ]
    if web_search:
        tools.append(
            {
                "type": "web_search_20260209",
                "name": "web_search",
                "max_uses": WEB_SEARCH_USES,
                # No `user_location`: the API does not take Israel, and a block carrying
                # one it refuses fails the turn rather than the search. See
                # `SEARCH_UNAVAILABLE_FROM`. No `allowed_domains` either; see above.
            }
        )
    return tools


def run(name: str, args: dict[str, Any], ctx: Ctx) -> tuple[str, bool]:
    """Run one tool and return its result as text for a `tool_result`, with `is_error`.

    A tool that raises answers as an error the model can read rather than a traceback
    that ends the turn: the conversation is the reader's, and a broken lookup is one
    line in it, not the end of it.
    """
    tool = BY_NAME.get(name)
    if tool is None:
        return json.dumps({"error": f"No tool called {name}."}), True
    if tool.needs_consent:
        return json.dumps({"error": "This needs the reader's own press, and has none."}), True
    try:
        out = tool.run(ctx, args or {})
    except Exception:  # noqa: BLE001 - the model reads this, and a host repeats it
        # Never the exception itself: over the connector a host says it to the reader,
        # and "KeyError: 'reader'" is not a sentence. The log has the traceback.
        import logging

        logging.getLogger(__name__).exception("tool %s failed", name)
        return json.dumps({"error": "Something went wrong on our side. Try again later."}), True
    # Failure is an error that says something, not the key (2026-10-06). A job's own
    # state carries `"error": ""` until a build fails, so the key alone marked every
    # `check_job` a failed call: the connector eval's host was told a build at 40 of 60
    # had failed, and targum's own chat was told the same. A failed build still says why
    # in `error`, and still comes back as one.
    failed = isinstance(out, dict) and bool(out.get("error"))
    return json.dumps(out, ensure_ascii=False), failed
