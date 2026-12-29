"""Hosted audio: parts bought like chapters, priced by the clock, routed to the build."""

from __future__ import annotations

import json as json_module
import threading
from collections.abc import Iterator
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from targum.accounts import Store
from targum.mail import ConsoleMailer
from targum.pipeline import Build
from targum.serve import Handler, Job, Library
from targum.transcribe.null import NullTranscriber


class SplitsOnFullStops:
    name = "fake/1"

    def split(self, texts: list[str], language: str) -> list[list[str]]:
        return [[part.strip() + "." for part in text.split(".") if part.strip()] for text in texts]


def test_buying_a_part_goes_through_run_part_not_run_chapter(tmp_path: Path) -> None:
    """run_chapter rewrites the translation from disk, and hearing a part changes the
    document hash under it — the build path is the one that knows how to grow."""
    library = Library(tmp_path)
    took: list[str] = []
    library.run_part = lambda job: took.append("part")  # type: ignore[method-assign]
    library.run_chapter = lambda job: took.append("chapter")  # type: ignore[method-assign]
    library.run(Job(id="a", source="s", options={"parts": [3], "folder": "talk-en"}))
    assert took == ["part"]


def test_buying_a_later_part_or_chapter_still_annotates_the_words(tmp_path: Path) -> None:
    """A recording's second part rebuilt the whole reader with no word a reader could
    tap — the first part's marks included.

    `_builder` read `difficulty=bool(options.get("words"))`, and the part door writes
    its own options without it, so `Pipeline.annotate` returned None and the reader
    that came back had no marks, no error, and a job that said `done`. The chapter door
    writes its own options too; it renders the annotation already on disk and never
    reaches `annotate`, so it lost nothing, and it is here so that a rewrite which does
    annotate cannot forget. The Add page, the Learn page and both chat doors send
    `words: true` and had already been through this once
    (`test_every_door_the_chat_builds_through_asks_for_words`); the fix this time is at
    the one place every door meets, so the next door cannot forget either. Nothing
    anywhere asks for a reader without words.
    """
    library = Library(tmp_path)
    for options in (
        {"parts": [2], "folder": "talk-en", "to": "en"},
        {"chapters": [2], "folder": "book-en", "to": "en"},
        {"to": "en"},
    ):
        build = library._builder(Job(id="a", source="s", options=options))
        assert build.difficulty is True, options
    # Nothing asks for a reader without words, but a door that says so out loud is
    # still heard.
    build = library._builder(Job(id="a", source="s", options={"to": "en", "words": False}))
    assert build.difficulty is False


def test_a_prepared_audio_job_reports_seconds_and_parts(fake_audio, tmp_path: Path) -> None:
    """The card shows a clock and a count, never dollars — so the facts ride on the
    job's state for the page to shape."""
    fake_audio.duration = 1440.0
    source = tmp_path / "talk.mp3"
    source.write_bytes(b"audio")
    build = Build(
        str(source),
        target_language="en",
        source_language="en",
        provider_name="null",
        segmenter=SplitsOnFullStops(),
        transcriber=NullTranscriber(text="a word.", language="en"),
        out_root=tmp_path / "out",
    )
    plan = build.plan(chapters=1)
    assert plan.audio is not None
    assert plan.audio.duration == 1440.0
    assert plan.audio.parts == 2
    assert plan.audio.buying_parts == [1]
    assert plan.audio.buying_seconds == pytest.approx(720.0)
    job = Job(id="a", source=str(source))
    job.audio = True
    job.seconds = plan.audio.duration
    job.parts = plan.audio.parts
    state = job.state()
    assert state["audio"] is True
    assert state["seconds"] == 1440.0
    assert state["parts"] == 2


def test_the_estimate_prices_the_first_part_from_its_duration(fake_audio, tmp_path: Path) -> None:
    """Nothing has been heard, so the price comes from the clock and a speech rate."""

    class PricedTranscriber(NullTranscriber):
        def price_per_minute(self) -> float:
            return 0.006

    fake_audio.duration = 1440.0
    source = tmp_path / "talk.mp3"
    source.write_bytes(b"audio")
    build = Build(
        str(source),
        target_language="en",
        source_language="en",
        provider_name="null",
        segmenter=SplitsOnFullStops(),
        transcriber=PricedTranscriber(text="a word.", language="en"),
        out_root=tmp_path / "out",
    )
    plan = build.plan(chapters=1)
    assert plan.audio is not None
    assert plan.audio.transcription == pytest.approx(720.0 / 60 * 0.006)
    assert plan.estimated_cost >= plan.audio.transcription


def test_a_recording_in_a_language_targum_does_not_read_costs_a_minute_not_a_part(
    fake_audio, tmp_path: Path
) -> None:
    """The probe hears sixty seconds before a part is bought; a German audiobook is
    refused for a cent, with the refusal saying what targum does read. (Russian was the
    example until Russian became a language targum reads, 2026-09-13.)"""
    from targum.errors import TargumError

    class Russian(NullTranscriber):
        def __init__(self) -> None:
            super().__init__(text="hallo welt wie geht es", language="de")

        def price_per_minute(self) -> float:
            return 0.006

    fake_audio.duration = 1440.0
    source = tmp_path / "govorit.mp3"
    source.write_bytes(b"audio")
    build = Build(
        str(source),
        target_language="en",
        provider_name="null",
        segmenter=SplitsOnFullStops(),
        transcriber=Russian(),
        out_root=tmp_path / "out",
    )
    with pytest.raises(TargumError, match="We can read"):
        build.run(chapters=1)
    # The probe clip, not a whole part, is what was heard.
    heard = build.transcriber.spent.seconds_by_model.get("null", 0.0)
    assert 0 < heard <= 61.0


