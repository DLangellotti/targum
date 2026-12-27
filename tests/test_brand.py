"""The design guidelines, enforced.

`design.md` at the root of this repository is the source. It replaced `Design updated.pdf`
on 2026-08-29, which had itself replaced `Design.pdf` on Aug 24 2026 — and the reason it
moved out of the vault and into the repository is the reason this file exists: a guideline
nobody can run is a guideline that drifts. The palette held for three months and then a
stray #b4553f arrived for an error state, and nothing said so. The PDF drifted the same
way, in three places, while still being called binding.

These are the parts of design.md a machine can check. What cannot be tested lives there
and not here — whether motion is *purposeful*, whether the voice sounds like a
designer-engineer explaining a decision.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ASSETS = Path(__file__).resolve().parents[1] / "src/targum/render/assets"
TEMPLATES = Path(__file__).resolve().parents[1] / "src/targum/render/templates"
SERVE = Path(__file__).resolve().parents[1] / "src/targum/serve.py"

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "design.md"

STYLESHEETS = sorted(ASSETS.glob("*.css"))
SCRIPTS = sorted(ASSETS.glob("*.js"))
PAGES = sorted(TEMPLATES.glob("*.j2"))

# §4. Every colour the interface is allowed to be. There is one look (design.md §12,
# 2026-09-19), so "on ink" below means §9's inverted block, a film's letterbox or the
# public pages' band — a dark *surface on a light page* — and never a dark page.
PALETTE = {
    "#fbf9f5": "page",
    "#171614": "the ink surface",
    "#f3efe7": "page raised",
    "#201e1b": "raised, on ink",
    "#e2dcd1": "rule",
    "#322e29": "rule, on ink",
    "#1c1a17": "ink",
    "#e6e1d8": "text on ink",
    "#6b645c": "muted",
    "#9a9288": "muted, on ink",
    "#7a5c38": "accent working",
    "#c8a778": "accent working, on ink / the wash",
    # The gold: the mark's column in mail and /connect's underline. Never a focus ring
    # since 2026-10-11 (§12, "The focus ring is teal everywhere").
    "#b8935e": "gold, the mark's",
    "#a5824f": "the mark's translation column on paper",
    # The knowledge ramp used to be four gold steps written out per surface, and it is why
    # every chart on the progress page read brown. It climbs to leaf now — tints of
    # --leaf mixed against --paper, so "known"
    # is the most present step (words.css). §4 gives "known" to leaf by name, so
    # the scale and the functional colour finally agree. The five gold steps that are
    # left over are not listed here any more: unlisted means a stray, which is what a
    # reintroduced brown ramp would be.
    "#c3bdb1": "chart off",
    "#e7e1d6": "chart grid",
    "#cfc7ba": "chart axis",
    # Functional colour (§4): UI features only, never the identity.
    "#5a7340": "leaf",
    "#a8c37e": "leaf, on ink",
    "#b4553f": "clay",
    "#e0937d": "clay, on ink",
    "#6b5a8e": "iris",
    "#b3a3d6": "iris, on ink",
    # The bright set (§4): peak moments, one hue at a time.
    "#e2a33c": "sun",
    "#7ba646": "leaf-bright",
    "#8e74c9": "iris-bright",
    "#c2517a": "rose",
    # Deep paper (§9): structural only, never a text background.
    "#ece7de": "desk",
    # The desk's own values (§13, 2026-09-11): the one cool hue that marks a control, on
    # paper and on ink, and the text on it; the well's rule; the ink bar. The ground, the
    # card and the glass bar are values already here.
    "#1f6f6b": "teal",
    "#6fb8b3": "teal, on ink",
    "#0f1a19": "text on teal, on ink",
    "#cfc7b9": "well",
    "#0c0b0a": "the ink bar",
    # The other two deep paper tones are already above: #e7e1d6 doubles as the chart
    # grid and #e6e1d8 as the text on an ink surface. Same values, different jobs.
    # The max-contrast pair (§9).
    "#fffdf9": "page, switched on",
    "#121110": "ink, switched on",
}

# §4. The bright set lives on ink. On paper it is allowed only as a graphic at 3:1 or
# better, and two of the four do not reach that, so they are ink-panel only.
INK_ONLY = {"#e2a33c": 2.09, "#7ba646": 2.70}

# §1 and §10. The identity is flat forever; the gloss recipe is for UI only.
IDENTITY = ("brand-mark", "brand", "lockup", "wordmark")

# §8. Radii are exact, and never snapped: the reader's 4/5/6/8, and since 2026-09-11 the
# desk's own 8/12/16/24 (§13), which a rule names by its token.
RADII = {"4px", "5px", "6px", "8px", "12px", "16px", "24px", "999px", "50%", "0"}
RADIUS_TOKENS = {
    "--radius-control": "8px",
    "--radius-row": "12px",
    "--radius-card": "16px",
    "--radius-sheet": "24px",
}

# §5. The type scale. `em` sizes are relative to a component already on the scale.
# §5, plus the landing display step §12 records (2026-08-31): a public landing page's one
# headline, 2.75rem on a wide window and 2.25rem on a phone, and nowhere inside the product.
SIZES = {
    "2.75rem",
    "2.25rem",
    # §12, 2026-10-09 ("The boards are the desk"): every desk page's title, on the desk under
    # the bar, and the boards' big figures — 34px at a 1440 window. A section's title is the
    # serif at 1.5rem (24px), already on the scale.
    "1.9375rem",
    "1.75rem",
    "1.5rem",
    "1.5em",
    # §13: section titles and meta on the desk.
    "1.25rem",
    "0.875rem",
    "1.0625rem",
    "0.9375rem",
    "0.8125rem",
    "0.6875rem",
}


def hexes(text: str) -> set[str]:
    # Comments explain the palette and name colours that are deliberately not used.
    # What matters is what the interface paints with.
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    out = set()
    for raw in re.findall(r"#[0-9a-fA-F]{3,8}\b", text):
        value = raw.lower()
        if len(value) == 4:
            value = "#" + "".join(c * 2 for c in value[1:])
        out.add(value[:7])
    return out


@pytest.mark.parametrize("sheet", STYLESHEETS, ids=lambda p: p.name)
def test_only_brand_colours(sheet: Path) -> None:
    """One warm hue and its neutrals. No burgundy, no orange, no blue, no invented reds."""
    stray = hexes(sheet.read_text(encoding="utf-8")) - set(PALETTE)
    assert not stray, f"{sheet.name} uses colours that are not in the palette: {sorted(stray)}"


@pytest.mark.parametrize("sheet", STYLESHEETS, ids=lambda p: p.name)
def test_radii_are_on_the_scale(sheet: Path) -> None:
    """The reader's 4 controls, 5 rows, 6 cards, 8 panels; the desk's 8, 12, 16, 24; 999
    pills. A rule may name a corner by its token, and the token is on the scale."""
    for value in re.findall(r"border-radius:\s*([^;]+);", sheet.read_text(encoding="utf-8")):
        for corner in value.split():
            if corner.startswith("var(--radius-"):
                assert corner[4:-1] in RADIUS_TOKENS, f"{sheet.name}: {corner} is no token"
                continue
            assert corner in RADII, (
                f"{sheet.name}: border-radius {value.strip()!r} is off the scale"
            )


def test_the_radius_tokens_are_the_scale() -> None:
    """§13: the desk names its corners once, in the stylesheet every page loads (§11)."""
    text = (ASSETS / "tokens.css").read_text(encoding="utf-8")
    for token, size in RADIUS_TOKENS.items():
        found = set(re.findall(rf"{token}:\s*([^;]+);", text))
        assert found == {size}, f"{token} should be {size} everywhere, found {found}"


@pytest.mark.parametrize("sheet", STYLESHEETS, ids=lambda p: p.name)
def test_absolute_type_sizes_are_on_the_scale(sheet: Path) -> None:
    """Sizes in rem or px are the scale itself; em sizes are relative and exempt."""
    for value in re.findall(r"font-size:\s*([^;]+);", sheet.read_text(encoding="utf-8")):
        size = value.strip()
        if size.endswith("em") and not size.endswith("rem"):
            continue
        if size.startswith("var(") or size.endswith("%"):
            continue
        # §13: the desk's rem scales with the screen, from 16px on a phone to 22px on a
        # television, on the root and nowhere else. The one clamp the scale allows.
        if size.startswith("clamp(") and sheet.name == "chrome.css":
            continue
        assert size in SIZES, f"{sheet.name}: font-size {size!r} is off the scale"


FOCUS = "#1f6f6b"
FOCUS_ON_INK = "#6fb8b3"


def test_the_focus_ring_is_one_colour() -> None:
    """§4 gives one focus colour, teal, defined once with the tokens (§11), and teal on
    ink where a press stands on an ink surface (§12, 2026-10-11)."""
    text = (ASSETS / "tokens.css").read_text(encoding="utf-8")
    rings = set(re.findall(r"--focus:\s*([^;]+);", text))
    assert rings == {FOCUS}, f"focus ring should be {FOCUS} everywhere, found {rings}"
    on_ink = set(re.findall(r"--focus-on-ink:\s*([^;]+);", text))
    assert on_ink == {FOCUS_ON_INK}, f"focus on ink should be {FOCUS_ON_INK}, found {on_ink}"
    # The public sheets carry their own copy of the tokens; an ink surface points at the
    # ink token rather than naming a value. Nothing else sets the ring.
    for sheet in STYLESHEETS:
        for value in re.findall(r"--focus:\s*([^;]+);", sheet.read_text(encoding="utf-8")):
            assert value.strip() in {FOCUS, "var(--focus-on-ink)"}, (
                f"{sheet.name}: --focus is {value.strip()!r}"
            )


def test_no_focus_ring_is_a_wash() -> None:
    """§8: focus is a 2px ring in `--focus`. A 9% teal wash round a field with no border
    showed nothing, and a keyboard reader could not see where they were on the account
    page's selects and fields (targum-internal#469, B7). No focus rule draws a wash."""
    for sheet in STYLESHEETS:
        css = re.sub(r"/\*.*?\*/", "", sheet.read_text(encoding="utf-8"), flags=re.S)
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            if ":focus" not in selector:
                continue
            for shadow in re.findall(r"box-shadow:\s*([^;]+)", body):
                assert "-wash" not in shadow, f"{sheet.name}: {selector.strip()} rings in a wash"


