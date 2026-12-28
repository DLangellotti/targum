"""The YouTube door: a closed address list, and a binary that does the fetching."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from targum.errors import TargumError
from targum.video import youtube


def test_a_single_video_address_is_recognised() -> None:
    for url in (
        "https://www.youtube.com/watch?v=abc123",
        "https://youtube.com/watch?v=abc123",
        "https://m.youtube.com/watch?v=abc123",
        "https://youtu.be/abc123",
        "https://www.youtube.com/shorts/abc123",
        "https://www.youtube.com/live/abc123",
    ):
        assert youtube.is_youtube(url), url


def test_everything_else_is_not(monkeypatch) -> None:
    for url in (
        "https://example.com/watch?v=abc123",
        "https://vimeo.com/12345",
        "https://www.youtube.com.evil.example/watch?v=abc",
        "ftp://youtube.com/watch?v=abc",
        "https://youtu.be/",
        "sefaria:Ruth",
        "talk.mp4",
    ):
        assert not youtube.is_youtube(url), url


def test_a_playlist_is_refused_by_name() -> None:
    """A playlist is a queue of separate decisions, and a channel is a whole shelf."""
    for url in (
        "https://www.youtube.com/playlist?list=PL123",
        "https://www.youtube.com/channel/UC123",
        "https://www.youtube.com/@somebody",
        "https://www.youtube.com/user/somebody",
    ):
        with pytest.raises(TargumError, match="one video at a time"):
            youtube.is_youtube(url)


def test_fetch_pins_the_arguments_that_guard_it(monkeypatch, tmp_path: Path) -> None:
    """The ceiling, the single video, and the modest format are decided at the
    download, not after it — fetching 1080p to throw away is paying twice."""
    argv: list[str] = []

    def pretend(args, **kwargs):
        argv.extend(args)
        (tmp_path / "source.mp4").write_bytes(b"film")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(youtube.subprocess, "run", pretend)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    got = youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert got == tmp_path / "source.mp4"
    assert "--no-playlist" in argv
    assert "--max-filesize" in argv
    assert "--merge-output-format" in argv and "mp4" in argv
    # Both edges, not the height alone (2026-09-17). A vertical film's height is its
    # *long* side, so a height cap of 480 bought 270x480 — a Short a quarter the width of
    # the landscape films beside it. Capping both at 854 admits 854x480 and 480x854 and
    # refuses 1280x720 and 1080x1920, which is the rule that was meant all along.
    assert any("height<=854" in part for part in argv), "the format is chosen at the download"
    assert any("width<=854" in part for part in argv), "and a vertical film is not squashed"
    assert "--embed-metadata" in argv, "without the tags a video is titled after its id"


def test_the_audio_asked_for_first_is_the_one_the_film_was_made_in() -> None:
    """A machine-dubbed English track may be marked "(default)" on a Hebrew talk, so the
    original-language track is asked for by name before any best audio (2026-12-15)."""
    first, *rest = youtube.FORMAT.split("/")
    assert first.endswith("+ba[format_note*=original]")
    assert rest[0].endswith("+ba"), "a video with no dubs still gets its best audio"


def test_a_stranger_address_never_reaches_the_binary(monkeypatch, tmp_path: Path) -> None:
    def explode(args, **kwargs):
        raise AssertionError("yt-dlp was handed an address outside the allowlist")

    monkeypatch.setattr(youtube.subprocess, "run", explode)
    with pytest.raises(TargumError, match="YouTube video at that address"):
        youtube.fetch("https://example.com/watch?v=abc", tmp_path)


def test_a_missing_binary_is_a_sentence_not_a_traceback(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (False, "install yt-dlp."))
    with pytest.raises(TargumError, match="yt-dlp is not installed"):
        youtube.fetch("https://youtu.be/abc123", tmp_path)


def test_a_binary_that_vanishes_mid_call_is_the_same_sentence(monkeypatch, tmp_path: Path) -> None:
    def gone(args, **kwargs):
        raise OSError("no such file")

    monkeypatch.setattr(youtube.subprocess, "run", gone)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    with pytest.raises(TargumError, match="yt-dlp is not installed"):
        youtube.fetch("https://youtu.be/abc123", tmp_path)


def test_a_fetch_that_merges_nothing_is_refused(monkeypatch, tmp_path: Path) -> None:
    """yt-dlp can exit zero without producing the mp4 the pipeline expects."""

    def pretend(args, **kwargs):
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(youtube.subprocess, "run", pretend)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    with pytest.raises(TargumError, match="fetched nothing"):
        youtube.fetch("https://youtu.be/abc123", tmp_path)


def test_an_oversized_fetch_is_deleted_not_kept(monkeypatch, tmp_path: Path) -> None:
    """--max-filesize is advisory on some formats; the check after the download is
    the one that holds, and it must not leave the oversized file behind."""

    def pretend(args, **kwargs):
        (tmp_path / "source.mp4").write_bytes(b"film")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(youtube.subprocess, "run", pretend)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setattr(youtube, "MAX_VIDEO_BYTES", 2)
    with pytest.raises(TargumError, match="over 4 GB"):
        youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert not (tmp_path / "source.mp4").exists()


def test_ytdlps_own_last_line_is_the_error(monkeypatch, tmp_path: Path) -> None:
    """An age gate or a region block: the binary's sentence is the honest one."""

    def refuse(args, **kwargs):
        raise subprocess.CalledProcessError(
            1, args, stderr=b"WARNING: something\nERROR: Private video.\n"
        )

    monkeypatch.setattr(youtube.subprocess, "run", refuse)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    with pytest.raises(TargumError, match="Private video"):
        youtube.fetch("https://youtu.be/abc123", tmp_path)


