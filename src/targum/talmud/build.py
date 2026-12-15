"""Cutting the Bavli into the corpus, one reader an amud (David, 2026-12-02).

    TARGUM_TALMUD_DIR=… targum talmud build [--tractate Berakhot] [--from 2a] [--to 5b]

Each amud is built as the daf a reader builds is (`scripts/file_daf.py`): the William
Davidson Edition's pointed Gemara, its English, Rabbi Steinsaltz's Hebrew, and Rashi and
Tosafot as Vilna printed them, all published, all paired by the Gemara's own segments.
The words are read by the local annotator and the meanings are Steinsaltz's own
(`annotate.talmud_meanings`). **Nothing is bought and no model is asked anything**: the
provider is the null one, `machine` and `gloss` are off, and the run takes the model keys
out of its own environment besides, so a path that tried would fail rather than spend.

Laid out as `<root>/<Tractate>/<amud>/` (`Bava_Kamma/2a/`), the reader in `reader/`
beside what it was built from, a `built.json` stamp written last, and `index.json` at the
root listing every amud built, rewritten after each. The stamp is the checkpoint: an
amud with a current stamp is skipped, so a run stopped anywhere loses at most the amud it
was on, and the same command picks up where it stopped.

Sefaria is asked politely: `ingest.url` waits a second between knocks on one host, one
amud is fetched ahead while the one before it is read, every answer is held for the run
so nothing is asked twice, and an amud whose fetch failed is tried again after a wait.
"""

from __future__ import annotations

import json
import os
import shutil
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from ..errors import TargumError
from ..paths import write_atomic
from .shas import DAF_YOMI, Tractate, amud_index, slug, tractate_from_index

#: The corpus's own version: a stamp of another is not current, and its amud is cut again.
#: 1: the first corpus (2026-12-02). 2: the Gemara's Hebrew read by all three rules,
#: "clear" among them (`talmud.hebrew.RULES`, David, 2026-12-02). 3: each clause of a
#: Gemara line tagged Hebrew, Aramaic or unsure, and its words filed by it (targum#1427).
VERSION = "3"

#: The environment variable that names the corpus's root, on the laptop and on the box.
ROOT_ENV = "TARGUM_TALMUD_DIR"

INDEX_URL = "https://www.sefaria.org/api/v2/raw/index/{title}"

#: How often an amud is tried before the run moves on, and how long it waits between.
ATTEMPTS = 3
BACKOFF_S = (15.0, 90.0)

#: The keys a build must never reach for. Taken out of the run's own environment.
MODEL_KEYS = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")


def root() -> Path:
    """`TARGUM_TALMUD_DIR`, else `targum-out/talmud` under the working directory."""
    given = os.environ.get(ROOT_ENV, "").strip()
    return Path(given) if given else Path.cwd() / "targum-out" / "talmud"


def index_path() -> Path:
    return root() / "index.json"


def amud_dir(tractate: str, amud: str) -> Path:
    return root() / slug(tractate) / amud


def reader_file(tractate: str, amud: str) -> Path:
    return amud_dir(tractate, amud) / "reader" / "index.html"


def href(tractate: str, amud: str) -> str:
    """Where an amud is read: `/daf/Bava_Kamma/2a`."""
    return f"/daf/{quote(slug(tractate))}/{amud}"


# -- the tractates -------------------------------------------------------------------------


def _fetch_index(name: str) -> dict[str, Any]:
    from ..ingest.url import get

    try:
        loaded = json.loads(get(INDEX_URL.format(title=quote(name))))
    except json.JSONDecodeError as error:
        raise TargumError(
            f"Sefaria sent something that is not JSON for {name}.", str(error)
        ) from error
    if not isinstance(loaded, dict) or loaded.get("error"):
        raise TargumError(f"Sefaria has no index of {name}.", str(loaded))
    return loaded


