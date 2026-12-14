"""Lemmatize wordfreq's commonest Hebrew forms, once, for `build_rank_counts.py --hebrew`.

Hebrew has no lexicon the other languages' tables were built from, so each written form
is put through targum's own annotator — the one a build runs, so the lemmas are the ones
a reader's list is keyed by — and its lemma written down beside it. Out of context, one
form at a time: a frequency table asks which lemma a form usually is, not which it is in
one sentence, and a miss costs a form's share and nothing else.

Free and local (DICTA's weights on this machine); nothing is fetched or asked of a model.
Written after every chunk, so a run that stops resumes where it was:

    PYTHONPATH=$PWD/src HF_HUB_OFFLINE=1 .venv/bin/python scripts/lemmatize_hebrew_forms.py \
        --out /path/to/hebrew_forms.json

The output is an intermediate on the laptop, never shipped: it holds words.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from wordfreq import top_n_list

#: How many of wordfreq's Hebrew forms are read: 94% of its running words.
FORMS = 60_000
#: Forms annotated at a time, and written after.
CHUNK = 1_000


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--forms", type=int, default=FORMS)
    args = parser.parse_args()

    from targum.annotate import Annotator
    from targum.models import Segment, SegmentedDocument

    done: dict[str, list[str | int]] = {}
    if args.out.is_file():
        done = json.loads(args.out.read_text(encoding="utf-8"))
    forms = [form for form in top_n_list("he", args.forms) if form not in done]
    annotator = Annotator()
    for start in range(0, len(forms), CHUNK):
        chunk = forms[start : start + CHUNK]
        document = SegmentedDocument(
            document_hash="hebrew-forms",
            language="he",
            segmenter="one-form-a-line",
            segments=[
                Segment(id=f"f{n}", block_id="b", block_index=0, index=n, text=form)
                for n, form in enumerate(chunk)
            ],
        )
        annotation = annotator.annotate(document)
        for n, form in enumerate(chunk):
            tokens = [t for t in annotation.tokens.get(f"f{n}", []) if t.surface.strip()]
            if len(tokens) != 1:
                # Split into more than one word, or into none: not a single vocabulary
                # item, so it is left out rather than shared out by guesswork.
                done[form] = ["", 0]
                continue
            token = tokens[0]
            vocabulary = token.band != 0 and not token.entity and token.pos not in {"PROPN", "NUM"}
            done[form] = [token.lemma if vocabulary else "", token.band]
        part = args.out.with_suffix(".part")
        part.write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
        os.replace(part, args.out)
        print(f"{len(done):,} forms", flush=True)


if __name__ == "__main__":
    main()