def test_every_spelling_of_a_video_has_one_home() -> None:
    """The reader carries one address for a video however it was pasted, because the
    allowlist in `test_render.py` pins outbound links by prefix and a prefix is one
    string — and because `&t=` is appended to it without asking what it already has."""
    home = "https://www.youtube.com/watch?v=abc123"
    for url in (
        "https://www.youtube.com/watch?v=abc123",
        "https://www.youtube.com/watch?v=abc123&t=42s&list=PL9",
        "https://youtube.com/watch?v=abc123",
        "https://m.youtube.com/watch?v=abc123",
        "https://youtu.be/abc123",
        "https://youtu.be/abc123?si=share",
        "https://www.youtube.com/shorts/abc123",
        "https://www.youtube.com/live/abc123/",
    ):
        assert youtube.watch_url(url) == home, url
    assert youtube.watch_url(home).startswith(youtube.WATCH)


def test_anything_that_is_not_one_video_has_no_home() -> None:
    for url in (
        "https://example.com/watch?v=abc123",
        "https://www.youtube.com/playlist?list=PL123",
        "https://www.youtube.com/@somebody",
        "https://www.youtube.com/watch",
        "talk.mp4",
        "",
    ):
        assert youtube.watch_url(url) == "", url


#: What a reader was actually shown on the /add page on 2026-09-04, one line, verbatim.
BOT_CHECK = (
    b"ERROR: [youtube] 7djXzciYGEg: Sign in to confirm you're not a bot. Use "
    b"--cookies-from-browser or --cookies for the authentication. See "
    b"https://github.com/yt-dlp/yt-dlp/wiki/FAQ#how-do-i-pass-cookies-to-yt-dlp for how to "
    b"manually pass cookies. Also see "
    b"https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies for tips "
    b"on effectively exporting YouTube cookies\n"
)


def _refusing(stderr: bytes):
    def refuse(args, **kwargs):
        raise subprocess.CalledProcessError(1, args, stderr=stderr)

    return refuse


def test_a_note_to_the_operator_is_never_shown_to_a_reader(monkeypatch, tmp_path: Path) -> None:
    """The bot check names flags a reader cannot pass and two wiki pages nobody on the
    /add page is going to read. yt-dlp's sentence is carried where it is a fact about
    the video and dropped where it is addressed to whoever runs the binary."""
    monkeypatch.setattr(youtube.subprocess, "run", _refusing(BOT_CHECK))
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    with pytest.raises(TargumError) as raised:
        youtube.describe("https://youtu.be/abc123")
    said = f"{raised.value.message} {raised.value.hint or ''}"
    for leak in ("--cookies", "http", "yt-dlp", "bot"):
        assert leak not in said, f"{leak!r} reached the reader in {said!r}"
    assert youtube.OTHER_DOOR in said, "a reader told nothing is a reader told to leave"