def test_a_from_hint_skips_the_language_probe(fake_audio, tmp_path: Path) -> None:
    """--from is the reader saying what this is; the probe would spend a cent to
    second-guess them."""

    class Priced(NullTranscriber):
        def price_per_minute(self) -> float:
            return 0.006

    fake_audio.duration = 600.0
    source = tmp_path / "talk.mp3"
    source.write_bytes(b"audio")
    engine = Priced(text="a word here.", language="ru")
    build = Build(
        str(source),
        target_language="en",
        source_language="en",
        provider_name="null",
        segmenter=SplitsOnFullStops(),
        transcriber=engine,
        out_root=tmp_path / "out",
    )
    build.run()
    assert engine.spent.calls == 1  # the part alone, no probe


"""--- the chunked door ---"""


@pytest.fixture
def served(tmp_path: Path) -> Iterator[tuple[int, str, Path]]:
    """A running server on a free port — the test_serve fixture's shape, declared here
    because tests never import each other (that import resolved by accident of
    sys.path and stopped a deploy)."""
    import io

    out = tmp_path / "targum-out"
    out.mkdir()
    token = "test-key"
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    handler = type(
        "TestHandler",
        (Handler,),
        {
            "library": Library(out),
            "token": token,
            "welcome": "<html>start</html>",
            "progress": "<html>your progress</html>",
            "shelf": "<html>library</html>",
            "lists": {k: "<html></html>" for k in ("texts", "words", "phrases")},
            "store": Store(tmp_path / "words.db"),
            "mailer": ConsoleMailer(io.StringIO()),
            "address": f"http://127.0.0.1:{port}",
        },
    )
    server.RequestHandlerClass = handler
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield port, token, out
    finally:
        server.shutdown()
        server.server_close()


def raw(port: int, path: str, body: bytes, kind: str = "application/octet-stream"):
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("POST", path, body, {"Content-Type": kind})
        response = connection.getresponse()
        return response.status, json_module.loads(response.read())
    finally:
        connection.close()


def begin(port: int, token: str, name: str = "talk.mp3", size: int = 10):
    return raw(
        port,
        f"/upload/begin?k={token}",
        json_module.dumps({"name": name, "size": size}).encode(),
        "application/json",
    )


def test_a_chunked_upload_is_assembled_in_order_and_answered_with_its_length(
    served, fake_audio
) -> None:
    port, token, _out = served
    fake_audio.duration = 600.0
    status, opened = begin(port, token, size=6)
    assert status == 200 and opened["upload"]
    upload = opened["upload"]
    assert raw(port, f"/upload/{upload}/1?k={token}", b"def")[0] == 200
    assert raw(port, f"/upload/{upload}/0?k={token}", b"abc")[0] == 200
    status, done = raw(port, f"/upload/{upload}/end?k={token}", b"{}", "application/json")
    assert status == 200
    assert done["upload"] == upload
    assert done["seconds"] == 600.0
    assert done["parts"] == 1


def test_sound_alone_in_a_video_container_keeps_the_audio_ceiling(
    served, fake_audio, monkeypatch
) -> None:
    """The suffix chose 4 GB at the door; the probe heard no pictures, so the file is
    a recording and a recording's ceiling holds whatever the container claims."""
    import targum.serve as serve_module

    port, token, _out = served
    fake_audio.video = False  # an .mp4 with nothing but sound in it
    monkeypatch.setattr(serve_module, "MAX_AUDIO_BYTES", 2)
    _status, opened = begin(port, token, name="talk.mp4", size=3)
    upload = opened["upload"]
    raw(port, f"/upload/{upload}/0?k={token}", b"abc")
    status, answer = raw(port, f"/upload/{upload}/end?k={token}", b"{}", "application/json")
    assert status == 413
    assert "over 1 GB" in answer["error"]


#: What `yt-dlp -J` says about a ten-minute lesson with a written Hebrew track.
WATCHED = {
    "webpage_url": "https://www.youtube.com/watch?v=abc123",
    "title": "A lesson",
    "duration": 600.0,
    "formats": [{"acodec": "opus", "language": "he", "language_preference": 10}],
    "subtitles": {"iw": [{"ext": "vtt"}]},
    "license": "Creative Commons Attribution license (reuse allowed)",
}


def described(monkeypatch, answer: object) -> list[str]:
    """Stand in for `yt-dlp -J`, and record that nothing else was ever run.

    The point of the door is that a click asking for a price does not download a video,
    so a test of it has to be able to say that no fetch happened.
    """
    from targum.video import youtube as youtube_module

    asked: list[str] = []

    def pretend(url: str) -> object:
        asked.append(url)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(youtube_module, "describe", pretend)
    monkeypatch.setattr(
        youtube_module, "fetch", lambda *a, **k: pytest.fail("a price must not download")
    )
    monkeypatch.setattr("targum.video.ytdlp_available", lambda: (True, "yt-dlp"))
    return asked


def test_a_pasted_youtube_link_is_priced_from_its_metadata(tmp_path: Path, monkeypatch) -> None:
    """The door #136 left shut, opened. It is the reader's act — they paste the address
    and press the button — and it is priced the way a podcast episode is: from what can
    be said about the recording, before a byte of it moves."""
    asked = described(monkeypatch, WATCHED)
    library = Library(tmp_path)
    job = Job(id="a", source="https://www.youtube.com/watch?v=abc123")
    library.prepare(job)

    assert job.error == ""
    assert job.stage in ("ready", "blocked")
    assert job.title == "A lesson"
    assert asked == ["https://www.youtube.com/watch?v=abc123"], "metadata, once"
    # Charged against the hours, which is the rate limit this needed and already had.
    assert job.audio and job.seconds == 600.0
    # A track somebody wrote means nothing is transcribed, and the import is the price
    # of its English alone.
    assert job.options["subtitles"] is True
    assert job.transcription == 0.0
    assert job.estimate > 0


def test_a_video_with_no_written_track_is_priced_for_hearing_it(
    tmp_path: Path, monkeypatch
) -> None:
    """`from_ytdlp` counts only tracks somebody wrote — a guess YouTube made is not a
    transcript — so a video without one is quoted the transcription as well."""
    described(monkeypatch, {**WATCHED, "subtitles": {}})
    library = Library(tmp_path)
    job = Job(id="a", source="https://www.youtube.com/watch?v=abc123")
    library.prepare(job)
    assert job.options["subtitles"] is False
    assert job.transcription > 0


