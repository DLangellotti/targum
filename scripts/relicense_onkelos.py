"""Relabel Onkelos in the catalogue as Torat Emet's, CC BY-NC (targum-internal#759).

Sefaria's export of 2026-12-01 renamed the Onkelos the shelf was built from, then titled
`Onkelos Genesis` and so on and labelled public domain, to `Torat Emet`, credited
toratemetfreeware.com, under CC-BY-NC (#758). The text did not change, so nothing is
rebuilt: only what the catalogue says about it.

Two places carry Onkelos, both matched by `ONKELOS` on their `source`:

- a **row** of its own (the five books on the Aramaic shelf), whose licence, credit and
  licence address change;
- a **translation entry** on a Hebrew row (the Onkelos column beside the Torah books, the
  7-day starter and the portions), whose licence and publisher change.

Dry unless `--write`. Before writing, the catalogue is copied beside itself as
`catalogue.YYYY-MM-DD-before-relicense-onkelos.json` (`-2`, `-3`, … if that exists). A
second run changes nothing.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from datetime import date
from pathlib import Path
from typing import Any

ONKELOS = re.compile(r"^sefaria:arc:(Genesis|Exodus|Leviticus|Numbers|Deuteronomy)\b")
LICENCE = "CC-BY-NC"
LICENCE_URL = "https://creativecommons.org/licenses/by-nc/4.0/"
CREDIT = "Targum Onkelos, Torat Emet, via Sefaria"
PUBLISHER = "Torat Emet, via Sefaria"


def relicense(catalogue: dict[str, Any]) -> tuple[int, int]:
    """Relabel in place; return how many rows and translation entries changed."""
    rows = translations = 0
    for entry in catalogue.get("entries") or []:
        if ONKELOS.match(str(entry.get("source") or "")):
            wanted = {"licence": LICENCE, "credit": CREDIT, "licence_url": LICENCE_URL}
            if any(entry.get(key) != value for key, value in wanted.items()):
                entry.update(wanted)
                rows += 1
        for side in entry.get("translations") or []:
            if not ONKELOS.match(str(side.get("source") or "")):
                continue
            wanted = {"licence": LICENCE, "publisher": PUBLISHER}
            if any(side.get(key) != value for key, value in wanted.items()):
                side.update(wanted)
                translations += 1
    return rows, translations


def backup_path(path: Path, today: date) -> Path:
    """The first free name for today's copy, beside the catalogue."""
    stem = f"{path.stem}.{today.isoformat()}-before-relicense-onkelos"
    candidate = path.with_name(f"{stem}{path.suffix}")
    number = 2
    while candidate.exists():
        candidate = path.with_name(f"{stem}-{number}{path.suffix}")
        number += 1
    return candidate


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--write", action="store_true", help="write the catalogue")
    parser.add_argument("--catalogue", type=Path, help="default: the catalogue targum reads")
    args = parser.parse_args()

    path = args.catalogue
    if path is None:
        from targum import catalogue as catalogue_module

        path = catalogue_module.catalogue_path()
    if path is None:
        raise SystemExit("No catalogue: set TARGUM_CATALOGUE or put one at ~/.targum.")
    loaded = json.loads(path.read_text(encoding="utf-8"))
    rows, translations = relicense(loaded)
    print(f"rows: {rows}, translations: {translations}")
    if not args.write:
        print("Nothing written. Add --write to change", path)
        return
    if not rows and not translations:
        return
    copy = backup_path(path, date.today())
    shutil.copy2(path, copy)
    from targum.paths import write_atomic

    write_atomic(path, json.dumps(loaded, ensure_ascii=False, indent=2) + "\n")
    print(f"Written to {path}; the old one is {copy}")


if __name__ == "__main__":
    main()
