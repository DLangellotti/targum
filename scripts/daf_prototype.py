"""A prototype of the daf, targum's way: Berakhot 2a for David to judge (targum-internal#775).

Not the feature. One amud, written to one self-contained page that fetches nothing, so it
can be opened from disk or served by anything and judged against design.md before a line
of the real reader changes ("A new page needs a design spec and judged screenshots before
it is previewed"). The design it draws is `docs/daf-reader-design.md`.

What is real here and what is not:

- **Real:** the texts (Sefaria: the William Davidson Edition's vocalized Gemara, English
  and Hebrew Steinsaltz; Rashi and Tosafot, Vilna Edition), the layout library
  (`daf-renderer`, MIT, vendored under `render/assets/vendor/`), targum's own reading
  faces, and every Aramaic card's contents. Those come from targum's Aramaic hand table
  (`annotate.aramaic.look_up`), its Talmud abbreviations and its argument terms
  (`annotate.closed`), exactly what a built reader would show.
- **Not real:** a Hebrew word's card says which list it would go to and what the
  function-word table knows, and nothing more. A built daf gets its Hebrew meanings from
  the Hebrew annotator (DICTA), which this does not run. Saving is drawn but stores
  nothing.

    PYTHONPATH=src python scripts/daf_prototype.py --out /tmp/daf
    PYTHONPATH=src python scripts/daf_prototype.py --out /tmp/daf --fetch   # refresh the fixture
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

from targum.annotate import aramaic
from targum.annotate.closed import MOVES, abbreviation, argument_term, common_gloss
from targum.render import builder

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "sefaria" / "berakhot-2a-daf.json"
VENDOR = ROOT / "src" / "targum" / "render" / "assets" / "vendor" / "daf-renderer"

#: Where Sefaria keeps each text, and the version this reads.
SOURCES: dict[str, tuple[str, str, str]] = {
    "gemara": ("Berakhot 2a", "hebrew", "William Davidson Edition - Vocalized Aramaic"),
    "english": ("Berakhot 2a", "english", "William Davidson Edition - English"),
    "steinsaltz": ("Steinsaltz on Berakhot 2a", "hebrew", "William Davidson Edition - Hebrew"),
    "rashi": ("Rashi on Berakhot 2a", "hebrew", "Vilna Edition"),
    "tosafot": ("Tosafot on Berakhot 2a", "hebrew", "Vilna Edition"),
}

_POINTS = re.compile(r"[֑-ׇ]")
_TAGS = re.compile(r"<[^>]+>")
_HEBREW_WORD = re.compile(r"[א-ת֑-ׇ׳״\"'״׳]+")
#: The Gemara's print head, unpointed, which ends the Mishnah of the amud. Compared bare,
#: because Sefaria and this file need not order a letter's marks alike.
_GEMARA_HEAD = "גמ׳"


def fetch() -> dict[str, Any]:
    from urllib.parse import quote
    from urllib.request import urlopen

    out: dict[str, Any] = {}
    for name, (ref, language, version) in SOURCES.items():
        url = (
            "https://www.sefaria.org/api/v3/texts/"
            + quote(ref)
            + "?version="
            + quote(f"{language}|{version}")
        )
        found = json.load(urlopen(url))["versions"][0]
        out[name] = {
            "title": found["versionTitle"],
            "license": found.get("license"),
            "text": found["text"],
        }
    return out


def bare(text: str) -> str:
    return _POINTS.sub("", text)


def plain(text: str) -> str:
    return html.unescape(_TAGS.sub("", text))


# -- the cards -------------------------------------------------------------------------


def aramaic_card(form: str, following: list[str]) -> dict[str, Any]:
    """What a Gemara word's card says, from targum's own tables only."""
    card: dict[str, Any] = {"list": "arc", "form": form}
    found = aramaic.look_up(form)
    if found is not None:
        card["lemma"] = found.headword
        card["gloss"] = aramaic.sense(aramaic.HAND + found.headword) if found.headword else ""
        if found.prefixes:
            card["prefix"] = found.prefixes
        if found.name:
            card["name"] = True
    short = abbreviation(bare(form))
    if short is not None:
        card["abbreviation"] = [reading for reading, _ in short.readings]
    term = argument_term([bare(form), *(bare(word) for word in following[:3])])
    if term is not None:
        phrase, said, length = term
        card["move"] = {"phrase": phrase, "kind": said.move, "gloss": said.gloss, "words": length}
    return card


def hebrew_card(form: str) -> dict[str, Any]:
    """What a Hebrew word's card can say without the Hebrew annotator: its list, and the
    function-word table where it knows the word. A built daf says much more."""
    card: dict[str, Any] = {"list": "he", "form": form}
    folded = bare(form).strip("״׳\"'")
    gloss = common_gloss(folded)
    if gloss:
        card["gloss"] = gloss
    short = abbreviation(bare(form))
    if short is not None:
        card["abbreviation"] = [reading for reading, _ in short.readings]
    return card


# -- the page --------------------------------------------------------------------------


def words_of(text: str) -> list[tuple[str, bool]]:
    """A segment's runs, in order: (run, is_word). Markup is dropped; the print head kept."""
    clean = plain(text)
    out: list[tuple[str, bool]] = []
    at = 0
    for match in _HEBREW_WORD.finditer(clean):
        if match.start() > at:
            out.append((clean[at : match.start()], False))
        out.append((match.group(0), True))
        at = match.end()
    if at < len(clean):
        out.append((clean[at:], False))
    return out