def tractates(
    *, refresh: bool = False, fetch: Callable[[str], dict[str, Any]] | None = None
) -> list[Tractate]:
    """Every tractate of the corpus in the Shas's order, read from Sefaria's indexes once
    and kept beside the corpus as `tractates.json`."""
    from ..ingest.fetch.sefaria import TRACTATES

    kept = root() / "tractates.json"
    if not refresh and kept.is_file():
        try:
            return [_tractate(one) for one in json.loads(kept.read_text(encoding="utf-8"))]
        except (ValueError, KeyError, TypeError):
            pass
    asked = fetch or _fetch_index
    found = sorted((tractate_from_index(asked(name)) for name in TRACTATES), key=lambda t: t.order)
    kept.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(
        kept, json.dumps([_said(one) for one in found], ensure_ascii=False, indent=1) + "\n"
    )
    return found


def _said(one: Tractate) -> dict[str, Any]:
    return {
        "name": one.name,
        "hebrew": one.hebrew,
        "first": one.first,
        "last": one.last,
        "order": one.order,
        "perakim": [[p.start[0], p.start[1], p.hebrew] for p in one.perakim],
    }


def _tractate(said: Mapping[str, Any]) -> Tractate:
    from .shas import Perek

    return Tractate(
        name=str(said["name"]),
        hebrew=str(said["hebrew"]),
        first=str(said["first"]),
        last=str(said["last"]),
        order=int(said.get("order") or 0),
        perakim=tuple(Perek((int(a), int(b)), str(c)) for a, b, c in said.get("perakim") or []),
    )


# -- the order through the Bavli -------------------------------------------------------------


@dataclass(frozen=True)
class Place:
    tractate: Tractate
    amud: str

    @property
    def ref(self) -> str:
        return f"{self.tractate.name} {self.amud}"


def sequence(corpus: list[Tractate]) -> list[Place]:
    """Every amud of the Bavli, Berakhot 2a to Niddah's last."""
    return [Place(one, amud) for one in corpus for amud in one.amudim()]


def neighbours(places: list[Place], at: int) -> tuple[Place | None, Place | None]:
    """The amud before and after, across a tractate's end; none past the Shas's ends."""
    return (places[at - 1] if at > 0 else None, places[at + 1] if at + 1 < len(places) else None)


def amud_hebrew(amud: str) -> str:
    from ..ingest.fetch.sefaria import amud_hebrew as said

    return said(amud)


def nav(corpus: list[Tractate], places: list[Place], at: int) -> dict[str, Any]:
    """What an amud's reader carries for the band under its bar (`daf.js`): where it is,
    the amud either side, every tractate's name and amudim, and the Daf Yomi's order,
    which the page works out today's daf from, on the reader's own clock."""
    here = places[at]
    before, after = neighbours(places, at)

    def side(place: Place | None) -> dict[str, str] | None:
        if place is None:
            return None
        return {
            "href": href(place.tractate.name, place.amud),
            "name": f"{place.tractate.name} {place.amud}",
            "hebrew": f"{place.tractate.hebrew} {amud_hebrew(place.amud)}",
        }

    return {
        "tractate": here.tractate.name,
        "slug": slug(here.tractate.name),
        "hebrew": here.tractate.hebrew,
        "amud": here.amud,
        "daf": int(here.amud[:-1]),
        "side": here.amud[-1],
        "prev": side(before),
        "next": side(after),
        "tractates": [
            {
                "name": one.name,
                "slug": slug(one.name),
                "hebrew": one.hebrew,
                "first": one.first,
                "last": one.last,
            }
            for one in corpus
        ],
        "yomi": [list(one) for one in DAF_YOMI],
    }


# -- one amud ---------------------------------------------------------------------------


def sources(ref: str, *, has: Callable[[str], bool]) -> list[str]:
    """The renderings an amud is read with: the English and Steinsaltz always, and Rashi
    and Tosafot where Sefaria has them on this amud (some amudim have neither)."""
    out = [f"sefaria:en:{ref}", f"sefaria:Steinsaltz on {ref}"]
    out.extend(f"sefaria:{who} on {ref}" for who in ("Rashi", "Tosafot") if has(f"{who} on {ref}"))
    return out