def test_no_focus_ring_is_the_gold() -> None:
    """The gold measured 2.31:1 on the ground and 2.71:1 on paper, under 1.4.11's 3:1
    (§12, "The focus ring is teal everywhere", 2026-10-11). It stays the mark's and is
    never a ring: no focus rule draws it, and nothing falls back to it."""
    for sheet in STYLESHEETS:
        css = re.sub(r"/\*.*?\*/", "", sheet.read_text(encoding="utf-8"), flags=re.S)
        for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            if "focus" not in selector and "outline" not in body:
                continue
            assert "#b8935e" not in body.lower(), f"{sheet.name}: {selector.strip()} rings in gold"
        assert not re.search(r"--focus\s*,\s*#b8935e", css, re.I), (
            f"{sheet.name}: falls back to the gold ring"
        )


#: §8. Every control a thumb presses. This list IS the rule: a new control in the strip,
#: the picture's keys or the bar belongs here the day it is drawn.
#:
#: `.pair.voiced .say` is here and is safe: it stands in the gutter at
#: `inset-inline-end: -1.9rem`, outside the pair, so its reach crosses a margin and never
#: the words. A control that sat among them could not take this.
THUMBED = (
    # Every part of a `.seg`, the one switch on every surface (design.md §12, "Your
    # level, v3", 2026-10-29): Your Progress's Day / Week / Month is one.
    ".seg > *",
    # Shnayim mikra's presses (2026-09-13, targum-internal#202): the way it is kept, the
    # press on under a verse, and the press at the foot of a section.
    ".practice-key",
    ".practice-row button",
    ".practice-step button",
    ".player-play",
    ".player-back",
    ".player-on",
    ".player-rate-now",
    ".player-video",
    ".player-get",
    ".player-close",
    # The row under a video's picture, the switch beside it in the bar, the transcript
    # panel's ×, the speed's picks and the step in ⋯ (targum-internal#422, 2026-10-05).
    # They replaced the picture's mode, corner, close, grip and size keys.
    ".film-play",
    ".film-rate",
    ".film-loop",
    ".film-transcript",
    ".film-view",
    ".film-panel-close",
    ".film-rate-pick",
    ".more-back",
    ".more-on",
    # Theatre's size grip on the picture's foot (design.md §12, 2026-10-07).
    ".film-size",
    # The named back beside the mark (design.md §12, 2026-10-28, targum-internal#546).
    ".bar-back",
    # Saving for offline (design.md §12, 2026-10-09): save, stop, try again and remove, in
    # a reader's ⋯ and on a playlist's page.
    ".offline-go",
    ".offline-stop",
    ".offline-again",
    ".offline-remove",
    ".offline-undo",
    # And as the row itself draws them, on a playlist's page and a text's contents: the
    # bare selectors above lost to the row's own 2rem and measured 32px under a thumb
    # (targum-internal#716, P2 20a).
    ".offline-row .offline-go",
    ".offline-row .offline-stop",
    ".offline-row .offline-again",
    ".offline-row .offline-remove",
    ".offline-row .offline-undo",
    # Beside, the line between the picture and the transcript (design.md §12, 2026-10-08).
    ".film-split",
    # The next part under the picture, and its Try again (design.md §12, 2026-10-07).
    ".film-next-go",
    ".film-next-again",
    # And the parts either side, in the row under the picture (design.md §12, 2026-10-11).
    ".film-part-go",
    # What to work on (2026-09-18, targum-internal#103): the two answers a word row has.
    ".work-keys button",
    ".fold",
    ".pair.voiced .say",
    # The rest of READER-04 (known issues §3, 2026-10-12): the strip's scrubber, the word
    # card's × on a phone and its "Add your meaning". The video's play is above.
    ".player-track",
    ".card-x",
    ".note-open",
    # The chat's controls (2026-09-05): the button that sends, the door to a fresh
    # conversation, and the rows that open an old one.
    ".chat-send",
    ".chat-new",
    ".chat-list button",
    # And the pill that opens the list as a sheet on a phone, and More at its foot
    # (2026-09-10, targum-internal#238).
    ".chat-open-list",
    ".chat-more",
    # And the chips — the things most readers ask — and Another under the card the
    # first hands back (2026-09-10, targum-internal#240).
    ".chat-ask",
    ".chat-another",
    # And Show English at the head of the thread (2026-09-10, targum-internal#241).
    ".chat-english",
    # And the first visit's two answers (2026-09-10, targum-internal#243).
    ".chat-first-yes",
    ".chat-first-no",
    # And the two presses under Words you may already know (2026-09-10, #245).
    ".claim-yes",
    ".claim-no",
    # And the bar's own presses (2026-09-11): the four places, at the foot of a phone,
    # the pill that opens the conversation, the bell and the account.
    ".site-nav a",
    ".talk-cta",
    ".notices > button",
    # And the panel's own presses (2026-09-14): each line's × and Clear all.
    ".notices-clear",
    ".notices-list button",
    ".account > button",
    ".palette-open",
    ".palette-row",
    # And the one search's own presses (design.md §12, "One search, everywhere",
    # 2026-10-09): a result, a recent search's ×, the field's ×, the way back on a phone,
    # the language it searches in and each of its rows, and the level.
    ".palette-hit",
    ".palette-drop",
    ".palette-clear",
    ".palette-back",
    ".palette-lang",
    ".palette-lang-row",
    ".palette-level-pick",
    # (The row of doors above Learn's sheet and its subscriptions menu went with Learn,
    # design.md §12, 2026-10-08.)
    # And the door that makes a silent section's audio (2026-09-10, #246).
    ".voice-go",
    # And the Weekly portion shelf's Diaspora / Israel switch (targum-internal#411).
    "#portion-schedule .segment",
    # And the Add page's box (2026-09-13, targum-internal#249): Choose a file, Bring a
    # post, Upload, the × on a file in the box, Change, the presses on a priced card,
    # and Choose file for a translation or a transcript. (Ask targum went with the
    # board, 2026-10-09.)
    ".bring-choose",
    ".bring-post",
    ".add .go",
    ".given-file-x",
    ".add .change",
    ".add .status button",
    ".drop.small button",
    # And the button on a quote that starts a build — the one press that spends.
    ".quote-go",
    # And the door a path becomes: the reader opens a text, never the model.
    ".chat-door",
    # And the switch between finding and talking.
    # And the two voice controls: speak a line, hear an answer.
    ".chat-mic",
    ".chat-play",
    # And the `+` on the box (2026-09-06): bring a file, a link or a recording.
    ".chat-bring",
    # And the × on a held file's chip (2026-09-07): let it go before Send.
    ".chat-drop",
    # And Ask, on a word's card (2026-09-06), with the field the question is typed in.
    ".gloss-card .ask-go",
    ".gloss-card .ask-field",
    # And saying a meaning is wrong (2026-09-22, targum-internal#164): the opener, the
    # field the right meaning is typed in, and Send. Controls, not a line of text — §8's
    # exception is for a passage that answers a tap, and these are drawn to be pressed.
    ".gloss-card .fix-open",
    ".gloss-card .fix-field",
    ".gloss-card .fix-go",
    # And the record's two presses (2026-09-06): look a word up, save the conversation.
    ".chat-look",
    ".chat-save",
    # And the switch between renderings in the bar (2026-09-07, targum-internal#199):
    # Onkelos or English, on a text that carries both.
    ".renderings .rendering",
    # And the keys the audit of 2026-09-14 found with no reach: copy and hear on a card
    # line, the sheet's grab, the words tab, Keep on a phrase, the pager, a weekly's level
    # links, look it up, a note's Save, Translate on a waiting chapter, Undo under the
    # rest, and the press that starts a build from a Library row.
    ".copy",
    ".hear",
    ".grab",
    ".list-tab",
    ".pick-card button",
    ".pager a",
    ".bar .levels .level",
    ".gloss-card .look-up",
    ".vocab-editor .note-save",
    ".waiting-note button",
    # The foot's quiet press, Back on its line, and Undo where a press landed (2026-09-25).
    ".foot-plain",
    ".list-nav .list-back",
    ".arrived button",
    ".rows > li > .row-go",
    # And a part of this week's reading on the parasha page (2026-09-15, #203).
    ".week-part",
    # And Hear first, in the player strip (2026-09-15, targum-internal#265).
    ".player-first",
    # The connect page's own (2026-09-24; as the board draws it since 2026-10-09,
    # design.md §12, "The connector's pages are the boards'"): an app's tab, the Copy
    # beside an address, and a question, which opens its answer.
    ".cn-plat",
    ".cn-copy",
    ".cn-faq summary",
    ".yours-tabs .tab",
    # Your targums' find field (P4, 2026-10-09); its chips and order are gone.
    ".yours-card > .find",
    ".series-back",
    # The Library's kind doors and See all's menus (design.md §12, "The Library stands on
    # the ground", 2026-10-09); its Filters fold is gone.
    ".lib-door",
    ".see-menu-press",
    ".see-menu-item",
    # And the Library's own from its QA (2026-10-20): Try again when the shelf could not
    # open, the way to every text from an empty band, See all's column heads, the Tanakh
    # list's way to the map and Subscribe on a row.
    "#lib-fault-again",
    ".lib-empty-go",
    ".see-list > .rows-head button",
    ".crumbs .crumb-map",
    ".see-rows .sub-subscribe",
    ".elsewhere a",
    ".series-pdf",
    ".palette-foot-all",
    # And wider than the Library, from its QA (2026-10-20): the connection banner's Saved
    # texts, All among the search's tabs (39px wide), every link in the one foot, and
    # News's way to its topics. The bar's bell and account are above, and reached 44px
    # already; `test_chrome_reach_browser.py` hit-tests all of them.
    ".fault-banner .offline-to-saved",
    ".palette-filters .tab",
    ".site-footer .sf-mark",
    ".site-footer .sf-join",
    ".site-footer .sf-signin",
    ".site-footer .sf-col ul:not(.sf-social) a",
    ".site-footer .sf-social a",
    ".site-footer .sf-small a",
    ".site-footer .sf-tongue a",
    ".see-topics a",
    ".public .corner .enter",
    ".claim-table label",
    ".chat-claim label",
    # The arrival's own (QA 2026-10-18): EN and RU in its head, the conversation's Mark
    # known and Skip, and the sign-in door's way back to the field and its lockup.
    ".arrival-switch-key",
    ".chat-claim .claim-yes",
    ".chat-claim .claim-no",
    ".gate .sent-again",
    ".gate .brand",
    # A post's one way home (design.md §12, "A post keeps its shape", 2026-09-27).
    ".post-home",
    # "inferred" after a reading on a word card (design.md §12, 2026-09-27).
    ".gloss-card .inferred",
    # The fold over the words to know before a chapter (design.md §12, 2026-09-28).
    ".preread > summary",
    # The root on a word card, where it opens the words of it a reader has met
    # (targum-internal#96, behind `TARGUM_OCCURRENCES`), in the card's list since audit
    # Q6 (2026-10-09), and the way to all its forms or cases under the list.
    ".gloss-card .card-facts .root-open",
    ".gloss-card .card-all",
    # The card's three faces, The word, Its family and Yours (targum-internal#787).
    ".gloss-card .card-face-tab",
    # The vowel switch on /how (targum-internal#401).
    ".how-switch",
    # The Tanakh map's Read, the press a phone's tap on a square leads to (design.md §12,
    # "The Tanakh map is the knowledge ramp", 2026-09-28).
    ".tanakh-read",
    # The reader's bar as one row (targum-internal#421, 2026-10-05): Aa, print and ⋯,
    # Listen and the reading inside it, the rows and steps of Aa, the picks of the print
    # and the reading, the rows of ⋯, and the + that brings a column back.
    ".bar .bar-tool",
    ".bar .listen-play",
    ".bar .listen-voice",
    ".bar .aa-switch",
    ".bar .aa-step",
    ".bar-pop .recordings .recording-key",
    ".bar-pop .to-sheet .more-sheet",
    ".cmp-add",
    # The bar by how often it is pressed (design.md §12, 2026-10-08): the view's three
    # drawings stand in the bar. The speed and the marks are `.bar-tool`s.
    ".bar .bar-tools > .modes button",
    # Aa and ⋯ as the board draws them (design.md §12, 2026-10-09): every row, every
    # part of a segmented control, the rows Save for offline draws, and a sheet's handle.
    ".m-menu .m-row",
    ".bar .m-menu .seg > *",
    ".m-menu .offline-go",
    ".m-menu .offline-stop",
    ".m-menu .offline-remove",
    # ⋯'s own Stop is drawn at 36px by a three-class rule, which only the same three
    # classes outweigh (targum-internal#716, P2 20a).
    ".m-menu .m-offline .offline-stop",
    ".sheet-grab",
    # The build card's door, in somebody else's chat (design.md §12, 2026-10-06).
    ".card-door",
    # And the text card's Listen, beside its door (2026-10-06).
    ".card-play",
    # Home (design.md §12, "Home is Your targums, and Continue leads it", 2026-10-08):
    # a Continue card, the next one's Open, and the upload.
    ".home-card-open",
    ".try-open",
    ".upload-card",
    # A refusal's way on (design.md §12, 2026-10-09): Try again in a line or the
    # banner, and the one button of a panel or a whole page.
    ".fault-act",
    ".fault-go",
    # And See plans, which stood short beside them (errors QA, targum-internal#468).
    ".fault-see",
    # The components (design.md §12, "The desk's controls are one layer", 2026-10-09):
    # a button, a part of a choice of a few, a tab, and a field's well.
    ".btn",
    ".seg > *",
    ".tab",
    ".well",
    # Home's QA (targum-internal#463, 2026-10-18): the account menu's rows, Tell us among
    # them, and the bar's EN and RU.
    ".account-panel .menu-row",
    ".ui-tongue-key",
    # And EN and RU as the account sheet's row on a phone (design.md §13, 2026-10-18),
    # 44px across as well as up, since there they are the row's whole press.
    ".account-tongue .ui-tongue-key",
    # Your Words' QA (targum-internal#467, 2026-10-20): the way back, the exports, the
    # practice card's Next and coming words, the way to the Library on an empty list,
    # Undo on an ignored row and the stage tabs' narrowest, All.
    ".words-back",
    ".words-exports .link-quiet",
    ".practise-next",
    ".practise-go",
    ".empty-go",
    ".held-undo",
    ".stage-tabs .tab",
    # The "Met in" press and the texts it lists (targum-internal#497).
    ".met-open",
    ".met-text",
    # Your account (targum-internal#469, B8): the Hebrew address segments, its links.
    "#you-address > button",
    ".acct-link",
    ".acct-inline",
    # Your Progress's What next (targum-internal#471, B4), and the fault panel's Tell us.
    ".next-more",
    ".next-link",
    ".fault-act",
    # Its Grammar grid's squares, each of which opens its words (targum-internal#604).
    ".grammar-cell",
    # Listening's finish (targum-internal#474, B7): a playlist row's title, the way back,
    # Add from…, the sheet's × and the Listening view's position.
    "a.item-title",
    ".pl-back",
    ".pl-add-link",
    ".pl-sheet-shut",
    ".lv-track",
    # And its polish (targum-internal#474): the link to Saved on this device offline.
    ".pl-away a",
    # The chat's finish (targum-internal#472, B9): Hear under an answer, and the quote
    # card's source link and More options.
    ".chat-play",
    ".quote-source",
    ".quote-more",
    # Correcting a text you brought (targum-internal#533).
    ".correct-save",
    ".correct-cancel",
    ".correct-cut",
    ".correct-done",
    ".correct-again",
    # Subscriptions under a thumb (#475 re-audit, 2026-10-28): the tab row's two presses,
    # the way back from one subscription, and the names and titles that open something.
    ".sub-row-acts .btn",
    ".sub-back",
    ".sub-name",
    ".sub-latest-title",
    ".sub-item-title",
    ".sub-foot a",
    # Home's words to know first (design.md §12, 2026-11-05): the fold and its rows.
    ".rc-words li",
    ".rc-words-press",
    # Easier and Harder on Home's pick (design.md §12, 2026-11-05).
    ".rc-step .btn",
    # Home's Upload your own, a quiet line press under the card's hairline (design.md
    # §12, 2026-11-13).
    ".rc-foot .btn",
    # The links inside a line on the door, and the text page's way in under the
    # waitlist's press (design's #477 pass, 2026-11-10, targum-internal#672).
    ".gate .said a",
    ".gate .aside a",  # the refused Connect's only way on (targum-internal#721)
    ".gate .join-link",
    ".public .door-in a",
    # The daf's way through the Bavli (2026-12-02): the amud either side, the tractate,
    # the daf, its side, Open and the Daf Yomi.
    ".daf-nav a.daf-step",
    ".daf-nav .daf-tractate",
    ".daf-nav .daf-number",
    ".daf-nav .daf-side > button",
    ".daf-nav .daf-open",
    ".daf-nav .daf-yomi",
)


