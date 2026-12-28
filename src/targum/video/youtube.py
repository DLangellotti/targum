"""The YouTube door: a named address list, and a binary that does the fetching.

`ingest/url.py` is targum's one outbound door and stays it: everything targum fetches
itself goes through its SSRF guard, its size cap and its redirect ceiling. This module
is a second door with its own name on it, and it opens differently — nothing here
fetches anything. The URL is handed to the yt-dlp binary, which resolves YouTube's own
CDN addresses inside its own process; there is no request of ours a guard could vet,
so the guard is the allowlist below: only addresses that are plainly YouTube's are
handed over at all.

The same posture as ffmpeg — a subprocess, not a Python dependency: one dependency not
taken is one that cannot break, and yt-dlp breaks on YouTube's schedule, not ours.

On what may be fetched: what a person downloads with their own tools on their own
machine is their business; the curated library only carries what the operator is
authorized to publish. That line is policy, not code — deliberately (2026-08-31).
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from ..errors import OffHere, TargumError, Unreachable
from . import MAX_VIDEO_BYTES, VIDEO_EDGE, ytdlp_available
from .remembered import DESCRIBED

log = logging.getLogger(__name__)

#: Addresses that are plainly YouTube's. A closed list, like the suffixes: the binary
#: would happily fetch a thousand other sites, and each of those is a decision nobody
#: made.
HOSTS = frozenset(
    {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"}
)

#: The one shape a video's home is written in. Every address in `HOSTS` names the same
#: video several ways — youtu.be, /shorts/, m. — and the reader carries exactly one,
#: because `test_render.py` allows outbound links by prefix and a prefix is one string.
WATCH = "https://www.youtube.com/watch?v="

#: Never more than the sidecar needs. The format is chosen at the download, because
#: fetching 1080p to throw three quarters of it away is paying twice.
#:
#: Both edges, not the height alone. A vertical film's height is its *long* side, so a
#: height cap of 480 bought 270×480 — a Short delivered a quarter the width of the
#: landscape films beside it, and unreadable wherever one has words on screen. Capping
#: both edges at the same number admits 854×480 and 480×854 and refuses 1280×720 and
#: 1080×1920, which is the rule that was meant all along.
_FITS = f"[width<={VIDEO_EDGE}][height<={VIDEO_EDGE}]"
#:
#: And the audio the film was made in. YouTube now dubs videos into English by machine and
#: marks one of the tracks "(default)", and which one it marks changes from one request to
#: the next: on 2026-12-15 the same Hebrew talk (JtYyti6zfTM) came down once with its
#: Hebrew and once with an English dub, so a reader learning Hebrew could have been handed
#: English to read along with. yt-dlp names the original track in its note ("Hebrew
#: original (default), medium"), so it is asked for first, and a video with no dubs, whose
#: notes say nothing of the kind, falls through to the best audio as before.
_ORIGINAL = "[format_note*=original]"
FORMAT = f"bv*{_FITS}+ba{_ORIGINAL}/bv*{_FITS}+ba/b{_FITS}/b"

#: Where YouTube is fetched *from*, and on a datacenter box the only thing that works.
#:
#: What was measured on 2026-09-04, in order, all on targum.page (Hetzner AS24940,
#: Falkenstein):
#:
#: * The same video answered `yt-dlp -J` on a laptop and came back "Sign in to confirm
#:   you're not a bot" on the box. So it is the address, not the video and not the binary.
#: * A JavaScript runtime and a proof-of-origin minter were both installed. Neither
#:   helped, together or apart.
#: * Every player client — tv, tv_simply, web_safari, mweb, web_embedded, android, ios —
#:   failed, and so did `jNQXAC9IVRw` ("Me at the zoo", 2005, no restrictions), which is
#:   the control that rules out anything about the video.
#: * `-4` and `-6` both failed, so it is the whole address and not one family of it.
#:
#: YouTube has flagged the range, which is what Hetzner is known for. Nothing that runs
#: *on* the box can answer that; the fetch has to leave from somewhere else. So this is
#: the knob that matters, and every remaining option — a residential proxy, a tunnel to a
#: home line, a SOCKS exit on a machine that already works — is the same one line here.
#:
#: Not cookies. That would be a Google session living on the box, refreshed by hand,
#: fetching on behalf of strangers, with a ban as the failure mode. A proxy is an egress
#: and nothing else: no account, no identity, nothing to suspend. That is the whole
#: difference, and it is why this door is open and that one is not.
#:
#: Empty is a laptop, whose own address YouTube trusts. Anything yt-dlp understands
#: works: `socks5://127.0.0.1:1080`, `http://user:pass@host:port`.
YTDLP_PROXY_ENV = "TARGUM_YTDLP_PROXY"

#: A second egress, tried only after every route through the first has failed. Unset,
#: nothing is tried. Meant for a second pool or a second provider, so that one exhausted
#: account or one flagged range is not every YouTube paste refused (2026-09-18).
YTDLP_PROXY_BACKUP_ENV = "TARGUM_YTDLP_PROXY_BACKUP"

#: What yt-dlp says when this attempt was refused and the next may not be: a flagged exit,
#: a page cut short, a client YouTube stopped serving today. Anything else — "Private
#: video", "Video unavailable" — is a fact about the video, and a second route would only
#: be told it again, so nothing is retried on it.
TRANSIENT = (
    "Sign in to confirm",
    "page needs to be reloaded",
    "HTTP Error 403",
    "HTTP Error 429",
    "HTTP Error 5",
    "IncompleteRead",
    "timed out",
    "Connection reset",
    "Unable to download",
    "Unable to extract",
    "Requested format is not available",
    "No video formats found",
    "empty media response",
)

#: What YouTube says to an exit outside the countries a video is shown in. Through the
#: proxy that is a fact about the exit, not the video: the Israeli pool (`__cr.il`) is not
#: always Israeli, and on 2026-12-28 one of three tries of a Kan video from the box was
#: told it, between two that downloaded. So a route through a proxy asks again, and from
#: here, with no proxy, it is the answer.
ELSEWHERE = "not made this video available in your country"

#: The proof-of-origin token minter, kept because it is installed, correct, and free.
#:
#: It does not answer the block above and was never going to: a PO token answers "PO
#: token required" — missing formats, a 403 on a media URL — and the extractor never
#: reaches that stage on a flagged address. It is left wired because it costs nothing,
#: because it is the right thing to have once a working egress exists, and because
#: `preflight` can then say which of the two halves is missing.
#:
#: `bgutil-ytdlp-pot-provider` runs beside targum on the loopback and yt-dlp reaches it
#: through its own plugin. Named here rather than left to the plugin's default so that
#: the box's setting sits in `targum.env` with every other knob, and so `preflight` has
#: an address to knock on.
POT_PROVIDER_ENV = "TARGUM_POT_PROVIDER"

#: What a sentence has to be free of before a reader is shown it. yt-dlp's last line is
#: usually a fact about the video — "Private video.", "Video unavailable" — and better
#: than anything written here. Sometimes it is a note to whoever runs the binary, naming
#: flags to pass and wiki pages to read, and that is addressed to the operator: a reader
#: cannot pass `--cookies` to anything and design.md §6 does not answer questions nobody
#: asked. The tell is cheap and does not need a list of YouTube's refusals kept current.
_TO_THE_OPERATOR = (" --", "http://", "https://")

#: What yt-dlp says when the refusal came from our own way out — the residential proxy —
#: rather than from YouTube. Measured on the box on 2026-11-03, when the DataImpulse
#: account ran out of traffic: every video, "Me at the zoo" included, stopped on
#: `Tunnel connection failed: 407 TRAFFIC_EXHAUSTED (caused by ProxyError(...))`, and a
#: reader was told to upload the file instead, which was about as useful as telling them
#: the video was private. Nothing about the video can be learned from these, a second
#: route through the same proxy meets the same wall, and the reader's sentence is ours
#: (`EgressDown`).
PROXY_SIGNS = (
    "ProxyError",
    "Tunnel connection failed",
    "TRAFFIC_EXHAUSTED",
    "407 Proxy Authentication",
)

#: The proxy account itself is out, which nothing but a top-up fixes: the operator is
#: mailed (`alerts.credit_ran_out`), at most once per `alerts.CREDIT_REMIND`.
EXHAUSTED_SIGNS = ("TRAFFIC_EXHAUSTED",)

#: How long YouTube is taken to be out of reach after a proxy refusal, before one cheap
#: look (`reachable`) asks again. Ten minutes: long enough that the finds pool does not
#: offer a reader something the next press would refuse, short enough that a top-up is
#: noticed before anybody has to restart anything.
DOWN_S = 600.0

#: What the cheap look asks for: "Me at the zoo", 2005, no restriction of any kind, so a
#: refusal of it is about the way out and never about the video. Metadata only.
CONTROL = "https://www.youtube.com/watch?v=jNQXAC9IVRw"


class EgressDown(Unreachable):
    """Our way out to a video host refused — the proxy, out of traffic or down — so
    nothing was learned about the video. Said to a reader as ours, never as theirs."""


class Refused(TargumError):
    """The host would not give us this one video, after every route was tried.

    Distinct from `EgressDown`: this is about the video (private, gated, gone, or a bot
    check every route met), so a find that met it is taken out of the pool for everyone
    (`finds.pool.retire`) rather than offered to the next reader."""


#: What still works when YouTube will not answer, in the reader's terms. A video file
#: uploads through the same door a recording does, hosted included — so "YouTube links
#: are CLI-only" would be the wrong sentence here, and so would silence.
OTHER_DOOR = "You can upload the video file instead."

#: The username and password a proxy address is bought with, wherever one is written.
_USERINFO = re.compile(r"(?<=://)[^/@\s]+@")


def proxy() -> str:
    """Where YouTube is fetched from, or "" for from here."""
    return os.environ.get(YTDLP_PROXY_ENV, "").strip()


def pot_provider() -> str:
    """The token minter's address, or "" where there is none."""
    return os.environ.get(POT_PROVIDER_ENV, "").strip()


