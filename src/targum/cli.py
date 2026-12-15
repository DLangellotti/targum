"""The targum command line."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from collections.abc import Iterable, Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, NoReturn
from urllib.parse import urlparse

import typer
from rich.console import Console
from rich.progress import BarColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table

from . import config as config_module
from . import ingest
from . import segment as segment_module
from . import translate as translate_module
from .cache import Cache
from .errors import TargumError
from .ids import slug
from .models import Document, Style, is_biblical
from .paths import cache_dir, config_path, model_dir, settle_hf_home, write_atomic
from .pipeline import Build

if TYPE_CHECKING:
    from collections.abc import Callable

    from .annotate import Annotator
    from .annotate.gloss import GlossProvider
    from .tables import Store
    from .vocalize import Vocalizer
    from .weekly.models import Edition, Issue

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help=(
        "Read a text in the language you are learning, with a translation beside it.\n\n"
        "Start with: targum serve"
    ),
)
models_app = typer.Typer(no_args_is_help=True, help="Manage language models.")
weekly_app = typer.Typer(no_args_is_help=True, help="The weekly digest.")
parasha_app = typer.Typer(no_args_is_help=True, help="The weekly Torah portion.")
daily_app = typer.Typer(no_args_is_help=True, help="The daily learning cycles.")
cache_app = typer.Typer(no_args_is_help=True, help="Manage the cache.")
video_app = typer.Typer(no_args_is_help=True, help="The curated video shelf.")
export_app = typer.Typer(no_args_is_help=True, help="A text in another form.")
corpus_app = typer.Typer(no_args_is_help=True, help="The corpus ledger as a dataset.")
tables_app = typer.Typer(no_args_is_help=True, help="The language tables, which stay private.")
topics_app = typer.Typer(
    no_args_is_help=True, help="Topic tags on Hebrew lemmas, which stay private."
)
app.add_typer(models_app, name="models")
app.add_typer(cache_app, name="cache")
app.add_typer(weekly_app, name="weekly")
app.add_typer(parasha_app, name="parasha")
app.add_typer(daily_app, name="daily")
app.add_typer(video_app, name="video")
app.add_typer(export_app, name="export")
app.add_typer(corpus_app, name="corpus")
app.add_typer(tables_app, name="tables")
app.add_typer(topics_app, name="topics")
finds_app = typer.Typer(
    no_args_is_help=True, help="Things to read targum finds on the web (targum-internal#619)."
)
app.add_typer(finds_app, name="finds")
grow_app = typer.Typer(
    no_args_is_help=True,
    help="What grows a language's shelf by itself, on the box (design.md §12, 2026-11-17).",
)
app.add_typer(grow_app, name="grow")
talmud_app = typer.Typer(
    no_args_is_help=True, help="The Bavli, an amud a reader, read at /daf (2026-12-02)."
)
app.add_typer(talmud_app, name="talmud")

console = Console()
err = Console(stderr=True)


def _show_version(value: bool) -> None:
    """The first question anyone helping with a bug report asks."""
    if not value:
        return
    from importlib.metadata import PackageNotFoundError, version

    try:
        console.print(f"targum {version('targum')}")
    except PackageNotFoundError:  # running from a source tree
        console.print("targum (unpackaged source tree)")
    raise typer.Exit()


@app.callback()
def _root(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_show_version,
            is_eager=True,
            help="Show the version and exit.",
        ),
    ] = False,
) -> None:
    return


# Above this, a run asks before it spends.
CONFIRM_ABOVE_USD = 0.50


def fail(error: TargumError) -> NoReturn:
    """Print what went wrong and stop.

    `NoReturn` rather than `None` because it never does: annotated as returning, every
    caller afterwards has to convince a type checker that the value it just failed over
    is not None, which is a check for a state that cannot happen.
    """
    err.print(f"[red]{error.message}[/red]")
    if error.hint:
        err.print(f"[dim]{error.hint}[/dim]")
    raise typer.Exit(1)


def journal_logging() -> None:
    """Send INFO and above to stderr, which systemd writes to the journal.

    Nothing configured logging until 2026-10-06, so Python kept its default of WARNING and
    dropped every `log.info` the server wrote, including the connector's per-tool timings
    (`mcp_http._call`), which were added so a slow tool could be found. Hosted only: the
    local server talks to somebody at a terminal, and the lines below are for the box.
    No timestamp, because the journal stamps each line itself.
    """
    import logging

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@app.command()
def serve(
    port: Annotated[int, typer.Option("--port", help="Port to listen on.")] = 8420,
    out: Annotated[Path | None, typer.Option("--out", help="Where your targums are kept.")] = None,
    open_browser: Annotated[
        bool, typer.Option("--open/--no-open", help="Open the page automatically.")
    ] = True,
    max_cost: Annotated[
        float, typer.Option("--max-cost", help="Most one text may cost, in dollars.")
    ] = 2.00,
    budget: Annotated[
        float, typer.Option("--budget", help="Most this session may spend, in dollars.")
    ] = 10.00,
    store: Annotated[
        Path | None, typer.Option("--store", help="Where your words are kept.")
    ] = None,
) -> None:
    """Open a page for building targums, without the terminal."""
    from .serve import default_store, start

    directory = out or Path.cwd() / "targum-out"
    words = store or default_store()
    directory.mkdir(parents=True, exist_ok=True)

    # Hosted is configuration, not a different program. Set these in the deployment's
    # environment and `targum serve` is the public server; leave them and it is the
    # local one it has always been. Read before `announce` because what it should say
    # depends on which of the two this is.
    public = os.environ.get("TARGUM_PUBLIC_ADDRESS", "").strip()
    hosted = os.environ.get("TARGUM_REQUIRE_ACCOUNT", "").strip().lower() in {"1", "true", "yes"}

    def announce(address: str) -> None:
        # Hosted this goes to a journal rather than to somebody sitting in front of it,
        # and every line below is untrue there: there is no key in the address, the box
        # is reachable from everywhere on purpose, and nobody is going to press Ctrl-C.
        if hosted:
            console.print(f"[green]targum[/green] is serving [bold]{address}[/bold]")
            console.print(f"[dim]Words in {words}. Targums in {directory}.[/dim]")
            return
        # The key is part of the address, so it has to be printed with it — and it is
        # a different key every start, which is why a bookmark of this never works.
        console.print(f"[green]targum[/green] is at [bold]{address}[/bold]")
        console.print(
            "[dim]It should have opened by itself. This link changes every time targum "
            "starts, so open it from here rather than from a bookmark.[/dim]"
        )
        console.print(
            "[dim]Only this machine can reach it. Keep this window open while you read; "
            "Ctrl-C here stops it.[/dim]"
        )
        console.print(f"[dim]Your targums are saved in {directory}[/dim]")
        # Said separately from the readers, because it is somewhere else on purpose:
        # readers can be rebuilt and a word list cannot, so deleting the one must not
        # be a way of losing the other.
        console.print(f"[dim]Your words are kept in {words}, and stay there.[/dim]")
        console.print(
            f"[dim]Spending is capped at ${max_cost:.2f} per text and ${budget:.2f} this "
            f"session. You see the price before anything is spent.[/dim]"
        )

    if hosted:
        journal_logging()

    if hosted and not os.environ.get("TARGUM_SMTP_HOST", "").strip():
        # Otherwise the door is shut and there is no way to knock: every route asks
        # for an account, and the only way to get one is a link nobody can send.
        fail(
            TargumError(
                "targum is set to require an account but has no way to send email.",
                "Set TARGUM_SMTP_HOST and its companions, or unset TARGUM_REQUIRE_ACCOUNT.",
            )
        )
    if hosted and not public:
        fail(
            TargumError(
                "targum is set to require an account but does not know its own address.",
                "Set TARGUM_PUBLIC_ADDRESS=https://targum.page, or the sign-in links it "
                "emails will point at the server's own loopback address.",
            )
        )

    try:
        start(
            directory,
            store=words,
            port=port,
            open_browser=open_browser,
            max_cost=max_cost,
            budget=budget,
            announce=announce,
            require_account=hosted,
            keep_feeds=hosted,
            keep_subscriptions=hosted,
            keep_purging_nightly=hosted,
            public_address=public,
        )
    except TargumError as error:
        fail(error)
    console.print(f"[dim]Stopped. Your targums are still in {directory}[/dim]")


@app.command()
def preflight(
    port: Annotated[int, typer.Option("--port", help="The port serve will bind.")] = 8420,
    out: Annotated[Path | None, typer.Option("--out", help="Where targums are kept.")] = None,
    store: Annotated[Path | None, typer.Option("--store", help="Where words are kept.")] = None,
    connect: Annotated[
        bool, typer.Option("--connect/--no-connect", help="Also try reaching the mail host.")
    ] = True,
) -> None:
    """Check a deployment before a reader does.

    A deployment fails either here, where it costs a minute, or at somebody's first
    sign-in, where it costs the only alpha reader there is. Run it after every deploy.
    Exits non-zero if anything would present a broken product, so a deploy script can
    stop on it.
    """
    from .preflight import fatal
    from .preflight import preflight as run
    from .serve import default_store

    words = store or default_store()
    directory = out or Path.cwd() / "targum-out"
    checks = run(words, directory, port=port, connect=connect)

    for check in checks:
        colour = {"ok": "green", "warn": "yellow", "FAIL": "red"}[check.state]
        console.print(f"[{colour}]{check.state:>4}[/{colour}]  {check.name:<24} {check.detail}")
        if check.fix and not check.ok:
            console.print(f"        [dim]{check.fix}[/dim]")

    broken = fatal(checks)
    if broken:
        console.print(f"\n[red]{len(broken)} of {len(checks)} would fail a reader.[/red]")
        raise typer.Exit(1)
    console.print(f"\n[green]Ready.[/green] [dim]{len(checks)} checks.[/dim]")


@app.command()
def invite(
    email: Annotated[str | None, typer.Argument(help="The address to let in.")] = None,
    remove: Annotated[
        str | None, typer.Option("--remove", help="Take an address off the list.")
    ] = None,
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """Say who may open an account.

    Hosted, nobody may until they are on this list — an empty list means nobody rather
    than everybody, so a box standing on a public address with a funded key does not let
    whoever finds it start spending. The first invitation is made here, on the box, which
    is what makes having the box the root of the whole thing.

    Taking an address off stops it opening a *new* account; anyone already reading keeps
    their words. It also bars that inbox at the open door (`TARGUM_OPEN_SIGNUP`), which
    would otherwise let it straight back in; inviting it again lifts that. Use the
    account-deletion path to remove a person.

    With no arguments, lists who is on it.
    """
    from .accounts import Store
    from .serve import default_store

    keeping = Store(store or default_store())

    if remove:
        gone = keeping.uninvite(remove)
        if gone:
            console.print(f"[green]Removed[/green] {remove}")
        else:
            console.print(f"[dim]{remove} was not on the list[/dim]")
        return

    if email:
        try:
            added = keeping.invite(email)
        except ValueError as error:
            fail(TargumError(str(error), "Try: targum invite someone@example.com"))
        console.print(f"[green]Invited[/green] {added}")
        return

    people = keeping.invitations()
    if not people:
        console.print("[dim]Nobody is invited. Hosted, that means nobody can join.[/dim]")
        return
    for person in people:
        console.print(person)
    console.print(f"[dim]{len(people)} invited[/dim]")


@app.command(name="open-the-door")
def open_the_door(
    count: Annotated[
        int, typer.Option("--count", "-n", help="How many to let in, oldest first.")
    ] = 5,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Say who would be let in, and change nothing.")
    ] = False,
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """Let the next few people off the waitlist in, and write to each of them.

    The front door promises "We're opening in small groups. We'll email you when your
    turn comes." This keeps that promise: the oldest confirmed addresses that have not
    been invited yet, in the order they joined, each put on the guest list and each sent
    a mail in the language they joined in.

    Safe to run again. An address already stamped as invited is never picked twice, and
    one whose mail could not be sent is left unstamped so the next run tries it again.

    `--dry-run` resolves the same list and changes nothing, which is how to ask who is
    next without letting them in.
    """
    from .accounts import Store
    from .doorway import open_the_door as opening
    from .mail import from_environment
    from .serve import default_store

    keeping = Store(store or default_store())
    if dry_run:
        rows = opening(keeping, None, "", count, dry_run=True)
        if not rows:
            console.print("[dim]Nobody is waiting who has not already been let in.[/dim]")
            return
        for row in rows:
            console.print(f"{row.email} [dim]{row.language or 'en'}[/dim]")
        console.print(f"[dim]{len(rows)} would be let in[/dim]")
        return

    try:
        where = os.environ.get("TARGUM_PUBLIC_ADDRESS", "").strip()
        rows = opening(keeping, from_environment(), where, count)
    except ValueError as error:
        fail(
            TargumError(
                str(error),
                "Set TARGUM_PUBLIC_ADDRESS and the SMTP settings, and run this on the box.",
            )
        )

    if not rows:
        console.print("[dim]Nobody is waiting who has not already been let in.[/dim]")
        return
    for row in rows:
        if row.ok:
            console.print(f"[green]Let in[/green] {row.email} [dim]{row.language or 'en'}[/dim]")
        else:
            console.print(f"[red]Could not write to[/red] {row.email} [dim]{row.failed}[/dim]")
    let_in = sum(1 for row in rows if row.ok)
    console.print(f"[dim]{let_in} of {len(rows)} let in[/dim]")
    # A saved link is built by the server that lets somebody in (targum-internal#399), and
    # this command has no worker to build with. Said, so nobody is promised it silently.
    unbuilt = [row.email for row in rows if row.ok and keeping.waiting_link(row.email)]
    if unbuilt:
        console.print(
            f"[yellow]{len(unbuilt)} saved link(s) not built here[/yellow] "
            "[dim]— the back office's Let in builds them; from here they wait.[/dim]"
        )


@app.command(name="comp-beta")
def comp_beta(
    until: Annotated[
        str,
        typer.Option("--until", help="The first day the comp no longer holds, as YYYY-MM-DD."),
    ],
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Say who would be comped, and change nothing.")
    ] = False,
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """Comp every account that exists now to Plan, until a day (targum-internal#59).

    Run once, on the day `TARGUM_PLANS` goes on (design.md §12, "Signup opens before
    payments, and the beta is comped to Plan", 2026-11-15): every account, and every
    invitation not used yet, is on Plan until `--until`, and on that day the comp simply
    ends. Somebody let in from the waitlist while plans are still off is comped by Let in
    itself; once they are on, Let in comps nobody (2026-11-18) and only this command comps.

    Safe to run again: an account already comped as long is left alone, so a second run
    comps nobody. A comp running longer is never shortened. `--dry-run` says who would be
    comped and changes nothing.
    """
    from .accounts import Store
    from .serve import default_store

    # Only the canonical form, YYYY-MM-DD: the store compares days as text, so
    # "20270304" (which `fromisoformat` takes) would sort before every real day and
    # could never be overwritten by a longer comp (qa-claude on targum#1267).
    try:
        day = date.fromisoformat(until)
    except ValueError:
        day = None
    if day is None or day.isoformat() != until:
        fail(TargumError(f"{until} is not a day.", "Try: targum comp-beta --until 2027-03-04"))
    # A day already here comps nobody, and a typo of the year would say it worked.
    if day <= datetime.now(UTC).date():
        fail(
            TargumError(
                f"{until} is not after today, so the comp would already have ended.",
                "Give the first day the comp no longer holds, e.g. --until 2027-03-04",
            )
        )
    keeping = Store(store or default_store())
    accounts, invited = keeping.comp_everyone(until, dry_run=dry_run)
    for email in accounts:
        console.print(f"{email} [dim]account[/dim]")
    for email in invited:
        console.print(f"{email} [dim]invited, no account yet[/dim]")
    verb = "would be comped" if dry_run else "comped"
    console.print(
        f"[dim]{len(accounts)} account(s) and {len(invited)} invitation(s) {verb}"
        f" to Plan until {until}[/dim]"
    )


@app.command(name="catalogue-lemmas")
def catalogue_lemmas(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    write: Annotated[
        Path | None,
        typer.Option("--write", help="Where to put the index. Default: beside the catalogue."),
    ] = None,
) -> None:
    """Collect every catalogue text's dictionary forms into one index.

    The library says how much of a text you already know, and until now it could only
    say it about a text you had already built — which for a new reader is none of them,
    on a page whose whole promise is being sorted by what you know
    (targum-internal#293).

    This reads the annotation each built copy already carries and writes the lemmas
    beside the catalogue, where the server can measure any row against a reader's words
    without building anything. It buys nothing and annotates nothing: a catalogue text
    with no built copy on this machine is left out, and `targum rebuild --words` or a
    seed run is what brings it in. Safe to run again; it rewrites the whole index.

    It also counts how often each word comes round in each text (targum-internal#95,
    #96), from the same annotations, and leaves each text's places cached beside it as
    `occurrences.json`. Nothing reads the counts on a page yet.
    """
    from . import catalogue as catalogue_module
    from .coverage import build_index, lemmas, units_in, write_index
    from .occurrences import text_occurrences

    root = out or Path("targum-out")
    if not root.is_dir():
        fail(TargumError(f"{root} is not a directory.", "Point --out at your targums."))

    by_source = {entry.source: entry.id for entry in catalogue_module.everything()}
    found: dict[str, list[str]] = {}
    tallies: dict[str, dict[str, int]] = {}
    # Each counted text's multiword units (design.md §12, "An idiom is one word to know",
    # 2026-11-05), read off the same annotation as its words.
    joined: dict[str, dict[str, int]] = {}
    for document in sorted(root.glob("*/*/document.json")):
        try:
            source = str(json.loads(document.read_text(encoding="utf-8")).get("source", ""))
        except (OSError, json.JSONDecodeError):
            continue
        entry_id = by_source.get(source)
        if not entry_id or entry_id in found:
            continue
        words = lemmas(document.parent)
        if words:
            found[entry_id] = words
            counted = text_occurrences(document.parent)
            if counted is not None:
                tallies[entry_id] = counted.totals()
                joined[entry_id] = units_in(document.parent)

    index = build_index(found, tallies, joined)
    where = write or (
        (catalogue_module.catalogue_path() or Path.home() / ".targum" / "catalogue.json").parent
        / "lemmas.json"
    )
    write_index(where, index)
    reach = len(index.texts)
    console.print(
        f"[green]{reach}[/green] of {len(by_source)} catalogue texts "
        f"[dim]{len(index.words):,} distinct words → {where}[/dim]"
    )
    if index.counts:
        running = sum(sum(tally) for tally in index.counts.values())
        console.print(f"[dim]{len(index.counts)} counted, {running:,} running words[/dim]")
    if reach < len(by_source):
        console.print(
            f"[dim]{len(by_source) - reach} have no built copy here; "
            f"build them with their words to bring them in.[/dim]"
        )


@app.command()
def triage(
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
    days: Annotated[int, typer.Option("--days", help="How far back faults count.")] = 7,
) -> None:
    """Sunday's triage: the open Tell us messages and the week's browser faults.

    Each comes with a draft `beta-found` card to finish and file (targum-internal#459).
    Reads the database and writes nothing. On the box, `deploy/triage.sh` runs it against
    the site's own database, where the messages are.
    """
    from . import triage as triaging
    from .serve import default_store

    print(triaging.report(store or default_store(), days=days), end="")


@app.command(name="test-account")
def test_account(
    email: Annotated[str | None, typer.Argument(help="The address to make a test account.")] = None,
    link: Annotated[
        bool, typer.Option("--link", help="Print a one-time sign-in link for it.")
    ] = False,
    address: Annotated[
        str | None,
        typer.Option("--address", help="The site's address (default: TARGUM_PUBLIC_ADDRESS)."),
    ] = None,
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """Make an account for testing, whose memory is wiped each time it signs out.

    Signing out of a test account empties it — words, progress, what it said on arrival,
    conversations, lists, connections and the texts it built — and keeps the account and
    its invitation, so the next sign-in is a new reader's first visit. Refused for an
    address that already has a real account.

    `--link` prints a one-time sign-in link, for testing without reading the address's
    mail. It works for test accounts only. With no arguments, lists them.
    """
    from .accounts import Store
    from .serve import default_store

    keeping = Store(store or default_store())
    if not email:
        found = keeping.test_accounts()
        for one in found:
            console.print(one)
        console.print(f"[dim]{len(found)} test account(s)[/dim]")
        return
    try:
        made = keeping.make_test_account(email)
    except ValueError as error:
        fail(TargumError(str(error), "Try: targum test-account test@example.com"))
    console.print(f"[green]Test account[/green] {made} — wiped at every sign-out")
    if not link:
        return
    where = (address or os.environ.get("TARGUM_PUBLIC_ADDRESS", "")).strip().rstrip("/")
    if not where:
        fail(
            TargumError(
                "No address for the link.",
                "Set TARGUM_PUBLIC_ADDRESS, or pass --address https://targum.page",
            )
        )
    token = keeping.test_sign_in(made)
    # Plain print, not the console: a link wrapped at the terminal's width is a link
    # that does not work when it is copied.
    print(f"{where}/account/enter?t={token}")


@app.command()
def admin(
    email: Annotated[
        str | None, typer.Argument(help="The address to put beyond the rails.")
    ] = None,
    remove: Annotated[
        str | None, typer.Option("--remove", help="Put an address back under them.")
    ] = None,
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """Say who runs this box.

    An admin is exempt from the per-account spend rails — the daily one and the monthly
    one — because those exist to stop a reader running up somebody else's bill, and the
    person paying it is not that reader. Nothing else is waived: the per-text cap and the
    whole-box daily ceiling still apply, and that ceiling is the runaway guard, which does
    not care whose account a loop is on.

    Making somebody an admin invites them too. An admin who cannot sign in is not one,
    and having to say it twice is a way of getting it half done.

    With no arguments, lists who is one.
    """
    from .accounts import Store
    from .serve import default_store

    keeping = Store(store or default_store())

    if remove:
        gone = keeping.unadmin(remove)
        if gone:
            console.print(f"[green]Removed[/green] {remove} [dim]— the invitation stays[/dim]")
        else:
            console.print(f"[dim]{remove} was not an admin[/dim]")
        return

    if email:
        try:
            added = keeping.make_admin(email)
        except ValueError as error:
            fail(TargumError(str(error), "Try: targum admin someone@example.com"))
        console.print(f"[green]Admin[/green] {added} [dim]— invited, and beyond the rails[/dim]")
        return

    people = keeping.admins()
    if not people:
        console.print("[dim]Nobody is an admin. Everyone is held to the spend rails.[/dim]")
        return
    for person in people:
        console.print(person)
    console.print(f"[dim]{len(people)} admin(s)[/dim]")


@app.command()
def measures(
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where the readers are, for which shelf each text is on."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="The same answers as data.")] = False,
) -> None:
    """The six beta measures, read off the store and nothing else.

    Whether a reader comes back for a second text, how far they got into the first,
    whether the two shelves share readers, how often the audio is played, who the readers
    are, and how much they read a month. Counted from what the store holds; no model is
    asked for anything and nothing is spent. Where the store does not hold the answer
    the report says so in the answer's place, with what would have to be recorded first.

    Run weekly and keep the output: the numbers are the beta, and they cannot be
    collected after the fact.
    """
    import json

    from .measures import as_state, measure_store, report
    from .serve import default_store

    found = measure_store(store or default_store(), out or Path("targum-out"))
    # Plain text on stdout rather than through the console: the report is kept and
    # pasted, and a line the console had folded to fit a terminal is not the line.
    if as_json:
        typer.echo(json.dumps(as_state(found), ensure_ascii=False, indent=2))
        return
    typer.echo(report(found), nl=False)


@app.command()
def evals(
    record: Annotated[
        Path | None,
        typer.Option("--record", help="A scorecard.json from scripts/score_annotation.py."),
    ] = None,
    stage: Annotated[
        str, typer.Option("--stage", help="Which stage the scorecard measured.")
    ] = "lemma",
    ledger: Annotated[Path | None, typer.Option("--ledger", help="Which ledger file.")] = None,
    note: Annotated[str, typer.Option("--note", help="What was different about this run.")] = "",
    check: Annotated[
        bool, typer.Option("--check", help="Exit 1 where a score crosses evals/floors.json.")
    ] = False,
    fingerprint: Annotated[
        list[Path] | None,
        typer.Option(
            "--fingerprint",
            help="Print the gold= fingerprint of these reference files, and nothing else.",
        ),
    ] = None,
) -> None:
    """Where each stage stands, and what its last change did to it.

    With no arguments, the ledger as a table: the newest score for every measurement and
    how far it moved from the last *different* version, so a re-run reports nothing and a
    change reports how much.

    `--record scorecard.json` adds the numbers a scoring run produced.
    `scripts/score_annotation.py` already writes that file; this reads it rather than
    re-running anything, because scoring loads a BERT model and takes minutes, and
    recording a number should not need one.

    The ledger is a file in the repository, appended to and never rewritten. A score is a
    number about content rather than content, so it is public, and keeping it in git
    means the commit that moved a number sits beside the number.

    `--check` reads `evals/floors.json` — where each measurement may not fall below, or
    rise above, for the system the shelf runs — and exits 1 naming every line crossed.
    `tests/test_evals.py` runs the same check over the committed ledger, so a PR that
    records a worse number fails CI until the floor is moved in the same PR, in the open.

    `--fingerprint <file> [--fingerprint <file> …]` prints what a row's `gold=` would be
    over those files, so a number can be checked against the set it was scored on
    (targum-internal#351; `evals/SOURCES.md` says which files each eval reads).
    """
    from . import evals as ledger_module

    if fingerprint:
        typer.echo(ledger_module.fingerprint(fingerprint))
        return

    path = ledger or ledger_module.DEFAULT
    if record is not None:
        payload = json.loads(record.read_text())
        rows = ledger_module.rows_from_scorecard(payload, stage=stage, note=note)
        if not rows:
            console.print("[yellow]Nothing to record[/yellow] — no scored rates in that file.")
            return
        written = ledger_module.append(rows, path)
        console.print(f"[green]Recorded[/green] {written} rows to {path}")
    rows_read = ledger_module.read(path)
    typer.echo(ledger_module.table(rows_read))
    if check:
        crossed = ledger_module.breaches(rows_read, ledger_module.floors())
        for one in crossed:
            console.print(f"[red]below the floor[/red] {one}")
        if crossed:
            raise typer.Exit(code=1)
        console.print("[green]Every floor holds.[/green]")


@app.command(
    name="eval",
    context_settings={"allow_extra_args": True, "ignore_unknown_options": True},
)
def eval_command(
    ctx: typer.Context,
    name: Annotated[str, typer.Argument(help="A stage, or stage/<corpus> where two measure it.")],
) -> None:
    """Run one stage's eval: `targum eval vocalize --corpus dicta-modern`.

    A dispatch over the harnesses in `scripts/`, so running any stage is one command
    rather than a path to remember (targum-internal#351). Everything after the name goes
    to the script as it was given, and its exit code comes back. `targum eval lemma`
    lists the ways lemmas are measured. The scripts are not in the wheel, so this
    runs from a checkout.

    A chat eval spends: load the keys first with `op run --env-file op.env --`.
    """
    from . import evals as ledger_module

    try:
        script = Path(__file__).resolve().parents[2] / "scripts" / ledger_module.script_for(name)
    except ValueError as error:
        err.print(f"[red]{error}[/red]")
        raise typer.Exit(code=2) from None
    if not script.exists():
        err.print(f"[red]{script} is not here[/red]; the evals run from a source checkout.")
        raise typer.Exit(code=2)
    done = subprocess.run([sys.executable, str(script), *ctx.args], check=False)
    raise typer.Exit(code=done.returncode)


def _cached(row: dict[str, Any]) -> str:
    """One account's cache column: tokens read / written, and their dollars."""
    read, wrote = int(row.get("cache_read") or 0), int(row.get("cache_write") or 0)
    if not (read or wrote):
        return "[dim]—[/dim]"
    return f"{read:,} / {wrote:,} (${float(row.get('cache_cost') or 0):.2f})"


@app.command()
def usage(
    days: Annotated[
        int | None,
        typer.Option("--days", help="A rolling window instead of this calendar month."),
    ] = None,
    everything: Annotated[
        bool, typer.Option("--all", help="Since the beginning, rather than a window.")
    ] = False,
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """What targum has cost, and who it was spent on.

    The ledger is already kept — every build settles what the API really charged against
    what it reserved — and until now there was no way to read it but sqlite3. Somebody
    paying the bill should not have to.

    Two columns because they are two different facts. `spent` is what was really charged,
    which is what reconciles against an invoice. `held` is what the ceilings count: the
    same figure once a build has settled, its estimate while one is still running, and
    nothing for a build that failed and gave the reservation back.

    The default window is this calendar month, because that is the one the per-account
    cap is measured in.
    """
    from datetime import datetime

    from .accounts import Store, now
    from .serve import ACCOUNT_BUDGET, BUDGET_HOURS, SESSION_BUDGET, UPLOAD_HOURS, default_store

    keeping = Store(store or default_store())

    if everything:
        since, window = 0, "all time"
    elif days:
        since = now() - days * 24 * 60 * 60 * 1000
        window = f"last {days} day(s)"
    else:
        today = datetime.now(UTC)
        since = int(datetime(today.year, today.month, 1, tzinfo=UTC).timestamp() * 1000)
        window = today.strftime("%B %Y")

    rows = keeping.spending(since)
    if not rows:
        console.print(f"[dim]Nothing spent — {window}.[/dim]")
        return

    admins = set(keeping.admins())
    table = Table(box=None, pad_edge=False)
    table.add_column("account")
    table.add_column("builds", justify="right")
    table.add_column("spent", justify="right")
    table.add_column("held", justify="right")
    # What the prompt cache did (targum-internal#239): tokens read back and written, and
    # the part of `spent` they came to. A dash for an account whose work never cached.
    table.add_column("cache read / written", justify="right")
    table.add_column("last", justify="right")

    for row in rows:
        who = str(row["email"] or "")
        # A build with no account behind it is either older than accounts or belongs to
        # somebody since forgotten. Either way the money was real and belongs in the sum.
        label = who or "[dim]no account[/dim]"
        if who in admins:
            label = f"{who} [dim]admin[/dim]"
        last = row["last"] or 0
        when = (
            datetime.fromtimestamp(last / 1000, UTC).strftime("%-d %b") if last else "[dim]—[/dim]"
        )
        # Flagged against the daily rate limit, which since the monthly cap was removed
        # is the only per-reader money rail there is.
        over = float(row["claimed"]) >= ACCOUNT_BUDGET and who not in admins and not days
        holding = f"${float(row['claimed']):.2f}"
        table.add_row(
            label,
            str(row["jobs"]),
            f"${float(row['spent']):.2f}",
            f"[red]{holding}[/red]" if over else holding,
            _cached(row),
            when,
        )

    console.print(table)
    spent = sum(float(row["spent"]) for row in rows)
    held = sum(float(row["claimed"]) for row in rows)
    console.print(f"\n[bold]${spent:.2f}[/bold] spent · ${held:.2f} held [dim]— {window}[/dim]")
    read = sum(int(row.get("cache_read") or 0) for row in rows)
    wrote = sum(int(row.get("cache_write") or 0) for row in rows)
    if read or wrote:
        cached = sum(float(row.get("cache_cost") or 0) for row in rows)
        console.print(
            f"[dim]The prompt cache read {read:,} tokens and wrote {wrote:,}: "
            f"${cached:.2f} of what was spent.[/dim]"
        )
    console.print(
        f"[dim]Rails: ${ACCOUNT_BUDGET:.2f} per account per {BUDGET_HOURS}h (a rate "
        f"limit), ${SESSION_BUDGET:.2f} for the whole box per {BUDGET_HOURS}h. "
        f"Admins are exempt from the first. Text uploads are unlimited; what a "
        f"subscriber is held to is {UPLOAD_HOURS} hours of audio a month.[/dim]"
    )


@app.command()
def backup(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where to keep copies. Default: ~/.targum/backups"),
    ] = None,
    store: Annotated[Path | None, typer.Option("--store", help="Which database to copy.")] = None,
    keep: Annotated[int, typer.Option("--keep", help="How many copies to keep.")] = 14,
    to: Annotated[
        str,
        typer.Option("--to", help="An rclone remote to send copies to. Or TARGUM_BACKUP_TO."),
    ] = "",
    ledger_file: Annotated[
        Path | None,
        typer.Option("--ledger", help="The corpus ledger to copy. Default: TARGUM_LEDGER."),
    ] = None,
) -> None:
    """Copy the two things that cannot be rebuilt.

    The database first: accounts, saved words, phrases and the spend ledger live in one
    SQLite file and nowhere else. Then the translation cache, which is paid work — on a
    shared box it is what makes a public text free for the second reader and every reader
    after, so losing it means buying the same translations twice.

    Language models are skipped. They are downloads.

    Every copy is opened and checked as it is taken, because a backup nobody has opened
    is a rumour.

    `--to` is what gets them off this disk, through rclone — an S3 or B2 or R2 bucket, or
    SFTP to another machine. A copy written beside the database it copies survives every
    mistake and none of the disasters. What leaves is sealed first with age, to the
    public key in TARGUM_BACKUP_AGE_RECIPIENT, so the box can write a copy and cannot
    read one back; both must be set or nothing leaves. A failed night mails
    TARGUM_ALERT_TO when it is set.

    The corpus ledger (`--ledger`, or the file TARGUM_LEDGER names) is copied the same
    way, as a SQLite snapshot rather than a copy of a live file, and leaves with the
    rest. No ledger is said in one line; a ledger that will not copy mails the operator
    and the rest of the night goes on.
    """
    try:
        _backup(out, store, keep, to, ledger_file)
    except typer.Exit:
        raise
    except Exception as error:
        # Anything this did not see coming is a failed night all the same.
        _backup_alarm("The backup stopped on something unexpected.", repr(error))
        raise


def _library_root(out: Path | None) -> Path | None:
    """The library a command-line build writes into, for the corpus ledger: `./targum-out`,
    where the build lands without `--out` and where a folder named with it usually sits.
    None for a folder anywhere else, and the ledger then fails closed on its path."""
    library = Path.cwd() / "targum-out"
    if out is None:
        return library
    try:
        out.resolve().relative_to(library.resolve())
    except (ValueError, OSError):
        return None
    return library


def _backup_alarm(message: str, detail: str) -> None:
    """Mail the operator about a failed night. Never the reason the run fails: a mail
    that cannot go is said in the journal beside the failure it was about."""
    from .alerts import tell

    try:
        tell("targum: the nightly backup failed", f"{message}\n\n{detail}\n")
    except Exception as error:  # noqa: BLE001 — the failure being reported comes first
        err.print(f"[yellow]Could not mail about it either:[/yellow] [dim]{error}[/dim]")


def _backup_failed(error: TargumError) -> NoReturn:
    _backup_alarm(error.message, error.hint or "")
    fail(error)


def _backup(
    out: Path | None, store: Path | None, keep: int, to: str, ledger_file: Path | None = None
) -> None:
    import shutil
    from datetime import datetime

    from .backup import (
        NotSealed,
        NotShipped,
        archive_cache,
        archive_weekly,
        check,
        check_archive,
        destination,
        folders,
        recipients,
        seal,
        ship,
        snapshot,
        sweep,
    )
    from .paths import cache_dir
    from .serve import default_store
    from .weekly import index as weekly_index

    where = store or default_store()
    into = out or where.parent / "backups"
    try:
        made = snapshot(where, into)
    except FileNotFoundError:
        _backup_failed(TargumError(f"No database at {where}.", "Nothing has been saved yet."))
    except sqlite3.Error as error:
        _backup_failed(TargumError("Could not copy the database.", str(error)))

    problem = check(made)
    if problem:
        made.unlink(missing_ok=True)
        _backup_failed(TargumError("The copy came out unusable, so it was thrown away.", problem))

    size = made.stat().st_size / 1024
    console.print(f"[green]Copied to {made}[/green] [dim]({size:.0f} KB, checked)[/dim]")

    # The cache is the other half. A failure here must not lose the database copy that
    # already succeeded, so it reports and carries on rather than exiting.
    try:
        bundle = archive_cache(cache_dir(), into)
    except OSError as error:
        bundle = None
        console.print(f"[yellow]Could not copy the cache:[/yellow] [dim]{error}[/dim]")
    if bundle is not None:
        spoiled = check_archive(bundle)
        if spoiled:
            bundle.unlink(missing_ok=True)
            console.print(f"[yellow]The cache copy is unusable:[/yellow] [dim]{spoiled}[/dim]")
        else:
            mb = bundle.stat().st_size / 1024 / 1024
            console.print(
                f"[green]Cache copied to {bundle}[/green] [dim]({mb:.1f} MB, checked)[/dim]"
            )

    # And the weekly, which is the one thing here that cannot be remade. The cache can
    # be re-bought and a reader rebuilt; an issue is what a model wrote on a particular
    # morning from feeds that have moved on since. Same rule as the cache — a failure
    # reports and carries on rather than losing the copies that already succeeded.
    try:
        issues = archive_weekly(weekly_index.root(), into)
    except OSError as error:
        issues = None
        console.print(f"[yellow]Could not copy the weekly:[/yellow] [dim]{error}[/dim]")
    if issues is not None:
        spoiled = check_archive(issues)
        if spoiled:
            issues.unlink(missing_ok=True)
            console.print(f"[yellow]The weekly copy is unusable:[/yellow] [dim]{spoiled}[/dim]")
        else:
            kb = issues.stat().st_size / 1024
            console.print(
                f"[green]Weekly copied to {issues}[/green] [dim]({kb:.0f} KB, checked)[/dim]"
            )

    # The corpus ledger (targum-internal#162). Until a stage is ledger-only it is a second
    # copy of what the cache holds, and the cache archive above covers it; it is copied
    # now so that the night that changes is not the first night it is in a backup. A
    # failure mails, because that is the night it would matter, and the rest goes on.
    corpus = _backup_ledger(ledger_file, into)

    dropped = sweep(into, keep)
    if dropped:
        word = "copy" if len(dropped) == 1 else "copies"
        console.print(f"[dim]Dropped {len(dropped)} older {word}[/dim]")

    # Last, and only what this run produced: the point is that tonight's copy left, not
    # that the directory was synced. A failure here is a real failure — the copies on
    # disk are fine and the disaster they do not cover is the one this addresses — so it
    # exits non-zero and the operator is mailed.
    #
    # Neither half set is the state of a box nobody has switched this on for, and says so
    # and stops cleanly: no mail, no failure (targum-internal#16). One half set is a
    # switch half-thrown, and that is a failure, because the other reading of it — send
    # the copies unencrypted — is the one thing this must never do.
    sending = destination(to)
    try:
        keys = recipients()
    except NotSealed as error:
        _backup_failed(TargumError("Nothing left the box.", str(error)))
    if not sending and not keys:
        console.print(
            "[yellow]Off-box copy not configured: these are on the same disk as the "
            "database.[/yellow] [dim]Set TARGUM_BACKUP_TO and TARGUM_BACKUP_AGE_RECIPIENT "
            "to send them somewhere else (deploy/README.md).[/dim]"
        )
        return
    if not keys:
        _backup_failed(
            TargumError(
                "Nothing left the box: TARGUM_BACKUP_TO is set and "
                "TARGUM_BACKUP_AGE_RECIPIENT is not.",
                "Copies leave encrypted or not at all. Add the age public key.",
            )
        )
    if not sending:
        _backup_failed(
            TargumError(
                "Nothing left the box: TARGUM_BACKUP_AGE_RECIPIENT is set and "
                "TARGUM_BACKUP_TO is not.",
                "Name the rclone remote and bucket, e.g. backblaze:targum-backups.",
            )
        )

    leaving = [
        path for path in (made, bundle, issues, corpus) if path is not None and path.is_file()
    ]
    # Sealed copies are made for the trip and not kept: the plain ones beside them are
    # what a restore on this box would use, and an encrypted copy here is one nobody
    # here can open.
    outgoing = into / "outgoing"
    shutil.rmtree(outgoing, ignore_errors=True)
    sent: list[str] = []
    try:
        sealed = [seal(path, keys, outgoing) for path in leaving]
        for folder in folders(sending, datetime.now()):
            arrived = ship(sealed, folder)
            sent.append(f"{folder} ({', '.join(arrived)})")
    except (NotSealed, NotShipped) as error:
        _backup_failed(TargumError("The copies did not leave the box.", str(error)))
    except (OSError, subprocess.SubprocessError) as error:
        _backup_failed(TargumError("The copies did not leave the box.", str(error)))
    finally:
        shutil.rmtree(outgoing, ignore_errors=True)
    for line in sent:
        console.print(f"[green]Sealed and sent to {line}[/green] [dim](checked)[/dim]")


def _backup_ledger(given: Path | None, into: Path) -> Path | None:
    """Tonight's snapshot of the corpus ledger, checked, or None with the reason said."""
    from . import ledger as ledger_module
    from .backup import check_ledger, snapshot

    configured = ledger_module.path()
    where = given or configured
    if where is None:
        console.print("[dim]Corpus ledger: off, nothing to copy.[/dim]")
        return None
    # The unit names the file and the service is pointed at one by TARGUM_LEDGER. If they
    # part, the night copies a file nothing writes, and says nothing (qa-claude on #947).
    if configured is not None and given is not None and given.resolve() != configured.resolve():
        _backup_alarm(
            "The backup and the service name different corpus ledgers.",
            f"--ledger is {given}; TARGUM_LEDGER is {configured}. "
            "Point the unit at the file the service writes.",
        )
        console.print(f"[yellow]--ledger is {given} but TARGUM_LEDGER is {configured}.[/yellow]")
    if not where.is_file():
        if configured is not None:
            # Switched on and nothing there: the service writes a ledger this cannot see.
            _backup_alarm(
                "The corpus ledger is switched on and there is no file to copy.",
                f"Nothing at {where}; TARGUM_LEDGER is {configured}.",
            )
            console.print(f"[yellow]Corpus ledger: no file at {where}.[/yellow]")
        else:
            console.print(f"[dim]Corpus ledger: no file at {where} yet.[/dim]")
        return None
    try:
        made = snapshot(where, into, prefix="corpus")
    except (OSError, sqlite3.Error) as error:
        _backup_alarm("The corpus ledger could not be copied.", str(error))
        console.print(f"[yellow]Could not copy the corpus ledger:[/yellow] [dim]{error}[/dim]")
        return None
    problem = check_ledger(made)
    if problem:
        made.unlink(missing_ok=True)
        _backup_alarm("The corpus ledger copy came out unusable.", problem)
        console.print(f"[yellow]The corpus ledger copy is unusable:[/yellow] [dim]{problem}[/dim]")
        return None
    mb = made.stat().st_size / 1024 / 1024
    console.print(
        f"[green]Corpus ledger copied to {made}[/green] [dim]({mb:.1f} MB, checked)[/dim]"
    )
    return made


@app.command("watch-health")
def watch_health(
    state: Annotated[
        Path | None,
        typer.Option("--state", help="Where the watch keeps count between runs."),
    ] = None,
    url: Annotated[
        str, typer.Option("--url", help="Default: TARGUM_HEALTH_URL, or the public address.")
    ] = "",
) -> None:
    """Knock on /health once, and mail TARGUM_ALERT_TO when it has stopped answering.

    Run every five minutes by targum-health.timer on the box (targum-internal#20). One
    mail after two failed checks in a row, a reminder every six hours while it stays
    down, and one when it answers again. Without TARGUM_ALERT_TO it says so and does
    nothing else.
    """
    from .alerts import health_url, recipient, watch
    from .serve import default_store

    if not recipient():
        console.print("[dim]Health alerts not configured: TARGUM_ALERT_TO is not set.[/dim]")
        return
    where = url or health_url()
    if not where:
        console.print(
            "[dim]Health alerts not configured: no TARGUM_HEALTH_URL or "
            "TARGUM_PUBLIC_ADDRESS to knock on.[/dim]"
        )
        return
    try:
        said = watch(state or default_store().parent / "health-watch.json", where)
    except Exception as error:
        fail(TargumError("/health is down and the mail about it did not go.", str(error)))
    console.print(said)


@app.command("ytdlp-stopped")
def ytdlp_stopped() -> None:
    """Mail TARGUM_ALERT_TO that the nightly yt-dlp upgrade failed.

    The 03:30 UTC line in /etc/cron.d/targum-ytdlp runs this when its `uv tool install
    --upgrade yt-dlp` exits non-zero. Its MAILTO=root reaches nobody, because the box has
    no mail transfer agent, and an install that stops halfway has already deleted
    `bin/yt-dlp`: on 2026-10-22 YouTube, Instagram, TikTok and Facebook imports were off
    for about 18 hours with nobody told (targum-internal#513). Without TARGUM_ALERT_TO it
    says so and mails nobody.
    """
    from .alerts import recipient, tell

    if not recipient():
        console.print("[dim]yt-dlp alerts not configured: TARGUM_ALERT_TO is not set.[/dim]")
        return
    body = (
        "The nightly yt-dlp upgrade on the box failed, so YouTube, Instagram, TikTok and\n"
        "Facebook imports may be off for readers.\n\n"
        "  journalctl -u targum-ytdlp -n 5 --no-pager\n\n"
        "deploy/INCIDENT.md, under the preflight with connections, says what fixes it.\n"
    )
    try:
        tell("targum: the nightly yt-dlp upgrade failed", body)
    except Exception as error:
        fail(TargumError("The yt-dlp upgrade failed and the mail about it did not go.", str(error)))
    console.print("Told TARGUM_ALERT_TO that the yt-dlp upgrade failed.")


@app.command("drill-credit")
def drill_credit(
    provider: Annotated[
        str,
        typer.Option("--provider", help="Anthropic, OpenAI, Google or ElevenLabs."),
    ] = "Anthropic",
    state: Annotated[
        Path | None,
        typer.Option(
            "--state",
            help="The drill's own record, a .json file. Default: ~/.targum/credit-drill.json."
            " Never credit-watch.json.",
        ),
    ] = None,
) -> None:
    """Mail TARGUM_ALERT_TO the out-of-credit alert once, as a drill, spending nothing.

    The provider's own refusal goes through the code a failing build uses, against a
    scratch record (~/.targum/credit-drill.json unless --state names one), so the live
    four-hour limit is untouched. --state must be a .json file that is absent or already
    a record: anything else is refused rather than overwritten. The
    subject says "(a drill)". Run it on the box as targum, the way deploy/INCIDENT.md
    says (targum-internal#482).
    """
    from .alerts import DRILL_REFUSALS, recipient
    from .alerts import drill_credit as drill
    from .serve import default_store

    if not recipient():
        console.print("[dim]Credit alerts not configured: TARGUM_ALERT_TO is not set.[/dim]")
        return
    named = {name.lower(): name for name in DRILL_REFUSALS}
    if provider.lower() not in named:
        fail(TargumError(f"No drill for {provider}.", "One of: " + ", ".join(DRILL_REFUSALS)))
    try:
        said = drill(
            named[provider.lower()],
            state or default_store().parent / "credit-drill.json",
        )
    except ValueError as error:
        fail(TargumError("The drill did not run.", str(error)))
    except Exception as error:
        fail(TargumError("The out-of-credit mail did not go.", str(error)))
    console.print(said)


@app.command("watch-weekly")
def watch_weekly(
    state: Annotated[
        Path | None,
        typer.Option("--state", help="Where the watch keeps its record of every week."),
    ] = None,
) -> None:
    """Mail TARGUM_ALERT_TO when a Monday passes and this week's weekly is not out.

    Run every hour by targum-weekly-watch.timer on the box (targum-internal#404). From
    Monday noon UTC it looks in the box's own weekly index, records what it found, and
    mails once a week if the issue is not published. Without TARGUM_ALERT_TO it keeps
    the record and mails nobody; without TARGUM_WEEKLY_DIR it has nothing to look in,
    says so and does nothing.
    """
    from .alerts import tell
    from .serve import default_store
    from .weekly import index as weekly_index
    from .weekly.watch import check

    if not os.environ.get("TARGUM_WEEKLY_DIR", "").strip():
        # Without it the index is looked for under the working directory, finds nothing,
        # and every Monday would read as a missed week.
        console.print("[dim]Weekly alerts not configured: TARGUM_WEEKLY_DIR is not set.[/dim]")
        return

    def find(week: str) -> str:
        issue = weekly_index.by_week(week)
        return issue.state.value if issue is not None else "missing"

    try:
        said = check(state or default_store().parent / "weekly-watch.json", find, tell)
    except Exception as error:
        fail(TargumError("The weekly is not out and the mail about it did not go.", str(error)))
    console.print(said)


subscriptions_app = typer.Typer(
    help="What readers subscribed to (design.md §12, 2026-10-09).", no_args_is_help=True
)
app.add_typer(subscriptions_app, name="subscriptions")


@subscriptions_app.command("poll")
def subscriptions_poll(
    store: Annotated[
        Path | None, typer.Option("--store", help="The store the subscriptions are in.")
    ] = None,
    kind: Annotated[
        list[str] | None,
        typer.Option("--kind", help="Look only at these kinds: series, topic, outlet…"),
    ] = None,
) -> None:
    """Look for what every live subscription's source put out, and write it down.

    Run every half hour by targum-subscriptions.timer on the box. It reads the series this
    box has built, the news feeds, YouTube's Data API (TARGUM_YOUTUBE_API_KEY) and podcast
    feeds, and writes each new item; it never builds and never spends. A channel's or a
    podcast's new item is marked due, and the server gets it ready inside its cap. Safe to
    run twice: an item already written is found once.
    """
    from . import subscriptions as subscriptions_module
    from .accounts import Store
    from .serve import default_store, shelves_are_public

    keeping = Store(store or default_store())
    looked = subscriptions_module.poll(keeping, public=shelves_are_public(), only=tuple(kind or ()))
    console.print(f"subscriptions: {looked}")
    for sub_id, why in looked.failed:
        console.print(f"[yellow]  {sub_id}: {why}[/yellow]")


@subscriptions_app.command("mail")
def subscriptions_mail(
    store: Annotated[
        Path | None, typer.Option("--store", help="The store the subscriptions are in.")
    ] = None,
) -> None:
    """Send each reader one mail with everything new from their subscriptions.

    Run once a day by targum-subscriptions-mail.timer on the box (design.md §12,
    "Everything new comes in one mail a day", 2026-10-09). The daily cycles are in it; the
    weekly keeps its own Monday mail. An item is stamped as mailed once its mail went, so
    running it twice sends nothing twice. Needs TARGUM_PUBLIC_ADDRESS and the SMTP
    settings; without SMTP the letters are printed here.
    """
    from . import subscriptions as subscriptions_module
    from .accounts import Store
    from .mail import from_environment
    from .serve import Library, default_store

    where = os.environ.get("TARGUM_PUBLIC_ADDRESS", "").strip().rstrip("/")
    if not where:
        fail(
            TargumError(
                "No address to put in the mail.",
                "Set TARGUM_PUBLIC_ADDRESS=https://targum.page, and run this on the box.",
            )
        )
    keeping = Store(store or default_store())
    sent = subscriptions_module.daily(
        keeping,
        from_environment(),
        where,
        month_from=Library._month_from(),
        back=Library._month_ends,
    )
    console.print(f"subscriptions mail: {sent}")
    for email, why in sent.failed:
        console.print(f"[yellow]  {email}: {why}[/yellow]")


@app.command("mails")
def mails(
    out: Annotated[Path, typer.Option("--out", help="Where to write the drawn mails.")],
    language: Annotated[
        list[str] | None,
        typer.Option("--language", help="A language to draw them in; every one if left out."),
    ] = None,
) -> None:
    """Draw every mail from sample data, as HTML and as text, and send nothing.

    For comparing a mail with its board (design.md §12, "Every mail is the board's",
    2026-10-09): open DIR/index.html, or screenshot each page at a desk's width and a
    phone's.
    """
    from . import mail_samples
    from . import strings as strings_module

    languages = language or strings_module.languages()
    written = mail_samples.write(out, languages)
    console.print(f"{len(written)} mails drawn in {out}")


@app.command("roll-visits")
def roll_visits(
    store: Annotated[
        Path | None,
        typer.Option("--store", help="The store; the counts are kept beside it."),
    ] = None,
    log: Annotated[
        Path | None, typer.Option("--log", help="Caddy's access log for the product.")
    ] = None,
    recount: Annotated[
        bool,
        typer.Option("--recount", help="Forget the kept days and count the whole log again."),
    ] = False,
) -> None:
    """Count the front door's visitors off the access log, and keep the counts.

    Run every hour by targum-visits.timer on the box. Reads only what is new since the
    last pass, keeps per-day counts beside the store for the back office, and fetches
    DB-IP's country file when it is a month old. No address outlives the pass.
    """
    from . import visits
    from .serve import default_store

    beside = (store or default_store()).parent
    where = visits.geoip_path(beside)
    if visits.geoip_stale(where):
        try:
            month = visits.fetch_geoip(where)
            console.print(f"[dim]{visits.GEOIP_CREDIT}, {month}, {visits.GEOIP_LICENCE}.[/dim]")
        except TargumError as error:
            # Countries are the one part that can go without; the counts still go on.
            console.print(f"[yellow]{error}[/yellow] [dim]Counting without countries.[/dim]")
    own = urlparse(os.environ.get("TARGUM_PUBLIC_ADDRESS", "").strip()).hostname or "targum.page"
    written = visits.roll_up(
        beside / visits.FILE,
        log=log or visits.LOG,
        own=own,
        country=visits.country_reader(where),
        recount=recount,
    )
    console.print(f"{written} day{'' if written == 1 else 's'} counted.")


@app.command()
def restore(
    backup: Annotated[Path, typer.Argument(help="The copy to put back.")],
    store: Annotated[
        Path | None, typer.Option("--store", help="Which database to replace.")
    ] = None,
) -> None:
    """Put a backup back. Stop targum first.

    Takes any of the four: a `targum-*.db` snapshot, a `corpus-*.db` snapshot of the
    corpus ledger (put back where `--store` or TARGUM_LEDGER says), a `cache-*.zip`
    archive, or a `weekly-*.zip` of the issues. The database
    replaces what is there, moving it aside rather than deleting it, because restoring
    the wrong file is a thing people do at four in the morning. The cache is unpacked
    *over* what is there instead — it is content-addressed, so an entry already present
    is the same entry, and anything bought since the copy was taken should survive.
    """
    from .backup import restore as put_back
    from .backup import restore_cache, restore_weekly
    from .paths import cache_dir
    from .serve import default_store
    from .weekly import index as weekly_index

    if backup.suffix == ".zip":
        weekly = backup.name.startswith("weekly-")
        root = weekly_index.root() if weekly else cache_dir()
        put = restore_weekly if weekly else restore_cache
        try:
            written = put(backup, root)
        except ValueError as error:
            fail(TargumError(str(error), "Try an earlier copy."))
        what = "issues and their files" if weekly else "cached items"
        console.print(f"[green]Restored {written} {what} to {root}[/green]")
        console.print("[dim]Nothing already there was removed.[/dim]")
        return

    corpus = backup.name.startswith("corpus-")
    if corpus:
        from . import ledger as ledger_module

        named = store or ledger_module.path()
        if named is None:
            fail(
                TargumError(
                    "Where should the corpus ledger go?",
                    "Pass --store, or set TARGUM_LEDGER to the ledger file.",
                )
            )
        where = named
    else:
        where = store or default_store()
    try:
        aside = put_back(backup, where, ledger=corpus)
    except ValueError as error:
        fail(TargumError(str(error), "Try an earlier copy."))

    console.print(f"[green]Restored {backup} to {where}[/green]")
    console.print(f"[dim]What was there is at {aside}[/dim]")


@app.command()
def warm(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where the built targums are. Default: ./targum-out"),
    ] = None,
    model: Annotated[
        str | None,
        typer.Option("--model", help="The model these were translated with."),
    ] = None,
) -> None:
    """Seed the shared cache from work already paid for, so nobody pays twice.

    A translation is cached under the exact run of segments it was asked for. Bought from
    the command line, a book is one run — the whole thing. Served, it is bought a chapter
    at a time, so the reader's build asks for a key that was never written and pays for a
    chapter of a book that is already translated and sitting on the disk.

    This writes the chapter-shaped keys from the translations already on disk. Nothing is
    fetched and nothing is spent: the English is the English that was bought.
    """
    from .cache import Cache
    from .models import Document, read_artifact
    from .promote import warm_folder

    root = out or Path.cwd() / "targum-out"
    if not root.is_dir():
        fail(TargumError(f"No targums in {root}.", "Build one first: targum build"))

    cache = Cache()
    warmed = runs = 0
    for document_path in sorted(root.rglob("document.json")):
        folder = document_path.parent
        # The body is `promote.warm_folder`, so accepting a reader's text for the shelf
        # and warming a whole shelf are one rule rather than two that drift.
        here = warm_folder(folder, cache, model=model)
        if here:
            document = read_artifact(Document, document_path)
            warmed += 1
            runs += here
            title = document.title if document is not None and document.title else folder.name
            console.print(f"[dim]  {title} ({here} chapters)[/dim]")
    console.print(
        f"[green]Seeded {runs} chapter{'' if runs == 1 else 's'} from {warmed} "
        f"targum{'' if warmed == 1 else 's'}.[/green] "
        f"[dim]Nothing was fetched and nothing was spent.[/dim]"
    )


def _read_before(folder: Path) -> set[str]:
    """The segments a text already has words for: what a re-read may buy again."""
    from .models import Annotation, read_artifact

    annotation = read_artifact(Annotation, folder / "annotation.json")
    return {sid for sid, tokens in annotation.tokens.items() if tokens} if annotation else set()


def _reread_quote(root: Path, languages: set[str], dry_run: bool) -> None:
    """Say what `rebuild --reread` will spend, and ask above `CONFIRM_ABOVE_USD`.

    Priced the way a build is (`model_lemma.estimate`), over the segments each text
    already has words for that the cache holds no reading of under the current question.
    A sentence two texts share is counted once, because it is read once.
    """
    from .annotate import model_lemma
    from .models import Annotation, SegmentedDocument, read_artifact

    owed: dict[str, dict[str, Any]] = {}
    texts = 0
    for folder in sorted(_targums(root)):
        annotation = read_artifact(Annotation, folder / "annotation.json")
        if annotation is None:
            continue
        code = annotation.language.split("-")[0].lower()
        if code not in languages or not model_lemma.reads(code):
            continue
        segmented = read_artifact(SegmentedDocument, folder / "segments.json")
        if segmented is None:
            continue
        had = {sid for sid, tokens in annotation.tokens.items() if tokens}
        wanted = [segment for segment in segmented.segments if segment.id in had]
        unpaid = model_lemma.unpaid(wanted, code, model_lemma.provider_name())
        if unpaid:
            texts += 1
            for segment in unpaid:
                owed.setdefault(code, {}).setdefault(segment.text, segment)
    cost = sum(
        model_lemma.estimate(list(segments.values()), code) for code, segments in owed.items()
    )
    words = sum(len(text.split()) for segments in owed.values() for text in segments)
    sentences = sum(len(segments) for segments in owed.values())
    console.print(
        f"[bold]{texts} text{'' if texts == 1 else 's'}[/bold] "
        f"[dim]{sentences} sentences, {words} words to read again with question "
        f"{model_lemma.PROMPT_VERSION}, about ${cost:.2f}.[/dim]"
    )
    if dry_run or not owed:
        return
    usable, detail = model_lemma.ModelLemmatizer().available()
    if not usable:
        fail(TargumError("Cannot read the words again without a key.", detail))
    if cost > CONFIRM_ABOVE_USD and not typer.confirm("Read them again?", default=True):
        raise typer.Abort()


def _only(folders: list[Path], names: list[str]) -> list[Path]:
    """The targums `rebuild --only` names: by folder name, or home/name where the same
    name sits in more than one home. A name that matches nothing, or a bare name that
    matches several, stops the run before anything is written."""
    picked: list[Path] = []
    for name in names:
        hits = [
            folder
            for folder in folders
            if name in (folder.name, f"{folder.parent.name}/{folder.name}")
        ]
        if not hits:
            fail(TargumError(f"No targum here is called {name}.", "Name its folder, or home/name."))
        if len(hits) > 1:
            homes = ", ".join(f"{folder.parent.name}/{folder.name}" for folder in hits)
            fail(TargumError(f"{name} is in more than one home: {homes}.", "Name it as home/name."))
        picked.extend(hit for hit in hits if hit not in picked)
    return picked


def _targums(where: Path) -> list[Path]:
    """Every targum under a library root, whichever home it sits in.

    Targums used to live directly under the root and now live one level down, in a
    directory per person. Looking only at the top finds the homes themselves and
    reports every one of them as having no text — which is what this did.
    """
    found: list[Path] = []
    for entry in where.iterdir():
        if not entry.is_dir():
            continue
        if (entry / "document.json").is_file():
            found.append(entry)
        else:
            found.extend(child for child in entry.iterdir() if child.is_dir())
    return found


@app.command(name="english")
def english_command(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    only: Annotated[
        list[str] | None,
        typer.Option(
            "--only", help="Only this targum: its folder name, or home/name. Again for more."
        ),
    ] = None,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Say what would change, and change nothing.")
    ] = False,
) -> None:
    """Bring every built copy's English into line with the catalogue (targum-internal#774).

    For each Sefaria text, on the shared shelf, in the weekly and in every reader's home:
    the English its catalogue row names is fetched again and paired with the Hebrew by
    numbering, and written where it differs; where the row names none, the copy's
    published English is taken away and the English withheld. Costs nothing — no model is
    asked anything — leaves the Hebrew and its words alone, and a second run changes
    nothing. Run `targum rebuild` after it, which writes the pages from these files.
    """
    from . import english as english_module

    root = out or Path.cwd() / "targum-out"
    folders = sorted(_targums(root)) if root.is_dir() else []
    if only:
        folders = _only(folders, only)
    done = english_module.refresh_all(folders, dry_run=dry_run)
    said = "would change" if dry_run else "changed"
    for one in done:
        if one.outcome in ("written", "withheld"):
            gone = f" (took away {', '.join(one.removed)})" if one.removed else ""
            what = "its English withheld" if one.outcome == "withheld" else "English written"
            console.print(f"  {one.folder.parent.name}/{one.folder.name}: {what}{gone}")
    counts = {key: sum(1 for one in done if one.outcome == key) for key in
              ("written", "withheld", "kept", "skipped")}  # fmt: skip
    reasons: dict[str, int] = {}
    for one in done:
        if one.outcome == "skipped":
            reasons[one.why] = reasons.get(one.why, 0) + 1
    for why, many in sorted(reasons.items(), key=lambda item: -item[1]):
        console.print(f"[dim]  skipped {many}: {why}[/dim]")
    console.print(
        f"{counts['written'] + counts['withheld']} {said} "
        f"({counts['written']} English written, {counts['withheld']} withheld), "
        f"{counts['kept']} already in line, {counts['skipped']} skipped."
    )


@app.command()
def marks(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    only: Annotated[
        list[str] | None,
        typer.Option(
            "--only", help="Only this targum: its folder name, or home/name. Again for more."
        ),
    ] = None,
) -> None:
    """Give Sefaria texts already built what their edition sets apart: its small-printed
    citations, a commentary's bold catchwords, a translator's footnotes.

    Each text is read again from Sefaria, and a text whose words come back different by a
    single character is left exactly as it was. Only marks are copied, beside the words
    and never into them, so nothing downstream is bought: the readers it touched are then
    rendered again from what is on disk. Nothing is spent. Safe to run again.
    """
    from . import ingest
    from . import marks as marks_module

    root = out or Path.cwd() / "targum-out"
    if not root.is_dir():
        fail(TargumError(f"No targums at {root}."))
    folders = _only(_targums(root), only) if only else _targums(root)
    sefaria = [
        folder
        for folder in folders
        if (folder / "document.json").is_file()
        and '"source": "sefaria:' in (folder / "document.json").read_text(encoding="utf-8")
    ]
    console.print(f"[dim]{len(sefaria)} Sefaria texts of {len(folders)}.[/dim]")
    done = marks_module.give_all(sefaria, ingest.load)
    for name in done.written:
        console.print(f"[green]{name}[/green] [dim]marked[/dim]")
    for name, why in done.refused:
        console.print(f"[yellow]{name}[/yellow] [dim]left alone: {why}[/dim]")
    console.print(
        f"[dim]{len(done.written)} marked, {len(done.unchanged)} had nothing to add, "
        f"{len(done.refused)} left alone. Nothing was spent.[/dim]"
    )
    if done.written:
        rebuild(out=root, words=False, gloss=False, reread=None, dry_run=False, only=done.written)


@app.command()
def repair(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
) -> None:
    """Put back the spacing and the structure a source dropped, in texts already built.

    Two repairs, both of which ingest now does on the way in, and neither of which a
    text built beforehand has had. Words its source ran together are separated, and a
    text that arrived as plain prose with its section titles sitting in it as ordinary
    paragraphs gets those titles marked, which is what gives a reader its contents page.

    And one undoing. The spacing repair once cut after every final letter it found,
    and a scanned text with ו read as ן came apart into a lone final letter and the
    rest of its word. A lone final letter is not a word, so the space in front of the
    word it belongs to comes out again — the only join this makes, because it is the
    only one the text itself can prove (targum-internal#86).

    Rebuilding from the source would do both and would cost money: every stage is keyed
    to the Hebrew, so a sentence one space longer is a sentence nothing has translated.
    So the English is carried across by hand instead. Marking a heading does not change
    a word, and the sentence that gained a space is still the sentence its English was
    bought for; the two stages that do have to be redone — dictionary forms and vowel
    points — run on this machine, for the changed sentences only. Nothing is fetched and
    nothing is spent.
    """
    from .annotate import (
        Annotator,
        PhonikudPronouncer,
        Pronouncer,
        biblical,
        lemma,
        pronounceable,
    )
    from .annotate import dictionary as dictionary_module
    from .ingest.base import infer_headings
    from .ingest.spacing import reglue, unglue
    from .models import (
        Alignment,
        Annotation,
        Block,
        Document,
        SegmentedDocument,
        Translation,
        Vocalization,
        glossaries_in,
        read_artifact,
    )
    from .render import render as render_reader
    from .vocalize import for_source as vocalizer_for
    from .vocalize import vocalize_document, wants_pointing

    root = out or Path.cwd() / "targum-out"
    if not root.is_dir():
        fail(TargumError(f"No targums in {root}.", "Build one first: targum serve"))

    def respace(text: str, language: str) -> str:
        return reglue(unglue(text, language), language)

    done = words = joined = titles = 0
    for folder in sorted(_targums(root)):
        if folder.name == "uploads":
            continue
        document = read_artifact(Document, folder / "document.json")
        if document is None:
            continue
        separated = [
            block.model_copy(update={"text": unglue(block.text, document.language)})
            for block in document.blocks
        ]
        blocks = [
            block.model_copy(update={"text": reglue(block.text, document.language)})
            for block in separated
        ]
        # Counted apart, one against the other: a word put together is not a word
        # taken apart undone, and a report that nets them says nothing happened.
        repaired = sum(
            len(new.text.split()) - len(old.text.split())
            for new, old in zip(separated, document.blocks, strict=True)
        )
        rejoined = sum(
            len(old.text.split()) - len(new.text.split())
            for new, old in zip(blocks, separated, strict=True)
        )

        # Only where the source had no markup to state its structure with. What a text
        # arrived as is recorded on the artifact, so this does not have to guess — except
        # for artifacts written before the plain path had a name of its own, where the
        # address ending in .txt is what says it.
        arrived_as = document.ingester.split("/")[0]
        plain = arrived_as in ("text", "url-text") or (
            arrived_as == "url" and urlparse(document.source).path.endswith(".txt")
        )
        marked = 0
        if plain:
            inferred = infer_headings([(b.kind, b.level, b.text) for b in blocks], split=False)
            blocks = [
                Block(id=b.id, kind=kind, level=level, text=text)
                for b, (kind, level, text) in zip(blocks, inferred, strict=True)
            ]
            marked = sum(
                1 for b, old in zip(blocks, document.blocks, strict=True) if b.kind is not old.kind
            )

        if not repaired and not rejoined and not marked:
            continue

        document.blocks = blocks
        document.content_hash = document.recompute_hash()
        document.write(folder / "document.json")

        segmented = read_artifact(SegmentedDocument, folder / "segments.json")
        if segmented is not None:
            kinds = {block.id: block for block in document.blocks}
            changed = []
            for segment in segmented.segments:
                text = respace(segment.text, segmented.language)
                if text != segment.text:
                    segment.text = text
                    changed.append(segment)
                block = kinds.get(segment.block_id)
                if block is not None:
                    segment.kind, segment.level = block.kind, block.level
            segmented.document_hash = document.content_hash
            segmented.write(folder / "segments.json")

            # Only the sentences that moved, and only the stages that run here. Both of
            # these are keyed to the whole document, so the artifact is patched in place
            # rather than rebuilt: redoing a book to fix one line in it is the cost this
            # command exists to avoid.
            patch = SegmentedDocument(
                document_hash=document.content_hash,
                language=segmented.language,
                segmenter=segmented.segmenter,
                segments=changed,
            )
            # Vowels before words, and for the same reason the pipeline does it in that
            # order: a sentence's reading is worked out from its pointing, so annotating
            # first would hand the repaired lines back without one while the rest of the
            # document kept theirs — a gap in the middle of a book, and nothing naming it.
            vocalization = read_artifact(Vocalization, folder / "vocalization.json")
            if vocalization is not None:
                if changed:
                    engine = vocalizer_for(document.source) if wants_pointing(changed) else None
                    fresh = vocalize_document(patch, engine, source=document.source)
                    vocalization.segments.update(fresh.segments)
                    moved = {segment.id for segment in changed}
                    vocalization.machine = [
                        sid for sid in vocalization.machine if sid not in moved
                    ] + fresh.machine
                    vocalization.rejected = [
                        sid for sid in vocalization.rejected if sid not in moved
                    ] + fresh.rejected
                vocalization.document_hash = document.content_hash
                vocalization.write(folder / "vocalization.json")

            annotation = read_artifact(Annotation, folder / "annotation.json")
            if annotation is not None:
                if changed:
                    pronouncer: Pronouncer | None = None
                    if vocalization is not None and pronounceable(segmented.language):
                        candidate = PhonikudPronouncer()
                        if candidate.available()[0]:
                            pronouncer = candidate
                    annotator = Annotator(
                        # Cache only: a repair never buys a word. Where the model reads
                        # the language, a paragraph whose text changed keeps no words
                        # until the text is built again.
                        lemmatizer=lemma.for_text(document.source, document.language),
                        bands=biblical.for_source(document.source),
                        pronouncer=pronouncer,
                        **dictionary_module.for_language(segmented.language),
                    )
                    annotation.tokens.update(annotator.annotate(patch, vocalization).tokens)
                    # The whole document's annotator, not the patch's. A file that says
                    # phonikud read it while a repaired paragraph has no readings is worse
                    # than one that says nothing did: the first is never redone.
                    annotation.annotator = annotator.name
                annotation.document_hash = document.content_hash
                annotation.write(folder / "annotation.json")

        # The English itself is untouched. What it is keyed to moved, and that is all
        # that is written here.
        translations = []
        for path in sorted((folder / "translations").glob("*.json")):
            translation = read_artifact(Translation, path)
            if translation is None:
                continue
            translation.document_hash = document.content_hash
            translation.write(path)
            translations.append(translation)
        for path in sorted((folder / "alignments").glob("*.json")):
            alignment = read_artifact(Alignment, path)
            if alignment is None:
                continue
            alignment.document_hash = document.content_hash
            alignment.write(path)

        done += 1
        words += repaired
        joined += rejoined
        titles += marked
        if segmented is not None and translations:
            render_reader(
                document,
                segmented,
                translations,
                folder / "reader",
                annotation=read_artifact(Annotation, folder / "annotation.json"),
                glossaries=glossaries_in(folder),
                vocalization=read_artifact(Vocalization, folder / "vocalization.json"),
                covers=root / "thumbs",
            )
        console.print(
            f"[dim]  {document.title or folder.name} — {repaired} word(s) separated, "
            f"{rejoined} joined, {marked} heading(s)[/dim]"
        )

    console.print(
        f"[green]Separated {words} word{'' if words == 1 else 's'}, joined {joined} and "
        f"marked {titles} heading{'' if titles == 1 else 's'} in {done} "
        f"targum{'' if done == 1 else 's'}.[/green] "
        f"[dim]Nothing was fetched and nothing was spent.[/dim]"
    )


def weekly_wiring(folder: Path) -> list[dict[str, str]] | None:
    """The sibling levels of a weekly edition, or None if this is not one.

    `targum weekly build` writes an issue's three levels wired to each other, so a reader
    who finds one too hard says so in one press. A rebuild has to put that back or the
    link row comes out empty — and the shape is derived from the index rather than from
    the folder name, so an issue with a level missing wires the two it has.
    """
    if folder.parent.name != "weekly":
        return None
    from .weekly import index as weekly_index
    from .weekly.models import LEVELS, Level
    from .weekly.models import folder as folder_for

    for issue in weekly_index.load().issues:
        mine = next((one for one in issue.editions if one.folder == folder.name), None)
        if mine is None:
            continue
        have = {edition.level for edition in issue.editions}
        return [
            {
                "name": LEVELS[other].name,
                "figure": f"{LEVELS[other].figure} words",
                "folder": folder_for(issue.id, other),
                "current": "1" if other is mine.level else "",
            }
            for other in Level
            if other in have
        ]
    return None


def rebuild_one(
    folder: Path,
    *,
    reads: list[str] | None,
    covers: Path,
    annotate: Callable[[Path, Document], Annotator] | None = None,
    siblings: list[dict[str, str]] | None = None,
    whole: bool = False,
    provider: GlossProvider | None = None,
    bought: list[int] | None = None,
    vocalize: Callable[[Document], Vocalizer] | None = None,
) -> tuple[str, int] | tuple[None, str]:
    """Rewrite one reader from the artifacts beside it.

    Returns the title and how many files were written, or `(None, why)` where there
    was nothing to write: a folder with no text, or one that was priced and never
    paid for. Nothing is fetched and nothing is spent — unless `provider` is given,
    in which case the meanings the cache lacks are bought, and how many is appended
    to `bought` so the caller can say so.

    `annotate`, given, names the annotator this machine would use for the text, and a
    reader whose words were worked out by an older one has them worked out again
    before it is written. That is the only path by which a change to what a word is
    reaches a text already on the shelf: a build compares the names itself, but a
    rebuild reads the annotation as it finds it. `vocalize` is the same for the vowel
    points, and runs first: a word's reading is worked out from its pointing, so a text
    pointed again has its words worked out again whatever the annotator's name says.
    """
    from .models import (
        Annotation,
        SegmentedDocument,
        Translation,
        Vocalization,
        glossaries_in,
        read_artifact,
    )
    from .render import render as render_reader

    document = read_artifact(Document, folder / "document.json")
    segmented = read_artifact(SegmentedDocument, folder / "segments.json")
    if document is None or segmented is None:
        return None, "no text on disk"
    translations = [
        translation
        for path in sorted((folder / "translations").glob("*.json"))
        if (translation := read_artifact(Translation, path)) is not None
    ]
    if not translations:
        # Ingested and priced, then never paid for. There is nothing to read.
        return None, "never translated"
    # The corrections a build applies in memory and never writes down. Without this a
    # rebuilt weekly puts "Compiled by the translation team" back under the masthead,
    # because that is what the model made of the Hebrew and what the artifact still says.
    from .pipeline import named_in

    if known := named_in(document, segmented):
        for rendering in translations:
            if rendering.target_language == "en":
                rendering.segments.update(known)
    annotation = read_artifact(Annotation, folder / "annotation.json")
    # What this text's words used to be called, when the words are being worked out again
    # by a different annotator. `rebuild --words` is how an annotator change reaches texts
    # already on a box — it is what deploy.sh runs — so this is the path that carries a
    # reader's marks across, and without it a deploy is exactly the event that orphans
    # them (targum-internal#141).
    from .annotate import moves as moves_module

    # Whatever earlier rebuilds recorded, whether or not this one moves anything. A page
    # rendered without them drops the migration for every reader who has not opened it
    # yet — and two rebuilds in an evening is what a deploy that failed halfway does.
    moves: dict[str, object] | None = moves_module.carried(folder) or None
    repointed = False
    vocalization = read_artifact(Vocalization, folder / "vocalization.json")
    from .models import read_from_pictures
    from .vocalize import SOURCE_ONLY, wholly_bare
    from .vocalize import russian as russian_stress

    if (
        vocalization is not None
        and vocalize is not None
        and vocalization.vocalizer == SOURCE_ONLY
        and read_from_pictures(document.ingester)
        and any(wholly_bare(segment) for segment in segmented.segments)
    ):
        # Pointed by its photographs alone, with whole sentences a reading came back
        # without marks for (2026-11-23): those, and only those, are pointed now. What
        # the photographs pointed is kept as it was read.
        from .vocalize import vocalize_document

        try:
            fresh = vocalize_document(
                segmented, vocalize(document), source=document.source, only_bare=True
            )
        except TargumError as error:
            console.print(f"[dim]{error.message} Kept the pointing it had.[/dim]")
        else:
            fresh.write(folder / "vocalization.json")
            vocalization = fresh
            repointed = True
    elif (
        vocalization is not None
        and vocalize is not None
        and vocalization.machine
        and not russian_stress.supports(document.language)
    ):
        # Only a text a model pointed: one pointed by its edition names `source` and is
        # nobody's to redo. The engine is chosen by register and by what is on disk, so
        # a box without the menaked's weights compares Nakdimon with Nakdimon and moves
        # nothing.
        engine = vocalize(document)
        if engine.name != vocalization.vocalizer:
            from .vocalize import vocalize_document

            try:
                fresh = vocalize_document(segmented, engine, source=document.source)
            except TargumError as error:
                console.print(f"[dim]{error.message} Kept the pointing it had.[/dim]")
            else:
                fresh.write(folder / "vocalization.json")
                vocalization = fresh
                repointed = True
    if annotation is not None and annotate is not None:
        annotator = annotate(folder, document)
        if repointed or annotation.annotator != annotator.name:
            # A Tanakh text with no verse refs is not read again (#507): the morphology
            # would miss every verse and DICTA's reading would stand under OSHB's name.
            # Refused here, the caller keeps the copy on the shelf and names it at the end.
            from .refs import refuse_refless

            refuse_refless(document, segmented)
            was = annotation
            annotation = annotator.annotate(segmented, vocalization)
            if was.document_hash == annotation.document_hash:
                moves = moves_module.keep(folder, moves_module.between(was, annotation))
            annotation.write(folder / "annotation.json")
    # Russian stress after the words, which settle a homograph (targum-internal#260): marked
    # again where the engine, the tables' pin or the words it was settled with changed. A
    # machine without silero or the tables leaves the text as it was.
    if vocalize is not None and russian_stress.supports(document.language):
        engine = vocalize(document)
        if isinstance(engine, russian_stress.StressVocalizer) and engine.available()[0]:
            if not russian_stress.current(
                vocalization, segmented.document_hash, engine, annotation
            ):
                try:
                    fresh = russian_stress.mark_document(
                        segmented, engine, annotation, document.source
                    )
                except TargumError as error:
                    console.print(f"[dim]{error.message} Kept the text unmarked.[/dim]")
                else:
                    fresh.write(folder / "vocalization.json")
    glossaries = glossaries_in(folder)
    if annotation is not None:
        # The lemmas the page will show, so the meanings bought below are theirs
        # (`annotate.lemma_check`). The file keeps what the annotator said.
        from .annotate.lemma_check import mended

        annotation = mended(annotation, segmented)
        # Meanings held in the cache since this reader was written — looked up from
        # another text, or bought by somebody else — are its for free. Filled in here
        # so a card opens with the meaning rather than a button, and written down so
        # the next rebuild has nothing to do.
        from .annotate.gloss import fill_from_cache, unique_lemmas, unpaid
        from .models import glossary_path

        targets = reads or ["en"]
        if provider is not None and bought is not None:
            wanted = unique_lemmas(annotation)
            bought.append(
                sum(
                    len(unpaid(wanted, annotation.language, target, provider.name))
                    for target in sorted(set(targets) | set(glossaries))
                )
            )
        for target, grown in fill_from_cache(
            annotation, glossaries, targets, provider=provider
        ).items():
            grown.write(glossary_path(folder, target))
            glossaries[target] = grown
    pages = render_reader(
        document,
        segmented,
        translations,
        folder / "reader",
        annotation=annotation,
        moves=moves,
        glossaries=glossaries,
        vocalization=read_artifact(Vocalization, folder / "vocalization.json"),
        covers=covers,
        # Which languages the person whose reader this is reads. A reader is a file, so
        # a change to that only reaches one when the file is written again — which is
        # what this is, and why the profile page ends by running it.
        reads=reads,
        # A weekly edition is one long targum wired to its sibling levels, and the
        # generic rewrite without these two turned an issue back into a contents page
        # and six chapter files with no player.
        siblings=siblings,
        whole=whole,
        # Where an imported recording's manifest and parts live. Without it `speech`
        # never reaches `_imported` and a rebuilt import comes out silent: a build put
        # the audio in the page and the reel beside it, and the rebuild wrote neither.
        # A deploy runs `rebuild --words --gloss` over every home, so this was the one
        # event guaranteed to strip the media from every imported text on the box —
        # a 5.4 MB reader with a video rewritten as a 442 KB reader with nothing
        # (targum-internal#179).
        folder=folder,
        # Written over rather than emptied first. This runs on a box with readers
        # open on it: the same segments produce the same section files under the
        # same names, so overwriting leaves nothing stale behind, and nobody has the
        # page they are reading deleted from under them for the moment it takes to
        # write the new one. A release that changed how sections are split would
        # leave the extra files of the old split behind, which is the trade.
        clean=False,
    )
    return document.title or folder.name, len(pages)


def rebuild_home(home: Path, *, reads: list[str] | None) -> int:
    """Every reader in one person's home, for the server to call when what they read
    changes. Quiet: nobody is at a terminal to read a line per text."""
    done = 0
    if not home.is_dir():
        return 0
    for folder in sorted(child for child in home.iterdir() if child.is_dir()):
        if folder.name == "uploads":
            continue
        title, _ = rebuild_one(folder, reads=reads, covers=home.parent / "thumbs")
        done += title is not None
    return done


@app.command()
def rebuild(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    words: Annotated[
        bool,
        typer.Option(
            "--words",
            help=(
                "Work the vowel points and the words out again where a newer diacritizer "
                "or annotator would. Free: both run here."
            ),
        ),
    ] = False,
    gloss: Annotated[
        bool,
        typer.Option(
            "--gloss",
            help="Buy the meanings the cache lacks. Spends: one lookup per word nobody has met.",
        ),
    ] = False,
    reread: Annotated[
        list[str] | None,
        typer.Option(
            "--reread",
            help=(
                "Buy the words again in this language (fr, it, yi, ru) where the model read "
                "them with an earlier question. Spends, and says what first. Implies --words."
            ),
        ),
    ] = None,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="With --reread: say what it would cost, and stop.")
    ] = False,
    only: Annotated[
        list[str] | None,
        typer.Option(
            "--only",
            help=(
                "Rewrite only this targum: its folder name, or home/name (p1/abc-he). "
                "Again for more."
            ),
        ),
    ] = None,
) -> None:
    """Rewrite every reader from what is already on disk.

    targum bakes its stylesheet and its JavaScript into each reader as it writes it, so
    a reader built last month is still the reader targum wrote last month. This rewrites
    them all from the artifacts beside them: nothing is fetched and nothing is spent,
    and anything the reader has learned to do since arrives in the ones you already have.

    The words in a reader are what the annotator made of them on the day, and rewriting
    the page does not revisit that. `--words` does: a text whose dictionary forms were
    worked out by an older annotator has them worked out again, on this machine, before
    the page is written — and its vowel points first, where a newer diacritizer would
    point it, since the readings are worked out from the pointing.

    `--reread fr` is the one road by which a new `model_lemma.PROMPT_VERSION` reaches the
    French already on a shelf (targum-internal#264). Until it runs, those texts keep the
    earlier question's reading and read as they did. It reads again only the segments a
    text already had words for, so a chapter nobody bought stays unbought.
    """
    root = out or Path.cwd() / "targum-out"
    if not root.is_dir():
        fail(TargumError(f"No targums in {root}.", "Build one first: targum serve"))
    rereading = {code.split("-")[0].lower() for code in reread or ()}
    words = words or bool(rereading)
    #: Every lemmatizer that bought, so the run can say what it spent.
    buying: list[Any] = []
    if rereading:
        _reread_quote(root, rereading, dry_run)
        if dry_run:
            return

    annotate: Callable[[Path, Document], Annotator] | None = None
    vocalize: Callable[[Document], Vocalizer] | None = None
    if words:
        from .vocalize import for_source as vocalizer_for

        # Said once for the run rather than once a text: a box without the menaked's
        # weights would otherwise print the same sentence a hundred times.
        said: set[str] = set()

        def once(message: str) -> None:
            if message not in said:
                said.add(message)
                console.print(f"[dim]{message}[/dim]")

        from .vocalize import russian as russian_stress

        # One accentor for the run: silero takes a couple of seconds to load, and a
        # rebuild of the Russian shelf would otherwise pay that per text.
        stresser = russian_stress.StressVocalizer()

        def vocalize(document: Document) -> Vocalizer:
            if russian_stress.supports(document.language):
                return stresser
            return vocalizer_for(document.source, notify=once)

        from .annotate import (
            Annotator,
            PhonikudPronouncer,
            Pronouncer,
            biblical,
            lemma,
            pronounceable,
        )
        from .annotate import dictionary as dictionary_module
        from .annotate.base import Lemmatizer as LemmatizerProtocol
        from .models import Vocalization, read_artifact

        # One lemmatizer per register for the whole run: the models it loads are most of
        # the cost, and a Tanakh and a newspaper are read with different tokenizers.
        lemmatizers: dict[tuple[bool, str], LemmatizerProtocol] = {}
        phonikud = PhonikudPronouncer()
        has_phonikud = phonikud.available()[0]

        def lemmatizer_for(folder: Path, source: str, language: str) -> LemmatizerProtocol:
            from .annotate import model_lemma

            # A language the model reads gets its own for each text, which costs nothing
            # to make: its name says whether this text took an earlier prompt's reading,
            # and one shared across texts would say it of every text after the first. It
            # is cache only, so a rebuild buys nothing — unless this language is being
            # read again, and then only what the text already had words for.
            if model_lemma.reads(language):
                again = language.split("-")[0].lower() in rereading
                made = lemma.for_text(
                    source, language, buy=again, allowed=_read_before(folder) if again else None
                )
                if again:
                    buying.append(made)
                return made
            held = (is_biblical(source), "")
            if held not in lemmatizers:
                # Unwrapped: an Aramaic text is wrapped per text by `for_language`, so a
                # lemmatizer shared with the Hebrew texts of the run is never wrapped.
                lemmatizers[held] = lemma.for_source(source)
            return lemmatizers[held]

        def annotate(folder: Path, document: Document) -> Annotator:
            pronouncer: Pronouncer | None = None
            if has_phonikud and pronounceable(document.language):
                if read_artifact(Vocalization, folder / "vocalization.json") is not None:
                    pronouncer = phonikud
            return Annotator(
                lemmatizer=lemma.for_language(
                    lemmatizer_for(folder, document.source, document.language),
                    document.language,
                ),
                bands=biblical.for_source(document.source),
                pronouncer=pronouncer,
                **dictionary_module.for_language(document.language),
            )

    # The one provider a rebuild buys from, and only when asked to. The same model the
    # build and the tap use, because the model is part of the cache key and a rebuild
    # that bought on another would pay for every word a second time.
    provider: GlossProvider | None = None
    bought: list[int] = []
    if gloss:
        from .annotate.gloss import GLOSS_MODEL, AnthropicGlosses

        provider = AnthropicGlosses(GLOSS_MODEL)
        usable, why = provider.available()
        if not usable:
            fail(TargumError("Cannot buy meanings without a key.", why))

    # Homes are named for the person whose they are — `p<id>`, or `local` for the shared
    # signed-out one. Asked once per home rather than once per targum.
    known: dict[str, list[str] | None] = {}

    def reading_of(home: str) -> list[str] | None:
        if home not in known:
            from .accounts import Store
            from .serve import default_store

            where = default_store()
            person = int(home[1:]) if home.startswith("p") and home[1:].isdigit() else 0
            allowed = Store(where).reads(person) if person and where.exists() else None
            known[home] = sorted(allowed) if allowed else None
        return known[home]

    done = 0
    skipped: list[tuple[str, str]] = []
    folders = sorted(_targums(root))
    if only:
        folders = _only(folders, only)
    for folder in folders:
        if folder.name == "uploads":
            continue
        # A weekly edition is one long targum wired to its sibling levels, and rewriting
        # one without saying so turned an issue back into a contents page and six chapter
        # files with no player — which is why this used to skip the weekly outright. The
        # cost of skipping was that no reader improvement ever reached an issue already on
        # the box: the deploy rewrote every other home and left the weekly at whatever it
        # was shipped as, so the gloss card was live everywhere but there. So the shape is
        # restored from the index instead. An edition the index does not know is still
        # skipped rather than flattened.
        siblings = weekly_wiring(folder)
        if folder.parent.name == "weekly" and siblings is None:
            skipped.append((folder.name, "not in the weekly index"))
            continue
        # A text this machine cannot read is one skipped text, not a dead deploy. The
        # box stopped 47% of the way through a rebuild on 2026-09-17 because the four
        # Russian texts on the shared shelf sort first there and none of them could be
        # annotated: their lemmas are bought from the model, a rebuild is cache only by
        # design, and the cache that holds them is the laptop's. The guard that said so
        # is right — a reader in which no word can be tapped must not be written — but it
        # raised into a loop that had no answer for it, and 105 texts behind those four
        # were never rewritten. `skipped` is where a text that cannot be rebuilt already
        # goes; this is the third road into it.
        try:
            title, outcome = rebuild_one(
                folder,
                reads=reading_of(folder.parent.name),
                siblings=siblings,
                whole=siblings is not None,
                covers=root / "thumbs",
                annotate=annotate,
                provider=provider,
                bought=bought,
                vocalize=vocalize,
            )
        except TargumError as error:
            # Kept as it was: the copy already on the shelf is the older annotator's and
            # still reads. Writing nothing is the point.
            skipped.append((folder.name, error.message))
            continue
        if title is None:
            skipped.append((folder.name, str(outcome)))
            continue
        done += 1
        paid = f", {bought[-1]} meanings bought" if bought and bought[-1] else ""
        console.print(f"[dim]  {title} ({outcome} file{'' if outcome == 1 else 's'}{paid})[/dim]")

    for name, why in skipped:
        console.print(f"[dim]  skipped {name} — {why}[/dim]")
    if buying:
        read_for = sum((made.spent.cost() for made in buying), 0.0)
        console.print(f"[dim]Read the words again for ${read_for:.2f}.[/dim]")
    if provider is None:
        spent = "Nothing was fetched and nothing was spent." if not buying else ""
    else:
        from .annotate.gloss import GLOSS_MODEL, estimate

        total = sum(bought)
        spent = (
            f"Bought {total} meaning{'' if total == 1 else 's'}, "
            f"about ${estimate(total, GLOSS_MODEL):.2f}."
        )
    console.print(
        f"[green]Rewrote {done} targum{'' if done == 1 else 's'}.[/green] [dim]{spent}[/dim]"
    )


#: What a reader with nothing on their shelf is handed first: texts already built, so
#: there is nothing to choose and nothing to wait for. Catalogue texts with a published
#: translation, so building one asks no model for anything. Ruth first — four chapters,
#: one family, plain narrative — which is the roadmap's own answer to "where do I start".
#: And beside it something modern and Israeli, for the reader an open Tanakh would put
#: off: Hapoel Holon taking the basketball title — the easiest text in the catalogue,
#: five minutes. A placeholder until something better is found. It was translated once,
#: on Opus, and the cache holds it; a box without that cache pays for it once.
#: The language the seeded shelf is for: the one a new account arrives on, and the only
#: one whose first screen offers a choice of track (targum-internal#294).
HOME_LANGUAGE = "he"

SEED = ("ruth", "sport-holon-basketball")


def seeds() -> list[str]:
    """Every id `targum seed` builds: the two above, every scene, the first text of
    every ordered collection, one text per subject, and every member of a swipe set.

    The scenes are the modern reader's path — Learn opens a new account on Scene 1 and
    offers the next after each finish — and a path with a gap in it is a row of build
    buttons a reader who knows no Hebrew can press. So all of them, always: the list is
    computed from the catalogue rather than written down, and a test pins that no
    dialogue entry is left out.

    **The head of each ordered collection**, since targum-internal#296. A collection
    whose order means something — the five books, the sixty-three tractates — is a track
    a reader starts at the front of, and until now the front of every one of them except
    the scenes was an unbuilt button. The arrival (#294) made that visible: somebody who
    says they came for the week's portion was handed whichever biblical text happened to
    be seeded, because only Ruth was.

    Heads only, deliberately. Seeding a whole collection is 93 texts for the Tanakh
    alone, at about a minute each on a box with no GPU, and the reader who finishes
    Genesis has by then earned the wait for Exodus. This is about the first press, which
    is the one nobody has invested anything in yet.
    """
    from . import catalogue as catalogue_module

    scenes = sorted(
        (e for e in catalogue_module.CATALOGUE if e.kind is catalogue_module.Kind.dialogue),
        # The A1 path first, then each other series whole: numbers restart per series.
        key=lambda e: (
            catalogue_module.scene_series(e.id),
            catalogue_module.scene_number(e.id),
            e.id,
        ),
    )
    # Hebrew only. The arrival's doors are Hebrew's — every other shelf reaches its own
    # first text through the Library — and seeding the head of every ordered collection
    # in every language turned 102 texts into 135, most of them Russian and Italian, for
    # a door that never opens them. Widen this when another language grows an arrival of
    # its own, and pay the annotator hours then.
    hebrew = {e.id: e for e in catalogue_module.CATALOGUE if e.language.startswith(HOME_LANGUAGE)}
    heads = [
        group.members[0]
        for group in catalogue_module.collections()
        # An unordered collection is an author's shelf, where the first member is only
        # the first somebody typed in and is no more a starting point than any other.
        if group.ordered and group.members and group.members[0] in hebrew
    ]
    out = [*SEED, *(e.id for e in scenes), *heads]

    # **One text behind every subject the arrival offers** (targum-internal#311). The
    # arrival asks a new reader which subjects they came for and then hands them a
    # shelf; measured on 2026-09-17 that shelf was 116 rows of which 100 were the
    # dialogues, so most doors opened onto a row of build buttons. The heads above fixed
    # the ordered tracks, which are scripture and the tractates; a subject is not a
    # track, and history, philosophy and Hebrew-itself had rows in the catalogue and
    # nothing built.
    #
    # The easiest text carrying the tag, not the first: a door is opened by somebody who
    # has just said this is what they came for, and the cheapest way to lose them is to
    # open it onto the hardest essay on the shelf. Ties go to catalogue order, so the
    # list is the same on every machine.
    covered = {tag for entry_id in out for tag in getattr(hebrew.get(entry_id), "tags", ())}
    for tag in sorted({tag for entry in hebrew.values() for tag in entry.tags}):
        if tag in covered:
            continue
        easiest = min(
            (entry for entry in hebrew.values() if tag in entry.tags),
            key=lambda entry: (entry.difficulty, entry.id),
        )
        out.append(easiest.id)
        covered |= set(easiest.tags)

    # **Every member of targum's own playlists** (targum-internal#368). A swipe set is
    # offered only where its members are built on the shared shelf, and opening one
    # spends nothing, so a member left unbuilt is a member nobody is ever shown. Whole
    # sets, unlike the tracks above, because a playlist is swiped end to end and is
    # capped at a playlist's worth.
    from .accounts import playlist_most

    sources = {entry.id: entry.source for entry in catalogue_module.everything()}
    for group in catalogue_module.swipe_sets():
        most = playlist_most(sources[member] for member in group.members if member in sources)
        out.extend(group.members[:most])

    # Stable, and each id once: a collection's head may be one of the two above.
    return list(dict.fromkeys(out))


@app.command()
def posters(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where the targums are. Default: ./targum-out"),
    ] = None,
) -> None:
    """Give every video import on the shelf its picture: one frame of its own cut.

    New imports get one when they are built. This fills in the ones built before
    2026-09-24. Free: ffmpeg reads a file already on the disk, and nothing is fetched.
    Every reader's home and the shared shelf are walked, however deep they sit.
    """
    from .audio.manifest import MANIFEST, keeps_video
    from .video import poster

    root = out or Path.cwd() / "targum-out"
    if not root.is_dir():
        fail(TargumError(f"No targums in {root}.", "Build one first: targum build"))
    made = kept = 0
    for manifest in sorted(root.rglob(MANIFEST)):
        folder = manifest.parent
        if not (folder / "reader" / "index.html").is_file() or not keeps_video(folder):
            continue
        had = (folder / "poster.jpg").is_file()
        if poster.ensure(folder):
            kept += had
            made += not had
    console.print(f"[green]{made}[/green] pictures made[dim], {kept} already there.[/dim]")


@app.command()
def thumbs(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where the targums are. Default: ./targum-out"),
    ] = None,
    fetch: Annotated[
        bool,
        typer.Option(
            "--fetch/--no-fetch",
            help="Fetch a row's own picture where its licence allows. Off, only the disk is read.",
        ),
    ] = True,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Count what would happen; write nothing.")
    ] = False,
    box: Annotated[
        Path | None,
        typer.Option(
            "--for-box",
            help="Write what a deploy carries into this folder (sources.json, exclude); "
            "nothing else.",
            hidden=True,
        ),
    ] = None,
) -> None:
    """Give every library text its picture: its own where its licence allows, drawn if not.

    A row keeps a cover it already has. Then a video's frame from a copy built on this
    disk; then, with --fetch, a video's own poster or a picture book's own cover, and only
    where the row's licence (or, for Global Storybooks, the image bank's) allows a
    derivative and has no NonCommercial term. Everything else is drawn: its first letter
    on its kind's colour, made when it is asked for, so nothing is written for it.

    Every picture in `thumbs/` gets a line in `thumbs/sources.json` saying where it came
    from; a drawn cover with none is written down as drawn, dated by its file. The rows
    left with only the letter tile are named, and counted by origin: own, drawn, tile.

    Spends no model money. Writes `thumbs/<entry id>.webp` and `thumbs/sources.json`.
    """
    from collections import Counter
    from datetime import date

    from . import catalogue as catalogue_module
    from . import covers as covers_module
    from . import thumbs as thumbs_module
    from .audio.manifest import POSTER
    from .ingest import url as url_module

    root = out or Path.cwd() / "targum-out"
    where = root / "thumbs"
    if not dry_run and box is None and not thumbs_module.can_keep():
        fail(TargumError("Nothing here can shrink a picture.", "uv sync --extra covers"))
    sources = thumbs_module.read_sources(where)
    written = dict(sources)

    # The drawn covers with no line yet, before anything below adds a picture of its own.
    unrecorded = thumbs_module.backfill(
        where, sources, covers_module.build().name, date.today().isoformat()
    )

    if box is not None:
        # deploy.sh's: the library's lines, and the pictures that are not the library's.
        ids = {entry.id for entry in catalogue_module.CATALOGUE}
        lines, behind = thumbs_module.for_box(where, sources, ids)
        thumbs_module.write_sources(box, lines)
        write_atomic(
            box / "exclude", "".join(thumbs_module.rsync_pattern(n) + "\n" for n in behind)
        )
        return

    # A video's frame, from any copy of it built on this disk.
    frames: dict[str, Path] = {}
    if root.is_dir():
        for poster_file in root.rglob(POSTER):
            try:
                said = json.loads((poster_file.parent / "document.json").read_text("utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            frames.setdefault(str(said.get("source") or ""), poster_file)

    gsn: dict[str, str] = {}
    if fetch:
        try:
            gsn = thumbs_module.gsn_licences(url_module.get(thumbs_module.GSN_LICENCES))
        except TargumError as error:
            console.print(f"[yellow]The image bank's licences did not load:[/yellow] {error}")

    counts: Counter[str] = Counter()
    origins: Counter[str] = Counter()
    by_language: Counter[tuple[str, str]] = Counter()
    bare: list[str] = []
    for entry in catalogue_module.CATALOGUE:
        got = thumbs_module.TILE
        if thumbs_module.has_picture(where, entry.id):
            got = sources.get(entry.id, {}).get("from") or thumbs_module.DRAWN
        elif entry.source in frames:
            target = where / f"{entry.id}.webp"
            if dry_run or thumbs_module.keep(frames[entry.source].read_bytes(), target):
                got = "video frame"
                sources[entry.id] = {"from": got, "licence": entry.licence}
        elif fetch:
            try:
                found = thumbs_module.remote_picture(entry, url_module.fetch, gsn)
                if found is not None:
                    address, licence, what = found
                    target = where / f"{entry.id}.webp"
                    if dry_run or thumbs_module.keep(url_module.fetch(address).raw, target):
                        got = what
                        sources[entry.id] = {"from": what, "url": address, "licence": licence}
            except (TargumError, ValueError) as error:
                console.print(f"[dim]{entry.id}: {error}[/dim]")
        kind = (
            thumbs_module.TILE
            if got == thumbs_module.TILE
            else thumbs_module.origin(sources.get(entry.id))
        )
        if kind == thumbs_module.TILE:
            bare.append(entry.id)
        counts[got] += 1
        origins[kind] += 1
        by_language[(entry.language, kind)] += 1

    if not dry_run and sources != written:
        thumbs_module.write_sources(where, sources)
    table = Table("picture", "rows")
    for what, number in counts.most_common():
        table.add_row(what, str(number))
    console.print(table)
    kinds = (thumbs_module.OWN, thumbs_module.DRAWN, thumbs_module.TILE)
    console.print(
        "[dim]"
        + " · ".join(
            f"{code} " + ", ".join(f"{by_language[(code, kind)]} {kind}" for kind in kinds)
            for code in sorted({language for language, _ in by_language})
        )
        + "[/dim]"
    )
    if unrecorded:
        verb = "would be" if dry_run else "were"
        console.print(f"{unrecorded} drawn covers {verb} written into sources.json.")
    for name in bare:
        console.print(f"[dim]  {name}[/dim]", soft_wrap=True)
    # Plain lines, not Rich's: deploy.sh reads the last one.
    typer.echo(" · ".join(f"{origins[kind]} {kind}" for kind in kinds))
    typer.echo(f"{len(bare)} {'row' if len(bare) == 1 else 'rows'} without a picture")


@app.command()
def refs(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where the targums are. Default: ./targum-out"),
    ] = None,
) -> None:
    """Give older Tanakh targums their verse refs, so a recording can reach them.

    A recording is addressed by verse, and refs arrived with a later ingester. A targum
    made before that has segments with nothing to map a recording onto, and rewriting the
    page cannot help — `rebuild` renders from those same segments. This asks the source
    for the document again and copies the refs across.

    Free. It fetches the text, nothing else: no model, no lemmatizer, and a reader's own
    marked words are untouched, because the annotation is not rewritten.

    Run `targum rebuild` afterwards to write the pages that can now carry their audio.
    """
    from .ingest import fetch
    from .refs import backfill

    root = out or Path.cwd() / "targum-out"
    if not root.is_dir():
        fail(TargumError(f"No targums in {root}.", "Build one first: targum build"))

    filled, skipped = backfill(root, fetch.load, lambda line: console.print(f"[dim]{line}[/dim]"))
    if not filled and not skipped:
        console.print("[dim]Every targum here already carries its refs.[/dim]")
        return
    console.print(f"[green]{filled}[/green] given their refs[dim], {skipped} left alone.[/dim]")
    console.print("[dim]Now `targum rebuild` to write the pages with their audio in.[/dim]")


@app.command(name="align-subtitles")
def align_subtitles(
    folder: Annotated[Path, typer.Argument(help="One targum's folder: its audio.json beside it.")],
    part: Annotated[
        list[int] | None,
        typer.Option("--part", help="Only this part. Again for more. Default: every one."),
    ] = None,
) -> None:
    """Time each word of a video whose transcript came from its subtitle file.

    A subtitle file times cues, so such a video lights the line being said and no word.
    This lines the subtitles' own words up with the recording, on this machine, with the
    forced aligner (targum-internal#572): free, and minutes a part. A word the aligner was
    not sure of keeps no clock. It rewrites the parts' refinements and the manifest and
    nothing else — the text and its words are untouched — so `targum rebuild --only` is
    what writes the page after it.
    """
    from .audio.align import CtcAligner
    from .audio.manifest import load as load_manifest
    from .audio.subtitle_words import retime_folder

    found = load_manifest(folder)
    if found is None:
        fail(TargumError(f"No recording in {folder}.", "Point it at one targum's folder."))
    aligner = CtcAligner(found.language)
    usable, hint = aligner.available()
    if not usable:
        fail(TargumError("The forced aligner is not here.", hint))
    report = retime_folder(
        folder, aligner, parts=part, notify=lambda line: console.print(f"[dim]{line}[/dim]")
    )
    for row in report.parts:
        if row.skipped:
            console.print(f"[dim]Part {row.number}: left as it was — {row.skipped}.[/dim]")
        else:
            console.print(
                f"Part {row.number}: [green]{row.kept}[/green] of {row.words} words timed"
                f"[dim] in {row.seconds / 60:.1f} min.[/dim]"
            )
    console.print(
        f"[green]{report.kept}[/green] of {report.words} words timed"
        f"[dim], {sum(row.seconds for row in report.parts) / 60:.1f} min of aligning.[/dim]"
    )


@app.command()
def seed(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    to: Annotated[
        str,
        typer.Option("--to", help="Which language to read them in. Default: en"),
    ] = "en",
    kind: Annotated[
        str,
        typer.Option(
            "--kind",
            help="Only the seeded texts of this kind, such as dialogue. Default: every one.",
        ),
    ] = "",
) -> None:
    """Build the shared texts every new reader starts with.

    Into `<out>/shared`, which no request writes to but a press to hear a section, which
    adds only that section's audio (design.md §12, 2026-12-15): a reader is handed these,
    cannot buy, trash or rebuild them, and gets their own copy the moment they build
    anything. Safe to run again.

    `--to` is which language they are read in (targum-internal#288). It was fixed at
    English, so the texts a new reader opens first were the one part of the shelf that
    could not be Russian however much else was. A second run with `--to ru` adds the
    language beside the English rather than replacing it, the way every other build does.

    **English is free and another language is not**, for most of these: a row with a
    published English carries it, and nothing else. Run it with `--to` and it buys, so
    the run is quoted by what the catalogue says each row already has.

    `--kind` narrows the run to one kind (2026-09-27). The scenes carry their Russian with
    them, written with the scene, so `--to ru --kind dialogue` buys nothing — where a
    plain `--to ru` would also buy the head of every ordered collection, Genesis first.
    """
    from . import catalogue as catalogue_module
    from .annotate import lemma, model_lemma
    from .annotate.base import Lemmatizer as LemmatizerProtocol
    from .coverage import lemmas
    from .serve import HOSTED_MODEL

    root = out or Path.cwd() / "targum-out"
    shared = root / "shared"
    shared.mkdir(parents=True, exist_ok=True)
    # One lemmatizer per register for the whole run, as `rebuild` keeps. A hundred
    # scenes each loading their own Stanza reached six and a half gigabytes on the box
    # and were killed twenty-four texts in; shared, the run holds two.
    lemmatizers: dict[bool, LemmatizerProtocol] = {}
    #: Rows this machine could not build, said again at the end so a long run's skips
    #: are not lost in the scroll.
    unbuilt: list[tuple[str, str]] = []
    if kind and kind not in {one.value for one in catalogue_module.Kind}:
        fail(
            TargumError(
                f"No kind is called {kind!r}.",
                "One of: " + ", ".join(one.value for one in catalogue_module.Kind),
            )
        )
    crowded = catalogue_module.crowded_titles()

    def set_aside(folder: Path, why: str) -> None:
        # Beside the root, not in it: everything under the root is a home or a text to
        # somebody (`serve` moves a stray folder into a home; `rebuild` reads it).
        aside = (
            root.parent / f"{root.name}-aside" / f"{folder.name}-{time.strftime('%Y%m%dT%H%M%S')}"
        )
        aside.parent.mkdir(parents=True, exist_ok=True)
        folder.rename(aside)
        console.print(f"[dim]set aside {folder.name}: {why}[/dim]")

    # The folder several texts were once built into under one title holds whichever was
    # built last, and some of another (2026-12-02): it is set aside, never deleted, and
    # each of those texts is built again into its own (`catalogue.own_folder`).
    for name, language in sorted(crowded):
        mixed = shared / f"{name}-{language}"
        if mixed.is_dir():
            set_aside(mixed, "more than one text was built into it")
    entries: list[catalogue_module.Entry] = []
    for entry_id in seeds():
        entry = next((e for e in catalogue_module.CATALOGUE if e.id == entry_id), None)
        if entry is None:
            fail(TargumError(f"The catalogue has no {entry_id!r}.", ""))
            continue
        if kind and entry.kind.value != kind:
            continue
        entries.append(entry)
    # A row whose title changed is built into a new folder, and the copy built under the
    # old title stays beside it; the shelf finds a copy by its source, so it would see two
    # (2026-12-02, when the story passages took their stories' names). A folder holding a
    # source this run builds, under a name no row of that source is built into, is set
    # aside the same way.
    #
    # Moved to the name it is built under now where that is free, so a title changed is a
    # rename and not a rebuild: on the box a rebuild is a minute a text, and whether there
    # were a handful of these or hundreds could not be told from here. Set aside only
    # where a copy already stands under the new name.
    wanted = {
        catalogue_module._key(entry.source): catalogue_module.own_folder(entry, crowded)
        or f"{slug(entry.title)}-{entry.language}"
        for entry in entries
        if entry.title
    }
    for folder in _stale_copies(shared, entries, crowded):
        now = wanted.get(catalogue_module._key(_built_source(folder) or ""))
        if now and not (shared / now).exists():
            folder.rename(shared / now)
            console.print(f"[dim]moved {folder.name} to {now}: its title changed[/dim]")
        else:
            set_aside(folder, "the text is built under another name now")
    for entry in entries:
        scripture = is_biblical(entry.source)
        shared_lemmatizer: LemmatizerProtocol | None = None
        # A language the model reads is left to the build, which reads it the way every
        # build does. Handed the shared Stanza chain, an Italian row went to DICTA's
        # delegate, which refuses Italian.
        if not model_lemma.reads(entry.language):
            if scripture not in lemmatizers:
                lemmatizers[scripture] = lemma.for_source(entry.source)
            shared_lemmatizer = lemmatizers[scripture]
        builder = Build(
            entry.source,
            target_language=to,
            # The row says what language it is in. Left to the script, every Latin
            # alphabet reads as English, and an Italian row was seeded as one.
            source_language=entry.language,
            title=entry.title,
            model=entry.model or HOSTED_MODEL,
            out_root=shared,
            # Its own folder where another text's title comes to the same one.
            out=(shared / own) if (own := catalogue_module.own_folder(entry, crowded)) else None,
            translations=[rendering.source for rendering in entry.translations],
            lemmatizer=shared_lemmatizer,
            # Machine-translated only where nothing published exists, and then under the
            # model it was translated with, so the cache answers rather than the API. A
            # Jewish text with no English by choice is built free, on its own text alone
            # (`catalogue.english_withheld`, targum-internal#774).
            machine=None,
            difficulty=True,
            notify=lambda message: console.print(f"[dim]{message}[/dim]"),
        )
        # A row this machine cannot build is one skipped row, not a dead seed — the same
        # rule `rebuild` learned on 2026-09-17, learned again eleven minutes later. That
        # deploy's rebuild survived four texts it could not read, and then `seed` stopped
        # dead on the first catalogue row that needed its translation aligned to the
        # source: the box installs `[difficulty,covers,bring,stress]` and never `align`,
        # so `sentence_transformers` is not there and never was. The row was new, so
        # nothing had asked before. Every row behind it went unbuilt, and the restart
        # that follows `seed` never ran.
        #
        # A half-built row leaves `document.json` and `segments.json` with no reader
        # beside them, which `rebuild` already reads as "never translated" and steps
        # over. So the shelf is short a text and nothing else, which is what a missing
        # optional model should cost.
        try:
            with console.status(f"Building {entry.title}…"):
                result = builder.run()
            # Written now rather than on the first reader's first visit: nothing a request
            # does should write into the shared home.
            lemmas(result.out_dir)
        except TargumError as error:
            unbuilt.append((entry.title, error.message))
            console.print(f"[dim]  skipped {entry.title} — {error.message}[/dim]")
            continue
        console.print(f"[green]{entry.title}[/green] [dim]→ {result.out_dir}[/dim]")
    for title, why in unbuilt:
        console.print(f"[dim]  unbuilt: {title} — {why}[/dim]")
    console.print("[dim]Done.[/dim]")


_SOURCE_FIELD = re.compile(rb'"source"\s*:\s*("(?:[^"\\]|\\.)*")')


def _built_source(folder: Path) -> str | None:
    """The source a built copy says it is of, or `None` where it says nothing readable.

    `document.json` writes its source in the first lines and a whole book after it, so
    the head is read first and the rest only where the head does not say."""
    path = folder / "document.json"
    try:
        with path.open("rb") as file:
            head = file.read(4096)
        found = _SOURCE_FIELD.search(head)
        source = (
            json.loads(found[1])
            if found
            else json.loads(path.read_text(encoding="utf-8"))["source"]
        )
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return source if isinstance(source, str) else None


def _stale_copies(
    shared: Path, entries: list[Any], crowded: frozenset[tuple[str, str]]
) -> list[Path]:
    """Folders directly under `shared` holding the source of one of `entries` under a name
    no row of that source is built into (`catalogue.own_folder`, or the title's slug)."""
    from . import catalogue as catalogue_module

    expected: dict[str, set[str]] = {}
    for entry in catalogue_module.everything():
        if entry.title:
            name = catalogue_module.own_folder(entry, crowded) or (
                f"{slug(entry.title)}-{entry.language}"
            )
            expected.setdefault(catalogue_module._key(entry.source), set()).add(name)
    building = {catalogue_module._key(entry.source) for entry in entries}
    stale: list[Path] = []
    for folder in sorted(shared.iterdir()) if shared.is_dir() else []:
        if not folder.is_dir():
            continue
        source = _built_source(folder)
        if source is None or (key := catalogue_module._key(source)) not in building:
            continue
        if folder.name not in expected.get(key, set()):
            stale.append(folder)
    return stale


def translation_source(given: str) -> Path | str:
    """A `--translation` as `Build` takes it: a link or a named source as typed, a file
    as a path, so its name is still the file's own stem."""
    from urllib.parse import urlparse

    if urlparse(given).scheme in ("http", "https") or ingest.fetch.is_identifier(given):
        return given
    return Path(given)


@app.command()
def build(
    # A string, not a Path: pathlib collapses the double slash in https:// and would
    # quietly turn every link into a missing file.
    source: Annotated[
        str, typer.Argument(help="A file, a link, or gutenberg:/wikisource: by name.")
    ],
    to: Annotated[
        str,
        typer.Option("--to", help="Translate into: he, ru, en, ar, fr, es, de, la."),
    ] = "en",
    source_language: Annotated[
        str | None,
        typer.Option("--from", help="Source language. Detected from the script if omitted."),
    ] = None,
    style: Annotated[
        Style,
        typer.Option(
            "--style",
            help="natural: idiomatic English. direct: close to the original's structure.",
        ),
    ] = Style.natural,
    provider: Annotated[
        str | None,
        typer.Option("--provider", help="Translation provider. Default: anthropic."),
    ] = None,
    model: Annotated[str | None, typer.Option("--model", help="Provider model id.")] = None,
    out: Annotated[
        Path | None,
        typer.Option(
            "--out",
            help="Folder for the targum and its files. Default: ./targum-out/<title>-<lang>/",
        ),
    ] = None,
    # Strings, for the reason `source` is one: pathlib turns https:// into https:/, and a
    # published translation is as often a link or `gutenberg:1232` as a file.
    translation: Annotated[
        list[str] | None,
        typer.Option(
            "--translation",
            help="An existing translation to align: a file, a link, or gutenberg:/wikisource:. "
            "Repeat for several.",
        ),
    ] = None,
    machine: Annotated[
        bool | None,
        typer.Option(
            "--machine/--no-machine",
            help="Also machine-translate. On by default only when no --translation is given.",
        ),
    ] = None,
    words: Annotated[
        bool,
        typer.Option(
            "--words",
            help="Make every word tappable, with its dictionary form and difficulty.",
        ),
    ] = False,
    gloss: Annotated[
        bool,
        typer.Option(
            "--gloss",
            help="Look up every word up front. Costs money, and implies --words. "
            "Reading through targum serve, you can look words up one at a time instead.",
        ),
    ] = False,
    force: Annotated[
        bool,
        typer.Option("--force", help="Rebuild from scratch, ignoring anything cached."),
    ] = False,
    transcript: Annotated[
        Path | None,
        typer.Option(
            "--transcript",
            help="For audio: a transcript you already have. SRT or VTT, timings kept.",
        ),
    ] = None,
    transcriber: Annotated[
        str | None,
        typer.Option("--transcriber", help="For audio: which transcriber to use."),
    ] = None,
    parts: Annotated[
        int | None,
        typer.Option("--parts", help="For audio: how many parts to buy now. Default: all."),
    ] = None,
    video: Annotated[
        bool,
        typer.Option(
            "--video/--no-video",
            help="For video: keep the pictures beside the reader, or import the sound alone.",
        ),
    ] = True,
    pictures: Annotated[
        bool,
        typer.Option(
            "--pictures",
            help="For an Instagram post: read the words in its pictures too. Costs money.",
        ),
    ] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Do not ask before spending.")] = False,
) -> None:
    """Build a targum — one text with its translation beside it."""
    # Inside the try, not before it. A mistyped --provider, or a stray key in the
    # config file, raised straight through Typer as a traceback: the one-line
    # message those errors carry never reached anyone.
    try:
        settings = config_module.load()
        # A text the catalogue knows is described by the catalogue, and two of the things
        # it knows matter here. Its title, because a plain .txt carries none and a reader
        # built from the command line then opens with no name at the top of it. And the
        # model its English was bought with — the cache is keyed on the model, so a build
        # that names a different one translates the whole book again at the reader's
        # expense. The server has always read both from here; the command line did not,
        # and had no way to know it was buying something already paid for.
        from . import catalogue as catalogue_module
        from .annotate.gloss import GLOSS_MODEL

        known = catalogue_module.matching(source)
        builder = Build(
            source,
            target_language=to,
            # What the reader said, or else what the catalogue says: a row names its
            # language, and a guess from the script calls Italian English.
            source_language=source_language or (known.language if known else None),
            style=style,
            title=known.title if known else "",
            provider_name=provider or settings.provider,
            model=model or (known.model if known else "") or settings.model,
            out=out or (Path(settings.out) if settings.out else None),
            library=_library_root(out or (Path(settings.out) if settings.out else None)),
            force=force,
            batch_size=settings.batch_size,
            effort=settings.effort,
            translations=[translation_source(one) for one in translation or []],
            machine=machine,
            difficulty=words,
            gloss=gloss,
            # The model meanings are bought on, which is what they are cached under: the
            # server has always named it, and a build from here that took the prose model
            # instead bought again every meaning the shelf already held (#414).
            gloss_model=GLOSS_MODEL,
            transcriber_name=transcriber or "",
            transcript=transcript,
            video=video,
            pictures=pictures,
            notify=lambda message: console.print(f"[dim]{message}[/dim]"),
        )

        if words or gloss:
            from .annotate import frequency_available
            from .annotate.frequency import MISSING

            if not frequency_available():
                raise TargumError(*MISSING)

        with console.status("Reading and segmenting..."):
            plan = builder.plan(chapters=parts)

        # After ingest, not before it. Checked first, a .pdf and a file that is not
        # there both answered "Provider 'anthropic' is not ready", which is neither
        # the problem nor a thing anyone can act on.
        usable, detail = builder.provider.available()
        # And not at all where the text brought its own English. A dialogue's was written
        # with the scene and a curated video's was bought before it was shipped, so both
        # build with no key, no network and nothing spent — which is exactly what a box
        # with no key should still be able to do with them.
        if builder.machine and plan.carried is None and not usable:
            raise TargumError(f"Provider '{builder.provider_name}' is not ready.", detail)

        count = len(plan.segmented.segments) if plan.segmented else 0
        console.print(
            f"[bold]{plan.document.title or Path(source).name}[/bold] "
            f"[dim]{plan.document.language} → {to}, {count} segments[/dim]"
        )
        if builder.language_assumed:
            from .translate.prompts import language_name

            console.print(
                f"[yellow]Nothing names this recording's language, so we read it as "
                f"{language_name(plan.document.language)}.[/yellow] "
                "[dim]Pass --from if it is not.[/dim]"
            )

        if plan.needs_payment:
            console.print(f"[dim]Estimated cost: about ${plan.estimated_cost:.2f}[/dim]")
            if plan.estimated_cost > CONFIRM_ABOVE_USD and not yes:
                if not typer.confirm(
                    f"Translate for about ${plan.estimated_cost:.2f}?", default=True
                ):
                    raise typer.Abort()

        if plan.audio is not None and plan.audio.transcription:
            minutes = plan.audio.buying_seconds / 60
            console.print(
                f"[dim]Transcribing {minutes:.0f} minutes: about "
                f"${plan.audio.transcription:.2f}[/dim]"
            )
        if plan.cached_translation is not None:
            result = builder.run(plan, chapters=parts)
        else:
            with Progress(
                TextColumn("[dim]translating[/dim]"),
                BarColumn(),
                TextColumn("{task.completed}/{task.total}"),
                TimeElapsedColumn(),
                console=console,
            ) as progress:
                task = progress.add_task("translate", total=count)
                result = builder.run(
                    plan, lambda done: progress.advance(task, done), chapters=parts
                )
    except TargumError as error:
        fail(error)

    if result.glossary is not None:
        console.print(f"[dim]  {len(result.glossary.entries)} words glossed[/dim]")
    if result.annotation is not None:
        from .annotate import BAND_NAMES, method_label

        annotation = result.annotation
        total = sum(annotation.counts().values())
        if annotation.method == "none":
            console.print(f"[dim]  {total} words tappable, {method_label('none')}[/dim]")
        else:
            spread = ", ".join(
                f"{count} {BAND_NAMES.get(level, level)}"
                for level, count in annotation.counts().items()
            )
            console.print(
                f"[dim]  {total} words tappable, rated "
                f"{method_label(annotation.method)}: {spread}[/dim]"
            )
    for item in result.translations:
        coarse = f", {len(item.coarse)} paragraph-paired" if item.coarse else ""
        console.print(f"[dim]  {item.name} ({item.kind}{coarse})[/dim]")
    if result.reused:
        console.print(f"[dim]Reused: {', '.join(result.reused)}[/dim]")
    pages = len(result.pages) - (0 if len(result.pages) == 1 else 1)
    console.print(
        f"[green]Done.[/green] Open {result.index} in a browser "
        f"[dim]({pages} part{'' if pages == 1 else 's'})[/dim]"
    )


@app.command()
def fetch(
    source: Annotated[
        str, typer.Argument(help="A file, a link, or gutenberg:/wikisource: by name.")
    ],
    out: Annotated[Path | None, typer.Option("--out", help="Where to write the file.")] = None,
) -> None:
    """Download a public domain text to a markdown file you can edit, then build."""
    try:
        with console.status(f"Fetching {source}..."):
            document = ingest.load(source)
        path = out or Path.cwd() / f"{slug(document.title or source)}.{document.language}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(ingest.to_markdown(document), encoding="utf-8")
    except TargumError as error:
        fail(error)

    words = sum(len(block.text.split()) for block in document.blocks)
    console.print(
        f"[green]Wrote[/green] {path} "
        f"[dim]{document.language}, {len(document.blocks)} blocks, ~{words:,} words[/dim]"
    )
    console.print(f"[dim]targum build {path} --to en[/dim]")

    # A StoryWeaver translation names the story it was made from, and an English one up
    # that chain is a published translation to build beside it rather than one to buy.
    # A Global Storybooks story keeps its number in the English folder, which is the same.
    scheme = source.split(":", 1)[0].lower()
    if scheme in ("storyweaver", "globalstorybooks") and document.language != "en":
        from .ingest.fetch.globalstorybooks import GlobalStorybooksFetcher
        from .ingest.fetch.storyweaver import StoryWeaverFetcher

        finder = StoryWeaverFetcher() if scheme == "storyweaver" else GlobalStorybooksFetcher()
        try:
            english = finder.english_source(source.split(":", 1)[1])
        except TargumError as error:
            fail(error)
        console.print(
            f"[dim]English: {english}[/dim]" if english else "[dim]No published English.[/dim]"
        )


@app.command(name="gloss")
def gloss_command(
    source: Annotated[str, typer.Argument(help="The text to look words up in: a file or a link.")],
    to: Annotated[str, typer.Option("--to", help="Language to gloss into.")] = "en",
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Count the words and the cost, spend nothing.")
    ] = False,
    from_level: Annotated[
        int,
        typer.Option(
            "--from-level",
            min=1,
            max=6,
            help="Only look up words this rare or rarer: 1 everyday, 6 rare.",
        ),
    ] = 1,
    out: Annotated[Path | None, typer.Option("--out", help="Where to write the glossary.")] = None,
) -> None:
    """Look up every word in a text, and cache the results across every text."""
    from .annotate import BAND_NAMES, Annotator, frequency_available
    from .annotate.frequency import MISSING
    from .annotate.gloss import AnthropicGlosses, build_glossary, estimate, unique_lemmas
    from .segment import HebrewSegmenter, segment_document

    try:
        if not frequency_available():
            raise TargumError(*MISSING)
        with console.status("Reading, segmenting and lemmatizing..."):
            document = ingest.load(source)
            segmented = segment_document(document, HebrewSegmenter())
            annotation = Annotator().annotate(segmented)

        lemmas = unique_lemmas(annotation, min_band=from_level)
        provider = AnthropicGlosses()
        tokens = sum(len(items) for items in annotation.tokens.values())
        cost = estimate(len(lemmas), provider.model)

        console.print(
            f"[bold]{document.title or Path(source).name}[/bold] "
            f"[dim]{tokens} words, {len(lemmas)} distinct dictionary forms"
            f"{f' rated {BAND_NAMES[from_level]} or rarer' if from_level > 1 else ''}[/dim]"
        )
        console.print(f"[dim]Glossing all of them would cost about ${cost:.2f} at most.[/dim]")
        console.print("[dim]Anything already glossed in this language pair is free.[/dim]")
        if dry_run:
            return

        usable, detail = provider.available()
        if not usable:
            raise TargumError("The Anthropic provider is not ready.", detail)
        if cost > CONFIRM_ABOVE_USD and not typer.confirm("Look them up?", default=True):
            raise typer.Abort()

        with Progress(
            TextColumn("[dim]glossing[/dim]"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("gloss", total=len(lemmas))
            glossary, paid = build_glossary(
                annotation,
                to,
                provider,
                min_band=from_level,
                on_progress=lambda n: progress.advance(task, n),
            )
    except TargumError as error:
        fail(error)

    path = out or Path.cwd() / f"{slug(Path(source).stem)}.{to}.glossary.json"
    glossary.write(path)
    console.print(
        f"[green]Wrote[/green] {path} "
        f"[dim]{len(glossary.entries)} glossed, {len(lemmas) - paid} already cached[/dim]"
    )


@app.command(name="correct")
def correct_command(
    lemma: Annotated[
        str,
        typer.Argument(
            help="The dictionary form the gloss is filed under. A verb is filed with "
            "(verb) after it: 'משנה (verb)' is the verb, 'משנה' the noun."
        ),
    ],
    meaning: Annotated[
        str | None, typer.Option("--meaning", help="What the word means. This stands for good.")
    ] = None,
    forget: Annotated[
        bool, typer.Option("--forget", help="Take the gloss out; the next look-up buys it again.")
    ] = False,
    source: Annotated[str, typer.Option("--source", help="The word's language.")] = "he",
    to: Annotated[str, typer.Option("--to", help="The gloss's language.")] = "en",
    context: Annotated[
        str, typer.Option("--context", help="The sentence you judged it in, if one.")
    ] = "",
    reason: Annotated[str, typer.Option("--reason", help="Why, in a few words.")] = "",
    who: Annotated[
        str, typer.Option("--who", help="Whose hand: author (yours) or editor (a paid editor's).")
    ] = "author",
    editor: Annotated[
        str, typer.Option("--editor", help="Which editor, by the name they go by here.")
    ] = "",
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """Correct a gloss by hand, and write the judgement down (targum-internal#164).

    The one thing no model lab has is a record of human judgement about Hebrew at the
    word level, with provenance. Deleting a cache file by hand applied a correction and
    threw the judgement away; this applies it and keeps it.

    `--who editor` writes it as a paid editor's judgement (targum-internal#354): a
    distinct judge from the author and from any reader, held under `targum` like the
    author's own. `--editor` says which editor, so two of them agreeing count as two.
    """
    from .accounts import Store
    from .annotate.gloss import GLOSS_MODEL, AnthropicGlosses, Sense, forget_gloss, set_gloss
    from .serve import default_store

    if forget == bool(meaning):
        fail(TargumError("Say what the word means, or say --forget.", "One or the other."))
    from .annotate import closed

    if closed.function_gloss(source, lemma, to):
        # Written by hand in the table, which every reader of a meaning takes ahead of the
        # cache (targum-internal#712): a correction here would change nothing anybody
        # sees, so it is refused and the table named.
        fail(
            TargumError(
                f"{lemma} is a function word, and its meaning is written by hand.",
                "Change it in src/targum/annotate/closed.py (RUSSIAN), where every card "
                "and glossary reads it.",
            )
        )
    judge = _judge_for(who, editor, store)
    provider_name = AnthropicGlosses(GLOSS_MODEL).name
    if forget:
        before = forget_gloss(lemma, source, to, provider_name)
        after = ""
    else:
        before = set_gloss(lemma, source, to, provider_name, Sense(str(meaning), grounded=True))
        after = str(meaning)
    keeping = Store(store or default_store())
    row = keeping.correct(
        "gloss",
        who=who,
        judge=judge,
        licence="targum",
        term=lemma,
        language=source,
        target=to,
        before=before.gloss if before else "",
        after=after,
        context=context,
        reason=reason,
    )
    was = f"was {before.gloss!r}" if before else "was not glossed"
    console.print(
        f"[green]Recorded[/green] #{row}: {lemma} {was}, now {after!r}"
        if after
        else f"[green]Recorded[/green] #{row}: {lemma} {was}, forgotten"
    )


#: Who may write a judgement from this terminal. A reader's comes through the reader, and
#: a model's is not a judgement at all.
HANDS = ("author", "editor")


def _judge_for(who: str, editor: str, store: Path | None) -> str:
    """The judge pseudonym for a hand at the terminal, after checking the pair makes sense.

    The author has no account behind them and is counted by role, so their judge is
    empty. An editor is named, so two editors are two judges; an unnamed editor is
    counted by role, which is right for one editor and undercounts two.
    """
    if who not in HANDS:
        fail(TargumError(f"--who {who!r} is not a hand here.", "Say author or editor."))
    if editor and who != "editor":
        fail(TargumError("--editor names an editor.", "Add --who editor, or leave --editor out."))
    if not editor.strip():
        return ""
    from .accounts import Store
    from .serve import default_store

    return Store(store or default_store()).editor_judge(editor)


@app.command(name="editor-pass")
def editor_pass_command(
    path: Annotated[
        Path, typer.Argument(help="The editor's file: CSV with a header row, or JSON lines.")
    ],
    stage: Annotated[str, typer.Option("--stage", help="What they read: scene, gloss, lemma…")],
    editor: Annotated[
        str, typer.Option("--editor", help="Which editor, by the name they go by here.")
    ] = "",
    write: Annotated[
        bool, typer.Option("--write", help="Write the rows. Without it, say what would be.")
    ] = False,
    tool: Annotated[
        str, typer.Option("--tool", help="What wrote the text they read, e.g. claude-opus-5.")
    ] = "",
    run: Annotated[
        str, typer.Option("--run", help="Which pass this was. Default: the file's name.")
    ] = "",
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """Keep a paid editor's pass as rows, not as a corrected file (targum-internal#354).

    A corrected file is a snapshot the next rebuild overwrites, and the judgements in it
    are lost at the moment they are applied. This writes each one down instead, as
    `who = editor` and `licence = targum`, where a rebuild cannot reach it and where it
    counts as a second judge beside the author and the readers.

    Columns: line, before, after, note — and term, which a gloss row must give and any
    other row may leave to be read off `before`, and kind, the class of mistake, which
    is worked out where it is left out. `targum.editor_pass` has the rest.

    It applies nothing: a gloss the editor changed is recorded here and set with
    `targum correct --who editor`. Run twice, it writes nothing the second time.
    """
    from .accounts import Store
    from .editor_pass import read_editor_pass
    from .serve import default_store

    try:
        rows = read_editor_pass(path.expanduser(), stage)
    except (OSError, TargumError) as error:
        fail(error if isinstance(error, TargumError) else TargumError(str(error)))
    judge = _judge_for("editor", editor, store)
    keeping = Store(store or default_store())
    if not write:
        todo = keeping.unkept_editor_rows(stage, rows, judge=judge)
        console.print(
            f"{len(rows)} judgements in {path.name}, {len(rows) - len(todo)} already kept, "
            f"{len(todo)} to write"
        )
        for row in todo[:5]:
            console.print(
                f"  {row.get('span', '')}  [bold]{row['term']}[/bold]: "
                f"{row.get('before', '')!r} -> {row.get('after', '')!r} [dim]{row['kind']}[/dim]"
            )
        console.print("\n[dim]Nothing was written. Add --write.[/dim]")
        return
    written, skipped = keeping.editor_pass(
        stage, rows, judge=judge, tool=tool, run=run or path.stem
    )
    console.print(
        f"[green]Kept[/green] {len(written)} of the editor's judgements as rows"
        + (f", {skipped} already there" if skipped else "")
    )


@app.command(name="corrections")
def corrections_command(
    stage: Annotated[str, typer.Option("--stage", help="gloss, lemma, pointing…")] = "",
    limit: Annotated[int, typer.Option("--limit", help="How many, newest first.")] = 50,
    agreed: Annotated[
        bool,
        typer.Option("--agreed", help="Only what two kinds of judge reached independently."),
    ] = False,
    proposed: Annotated[
        bool, typer.Option("--proposed", help="Only what readers have offered and nobody settled.")
    ] = False,
    export: Annotated[
        bool,
        typer.Option("--export", help="As the rows may leave: no context from a shut text."),
    ] = False,
    out: Annotated[
        Path | None, typer.Option("--out", help="Write the candidate gold set here, as JSON.")
    ] = None,
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """The judgements written down so far, newest first (targum-internal#164).

    `--agreed` answers with the candidate gold set instead: one line per judgement two
    different judges reached independently. A model is not a judge, a deletion is not an
    answer, and one judge counts once however often they say it — `Store.agreed` says why
    each of those throws rows away. `--out` writes the set as JSON for the harness.

    `--export` answers with the rows as they may leave. A judgement is a fact about
    Hebrew and is targum's to give away; the sentence quoted beside it is a piece of
    somebody's text, so it is dropped where that text's licence does not let it travel.
    A text nobody has a licence for is treated as shut, which is `licensing.py`'s rule
    for `unknown` and is the whole reason that standing is not called free.
    """
    from .accounts import Store
    from .serve import default_store

    keeping = Store(store or default_store())
    if proposed:
        waiting = keeping.proposed_corrections(limit)
        if not waiting:
            console.print("[dim]No proposals waiting.[/dim]")
            return
        for row in waiting:
            console.print(
                f"#{row['id']} {row['stage']} {row['language']}>{row['target']} "
                f"[bold]{row['term']}[/bold]: {row['before']!r} -> {row['after']!r} "
                f"[dim]{row['licence']}[/dim]"
            )
        console.print("\n[dim]Settle one with:[/dim] targum settle <id> --accept | --reject")
        return
    if export:
        from .accounts import exportable_corrections
        from .catalogue import by_id
        from .licensing import exportable

        def may_leave(text: str) -> bool:
            entry = by_id(text)
            return entry is not None and exportable(entry.licence)

        rows = exportable_corrections(keeping.corrections(stage, limit), may_leave)
        shut = sum(1 for row in rows if row.get("context_withheld"))
        if out is not None:
            out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            console.print(f"[green]Wrote[/green] {len(rows)} judgements to {out}")
        console.print(
            f"{len(rows)} judgements, {shut} with the sentence withheld "
            "because the text it came from may not leave."
        )
        return
    if agreed:
        found = keeping.agreed(stage)
        if out is not None:
            out.write_text(json.dumps(found, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            console.print(f"[green]Wrote[/green] {len(found)} agreed judgements to {out}")
        if not found:
            console.print("[dim]Nothing two kinds of judge have agreed on yet.[/dim]")
            return
        for one in found:
            console.print(
                f"{one['stage']} {one['language']}>{one['target']} "
                f"[bold]{one['term']}[/bold]: {one['after']!r} "
                f"[dim]{one['judges']} judges — {one['roles']}[/dim]"
            )
        return

    rows = keeping.corrections(stage, limit)
    if not rows:
        console.print("[dim]No corrections yet.[/dim]")
        return
    for row in rows:
        console.print(
            f"#{row['id']} {row['stage']} {row['who']} {row['language']}>{row['target']} "
            f"[bold]{row['term']}[/bold]: {row['before']!r} -> {row['after']!r}"
            + (f" [dim]{row['reason']}[/dim]" if row["reason"] else "")
        )


@app.command(name="settle")
def settle_command(
    correction_id: Annotated[
        int, typer.Argument(help="Which proposal, from `targum corrections --proposed`.")
    ],
    accept: Annotated[
        bool, typer.Option("--accept/--reject", help="Take the reader's meaning, or refuse it.")
    ],
    by: Annotated[
        str,
        typer.Option(
            "--by",
            help="Who settles it: author (you, the default) or editor (a paid editor).",
        ),
    ] = "author",
    editor: Annotated[
        str,
        typer.Option(
            "--editor",
            help="With --by editor: which editor, by the name they go by here. "
            "Name them, so two editors count as two judges.",
        ),
    ] = "",
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """Settle a reader's proposed correction, as the author or as a paid editor
    (targum-internal#164, door 3; targum-internal#354).

    A reader's correction is a proposal until somebody with standing accepts it — this
    card's own words, "not a vote". Accepting applies the meaning and writes the decision
    down; refusing writes the decision down and changes nothing. Either way the proposal
    keeps its row, so what was suggested and refused is as much of the record as what
    was suggested and taken.

    A refused proposal never reaches the gold set: `Store.agreed` counts only what was
    accepted, because a refusal is a judgement that the suggestion was *wrong*.

    Two hands settle, and either verdict closes the proposal the same way (design.md
    §12, "An editor settles a reader's proposal — 2026-09-27"). The author's is the
    default. A paid editor settles with `--by editor --editor NAME`: the decision row is
    theirs, under their own pseudonym (`Store.editor_judge`), so a proposal an editor
    accepted counts as a reader and an editor agreeing, and two named editors are two
    judges. Leaving out `--editor` counts every unnamed editor as one.

        targum corrections --proposed
        targum settle 42 --accept --by editor --editor Dana
    """
    from .accounts import Store
    from .annotate.gloss import GLOSS_MODEL, AnthropicGlosses, Sense, set_gloss
    from .serve import default_store

    judge = _judge_for(by, editor, store)
    keeping = Store(store or default_store())
    waiting = {row["id"]: row for row in keeping.proposed_corrections(limit=1000)}
    proposal = waiting.get(correction_id)
    if proposal is None:
        fail(
            TargumError(
                f"No proposal #{correction_id} is waiting.", "Try: targum corrections --proposed"
            )
        )
    if accept and proposal["stage"] == "gloss" and proposal["after"]:
        set_gloss(
            str(proposal["term"]),
            str(proposal["language"]) or "he",
            str(proposal["target"]) or "en",
            AnthropicGlosses(GLOSS_MODEL).name,
            Sense(str(proposal["after"]), grounded=True),
        )
    row = keeping.settle_correction(correction_id, accept=accept, by=by, judge=judge)
    word, meaning = proposal["term"], proposal["after"]
    console.print(
        f"[green]Accepted[/green] #{correction_id} as #{row}: {word} now {meaning!r}"
        if accept
        else f"[yellow]Refused[/yellow] #{correction_id} as #{row}: {word} stays as it was"
    )


@app.command(name="dictionary")
def dictionary_command(
    shelf: Annotated[
        Path, typer.Argument(help="A built reader, or a directory of them, to read the forms from.")
    ],
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Count the forms and the cost, spend nothing.")
    ] = False,
    verbs_only: Annotated[
        bool,
        typer.Option(
            "--verbs-only/--every-word",
            help="Only the words tagged as verbs, which are the ones missing a root.",
        ),
    ] = True,
) -> None:
    """Look up the root and binyan of every Hebrew form on a shelf, once, for ever.

    The root and the binyan belong to the word rather than to the sentence, so they are
    bought per dictionary form and cached across every text — the same bargain glosses
    strike. Run it after a build and before `rebuild --words`, which is what carries the
    answers onto the cards.
    """
    from .annotate import dictionary as dictionary_module

    forms: set[str] = set()
    readers = _annotated_readers(shelf)
    if not readers:
        fail(TargumError(f"No annotated Hebrew readers under {shelf}.", "Build one first."))
    for path in readers:
        annotation = json.loads(path.read_text(encoding="utf-8"))
        if annotation.get("language") != "he":
            continue
        for tokens in annotation.get("tokens", {}).values():
            for token in tokens:
                if not verbs_only or token.get("pos") == "VERB":
                    forms.add(str(token.get("lemma", "")))
    forms.discard("")

    provider = dictionary_module.AnthropicDictionary()
    owing = dictionary_module.unpaid(forms, provider.name)
    cost = dictionary_module.estimate(len(owing), provider.model)
    console.print(
        f"[bold]{len(readers)} readers[/bold] "
        f"[dim]{len(forms)} distinct forms, {len(forms) - len(owing)} already looked up[/dim]"
    )
    console.print(f"[dim]Looking up the remaining {len(owing)} would cost about ${cost:.2f}.[/dim]")
    if dry_run or not owing:
        return

    usable, detail = provider.available()
    if not usable:
        fail(TargumError("The Anthropic provider is not ready.", detail))
    if cost > CONFIRM_ABOVE_USD and not typer.confirm("Look them up?", default=True):
        raise typer.Abort()

    try:
        with Progress(
            TextColumn("[dim]looking up[/dim]"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("dictionary", total=len(owing))
            held, _ = dictionary_module.build(
                owing, provider, on_progress=lambda n: progress.advance(task, n)
            )
    except TargumError as error:
        fail(error)
    console.print(
        f"[green]Looked up[/green] {len(owing)} forms "
        f"[dim]${provider.spent.cost():.2f} · {len(held)} answered[/dim]"
    )
    console.print("[dim]targum rebuild --words puts them on the cards.[/dim]")


def _annotated_readers(shelf: Path) -> list[Path]:
    """Every `annotation.json` under a path, whether it is one reader or a shelf."""
    if (shelf / "annotation.json").is_file():
        return [shelf / "annotation.json"]
    if shelf.name == "annotation.json" and shelf.is_file():
        return [shelf]
    return sorted(
        path / "annotation.json" for path in shelf.iterdir() if (path / "annotation.json").is_file()
    )


@app.command()
def align(
    source: Annotated[Path, typer.Argument(help="The original text.")],
    translation: Annotated[Path, typer.Argument(help="An existing translation of it.")],
    out: Annotated[Path | None, typer.Option("--out", help="Where to write the alignment.")] = None,
) -> None:
    """Align an existing translation to a source, and report how well it went."""
    from . import align as align_module
    from .segment import HebrewSegmenter, segment_document

    try:
        segmenter = HebrewSegmenter()
        with console.status("Reading and segmenting..."):
            source_document = ingest.load(str(source))
            target_document = ingest.load(str(translation))
            segmented = segment_document(source_document, segmenter)
            target = segment_document(target_document, segmenter)

        with console.status("Aligning..."):
            alignment = align_module.align(
                segmented, target, target_document.title or translation.stem
            )
    except TargumError as error:
        fail(error)

    path = out or Path.cwd() / f"{slug(source.stem)}.{target.language}.alignment.json"
    alignment.write(path)

    shapes: dict[str, int] = {}
    for link in alignment.links:
        shapes[link.kind] = shapes.get(link.kind, 0) + 1
    coarse = sum(1 for link in alignment.links if link.coarse)
    confident = sum(1 for link in alignment.links if link.confidence >= 0.5)

    console.print(
        f"[bold]{segmented.language} → {target.language}[/bold] "
        f"[dim]{len(segmented.segments)} against {len(target.segments)} segments[/dim]"
    )
    console.print(
        f"[dim]{len(alignment.links)} links: "
        f"{', '.join(f'{count}×{shape}' for shape, count in sorted(shapes.items()))}[/dim]"
    )
    console.print(
        f"[dim]{confident} confident, {coarse} collapsed to paragraphs, "
        f"length ratio {alignment.length_ratio}[/dim]"
    )
    console.print(f"[green]Wrote[/green] {path}")


@app.command()
def sources() -> None:
    """List everything targum can read."""
    console.print("  [bold]Files[/bold]      .epub, .txt, .md, .srt, .vtt")
    console.print("  [bold]Audio[/bold]      .mp3, .m4a, .m4b, .aac, .ogg, .opus, .flac, .wav")
    console.print("  [bold]Video[/bold]      .mp4, .m4v, .mov, .webm, .mkv, and a YouTube address")
    console.print("  [bold]Links[/bold]      any article, essay, wiki page or podcast episode")
    console.print(
        "  [bold]By name[/bold]    gutenberg:<number>, wikisource:<language>:<title>, "
        "storyweaver:<number>, globalstorybooks:<site>/<number>/<language>"
    )
    console.print("  [bold]Pages[/bold]      .pdf with a text layer; .png, .jpg, .webp, .heic")
    console.print("[dim]Not scanned PDFs. Save one as text or markdown first.[/dim]")


@app.command()
def licences() -> None:
    """What the corpus is under, and what may leave it.

    The question this answers is "what can be sold, and what has to be shared alike" —
    asked of the licence each source recorded rather than of anybody's memory of where
    it came from. A source with nothing written down is listed as unknown and not as
    free: an unchecked licence is not an absent one.
    """
    import json

    from .licensing import Standing, verdict
    from .recording import index as recording_index

    rows: list[tuple[str, str, str]] = []

    home = recording_index.root()
    if home.is_dir():
        for one in sorted(home.glob("*/recording.json")):
            try:
                held = json.loads(one.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            rows.append(("recording", one.parent.name, str(held.get("licence") or "")))

    # A targum is two texts. The English beside the Hebrew is a separate work under a
    # separate licence, recorded per translation since targum-internal#115, and it ships
    # in the same reader — so it is a row here too. It was not, and 90 of 131
    # translations sit under a standing worse than the source they are beside
    # (targum-internal#234). Nothing was closed; the count of what is owed was simply
    # short by that many.
    disagree: list[tuple[str, str, str]] = []
    #: A licence recorded with no URL to re-check it against (targum-internal#355).
    #: Asked of the rendering's own `licence_url` and never of its row's: the Russian
    #: Torah is Sefaria's Hebrew under a rendering off a Russian State Library scan, so
    #: the row's URL is a claim about a different work.
    unbacked: list[tuple[str, str, str]] = []
    try:
        from .catalogue import everything

        for entry in everything():
            rows.append(("text", entry.id, entry.licence))
            if entry.licence and not entry.licence_url:
                unbacked.append(("text", entry.id, entry.licence))
            for beside in entry.translations:
                rows.append(("translation", f"{entry.id} · {beside.name}", beside.licence))
                if beside.licence and not beside.licence_url:
                    unbacked.append(("translation", f"{entry.id} · {beside.name}", beside.licence))
                if _worse(beside.licence, entry.licence):
                    disagree.append(
                        (
                            entry.id,
                            verdict(entry.licence).standing.value,
                            verdict(beside.licence).standing.value,
                        )
                    )
    except Exception:  # noqa: BLE001 - a private catalogue is absent on a public checkout
        pass

    if not rows:
        console.print("[dim]Nothing on the shelf yet.[/dim]")
        return

    counts: dict[Standing, int] = {}
    for _kind, _name, licence in rows:
        standing = verdict(licence).standing
        counts[standing] = counts.get(standing, 0) + 1

    table = Table(box=None, pad_edge=False)
    table.add_column("standing")
    table.add_column("sources", justify="right")
    table.add_column("")
    colours = {
        Standing.free: "green",
        Standing.owed: "green",
        Standing.closed: "yellow",
        Standing.unknown: "yellow",
    }
    meaning = {
        Standing.free: "nothing owed",
        Standing.owed: "may leave, something travels with it",
        Standing.closed: "may not leave in a commercial offering",
        Standing.unknown: "nobody has checked",
    }
    for standing in Standing:
        if standing in counts:
            colour = colours[standing]
            table.add_row(
                f"[{colour}]{standing.value}[/{colour}]",
                str(counts[standing]),
                f"[dim]{meaning[standing]}[/dim]",
            )
    console.print(table)

    leaving = sum(n for standing, n in counts.items() if verdict_allows(standing))
    console.print(f"\n[bold]{leaving}[/bold] of {len(rows)} sources may leave targum.")

    # The number somebody preparing an export actually needs, and which neither column
    # above shows: a text can be free in Hebrew and owed in English, and the obligation
    # rides on the pair rather than on either half.
    if disagree:
        pairs: dict[tuple[str, str], int] = {}
        for _id, source, translated in disagree:
            pairs[(source, translated)] = pairs.get((source, translated), 0) + 1
        console.print(
            f"\n[yellow]{len(disagree)}[/yellow] texts stand differently in the two languages"
        )
        for (source, translated), count in sorted(pairs.items(), key=lambda kv: -kv[1]):
            console.print(
                f"  [dim]{count:>4}  {source} in the source, {translated} in the translation[/dim]"
            )

    unchecked = [
        (kind, name)
        for kind, name, licence in rows
        if verdict(licence).standing is Standing.unknown
    ]
    if unchecked:
        console.print(f"\n[yellow]{len(unchecked)} with nothing recorded[/yellow]")
        for kind, name in unchecked[:12]:
            console.print(f"  [dim]{kind}[/dim]  {name}")
        if len(unchecked) > 12:
            console.print(f"  [dim]… and {len(unchecked) - 12} more[/dim]")

    # A licence with no URL behind it (targum-internal#355). Reported apart from the
    # block above because it is a different complaint: those have nothing written down
    # at all, these have a claim that cannot be re-checked — which is the reason
    # LICENSING.md asks for the URL verbatim. Quieter than `unknown`, since the licence
    # *is* recorded; louder than silence, since a shelf that cannot be re-checked is one
    # somebody researches a second time.
    if unbacked:
        # Split in the heading, because the two halves are different work: a row's URL
        # is a research question and a rendering's is usually the same page the row was
        # read off — and until 2026-09-22 a rendering could not carry one at all, so
        # every rendering on the shelf is in this count by construction rather than by
        # anybody's omission.
        kinds: dict[str, int] = {}
        for kind, _name, _licence in unbacked:
            kinds[kind] = kinds.get(kind, 0) + 1
        split = ", ".join(f"{count} {kind}" for kind, count in sorted(kinds.items()))
        console.print(
            f"\n[yellow]{len(unbacked)} with a licence and no URL behind it[/yellow] "
            f"[dim]({split})[/dim]"
        )
        for kind, name, licence in unbacked[:12]:
            console.print(f"  [dim]{kind}[/dim]  {name}  [dim]{licence}[/dim]")
        if len(unbacked) > 12:
            console.print(f"  [dim]… and {len(unbacked) - 12} more[/dim]")


def _worse(translated: str, source: str) -> bool:
    """Whether a translation stands worse than the text it sits beside.

    Ordered by how much it constrains what may leave: nothing owed, something owed,
    nobody has checked, may not leave. `unknown` ranks above `owed` on purpose — this
    command's own rule is that an unchecked licence is not an absent one, so a blank
    beside a Public Domain source is worth reporting.
    """
    from .licensing import Standing, verdict

    rank = {Standing.free: 0, Standing.owed: 1, Standing.unknown: 2, Standing.closed: 3}
    return rank[verdict(translated).standing] > rank[verdict(source).standing]


def verdict_allows(standing: object) -> bool:
    """Whether a standing is one derived data may leave under."""
    from .licensing import Standing

    return standing in {Standing.free, Standing.owed}


@app.command()
def providers() -> None:
    """List translation providers and whether they can be used right now."""
    table = Table(box=None, pad_edge=False)
    table.add_column("provider")
    table.add_column("ready")
    table.add_column("")
    for name in translate_module.names():
        instance = translate_module.build(name)
        usable, detail = instance.available()
        table.add_row(name, "[green]yes[/green]" if usable else "[yellow]no[/yellow]", detail)
    console.print(table)
    console.print(f"[dim]Settings file: {config_path()} (optional)[/dim]")


# -- the weekly ----------------------------------------------------------------------
#
# The half of this that gathers and writes is proprietary and is not in the wheel, so
# every command here imports it inside the function and says plainly what is missing
# when it is not there. A checkout without it still installs, still serves, and still
# reads an issue somebody else published — it simply cannot make one.

MISSING = (
    "The weekly's gatherer is not installed.",
    "It is the proprietary half and is not published with targum. "
    "Run this from a working tree that has it.",
)


def _gatherer() -> Any:
    try:
        import targum.weekly.facts as facts_module
    except ImportError as exc:  # pragma: no cover - depends on the checkout
        raise TargumError(*MISSING) from exc
    return facts_module


@weekly_app.command("brief")
def weekly_brief(
    week: Annotated[str, typer.Argument(help="Which week, as 2026-w36.")],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    limit: Annotated[int, typer.Option("--limit", help="Items to read from each feed.")] = 30,
) -> None:
    """Gather the week's stories, and write down what they were.

    No model is asked for anything here and nothing is spent. The point of it being a
    command of its own is that the fact base can be read by eye before a word is
    written from it — which is also the only way to check, after the fact, that a
    facts-only source gave nothing but facts.
    """
    import json
    import time

    from .weekly import index as weekly_index

    gatherer = _gatherer()
    if out is not None:
        os.environ["TARGUM_WEEKLY_DIR"] = str(out / "weekly")

    brief = gatherer.brief(week, made=int(time.time()), limit=limit)
    if not brief.stories:
        console.print("[yellow]No feed answered.[/yellow] Nothing was written.")
        raise typer.Exit(1)

    where = weekly_index.root() / week / "brief.json"
    write_atomic(
        where, json.dumps(brief.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"
    )

    table = Table(box=None, pad_edge=False)
    table.add_column("section")
    table.add_column("outlets")
    table.add_column("")
    table.add_column("headline")
    for story in brief.stories:
        table.add_row(
            story.section.value,
            str(len(story.outlets)),
            "[green]licensed[/green]" if story.tier == 1 else "[dim]facts only[/dim]",
            story.headline[:60],
        )
    console.print(table)
    console.print(f"[dim]{len(brief.stories)} stories → {where}[/dim]")


@weekly_app.command("draft")
def weekly_draft(
    week: Annotated[str, typer.Argument(help="Which week, as 2026-w36.")],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    again: Annotated[
        bool, typer.Option("--again", help="Gather the brief again rather than reusing one.")
    ] = False,
) -> None:
    """Write the week at three levels, and leave it as a draft.

    Gathers if there is no brief yet, writes the middle level from it, rewrites that up
    and down, and measures each against the band it is labelled with — regenerating once
    where one missed. Nothing is published: an issue goes out when a person has read it
    and pressed `targum weekly publish`.

    A level that misses its band twice is kept, marked, and named in the notes rather
    than thrown away or ground at. The markdown is on disk and hand-editable, which is
    usually the quickest fix.
    """
    import json
    import time

    from .weekly import index as weekly_index
    from .weekly.models import Brief

    gatherer = _gatherer()
    try:
        from .weekly.write import compose
    except ImportError as exc:
        raise TargumError(*MISSING) from exc

    if out is not None:
        os.environ["TARGUM_WEEKLY_DIR"] = str(out / "weekly")
    where = weekly_index.root() / week
    brief_at = where / "brief.json"

    if brief_at.is_file() and not again:
        brief = Brief.model_validate_json(brief_at.read_text(encoding="utf-8"))
        console.print(f"[dim]Reusing the brief at {brief_at} — {len(brief.stories)} stories.[/dim]")
    else:
        brief = gatherer.brief(week, made=int(time.time()))
        if not brief.stories:
            fail(TargumError("No feed answered.", "Nothing was written and nothing was spent."))
        write_atomic(
            brief_at, json.dumps(brief.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"
        )

    # No byline: nobody reads an issue before it goes out, so there is nobody to name
    # (2026-09-17, see `weekly/entries.py`). Issues written before then keep theirs.
    issue, files = compose(brief, "", on=lambda note: console.print(f"[dim]{note}[/dim]"))

    for level, page in files.items():
        write_atomic(where / f"weekly-{week}-{level.value}.md", page)

    index = weekly_index.load()
    index.issues = [one for one in index.issues if one.id != week] + [issue]
    weekly_index.save(index)

    _weekly_table(issue)
    console.print(f"[dim]Drafted into {where}. Read it, then: targum weekly publish {week}[/dim]")


def _weekly_table(issue: Issue) -> None:
    """How each level measured against its bands, as `draft` and `measure` print it."""
    from .weekly.models import LEVELS

    table = Table(box=None, pad_edge=False)
    table.add_column("level")
    table.add_column("words", justify="right")
    table.add_column("looked up", justify="right")
    table.add_column("a sentence", justify="right")
    table.add_column("")
    for edition in issue.editions:
        spec = LEVELS[edition.level]
        low, high = spec.band
        shortest, longest = spec.sentence
        table.add_row(
            spec.name,
            str(edition.words),
            f"{edition.difficulty}% [dim]of {low}-{high}[/dim]",
            f"{edition.sentence} [dim]of {shortest:g}-{longest:g}[/dim]",
            "[green]ok[/green]"
            if edition.ok
            else ("[red]borrowed wording[/red]" if edition.lifted else "[yellow]missed[/yellow]"),
        )
    console.print(table)
    if issue.notes:
        console.print(f"[yellow]{issue.notes}[/yellow]")


@weekly_app.command("measure")
def weekly_measure(
    week: Annotated[str, typer.Argument(help="Which week, as 2026-w36.")],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
) -> None:
    """Measure each level's markdown again, after you edit it by hand.

    The checks `draft` runs (the band, a source's own wording, machine writing) with
    nothing drafted and nothing spent, written to the index so `publish` reads the new
    result. Running `draft` again would throw the edit away.
    """
    from .weekly import index as weekly_index
    from .weekly.models import State
    from .weekly.verify import remeasure

    if out is not None:
        os.environ["TARGUM_WEEKLY_DIR"] = str(out / "weekly")
    index = weekly_index.load()
    issue = next((one for one in index.issues if one.id == week), None)
    if issue is None:
        fail(TargumError(f"No issue for {week}.", "Draft one first."))
    if issue.state is not State.draft:
        fail(TargumError(f"{week} is {issue.state.value}.", "Only a draft is measured again."))

    where = weekly_index.root() / week
    notes: list[str] = []
    for edition in issue.editions:
        page = where / f"weekly-{week}-{edition.level.value}.md"
        if not page.is_file():
            fail(TargumError(f"No markdown at {page}.", f"Draft it: targum weekly draft {week}"))
        notes += remeasure(edition, page.read_text(encoding="utf-8"), issue.sources)
    issue.notes = " ".join(notes)
    weekly_index.save(index)

    _weekly_table(issue)
    if all(edition.ok for edition in issue.editions):
        console.print(
            f"[dim]Every level passes. Build it again so the readers match the markdown, "
            f"then publish: targum weekly build {week} && targum weekly publish {week}[/dim]"
        )


@weekly_app.command("build")
def weekly_build(
    week: Annotated[str, typer.Argument(help="Which week, as 2026-w36.")],
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    to: Annotated[str, typer.Option("--to", help="Translate into.")] = "en",
) -> None:
    """Build all three editions into readers, wired to each other.

    Every level with its words tappable and its meanings bought, because that is the
    whole of what a reader is here for — parallel text alone is a page, and a page is
    not the product. Glossing an issue costs almost nothing: the catalogue's lemmas are
    already in the shared cache, so a week of news adds a handful.

    The three come out linked, so a reader who finds one level too hard says so in one
    press instead of going back out to look for the easier one.

    `--to ru` builds the Russian edition beside the English one, in folders of its own
    (targum-internal#288). The Hebrew is the issue's and is not touched, so a Russian
    edition needs no guard of its own: `publish` measured the same Hebrew. The language
    is recorded on the issue only once all three levels built, which is what lets the
    site and the ship tell a finished Russian from a half-built one — and it may be run
    after `publish`, which is how `deploy/weekly-run.sh` runs it: an issue the guards
    refuse spends nothing on Russian.
    """
    from .pipeline import Build
    from .serve import HOSTED_MODEL
    from .strings import text
    from .weekly import index as weekly_index
    from .weekly.models import LEVELS, Level, folder, identifier

    if out is not None:
        os.environ["TARGUM_WEEKLY_DIR"] = str(out / "weekly")
    root = weekly_index.root()
    issue = weekly_index.by_week(week)
    if issue is None:
        fail(TargumError(f"No issue for {week}.", "Draft one first."))
    language = to.split("-")[0].lower()

    have = {edition.level for edition in issue.editions}
    for level in Level:
        if level not in have:
            continue
        # Relative, so the folder keeps working off a disk with no server in front of it.
        # Named in the edition's own language, because the level switch is drawn inside
        # the reader, and a Russian reader with "Easy · 1,000 words" on it is a Russian
        # reader with English chrome (targum-internal#288).
        siblings = [
            {
                "name": text(f"weekly.level.{other.value}", language),
                "figure": text(
                    "weekly.page.figure-words", language, figure=LEVELS[other].figure_in(language)
                ),
                "folder": folder(week, other, language),
                "current": "1" if other is level else "",
            }
            for other in Level
            if other in have
        ]
        console.print(f"[dim]{LEVELS[level].name}[/dim]")
        build = Build(
            source=f"weekly:{identifier(week, level)}",
            target_language=language,
            source_language="he",
            out=root / folder(week, level, language),
            # The weekly's folder sits in the library, which is what decides it is public.
            library=root.parent,
            model=HOSTED_MODEL,
            gloss=True,
            siblings=siblings,
            # One long targum, not five chapters and a contents page.
            whole=True,
            notify=lambda message: console.print(f"  [dim]{message}[/dim]"),
        )
        result = build.run()
        console.print(f"  [green]{result.out_dir}[/green]")

    # Recorded last, and only here: a build that died on the second level raised above
    # and never reaches this, so a language on the index is a language every level has.
    # Read again rather than written from the copy loaded at the top, which is minutes
    # old by now.
    index = weekly_index.load()
    for one in index.issues:
        if one.id == week and language not in one.languages:
            one.languages = [*one.languages, language]
            weekly_index.save(index)

    console.print(
        f"[dim]Read one: {root / folder(week, Level.bet, language)}/reader/index.html[/dim]"
    )


@weekly_app.command("publish")
def weekly_publish(
    week: Annotated[str, typer.Argument(help="Which week, as 2026-w36.")],
    anyway: Annotated[
        bool, typer.Option("--anyway", help="Publish a level that missed its band.")
    ] = False,
) -> None:
    """Release a drafted issue.

    This was the gate the whole design rested on — nothing written by a model went out
    under the targum name unread — and on 2026-09-17 David took it out: an issue every
    week is worth more than an issue whenever somebody had a free evening, and
    `deploy/weekly-run.sh` presses this on a schedule now.

    What went with it is the claim. The byline and the notice both said the issue had
    been curated, and neither is on the page any more: see `weekly/entries.py`, which
    records what they said and why they stopped saying it.

    What did **not** go with it are the refusals below, and they are the reason this is
    still a command rather than a line in the script. A level carrying a source's own
    wording is the licence boundary and is refused outright; a level that missed the band
    it is labelled with is refused unless a person passes `--anyway`, and the scheduled
    run never does. Automatic means nobody reads it. It does not mean nothing checks it.
    """
    from .weekly import index as weekly_index
    from .weekly.models import LEVELS, State

    index = weekly_index.load()
    issue = next((one for one in index.issues if one.id == week), None)
    if issue is None:
        fail(TargumError(f"No issue for {week}.", "Draft one first."))
    if issue.state is State.published:
        console.print(f"[dim]{week} is already out.[/dim]")
        return

    # A borrowed run is not a thing `--anyway` may wave through. A missed band is a
    # labelling problem and publishing through it is a decision somebody is allowed to
    # take; somebody else's sentence in the issue is not.
    borrowed = [edition for edition in issue.editions if edition.lifted]
    if borrowed:
        lines = "; ".join(phrase for edition in borrowed for phrase in edition.lifted[:2])
        fail(
            TargumError(
                f"{len(borrowed)} level(s) still carry a source's own wording: {lines}",
                "Rewrite those phrases in the markdown and run `targum weekly draft "
                "--again` to remeasure. This one is not a --anyway.",
            )
        )

    # Publishing an issue nobody can open is not an error anywhere downstream — every
    # surface asks `readable` and simply leaves it out — so it would go quiet rather
    # than wrong, which is worse to debug. Said here, once, where it can name the fix.
    unbuilt = [edition for edition in issue.editions if not weekly_index.built(week, edition.level)]
    if unbuilt:
        fail(
            TargumError(
                f"{len(unbuilt)} level(s) have no reader: "
                + ", ".join(LEVELS[edition.level].name for edition in unbuilt),
                f"Build it first: targum weekly build {week}",
            )
        )

    missed = [edition for edition in issue.editions if not edition.ok]
    if missed and not anyway:
        # In the words `verify.missed` gives the rewrite, so the refusal names the half
        # that went wrong (targum-internal#395). It said "Simplified at 17%" for a level
        # inside its vocabulary band whose sentences were too short, and the refusal is
        # what the failure mail carries: whoever reads only it fixes the wrong thing.
        levels = " ".join(
            f"{LEVELS[edition.level].name}: {_why_refused(edition)}" for edition in missed
        )
        fail(
            TargumError(
                f"{len(missed)} level(s) missed the band they are labelled with. {levels}",
                f"Edit the markdown, then: targum weekly measure {week}. Or publish it "
                "with --anyway. A level labelled for a vocabulary it does not have is "
                "worse than a missing one.",
            )
        )

    issue.state = State.published
    issue.published_at = int(time.time())
    weekly_index.save(index)
    console.print(f"[green]{week} is out.[/green]")
    console.print(
        f"[dim]Out here, not on the box. Send it: TARGUM_HOST=… ./deploy/ship-weekly.sh {week}"
        f"\nThen tell people: targum weekly announce {week}[/dim]"
    )


@weekly_app.command("stopped")
def weekly_stopped(
    week: Annotated[str, typer.Argument(help="Which week, as 2026-w36.")],
    state: Annotated[
        Path | None,
        typer.Option("--state", help="Where the watch keeps its record of every week."),
    ] = None,
) -> None:
    """Mail TARGUM_ALERT_TO that a weekly run stopped, with what it said on stdin.

    `deploy/weekly-run.sh` calls this on the box when it stops, so a refused or broken run
    reaches somebody the same morning (targum-internal#404). Recorded with the week in
    the watch's file, so `watch-weekly` does not mail about the same week again. Without
    TARGUM_ALERT_TO the stop is recorded and nobody is mailed.
    """
    from .alerts import tell
    from .serve import default_store
    from .weekly.watch import stopped

    reason = sys.stdin.read().strip() or "It said nothing."
    try:
        said = stopped(state or default_store().parent / "weekly-watch.json", week, reason, tell)
    except Exception as error:
        fail(TargumError("The weekly run stopped and the mail about it did not go.", str(error)))
    console.print(said)


def _why_refused(edition: Edition) -> str:
    """Why one level may not go out, from what was measured when it was drafted."""
    from .weekly.verify import Gauge, missed

    said = missed(edition.level, Gauge(difficulty=edition.difficulty, sentence=edition.sentence))
    # Inside both bands and still not ok: the draft found machine writing in it, which
    # the index does not keep by name. The draft's notes do.
    return said or "It measured inside its band and reads as machine-written."


@weekly_app.command("announce")
def weekly_announce(
    week: Annotated[str, typer.Argument(help="Which week, as 2026-w36.")],
    store: Annotated[
        Path | None, typer.Option("--store", help="Which database holds the subscribers.")
    ] = None,
) -> None:
    """Tell everybody who asked that a new issue is out.

    A separate verb from `publish` on purpose: the issue is out whether or not the mail
    went, and a mailout that died halfway is resumed by running this again. Nobody is
    sent the same issue twice, which is the property the whole thing is arranged around.
    """
    from .accounts import Store
    from .mail import from_environment
    from .serve import default_store
    from .weekly import index as weekly_index
    from .weekly.mailout import announce as send
    from .weekly.models import State

    issue = weekly_index.by_week(week)
    if issue is None or issue.state is not State.published:
        fail(TargumError(f"{week} is not published.", "Publish it first."))

    address = os.environ.get("TARGUM_PUBLIC_ADDRESS", "").strip()
    if not address:
        fail(
            TargumError(
                "No public address, so the links would point at this machine.",
                "Set TARGUM_PUBLIC_ADDRESS to where readers reach targum.",
            )
        )

    where = store or default_store()
    book = Store(where)
    report = send(book, from_environment(), issue, address)
    if report.stopped:
        fail(
            TargumError(
                f"The mailout stopped after {len(report.sent)}.",
                f"{report.stopped} Nobody left has been marked, so running this again "
                f"picks up where it stopped.",
            )
        )
    if report.nobody:
        # Named with the database it looked in, because which database is the whole of
        # the confusion (targum-internal#346): the weekly is written on a laptop and the
        # people who asked for it signed up on the box, so a run here can publish an
        # issue, ship it, and tell nobody without anything going wrong.
        console.print(f"[yellow]{report}[/yellow] [dim]{where}[/dim]")
        console.print(
            "[dim]The issue is out; nobody was told. Subscribers live where readers "
            "signed up.[/dim]"
        )
    else:
        console.print(f"[green]{report}[/green]")
    for who, why in report.failed:
        console.print(f"[yellow]{who}[/yellow] [dim]{why}[/dim]")


@weekly_app.command("sources")
def weekly_sources() -> None:
    """List the feeds an issue is gathered from, and what may be done with each."""
    try:
        import targum.weekly.sources as sources_module
    except ImportError as exc:  # pragma: no cover - depends on the checkout
        raise TargumError(*MISSING) from exc

    table = Table(box=None, pad_edge=False)
    table.add_column("source")
    table.add_column("may be")
    table.add_column("sections")
    for source in sources_module.SOURCES:
        licensed = source.tier is sources_module.Tier.open
        table.add_row(
            source.key,
            f"[green]quoted — {source.licence}[/green]"
            if licensed
            else "[dim]read for facts[/dim]",
            source.section.value,
        )
    console.print(table)
    console.print(
        "[dim]A facts-only source is read at its feed and at no other address: its "
        "headline and a hook go in, original Hebrew comes out.[/dim]"
    )


@models_app.command("list")
def models_list() -> None:
    """Show downloaded language models."""
    from .align import embedding
    from .vocalize import dicta as menaked

    for name in embedding.downloaded_models():
        console.print(f"  {name}  [dim]{embedding.model_size(name) / 1_000_000:.0f} MB[/dim]")
    if menaked.downloaded():
        console.print(f"  {menaked.MODEL}  [dim]{menaked.size() / 1_000_000:.0f} MB[/dim]")

    languages = segment_module.downloaded_languages()
    if not languages and not embedding.downloaded_models() and not menaked.downloaded():
        console.print("[dim]No language models downloaded yet.[/dim]")
        console.print("[dim]They download on first use, or run: targum models fetch he[/dim]")
        return
    for language in languages:
        size = sum(f.stat().st_size for f in (model_dir() / language).rglob("*") if f.is_file())
        console.print(f"  {language}  [dim]{size / 1_000_000:.0f} MB[/dim]")
    console.print(f"[dim]{model_dir()}[/dim]")


@models_app.command("fetch")
def models_fetch(
    language: Annotated[str, typer.Argument(help="A language tag, such as he or ru.")],
    into: Annotated[
        str,
        typer.Option(
            "--language",
            help="With 'flores200': the language to keep beside the English (yi, he, fr, ru).",
        ),
    ] = "yi",
) -> None:
    """Download a language model ahead of time. Use 'embeddings' for the aligner,
    'scripture' for the hand-tagged Hebrew Bible, 'menaked' for DICTA's vowel points on
    their own, 'openrussian' for the Russian dictionary tables, 'morphalou' for the French
    lexicon a word's pronunciation is looked up in, 'gold' for the treebanks
    the annotator is scored against, 'flores' for the FLORES+ sentences the chat's recast
    is scored against, 'ntrex' for the news sentences beside them, 'flores200' for the
    archived FLORES-200 (the only one with Yiddish; not FLORES+), or 'heq' for the
    questions its answers about a text are scored against."""
    from .align import embedding

    if language in {"menaked", "nikkud", "vowels", "pointing"}:
        _fetch_menaked()
        return

    if language in {"openrussian", "russian-dictionary"}:
        from .annotate import openrussian

        if openrussian.available():
            console.print("[dim]OpenRussian's tables are already downloaded.[/dim]")
            return
        console.print(
            f"[dim]Fetching {openrussian.CREDIT}'s tables, {openrussian.LICENCE}. Looked up "
            f"for a card, never trained on, never shipped as a list.[/dim]"
        )
        try:
            got = openrussian.fetch(notify=lambda message: console.print(f"[dim]  {message}[/dim]"))
        except TargumError as error:
            fail(error)
        console.print(
            f"[green]Downloaded[/green] {got} tables · {openrussian.CREDIT} · {openrussian.LICENCE}"
        )
        return

    if language in {"morphalou", "french-pronunciation"}:
        from .annotate import morphalou

        if morphalou.available():
            console.print("[dim]Morphalou is already downloaded.[/dim]")
            return
        console.print(
            f"[dim]Fetching {morphalou.CREDIT}, {morphalou.LICENCE}, about 38 MB. Looked up "
            f"for how a French word is said, never trained on, never committed.[/dim]"
        )
        try:
            got = morphalou.fetch(notify=lambda message: console.print(f"[dim]  {message}[/dim]"))
        except TargumError as error:
            fail(error)
        console.print(
            f"[green]Downloaded[/green] {got / 1_000_000:.0f} MB · {morphalou.CREDIT} · "
            f"{morphalou.LICENCE}"
        )
        return

    if language in {"scripture", "tanakh", "oshb"}:
        # The brief glosses came later than the books (targum-internal#510), so a box
        # with every book still fetches them: `fetch` skips what is already on disk.
        from .annotate import klein, oshb

        # A table chosen the old way is written again from its raw answers (`klein.current`).
        if oshb.available() and klein.current(oshb.root()):
            console.print("[dim]The Hebrew Bible morphology is already downloaded.[/dim]")
            return
        console.print(
            f"[dim]Fetching the Hebrew Bible morphology from the "
            f"{oshb.CREDIT}, {oshb.LICENCE}. Thirty-nine books and a lexicon, and brief "
            f"glosses from {klein.CREDIT}, {klein.LICENCE}, via Sefaria…[/dim]"
        )
        try:
            got = oshb.fetch(notify=lambda message: console.print(f"[dim]  {message}[/dim]"))
        except TargumError as error:
            fail(error)
        console.print(f"[green]Downloaded[/green] {got} books · {oshb.CREDIT} · {oshb.LICENCE}")
        return

    if language in {"gold", "iahlt", "treebanks"}:
        from .annotate import gold

        if gold.available():
            console.print("[dim]The gold treebanks are already downloaded.[/dim]")
            return
        console.print(
            f"[dim]Fetching the IAHLT treebanks, {gold.LICENCE}. For scoring the annotator "
            f"only: nothing here is trained on or shipped.[/dim]"
        )
        try:
            got = gold.fetch(notify=lambda message: console.print(f"[dim]  {message}[/dim]"))
        except TargumError as error:
            fail(error)
        console.print(f"[green]Downloaded[/green] {got} files · {gold.CREDIT} · {gold.LICENCE}")
        return

    if language in {"flores", "flores+", "floresplus"}:
        from .chat import flores

        if flores.available():
            console.print("[dim]FLORES+ is already downloaded.[/dim]")
            return
        console.print(
            f"[dim]Fetching FLORES+ ({flores.DEFAULT_SPLIT}), {flores.LICENCE}. For scoring "
            f"the chat's recast only: nothing here is trained on or shipped. Gated: the "
            f"token in {flores.TOKEN_VARIABLES[0]} is sent.[/dim]"
        )
        try:
            got = flores.fetch(notify=lambda message: console.print(f"[dim]  {message}[/dim]"))
        except TargumError as error:
            fail(error)
        console.print(f"[green]Downloaded[/green] {got} files · {flores.CREDIT} · {flores.LICENCE}")
        return

    if language in {"flores200", "flores-200"}:
        from .chat import flores200

        # Before `available`, so a language the module does not carry is refused by name
        # rather than reported as not downloaded.
        if into not in flores200.FILES:
            fail(
                TargumError(
                    f"FLORES-200 is not carried here for {into}.",
                    f"This module knows {', '.join(sorted(flores200.FILES))}.",
                )
            )
        if flores200.available(into):
            console.print(f"[dim]FLORES-200 ({into}) is already downloaded.[/dim]")
            return
        console.print(
            f"[dim]Fetching FLORES-200 ({flores200.DEFAULT_SPLIT}, {into}), "
            f"{flores200.LICENCE}. Not FLORES+: a number taken here files under flores-200. "
            f"For scoring the chat's recast only: nothing here is trained on or shipped.[/dim]"
        )
        try:
            got = flores200.fetch(
                [into], notify=lambda message: console.print(f"[dim]  {message}[/dim]")
            )
        except TargumError as error:
            fail(error)
        console.print(
            f"[green]Downloaded[/green] {got} files · {flores200.CREDIT} · {flores200.LICENCE}"
        )
        return

    if language in {"ntrex", "ntrex-128"}:
        from .chat import ntrex

        if ntrex.complete():
            console.print("[dim]NTREX-128 is already downloaded.[/dim]")
            return
        console.print(
            f"[dim]Fetching NTREX-128, {ntrex.LICENCE}. For scoring the chat's recast only: "
            f"nothing here is trained on or shipped.[/dim]"
        )
        try:
            got = ntrex.fetch(notify=lambda message: console.print(f"[dim]  {message}[/dim]"))
        except TargumError as error:
            fail(error)
        console.print(f"[green]Downloaded[/green] {got} files · {ntrex.CREDIT} · {ntrex.LICENCE}")
        return

    if language in {"heq", "questions"}:
        from .chat import heq

        if heq.available(heq.SPLITS):
            console.print("[dim]HeQ is already downloaded.[/dim]")
            return
        console.print(
            f"[dim]Fetching HeQ, {heq.LICENCE}. For scoring the chat's answers about a "
            f"text only: nothing here is trained on or shipped.[/dim]"
        )
        try:
            got = heq.fetch(notify=lambda message: console.print(f"[dim]  {message}[/dim]"))
        except TargumError as error:
            fail(error)
        console.print(f"[green]Downloaded[/green] {got} files · {heq.CREDIT} · {heq.LICENCE}")
        return

    if language in {"embeddings", "align", "aligner"}:
        if embedding.is_downloaded():
            console.print("[dim]The embedding model is already downloaded.[/dim]")
            return
        console.print(f"[dim]Fetching {embedding.DEFAULT_MODEL}, about 1.9 GB…[/dim]")
        try:
            embedding.fetch()
        except TargumError as error:
            fail(error)
        console.print(f"[green]Downloaded[/green] {embedding.DEFAULT_MODEL}")
        return

    code = segment_module.stanza_code(language)
    from .annotate.lemma import PROCESSORS, StanzaLemmatizer

    # Russian's words are read here where the `russian` extra is installed
    # (annotate/russian.py): spaCy's model arrives with the extra, and Stanza's Russian
    # lemmatizer, 4 MB, is the one file fetched. Nothing else of Stanza's for Russian.
    if code == "ru":
        from .annotate import russian

        if not russian.available():
            fail(
                TargumError(
                    "Russian words are read by the model on this machine.",
                    "Install targum with the russian extra to read them here.",
                )
            )
        if russian.is_fetched():
            console.print("[dim]The Russian lemmatizer is already downloaded.[/dim]")
            return
        try:
            russian.fetch()
        except TargumError as error:
            fail(error)
        console.print(
            f"[green]Downloaded[/green] Stanza's Russian lemmatizer, {russian.LEMMA_PACKAGE}"
        )
        return

    # Hebrew's words come from DICTA rather than from Stanza (targum-internal#116), and
    # the point of fetching ahead is that a build reaches for nothing — so the weights
    # come down here, where a box is asking for them, and not in the middle of a job.
    # Nothing of Stanza's is fetched for Hebrew: its sentences are drawn by rule since
    # targum-internal#146, so no Hebrew model of Stanza's is ever loaded.
    if code == "he":
        from .annotate.dicta import MODEL, DictaLemmatizer

        try:
            DictaLemmatizer().model()
        except Exception as error:  # noqa: BLE001 — the loader raises whatever it likes
            fail(TargumError(f"Could not download {MODEL}.", str(error)))
        console.print(f"[green]Downloaded[/green] {MODEL}")
        # And the vowel points, which are DICTA's too since targum-internal#148: a box
        # asked to fetch Hebrew ahead of a job should not point its first modern text
        # with Nakdimon because nobody said the second word.
        _fetch_menaked()
        return

    # Only the build `AUDITED` names for the language, which today is no language at all:
    # the refusal says why, and nothing is fetched.
    try:
        packages = StanzaLemmatizer().packages(code)
    except TargumError as error:
        fail(error)
    if segment_module.has_processors(code, PROCESSORS, packages):
        console.print(f"[dim]{code} is already downloaded.[/dim]")
        return
    try:
        segment_module.download(code, processors=PROCESSORS, packages=packages)
    except TargumError as error:
        fail(error)
    console.print(f"[green]Downloaded[/green] {code}")


def _fetch_menaked() -> None:
    """DICTA's menaked, 1.2 GB, CC BY 4.0. Fetched here and never inside a build."""
    from .vocalize import dicta as menaked

    if menaked.downloaded():
        console.print(f"[dim]{menaked.MODEL} is already downloaded.[/dim]")
        return
    try:
        got = menaked.fetch(notify=lambda message: console.print(f"[dim]  {message}[/dim]"))
    except TargumError as error:
        fail(error)
    console.print(
        f"[green]Downloaded[/green] {menaked.MODEL} · {got / 1_000_000_000:.1f} GB · "
        f"{menaked.CREDIT} · {menaked.LICENCE}"
    )


@models_app.command("remove")
def models_remove(language: Annotated[str, typer.Argument()]) -> None:
    """Delete a downloaded language model."""
    code = segment_module.stanza_code(language)
    if segment_module.remove(code):
        console.print(f"[green]Removed[/green] {code}")
    else:
        console.print(f"[dim]{code} was not downloaded.[/dim]")


@cache_app.command("clear")
def cache_clear(
    force: Annotated[
        bool, typer.Option("--force", help="Clear it anyway on a hosted box.")
    ] = False,
) -> None:
    """Drop cached translations. Language models are kept.

    On a machine one person runs, this frees disk and costs them a rebuild. On a hosted
    box it is a command that deletes money: the cache is what makes a public text free
    for the second reader and every reader after, so clearing it means every one of them
    buys the same translations again. Hosted, it asks first.
    """
    hosted = os.environ.get("TARGUM_REQUIRE_ACCOUNT", "").strip().lower() in {"1", "true", "yes"}
    if hosted and not force:
        fail(
            TargumError(
                "This is a hosted box, and the cache is paid work.",
                "Everyone who has read a public text would pay for it again. "
                "Take a backup first, then `targum cache clear --force`.",
            )
        )
    removed = Cache().clear()
    console.print(f"[green]Cleared[/green] {removed} cached items [dim]{cache_dir()}[/dim]")


@cache_app.command("ledger-texts")
def cache_ledger_texts(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where the built targums are. Default: ./targum-out"),
    ] = None,
) -> None:
    """Record every built text, with its licence and its two export bits, in the corpus
    ledger's `texts` table (targum-internal#162).

    Reads the built folders and writes only the file `TARGUM_LEDGER` names; nothing is
    fetched or spent and no reader changes. A text only a reader's home holds is a
    private import and exports nowhere. Run again, it adds only what changed.
    """
    from . import ledger as ledger_module

    file = ledger_module.path()
    if file is None:
        fail(
            TargumError(
                "The corpus ledger is off.",
                "Set TARGUM_LEDGER to the file it should write, then run this again.",
            )
        )
    root = out or Path.cwd() / "targum-out"
    book = ledger_module.Ledger(file)
    recorded, unchanged = ledger_module.backfill_texts(book, root)
    console.print(
        f"[green]Recorded[/green] {recorded} texts, {unchanged} unchanged [dim]{file}[/dim]"
    )


@cache_app.command("ledger-translations")
def cache_ledger_translations(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where the built targums are. Default: ./targum-out"),
    ] = None,
) -> None:
    """Record every built text's translations, and their aligned pairs, in the corpus
    ledger (targum-internal#162).

    Read from each folder's `translations/*.json`, which is work already paid for:
    nothing is translated, fetched or spent, and no reader changes. Run
    `targum cache ledger-texts` first, or every translation reads as exporting nowhere
    until its text has a row. Run again, it adds only what changed.
    """
    from . import ledger as ledger_module

    file = ledger_module.path()
    if file is None:
        fail(
            TargumError(
                "The corpus ledger is off.",
                "Set TARGUM_LEDGER to the file it should write, then run this again.",
            )
        )
    root = out or Path.cwd() / "targum-out"
    recorded, refused = ledger_module.backfill_translations(ledger_module.Ledger(file), root)
    console.print(
        f"[green]Recorded[/green] {recorded} translations, {refused} refused [dim]{file}[/dim]"
    )


@corpus_app.command("export")
def corpus_export(
    to: Annotated[Path, typer.Argument(help="An empty folder to write the dataset into.")],
    exportable: Annotated[
        bool, typer.Option("--exportable", help="The commercial export.")
    ] = False,
    research: Annotated[
        bool, typer.Option("--research", help="The research export, which also admits NC.")
    ] = False,
) -> None:
    """Write the corpus ledger as a dataset: one JSONL file per table and a datasheet
    (targum-internal#162).

    Exactly one of --exportable (public domain, CC0, CC BY, CC BY-SA, targum's own
    writing) or --research (those, plus CC BY-NC and CC BY-NC-SA). A reader's private
    import, a text with no licence and anything ND are in neither, and no account id
    is written. Reads the file `TARGUM_LEDGER` names; spends nothing.
    """
    from . import corpus_export as corpus_module
    from . import ledger as ledger_module

    if exportable == research:
        fail(
            TargumError(
                "Choose one export.",
                "Pass --exportable for the commercial one or --research for the research one.",
            )
        )
    file = ledger_module.path()
    if file is None:
        fail(
            TargumError(
                "The corpus ledger is off.",
                "Set TARGUM_LEDGER to the ledger file, then run this again.",
            )
        )
    try:
        sheet = corpus_module.export(file, to, "exportable" if exportable else "research")
    except ValueError as error:
        fail(TargumError("The export was not written.", str(error)))
    rows = ", ".join(f"{count} {table}" for table, count in sheet["rows"].items())
    console.print(f"[green]Wrote[/green] {rows} [dim]{to}[/dim]")


@corpus_app.command("agree")
def corpus_agree(
    document_hash: Annotated[str, typer.Argument(help="The text, by its document hash.")],
    first: Annotated[str, typer.Argument(help="One annotator, by name (e.g. dicta/3).")],
    second: Annotated[str, typer.Argument(help="The other annotator, by name.")],
    show: Annotated[int, typer.Option("--show", help="How many disagreements to list.")] = 20,
) -> None:
    """How far two annotators agree on one text, token by token (targum-internal#162,
    criterion 2): lemma, part of speech and features over the tokens both read at the
    same place, and the places they split differently. Reads the file `TARGUM_LEDGER`
    names; spends nothing."""
    from . import ledger as ledger_module

    file = ledger_module.path()
    if file is None:
        fail(
            TargumError(
                "The corpus ledger is off.",
                "Set TARGUM_LEDGER to the ledger file, then run this again.",
            )
        )
    if first == second:
        fail(TargumError("That is one annotator twice.", "Name two different annotators."))
    said = ledger_module.Ledger(file).agreement(document_hash, first, second)
    if said is None:
        fail(
            TargumError(
                "No two passes to compare.",
                f"The ledger holds no current pass of both {first} and {second} over that text.",
            )
        )
    shares = ", ".join(
        f"{name} {said.share(field):.1%} of {said.compared[field]}"
        for field, name in (("lemma", "lemma"), ("pos", "part of speech"), ("features", "features"))
    )
    console.print(
        f"{said.paired} tokens paired; {shares}; "
        f"unpaired {said.unpaired[0]} ({first}) and {said.unpaired[1]} ({second})"
    )
    for one in said.disagreements[: max(0, show)]:
        console.print(
            f"  {one.segment}:{one.place} {one.form}  "
            f"{one.first_lemma}/{one.first_pos}/{one.first_features or '-'}  "
            f"{one.second_lemma}/{one.second_pos}/{one.second_features or '-'}",
            markup=False,
        )


def _tables_store() -> Store:
    """The language tables in the corpus ledger, or a failure saying the ledger is off."""
    from .tables import Store

    store = Store.from_env()
    if store is None:
        fail(
            TargumError(
                "The corpus ledger is off.",
                "Set TARGUM_LEDGER to the ledger file, then run this again.",
            )
        )
    return store


@tables_app.command("sweep")
def tables_sweep(
    library: Annotated[
        Path | None,
        typer.Option("--library", help="Where the built targums are. Default: ./targum-out"),
    ] = None,
    accounts: Annotated[
        Path | None,
        typer.Option(
            "--store",
            help="The account database, which says whose material may be pooled."
            " Without it nothing readers brought is counted.",
        ),
    ] = None,
) -> None:
    """Count every public text's words and phrases into the language tables
    (targum-internal#577), and pool what readers brought.

    Reads each built folder's `annotation.json`: no annotator runs and nothing is
    fetched or spent. Run again, it counts only what is new or was annotated under a new
    name since. A reader's home is never folded as a text of its own. Where
    `TARGUM_IMPORT_COUNTS=1` and `--store` names the account database, the homes of the
    readers who have not turned counting off are pooled, sorted by source into registers:
    counts only, a row only where ten readers' material holds it, made again from
    nothing every night (`tables.imports`). With the switch off, any pool is deleted.
    With `--store`, the discovery pool's public finds are counted too, as counts only,
    whatever the switch says (`tables.finds`).
    """
    from time import monotonic

    from .tables import imports as imports_module
    from .tables import no_models, sweep

    store = _tables_store()
    root = library or Path.cwd() / "targum-out"
    if not root.is_dir():
        fail(TargumError(f"There is no library at {root}.", "Pass --library DIR."))
    started = monotonic()
    # The box runs this nightly beside the service's DICTA (targum-internal#587): it must
    # never load a second model, whatever the fold comes to import.
    with no_models():
        result = sweep(root, store)
    took = monotonic() - started
    console.print(
        f"[green]Counted[/green] {result.folded} texts, {result.unchanged} unchanged,"
        f" {result.private} in readers' homes left out, {result.unreadable} unreadable"
        f" [dim]{took:.0f} s, {store.file}[/dim]"
    )
    for register, texts in sorted(result.by_register.items()):
        console.print(f"  {register}: {texts}")
    if accounts is not None:
        from .accounts import Store as FindStore
        from .tables import finds as finds_module

        # Public finds count whatever the imports switch says: they are web material
        # targum found itself, never a reader's (design.md §12, 2026-11-01).
        find_store = FindStore(accounts)
        with no_models():
            found = finds_module.fold_finds(
                store,
                finds_module.public_finds(find_store, news=imports_module.news_hosts(find_store)),
            )
        console.print(
            f"[green]Counted[/green] {found.counted} finds, {found.held} already counted,"
            f" {found.in_feeds} in the news counts, {found.retired} retired"
        )
        for register, n in sorted(found.by_register.items()):
            console.print(f"  {register}: {n}")
    if not imports_module.on():
        if store.clear_pool():
            console.print("[yellow]Deleted[/yellow] the imports pool: counting is off.")
        return
    if accounts is None:
        console.print("[yellow]Pooled nothing[/yellow]: pass --store to say whose material counts.")
        return
    from .accounts import Store as AccountStore
    from .backoffice import operators_from_env

    account_store = AccountStore(accounts)
    readers = account_store.counted_readers(operators_from_env())
    news = imports_module.news_hosts(account_store)
    with no_models():
        pooled = imports_module.pool(root, store, readers, news=news)
    rows = ", ".join(f"{n} {table}" for table, n in pooled.rows.items())
    console.print(
        f"[green]Pooled[/green] {pooled.texts} texts from {pooled.readers} readers,"
        f" {pooled.left_out} left out: {rows}"
        f" [dim]{pooled.model_written} model-written, {pooled.withheld} withheld (unknown kind),"
        f" {pooled.unreadable} unreadable[/dim]"
    )
    for register, texts in sorted(pooled.by_register.items()):
        console.print(f"  {register}: {texts}")


@tables_app.command("pool")
def tables_pool(
    library: Annotated[
        Path | None,
        typer.Option("--library", help="Where the built targums are. Default: ./targum-out"),
    ] = None,
    accounts: Annotated[
        Path,
        typer.Option("--store", help="The account database, read-only: whose record counts."),
    ] = Path("targum.db"),
    notice: Annotated[
        str,
        typer.Option(
            "--notice",
            help="Where the running service serves the privacy notice. The pool refuses"
            " unless that page carries clause 3.7's sentence for it.",
        ),
    ] = "http://127.0.0.1:8420/privacy",
) -> None:
    """Pool how hard each word is found at each level, across readers
    (targum-internal#586): lookups, marks known and words passed over, per dictionary
    form and rung, from the record of use of every reader but the operator's, over public
    texts whose licence lets them leave. No reader, document or text in any row, a number
    used only past ten readers, and made afresh each night with last night's deleted.

    Refuses, and deletes any pool there is, unless the privacy notice the service serves
    carries the sentence clause 3.7 has for it (`tables.difficulty.CLAUSE`): the pool
    cannot run before the clause is live, nor once it is gone.
    """
    from contextlib import closing
    from time import monotonic

    from .accounts import Store as AccountStore
    from .backoffice import operators_from_env
    from .tables import difficulty, no_models

    store = _tables_store()
    page = difficulty.fetch_notice(notice)
    if page is None or not difficulty.notice_carries_clause(page):
        gone = difficulty.clear(store)
        fail(
            TargumError(
                "The privacy notice does not carry clause 3.7's sentence for this pool.",
                f"Nothing was pooled{', and the last pool was deleted' if gone else ''}."
                f" Read {notice}: it must be served and carry the sentence first.",
            )
        )
    root = library or Path.cwd() / "targum-out"
    if not root.is_dir():
        fail(TargumError(f"There is no library at {root}.", "Pass --library DIR."))
    if not accounts.is_file():
        fail(TargumError(f"There is no account database at {accounts}.", "Pass --store FILE."))
    readers = AccountStore(accounts).pooled_readers(operators_from_env())
    started = monotonic()
    with no_models(), closing(difficulty.read_only(accounts)) as db:
        result = difficulty.pool(root, store, db, readers)
    took = monotonic() - started
    console.print(
        f"[green]Pooled[/green] {result.cells} cells from {result.readers} readers over"
        f" {result.documents} texts, {result.under_floor} under the floor,"
        f" {result.withheld} events about texts not counted [dim]{took:.0f} s[/dim]"
    )


#: The box's corpus ledger, where `targum tables push` imports the laptop's rows.
BOX_LEDGER = "/var/lib/targum/corpus.db"

#: The box's account database, where the pushed fixes go (targum-internal#585).
BOX_STORE = "/var/lib/targum/targum.db"


@tables_app.command("export")
def tables_export(
    out: Annotated[
        Path | None, typer.Option("--out", help="Write here. Default: standard output.")
    ] = None,
    origin: Annotated[str, typer.Option("--origin", help="Whose rows: laptop or box.")] = "laptop",
    accounts: Annotated[
        Path | None,
        typer.Option("--store", help="Also the fixes in this account database (#585)."),
    ] = None,
) -> None:
    """Write the language tables' rows one machine made as JSON lines
    (targum-internal#587): what `targum tables push` carries to the box.

    Lemmas and counts only: no sentence and no reader is in any row. With `--store`, the
    corrections ledger's fixes by the author, an editor or a model follow
    (targum-internal#585); a reader's never do.
    """
    import itertools

    store = _tables_store()
    lines: Iterable[str] = store.export(origin)
    if accounts is not None:
        lines = itertools.chain(lines, _fix_lines(accounts))
    if out is None:
        for line in lines:
            sys.stdout.write(line + "\n")
        return
    written = 0
    with out.open("w", encoding="utf-8") as handle:
        for line in lines:
            handle.write(line + "\n")
            written += 1
    console.print(f"[green]Wrote[/green] {written} lines to {out}")


def _fix_lines(accounts: Path) -> Iterator[str]:
    """The corrections ledger's lines for a push, from an account database."""
    from .accounts import Store as AccountStore
    from .tables import fixes

    if accounts.is_file():
        yield from fixes.export(AccountStore(accounts))


@tables_app.command("import")
def tables_import(
    file: Annotated[Path, typer.Argument(help="JSON lines from `tables export`, or - for stdin.")],
    ledger: Annotated[
        Path | None,
        typer.Option("--ledger", help="The corpus ledger to import into. Default: TARGUM_LEDGER"),
    ] = None,
    accounts: Annotated[
        Path | None,
        typer.Option("--store", help="The account database the fixes go into (#585)."),
    ] = None,
) -> None:
    """Take the laptop's language-table rows into this machine's ledger
    (targum-internal#587), and its fixes into the account database (#585).

    Run twice, it changes nothing: a row already here is left as it is. On the box, run
    it as targum, never as root: a root-owned ledger fails every write after it.
    """
    from .tables import Store, fixes, no_models

    store = Store(ledger) if ledger is not None else _tables_store()
    held: list[str] = []

    def tables_only(lines: Iterable[str]) -> Iterator[str]:
        for line in lines:
            if fixes.is_fix_line(line):
                held.append(line)
            else:
                yield line

    with no_models():
        if str(file) == "-":
            result = store.import_rows(tables_only(sys.stdin))
        else:
            if not file.is_file():
                fail(TargumError(f"There is no file at {file}."))
            with file.open(encoding="utf-8") as handle:
                result = store.import_rows(tables_only(handle))
    console.print(
        f"[green]Imported[/green] {result.added} contributions, {result.history} as history,"
        f" {result.unchanged} already here, {result.refused} refused [dim]{store.file}[/dim]"
    )
    refused = result.refused
    if held:
        if accounts is None:
            console.print(f"[yellow]Left[/yellow] {len(held)} fixes: pass --store to keep them.")
            refused += len(held)
        else:
            from .accounts import Store as AccountStore

            took = fixes.take(AccountStore(accounts), held)
            console.print(
                f"[green]Kept[/green] {took.added} fixes, {took.unchanged} already here,"
                f" {took.refused} refused [dim]{accounts}[/dim]"
            )
            refused += took.refused
    if refused:
        raise typer.Exit(1)


@tables_app.command("push")
def tables_push(
    host: Annotated[
        str, typer.Option("--host", envvar="TARGUM_HOST", help="Where the box is.")
    ] = "root@targum.page",
    accounts: Annotated[
        Path | None,
        typer.Option("--store", help="The account database whose fixes go. Default: the laptop's."),
    ] = None,
    register: Annotated[
        str | None,
        typer.Option(
            "--register",
            help="Carry one register's rows alone, e.g. ru:conversation, and no fixes.",
        ),
    ] = None,
) -> None:
    """Carry the laptop's language-table rows to the box (targum-internal#587), and the
    fixes its corrections ledger holds by the author, an editor or a model (#585).

    Exports every row this laptop wrote and imports it there over SSH as the targum user,
    never as root. Safe to run again: the box keeps what it already holds. `--register`
    carries one register's rows and nothing else, so a corpus counted for one list moves
    no other list (targum-internal#752).
    """
    import tempfile

    from .serve import default_store

    store = _tables_store()
    if store.origin() != "laptop":
        fail(TargumError("This ledger is the box's own.", "Run push from the laptop."))
    remote = f"sudo -u targum /usr/local/bin/targum tables import --ledger {BOX_LEDGER}"
    with tempfile.TemporaryFile("w+", encoding="utf-8") as handle:
        written = 0
        for line in store.export("laptop", register):
            handle.write(line + "\n")
            written += 1
        carried = 0
        for line in [] if register else _fix_lines(accounts or default_store()):
            handle.write(line + "\n")
            carried += 1
        if not written and not carried:
            where = f" in {register}" if register else ""
            console.print(f"Nothing to push: this laptop has written no rows{where}.")
            return
        # Named only when there are fixes, so a push with none still lands on a box that
        # has not been deployed since the ledger began.
        if carried:
            remote += f" --store {BOX_STORE}"
        handle.seek(0)
        done = subprocess.run(["ssh", "-C", host, remote + " -"], stdin=handle, check=False)
    if done.returncode != 0:
        fail(TargumError(f"The import on {host} failed ({done.returncode}).", "See above."))
    console.print(f"[green]Pushed[/green] {written} contributions and {carried} fixes to {host}")


@tables_app.command("fixes")
def tables_fixes(
    by: Annotated[
        list[str] | None,
        typer.Option("--by", help="kind, tool, stage, who or run; repeatable. Default: kind."),
    ] = None,
    top: Annotated[
        int, typer.Option("--recurring", help="Also the fixes made in the most places.")
    ] = 0,
    gold: Annotated[
        bool,
        typer.Option(
            "--gold", help="Export the eval set: the author's hand and what was accepted."
        ),
    ] = False,
    stage: Annotated[str, typer.Option("--stage", help="Only this stage, with --gold.")] = "",
    out: Annotated[
        Path | None, typer.Option("--out", help="Where --gold writes. Default: standard output.")
    ] = None,
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """The corrections ledger (targum-internal#585): how many fixes each kind of mistake
    and each tool holds, and how many of them recur in more than one place.

    `--gold` writes the eval set as JSON lines instead: every fix by the author's own
    hand and every fix a person accepted. A model's fix is counted here and is not gold
    until somebody accepts it. Reads the account database; runs no model.
    """
    from .accounts import Store
    from .serve import default_store
    from .tables import fixes

    keeping = Store(store or default_store())
    if gold:
        rows = fixes.gold(keeping, stage)
        lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows]
        if out is None:
            for line in lines:
                sys.stdout.write(line + "\n")
            return
        out.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
        console.print(f"[green]Wrote[/green] {len(rows)} gold fixes to {out}")
        return
    try:
        groups = fixes.recurrence(keeping, by or ["kind"])
    except ValueError as error:
        fail(TargumError(str(error)))
    if not groups:
        console.print("[dim]No fixes kept yet.[/dim]")
        return
    columns = list(dict.fromkeys(by or ["kind"]))
    for row in groups:
        named = "  ".join(str(row[c]) or "-" for c in columns)
        console.print(
            f"{row['fixes']:>7} fixes  {row['units']:>6} places"
            f"  {row['recurring']:>5} recur  {named}"
        )
    if top:
        console.print()
        for one in fixes.recurring(keeping, top):
            console.print(
                f"{one['units']:>5}x  {one['stage']} {one['kind'] or '-'}  "
                f"{one['before']!r} -> {one['after']!r} [dim]{one['tools'] or ''}[/dim]"
            )


@tables_app.command("pronunciation")
def tables_pronunciation(
    out: Annotated[
        Path | None,
        typer.Option(
            "--out",
            help="The tables directory. Default: TARGUM_TABLES_DIR, /var/lib/targum/tables on"
            " the box, ~/.targum/tables elsewhere. Never inside the repository.",
        ),
    ] = None,
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """Write the pronunciation dictionary the speech hints read (targum-internal#584):
    each pointed word a settled fix spoke of, and what to say about it, over what the
    pronouncer observed past its floor.

    A fix counts once the author or an editor made it, or a person accepted it; an ASR
    flag still proposed does not. Reads the account database and, where the ledger is
    on, the language tables; writes pronunciation.json; runs no model.
    """
    from .accounts import Store
    from .serve import default_store
    from .tables import Store as TablesStore
    from .tables import pronunciation, yardstick

    made = pronunciation.build(
        Store(store or default_store()), pronunciation.observations(TablesStore.from_env())
    )
    try:
        file = pronunciation.write(made.lexicon, out or yardstick.directory())
    except ValueError as error:
        fail(TargumError(str(error), "Write it to the tables directory instead."))
    console.print(
        f"[green]Wrote[/green] {len(made.lexicon['forms'])} forms to {file}:"
        f" {made.corrections} from fixes, {made.observations} observed"
    )
    if made.unplaced:
        console.print(f"[dim]{made.unplaced} fixes name no word of their line; left out.[/dim]")
    if made.unsettled:
        console.print(f"[dim]{made.unsettled} fixes wait for a person to settle them.[/dim]")


@tables_app.command("top")
def tables_top(
    register: Annotated[str, typer.Option("--register", help="news, bible, literature…")],
    phrases: Annotated[
        bool, typer.Option("--phrases", help="Runs of two and three lemmas, not words.")
    ] = False,
    roots: Annotated[bool, typer.Option("--roots", help="Verb roots, not words.")] = False,
    raw: Annotated[
        bool, typer.Option("--raw", help="Keep function words, names and numbers.")
    ] = False,
    limit: Annotated[int, typer.Option("--limit", help="How many rows.")] = 50,
) -> None:
    """The commonest words, phrases or verb roots in one register now
    (targum-internal#577).

    Function words, names and numbers are counted but left out here unless --raw.
    """
    from .tables.words import PHRASES, ROOTS, WORDS

    store = _tables_store()
    table = ROOTS if roots else PHRASES if phrases else WORDS
    rows = store.top(table, register, limit=limit, weighed=not raw)
    if not rows:
        known = ", ".join(store.registers(table)) or "none yet"
        console.print(f"Nothing counted under {register}. Registers counted: {known}.")
        return
    total = store.total(table, register)
    for key, n in rows:
        console.print(f"{n:>9}  {n / total:6.2%}  {key}")


@tables_app.command("readings")
def tables_readings(
    spelling: Annotated[str, typer.Argument(help="A word as written, with or without vowels.")],
    register: Annotated[
        str | None,
        typer.Option("--register", help="news, bible, literature… Default: every register."),
    ] = None,
) -> None:
    """Which pointed reading, and which meaning's form, one spelling takes, with the
    share of each (targum-internal#583). Reads the tables; runs no model.
    """
    from .tables import readings

    found = readings(spelling, register, _tables_store())
    where = register or "every register"
    if not found.total and not found.unaligned:
        console.print(f"{found.spelling} is not counted in {where}.")
        return
    console.print(f"{found.spelling} in {where}: {found.total} read")
    for one in found.choices:
        console.print(f"{one.n:>9}  {one.share:6.2%}  {one.pointed}  {one.glossed_as}")
    if found.unaligned:
        console.print(f"[dim]{found.unaligned} could not be aligned and are not shared out.[/dim]")


@tables_app.command("snapshot")
def tables_snapshot(
    out: Annotated[
        Path | None,
        typer.Option(
            "--out",
            help="The tables directory. Default: TARGUM_TABLES_DIR, /var/lib/targum/tables on"
            " the box, ~/.targum/tables elsewhere.",
        ),
    ] = None,
    force: Annotated[
        bool, typer.Option("--force", help="Write a new version now, whatever the month.")
    ] = False,
) -> None:
    """Write each yardstick a reader's card is measured against (targum-internal#579):
    the commonest 20,000 content lemmas of conversation, news, literature and the Bible,
    each with its share of the list's running words, and Russian's and French's
    conversation and news where their counts hold enough (targum-internal#752).

    Once a month: a register's list stands until the month turns, so a reader's figure
    moves only when they learn a word. A register with no list yet gets one as soon as it
    holds enough words. Reads the tables and writes files; runs no model.
    """
    from .tables import no_models
    from .tables import yardstick as yardstick_module

    store = _tables_store()
    folder = out or yardstick_module.directory()
    with no_models():
        done = yardstick_module.write_all(store, folder, force=force)
    for one in done:
        if one.outcome == "short":
            console.print(
                f"  {one.register}: not yet, under {yardstick_module.FLOOR:,} words counted"
            )
        elif one.outcome == "written":
            console.print(
                f"  {one.register}: [green]wrote[/green] v{one.version}"
                f" ({one.tokens:,} words) [dim]{one.file}[/dim]"
            )
        elif one.outcome == "kept":
            console.print(
                f"  {one.register}: v{one.version} kept, this ledger lacks a source it was"
                " made from; push its counts, or --force"
            )
        else:
            console.print(f"  {one.register}: v{one.version} {one.outcome}")


@tables_app.command("news")
def tables_news() -> None:
    """Say what tonight's news count would take (targum-internal#582): the items the
    followed Hebrew and Russian news feeds carry now, which are new, and how many words,
    a line a language, each under its own night's caps (targum-internal#637).

    Pulls each feed once, as the server does every few minutes, and fetches no page.
    Counts nothing and runs no model: the box counts at night inside the service, with
    the DICTA it already holds, and this only reads.
    """
    from .chat import sources as sources_module
    from .chat import tools as tools_module
    from .tables import news as news_module
    from .tables import no_models
    from .tables import yardstick as yardstick_module
    from .tables.registers import NEWS, in_language
    from .tables.words import WORDS

    store = _tables_store()
    with no_models():
        publishers = sources_module.load()
        urls = [one.feed for one in publishers if one.feed and one.kind in news_module.KINDS]
        pulled = tools_module.FEEDS.pull(urls, 60.0)
        kept = {url: items for url, items in pulled.items() if items}
        items = news_module.feed_items(kept, publishers)
        done = store.current_units(WORDS, (item.unit for item in items))
        fresh = [item for item in items if item.unit not in done]
        nights = news_module.nights(
            fresh, words=news_module.NIGHT_WORDS, most=news_module.NIGHT_ITEMS
        )
        by_outlet: dict[str, list[int]] = {}
        for item in items:
            row = by_outlet.setdefault(item.outlet, [0, 0, 0, 0])
            row[0] += 1
            row[1] += item.words
            if item.unit not in done:
                row[2] += 1
                row[3] += item.words
        # Each language has its own night and its own register (targum-internal#637).
        languages = list(dict.fromkeys([*news_module.LANGUAGES[:1], *nights]))
        held: dict[str, tuple[int, int]] = {}
        for language in languages:
            register = in_language(NEWS, language)
            content = sum(n for _, n in store.top(WORDS, register, limit=10**6))
            held[language] = (store.total(WORDS, register), content)
    console.print(f"{'outlet':<16}{'items':>7}{'words':>8}{'new':>6}{'new words':>11}")
    for outlet, (n, w, new, new_words) in sorted(by_outlet.items()):
        console.print(f"{outlet:<16}{n:>7}{w:>8}{new:>6}{new_words:>11}")
    for language in languages:
        night = nights.get(language, [])
        waiting = sum(1 for item in fresh if item.language == language)
        total, content = held[language]
        console.print(
            f"{language}: tonight would count {len(night)} of {waiting} new items,"
            f" {sum(item.words for item in night):,} words"
            f" (caps: {news_module.NIGHT_ITEMS} items, {news_module.NIGHT_WORDS:,} words)."
            f" News holds {total:,} words now, {content:,} of them content words;"
            f" its first list needs {yardstick_module.FLOOR:,}."
        )


@tables_app.command("count-corpus")
def tables_count_corpus(
    file: Annotated[Path, typer.Argument(help="The corpus: one sentence a line, UTF-8.")],
    register: Annotated[str, typer.Option("--register", help="conversation, literature, bible.")],
    source: Annotated[
        str,
        typer.Option(
            "--source", help="The corpus's name on every row, e.g. opus-opensubtitles-v2024."
        ),
    ],
    licence: Annotated[str, typer.Option("--licence", help="The licence line on every row.")],
    tokens: Annotated[
        int | None, typer.Option("--tokens", help="Stop once this many words are counted.")
    ] = None,
    language: Annotated[
        str, typer.Option("--language", help="The corpus's language: he or ru.")
    ] = "he",
    chunk: Annotated[int, typer.Option("--chunk", help="Sentences to a chunk.")] = 10_000,
    min_free_gb: Annotated[
        float, typer.Option("--min-free-gb", help="Stop before a chunk with less disk free.")
    ] = 5.0,
) -> None:
    """Count an outside corpus into the language tables (targum-internal#580, #581).

    Annotates the file a chunk at a time with the annotator a build of that language uses
    (DICTA for Hebrew, the local Russian reader for Russian, never anything bought), and
    keeps lemmas and counts with the corpus's source and licence: no sentence is stored.
    Russian is filed under `ru:<register>` (targum-internal#752). A chunk is the
    checkpoint, so a run started again on the same file resumes. Delete the file once this
    is done; the counts are all that is kept.
    """
    import shutil
    from time import monotonic

    from .tables.corpus import LANGUAGES, REGISTERS, count_corpus
    from .tables.corpus import default_annotator as corpus_annotator
    from .tables.registers import in_language

    if register not in REGISTERS:
        fail(TargumError(f"An outside corpus is filed under {', '.join(REGISTERS)}."))
    language = language.split("-")[0].strip().lower()
    if language not in LANGUAGES:
        fail(
            TargumError(
                f"An outside corpus is counted in {', '.join(LANGUAGES)}, not {language}.",
                "Every other language's words are read by the model, and a count never spends.",
            )
        )
    annotator = corpus_annotator(language)
    if annotator is None:
        fail(
            TargumError(
                f"This machine has no free {language} reader.",
                "Install the russian extra; a count never falls back to the model.",
            )
        )
    if not file.is_file():
        fail(TargumError(f"There is no file at {file}."))
    store = _tables_store()

    def stop() -> str:
        free = shutil.disk_usage(store.file.parent).free / 1e9
        return f"{free:.1f} GB free, under {min_free_gb:g}" if free < min_free_gb else ""

    started = monotonic()
    with file.open(encoding="utf-8", errors="replace") as handle:
        result = count_corpus(
            handle,
            store,
            register=register,
            source=source,
            licence=licence,
            language=language,
            annotator=annotator,
            size=chunk,
            tokens=tokens,
            stop=stop,
            say=lambda line: console.print(f"[dim]{line}[/dim]"),
        )
    took = (monotonic() - started) / 60
    console.print(
        f"[green]Counted[/green] {result.tokens} words, {len(result.lemmas)} distinct lemmas,"
        f" {result.sentences} sentences: {result.counted} chunks now, {result.held} already"
        f" counted [dim]{took:.0f} min, {in_language(register, language)}, {store.file}[/dim]"
    )
    if result.stopped:
        console.print(f"Stopped early: {result.stopped}. Run it again to carry on.")


@topics_app.command("share")
def topics_share(
    person: Annotated[
        str,
        typer.Option("--person", help="A synthetic reader: beginner, oleh or news."),
    ],
    lexicon: Annotated[
        Path | None,
        typer.Option("--lexicon", help="A topics file. Default: ~/.targum/topics.json."),
    ] = None,
    registers: Annotated[
        str,
        typer.Option("--registers", help="The registers a lemma is weighed by, comma-separated."),
    ] = "news,conversation,literature",
) -> None:
    """Print one synthetic reader's share of each topic's words (targum-internal#605).

    An operator's check on the formula and the floors before any page draws a bar. The
    readers are made up from the language tables (`topics.SYNTHETIC`); no account is
    read. Each share is the frequency-weighted part of a topic's lemmas inside the
    yardstick's top 20k that the reader knows.
    """
    from . import topics

    if person not in topics.SYNTHETIC:
        fail(
            TargumError(
                f"No synthetic reader called {person}.",
                f"Try one of: {', '.join(topics.SYNTHETIC)}. Real readers are not read here.",
            )
        )
    held = topics.load(lexicon)
    if held is None:
        fail(TargumError("There is no topics file.", "Pass --lexicon FILE from a tagging run."))
    store = _tables_store()
    known = topics.synthetic_known(store, person)
    modern = topics.weights(store, [r.strip() for r in registers.split(",") if r.strip()])
    bible = topics.weights(store, (topics.BIBLE,))
    console.print(f"{topics.SYNTHETIC[person][0]} ({len(known)} words known)")
    if len(known) < topics.READER_FLOOR:
        console.print(f"[yellow]Below the reader floor of {topics.READER_FLOOR} words.[/yellow]")
    shown = topics.load_shown(lexicon)
    for one in sorted(topics.shares(held, known, modern, bible, shown), key=lambda s: s.share):
        if not one.shown:
            note = "  [dim]not shown: it has not passed the gold set[/dim]"
        elif not one.drawn:
            note = f"  [dim]below the floor of {topics.TOPIC_FLOOR} lemmas[/dim]"
        else:
            note = ""
        console.print(
            f"{one.share:7.1%}  {topics.TOPICS[one.topic]:<24}"
            f" {one.known:>4} of {one.lemmas:<4} lemmas{note}"
        )


@topics_app.command("check")
def topics_check(
    lexicon: Annotated[
        Path | None,
        typer.Option(
            "--lexicon",
            help="A topics file. Default: TARGUM_TOPICS, ~/.targum/topics.json, or the wheel's.",
        ),
    ] = None,
    registers: Annotated[
        str,
        typer.Option("--registers", help="The yardsticks to check, comma-separated."),
    ] = "news,conversation,literature",
    top: Annotated[
        int, typer.Option("--top", help="How many of each yardstick's commonest lemmas.")
    ] = 5_000,
    least: Annotated[
        float, typer.Option("--least", help="The share of them the lexicon must hold.")
    ] = 0.95,
    show: Annotated[
        int, typer.Option("--show", help="How many missing lemmas to list per yardstick.")
    ] = 40,
) -> None:
    """Check the topics lexicon still meets the lemmas readers are measured on
    (targum-internal#607): at least 95% of each modern yardstick's 5,000 commonest
    content lemmas must be its keys. A deploy runs it on the box, where a miss is a
    warning that lists the lemmas, not a stop.

    An annotator rename that respells lemmas orphans the keys silently; this is where
    that shows. Reads files and the tables' counts; runs no model. Exits 1 on a miss, a
    lexicon that cannot be read, or one of another version. No lexicon at all is not a
    miss: the topic section is hidden and nothing is drawn.
    """
    import json as json_module

    from . import topics
    from .tables import Store
    from .tables import yardstick as yardstick_module

    file = lexicon or topics.where()
    if file is None:
        console.print("No topics file here, so no topic is drawn. Nothing to check.")
        return
    try:
        raw = json_module.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        console.print(f"[red]The topics file cannot be read:[/red] {file} ({error})")
        raise typer.Exit(1) from None
    held = topics.load(file)
    version = raw.get("version") if isinstance(raw, dict) else None
    # topics/1 itself, or a run's topics/1+prompt/3-... of the same shape.
    same = isinstance(version, str) and version.split("+")[0] == topics.VERSION
    if not held or not same:
        console.print(
            f"[red]{file} is not a {topics.VERSION} lexicon[/red]"
            f" (version {version!r}, {len(held or {})} lemmas)."
        )
        raise typer.Exit(1)
    console.print(f"{version}, {len(held):,} lemmas [dim]{file}[/dim]")
    store = Store.from_env()
    left_out = topics.screen_names(store) if store is not None else None
    if left_out is None:
        console.print("[dim]No tables (TARGUM_LEDGER is off): nothing is screened.[/dim]")
    checked = 0
    short = False
    for register in [one.strip() for one in registers.split(",") if one.strip()]:
        stick = yardstick_module.load(register)
        if stick is None:
            console.print(f"  {register}: no yardstick yet")
            continue
        got = topics.coverage(
            held, register, stick.version, stick.weights, top=top, left_out=left_out
        )
        checked += 1
        missed = got.share < least
        short = short or missed
        mark = "[yellow]short[/yellow]" if missed else "[green]ok[/green]"
        console.print(
            f"  {register} v{got.version}: {got.share:.1%} of the top {got.asked:,}"
            f" ({len(got.missing):,} missing) {mark}"
        )
        if missed:
            for lemma in got.missing[:show]:
                console.print(f"    {lemma}")
            if len(got.missing) > show:
                console.print(f"    [dim]and {len(got.missing) - show:,} more (--show)[/dim]")
    if not checked:
        console.print("No yardstick to check against yet. Nothing to check.")
        return
    if short:
        console.print(
            f"[yellow]Under {least:.0%}:[/yellow] the missing lemmas want a tagging run"
            " (scripts/tag_topics.py), or the annotator respelled them."
        )
        raise typer.Exit(1)


@finds_app.command("forms")
def finds_forms(
    library: Annotated[
        list[Path] | None,
        typer.Option(
            "--library", help="A folder of built targums; repeat for more. Default: ./targum-out"
        ),
    ] = None,
    write: Annotated[
        Path | None,
        typer.Option("--write", help="Where to write the map. Default: ~/.targum/forms.json."),
    ] = None,
    language: Annotated[
        list[str] | None,
        typer.Option(
            "--language", help="A language to map; repeat. Default: every pooled one (he, ru)."
        ),
    ] = None,
    check: Annotated[
        Path | None,
        typer.Option(
            "--check",
            help="Check a map before it ships, and build nothing; with --language, only those.",
        ),
    ] = None,
    drop_short: Annotated[
        bool,
        typer.Option(
            "--drop-short",
            help="Leave out a language whose map would fail its check, and say so.",
        ),
    ] = False,
) -> None:
    """Build the cheap scorer's form → lemma map from the public shelf (targum-internal#619).

    Reads each public text's `annotation.json` through `tables.public_text`, so a reader's
    home or a private import never enters it. No annotator runs and nothing is fetched or
    spent. The map is library data: it stays off the repository, like the catalogue.
    """
    from .finds import score

    if check is not None:
        wrong = score.check(check, language or ())
        for line in wrong:
            console.print(f"[red]{line}[/red]")
        if wrong:
            raise typer.Exit(1)
        named = f" holding {', '.join(score.code(one) for one in language)}" if language else ""
        console.print(f"[green]{check} is a {score.VERSION} map{named}[/green]")
        return
    roots = library or [Path.cwd() / "targum-out"]
    for root in roots:
        if not root.is_dir():
            fail(TargumError(f"There is no library at {root}.", "Pass --library DIR."))
    languages = language or sorted(score.POOLED)
    merged: dict[str, list[score.Annotated]] = {score.code(one): [] for one in languages}
    for root in roots:
        for text in score.annotated(root, languages):
            merged[text.language].append(text)
    built = {one: score.build_language(texts, one) for one, texts in merged.items()}
    if drop_short:
        # A thin shelf in one language costs that language only (deploy.sh): the rest
        # ship, and a language left out pools nothing until its shelf is fuller.
        for one in list(built):
            problem = score.short(one, built[one])
            if problem:
                console.print(f"[yellow]{problem} Left out of the map.[/yellow]")
                del built[one]
    body = {
        "version": score.VERSION,
        "built": datetime.now(UTC).isoformat(timespec="seconds"),
        "languages": built,
    }
    to = write or score.PLACES[0]
    score.write(body, to)
    for one, held in built.items():
        console.print(
            f"[green]{one}[/green]: {len(held['forms'])} forms from {held['texts']} texts,"
            f" {held['tokens']} words"
        )
    for line in score.check(to):
        console.print(f"[yellow]{line}[/yellow]")
    console.print(f"[dim]{to}[/dim]")


@finds_app.command("calibrate")
def finds_calibrate(
    library: Annotated[
        list[Path] | None,
        typer.Option(
            "--library", help="A folder of built targums; repeat for more. Default: ./targum-out"
        ),
    ] = None,
    language: Annotated[str, typer.Option("--language", help="Which language.")] = "he",
    store: Annotated[
        Path | None, typer.Option("--store", help="Where the back office reads the last run.")
    ] = None,
    record: Annotated[
        bool, typer.Option("--record/--no-record", help="Keep the table for the back office.")
    ] = True,
    fixture: Annotated[
        Path | None,
        typer.Option("--fixture", help="Also write a frozen sample for the suite here."),
    ] = None,
    licence: Annotated[
        list[str] | None,
        typer.Option("--licence", help="A licence a fixture text may carry; repeat."),
    ] = None,
    also: Annotated[
        list[str] | None,
        typer.Option("--also", help="A register a fixture may draw from beyond the tested."),
    ] = None,
    ledger: Annotated[
        Path | None,
        typer.Option("--ledger", help="Also append the figures to this eval ledger."),
    ] = None,
) -> None:
    """The cheap scorer against the annotator on the shelf's own texts (plan §2.3).

    Every modern public text is scored with a map built from the other four fifths of the
    shelf, split by series, for readers who know exactly the commonest 2,000 to 6,500
    lemmas: DICTA's lemmas for Hebrew, ru-local's for Russian. Reads files only; nothing
    is fetched or spent.
    """
    from .finds import pool, score

    roots = library or [Path.cwd() / "targum-out"]
    texts: list[score.Annotated] = []
    for root in roots:
        if not root.is_dir():
            fail(TargumError(f"There is no library at {root}.", "Pass --library DIR."))
        texts.extend(score.annotated(root, [language]))
    found = score.calibrate(texts, language)
    console.print(
        f"{found.test} of {found.texts} texts tested, {found.test_tokens} running words;"
        f" agree with the annotator on {found.agree:.1%} of resolved words"
    )
    console.print(
        "  found: " + ", ".join(f"{how} {share:.1%}" for how, share in found.found.items())
    )
    console.print("  knows   mean   |mean|  p90|e|  ≥90% DICTA/cheap  same side")
    for row in found.rows:
        console.print(
            f"  {row.known:>5}  {row.mean * 100:+5.1f}  {row.mean_abs * 100:5.1f}"
            f"  {row.p90_abs * 100:5.1f}  {row.over_dicta:>6} / {row.over_cheap:<6}"
            f"   {row.same_side:6.0%}"
        )
    if record:
        from .accounts import Store
        from .serve import default_store

        keeping = Store(store or default_store())
        run = pool.start_run(keeping, "calibrate")
        pool.finish_run(keeping, run, seen=found.test, note=found.state())
    if fixture is not None:
        body = score.fixture(texts, language, licences=licence or (), registers=also or ())
        fixture.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")
        if fixture.suffix == ".gz":
            import gzip

            data = gzip.compress(data, mtime=0)
        fixture.write_bytes(data)
        console.print(f"[dim]{len(body['texts'])} texts in the sample, {fixture}[/dim]")
    if ledger is not None:
        from . import evals

        at = datetime.now(UTC).date().isoformat()
        written = evals.append(found.ledger_rows(at), ledger)
        console.print(f"[dim]{written} rows appended to {ledger}[/dim]")


@finds_app.command("run")
def finds_run(
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """One round of the news finds, now: the followed feeds pulled once, every new item
    screened, scored and pooled. The server does this hourly by itself; this is for a
    laptop, or to see what a round does."""
    from .accounts import Store
    from .chat import sources as sources_module
    from .chat import tools as tools_module
    from .finds import news
    from .serve import default_store

    keeping = Store(store or default_store())
    feeds = [one.feed for one in sources_module.load() if one.feed]
    if not feeds:
        fail(TargumError("No publishers are followed.", "Put a sources.json beside the catalogue."))
    tools_module.FEEDS.pull(feeds, 60.0)
    found = news.refresh(keeping)
    console.print(f"[green]News[/green]: {found}")


@finds_app.command("youtube")
def finds_youtube(
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
    units: Annotated[
        int | None,
        typer.Option("--units", help="Data API units this round may spend (default 3,000)."),
    ] = None,
    language: Annotated[
        list[str] | None,
        typer.Option("--language", help="Only this language (default: Hebrew, then Russian)."),
    ] = None,
) -> None:
    """One night's round of YouTube finds (targum-internal#620): videos with a track
    somebody wrote in the language, found through the Data API, their tracks fetched
    through the proxy (at most 120 a day), screened, scored and pooled. Hebrew first, then
    Russian (#635) on the units and tracks the night has left, so Hebrew's night is as it
    was. Does nothing unless TARGUM_FINDS_YOUTUBE is set: the box's timer runs it every
    night."""
    from .accounts import Store
    from .finds import youtube
    from .serve import default_store

    if not youtube.on():
        console.print(f"[dim]YouTube finds are off ({youtube.FLAG} is not set).[/dim]")
        return
    keeping = Store(store or default_store())
    left = youtube.units() if units is None else units
    for code in language or youtube.LANGUAGES:
        try:
            found = youtube.refresh(keeping, language=code, budget_units=left)
        except TargumError as error:
            fail(error)
        console.print(f"[green]YouTube[/green] ({code}): {found}")
        left = max(0, left - found.units)


@grow_app.command("run")
def grow_run(
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
    out: Annotated[
        Path, typer.Option("--out", help="The Library's root, as `targum serve` is given it.")
    ] = Path("targum-out"),
    budget: Annotated[
        float,
        typer.Option(
            "--budget", help="The box's daily ceiling in dollars, as `targum serve` has it."
        ),
    ] = 10.00,
) -> None:
    """One round of the shelf growing by itself: each catalogue collection whose channel
    grows, in a language TARGUM_GROW names, has its new uploads that pass built through
    the Library's own press and claim, inside TARGUM_GROW_CREDITS a month, and joined to
    the shelf. Does nothing unless both are set: the box's timer runs it once a day."""
    from . import grow
    from .accounts import Store
    from .serve import Library, default_store

    if not grow.languages() or grow.cap() <= 0:
        console.print(
            f"[dim]The shelf does not grow by itself here ({grow.FLAG} and "
            f"{grow.CREDITS_ENV} must both be set).[/dim]"
        )
        return
    keeping = Store(store or default_store())
    # Beside the running server, on its database: a side Library builds through the same
    # press, claim and worker and runs none of the server's start-up — recovery would
    # fail every build the server has in hand, and the sweeps are the server's.
    library = Library(out, budget=budget, store=keeping, hosted=True, side=True)
    try:
        grown = grow.grow(library, keeping)
    except TargumError as error:
        fail(error)
    console.print(f"[green]Grown[/green]: {grown}")
    for identifier, why in grown.failed:
        console.print(f"[yellow]failed[/yellow] {identifier}: {why}")


@grow_app.command("drop")
def grow_drop(
    identifier: Annotated[str, typer.Argument(help="The video's id, or its row's id.")],
) -> None:
    """Take a grown video off the shelf: its row and its curated folder go, and the round
    never builds it again."""
    from . import grow

    if not grow.drop(identifier):
        fail(TargumError(f"No grown video {identifier} on this shelf."))
    console.print(f"[green]Taken down[/green]: {identifier}")


@finds_app.command("podcasts")
def finds_podcasts(
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """One night's round of podcast finds (targum-internal#621): new episodes of the
    reviewed Hebrew shows, scored on their transcript or on two minutes from the middle
    transcribed by whisper (at most 30 a day, 600 a month), screened and pooled. Does
    nothing unless TARGUM_FINDS_PODCASTS is set: the box's timer runs it every night."""
    from .accounts import Store
    from .finds import podcasts
    from .serve import default_store

    if not podcasts.on():
        console.print(f"[dim]Podcast finds are off ({podcasts.FLAG} is not set).[/dim]")
        return
    keeping = Store(store or default_store())
    try:
        found = podcasts.refresh(keeping)
    except TargumError as error:
        fail(error)
    console.print(f"[green]Podcasts[/green]: {found}")
    if found.stopped:
        console.print(
            f"[yellow]Stopped[/yellow]: {found.stopped}; {len(found.left)} episodes wait "
            "for another night."
        )


@finds_app.command("shows")
def finds_shows(
    out: Annotated[
        Path | None, typer.Option("--out", help="Write the draft rows here as JSON.")
    ] = None,
) -> None:
    """The month's podcast shows to look at (targum-internal#621, plan §1.3): Apple's
    directory for Israel, searched on the forty topics' Hebrew phrases, less the shows
    the reviewed list (finds/podcasts.json) and sources.json already hold. Free and
    read-only: a show joins only when a curator reads its feed, its licence and its
    robots.txt and writes it into the list. Check the list's `excluded` too."""
    import json

    from .finds import podcasts

    found = podcasts.propose()
    for one in found:
        flag = " [yellow]explicit[/yellow]" if one.explicit else ""
        console.print(
            f"{one.name} — {one.publisher} · {one.episodes} episodes, newest {one.newest} · "
            f"{', '.join(one.chips)}{flag}\n  {one.feed}"
        )
    console.print(f"[green]Shows[/green]: {len(found)} not on the list.")
    if out is not None:
        rows = [one.row() for one in found]
        out.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        console.print(f"Draft rows: {out}")


@finds_app.command("web")
def finds_web(
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
    language: Annotated[
        list[str] | None,
        typer.Option("--language", help="Only this language (default: Hebrew, then Russian)."),
    ] = None,
) -> None:
    """One night's round of open-web finds (targum-internal#622). First the language's
    Wikipedia and Wikivoyage through the MediaWiki API, free, on the forty topics'
    phrases, where TARGUM_FINDS_WIKI is set. Then one Anthropic web search for each phrase
    while the night's allowance lasts (Hebrew's $1, Russian's own $0.50, each paced
    inside TARGUM_FINDS_BUDGET_USD), where TARGUM_FINDS_WEB is set. Every page read
    where robots.txt allows, at most five from a host a night across both, screened,
    scored and pooled. Hebrew first, then Russian (#635): Hebrew is paced as it was
    before, and Russian spends only what Hebrew's pace leaves. The box's timer runs it
    every night, and with neither flag set it does nothing."""
    from collections import Counter

    from .accounts import Store
    from .finds import web, wiki
    from .serve import default_store

    if not web.on() and not wiki.on():
        console.print(
            f"[dim]Open-web finds are off ({web.FLAG} and {wiki.FLAG} are not set).[/dim]"
        )
        return
    keeping = Store(store or default_store())
    if not wiki.on():
        console.print(f"[dim]The wikis are off ({wiki.FLAG} is not set).[/dim]")
    if not web.on():
        console.print(f"[dim]The web search is off ({web.FLAG} is not set).[/dim]")
    # At most five pages from a host a night, across both languages: each round counts
    # on from what the rounds before it read.
    night: Counter[str] = Counter()
    for code in language or web.LANGUAGES:
        read: Counter[str] = Counter(night)
        if wiki.on():
            try:
                wikis = wiki.refresh(keeping, language=code)
            except TargumError as error:
                fail(error)
            read.update(wikis.hosts)
            console.print(f"[green]Wikis[/green] ({code}): {wikis}")
            if wikis.stopped:
                console.print(f"[yellow]Stopped[/yellow]: {wikis.stopped}.")
        night = read
        if not web.on():
            continue
        try:
            found = web.refresh(keeping, language=code, hosts=read)
        except TargumError as error:
            fail(error)
        night = found.hosts
        console.print(f"[green]Web[/green] ({code}): {found}")
        if found.stopped:
            console.print(f"[yellow]Stopped[/yellow]: {found.stopped}.")


@finds_app.command("pool")
def finds_pool(
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """What the pool holds, counted as the back office counts it."""
    import sqlite3

    from .finds import pool
    from .serve import default_store

    where = store or default_store()
    if not where.is_file():
        fail(TargumError(f"There is no database at {where}."))
    db = sqlite3.connect(f"file:{where}?mode=ro", uri=True)
    try:
        found = pool.survey(db)
    finally:
        db.close()
    for language, n in sorted(found.by_language.items()):
        rungs = ", ".join(
            f"{at}: {count}"
            for (lang, at), count in sorted(found.by_rung.items())
            if lang == language
        )
        console.print(
            f"{language}: {n} kept, {found.unmeasured.get(language, 0)} not measured"
            + (f" · by rung {rungs}" if rungs else "")
        )
    if found.dropped:
        console.print(
            "dropped: " + ", ".join(f"{why} {n}" for why, n in sorted(found.dropped.items()))
        )
    spent = sum(found.spent.values())
    console.print(f"spent this month: ${spent:.4f} of ${found.budget:.2f}")


@export_app.command("pdf")
def export_pdf(
    folder: Annotated[Path, typer.Argument(help="A built targum's folder.")],
    out: Annotated[
        Path | None, typer.Option("--out", help="Where to write it. Default: beside the folder.")
    ] = None,
    into: Annotated[
        str | None,
        typer.Option("--into", help="Which translation, by language (en, ru, arc…)."),
    ] = None,
    reader: Annotated[
        str | None,
        typer.Option(
            "--for",
            help="An account's email: list the words it has not marked known, "
            "rather than the text's hard words.",
        ),
    ] = None,
    under: Annotated[
        bool, typer.Option("--under", help="The translation under each line, not beside it.")
    ] = False,
    vowels: Annotated[
        bool, typer.Option("--vowels/--no-vowels", help="Print the vowel points.")
    ] = True,
    accents: Annotated[
        bool,
        typer.Option("--accents/--no-accents", help="Print the te'amim, where the text has them."),
    ] = True,
    size: Annotated[str, typer.Option("--size", help="a4 or letter.")] = "a4",
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
) -> None:
    """A reader's edition as a PDF (targum-internal#105): the text with its vowels, the
    translation beside each line, and after each chapter its words with their meanings.

    Nothing is fetched and nothing is spent: it is set from what is already in the
    folder. Needs the `print` extra and Pango on the machine.
    """
    from .render.printed import SIZES, print_html, write_pdf

    if size not in SIZES:
        fail(TargumError(f"No paper called {size}.", f"Try one of: {', '.join(SIZES)}."))
    known: set[str] | None = None
    if reader:
        from .accounts import Store
        from .models import read_artifact
        from .serve import default_store

        keeping = Store(store or default_store())
        person = keeping.person_by_email(reader)
        if person is None:
            fail(TargumError(f"No account for {reader}."))
        document = read_artifact(Document, folder / "document.json")
        known = keeping.known_forms(person.id, document.language if document else "he")
    try:
        html = print_html(
            folder,
            into=into,
            known=known,
            vowels=vowels,
            accents=accents,
            under=under,
            size=size,
        )
        written = write_pdf(html, out or folder.with_suffix(".pdf"))
    except TargumError as error:
        fail(error)
    console.print(f"[green]Wrote[/green] {written}")


@export_app.command("mikra")
def export_mikra(
    on: Annotated[
        str | None,
        typer.Option(
            "--on",
            help="Any day of the week wanted, as 2026-10-03. Default: this week, "
            "as the portion page counts it.",
        ),
    ] = None,
    israel: Annotated[
        bool, typer.Option("--israel", help="The Israel schedule, not the diaspora's.")
    ] = False,
    reader: Annotated[
        str | None,
        typer.Option(
            "--for", help="An account's email: add the words it looked up (or kept) this week."
        ),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where to write it. Default: <portion>-<date>.pdf here."),
    ] = None,
    library: Annotated[
        Path | None,
        typer.Option("--library", help="Where the built books are. Default: ./targum-out/library"),
    ] = None,
    into: Annotated[
        str | None,
        typer.Option(
            "--into", help="What stands beside the portion, by language. Default: Onkelos."
        ),
    ] = None,
    under: Annotated[
        bool, typer.Option("--under", help="The rendering under each verse, not beside it.")
    ] = False,
    vowels: Annotated[
        bool, typer.Option("--vowels/--no-vowels", help="Print the vowel points.")
    ] = True,
    accents: Annotated[
        bool, typer.Option("--accents/--no-accents", help="Print the te'amim.")
    ] = True,
    size: Annotated[str, typer.Option("--size", help="a4 or letter.")] = "a4",
    store: Annotated[Path | None, typer.Option("--store", help="Which database.")] = None,
    beside: Annotated[
        str | None,
        typer.Option(
            "--with",
            help="The companions, in order, as the reader names them: a language for a "
            "translation, `targum` for Onkelos, `rashi` for Rashi and `rashi-en` for Rashi "
            "in English — `en,targum,rashi`. Empty for the text alone. "
            "Overrides --into.",
        ),
    ] = None,
    gloss: Annotated[
        bool,
        typer.Option(
            "--gloss/--no-gloss",
            help="Meanings above the words: with --for, the words they are learning, lit; "
            "without, the rarer words.",
        ),
    ] = True,
    aliyah: Annotated[
        int | None, typer.Option("--aliyah", help="One aliyah, from 1, not the whole portion.")
    ] = None,
    with_haftarah: Annotated[
        bool | None,
        typer.Option(
            "--haftarah/--no-haftarah",
            help="The haftarah after the portion. Default: with the whole portion, not with "
            "one aliyah.",
        ),
    ] = None,
) -> None:
    """The week's shnayim mikra sheet as a PDF (targum-internal#105): the portion with
    Onkelos beside each verse, the haftarah, and with --for the words looked up this week.

    For the Shabbat that has no screen. The portion and the haftarah are cut again from
    the books on the shelf, which costs nothing; the only thing that may go out to the
    network is the reading calendar, once a year, as `targum parasha build` fetches it.
    Needs the `print` extra and Pango on the machine.
    """
    from datetime import timedelta

    from .parasha import calendar as reading_calendar
    from .parasha import cut as cutting
    from .render.printed import (
        SIZES,
        Marker,
        View,
        Word,
        cited_forms,
        learning_marker,
        mikra_html,
        own_language,
        rare_marker,
        write_pdf,
    )

    if size not in SIZES:
        fail(TargumError(f"No paper called {size}.", f"Try one of: {', '.join(SIZES)}."))
    if on:
        try:
            day = date.fromisoformat(on)
        except ValueError:
            fail(TargumError(f"{on} is not a date.", "Write it as 2026-10-03."))
        shabbat = day + timedelta(days=(5 - day.weekday()) % 7)
    else:
        shabbat = reading_calendar.pointing_at()
    schedule = reading_calendar.Schedule.israel if israel else reading_calendar.Schedule.diaspora
    shelf = library or cutting.library_root()
    try:
        reading = reading_calendar.for_shabbat(shabbat, schedule)
        if reading is None:
            fail(TargumError(f"The calendar has no reading for {shabbat}."))
        portion = cutting.cut(reading, cutting.books_for(reading, shelf))
    except cutting.MissingBook as gone:
        fail(TargumError(f"{gone.book} is not built in {shelf}.", "Build it, or pass --library."))
    except TargumError as error:
        fail(error)
    haftarah = None
    if reading.haftarah is not None:
        try:
            haftarah = cutting.cut_haftarah(
                reading.haftarah, cutting.books_for(reading.haftarah, shelf)
            )
        except cutting.MissingBook as gone:
            # The portion is the practice and the haftarah follows it: a sheet without the
            # haftarah is still this week's sheet, and says so here rather than on paper.
            console.print(
                f"[yellow]No haftarah on the sheet: {gone.book} is not built in {shelf}.[/yellow]"
            )
    if into is None and not any(t.target_language == "arc" for t in portion.translations):
        console.print(
            "[yellow]No Onkelos on the shelf for this portion, so the reader's own "
            "language stands beside it.[/yellow]"
        )
    week: list[Word] = []
    looked = True
    reads: tuple[str, ...] = ("en",)
    marker: Marker = rare_marker
    if reader:
        from .accounts import Store
        from .parasha.sheet import reader_week
        from .serve import default_store

        keeping = Store(store or default_store())
        person = keeping.person_by_email(reader)
        if person is None:
            fail(TargumError(f"No account for {reader}."))
        texts = [one for one in (portion, haftarah) if one is not None]
        week, looked, reads = reader_week(
            keeping,
            person.id,
            shabbat,
            portion.translations,
            lambda language: cited_forms(texts, language),
        )
        if not looked:
            console.print("[dim]No look-ups recorded that week: listing the words kept.[/dim]")
        marker = learning_marker(
            keeping.learning_words(
                person.id, languages=("he",), target=own_language(portion.translations, reads)
            )
        )
    if beside is not None:
        companions: tuple[str, ...] | None = tuple(
            key.strip().lower() for key in beside.split(",") if key.strip()
        )
    else:
        companions = (into,) if into else None
    view = View(
        companions=companions,
        vowels=vowels,
        taamim=accents,
        under=under,
        gloss=gloss,
        aliyah=aliyah,
        haftarah=with_haftarah if with_haftarah is not None else aliyah is None,
        size=size,
    )
    try:
        html = mikra_html(
            portion,
            haftarah,
            name=reading.name,
            hebrew=reading.hebrew,
            when=reading.hdate,
            haftarah_note=reading.haftarah.reason if reading.haftarah is not None else "",
            week=week,
            looked=looked,
            into=into,
            reads=reads,
            view=view,
            marker=marker,
            address=f"targum.page/parasha/{reading.slug}",
        )
        written = write_pdf(html, out or Path.cwd() / f"{reading.slug}-{shabbat.isoformat()}.pdf")
    except TargumError as error:
        fail(error)
    console.print(f"[green]Wrote[/green] {written}")
    if reader and not week:
        console.print("[dim]No words with a meaning that week, so the sheet has no list.[/dim]")


def main() -> None:
    # Before any command imports `huggingface_hub`, which reads `HF_HOME` once (2026-10-07,
    # targum-internal#426): the service and deploy.sh's `systemd-run` steps both come in
    # here, and neither sets `HF_HOME` any more, so both keep their models in the one
    # folder `paths.hf_home()` names. Here and not in `_root`, so a test driving `app`
    # leaves the process's environment alone.
    settle_hf_home()
    try:
        app()
    except KeyboardInterrupt:
        err.print("[dim]Stopped. Anything that finished earlier is cached.[/dim]")
        sys.exit(130)


@app.command()
def mcp(
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    store: Annotated[
        Path | None,
        typer.Option("--store", help="The account database. Default: ~/.targum/targum.db"),
    ] = None,
    list_tools: Annotated[
        bool, typer.Option("--list", help="Say which tools are offered, and stop.")
    ] = False,
) -> None:
    """Offer targum's tools to Claude Desktop or Claude Code, over stdio.

    The same tools the chat runs on, served to a client you already talk to: the library
    measured against your words, your shelf, your ledger, a suggestion, a build's state, a
    link described, a text priced. Nothing here spends — a quote is information, and the
    press that starts a build stays on targum's own page. Point the client at
    `targum mcp` as a stdio server; needs `uv sync --extra mcp` once.
    """
    from .connector import describe, serve

    if list_tools:
        console.print(describe())
        return
    try:
        serve(out or Path.cwd() / "targum-out", store)
    except TargumError as error:
        fail(error)


@parasha_app.command("build")
def parasha_build(
    years: Annotated[
        int, typer.Option("--years", help="How many years of calendar to point at.")
    ] = 2,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
) -> None:
    """Build the whole cycle, and point the calendar at it.

    Costs nothing and fetches no text: the five books are already on the shelf with their
    translation bought and their words annotated, and a portion is a range of verses
    inside them. The only thing that goes out to the network is the reading calendar,
    once a year, into a cache beside the corpus.

    Safe to run every week from a cron. The corpus does not change — the same fifty-four
    come round for ever — so a rerun rewrites the same readers and moves the pointer on.
    """
    from datetime import date as _date

    from .parasha import build as corpus

    library = (out or Path.cwd() / "targum-out") / "library"
    this = _date.today().year
    index = corpus.build(
        years=range(this, this + max(1, years)),
        library=library,
        notify=lambda line: console.print(f"[dim]{line}[/dim]"),
    )
    listed = index.listed()
    console.print(
        f"[green]{len(index.portions)} readings built[/green], "
        f"{len(listed)} on the shelf, {len(index.weeks)} Shabbatot pointed."
    )
    here = corpus.current(index=index)
    if here is not None:
        console.print(f"[dim]This Shabbat: {here.name} — {here.summary}[/dim]")


@talmud_app.command("build")
def talmud_build(
    tractate: Annotated[
        str, typer.Option("--tractate", help="One tractate, as Sefaria names it: Bava Kamma.")
    ] = "",
    first: Annotated[str, typer.Option("--from", help="The first amud to build: 2a.")] = "",
    last: Annotated[str, typer.Option("--to", help="The last amud to build: 5b.")] = "",
    resume: Annotated[
        bool,
        typer.Option(
            "--resume/--again",
            help="Skip the amudim already built and current (the default), or build them again.",
        ),
    ] = True,
    limit: Annotated[int, typer.Option("--limit", help="Build at most this many.")] = 0,
    meanings_only: Annotated[
        bool,
        typer.Option(
            "--meanings-only",
            help=(
                "Fill the word meanings of the amudim already built, where they stand: "
                "nothing is read or fetched again."
            ),
        ),
    ] = False,
) -> None:
    """Cut the Bavli into the corpus: one reader an amud, into TARGUM_TALMUD_DIR.

    Free: the texts are Sefaria's published editions and the words are read here. No model
    is asked anything. Stopped at any point, the same command carries on where it was.
    """
    from .talmud import build as corpus

    console.print(f"[dim]Into {corpus.root()}[/dim]")
    if meanings_only:
        try:
            done = corpus.refill(
                tractate=tractate,
                first=first,
                last=last,
                notify=lambda line: console.print(f"[dim]{line}[/dim]"),
            )
        except TargumError as error:
            fail(error)
        each = done.seconds / done.amudim if done.amudim else 0.0
        console.print(
            f"[green]{done.amudim} amudim filled[/green] ({done.changed} changed), "
            f"{done.seconds:.0f}s, {each:.2f}s an amud."
        )
        for kind, (words, meant) in done.words.items():
            share = meant / words if words else 0.0
            console.print(f"[dim]  {kind}: {share:.1%} of {words} words have a meaning[/dim]")
        return
    try:
        report = corpus.run(
            tractate=tractate,
            first=first,
            last=last,
            resume=resume,
            limit=limit,
            notify=lambda line: console.print(f"[dim]{line}[/dim]"),
        )
    except TargumError as error:
        fail(error)
    if report.built:
        seconds = sum(one.seconds for one in report.built) / len(report.built)
        size = sum(one.reader_bytes for one in report.built) / len(report.built)
        console.print(
            f"[green]{len(report.built)} amudim built[/green], {seconds:.1f}s and "
            f"{size / 1e6:.2f} MB of reader each on average."
        )
    for ref, why in report.failed:
        console.print(f"[dim]  not built: {ref} — {why}[/dim]")


@talmud_app.command("relay")
def talmud_relay(
    tractate: Annotated[
        str, typer.Option("--tractate", help="One tractate, as Sefaria names it: Bava Kamma.")
    ] = "",
    first: Annotated[str, typer.Option("--from", help="The first amud: 2a.")] = "",
    last: Annotated[str, typer.Option("--to", help="The last amud: 5b.")] = "",
) -> None:
    """Put today's daf layout (`daf.js`, `daf.css`) into the amudim already built.

    Free and quick: nothing is fetched or read again, each reader is rewritten where it
    stands, and one already current is left alone.
    """
    from .talmud import build as corpus

    console.print(f"[dim]In {corpus.root()}[/dim]")
    report = corpus.relay(
        tractate=tractate,
        first=first,
        last=last,
        notify=lambda line: console.print(f"[dim]{line}[/dim]"),
    )
    console.print(f"[green]{report.amudim} amudim[/green], {report.changed} laid out anew.")


@talmud_app.command("refile")
def talmud_refile(
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Say what would move, and change nothing.")
    ] = False,
    undo: Annotated[str, typer.Option("--undo", help="Put back one run, by its id.")] = "",
    store: Annotated[
        Path | None, typer.Option("--store", help="The accounts database. Default: the box's.")
    ] = None,
) -> None:
    """File the daf's past marks again by the clause they were read in
    (targum-internal#779). Run once on the box after the rebuilt corpus is shipped,
    `--dry-run` first. A mark moves only where every lookup of it says the other list."""
    from .accounts import Store
    from .serve import default_store
    from .talmud import build as corpus
    from .talmud import refile

    keeping = Store(store or default_store())
    if undo:
        console.print(f"[green]{refile.undo(keeping, undo)} rows put back[/green] from {undo}.")
        return
    console.print(f"[dim]Readers in {corpus.root()}[/dim]")
    report = refile.refile(keeping, corpus.root(), dry_run=dry_run)
    verb = "would move" if dry_run else "moved"
    console.print(
        f"{verb}: [green]{report.moved['he']} to Hebrew[/green], "
        f"[green]{report.moved['arc']} to Aramaic[/green]; {report.stayed} stayed."
    )
    if report.run:
        console.print(f"[dim]Run {report.run}: undo with --undo {report.run}[/dim]")


@daily_app.command("build")
def daily_build(
    ahead: Annotated[int, typer.Option("--ahead", help="How many days forward to build.")] = 14,
    behind: Annotated[int, typer.Option("--behind", help="How many past days to keep.")] = 7,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
) -> None:
    """Build the rolling window of daily learning, and roll it forward.

    Costs nothing and fetches no text: the books and the tractates are already on the
    shelf with their translations published and their words annotated, and a day is a
    range inside one of them. The only thing that goes out to the network is the learning
    calendar, once a year, into a cache beside the corpus.

    Safe to run every night from a cron. A day cut from the same texts produces the same
    reader, so a rerun rewrites what is still in the window and takes away what has
    fallen out of it — which is why this is a window and not a corpus: six years of
    Mishna Yomi is two thousand days, and nobody wants two thousand folders of ninety
    words each.
    """
    from .daily import build as corpus

    library = (out or Path.cwd() / "targum-out") / "library"
    index = corpus.build(
        ahead=max(1, ahead),
        behind=max(0, behind),
        library=library,
        notify=lambda line: console.print(f"[dim]{line}[/dim]"),
    )
    for cycle, days in sorted(index["cycles"].items()):
        console.print(f"  {cycle}: {len(days)} days")
    console.print(f"[dim]{index['first']} to {index['last']}[/dim]")


@parasha_app.command("entries")
def parasha_entries(
    write: Annotated[
        bool, typer.Option("--write", help="Merge them into the catalogue in place.")
    ] = False,
) -> None:
    """The corpus as catalogue entries and their collection, so the library lists the portions.

    Printed by default and merged only when asked, because the catalogue is the one file
    that is a reader's own rather than this repository's — it lives outside the checkout
    (see `catalogue_path`), and a build command that quietly rewrote it would be editing
    somebody's shelf behind their back.

    The merge owns what the corpus knows and leaves what a person wrote: an entry's row
    is updated field by field, and the collection's member list is replaced outright
    while a blurb somebody edited on it stays.
    """
    import json as _json

    from .catalogue import catalogue_path
    from .parasha import build as corpus

    made = corpus.entries()
    group = corpus.collection()
    if not made or group is None:
        raise TargumError(
            "Nothing to add: the corpus is empty.",
            "Run `targum parasha build` first.",
        )
    if not write:
        console.print_json(
            _json.dumps({"entries": made, "collections": [group]}, ensure_ascii=False)
        )
        console.print(
            f"[dim]{len(made)} entries and one collection. "
            f"`--write` merges them into {catalogue_path()}.[/dim]"
        )
        return
    path = catalogue_path()
    if path is None or not path.is_file():
        raise TargumError(
            "No catalogue to merge into.",
            "Set TARGUM_CATALOGUE, or put one at ~/.targum/catalogue.json.",
        )
    existing = _json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(existing, dict):
        raise TargumError(
            "That catalogue is not the shape targum reads.",
            "It should be an object with an `entries` list in it.",
        )
    rows = existing.get("entries") or []
    by_id = {row.get("id"): index for index, row in enumerate(rows)}
    added = 0
    for entry in made:
        at = by_id.get(entry["id"])
        if at is None:
            rows.append(entry)
            added += 1
        else:
            # Merged rather than replaced: a reader may have given the row a blurb or a
            # difficulty of their own, and a rebuild should not take it back off them.
            rows[at] = {**rows[at], **entry}
            # The blurbs in other languages are a person's, and copied the range in when
            # it still carried one year's special maftir (AS-02): the range is put right
            # and the rest of what they wrote stays.
            blurbs = rows[at].get("blurbs")
            if isinstance(blurbs, dict):
                rows[at]["blurbs"] = {
                    code: corpus.own_blurb(str(said)) for code, said in blurbs.items()
                }
    existing["entries"] = rows
    groups = existing.get("collections") or []
    held = next((at for at, row in enumerate(groups) if row.get("id") == group["id"]), None)
    if held is None:
        groups.append(group)
        placed = "added"
    else:
        # The other way round from an entry. Which portions are on the shelf and in
        # what order is the corpus's to say; what the collection is called is not.
        groups[held] = {**group, **groups[held], "members": group["members"], "ordered": True}
        placed = "kept, its members rewritten"
    existing["collections"] = groups
    write_atomic(path, _json.dumps(existing, ensure_ascii=False, indent=2) + "\n")
    console.print(
        f"[green]{added} added[/green], {len(made) - added} updated, "
        f"and the collection {placed}, in {path}."
    )


@parasha_app.command("leyning")
def parasha_leyning(
    only: Annotated[
        str | None,
        typer.Option("--only", help="One portion, by slug. Default: all of them."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where your targums are. Default: ./targum-out"),
    ] = None,
    again: Annotated[
        bool, typer.Option("--again", help="Re-align portions that already have audio.")
    ] = False,
    torah: Annotated[
        bool, typer.Option("--torah/--no-torah", help="Attach the portions' aliyot.")
    ] = True,
    haftarot: Annotated[
        bool, typer.Option("--haftarot/--no-haftarot", help="Attach the portions' haftarot.")
    ] = True,
) -> None:
    """Give the portions, and their haftarot, their chanted reading, from PocketTorah.

    CC BY-SA 3.0, Avery-Binder trope, already one file per aliyah — which is one file per
    section of a built portion, so nothing is cut — and one per haftarah. The slow part
    is the forced alignment that puts each verse at its own second of the recording:
    about a minute an aliyah, so the whole Torah is a few hours. It is cached and
    resumable, and `--only` does one portion and its haftarah.

    Run `targum parasha build` afterwards, or before: a reader picks the recording up at
    render time, so the portions have to be rebuilt once their audio is attached.

    Withdrawn (David, 2026-12-01; design.md §12): sources for Jewish texts are Orthodox
    Jewish only, and PocketTorah is chanted by many volunteer readers, women among them.
    The command refuses, and `recording.index` reads no PocketTorah recording already
    attached. The code below stays for an Orthodox recording to come.
    """
    console.print(
        "[red]The PocketTorah chanting is withdrawn (design.md §12, 2026-12-01).[/red] "
        "Nothing was attached."
    )
    raise typer.Exit(1)
    from .parasha import build as corpus  # noqa: F401 - unreachable until a new recording
    from .parasha import calendar as calendar_module
    from .parasha import cut as cut_module
    from .parasha import leyning as leyning_module

    library = (out or Path.cwd() / "targum-out") / "library"
    index = corpus.load()
    if not index.portions:
        raise TargumError(
            "There is no corpus to give a reading to.",
            "Run `targum parasha build` first.",
        )
    have = leyning_module.listing()
    # The same readings the corpus was built from: every one in its nineteen-year span,
    # not only the next two years'. The narrow window left out every portion that is
    # always doubled in it — Matot, Masei, Nitzavim, Vayeilech in 2026-27 — and those
    # are on the shelf, because the shelf is built from the wide one (targum-internal#413).
    # Nothing is fetched: a corpus that is not on disk is a corpus this command has
    # nothing to attach audio to.
    this = date.today().year
    schedules = (calendar_module.Schedule.diaspora, calendar_module.Schedule.israel)
    readings: dict[str, calendar_module.Reading] = {}
    references: dict[str, calendar_module.Haftarah] = {}
    for one in corpus.walk(range(this, this + corpus.CORPUS_YEARS), schedules, allow_fetch=False):
        if one.slug in index.portions:
            readings.setdefault(one.slug, one)
        if one.haftarah is not None:
            references.setdefault(one.haftarah.key, one.haftarah)

    wanted = [only] if only else sorted(readings)
    alone = {
        leyning_module.pocket_name(one.name): one for one in readings.values() if not one.doubled
    }
    done = silent = 0
    for name in wanted if torah else []:
        found = readings.get(name)
        if found is None:
            console.print(f"[yellow]{name} is not a reading this corpus knows.[/yellow]")
            continue
        reading = found
        # Both ways in, because a doubled week has no file per aliyah and is attached by
        # re-dividing its two halves instead. Asking only the first question here is how
        # the doubled path came to be unreachable from the one command that calls it.
        if not leyning_module.files_for(reading, have) and not leyning_module.halves_of(
            reading, have
        ):
            silent += 1
            continue
        portion = cut_module.cut(reading, cut_module.books_for(reading, library))
        if not again and leyning_module.attached(portion.document.source):
            continue
        # A doubled week is aligned a file at a time, each against its own half's
        # aliyah, so it is handed the two halves read on their own (targum-internal#413).
        halves = [
            alone[leyning_module.pocket_name(half)]
            for half in reading.name.split("-")
            if leyning_module.pocket_name(half) in alone
        ]
        leyning_module.attach(
            reading,
            portion,
            notify=lambda line: console.print(f"[dim]{line}[/dim]"),
            halves=halves if reading.doubled and len(halves) == 2 else None,
        )
        done += 1

    # The haftarot. PocketTorah files one beside each portion read on its own, and the
    # corpus keys a haftarah by what it is, so a portion's file is offered to the
    # haftarah the corpus says that portion ordinarily has. A doubled week's haftarah is
    # one of its halves', and so is reached through that half. `attach_haftarah` checks
    # the file really reads that text before keeping it.
    given = refused = 0
    sung = leyning_module.haftarah_listing() if haftarot else {}
    for name in wanted if haftarot else []:
        found = readings.get(name)
        record = index.portions.get(name)
        if found is None or record is None or found.doubled or not record.haftarah:
            continue
        file = sung.get(leyning_module.pocket_name(found.name))
        held = index.haftarot.get(record.haftarah)
        reference = references.get(record.haftarah)
        if file is None or held is None or not held.folder or reference is None:
            continue
        text = cut_module.cut_haftarah(reference, cut_module.books_for(reference, library))
        if not again and leyning_module.attached(text.document.source):
            continue
        made = leyning_module.attach_haftarah(
            found.name, text, file, notify=lambda line: console.print(f"[dim]{line}[/dim]")
        )
        if made is None:
            refused += 1
        else:
            given += 1

    console.print(
        f"[green]{done} portions given their reading[/green]; "
        f"{silent} have none (festivals). "
        f"[green]{given} haftarot given theirs[/green]; "
        f"{refused} whose file did not read the corpus's haftarah. "
        "Run `targum parasha build` to put it in the readers."
    )


@video_app.command("curate")
def video_curate(
    built: Annotated[Path, typer.Argument(help="A folder `targum build --video` wrote.")],
    credit: Annotated[str, typer.Option("--credit", help="Who made the video. Shown on the page.")],
    licence: Annotated[
        str, typer.Option("--licence", help="The licence, as it is written: 'CC BY 3.0'.")
    ] = "",
    licence_url: Annotated[
        str, typer.Option("--licence-url", help="Where that licence can be read.")
    ] = "",
    identifier: Annotated[
        str, typer.Option("--id", help="The shelf name. Default: the YouTube video id.")
    ] = "",
) -> None:
    """Put a built video on the shelf, so a catalogue row can name it.

    The box cannot fetch a YouTube address — `Library.prepare` refuses one by name — so a
    curated video is fetched, cut and translated here and carried there. This copies what
    the box cannot make for itself: the text, the English already bought, the manifest,
    and the cut files it names. Nothing is fetched and nothing is spent.

    `--credit` is not optional. A video used under CC BY that names nobody is a licence
    breach, and this is the last place to catch one.
    """
    from .video.curate import curate

    try:
        folder = curate(
            built,
            credit=credit,
            licence=licence,
            licence_url=licence_url,
            identifier=identifier,
        )
    except TargumError as error:
        fail(error)
    console.print(f"[green]{folder.name}[/green][dim] on the shelf at {folder.parent}[/dim]")
    console.print(f"[dim]Catalogue it as [/dim]video:{folder.name}")


@video_app.command("list")
def video_list() -> None:
    """What is on the curated video shelf, and what each says about itself."""
    from .video import store as video_store

    names = video_store.every()
    if not names:
        console.print(f"[dim]Nothing on the shelf at {video_store.root()}.[/dim]")
        return
    for name in names:
        held = video_store.load(name)
        if held is None:
            continue
        licence = held.licence or "[red]no licence[/red]"
        console.print(f"video:{name}[dim] · {held.title} · {held.credit} · {licence}[/dim]")
    console.print(f"[dim]{len(names)} on the shelf at {video_store.root()}.[/dim]")


@video_app.command("speech")
def video_speech(
    built: Annotated[list[Path], typer.Argument(help="Built clip folders to check.")],
) -> None:
    """Say which built clips carry too little speech to review.

    Words a minute off each build's own segments against its length, with nothing
    fetched or bought (targum-internal#382). A clip under the floor — music over
    pictures, a silent recipe — is marked, and the command fails if any is, so a batch
    script can stop on it.
    """
    from .video import discover as discover_module

    silent = 0
    for folder in built:
        rate = discover_module.speech_rate(folder)
        if rate is None:
            console.print(f"{folder.name}  [dim]no build to read[/dim]")
            silent += 1
        elif rate < discover_module.MIN_WORDS_PER_MINUTE:
            console.print(f"{folder.name}  {rate:.0f} words a minute  [red]too little speech[/red]")
            silent += 1
        else:
            console.print(f"{folder.name}  {rate:.0f} words a minute")
    if silent:
        raise typer.Exit(1)


@video_app.command("discover")
def video_discover(
    lang: Annotated[
        list[str] | None,
        typer.Option("--lang", help="A language to search; repeat it. Default: he, ru, it, fr."),
    ] = None,
    count: Annotated[int, typer.Option("--count", help="Candidates wanted per language.")] = 10,
    quota: Annotated[
        int, typer.Option("--quota", help="Data API units this run may spend (100 a search).")
    ] = 2_000,
    videos: Annotated[
        Path | None,
        typer.Option("--videos", help="The curated shelf to skip. Default: TARGUM_VIDEO_DIR."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option("--out", help="Where to write the candidates. Default: targum-out/discover/"),
    ] = None,
    skip: Annotated[
        list[Path] | None,
        typer.Option("--skip", help="An earlier run's candidates, not to list again. Repeat it."),
    ] = None,
) -> None:
    """Find Creative Commons videos worth curating, and price building them.

    Asks YouTube's Data API for CC videos in each language, asks again for each one's
    own licence, length and status, skips what is already on the shelf, and prints the
    batch as a table to approve (targum-internal#382). Nothing is fetched, built or
    bought: the only thing spent is Data API quota, and the run says how much. The key
    is TARGUM_YOUTUBE_API_KEY.
    """
    from datetime import datetime

    from .video import discover as discover_module

    if videos is not None:
        os.environ["TARGUM_VIDEO_DIR"] = str(videos.expanduser())
    languages = lang or list(discover_module.LANGUAGES)
    try:
        earlier = [
            str(candidate["id"])
            for path in skip or []
            for candidate in json.loads(path.expanduser().read_text(encoding="utf-8"))["candidates"]
        ]
        found = discover_module.discover(languages, count, budget=quota, skip=earlier)
    except TargumError as error:
        fail(error)
    target = out or Path("targum-out") / "discover" / f"{datetime.now():%Y-%m-%d-%H%M}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(target, json.dumps(discover_module.to_json(found), ensure_ascii=False, indent=2))
    console.print(discover_module.table(found), markup=False, highlight=False)
    if found.dropped:
        dropped = ", ".join(f"{n} {why}" for why, n in sorted(found.dropped.items()))
        console.print(f"[dim]Dropped: {dropped}.[/dim]")
    if found.short:
        console.print("[yellow]The quota ran out before every language had its count.[/yellow]")
    console.print(f"[dim]Written to {target}[/dim]")


@app.command()
def levels(
    out: Annotated[
        Path,
        typer.Option(help="Where builds live, read for a sentence length the catalogue lacks."),
    ] = Path("targum-out"),
    videos: Annotated[
        Path | None,
        typer.Option(help="The curated video shelf. Defaults to TARGUM_VIDEO_DIR's."),
    ] = None,
    language: Annotated[
        list[str] | None, typer.Option("--language", "-l", help="Only these languages.")
    ] = None,
) -> None:
    """How the catalogue sits on the weekly's levels, per language (targum-internal#382).

    Every text placed on Easy, Simplified and Native by its hard-word share and its
    sentence length, split into text, audio and video, with the texts meeting the Easy
    spec in full counted against the target. Reads the catalogue and the disk; fetches
    nothing and spends nothing.
    """
    from . import levelmap, spoken
    from .catalogue import CATALOGUE
    from .video import store as video_store

    wanted = {code.lower() for code in language or []}
    entries = [entry for entry in CATALOGUE if not wanted or entry.language in wanted]
    shelves = levelmap.tally(
        entries,
        sentence=levelmap.Sentences(out, videos or video_store.root()),
        spoken=spoken.is_spoken,
        video=spoken.is_video,
    )
    if not shelves:
        console.print("[dim]No catalogue texts in those languages.[/dim]")
        return
    for shelf in shelves.values():
        table = Table(title=f"{shelf.language} · {shelf.total} texts", title_justify="left")
        table.add_column("Level")
        for how in (*levelmap.MEDIA, "all"):
            table.add_column(how, justify="right")
        for name, counts in levelmap.rows(shelf):
            table.add_row(name, *(str(count) for count in counts))
        console.print(table)
        if not shelf.targeted:
            console.print("[dim]No Easy target set for this language.[/dim]\n")
            continue
        short = max(0, levelmap.TARGET - shelf.easy_total)
        console.print(
            f"[dim]{shelf.easy_total} of {levelmap.TARGET} Easy"
            + (f" — {short} to go" if short else " — target met")
            + "[/dim]\n"
        )


@app.command()
def stages(
    measure: Annotated[
        bool,
        typer.Option(
            "--measure",
            help="Count the shelf from the catalogue and the builds on disk into evals/shelf.json.",
        ),
    ] = False,
    out: Annotated[
        Path,
        typer.Option(help="Where builds live, read for a sentence length the catalogue lacks."),
    ] = Path("targum-out"),
    videos: Annotated[
        Path | None,
        typer.Option(help="The curated video shelf. Defaults to TARGUM_VIDEO_DIR's."),
    ] = None,
) -> None:
    """How far along each language is: the word it wears, the one it has earned, and what
    stands between (design.md §12, "A badge is a promise, checked", 2026-10-12).

    Reads the code, the committed evals and the shelf snapshot; fetches nothing and spends
    nothing. With --measure, the shelf is counted first from the catalogue and the builds
    on disk and written to evals/shelf.json, which is what the test and this table read.
    """
    from datetime import date

    from . import stages as standard

    if measure:
        from . import levelmap, spoken
        from .catalogue import everything
        from .video import store as video_store

        # The week's published issues too: modern Hebrew at three levels, which the
        # catalogue alone never counted (David, 2026-10-25).
        ladder, others = levelmap.split(everything())
        sentence = levelmap.Sentences(out, videos or video_store.root())

        def counted(entries: list[Any]) -> dict[str, levelmap.Shelf]:
            return levelmap.tally(
                entries, sentence=sentence, spoken=spoken.is_spoken, video=spoken.is_video
            )

        def floors(shelf: levelmap.Shelf) -> dict[str, Any]:
            return {
                level: standard.Floor(*pair) for level, pair in levelmap.cefr_rows(shelf).items()
            }

        shelves = counted(ladder)
        # The floors read the modern ladder; every other register is counted beside it and
        # held to none (design.md §12, "The floors count modern Hebrew", 2026-10-25).
        # A video is the second medium in any register, so the count of them is all of them.
        registers: dict[str, dict[str, Any]] = {}
        videos_by = {code: levelmap.videos(shelf) for code, shelf in shelves.items()}
        for register, entries in others.items():
            for code, shelf in counted(entries).items():
                registers.setdefault(code, {})[register] = floors(shelf)
                videos_by[code] = videos_by.get(code, 0) + levelmap.videos(shelf)
        standard.write_shelf(
            {code: floors(shelf) for code, shelf in shelves.items()},
            measured=date.today(),
            videos=videos_by,
            registers=registers,
        )
        console.print(f"[dim]Shelf counted into {standard.SHELF_SNAPSHOT}[/dim]")

    table = Table(title="How far along each language is", title_justify="left")
    table.add_column("Language")
    table.add_column("Wears")
    table.add_column("Earned")
    table.add_column("Short of what it wears")
    rows = {code: standard.report(code) for code in standard.DECLARED}
    for code, row in rows.items():
        worn = row["declared"].capitalize() + (
            f", kept until {row['review']}" if row["kept"] else ""
        )
        earned = row["earned"].capitalize() if row["earned"] else "nothing"
        short = "\n".join(row["shortfall"]) if row["shortfall"] else "nothing"
        table.add_row(code, worn, earned, short)
    console.print(table)

    # The registers off the modern ladder: counted, printed, and held to no floor
    # (design.md §12, "The floors count modern Hebrew", 2026-10-25).
    for code, row in rows.items():
        if not row["registers"]:
            continue
        held = Table(
            title=f"{code}: off the modern ladder (no floor; texts / recordings)",
            title_justify="left",
        )
        held.add_column("Register")
        for level in standard.CEFR_LEVELS:
            held.add_column(level)
        for register, levels in row["registers"].items():
            held.add_row(
                register,
                *("{} / {}".format(*levels.get(level, [0, 0])) for level in standard.CEFR_LEVELS),
            )
        console.print(held)

    # Each language's hard spots, and the register each is claimed in: a spot may be
    # declared out of one with the reason beside it (design.md §12, "Past Beta, the badge
    # drops", 2026-10-14; targum-internal#449).
    for code, row in rows.items():
        spots = row["spots"]
        if not spots:
            continue
        # Registers are Hebrew's: no other language has a second one on the shelf.
        registered = any(spot["said"] for spot in spots)
        listed = Table(title=f"{code}: hard spots", title_justify="left")
        listed.add_column("Spot")
        listed.add_column("Covered")
        listed.add_column("Practice")
        if registered:
            listed.add_column("Claimed in")
        for spot in spots:
            cells = [
                spot["name"],
                "yes" if spot["covered"] else "no",
                "yes" if spot["practice"] else "no",
            ]
            listed.add_row(*cells, *([spot["said"]] if registered else []))
        console.print(listed)


# Last in the file on purpose. `python -m targum.cli` runs this module top to bottom and
# then calls main(), so anything defined below the guard is not registered yet when the
# app is invoked — the parasha commands were added after it and `python -m targum.cli
# parasha` printed an empty command group while `targum parasha` worked. Keeping the
# guard at the end means a command appended in the ordinary way is registered whichever
# entry point is used.
if __name__ == "__main__":
    main()