def test_a_live_stream_is_refused_before_it_can_fill_a_disk(tmp_path: Path, monkeypatch) -> None:
    """No duration is a stream that has not ended or a premiere that has not started.
    Priced at nothing, it would run until the disk did."""
    described(monkeypatch, {**WATCHED, "duration": 0})
    library = Library(tmp_path)
    job = Job(id="a", source="https://www.youtube.com/watch?v=abc123")
    library.prepare(job)
    assert job.stage == "failed"
    assert "live stream" in job.error


def test_a_video_longer_than_the_ceiling_is_refused(tmp_path: Path, monkeypatch) -> None:
    from targum.video import MAX_VIDEO_DURATION_S

    described(monkeypatch, {**WATCHED, "duration": MAX_VIDEO_DURATION_S + 1})
    library = Library(tmp_path)
    job = Job(id="a", source="https://www.youtube.com/watch?v=abc123")
    library.prepare(job)
    assert job.stage == "failed"
    assert "over 4 hours" in job.error


def test_ytdlps_own_sentence_is_what_the_reader_is_told(tmp_path: Path, monkeypatch) -> None:
    """An age gate, a private video, a region block. yt-dlp's last line is better than
    anything written here, and a refusal travels on the job like every other."""
    from targum.errors import TargumError

    described(monkeypatch, TargumError("Sign in to confirm your age."))
    library = Library(tmp_path)
    job = Job(id="a", source="https://www.youtube.com/watch?v=abc123")
    library.prepare(job)
    assert job.stage == "failed"
    assert "confirm your age" in job.error


def test_a_box_without_ytdlp_says_so_rather_than_failing_later(tmp_path: Path, monkeypatch) -> None:
    """A fact about this box, not the reader's mistake."""
    monkeypatch.setattr("targum.video.ytdlp_available", lambda: (False, "install yt-dlp."))
    library = Library(tmp_path)
    job = Job(id="a", source="https://www.youtube.com/watch?v=abc123")
    library.prepare(job)
    assert job.stage == "failed"
    assert "can't bring in YouTube" in job.error


def test_a_watch_page_never_reaches_the_generic_ingester(tmp_path: Path, monkeypatch) -> None:
    """The reason the branch existed before it fetched anything, and the one thing that
    must not change: the fallback below it reads the watch page and imports the show
    notes as the text."""
    from targum.audio import episode as episode_module

    described(monkeypatch, WATCHED)
    monkeypatch.setattr(
        episode_module, "find", lambda *a, **k: pytest.fail("the watch page was read as a feed")
    )
    library = Library(tmp_path)
    for address in (
        "https://www.youtube.com/watch?v=abc123",
        "https://youtu.be/abc123",
        "https://m.youtube.com/watch?v=abc123",
    ):
        job = Job(id="a", source=address)
        library.prepare(job)
        assert job.error == "", address


def test_a_protected_audiobook_is_refused_at_the_door(served) -> None:
    port, token, _out = served
    status, answer = begin(port, token, name="book.aax")
    assert status == 400
    assert "protected" in answer["error"]


def test_a_file_that_is_not_audio_or_video_is_refused_at_the_door(served) -> None:
    port, token, _out = served
    status, answer = begin(port, token, name="film.avi")
    assert status == 400
    assert "a recording, a video, a picture or a PDF" in answer["error"]


def test_a_video_is_taken_at_the_door_and_probed_as_one(served, fake_audio) -> None:
    """The suffix chose the video path, so the probe may say yes to the pictures."""
    port, token, _out = served
    fake_audio.video = True
    fake_audio.duration = 600.0
    status, opened = begin(port, token, name="talk.mp4", size=3)
    assert status == 200 and opened["upload"]
    upload = opened["upload"]
    assert raw(port, f"/upload/{upload}/0?k={token}", b"abc")[0] == 200
    status, done = raw(port, f"/upload/{upload}/end?k={token}", b"{}", "application/json")
    assert status == 200
    assert done["seconds"] == 600.0


def test_a_video_may_be_bigger_than_a_recording_but_not_boundless(served) -> None:
    """4 GB for a video where a recording stops at 1 — and the same sentence past it."""
    port, token, _out = served
    three = 3 * 1024 * 1024 * 1024
    status, _answer = begin(port, token, name="talk.mp4", size=three)
    assert status == 200
    status, answer = begin(port, token, name="talk.mp4", size=5 * 1024 * 1024 * 1024)
    assert status == 413
    assert "over 4 GB" in answer["error"]
    status, answer = begin(port, token, name="talk.mp3", size=three)
    assert status == 413
    assert "over 1 GB" in answer["error"]


def test_an_upload_that_would_pass_the_quota_is_refused_before_a_byte_arrives(served) -> None:
    port, token, _out = served
    status, answer = begin(port, token, size=3 * 1024 * 1024 * 1024)
    assert status == 413
    assert "GB" in answer["error"]


def test_a_chunk_over_the_ceiling_is_refused(served) -> None:
    """The refusal comes before the body is read, so a client mid-send may see the
    pipe close instead of the answer — either way, nothing lands."""
    from targum.serve import CHUNK_BYTES

    port, token, out = served
    _status, opened = begin(port, token, size=CHUNK_BYTES * 2)
    upload = opened["upload"]
    try:
        status, _answer = raw(port, f"/upload/{upload}/0?k={token}", b"x" * (CHUNK_BYTES + 1))
        assert status == 413
    except (BrokenPipeError, ConnectionResetError):
        pass
    assert not any((out / "local" / "uploads" / upload / ".part").glob("*"))


def test_the_same_file_uploaded_twice_is_one_file(served, fake_audio) -> None:
    port, token, _out = served
    fake_audio.duration = 600.0
    _s, first = begin(port, token, size=3)
    raw(port, f"/upload/{first['upload']}/0?k={token}", b"abc")
    raw(port, f"/upload/{first['upload']}/end?k={token}", b"{}", "application/json")
    _s, second = begin(port, token, size=3)
    raw(port, f"/upload/{second['upload']}/0?k={token}", b"abc")
    _s, done = raw(port, f"/upload/{second['upload']}/end?k={token}", b"{}", "application/json")
    assert done == {"upload": first["upload"]}