def backup_proxy() -> str:
    """The second egress, or "" where there is none."""
    return os.environ.get(YTDLP_PROXY_BACKUP_ENV, "").strip()


def _routes() -> list[list[str]]:
    """The ways YouTube is asked, in order, each tried only when the one before it was
    refused in a way the next might not be (`TRANSIENT`). Measured from the box on
    2026-09-18, through the proxy: the default client answers; the TV embedded player's
    client (`tv_embedded`, what an embedded video asks with) answered with every format;
    `android_vr` answered with one; `tv`, `web_safari`, `mweb` and `web_embedded` did not,
    and every Invidious and Piped instance was blocked, refused or down. The embed page
    itself carries no stream at all — unlike Instagram's — so the embed route is yt-dlp's
    embedded client rather than a page of ours.

    The same route twice first, because the proxy hands out a fresh exit per connection
    and a flagged exit is the commonest refusal of all.

    Then the same egress without the minter, where there is one. The minter keeps the
    integrity token it draws for about twelve hours, and about half the tokens it draws
    make googlevideo answer every media request with a 403 (bgutil-ytdlp-pot-provider
    #285, 2026-11-22). On 2026-12-15 a Hebrew talk came back "unable to download video
    data: HTTP Error 403" on every route from the box, which all carry the minter, and
    downloaded three times out of three through the same proxy from a laptop with no
    minter at all. So one bad token no longer closes YouTube for half a day.
    """
    base = _extra_args()
    routes = [base, base]
    if pot_provider():
        # Leaving the minter's address out is not enough: the plugin's own default is
        # this box's minter (127.0.0.1:4416), so a route "without" it still drew its
        # tokens. yt-dlp's own switch turns token fetching off (2026-12-28). YouTube's
        # alone: another host's extractor is never handed a `youtube:` argument.
        bare = [*_extra_args(minter=False), "--extractor-args", "youtube:fetch_pot=never"]
        # Twice, for the same reason as the first: a fresh exit each time. Measured from
        # the box on 2026-12-28, one try in three met a flagged exit or one abroad
        # whatever the minter did.
        routes += [bare, bare]
    routes += [
        [*base, "--extractor-args", "youtube:player_client=tv_embedded"],
        [*base, "--extractor-args", "youtube:player_client=android_vr"],
    ]
    if second := backup_proxy():
        # The same minter, a different egress: the first route's own `--proxy` is dropped.
        rest = base[2:] if base[:1] == ["--proxy"] else base
        routes.append(["--proxy", second, *rest])
    return routes