def has_comments(ref: str) -> bool:
    """Whether Sefaria holds a commentary on an amud, with any text in it."""
    from ..ingest.fetch import sefaria

    try:
        payload = sefaria._payload(ref, "he")
    except TargumError:
        return False

    def any_text(text: Any) -> bool:
        if isinstance(text, str):
            return bool(text.strip())
        return any(any_text(one) for one in text or [])

    return any_text(payload["edition"].get("text"))


def aramaic_segments(ref: str) -> list[str]:
    """An amud's Gemara as Sefaria holds it, a segment each, with its markup."""
    from ..ingest.fetch import sefaria

    payload = sefaria._payload(ref, sefaria.ARAMAIC)
    return [sefaria.said_in(one) for one in payload["edition"].get("text") or []]


@dataclass
class Stamp:
    """What `built.json` says of an amud, and what the index lists."""

    tractate: str
    amud: str
    version: str = VERSION
    sources: list[str] = field(default_factory=list)
    built: str = ""
    seconds: float = 0.0
    reader_bytes: int = 0
    folder_bytes: int = 0
    annotator: str = ""
    #: The version of the meanings fill the reader carries (`talmud.meanings`), "" before.
    meanings: str = ""

    def write(self, folder: Path) -> None:
        write_atomic(
            folder / "built.json", json.dumps(self.__dict__, ensure_ascii=False, indent=1) + "\n"
        )


def stamp_of(tractate: str, amud: str) -> Stamp | None:
    path = amud_dir(tractate, amud) / "built.json"
    try:
        said = json.loads(path.read_text(encoding="utf-8"))
        return Stamp(**said)
    except (OSError, ValueError, TypeError):
        return None


def current(tractate: str, amud: str) -> bool:
    """Whether an amud is built, at this corpus's version, with its reader there."""
    stamp = stamp_of(tractate, amud)
    return stamp is not None and stamp.version == VERSION and reader_file(tractate, amud).is_file()


def _size(path: Path) -> int:
    return sum(one.stat().st_size for one in path.rglob("*") if one.is_file())


@contextmanager
def no_model_keys() -> Iterator[None]:
    """The run's environment without a model's key in it, put back after."""
    kept = {name: os.environ.pop(name) for name in MODEL_KEYS if name in os.environ}
    try:
        yield
    finally:
        os.environ.update(kept)


def build_one(
    corpus: list[Tractate],
    places: list[Place],
    at: int,
    *,
    lemmatizer: Any = None,
    opens_in_mishnah: bool = False,
    builder: Callable[..., Any] | None = None,
) -> Stamp:
    """Cut one amud into its folder, and stamp it last."""
    from ..pipeline import Build
    from . import hebrew

    place = places[at]
    folder = amud_dir(place.tractate.name, place.amud)
    started = time.monotonic()
    if opens_in_mishnah:
        hebrew.OPENS_IN_MISHNAH.add(place.ref)
    renderings = sources(place.ref, has=has_comments)
    stale = folder / "built.json"
    stale.unlink(missing_ok=True)
    make = builder or Build
    build = make(
        f"sefaria:arc:{place.ref}",
        target_language="en",
        source_language="arc",
        title=f"{place.tractate.hebrew} {amud_hebrew(place.amud)}",
        # The null provider: there is nothing to translate, and if a path ever asked, it
        # would be answered by an echo rather than a bill.
        provider_name="null",
        out=folder,
        translations=renderings,
        machine=None,
        gloss=False,
        difficulty=True,
        lemmatizer=lemmatizer,
        daf_nav=nav(corpus, places, at),
        # Read again from the edition, never from what an older cut left in the folder:
        # the Hebrew rule can change while the text, which keys every artifact, does not.
        # Costs no money; a cut fetches and reads every amud afresh anyway.
        force=True,
    )
    result = build.run()
    annotation = Path(result.out_dir) / "annotation.json"
    annotator = ""
    if annotation.is_file():
        try:
            annotator = str(
                json.loads(annotation.read_text(encoding="utf-8")).get("annotator") or ""
            )
        except ValueError:
            annotator = ""
    from . import meanings

    stamp = Stamp(
        tractate=place.tractate.name,
        amud=place.amud,
        sources=[f"sefaria:arc:{place.ref}", *renderings],
        built=datetime.now(UTC).isoformat(timespec="seconds"),
        seconds=round(time.monotonic() - started, 1),
        reader_bytes=_size(folder / "reader"),
        folder_bytes=_size(folder),
        annotator=annotator,
        # Filled by the build itself (`Build.run`, `talmud.meanings.refresh`).
        meanings=meanings.VERSION,
    )
    stamp.write(folder)
    return stamp


