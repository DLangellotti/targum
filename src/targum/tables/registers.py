"""Which register a text's counts go under (targum-internal#577).

From the catalogue entry, by the rule in the spec (`docs/language-tables-2026-10-30.md`
in targum-internal): four registers a reader's card is measured against, and every other
text under its catalogue register, so no row is lost.
"""

from __future__ import annotations

NEWS = "news"
BIBLE = "bible"
LITERATURE = "literature"
CONVERSATION = "conversation"

#: The conversations and stories targum writes itself (`dialogue:` and `story:`).
SCENES = "scenes"
#: The weekly, which a model writes too, under its own name for the same reason.
WEEKLY = "weekly"
#: A text the catalogue does not file and no rule above names.
UNFILED = "unfiled"

#: The four modern registers what readers bring is sorted into by its source (David,
#: 2026-11-01; design.md §12, "What learners bring is counted in the tables, never kept").
#: Each is a yardstick of its own; none is a catalogue register today. The discovery
#: pool's public finds count into them too, as counts only (`tables.finds`, 2026-11-01).
SOCIAL = "social"
VIDEO = "video"
PODCASTS = "podcasts"
EVERYDAY = "everyday"

#: Television: what Israel's broadcasters put on YouTube, their news and their series
#: (David, 2026-12-29; design.md §12, "Television is a yardstick of its own"). A video
#: from one of `BROADCASTERS` is counted here, by the nightly finds and in what readers
#: bring, and the online video list takes these counts in as well (`yardstick.ALSO`).
TELEVISION = "television"

#: The broadcasters' YouTube channels, by the title YouTube gives each (what a find's
#: publisher and a reader's `from.json` say), with its channel id beside it for the
#: seed list in sources.json. Checked against youtube.com on 2026-12-29. A children's
#: channel (Kan Educational) is left out: it is a register of its own.
BROADCASTERS: dict[str, str] = {
    "כאן 11 - תאגיד השידור הישראלי": "UCKqFqiCe1dCUxRe0_YNZ6gg",
    "כאן | חדשות - תאגיד השידור הישראלי": "UC_HwfTAcjBESKZRJq6BTCpg",
    "N12": "UCYH4VmMc2vMxqrSqMPn9DaA",
    "קשת 12 - הטלוויזיה של הישראלים": "UC5KbmHkBV59FzJ-Dr5wfrKg",
    "Reshet13": "UC8vRsz-RmoBznazlIULyqhQ",
    "i24NEWS עברית": "UCisowXt5wZkp2sR3rFh9lnQ",
    "C14": "UCKEImtWikw9usC1pl_9m1nQ",
}


def _title(channel: str) -> str:
    return " ".join(channel.split()).casefold()


_BROADCASTER_TITLES = frozenset(_title(name) for name in BROADCASTERS)


def broadcaster(channel: str) -> bool:
    """Whether a YouTube channel, by its title, is one of Israel's broadcasters."""
    return bool(channel) and _title(channel) in _BROADCASTER_TITLES


#: A web find whose host names none of the four above: a page the open web gave targum,
#: from a live look or the nightly round (David, 2026-11-03; design.md §12, "The open web
#: is searched each night"). Counted, never on the picker: only `tables.finds` writes it.
WEB = "web"

#: What readers bring that sorts into no register (David, 2026-11-01): "What learners
#: bring". Never a catalogue register and never a fold's: only `tables.imports.pool`
#: writes it, with no row below the floor of ten readers (`imports.FLOOR`).
IMPORTS = "imports"

#: The registers a yardstick is drawn from: the four the card shows first.
YARDSTICKS = (NEWS, BIBLE, LITERATURE, CONVERSATION)

#: The registers what readers bring may be sorted into, besides `IMPORTS`.
SORTED = (NEWS, SOCIAL, VIDEO, TELEVISION, PODCASTS, EVERYDAY)

#: The registers the card's picker may offer: every one that has a list (David,
#: 2026-11-01). Each is still offered only where it has a list.
PICKER = (*YARDSTICKS, SOCIAL, VIDEO, TELEVISION, PODCASTS, EVERYDAY, IMPORTS)