def test_an_unfinished_upload_is_swept_after_a_day(served, monkeypatch) -> None:
    import targum.serve as serve_module

    port, token, out = served
    _s, opened = begin(port, token, size=1024)
    left = out / "local" / "uploads" / opened["upload"]
    assert left.is_dir()
    monkeypatch.setattr(serve_module, "UPLOAD_TTL_MS", -1)
    begin(port, token, size=8)  # any begin sweeps
    assert not left.exists()


def test_the_shelf_says_video_where_the_import_kept_its_pictures(tmp_path: Path) -> None:
    """A lecture with its slides and a podcast were one row saying "audio". The
    readers list carries both facts, so the page can draw one word and filter on it."""
    from targum.audio import manifest as manifest_module

    library = Library(tmp_path)
    talk = tmp_path / "talk-en"
    talk.mkdir()
    part = manifest_module.ManifestPart(number=1, start=0.0, end=10.0, audio="a.mp3")
    manifest_module.write(
        talk,
        manifest_module.AudioManifest(
            source="talk.mp3", sha256="x", duration=10.0, language="en", parts=[part]
        ),
    )
    heard = library._shape(talk, "talk.mp3", "en", 100)
    assert heard["spoken"] and not heard["video"]

    lecture = tmp_path / "lecture-en"
    lecture.mkdir()
    part.video = "audio/parts/part-001.mp4"
    manifest_module.write(
        lecture,
        manifest_module.AudioManifest(
            source="lecture.mp4", sha256="y", duration=10.0, language="en", parts=[part]
        ),
    )
    seen = library._shape(lecture, "lecture.mp4", "en", 100)
    assert seen["spoken"] and seen["video"], "a video can be listened to as well"


def test_the_hosted_door_takes_one_video_and_never_a_channel(tmp_path: Path, monkeypatch) -> None:
    """The harvest guard, and the reason this door can be opened at all.

    What makes a hosted fetch defensible is that it is the reader's act: they paste one
    address and press one button. A door that accepted a channel or a playlist would be
    a harvest with a person's name on it, which is the thing #136 weighed and refused.
    `is_youtube` already draws that line; this pins that the paste cannot get round it.

    No stub and no network: the address is turned away before yt-dlp is reached — and
    with the binary taken away, because a guard that depends on what is installed is not
    one. CI has no yt-dlp and caught exactly that: the box's own "cannot fetch" answered
    first, and a reader asking for a channel was told to install something instead.
    """
    monkeypatch.setattr("targum.video.ytdlp_available", lambda: (False, "install yt-dlp."))
    library = Library(tmp_path)
    for address in (
        "https://www.youtube.com/playlist?list=PLabc",
        "https://www.youtube.com/@KhanAcademyHebrew",
        "https://www.youtube.com/c/KhanAcademyHebrew/videos",
        "https://www.youtube.com/channel/UCabc/videos",
        "https://www.youtube.com/feed/subscriptions",
    ):
        job = Job(id="a", source=address)
        library.prepare(job)
        assert job.stage == "failed", address
        assert "one video at a time" in job.error, address


"""--- the Instagram door (targum-internal#255) ---"""

REELED = {
    "webpage_url": "https://www.instagram.com/reel/DSkLv4UE196/",
    "title": "כמו בחו״ל: כתבת כאן חדשות הגיעה לקניון ",
    "duration": 49.4,
    "formats": [{"acodec": "mp4a.40.5"}],
}


def reeled(monkeypatch, answer: object) -> list[str]:
    """`described`, for the Instagram door."""
    from targum.video import instagram as instagram_module

    asked: list[str] = []

    def pretend(url: str) -> object:
        asked.append(url)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(instagram_module, "describe", pretend)
    monkeypatch.setattr(
        instagram_module, "fetch", lambda *a, **k: pytest.fail("a price must not download")
    )
    monkeypatch.setattr("targum.video.ytdlp_available", lambda: (True, "yt-dlp"))
    return asked


def test_a_pasted_reel_is_priced_from_its_metadata(tmp_path: Path, monkeypatch) -> None:
    """The YouTube paste's door with Instagram's name on it: the reader's act, priced
    before a byte moves, charged to their hours. A reel has no subtitles, so it is heard."""
    address = "https://www.instagram.com/kan_news/reel/DSkLv4UE196/?igsh=abc"
    asked = reeled(monkeypatch, REELED)
    library = Library(tmp_path)
    job = Job(id="a", source=address)
    library.prepare(job)

    assert job.error == ""
    assert job.stage in ("ready", "blocked")
    assert asked == [address], "metadata, once"
    assert job.title == "כמו בחו״ל: כתבת כאן חדשות הגיעה לקניון", "the caption, trimmed"
    assert job.audio and job.seconds == 49.4
    assert job.options["subtitles"] is False
    assert job.transcription > 0
    assert "youtube" not in job.options


def test_a_reel_whose_length_nobody_would_say_is_priced_long_not_refused(
    tmp_path: Path, monkeypatch
) -> None:
    """Instagram never says, and a header can fail to. A reel is never a live stream, so
    it is quoted on the guess the way a silent podcast feed is."""
    from targum.video import instagram as instagram_module

    reeled(monkeypatch, {**REELED, "duration": 0})
    library = Library(tmp_path)
    job = Job(id="a", source="https://www.instagram.com/reel/DSkLv4UE196/")
    library.prepare(job)
    assert job.stage in ("ready", "blocked"), job.error
    assert job.seconds == instagram_module.GUESS_S


