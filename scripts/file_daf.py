"""File the daf: Berakhot from 2a, with Rashi, Tosafot and Steinsaltz beside it
(targum-internal#775, phase 1).

One catalogue row an amud range, read by the reader as the daf (`builder.is_daf`): the
William Davidson Edition's vocalized Gemara, CC-BY-NC, with its English and Rabbi
Steinsaltz's Hebrew explanation beside each line, and Rashi and Tosafot as Vilna printed
them, public domain. Every side is published and pairs by the Gemara's own segments, so
a row costs nothing to build, and its meanings are the edition's own (`annotate.
talmud_meanings`): nothing is bought.

The catalogue is private, so this runs on the machine that holds it. It prints what it
would do unless given `--write`, and running it twice changes nothing.

    PYTHONPATH=src python scripts/file_daf.py
    PYTHONPATH=src python scripts/file_daf.py --write
"""

from __future__ import annotations

import argparse
import json
from typing import Any

SET = "daf-berakhot"

#: The amud ranges filed, in reading order. Phase 1 is the first daf.
RANGES: tuple[tuple[str, str, str], ...] = (("Berakhot 2a-2b", "ברכות ב.–ב:", "Berakhot 2"),)

EDITION = {
    "licence": "CC-BY-NC",
    "credit": "William Davidson Edition, Koren Noé Talmud, via Sefaria",
    "licence_url": "https://creativecommons.org/licenses/by-nc/4.0/",
}

ENGLISH_SIDE = {
    "name": "William Davidson Edition - English",
    "note": "Rabbi Adin Even-Israel Steinsaltz's English: the Aramaic word for word, with "
    "his explanation around it.",
    "notes": {
        "ru": "Английский перевод рабби Адина Эвен-Исраэля Штайнзальца: арамейский текст "
        "слово в слово, с его пояснениями вокруг."
    },
    "publisher": "Koren Publishers, via Sefaria",
    "licence": "CC-BY-NC",
}

STEINSALTZ = {
    "name": "William Davidson Edition - Hebrew",
    "note": "Rabbi Steinsaltz's explanation in Hebrew, line by line.",
    "notes": {"ru": "Пояснение рабби Штайнзальца на иврите, строка за строкой."},
    "publisher": "Koren Publishers, via Sefaria",
    "licence": "CC-BY-NC",
    "licence_url": "https://creativecommons.org/licenses/by-nc/4.0/",
}

VILNA = {
    "publisher": "Vilna Edition, via Sefaria",
    "licence": "Public Domain",
}


def row(ref: str, title: str, english: str) -> dict[str, Any]:
    """A catalogue row for one amud range."""
    slug = ref.lower().replace(" ", "-")
    return {
        "id": f"daf-{slug}",
        "title": title,
        "english": english,
        "author": "תלמוד בבלי",
        "language": "arc",
        "source": f"sefaria:arc:{ref}",
        "blurb": "The daf as Vilna printed it: the Gemara, with Rashi and Tosafot beside it "
        "and Steinsaltz on each line. Every word is a card.",
        "blurbs": {
            "ru": "Лист Талмуда, как его напечатали в Вильне: Гемара, рядом Раши и Тосафот, "
            "а к каждой строке пояснение Штайнзальца. Каждое слово открывает карточку."
        },
        "named": {"ru": english.replace("Berakhot", "Брахот")},
        "tags": ["judaica"],
        "kind": "prose",
        "register": "",
        "translations": [
            {**ENGLISH_SIDE, "source": f"sefaria:en:{ref}"},
            {**STEINSALTZ, "source": f"sefaria:Steinsaltz on {ref}"},
            {
                **VILNA,
                "name": f"Rashi on {ref}",
                "source": f"sefaria:Rashi on {ref}",
                "note": "Rashi, beside the line he explains.",
                "notes": {"ru": "Раши рядом со строкой, которую он объясняет."},
            },
            {
                **VILNA,
                "name": f"Tosafot on {ref}",
                "source": f"sefaria:Tosafot on {ref}",
                "note": "Tosafot, beside the line they discuss.",
                "notes": {"ru": "Тосафот рядом со строкой, которую они обсуждают."},
            },
        ],
        **EDITION,
    }


def collection() -> dict[str, Any]:
    """The daf in order, behind the Aramaic door."""
    return {
        "id": SET,
        "title": "מסכת ברכות",
        "english": "The daf: Berakhot",
        "blurb": "Berakhot from its first page, as Vilna printed it, with Steinsaltz on "
        "every line.",
        "named": {"ru": "Лист Талмуда: Брахот"},
        "blurbs": {
            "ru": "Брахот с первого листа, как его напечатали в Вильне, с пояснением "
            "Штайнзальца к каждой строке."
        },
        "members": [row(*one)["id"] for one in RANGES],
        "ordered": True,
        "door": "targum",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--write", action="store_true", help="merge into the catalogue")
    args = parser.parse_args()

    from targum import catalogue as catalogue_module
    from targum.paths import write_atomic
    from targum.promote import merge_into_catalogue

    path = catalogue_module.catalogue_path()
    if path is None:
        raise SystemExit("No catalogue: set TARGUM_CATALOGUE or put one at ~/.targum.")
    rows = [row(*one) for one in RANGES]
    print(f"{len(rows)} rows and the {SET!r} set")
    for one in rows:
        print(f"  {one['id']}  {one['source']}")
    if not args.write:
        print("Nothing written. Add --write to merge into", path)
        return
    for one in rows:
        merge_into_catalogue(one)
    loaded = json.loads(path.read_text(encoding="utf-8"))
    groups = list(loaded.get("collections") or [])
    group = collection()
    at = next((n for n, g in enumerate(groups) if g.get("id") == group["id"]), None)
    if at is None:
        groups.append(group)
    else:
        groups[at] = {**groups[at], **group}
    loaded["collections"] = groups
    write_atomic(path, json.dumps(loaded, ensure_ascii=False, indent=2) + "\n")
    print(f"Merged {len(rows)} rows and the set into {path}.")


if __name__ == "__main__":
    main()