def test_the_same_holds_for_the_download_not_only_the_lookup(monkeypatch, tmp_path: Path) -> None:
    """`describe` is the call the /add page makes and `fetch` is the one the worker
    makes. They had two copies of this logic and only one of them was ever read."""
    monkeypatch.setattr(youtube.subprocess, "run", _refusing(BOT_CHECK))
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    with pytest.raises(TargumError) as raised:
        youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert "--cookies" not in raised.value.message
    assert "https://" not in raised.value.message


def test_a_warning_above_the_error_is_not_promoted_to_the_reason(monkeypatch) -> None:
    """Dropping the ERROR line and reading the line above it would hand a reader a
    WARNING as the reason the import stopped, which is a different untruth."""
    stderr = b"WARNING: falling back to something\n" + BOT_CHECK
    monkeypatch.setattr(youtube.subprocess, "run", _refusing(stderr))
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    with pytest.raises(TargumError) as raised:
        youtube.describe("https://youtu.be/abc123")
    assert "falling back" not in raised.value.message


def test_a_fact_about_the_video_still_travels_word_for_word(monkeypatch) -> None:
    """The reason the binary's line was ever carried: nothing written here beats it."""
    stderr = b"WARNING: something\nERROR: [youtube] abc123: Video unavailable\n"
    monkeypatch.setattr(youtube.subprocess, "run", _refusing(stderr))
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    with pytest.raises(TargumError) as raised:
        youtube.describe("https://youtu.be/abc123")
    assert raised.value.message == "[youtube] abc123: Video unavailable"
    assert not raised.value.hint, "a whole answer does not need a second door named after it"


def test_the_minter_is_named_to_ytdlp_and_the_address_stays_last(monkeypatch) -> None:
    """`_run` reads the address off the end of argv to check it is YouTube's, so
    anything appended has to go in front of it."""
    seen: list[list[str]] = []

    def watch(args, **kwargs):
        seen.append(list(args))
        return subprocess.CompletedProcess(args, 0, b"{}", b"")

    monkeypatch.setattr(youtube.subprocess, "run", watch)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setenv(youtube.POT_PROVIDER_ENV, "http://127.0.0.1:4416")
    youtube.describe("https://youtu.be/abc123")
    argv = seen[-1]
    assert argv[-1] == "https://youtu.be/abc123"
    assert "youtubepot-bgutilhttp:base_url=http://127.0.0.1:4416" in argv
    assert argv[argv.index("--extractor-args")] == "--extractor-args"


def test_a_laptop_asks_ytdlp_for_nothing_extra(monkeypatch, tmp_path: Path) -> None:
    """Unset is a home IP, which is proof enough. A flag naming a provider that is not
    running is a fetch that fails on a machine where it used to work."""
    seen: list[list[str]] = []

    def watch(args, **kwargs):
        seen.append(list(args))
        (tmp_path / "source.mp4").write_bytes(b"film")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(youtube.subprocess, "run", watch)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.delenv(youtube.POT_PROVIDER_ENV, raising=False)
    youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert "--extractor-args" not in seen[-1]


def test_the_add_page_never_carries_ytdlps_note_to_the_operator(
    monkeypatch, tmp_path: Path
) -> None:
    """The whole point, at the layer the reader meets.

    `Library.prepare` routes a YouTube paste to `_prepare_youtube`, which joins the
    refusal's message and hint into `job.error` — and `job.error` is the red box on
    /add. On 2026-09-04 that box held `--cookies-from-browser` and two GitHub wiki
    addresses. Everything above this test is machinery; this is the surface.
    """
    from targum.serve import Job, Library

    monkeypatch.setattr(youtube.subprocess, "run", _refusing(BOT_CHECK))
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setattr("targum.video.ytdlp_available", lambda: (True, "yt-dlp"))

    job = Job(id="a", source="https://www.youtube.com/watch?v=7djXzciYGEg", home=tmp_path)
    Library(tmp_path).prepare(job)

    assert job.stage == "failed"
    for leak in ("--cookies", "http", "yt-dlp", "bot", "wiki"):
        assert leak not in job.error, f"{leak!r} is in the box a reader reads: {job.error!r}"
    assert job.error, "a red box with nothing in it is worse than the sentence it replaced"
    assert "!" not in job.error, "design.md §6: no exclamation marks"