def _extra_args(*, minter: bool = True) -> list[str]:
    """Everything this box has to add to a yt-dlp command line, and nothing where it
    has to add nothing — an unset knob must not become a flag, because a flag naming a
    proxy that is not listening is a fetch that fails on a machine where it worked.

    The egress is every door's; the minter is YouTube's alone, and another host's
    extractor is not handed an argument addressed to a plugin it never loads."""
    args = []
    if where := proxy():
        args += ["--proxy", where]
    if minter and (provider := pot_provider()):
        args += ["--extractor-args", f"youtubepot-bgutilhttp:base_url={provider}"]
    return args


def is_youtube(url: str) -> bool:
    """Whether this address names one YouTube video."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    if host not in HOSTS:
        return False
    if host == "youtu.be":
        return len(parsed.path) > 1
    if parsed.path.startswith(("/playlist", "/feed", "/channel", "/@", "/c/", "/user/")):
        # One video at a time. A playlist is a queue of separate decisions, and a
        # channel is somebody's whole shelf.
        raise TargumError(
            "We can take one video at a time.",
            "Paste the address of a single video.",
            key="video.one-at-a-time",
        )
    return parsed.path.startswith(("/watch", "/shorts/", "/live/"))


def video_id(url: str) -> str:
    """The video's own id, or "" for anything that is not one YouTube video."""
    try:
        if not is_youtube(url):
            return ""
    except TargumError:
        return ""
    parsed = urlparse(url)
    if parsed.path.startswith("/watch"):
        found = parse_qs(parsed.query).get("v") or [""]
        return found[0]
    # youtu.be/<id>, /shorts/<id>, /live/<id>: the id is the last step of the path.
    return parsed.path.rstrip("/").rsplit("/", 1)[-1]


def watch_url(url: str) -> str:
    """The canonical address of the video this one names, or "".

    What the reader links home to. One shape for every spelling, so the page's one
    outbound address is the one the allowlist pins, and so `&t=` can be appended
    without asking whether the address already carries a query.
    """
    found = video_id(url)
    return f"{WATCH}{found}" if found else ""


def fetch(url: str, into: Path) -> Path:
    """The video, fetched by yt-dlp into the workspace as `source.mp4`.

    Merged to mp4 whatever YouTube served, so the workspace holds the one container
    the rest of the pipeline expects to find as `source.*`.
    """
    if not is_youtube(url):
        raise TargumError(
            "We couldn't find a YouTube video at that address.", key="video.no-youtube-video"
        )
    return fetch_through(
        url, into, refused="YouTube wouldn't give us that video.", routes=_routes()
    )


def fetch_through(
    url: str,
    into: Path,
    *,
    refused: str,
    minter: bool = True,
    again: tuple[str, ...] = (),
    door: str = OTHER_DOOR,
    carry: bool = True,
    asking: tuple[str, ...] = (),
    routes: list[list[str]] | None = None,
) -> Path:
    """The fetch every named door shares, once that door has vetted the address.

    Nothing here asks what the address is — that is the caller's allowlist, and it has
    already answered. What is shared is everything after: the format, the caps, the
    egress, the container, and what a reader is told when the binary stops.
    """
    into.mkdir(parents=True, exist_ok=True)
    target = into / "source.mp4"
    run_ytdlp(
        [
            "yt-dlp",
            "-f",
            FORMAT,
            "--max-filesize",
            str(MAX_VIDEO_BYTES),
            "--no-playlist",
            "--merge-output-format",
            "mp4",
            # And when nothing was merged — a single-file webm was best — remux
            # it into the one container the pipeline looks for.
            "--remux-video",
            "mp4",
            # The video's own title and channel, written into the container's tags.
            # `ingest/audio.py` reads exactly those two and nothing else: without
            # them a fetched video is titled after its file, which is its id, and
            # arrives with no byline at all. A curated import under CC BY has to
            # name who made it, and this is where the name is available.
            "--embed-metadata",
            "-o",
            str(into / "source.%(ext)s"),
            # Whatever the door adds of its own, ahead of the address.
            *asking,
            url,
        ],
        # Two hours: a 4 GB cap at ordinary speeds is minutes, and a stream of
        # unknown size — a live, a stall — must not record the operator's disk
        # until somebody notices.
        timeout=7200,
        late="yt-dlp ran for two hours without finishing, so it was stopped.",
        refused=refused,
        minter=minter,
        again=again,
        door=door,
        carry=carry,
        routes=routes,
    )
    if not target.is_file():
        raise TargumError("yt-dlp fetched nothing it could merge to mp4.")
    if target.stat().st_size > MAX_VIDEO_BYTES:
        target.unlink()
        raise TargumError("That video is over 4 GB. Try a shorter one.", key="video.over-four-gb")
    return target


