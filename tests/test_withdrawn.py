"""The chanted Torah is withdrawn everywhere (design.md §12, 2026-12-01).

Sources for Jewish texts are Orthodox Jewish only, and PocketTorah's chanting was made by
many volunteer readers, women among them. A build never attaches it, the leyning command
refuses, and a portion's page already cut is served without it.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from targum import withdrawn
from targum.recording import index as recording_index

SPOKEN = {"0805.000-6ed2fe": [1.0, 9.0]}
CHANTED = {"0805.000-6ed2fe": [0.46, 20.22]}


def _page(language_said: str = "Chanted by") -> bytes:
    """A portion's aliyah as the builder cut it before the withdrawal, trimmed to the
    parts the withdrawal touches."""
    data = {
        "schemaVersion": 1,
        "speech": {
            "audio": "audio/chanted-0002.mp3",
            "spans": CHANTED,
            "words": {"0805.000-6ed2fe": [[0, 3, 0.5, 1.0]]},
            "voices": [
                {"key": "chanted", "audio": "audio/chanted-0002.mp3", "spans": CHANTED},
                {"key": "spoken", "audio": "audio/spoken-0002.mp3", "spans": SPOKEN},
            ],
        },
        "note": "</p> in a line",
    }
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return (
        '<html><body><div class="listen" id="listen">'
        '<button type="button" class="listen-play" data-play-scene></button>\n'
        '      <button type="button" class="listen-voice" id="voices-open" data-pop="voices">\n'
        '        <span class="listen-voice-now" id="voice-now">Chanted</span>\n'
        "      </button>\n    </div>"
        '  <div class="bar-pop voices-pop" id="voices" role="group" dir="ltr">\n'
        '    <div class="group recordings" id="recordings" role="group">'
        '<button type="button" class="recording-key on" data-recording="chanted">'
        '<span class="pick-name">Chanted</span><span class="pick-meta">PocketTorah</span></button>'
        '<button type="button" class="recording-key" data-recording="spoken">'
        '<span class="pick-name">Spoken</span></button>    </div>\n  </div>\n'
        '  <div class="bar-pop rates-pop" id="rates"></div>'
        f'<p class="m-note more-credit">{language_said} PocketTorah, Avery-Binder trope'
        " · CC BY-SA 3.0</p>"
        '<p class="m-note more-credit">Read by Rabbi Dan Be&#39;eri · CC BY-SA 3.0</p>'
        f'<p class="credit">{language_said} PocketTorah, Avery-Binder trope · '
        '<a href="https://creativecommons.org/licenses/by-sa/3.0/" rel="noopener">'
        "CC BY-SA 3.0</a></p>"
        f'<script type="application/json" id="targum-data">{blob}</script>'
        "</body></html>"
    ).encode()


def _data(page: bytes) -> dict:
    start = page.index(b'id="targum-data">') + len(b'id="targum-data">')
    return json.loads(page[start : page.index(b"</script>", start)])


@pytest.mark.parametrize("said", ["Chanted by", "Поёт"])
def test_a_cut_page_is_served_with_the_spoken_reading_alone(said: str) -> None:
    served = withdrawn.page(_page(said))
    assert b"PocketTorah" not in served and b"chanted-" not in served
    assert b'id="voices-open"' not in served and b'id="voices"' not in served
    assert b'id="rates"' in served and b"listen-play" in served
    assert b"Rabbi Dan Be&#39;eri" in served
    speech = _data(served)["speech"]
    assert speech == {"audio": "audio/spoken-0002.mp3", "spans": SPOKEN}
    # Nothing in the data closes the script early.
    assert _data(served)["note"] == "</p> in a line" and b"</p> in a line" not in served


def test_a_page_with_chanting_alone_has_no_reading_left() -> None:
    data = {"speech": {"audio": "audio/chanted-0001.mp3", "spans": CHANTED}}
    page = (
        '<script type="application/json" id="targum-data">' + json.dumps(data) + "</script>"
    ).encode()
    assert "speech" not in _data(withdrawn.page(page))


def test_a_page_without_chanting_is_untouched() -> None:
    plain = b'<html><p class="credit">Read by Rabbi Dan Be&#39;eri</p></html>'
    assert withdrawn.page(plain) is plain


def test_only_the_chanted_files_are_refused() -> None:
    assert withdrawn.is_withdrawn_audio("chanted-0001.mp3")
    assert withdrawn.is_withdrawn_audio("audio/chanted-0012.mp3")
    assert not withdrawn.is_withdrawn_audio("spoken-0001.mp3")


def test_no_build_reads_a_pockettorah_recording(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(recording_index, "root", lambda: tmp_path)
    source = "sefaria:Exodus 1:1-6:1"
    for credit, kept in (("PocketTorah, Avery-Binder trope", False), ("Rabbi Dan Be'eri", True)):
        folder = recording_index.folder(source)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / recording_index.MANIFEST).write_text(
            json.dumps(
                {"source": source, "credit": credit, "licence": "CC BY-SA 3.0", "parts": []}
            ),
            encoding="utf-8",
        )
        assert (recording_index.load(source) is not None) is kept, credit


def test_the_leyning_command_refuses() -> None:
    from typer.testing import CliRunner

    from targum.cli import app

    said = CliRunner().invoke(app, ["parasha", "leyning", "--only", "bereshit"])
    assert said.exit_code == 1
    assert "withdrawn" in said.output