def test_what_the_reader_is_not_told_goes_to_the_journal(monkeypatch, caplog) -> None:
    """The bot check is dropped for the reader and was dropped for the operator too, so a
    failed paste on the box left nothing in the journal (targum-internal#205). It is
    logged now, and the proxy's username and password never are."""
    secret = "http://user-7:hunter2@gw.example.net:823"
    stderr = BOT_CHECK + f"ERROR: Unable to connect to proxy {secret}\n".encode()
    monkeypatch.setattr(youtube.subprocess, "run", _refusing(stderr))
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, secret)
    caplog.set_level("WARNING", logger=youtube.__name__)
    with pytest.raises(TargumError):
        youtube.describe("https://youtu.be/abc123")
    logged = caplog.text
    assert "Sign in to confirm you're not a bot" in logged
    assert "https://youtu.be/abc123" in logged, "which paste it was"
    assert "gw.example.net:823" in logged
    for leak in ("hunter2", "user-7"):
        assert leak not in logged, f"{leak!r} reached the journal"


def test_a_silent_failure_is_still_logged(monkeypatch, caplog, tmp_path: Path) -> None:
    """A download that stopped without a word still leaves a line to find."""
    monkeypatch.setattr(youtube.subprocess, "run", _refusing(b""))
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    caplog.set_level("WARNING", logger=youtube.__name__)
    with pytest.raises(TargumError):
        youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert "nothing on stderr" in caplog.text


def test_the_egress_is_named_to_ytdlp_and_the_address_stays_last(monkeypatch) -> None:
    """The one knob that answers a flagged datacenter address: the fetch has to leave
    from somewhere YouTube trusts, and nothing installed on the box can substitute."""
    seen: list[list[str]] = []

    def watch(args, **kwargs):
        seen.append(list(args))
        return subprocess.CompletedProcess(args, 0, b"{}", b"")

    monkeypatch.setattr(youtube.subprocess, "run", watch)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, "socks5://127.0.0.1:1080")
    monkeypatch.delenv(youtube.POT_PROVIDER_ENV, raising=False)
    youtube.describe("https://youtu.be/abc123")
    argv = seen[-1]
    assert argv[-1] == "https://youtu.be/abc123", "yt-dlp wants the address last"
    assert argv[argv.index("--proxy") + 1] == "socks5://127.0.0.1:1080"


def test_the_egress_and_the_minter_ride_together(monkeypatch, tmp_path: Path) -> None:
    """Two separate things — where the fetch leaves from, and who mints its token. The
    box needs both, and having one is indistinguishable from having neither."""
    seen: list[list[str]] = []

    def watch(args, **kwargs):
        seen.append(list(args))
        (tmp_path / "source.mp4").write_bytes(b"film")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(youtube.subprocess, "run", watch)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, "socks5://127.0.0.1:1080")
    monkeypatch.setenv(youtube.POT_PROVIDER_ENV, "http://127.0.0.1:4416")
    youtube.fetch("https://youtu.be/abc123", tmp_path)
    argv = seen[-1]
    assert "--proxy" in argv and "--extractor-args" in argv


def test_an_unset_egress_is_not_a_flag(monkeypatch) -> None:
    """A laptop's own address is one YouTube trusts. `--proxy` naming nothing would be
    a fetch that fails on the machine where it used to work."""
    seen: list[list[str]] = []

    def watch(args, **kwargs):
        seen.append(list(args))
        return subprocess.CompletedProcess(args, 0, b"{}", b"")

    monkeypatch.setattr(youtube.subprocess, "run", watch)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.delenv(youtube.YTDLP_PROXY_ENV, raising=False)
    monkeypatch.delenv(youtube.POT_PROVIDER_ENV, raising=False)
    youtube.describe("https://youtu.be/abc123")
    assert seen[-1] == [
        "yt-dlp",
        "-J",
        "--no-playlist",
        "--skip-download",
        "--extractor-args",
        "youtube:skip=dash,hls",
        "https://youtu.be/abc123",
    ]


# --- the backup routes (2026-09-18) ---------------------------------------------------


def test_a_refused_exit_is_tried_again_and_then_the_embedded_player(monkeypatch) -> None:
    """A flagged exit, then another exit, then the embedded player's client, then
    android_vr — each only because the one before was refused in a way it might not be."""
    seen: list[list[str]] = []

    def run(args, **kwargs):
        seen.append(list(args))
        if len(seen) < 3:
            raise subprocess.CalledProcessError(1, args, stderr=BOT_CHECK)
        return subprocess.CompletedProcess(args, 0, b'{"id": "abc123"}', b"")

    monkeypatch.setattr(youtube.subprocess, "run", run)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, "socks5://127.0.0.1:1080")
    monkeypatch.delenv(youtube.POT_PROVIDER_ENV, raising=False)
    assert youtube.describe("https://youtu.be/abc123")["id"] == "abc123"
    assert len(seen) == 3
    assert seen[0] == seen[1], "the same route twice: a second process is a second exit"
    assert "youtube:player_client=tv_embedded;skip=dash,hls" in seen[2]
    for argv in seen:
        assert argv[-1] == "https://youtu.be/abc123"
        assert argv[argv.index("--proxy") + 1] == "socks5://127.0.0.1:1080"