def _said(error: subprocess.CalledProcessError) -> str:
    """yt-dlp's own sentence, where it is one a reader can be shown. Otherwise "".

    The binary's last line is usually the honest one — an age gate, a private video, a
    region block — and better than anything written here, so it is carried where it is
    a fact about the video. Where it is a note to whoever runs the binary it is dropped,
    because the alternative is what a reader was shown on 2026-09-04: a paragraph naming
    `--cookies-from-browser` and two GitHub wiki pages, on a page whose only other words
    are "Drop a book, an article, or a recording".
    """
    said = (error.stderr or b"").decode("utf-8", "replace").strip().splitlines()
    for line in reversed(said):
        # Only what yt-dlp itself called an error. Reading past it to the line above
        # would hand a reader a WARNING as the reason the import stopped, which is a
        # different untruth from the one being fixed.
        if not line.startswith("ERROR:"):
            continue
        sentence = line.removeprefix("ERROR:").strip()
        return sentence if not any(tell in sentence for tell in _TO_THE_OPERATOR) else ""
    return ""


def _logged(error: subprocess.CalledProcessError) -> str:
    """yt-dlp's own reason, written to the journal for whoever runs the box.

    What `_said` drops for the reader is exactly what the operator needs. On 2026-09-13 a
    paste failed through the proxy with "Sign in to confirm you're not a bot" from a
    flagged exit, and the journal held nothing: the diagnosis had to be rebuilt from a
    laptop with the service's command line (targum-internal#205). So every ERROR line is
    logged, or the last line where there is none — never the command, which carries the
    proxy, and with any username and password in an address taken out.
    """
    said = [
        line.strip()
        for line in (error.stderr or b"").decode("utf-8", "replace").splitlines()
        if line.strip()
    ]
    # An ERROR line with nothing after it is not a reason: on 2026-11-03 the journal said
    # "ERROR:  / ERROR:" for a fetch that the proxy had refused, and the operator learned
    # nothing. Then the last lines yt-dlp said at all, warnings included, are the reason.
    lines = [
        line for line in said if line.startswith("ERROR:") and line.removeprefix("ERROR:").strip()
    ] or said[-3:]
    reason = " / ".join(lines) or f"exit {error.returncode} and nothing on stderr"
    where = proxy()
    if where:
        reason = reason.replace(where, _USERINFO.sub("***@", where))
    reason = _USERINFO.sub("***@", reason)
    address = error.cmd[-1] if isinstance(error.cmd, list | tuple) and error.cmd else ""
    log.warning("yt-dlp stopped on %s: %s", address, reason)
    return reason


def _refusal(
    error: subprocess.CalledProcessError,
    fallback: str,
    door: str = OTHER_DOOR,
    *,
    carry: bool = True,
) -> TargumError:
    """What the reader is told when yt-dlp stopped.

    The hint rides only targum's own sentence. "Private video." is already the whole
    answer and naming a second door after it answers a question nobody asked; a reader
    who has just been told something vague is the one who needs to know what else works.
    What the reader is not told goes to the journal (`_logged`).

    `carry=False` is for a host whose own sentences are addressed to somebody logged in
    — Instagram's are "check if this post is accessible in your browser without being
    logged-in" — where targum's sentence and the other door are the better answer.
    """
    _logged(error)
    sentence = _said(error) if carry else ""
    return Refused(sentence) if sentence else Refused(fallback, door)


def _egress_down(error: subprocess.CalledProcessError, host: str) -> EgressDown:
    """What the reader is told when the proxy refused, after the journal, the pool and,
    where the account ran out, the operator have been told."""
    reason = _logged(error)
    mark_down()
    if any(sign in reason for sign in EXHAUSTED_SIGNS):
        from .. import alerts

        alerts.credit_ran_out("The residential proxy (TARGUM_YTDLP_PROXY)", reason)
    return _unreached(host)


def _unreached(host: str) -> EgressDown:
    return EgressDown(
        f"We can't reach {host} right now. Try again later.",
        key="video.egress-down",
        service=host,
        via="proxy",
    )


def _proxied(said: str) -> bool:
    return any(sign in said for sign in PROXY_SIGNS)


# --- whether YouTube is in reach (2026-11-03) ------------------------------------------
#
# Shared by every thread of the process. Set by a proxy refusal (`_egress_down`), cleared
# by any yt-dlp run that answers, and after `DOWN_S` by one cheap look at `CONTROL`, run
# in the background so no request waits on it. Kept in memory: a restart forgets it, and
# the first refusal after the restart learns it again.


class _Reach:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.until = 0.0
        self.looking = False


_REACH = _Reach()


def mark_down() -> None:
    with _REACH.lock:
        _REACH.until = _clock() + DOWN_S


def mark_up() -> None:
    with _REACH.lock:
        _REACH.until = 0.0


def reachable() -> bool:
    """Whether YouTube may be offered: False for `DOWN_S` after a proxy refusal, then
    False until one look at `CONTROL` has answered. Never waits on the network."""
    with _REACH.lock:
        if not _REACH.until:
            return True
        if _clock() < _REACH.until or _REACH.looking:
            return False
        _REACH.looking = True
    threading.Thread(target=_look_again, name="youtube-reach", daemon=True).start()
    return False


def ensure_reachable(host: str = "YouTube") -> None:
    """`EgressDown` while YouTube is out of reach (`reachable`), and nothing otherwise."""
    if not reachable():
        raise _unreached(host)