def test_every_thumbed_control_reaches_44px() -> None:
    """§8: a control a thumb presses answers a tap over 44px.

    The rule lived as two coarse-pointer selector lists that nobody had written down, and
    it drifted: the picture's × had its 44px while the mode and corner keys beside it did
    not, and neither did the speed or the picture toggle. Both lists count, because the
    reach is given in either — what matters is that no control is in neither.

    Read at the source because this is what the stylesheet promises;
    `test_reader_browser.py` measures what a tap actually reaches, which is the half a
    stylesheet cannot prove — a box with `overflow: hidden` promises 44px and clips it.
    """
    # Every stylesheet, not the reader's alone: the chat page draws controls of its own
    # in `chat.css`, and a registry that only read one file would let a second drift.
    text = "\n".join(sheet.read_text(encoding="utf-8") for sheet in STYLESHEETS)
    blocks = []
    at = text.find("@media (hover: none) and (pointer: coarse)")
    while at != -1:
        close = text.find("\n}\n", at)
        block = text[at : close if close != -1 else len(text)]
        if "44px" in block:
            blocks.append(re.sub(r"/\*.*?\*/", "", block, flags=re.S))
        at = text.find("@media (hover: none) and (pointer: coarse)", at + 1)
    assert blocks, "§8's 44px reach is given in a coarse-pointer block, and there is none"

    reach = "\n".join(blocks)
    missing = [sel for sel in THUMBED if sel not in reach]
    assert not missing, "§8: these answer a tap under a thumb and are given no reach: " + ", ".join(
        missing
    )


@pytest.mark.parametrize("path", STYLESHEETS + SCRIPTS + PAGES, ids=lambda p: p.name)
def test_no_emoji(path: Path) -> None:
    """§6 and §7. No emoji, anywhere — not in copy, not standing in for an icon."""
    found = re.findall(
        r"[\U0001F300-\U0001FAFF☀-➿️⬀-⯿]",
        path.read_text(encoding="utf-8"),
    )
    assert not found, f"{path.name} contains emoji: {found[:5]}"


def test_motion_is_always_optional() -> None:
    """§8. Everything honours prefers-reduced-motion."""
    for sheet in STYLESHEETS:
        text = sheet.read_text(encoding="utf-8")
        if not re.search(r"\b(transition|animation):", text):
            continue
        assert "prefers-reduced-motion" in text, (
            f"{sheet.name} animates something but never offers to stop"
        )