def test_a_media_403_is_asked_again_without_the_minter(monkeypatch, tmp_path: Path) -> None:
    """A bad integrity token makes every media request a 403 for about twelve hours
    (bgutil #285), and every route that carries the minter carries the token: so after
    the same route twice, the same egress is asked without the minter (2026-12-15)."""
    seen: list[list[str]] = []
    gone = b"ERROR: unable to download video data: HTTP Error 403: Forbidden\n"

    def run(args, **kwargs):
        seen.append(list(args))
        if any(arg.startswith("youtubepot-bgutilhttp:") for arg in args):
            raise subprocess.CalledProcessError(1, args, stderr=gone)
        (tmp_path / "source.mp4").write_bytes(b"film")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(youtube.subprocess, "run", run)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, "http://first:1")
    monkeypatch.setenv(youtube.POT_PROVIDER_ENV, "http://127.0.0.1:4416")
    assert youtube.fetch("https://youtu.be/abc123", tmp_path) == tmp_path / "source.mp4"
    assert len(seen) == 3
    last = seen[-1]
    assert last[last.index("--proxy") + 1] == "http://first:1", "the same way out"
    assert last[-1] == "https://youtu.be/abc123"
    # And without it in fact: the plugin's default address is the minter's own, so the
    # route says to fetch no token rather than only leaving the address out (2026-12-28).
    assert "youtube:fetch_pot=never" in last


def test_an_exit_abroad_is_asked_again_through_the_proxy(monkeypatch, tmp_path: Path) -> None:
    """The Israeli pool is not always Israeli: through a proxy, a video shown only in
    Israel is asked again on a fresh exit (2026-12-28). From here it is the answer."""
    seen: list[list[str]] = []
    abroad = (
        b"ERROR: [youtube] abc123: The uploader has not made this video available in your country\n"
    )

    def run(args, **kwargs):
        seen.append(list(args))
        if len(seen) == 1:
            raise subprocess.CalledProcessError(1, args, stderr=abroad)
        (tmp_path / "source.mp4").write_bytes(b"film")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(youtube.subprocess, "run", run)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, "http://first:1")
    monkeypatch.delenv(youtube.POT_PROVIDER_ENV, raising=False)
    assert youtube.fetch("https://youtu.be/abc123", tmp_path) == tmp_path / "source.mp4"
    assert len(seen) == 2

    seen.clear()
    monkeypatch.delenv(youtube.YTDLP_PROXY_ENV)

    def refused(args, **kwargs):
        seen.append(list(args))
        raise subprocess.CalledProcessError(1, args, stderr=abroad)

    monkeypatch.setattr(youtube.subprocess, "run", refused)
    with pytest.raises(TargumError, match="available in your country"):
        youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert len(seen) == 1, "with no proxy the country is ours, and asking again changes nothing"


def test_a_fact_about_the_video_is_not_asked_again(monkeypatch) -> None:
    seen: list[list[str]] = []

    def run(args, **kwargs):
        seen.append(list(args))
        raise subprocess.CalledProcessError(1, args, stderr=b"ERROR: [youtube] x: Private video\n")

    monkeypatch.setattr(youtube.subprocess, "run", run)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    with pytest.raises(TargumError, match="Private video"):
        youtube.describe("https://youtu.be/abc123")
    assert len(seen) == 1