def _look_again() -> None:
    """One metadata-only run at the control video through the same egress a build uses.
    It answers: in reach. The proxy refuses again: another `DOWN_S`. Anything else is
    YouTube talking, which means the way out works."""
    try:
        argv = ["yt-dlp", "--simulate", "--no-playlist", *_extra_args(), CONTROL]
        try:
            subprocess.run(argv, capture_output=True, check=True, timeout=60)
        except subprocess.CalledProcessError as error:
            if _proxied((error.stderr or b"").decode("utf-8", "replace")):
                mark_down()
                return
        except (OSError, subprocess.TimeoutExpired):
            mark_down()
            return
        mark_up()
    finally:
        with _REACH.lock:
            _REACH.looking = False


def _run(argv: list[str], *, timeout: int) -> subprocess.CompletedProcess[bytes]:
    if not is_youtube(argv[-1]):
        raise TargumError(
            "We couldn't find a YouTube video at that address.", key="video.no-youtube-video"
        )
    return run_ytdlp(
        argv,
        timeout=timeout,
        refused="YouTube wouldn't tell us about that video.",
        routes=_routes(),
    )


def run_ytdlp(
    argv: list[str],
    *,
    timeout: int,
    refused: str,
    minter: bool = True,
    again: tuple[str, ...] = (),
    door: str = OTHER_DOOR,
    carry: bool = True,
    late: str = "yt-dlp did not answer in time, so it was stopped.",
    routes: list[list[str]] | None = None,
    deadline: float | None = None,
    host: str = "YouTube",
) -> subprocess.CompletedProcess[bytes]:
    """The binary, run once the caller's allowlist has passed the address at the end.

    `routes` are the arguments each attempt adds — an egress, a client — tried in order,
    and the next only when yt-dlp's refusal is one a different route might not get
    (`TRANSIENT`, or the door's own `again`). Unnamed, it is this box's egress once, or
    twice where the door named something worth a second exit: the proxy hands out a
    fresh address per connection, so a second process is a second exit.

    `deadline` is a time on `_clock` that every route together must finish by: each
    attempt is given what is left of it or `timeout`, whichever is less, and a lookup
    that runs out is told `host` is slow (`_slow`) rather than waiting out the rest.
    """
    usable, hint = ytdlp_available()
    if not usable:
        raise OffHere("yt-dlp is not installed.", hint)
    if routes is None:
        routes = [_extra_args(minter=minter)] * (2 if again else 1)
    tells = (*TRANSIENT, *again)
    routes = list(routes)
    attempt = 0
    while attempt < len(routes):
        route = routes[attempt]
        attempt += 1
        # Ahead of the address, which the caller read off the end and which yt-dlp wants
        # last of all.
        asked = [*argv[:-1], *route, argv[-1]]
        allowed: float = timeout
        if deadline is not None:
            left = deadline - _clock()
            if left <= 0:
                log.warning("yt-dlp ran out of its budget on %s before route %d", argv[-1], attempt)
                raise _slow(host)
            allowed = min(float(timeout), left)
        try:
            done = subprocess.run(asked, capture_output=True, check=True, timeout=allowed)
            mark_up()
            return done
        except OSError as error:
            raise OffHere("yt-dlp is not installed.", hint) from error
        except subprocess.TimeoutExpired as error:
            if allowed < timeout:
                log.warning("yt-dlp ran out of its budget on %s on route %d", argv[-1], attempt)
                raise _slow(host) from error
            raise TargumError(late) from error
        except subprocess.CalledProcessError as error:
            said = (error.stderr or b"").decode("utf-8", "replace")
            if _proxied(said):
                # The same proxy on the next route meets the same wall; only a route
                # through another egress (`backup_proxy`) is worth asking.
                proxy_now = _proxy_of(route)
                later = [
                    at for at in range(attempt, len(routes)) if _proxy_of(routes[at]) != proxy_now
                ]
                if not later:
                    raise _egress_down(error, host) from error
                _logged(error)
                log.info("the proxy refused on %s; trying route %d", argv[-1], later[0] + 1)
                routes = [*routes[:attempt], *routes[later[0] :]]
                continue
            elsewhere = ELSEWHERE in said and bool(_proxy_of(route))
            if attempt < len(routes) and (elsewhere or any(tell in said for tell in tells)):
                _logged(error)
                log.info("yt-dlp was refused on %s; trying route %d", argv[-1], attempt + 1)
                continue
            raise _refusal(error, refused, door, carry=carry) from error
    raise AssertionError("unreachable")  # pragma: no cover - the loop returns or raises


def _proxy_of(route: list[str]) -> str:
    """The egress a route leaves through, or "" for from here."""
    for at, arg in enumerate(route[:-1]):
        if arg == "--proxy":
            return route[at + 1]
    return ""


def info_language(media: Path) -> str:
    """The language yt-dlp's `--write-info-json` sidecar names for this file, or "".

    `<stem>.info.json` beside the video is where yt-dlp leaves it. Nothing is fetched:
    a video that arrived without one names nothing, and the build says so.
    """
    sidecar = media.with_name(f"{media.stem}.info.json")
    try:
        info = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    tag = str(info.get("language") or "") if isinstance(info, dict) else ""
    head = tag.split("-")[0].lower()
    return {"iw": "he", "ji": "yi"}.get(head, head) if head.isalpha() else ""


#: What a lookup tells YouTube's extractor to leave out (2026-10-06). `skip=dash,hls`
#: stops it fetching the DASH and HLS manifests, which are further requests through the
#: proxy after the player answer, for formats a lookup never downloads.
#:
#: Checked against yt-dlp's source (2026.08.19, `extractor/youtube/_video.py`) rather
#: than assumed, because the one thing that must survive is the audio track's language:
#:
#: * A format's `language` is set from the player answer's `audioTrack` on the https
#:   formats (`get_language_code_and_preference`), and for a one-track video from the
#:   ASR caption track's language (`set_audio_lang_from_orig_subs_lang`). Neither reads a
#:   manifest. The manifests' own formats repeat the same tracks.
#: * Subtitles come from the player answer's caption tracks; a manifest contributes
#:   subtitles only for a live stream, which has no length and is refused anyway.
#: * Duration, title and licence are off the player answer and the watch page.
#:
#: Measured on 2026-10-06 from a laptop: "Me at the zoo" gave 24 formats and 16 with
#: the skip — the eight HLS ones — and the same duration, licence, subtitle languages
#: and audio tags; a Khan Academy Hebrew lesson gave the same answer at 2.7 s rather
#: than 4.6 s. Not `player_skip=webpage`: the licence is read off the watch page.
#: Not `translated_subs`: it is only built for `--write-auto-subs`, which `-J` is not.
SLIM = "skip=dash,hls"