def render_segment(
    number: int, text: str, hebrew_segment: bool, cards: list[dict[str, Any]]
) -> tuple[str, list[str]]:
    """One segment as spans: each word a tappable span carrying its card's index. Inside
    the Gemara a quotation in ״…״ is Hebrew (a verse, the Mishnah quoted) and opens the
    Hebrew card; everything else is Aramaic. Returns the html and the bare words, for
    matching a dibbur hamatchil."""
    runs = words_of(text)
    words = [run for run, is_word in runs if is_word]
    parts: list[str] = []
    quoting = False
    word_at = 0
    for run, is_word in runs:
        if not is_word:
            quoting ^= run.count("״") % 2 == 1 if "״" in run else False
            parts.append(html.escape(run))
            continue
        opens = run.startswith("״")
        closes = run.endswith("״") and len(run) > 1
        inside = quoting or opens
        hebrew = hebrew_segment or inside
        following = words[word_at + 1 : word_at + 4]
        card = hebrew_card(run) if hebrew else aramaic_card(run, following)
        cards.append(card)
        index = len(cards) - 1
        classes = ["w", "he" if hebrew else "arc"]
        if "move" in card:
            classes.append("move")
            classes.append(f"move-{card['move']['kind']}")
        if bare(run) in (_GEMARA_HEAD, "מאימתי") and word_at == 0:
            classes.append("head")
        parts.append(
            f'<span class="{" ".join(classes)}" data-c="{index}" data-seg="{number}"'
            f' tabindex="0">{html.escape(run)}</span>'
        )
        if opens and not closes:
            quoting = True
        elif closes and not opens:
            quoting = False
        word_at += 1
    return "".join(parts), [bare(word) for word in words]


def dibbur(comment: str) -> tuple[str, str]:
    """A comment's opening words (the dibbur hamatchil) and the rest, split at its dash."""
    for dash in (" – ", " - ", " — "):
        if dash in comment:
            head, _, rest = comment.partition(dash)
            return head.strip(), rest.strip()
    return "", comment