def prose(path: Path) -> list[str]:
    """What a reader actually sees: quoted strings, and template text outside the tags."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".j2":
        text = re.sub(r"\{[#{%].*?[#}%]\}", " ", text, flags=re.S)  # Jinja
        text = re.sub(r"<[^>]+>", " ", text)  # markup, attributes included
        return [line for line in text.splitlines() if line.strip()]
    found = re.findall(r'"([^"\\\n]{4,})"', text) + re.findall(r"'([^'\\\n]{4,})'", text)
    # Copy has spaces in it. A header name, a CSS selector and an identifier do not,
    # and those are protocol rather than something a reader is shown.
    return [f for f in found if " " in f.strip()]


def test_the_name_is_always_lowercase() -> None:
    """§6. targum, even at the start of a sentence. Class names are code, not copy."""
    for path in PAGES + SCRIPTS + [SERVE]:
        for line in prose(path):
            assert "Targum" not in line, f"{path.name} capitalises the name: {line.strip()[:60]!r}"


def test_no_exclamation_marks() -> None:
    """§6. Nothing is exclaimed at the reader.

    The guidelines pair this with "no gamification vocabulary", which is deliberately
    not asserted here: David's position is that streaks and scores are unbuilt rather
    than forbidden, and a test would block the decision rather than record it.
    """
    for path in PAGES + SCRIPTS + [SERVE]:
        for line in prose(path):
            assert "!" not in line, f"{path.name}: exclamation mark in {line.strip()[:50]!r}"


def test_the_identity_never_carries_a_sheen() -> None:
    """§1, §9, §10. The mark, lockup and wordmark are flat forever.

    The UI may shine — that is new in the August 2026 revision — but the sheen is for
    interactive and celebratory elements, never for the identity and never on a
    resting text surface.
    """
    for sheet in STYLESHEETS:
        text = re.sub(r"/\*.*?\*/", " ", sheet.read_text(encoding="utf-8"), flags=re.S)
        for rule in re.findall(r"([^{}]+)\{([^}]*)\}", text):
            selector, body = rule[0], rule[1]
            if not re.search(r"--gloss|linear-gradient", body):
                continue
            assert not any(name in selector for name in IDENTITY), (
                f"{sheet.name}: the identity carries a sheen in {selector.strip()[:60]!r}"
            )


def test_the_ink_only_brights_never_touch_paper() -> None:
    """§4. The bright set lives on ink panels; on paper it is allowed only as a graphic at
    3:1 or better, and two of the four do not reach it.

    `INK_ONLY` recorded that measurement for a year and nothing asserted it, because
    nothing used the colours. The progress page spends `--leaf-bright` on its one
    inverted block, which is the moment the rule becomes checkable: a rule with a use is
    a rule that can drift.

    Selector-based rather than clever. The inverted block carries `.ledger`, and anything
    painting one of these two outside it is on paper by elimination.
    """
    inverted = "ledger"
    tokens = {"#e2a33c": "--sun", "#7ba646": "--leaf-bright"}
    for sheet in STYLESHEETS:
        text = re.sub(r"/\*.*?\*/", " ", sheet.read_text(encoding="utf-8"), flags=re.S)
        for selector, body in re.findall(r"([^{}]+)\{([^}]*)\}", text):
            # The declarations block, not the :root definitions — naming a value is how
            # the palette exists at all.
            if ":root" in selector or selector.strip().startswith("@"):
                continue
            for hexed, name in tokens.items():
                if f"var({name})" not in body and hexed not in body.lower():
                    continue
                assert inverted in selector, (
                    f"{sheet.name}: {name} does not reach 3:1 on paper, and "
                    f"{selector.strip()[:60]!r} is not the inverted block"
                )


def gradients(text: str) -> list[str]:
    r"""The inside of every `linear-gradient(...)`, with the parens balanced.

    A regex cannot do this and the one here did not: `linear-gradient\(([^;]*?)\)\s`
    stops at the first `)` followed by whitespace, which in
    `linear-gradient(\n  to right,\n  var(--accent) var(--share), ...)` is the one
    closing `var(--accent`. The captured text then held no complete `var(--…)` token, so
    the assertion below ran against an empty list and passed. Every multi-line gradient
    went unread, including the one colour ramp in the codebase.
    """
    out = []
    for opened in re.finditer(r"linear-gradient\(", text):
        depth, start, i = 1, opened.end(), opened.end()
        while i < len(text) and depth:
            depth += (text[i] == "(") - (text[i] == ")")
            i += 1
        if not depth:
            out.append(text[start : i - 1])
    return out


def test_no_gradient_is_a_colour_ramp() -> None:
    """§9. Gloss is light on glass, never metal — never a gold-to-gold ramp."""
    for sheet in STYLESHEETS:
        text = re.sub(r"/\*.*?\*/", " ", sheet.read_text(encoding="utf-8"), flags=re.S)
        for gradient in gradients(text):
            stops = re.findall(r"#[0-9a-fA-F]{3,8}|var\(--[a-z-]+\)", gradient)
            named = [x for x in stops if not x.startswith("var(--gloss")]
            assert not named, (
                f"{sheet.name}: gradient mixes colours rather than adding a sheen: "
                f"{gradient[:60]!r}"
            )


# -- the document itself ------------------------------------------------------


def test_the_file_that_governs_is_in_the_repository() -> None:
    """The move that makes the rest of this file mean something.

    A design document living somewhere the tools cannot edit goes quietly out of date
    while still being called binding, which is what happened to the PDF. This one is
    beside the code, changes in the same commits, and is what CLAUDE.md sends a reader to.
    """
    assert DESIGN.is_file(), "design.md governs every visible surface, and it is missing"
    claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "design.md" in claude, "nothing sends a reader to the file that governs"


def test_every_section_the_code_cites_is_a_section_that_exists() -> None:
    """The stylesheets reason with themselves in section numbers — "Functional colour
    (§4)", "Gloss (§9) is light on glass, never metal". A citation that resolves to
    nothing is worse than no citation: it reads as authority and carries none. This is
    also what stops the sections being renumbered out from under the code.
    """
    headings = set(re.findall(r"^## (\d+) ·", DESIGN.read_text(encoding="utf-8"), re.M))
    assert headings, "design.md has no numbered sections to cite"

    cited: set[str] = set()
    for path in STYLESHEETS + SCRIPTS + sorted((ROOT / "src/targum").rglob("*.py")):
        cited.update(re.findall(r"§(\d+)", path.read_text(encoding="utf-8")))

    missing = sorted(cited - headings, key=int)
    assert not missing, "the code cites §" + ", §".join(missing) + ", which design.md lacks"


def test_a_page_that_can_be_heard_says_so_in_ink() -> None:
    """§1, §9, and the §12 entry of 2026-09-03.

    A text that carries media opens as its media, and the player's own name is what says
    the page can be heard. §9 keeps muted for "genuinely secondary lines only — captions,
    metadata", so the name is ink: at 13px in `--ink-soft` it read as chrome to the first
    stranger, a designer, who looked straight at it and never found the audio.
    """
    text = (ASSETS / "reader.css").read_text(encoding="utf-8")
    rule = re.search(r"\.player-said\s*\{([^}]*)\}", text)
    assert rule is not None, "the player still names itself"
    body = rule.group(1)
    assert "var(--ink)" in body, ".player-said must be ink, not muted (§9)"
    assert "--ink-soft" not in body, "the name of the thing is not metadata (§9)"


def test_the_streak_is_the_longest_one_and_the_foot_moves_nothing() -> None:
    """§12 (2026-09-03), targum-internal#175. The longest run of days is built and the
    current one is refused: a count that can be destroyed is the mechanism that makes
    people quit in the week they break it. So nothing anywhere names a current streak or
    the gap since the last reading day, `charts.js` has no function for either, and the
    foot that delivers the ledger's increment celebrates in type, never in motion (§1),
    and counts real things only (§6) — no score, no points, no level."""
    for path in PAGES + SCRIPTS:
        for line in prose(path):
            said = line.lower()
            for banned in ("current streak", "streak broken", "days in a row", "keep your streak"):
                assert banned not in said, f"{path.name} says {banned!r}"
    charts = (ASSETS / "charts.js").read_text(encoding="utf-8")
    assert "function longest(" in charts
    assert "function current(" not in charts and "function gap(" not in charts

    css = re.sub(r"/\*.*?\*/", " ", (ASSETS / "reader.css").read_text(encoding="utf-8"), flags=re.S)
    for selector, body in re.findall(r"([^{}]+)\{([^}]*)\}", css):
        if ".finished" in selector or ".move" in selector:
            assert "animation" not in body and "transition" not in body, selector.strip()

    reader = (ASSETS / "reader.js").read_text(encoding="utf-8")
    foot = reader[reader.index("function lookedRead") : reader.index("function renderFinished")]
    for currency in ("score", "point", "level", "xp"):
        assert currency not in foot.lower(), f"the foot invents a currency: {currency!r}"
    # And the words that cost (targum-internal#174): no percentage, no grade, no clay.
    # The finished box's one share, "N% known in this part", is the header's own figure and is
    # drawn in `renderFinished`, outside this span (§12, 2026-09-25).
    for verdict in ("%", "accuracy", "grade", "clay"):
        assert verdict not in foot.lower(), f"the foot passes a verdict: {verdict!r}"


def _catalogues() -> list[tuple[str, dict[str, str]]]:
    from targum import strings

    return [(code, strings.catalogue(code)) for code in strings.languages() if code != "en"]


def test_every_language_keeps_the_rules_that_are_not_about_english() -> None:
    """§12, "The interface speaks Russian". No exclamation marks, no emoji, and the name
    Latin and lowercase in every language: «targum», never Targum, never таргум."""
    for code, said in _catalogues():
        for key, text in said.items():
            assert "!" not in text, f"{code}: {key} exclaims: {text!r}"
            assert not re.findall(r"[\U0001F300-\U0001FAFF☀-➿️⬀-⯿]", text), f"{code}: {key}"
            assert "Targum" not in text, f"{code}: {key} capitalises the name"
            assert "таргум" not in text.lower(), f"{code}: {key} spells the name in Cyrillic"


def test_a_translated_label_stays_near_the_length_of_its_english() -> None:
    """§12, "The interface speaks Russian". A button, a tab or a column head was sized
    against its English; a translation that runs past 1.6 times that, or six characters
    more where the English is short, is caught here rather than by a screenshot."""
    from targum import strings

    english = strings.catalogue("en")
    for code, said in _catalogues():
        for key, text in said.items():
            base, _, form = key.rpartition(".")
            source = english.get(key) or english.get(f"{base}.other")
            if source is None or "{" in source or len(source.split()) > 3:
                continue
            if re.search(r"[.?:…]$", source.strip()):
                continue  # a sentence, not a label
            limit = max(1.6 * len(source), len(source) + 6)
            assert len(text) <= limit, f"{code}: {key} {text!r} is long for {source!r}"


def test_a_toggle_the_page_marks_pressed_is_styled_pressed() -> None:
    """A control the script toggles must look toggled, or the press does nothing visible.

    Shipped broken on 2026-09-17 and deployed: the arrival's subject chips set
    `aria-pressed` and `.is-picked` in `learn.js` (now `arrival.js`), and the one rule
    that styled them was a grouped selector —
    `.arrival-door[aria-pressed="true"], .arrival-rung[...]`. A clean-up that dropped
    every rule naming `.arrival-rung` took the door half with it, so picking a subject
    changed nothing on screen and nothing failed.

    Checked from the script, not from a list here: whatever `arrival.js` marks as pressed
    is what `arrival.css` has to answer for, so a new toggle cannot be added without one.
    """
    import re

    script = (ASSETS / "arrival.js").read_text(encoding="utf-8")
    sheet = (ASSETS / "arrival.css").read_text(encoding="utf-8")
    # The class given to the *same* element that is marked `aria-pressed`. Bound by the
    # variable, not by nearness: a first cut looked within 400 characters and caught
    # `arrival-rung-letter`, a span inside the button, which is never pressed itself.
    pressed = {
        name
        for holder, name in re.findall(r"(\w+)\.className\s*=\s*\"([a-z-]+)\"", script)
        if re.search(re.escape(holder) + r'\.setAttribute\("aria-pressed"', script)
    }
    assert pressed, "no pressable control found in arrival.js — has the arrival moved?"
    for name in sorted(pressed):
        assert re.search(r"\." + re.escape(name) + r'\[aria-pressed="true"\]', sheet), (
            f".{name} is marked aria-pressed by arrival.js and styled by nothing in arrival.css"
        )


def test_the_queue_waits_and_never_chases() -> None:
    """targum-internal#103. The list that maintains itself is the paid surface, and the
    constraint came in the same minute as the request: "if smth gonna ping me or bother
    me like duolingo I'll fucking delete it" (Dmitry Z, 2026-09-16).

    So it is pull and never push. The practice card that replaced the fold (design.md
    §12, "Your Words is one table and a practice card", 2026-10-09) reads rows that
    already exist; nothing about it is scheduled, owed or counted, and §6's rule that
    engagement counts real things is what keeps it a view rather than a debt. "2 of 10"
    is where the reader is in it, never what is waiting.
    """
    lists = (ASSETS / "lists.js").read_text(encoding="utf-8")
    card = lists[lists.index("/* --- the practice card") : lists.index("function keyed(")]
    # The code, not the prose about it: the comments in here name every one of these
    # words in order to say the card does not do them, and a check that read them would
    # be a check that can only pass on undocumented code.
    card = re.sub(r"/\*.*?\*/", " ", card, flags=re.S)
    card = re.sub(r"//.*", " ", card)

    # Nothing that implies a clock or an obligation.
    for owed in ("due", "overdue", "interval", "schedule", "remind", "notify", "streak", "goal"):
        assert owed not in card.lower(), f"the card says {owed!r}"
    # And nothing that puts a number on what is waiting: "12 words due" is the sentence
    # this card exists not to say, and a count is how it starts.
    assert "length +" not in card and "count" not in card.lower()

    # Nor do dictation and fill the gap (§12, "Sentences: dictation and fill the gap",
    # 2026-10-27): nothing scored, nothing kept, and an answer never leaves the page.
    sentences = (ASSETS / "sentences.js").read_text(encoding="utf-8")
    sentences = re.sub(r"//.*", " ", re.sub(r"/\*.*?\*/", " ", sentences, flags=re.S))
    for owed in ("due", "schedule", "streak", "score", "%", "right +=", "post", "localstorage"):
        assert owed not in sentences.lower(), f"the Sentences tab says {owed!r}"

    # The heading is an invitation with no number beside it.
    yours = (TEMPLATES / "yours.html.j2").read_text(encoding="utf-8")
    assert "Practise these" in yours
    assert "yours.page.what-to-work-on" not in yours, "the fold is gone: one list, not two"


#: The card's two columns (design.md §12, "The dark reading", 2026-10-06). A card is the
#: one surface that takes a theme, because it is drawn inside somebody else's page, and
#: its dark column is §4's "on ink" values and nothing invented. The edge on light is
#: ink at 8%, the desk's hairline, which is not a hex and so is not pinned here.
CARD_LIGHT = {
    "--card": "#fffdf9",
    "--ink": "#1c1a17",
    "--muted": "#6b645c",
    "--teal": "#1f6f6b",
    "--teal-ink": "#fffdf9",
    "--leaf": "#5a7340",
    "--track": "#ece7de",
}
CARD_DARK = {
    "--card": "#201e1b",
    "--ink": "#e6e1d8",
    "--muted": "#9a9288",
    "--edge": "#322e29",
    "--teal": "#6fb8b3",
    "--teal-ink": "#0f1a19",
    "--leaf": "#a8c37e",
    "--track": "#322e29",
}


def _block(css: str, selector: str) -> dict[str, str]:
    body = css[css.index(selector + " {") :]
    body = body[: body.index("}")]
    return dict(re.findall(r"(--[\w-]+):\s*([^;]+);", body))


def test_the_card_reads_the_palette_light_and_dark() -> None:
    """§12: a card follows the host's theme in a dark reading of the same palette. Each
    value is pinned, and every dark one is a colour §4 already gives a job on ink."""
    css = re.sub(r"/\*.*?\*/", " ", (ASSETS / "card.css").read_text(encoding="utf-8"), flags=re.S)
    light = _block(css, ":root")
    dark = _block(css, ':root[data-theme="dark"]')
    for token, value in CARD_LIGHT.items():
        assert light.get(token) == value, f"light {token} is {light.get(token)}, not {value}"
    for token, value in CARD_DARK.items():
        assert dark.get(token) == value, f"dark {token} is {dark.get(token)}, not {value}"
        assert value in PALETTE, f"dark {token} {value} is not in the palette"
    # The dark block swaps colours and nothing else: no size, face or corner of its own.
    assert set(dark) <= set(CARD_DARK) | {"--shadow"}, sorted(set(dark) - set(CARD_DARK))
    # And the card says the scheme it is in, so the browser draws no backdrop behind it.
    assert "color-scheme: dark" in css and "color-scheme: light" in css


def test_the_card_names_its_faces_and_carries_none() -> None:
    """§12: the chrome's sans, named and never fetched. No @font-face, no url()."""
    css = re.sub(r"/\*.*?\*/", " ", (ASSETS / "card.css").read_text(encoding="utf-8"), flags=re.S)
    assert "@font-face" not in css and "url(" not in css
    assert '"Source Sans 3"' in css


