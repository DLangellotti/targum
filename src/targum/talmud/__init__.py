"""The Bavli as a corpus: every amud cut once on the laptop, shipped as files, and read at
`/daf/<Tractate>/<amud>` (David, 2026-12-02).

Shaped as the Torah portions are (`targum.parasha`), and for the same reason: the text is
fixed and finite, so nothing here generates anything. The Gemara, its English, Rabbi
Steinsaltz's Hebrew, Rashi and Tosafot are published editions; the words are read by the
local annotator; no model is asked anything.

* `shas` is the order of the tractates, their amudim, and the Daf Yomi arithmetic.
* `hebrew` says which segments of the Gemara are Hebrew: the Mishnah, and a baraita
  where the rule is sure.
* `build` cuts the corpus and writes its index, and `serve` reads that index.
"""