def commentary_html(
    who: str, by_segment: list[list[str]], cards: list[dict[str, Any]]
) -> tuple[str, list[dict[str, Any]]]:
    """A commentary's comments in page order, each carrying the segment it is on; its
    words tappable into the Hebrew list; its opening words linked to its segment."""
    parts: list[str] = []
    notes: list[dict[str, Any]] = []
    for segment, comments in enumerate(by_segment):
        for comment in comments:
            head, rest = dibbur(plain(comment))
            note = {"who": who, "seg": segment, "head": bare(head)}
            notes.append(note)
            body = []
            for chunk, is_head in ((head, True), (rest, False)):
                if not chunk:
                    continue
                spans = []
                for run, is_word in words_of(chunk):
                    if not is_word:
                        spans.append(html.escape(run))
                        continue
                    cards.append(hebrew_card(run))
                    spans.append(
                        f'<span class="w he" data-c="{len(cards) - 1}" tabindex="0">'
                        f"{html.escape(run)}</span>"
                    )
                inner = "".join(spans)
                body.append(
                    f'<b class="dh" data-seg="{segment}">{inner}</b> ' if is_head else inner
                )
            parts.append(
                f'<span class="cmt" data-who="{who}" data-seg="{segment}">{"".join(body)}</span> '
            )
    return "".join(parts), notes


def build(data: dict[str, Any]) -> str:
    cards: list[dict[str, Any]] = []
    gemara_text: list[str] = data["gemara"]["text"]
    main_parts: list[str] = []
    spine: list[str] = []
    segment_words: dict[int, list[str]] = {}
    hebrew = True
    for number, text in enumerate(gemara_text):
        if _GEMARA_HEAD in bare(plain(text)):
            hebrew = False
        drawn, words = render_segment(number, text, hebrew, cards)
        segment_words[number] = words
        marker = (
            f'<button class="seg-n" type="button" data-seg="{number}" '
            f'aria-label="Explain line {number + 1}">{number + 1}</button>'
        )
        main_parts.append(f'<span class="seg" data-seg="{number}">{marker}{drawn}</span> ')
        spine.append(f'<p class="seg" data-seg="{number}">{marker}{drawn}</p>')

    rashi, rashi_notes = commentary_html("rashi", data["rashi"]["text"], cards)
    tosafot, tosafot_notes = commentary_html("tosafot", data["tosafot"]["text"], cards)
    explained = [
        {"he": plain(he), "en": plain(en)}
        for he, en in zip(data["steinsaltz"]["text"], data["english"]["text"], strict=False)
    ]
    # Per segment, which comments are on it: the phone's sheet reads these.
    on_segment: dict[int, int] = {}
    for note in [*rashi_notes, *tosafot_notes]:
        on_segment[note["seg"]] = on_segment.get(note["seg"], 0) + 1

    payload = {
        "cards": cards,
        "explained": explained,
        "notes": [*rashi_notes, *tosafot_notes],
        "words": segment_words,
        "moves": MOVES,
        "commented": on_segment,
    }
    face = str(builder._hebrew_face(biblical=True))
    chrome = (
        "<style>@font-face{font-family:'Source Sans 3';src:url("
        + builder._data_uri("fonts/SourceSans3.woff2")
        + ") format('woff2');font-display:block}</style>"
    )
    renderer = (VENDOR / "daf-renderer.min.js").read_text(encoding="utf-8")
    template = (Path(__file__).parent / "daf_prototype.html").read_text(encoding="utf-8")
    return (
        template.replace("{{FACE}}", face + chrome)
        .replace("{{MAIN}}", "".join(main_parts))
        .replace("{{INNER}}", rashi)
        .replace("{{OUTER}}", tosafot)
        .replace("{{SPINE}}", "".join(spine))
        .replace("{{RENDERER}}", renderer)
        .replace("{{DATA}}", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true", help="refresh the saved texts")
    args = parser.parse_args()
    if args.fetch:
        FIXTURE.write_text(json.dumps(fetch(), ensure_ascii=False, indent=1), encoding="utf-8")
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    page = args.out / "berakhot-2a.html"
    page.write_text(build(data), encoding="utf-8")
    print(page, file=sys.stderr)


if __name__ == "__main__":
    main()