def test_every_route_refused_ends_on_the_backup_egress(monkeypatch, tmp_path: Path) -> None:
    """The second egress is the last route, and carries the minter but not the first
    proxy. Unset, it is not tried at all."""
    seen: list[list[str]] = []

    def run(args, **kwargs):
        seen.append(list(args))
        raise subprocess.CalledProcessError(1, args, stderr=BOT_CHECK)

    monkeypatch.setattr(youtube.subprocess, "run", run)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, "http://first:1")
    monkeypatch.setenv(youtube.POT_PROVIDER_ENV, "http://127.0.0.1:4416")
    monkeypatch.delenv(youtube.YTDLP_PROXY_BACKUP_ENV, raising=False)
    with pytest.raises(TargumError):
        youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert len(seen) == 6

    seen.clear()
    monkeypatch.setenv(youtube.YTDLP_PROXY_BACKUP_ENV, "http://second:2")
    with pytest.raises(TargumError) as raised:
        youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert len(seen) == 7
    last = seen[-1]
    assert last[last.index("--proxy") + 1] == "http://second:2"
    assert last.count("--proxy") == 1 and "http://first:1" not in last
    assert "youtubepot-bgutilhttp:base_url=http://127.0.0.1:4416" in last
    assert "--cookies" not in raised.value.message


# --- a slimmer lookup (2026-10-06) ----------------------------------------------------


def test_a_lookup_skips_the_manifests_on_every_route(monkeypatch) -> None:
    """`skip=dash,hls` rides every route of a lookup, folded into a route's own
    `youtube:` arguments rather than beside them: yt-dlp keeps one set per extractor, so
    a second `--extractor-args youtube:…` would replace the first."""
    seen: list[list[str]] = []

    def run(args, **kwargs):
        seen.append(list(args))
        raise subprocess.CalledProcessError(1, args, stderr=BOT_CHECK)

    monkeypatch.setattr(youtube.subprocess, "run", run)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, "http://first:1")
    monkeypatch.setenv(youtube.POT_PROVIDER_ENV, "http://127.0.0.1:4416")
    monkeypatch.setenv(youtube.YTDLP_PROXY_BACKUP_ENV, "http://second:2")
    with pytest.raises(TargumError):
        youtube.describe("https://youtu.be/abc123")
    assert len(seen) == 7
    assert any("youtube:fetch_pot=never;" in " ".join(argv) for argv in seen), "and the skip"
    for argv in seen:
        youtube_args = [
            argv[at + 1]
            for at, arg in enumerate(argv)
            if arg == "--extractor-args" and argv[at + 1].startswith("youtube:")
        ]
        assert len(youtube_args) == 1, argv
        assert youtube_args[0].endswith("skip=dash,hls")
        # Every route but the two asked without the minter (2026-12-15, bgutil #285).
        minted = "youtubepot-bgutilhttp:base_url=http://127.0.0.1:4416" in argv
        assert minted == (argv is not seen[2] and argv is not seen[3])
        assert argv[-1] == "https://youtu.be/abc123"
    assert "youtube:player_client=android_vr;skip=dash,hls" in seen[5]


def test_the_download_does_not_skip_the_manifests(monkeypatch, tmp_path: Path) -> None:
    """The skip is the lookup's alone: a fetch may need a format only a manifest lists."""
    seen: list[list[str]] = []

    def watch(args, **kwargs):
        seen.append(list(args))
        (tmp_path / "source.mp4").write_bytes(b"film")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(youtube.subprocess, "run", watch)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert not any("skip=" in arg for arg in seen[-1])


# --- the proxy out of traffic (2026-11-03) ---------------------------------------------

#: What the box's yt-dlp said on 2026-11-03 for every video, word for word but shortened.
EXHAUSTED = (
    b"WARNING: [youtube] <urlopen error Tunnel connection failed: 407 TRAFFIC_EXHAUSTED>."
    b" Retrying (1/3)...\n"
    b"ERROR: [youtube] lTIVoa-PMNc: Unable to download API page: <urlopen error Tunnel "
    b"connection failed: 407 TRAFFIC_EXHAUSTED> (caused by ProxyError('<urlopen error "
    b"Tunnel connection failed: 407 TRAFFIC_EXHAUSTED>')); please report this issue on "
    b" https://github.com/yt-dlp/yt-dlp/issues?q= , filling out the appropriate issue\n"
)


@pytest.fixture
def reach(monkeypatch):
    """A fresh idea of whether YouTube is in reach, so no test leaves it marked down."""
    fresh = youtube._Reach()
    monkeypatch.setattr(youtube, "_REACH", fresh)
    monkeypatch.setattr(youtube, "ytdlp_available", lambda: (True, "yt-dlp"))
    return fresh