# -- the desk and the reader, apart (design.md §11 and §13, 2026-10-09) ----------------
#
# The design review of 2026-10-09 found most of the desk drawn in the platform's face:
# every desk page inlined the reader's whole sheet, `words.css` named system-ui on the
# body after `chrome.css` had named the chrome's face, and whichever came last won. A page
# passed every test above in the wrong face. These hold the cascade itself.


def _page_sheets(template: Path, seen: set[str] | None = None) -> list[str]:
    """Every stylesheet a page inlines, its partials' included, in order."""
    seen = set() if seen is None else seen
    if template.name in seen or not template.exists():
        return []
    seen.add(template.name)
    text = template.read_text(encoding="utf-8")
    # `styles('tokens.css', ...)` since 2026-10-18 (a desk page names them by address,
    # the rest still inline them), and `asset()` wherever a sheet is baked in by hand.
    sheets = [
        name
        for call in re.findall(r"\b(?:styles|asset)\(([^)]*)\)", text)
        for name in re.findall(r"'([\w-]+\.css)'", call)
    ]
    for partial in re.findall(r"""\{%-?\s*include\s+['"]([^'"]+)['"]""", text):
        sheets += _page_sheets(TEMPLATES / partial, seen)
    return sheets


#: §13: a desk page stands on the ground in the chrome's face — the app's pages, which
#: carry `chrome.css`, and the doors in front of it, which carry `signin.css`.
DESK_PAGES = [
    page
    for page in PAGES
    if not page.name.startswith("_") and {"chrome.css", "signin.css"} & set(_page_sheets(page))
]
DESK_SHEETS = sorted({sheet for page in DESK_PAGES for sheet in _page_sheets(page)})


def _declarations(css: str) -> list[tuple[str, str, str]]:
    """(selector, property, value) for every declaration, comments dropped."""
    css = re.sub(r"/\*.*?\*/", " ", css, flags=re.S)
    out = []
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        for prop, value in re.findall(r"([\w-]+)\s*:\s*([^;]+)", body):
            out.append((selector.strip(), prop.strip(), value.strip()))
    return out