# -- the index ----------------------------------------------------------------------------


def index_entry(
    corpus: list[Tractate], places: list[Place], at: int, stamp: Stamp
) -> dict[str, Any]:
    place = places[at]
    before, after = neighbours(places, at)
    number = place.tractate.perek_of(place.amud)
    perek = place.tractate.perakim[number - 1] if number else None
    return {
        "tractate": place.tractate.name,
        "slug": slug(place.tractate.name),
        "hebrew": place.tractate.hebrew,
        "amud": place.amud,
        "amud_hebrew": amud_hebrew(place.amud),
        "perek": number,
        "perek_hebrew": perek.hebrew if perek else "",
        "href": href(place.tractate.name, place.amud),
        "prev": f"{slug(before.tractate.name)}/{before.amud}" if before else None,
        "next": f"{slug(after.tractate.name)}/{after.amud}" if after else None,
        "built": stamp.built,
        "annotator": stamp.annotator,
        "reader_bytes": stamp.reader_bytes,
    }


def stamps(places: list[Place]) -> dict[int, Stamp]:
    """Every current stamp on the disk, by the amud's place in the Shas."""
    out: dict[int, Stamp] = {}
    for at, place in enumerate(places):
        if current(place.tractate.name, place.amud):
            stamp = stamp_of(place.tractate.name, place.amud)
            if stamp is not None:
                out[at] = stamp
    return out


def write_index(
    corpus: list[Tractate], places: list[Place], found: Mapping[int, Stamp] | None = None
) -> dict[str, Any]:
    """`index.json`: every amud with a current stamp, in the Shas's order, and the
    tractates. Read off the stamps, so it says what is on the disk."""
    held = stamps(places) if found is None else found
    index = {
        "version": VERSION,
        "written": datetime.now(UTC).isoformat(timespec="seconds"),
        "tractates": [
            {
                "name": one.name,
                "slug": slug(one.name),
                "hebrew": one.hebrew,
                "first": one.first,
                "last": one.last,
            }
            for one in corpus
        ],
        "amudim": [index_entry(corpus, places, at, held[at]) for at in sorted(held)],
    }
    write_atomic(index_path(), json.dumps(index, ensure_ascii=False, indent=1) + "\n")
    return index


# -- a run ---------------------------------------------------------------------------------


def chosen(
    places: list[Place], *, tractate: str = "", first: str = "", last: str = ""
) -> list[int]:
    """Which places a run builds, by their index in the Shas: one tractate or all, and
    within it from one amud to another."""
    from .shas import unslug

    name = unslug(tractate) if tractate else ""
    if tractate and not name:
        raise TargumError(
            f"No tractate of the Bavli is called {tractate!r}.", "Try: Berakhot, Bava Kamma"
        )
    out = []
    for at, place in enumerate(places):
        if name and place.tractate.name != name:
            continue
        here = amud_index(place.amud)
        if first and here < amud_index(first):
            continue
        if last and here > amud_index(last):
            continue
        out.append(at)
    return out