def test_a_refused_reel_says_how_to_bring_it_anyway(tmp_path: Path, monkeypatch) -> None:
    from targum.errors import TargumError
    from targum.video import instagram as instagram_module

    reeled(
        monkeypatch,
        TargumError("Instagram wouldn't show us that reel.", instagram_module.OTHER_DOOR),
    )
    library = Library(tmp_path)
    job = Job(id="a", source="https://www.instagram.com/reel/DSkLv4UE196/")
    library.prepare(job)
    assert job.stage == "failed"
    assert "Download it in Instagram" in job.error
    assert ".txt" not in job.error


def test_a_profile_is_one_video_at_a_time_without_the_binary(tmp_path: Path, monkeypatch) -> None:
    """The harvest guard holds for Instagram too, and before anything installed is asked."""
    monkeypatch.setattr("targum.video.ytdlp_available", lambda: (False, "install yt-dlp."))
    library = Library(tmp_path)
    job = Job(id="a", source="https://www.instagram.com/explore/tags/tel-aviv/")
    library.prepare(job)
    assert job.stage == "failed"
    assert "one video at a time" in job.error


def test_a_host_we_name_and_cannot_fetch_says_so_by_name(tmp_path: Path, monkeypatch) -> None:
    """Vimeo, Reddit: refused by name with the way that works, never
    read as an article and answered with "save the page as .txt"."""
    import targum.audio.episode as episode_module

    monkeypatch.setattr(
        episode_module, "find", lambda url: pytest.fail("a named host is never fetched as a page")
    )
    library = Library(tmp_path)
    for address, name in (
        ("https://vimeo.com/76979871", "Vimeo"),
        ("https://www.reddit.com/r/hebrew/comments/1c1ux0h/a_slug/", "Reddit"),
    ):
        job = Job(id="a", source=address)
        library.prepare(job)
        assert job.stage == "failed", address
        assert job.error.startswith(f"{name} doesn't let us fetch"), job.error
        assert "upload the file here" in job.error


def test_a_dropped_video_keeps_the_link_it_was_refused_at(tmp_path: Path) -> None:
    """The reader downloaded the reel we could not fetch and dropped it in: the page still
    links home to the reel. Only in the host table's own shape — a request cannot put an
    address of its choosing on the page."""
    library = Library(tmp_path)
    upload = str(tmp_path / "uploads" / "reel.mp4")
    for came, home in (
        (
            "https://www.instagram.com/kan_news/reel/DSkLv4UE196/?igsh=abc",
            "https://www.instagram.com/reel/DSkLv4UE196",
        ),
        (
            "https://www.tiktok.com/@a/video/7123456789012345678",
            "https://www.tiktok.com/@/video/7123456789012345678",
        ),
        (
            "https://www.facebook.com/reel/1445068414180254/",
            "https://www.facebook.com/watch/?v=1445068414180254",
        ),
        ("https://evil.example/reel/DSkLv4UE196", ""),
        ("javascript:alert(1)", ""),
        ("", ""),
    ):
        job = Job(id="a", source=upload, options={"came_from": came})
        assert library._builder(job).home == home, came
    # A pasted link is its own home, found by the pipeline; the field is not read for it.
    job = Job(
        id="a",
        source="https://www.youtube.com/watch?v=abc123",
        options={"came_from": "https://www.instagram.com/reel/DSkLv4UE196/"},
    )
    assert library._builder(job).home == ""


def test_a_shared_tiktok_link_is_priced_and_carried_as_its_one_address(
    tmp_path: Path, monkeypatch
) -> None:
    """A short link names no video until followed; the quote follows it, and the job
    then carries the canonical address the build fetches and the reader links home to."""
    from targum.video import tiktok as tiktok_module

    asked: list[str] = []

    def pretend(url: str) -> dict:
        asked.append(url)
        return {
            "title": "חידה: שלג",
            "duration": 11.0,
            "webpage_url": "https://www.tiktok.com/@yiramne/video/7485073076758007056",
            "subtitles": {"heb-IL": [{}], "he": [{}]},
            "formats": [{"acodec": "aac"}],
        }

    monkeypatch.setattr(tiktok_module, "describe", pretend)
    monkeypatch.setattr(tiktok_module, "fetch", lambda *a, **k: pytest.fail("no download"))
    monkeypatch.setattr("targum.video.ytdlp_available", lambda: (True, "yt-dlp"))
    job = Job(id="a", source="https://vm.tiktok.com/ZMabc123/")
    Library(tmp_path).prepare(job)
    assert job.error == "" and job.stage in ("ready", "blocked"), job.error
    assert asked == ["https://vm.tiktok.com/ZMabc123/"]
    assert job.source == "https://www.tiktok.com/@/video/7485073076758007056"
    assert job.seconds == 11.0 and job.title == "חידה: שלג"
    # A track TikTok lists is not one the build fetches, so the hearing is still priced.
    assert job.options["subtitles"] is False and job.transcription > 0


def test_a_shared_facebook_link_is_priced_and_carried_as_its_films_number(
    tmp_path: Path, monkeypatch
) -> None:
    """The app's Copy link names no video until followed. The quote follows it, and the
    job carries the film's one address — from the answer's id, because the link can land
    on a group's post, whose address is the post's (measured 2026-09-30)."""
    from targum.video import facebook as facebook_module

    asked: list[str] = []

    def pretend(url: str) -> dict:
        asked.append(url)
        return {
            "id": "2342010796191740",
            "title": "Pan & Zoom feature for small devices",
            "duration": 25.0,
            "webpage_url": "https://www.facebook.com/groups/g/permalink/9263929620305536/",
            "subtitles": {},
            "formats": [{"acodec": "aac"}],
        }

    monkeypatch.setattr(facebook_module, "describe", pretend)
    monkeypatch.setattr(facebook_module, "fetch", lambda *a, **k: pytest.fail("no download"))
    monkeypatch.setattr("targum.video.ytdlp_available", lambda: (True, "yt-dlp"))
    job = Job(id="a", source="https://www.facebook.com/share/v/1AbVYzrYAk/")
    Library(tmp_path).prepare(job)
    assert job.error == "" and job.stage in ("ready", "blocked"), job.error
    assert asked == ["https://www.facebook.com/share/v/1AbVYzrYAk/"]
    assert job.source == "https://www.facebook.com/watch/?v=2342010796191740"
    assert job.seconds == 25.0 and job.title == "Pan & Zoom feature for small devices"
    assert job.options["subtitles"] is False and job.transcription > 0