def test_every_page_carries_the_tokens_and_no_desk_page_carries_the_reader() -> None:
    """§11: the tokens are `tokens.css`, which every page carries first; the reader's
    own rules are `reader.css`, and a desk page never carries them, so no rule of the
    reader's decides how the desk looks by where it sits in the cascade."""
    assert DESK_PAGES, "no desk page found"
    for page in DESK_PAGES:
        sheets = _page_sheets(page)
        assert "reader.css" not in sheets, f"{page.name} carries the reader's sheet"
        assert sheets[:2] == ["tokens.css", "shared.css"], f"{page.name}: {sheets[:3]}"
    for page in PAGES:
        sheets = _page_sheets(page)
        if "reader.css" in sheets:
            at = sheets.index("reader.css")
            assert sheets[at - 2 : at] == ["tokens.css", "shared.css"], page.name


def test_each_page_wears_one_body_class() -> None:
    """A body's classes were stacked history — `words you playlists` — and every one of
    them was a selector some sheet could still reach. One page, one name (2026-10-09)."""
    for page in DESK_PAGES:
        body = re.search(r'<body class="([^"{]*)', page.read_text(encoding="utf-8"))
        assert body is not None, f"{page.name} has no body class"
        assert len(body.group(1).split()) == 1, f"{page.name}: {body.group(1)!r}"


@pytest.mark.parametrize("sheet", DESK_SHEETS, ids=lambda name: name)
def test_the_desk_names_no_platform_face(sheet: str) -> None:
    """§13: the chrome speaks in Source Sans 3, with "Segoe UI", system-ui as the
    fallback inside `--chrome` and nowhere else. A desk rule names a face by its token
    (`--chrome`, `--ui`, `--reading`); one that names system-ui is the rule that put
    1,157 runs of See all in the platform's face."""
    css = (ASSETS / sheet).read_text(encoding="utf-8")
    for selector, prop, value in _declarations(css):
        if prop not in ("font-family", "font"):
            continue
        bare = re.sub(r"var\([^)]*\)", "var()", value)
        assert "system-ui" not in bare, f"{sheet}: {selector} names system-ui"


@pytest.mark.parametrize("sheet", DESK_SHEETS, ids=lambda name: name)
def test_no_press_on_the_desk_is_a_gradient(sheet: str) -> None:
    """§13: a button is filled, tonal or ghost, and each is a flat fill — the primary,
    its tint, or nothing — on surfaces that are flat too. The black sheen on the doors'
    one button was the last gradient on the desk (2026-10-09)."""
    css = (ASSETS / sheet).read_text(encoding="utf-8")
    for selector, prop, value in _declarations(css):
        if prop.startswith("background") and "gradient(" in value:
            raise AssertionError(f"{sheet}: {selector} draws {value}")


def test_a_press_in_the_primary_is_flat_everywhere() -> None:
    """§13 gives the filled button to the primary, and the reader's own chrome takes the
    desk's buttons (phase 5): so a press filled in teal is flat on the reader's page too —
    the end of a part, Next part under a picture."""
    for sheet in STYLESHEETS:
        for selector, prop, value in _declarations(sheet.read_text(encoding="utf-8")):
            if prop.startswith("background") and "var(--teal)" in value:
                assert "gradient(" not in value, f"{sheet.name}: {selector} draws {value}"


def test_modern_hebrew_stays_a_sans_where_the_boards_draw_a_serif() -> None:
    """design.md §12, "The boards are the desk" (2026-10-09): the boards win over this
    file everywhere but here. They set modern Hebrew in Frank Ruhl; David kept it in Noto
    Sans Hebrew ("The modern shelf reads in a sans", 2026-09-17), and the Tanakh keeps
    its accented face."""
    from targum.render.builder import BIBLICAL_FACE, MODERN_FACE

    assert MODERN_FACE[0] == "Noto Sans Hebrew"
    assert BIBLICAL_FACE[0] == "Taamey Frank CLM"


def test_the_boards_rulings_are_recorded_and_the_rules_they_retire_say_so() -> None:
    """The rulings are in §12 once, as the global rule, and each rule they overturn is
    marked where it stands, so nobody follows it back (design.md §12, 2026-10-09)."""
    text = DESIGN.read_text(encoding="utf-8")
    assert text.count("### The boards are the desk — 2026-10-09") == 1
    entry = text.split("### The boards are the desk — 2026-10-09", 1)[1].split("\n### ", 1)[0]
    for ruling in (
        "1248px",
        "34px",
        "Talk pill is ink",
        "tinted pills",
        "always shown",
        "Flags in the",
        "new system",
        "Noto Sans Hebrew",
        "Plain words",
        "Continue and Your targums",
        "bell and the foot stay",
        "one in-app page",
    ):
        assert ruling in entry, ruling
    # §13's own lines, each marked where it stands.
    desk = text.split("## 13 · The desk", 1)[1]
    for retired in (
        "A 62rem column *(superseded 2026-10-09",
        "Section titles 1.25rem/700 *(superseded 2026-10-09",
        "one pill in the primary *(in ink since 2026-10-09",
        "more than one language. *(Superseded 2026-10-09",
    ):
        assert retired in desk, retired


# -- one shell for every desk page (design.md §12, "The boards are the desk", 2026-10-09) --


def test_every_desk_page_stands_in_the_one_column() -> None:
    """The boards' 1248px at a 1440 window, one token for the bar's row, the title, the
    page and the foot. #680 drew it on Your Progress alone; a page-local copy, or the old
    62rem, is a page that has drifted out of the shell."""
    chrome = (ASSETS / "chrome.css").read_text(encoding="utf-8")
    chrome = re.sub(r"/\*.*?\*/", " ", chrome, flags=re.S)
    assert "--column: 73.75rem" in chrome
    for sheet in DESK_SHEETS:
        css = re.sub(r"/\*.*?\*/", " ", (ASSETS / sheet).read_text(encoding="utf-8"), flags=re.S)
        assert "62rem" not in css, f"{sheet} keeps the old column"
        assert "--progress-column" not in css, f"{sheet} keeps a page's own column"


def test_the_talk_pill_is_ink() -> None:
    """The boards draw Talk to targum as the call to action: paper on ink (§9), not the
    primary."""
    chrome = (ASSETS / "chrome.css").read_text(encoding="utf-8")
    said = [
        (prop, value)
        for selector, prop, value in _declarations(chrome)
        if selector == ".talk-cta" and prop in ("background", "color")
    ]
    assert dict(said)["background"] == "var(--ink)"
    assert dict(said)["color"] == "var(--page-max)"


def test_a_page_title_stands_on_the_desk_under_the_bar() -> None:
    """The title leaves the bar for the ground below it, in the reading serif at 34px and
    weight 500, on every desk page that has one."""
    nav = (TEMPLATES / "_nav.html.j2").read_text(encoding="utf-8")
    assert nav.index("</header>") < nav.index('class="page-title"')
    chrome = (ASSETS / "chrome.css").read_text(encoding="utf-8")
    title: dict[str, str] = {}
    for selector, prop, value in _declarations(chrome):
        if selector == ".page-title":
            title.setdefault(prop, value)  # the desk's own; a phone's comes later
    assert title["font-family"] == "var(--reading)"
    assert title["font-size"] == "1.9375rem" and title["font-weight"] == "500"


def test_the_language_menu_is_the_one_place_with_flags() -> None:
    """§12, 2026-10-10: the menu's rows carry flags again; §1's "no flags" holds elsewhere."""
    for name in ("lang.js", "chrome.css"):
        text = (ASSETS / name).read_text(encoding="utf-8")
        code = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
        assert "lang-flag" in code, name


# -- the components (design.md §12, "The desk's controls are one layer", 2026-10-09) --------


def _rules(sheet: str) -> dict[str, dict[str, str]]:
    """selector -> its declarations, first rule of each selector winning, comments dropped."""
    found: dict[str, dict[str, str]] = {}
    for selector, prop, value in _declarations((ASSETS / sheet).read_text(encoding="utf-8")):
        found.setdefault(selector, {}).setdefault(prop, value)
    return found


def test_the_components_wear_the_boards_values() -> None:
    """One button, one row of tabs, one card, one field, one meter, one tag, one choice of
    a few and one section title, at the boards' values, each defined once."""
    shared = _rules("shared.css")
    chrome = _rules("chrome.css")

    button = shared[".btn"]
    assert button["border-radius"] == "999px" and button["font-weight"] == "600"
    assert button["min-block-size"] == "2.5rem"
    assert shared[".btn.filled"] == {"background": "var(--teal)", "color": "var(--teal-ink)"}
    assert shared[".btn.tonal"]["background"] == "var(--teal-wash)"
    assert shared[".btn.ghost"]["background"] == "transparent"
    assert shared[".btn.text"]["color"] == "var(--teal)"
    assert shared[".btn.danger"]["color"] == "var(--clay)"

    tab = chrome[".tab"]
    assert tab["border-radius"] == "999px" and tab["background"] == "var(--teal-wash)"
    chosen = (
        '.tab[aria-current="page"],\n.tab[aria-current="true"],\n'
        '.tab[aria-selected="true"],\n.tab[aria-pressed="true"]'
    )
    assert chrome[chosen]["background"] == "var(--teal)"
    assert chrome[chosen]["color"] == "var(--teal-ink)"

    card = chrome[".card,\n.panel"]
    assert card["background"] == "var(--card)"
    assert card["border-radius"] == "var(--radius-card)"
    assert card["box-shadow"] == "var(--shadow-rest)"
    assert card["border"] == "0"

    well = chrome[".field input,\n.field select,\n.field textarea,\n.well"]
    assert well["border-radius"] == "var(--radius-row)" and well["background"] == "var(--field)"
    focus = chrome[".field input:focus,\n.field select:focus,\n.field textarea:focus,\n.well:focus"]
    assert focus["border-color"] == "var(--teal)"

    assert chrome[".meter"]["block-size"] == "6px"
    assert chrome[".meter"]["background"] == "var(--rule)"
    assert chrome[".meter > span"]["background"] == "var(--leaf)"
    assert chrome[".tag"]["border"] == "1px solid var(--rule)"
    assert chrome[".tag"]["border-radius"] == "999px"

    title = chrome[".section-title"]
    assert title["font-family"] == "var(--reading)"
    assert title["font-size"] == "1.5rem" and title["font-weight"] == "500"

    seg = shared[".seg"]
    assert seg["border"] == "1px solid var(--rule)"
    assert seg["border-radius"] == "var(--radius-control)"
    live = shared[
        '.seg > .on,\n.seg > [aria-pressed="true"],\n.seg > [aria-checked="true"],\n'
        ".seg > [aria-current],\n.seg > .here"
    ]
    assert live["background"] == "var(--teal-wash)" and live["color"] == "var(--teal)"
    assert shared[".scrim"]["background"] == "var(--scrim)"