def _slimmed(routes: list[list[str]]) -> list[list[str]]:
    """Each route with `SLIM` folded into its own `youtube:` extractor arguments.

    Folded in, not added beside: yt-dlp keeps one set of arguments per extractor and a
    second `--extractor-args youtube:…` replaces the first (`_dict_from_options_callback`
    with `multiple_keys=False`), so a route asking for `player_client=tv_embedded` would
    otherwise silently drop the skip, or the skip drop the client.
    """
    slimmed = []
    for route in routes:
        asked = list(route)
        for at, arg in enumerate(asked[:-1]):
            if arg == "--extractor-args" and asked[at + 1].startswith("youtube:"):
                asked[at + 1] = f"{asked[at + 1]};{SLIM}"
                break
        else:
            asked += ["--extractor-args", f"youtube:{SLIM}"]
        slimmed.append(asked)
    return slimmed


#: The longest a lookup may take, every route together, in seconds (2026-10-06).
#:
#: A lookup is somebody waiting: a host's `describe_source` with a reader watching the
#: conversation, or a quote, which a host's `quote_build` and the /add page both make
#: inside the request. Each attempt was allowed 120 s and there are up to five routes,
#: so a bad hour on the proxy held a reader for minutes with nothing said. Twenty
#: seconds covers a first route that answers and a second after a flagged exit, which is
#: what the box sees on a normal day; past it the reader is told YouTube is slow and to
#: try again in a minute (`SLOW`), which is true and something they can do.
#:
#: The lookup's alone. A build's own fetch keeps its two hours.
LOOKUP_S = 20.0

#: The clock a budget is measured on, here so a test can stand in for it.
_clock = time.monotonic


def _slow(host: str) -> TargumError:
    """What a reader is told when a lookup ran out of time."""
    return TargumError(
        f"{host} is slow right now. Try again in a minute.", key="video.slow", host=host
    )


def describe(url: str, *, within: float | None = LOOKUP_S) -> dict[str, Any]:
    """What yt-dlp knows about the video without fetching it: `yt-dlp -J`.

    Duration, a language tag per format, which subtitle tracks somebody wrote and
    which YouTube guessed, and the licence the uploader set. This is what
    `screen.from_ytdlp` reads, and it is metadata only — a few hundred kilobytes of
    JSON, never the video.

    Remembered by the video's id (`remembered.DESCRIBED`), so the quote that follows a
    host's `describe_source` on the same link answers without asking YouTube again.
    Given `within` seconds for every route together (`LOOKUP_S`); `None` is no budget
    beyond each attempt's own cap.
    """
    if not is_youtube(url):
        raise TargumError(
            "We couldn't find a YouTube video at that address.", key="video.no-youtube-video"
        )
    return DESCRIBED.through(f"youtube:{video_id(url)}", lambda: _asked(url, within))


def _asked(url: str, within: float | None) -> dict[str, Any]:
    """`describe`, asked rather than remembered: the Data API first, yt-dlp after."""
    deadline = None if within is None else _clock() + within
    answered = from_data_api(video_id(url), deadline)
    if answered is not None:
        return answered
    done = run_ytdlp(
        ["yt-dlp", "-J", "--no-playlist", "--skip-download", url],
        timeout=120,
        refused="YouTube wouldn't tell us about that video.",
        routes=_slimmed(_routes()),
        deadline=deadline,
    )
    try:
        answer: dict[str, Any] = json.loads(done.stdout.decode("utf-8", "replace"))
    except json.JSONDecodeError as error:
        raise TargumError("yt-dlp answered with something that is not JSON.") from error
    return answer