def test_a_facebook_group_is_one_video_at_a_time(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("targum.video.ytdlp_available", lambda: (False, "install yt-dlp."))
    job = Job(id="a", source="https://www.facebook.com/groups/hebrew")
    Library(tmp_path).prepare(job)
    assert job.stage == "failed"
    assert "one video at a time" in job.error


"""--- the part door ---"""

TALK = "the winter came early. nobody remembered a colder one. the river froze."


def talk(out: Path, fake_audio, parts: int = 3, heard: NullTranscriber | None = None) -> Build:
    """A recording of `parts` twelve-minute parts, built where a signed-out press looks."""
    fake_audio.duration = 720.0 * parts
    fake_audio.pauses = [(720.0 * n - 1.0, 720.0 * n + 1.0) for n in range(1, parts)]
    source = out.parent / "talk.mp3"
    source.write_bytes(b"audio")
    return Build(
        str(source),
        target_language="en",
        source_language="en",
        provider_name="null",
        segmenter=SplitsOnFullStops(),
        transcriber=heard or NullTranscriber(text=TALK, language="en"),
        out_root=out / "local",
    )


def press(port: int, token: str, folder: Path, number: int):
    body = json_module.dumps({"name": folder.name, "number": number}).encode()
    return raw(port, f"/chapter?k={token}", body, "application/json")


def test_a_part_heard_by_a_build_that_died_is_rebuilt_not_called_ready(
    served, fake_audio, monkeypatch
) -> None:
    """The transcript landed and the build did not: the box killed it at the words. The
    door answered `ready` because the transcript was on disk, the page reloaded onto the
    same "not transcribed yet", and every press after that did nothing at all."""
    from targum.ingest.audio import refined_path

    port, token, out = served
    build = talk(out, fake_audio)
    build.run(chapters=1)
    folder = build.resolved_out
    assert build.transcribe_parts([2])
    assert refined_path(folder / "audio", 2).exists()

    queued: list[Job] = []
    enqueue = Library.enqueue
    monkeypatch.setattr(
        Library, "enqueue", lambda self, job: (queued.append(job), enqueue(self, job))
    )
    status, job = press(port, token, folder, 2)
    assert status == 200
    assert job.get("id"), job
    assert job["stage"] == "queued"

    # And the build it queued writes the page, without hearing the part a second time.
    engine = NullTranscriber(text=TALK, language="en")
    monkeypatch.setattr(Library, "_builder", lambda self, job: talk(out, fake_audio, heard=engine))
    Library(out).run(queued[0])
    assert queued[0].stage == "done", queued[0].error
    assert 'id="waiting-note"' not in (folder / "reader" / "sec-0002.html").read_text(
        encoding="utf-8"
    )
    assert engine.spent.calls == 0


def test_a_part_whose_page_was_never_rewritten_is_rebuilt(served, fake_audio) -> None:
    """Heard and translated, and still the old page: the build died after the English
    was written and before the reader was. Every artifact says ready; the page is what
    the reader sees."""
    port, token, out = served
    build = talk(out, fake_audio)
    build.run(chapters=1)
    folder = build.resolved_out
    stale = (folder / "reader" / "sec-0002.html").read_text(encoding="utf-8")
    assert 'id="waiting-note"' in stale

    talk(out, fake_audio).run(chapters=1, also=[2])
    (folder / "reader" / "sec-0002.html").write_text(stale, encoding="utf-8")

    status, job = press(port, token, folder, 2)
    assert status == 200 and job.get("id"), job
    status, answer = press(port, token, folder, 1)
    assert answer == {"ready": True}, "part one's page is up to date"


def test_a_second_press_waits_on_the_build_already_coming(served, fake_audio) -> None:
    """A press while the part is on its way — its own first press, or the prefetch that
    bought it — follows that build rather than queueing another behind it."""
    port, token, out = served
    build = talk(out, fake_audio)
    build.run(chapters=1)
    folder = build.resolved_out
    _status, first = press(port, token, folder, 2)
    _status, second = press(port, token, folder, 2)
    assert first["id"] and second["id"] == first["id"]
    _status, third = press(port, token, folder, 3)
    assert third["id"] != first["id"], "another part is another build"


def test_a_press_buys_the_part_on_its_page_not_the_part_with_its_number(
    served, fake_audio, monkeypatch
) -> None:
    """The page sends its own number. A part that runs long fills two pages, and from
    there on page three is part two — the door bought part three."""
    from targum.models import SegmentedDocument, read_artifact
    from targum.render import builder as builder_module

    monkeypatch.setattr(builder_module, "MAX_SEGMENTS_PER_SECTION", 3)
    port, token, out = served
    build = talk(out, fake_audio)
    build.run(chapters=1)
    folder = build.resolved_out
    segmented = read_artifact(SegmentedDocument, folder / "segments.json")
    assert segmented is not None
    by_id = {segment.id: segment for segment in segmented.segments}
    page = next(
        section
        for section in builder_module.split_sections(segmented)
        if any(by_id[sid].ref == "part 2:waiting" for sid in section.segment_ids)
    )
    assert page.number != 2, "part one runs over two pages"

    queued: list[Job] = []
    enqueue = Library.enqueue
    monkeypatch.setattr(
        Library, "enqueue", lambda self, job: (queued.append(job), enqueue(self, job))
    )
    press(port, token, folder, page.number)
    assert [job.options["parts"] for job in queued] == [[2]]


"""--- one press gets the whole recording, a part at a time (design.md §12, 2026-10-07) ---"""


def opened(port: int, token: str, folder: Path, number: int):
    """What a part's page sends as it opens: the next page, `ahead`."""
    body = json_module.dumps({"name": folder.name, "number": number, "ahead": True}).encode()
    return raw(port, f"/chapter?k={token}", body, "application/json")


def _spied(monkeypatch) -> tuple[list[Job], list[Job]]:
    """Every claim and every job put in the line, without running any of them."""
    claims: list[Job] = []
    queued: list[Job] = []
    claim = Library.claim

    def spy(self, job):
        claims.append(job)
        return claim(self, job)

    monkeypatch.setattr(Library, "claim", spy)
    enqueue = Library.enqueue
    monkeypatch.setattr(
        Library, "enqueue", lambda self, job: (queued.append(job), enqueue(self, job))
    )
    return claims, queued


def test_the_press_makes_the_first_part_and_no_other(served, fake_audio) -> None:
    """The press buys the first part (`FIRST_CHAPTERS`), and its quote is the whole
    recording's length: the credits `Library.claim` takes for it are every part's."""
    from targum.serve import FIRST_CHAPTERS

    _port, _token, out = served
    build = talk(out, fake_audio, parts=3)
    plan = build.plan(chapters=FIRST_CHAPTERS)
    assert plan.audio is not None
    assert plan.audio.duration == 2160.0 and plan.audio.parts == 3, "the quote is the whole"
    build.run(chapters=FIRST_CHAPTERS)
    pages = build.resolved_out / "reader"
    assert 'id="waiting-note"' not in (pages / "sec-0001.html").read_text(encoding="utf-8")
    assert 'id="waiting-note"' in (pages / "sec-0002.html").read_text(encoding="utf-8")
    assert 'id="waiting-note"' in (pages / "sec-0003.html").read_text(encoding="utf-8")


def test_opening_a_part_makes_the_next_once_and_never_two_ahead(
    served, fake_audio, monkeypatch
) -> None:
    """David, 2026-10-07: "only start part 2 once the reader is working on part 1, and
    likewise part 3 when on part 2". Opening part one starts part two, as one claim;
    opening it again starts nothing more; part three is refused while part two is still
    waiting; and once part two is made, opening it starts part three."""
    port, token, out = served
    build = talk(out, fake_audio, parts=3)
    build.run(chapters=1)
    folder = build.resolved_out
    claims, queued = _spied(monkeypatch)

    status, first = opened(port, token, folder, 2)
    assert status == 200 and first["id"] and first["stage"] == "queued", first
    assert [job.options["parts"] for job in queued] == [[2]]
    assert len(claims) == 1, "a part is a claim, through Library.press"
    assert claims[0].estimate > 0, "at the money the part will cost"
    assert not claims[0].audio and claims[0].seconds == 0, (
        "and no credits: the press on the quote took the whole recording's"
    )

    _status, again = opened(port, token, folder, 2)
    assert again["id"] == first["id"], "opened twice, made once"
    assert len(claims) == 1 and len(queued) == 1

    status, ahead = opened(port, token, folder, 3)
    assert status == 409 and ahead == {"waiting": True}, "never two ahead of the reader"
    assert len(claims) == 1 and len(queued) == 1

    # Part two is made; the reader opens it, and part three begins.
    engine = NullTranscriber(text=TALK, language="en")
    monkeypatch.setattr(Library, "_builder", lambda self, job: talk(out, fake_audio, 3, engine))
    Library(out).run(queued[0])
    assert queued[0].stage == "done", queued[0].error
    status, third = opened(port, token, folder, 3)
    assert status == 200 and third["id"] and third["id"] != first["id"], third
    assert [job.options["parts"] for job in queued] == [[2], [3]]
    assert len(claims) == 2

    # And a part already made is never made, or charged, again.
    _status, made = opened(port, token, folder, 2)
    assert made == {"ready": True}
    assert len(claims) == 2 and len(queued) == 2
    assert all(not job.audio and job.seconds == 0 for job in claims), "no credits, ever"


def test_a_part_the_reader_opens_is_made_whichever_it_is(served, fake_audio, monkeypatch) -> None:
    """David, 2026-10-07: opening any waiting part starts it — part three straight from the
    contents page, with part two still waiting. The one-ahead rule is about making ahead of
    the part opened, not the part itself. Still one claim, and opened again it joins the
    build already coming rather than making or charging a second."""
    port, token, out = served
    build = talk(out, fake_audio, parts=3)
    build.run(chapters=1)
    folder = build.resolved_out
    claims, queued = _spied(monkeypatch)

    status, third = press(port, token, folder, 3)
    assert status == 200 and third["id"] and third["stage"] == "queued", third
    assert [job.options["parts"] for job in queued] == [[3]]
    assert len(claims) == 1 and not claims[0].audio and claims[0].seconds == 0

    _status, again = press(port, token, folder, 3)
    assert again["id"] == third["id"] and len(claims) == 1 and len(queued) == 1


def test_every_part_at_once_is_not_a_door_and_the_bell_says_which_part(
    served, fake_audio, monkeypatch
) -> None:
    """David, 2026-10-07: the contents page has no Prepare all for a recording, and that
    was the one thing that asked for every part at once — so `all` on a recording is not
    found, and nothing is claimed or queued. And the list of builds the page follows says
    which text and which parts each is making, so a waiting row can say it is being made."""
    port, token, out = served
    build = talk(out, fake_audio, parts=3)
    build.run(chapters=1)
    folder = build.resolved_out
    claims, queued = _spied(monkeypatch)

    body = json_module.dumps({"name": folder.name, "all": True}).encode()
    status, answer = raw(port, f"/chapter?k={token}", body, "application/json")
    assert status == 404 and answer == {"error": "not found"}, answer
    assert claims == [] and queued == []

    status, third = press(port, token, folder, 3)
    assert status == 200 and third["id"], third
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", f"/jobs?k={token}")
        jobs = json_module.loads(connection.getresponse().read())["jobs"]
    finally:
        connection.close()
    row = next(job for job in jobs if job["id"] == third["id"])
    assert row["folder"] == folder.name and row["making"] == [3], row
    assert row["said"], "with the line the bell says about it"


def test_a_part_the_rails_refuse_is_not_made_and_the_answer_says_why(
    served, fake_audio, monkeypatch
) -> None:
    """Out of room on a rail, nothing is queued, and the refusal comes back in words for
    the door to say."""
    port, token, out = served
    build = talk(out, fake_audio, parts=2)
    build.run(chapters=1)
    queued: list[Job] = []
    monkeypatch.setattr(Library, "enqueue", lambda self, job: queued.append(job))
    monkeypatch.setattr(
        Library, "claim", lambda self, job: "That's a lot to get ready at once. Try again later."
    )
    status, refused = opened(port, token, build.resolved_out, 2)
    assert status == 402 and refused["stage"] == "blocked"
    assert refused["blocked"].startswith("That's a lot to get ready at once")
    assert queued == []


def test_a_part_is_asked_for_only_by_the_readers_own_page() -> None:
    """The model cannot make a part: nothing the connector or the chat holds reaches the
    door a part's page knocks on. A part is made from the reader's own visit, under the
    consent of the press on the recording's quote, and never on a model's decision."""
    root = Path(__file__).parents[1] / "src" / "targum"
    for name in ("chat/tools.py", "connector.py", "mcp_http.py", "telegram.py"):
        path = root / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for door in ('"/chapter"', "_buy_parts", "._chapter("):
            assert door not in text, f"{name} reaches {door}"


def test_a_part_build_is_named_by_its_recording_and_its_part(
    served, fake_audio, monkeypatch
) -> None:
    """David, 2026-11-23: a part build had no title, so the waiting card's "Yours, ahead
    of it" drew a bare Cancel beside an empty line for each part. It is named now: the
    recording's title and which part, in the recording's language."""
    port, token, out = served
    build = talk(out, fake_audio, parts=3)
    build.run(chapters=1)
    folder = build.resolved_out
    _claims, queued = _spied(monkeypatch)
    title = json_module.loads((folder / "document.json").read_text(encoding="utf-8"))["title"]

    status, made = opened(port, token, folder, 2)
    assert status == 200, made
    assert title and queued[0].title == f"{title} · Part 2"
    assert made["title"] == f"{title} · Part 2"


def test_a_full_recording_allowance_refuses_recordings_and_not_a_photo(served, monkeypatch) -> None:
    """The allowance is for recordings (David, 2026-12-16): with it full, a 213 KB photo
    of a page was refused as taking "your recordings over 8 GB". A picture and a PDF
    have their own ceilings and go up; a recording is still refused."""
    import targum.serve as serve_module

    port, token, _out = served
    monkeypatch.setattr(serve_module, "MEDIA_QUOTA_BYTES", 5)
    monkeypatch.setattr(serve_module.Library, "used", lambda self, home: 5)
    status, answer = begin(port, token, name="talk.mp3", size=1)
    assert status == 413 and "recordings over" in answer["error"]
    status, answer = begin(port, token, name="film.mp4", size=1)
    assert status == 413
    for name in ("photo.jpg", "page.heic", "book.pdf"):
        status, opened = begin(port, token, name=name, size=10)
        assert status == 200 and opened["upload"], (name, opened)


def test_the_operator_is_not_held_to_the_recordings_allowance(served, monkeypatch) -> None:
    """The allowance is a reader's. The operator, named in `TARGUM_OPERATORS`, was told
    to delete a recording at 8 GB (David, 2026-12-29); a reader still is."""
    import types

    import targum.serve as serve_module

    port, token, _out = served
    monkeypatch.setattr(serve_module, "MEDIA_QUOTA_BYTES", 5)
    monkeypatch.setattr(serve_module.Library, "used", lambda self, home: 5)
    monkeypatch.setenv("TARGUM_OPERATORS", "owner@example.com")
    me = types.SimpleNamespace(id=1, email="Owner@Example.com")
    monkeypatch.setattr(serve_module.Handler, "_person", lambda self: me)
    status, opened = begin(port, token, name="film.mp4", size=1)
    assert status == 200 and opened["upload"], opened
    me.email = "reader@example.com"
    status, answer = begin(port, token, name="film.mp4", size=1)
    assert status == 413 and "recordings over" in answer["error"]


def test_a_linked_copy_is_counted_once_and_a_stale_download_is_swept(tmp_path) -> None:
    """The copy beside a reader is a link to its part (2026-12-29), so the allowance
    counts those bytes once; and a download yt-dlp left unfinished goes after a day."""
    import os
    import time

    library = Library(tmp_path)
    home = tmp_path / "p1"
    part = home / "talk" / "audio" / "parts" / "part-001.mp4"
    part.parent.mkdir(parents=True)
    part.write_bytes(b"x" * 100)
    beside = home / "talk" / "reader" / "video" / "part-001.mp4"
    beside.parent.mkdir(parents=True)
    os.link(part, beside)
    assert library.used(home) == 100

    stale = home / "talk" / "audio" / "source.f399.mp4.part"
    fresh = home / "talk" / "audio" / "source.f137.mp4.part"
    stale.write_bytes(b"y" * 10)
    fresh.write_bytes(b"z" * 10)
    old = time.time() - 2 * 24 * 60 * 60
    os.utime(stale, (old, old))
    library.sweep_uploads(home)
    assert not stale.exists() and fresh.exists()


def test_the_video_beside_a_reader_is_the_same_file_as_its_part(tmp_path) -> None:
    """No second copy of every part (2026-12-29): a link where the disk allows, and a
    part re-cut later is linked again, not left playing the old one."""
    import os
    import time

    from targum.render.builder import _copy_beside

    part = tmp_path / "audio" / "parts" / "part-001.mp4"
    part.parent.mkdir(parents=True)
    part.write_bytes(b"first")
    beside = tmp_path / "reader" / "video" / "part-001.mp4"
    _copy_beside(part, beside)
    assert os.path.samefile(part, beside)

    recut = part.with_name("recut.mp4")
    recut.write_bytes(b"second cut")
    later = time.time() + 5
    os.utime(recut, (later, later))
    os.replace(recut, part)
    _copy_beside(part, beside)
    assert os.path.samefile(part, beside) and beside.read_bytes() == b"second cut"