def test_a_proxy_out_of_traffic_is_said_as_ours_once(monkeypatch, tmp_path: Path, reach) -> None:
    """A reader was told "YouTube wouldn't give us that video. You can upload the video
    file instead." when our proxy had run out: not their video, not their door. The
    same proxy is not asked four times either, since every route meets the same wall."""
    seen: list[list[str]] = []
    told: list[tuple[str, str]] = []

    def run(args, **kwargs):
        seen.append(list(args))
        raise subprocess.CalledProcessError(1, args, stderr=EXHAUSTED)

    from targum import alerts

    monkeypatch.setattr(youtube.subprocess, "run", run)
    monkeypatch.setattr(alerts, "credit_ran_out", lambda who, detail: told.append((who, detail)))
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, "http://user:secret@gw.example.net:823")
    monkeypatch.delenv(youtube.YTDLP_PROXY_BACKUP_ENV, raising=False)
    with pytest.raises(youtube.EgressDown) as raised:
        youtube.fetch("https://www.youtube.com/watch?v=lTIVoa-PMNc", tmp_path)
    assert len(seen) == 1
    assert raised.value.message == "We can't reach YouTube right now. Try again later."
    assert raised.value.key == "video.egress-down"
    assert not raised.value.hint, "the upload door answers a question nobody asked"
    assert not youtube.reachable()
    assert told and "residential proxy" in told[0][0]
    assert "secret" not in told[0][1]


def test_a_backup_egress_is_still_asked_when_the_first_proxy_refuses(
    monkeypatch, tmp_path: Path, reach
) -> None:
    seen: list[list[str]] = []

    def run(args, **kwargs):
        seen.append(list(args))
        if "http://first:1" in args:
            raise subprocess.CalledProcessError(1, args, stderr=EXHAUSTED)
        (tmp_path / "source.mp4").write_bytes(b"x")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    from targum import alerts

    monkeypatch.setattr(youtube.subprocess, "run", run)
    monkeypatch.setattr(alerts, "credit_ran_out", lambda who, detail: None)
    monkeypatch.setenv(youtube.YTDLP_PROXY_ENV, "http://first:1")
    monkeypatch.setenv(youtube.YTDLP_PROXY_BACKUP_ENV, "http://second:2")
    youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert len(seen) == 2
    assert "http://second:2" in seen[-1]
    assert youtube.reachable(), "an answer through any egress is YouTube in reach"


def test_a_refusal_about_the_video_is_refused_not_egress(
    monkeypatch, tmp_path: Path, reach
) -> None:
    """`Refused` is what takes a find out of the pool; a proxy refusal never is."""
    monkeypatch.setattr(
        youtube.subprocess, "run", _refusing(b"ERROR: [youtube] abc123: Private video\n")
    )
    with pytest.raises(youtube.Refused):
        youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert youtube.reachable()


def test_an_empty_error_line_logs_what_ytdlp_did_say(
    monkeypatch, caplog, tmp_path: Path, reach
) -> None:
    """The journal said "ERROR:  / ERROR:" on 2026-11-03, which told nobody anything."""
    stderr = b"WARNING: [youtube] something about the exit\nERROR: \nERROR:\n"
    monkeypatch.setattr(youtube.subprocess, "run", _refusing(stderr))
    caplog.set_level("WARNING", logger=youtube.__name__)
    with pytest.raises(youtube.Refused) as raised:
        youtube.fetch("https://youtu.be/abc123", tmp_path)
    assert "something about the exit" in caplog.text
    assert raised.value.message == "YouTube wouldn't give us that video."


def test_out_of_reach_waits_then_looks_once_in_the_background(monkeypatch, reach) -> None:
    clock = [1000.0]
    monkeypatch.setattr(youtube, "_clock", lambda: clock[0])
    looked: list[list[str]] = []

    def run(args, **kwargs):
        looked.append(list(args))
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(youtube.subprocess, "run", run)

    class Now:
        def __init__(self, target, **kwargs):
            self.target = target

        def start(self):
            self.target()

    monkeypatch.setattr(youtube.threading, "Thread", Now)
    youtube.mark_down()
    assert not youtube.reachable()
    with pytest.raises(youtube.EgressDown):
        youtube.ensure_reachable()
    assert not looked, "nothing is asked inside the cool-down"
    clock[0] += youtube.DOWN_S + 1
    assert not youtube.reachable(), "the look runs beside the request, never in front of it"
    assert looked and looked[0][-1] == youtube.CONTROL and "--simulate" in looked[0]
    assert youtube.reachable()