# --- the Data API, before yt-dlp (2026-10-06) ------------------------------------------
#
# YouTube refuses the box's address, so every `yt-dlp -J` leaves through the residential
# proxy: seconds when the exit is clean, a retry when it is flagged, and a minute on a bad
# day. YouTube's Data API is a different door into the same facts. It is Google's API,
# asked with targum's key, it does not care which address asks, and it answers in a
# quarter of a second. Measured from a laptop on 2026-10-06: `videos.list` 0.25 s and
# `captions.list` 0.4–0.5 s, against 2.7–4.6 s for `yt-dlp -J` with no proxy at all.
#
# **It answers what a lookup asks.** `screen.from_ytdlp` reads five things, and each has
# an API field:
#
# * length — `contentDetails.duration`, ISO 8601; `P0D` for a live stream or a premiere,
#   which is 0 here as it is from yt-dlp, and refused the same way;
# * title — `snippet.title`;
# * licence — `status.license`: `creativeCommon` is YouTube's one CC licence, said in the
#   words yt-dlp uses for it, and `youtube` is the standard licence, for which yt-dlp
#   says nothing at all (measured on "Me at the zoo"), so nothing is said here either;
# * which subtitle tracks somebody wrote — `captions.list`, `trackKind: standard`. It
#   takes a plain API key for a public video: Google's reference lists OAuth scopes for
#   it, but listing (not downloading) works with a key, checked live on 2026-10-06 — a
#   Khan Academy Hebrew lesson gave `iw standard`, "Me at the zoo" gave `de standard`,
#   `en asr`, `en standard`, and nine Hebrew news uploads gave `asr` tracks only, each
#   with `contentDetails.caption` "false". 50 quota units a call.
# * the audio track's language — the `asr` track's language. That is where yt-dlp gets
#   it for an ordinary one-track video (`set_audio_lang_from_orig_subs_lang`, from the
#   same caption list), so the two doors agree. Not `snippet.defaultAudioLanguage`: that
#   is what the uploader set, and the Khan Academy Hebrew lesson above, spoken in Hebrew,
#   says `en`. A video with several dubbed audio tracks is the one thing the API cannot
#   see; it reads as its spoken language, which is the original track.
#
# **Anything it cannot answer goes to yt-dlp, which answers it as before**: no key, a
# refused or exhausted key, Google not answering in time, no such video (a private one
# is invisible to a key), or a video the build's own fetch might not get — age-gated,
# region-blocked, not public, not processed. yt-dlp's refusal for those is the true one,
# and the build is going to meet it anyway.
#
# **The door.** `ingest/url.py` vets addresses a reader brought; this asks one literal
# https host and two literal paths, the way `video/discover.py` and `google.py` do, and
# the only thing a reader contributes is an id that has to be eleven characters of
# YouTube's alphabet first. The box has no outbound allowlist to add googleapis.com to:
# its firewall closes one inbound port and nothing else (`deploy/nftables-targum.conf`).
# The key is in the query string, as Google asks for it, so no address of this door is
# ever logged — only the id and Google's one-word reason.
#
# **Quota.** 51 units a lookup against 10,000 a day — about 190 lookups, before the
# hour's memory (`remembered.py`) and shared with `video/discover.py`'s runs from the
# laptop on the same key. Run out, and Google says `quotaExceeded`: the API is left
# alone for `API_REST_S` and yt-dlp answers meanwhile, as it did before any of this.

#: The key, kept in 1Password and written into the box's environment by `deploy.sh`
#: (`deploy/box.env.op`). The same name `video/discover.py` reads.
API_KEY_ENV = "TARGUM_YOUTUBE_API_KEY"

#: The one host and the two things asked of it.
DATA_API = "https://www.googleapis.com/youtube/v3"

#: The longest one call may take. Google answers in a quarter of a second; a call that
#: has not answered in four is not going to answer usefully, and yt-dlp still has the
#: rest of the budget.
API_TIMEOUT_S = 4.0

#: How long the API is left alone after Google refuses the key itself — out of quota, or
#: a key that is wrong — rather than one video.
API_REST_S = 600.0

#: What yt-dlp says for YouTube's one Creative Commons licence, word for word, so the
#: licence row reads the same whichever door answered.
CC_BY_SAID = "Creative Commons Attribution license (reuse allowed)"

#: What a YouTube video id is: eleven characters of YouTube's URL-safe alphabet.
_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")

#: Google's reasons that are about the key or the project rather than the video.
_KEY_REFUSED = frozenset(
    {
        "quotaExceeded",
        "dailyLimitExceeded",
        "rateLimitExceeded",
        "keyInvalid",
        "keyExpired",
        "accessNotConfigured",
        "forbidden",
        "ipRefererBlocked",
    }
)