def _desk_sheets_but(owner: str) -> list[str]:
    return [sheet for sheet in DESK_SHEETS if sheet != owner]


@pytest.mark.parametrize(
    ("needle", "owner"),
    [(r"\.btn", "shared.css"), (r"\.tab", "chrome.css"), (r"\.seg", "shared.css")],
)
def test_a_component_is_drawn_in_one_sheet(needle: str, owner: str) -> None:
    """A page may place a component — its width, its margin — but its look (fill, colour,
    corners, border) is the component's own sheet's alone, so a second copy cannot drift
    (P2, 2026-10-09: there were five copies of the button and three of the tab)."""
    look = {"background", "background-color", "color", "border-radius", "border", "box-shadow"}
    alone = re.compile(needle + r"(?![\w-])")
    for sheet in _desk_sheets_but(owner):
        for selector, prop, _ in _declarations((ASSETS / sheet).read_text(encoding="utf-8")):
            if prop in look and any(alone.search(part.strip()) for part in selector.split(",")):
                # A component's look is its sheet's; a page may still say how a part of it
                # sits (`body.front .btn.cta` is the public pages' own call to action).
                if sheet == "front.css" and ".cta" in selector:
                    continue
                if sheet == "front.css" and ".tonal:hover" in selector:
                    continue
                raise AssertionError(f"{sheet}: {selector} draws {prop} of a component")


@pytest.mark.parametrize("sheet", DESK_SHEETS, ids=lambda name: name)
def test_no_tab_is_underlined(sheet: str) -> None:
    """Tabs are tinted pills (design.md §12, "The boards are the desk"). The Library's tabs
    were underlined, Your targums' strip copied them, and Your Words' meaning languages
    drew a third kind; a tab that wears a line under it is one of those come back."""
    tabbish = re.compile(r"\.(?:tab|tabs|[\w-]+-tabs?)(?![\w-])")
    for selector, prop, value in _declarations((ASSETS / sheet).read_text(encoding="utf-8")):
        if not tabbish.search(selector):
            continue
        underline = (
            prop in ("border-block-end", "border-bottom", "border-block-end-color")
            or (prop == "text-decoration" and "underline" in value)
            or (prop == "box-shadow" and "inset 0 -" in value)
        )
        assert not underline, f"{sheet}: {selector} underlines a tab ({prop}: {value})"


@pytest.mark.parametrize("sheet", STYLESHEETS, ids=lambda p: p.name)
def test_no_choice_of_a_few_is_filled_in_ink(sheet: Path) -> None:
    """A choice of a few marks its live part in the teal wash, the reader's and the desk's
    alike; the saved page's pair was the last one filled in ink."""
    for selector, prop, value in _declarations(sheet.read_text(encoding="utf-8")):
        if not re.search(r"seg(?:ment)?(?![\w-])", selector) or not prop.startswith("background"):
            continue
        assert value not in ("var(--ink)", "var(--ink-soft)"), f"{sheet.name}: {selector}"


@pytest.mark.parametrize("sheet", DESK_SHEETS, ids=lambda name: name)
def test_a_letter_tile_never_rests_on_beige(sheet: str) -> None:
    """A tile without a picture is its letter on the colour of its kind (thumbs.py
    `TONES`), never a beige box (P2, 2026-10-09; the boards' fallback tile)."""
    for selector, prop, value in _declarations((ASSETS / sheet).read_text(encoding="utf-8")):
        if "is-letter" in selector and prop.startswith("background"):
            assert value not in ("var(--paper-raised)", "var(--desk)", "var(--paper)"), (
                f"{sheet}: {selector} puts a letter on {value}"
            )


def test_every_tile_is_drawn_by_one_path() -> None:
    """`TargumCovers.picture()` draws every text's tile on the desk: home, the shelf, the
    Library, a playlist's mosaic and a subscription. A page that calls `tile()` with an
    address of its own is a second path, which is how the beige boxes survived."""
    for name in ("home.js", "shelf.js", "library.js", "playlists.js", "subs.js"):
        code = (ASSETS / name).read_text(encoding="utf-8")
        assert "TargumCovers.tile(" not in code and "covers.tile(" not in code, name
    covers = (ASSETS / "covers.js").read_text(encoding="utf-8")
    assert '"tone-" + tone(' in covers


# -- the reader on the new system (design.md §12, "The reader's chrome is the desk's",
#    2026-10-09) ------------------------------------------------------------------------


def _bare(sheet: Path) -> str:
    """A stylesheet without its comments."""
    return re.sub(r"/\*.*?\*/", " ", sheet.read_text(encoding="utf-8"), flags=re.S)


def test_the_reader_speaks_in_the_chrome_face_and_carries_it() -> None:
    """`--ui` is the chrome's face on every page, the reader's included, and the reader
    carries that face in the page, so naming it fetches nothing."""
    tokens = _bare(ASSETS / "tokens.css")
    root = tokens[tokens.index(":root {") : tokens.index("}", tokens.index(":root {"))]
    assert re.findall(r"--ui:\s*([^;]+);", root) == ["var(--chrome)"]
    assert "system-ui" not in re.sub(r"--chrome:[^;]+;", "", tokens), "only --chrome falls back"
    reader = (TEMPLATES / "reader.html.j2").read_text(encoding="utf-8")
    assert "chrome_face(" in reader, "a reader carries the chrome's face"


def test_the_line_read_is_a_size_above_its_english_with_no_rule_beside_it() -> None:
    """The boards' reading sizes: the source at 1.25em of the reader's own size, about
    21px, and the translation under it with no rule before it."""
    css = _bare(ASSETS / "reader.css")
    rule = re.search(r"#reader \.pair > \.src\s*\{([^}]*)\}", css)
    assert rule is not None and "font-size: 1.25em" in rule.group(1)
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if ".mode-inter .tr" in selector or ".mode-parallel .tr" in selector:
            assert "border-inline-start" not in body, selector.strip()


def test_the_readers_presses_are_teal() -> None:
    """Teal for what is pressed: the bar's play, Up next, the pager, the card's Ask. The
    brown is left to what is kept and to a highlight."""
    css = _bare(ASSETS / "reader.css")
    shared = _bare(ASSETS / "shared.css")
    for sheet, selector in (
        (css, ".player-play"),
        (css, ".next-up-link"),
        (css, ".turn button"),
        (shared, ".gloss-card .ask-go"),
    ):
        bodies = [b for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", sheet) if s.strip() == selector]
        assert bodies, selector
        assert any("var(--teal)" in b for b in bodies), f"{selector} is not teal"
        assert not any("var(--accent)" in b for b in bodies), f"{selector} is still brown"


def test_the_word_card_and_the_end_of_a_part_are_cards() -> None:
    """§12, "The word card, the end of a part and Theatre are the boards'": the reader's
    card at the card's white with no border, a sheet on a dimmed page on a phone, and the
    end of a part a card with its name at the head."""
    css = _bare(ASSETS / "reader.css")
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
    card = [b for s, b in rules if s.strip() == "#gloss-card"]
    assert any("background: var(--card)" in b for b in card), card
    assert any("var(--scrim)" in b for b in card), "the phone's sheet dims the page"
    foot = [b for s, b in rules if s.strip() == ".foot,\n.film-end"]
    assert any("background: var(--card)" in b and "var(--radius-card)" in b for b in foot), foot
    reader = (TEMPLATES / "reader.html.j2").read_text(encoding="utf-8")
    assert 'class="foot-title"' in reader


def test_the_finish_bar_names_checks_that_exist() -> None:
    """§14: the bar a surface is finished against names the tests that hold its
    checkable lines. A test renamed or deleted would leave the bar citing nothing while
    still reading as enforced, so every name it cites must be a test in this suite.
    """
    text = DESIGN.read_text(encoding="utf-8")
    at = text.find("## 14 ·")
    assert at != -1, "design.md has no §14, the bar a surface is finished against"
    section = text[at:]
    lines = re.findall(r"^(\d)\. \*\*", section, re.M)
    assert lines == [str(n) for n in range(1, 9)], "§14's bar is eight numbered lines"

    cited = set(re.findall(r"`(test_\w+)`", section))
    assert cited, "§14 names no check, so nothing a machine can hold is held"
    suite = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "tests").glob("test_*.py"))
    defined = set(re.findall(r"^def (test_\w+)\(", suite, re.M))
    missing = sorted(cited - defined)
    assert not missing, "§14 cites checks the suite no longer has: " + ", ".join(missing)


def test_every_hebrew_run_says_its_direction() -> None:
    """§14, line 3: a run in a right-to-left language carries `dir` with its `lang`.

    `lang` alone picks the face and the voice; the direction comes from `dir`. Inside an
    English line, a Hebrew word without it is ordered by the line's direction, which is
    right for one bare word and wrong as soon as a mark, a number or a second word joins.
    Read at the templates, where the runs are written by hand.
    """
    loose = []
    for page in PAGES:
        written = page.read_text(encoding="utf-8")
        for tag in re.findall(r'<[a-z]+\b[^>]*\blang="(?:he|arc|yi)"[^>]*>', written):
            if not re.search(r'\bdir="', tag):
                loose.append(f"{page.name}: {tag[:80]}")
    assert not loose, "§14: Hebrew runs with no direction:\n" + "\n".join(loose)