class Ahead:
    """Fetches the next amud's texts while this one is read, into what the run holds."""

    def __init__(self) -> None:
        self._thread: threading.Thread | None = None

    def fetch(self, ref: str) -> None:
        self.wait()

        def work() -> None:
            from ..ingest.fetch import sefaria

            for asked in (
                (ref, sefaria.ARAMAIC),
                (ref, "en"),
                (f"Steinsaltz on {ref}", "he"),
                (f"Rashi on {ref}", "he"),
                (f"Tosafot on {ref}", "he"),
            ):
                try:
                    sefaria._payload(*asked)
                except Exception:  # noqa: BLE001 — the amud's own build says what went wrong
                    pass

        self._thread = threading.Thread(target=work, name="talmud-ahead", daemon=True)
        self._thread.start()

    def wait(self) -> None:
        if self._thread is not None:
            self._thread.join()
            self._thread = None


@dataclass
class Report:
    built: list[Stamp] = field(default_factory=list)
    skipped: int = 0
    failed: list[tuple[str, str]] = field(default_factory=list)


def run(
    *,
    tractate: str = "",
    first: str = "",
    last: str = "",
    resume: bool = True,
    limit: int = 0,
    notify: Callable[[str], None] = print,
    builder: Callable[..., Any] | None = None,
    pause: Callable[[float], None] = time.sleep,
    prefetch: bool = True,
) -> Report:
    """Build the amudim asked for, skipping each that is current unless `resume` is off."""
    from ..ingest.fetch import sefaria
    from . import hebrew

    report = Report()
    with no_model_keys(), sefaria.holding():
        corpus = tractates()
        places = sequence(corpus)
        wanted = chosen(places, tractate=tractate, first=first, last=last)
        todo = [
            at
            for at in wanted
            if not (resume and current(places[at].tractate.name, places[at].amud))
        ]
        report.skipped = len(wanted) - len(todo)
        if limit:
            todo = todo[:limit]
        notify(
            f"{len(wanted)} amudim asked for, {report.skipped} already built, {len(todo)} to build."
        )
        held = stamps(places)
        lemmatizer = _lemmatizer() if todo and builder is None else None
        ahead = Ahead()
        carried: tuple[int, bool] | None = None
        for step, at in enumerate(todo):
            place = places[at]
            if prefetch and step + 1 < len(todo):
                ahead.fetch(places[todo[step + 1]].ref)
            in_mishnah = _carried_into(places, at, carried)
            for attempt in range(ATTEMPTS):
                try:
                    stamp = build_one(
                        corpus,
                        places,
                        at,
                        lemmatizer=lemmatizer,
                        opens_in_mishnah=in_mishnah,
                        builder=builder,
                    )
                except TargumError as error:
                    if attempt + 1 == ATTEMPTS:
                        report.failed.append((place.ref, error.message))
                        notify(f"  {place.ref}: not built — {error.message}")
                        break
                    notify(f"  {place.ref}: {error.message}; trying again")
                    pause(BACKOFF_S[min(attempt, len(BACKOFF_S) - 1)])
                    continue
                report.built.append(stamp)
                held[at] = stamp
                notify(
                    f"  {place.ref}  {stamp.seconds:.1f}s  "
                    f"{stamp.reader_bytes / 1e6:.2f} MB reader  [{step + 1}/{len(todo)}]"
                )
                write_index(corpus, places, held)
                break
            try:
                carried = (
                    at,
                    hebrew.ends_in_mishnah(aramaic_segments(place.ref), in_mishnah=in_mishnah),
                )
            except TargumError:
                carried = None
        ahead.wait()
        write_index(corpus, places, held)
    return report


@dataclass
class Refilled:
    """What a meanings-only run did."""

    amudim: int = 0
    changed: int = 0
    seconds: float = 0.0
    words: dict[str, tuple[int, int]] = field(default_factory=dict)