class _Rest:
    """When the API may next be asked, shared by every thread."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.until = 0.0

    def resting(self) -> bool:
        with self.lock:
            return _clock() < self.until

    def start(self) -> None:
        with self.lock:
            self.until = _clock() + API_REST_S


_REST = _Rest()


class _NotAnswered(Exception):
    """The Data API did not answer this; yt-dlp will be asked instead."""


def _api(path: str, query: dict[str, str], key: str, deadline: float | None) -> dict[str, Any]:
    """One GET to the Data API, or `_NotAnswered` with Google's one-word reason."""
    allowed = API_TIMEOUT_S
    if deadline is not None:
        allowed = min(allowed, deadline - _clock())
        if allowed <= 0:
            raise _NotAnswered("no time left")
    address = f"{DATA_API}/{path}?{urllib.parse.urlencode({**query, 'key': key})}"
    request = urllib.request.Request(address, headers={"Accept": "application/json"})  # noqa: S310
    try:
        # A literal https host and path; nothing in it a reader typed but a checked id.
        with urllib.request.urlopen(request, timeout=allowed) as answer:  # noqa: S310
            loaded = json.loads(answer.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            said = json.loads(error.read().decode("utf-8", "replace"))
            reasons = [str(one.get("reason")) for one in said["error"]["errors"]]
        except Exception:  # noqa: BLE001 - a refusal without Google's body is still one
            reasons = []
        if _KEY_REFUSED & set(reasons):
            _REST.start()
        raise _NotAnswered(f"HTTP {error.code} {','.join(reasons)}".strip()) from None
    except Exception as error:  # noqa: BLE001 - timeouts, resets, bad JSON: all one answer
        # The type alone: a URLError's text can carry the address, and the address
        # carries the key.
        raise _NotAnswered(type(error).__name__) from None
    if not isinstance(loaded, dict):
        raise _NotAnswered("not a JSON object")
    return loaded


def _why_not(item: dict[str, Any]) -> str:
    """Why this video is one for yt-dlp to answer rather than the API, or "".

    Each is a video the build's fetch might be refused, where yt-dlp's own sentence is
    the true answer and the API's tidy one would price something nobody can fetch.
    """
    status = item.get("status") or {}
    details = item.get("contentDetails") or {}
    if status.get("privacyStatus") not in ("public", "unlisted"):
        return f"privacy {status.get('privacyStatus')}"
    if status.get("uploadStatus") != "processed":
        return f"upload {status.get('uploadStatus')}"
    if (details.get("contentRating") or {}).get("ytRating") == "ytAgeRestricted":
        return "age-restricted"
    if details.get("regionRestriction"):
        return "region-restricted"
    return ""


def from_api_answer(item: dict[str, Any], tracks: list[dict[str, Any]]) -> dict[str, Any]:
    """A `videos.list` item and its `captions.list` tracks, in `yt-dlp -J`'s keys.

    Only the keys something reads: `screen.from_ytdlp`'s five and the ones a post card
    or the journal might, so every caller is unchanged whichever door answered.
    """
    from .discover import seconds

    found = str(item.get("id") or "")
    snippet = item.get("snippet") or {}
    details = item.get("contentDetails") or {}
    status = item.get("status") or {}
    written: list[str] = []
    heard = ""
    for track in tracks:
        said = track.get("snippet") or {}
        language = str(said.get("language") or "")
        if not language or said.get("status") == "failed":
            continue
        kind = said.get("trackKind")
        if kind == "standard" and language not in written:
            written.append(language)
        elif kind == "asr" and not heard:
            heard = language
    return {
        "id": found,
        "title": str(snippet.get("title") or ""),
        "duration": seconds(str(details.get("duration") or "")) or None,
        "webpage_url": f"{WATCH}{found}",
        "license": CC_BY_SAID if status.get("license") == "creativeCommon" else None,
        "channel": snippet.get("channelTitle"),
        "channel_id": snippet.get("channelId"),
        "uploader": snippet.get("channelTitle"),
        "description": snippet.get("description"),
        # One audio "format", standing for the track whose language YouTube heard. A
        # lookup reads formats for their language and nothing else.
        "formats": (
            [{"format_id": "data-api", "acodec": "unknown", "vcodec": "none", "language": heard}]
            if heard
            else []
        ),
        "subtitles": {language: [] for language in written},
        "automatic_captions": {heard: []} if heard else {},
        "extractor_key": "Youtube",
        "answered_by": "youtube-data-api",
    }


def from_data_api(found: str, deadline: float | None = None) -> dict[str, Any] | None:
    """What the Data API says about video `found`, in `yt-dlp -J`'s shape, or None
    where yt-dlp should be asked instead (see the note above)."""
    key = os.environ.get(API_KEY_ENV, "").strip()
    if not key or not _VIDEO_ID.fullmatch(found or "") or _REST.resting():
        return None
    try:
        listed = _api(
            "videos", {"part": "contentDetails,snippet,status", "id": found}, key, deadline
        )
        items = [one for one in listed.get("items") or [] if isinstance(one, dict)]
        if not items:
            log.info("the Data API has no public video %s; asking yt-dlp", found)
            return None
        if why := _why_not(items[0]):
            log.info("the Data API passed %s to yt-dlp: %s", found, why)
            return None
        try:
            tracks = _api("captions", {"part": "snippet", "videoId": found}, key, deadline)
        except _NotAnswered:
            if (items[0].get("contentDetails") or {}).get("caption") != "false":
                raise
            # No track anybody wrote, Google says, so the subtitle question is answered;
            # only the heard language is lost, and yt-dlp is often silent on it too.
            tracks = {}
    except _NotAnswered as reason:
        log.info("the Data API did not answer for %s (%s); asking yt-dlp", found, reason)
        return None
    caption_tracks = [one for one in tracks.get("items") or [] if isinstance(one, dict)]
    return from_api_answer(items[0], caption_tracks)


def fetch_subtitles(url: str, into: Path, languages: tuple[str, ...] = ("he", "iw")) -> Path:
    """The manual subtitle track in one of these languages, written into `into`.

    Manual only: `--write-auto-subs` is not passed, because a track YouTube guessed
    is not a transcript anybody checked, and the screen is looking for exactly the
    mismatch a guess would paper over. SRT first, then VTT — both parse the same.
    """
    into.mkdir(parents=True, exist_ok=True)
    _run(
        [
            "yt-dlp",
            "--skip-download",
            "--no-playlist",
            "--write-subs",
            "--sub-langs",
            ",".join(languages),
            "--sub-format",
            "srt/vtt/best",
            "-o",
            str(into / "%(id)s.%(ext)s"),
            url,
        ],
        timeout=300,
    )
    written = sorted(p for p in into.iterdir() if p.suffix.lower() in (".srt", ".vtt"))
    if not written:
        raise TargumError(
            "That video has no subtitle track anybody wrote in " + ", ".join(languages) + "."
        )
    return written[0]


def subtitles_for_finding(
    url: str, into: Path, languages: tuple[str, ...] = ("he", "iw")
) -> tuple[Path | None, dict[str, Any]]:
    """The subtitle track somebody wrote in one of these languages, and what yt-dlp
    said about the video, for the nightly YouTube finds (targum-internal#620).

    Only the track and the player's answer: `--skip-download`, so no picture and no sound
    crosses the proxy. Manual tracks only, as `fetch_subtitles`: a find is offered on the
    words a person wrote, never on YouTube's guess. The info JSON is read for its
    `age_limit` and thrown away with the folder by the caller. The track is None where
    the video has no such track, which is an answer, not a failure.
    """
    into.mkdir(parents=True, exist_ok=True)
    _run(
        [
            "yt-dlp",
            "--skip-download",
            "--no-playlist",
            "--write-subs",
            "--write-info-json",
            "--sub-langs",
            ",".join(f"{language}.*" for language in languages),
            "--sub-format",
            "srt/vtt/best",
            "-o",
            str(into / "%(id)s.%(ext)s"),
            url,
        ],
        timeout=120,
    )
    info: dict[str, Any] = {}
    for file in into.glob("*.info.json"):
        try:
            loaded = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(loaded, dict):
            info = loaded
            break
    written = sorted(p for p in into.iterdir() if p.suffix.lower() in (".srt", ".vtt"))
    return (written[0] if written else None), info
