# Licensing

targum's own code is **AGPL-3.0-or-later**. Copyright © 2026 David Langellotti. That is
the whole of the licence on everything in this repository, and `LICENSE` is the text of
it. The licence is on the code and not on the name: `NOTICE` says that "targum" is the
project's name and that nothing here grants the right to call a derived product or
service by it.

This file exists because that sentence used not to be the whole story. targum runs on
other people's models, and two of them were licensed for non-commercial use only. The
AGPL promises you may use this software for any purpose including a commercial one, and
for two features that promise was not mine to make. Both are now resolved — the aligner
on 2026-09-02 and the Hebrew annotator the same day — and the history is kept below
rather than deleted, because a supply chain that was once encumbered is a thing anyone
building on targum is entitled to know about.

## The short version

- Install `targum` and use it for anything, commercial included.
- Run the Hebrew annotator and you are using **DICTA**, CC BY 4.0, which permits
  commercial use and asks to be named. targum names it at the foot of every reader whose
  words it read — and, since targum-internal#148, whose modern Hebrew it pointed.
- Nothing in targum is NonCommercial any more. Four things were: the forced aligner until
  2026-09-02; Stanza's Hebrew models until later the same day, except for the sentence
  splitter, which ran on them until 2026-09-03; and Stanza's models for every other
  language, which this document said were clean and were not, until 2026-09-13 — see
  "Stanza's other languages" below.
- A model trained on NonCommercial **or ShareAlike** data is not used (2026-09-13).
- **Except for Russian** (2026-09-27): a Russian model may be used whatever it was trained
  on, provided its own licence permits commercial use. Hebrew and every other language
  keep the rule. See "Russian" below.
- **The Hebrew annotator does not meet that rule, and has not since it arrived.**
  `dictabert-joint`'s weights are CC BY 4.0, but DICTA's own paper says it was trained
  on UD_Hebrew-HTB, CC BY-NC-SA 4.0 — the treebank Stanza was dropped for. Found
  2026-09-27; DICTA and IAHLT asked, awaiting answer — see "DICTA's annotator" below. "Nothing in targum
  is NonCommercial" is true of every licence targum was handed, and not of what one of
  those models was trained on.

## Direct dependencies

| Package | Licence | Notes |
| --- | --- | --- |
| typer | MIT | |
| rich | MIT | |
| pydantic | MIT | |
| jinja2 | BSD-3-Clause | |
| httpx | BSD-3-Clause | |
| beautifulsoup4 | MIT | |
| trafilatura | Apache-2.0 | |
| anthropic | MIT | client only; the API behind it is a paid service |
| nakdimon | MIT | Copyright 2022 Elazar Gershuni; the weights ship in the wheel under the same licence — see below |
| tokenizers, huggingface_hub | Apache-2.0 | load the menaked's and LaBSE's tokenizers and fetch their weights |
| **stanza** | Apache-2.0 (code) | installed, and loads one model: Russian's lemmatizer, with the `russian` extra — see below |
| transformers | Apache-2.0 | loads the DICTA weights |

### Optional extras

| Extra | Package | Licence | Notes |
| --- | --- | --- | --- |
| `align` | — | | empty since 2026-09-18: LaBSE is read with transformers |
| `speech-align` | torchaudio, transformers | BSD-2, Apache-2.0 | the acoustic model is Apache-2.0 too |
| `covers` | pillow | MIT-CMU | |
| `bring` | pillow, pillow-heif, pypdf | MIT-CMU, BSD-3 | a picture or a PDF through the `+` |
| `bring` | **pymupdf** | **AGPL-3.0** | a scanned PDF's pages as pictures — see below |
| `difficulty` | wordfreq | Apache-2.0 | the code; its data files are CC BY-SA 4.0 — see below |
| `phonetics` | phonikud | CC BY 4.0 | permissive, attribution required |
| `russian` | spacy, ru_core_news_lg | MIT, MIT | the model trained on Nerus and Navec, both MIT — see "Russian" below |
| `russian` | pymorphy3, pymorphy3-dicts-ru | MIT (code) | the dictionary is OpenCorpora, CC BY-SA 3.0 — see "Russian" below |
| `print` | weasyprint, pydyf, tinycss2, cssselect2, tinyhtml5 | BSD-3, BSD-3, BSD-3, BSD-3, MIT | `targum export pdf`; needs Pango on the machine |
| `print` | pyphen | GPL-2.0+ / LGPL-2.1+ / MPL-1.1, at our choice | hyphenation; taken under the LGPL, which AGPL-3.0 can carry |
| `browser` | playwright | Apache-2.0 | test-only |

`torch` arrives transitively with stanza; its metadata reports
Apache-2.0 for the package and bundles third-party components under their own terms.

## Nothing NonCommercial is left

Of the licences on what targum runs, that is true. Of what one of those models was
trained on, it is not: see "DICTA's annotator" below (2026-09-27).

### Stanza's Hebrew models, which used to be here — resolved 2026-09-02