def refill(
    *,
    tractate: str = "",
    first: str = "",
    last: str = "",
    notify: Callable[[str], None] = print,
) -> Refilled:
    """Fill the meanings of every amud already built, where it stands (2026-12-03).

    Nothing is annotated or fetched again: each reader is filled from the word tables it
    carries, the amud's own `glossary.en.json` and what the shared cache already holds
    (`talmud.meanings`), and its stamp says so. The pool of Steinsaltz's meanings across
    the Bavli is read again first from every amud's glossary, so it is the whole corpus's
    whichever amudim are asked for. Safe to stop and run again: a reader already filled
    the same way is left as it is.
    """
    from . import meanings

    report = Refilled()
    started = time.monotonic()
    with no_model_keys():
        corpus = tractates()
        places = sequence(corpus)
        wanted = chosen(places, tractate=tractate, first=first, last=last)
        sources = meanings.Sources(pool=meanings.write_pool(root()))
        notify(
            f"{len(wanted)} amudim asked for; Steinsaltz's meanings across the Bavli: "
            f"{len(sources.pool)} words."
        )
        total = meanings.Count()
        held = stamps(places)
        for step, at in enumerate(wanted):
            place = places[at]
            if at not in held:
                continue
            folder = amud_dir(place.tractate.name, place.amud)
            reader = folder / "reader" / "index.html"
            before = reader.stat().st_mtime_ns if reader.is_file() else 0
            count = meanings.refresh(folder, sources)
            if count is None:
                continue
            report.amudim += 1
            total.add(count)
            stamp = held[at]
            changed = reader.stat().st_mtime_ns != before
            if changed or stamp.meanings != meanings.VERSION:
                report.changed += changed
                stamp.meanings = meanings.VERSION
                stamp.reader_bytes = _size(folder / "reader")
                stamp.write(folder)
            if (step + 1) % 100 == 0:
                notify(f"  {place.ref}  [{step + 1}/{len(wanted)}]")
        write_index(corpus, places, held)
    report.seconds = round(time.monotonic() - started, 1)
    report.words = {kind: (total.words[kind], total.meant[kind]) for kind in sorted(total.words)}
    return report


def _carried_into(places: list[Place], at: int, carried: tuple[int, bool] | None) -> bool:
    """Whether an amud opens inside a Mishnah that began on the one before: known from the
    run where it built the one before, and read off the one before where it did not."""
    from . import hebrew

    if at == 0 or places[at - 1].tractate.name != places[at].tractate.name:
        return False
    if carried is not None and carried[0] == at - 1:
        return carried[1]
    try:
        return hebrew.ends_in_mishnah(aramaic_segments(places[at - 1].ref))
    except TargumError:
        return False


def _lemmatizer() -> Any:
    """One lemmatizer for the run, as `seed` keeps one, or None where the build reads the
    language with its own model."""
    from ..annotate import lemma, model_lemma

    if model_lemma.reads("arc"):
        return None
    return lemma.for_source("sefaria:arc:Berakhot 2a")


def remove(tractate: str, amud: str) -> None:
    """Take an amud out of the corpus (for a test, or a cut gone wrong)."""
    shutil.rmtree(amud_dir(tractate, amud), ignore_errors=True)


# -- what the server reads ------------------------------------------------------------------

_lock = threading.Lock()
_cached: tuple[tuple[Path, int, int], dict[str, Any], set[tuple[str, str]]] | None = None


def _fresh() -> tuple[dict[str, Any], set[tuple[str, str]]]:
    """The index and the amudim it lists, re-read when the file changes under a running
    server, as the parasha's is (`parasha.build._fresh`). Empty where there is none, or
    it cannot be read: a half-written index leaves the corpus absent, not the server."""
    global _cached
    path = index_path()
    try:
        stat = path.stat()
    except OSError:
        return {}, set()
    stamp = (path, stat.st_mtime_ns, stat.st_size)
    with _lock:
        if _cached is not None and _cached[0] == stamp:
            return _cached[1], _cached[2]
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}, set()
        if not isinstance(loaded, dict):
            return {}, set()
        listed = {
            (str(one.get("slug")), str(one.get("amud"))) for one in loaded.get("amudim") or []
        }
        _cached = (stamp, loaded, listed)
        return loaded, listed


def load() -> dict[str, Any]:
    return _fresh()[0]