#: A Hebrew letter, with its points and cantillation: the block and its presentation forms.
HEBREW_LETTER = re.compile(r"[\u0590-\u05FF\uFB1D-\uFB4F]")
RTL_LANGUAGES = {"he", "arc", "yi"}


def hebrew_without_language(markup: str) -> list[str]:
    """Every run of Hebrew in `markup` that no element around it declares, with its
    direction. `lang` is inherited, so a run is told by the nearest element carrying one;
    the page's own `<html lang="en">` is the case this exists to catch."""
    from html.parser import HTMLParser

    void = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "wbr"}

    class Runs(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.open: list[tuple[str, dict[str, str | None]]] = []
            self.loose: list[str] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag not in void:
                self.open.append((tag, dict(attrs)))

        def handle_endtag(self, tag: str) -> None:
            for depth in range(len(self.open) - 1, -1, -1):
                if self.open[depth][0] == tag:
                    del self.open[depth:]
                    break

        def handle_data(self, data: str) -> None:
            if not HEBREW_LETTER.search(data):
                return
            if any(tag in {"script", "style", "title", "template"} for tag, _ in self.open):
                return
            said = [attrs for _, attrs in self.open if attrs.get("lang")]
            nearest = said[-1] if said else {}
            if nearest.get("lang") not in RTL_LANGUAGES or not nearest.get("dir"):
                tag, attrs = self.open[-1] if self.open else ("", {})
                self.loose.append(f"<{tag} class={attrs.get('class')!r}> {data.strip()[:30]}")

    runs = Runs()
    runs.feed(markup)
    return runs.loose


@pytest.mark.parametrize("language", ["en", "ru"])
def test_every_hebrew_run_on_the_front_door_says_its_language(language: str) -> None:
    """§14, line 3, for the runs that carry no `lang` at all (targum-internal#517). The
    test above reads only tags that already say `lang`, so the 68 Hebrew runs on the front
    door, marked `class="he"` and nothing else, were invisible to it, and a screen reader
    read them in the page's English or Russian voice. Read off the rendered pages, since
    the band and the letters are drawn from partials; `landing.js`'s own runs are held by
    `test_landing_browser.py`."""
    from targum.render.builder import aliyah_page, front_page

    loose = []
    for name, page in (
        ("landing", front_page(language, "https://targum.page")),
        ("aliyah", aliyah_page(language, "https://targum.page")),
    ):
        loose += [f"{name}: {run}" for run in hebrew_without_language(page)]
    assert not loose, "§14: Hebrew with no lang or no dir:\n" + "\n".join(loose)


@pytest.mark.parametrize("language", ["en", "ru"])
def test_every_hebrew_run_on_about_how_and_credits_says_its_language(language: str) -> None:
    """§14, line 3, on the pages around the front door (design's #477 finish bar, P1-4,
    2026-11-12): /how said ספר inside an English and a Russian sentence with no `lang`,
    because the word was in the catalogue's string and no template tag carried it."""
    from targum.render.builder import about_page, credits_page, how_page

    loose = []
    for name, page in (
        ("about", about_page(language, "https://targum.page")),
        ("how", how_page(language, "https://targum.page")),
        ("credits", credits_page(language, "https://targum.page")),
    ):
        loose += [f"{name}: {run}" for run in hebrew_without_language(page)]
    assert not loose, "§14: Hebrew with no language or direction:\n" + "\n".join(loose)


def test_no_string_a_template_says_carries_hebrew_letters() -> None:
    """§14, line 3, for the strings a template says through `t()`. A catalogue string is
    said inside whatever element the template wrote, which speaks the page's language, so
    Hebrew in one is a run with no `lang` and no `dir` that the template test above
    cannot see. A Hebrew word goes in a blank, filled with its own tagged span (#477)."""
    import json

    strings = ROOT / "src/targum/strings"
    said = {
        key
        for page in PAGES
        for key in re.findall(r'\bt\(\s*"([\w.-]+)"', page.read_text(encoding="utf-8"))
    }
    assert said, "no template says a string through t()"
    carrying = []
    for code in ("en", "ru"):
        catalogue = json.loads((strings / f"{code}.json").read_text(encoding="utf-8"))
        for key in sorted(said):
            value = catalogue.get(key)
            if isinstance(value, str) and HEBREW_LETTER.search(value):
                carrying.append(f"{code}: {key}")
    assert not carrying, "§14: Hebrew letters inside a page's sentence:\n" + "\n".join(carrying)


def test_no_string_python_says_carries_hebrew_letters() -> None:
    """§14, line 3, for the strings the server says from Python (`strings.text`). The test
    above reads the templates, so it never saw a key named in a `.py` file: the Grammar
    tab's rules said ה and יו inside an English or a Russian sentence, drawn as text with
    no `lang` and no `dir` (#477). A key is found as a literal anywhere in the package, a
    dict of keys included; one built at run time from parts is not, which is a reason to
    name keys whole. A Hebrew word goes in a blank, and what draws it tags the run."""
    import json

    strings = ROOT / "src/targum/strings"
    english = json.loads((strings / "en.json").read_text(encoding="utf-8"))
    named = re.compile(r'"([a-z][\w-]*(?:\.[\w-]+)+)"')
    said = {
        key
        for module in (ROOT / "src/targum").rglob("*.py")
        for key in named.findall(module.read_text(encoding="utf-8"))
        if key in english
    }
    assert "practice.rule.suffix-3ms" in said, "the scan finds no key said from Python"
    carrying = []
    for code in ("en", "ru"):
        catalogue = json.loads((strings / f"{code}.json").read_text(encoding="utf-8"))
        for key in sorted(said):
            value = catalogue.get(key)
            if isinstance(value, str) and HEBREW_LETTER.search(value):
                carrying.append(f"{code}: {key}")
    assert not carrying, "§14: Hebrew letters in a sentence Python says:\n" + "\n".join(carrying)


def test_the_text_pages_credit_links_are_teal() -> None:
    """§4, §10 and §13 (design's #477 finish bar, P1-1, 2026-11-12): the edition, its
    licence and the translation's publisher on every /library/<id> page drew the browser's
    own blue, because nothing in `public.css` named a link inside the credits. Blue is
    everyone's, never ours."""
    text = (TEMPLATES / "text.html.j2").read_text(encoding="utf-8")
    sections = re.findall(r'<section class="provenance[^"]*".*?</section>', text, re.S)
    assert sections, "the text page has no credits"
    links = [link for section in sections for link in re.findall(r"<a\b[^>]*>", section)]
    assert len(links) >= 5, links
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", _bare(ASSETS / "public.css"))
    bodies = [b for selector, b in rules if selector.strip() == ".public .provenance a"]
    assert any("color: var(--teal)" in b for b in bodies), "the credits' links have no colour"


def test_a_hebrew_run_with_no_language_is_seen() -> None:
    """The check above, shown to catch what it is for, and to pass what is right."""
    bare = '<html lang="en"><body><p class="he">שָׁלוֹם</p></body></html>'
    told = '<html lang="en"><body><p lang="he" dir="rtl">שָׁלוֹם <b>וּ</b></p></body></html>'
    undirected = '<html lang="en"><body><span lang="he">שָׁלוֹם</span></body></html>'
    assert hebrew_without_language(bare)
    assert not hebrew_without_language(told)
    assert hebrew_without_language(undirected)


def test_a_page_in_russian_carries_the_cyrillic_face_and_one_in_english_does_not() -> None:
    """design.md §13, "Russian is carried too" (2026-10-21; targum-internal#476, B1): the
    chrome's Cyrillic subset is a second face of the same family whose range is the
    Cyrillic block, carried only on a page rendered in Russian. A reader whose interface is
    Russian carries the upright alone, as it does the Latin."""
    ttlib = pytest.importorskip("fontTools.ttLib", reason="fontTools reads the faces")

    from targum.render.builder import CHROME_CYRILLIC, _chrome_face, carried, progress_page

    russian = carried(progress_page("k", "ru"))
    english = carried(progress_page("k", "en"))
    assert russian.count("unicode-range:U+0400-04FF,U+2011,U+2116") == 2
    assert "unicode-range" not in english
    assert str(_chrome_face(italic=False, cyrillic=True)).count("unicode-range") == 1
    fonts = Path(__file__).parents[1] / "src" / "targum" / "render" / "assets"
    for name in CHROME_CYRILLIC:
        cmap = ttlib.TTFont(fonts / name).getBestCmap()
        wanted = [*range(0x0410, 0x0450), 0x0401, 0x0451, 0x2116, 0x2011]
        assert all(code in cmap for code in wanted), name
        assert not any(0x41 <= code <= 0x7A for code in cmap), f"{name} carries no Latin"


def test_the_listening_view_draws_its_far_lines_in_soft_ink_and_says_what_play_in_order_does() -> (
    None
):
    """targum-internal#474: the lines either side of the one being said stood back by
    opacity, ink at 0.38, about 2.3:1 on paper (B9); and Play in order said what it does
    only in a title (B5)."""
    root = Path(__file__).parents[1] / "src" / "targum" / "render"
    css = (root / "assets" / "reader.css").read_text(encoding="utf-8")
    far = re.search(r"\n\.lv-far \{(.*?)\}", css, re.S)
    assert far is not None
    assert "opacity" not in far.group(1) and "color: var(--ink-soft)" in far.group(1)
    page = (root / "templates" / "reader.html.j2").read_text(encoding="utf-8")
    assert 'aria-describedby="lv-order-says"' in page
    assert re.search(
        r'<p class="lv-order-says" id="lv-order-says">\{\{ t\("reader.list.play-on-title"', page
    )