Stanza itself is Apache-2.0. Its Hebrew models are trained on
[UD_Hebrew-HTB](https://universaldependencies.org/treebanks/he_htb/index.html), which is
CC BY-NC-SA 4.0 and drawn from Ha'aretz — and the Hebrew annotator is what produces the
dictionary forms that targum's whole one-vocabulary-across-biblical-and-modern idea rests
on. It was in the default install rather than an extra.

Whether a NonCommercial term on training data reaches the trained model, and then reaches
that model's output, is genuinely unsettled, and much of the industry proceeds as though
it does not. targum does not rely on that assumption being correct, which is why the
model was replaced rather than reasoned around.

Hebrew is now read by **[DICTA](https://huggingface.co/dicta-il/dictabert-joint)**,
CC BY 4.0. Stanza stays installed and keeps every other language it served; it is simply
never handed a Hebrew word. Annotations made before the swap carry Stanza's name and are
read again — free, because annotating runs on the machine.

**The middle sentence of that paragraph was wrong too, and for longer.** "Keeps every other
language it served" assumed that only Hebrew's treebank was encumbered. Nobody checked.
See the next section.

**That sentence was not true on the day it was written.** The swap moved every Hebrew
word off Stanza and left every Hebrew sentence boundary on it: DICTA takes a sentence at
a time and publishes no splitter, so each sentence it was handed had been cut by Stanza's
Hebrew tokenizer, trained on the same treebank (targum-internal#146). Since 2026-09-03
Hebrew sentences are drawn by rule in `segment/hebrew.py`, and Stanza refuses a Hebrew
text outright rather than being trusted not to receive one; a test pins both, and the
default annotator was closed the same day, since four callers — the gloss command and three
that measure — still built it with Stanza alone. No Hebrew text now passes through a Stanza pipeline at any stage —
segmentation, annotation or difficulty — and the credit at the foot of a reader that
names DICTA is, from that date, the whole truth.

Measured before the switch, on the 47 readers' stored segmentation: the rules and Stanza
differ at 2,768 boundary positions against the 18,490 Stanza drew (15.0%, an upper bound
since a boundary that shifts counts twice), and nearly all of the difference is
exclamation marks, which Stanza's Hebrew tokenizer had never once split on. The same
day's review found the lemmatizer routing on the raw language tag, so a text tagged
`he-IL` or `iw` had been reaching Stanza's Hebrew models since the swap; it routes by
code now, and Stanza's lemmatizer refuses Hebrew the way its segmenter does. Texts already on a shelf keep the
segmentation they were translated under — the pipeline reuses it by document hash — so
the switch bought no translation again. A forced rebuild of everything would re-buy 2,227
translated segments, about $5.77, and re-annotate and re-time every one of them, which is
the actual reason nothing forces one.

### Stanza's other languages — resolved 2026-09-13

Every Stanza model is trained on a Universal Dependencies treebank, and each treebank has
a licence of its own. Checked against the treebank pages on 2026-09-13, for the default
package of every language targum could reach:

| Language | Stanza default | Trained on | Worst licence |
| --- | --- | --- | --- |
| English | `combined` | EWT, GUM, GUMReddit, PUD | GUM: **CC BY-NC-SA 4.0** |
| Russian | `syntagrus` | SynTagRus | **CC BY-NC-SA 4.0** |
| Italian | `combined` | ISDT, VIT, PoSTWITA, TWITTIRO | ISDT, VIT: **CC BY-NC-SA 3.0** |
| Arabic | `padt` | PADT | **CC BY-NC-SA 3.0** |
| Latin | `ittb` | ITTB | **CC BY-NC-SA 3.0** |
| French | `combined` | GSD, ParisStories, Rhapsodie, Sequoia | Sequoia LGPL-LR; the rest CC BY-SA 4.0 |
| Spanish | `combined` | AnCora, GSD | GSD CC BY-SA 4.0 |
| German | `combined` | GSD, with Wiktionary lemmas | CC BY-SA 4.0 |

The English row is the one that ran. A published translation is split into sentences
before it is lined up against the Hebrew, and every build of a Global Voices article or a
declaration split its English with that model — eleven alignments on the laptop's shelf.
One Russian reader was lemmatized with SynTagRus.

**The rule, stated so the next language meets it in writing:** a model is not used when
what it was trained on carries a NonCommercial term *or a ShareAlike one*. NonCommercial
for the reason Hebrew's section gives. ShareAlike because it is the one door the
evaluation data below is kept behind, for the same reason: a model tuned on it may carry
the term into what it makes, and what targum makes is the corpus. On that rule none of
the rows above passes; the only clean single treebanks are tiny (Italian MarkIT, CC BY
4.0, 38 thousand tokens) or Spanish AnCora alone.

So Stanza now reads nothing unless `segment/stanza_segmenter.AUDITED` names the language
and the exact build that was checked — never Stanza's default, which a release can point
at a different treebank. `AUDITED` is empty. The download, the tokenizer and the
lemmatizer all refuse an unlisted language before anything is imported or fetched, and
`hbo`, which walked past a check on the literal `he`, is refused with the rest. Sentences
in a script with capitals are drawn by rule in `segment/cased.py`, the Hebrew rules taught
case and a short abbreviation list per language; a script without capitals is left whole.
A language with no audited lemmatizer builds with its text and translation and no word
cards, as Yiddish always has. Before a language is added to `AUDITED`, its tokenizer's
pretrained vectors (`conll17`) and character language models are checked as well: they
are separate downloads with sources of their own.

What did not need doing again: no translation is bought, because a text on a shelf keeps
its stored segmentation. The eleven alignments are keyed on the segmenter now and line up
again for nothing, and the Russian reader keeps its annotation until it is rebuilt.

**What the swap cost, measured rather than asserted** (targum-internal#116, 47 readers):
the two agree on 75% of tokens, DICTA declines to lemmatize 3.7% of them where 1900s
orthography is out of its vocabulary, and the surface form is used there. DICTA tags no
binyan at all, so the binyan and the root derived from it were recovered from the lemma's
own spelling where that is unambiguous and left off where it is not — verb roots landed
at 26% of verbs against Stanza's 51%. Against that, DICTA keeps the personal pronouns
apart where Stanza's treebank collapsed אני, לי and בו onto one card, and its prefix
segmentation is what #110 was opened about.

**And what has been bought back since**, against a hand tagging rather than against
Stanza — see the treebanks below. The biblical half reads its binyan and root off the
Open Scriptures morphology, which had them all along: 97.9% and 99.9% of verbs, from
1.7% and 1.1%. On the modern half a per-word dictionary supplies the binyan for 96.7% of
verbs and the root for 99.1%, at 94.3% and 98.1% accuracy, where the spelling rules
answered for 8.9%. Neither depends on anything NonCommercial and neither moves a lemma.

### Russian, where what a model was trained on is not held against it — 2026-09-27

**For Russian, and only Russian, a model trained on NonCommercial or ShareAlike data may
be used.** David decided this on 2026-09-27: "in the case of Russian we should not worry
too much". It supersedes, for Russian alone, the rule of 2026-09-13 in the section above,
and with it the reading that a model trained on ShareAlike data counts as NonCommercial.
Hebrew keeps the rule in full, and David decided the same day to keep it so; every other
language keeps it too.

What the rule had cost Russian, so the trade is on the page: every Russian treebank is
NonCommercial or ShareAlike (SynTagRus CC BY-NC-SA 4.0; GSD, Taiga and Poetry CC BY-SA
4.0), so no Russian tagger passed, and Russian words have been read by the model one
sentence at a time and paid for (`annotate/model_lemma.py`). A rebuild buys nothing, so
the box cannot re-read a Russian text whose words were bought on the laptop, and four
shared Russian texts are frozen on the annotator that built them (targum-internal#310).

**What it does not cover**, so that the carve-out stays the size it was given:

- **A file whose own licence is NonCommercial.** That term is on the thing targum would
  run, not on what it learned from. So UDPipe 2's Russian models (the models themselves
  are CC BY-NC-SA), Omogre (CC BY-NC-SA), Zaliznyak's dictionary (CC BY-NC) and every
  tool that ships a copy of it, such as StressRNN's exception dictionary, stay out. So
  do the `conll17` word vectors, which LINDAT distributes under CC BY-NC-SA 4.0 and
  which every Stanza Russian tagger and parser loads (its lemmatizer and tokenizer do
  not). Any of these would be a further decision, not this one.
- **Training anything ourselves.** The SynTagRus dev set stays what the section on the
  Universal Dependencies dev sets says it is: evaluation only, on a developer's machine.
- **Content.** A Russian text, translation or recording still meets the content bar
  below, and a list derived from a ShareAlike source still goes out under that licence,
  as with wordfreq and OpenRussian.

A Russian tool taken under this carve-out is named at the foot of the readers it read,
as DICTA is, with its training data written here. A Stanza Russian build is still added
to `AUDITED` by name, after its downloads are checked against the first point above. And
RUAccent, which the silero section records as refused for having been trained on the
Russian National Corpus and Wikipedia, is no longer refused on that ground.

**Taken under it so far: Russian's words** (targum-internal#310, 2026-09-27). With the
`russian` extra installed, a Russian text's dictionary forms, parts of speech and grammar
are read on the machine (`annotate/russian.py`) instead of being bought from the model,
by three things, each checked against the first point above:

| What | Its own licence | Trained on, or made from |
| --- | --- | --- |
| spaCy's `ru_core_news_lg` 3.8.0 — tokens, parts of speech, grammar, the parse | MIT | Nerus (MIT; news text machine-annotated by Slovnet) and Navec's vectors (MIT) |
| Stanza's Russian lemmatizer, `syntagrus_nocharlm` — the dictionary form | Apache-2.0 | UD Russian-SynTagRus, CC BY-NC-SA 4.0 — what the carve-out covers |
| pymorphy3 — which cases a form can be in, a verb's aspect, a ё | MIT; its dictionary CC BY-SA 3.0 | OpenCorpora |

The Stanza build is the one `AUDITED` lists, and it is the lemmatizer alone: it loads no
character model and not the `conll17` vectors, which were checked by loading it from a
model folder holding nothing else. Russian's tokenizer is not listed, so Russian sentences
are still drawn by rule. spaCy's Russian models have no NonCommercial file in them. The
readers it read name all three at the foot, with OpenCorpora's licence linked, keyed to
the annotator that ran, as DICTA's credit is. The SynTagRus dev set it was scored against
stayed on the laptop, as below.

pymorphy3 also reads the Russian web finds (`finds/score.py`, targum-internal#629): the
dictionary form of a word on a news page the shelf's map never saw. It is looked up at
scoring time and nothing of the dictionary is written into the map, which holds only the
forms the shelf's own annotations gave. A find keeps lemma counts and no text. Nor is
any of it in this repository: the suite's frozen Russian sample
(`tests/fixtures/finds_calibration_ru.json.gz`) holds only the shelf map's own form →
lemma pairs and names, and is read through pymorphy3 again when the suite runs, so the
dictionary's readings and its names are never committed.

### pymorphy3's dictionary and Zaliznyak's — a claim read at its source (2026-11-11, open for David)

targum-internal#444. The gramdict project, which publishes Zaliznyak's *Grammatical
Dictionary* under CC BY-NC, says that anyone who earns money from OpenCorpora's dictionary
or from pymorphy2 needs a commercial licence from it. pymorphy3 reads every Russian text
on the machine (`annotate/russian.py`, `annotate/difficulty.py`, `finds/score.py`), so if
that claim holds, Russian's cases, aspects and ё rest on a NonCommercial source. The
2026-09-27 carve-out above does not settle it: the carve-out is about what a model was
trained on, and this is a file that targum reads at run time.

**What each source says, quoted.** The English in brackets is our translation.

- **pymorphy3** 2.0.6, `LICENSE.txt` in the wheel and
  [on GitHub](https://github.com/no-plagiarism/pymorphy3/blob/master/LICENSE.txt):
  "MIT License … Copyright (c) 2022". The pymorphy2 paper
  ([Korobov 2015](https://arxiv.org/abs/1503.07283)) says "it uses open source permissively
  licensed dictionary data" and "All the dictionaries and corpora pymorphy2 depends on are
  also available under permissive open-source licenses". That is the author's view and was
  written before gramdict's claim.
- **pymorphy3-dicts-ru** 2.4.417150.4580142, the package description
  ([PyPI](https://pypi.org/project/pymorphy3-dicts-ru/)): "License for Python code in this
  package is MIT. The data is licensed under Creative Commons Attribution-Share Alike
  <http://creativecommons.org/licenses/by-sa/3.0/>." The package's metadata field and
  classifier say "MIT license" only. Its `data/meta.json` records `"source":
  "opencorpora.org"`, `"source_revision": "417150"` and `"source_lexemes_count": 391778`.
  So the package is OpenCorpora's dictionary, compiled.
- **OpenCorpora**, the site. opencorpora.org served nginx's default page on 2026-11-11,
  and the Wayback Machine was offline, so this was read from the site's own source
  ([OpenCorpora/opencorpora](https://github.com/OpenCorpora/opencorpora), last commit
  2023-08-26, code GPL-2.0). The footer says "CC BY-SA 3.0" and links
  `creativecommons.org/licenses/by-sa/3.0/deed.ru` (`templates/footer.tpl`). Every editor
  agrees to "неотзывную публикацию всех вносимых мной изменений в соответствии с лицензией
  Creative Commons Attribution/Share-Alike 3.0" [irrevocable publication of all my changes
  under CC BY-SA 3.0] (`templates/login.tpl`). The FAQ answer on terms of use lives in the
  site's database, not the repository. pymorphy2's issue
  [#79](https://github.com/pymorphy2/pymorphy2/issues/79) (2016) cites it as CC BY-SA 3.0.
- **OpenCorpora on where its dictionary came from**, from its own papers in that
  repository. `doc/articles/2011_CorpusLing.tex`: "используется переработанная версия
  словаря проекта АОТ" [a reworked version of the AOT project's dictionary is used].
  `doc/articles/2011_Dialog.tex`: "Несмотря на то, что формат представления словаря
  изменился существенным образом, все имеющиеся в исходом словаре АОТ данные были в том
  или ином виде включены в словарь OpenCorpora." [Although the format changed
  substantially, all the data in the original AOT dictionary was included in OpenCorpora's
  dictionary in one form or another.] The papers do not name Zaliznyak, and they say
  nothing about AOT's right to license the data.
- **AOT**, on its dictionary ([aot.ru/docs/rusmorph.html](http://www.aot.ru/docs/rusmorph.html)):
  "Русский морфологический словарь Диалинг базируется на грамматическом словаре
  А.А.Зализняка[1987]." [Dialing's Russian morphological dictionary is based on
  A. A. Zaliznyak's grammatical dictionary (1987).] Its code and dictionaries are
  LGPL-2.1 ([sokirko74/aot](https://github.com/sokirko74/aot), `readme`: "This program is
  distributed under the Library GNU Public Licence").
- **gramdict**, [gramdict/zalizniak-2010](https://github.com/gramdict/zalizniak-2010),
  `LICENSE.txt`: "Attribution-NonCommercial 4.0 International". Its README: "Данные
  предоставлены правообладателем словаря Анной Андреевной Зализняк и опубликованы с ее
  согласия под лицензией CC BY-NC." [The data was provided by the dictionary's rights
  holder, Anna Andreevna Zaliznyak, and published with her consent under CC BY-NC.] And,
  added 2021-03-30 (commit `ef7a01f`): "Исключительные права на Словарь, включая файлы в
  каталоге dictionary и любое другое, полное или частичное, воспроизведение Словаря,
  принадлежат Анне Андреевне Зализняк." [The exclusive rights in the Dictionary, including
  the files in the dictionary folder and any other full or partial reproduction of it,
  belong to Anna Andreevna Zaliznyak.] Then: "Те, кто зарабатывает на Словаре, теперь
  получили официальный канал для лицензирования: напишите нам на human@gramdict.ru для
  получения коммерческой лицензии. Лицензия нужна, даже если вы используете производные
  Словаря, такие как словарь АОТ или словарь OpenCorpora, или программы на его основе,
  такие как pymorphy2 или mystem." [Those who earn money from the Dictionary now have an
  official channel: write to us for a commercial licence. A licence is needed even if you
  use derivatives of the Dictionary, such as the AOT dictionary or OpenCorpora's, or
  programs based on it, such as pymorphy2 or mystem.]

**What is established, and what is only asserted.**

- *Established, by each project's own words:* the chain runs Zaliznyak (1987) → AOT
  ("базируется на") → OpenCorpora ("переработанная версия", all of AOT's data kept) →
  pymorphy3-dicts-ru (`"source": "opencorpora.org"`). OpenCorpora's dictionary does
  descend from Zaliznyak's, through AOT.
- *Established:* every licence that any project in the chain puts on the file targum runs
  is permissive or copyleft. MIT on the code, CC BY-SA 3.0 on OpenCorpora's data, and
  LGPL-2.1 on AOT's. None of them is NonCommercial.
- *Established:* gramdict's CC BY-NC licence is on its own files of the 2010 sixth edition,
  digitised from proofs bought in 2017 and published in 2021. AOT worked from the 1987
  edition decades earlier. Whatever reaches OpenCorpora, the CC BY-NC grant on gramdict's
  files cannot, because OpenCorpora never had those files.
- *Asserted, not established:* that Zaliznyak's rights reach OpenCorpora's dictionary, so
  that a commercial user of pymorphy2 needs a licence. This is the rights holder's position,
  stated by a project that sells those licences. No court ruling, takedown or complaint
  against AOT, OpenCorpora or pymorphy was found, and OpenCorpora's papers never address
  it. Nor is it established that AOT had Zaliznyak's permission. Nothing found says
  either way.
- *Not knowable from the sources, and a question for counsel:* whether what survived into
  OpenCorpora is protected at all. The facts of Russian inflection are not anyone's work.
  What Zaliznyak authored is the selection of about 110,000 words and the system of
  indices that describes their paradigms. OpenCorpora keeps neither the indices nor the
  arrangement. It lists 391,778 lemmas, about three and a half times the Dictionary, as
  word forms with grammemes, reworked by its editors since 2009. On the other side, its
  own paper says all of AOT's data was kept, and its editors are adding "difficult form"
  marks "по Зализняку" [after Zaliznyak], as one of them wrote in
  [OpenCorpora#896](https://github.com/OpenCorpora/opencorpora/issues/896#issuecomment-699509417)
  in 2020. Under Russian law the author's exclusive right lasts for the author's life plus
  70 years (Civil Code art. 1281), and Zaliznyak died in 2017. The database maker's right
  lasts 15 years from creation or the last substantial update (art. 1335). Which of these
  reaches a word list derived through two intermediaries is for a lawyer.

**How targum touches it.** targum does not distribute the dictionary. It is installed from
PyPI into the box's environment by the `russian` extra, and it is not in this repository,
the wheel or any reader, and `test_finds.py` holds the suite's Russian sample to the
shelf's own pairs.
A reader shows one fact about one word: that a form can be genitive, that a verb is
perfective, where a ё goes. targum makes money from the service, not from the dictionary,
which gramdict's "зарабатывает на Словаре" [earns money from the Dictionary] may or may not
mean to cover. The exposure is a demand from the rights holder to licence or stop. It is
not a hidden NonCommercial term in a file we accepted.

**The risk as scout assesses it: low-to-moderate, and not a blocker for the beta.** It is
low because every licence on the file permits what targum does, the claim against
derivatives has never been tested, and what targum shows is a fact per word rather than
the Dictionary. It is not negligible, because the chain is real and documented, and the
rights holder's representative has put the claim in writing, naming pymorphy2. It is
DICTA's shape again: a file whose own licence is clean, with a lineage that is not.

**Proposed decision, for David (not taken):**

1. **Keep pymorphy3 as a lookup, under the CC BY-SA 3.0 its data is offered under,** with
   the posture OpenRussian has: attributed at the foot (as now), never trained on, and
   never shipped as a list. Record gramdict's claim here as asserted and not established,
   so that it is a decision and not a drift.
2. **Name the trigger to revisit:** a word from the rights holder or gramdict, Russian
   becoming a line of revenue that someone would notice, or counsel's read before Launch.
   Whichever comes first.
3. **Keep the way out ready, not taken.** Russian's morphology can go back to the model
   (`annotate/model_lemma.py`, paid per text, what Russian ran on before 2026-09-27).
   Aspect partners are targum's own (`annotate/aspect_partners.json`) and stress is
   OpenRussian's plus silero's, so neither depends on OpenCorpora. Replacing pymorphy3
   costs the case and ё checks and the finds' unseen forms. It costs no shipped data.
4. **Not proposed without David's word:** writing to gramdict for a commercial licence or a
   quote. That is an outward-facing act in targum's name. It would also tell a party that
   sells licences that targum is a commercial user of the Dictionary, which is the point
   in dispute.

The alternative, treating the claim as established and removing pymorphy3 now, follows the
Hebrew rule's caution. It costs Russian its local reading, and the box could no longer
rebuild Russian texts for free (targum-internal#310).

### DICTA's annotator — CC BY 4.0 weights, trained on the treebank Stanza was dropped for (asked, awaiting answer — 2026-09-27)

**The section on Stanza's Hebrew models says the NonCommercial model "was replaced
rather than reasoned around". It was replaced by a model trained on the same treebank.**
Nobody read DICTA's paper for its training data on 2026-09-02; the licence on the model
card was taken as the whole answer — the mistake this document records about Stanza's
other languages, made eleven days before that one was found. It surfaced while
building targum#456 and was checked against the primary sources on 2026-09-27.

**What the weights carry.** Every DICTA card involved says `license: cc-by-4.0` in its
front matter and "This work is licensed under a Creative Commons Attribution 4.0
International License" in its body: `dictabert-joint`, which is what runs
(`annotate/dicta.py`), and the single-task `-seg`, `-morph`, `-lex`, `-syntax` and
`-ner` beside it ([card](https://huggingface.co/dicta-il/dictabert-joint)). The joint
card has said so since its first README (2024-01-10). The paper releasing it agrees:
"We release our new parsing models to the NLP community on huggingface, under a CC BY
4.0 license." That grant is DICTA's to make for its own work, and nothing here doubts it.
One oddity, recorded rather than resolved: the earlier DictaBERT paper footnotes its
release with "Exact license can be found at https://creativecommons.org/licenses/by-sa/4.0/"
([arXiv 2308.16687v2](https://arxiv.org/abs/2308.16687)), while the base model's card has
said CC BY 4.0 since its first commit (2023-08-29). The card is the grant attached to the
files.

**What it was trained on.** The cards do not say. The paper the joint card cites does —
Shmidman, Shmidman, Koppel and Tsarfaty, "MRL Parsing Without Tears: The Case of Hebrew"
([arXiv 2403.06970](https://arxiv.org/abs/2403.06970)), §4.2:

> "We use the UD HTB Treebank (Sade et al., 2018), the NEMO dataset presented by Bareket
> and Tsarfaty (2021), and an additional UD corpus and NER corpus from the IAHLT."

and its footnote 12:

> "after we trained our model on our full corpus, we continued training for several
> additional epochs only on the UD Treebank and NEMO corpus."

The licences of those, read at the source on 2026-09-27:

| Corpus | Licence | Source |
| --- | --- | --- |
| UD_Hebrew-HTB | **CC BY-NC-SA 4.0** — "licensed under the Creative Commons License Attribution-NonCommercial-ShareAlike 4.0 International" | [LICENSE.txt](https://github.com/UniversalDependencies/UD_Hebrew-HTB/blob/master/LICENSE.txt) |
| NEMO | **no licence file**; its README calls it "Named Entity (NER) annotations of the Hebrew Treebank (Haaretz newspaper) corpus" — HTB's sentences, so HTB's terms on the text at least | [NEMO-Corpus](https://github.com/OnlpLab/NEMO-Corpus) |
| IAHLT's UD corpus, 35 thousand sentences | **not public.** IAHLT's open treebanks are 5,000 and 2,500 sentences and CC BY-SA 4.0; the 48,000-sentence treebank is a "member resource", and "the rest is accessible to fee-paying members only" | [IAHLT resources](https://github.com/IAHLT/iahlt.github.io/blob/main/index.md) |
| IAHLT's NER corpus | **Apache-2.0**, if it is the open release (27,140 paragraphs, 13 entity types, as the joint model's NER has) | [hebrew_named_entities_open_dataset](https://github.com/IAHLT/hebrew_named_entities_open_dataset) |

**Which head saw what.** The paper's Table 2 gives a size per head and no source; the
earlier paper names the sources for two of them, and the sizes match:

| Head | Table 2 | Sources, as far as the papers say | Worst term |
| --- | --- | --- | --- |
| morphology — part of speech, features, prefix functions, suffix | 40K sentences | "the UD Treebank … 5K tagged sentences in the train split, as well an additional 35K sentences from the IAHLT UD corpus" (2308.16687 §4.2) | **NC-SA** |
| dependency syntax | 40K sentences | the same 40K | **NC-SA** |
| prefix segmentation | 52K sentences, 1.2M words | "automatically derived from Dicta's in-house diacritized corpus, and subsequently reviewed and corrected by an expert human annotator … 52K sentences with a total of 1.2M words" (2308.16687 §4.1) | none named |
| lemma | 180K sentences, 5M words | not stated anywhere | unknown |
| named entities | 112K sentences | NEMO and IAHLT's NER corpus (§4.2; 13 classes, which is IAHLT's set) | **NC-SA**, through NEMO's text |

**And the last column does not separate the heads.** The five heads sit on one encoder
(`self.bert` in DICTA's `BertForJointParsing.py`), and footnote 12's final epochs, on
HTB and NEMO alone, updated that encoder. So the prefix split and the lemma — the two
heads whose own data names nothing encumbered — are computed from representations last
tuned on HTB. targum reads four of the five (`lex`, `morph`, `seg`, `ner_entities`); the
syntax head runs and is not read.

**Against the rule.** The rule is not only about what targum trains. It was written for
Stanza, a model targum ran and never trained: "a model is not used when what it was
trained on carries a NonCommercial term *or a ShareAlike one*". On the papers' own words
`dictabert-joint` fails it twice, since HTB is both. It is the same case as Stanza's
Hebrew models on 2026-09-02, with one difference in DICTA's favour — DICTA, the party who
did the training, chose to release the result under CC BY 4.0 — and one that is no
difference at all: the treebank's licence belongs to its authors, not to DICTA.

**What it does not say.** It does not say targum is infringing anything. Whether a
NonCommercial term on training data reaches the weights, and then their output, is the
unsettled question the Stanza section records, and DICTA plainly reads it as not
reaching. targum's position has been that it does not rely on that answer. That position
has not been kept for the Hebrew annotator, and this is where it says so.

**What it reaches, if the term travels.** Every lemma, part of speech, feature, prefix
split and entity mark on every modern and revival Hebrew reader built since 2026-09-02;
the word lists built from them; and the DICTA half of `annotate/tanakh.json`, a table of
lemma to frequency band that ships in the wheel — a table of facts, the reading given to
wordfreq's bands, but facts keyed on DICTA's lemmas. Scripture's annotation is the Open
Scriptures morphology and is untouched. So is the menaked, whose card says it "was trained
on a corpus of modern Hebrew texts manually diacritized by linguistic experts" and names
no third-party corpus. Both, and every DICTA option below, sit on DictaBERT's pretraining
text — HeDC4 and "news sites, blogs, tv and movie subtitles, novels, and more"
(2308.16687 §2.2) — which is the unlicensed-corpus caveat Nakdimon's section already
states, not a NonCommercial one.

**The alternatives, per head, checked 2026-09-27.** Replacing the annotator with a local model is
a rename, so the shelf is read again: about two hours on the box and no money
(CLAUDE.md). The two rows that ask the model cost money instead.

| Option | Heads | Trained on | Verdict under the rule |
| --- | --- | --- | --- |
| Stanza `he` | all | HTB (NC-SA), IAHLTwiki and IAHLTknesset (BY-SA); its `iahlt` NER package not checked | fails; why Stanza refuses Hebrew |
| Trankit | all | UD_Hebrew-HTB, its docs linking "by-nc-sa/4.0" | fails |
| UDPipe 2 | all | HTB or IAHLT; the models themselves are CC BY-NC-SA | fails |
| YAP | segmentation, morphology, syntax | Apache-2.0 code; "The data and lexicon the parser uses belong to MILA", production use to be checked with the Technion | fails until MILA says otherwise |
| HebPipe (IAHLT) | all | "trained jointly on UD Hebrew", and scored on HTB and IAHLTwiki | fails |
| HeSpaCy (IAHLT) | all, NER | IAHLT's member data, behind a key IAHLT issues | unknown; a question for IAHLT |
| spaCy | — | no trained Hebrew pipeline | nothing to use |
| `dictabert-morph` alone | morphology | HTB + IAHLT's 35K | fails, as joint |
| `dictabert-seg` alone | prefix segmentation | Dicta's own corrected corpus | passes on what the paper says |
| `dictabert-lex` alone | lemma | not stated | unknown; a question for DICTA |
| `iahlt/ner-baseline-dictabert-he` | NER | CC BY 4.0; IAHLT's Apache-2.0 open NER set | passes |
| Hspell's analyzer | every possible reading of a word, out of context | AGPL-3.0; a hand-built lexicon, no training data | passes; AGPL adds nothing (see PyMuPDF); needs something to choose among its readings |
| The model, per form (`dictionary.py`) | lemma, root, binyan | already bought per distinct form for verbs; ~50 tokens in and 80 out per form | as clean as any model call here; paid, and context-free |
| The model, per sentence (`model_lemma.py`) | lemma, part of speech, features | how French, Russian, Italian and Yiddish are read now | as above; paid per sentence, needs a quote before a rebuild |
| IAHLT's member treebank, licensed for commercial use | a clean head trained by targum on DictaBERT | 48,000 hand-tagged sentences | passes if IAHLT grants it; a membership fee and a training run |

No single free model covers the morphology and the lemma cleanly. Segmentation and NER
have clean replacements today; the morphology has none; the lemma's cleanest source is
the model, already asked for verbs, or a question to DICTA about `-lex`.

**Status: asked, awaiting answer (2026-09-27).** David decided that day that the rule
holds for Hebrew, and that DICTA is asked before anything is replaced. Two letters went
onto targum-internal#381, where the date each is sent and each answer are recorded:

- **to DICTA:** what `dictabert-lex` and the joint model's lemma head were trained on;
  whether a joint, morph or lex model trained without HTB and NEMO exists or could; and
  how DICTA reads HTB's NC-SA term against its CC BY 4.0 weights and their output used
  commercially;
- **to IAHLT:** the commercial terms, if any, for its member Hebrew treebank and for
  HeSpaCy.

Until they answer, `dictabert-joint` keeps reading, nothing is re-annotated, and nothing
is decided about which row above replaces which head. This is a known exposure being
asked about, not a narrowing of the rule: if the answers do not clear it, the heads are
replaced. The credit at the foot of a reader stays as it is, because it is true: DICTA
read those words, under CC BY 4.0.

### DICTA's menaked — CC BY 4.0, confirmed 2026-09-07

Modern Hebrew is pointed by
**[`dicta-il/dictabert-large-char-menaked`](https://huggingface.co/dicta-il/dictabert-large-char-menaked)**,
whose card carries `license: cc-by-4.0` in its front matter and the Creative Commons
Attribution 4.0 International text in its body. The weights are 1.2 GB, fetched from
Hugging Face by `targum models fetch menaked` (or `fetch he`, with the annotator's) into
the model directory, and never vendored: no copy of them is in this repository or in the
wheel, and a machine without them points with Nakdimon and says so. This is the local run
the card's licence permits; DICTA's hosted Nakdan is CC BY-NC-SA by its site terms and is
never called (`vocalize/dicta.py`).

Measured before it was let near a reader, against two held-out sets, on 2026-09-07
(`scripts/measure_pointing.py`, `evals/ledger.jsonl`, stage `vocalize`): on DICTA's own
Wikipedia test corpus — public domain per its README — 0.969 to Nakdimon's 0.960 on
vowels per letter and 0.890 to 0.854 on exact words; on pointed prose and poetry from
Project Ben-Yehuda, public domain, by twelve authors none of whom is in Nakdimon's
training set, 0.906 to 0.893 and 0.700 to 0.677. Its card says it is not for biblical,
rabbinic or premodern Hebrew, and the register gate in `vocalize.for_source` keeps those
shelves on Nakdimon; scripture and the pinned editions reach neither model.

The credit is at the foot of every reader whose pointing it made, beside the annotator's
and keyed the same way: to the vocalizer that actually ran, and only where it pointed a
word the edition had not. A reader pointed by Nakdimon, or by its edition, carries no
DICTA credit for its vowels.

### PyMuPDF — AGPL, chosen deliberately 2026-09-22

A PDF with no text layer has one way in: render its pages as pictures and let the model
read them (targum-internal#252). That needs a rasteriser, and the choice was a licence
question rather than a technical one. **PyMuPDF is AGPL-3.0**, and it was taken over
`pypdfium2` (Apache-2.0/BSD) and `pdf2image` (which wants poppler installed on the box).

**For targum this adds no obligation.** The project is AGPL-3.0-or-later already, which
is the strongest term in here, so a copyleft dependency asks for nothing the licence on
this repository does not already give.

**For somebody building on targum it is not nothing, and that is the honest part.** The
short version at the top of this file promises you may install targum and use it for
anything, commercial included — and that promise holds: the AGPL permits commercial use.
What PyMuPDF adds is that a derived work which links it and is offered over a network
must publish its source under the AGPL too. That was already true of targum's own code.
It becomes true of this extra as well, and it is the one place where *not installing an
extra* changes the terms rather than only the features: a box that never reads a scanned
PDF can leave `bring` out and never links it.

It is an extra and lazily imported, so nothing loads it until a reader presses to have a
scan read. Artifex also sells a commercial licence for anyone who needs one; targum does
not, for the reason above.

### Nakdimon's weights — MIT, confirmed 2026-09-02

The diacritizer's model is `nakdimon/data/Nakdimon.onnx`, 21 MB inside the `nakdimon`
wheel on PyPI, so every install of targum redistributes it and the box serves its output
commercially. The wheel carries one licence, MIT (Copyright 2022, Elazar Gershuni), the
PyPI classifier and the [repository](https://github.com/elazarg/nakdimon) say the same,
and the model file has no licence of its own and no model card. MIT grants use, copy,
distribution, sublicensing and sale, on the condition that the copyright and permission
notice travel with any copy. So the weights may be redistributed, and the notice above is
kept for that reason.

The training corpus is the caveat, the same shape as Stanza's and weaker.
[`elazarg/hebrew_diacritized`](https://github.com/elazarg/hebrew_diacritized) has no
licence at all, and the paper says why: its authors were "unaware of legally-obtainable
dotted modern corpora", so the modern portion is copyrighted prose — books, news, forums,
Wikipedia — dotted with Dicta's API and corrected by hand, and the pre-modern portion
comes from Project Ben-Yehuda, Mechon Mamre and the Short Story Project. No one in that
chain attached a NonCommercial term. Whether an unlicensed corpus reaches the weights is
the same unsettled question recorded under Stanza, and targum takes the same position: it
does not rely on the answer, and says so here.

### The forced aligner, which used to be here — resolved 2026-09-02

The `speech-align` extra installed
[ctc-forced-aligner](https://github.com/MahmoudAshraf97/ctc-forced-aligner), CC BY-NC 4.0,
on `MahmoudAshraf/mms-300m-1130-forced-aligner`, a model in Meta's MMS lineage and
NonCommercial as well. It was the only thing in targum that produced word-level timings
for a recording, so every timing targum held had been made by a NonCommercial tool.

It is gone. The algorithm was never the encumbered part: CTC forced alignment is
`torchaudio.functional.forced_align`, which is BSD-2. Only the acoustic model carried the
term, so only the acoustic model changed —
[`imvladikon/wav2vec2-large-xlsr-53-hebrew`](https://huggingface.co/imvladikon/wav2vec2-large-xlsr-53-hebrew),
Apache-2.0, fine-tuned from XLS-R (Apache-2.0) on Common Voice (CC0). Nothing in that
chain restricts use.

**The lockfile kept it three days longer than the code did.** `pyproject.toml` stopped
requiring `ctc-forced-aligner` on 2026-09-02, but `uv.lock` was not regenerated, so it
stayed pinned as a dependency of the `speech-align` extra — and `uv sync --extra
speech-align` went on installing a CC BY-NC package that nothing imported. The claim
above was true of the source and false of an install. Regenerated 2026-09-03; the lock
now resolves `torchaudio` and the six packages that came in behind the old aligner —
`nltk`, `uroman`, `torchcodec`, `unidecode`, `defusedxml` — are gone with it.

A licence audit that reads the manifest and not the lock will keep finding this class of
thing, since the lock is what a machine actually installs.

Measured against the spans the old aligner produced for the same reading, rather than
asserted: over 408 words of a Ben-Yehuda recording the two agree to a median of **20 ms**,
with 96% of word starts inside 100 ms — and the new one runs at 0.20 minutes per minute
of audio against the old one's 0.65. It also aligns Hebrew *as Hebrew*: MMS reached the
language by romanising it first, so every span was decided in a transliteration, where
this model's vocabulary is the Hebrew alphabet with its final forms.

Timings made before the swap carry the old aligner's name and are re-derived.

### What CC BY 4.0 asks of targum, and where it is given

DICTA's terms permit commercial use and require attribution. The naming is at the foot of
every reader whose words DICTA read — beside the credit for whoever read the audio, and
for the same reason: a credit in a file nobody opens is not a credit. It is keyed to the
annotator that actually ran, so a reader built before the swap does not claim a credit it
did not earn. The vowel points have their own line on the same terms, keyed to the
vocalizer that ran and shown only where it pointed something.

A second DICTA model was tried and not adopted. `dicta-il/dictabert-char-spacefix`
(licence field `cc-by-4.0` on its card, 2026-09-07) restores missing spaces, and
targum-internal#151 asked whether it could propose seams that `ingest/spacing.py`'s
rules cannot see. It was run once, locally, over the 1,667 unknown-and-splittable words
on the shelf: it passed the issue's bar on 96 and every one of them was a loanword, an
Aramaic form or a name rather than a glued pair (`scripts/measure_glue.py --spacefix`).
So it is not part of any install, no reader is built with it, and the credit at the foot
of a reader does not name it. The hosted DICTA tools, NonCommercial by their terms, were
not called.

The biblical half never needed a model at all: the Tanakh is looked up in the Open
Scriptures morphology, CC BY 4.0, hand-tagged.

This is the honest state of the supply chain.

### wordfreq's frequency tables — CC BY-SA 4.0, and an open decision (2026-09-13)

This table said wordfreq's data was "mixed". It is more precise than that, in wordfreq's
own words: the code is Apache-2.0, and "it includes data files that may be redistributed
under a Creative Commons Attribution-ShareAlike 4.0 license", built from Google Books
Ngrams, Wikipedia, the Leeds Internet Corpus, ParaCrawl, OpenSubtitles and the SUBTLEX
lists. Every difficulty band a reader sees, in Hebrew since the first build and in French,
Russian and Italian now, is a word's place in one of those tables.

What that does and does not reach, as this document reads it: a band is a fact about a
word (how common it is), computed at build time and never the table itself, so no
wordfreq file is redistributed by a reader. What would be a redistribution is shipping a
list derived from the tables, and the CEFR lemma lists planned for `annotate/cefr/` are
exactly that; they would go out under CC BY-SA 4.0 with wordfreq credited, which the
content rule below permits for a business. The ShareAlike rule decided on 2026-09-13 is
about **models trained on** ShareAlike data, and wordfreq is not a model. Whether the
same caution should reach a frequency table is not decided here, and is written down so
that it is decided rather than drifted into.

### OpenRussian's tables — CC BY-SA 4.0, looked up and never shipped (2026-09-14)

A Russian verb's card names its aspect partner, and a word whose stress moves across its
forms says where (targum-internal#259). Both come from
**[OpenRussian.org](https://en.openrussian.org)**'s dictionary tables
([`Badestrand/russian-dictionary`](https://github.com/Badestrand/russian-dictionary),
LICENSE: CC BY-SA 4.0), which were built from Wiktionary and corrected by the site's
users. They are pinned to one commit (`annotate/openrussian.COMMIT`) and fetched by
`targum models fetch openrussian` into the model directory. No copy is in this repository
or the wheel, and a test fails if a row of one ever is.

David decided on 2026-09-14 how they may be used: **as a lookup, attributed, never
trained on, and never shipped as a list of their own.** What reaches a reader is a fact
about one word, such as говори́ть being сказа́ть's partner or рука́ being ру́ку in the
accusative. That is the same reading this document gives wordfreq's bands above. A page
that shows one names and links OpenRussian and the licence at its foot. The ShareAlike rule
is about models trained on ShareAlike data, and nothing here is a model.

The dictionary's README says its data "is not void of flaws". So a spelling it files
twice (за́мок and замо́к, the two писать) gets no partner and no stress line.

### silero-stress — MIT, training data not disclosed (2026-09-14)

Russian stress marks are proposed by
**[silero-stress](https://github.com/snakers4/silero-stress)**. It is installed by the
`stress` extra, which the deploy includes. The wheel on PyPI carries its weights (38 MB)
and one licence, MIT (Silero Team), which grants use, copying and sale on condition that
the notice travels with any copy. So targum may redistribute it and serve its output
commercially, as with Nakdimon above.

The caveat is also Nakdimon's. Its README says it was trained on "~4M known words and word
forms and ~120M annotated sentences with homographs" and does not say where those came
from. Its authors wrote that the Russian National Corpus was not used
([Habr, 2025](https://habr.com/ru/articles/955130/)). On 2026-09-14 David accepted it on
those terms, and it is recorded here so the acceptance is a decision rather than a drift.
The alternatives were checked and refused: RUAccent was trained on the RNC and Wikipedia
(CC BY-SA), Omogre is CC BY-NC-SA, and every model built from Zaliznyak's dictionary
inherits its NonCommercial grant.

silero proposes, but no mark rests on it alone. `vocalize/stress.py` places a mark only
where OpenRussian's tables (above) allow the word a single stress and silero chose it.
Measured on 1,000 sentences stressed by hand in Wiktionary (`scripts/eval_stress.py`,
evaluation only), marks placed that way were right 99.8% of the time, against 98.5% for
silero alone.

### Grammalecte's French lexicon — MPL 2.0, counted and not shipped (2026-09-15)

A French noun's card names the ending that tells its gender, where the noun agrees: *nation*
reads "noun · f · like most nouns in -tion" (targum-internal#263). Which endings earn that
line is counted from **[Grammalecte](https://grammalecte.net)**'s lexicon
(`lexicons/French.lex`, the successor to the Dicollecte dictionary). Its header gives the
Mozilla Public License 2.0. The count reads the lexicon at one commit of its GitHub mirror
([`Pofilo/grammalecte`](https://github.com/Pofilo/grammalecte), `08511c22`), cached outside
the repository by `scripts/french_endings.py`.

What ships is `annotate/french_endings.json`: about 160 endings, each with a gender, the share
of nouns that have it and how many nouns that is. Only endings shared by 90% or more of at
least fifty plain nouns are kept. That is a statistic about the lexicon, not a copy of any
part of it, so this document reads MPL 2.0's file-level conditions as not reaching it. It is
the same reading as wordfreq's bands and OpenRussian's facts above. The source and its
licence are named in the table itself anyway. The card said to count from Dicollecte rather
than from Lexique, which is CC BY-SA, and this does. Lefff (LGPL-LR) was kept in reserve
as a lookup for nouns this lexicon lacks, and was not needed.

### The CEFR's rank-to-count table — counts from three lexicons, no words (2026-11-08)

A French, Russian or Italian text is placed on the CEFR by the frequency rank that covers
90% of its running words, and the CEFR's thresholds are counts of known lemmas
(targum-internal#659). `src/targum/rank_counts.json` converts one into the other: at every
fiftieth rank of wordfreq's list, how many of the lemmas `common_lemmas.json` counts
(below) have a dictionary form at or below it. It holds integers only, about 400 a language, and
no word of any lexicon or of wordfreq. That is a statistic about each lexicon, not a copy
of part of it, the same reading as `french_endings.json` above, and each source and its
licence are named in the table anyway:

- **French:** Morphalou 3.1, LGPL-LR, from the model directory as above.
- **Russian:** OpenRussian's tables at `annotate/openrussian.COMMIT`, CC BY-SA 4.0. David's
  rule of 2026-09-14 (never shipped as a list of their own) holds: no entry is in it.
- **Italian:** **[Morph-it! 0.48](https://docs.sslmit.unibo.it/doku.php?id=resources:morph-it)**
  (Zanchetta and Baroni, SSLMIT Bologna), dual-licensed CC BY-SA 2.0 and LGPL. It was
  downloaded by hand for the count (`scripts/build_rank_counts.py --morph-it`), read as a
  lookup and deleted. Nothing of it is in this repository, the wheel or the box.

### The CEFR's commonest lemmas — four-byte hashes, no words (2026-11-08)

A French, Russian or Italian reader's CEFR count is their known lemmas among the
language's 5,000 commonest lemmas (targum-internal#659), each lemma's frequency the sum
of wordfreq's over the forms one of the three lexicons above gives it.
`src/targum/common_lemmas.json` holds that set, about 27 KB a language. A plain list of
the 5,000 would have been a list derived from OpenRussian, which David's rule of
2026-09-14 does not allow, and a list derived from wordfreq's tables, which the section
on wordfreq above leaves undecided. So the file holds no word: each lemma is the first
four bytes of its BLAKE2b hash, sorted, and the server asks it one question, whether a
reader's lemma is in it.

That is a lookup, not secrecy. Anyone who already has a word list can hash it and see
which words are in the set, as anyone with wordfreq can work out a band. What the file
does not carry is a word, a form, a lemmatisation or an order, so nothing of a lexicon
can be read out of it. The table names each lexicon and its licence, and the same
three are credited as above. Russian adds targum's own short list of personal-pronoun
case forms (мне under я), which OpenRussian's "others" table does not inflect; it is a
closed paradigm written in `scripts/build_rank_counts.py`, not taken from a lexicon.

### The false friends — targum's own list, drafted by a model and not yet read by a person (2026-09-28)

A French word's card, read into English, says what it looks like and does not mean:
*actuellement* reads "false friend: not *actually* — currently" (targum-internal#267). No
permissively licensed English–French list exists. Wiktionary's appendix is CC BY-SA, and
it is used to look a word up and never copied from.

`annotate/false_friends.json` is targum's own work, under the same licence as the code.
`scripts/false_friends.py` asked Claude Opus 5 to write it from its own knowledge of
French, a slice of the alphabet at a time, told not to reproduce or follow any published
list. A second request judged every entry and kept 347 of 549. Every lemma that survived
was then looked up in Grammalecte's lexicon above, only to ask whether it is a headword,
which dropped 6. The coding agent that built it read the rest and dropped 26 more,
leaving 315. Nothing from the lexicon ships.

**No person has reviewed it.** The card said "reviewed by hand", and until somebody has,
the table says `"reviewed": false`, and nothing claims otherwise. The card's line stays
behind `TARGUM_FALSE_FRIENDS`, off, until David has read it (2026-09-28).

### Morphalou 3.1 — LGPL-LR, looked up and never committed (2026-09-14)

How a French word is said is to come from **[Morphalou 3.1](https://www.ortolang.fr/market/lexicons/morphalou)**,
the ATILF's (CNRS) open lexicon of French: 976,570 inflected forms, about half with a
phonetic transcription (targum-internal#266). ORTOLANG distributes it under the **Lesser
General Public License for Linguistic Resources (LGPL-LR)**, whose text is at the end of
this file. `targum models fetch morphalou` downloads the CSV from ORTOLANG
(`morphalou/5/Morphalou3.1_formatCSV_toutEnUn.zip`), checks it against the sha256 pinned
in `annotate/morphalou.py`, and puts the table and a copy of the licence in the model
directory. No row of it is in this repository or the wheel, and a test fails if one is.

David decided on 2026-09-14 how it may be used: **as a lookup, never trained on.** What
reaches a reader is how one word is said, the same reading this document gives
OpenRussian's facts above. Pages that show a transcription from it name Morphalou and the
licence. Any correction targum makes to its data is published under LGPL-LR, which is
what the licence's section 2 asks of a modified copy. LGPL-LR is not the GPL: it is a
licence for data, and it reaches a work only where that work contains the resource. No
GPL code is used for pronunciation (espeak-ng is GPL-3.0, and is not on the box).

The first step was to measure how much of the French shelf it covers
(`scripts/measure_pronunciation.py`): 97.9% of tokens, and on 2026-09-28 David decided on
**Morphalou alone**. A word it has no reading for shows none, a hyphenated compound is said
by its parts, and nothing supplements it under LGPL-LR or any other licence.

**Where it is read, and the one correction** (2026-09-28, targum-internal#266). A French
word's card and the "as said" switch read it through `annotate/french_said.py`, behind
`TARGUM_FRENCH_IPA`, which is off. A page that shows its readings names Morphalou and the
licence at its foot and links the correction. Two things in the table are not taken as
they stand:

- **`un`**: its numeral row reads `y n @`, *une*'s reading. That reading is dropped for the
  spelling `un`, and the table's own masculine determiner row (`9~`) is used. This is a
  choice between two of the table's readings of one form, and asserts nothing the table
  does not say, so it is not counted as a correction to its data.
- **`c'`**: the table reads `k`; the elided *ce* is /s/. That asserts a reading the table
  does not give the form, so it **is** a correction to its data, and David's rule of
  2026-09-14 above applies. It is published as the smallest thing it can be:
  `src/targum/annotate/morphalou_corrections.tsv`, one row, under LGPL-LR rather than the
  AGPL, with a notice in its header that targum changed it and when (section 2b). The
  table itself is never altered and never shipped; the row is applied in code, at lookup.

Whether a page of readings is itself "a work based on the Linguistic Resource" is the
question LGPL-LR's section 0 leaves to what the program does. A page carries one reading per
word it shows, never the table, so this document reads it the way it reads OpenRussian's
facts, and names Morphalou on the page anyway, as the decision asks.

### gruut's French liaison rule — MIT, ported (2026-09-28)

Which liaisons the "as said" switch marks, and the consonant each carries, is ported from
`fr_post_process_sentence` in **[gruut](https://github.com/rhasspy/gruut)**
(`gruut/lang.py`, archived), with its `fr_has_silent_consonant` and `fr_is_vowel`
(targum-internal#266). It is a few lines of logic, rewritten rather than copied, and
narrowed to the liaisons every speaker makes; no gruut code, lexicon or model is a
dependency. The notice travels with the port anyway, as MIT asks of a substantial portion:

```
MIT License

Copyright (c) 2020 Michael Hansen

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

gruut credits `fr_has_silent_consonant` to PoemesProfonds
(`Remiphilius/PoemesProfonds`, `lecture.py`); the credit is kept.

## Content is not code

Nothing above covers what targum *reads*. A text, a translation and a recording each
carry their own licence, held per source and shown to the reader: the foot of a reader
credits whoever read it and links the licence it came under. Library content is not in
this repository and is not covered by the AGPL.

**A reader's own import is theirs, and it is not gated on licence.** What a reader
brings to their own shelf — a link, a file, a recording, and since 2026-09-05 anything
the chat finds for them — is their act on content they had lawful access to. It is
refused only on what is not about permission: an address the fetch door will not open,
a format the ingester does not read, the money and hours rails. The licence is
**recorded** on every import (`licensing.verdict`, `screen.licence_flags`) and never
enforced against the reader; it is read later, at the one moment a private thing might
become public, which is promotion into the catalogue and the corpus — and there
`Standing.unknown` stays private for ever. The chat's server-side search is held to a
list of hosts (`chat/sources.py`) for relevance, not permission; whatever it surfaces
passes the same doors as a pasted link.


The bar for a recording is that no-derivatives terms are refused outright — segmenting,
transcribing and aligning are adaptations, and no access policy cures an ND term.
ShareAlike is accepted, which means the segments cut from such a recording carry
ShareAlike onward.

### Siddur audio, deferred — 2026-09-21

**The siddur ships mute, deliberately, and this is the reason written down.**
targum-internal#120 asked for siddur audio either licensed-and-attached or explicitly
deferred with the reason recorded. It is deferred.

Recordings of the siddur are abundant — it is chanted daily, everywhere — and abundance
is exactly what makes this dangerous. **Free to listen to is not free to use**, and no
recording has yet been found whose licence clears the bar above. That bar is not a
formality here: the pipeline cuts a recording into per-section parts and aligns it word
by word, which is adaptation, so an ND term refuses the recording outright however freely
it is offered. NonCommercial is acceptable while the audio stays free to access; ND never
is.

The rule applied is `ingest/fetch/sefaria.py`'s: **check the licence at the source, never
infer it from availability.** The cost of the other habit is already in this document —
`audio/align.py` was described as "local and free" while running a CC BY-NC aligner, and
Stanza's other languages were called clean here for months and were not.

**And TTS is refused for this text in particular**, not merely unchosen. The engine
ignores nikkud entirely, and the whole reason a vocalized siddur is worth having is that
its vowels are *correct* rather than guessed. Synthesising it would throw away the one
property that made the edition worth ingesting, and would do it silently — a reader
cannot hear that a vowel was invented.

What would lift the deferral is one recording with a licence stated at its source that is
not no-derivatives. Until then the siddur is a text, and the mussar works beside it are
text-only by their own nature: nobody listens to Chovot HaLevavot, and `spoken.is_spoken()`
already derives spokenness from whether a recording exists, so silence is a native state
rather than a gap.

### The treebanks the annotator is scored against, which never ship

Until 2026-09-03 every number targum gave for its Hebrew annotation was one annotator
measured against another, which cannot tell a correct answer from a shared mistake. The
annotator is now scored against the **IAHLT** treebanks — `UD_Hebrew-IAHLTwiki` and
`UD_Hebrew-IAHLTknesset`, through Universal Dependencies — which carry the lemma, part
of speech and binyan of every word, written down by people.

**They are CC BY-SA 4.0, which is the one door the text bar keeps shut**, so they are
used for exactly one thing. Nothing is trained on them, nothing derived from them is
served, and no build reads them. They are fetched to `targum models fetch gold`, sit
beside the language models, and a scorecard is computed from them on a developer's
machine: evaluation, which is not a commercial use and produces no derivative to carry
the term onward. Their whole contribution to the corpus is a number in a commit message.

If that ever stops being true — if a model is tuned on them, or a table derived from them
ships — the ShareAlike term reaches the corpus and this paragraph is wrong. It is written
down here so that would have to be a decision rather than a drift.

### The Knesset Corpus, which may give a frequency table and never a sentence — 2026-09-09

`HaifaCLGroup/KnessetCorpus` is over 35 million sentences from Knesset plenary and
committee protocols, 1992 to 2024: the largest body of transcribed spoken formal Hebrew
there is. It is **CC BY-SA 4.0**, so its sentences stay behind the door the treebanks do —
held-out evaluation on a developer's machine, never the shelf, never a prompt, never an
exemplar pool, and nothing trained on it (targum-internal#161).

**A table of how often a word, or a pair of words, occurs in it may ship** (decided
2026-09-09, targum-internal#224). ShareAlike attaches only to Adapted Material, which the
licence defines (§1(a)) as material modified "in a manner requiring permission under the
Copyright and Similar Rights"; counting words needs no such permission, and a table of
counts reproduces no sentence, phrase or arrangement of the corpus. It reports facts about
it, the way a scorecard does. The database right (§4(b)) reaches a database only when it
takes in all or a substantial part of the contents, and a table of counts takes in none.
Nothing is owed under §3(a), since neither the corpus nor an adaptation is shared; the
table's provenance line names the Knesset Corpus and its licence anyway, which is what
keeps this argument checkable.

If that ever stops being true — if the table grows to strings long enough to be the corpus
with the spaces moved (anything past a bigram comes back to #224 first), or a sentence
reaches anything a reader sees — the ShareAlike term reaches targum and this paragraph is
wrong.

### The yardsticks' outside corpora, counted and never kept — 2026-10-31

A reader's figure for how much of a register they know is measured against a list of
that register's commonest words (targum-internal#579). Two of the registers are counted
from text that is not ours. The count runs through the DICTA annotator on a developer's
laptop, by `targum tables count-corpus`. Only lemmas, short runs of lemmas seen at least
three times in a chunk, and their counts are written. No sentence is stored, and the text
is deleted from the laptop when the count finishes. The lists stay on our server, and a
reader sees a percentage.

- **Conversation: OPUS OpenSubtitles v2024, Hebrew** (targum-internal#580). This is a
  random sample of the monolingual `he.txt.gz`. OPUS states no licence for the text. The
  subtitles belong to their translators, and the corpus asks to be cited: P. Lison and
  J. Tiedemann, 2016, "OpenSubtitles2016: Extracting Large Parallel Corpora from Movie
  and TV Subtitles", LREC 2016, with a link to
  [opensubtitles.org](https://www.opensubtitles.org). Counts are facts about the text and
  reproduce none of it. wordfreq already ships on the same footing, with OpenSubtitles
  inside it.
- **Conversation: OPUS OpenSubtitles v2024, Russian** (targum-internal#752, 2026-11-19).
  The same corpus on the same terms, checked again at its source for Russian and French:
  one statement covers every language. A systematic sample of the monolingual
  `ru.txt.gz`, every 350th line of the whole file, streamed and never stored whole, and
  counted with the local Russian reader (`annotate.russian`), never the model. Filed under
  `ru:conversation`, cited and linked as above. French is not counted: its words are read
  by the model, and a count never spends.
- **Classic literature: Project Ben-Yehuda's public-domain dump, release `2026-03`**
  (targum-internal#581). It is prose, drama, fables and memoir written in Hebrew, with no
  translations, poetry or reference, sampled by work. It is public domain. We credit
  "Project Ben-Yehuda volunteers" and [benyehuda.org](https://benyehuda.org), as they ask.

Every row carries its source and licence line (`contribution.source`, `.licence`), so any
count can be traced to its corpus and taken out by it.

### FLORES+, which the chat's recast is scored against, and which never ships

The chat opens every reply with the reader's line recast into Hebrew, and since
2026-09-07 that line is measured against a Hebrew a person wrote of the same English
(`scripts/eval_recast.py`; targum-internal#219). Tatoeba is one reference for that and
three volunteers wrote most of it. **FLORES+** (`openlanguagedata/flores_plus`, the Open
Language Data Initiative) is the other: 2,009 sentences from 842 web articles, each
rendered into Hebrew by a professional translator, and the same sentences in two hundred
languages, so the number is one anybody can set beside their own (targum-internal#221).

**It is CC BY-SA 4.0, which is the one door the text bar keeps shut**, so it is used
for exactly one thing, on the terms the treebanks above set. Nothing is trained on it,
nothing derived from it is served, and no build reads it. It is fetched by `targum
models fetch flores` to the same directory as the gold sets, with the operator's own
Hugging Face token because the dataset is gated, and the recast is scored against it on
a developer's machine. Its whole contribution to the corpus is a row in
`evals/ledger.jsonl` with `corpus=flores-plus`.

**NTREX-128** (`MicrosoftTranslator/NTREX`, Microsoft Translator) stands beside it on
the same terms: the WMT 2019 news test set, 1,997 English sentences with a professional
Hebrew rendering each, CC BY-SA 4.0, fetched by `targum models fetch ntrex` to the same
directory and used for the same one thing, as `corpus=ntrex-128`. Two references in two
registers keep the recast number from being one corpus's house style
(targum-internal#222).

If that ever stops being true of either — if a sentence reaches a prompt the way
Tatoeba's do, or a page — the ShareAlike term reaches whatever it touched and this
paragraph is wrong. It is written down here so that would have to be a decision rather
than a drift.

### The Universal Dependencies dev sets the model's dictionary forms are scored against, which never ship

French, Russian, Italian and Yiddish words are read by the model (`annotate/model_lemma.py`)
because no Stanza model for them clears the bar above. What the model returns is scored
against the dev split of a Universal Dependencies treebank per language
(`scripts/eval_lemma.py`): **French GSD** (CC BY-SA 4.0), **Russian SynTagRus** (CC BY-NC-SA
4.0), **Italian ISDT** (CC BY-NC-SA 3.0) and **Yiddish YiTB** (CC BY-SA 4.0). Two of those
are NonCommercial, which is exactly why they are fine here and nowhere else: nothing is
trained on them, no prompt carries a sentence of them, no build reads them, and nothing
derived from them is served. They are downloaded to the model directory on a developer's
machine, and their whole contribution is rows in `evals/ledger.jsonl` under
`stage=lemma`. The same sentence as FLORES+'s applies: if one ever reaches a prompt or a
page, this paragraph is wrong, and that has to be a decision rather than a drift.

### HeQ, which the chat's answers about a text are scored against

The chat answers a question about the text on the reader's screen, in English, and
nothing measured whether the answer was right. **HeQ** — 30,147 reading-comprehension
questions over 4,401 paragraphs of Hebrew Wikipedia and Geektime, each answered by a
person with the span of the paragraph that answers it; annotated by Webiks for MAFAT
under the National NLP Plan of Israel — is the reference (`chat/heq.py`,
`scripts/eval_ask.py`; targum-internal#223).

**It is CC BY 4.0**: attribution, nothing else owed, and the licence `licensing.verdict`
marks exportable. It is used for one thing all the same. Nothing is trained on it
(targum-internal#161's row is evaluation), nothing derived from it is served, and no
build reads it; it is fetched by `targum models fetch heq` to the directory the gold
sets sit in, and its contribution to the corpus is a row in `evals/ledger.jsonl` with
`corpus=heq`. The credit the licence asks for is here, and in the module's header. Its
paragraphs would pass the text bar as a shelf, and that is a separate decision, not this
one.

### Tatoeba's sentences, which the chat reads for the idiom

Since 2026-09-07 the chat is handed a few sentences a Hebrew speaker wrote, inside the
reader's own words, so that what it writes is shaped like Hebrew rather than translated
from English (`chat/exemplars.py`; targum-internal#218). They come from **Tatoeba**
(tatoeba.org), whose sentences are **CC BY 2.0 FR**: attribution, nothing else owed, and
the licence `licensing.verdict` marks exportable. The same sentences are the reference
the chat's recast is scored against (`scripts/eval_recast.py`) and the openers the
grading eval draws (`scripts/eval_grading.py --pool`).

**What is taken.** Only sentences whose contributor declares Hebrew native, each with a
linked English sentence — 165,000 of Tatoeba's 212,000 Hebrew sentences on 2026-09-07,
three contributors writing most of them — filtered and lemmatized by
`scripts/tatoeba_pool.py` on a developer's machine into a file the box reads
(`TARGUM_EXEMPLARS`, or `exemplars.jsonl` beside `sources.json`). The file is data and
does not ship in the wheel or the repository. Tatoeba's audio is licensed per recording
and most Hebrew recordings carry no reuse licence; none is taken.

**And since 2026-09-21, the Russian too.** targum-internal#286 asks what a Russian
reader's recast is worth, and #222 had settled that Tatoeba is the recast's yardstick —
so the Russian number has to be taken here. `scripts/tatoeba_russian.py` joins Tatoeba's
own `heb-rus` link file onto the pool, adding a Russian sentence to **6,682** of the
165,454 rows. It is the same licence and the same terms: CC BY 2.0 FR, per sentence, per
contributor, nothing else owed. Nothing is lemmatized again and no audio is taken.

**Where the credit is given.** Here, and in every row of the pool, which keeps the
username of the Hebrew contributor, of the English one and — on a row that has one — of
the **Russian** one (`ru_by`), with the sentence's own address
(`tatoeba.org/sentences/show/<id>`). The sentences reach the model as a prompt.
In the chat a reader is shown the model's own lines, which the contract asks it to write
itself.

**And since 2026-12-17, on a saved word's card.** Your Words shows up to three of them
under a Hebrew word still being learned: sentences where it is the one word the reader
doesn't know yet (targum-internal#783). Each is shown as Tatoeba has it, with its English
or Russian, and a credit line, "Tatoeba, by <contributor>", linking to the sentence's
own page, which names the translator too. That is the attribution CC BY 2.0 FR asks for. If a Tatoeba sentence ever appears verbatim in a reader's saved
conversation, that build's `licence` and `credit` fields are where the attribution
travels; the promotion door (`promote.py`) reads them before anything becomes public.

**Nothing trains on them.** targum-internal#161's standard is a documented grant covering
the use made; CC BY would permit it, and nothing does it, because nothing here trains.

### The Hebrew Bible is read, not analysed

Scripture on the shelf is not annotated by a model. Its prefix divisions, lemmas and
morphology come from the **Open Scriptures Hebrew Bible Project**, under **CC BY 4.0**,
with the Westminster Leningrad Codex beneath them in the public domain, and the Strong's
and Brown-Driver-Briggs lexicons likewise public domain under a CC BY 4.0 compilation.

Credit is required by that licence and is given here, in `annotate/oshb.py`, and by
`targum models fetch scripture` when the data arrives.

`annotate/tanakh_chapters.json`, the per-chapter word counts behind the Tanakh map
(targum-internal#144), is counted from that tagging alone — every lemma in it is an Open
Scriptures headword — and carries the credit and the licence in the file. It is public
for that reason, and ships in the wheel beside `annotate/tanakh.json`.

It is fetched rather than vendored, into the model directory beside the language models,
and converted once on arrival — so a reader build parses no XML and fetches nothing.

**What a Tanakh word means** on its card comes from Rabbi Dr. Ernest Klein's *A
Comprehensive Etymological Dictionary of the Hebrew Language for Readers of English*
(Carta Jerusalem, 1987), as Sefaria publishes it, under **CC BY-NC 4.0** (design.md §12,
2026-12-01: meanings for Jewish texts come from Orthodox Jewish sources). It replaced STEP
Bible's brief lexicon the same day, and nothing of STEP Bible's is read, kept or shown.
Each entry is asked of Sefaria's lexicon by `targum models fetch scripture` into the model
directory, and never vendored: a list under NC is not ours to ship in an AGPL tree. Only
an entry's headword and its first definition are kept. Where Klein has nothing for a word,
or files two entries under its spelling and the tagging cannot say which, the
public-domain Strong's definition stays.

We cut each definition to a word or two by rule and fix a few by hand. The licence asks
for a note of the changes. `src/targum/annotate/klein_changes.tsv` is that note, and it is
also the file the fixes are read from. The credit, "Meanings from Klein's Comprehensive
Etymological Dictionary (Carta Jerusalem, via Sefaria) · CC BY-NC 4.0 · shortened by
targum", linked to Sefaria's page for the dictionary, the licence and that note, is on
every reader page whose glossary shows one of these glosses, and on the How page.

### The Russian Torah is targum's own reading of an 1875 page — 2026-09-22

The five Torah rows carry a Russian translation beside the Hebrew: **Пятикнижие, пер.
Герштейна и Гордона** (Vilna: Romm, 1875, for the ОПЕ). Each rendering records it as
`Public Domain`, which `licensing.verdict` reads as **free**. targum-internal#187 asked
for that claim to be checked before anything was bought on top of it; this is the check.

**The work.** Published in 1875, and the translators' dates do not have to be looked up
to say it is out of copyright: a translator who was twenty at publication and lived to a
hundred would have died in 1955, which under life-plus-seventy expired at the end of
2025. Every real possibility is decades earlier. The United States is simpler still —
published before 1929.

**The scan.** The page came from the open PDF on НЭБ, the Russian National Electronic
Library, record `000199_000009_009682814`. A faithful reproduction of a public-domain
printed page carries no new copyright of its own, and Russia's publisher's right (Civil
Code art. 1337) reaches only works still unpublished when they entered the public domain,
which an 1875 printed book is not. Nothing of НЭБ's is redistributed in any case: what
ships is targum's own reading of the page.

**What targum made.** The scan has no text layer, so the text on the shelf is targum's
own OCR — every page read twice, a third read to settle disagreements, then pre-reform
spelling converted by rule, about $48 in all. That work is targum's own. A few
misreadings both reads agreed on are still in the text; `ru.json` is content and is not
in this repository.

**What was refused, so nobody researches it twice.** Sefaria's two Russian Tanakh
versions are out: Slivniak is **CC BY-NC**, and Safronov has nothing recorded, which is
`unknown` and deliberately not read as free. The Synodal translation (1876) *is* public
domain and was still not taken — a positioning decision rather than a licence one, since
it is a Christian rendering from a different textual tradition, with Greek numbering in
the Psalms. russportal's typed Levison–Chwolson claims copyright on the typing and Russia
grants a database right, so a scan is the safer source than somebody else's keying.
Kovsan's modern Jewish Tanakh is **CC BY-SA** for the fifteen books he gave Wikimedia
permission for, and would have to be asked for the rest.

**The rest of the Tanakh has no free Jewish Russian translation**, which is the state of
the world rather than a gap in the reading: Mandelstam (1872) and Steinberg (1913–14) are
public domain but exist only as scans, and most of the Prophets and Writings have nothing
at all.

### What is recorded, and how to ask

Each source keeps the licence as its source writes it, verbatim, together with the URL
where that claim was read — kept verbatim precisely so it can be re-checked against the
page rather than against somebody's summary of it.

What the licence *allows* is not stored beside it. It is computed, in `licensing.py`,
so there is one answer rather than a field that has to be kept true:

| standing | meaning |
| --- | --- |
| **free** | public domain or CC0, or targum's own writing (`targum`). Nothing is owed; credited anyway. |
| **owed** | usable commercially, and something travels with it — a credit, or ShareAlike. |
| **closed** | NonCommercial, or anything NoDerivatives touches. Not usable in a paid offering. |
| **unknown** | nothing recorded, or terms nobody here recognises. **Not** treated as free. |

Two of these are easy to get backwards and both are load-bearing. **ShareAlike does not
block a business**: CC BY-SA permits commercial use and requires derivatives to go out
under the same terms, so a corpus built on it can be sold and cannot be kept secret.
**NonCommercial is the term that closes a door**, because it bites on the commercial
character of the offering rather than on which individual reader paid.

**Texts record it on the catalogue row.** Since 2026-09-08 every entry carries
`licence`, `credit` and `licence_url`, filled by `scripts/backfill_licences.py` from what
the source itself says and from nothing else: the edition's licence off Sefaria's API for
a Sefaria or siddur text, the Creative Commons link in the page's own footer for a news
article, Project Ben-Yehuda's public-domain terms for its texts, the curation record for
a video, and `targum` for the dialogues targum wrote. A page that says nothing is left
empty and listed, which `targum licences` reports as unknown — the seven Hebrew
Wikisource pages, on the day this was written (targum-internal#115).

Ask the corpus rather than remember it:

```
targum licences
```

It lists every source by standing, says how many may leave, and names the ones with
nothing recorded so they can be checked.

## The Lesser General Public License for Linguistic Resources

The licence Morphalou is distributed under (see "Morphalou 3.1" above), as ORTOLANG
publishes it beside the lexicon (`morphalou/5/licenceLGPLLR.txt`, sha256 `301c33ad…`).
Reproduced here because the decision of 2026-09-14 asks for it; the only change is to
indentation and blank lines.

Preamble

The licenses for most data are designed to take away your freedom to share and change it. By contrast, this License is intended to guarantee your freedom to share and change free data--to make sure the data are free for all their users.

This license, the Lesser General Public License for Linguistic Resources, applies to some specially designated linguistic resources -- typically lexicons, grammars, thesauri and textual corpora.

TERMS AND CONDITIONS FOR COPYING, DISTRIBUTION AND MODIFICATION

0. This License Agreement applies to any Linguistic Resource which contains a notice placed by the copyright holder or other authorized party saying it may be distributed under the terms of this Lesser General Public License for Linguistic Resources (also called "this License"). Each licensee is addressed as "you".

A "linguistic resource" means a collection of data about language prepared so as to be used with application programs.

The "Linguistic Resource", below, refers to any such work which has been distributed under these terms. A "work based on the Linguistic Resource" means either the Linguistic Resource or any derivative work under copyright law: that is to say, a work containing the Linguistic Resource or a portion of it, either verbatim or with modifications and/or translated straightforwardly into another language. (Hereinafter, translation is included without limitation in the term "modification".)

"Legible form" for a linguistic resource means the preferred form of the resource for making modifications to it.

Activities other than copying, distribution and modification are not covered by this License; they are outside its scope. The act of running a program using the Linguistic Resource is not restricted, and output from such a program is covered only if its contents constitute a work based on the Linguistic Resource (independent of the use of the Linguistic Resource in a tool for writing it). Whether that is true depends on what the program that uses the Linguistic Resource does.

1. You may copy and distribute verbatim copies of the Linguistic Resource as you receive it, in any medium, provided that you conspicuously and appropriately publish on each copy an appropriate copyright notice and disclaimer of warranty; keep intact all the notices that refer to this License and to the absence of any warranty; and distribute a copy of this License along with the Linguistic Resource.

You may charge a fee for the physical act of transferring a copy, and you may at your option offer warranty protection in exchange for a fee.

2. You may modify your copy or copies of the Linguistic Resource or any portion of it, thus forming a work based on the Linguistic Resource, and copy and distribute such modifications or work under the terms of Section 1 above, provided that you also meet all of these conditions:

a) The modified work must itself be a linguistic resource.

b) You must cause the files modified to carry prominent notices stating that you changed the files and the date of any change.

c) You must cause the whole of the work to be licensed at no charge to all third parties under the terms of this License.

These requirements apply to the modified work as a whole. If identifiable sections of that work are not derived from the Linguistic Resource, and can be reasonably considered independent and separate works in themselves, then this License, and its terms, do not apply to those sections when you distribute them as separate works. But when you distribute the same sections as part of a whole which is a work based on the Linguistic Resource, the distribution of the whole must be on the terms of this License, whose permissions for other licensees extend to the entire whole, and thus to each and every part regardless of who wrote it.

Thus, it is not the intent of this section to claim rights or contest your rights to work written entirely by you; rather, the intent is to exercise the right to control the distribution of derivative or collective works based on the Linguistic Resource.

In addition, mere aggregation of another work not based on the Linguistic Resource with the Linguistic Resource (or with a work based on the Linguistic Resource) on a volume of a storage or distribution medium does not bring the other work under the scope of this License.

3. A program that contains no derivative of any portion of the Linguistic Resource, but is designed to work with the Linguistic Resource (or an encrypted form of the Linguistic Resource) by reading it or being compiled or linked with it, is called a "work that uses the Linguistic Resource". Such a work, in isolation, is not a derivative work of the Linguistic Resource, and therefore falls outside the scope of this License.

However, combining a "work that uses the Linguistic Resource" with the Linguistic Resource (or an encrypted form of the Linguistic Resource) creates a package that is a derivative of the Linguistic Resource (because it contains portions of the Linguistic Resource), rather than a "work that uses the Linguistic Resource". If the package is a derivative of the Linguistic Resource, you may distribute the package under the terms of Section 4. Any works containing that package also fall under Section 4.

4. As an exception to the Sections above, you may also combine a "work that uses the Linguistic Resource" with the Linguistic Resource (or an encrypted form of the Linguistic Resource) to produce a package containing portions of the Linguistic Resource, and distribute that package under terms of your choice, provided that the terms permit modification of the package for the customer's own use and reverse engineering for debugging such modifications.

You must give prominent notice with each copy of the package that the Linguistic Resource is used in it and that the Linguistic Resource and its use are covered by this License. You must supply a copy of this License. If the package during execution displays copyright notices, you must include the copyright notice for the Linguistic Resource among them, as well as a reference directing the user to the copy of this License. Also, you must do one of these things:

a) Accompany the package with the complete corresponding machine-readable legible form of the Linguistic Resource including whatever changes were used in the package (which must be distributed under Sections 1 and 2 above); and, if the package contains an encrypted form of the Linguistic Resource, with the complete machine-readable "work that uses the Linguistic Resource", as object code and/or source code, so that the user can modify the Linguistic Resource and then encrypt it to produce a modified package containing the modified Linguistic Resource.

b) Use a suitable mechanism for combining with the Linguistic Resource. A suitable mechanism is one that will operate properly with a modified version of the Linguistic Resource, if the user installs one, as long as the modified version is interface-compatible with the version that the package was made with.

c) Accompany the package with a written offer, valid for at least three years, to give the same user the materials specified in Subsection 4a, above, for a charge no more than the cost of performing this distribution.

d) If distribution of the package is made by offering access to copy from a designated place, offer equivalent access to copy the above specified materials from the same place.

e) Verify that the user has already received a copy of these materials or that you have already sent this user a copy.

If the package includes an encrypted form of the Linguistic Resource, the required form of the "work that uses the Linguistic Resource" must include any data and utility programs needed for reproducing the package from it. However, as a special exception, the materials to be distributed need not include anything that is normally distributed (in either source or binary form) with the major components (compiler, kernel, and so on) of the operating system on which the executable runs, unless that component itself accompanies the executable.

It may happen that this requirement contradicts the license restrictions of proprietary libraries that do not normally accompany the operating system. Such a contradiction means you cannot use both them and the Linguistic Resource together in a package that you distribute.

5. You may not copy, modify, sublicense, link with, or distribute the Linguistic Resource except as expressly provided under this License. Any attempt otherwise to copy, modify, sublicense, link with, or distribute the Linguistic Resource is void, and will automatically terminate your rights under this License. However, parties who have received copies, or rights, from you under this License will not have their licenses terminated so long as such parties remain in full compliance.

6. You are not required to accept this License, since you have not signed it. However, nothing else grants you permission to modify or distribute the Linguistic Resource or its derivative works. These actions are prohibited by law if you do not accept this License. Therefore, by modifying or distributing the Linguistic Resource (or any work based on the Linguistic Resource), you indicate your acceptance of this License to do so, and all its terms and conditions for copying, distributing or modifying the Linguistic Resource or works based on it.

7. Each time you redistribute the Linguistic Resource (or any work based on the Linguistic Resource), the recipient automatically receives a license from the original licensor to copy, distribute, link with or modify the Linguistic Resource subject to these terms and conditions. You may not impose any further restrictions on the recipients' exercise of the rights granted herein. You are not responsible for enforcing compliance by third parties with this License.

8. If, as a consequence of a court judgment or allegation of patent infringement or for any other reason (not limited to patent issues), conditions are imposed on you (whether by court order, agreement or otherwise) that contradict the conditions of this License, they do not excuse you from the conditions of this License. If you cannot distribute so as to satisfy simultaneously your obligations under this License and any other pertinent obligations, then as a consequence you may not distribute the Linguistic Resource at all. For example, if a patent license would not permit royalty-free redistribution of the Linguistic Resource by all those who receive copies directly or indirectly through you, then the only way you could satisfy both it and this License would be to refrain entirely from distribution of the Linguistic Resource.

If any portion of this section is held invalid or unenforceable under any particular circumstance, the balance of the section is intended to apply, and the section as a whole is intended to apply in other circumstances.

It is not the purpose of this section to induce you to infringe any patents or other property right claims or to contest validity of any such claims; this section has the sole purpose of protecting the integrity of the free resource distribution system which is implemented by public license practices. Many people have made generous contributions to the wide range of data distributed through that system in reliance on consistent application of that system; it is up to the author/donor to decide if he or she is willing to distribute resources through any other system and a licensee cannot impose that choice.

This section is intended to make thoroughly clear what is believed to be a consequence of the rest of this License.

9. If the distribution and/or use of the Linguistic Resource is restricted in certain countries either by patents or by copyrighted interfaces, the original copyright holder who places the Linguistic Resource under this License may add an explicit geographical distribution limitation excluding those countries, so that distribution is permitted only in or among countries not thus excluded. In such case, this License incorporates the limitation as if written in the body of this License.

10. The Free Software Foundation may publish revised and/or new versions of the Lesser General Public License for Linguistic Resources from time to time. Such new versions will be similar in spirit to the present version, but may differ in detail to address new problems or concerns.

Each version is given a distinguishing version number. If the Linguistic Resource specifies a version number of this License which applies to it and "any later version", you have the option of following the terms and conditions either of that version or of any later version published by the Free Software Foundation. If the Linguistic Resource does not specify a license version number, you may choose any version ever published by the Free Software Foundation.

11. If you wish to incorporate parts of the Linguistic Resource into other free programs whose distribution conditions are incompatible with these, write to the author to ask for permission.

NO WARRANTY

12. BECAUSE THE LINGUISTIC RESOURCE IS LICENSED FREE OF CHARGE, THERE IS NO WARRANTY FOR THE LINGUISTIC RESOURCE, TO THE EXTENT PERMITTED BY APPLICABLE LAW. EXCEPT WHEN OTHERWISE STATED IN WRITING THE COPYRIGHT HOLDERS AND/OR OTHER PARTIES PROVIDE THE LINGUISTIC RESOURCE "AS IS" WITHOUT WARRANTY OF ANY KIND, EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE. THE ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE OF THE LINGUISTIC RESOURCE IS WITH YOU. SHOULD THE LINGUISTIC RESOURCE PROVE DEFECTIVE, YOU ASSUME THE COST OF ALL NECESSARY SERVICING, REPAIR OR CORRECTION.

13. IN NO EVENT UNLESS REQUIRED BY APPLICABLE LAW OR AGREED TO IN WRITING WILL ANY COPYRIGHT HOLDER, OR ANY OTHER PARTY WHO MAY MODIFY AND/OR REDISTRIBUTE THE LINGUISTIC RESOURCE AS PERMITTED ABOVE, BE LIABLE TO YOU FOR DAMAGES, INCLUDING ANY GENERAL, SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES ARISING OUT OF THE USE OR INABILITY TO USE THE LINGUISTIC RESOURCE (INCLUDING BUT NOT LIMITED TO LOSS OF DATA OR DATA BEING RENDERED INACCURATE OR LOSSES SUSTAINED BY YOU OR THIRD PARTIES OR A FAILURE OF THE LINGUISTIC RESOURCE TO OPERATE WITH ANY OTHER SOFTWARE), EVEN IF SUCH HOLDER OR OTHER PARTY HAS BEEN ADVISED OF THE POSSIBILITY OF SUCH DAMAGES.

END OF TERMS AND CONDITIONS
