"""Recordings withdrawn from pages already cut (David, 2026-12-01; design.md §12).

Sources for Jewish texts are Orthodox Jewish only, so PocketTorah's chanting of the Torah
(many volunteer readers, women among them) is withdrawn. A portion's reader is cut once
and shipped on its own, and the pages already on the box carry the chanting three ways:
the page's data names `audio/chanted-NNNN.mp3` as the reading it opens on, the player
has a Chanted/Spoken switch, and the credits name PocketTorah. This takes all three out
of a page as it is served, so a deploy withdraws it with no new cut. The files
themselves are refused by `serve` (`is_withdrawn_audio`). The spoken reading (Rabbi Dan
Be'eri) stays, and becomes the reading the page opens on.

A page cut after this has none of it: `recording.index` reads no withdrawn recording.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any

#: A file of a withdrawn recording beside a reader.
_AUDIO = re.compile(r"(?:^|/)chanted-\d{4}\.mp3$")
#: The page's data, which names the readings.
_DATA = re.compile(
    rb'(<script type="application/json" id="targum-data">)(.*?)(</script>)', re.DOTALL
)
#: The player's switch between the two readings, and its panel.
_SWITCH = re.compile(
    rb'\s*<button type="button" class="listen-voice" id="voices-open".*?</button>', re.DOTALL
)
_PANEL = re.compile(
    rb'\s*<div class="bar-pop voices-pop" id="voices"[^>]*>\s*'
    rb'<div class="group recordings"[^>]*>.*?</div>\s*</div>',
    re.DOTALL,
)
#: A credit line naming PocketTorah, in whatever language the page says "Chanted by".
_CREDIT = re.compile(rb'<p class="[^"]*credit[^"]*">[^<]*PocketTorah.*?</p>', re.DOTALL)
_MARK = b"chanted-"


def is_withdrawn_audio(name: str) -> bool:
    """Whether a reader's file is a withdrawn recording, which is never served."""
    return bool(_AUDIO.search(name))


def _speech(data: dict[str, Any]) -> bool:
    """Make the spoken reading the page's only one. Whether anything changed."""
    speech = data.get("speech")
    if not isinstance(speech, dict):
        return False
    voices = [v for v in speech.get("voices") or [] if isinstance(v, dict)]
    if not voices and _MARK.decode() not in str(speech.get("audio") or ""):
        return False
    kept = [v for v in voices if v.get("key") != "chanted"]
    if not kept:
        # Chanting and nothing else: the page has no reading to play.
        data.pop("speech", None)
        return True
    spoken = kept[0]
    speech.pop("voices", None)
    speech.pop("words", None)
    speech["audio"] = spoken.get("audio", "")
    speech["spans"] = spoken.get("spans", {})
    if spoken.get("words"):
        speech["words"] = spoken["words"]
    return True


def _data(match: re.Match[bytes]) -> bytes:
    try:
        data = json.loads(match.group(2))
    except ValueError:
        return match.group(0)
    if not isinstance(data, dict) or not _speech(data):
        return match.group(0)
    # As the builder embeds it: nothing in the data may close the script element.
    text = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return match.group(1) + text.encode("utf-8") + match.group(3)


@lru_cache(maxsize=16)
def _page(body: bytes) -> bytes:
    page = _DATA.sub(_data, body, count=1)
    page = _SWITCH.sub(b"", page)
    page = _PANEL.sub(b"", page)
    return _CREDIT.sub(b"", page)


def page(body: bytes) -> bytes:
    """A cut reader's page with the withdrawn chanting taken out. Untouched where it has
    none, which is every page but a portion's or a haftarah's cut before 2026-12-01."""
    if _MARK not in body and b"PocketTorah" not in body:
        return body
    return _page(body)
