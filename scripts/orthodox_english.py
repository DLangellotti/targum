"""Put Orthodox English beside the Jewish texts on the shelf (targum-internal#774).

David, 2026-12-01: only Orthodox Jewish sources. Each English this replaces is named in
`REPLACED`; for each row that reads one, the English the row now gets is whatever
`sefaria.version_for` pins for that reference, so this file decides nothing the fetcher
does not already say:

* JPS 1917 → the Koren Jerusalem Bible (CC-BY-NC), on twenty books and the Jonah stories;
* Kulp's Mishnah Yomit → the William Davidson Edition, Silverstein's Mishna with Bartenura
  or Sola and Raphall, tractate by tractate (`sefaria.MISHNAH_ENGLISH`), and no English
  for the twenty-two tractates none of them fits;
* Meszler and the Community Translation of the Mishneh Torah → Touger (CC-BY-NC);
* Etheridge (Targum Jonathan on the Torah) and Pauli (Targum Jonathan on Isaiah), neither
  of them Jewish → no English.

The catalogue is private data, so this runs on the machine that holds it. It prints every
change row by row and writes only with `--write`. `merge_into_catalogue` cannot take a
translation away (it keeps a row's values where the new ones are empty), so the file is
rewritten here, atomically, the way the filers write their collections.

    PYTHONPATH=src python scripts/orthodox_english.py
    PYTHONPATH=src python scripts/orthodox_english.py --write
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from targum.errors import TargumError
from targum.ingest.fetch import sefaria

#: The English that comes off, by the name a catalogue row gives it.
REPLACED = frozenset(
    {
        "The Holy Scriptures: A New Translation (JPS 1917)",
        "Mishnah Yomit by Dr. Joshua Kulp",
        "J. W. Etheridge, The Targum of Jonathan ben Uzziel, London, 1862",
        "The Chaldee Paraphrase on the Prophet Isaiah, London, 1871",
        "Gifts for the Poor, Trans. by Joseph B. Meszler, Williamsburg, Virginia, 2003",
    }
)

#: The Community Translation comes off only where it stood beside the Mishneh Torah: beside
#: Targum Jonathan on Jonah it is the one complete English and stays.
COMMUNITY = "Sefaria Community Translation"

#: How each English that goes on is named on the row: (publisher, licence, note, Russian
#: note). The Russian notes are drafts until ling-ru has read them.
EDITIONS: dict[str, tuple[str, str, str, str]] = {
    sefaria.KOREN: (
        "Koren Publishers Jerusalem, via Sefaria",
        "CC-BY-NC",
        "Harold Fisch's translation for Koren, an Orthodox publisher in Jerusalem.",
        "Перевод Гарольда Фиша для «Корен», ортодоксального издательства в Иерусалиме.",
    ),
    "William Davidson Edition - English": (
        "Koren Publishers, via Sefaria",
        "CC-BY-NC",
        "Rabbi Adin Even-Israel Steinsaltz's English: the Mishnah word for word, with his "
        "explanation around it.",
        "Английский перевод рабби Адина Эвен-Исраэля Штайнзальца: текст Мишны слово в "
        "слово, с его пояснениями вокруг.",
    ),
    "The Mishna with Obadiah Bartenura by Rabbi Shraga Silverstein": (
        "Rabbi Shraga Silverstein",
        "CC-BY",
        "Translated with Bartenura's commentary, which stands in brackets in the English.",
        "Переведено вместе с комментарием Бартануры, который стоит в английском тексте в "
        "квадратных скобках.",
    ),
    "Eighteen Treatises from the Mishna": (
        "D. A. de Sola and M. J. Raphall, London, 1843",
        "Public Domain",
        "Translated in London in 1843 by David Aaron de Sola and Morris Raphall, in the "
        "English of its time.",
        "Перевод Давида Аарона де Солы и Морриса Рафалла, Лондон, 1843 год, на английском "
        "того времени.",
    ),
    sefaria.TOUGER: (
        "Moznaim Publishing, via Sefaria",
        "CC-BY-NC",
        "Rabbi Eliyahu Touger's translation, with his notes beside the lines.",
        "Перевод рабби Элияху Тугера, с его примечаниями рядом со строками.",
    ),
}


def replaced(translation: dict[str, Any]) -> bool:
    name = str(translation.get("name") or "")
    source = str(translation.get("source") or "")
    if name in REPLACED:
        return True
    return name == COMMUNITY and source.startswith("sefaria:en:Mishneh Torah")


def orthodox(translation: dict[str, Any], row_id: str = "") -> dict[str, Any] | None:
    """The English this one becomes, or None where none may be served.

    Where the fetcher pins an English `EDITIONS` does not name, the row is printed and
    this one handed back as it is: a row is not left with no English because this file
    is behind the fetcher, and the run goes on to the rest."""
    source = str(translation.get("source") or "")
    if not source.startswith("sefaria:en:"):
        return None
    try:
        version = sefaria.version_for("en", source.removeprefix("sefaria:en:"))
    except TargumError:
        return None
    edition = EDITIONS.get(version)
    if edition is None:
        print(f"  {row_id or source}: {version!r} is not in EDITIONS; left as it was")
        return translation
    publisher, licence, note, note_ru = edition
    return {
        "name": version,
        "source": source,
        "note": note,
        "notes": {"ru": note_ru},
        "publisher": publisher,
        "licence": licence,
    }


def rewrite(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[tuple[str, str, str]]]:
    """Every row with the English it now reads, and each change as (id, from, to)."""
    out: list[dict[str, Any]] = []
    changes: list[tuple[str, str, str]] = []
    for row in rows:
        kept: list[dict[str, Any]] = []
        for translation in row.get("translations") or []:
            if not replaced(translation):
                kept.append(translation)
                continue
            becomes = orthodox(translation, str(row.get("id") or ""))
            if becomes is translation:
                kept.append(translation)
                continue
            changes.append(
                (
                    str(row.get("id")),
                    str(translation.get("name")),
                    becomes["name"] if becomes else "",
                )
            )
            if becomes is not None:
                kept.append(becomes)
        out.append({**row, "translations": kept} if "translations" in row else row)
    return out, changes


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--write", action="store_true", help="rewrite the catalogue")
    args = parser.parse_args()

    from targum import catalogue as catalogue_module
    from targum.paths import write_atomic

    path = catalogue_module.catalogue_path()
    if path is None:
        raise SystemExit("No catalogue: set TARGUM_CATALOGUE or put one at ~/.targum.")
    loaded = json.loads(path.read_text(encoding="utf-8"))
    rows, changes = rewrite(list(loaded.get("entries") or []))
    for entry_id, was, now in changes:
        print(f"  {entry_id}: {was} → {now or '(no English)'}")
    print(f"{len(changes)} translations on {len({c[0] for c in changes})} rows")
    if not args.write:
        print("Nothing written. Add --write to rewrite", path)
        return
    loaded["entries"] = rows
    write_atomic(path, json.dumps(loaded, ensure_ascii=False, indent=2) + "\n")
    print(f"Rewrote {path}.")


if __name__ == "__main__":
    main()