def built(tractate: str, amud: str) -> Path | None:
    """The reader of an amud the index lists, or None."""
    if (slug(tractate), amud) not in _fresh()[1]:
        return None
    target = reader_file(tractate, amud)
    return target if target.is_file() else None


# -- today's daf script and stylesheet, into amudim already built -------------------------


def fresh_layout(page: str) -> str:
    """An amud's reader with today's `daf.js` and `daf.css` in it, and today's `reader.js`
    and `reader-rest.js` (`READER_SCRIPTS`), in place of the ones it was built with; the
    page as it was where it carries no daf layout, or carries today's.

    A reader carries its scripts and stylesheets inline, so a change to how the daf is
    laid out reaches an amud only when it is written again, and a whole cut is a minute
    an amud, the Bavli over four days (2026-12-03, the columns drawn over each other).
    Each stands straight after daf-renderer's own file, which does not change, so it is
    found by place: the script the one after the renderer's, the stylesheet the rest of
    the `<style>` the renderer's opens.
    """
    from ..render.builder import _asset

    renderer_js = str(_asset("vendor/daf-renderer/daf-renderer.min.js"))
    renderer_css = str(_asset("vendor/daf-renderer/daf-renderer.css"))
    opening = f"<script>{renderer_js}</script><script>"
    at = page.find(opening)
    if at < 0:
        return page
    start = at + len(opening)
    end = page.find("</script>", start)
    sheet = page.find(renderer_css)
    if end < 0 or sheet < 0:
        return page
    sheet_start = sheet + len(renderer_css)
    sheet_end = page.find("</style>", sheet_start)
    if sheet_end < 0 or sheet_end > start:
        return page
    laid = (
        page[:sheet_start]
        + str(_asset("daf.css"))
        + page[sheet_end:start]
        + str(_asset("daf.js"))
        + page[end:]
    )
    for name, opens in READER_SCRIPTS:
        laid = _script_swapped(laid, opens, str(_asset(name)))
    return laid


#: The reader's own scripts an amud carries inline, by how each opens. Marking a word
#: in the margins and the Mishnah was fixed in `reader.js` (David, 2026-12-03, "marking
#: is not working on the rashi or tosefot"), and the arrows' walk into the margins rides
#: in `reader-rest.js`, so relay carries today's of both as well as the layout's.
READER_SCRIPTS: tuple[tuple[str, str], ...] = (
    ("reader.js", "var targumReader = function () {"),
    ("reader-rest.js", "window.targumReaderRest = function (R) {"),
)


def _script_swapped(page: str, opens: str, script: str) -> str:
    """The page with the inline script that opens `opens` replaced by `script`; the page
    as it was where it has no such script."""
    at = page.find("<script>" + opens)
    if at < 0:
        return page
    start = at + len("<script>")
    end = page.find("</script>", start)
    if end < 0:
        return page
    return page[:start] + script + page[end:]


@dataclass
class Relaid:
    amudim: int = 0
    changed: int = 0


def relay(
    *, tractate: str = "", first: str = "", last: str = "", notify: Callable[[str], None] = print
) -> Relaid:
    """Put today's daf layout into every amud already built (`fresh_layout`), where it
    stands. Nothing is fetched, read or annotated; an amud already current is left as
    it is, so the run is safe to stop and run again."""
    report = Relaid()
    corpus = tractates()
    places = sequence(corpus)
    held = stamps(places)
    wanted = chosen(places, tractate=tractate, first=first, last=last)
    for step, at in enumerate(wanted):
        if at not in held:
            continue
        place = places[at]
        reader = reader_file(place.tractate.name, place.amud)
        try:
            page = reader.read_text(encoding="utf-8")
        except OSError:
            continue
        report.amudim += 1
        laid = fresh_layout(page)
        if laid != page:
            write_atomic(reader, laid)
            report.changed += 1
        if (step + 1) % 500 == 0:
            notify(f"  {place.ref}  [{step + 1}/{len(wanted)}]")
    return report