#: The language every unprefixed register is in. Hebrew's rows were written before any
#: other language was folded, so they keep their names, and every yardstick, picker and
#: topic run that names a register names a Hebrew one.
HEBREW = "he"


def in_language(register: str, language: str) -> str:
    """Where one language's counts of `register` are filed: the register itself for
    Hebrew, `<language>:<register>` for any other (targum-internal#637), so a Russian
    lemma never sits in a register the Hebrew yardsticks read, and each language is
    measured against its own counts."""
    code = (language or HEBREW).split("-")[0].lower()
    return register if code == HEBREW else f"{code}:{register}"


#: The yardsticks another language may have, by language (targum-internal#752): everyday
#: conversation from film and TV subtitles, and news from that language's own feeds. Each
#: is filed under `in_language`, so a Russian list is never read off Hebrew counts. Bible
#: and literature lists for these languages are out of #752's scope, and the modern
#: registers readers bring are pooled for Hebrew alone.
OTHER_YARDSTICKS: dict[str, tuple[str, ...]] = {
    "ru": (CONVERSATION, NEWS),
    "fr": (CONVERSATION, NEWS),
}


def picker(language: str) -> tuple[str, ...]:
    """The registers one language's card and tool may offer, as the tables file them:
    `PICKER` for Hebrew, `<language>:<register>` for each of `OTHER_YARDSTICKS`, and none
    for a language with no yardsticks."""
    code = (language or HEBREW).split("-")[0].lower()
    if code == HEBREW:
        return PICKER
    return tuple(in_language(register, code) for register in OTHER_YARDSTICKS.get(code, ()))


def measured_languages() -> tuple[str, ...]:
    """Every language with yardsticks of its own, Hebrew first."""
    return (HEBREW, *OTHER_YARDSTICKS)


def every_picker() -> tuple[str, ...]:
    """Every register a yardstick may be written for, in every language."""
    return tuple(register for code in measured_languages() for register in picker(code))


def bare_register(register: str) -> str:
    """A register without its language: `conversation` for `ru:conversation`. What a page
    and a model are told, beside the language the answer is for."""
    head, sep, tail = register.partition(":")
    return tail if sep and head != IMPORTS else register


def language_of(register: str) -> str:
    """The language a register's rows are in: the prefix `in_language` gave it, else
    Hebrew. The imports registers are Hebrew's: only Hebrew is pooled."""
    head, sep, _ = register.partition(":")
    if not sep or head == IMPORTS:
        return HEBREW
    return head


def pooled(register: str) -> str:
    """Where the pool files what readers brought of one register: `imports` for what
    sorts into none, `imports:<register>` otherwise, so their counts never mix with the
    public counts of the same register and the pool can delete all of them at once."""
    return IMPORTS if register == IMPORTS else f"{IMPORTS}:{register}"


def is_pooled(register: str) -> bool:
    """Whether a register is one only the imports pool writes."""
    return register == IMPORTS or register.startswith(f"{IMPORTS}:")


#: Where targum's own scenes are counted. Open question 3 of the spec, not yet answered:
#: the proposal is that model-written Hebrew stays out of every yardstick, counted only
#: for the generator's own audit. Set this to CONVERSATION to count them as conversation.
SCENES_COUNT_AS = SCENES

_LITERATURE_KINDS = frozenset({"novel", "story", "play", "prose"})
_CONVERSATION_KINDS = frozenset({"dialogue", "talk"})


def register_of(source: str) -> str:
    """The register a text's counts are filed under, from its source."""
    if source.startswith(("dialogue:", "story:")):
        return SCENES_COUNT_AS
    if source.startswith("weekly:"):
        return WEEKLY
    from .. import catalogue

    try:
        entry = catalogue.matching(source)
    except Exception:  # noqa: BLE001 - a private catalogue is absent on a public checkout
        entry = None
    if entry is None:
        return UNFILED
    tags = {str(tag) for tag in entry.tags}
    kind = str(entry.kind)
    era = str(entry.register)
    if "journalism" in tags or (kind == "article" and era == "modern"):
        return NEWS
    if "tanakh" in tags:
        return BIBLE
    if kind in _LITERATURE_KINDS and era == "revival":
        return LITERATURE
    if kind in _CONVERSATION_KINDS and era == "modern":
        return CONVERSATION
    return era or UNFILED
