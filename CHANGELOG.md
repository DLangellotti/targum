# Changelog

Notable changes to targum, newest first. Versions follow the 4-digit
`MAJOR.MINOR.PATCH.MICRO` in `pyproject.toml` and are tagged in git.

## [Unreleased]

### Changed
- A Hebrew recording or video you import now has its spelling checked after it is heard. A word written with the wrong one of two letters that sound alike, such as מאשן for מעשן or השנה for השנאה, is put right. A fix is kept only if both spellings sound the same, so no word is swapped for a different one. Recordings imported before this stay as they were.
- A word's card no longer scrolls inside itself. It opens with the word, its meaning, what it is here and your stage, and the rest is under three names: The word, Its family and Yours. On a phone the card opens low, so the word you tapped stays in sight, and a pull up or a name opens the rest.
- The box's YouTube token minter is on 2.0.2, which fixes a security advisory in 1.3.2, and it now listens on the loopback only. Nothing changes for readers.
- When you finish a text, Up next now offers three texts picked for you: one like the text you just read, one at your level and one a little harder. All of them are texts where you know 75% to 90% of the words. An upload is no longer followed by the easiest text in the library.
- A chat connected to targum can now read every word you keep, not only the 50 you marked last, and every word on a frequency list you don't know yet, not only the first 25. It reads them a page at a time, with each word's meaning, when you marked it and, if asked, a sentence from your shelf.
- Words you may already know now offers everyday household words too, such as fridge, sink and towel, which a count of how often texts use a word ranks too low to reach.
- A Hebrew word you save keeps the preposition its verb took in that sentence, or a noun's
  gender. Your Words shows it after the word, and the Anki deck puts it in the Word field:
  חיכה ל־, שולחן (m). The first one you save stays. Words saved before this show as they did.
- A Hebrew word you're learning shows up to three sentences on its card in Your Words where
  it's the only word you don't know yet. They come from Tatoeba, written by native speakers,
  with the English a tap away and a link to each sentence.
- A photo or a PDF goes up even when your recordings fill their 8 GB. The allowance is for
  recordings, as its message says, and the Telegram door already counted only those; the
  Upload page refused a 213 KB photo of a page with it.
- A file refused on the Upload page says why under the box holding it. The sentence went
  under the text field, which is put away while a file is held, so the press seemed to do
  nothing.
- A video's transcript beside the picture ends with its end-of-part card straight under the
  last line. Half a window of empty space used to stand between them.
- How you got here on Your progress has a Today view beside Week, Month and All time. It
  compares today with yesterday.
- The reading level card links to "How we count your words", a new part of /how. It says
  what counts as a word, how many common words each rung of the ladder asks for, and why.
- A YouTube video comes with the audio it was made in. YouTube dubs some videos into
  English by machine and sometimes marks the dub as the default track, so a Hebrew talk
  could arrive with English audio. The original-language track is now asked for first.
- A YouTube video that the box couldn't download with "HTTP Error 403" is asked for once
  more without the YouTube token helper. About half the tokens it makes are refused by
  YouTube's video servers, and it keeps one for about twelve hours.
- Aramaic's chat keeps its explanations whole. The quote check took "the prefix לְ", a
  root's letters and a stem cut from a word out of real replies, leaving "[…]" where the
  thing explained should be (the first live run, 2026-12-04). Letters, the prefixes and
  particles a word is built from, a pronoun or state ending a word in the text has, and a
  piece of three letters or more that begins or ends a word in what you have open are now
  kept. Any other word the text does not have, and any two words or more not in it in
  that order, are still taken out. Its eval has 39 replies and a third floor,
  `explanation_kept` at 1.0 (`quotes/arc-quotes`, system `arc-quotes/2`; design.md §12,
  2026-12-02).

### Added
- "How much Hebrew you understand" can measure you against Israeli television: the news and series that Kan, N12, Keshet 12, Reshet 13, i24NEWS and Channel 14 put on YouTube. It appears in the list once it has counted enough words. Online video still includes these channels.
- The arrows walk Rashi, Tosafot and Onkelos. On the daf, ← and → go down the Gemara,
  then Rashi's margin, then Tosafot's, then Steinsaltz where his panel is open; on a Torah
  portion or a Tanakh chapter, each verse, then its Onkelos, then its Rashi. Only what is
  shown is walked, and from the Aramaic side Onkelos alone. A tap in any column is where
  the arrows go on from, the card rides along as it does in the text, and `[` and `]`
  jump to the column before or after (design.md §12, "The arrows walk the words beside
  the text", 2026-12-03).
- Aramaic's chat explains and quotes. A conversation about an Aramaic text is told to
  explain in your language and to write Aramaic only as quotation, and a check holds it
  to that: every run in Hebrew letters in a reply is compared, points off, with the text
  you have open, what you and targum's tools put in the conversation, and the shelf's
  published Aramaic and Torah portions. Two words or more must stand there in that order,
  one word must stand there at all, and a run that does not is taken out and shown as
  "[…]" before you see it, then logged. Hebrew is held to the same check, since nothing
  tells a Hebrew run from an Aramaic one reliably. No model is asked. Its eval runs on 22
  recorded replies, every invented run out and every quotation kept, with floors of 1.0
  (`quotes/arc-quotes`, `scripts/eval_aramaic_quotes.py`; `--live` prices a run of the
  model and waits for David). Aramaic is in `stages.QUOTES_ONLY` (design.md §12, 2026-12-02).
- An Aramaic text says it has no recording. Where Listen stands, and under Listening in the
  menu, an Aramaic text with no recording says "No recording of this text yet." No voice
  reads Aramaic and none is offered. Aramaic is in `stages.UNVOICED`. The Russian line is
  a draft for ling-ru.

- A finished aliyah shows. Signed in, a portion's contents (and a day's) checks each aliyah
  you have finished, Read in leaf as a library text's contents does; signed out, and in a
  save for offline, the page is as built. On the Tanakh map a chapter with some verses
  read and not all wears a dot, its card says how many verses, and the legend says Part
  read; the check still means the whole chapter. The year of portions fills each tick by
  the share of its aliyot finished, and says "3 of 7 aliyot read" when pointed at
  (design.md §12, "A portion's aliyot are ticked where they are read"). The Russian lines
  are drafts for ling-ru.

- The Library opens on big doors, then its shelves, and each language has its own.
  Hebrew: the Tanakh map, the Mishnah, the Siddur and the weekly portion, then
  Conversations, News, Video and Books, and Jewish texts for the rest of the Beit
  Midrash. Aramaic: the Talmud, which opens the Bavli at Berakhot 2a (`/daf`), then the
  Targumim, the Prayers and Daniel, each a list of its own (`#see/door/<door>`). Every
  other language: its kinds. Each door says how many texts stand behind it. On a phone
  the doors are one row that scrolls sideways (targum-internal#777, step 2).
- Home has a Today strip over Continue. Hebrew: this week's portion, Nach Yomi, Mishnah
  Yomit and the day's Tehillim, each opening today's reader where it is built. Aramaic:
  the Daf Yomi, counted by `talmud/shas.py` and opening `/daf/yomi`, and this week's
  Onkelos, opened Aramaic first. Read off what is built and cached, never off the network (`/today`).
  Languages with no cycle have no strip (step 3).
- Next up takes the place of One to try next in Hebrew and Aramaic: the set you are on
  and how much of it you have read, the next text in it with Read, what comes after, and
  your level. Hebrew shows a Biblical path and a Modern one. The sets follow their
  measured easiest-first order (`path.py`, `/path`). Other languages keep their one
  card (step 4).
- A text stands on the shelf of every language it teaches. The Gemara and the Talmud's
  sets are on the Hebrew shelf, labelled "Gemara · its Hebrew: Mishnah and baraitot"; a
  Hebrew text on the Aramaic shelf says "Hebrew text, with Aramaic". Continue shows a text
  under another language once you have looked up or saved its words in that language
  (`targum:tapped`, this browser's). Words stay filed in their own lists (step 5).

- The whole Bavli, an amud a page, at `/daf/<Tractate>/<amud>` (`/daf/Berakhot/2a`).
  `targum talmud build` cuts each amud of the thirty-seven tractates Sefaria holds into
  `TARGUM_TALMUD_DIR` on the laptop, with an `index.json`, and `deploy/ship-talmud.sh`
  puts the readers on the box. Free: published editions and the local annotator, and no
  model is asked anything. A stopped build carries on where it was.
- A strip under the daf's bar: the amud either side, crossing a tractate's end; the
  tractate and the daf; and today's Daf Yomi, worked out on the reader's own clock.
  Shift with ← or → turns the amud, in the text's direction.
- The Gemara's Mishnah and its baraitot are Hebrew by rule across the Bavli, not only in
  the story passages the hand table covers: a segment that opens with a baraita's
  formula, the Hebrew that goes on after it, and any segment plainly Hebrew without one,
  never with an Aramaic function word in it. Against the hand table every segment it
  calls Hebrew is, and it finds 16 of the table's 23.

### Fixed
- The operator, named in `TARGUM_OPERATORS`, is no longer held to a reader's 8 GB recordings allowance, and is not told to delete a recording to upload one.
- Upload's wait line says what it is waiting on. A video or a recording says it is fetched whole and gone through, which can take a few minutes; it used to guess at a long text or a first text in a new language, over a YouTube link where neither was true.
- A video's playback copy beside its reader is now a second name for the part, not a second copy of it, and the recordings allowance counts those bytes once. Downloads yt-dlp left unfinished are cleared after a day.
- A YouTube video shown only in Israel, such as Kan's, no longer fails the whole upload when one of our connections comes out abroad: it is asked again on a fresh one. And the retry meant to skip YouTube's token service now does, so a bad token no longer fails every attempt with an HTTP 403.
- A reader with a long word list could fill the browser's storage for targum.page, and from then on every finish, mark and note was dropped without a word and gone after a reload. The library's cached list now makes way, a save that still does not fit stays for the page and in the browser's second store, and the failure is reported to us.
- A phrase can be kept on the daf in Rashi, Tosafot and Steinsaltz, as in the Gemara. A
  drag over a commentary's words drew no card, since the card looked only in the text's
  own cell. The phrase is kept under its line and its commentary, picked on the next
  visit and sent to the account, and its card stands over Steinsaltz's panel. Rashi under
  a verse on a Torah portion takes a phrase the same way once the portion is cut again.
- The Hebrew words you know show as known on the daf again. From 2026-12-01 to 12-03 a
  word marked on an amud took every word of its Rashi, Tosafot and Steinsaltz off this
  browser's Hebrew list, with nothing to say so, and since a sync asks only for what
  changed, the account never sent them back. Each browser now asks the account for its
  whole record once, which puts them back, and a page takes a word off another
  language's list only when it was taken off there.
- The arrows walk Steinsaltz. Opening his panel on a line (its number, or its mark on a
  phone) is where the walk goes on from, so the next ← is his first word and `[` goes
  back to Tosafot. Before, his column came after the whole Gemara and both margins, and
  the arrows went on in the Gemara. On a phone the sheet is walked in the order it shows
  Steinsaltz, Rashi and Tosafot, and shutting the panel under the walk no longer stops
  the arrows.
- The daf's Hebrew words have meanings. The Mishnah, Rashi, Tosafot and Steinsaltz's
  Hebrew had about one word in a hundred with a meaning on its card ("we found nothing"
  on הָאַשְׁמוּרָה); they now take the Talmud's hand tables and the meanings targum
  already holds, as a Hebrew card does on any other text, and nothing is bought. A word
  of the Gemara still never takes the cache: it gains the argument terms, the
  abbreviations and the meaning Steinsaltz gives the same word across the Bavli where
  that is his habit. A word written short (מתני׳) is never looked up as the word it
  spells. `targum talmud build --meanings-only` fills the built corpus where it stands,
  with nothing read or fetched again (design.md §12, "The daf's Hebrew words take the
  meanings targum holds").

- The daf no longer draws words over words on a desk. The Gemara's last lines could run
  down over the Rashi or Tosafot that goes on across the page under it: 10 of 77 amudim
  sampled, Berakhot 2a among them. The renderer was told line heights the page did not
  draw (31px and 21px, against 39px and 23px), and where one margin is short or empty it
  sizes the other from the comment alone. The columns' lines are now held to what the
  renderer is told, and the page measures itself as drawn and holds a margin down
  wherever the Gemara or the other margin still runs past it. `targum talmud relay` puts
  the new layout into the amudim already built, where they stand, in seconds rather than
  the four days of cutting them again.
- With Steinsaltz open on the daf, a word's card opens over his column and sheet rather
  than under it, where only its edge, "ignore" and Ask showed past the panel. Desk and
  phone; `targum talmud relay` carries it to the amudim already built.
- On a phone, a daf line's first words answer a tap again. The line number's thumb reach
  lay over its line's first row, so a tap on a word there opened Steinsaltz; it now
  stands on the number's own row and the gutter beside it.
- A Mishnah's or the Gemara's print head set `<strong><big>` rather than
  `<big><strong>`, or `מַתְנִי׳` in plain text, is read as a head. The Gemara after such
  a Mishnah had read as the Mishnah's Hebrew, and such a Mishnah as Aramaic.

### Changed
- Aramaic's own Alpha (design.md §12, "Aramaic's Alpha is a reader's, not a speaker's"):
  the chat explains in English and quotes only the text in place of talking it, a licensed
  Orthodox recording or a plain line saying there is none in place of a voice, no
  recording floors until a source exists, and ling-arc's read-through in place of David's.
  `stages.BARS` holds Aramaic to it; the badge does not move.

### Added
- Aramaic's lemmatiser has floors for the stage standard: its headwords against Open
  Scriptures' lexemes over the Aramaic of Daniel and Ezra (`scripts/eval_aramaic_lemma.py`),
  0.9346 precision and 0.4441 recall on 2026-12-02, floors 0.92 and 0.43. Aramaic's ladder
  is its climb of Targums, so the stage check no longer says it has none.
- Aramaic texts have levels. An Aramaic text is placed by the share of words a reader looks
  up alone, since the shelf's Aramaic has no punctuation and its "sentence" is a verse
  (design.md §12, "Aramaic is placed by its words alone"). `scripts/measure_difficulty.py
  --language arc --write` writes the measure into the catalogue.
- A word the Gemara writes short is written out on its card: א״ר gets "Written out:
  אמר רבי · Rabbi [so-and-so] said" and "אמר רב · Rav said" beneath it, ר׳ gets רבי and רב,
  and וא״ר the same with its ו put back on. Every full form the hand table holds is given,
  commonest first, and none is chosen, since the sentence decides. From the table written
  from Mielziner's key (1894), read off the page when it is built, so nothing is
  annotated again; a word with no mark, or one the table does not hold, gets no row.
  Aramaic's sixth hard spot (design.md §12, 2026-10-25), held to floors against 4,214
  places where the William Davidson Edition writes out a short form the Vilna text keeps
  (Berakhot, and Bava Metzia held out): 0.976 precision, 0.950 recall.
- An Aramaic participle's card says it is the present, as Aramaic uses it: "a participle,
  used as the present", under Present, so אָמַר reads "he says" and not, as a reader from
  Hebrew takes it, a noun or "he said". Read off the pointing when the page is built, for
  the peal's shapes (CָCֵC, CָCְCִין, CָCְCָא, CָCְCָן) and the derived stems' מְ־, מַ־ and מִתְ־,
  with a pronoun fused onto its end named ("“I” joined to its end", יָדַעְנָא) and the
  Talmud's קָא written onto it said. Aramaic's fourth hard spot (design.md §12,
  2026-10-25), held to a floor against Open Scriptures' participle tags in Daniel and Ezra:
  0.98 precision and 0.80 recall over every word. The fused pronoun and קָא have no
  published gold, and are not yet measured.
- The Gemara's argument terms say the move they make. On a page of the Talmud, a tap on
  מיתיבי, תא שמע, מאי טעמא, תיובתא or any of some fifty terms from the hand table shows a
  Move row on the card ("raises an objection", "brings a source", "asks a question",
  "answers the difficulty", "closes the exchange"), naming a term of several words whole
  (תא שמע · brings a source). A moves lens, on `q` and in the Aa panel from a second
  read, lights one move at a time, the term and never the clause after it. Read off the
  words when the page is built, so nothing is annotated again. A term whose move the word
  alone does not say (אלא, מאי, קשיא) is left unmarked, as are seven the published
  English renders as plain words too often (והא, כאן, לעולם, לימא, בעי, איני, שאני).
  Aramaic's seventh hard spot (design.md §12, 2026-10-25), held to floors against the
  William Davidson English's renderings over all of Berakhot: 0.956 precision and 0.869
  recall, 0.957 and 0.894 on the half held out. The Russian lines are drafts for ling-ru.

### Fixed
- Continue and welcome back call a shelf text by the name the shelf gives it, in the
  page's language: "Rabbi Akiva and his wife (Ketubot 62b:15–63a:1)" where the card
  read the citation its copy was built under (targum-internal#777, step 1).
- The Gemara's Mishnah and its baraitot are Hebrew by rule across the Bavli, not only in
  the story passages the hand table covers: a segment that opens with a baraita's
  formula and has not one Aramaic function word in it, and the Hebrew that goes on
  after it. Measured against the hand table, every segment it calls Hebrew is.

### Fixed

- `targum models fetch scripture` writes Klein's table again where it was chosen before
  shin and sin were told apart. It stopped at "already downloaded" as soon as the table
  existed, so the box kept the old choices (שָׁבַר "to look out") and the stamp beside the
  table was never read.

### Fixed
- The daf a reader builds for themselves carries Rashi, Tosafot and Steinsaltz. A build
  from a reader's own press keeps a commentary only in the text's own language, and the
  daf's commentaries are Hebrew beside its Aramaic, so a reader of English got the
  Gemara alone, laid out as a page of lines rather than the daf.


### Fixed

### Fixed
- A Talmud passage that crosses a page is read as one passage. The printer turned the
  page mid-sentence in Rabbi Akiva's story (`עד כמה | קא מדברת`) and in Kamtza and Bar
  Kamtza, and each page turn was a heading and a new page of the reader. A passage cut
  from the Gemara is headed once, and the segment the turn cut is joined to the one
  before it on both sides alike; a Hebrew segment beside an Aramaic one stays apart. A
  whole amud asked for keeps a heading each.

- An Aramaic word with a pronoun on the end is looked up whole. The ending is drawn as
  its own slice for the suffix lens, and a tap on the stem opened the card on the stem
  alone (אדרה as אדר) and marked only it; either slice now opens the card on the whole
  word and marks both.

### Fixed
- Two texts with one title no longer share a built copy. A catalogue row was built into
  a folder named after its title, so the five Taanit 23a passages ("תענית כג."), five of
  Bava Metzia 59b, and thirteen pairs of Russian scenes were each built into one folder,
  every build over the last: a reader opened one passage's Aramaic beside another's
  English. A row whose title another text shares is built into a folder of its own;
  every other row keeps the folder it has. `targum seed` sets the old mixed folders aside
  beside the shelf, never deleting them, and builds each text again.

### Removed
- The chanted Torah and haftarot (PocketTorah) are withdrawn: sources for Jewish texts are
  Orthodox Jewish only (design.md §12, 2026-12-01), and its readers were many volunteers,
  women among them. No build attaches it, `targum parasha leyning` refuses, the server
  refuses the files, and a portion already cut is served without its Chanted switch or
  credit. Rabbi Dan Be'eri's spoken reading stays and is what a portion plays.

### Changed
- A story passage is called by its story, with the passage after it in parentheses
  (David, 2026-12-02): "יוסף ואחיו (בראשית לז, א-יא)" where the row read "בראשית לז,
  א-יא", "Joseph and his brothers (Genesis 37:1–11)" in English, and the same in
  Russian. Every passage of the four Bible story sets, their Aramaic twins (which name
  their targum in the parentheses), both Talmud story sets and both Daniel sets; each
  script holds its stories' Hebrew names. The scripts' `--write` renames the rows.
  `targum seed` sets aside a copy built under a row's old title, as it does a mixed
  folder, so the shelf does not see two copies of one text.
- The English beside a Jewish text is an Orthodox translation, or none (David,
  2026-12-01, targum-internal#774). The twenty books of the Prophets and Writings that
  read JPS 1917, and the Jonah stories with their Aramaic twins, read the Koren Jerusalem
  Bible (CC-BY-NC). The Mishnah's English is chosen tractate by tractate in place of
  Kulp's Mishnah Yomit: the William Davidson Edition for 38, Silverstein's Mishna with
  Bartenura for Eduyot and Avot, and Sola and Raphall for Yadayim; the other 22 have no
  English. The Mishneh Torah's Gifts to the Poor and Rest on the Tenth read Touger.
  Etheridge's Targum Jonathan on the Torah and Pauli's Isaiah targum, neither translator
  Jewish, came off with nothing in their place. A Sefaria row with no English opens on
  its own text alone, with its words to tap and no English column, and is built free: no
  machine English is bought for it at a press, a seed or the reader's asking for the next
  chapter (`catalogue.english_withheld`). `targum english` brings every built copy into
  line with the catalogue's English, free and idempotent, and the deploy runs it before
  the rebuild so a credit never names an English the page does not show. A footnote with
  italics inside it is now read whole. `scripts/orthodox_english.py` rewrites a
  catalogue to match.

### Changed
- A Tanakh word's card says what it means from Rabbi Ernest Klein's Comprehensive
  Etymological Dictionary of the Hebrew Language (Carta Jerusalem, via Sefaria, CC BY-NC),
  no longer from STEP Bible, whose brief lexicon is Christian scholarship: meanings for
  Jewish texts come from Orthodox Jewish sources (design.md §12, 2026-12-01). The first
  definition of the entry is cut to a word or two by rule, `annotate/klein_changes.tsv`
  is the note of what targum changed, and the credit names Klein wherever one of its
  meanings shows. STEP Bible is named nowhere, and the box drops its old file at the
  next fetch. Klein covers 97.4% of the Tanakh's content words (98.4% of the 500
  commonest); where its entry cannot be named, or the word is a name, the card keeps
  Strong's.

### Fixed
- The Tanakh map's Read through now counts the sections you finish in a Torah portion, a
  haftarah or a daily page. Those readings are cut outside the library, so their sections
  were never counted; their verses are now read off their own pages, and every portion
  already finished shows its checks.
- The oven of Akhnai starts at the Mishnah it argues over (Bava Metzia 59a:12), not
  mid-story, and that line is read as Hebrew. Rabbi Yochanan's saying at Gittin 56a:5 is
  read as Hebrew too.
- A Tanakh word spelled with ש no longer takes the meaning of its shin or sin twin from
  Klein: שָׁבַע is "to swear", not "to be sated", and שָׁבַר "to break". 42 hand fixes in
  `klein_changes.tsv` cover common words whose first sense in Klein is not the one the
  Tanakh uses.
- The last Aramaic twin of David and Goliath says what the ־אָה and ־אֵי of a people's
  name are, not that both are the ־א of "the". Three Bible stories no longer quote a word
  with a dagesh in its first letter that it does not carry.
- `targum english` takes a replaced English's alignment away with it, and
  `scripts/orthodox_english.py` prints a row whose English it cannot name and goes on.

### Added
- The daf, laid out as Vilna printed it: Berakhot 2a–2b in the reader, the William
  Davidson Edition's pointed Gemara down the centre with Rashi and Tosafot in its margins
  (daf-renderer, vendored, MIT), every word a card. A Gemara word goes to the Aramaic
  list; a Mishnah, Rashi or Tosafot word to the Hebrew. A line's number opens Steinsaltz's
  Hebrew and the English beside it, and a tap in a comment lights the words it quotes.
  The Gemara's meanings are Steinsaltz's own bold spans and a hand table, never bought or
  written by a model: 23.1% of 2a–2b's Gemara words had a meaning, now 47.9%. The moves
  lens lights the argument's terms one move at a time (`o`). `scripts/file_daf.py`
  files the row (targum-internal#775).
- The Bible stories for beginners in Aramaic: the same 53 passages in the same four sets
  and order, each in the targum read beside its book, with the Hebrew row's English:
  Onkelos (Torat Emet, CC-BY-NC) for Genesis and Exodus, Targum Jonathan for I Samuel
  and Jonah and the targum to Ruth (Mikraot Gedolot, public domain). Each line names one
  or two Aramaic words in its verses and the Hebrew they stand for. A targum of the
  Prophets or the Writings now pairs with its book's English by numbering, as Onkelos
  does (targum-internal#772).
- Bible stories for readers starting on biblical Hebrew: four sets on the Tanakh shelf,
  53 passages of 4 to 14 verses from stories most readers know from English. They are
  the Exodus and David and Goliath; the garden of Eden, Cain and Abel, the creation,
  the flood and Babel; Joseph and his brothers; and Ruth and Jonah. Each passage has its
  book's own English beside it and a line naming a word or two to notice. The sets go
  easiest first by targum's own count: the share of words among the Tanakh's 480
  commonest lemmas or met in a story before (targum-internal#772).
- Four more stories from the Talmud, the ones it quotes in the Hebrew of the Mishnah:
  Honi's rain, Elazar ben Durdaya, Hillel and the convert, and the oven of Akhnai, in
  thirteen short passages after Four stories from the Talmud. A segment of the Gemara
  can be marked Hebrew (`sefaria.HEBREW_IN_TALMUD`), where it is Hebrew but for a formula
  word or two, and is then read as Hebrew and its words saved to the Hebrew list; a
  segment with an Aramaic sentence in it stays Aramaic. A block marked Hebrew inside an
  Aramaic text is now read by the Hebrew lemmatizer rather than left plain, which the
  Kaddish's closing line gets too when Aramaic texts are next re-annotated
  (targum-internal#771).
- The Gemara, pointed: an amud of the Bavli is read from Sefaria's William Davidson
  Edition as `sefaria:arc:Shabbat 31a:5-9`, the Vocalized Aramaic beside Steinsaltz's
  English, segment for segment, headed by its page as a printed Gemara names it
  (`שבת ל״א.`). All 37 tractates, CC-BY-NC, so it is on the shelf through the commons.
  The first set from it is Four stories from the Talmud, eight short passages the Gemara
  tells in its own Aramaic: Honi's seventy-year sleep, Rabbi Akiva and his wife, Rabbi
  Yochanan and Resh Lakish, and Kamtza and Bar Kamtza (targum-internal#761).
- From the Aramaic side, a Torah portion reads Onkelos as the text, at full size, and the
  verse number shows that verse's Hebrew under it. The Library's Aramaic side opens its
  portions this way, and Onkelos on each of the five books now opens its portions rather
  than a book to build. Every other door opens a portion as before (targum-internal#770).
- Jewish texts under CC BY-NC can join the shelf now that targum is a free commons: the
  Sefaria and siddur fetches take exactly CC-BY-NC beside public domain, CC0 and CC-BY,
  and still refuse ShareAlike, NoDerivatives and unknown licences. Onkelos is read from
  Torat Emet's edition, the same text Sefaria now credits to it, so the rest of the Torah
  in Aramaic can be built again (targum-internal#758, #759). A Support targum link sits in
  the foot and on /about once `TARGUM_DONATE_URL` is set; a gift unlocks nothing.
- Three stories from Daniel on the Aramaic shelf, a short passage at a time: the lions'
  den, the fiery furnace and the writing on the wall, nine passages of 7 to 14 verses,
  all of them Aramaic, each with the English the `daniel` row reads and a line naming a
  word or two to look for (targum-internal#757). And a second set to read after it,
  Nebuchadnezzar's dreams: the statue (Daniel 2, from where the book turns to Aramaic)
  and the tree (Daniel 4), in eight passages.
- The Aramaic shelf has the Aramaic of the prayers, as a set read in order: Ha Lachma
  Anya, Chad Gadya, Yah Ribon, the Mourner's Kaddish, the Kaddish DeRabbanan and Brikh
  Shmei, each beside its English, with a line naming a word or two to look for. The first short texts
  on that shelf, for a reader who knows Hebrew and no Aramaic (targum-internal#757). The
  Haggadah is public domain beside Sefaria's CC0 English; the siddur is Metsudah, CC-BY
  on both sides. Nothing is written: a row is the edition's own segments, with the
  instructions and the other days' wordings left out. The hand table learned the
  prayers' words, so 82% of them are glossed, up from 43%.

### Fixed
- A text written in Aramaic in its own right is measured past its maqafs: דִּי־בְרָא was
  read as one word and every mark after a maqaf sat a letter early. Onkelos is printed
  without one, so nothing on the shelf read differently; the Kaddish is the first that
  would have.

### Added
- An Aramaic verb's card names its stem, as a Hebrew verb's names its binyan: פְּעַל,
  פַּעֵל, אַפְעֵל, אִתְפְּעֵל, אִתְפַּעַל or שַׁפְעֵל, pointed, with what it usually does after a
  middle dot ("פַּעֵל · often doing it actively or with force"). Read off the pointing when
  the page is built, for the verbs the hand table knows and the reflexives and shafels
  whose front says so; a word that is not known to be a verb gets no row. Aramaic's fifth
  hard spot (design.md §12, 2026-10-25), held to a floor against Open Scriptures' stem
  letter in Daniel and Ezra: 0.95 precision over every word.

### Fixed
- The Aramaic state lens no longer lights verbs and particles as the construct: the
  imperfect in ־ֵי behind ו or ד (וְאֶמְחֵי, דְיִמְחֵי), the ithpeel (אִתְגְּלֵי), the shafel
  (שֵׁיצֵי), a people's plural in ־ָאֵי (מִצְרָאֵי, "the Egyptians"), כַּד, אִם, לֵית, the
  numbers and the ordinals. Read by hand over Onkelos Exodus: 200 fewer lights, none of
  them right; on Daniel and Ezra the construct's precision goes from 0.94 to 0.96.

### Added
- The Aramaic state lens shows the absolute and the construct as well as the emphatic,
  one at a time, from its menu or by `x` (design.md §12, 2026-10-25). The absolute is
  the plural's ־ִין, with no "the"; the construct is "of": בְּנֵי, יוֹמֵי, כָּל, and a noun
  before the emphatic or a name. Each is lit only where the form says so: a singular
  absolute looks like its construct and stays plain. 0.90 and 0.94 precision on the
  Aramaic of Daniel and Ezra (`arc-state/2`).
### Changed
- Onkelos's commonest unanswered words have a meaning from the hand table now
  (2026-11-24): 269 forms of 198 words, such as עוֹפָא "bird", תֵּבוֹתָא "ark" and חֶלְמָא
  "dream", which went to the dictionary by spelling. Forms that are two words at once
  stay out. The Aramaic annotator is `aramaic/2`, so every Aramaic text is read again
  once, on the next deploy; no Hebrew text is.
- The Onkelos-to-Hebrew word alignment, built and not yet shown (targum-internal G3,
  design.md §12, 2026-10-25). Learned from the Torah's 5,846 verse pairs with no model,
  and drawn only where both directions agree: 75% of Onkelos's words get a counterpart,
  the poems mostly none. The card waits for ling-arc's 300-verse gold and a floor;
  `scripts/eval_onkelos_align.py --sheet` writes the sheet to read.

### Fixed
- "A first week of Onkelos" is on the Aramaic shelf as well as the Hebrew one
  (2026-11-24). Its seven passages are Torah cut with Onkelos beside them, filed as
  Hebrew, so a reader who chose Aramaic never found them. A row in a collection behind
  the targum door now counts as Aramaic too; a Torah book outside one still does not.
- A text of your own can be deleted from its own page (bug report, 2026-11-23). A
  reader looked for Delete beside Save for offline, and it was only under the ⋯ on Your
  targums, which a desk draws on hover. The same press: to Trash, with Undo in place.
- A Hebrew recording's previous and next links read each part's clock from start to
  end (bug report, 2026-11-23). The part's name went into the pager bare, and in a
  right-to-left line "1:35:48–1:50:45" showed as 1:50:45–1:35:48. The next-up link
  and the print sheet's label were the same and are fixed with it.
- A photographed or PDF page's printed number is left out of the text, and so is a
  paragraph the reading began and then read again from the start (bug report,
  2026-11-23). A reader's book was called "3", had "4", "40" and "47" as headings,
  and gave one paragraph's opening words twice (`ingest/pages.py`). A chat keeps a
  message that is only a number. New uploads only: a book already built keeps its text.
- Pictures of one text go up in the order their names count, numbers read as numbers,
  not in the order the file picker hands them over (bug report, 2026-11-23). Nine pages
  sent from a phone, named …104 to …112, arrived 107, 108, 104, 105, 106, 109, 112, 111,
  110 and were read so, with the chapter's opening third (`bring.js` `inNameOrder`).
- ru.wikisource's apparatus after a work is cut off: its editors' notes, an edition's
  commentary and the key to its abbreviations (2026-11-23). Стрекоза и Муравей came
  with 464 words of commentary and Демьянова уха with a Soviet academic edition's notes,
  neither of them the work nor in the public domain where the work is. The fetcher is
  `wikisource/6`; none of the 42 wikisource texts on the box's shared shelf has such a
  section, so none of them reads differently.
- A pointed upload with a page read without its marks gets that page pointed (bug
  report, 2026-11-23). A photographed children's book came back with one page's five
  paragraphs bare between pages pointed throughout, and they stayed bare: a text that
  mostly carries its own pointing was taken for a pointed edition, so no diacritizer
  ran. Now, in a text a model read off photographs, a sentence with not one mark on
  it is pointed by the diacritizer and marked as the machine's; what the page itself
  pointed, wholly or in part, is never touched (`vocalize.wholly_bare`,
  `models.read_from_pictures`). A text read from its own file keeps its bare lines:
  39 Ben-Yehuda pages carry one each, on purpose. `rebuild --words` mends the
  photographed books already on the box at the next deploy.
- A podcast or video made a part at a time no longer slows down with every part
  (David, 2026-11-23). Each part moved the text's fingerprint, so the vowel points and
  the dictionary forms of every part already heard were made again: part 8 of a
  two-hour podcast took 27 minutes on the box, nineteen of them at "Adding vowel
  points", for eleven minutes of audio, and every part after it would have taken longer. The diacritizer
  and the lemmatizer are now asked about new sentences only, and what they said about
  the rest is kept (`Build._pointing_kept`, `Build._words_kept`, `Annotation.fingerprints`).
  An annotation from before carries no fingerprints and is read whole once.
- A part's build is named by its recording and its part, "… · חלק 9", where it had no
  name: the waiting card's "Yours, ahead of it" drew a bare Cancel on an empty line for
  each part queued (David, 2026-11-23).

### Changed
- A row in Your targums says how much of the text you know as a figure, "62% known"
  («Знаю 62%»), where it drew a green bar (David, 2026-11-23): a full bar read as
  finished, or as how far through the text. A text still being built keeps its bar.
- How to mark a word Known by ear moved from Your Progress to Your Words (David,
  2026-11-18; design.md §12): "Know a word when you hear it but not when you read it?
  Open the word and press Known by ear." stands as a quiet note under the list's head
  while no word is known by ear, and goes after the first. Your Progress keeps the
  "{n} known by ear" figure and drops the line under its totals, and the note explaining
  "learned on targum" is gone; the label stays. `progress.ear.start` and
  `progress.count.learned.note` are retired; `lists.ear.tip` is new, its Russian a draft
  for ling-ru.
- Home's Continue drops a text the reader has finished (David, 2026-11-20;
  targum-internal#695, #703 P2-16; design.md §12, "Continue is for unfinished reading").
  Finished is what the shelf's row already says Finished: every part recorded in
  `targum:docs`, or the whole marked done. A finished text no longer sits there saying
  "Pick up at chapter 4" over its last chapter, and there is no "Read again" card. With
  everything finished Continue is not drawn and the suggestion stands, labelled "One to
  try next"; "Nothing here yet" stays for a reader who has opened nothing. No new strings.
- The noun table (#697e) files a Hebrew word under its headword only where two checks
  pass (targum-internal#755, from ling-he's read of targum#1323). `lemma_check` 8, a free
  recount: no rename, no `SCHEMA_VERSION`.
  - An adjective's headword must be an adjective. Wikidata files a people's adjectives
    under its country, so a headword with no final י that the table gives a masculine
    plural in יים is a place, not the adjective (`nouns.nouns_of_nisbas`, 207 of them:
    אירופה, צרפת, רוסיה, טורקיה). Only פורה and בוכה, adjectives in ה, are spared
    (`nouns.ADJECTIVES_IN_HE`).
  - The spelling on the page must be a form of the new headword: the headword, a form
    the table files under it, or the headword with a noun's or an adjective's ending and
    any possessive, perhaps without a ו or a י the headword spells (באזניו, החפשית), but
    never with one it lacks. A pointed word is read in plene spelling first
    (`nouns.plene`), so הַדַּיָּנִים "judges" is no form of דין and שְׁמֹנָה "eight" none
    of שמן; a י the article doubles (הַיְּלָדִים, שֶׁיְּלָדָיו) is one י. Three spellings
    with a letter their headword lacks were read one by one and are let in by name
    (`nouns.SPELLED`: הבטלונים, לעיזים, הסלולאריים), since a rule would let unpointed
    שמונה back under שמן.
  - Re-measured over the laptop's 483 Hebrew texts: 2,502 tokens change instead of 2,556.
    The 54 that no longer change hold 34 of the 43 ling-he found inherited wrong, and 13
    more wrong ones the read had passed (כְתֻבּוֹת under כתבה, מְעֻוָּת under מעה,
    נְסָכֶיהָ under נס, וְכִיְּרוֹ under כירה). 14 wrong ones are left of 2,502 (0.6%,
    from 1.9% as ling-he counted, 2.4% with the 13). 7 right changes are lost, where
    DICTA's lemma was another word that happened to land on the right meaning
    (ריקניות 4, תמהון 2, פגימה 1).
- Meanings of Hebrew words in Hebrew are offered (targum-internal#538, David 2026-11-19):
  `accounts.MEANINGS_OPEN` is `{"he"}`, so "Meanings of Hebrew words" shows on Your
  languages, off until a reader chooses it. ling-he's three fixes come first:
  - `names_itself` catches the headword with an ending (עצם in «עצמו») on a head of three
    letters or more, and a short head gains no false hits.
  - The prompt rules out a word of the same family where a plain word exists, and any
    note on grammar or context.
  - An inflected form is defined as its dictionary form, or left empty.
- Russian function words are glossed from a hand table, `annotate.closed.RUSSIAN`
  (targum-internal#712).
  - **The problem:** a meaning is filed once a lemma and shared, and a function word's was
    decided by the first sentence a reader tapped it in. Every как said "however
    (concessive)", уж "already; grass snake", and пора "it's time" under "с тех пор".
  - **The table:** 198 of the commonest pronouns, prepositions, conjunctions,
    particles and grammatical adverbs, in English, for ling-ru to read.
  - **Where it applies:** it comes before anything bought, in the glossary a build or a
    free rebuild writes, and on the card's `/gloss`, which answers it at once and never
    buys or claims.
  - **What it doesn't touch:** content words keep their bought, sentence-grounded senses.
- Every meaning `/gloss` buys goes through the rails (David, 2026-11-19; qa on
  targum#1335). A buy is a job row of kind `gloss`: targum pays (a `gift`, as a word
  said from its card is), it is claimed against the box's daily ceiling through
  `Library.claim_turn`, and it is settled to what the call cost, so the ceiling and the
  ledger see it. It is reserved at one word's ceiling (`gloss.one_word_estimate`). A tap
  the cache answers (held, grounded, or settled as no meaning) claims nothing and writes
  no row (`gloss.would_buy`). A refused claim buys nothing: a held bare meaning is still
  answered, and otherwise the rail's own sentence is. The hourly limit per account is
  unchanged.
- A chat turn's cards come back after a restart (targum-internal#735). With the live
  feed gone (a deploy restarts the service), `/chat/turn` and `/chat/stream` answered with
  the words alone: what a news search found, a quote and a set were drawn nowhere, though
  a conversation opened again had them. Both now read them back from the stored turns,
  and the stream sends each as its own event before the closing one.
- The portion page is finished to §14 (targum-internal#409, slice 3; design.md §12,
  2026-11-19).
  - **PDF:** Download PDF is named in words beside its glyph, never by a tooltip alone.
  - **Rows:** each aliyah's number is said inside its row for a screen reader.
  - **Once every aliyah is read**, the press is "Read it again from aliyah 1".
  - **A reading with no chanted recording** (a festival's) says so once.
  - **An Exodus portion built without Rashi** says "Rashi on Exodus comes before Shemot.",
    read off the built reader, so the line goes when December's rebuild lands.
  - **A row with nothing built behind it** says "Not ready yet" and is not a link.
  - **Subscribe** says when it is still saving past three seconds, when it did not go
    through, and when it was pressed offline.
  - The Russian is drafted for ling-ru's first pass.
- Paddle refunds are applied as the Terms of sale say (clause 9, approved by David
  2026-11-19). `adjustment.created` and `adjustment.updated`, with action `refund` and status
  `approved`, are now handled (`billing._refund`):
  - **A top-up's refund** takes back its credits, as far as they are still unused, and never
    below nothing (`Library.top_up_left`). The take-back is recorded as a row of minus
    credits in `credit_grant`, keyed on Paddle's adjustment, so the same refund said twice
    takes back once. A partial refund takes back the same share of the credits as it is of
    the $3 a unit cost, where it is in US dollars; in any other currency it takes nothing
    back and is logged for the operator (`review`).
  - **A Plan payment refunded in full** ends the Plan at once, recorded as a cancel is
    (`plan_ended`, the paid period trimmed), and asks Paddle to cancel the subscription
    `immediately` (`billing.cancel(at_once=True)`) so it does not renew. A partial refund
    of a Plan payment ends nothing and is logged for the operator.
  - Anything else (pending, rejected, a credit or a chargeback) changes nothing.
- A story's English is the one written beside it in its file, never bought
  (`pipeline._story_english`). A box build of a `story:` text fell through to the machine
  and would have paid a cent or two for an English it already had (builder-2's note on
  the French A2 ship, 2026-11-19). A paragraph's English goes one to one onto its
  sentences where it cuts into as many, and otherwise sits whole on the paragraph's
  first sentence.
- A meaning in the language itself never writes the word itself (targum-internal#538,
  ling-he's read of 2026-11-16). The prompt says so in plainer terms, and a definition that
  still writes the headword is not filed, so the card keeps the meaning in the reader's
  language. A form the model cannot place comes back empty, and the prompt now says that
  no note about a form ever goes in the gloss. `scripts/meanings_itself_read.py` counts
  what it dropped.
- The Privacy Notice no longer lists "whether it is paid monthly or every three months"
  among what the Controller keeps about a plan (David, 2026-11-19): Plan is monthly only.
  No other word changes. `LEGAL_CHANGED` is 19 November 2026, because the 18 November
  text is already published and the date is the day the pages last changed.
- A paid Plan's 480 credits run per month of the Plan, from the day it began, not per
  calendar month (David, 2026-11-19; Terms of sale clause 2). `Store.month_window` cuts
  the months from Paddle's paid periods (`plan_period`): a Plan begun on the 15th resets
  on the 15th, one begun on 31 January resets on 28 or 29 February and then 31 March, and
  a period longer than a month is cut into months from its own start. `claim`,
  `claim_set`, `claim_turn`, the quote, the refusals' "they reset on", the account page,
  the chat's `my_hours` and the top-up ledger (`grant_seconds`) all read it, through
  `Library.month_from_for` and `month_ends_for`.
  - **Unchanged:** Free, comped beta readers and the operator keep the calendar month in
    UTC. A Plan reader between periods also keeps it, from where the last period ended,
    so the paid days count once.
  - **One thing moves:** a month that was part Plan and part Free is now two months, the
    Plan's and then Free's, instead of one calendar month with a prorated allowance.
  - **The Free parts of one calendar month share one Free allowance**, however many paid
    periods cut it (qa on targum#1334). Subscribing and being refunded at once used to
    hand out a fresh 60 each time. `Store.free_used_earlier` takes the month's earlier
    Free use off the Free part after a period, and the top-up ledger counts the parts as
    one month.
  - **Still calendar months, as they should be:** a subscription's monthly cap, the grow
    round's cap, Anki's sounds and the subscriptions mail.
- The Hebrew root lexicon a deploy ships is named in `deploy/roots.pin`, so moving it on is
  a reviewed change rather than a symlink on the laptop. It now names
  `roots-he-2026-11-18b.json` (10,592 lemmas; targum-internal#592): 247 more words have a
  root, and 94 roots change. A language with no line
  ships `~/.targum/roots-<language>.json` as before, and `TARGUM_ROOTS_HE` still names a
  file outright. The deploy prints which file it took.
- Taking money no longer needs a quarterly price (`billing.REQUIRED_PRICES`: the month and
  the top-up). Plan is monthly only and the box names no quarter, and `configured()` still
  asked for one, so with plans on every pay press, top-up and Manage would have stayed off.
  Found walking the Paddle go-live checklist (2026-11-18). The billing tests now run as the
  box is, with no quarter named.
- The level card's footnote drops "A guide, not a placement." (David, 2026-11-18): "Ulpan
  classes in Israel go from aleph, for beginners, to vav." and "The European scale goes
  from A1, for beginners, to C2." Russian drops the matching sentence. The `ladder.note`
  that `my_progress` hands the chat and the connector says "The ladder's name only, never
  the reader's level." instead, so it is a model's label and not the page's dropped line.
- A meaning the model answers with a mark it added itself, `עשה (verb)` for עשה, is filed
  under the form it was asked for (`gloss.answered_for`, targum-internal#538). Asked for
  the bare form, the model added a mark from the prompt's list on seven of eleven common
  Hebrew words in the 2026-11-18 diagnosis ($0.04); `filed_as` matched none of them, so each
  was paid for and dropped, and a third of the in-language read showed no meaning. A batch
  that asked for the marked form itself keeps it.
- A Hebrew noun's plural or an adjective's feminine or plural that DICTA gave as its own
  lemma is filed under its headword, so the card finds its meaning: עצים under עץ, לירות
  under לירה, מלאה under מלא (targum-internal#697e, from ling-he's analyser read).
  - `annotate/nouns.json.gz` (98 KB, CC0): Wikidata's lexemes, the same source as the
    verb tables, written by `scripts/hebrew_nouns.py`. It maps a noun's plurals and an
    adjective's feminine and plural forms to their one headword, and only where the form
    belongs to one headword, is no Hebrew headword of any part of speech itself (חנות,
    מלכות, חיים and מים stay), is no construct form (על גבי), and ends as an inflection
    does. A noun's feminine singular is never reduced: חברה is more than חבר's.
  - Measured over the laptop's 483 Hebrew texts: 2,802 of 320,723 noun and adjective
    tokens change, across 495 spellings. Every spelling was read, and the ones the table
    gets wrong in context are kept as DICTA gave them (`nouns.KEPT`: ימות, אמהות, אמות,
    שניים, רבות, לחיים, בעלים and a few more). צעירה stays: it is a noun of its own.
  - ling-he's read of the change list (2026-11-20) kept 21 more, 76 tokens the table
    filed under another word's headword: בימות ("in the days of") under בימה, שתות ("a
    sixth") under שת, ארבות under ארבה "locust", שבלים under שובל, חטים, טליות, כנים,
    חכים, חיצים, חצים, גבים, הלנות, עונות and a few singles. The change is then 2,556
    tokens, and 1.9% of them are wrong, nearly all where DICTA's lemma was already
    another word's.
  - `lemma_check` 7 and `occurrences` 17: a free recount at page-build and count time.
    No annotator rename, and `SCHEMA_VERSION` is untouched. The root stays, since a
    plural's root is its singular's. A headword with no meaning bought yet gets one at
    the next `rebuild --gloss`, a few cents.
- "Tell us" is "Send feedback" to readers, «Отправить отзыв» in Russian (David,
  2026-11-17): the account menu's row, the box's title, the reader's ⋯ row and the press
  on every fault panel, all `fault.tell-us`. Code, routes and the back office keep
  "Tell us"; the Privacy Notice keeps its wording until David changes it.
- The back office is six pages under one bar, Overview, Readers, Waitlist, Traffic, Shelf
  and Operations, each at its own address under `/back-office`, with one reader's credits
  at `/back-office/readers/<id>` (design.md §12, 2026-11-17, PR 2 of the back-office
  plan). What each page shows is moved, not changed: Follow up, Tell us, the weeks and
  the reach on the Overview; Accounts and the thirty days on Readers; the waitlist, its
  counts and the door on Waitlist. The old `?who=<id>` redirects to the reader's page.
  Every address under `/back-office` passes one door: the holding page signed out, 404
  for a reader who is not an admin, and `no-store` on every answer. The bar is plain
  links, so `backoffice.js` is gone.
  - The searches are `bq` and `bwq`, not `q` and `wq`, and what a press said no longer
    names an address: both ride in the address, which the proxy writes into
    `targum.log`. `deploy/Caddyfile` deletes `bq`, `bwq` and `said` from both logs;
    `deploy.sh` does not ship it, so it waits for David to apply it on the box once.
  - Every press under `/back-office/` is refused 403 unless it comes from the same origin
    (`Sec-Fetch-Site: same-origin`, or by `Origin` where a browser sends no
    `Sec-Fetch-Site`). A sibling name under the domain counts as the same site, so
    SameSite=Lax alone would have sent the admin's cookie (qa on targum#1308). When a
    press fails, its reason goes to Incidents. The page says only that it did not go
    through. The Caddy filters also delete the old `q` and `wq` for now.
- Clause 3.6's own legal basis, Article 6(1)(b), and the way to stop and erase the
  recording now come straight after its own purposes, and the operator's view, with its
  6(1)(f), after them (David, 2026-11-18: "Yes, move it"). No word changes;
  `LEGAL_CHANGED` stays 18 November 2026, since nothing deployed in between.
- The waitlist keeps what the Retention Schedule says (PR 6 of the back-office plan,
  2026-11-17). An address that never confirmed is deleted thirty days after it last asked,
  with the link it tried on the front page: `Store.sweep_unconfirmed`, run at start-up in
  `Store.sweep` and nightly beside the departed accounts' purge, logging a count and never
  an address. Nothing confirmed or let in is touched. The Waitlist page shows "waiting to
  be let in" first, keeps those who confirmed (or left, or were turned off) in view, and
  folds the unconfirmed under "Unconfirmed (n)", paged on their own (`upage`), beside
  "Let in (n)".
- The Privacy Notice and the Data Retention Schedule say what the back office shows, in
  David's words (approved word for word on 2026-11-17; PR 1 of the back-office plan).
  Clause 3.2 now names the counts, dates, languages, credits and their cost, and the
  titles of library documents the operator may see, and that nothing a reader brought is
  shown. Clause 3.6 adds the operator's per-account view of lookups, listening, words
  read and practice. Clause 3.7 counts how many were active on each day and in each
  language. A new schedule entry deletes an unconfirmed waitlist address thirty days after
  it asked. `LEGAL_CHANGED` is 18 November 2026.
- The back office's Overview is one desk screen of figures (design.md §12, 2026-11-17, PR 3
  of the back-office plan). It has four rows:
  - Needs doing: feedback waiting, follow-ups due, open browser faults and incidents in
    24 hours, each linked.
  - Active: readers today, in 7 days and in 30, with a bar a day, plus new accounts with
    twelve weekly bars.
  - Funnel: the beta and the last four weeks, each step "n of m", ending on days 8–14
    (`WEEK_TWO`).
  - Spend: the box's last 24 hours against $40, summed as `Store.claim` sums it
    (`box_spent`), then the month with daily bars, readers' credits by kind, and readers
    over $7 of their $10 a day, each linked to their page.
  Every "today" figure and window is said against yesterday and the same day last week.
  Operator, admin and test accounts are counted nowhere, save in the box's spend. Follow
  up and Tell us stay below the figures; the full weekly table and the reach fold under
  one `<details>`. `overview_store` reads a bounded span of days, with new indexes on
  `word.at`, `doc.opened`, `doc.updated` and `day.day`, and is under 300 ms at 5,000
  accounts. A fifth row, Languages, counts readers active, texts opened, minutes played
  and builds per language over thirty days, drawn only while `NOTICE_ALLOWS_LANGUAGES` is
  on (clauses 3.2 and 3.7 as amended, #1311).
  - A press under `/back-office/` with `Origin: null` and no `Sec-Fetch-Site` is refused
    403 too (qa on targum#1308).
- The French chat contract keeps spoken French as written (version 2,
  `hebrew.FRENCH_CONTRACT_VERSION`). The first French chat eval (2026-11-17, $1.78, David's
  go) "corrected" two spoken lines in the recast, *je sais pas* and *j'ai jamais vu ça*,
  each with a `~ ` line, against D5. The contract now calls a negation without *ne*,
  *on* for *nous*, *ça* and *y a* register, kept in the recast with no `~ ` line, and
  says the full negation is for its own lines only. It also names the visiting-people
  calque (*j'ai visité mes parents*), the one error of twenty the run kept.
  - The run's seven rows are committed, recorded as `chat-contract`: the contract before.
    `scripts/eval_chat_fr.py` now records under `chat-contract/fr2`, and the seven
    `fr-cases` floors hold that system. So the first run is history and breaches nothing,
    and French counts its chat evals once version 2 is run (not run; it waits for David).
  - Version 2 also says a spoken line's own mistake is still corrected, and that a line
    with both keeps its register (*j'ai pas allé* becomes *je suis pas allé*). The case
    file gains two lines to test it: *si j'aurais de l'argent*, and *j'ai pas resté*,
    which is fixed only as *je suis pas resté*. That makes 42 cases, and the dry run
    prices it at about $2.05, at most $2.42. None of the contract's examples is a case.
  - A test pins the contract's text to its version (one hash per gloss), so an edit that
    does not move `FRENCH_CONTRACT_VERSION` fails CI.
- The practice cache (`practice.json`) records the spots it was counted for
  (`practices.spots_key`), and a file counted before a spot was registered is counted
  again on its next read (qa on targum#1295). Every text built before a new practice
  landed now gets it, with no `VERSION` bump for each practice's PR to fight over. The
  recount is free: it reads the annotation already on disk.
- The committed shelf snapshot, `evals/shelf.json`, is the box's measure of 2026-11-16
  (David). Modern Hebrew B1 now clears its floor at 177 texts and 80 recordings, and the
  only Beta shortfall is A2, at 80 texts of 90. `stages.KEPT["he"]` names that gap and
  keeps its review date, 2026-12-31; design.md §12, "The floors count modern Hebrew",
  carries a dated line for it. The snapshot also carries B2, C1, C2 and Past C2 beside
  B2+, and French's rows as the box has them.

### Added
- Aramaic's first hard spot is covered: the emphatic state, the ending ־א that says "the"
  (אַרְעָא, "the earth"). Read off Onkelos's pointing (`annotate/aramaic_state.py`), lit by
  a new lens on Aramaic pages (`x`), and scored against Open Scriptures' state letter in
  the Aramaic of Daniel and Ezra: precision 0.913, recall 0.893, with floors. Aramaic's
  seven hard spots are listed in `stages.HARD_SPOTS` (design.md §12, 2026-10-25).
- Aramaic's ד־ and ית, on one lens that shows one at a time (`d`): ד־ only where the
  annotator already took it off a word it knows, or דִּי itself. Against Open Scriptures'
  דִּי in Daniel and Ezra: precision 0.983, recall 1.0.
- Aramaic's pronoun endings (עֲלוֹהִי, בְּנָךְ, יָתְהוֹן) on the suffix lens (`e`), the ending lit
  and the stem plain. Second and third person, read off the pointing: precision 0.959,
  recall 0.970 against Open Scriptures' suffix codes. Three of Aramaic's seven hard spots
  are covered.
- `scripts/voice_scenes.py` gives the director 4,096 tokens of answer: 1,024 ran out near 80
  turns, and French's A2 scenes run to 72. Only what is written is billed.
- `how_much_i_understand`, a connector and chat tool under the `record` scope
  (targum-internal#750, David 2026-11-18; design.md §12). A reader's own model gets what
  Your Progress measures: the percentage on each yardstick, the commonest words not known
  yet with their held meanings, and what knowing the next 500 to 3,000 would make it.
  News, or the list named, also sends its last 26 weeks and 25 words. Facts only: targum
  forecasts nothing. Hebrew only; another language answers that it is not measured.
- Russian and French yardsticks (targum-internal#752; design.md §12). Each language gets
  conversation and news lists of its own, filed `ru:conversation`, `fr:news` and so on
  (`registers.picker`), written as `yardstick-ru-conversation-v1.json`, and never read
  off Hebrew's counts. `tables snapshot` writes them once their counts cross the floor;
  the box's nightly Russian news count already feeds `ru:news`. `tables count-corpus
  --language ru` counts an outside corpus with the local Russian reader, never the model.
  French is refused there: its words are read by the model, and a count never spends.
  `how_much_i_understand` and the Progress card measure a Russian or French reader on
  their own lists once one is on the box, titled "How much Russian you understand" /
  "How much French you understand" (new strings, Russian by ling-ru's first pass).
- The back office's Readers table (design's plan, 2026-11-17, PR 4). It shows every
  account but staff (the operators, admins and test accounts).
  - **Columns:** address, plan (Plan, "Beta until March 4" or Free), last seen (the
    last thing that moved or the last session), a 14-day sparkline, texts, words saved
    and learned, credits "32 of 480", spend $, languages and flags.
  - **Order:** last seen first, or newest, words, texts, credits, spend or flags.
  - **Search and filters:** searched as `bq`; filtered by language, active in 7 or 30
    days or not, follow-up due, flagged (2+) and plan.
  - **Paging and method:** fifty a page by GET, no script.
  - **The languages column and its filter** are drawn only once the Privacy Notice's
    clause 3.2 says the Controller may see an account's languages:
    `NOTICE_ALLOWS_LANGUAGES` beside `LEGAL_CHANGED`, False until the Notice PR sets it.
    The filter offers only languages readers read in.
  - **Speed:** at 5,000 accounts every order and filter answers in well under a second.
    Last seen is one grouped join, not four subqueries a row.
  - It replaces the Readers page's Accounts table and its thirty-day strip.
- `scripts/build_roots.py --split N` re-asks a request that ran out of tokens as parts
  of N rows. The parts merge back into the run's own request, and every part's tokens
  are counted (targum-internal#592). Rows 7700–7799 of the 2026-10-31 Hebrew run went
  this way, at $0.62. `root_lexicon.score_against_wiktionary` scores a Hebrew lexicon
  against Wiktionary under the gold set's weak-letter rules.
- One reader's page in the back office, `/back-office/readers/<id>` (design's plan,
  2026-11-17, PR 5). Its sections, in order:
  1. Who they are: plan, joined, came from, last seen, leaving, and Write or Send again.
  2. Why write: the Follow up line and the flags.
  3. What they sent through Tell us, with its state. A press there comes back to the page.
  4. The last thirty days, a column each: active, texts opened, words saved, lookups and
     minutes played. The strip moved here from the old Readers page.
  5. Reading:
     - Library texts are named by the catalogue's own title, and only when their hash is a
       row of the public catalogue (`Library.catalogue_titles`). `doc.title` is never read.
     - What they brought is counted by kind, language and medium, and never named.
  6. Words and weeks: saved, learned, known and known by ear, plus twelve weeks of words
     read, lookups, lookups per 100 words and minutes heard and watched.
  7. Practice: each hard spot by its name from `practices.SPOTS`, with its step.
  8. Credits and jobs, as before.

  The page holds no word, phrase, note, chat or correction, and no job's title or source.
  Erased records are not counted. While a reader has recording off, the record of use
  (clause 3.6) is not read and the page says so. Staff (the operators, admins and test
  accounts) and unknown ids are a 404. One page at 5,000 accounts takes about 0.4 s.
- `story:<id>`, a short story targum wrote, read off a shelf of its own as paragraphs
  (`ingest/fetch/story.py`): the narrative counterpart of `dialogue:`, for French's
  generated A2 narratives (targum-internal#739). The shelf is `TARGUM_STORY_DIR`, else a
  `stories` folder beside the dialogue shelf. Public and model-written, as `dialogue:` is:
  `Build.PUBLIC_SOURCES`, `correct._SHARED`, `imports.MODEL_WRITTEN`, the scenes register
  and `kinds`. Its voice is a reading attached on the recordings shelf.
- A `dialogue:` or `story:` name is lower-case letters, digits and hyphens, or it is
  refused at the door (`fetch.addressable`) and at `load` (qa on #1306): `../outside`
  read a JSON file off the shelf, `dialogue:` since before this release. Every one of the
  381 dialogue ids fits. `ledger._licence_of` says "targum" for both, as for the weekly.
- `scripts/voice_scenes.py` names French to the director: a scene with
  `language: fr` is briefed as French rather than falling back to Hebrew. The first
  piece of the French scene port (targum-internal `scenes/`), ahead of any French scene.
- French object pronouns are practised by their role on the Grammar tab, French's third
  hard-spot practice (design.md §12, "French object pronouns are practised by their
  role, and the antecedent waits", 2026-11-16).
  `stages._practices("fr")["object clitics, role and antecedent"]` is now true.
  - `practices.role_candidates`: a pronoun with `Role=Obj|Iobj|En|Y`. Easy where the
    form says the role (*le*, *lui*, *en*, *y*). Hard for *me*, *te*, *nous* and *vous*,
    whose answer carries `:verb`. A role the form rules out is not asked, and neither
    is *me*, *te*, *nous* or *vous* after a subject of the same person in its clause
    (`practices.clauses_before`, `SAME_PERSON`), which is reflexive.
  - The antecedent question is left out until `model_lemma.ANTECEDENT_PRECISION` is
    measured, as the card's is; a test fails when it is, to bring the question in.
  - Eight new keys in English and Russian, Russian cleared by ling-ru. Nothing spends.
- The operator's preview reaches the pay presses and Manage (targum-internal#59): with
  `TARGUM_PLANS_PREVIEW=operators`, an admin account can press Start the plan, Top up and
  Manage against Paddle's sandbox while plans are off. Every other account still gets a
  404, and nothing anybody may spend changes.
- The operator's preview of plans while they are off (targum-internal#59 phase 2):
  with `TARGUM_PLANS_PREVIEW=operators` and `TARGUM_PLANS` unset, an admin account sees
  `/plans` and its plan on Your account as a reader would, so paying in Paddle's sandbox
  can be tried on the box before switch day. Every other account, signed in or not, gets
  a 404 as before, `plans.on()` stays off, and no limit or claim changes for anybody.
- French register is practised on the Grammar tab, French's second hard-spot practice
  (design.md §12, "French register is practised as formal or informal, and who *on* is",
  2026-11-16). `stages._practices("fr")["register: ne-drop and on/nous"]` is now true.
  - `practices.register_candidates` reads a line with the card's own rules. A *ne*
    dropped (`NeDrop:<formal clause>`, hard) is set against one kept (`NeKept`, found by
    the new `french_register.ne_kept`). A *jamais* in a *que* clause is not asked as a
    drop. An *on* is asked only where the rule says "we" (`OnWe`). An open *on*
    (`OnOpen`) is `CONTRAST_ONLY`: never asked and never counted, only shown as the
    other answer's line.
  - An item can carry a question other than its spot's (`_ASKS`): an *on* is asked
    "Who is on here?".
  - Eleven new keys in English and Russian, Russian cleared by ling-ru. Nothing spends.
- French past tenses are practised on the Grammar tab (targum-internal#644; design.md
  §12, "French past tenses are practised as the card names them", 2026-11-16). "Which
  past is it?", passé composé against imperfect, in the card's words.
  `stages._practices("fr")["passé composé against imparfait"]` is now true.
  - `practices.past_candidates`: a past participle with *avoir* or *être* in the present
    within the card's reach is `PC`; a finite `Tense=Imp` verb is `Imp`. Not asked: the
    passive, the pluperfect, and the past subjunctive and conditional; a participle
    with anything but an adverb, a particle or a pronoun between it and the auxiliary
    (*j'ai les yeux fermés*); an imparfait after a hypothetical *si*. A verb of being,
    having, knowing or wanting is the hard kind.
  - Only on a text whose tenses are apart (`model_lemma.tenses_apart`); `count_text`
    passes the annotation's annotator to `_french`.
  - Four new keys in English and Russian, Russian cleared by ling-ru. Tests in
    `tests/test_practice_past.py`. Nothing spends.
- French chat evals: forty learner lines, a rubric and a runner, and a stage hook that
  counts them (targum-internal#644; design.md §12, "French chat evals are learner lines
  and a rubric", 2026-11-17). Not run: the run spends and waits for David.
  - `evals/chat-fr-cases.jsonl`: 15 correct, 5 register and 20 error lines,
    hand-written by ling-fr.
  - `chat/rubric.py` scores a reply with the contract's own parser and no judge.
  - `scripts/eval_chat_fr.py` (`targum eval chat/fr-cases`) prices the run when run
    bare, at about $1.91 and at most $2.26, and calls nothing. With `--spend` it sends
    each line to the French contract and records stage `chat`, corpus `fr-cases`.
  - Seven floors on `fr-cases` in `evals/floors.json`: four ceilings of nought from the
    contract and D5 (a register line changed is one), and three proposed rates.
  - `stages.CHAT_EVAL_SETS`: French's chat evals are present once every one of those
    floors has a run's row that holds it, scored on today's case file (`gold=`) at
    today's chat model (`CHAT_EVAL_CASES`). Until then French still shows the gap.
- French gender is practised on the Grammar tab, the first of French's seven hard-spot
  practices toward Beta (targum-internal#644; design.md §12, "French gender is practised
  as masculine or feminine", 2026-11-16). "Masculine or feminine?" of a French noun in a
  line the reader finished, offered after six lines across two texts like every spot.
  `stages._practices("fr")["gender"]` is now true; the other six are still owed.
  - `practices.gender_candidates`: a NOUN with `Gender=Masc|Fem`. Easy where the
    ending the card names (`annotate/endings.py`) agrees, and its rule names the ending;
    hard where no ending says it or the ending says the other gender (*la plage*), and
    its rule is the article. The answer carries the ending after a colon, `Fem:tion`.
  - Not asked: a lemma that is not letters and hyphens (*km/h*, *covid-19*), and a noun
    said with either article for a man or a woman (`practices.EPICENE`, every *-iste*).
  - A French text is asked French spots only (`practices._french`): the Hebrew spots no
    longer read a French verb or adjective. No cache version bump; French texts had no
    `practice.json` before.
  - Six new keys in English and Russian (`practice.ask.gender`, `practice.spot.gender`,
    four `practice.rule.gender-*`), and the Grammar tab's note and empty line no longer
    say Hebrew alone. Russian cleared by ling-ru.
  - Nothing spends: read off annotation already built.
- A text under a NonCommercial licence stays free to read (David, 2026-11-17; design.md
  §12). With plans on, a build of a library text (catalogue row, weekly or joined find,
  from its own source) whose licence is CC BY-NC or CC BY-NC-SA takes none of the month's
  credits and never needs a plan, on Free or Plan (`Library.free_to_read`;
  `licensing.noncommercial`, a Creative Commons NC deed by the words `promote.clears`
  asks for, so an ad-hoc "NC" is not one). A web address must be the row's own,
  exactly as written. It is
  still claimed through `Library.claim`, so the money rails and the box ceiling hold.
  The quote says "Uses none of your credits" for it (`metered: false`). With plans off
  nothing changes.
- Connect's approval page says when the app asking is already connected: "Claude is
  already connected. Connecting again replaces what it may do." (targum-internal#721
  P2-3; design.md §12, "Connecting an app again replaces its older grant", 2026-11-14).
  A first approval reads as before. Russian line for ling-ru.
- `targum corpus agree <document> <first> <second>` and `Ledger.agreement`: how far two
  annotators agree on one text, token by token (targum-internal#162, criterion 2). Each
  annotator's current pass is read; within a segment the tokens pair by the longest
  common subsequence of their forms, so a word one tokenizer split costs only that word,
  and what cannot pair is counted apart. It says lemma, part of speech and features as shares of the
  pairs where either side has a value (features in any order agree), and lists where
  they differ, features included. One annotator against itself is refused. Reads `TARGUM_LEDGER`; spends
  nothing.
- The French subjunctive is practised on the Grammar tab (targum-internal#644;
  design.md §12, "The French subjunctive is practised after que", 2026-11-16).
  "Subjunctive, or present?" of a present-tense verb after the conjunction *que*, in the
  card's words. `stages._practices("fr")["subjunctive"]` is now true.
  - `practices.mood_candidates`: `Sub` or `Ind` on a finite `Tense=Pres` verb, or *être*
    or *avoir* standing alone, whose clause opens with a `SCONJ` *que*. Not asked: the
    relative *que*, an auxiliary with its participle, the conditional. A form both moods
    spell alike (`spelled_alike`) is the hard kind. It is asked only where a closed list
    of words before *que* decides the mood and the tagger agrees (`_trigger`). A denied
    or asked *penser*/*croire* is not on the list, and neither is *après que*.
  - Four new keys in English and Russian, Russian cleared by ling-ru. Tests in
    `tests/test_practice_mood.py`. Nothing spends.
- The daily mail's weekly-portion row follows the reader's calendar, Israel's or the
  diaspora's (targum-internal#409 slice 4, option A, David 2026-11-16). In a week the two
  read different portions, an Israel subscriber is mailed Israel's portion and a diaspora
  subscriber the diaspora's; until now everybody got the diaspora's.
  - `subscription.schedule` (accounts schema 71→73; 72 is targum#1267's), one ALTER in
    MIGRATIONS. Kept on the `parasha` series row alone: `israel` or `diaspora`, anything
    else said is the diaspora's, and '' on every other row and every row before it reads
    as the diaspora's. In the account export. `models.SCHEMA_VERSION` is untouched.
  - `follow.js` sends the browser's `targum:schedule` when the portion is subscribed, and
    again when the Library shelf's switch changes it while the portion is followed. A
    calendar this browser chose that the account does not have yet (chosen before this
    shipped, or signed out) is sent on the next sync; a browser that never chose sends
    no calendar, on Subscribe or on sync, and the server keeps the row's, so it cannot
    undo another browser's choice. `POST /account/follows` with a
    `schedule` and no `series` updates the row; the answer carries the stored one.
  - `subscriptions._series_items` asks `series.current` on the row's calendar.
  - Privacy Notice clause 3.2 carries David's line word for word, "If you follow the
    weekly portion, we keep whether you read Israel's calendar or the diaspora's, so the
    mail names your portion."; `LEGAL_CHANGED` is 16 November 2026.
- `deploy/box.env.op` names Paddle's sandbox: the API key, the webhook secret and the
  client-side token as `op://targum/Paddle sandbox…` references (the items David made
  on 2026-11-17), and the three price ids and `PADDLE_ENVIRONMENT=sandbox` as plain
  values. `TARGUM_PLANS` is not set, so plans stay off for readers. All three references
  resolve with the read-only `targum-box` service account (checked 2026-11-17).
- The Privacy Notice and the Data Retention Schedule say how paying through Paddle
  works, in David's words, approved word for word on 2026-11-17 (targum-internal#59).
  They cover:
  - a payment clause (3.15);
  - Paddle as a controller in its own right, with its checkout on the plans page (a new
    4.3; the old 4.3 is 4.4 and reads "clauses 4.2 and 4.3");
  - the transfer to the United Kingdom (5.3);
  - one sentence in the cookie clause;
  - retention 1.6 amended, waiting for Paddle's cancel;
  - new 1.14, records of payment, and 1.15, Paddle's notifications, kept without limit.

  `LEGAL_CHANGED` is 17 November 2026. `tests/test_notice_paddle.py` pins every line.
- The store for paying for Plan and for top-ups through Paddle (targum-internal#59 phase
  2, item 6; design.md §12 "Payments are Paddle's, by a hosted checkout", 2026-11-15).
  Nothing can pay yet: no webhook, checkout or key is here, so nothing writes these rows
  and every reader is as they were.
  - Accounts schema 73→74: three new tables, `CREATE TABLE IF NOT EXISTS`, so they land
    whichever schema number merges first. `plan`, one row per account as Paddle's
    webhooks last said it: plan, cadence, status, period end, cancel at period end,
    Paddle's customer and subscription ids, and when a renewal first failed.
    `plan_period`, the paid periods a plan held (a failed renewal's only for its
    grace, a cancelled one only to its cancel), so an earlier month is known to have
    been Plan or Free. `plan_ended`, the subscriptions Paddle said are canceled.
    `credit_grant`, one row per top-up, unique on Paddle's transaction id.
    `billing_event`, the webhook ids already handled. No card, address or sum of money
    is kept. `models.SCHEMA_VERSION` is untouched.
  - Only the subscription the `plan` row holds may change it: another replaces it only
    when active or trialing and said no earlier than the row (or the row's has been
    canceled, which any live one replaces), so an old subscription's
    late `canceled`, or its dunning, cannot change a paying reader's plan. A subscription
    once canceled never comes back. An older event about the held one changes nothing.
  - `plans.paid` is the operator, a comp that holds today, or a Paddle subscription that
    holds (`plans.subscribed`): active or trialing, or past due for under
    `plans.GRACE_DAYS` (7, proposed). A comp still wins until its day.
  - The month's allowance is the plan's plus what is left of the reader's top-ups, on
    either plan. What is left is never stored: `Store.grant_seconds` reads it month by
    month from the job rows, the one ledger, each earlier month counted at the allowance
    it had, prorated: Free's, and of the difference to Plan's the share of the month a
    paid period or a comp covered (the operator's is Plan's).
  - The account's export carries its plan row, periods and top-ups; a purged account
    takes them, and a purge waits while Paddle may still charge (`Store.live_billing`).
    The back office counts a paying reader's month at Plan's size.
- Paddle's webhook, `POST /billing/webhook` (targum-internal#59 phase 2, item 8). The
  one way a plan or a top-up reaches the store. A 404 until `PADDLE_WEBHOOK_SECRET` is
  set, which nothing here does.
  - Believed only with Paddle's signature: `Paddle-Signature: ts=…;h1=…`, an
    HMAC-SHA256 of `ts:body` under the destination's secret, any `h1` matching while a
    secret rotates, and `ts` within 30 seconds either way (`billing.TOLERANCE_SECONDS`).
    Anything else, a header that is not ASCII included, is a 401 and changes nothing.
    A body over 256 KB is a 413 and the connection closes.
  - Handled once per event id (`billing_event`). One seen already is a 200 that does
    nothing; one whose handling fails is forgotten again and answered 500, so Paddle's
    retry is handled.
  - `subscription.created`, `.updated`, `.canceled`, `.past_due` (and `.activated`,
    `.paused`, `.resumed`, `.trialing`) set the `plan` row and its paid period: status,
    cadence, period, cancel at period end, and Paddle's ids. Only a subscription to
    `PADDLE_PRICE_MONTH` or `PADDLE_PRICE_QUARTER` is Plan. An event older than what the
    row holds, or about a subscription the row no longer holds, changes nothing.
  - `transaction.completed` with no subscription and the top-up price on it grants 60
    credits per unit, once per transaction.
  - `transaction.payment_failed` on a renewal starts the grace (`plans.GRACE_DAYS`);
    a card refused at the checkout changes nothing.
  - The account is found by the subscription the store already holds, then by
    `custom_data.targum_account` where its `targum_tag` is the one our checkout writes (an
    HMAC of the id and when the account was made), then by Paddle's customer id. While
    the webhook secret rotates, `PADDLE_WEBHOOK_SECRET_PREVIOUS` keeps tags made under
    the old one believed.
  - A `canceled` trims the subscription's paid period to Paddle's `canceled_at`.
- The checkout is Paddle's overlay on `/plans`, not a hosted checkout (David,
  2026-11-17). A pay press still makes the Paddle transaction on our server, with the
  same `custom_data` and tag, and now answers a 303 back to
  `/plans?checkout=txn_…&ticket=…`. The ticket is an HMAC our server makes over that
  account, the transaction, what it is for and when, so a link opens a checkout for
  nobody else, dies after 30 minutes, and a Start link opens nothing once the account's
  plan holds. That view alone
  loads Paddle.js (`https://cdn.paddle.com/paddle/v2/paddle.js`; Paddle publishes no
  pinned build and no integrity hash) and `plans-checkout.js`, which opens the overlay on
  the transaction. Its policy alone adds Paddle.js's origin to `script-src`, the
  overlay's frame to `frame-src` and Paddle's checkout service to `connect-src`, in the
  deployment's environment, and nothing else. `/plans` before a press, and every other
  page, name nothing of Paddle's. `PADDLE_CLIENT_TOKEN` (`test_…` or `live_…`, matching
  `PADDLE_ENVIRONMENT`; safe in the page) replaces `PADDLE_CHECKOUT_URL`, which is gone.
- The pay presses, `POST /plans/start` and `POST /plans/topup` (targum-internal#59 phase
  2, items 7 and 10). Each makes a Paddle transaction for the press and answers a 303
  to Paddle's hosted checkout (`PADDLE_CHECKOUT_URL?transaction_id=txn_…`). No page of
  ours loads anything of Paddle's. Both are a 404 until plans are on and every Paddle
  setting is there (`billing.configured()`), which nothing here sets.
  - Start takes `cadence`, `month` or `quarter`, for a reader whose Paddle plan does not
    already hold. Top up takes `size`, 60, 180 or 300, for a reader on Plan, as one
    hour's price times 1, 3 or 5. The account rides in `custom_data` with its tag for
    the webhook, and a reader who paid before is named by their Paddle customer.
  - Closing an account asks Paddle to cancel its plan at the end of the period paid
    for (`billing.cancel`), and the purge waits until Paddle says it is canceled. Each
    purge sweep asks again for a plan that has not ended (a failed cancel, a paused
    plan), and writes the try down.
  - A press from another site is a 403. A Paddle that does not answer sends the reader
    back with "The checkout didn't open. Try again in a minute."
  - With Paddle configured, `/plans`'s Start the plan is a real form posting the
    cadence its radios choose, and that page alone names Paddle's checkout origin in
    `form-action`. Unconfigured it is greyed with "Payments open soon", as before. A
    comped reader's stays greyed.
  - Settings, all read from the environment: `PADDLE_API_KEY`, `PADDLE_WEBHOOK_SECRET`,
    `PADDLE_ENVIRONMENT` (sandbox unless `live`; a key for the other one is no key),
    `PADDLE_PRICE_MONTH`, `PADDLE_PRICE_QUARTER`, `PADDLE_PRICE_TOP_UP` (one hour) and
    `PADDLE_CHECKOUT_URL` (https on `paddle.io` only).
  - Top up's own press on Account and the out-of-credits panels stays greyed: where a
    size is chosen is a design decision.
- Manage, on Your account (targum-internal#59 phase 2, item 9). A reader whose Paddle
  plan holds is told when it renews ("Your plan renews on December 16, 2026"), when it
  ends after a cancel, or, after a failed renewal, until when it stays. Manage links
  `GET /plans/manage`, which makes a Paddle customer-portal session as it is pressed and
  answers a 303 into it, on the subscription. Cancel and the card are there. The link
  is never kept.
  - `plans.summary` carries `billed` (cadence, `renews`/`renewsSaid`, `ending`,
    `graceSaid`, `manage`) for a Paddle plan that holds; a comp or the operator has none.
  - The greyed Switch and Cancel rows give way to Manage for a Paddle plan. Your account
    keeps `form-action 'self'`: Manage is a link, not a form.
  - `/plans/manage` is a 404 until plans are on and Paddle is configured; a reader who never paid goes to
    `/plans`; a Paddle that does not answer sends them back to Your account. A portal
    link that is not https on `paddle.com` is refused.
- "A first week of Onkelos", targum's own playlist for a reader with Hebrew and no
  Aramaic (targum-internal#530, part 1). Seven rows, one a day: Genesis 1:1-5, 1:6-19,
  1:20-2:3, 2:4-14, 3:1-13, 6:9-22 and 37:1-11, each the Hebrew with the public-domain
  Onkelos under every verse and the Metsudah English, all three published, so a row
  builds for nothing. Each row's line names what to look for in that passage: the ־א
  ending and יָת, the plural ־יָּא, דִּי, the shifts ש→ת, ז→ד and צ→ע on real pairs, and
  on the last day the hand-off to the week's portion. No Aramaic is written: every
  Hebrew-letter word a line quotes is in its day's verses, and a test reads each one there.
  - `scripts/file_onkelos_starter.py` files the seven rows and the `onkelos-starter`
    swipe set (ordered, behind the Aramaic door) into the private catalogue, dry by
    default, `--write` to merge. The file is their source: a rerun puts its values over
    the catalogue's, and the set keeps its place. `targum seed` then builds the rows on the shared shelf.
  - `tests/test_onkelos_starter.py` checks every verse of every day against a saved copy
    of both sides (`fixtures/sefaria/onkelos-starter.json`), every pair and sound shift
    in its verse, and that the forty common words, all from the top 250 of the
    Aramaic frequency list (targum#936), are each met in a line of the set.
  - In Russian too: the set is «Первая неделя с Онкелосом», each day «День 1 · Берешит
    1:1–5» with its line in Russian, and both editions keep their Russian notes. Each
    Russian line quotes exactly the Hebrew-letter words its English line does, and a test
    holds them to that.
- The waitlist once the door is open (targum-internal#477, C). Only while
  `signup_is_open()`; shut, or asked for without plans, every door is as it was, byte for
  byte, and a test pins both.
  - `POST /waitlist`, from a cached front page or an old popup, is the open door's form
    (`_signup_post`): it mails the sign-in link through the same gates and keeps no
    waitlist row. A link posted with it rides to Upload for the reader's own press, as
    `/signup`'s does, and is never saved where Let in would build it as a gift.
  - `/waitlist/confirm` from an old mail, GET or POST, opens the sign-in page headed
    "targum is open now", in the language the address joined in, with the address in
    the field where the token is still waiting, Send a link, and Google where configured.
    Nothing is confirmed and the token is not spent. `/waitlist/stop` works as before.
  - The back office keeps the waitlist as it stands under "Signup is open, so nobody new
    joins this list. Let in still works for anyone still waiting."; Let in and Open the
    door stay.
  - `signin_page` takes `heading` and `email`. New string `open-door.open-now` (en, ru).
- "Ways to sign in" on Your account: link and unlink Google (targum-internal#502,
  design.md §12 "Sign in with Google goes live, and signup opens to anyone", 2026-11-14).
  - The Account card's Email row becomes "Ways to sign in". "Email link" shows the
    address and "Always on", with no press. "Google" says "Linked · last used 12
    November" with Unlink, or "Not linked" with Link. The Google row is drawn only where
    `google.configured()` holds.
  - The store keeps, per person, whether Google is linked and when it was last used, as the
    Privacy Notice says and no more (`person.google`, `google_used`; accounts schema
    67→68, two ALTERs). No date it was linked, and nothing of Google's own.
    `models.SCHEMA_VERSION` is untouched.
  - `sign_in_verified(via="google")` records each use, and the first Continue with Google
    links Google. After Unlink, Continue with Google is refused with "Google sign-in is
    off for this account. Use the email link, or link Google again from Your account."
    and nobody is signed in.
  - Link goes through Google with `/account/google?link=1`, needs a session, never signs
    anybody in, and comes back to `/you#ways`. It links only when Google proves the
    account's own address. Any other address is refused in one line naming both, said
    once through `/account/me` (`waysSaid`) so no address goes in a URL.
  - `POST /account/google/unlink` asks nothing; the page says "Unlinked · Undo" for eight
    seconds, and `POST /account/google/link-again` is that Undo, honoured for 30 seconds
    after the Unlink. Both are refused from another site and without a JSON body.
  - `accounts.removable` holds that the last way in is never removed. Email is always on,
    so today it refuses nobody.
  - `/account/me` returns `ways`.
- Continue with Google under the front door's form (hero and ending), only while signup is
  open and a client is configured, and never under a tried link. Today the door is shut,
  so the front door draws no Google. The invitation's page (`?invited=1`) keeps the
  button as #1235 left it.
- Strings: eleven `you.page.*` keys and four `serve.*` refusals in English and Russian.
  The Russian is a first draft for ling-ru. `you.page.email` is gone.
- Meanings in the language itself, bought a tap at a time (targum-internal#538, design.md
  §12, 2026-11-14). **Built behind a per-language switch that is off everywhere** until
  each language's owner has read the model's answers (ling-he 100, ling-fr, ling-ru and
  ling-it 50 each): `accounts.MEANINGS_OPEN` is empty, and `TARGUM_MEANINGS_OPEN=he`
  opens a language on one install for trying it.
  - Your languages gets "Meanings of Hebrew words: In English | In Hebrew" (and French,
    Russian, Italian), one row per learned language the install offers it for. Never
    Aramaic or Yiddish. Off by default, no level gate, not asked by the arrival. Kept on
    `person.meanings` (accounts schema 70→71, one ALTER), saved at
    `POST /account/meanings`, carried by `/account/me` (`meaningsInItself`,
    `meaningsOffered`), the export, and cleared by a wipe.
  - `/gloss` now buys `source == target` only for a reader who chose it for that
    language, learns it, and is on an install that offers it. Everybody else is still
    refused as #1220 left it, and so is any other target the page names. Same path, same
    shared cache, keyed on the pair (`he`, `he`). `models.SCHEMA_VERSION` is untouched.
  - The model is asked with a second prompt, used only where source and target are one
    language (`gloss.system_for`): a learner's dictionary line in simple Hebrew. Every
    other pair's prompt is byte for byte what it was, so nothing held is bought again.
    Hebrew definitions are unpointed, and any nikkud the model writes is taken off.
  - A build, a rebuild and `fill_from_cache` never buy one (`build_glossary` refuses to
    buy where source == target). There is no backfill.
  - On the card, with it on: the meaning in the language leads, in the Hebrew face, and
    "In English: …" sits under it, quieter. A meaning not held is asked for in the
    background (cache first, then one word with its sentence), and the card redraws when
    it lands. A failure leaves the English up and says nothing new. Offline, the queued
    lookup asks in the language itself. "This meaning is wrong" still corrects the
    translation meaning.
  - Your Words and the practice card show the meaning in the language where a card
    already bought it, and the translation meaning where not. Neither asks `/gloss`.
  - Strings: 16 new keys (`you.page.meanings-*`, `reader.card.also-in-en`/`-ru`,
    `serve.meanings-not-offered`) in English and Russian, passed by ling-ru, with their
    two polishes taken: «Значения ивритских слов» and «Если вы уже понимаете толкования
    на …».
  - After qa-claude's read: both codes are normalised before the same-language gate, so
    "EN" into "en" or "ru-RU" into "ru" meets it rather than passing as a pair, and a
    source outside `READING` is refused (targum-internal#732, the same fix as #1253). A
    buy that fails is not tried again by a redraw of the same card, only by the next
    card opened. The row is not shown for the language the account reads into, whose
    two options would both be that language.
- The beta comped to Plan, so plans are ready to switch on (targum-internal#59, design.md
  §12 "Signup opens before payments, and the beta is comped to Plan", 2026-11-15).
  **`TARGUM_PLANS` stays off**; it goes on only on David's word after a live test.
  - `person.plan_until` and `invited.plan_until` (accounts schema 71→72, two ALTERs): the
    first day a comp no longer holds, or '' for none. `models.SCHEMA_VERSION` is
    untouched. A comp on an invitation becomes the account's when it is opened.
  - `targum comp-beta --until 2027-03-04 [--dry-run]` comps every account and every
    unused invitation, once, on switch day. Running it again comps nobody, and it never
    shortens a longer comp. It takes only the canonical YYYY-MM-DD and refuses a day
    that is today or earlier.
  - Let in from the waitlist (one by one, or `open-the-door`) comps the address until
    `plans.BETA_UNTIL` while that day is still ahead. `targum invite` comps nobody.
  - `plans.paid` is the operator or a comp that holds today. With plans on, a comped
    reader gets Plan (480 credits, any length of word list, channel and podcast
    subscriptions) and everyone else Free (60 credits, 300 words, no subscriptions).
    The spend gate sees it too: `Library.claim`, `claim_set`, `claim_turn` (voice) and
    the quote's `short_of_month` hold a comped reader to Plan's month, not Free's. With
    plans off nothing changes for anybody. The back office counts a comped reader's
    month as the plan's.
  - On the comp's day it simply ends and the reader is on Free. Nothing mails them and
    nothing else happens, because what happens then is not decided yet.
  - Your account names a comped reader's plan "Plan · free for beta readers until March
    4, 2027", with Top up still greyed and no Switch or Cancel rows. `/plans` says "Free
    for beta readers until March 4, 2027" under Plan and keeps Start the plan greyed with
    "Payments open soon".
  - Strings: `you.plan.comp`, `plans.page.comp` in English and Russian. The Russian is a
    first draft for ling-ru.
  - The Privacy Notice's clause 3.2 says, in David's words (2026-11-16), "whether the
    Data Subject's account, or an invitation made to their address, carries a free plan
    for beta readers, with the day it ends". The legal pages are dated 16 November 2026.
- French false friends are practised on the Grammar tab (targum-internal#644; design.md
  §12, "French false friends are practised as the card says them", 2026-11-17). "What
  does it mean here?" of a word the card flags, with its meaning against its English
  look-alike, offered only to a reader reading into English.
  `stages._practices("fr")["false friends"]` is now true.
  - `practices.friend_candidates` uses `false_friends.friend_of` with the uses gathered
    over the whole text, so a gated entry is asked only where the card would say it. The
    switch `TARGUM_FALSE_FRIENDS=0` turns it off with the card.
  - Each friend is asked only from a text read into English, the reader's language
    where the text has it and its own translation otherwise (`practices.read_into`), and
    only with the switch on (`_switched_on`, applied in `page()`, so friends cached while
    it was on are not asked once it is off).
  - `practices.NOT_OFFERED` and `_not_offered`: a reader reading into another language who
    has met none that way sees the spot with a `note` and is never asked. The Grammar tab
    shows the note in place of the count.
  - Four new keys. The Russian of `practice.page.friends-english` is David's choice
    (2026-11-17); the other Russian lines are cleared by ling-ru.
  - Tests in `tests/test_practice_friends.py`. Nothing spends.

- The shelf grows by itself, on the box, for French (French Beta's two ops gaps, epic
  targum-internal#628; design.md §12, "The shelf grows by itself, inside a month's
  credits", drafted by ops, approved by David 2026-11-17). Disarmed: deploy.sh does not install
  `deploy/targum-grow.service` or its timer, and the command does nothing until
  `TARGUM_GROW` and `TARGUM_GROW_CREDITS` are both in targum.env.
  - `targum grow run`, once a day as targum: each catalogue collection that names a
    `channel` and says `"grows": true` (`Collection.grows`) has its new uploads asked
    through the Data API. Creative Commons by the video's own field, a track somebody
    wrote in the language, ten minutes or less, not music and past the screen; the
    track is fetched through the proxy and nothing is transcribed.
  - Each is a job of kind `grow` through `Library.prepare`, `Library.press` and so
    `Library.claim`: targum's to pay (`gift`), held to the box's daily ceiling, and before
    each press to the month's credits off the `grow` job rows, failed builds with their
    claim kept included. At most three presses a round, and one round at a time.
  - The round makes a side `Library` (`Library(side=True)`, new): the same press, claim
    and worker, and none of a server's start-up recovery (`Store.interrupt_running`) or
    sweeps, so the live server's builds are left as they are. A round's own rows left
    working by a dead process are failed, claim kept, by the next round.
  - `Library._prepare_video` prices a video whose job already carries a written track
    (`options.transcript`, set only by targum's own doors) as written: no hearing quoted.
  - Built, it is curated into the video shelf and entered in `grown.json` beside it, which
    `catalogue.everything` joins as it joins the weekly, and `catalogue.collections` adds
    to its channel's collection: on the shelf with no deploy. `targum grow drop` takes one
    down and keeps it down.
  - `stages.GROWING` and `stages.BUILDS_UNATTENDED` now name French.

### Changed
- A Russian verb's card says what its prefix adds, and only where it adds it
  (targum-internal#600, design.md §12). The Prefix row was drawn on every prefixed word,
  opaque ones too, as a bare "по-". It now shows only on a verb the root lexicon grades
  transparent and ling-ru's list names, with the sense beside it: "вы- · out",
  "при- · arriving", and in Russian under the Russian interface («вы- · наружу»).
  `annotate/ru_prefixes.json` holds twenty prefixes with their spellings and one or two
  senses each, and 105 verbs each read in one sense; 90 of them show on today's lexicon,
  and the other 15 wait for it to cut or grade them. понять, заниматься, выиграть, a
  noun, and transparent verbs whose prefix means none of its senses (узнать, показать,
  сделать) get no Prefix row. The senses ride in the page's `morphemes` table at page-build
  time: no spend, no cache key moved. A page built before this shows no Prefix row until
  it is built again.
- `/gloss` has an hour's ceiling per account, as `/phrase` has (targum-internal#737,
  raised by qa-claude on #1258). It had none: a signed-in page could name lemma after
  lemma and targum bought each meaning. An account may now buy 300 meanings an hour
  (`GLOSSES_PER_HOUR`, on the `asked` table `/phrase` and the sign-in links use), and past
  it gets a 429, "That's a lot of words for one hour. Try again in an hour." Only a tap
  that reaches the model counts: a meaning already held, or held grounded, is free and
  never counted. A bare meaning asked with its sentence past the ceiling is answered as
  it stands, ungrounded, so the card keeps what it had and only the purchase waits. One
  new string, in English and Russian. A lemma longer than 64 characters after stripping
  (`MAX_LEMMA`) is now a 400 before any gate, free or bought: it had no limit, so 300 an
  hour could each be a page of text. The longest lemma in the library is 30 characters.
  No spend.
- A1 is Easy's two ceilings and short (targum-internal#728, design.md §12 "A1 is Easy's
  two ceilings and short", 2026-11-15). For placement an Easy text is A1 where its share
  is at most 15, its mean sentence at most 9.5 words, and it runs more than none and at
  most 3 minutes (`levelmap.places_a1`); both of the spec's floors are dropped, so a text
  easier than a floor is no longer placed A2, above texts harder than it. The rest of Easy
  is A2. `level_for`, and so `text_level`, `tally` and `cefr_rows`, read the new rule
  together.
  - `meets_easy` keeps its floors: it is still what the weekly is written to and what the
    Easy-spec target row counts. `Shelf.easy` stays that row; `Shelf.a1` is the new A1
    count `cefr_rows` reads.
  - On the laptop's catalogue the modern ladder moves A2 → A1 by 2 texts in Hebrew
    (201/82 → 203/80), 14 in Russian (130/63 → 144/49) and 34 in French (50/40 → 84/6).
- The invitation's Sign in button now opens the sign-in page with `?invited=1`
  (targum-internal#723, design.md §12 "The invitation's link leads with signing in",
  2026-11-14). From that link the page leads with signing in and does not show "New here?
  Join the waitlist". Every invitation goes through `letters.invitation`, so the operator's
  let-in, the batches and the resend all carry it, in English and Russian, next to
  `&lang=ru` where the letter adds it. The parameter only changes what the page shows. The
  guest list still decides who is sent a link. No new strings.
- A daily goal on Your Progress, counted in days and never as a run (targum-internal#537,
  design.md §12 "A daily goal counts days, never a run", 2026-11-14). Off by default: the
  days block gains one text link, "Set a daily goal", which opens a form in place with
  Words read | Minutes listening (Minutes watching for Aramaic and Yiddish) and fixed
  steps (100, 250, 500, 1,000, 2,500 words; 5, 10, 15, 30, 60 minutes). With a goal set,
  Week and Month show "Daily goal · N of 30" under "Days active", and the squares are
  leaf where the goal was met, `--step-2` where the reader was active but under it, and
  resting where nothing happened. The page works this out from `/account/totals`
  against the goal as it is now, so changing the goal re-reads the same record. Nothing
  is stored about which days met it, today is drawn like any other day, nothing counts
  consecutive days, and practice is not counted. The foot of a finished section says
  "Today's goal is met: N words read." once, on the first finish of the day the record
  reaches the goal, in type and with no motion. Nothing is sent to the reader: no mail,
  reminder, notification or chat line. Stored as `person.goal`, one setting per language
  (accounts schema 69 to 70, one ALTER that does not depend on the number), set by
  `POST /account/goal`, carried in the export and cleared with the account.
  `events.js`'s `flush` now returns its request so the foot reads the record after the
  page's own events have arrived. The foot asks `/account/totals?only=goals` first and
  stops there when the language has no goal, before any flush; only then does it flush
  and ask `?only=goal`, which never works out the words of each day. A goal is kept only
  for a language targum reads, and a save refused because the session ended says the
  save failed rather than "No such choice." New strings `progress.goal.*` and `reader.foot.goal-*`
  in English and Russian; the Russian waits on ling-ru's first pass.
- A signed-in reader's /connect now says which apps are connected, for example "You've
  connected Claude.", with "Manage connections in Your account" linking to
  `/you#connections` (targum-internal#721, design.md §12 "A signed-in reader's /connect
  says what is connected", 2026-11-14). The names come from the same `Store.connections`
  rows Your account reads, one name an app as Account groups them. A stranger and a reader
  with nothing connected see the page as before. The signed-in page is sent
  `Cache-Control: private, no-store`, so no shared cache keeps one reader's apps. Four
  new strings in English and Russian (`connect.page.you-ve-connected`, `connect.page.and`,
  `connect.page.an-app` for an app that gave no name, `connect.page.manage-in-your-account`); the Russian waits on ling-ru's first pass.
- French register is covered: French's seventh hard spot, "register: ne-drop and on/nous",
  is computed, shown and measured, so `targum stages` counts all seven French spots
  covered (D5, 2026-11-05: register to flag, not error to correct).
  `annotate/french_register.py` reads two things off the words, with rules and no model.
  - A negation said without *ne* (*je sais pas*) gets an "Informal" line on the
    negator's card: "ne dropped. Formal: je ne sais pas". A pronominal imperative puts
    the *ne* first (*t'en fais pas* → *ne t'en fais pas*). Where the rule cannot tell an
    imperative from a statement (*vous dérangez pas*), the card says "ne dropped" with no
    formal clause. *Plus* counts only where it cannot mean "more".
  - An *on* gets "Informal: on here means “we”, for nous" where the sentence shows it
    (*nous, on…*, *on est partis*, *ensemble*, *toi et moi*, *chez nous*, *et si on
    allait…?*, *on y va*). An adjective in -x after *on est* counts only when the tagger
    calls it plural. Every other *on* gets "Who: people in general, or “we” in speech".
  - The builder puts both on a French word's grammar line (`Reg=NeDrop`, `Formal=…`,
    `On=We`, `On=Open`), so a text annotated before this shows them at its next build,
    with nothing annotated again.
  - Measured by `scripts/eval_register.py` against `evals/french-register-gold.jsonl`:
    152 sentences, 102 written for it, 18 traps from qa-claude's review written before
    the rule was changed for them, and 32 from the public-domain shelf. Scores
    (`register-rule/2`): `nedrop_precision` 1.0 (46/46), `nedrop_recall` 0.852,
    `formal_accuracy` 1.0, `on_we_precision` 1.0 (18/18), `on_we_recall` 0.783. Floors
    are 0.97, 0.81, 0.97, 0.94 and 0.78. The first rule scored 0.894, 0.778, 0.881,
    0.783 and 0.783 on the same gold. The rule now knows every trap in it, so precision
    is optimistic; it also names nothing in the 342 tagged sentences of the liaison
    gold.
  - Held out: qa-claude's 29 sentences written blind (`evals/french-register-heldout.jsonl`,
    corpus `fr-register-heldout`, no floor, never tuned on) found two bugs in
    register-rule/2: *elle a plus de clients* named as a drop, and *t'y vas pas* given
    the imperative's formal clause. register-rule/3 leaves *avoir plus de* a miss, reads
    *t'* at the verb past *y* and *en*, skips *pas à pas*, and counts *aucun*. Main gold:
    1.0, 0.815, 1.0, 1.0, 0.783 (drop recall floor down to 0.81 for the *plus de* misses);
    held out: 1.0, 0.857, 1.0, 1.0 (n = 3), 0.60 (n = 5).
  - Six new strings in English and Russian (`reader.card.informal`, `ne-dropped`,
    `ne-dropped-alone`, `on-we`, `on-who`, `on-open`); ling-ru's first pass came through
    qa-claude's review. A browser test opens a French reader in English and in Russian
    and taps each line. No spend.
- Remove can be undone everywhere a copy is removed (targum-internal#720 follow-up,
  design.md §12 "An offline copy follows its text when opened online, and Remove can be
  undone", 2026-11-14).
  - The reader's ⋯ "Remove from this device", and a playlist page's Remove, now say
    "Removed · Undo" for 8 seconds, as Saved on this device does, and ask nothing first.
    They use the same `TargumOffline.take` and `undo`, so Undo works offline, where a
    saved reader is the only copy. The keyboard lands on Undo, comes back to Remove after
    Undo, and the line goes, with the files, once it is left alone.
  - The line waits only while the keyboard the browser shows (`:focus-visible`) or a
    mouse or pen is on it (`TargumOffline.lingers`, now used by Saved too). On touch a
    tap left focus and a stuck `:hover` behind it, and the line never went.
  - When Undo finds the files gone (a sign-out in another tab, a browser that cleared its
    storage), one quiet line says "The files are no longer on this device, so it couldn't
    be put back." The keyboard goes to that line on Saved, and to Save for offline in a
    row.
  - A file saved before copies kept stamps now learns the server's current stamp the
    next time the text is saved, so a later re-cut reaches it (qa-claude on #1234).
  - A book's contents page now says which build of the text it lists (`X-Targum-Version`,
    a hash of `contents.json` and the page's language). Opened online with a version
    other than the copy's, the worker tells the page, and the copy fetches what the text
    now takes. So a text that only gained a part gets that part, and nothing it already
    held is fetched again.
  - Four new strings in English and Russian: `offline.removed` «Убрано», `offline.undo`
    «Отменить», `offline.undo-named` «Вернуть {title}» (the Saved page's wording, under
    keys every reader carries), and `offline.undo-gone` «Файлов уже нет на этом
    устройстве, поэтому вернуть не получилось.» They wait on ling-ru's first pass.
- Google sign-in is bound to the browser that started it (targum-internal#729, login
  CSRF). `/account/google` now sets `targum_google`, a short-lived cookie (HttpOnly,
  SameSite=Lax, Secure over https, `Path=/account/google`, ten minutes) holding a digest of
  the sign-in's `state`, never the state itself. `/account/google/back` refuses a callback
  whose `state` the browser's cookie does not match, before the code is spent and with no
  session, and spends the `state` so the address works nowhere after. The cookie is cleared
  on every answer that reads it. So a callback address somebody started as themselves and
  sent on can no longer sign another browser into their account. No new strings: the
  refusal is "That sign-in didn't finish." with Sign in again. Link from Account
  (#502) is bound the same way: a link callback without the cookie links nothing and
  says the line on Account (`/you#ways`), and every Link answer clears the cookie.

- Send to Anki on Your Words (targum-internal#540, design.md §12 "Send to Anki talks to
  the Anki on your own computer", 2026-11-14). At a desk, a quiet "Send to Anki" press
  beside "Export as an Anki deck" sends every word the reader is learning in the language
  into their own Anki through the AnkiConnect add-on (2055492159), with a "How to set it
  up" disclosure in four lines. A phone shows no Send and keeps the deck and CSV. The
  notes are a new notetype, "targum word and sentence", with a Word card and a Gap card
  whose fronts are conditional: the gap is the first line the word was met in (the
  earliest finished text, else the reader's own shelf), split at the word, with its
  translation, the word's clip where one is already made, and the line's clip cut once
  with ffmpeg from a recording already on disk (at most 20 s, credit in Source). Known
  words are updated where Anki has them and never added; ignored words never leave;
  words an `.apkg` import already carries get only the Gap card. Anki's own `Sent`
  field holds what targum last wrote, so a second press with nothing changed writes
  nothing and a send that stopped is finished by the next. The page calls only an
  allowlist of AnkiConnect actions, never `deleteNotes` and never scheduling, with no
  Content-Type so there is no preflight, and HTML-escapes every value. The server half
  is read-only and spends nothing: `GET /account/anki/notes` (200 a page, owner-only),
  `/account/anki/sound` and `/account/anki/line` (404 for a key the account does not
  save); a shared text whose licence does not let it leave gives no line. Your Words'
  policy alone is `connect-src 'self' http://127.0.0.1:8765`; every other page and
  every reader keeps `connect-src 'self'`. Every state has its line (offline, asking,
  unreachable, blocked by the browser, refused, old AnkiConnect, busy, key asked,
  stopped partway). New strings `yours.page.send-anki*` and `lists.anki-send.*` in
  English and Russian; the Russian waits on ling-ru. No spend.
  - After qa-claude's review: an imported `.apkg` note is found by the `.apkg`'s own Word
    (`anki_send.apkg_word`, which `_deck_start` now writes through), sent as `apkgWord`,
    never by the line's pointed form, and Anki's `&#x27;` is read back as `'`. Whether a
    line may leave goes by the text's source wherever it sits, so a closed catalogue text
    built into a reader's own home sends none (`anki_send.text_may_leave`). At most two
    ffmpeg cuts run at once (`CUTTING`). A refused update inside `multi` is counted as
    failed. Russian: «Установить дополнения» and «введите код», and «Сейчас не удалось
    загрузить ваши слова».
- A new reader's first text says our estimate, the figure Home shows, until anything in
  it is marked (targum-internal#724, design.md §12 "A reader says our estimate until
  anything in it is marked", 2026-11-15). The reader said "0 of 235 known" a minute
  before Home said "You know about 44% of the whole recording (our estimate)". Now the
  bar says "About 44% (our estimate)" and the list "About 44% (our estimate) · 235 words
  to mark", with "(our estimate)" quiet beside the number. The figure is the server's own
  row for the text, asked once through `/readers?catalogue=0&name=<folder>`, which now
  also finds the folder on the shared shelf (with `shared=0`, as the contents page asks,
  it still takes nothing off the shelf). The first word marked known or learning brings
  the count back. Signed out, opened from disk and offline, the reader asks nothing new
  and says the count as before, and a text that already holds a mark asks nothing at
  all, since its answer could never be said. Four new strings in English and Russian
  (`reader.estimate.about`, `reader.estimate.ours`, `reader.list.to-mark.*`; the
  reader's table carries only `reader.` and `vocab.` keys, so Home's `known.estimate.*`
  cannot be reused); ling-ru passed the Russian on review. No spend.
- Account's Telegram rows can be told apart (targum-internal#719 P2 12). Each said "A
  Telegram chat"; each now says "Telegram · …4567", the last four digits of the chat id
  already stored. No title is asked of Telegram and nothing new is kept. One string
  changes in English and Russian: `you.telegram.chat` «Telegram · …{last}», for ling-ru.
- A word can be marked Known by ear, apart from known when read, and only by the reader's
  own press (targum-internal#536, design.md §12 "A word can be known by ear, and only the
  reader says so", 2026-11-14).
  - Accounts schema 68→69: `word.ear` and `word.ear_at`. `ear_at` is set by the account
    the way `known_at` is, from `began` on, and cleared when the mark comes off; nothing
    from before is filled in. A push without `ear` (an older page, or a saved reader with
    old JS) keeps what is stored. `models.SCHEMA_VERSION` is untouched: nothing is
    rebuilt or re-measured.
  - A toggle, Known by ear, on its own line under the five stages on every word card:
    the reader card in each view, the listening view, Hear first, Practise these, Home's
    words to know first, and under each row's five stages on Your Words. A
    second press takes it back. Never on a phrase card. The quiet outlined press in
    regular weight at the scale's height, filled with the teal wash only when pressed:
    hovering an un-pressed one rings it in teal and never fills it, and only under
    `(hover: hover)`, so a touch's stuck hover no longer reads as still on (design's §14
    pass on #1243, P1). On a desk row of Your Words it recedes, in `--ink-soft` at about
    the segments' height; 44px under a coarse pointer.
  - A word known by ear and never marked when reading has no stage (status NULL): it is
    on no list, not in the free cap, drawn unmarked in the text, and its `at` is nought,
    so it is never "saved" on a day. Every "% known", the level, coverage, the estimate
    and the chat's known sample stay on the reading marks.
  - Your Words: "· M known by ear" on the end of the head line once there is one, a Known
    by ear filter beside Met often that narrows any stage, "Not marked" for a word with
    no stage, and `?ear=1` to open with the filter on. Your Progress: a second figure
    under "words known" and its roots line, linking there, and before the first mark a
    line saying how to make one.
  - Exports: `targum::ear` on Anki notes (the `.apkg` and the text deck), no `level-None`
    for a word with no stage, a "known by ear" CSV column, and the connector's
    `my_vocabulary` (`by_ear`, per word and as a count) and `my_progress`
    (`known_by_ear`). No tool writes it.
  - Dictation's result opens a word's card on a tap (D6), with its meaning from the text's
    own glossary in the reader's language (`dictation_item.words` carries `meaning` and
    `into`); the result still writes nothing. New strings in English and Russian
    (`vocab.ear*`, `lists.stage.ear`, `lists.stage.unmarked`, `lists.head.ear`,
    `lists.csv.by-ear`, `lists.csv.yes`, `lists.ear.label`, `progress.ear.start`,
    `progress.count.ear`, `sentences.open-word`); the Russian waits on ling-ru's first
    pass.
### Fixed
- Recent keeps a text read while it was still being built at the top (2026-11-22). A
  long video lands a chapter at a time and each chapter gives it a new hash, so the
  chapters read the night before were opened under hashes the shelf no longer carries,
  and the row fell to its build time under everything read since. `yours.js` now also
  credits an open to the row whose reader folder the place's path names, in this
  browser's record and the account's.
- `test_progress_goal_browser.py` no longer fails across midnight UTC
  (targum-internal#748). Its totals were dated from `date.today()` when the module was
  imported, while the page read the browser's own clock, so a suite crossing midnight
  drew "today" a day off. The day is now a fixed `TODAY`, and the browser's clock and
  time zone are pinned to it. A new test draws the page a second after midnight and a
  second before the next. And the Readers table's 5,000-account timing gives Follow-up
  due a bar of its own (2.5 s): it reads all readers through `_growth`, and took 1.01 s
  on CI's 3.12 runner against a 1 s bar.
- A book saved in parts no longer reads as saved on the Saved page
  (targum-internal#720, P2 8; design.md §12, 2026-11-20). Opening a contents page keeps
  that page alone, and the row said "text" with Keep while every chapter was not on the
  device. It now says "Contents only", or "{kept} of {n} parts", counted from the same
  files the reader marks its chapters from (`TargumOffline.parts`). `/offline.json?part=1`
  tells the whole's page count as `whole`, a count rather than a listing; a copy kept
  before that says "{n} parts saved". Keep still only changes hands. A save that fails
  on a text saved before deletes nothing, since another save of it may be using those
  files; what is left over is not counted, and the next save takes it in unfetched.
  `saved.contents-only`, `saved.parts-of` and `saved.parts-saved` are new, their Russian
  a first pass for ling-ru.
- The Saved page and /connect open with no connection before the first save
  (targum-internal#720 P2 5, #721 P2 8; David, 2026-11-20; design.md §12). A page opened
  online by a signed-in reader keeps both quietly, once each, where offline they were the
  browser's own error until something was saved. Nothing of any text is fetched, and
  neither page is counted among the texts. A page that answered by sending the browser
  elsewhere is no longer kept as the page asked for.
- Save for offline's row answers a thumb over 44px again (targum-internal#716, P2 20a).
  On a phone its Save, Stop, Again, Remove from this device and Undo measured 32px: the
  row's own `.offline-row .offline-*` rules set 2rem and beat the coarse-pointer 44px,
  which named the buttons bare; in the reader's ⋯ Stop stayed 36px under a three-class
  rule. The 44px now names them under `.offline-row`, and ⋯'s Stop as
  `.m-menu .m-offline .offline-stop`. `test_every_thumbed_control_reaches_44px` holds
  those selectors, and `test_every_press_on_the_offline_row_answers_a_thumb` measures
  Save, Stop, Remove and Undo at a phone's coarse pointer in all three places the row is
  drawn: the reader's ⋯, a text's contents and a playlist's page. The desk is as it was.
- The Phrases tab counts the corrected lines it shows (targum-internal#716, P2 20). It
  read only the saved phrases, so a reader with three corrections and none saved saw
  "Phrases 0" over a list of three. The count is the saved phrases plus this language's
  corrections, as the record lists them, on Your Words and Your Phrases alike; Your
  Words now asks for the record once, after its rows, for that count alone.
- The Russian and French yardsticks, after qa-claude's read of targum#1343
  (targum-internal#752). A list is never replaced by one counted from fewer words, so a
  list made on the laptop from OPUS is not dropped at the month's turn by a box whose
  ledger lacks those counts (`yardstick.SHRINKS`, the lists of what readers bring, may
  still shrink); the Russian list ships by `targum tables push`. A reader learning French
  and Russian is measured in Russian, where a list exists, not answered "not measured"
  for French; `how_much_i_understand` takes a `language`, and its description no longer
  promises French lists. A subtitle's dialogue dash no longer opens a lemma.
- The yardsticks' keep rule, after qa-claude's read of targum#1345
  (targum-internal#752). A list is kept only where this ledger lacks one of the sources
  in its provenance (`yardstick.missing_sources`), not whenever the new count is
  smaller, so a fixed corpus whose count falls after a rule or annotator change still
  gets its new list. A changed `RULE` and `tables snapshot --force` always write.
  `tables push --register ru:conversation` carries one register's rows and no fixes, so
  a corpus counted for one list moves no other.
- `how_much_i_understand` says a word's meaning once when its noun and verb keys hold the
  same senses in another order (נשא, seen on the live call of 2026-11-19).
- A Sefaria range that starts mid-chapter keeps its verse numbers (targum-internal#530).
  `Genesis 1:20-2:3` was numbered from one, so its first verse was called 1:1, and a
  verse's ref is what the reader, a recording and Onkelos's names are keyed by
  (`sefaria.first_verse`).
- A build cancelled from its row on Your targums keeps the row, with "Cancelled. Nothing
  was used." and nothing to press, for about four seconds before it goes
  (targum-internal#716 P2-5). The page redraws its shelf from `/jobs` every three
  seconds, and the next draw dropped the row before its words could be read. Home's card
  already did this (#695). The kept row is not a live region: the cancel says its words
  once, and a screen reader is not told them again at every redraw.
- Ships keep file times, so saved copies don't refetch (#1247 follow-up, qa-claude).
  `deploy/ship-weekly.sh` copied each edition with `rsync -rL`, which stamps every file
  with the time of the ship. A saved copy refetches a file whose size or time changed, so
  every re-ship made saved copies of the issue download its recording again. It sends
  with `-rLt` now. The other ship scripts and `deploy.sh` already used `-a`; the
  `index.json` sends stay as they are, since nothing saved holds the index.
  `tests/test_ship_as_targum.py` holds every other rsync to the box to `-a` or `-t`.
- A news article is never a one-hour episode (targum-internal#736). An Israel Hayom
  opinion piece put in a chat set was quoted as a podcast episode of an hour, 60 credits.
  Its page has a "listen" button whose `<audio>` is a machine reading of the article, and
  `episode.find` took that player for an episode. Nothing said how long it ran, so
  `_prepare_episode` used its one-hour guess.
  - A page that calls itself an article (Open Graph `article`, or a schema.org Article
    type), doesn't also call itself an episode, and whose article runs to 200 words has
    its player checked before it is taken for an episode. The player is kept when it is
    served from a podcast host (libsyn, megaphone, simplecast, omny, anchor, buzzsprout,
    transistor, podbean, acast, spreaker, captivate, podtrac and others,
    `episode.PODCAST_HOSTS`). It is also kept when it runs more than twice as long as the
    article's words take to say at `SPEECH_WORDS_PER_MINUTE`. Otherwise it is the article
    read aloud, and the page is read as a text. Israel Hayom's read-aloud runs 258 s for
    529 words. Streetwise Hebrew's pages on tlv1.fm say Article, have 240–370 words of
    notes and play from libsyn, so they stay episodes (qa-claude on targum#1265).
  - Only the article's own feed can still make it an episode, with an item for that exact
    page that has audio. The site feed's newest item is somebody else's story. The match
    keeps the query that names a page (WordPress's `?p=`) and drops `utm_` and the like.
  - `@type` lists are read whole, so a PodcastEpisode anywhere in one counts.
  - An enclosure is audio only when it is typed `audio/*` or its name is an audio file
    (new `feeds.Item.enclosure_type`). News feeds hang untyped pictures on their items,
    some behind an image resizer with no suffix.
  - A recording found on a page is timed from its first megabyte (`ingest.url.opening`
    and `probe.timed`, as `describe_source` does for a bare link), so the quote is its
    own length. The length is kept for ten minutes by address, so the describe, the quote
    and the ingester pull it once. The hour stays only for a recording nothing could time.
  - The language was never taken from the title. The job's language column was empty,
    because the episode path sets none, and "היום" was the end of the title ("… | היום").
    The article now goes the text path, where the language is detected from its body.
  - On the box, 6 jobs had `episode` set and exactly 3,600 seconds. 4 were Israel Hayom
    articles, all quotes nobody confirmed, with nothing claimed. The other 2 were genuine
    omny recordings.
  - Tests: `tests/test_article_is_not_an_episode.py`, on saved pages in
    `tests/fixtures/articles/` (the publishers' shapes with made-up sentences).
- `/phrase` holds a selection's meaning to the same languages `/gloss` does
  (targum-internal#734, the second door of #732, found by qa-claude). It checked neither
  language: any source into any target was bought, the words' own language too, and the
  reader did not say which text it was in. Both codes are normalised
  (`serve.language_code`), the source has to be in `translate.prompts.READING`, the
  target one the reader reads or the text is translated into (the reader now sends
  `document`), and target == source is refused: a 400 before any model call. Since the
  sentence and translation are the page's, every new pair is a new purchase, so an
  account may buy 120 phrases an hour (`PHRASES_PER_HOUR`, on the `asked` table the
  sign-in links use), and past it gets a 429. An answer already held stays free and is
  never counted. One new string, in English and Russian. No spend.
- A curated video's public page answers for an id with capitals or `_`
  (`video-fr-_U1Fbsp6ugE`): `/library/<id>` only took lowercase slugs, so 42 of the 43
  French videos shipped on 2026-11-15 linked from `/library/k/fr/talk` to "Not found".
  Signed-in `/open/<id>` was never affected. Nothing with a dot or slash matches.
- Follow-ups to #1238 and #1247 (qa-claude):
  - `scripts/repair_unpunctuated.py --redraw` redraws only the parts named in `--parts`.
    It used to redraw every `subtitles/1` part in the folder, and a part redrawn but not
    rebuilt kept English keyed to paragraphs it no longer had. With `--spend`, its last
    lines say what it really spent, by model, even when the build dies partway. It spends
    outside `Library.claim`, so that line is what goes on targum-internal#727.
  - A saved page held from before stamps, or whose stamp differs from the server's, no
    longer takes the server's stamp (`offline.js`). It keeps one only while the two
    agree, the rule before #1247. A recording or a film still learns the server's cut.
  - Direction marks (U+200E/F and the embedding and isolate controls) no longer hide a
    track's marks from `ingest.subtitles.drawn`. A punctuated track with an RLM after
    each mark was read as bare of marks and closed a paragraph at every pause, mid-sentence
    or not.
- Connector tokens: one grant per app, and a grant left alone ends (targum-internal#722,
  design.md §12 2026-11-14).
  - Approving an app again revokes the reader's older access and refresh tokens for that
    app at the code exchange (`Store.replace_grant`), so a scope left out of the new
    request ends with the old grant. A refresh token that ended this way, or by
    Disconnect, is refused when presented and no longer takes the whole family down with
    it: only a refresh token that was rotated, and so has a child, signals a leak.
  - A refresh token expires after 90 days idle (`REFRESH_IDLE_DAYS`). Each use rotates
    it, so its `expires` is its own `made` plus 90 days; an idle one is refused and
    `sweep_tokens` removes it after the usual 30 days. Accounts schema 66→67: refresh
    tokens written before, which never expired, get their 90 days from the migration,
    so the deploy ends no live connection.
  - Account's What's connected shows the union of the scopes on an app's live tokens, in
    today's spelling, and leaves out expired tokens. An older "library chat" beside a
    newer "library record" now reads "library record chat" instead of losing `chat`.
    Disconnect still revokes everything for the app. `record_turn` and
    `Library.claim_turn` are unchanged. No spend.
- At a desk the word's card opens over the listening view (targum-internal#730, found by
  design's §14 pass on targum#1243). It floated at `.gloss-card`'s z-index 20 under
  `.listen-view`'s 29, so a word tapped there opened a card that was drawn and out of
  sight, and nothing on it could be pressed; the phone's sheet already stood over it at
  30. `body.listening #gloss-card` now stands at 32 beside the pick card. A browser test
  at 1440 taps a word in the listening view and presses a stage on its card. No new
  strings.
- A video's own subtitle track is punctuated when it has no full stops, and drawn into
  paragraphs (targum-internal#727). David's Doña Gracia video came with the creator's
  Hebrew track: 2,873 words with one full stop and one comma. It was taken as the source
  and never reached the #261 punctuation pass, so 25 minutes read as six "sentences" of up
  to 878 words in paragraphs of up to 1,343.
  - A track part with fewer full stops and commas than one in 30 words is now owed them,
    like a hearing (`ingest.subtitles.owes_punctuation`). On a build that may buy
    punctuation (`Build._refiner`), `transcribe_parts` sends the part to the same
    claude-sonnet-5 pass. It adds marks only and keeps every word as written. It never
    hears the part. It runs once: a part refined `…+punctuate/1` is not asked again.
  - Subtitle paragraphs are drawn at sentence ends (`ingest.subtitles.drawn`). A paragraph
    closes at the first sentence end after 60 words, at a pause after a sentence, at a
    change of voice, and where the model starts one. A track with no marks still closes
    one at a cue every 120 words. A cue is cut only where a paragraph closes inside it,
    and its two halves share its clock by their letters. Free, for every new subtitle
    build. Parts already on disk keep their paragraphs.
  - Spend: the quote for a subtitled YouTube video or a podcast with a transcript now
    prices the marks (`_punctuation_rate(..., written=True)`, about $0.006 a minute). The
    plan prices a track part's marks only, with no hearing and no guessed English.
  - Marks are bought only where they were priced (qa-claude on #1238). A part is owed
    them only when it is freshly written (`subtitles/2`) and has never been sent, and
    only inside the parts the run was quoted for: the pressed parts, or a first build's
    first part. A part that was built bare because no marks could be bought is recorded
    as `+unmarked` and is never re-marked later. Parts written as `subtitles/1` before
    this change are repaired only on purpose (`scripts/repair_unpunctuated.py`).
  - Bought marks are cached on the track's words and the punctuator, so the same video
    pasted into a new folder does not pay for them again. Laptop re-timing keeps the
    `+punctuate/1` marker (`aligned_name`), so a part the model refused is not bought
    again after it is re-timed.
  - A track with commas but fewer than one sentence end in 100 words is owed marks too.
    Direction marks (U+200E/F, U+202A–E, U+2066–9) no longer hide a full stop.
- Your Progress no longer reads a failed sync as an empty account (targum-internal#726,
  the fault #725 fixed on Your Words). When `/account/me` answered and `/sync` failed, a
  browser with no saved words was told "Your progress starts with the first word you
  mark". Now it shows the page's "We couldn't load your progress." panel with Try again.
  A browser with saved words draws its progress from them under "We couldn't load your
  latest progress. This is what's saved on this device." with Try again, which asks again
  in place (`TargumSync.pullAgain`). Offline the line says "You're offline." and asks
  again when the connection is back. Any sync that answers later takes the line or the
  panel away. A failed sync still writes nothing. No spend. Two new strings in English
  and Russian (`progress.stale`, `progress.stale.offline`); the Russian waits on ling-ru's
  first pass.
- A text saved for offline now follows its text, and Remove on Saved can be undone
  (targum-internal#720, P1 4 and P2 9; design.md §12, "An offline copy follows its text
  when opened online, and Remove can be undone", 2026-11-14).
  - Since 2026-10-29 a reader opened on the site names its files, and the worker never
    kept that page as the offline copy, so a saved text stayed as it was saved: a
    corrected line never reached the plane. A served reader now says which build it is
    (`X-Targum-Version`, the page on disk and the language its chrome is in), the same
    whether it went out named or whole. When a saved page opens online as another build
    than its copy, the worker asks for it again, whole, as a save does, and keeps that.
    The page is then told, and the text's other files follow. `/offline.json` now gives
    each file a stamp (its size and when it was written), and the saved text keeps the
    stamps. So a new recording is fetched, a recording or film re-cut under the same name
    is fetched again, and anything unchanged is not fetched. A file kept before stamps
    existed is left as it is, so old copies don't download their films again. A failed
    or redirected refetch leaves the copy as it was. The same build opened again fetches
    nothing more. A copy kept before this change carries no version, so its next open
    online replaces it.
  - Remove and Remove all on Saved on this device no longer take effect for good at once.
    The row (or, for all, the line where Remove all stood) says "Removed · Undo" for
    8 seconds, with no confirm. Undo puts back exactly what was removed, offline too,
    because the files stay in the cache until the line goes (`TargumOffline.take`,
    `takeAll`). While it holds, another tab's sweep leaves those files alone, and Undo
    puts nothing back if the files have gone meanwhile (a sign-out in another tab). The
    line waits while Undo has the keyboard or the pointer. Signing out still clears
    everything at once (`removeAll`).
  No spend. Four new strings in English and Russian (`saved.removed`, `saved.undo`,
  `saved.undo-named`, `saved.undo-all`); the Russian waits on ling-ru's first pass.
- Connect passes more of design's §14 finish bar (targum-internal#721).
  - With no credits left, the approval page's well no longer says "You have 0 credits
    left this month, about 0 min of audio or video." It says "You've used this month's
    credits. They come back on {date}.", the date from the same month boundary the claim
    counts from (`_sub_credits`). What the grant allows and how a turn spends are
    unchanged.
  - The refused Connect's only way on, "How connecting works", was 136 × 20 at 390. Every
    link in a door's quiet last line (`.gate .aside a`) now has sign-in's centred 44px
    reach under a coarse pointer, and is in the §8 registry.
  - "Signed in as" may break the address before its "@", so a hyphen in the name no
    longer splits it.
  - When the browser refuses Copy, the button says "Press Ctrl+C" (⌘C on a Mac) beside
    the selected address, and a live region says it too.
  - "Another app" puts the heading back to "Learn Hebrew in your own app" and the small
    approval page to "Connect this app to targum", instead of keeping the last app picked.
  - Your account no longer says "Nothing is connected yet" right under "Disconnected.":
    after a Disconnect it says "Nothing is connected."
  No spend. Four new strings in English and Russian (`connect.page.credits-used`,
  `connect.demo.press-to-copy`, `connect.page.in-your-app`,
  `you.page.connections-none-now`); the Russian waits on ling-ru's first pass.
- The first run passes more of design's §14 finish bar (targum-internal#723).
  - The first text's named back no longer names the arrival. It said "← Welcome —
    targum", and for a Russian browser asked the tongue question "← What is your native
    language?Какой у вас родной язык?", and it led to `/welcome`, which only sends home.
    The arrival now names itself as Your targums in the page's language and its back
    goes to `/` (`data-came-href` on the body, read by `came.js`).
  - A slow `/account/me` no longer leaves `/welcome` on "Opening…" for good. The 3 s
    slow line waited only on the shelf; it waits on both answers now, and says "We're
    still loading the library." with Try again. Home had the same gap with the shelf in
    and the account held (#695): its slow line now runs until the page is shown, and
    Try again loads the page again when the shelf is already in.
  - The slow and failed lines' Try again sits on the sentence's baseline at 390.
  - On a phone, the first step's row is the chevron's height, so "1 of 5" and EN · RU
    share a line and «1 из 5» no longer touches the heading.
  - The language and level groups are one Tab stop each, the chosen option, and the
    arrow keys move the choice.
  No spend. No new strings: the slow line, Try again and Your targums use existing
  keys.
- Two offline browser tests wait for the Saved page's rows before counting them
  (targum-internal#718). The away line shows as the page loads and the rows only once
  the cache's index has been read, so on a slow CI runner the first-save test counted
  no "Saved by you" rows. With `draw()` held back 1.5 s the old test fails and the new
  one passes. Tests only; nothing a reader sees changes.
- Your account passes more of design's §14 finish bar (targum-internal#719).
  - The bar no longer says "Sign in" while the account is still answering. The account
    button is a quiet empty circle that opens nothing until `/account/me` answers, then
    the initials, or Sign in only when the account says nobody is signed in. Pages that
    never start sync (the plans, a series, a set) settle the corner from the same shared
    answer, so it is not a second request.
  - A setting that fails to save says so. Your languages, the Hebrew form of address,
    every rung, Stop/Start recording, Erase what's recorded, Stop/Start counting and
    Accept the grant now draw the control back to what the account kept and say "We
    couldn't save that." with the clay mark and Try again on a dropped connection or a
    5xx. A refused language or rung is a clay line, not the quiet one "Saved." uses.
    "Saved.", "Stopped." and "Erased." are said only when the account's answer says so.
    A switch or Accept whose answer was lost asks the account afresh and shows what it
    holds, so a consent the server did change is never drawn back as it was.
  - Export's answer ("Downloaded targum.json.", "We couldn't make the file.") is under
    Export, not under Delete, and goes when Delete is pressed.
  - Erase what's recorded has "Keep it" beside its second question, with the focus, as
    Delete has. The clay mark stays on its sentence's line in a narrow column. Slow's Try
    again is the same tonal press on its own row as not reached's. The form of address is
    one Tab stop with the arrow keys between its two choices.
  - What deletion and export do is unchanged; only what the page says about them moved.
  No spend. Two new strings in English and Russian (`you.could-not-save`,
  `you.page.record-keep`), for ling-ru.
- Saved on this device, its finish bar (targum-internal#720, P1 1–3 and P2 6, 7, 10, 11).
  At a desk the table gave the title what was left, about 70px (40px in Russian), so no
  title could be read and Keep ran into the ×. The card is now one grid with every row
  a subgrid: the title takes at least 12rem and wraps to two lines before it is cut, and
  Kind, Size, Saved and Keep are as wide as their widest. Where the card is narrower
  than that the Saved column goes and Keep is its pin, then Kind joins the line under
  the title. A full device's one press read "Saved on this device", the success
  row's words; it now reads "Make room" (`offline.make-room`) and goes to the Saved page.
  From 90% used, the Space card says "Nearly full. Remove what you've finished
  to make room." (`saved.page.nearly-full`), the meter turns clay and both tables put
  the largest first; a browser with no estimate says nothing. The clay mark of a fault
  line stays on its sentence's line when the sentence wraps (shared, so the reader menu
  and the playlist page too). `/offline.json` says whether a text has a recording and
  its language, so a recording inside the page reads "text and recording" and a Hebrew
  title carries `lang`. The lede waits for rows; the title's link reaches its whole
  column and Keep is 44px wide under a thumb. Two new strings, in Russian for ling-ru.
- Shared spellings are filed by part of speech (targum-internal#701). פה "here" read
  "mouth", שום "any" read "garlic; any", כלל "at all" read "rule", because only עם, את,
  אל, עד and תחת were split. `models.SPLIT_BY_POS` now also splits פה, שום, אי, מי,
  אתן, כלל, אף, רב, רבה, אחר, שבע, חדש, חדשה, זמן, לבוש, ועד and סמך, each on the parts
  of speech that are a different word, with new marks (adjective, determiner, number,
  particle, conjunction). A noun or adjective that is a verb's מ-participle, which DICTA
  gives the verb's lemma (המטפל under טיפל, "treated"), is filed as `טיפל (participle)`.
  A verb whose lemma ends in ה is left out, because its מ-word is mostly a noun of its own
  (מטה, משקה, מראה). Computed in `Token.glossed_as`: no rename, no `SCHEMA_VERSION`, and
  every other word keeps its key. The next deploy's `rebuild --gloss` buys the new keys:
  66 on the laptop's library, scenes and transcripts, 137 over all of `targum-out`, each
  for English and Russian, a few cents.
- Upload's polish and Your targums' nits (targum-internal#715 P2-12, #716). A failed
  build says its reason once: the card drew the job's `said`, "We couldn't get it ready.
  We couldn't finish this on our side…", and now draws `why`. Done opens the reader at
  once instead of waiting on `/cover`, and asks `/cover` only where `/account/me` says
  this viewer may draw (`covers`, the operator's), sent `keepalive` for the one text
  built. A post's "What we found" names who posted it and counts its caption's words and
  its pictures. Instagram-unavailable says to bring the post in, beside its Bring a post
  press. A podcast's "each made as you reach it" keeps "it" with its verb at 390px. The
  palette's copy of a text's one figure gains the counted-no-words gate, says it through
  `figureSaid` where the page has it, and a test holds it to `figure.js` line for line.
  Recent's slow Try again asks the shelf again in place rather than reloading. Five new
  strings in English and Russian, one changed, for ling-ru. No spend.
- The Library, second pass on its finish bar (targum-internal#696). The one search's
  Library rows say their band and figure as the shelf does: a copy on the shared shelf
  is measured on its own words, else the catalogue's index in running words, each with
  our estimate where it is the figure and banded by it (the rows said nothing where the
  shelf said "About 93%"). The reader's estimate is worked out once a language per
  search, and the "more in another language" rows are measured only where shown. The
  search's Level is the desk's own menu, the language pill's twin, beside the tabs at
  every width (it was a native select, and gone on a phone). Offline, a text nobody has
  built is greyed with "Getting a text ready needs a connection." as its own foot line,
  on the shelf and in See all. Hebrew words inside an English blurb or byline each say
  their own language. One new string in English and Russian, for ling-ru. No spend.
- Stop and claim follow-ups to #1217 (targum-internal#715). A gift recording's Stop no
  longer asks the credits question: jobs and the waiting card's rows ahead carry
  `metered`, and Stop asks on it rather than on `audio`. A free reader pressing a credited
  retry is told the need with the credit taken off, as the quote said. A stop says the
  credits its receipt used before it looks at money. The Russian quote's
  «Осталось {n} баллов в этом месяце» now matches `building.credits.left`. No spend.
- Your targums, second pass on its finish bar (targum-internal#716). Offline, New
  playlist, a playlist's Save for offline, Pause, Resume and the cap's Save are greyed
  with "This needs a connection." as Upload's presses are. Recent, Playlists and
  Subscriptions draw one fault block (Try again, what is still here, Tell us), and
  Recent's slow line has Try again as the others do. A subscription chip at nought is
  left out. What the reader cancelled is never New, says "You cancelled this", and the
  tab's count leaves it out. Find matches who wrote a text. A recording is tagged Audio
  (or Podcast), not Text or Article. At a desk the shelf's rows share one grid, so the
  tag and time columns are as wide as this shelf needs and a title gets the rest (192px
  to 250px and more at 1440). The search palette says a text's one figure, our estimate
  labelled as ours, and `/search.json` sends `estimated` beside the marked share. The
  contents page has its own string instead of borrowing the chooser's
  `suggest.estimated`. Four new strings in English and Russian, for ling-ru. No spend.
- `/gloss` buys a word's meaning only in the pair the page is showing
  (targum-internal#717). The target was whatever the page sent, so any signed-in page
  could make targum buy meanings into any language, the word's own included. It is now
  one of the reader's languages or one the text is translated into; anything else,
  and the word's own language until #538 is decided, is a plain refusal with no model
  call. The free cache peek is unchanged. One new string, with its Russian.
- `targum serve` no longer aborts two minutes after a start (targum-internal#667). The
  first news round's six workers ran trafilatura side by side, and its one lxml parser,
  shared across threads, corrupted libxml2's memory: `free(): invalid pointer`, `double
  free or corruption` or a segfault, seven times in fourteen days, each a ~17 s outage.
  pymorphy3's dictionary load only preceded it in the log. trafilatura is now entered one
  thread at a time (`ingest.url.TRAFILATURA`); on a laptop six threads on the box's lxml
  6.1.2 / libxml2 2.14.6 crashed or hung in 14–17 runs of 20, and in none with the lock.
  No spend, no new strings.
- Upload passes more of design's §14 finish bar (targum-internal#715).
  - Stopping a build no longer says the reader paid. The question says a recording's
    done part still uses credits and a text uses none; the end says what the stop's own
    receipt used ("You stopped it. It used 2 credits.", or "Nothing was used"), from a
    new `used` on the job, read back from the row's `length` after a restart.
  - A recording that needs more credits than are left is refused at its quote, in the
    words the claim would use, rather than at Confirm (`Library.short_of_month`). The
    claim already refused it; nothing anybody is charged changed.
  - A video's or podcast's quote says how much you know when "What we found" can't, and
    names the show and who presents it under the title.
  - One filled press on "in the Library" and on done; the line under the box goes away
    when the card or the can't-reach band answers it.
  - Hebrew titles carry their language in the Library line, "Yours, ahead of it" and the
    description search. Waiting says it once, in "text", and the card's Cancel says
    Cancel. Cancelled and stopped end with "Upload something else".
  - Change labels its picker once, under "Translations in"; with nothing new to make,
    the notice has Your targums and the file controls are off with Upload.
  - Russian: the balance says «Баллов осталось в этом месяце: 480», and sizes say КБ/МБ.
  No spend. New strings in English and Russian (ling-ru's first pass in the PR).
- Your targums passes more of its finish bar (targum-internal#716). One text says one
  figure for how much of it you know: its shelf row's meter, its playlist row, the
  playlist's head, its contents page, the reader's playlist panel and the end card now
  say what Continue says, our estimate labelled as ours until your marks settle it (one
  helper, `TargumStrings.figure` in `figure.js`, and its twin in the reader's `list.js`;
  the server sends `estimated` with a playlist's and an end card's rows, and the contents
  page measures the whole text as the shelf does). Offline, a playlist's "Not on this device" is a line under the
  title, no longer a column one word a line. The tabs stay with nothing on the shelf and
  while the shelf is slow or failed; a row waiting in line says Waiting with no meter; a
  paused subscription draws no Mail card; waiting for the cap is muted ink and Raise the
  cap teal, not the error red; a failed playlist item is counted apart ("2 of 3 done · 1
  failed") and named by its medium; a move keeps the titles' `lang`; a phone is told
  "Drag ≡ to reorder."; an empty playlist offers no Save for offline. A page of playlists
  asks for the reader's estimate once a language. Six new Russian lines, for ling-ru.
  No spend.
- The Russian interface reads better in 44 places (ling-ru's sweep, loop item 16 of
  2026-11-13). "Known" is «знаю» or «вы знаете» in the app, never «знакомо» or
  «известно» (17; the front page's demo keeps «знакомо N%», a stranger's figure is
  never "you", design.md §12); Revival-era Hebrew is «Возрождённый иврит», no longer «эпохи
  Возрождения», which is the Renaissance (4); seven errors get back the next
  step the Russian had dropped; Telegram's «ваша полка» is «Ваши тексты», and chat, Your
  Progress and full screen have one name each across the pages. One binyan label had a
  Latin "h" in it. English is unchanged, so `strings/from/ru.json` is too. No spend.
- On Your Words, the word said is the last one pressed (targum-internal#713). `vocab.js`
  played whichever `/say-word` clip came back last, so a slow answer for the first word
  stopped the second and said the first. A clip that comes back after another word was
  pressed is now kept for next time but not played. Four browser tests that slept for a
  fixed time and then asserted, and that failed once each on CI between 2026-11-10 and
  11-13, now wait for the response or the page's state instead: the Add page's pairing
  (and the three other tests that price on Add), the reader's Look it up, two Hear presses
  on Your Words, and the account page's held `/account/me`, which could stay held for good
  when Playwright handed the route over after `goto` returned. Each passed 20 of 20 alone.
  #649 and #663 did not recur. No spend, no new strings.
- Your Progress passes more of design's §14 finish bar (targum-internal#714).
  - A reader fresh from the words check, with no word marked, sees the level the check
    gave ("From your words check") and Texts by level, the first-visit line under them.
    It said "Your progress starts with the first word you mark" (design.md §12,
    2026-11-04).
  - Past 3 s the wait says "This is taking longer than usual." with Try again, and How
    much Hebrew you understand draws on its own answer instead of waiting for the story.
  - A failed story is said once, with Try again and Tell us. What next hides instead of
    repeating it, and the cards that loaded stay.
  - With the account unreached and no initials held, the bar no longer says "Sign in" to a
    reader who may be signed in.
  - French, Russian and Italian "Texts at your level now" leave out a text under the
    card's 95% (`touchstones.at_level(floor=)`).
  - Words you knew labels its points and its 100% line. A weekly's English level is no
    longer inside its Hebrew title. Week one points What next at the beginner texts.
    Aramaic offers Open the Library and stops promising a measurement. Russian «Считаем с
    30 окт.» has one full stop. The week axis names every week by its date, an open topic
    is a wash instead of a second ring, and the phone's experimental note lines up with
    the title.
  - Four new strings in English and Russian. No spend.
- Russian words are checked against OpenRussian's tables at page-build and count time
  (`annotate.russian_check`; targum-internal#708, #709, #710, from ling-ru's analyser read
  of 2026-11-13). A short adjective or participle no longer has a case (строга, пусты,
  подписаны), and the card says "short form"; a comparative (выше) says "comparative".
  будет and будешь are future, a perfective's present-future is its future, and a form the
  table has only as an imperative is one, even where it was tagged as a name (Бери, Пей)
  or a future (войди). A lemma the table can witness replaces an invented or wrong one
  (пирах under пир, "в уху" under уха, "еще вина" under вино), a hyphen particle leaves the
  lemma (плакать-то), and a word tagged as a name that the table knows as a common word
  takes that word. The page (`lemma_check.mended`) and the counts (`occurrences.VERSION`
  16, a free recount) read the same mended rows; nothing is re-annotated, no annotator is
  renamed, and a machine without the tables builds as before. Over the laptop's 245,368
  Russian tokens ling-ru's detectors on the kinds this touches fall from 4,564 hits to
  1,433, and her 814 hand-read tokens from 65 errors to 39 (80 to 48 per 1,000).
  Two new strings, Russian included. No spend.
- The reader's finish bar (targum-internal#703, design's §14 pass). "Done, and mark n
  words known" is the quiet link beside Done that design.md §12 (2026-10-13) asks for, at
  the end of a text and under a picture, where it had been an outlined pill and the
  biggest thing on Theatre's end card. On a phone the words tab under a video stands in a
  band of paper at the foot, as the bar stands at the top, so the transcript goes under
  the band and not under the tab, and the last line still scrolls clear. Hebrew in a
  podcast's or a video's head, in the end card's chips and in the forms table says its own
  language and direction. The speed under the picture, the bar's title, the Listening view
  and a line's own play reach 44px under a thumb, and a phone's page arrows stand inside
  its edges. A Latin name in a Hebrew line ("Yair Lapid") is no longer drawn and counted
  as a word to learn. No new strings, no spend.
- Four findings of the security read of 2026-11-13 (targum-internal#704–#707).
  `/credits/words` and `/credits?speaker=`, open to strangers, no longer read the 2.7 MB
  voice manifest and stat every recording on each call (~65 ms, a cheap way to keep a
  core busy): the speakers are worked out once per manifest and per set of files on disk,
  as `voices.index` is, and a call is a lookup (#704). A mailing post (sign-in, waitlist,
  signup, the weekly) from a browser that sends no `Sec-Fetch-Site` is refused when its
  `Origin` is present and not ours; where `Sec-Fetch-Site` is sent it decides, since our
  `no-referrer` pages make a browser's own form post say `Origin: null`, and curl, with
  neither, still passes (#705). `/prepare` keeps only the fields a page sends (an
  allow-list), so a request can no longer name a find to retire for everyone, count as a
  find opened, or voice a section as a build that claims no credits; and a refused video
  retires a find only when it was the find's own address (#706). A
  subscription build its reader cancelled or stopped no longer stays "building": its item
  is listed with a press and never built again by itself, and the cap counts what the
  build settled to (#707). No new strings, no spend.
- The Library's finish bar (targum-internal#696, design's §14 pass). Signed in,
  `/library/<id>` no longer serves the stranger's page (Join the waitlist, no share known,
  two primaries): it sends the reader through `/open/<id>`, into the reader or onto the
  Library card. A stranger's page about a video or a talk says Watch it or Listen to it
  and its minutes, not "minutes of reading", groups its word count ("1,129 words"), and
  sets a Hebrew byline upright under `lang="he"`. A pressed build follows its job as
  Home's waiting card does: "Waiting behind n builds" in line, the job's own line while it
  runs, Cancel beside the press (`cancel.js`), and on cancelled, failed or blocked the
  poll stops and the row can be pressed again. See all's Language menu names the shelf
  on show and offers every language the account learns. On a phone the search's tabs
  keep their height under the language pill. "About 93%" no longer breaks in the %
  column, and a phone row's length wraps instead of running into it. Nine new strings,
  Russian included. No spend.
- /how and /credits weigh less before they paint (targum-internal#484, step 2). /how
  carried all of `reader.css`, 208 kB, for its examples' few rules; it now loads
  `public-page.css` like /about, the text and legal pages, with /how's rules added by
  `scripts/public_page_css.py`, and the browser test holds that every element on /how
  computes the same style as with the two sheets. /credits drew every speaker's every word
  linked to its Commons page, 3,546 links and 863 kB; a speaker's words are now fetched
  from `/credits/words` on this origin when their row is opened (`credits.js`), and
  without a script the row's link opens `/credits?speaker=` with that row drawn. Every
  file's CC BY-SA credit is still on the page it was, one press later. No spend; one new
  string, Russian listed in the PR.
- Home passes more of its finish bar (targum-internal#695, design's §14 pass of
  2026-11-13). Offline, a row of All your targums says "Not on this device" on a line
  under its title rather than one word a line in a column of its own; on the Library's
  shelf and portion cards it is the card's own last line, not a gap between cards (#696
  P1 5); and a browser that cannot save marks its links too. Upload your own is greyed
  with "Uploading needs a connection." under it instead of being marked as a text. A build waiting in line says "Waiting behind 2 builds" with no bar, and one
  running says the server's line ("12 of 40 sentences ready."). More that fit you is
  asked again with the card's filter (`POST /find {"more_fit": true}`, held by
  `filter_holds`; a topic holds none), never lists the pick on show, and is not drawn
  where the card says nothing fits. The show, who presents it and who makes it carry
  `lang` where their letters are Hebrew or Russian. Continue says one noun per text
  (an article's parts, a book's chapters), "of the whole video" or "recording" where it
  is one, and drops a Wikinews or Wikipedia suffix from a title; a video's row says
  "9 min video". A cancelled build's card stays four seconds with what was said. A bare
  link's tile is a link glyph and an episode keeps its colour once building. A building
  row says Building once at a desk. Something else and Filter are text presses in teal,
  and stay on one line in Russian. Start here says what the scene is, how long and its
  share. Under a coarse pointer ⋯ and More's rows answer over 44px. A desk row's meter
  column is narrower, so a Russian row keeps its length. No spend; six new strings and two
  Russian lines changed, listed in the PR.
- A podcast episode or a video says where it is from (targum-internal#691). Home's pick
  names the show first under the title, with who makes it and the day ("השעה הבינלאומית ↗
  · כאן · 9 Nov"), its tile is the show's letter, and the link opens the episode's own
  page where the feed gave one rather than the bare audio file. Pressing Listen carries
  the episode's title, show and who into the job, so the card waiting for it is named by
  the episode, never the audio file's address, wears the show's letter, and says where it
  came from: Suggested, Subscribed, Library or Uploaded · getting ready. A video's
  channel and a subscription's show ride the same way. The reader writes `from.json`
  beside itself at build and draws a head from it (the post head's anatomy: the show's
  letter, the show, who and the day, and "The original ↗"), and the listening view names
  the show before the part. Two columns on `find` (`page`, `author`; schema 64); a find
  kept before them reads who off `podcasts.json`. A host's own name is not in the
  reviewed list and is not fetched. `/prepare` drops a request's `named`. No spend; four new
  strings, Russian listed in the PR.
- A podcast says who presents it (targum-internal#691, after #1197). The nightly pool
  keeps the feed's `itunes:author` off the feed it already reads: the item's own where a
  show has several presenters, else the channel's, as plain text of at most 120
  characters. Home's pick, the card waiting for a build and the reader's head now say
  "presenter · maker" ("השעה הבינלאומית ↗ · ערן סיקורל · כאן · 9 Nov"), each name in its
  own isolate. A presenter that only repeats the show or who makes it ("כאן | תאגיד
  השידור") is not said twice. One column on `find` (`presenter`; schema 66), kept apart
  from `author`, which stays who makes the show. A find kept before it says the maker,
  as it did, and the Listen press now takes that maker off the reviewed list too. No new
  fetch, no spend, no new strings.
- Texts by level no longer says Easy for you above the Reading level card
  (targum-internal#693). A Hebrew reader at dalet, about B2, saw every row from A1 to C2
  ticked and Past C2 as Next. C2 had one measured text and it was readable, so C2 counted
  as easy, and the climb ticked every row under it. On the page, a row's text state won
  over its "{n} words to go". A level is now decided by its texts only with 10 or more
  measured texts (`touchstones.SAMPLE`), and more than half of them must be readable. A
  level the reader's words reach, with fewer texts than that, is easy by the words. A
  level they do not reach is never Easy or Next, so it says its words to go, and C1's
  number is the card's. A reader whose level comes from the words check is reached up to
  that level. No spend, no new strings.
- Home's one card has one Listen (targum-internal#692). With a podcast picked and Listen
  chosen in the filter the row read Listen · Something else · Listen ▾ in the same pill,
  and the filled Upload under it was the heaviest press on the card. The filter now says
  the kinds it shows, Texts · Videos · Audio, and stands at the row's end; the pick's verb
  is the card's one filled press; Upload is a quiet line press, "Upload your own", further
  down with a thumb's 44px. design.md §12, 2026-11-13.
- Two connector test files no longer leave the connector on for the files after them
  (targum-internal#690). `test_oauth_serve.py` and `test_mcp_http.py` each set
  `TARGUM_CONNECTOR=1` bare in a module fixture and never put it back, so
  `test_hosted::test_llms_txt_names_no_connector_that_is_shut` failed whenever it ran
  after either one in the same process. Both fixtures now hold it on a
  `pytest.MonkeyPatch` that is undone when the file ends, and the "every door is shut"
  test clears it with `monkeypatch`. Tests only. No spend, no new strings.
- The front door's four P1s from design's §14 finish bar (targum-internal#477,
  2026-11-12). On a text page, the edition, licence and publisher links are now teal, not
  the browser's blue. /about, /how and /credits now have the front door's bar (the mark,
  EN / RU, Sign in and the waitlist) in place of a lone Sign in. /how and /credits answer
  `?lang=ru`. /about stays English for everybody (David, 2026-11-12): its RU goes to the
  front door in Russian, and the sitemap makes no Russian claim for it. If the try box's
  link would not open, the box now says "We couldn't open that link. Check it and try
  again." (`door.no-answer`). It used to say Upload's "Paste its text here instead",
  under a box that takes only a link. On /how, ספר is a blank filled with
  `<span lang="he" dir="rtl">`. It was in the English and Russian sentence with no
  `lang`. A brand test now refuses Hebrew letters in any string a template says. No
  spend, no new strings. One string, `how.spelling.said`, has its Hebrew word swapped for
  a `{word}` blank in English and Russian.
- The front door's P2s from design's §14 finish bar (targum-internal#477, 2026-11-12).
  Offline, Try it and Join no longer drop the visitor on the browser's error page: the
  popup stays and says `door.offline`; only a server that answered with nothing to read
  falls back to the plain post. The landing, /aliyah and /connect sell one figure, the
  Hebrew shelf's exact count, the number /library's Hebrew heading says, in three new
  counted keys; the three stale "hundreds" / "more than 700" keys are gone. The word
  card's Here row says the form and its meaning on one line and the grammar quieter under
  them, so "crack" no longer sits alone. /connect's demo says "this learner knows 91% of
  the words" (`connect.example.known`). The Torah demo's last line is keyed
  (`landing.demo.that-aliyah-is-on-your-progress`), and the unkeyed-English test now
  catches a sentence on either half of a ternary. The try box's waiting tile draws a
  link and holds still under reduced motion. /account/signin carries the public head
  (description, canonical, og:image). A note page (the JS-off waitlist answers, the
  weekly's confirm) no longer asks "Join the waitlist →" in its foot. A row whose title
  is in the page's language draws no English gloss under it, and a catalogue translation
  note is said only on an English page. Under a coarse pointer /connect's bar and email
  field, the text page's credit links, the legal pages' mark and /credits' rows reach
  44px. No spend. New strings: `door.offline`, `connect.example.known`,
  `landing.demo.that-aliyah-is-on-your-progress`, and the counted
  `landing.page.free-hebrew-texts-and-videos`, `landing.page.library-count` and
  `connect.page.library-count`, in English and Russian (ling-en, ling-ru).
- /how no longer says the reader takes the vowels off (targum-internal#477, 2026-11-13).
  A text targum pointed opens without vowels and the reader turns them on; only one whose
  source brought them opens pointed. `how.vowels.said` now says so in English and Russian,
  and the page's own example, the weekly's, opens bare as it would in a reader. The
  Grammar tab's rules (`practice.rule.*`) said ה, יו and the other endings inside an
  English or Russian sentence with no `lang` or `dir`: each Hebrew run is now its own
  `<span lang="he" dir="rtl">`, built as DOM, never parsed as markup. The letters left the
  catalogue for `{letter}`, `{one}` and `{two}` blanks the server fills
  (`practices._RULE_HEBREW`), and a brand test now refuses Hebrew letters in any string
  Python says, as it does for the templates. No spend. Eleven strings changed in English
  and Russian: `how.vowels.said` (new Russian, ling-ru) and ten `practice.rule.*` keys
  (blanks only).
- French difficulty picks Morphalou up when it lands, and the fetch streams it
  (targum-internal#682). deploy.sh restarts the service before `targum models fetch
  morphalou`, so on a fresh or restored box the first French words were measured without
  the lexicon and that absence was cached until the next restart. A missing table is now
  looked for again on the next word, and a band measured without it is never reused once
  it is there. The fetch no longer holds the zip in memory or decodes the 106 MB table out
  of it: both are streamed to disk a megabyte at a time and renamed into place whole, the
  table last. Peak memory on a laptop fetch, from a local copy: 623–634 MB before, 93 MB
  after, of which 75 MB is Python and its imports. The deploy test also checks the step
  runs as the targum user. No spend, no new strings.
- Possessive его is its own word, as её and их are, and spaCy's tag for a Russian word
  with ё is repaired where it read the ё wrong (targum-internal#683). His brother (его
  брата) was filed under он. Where spaCy calls его, её or их an object or a subject, that
  stands. Otherwise the word is the possessive when it stands next to its noun, straight
  after it or before it with only adjectives between. The exceptions are objects: after a
  personal pronoun (мы его поймаем), a verb spaCy took for a noun (Одел его), a quantity
  (тысячи их), or a transitive verb whose subject follows and is a person or an animal
  (ожидают его просители). spaCy's tagger barely knows ё (идёт a noun, щёки a verb), so
  a sentence with ё is read a second time with е. The е tag is taken only for a ё-word the
  dictionary has no reading of under its own tag and has one under the е tag: about 300
  of 3,123 on the laptop's shelf, and no word without ё moves. Over the 5,057 segments
  with ё or его/её/их, 406 of 107,935 lemmas change, read one by one: 376 better, 28
  worse, 2 neither. Both reach readers at ru-local's next rename, which this change does
  not make. No spend, no new strings.
- A long address in "We've sent a link to …" wraps on a phone (targum-internal#687).
  The line had nothing to break it, so a 60-character address widened a 320px page to
  653px: sideways scroll. It now wraps anywhere, in the account menu and on the sign-in
  door, pinned in English and Russian by `tests/test_long_address_browser.py`. No spend,
  no new strings.
- Sign-in, `/signup`, `/waitlist` and `/weekly/subscribe` refuse a post from another
  site (targum-internal#688). A form elsewhere could post to any of them and have a link
  mailed to an address it chose, counted against the visitor's address. A post whose
  browser says `Sec-Fetch-Site: cross-site` is now answered 403; same-origin, same-site,
  `none` and no header at all (an old browser, curl) still get through. Sign-in also
  takes only a body sent as `application/json` (415 otherwise), since a text/plain body
  that parses as JSON needs no preflight. No spend, no new strings.
- A Russian lemma spelled with ё is as common in the estimate as its е spelling
  (targum-internal#684). wordfreq ranks the two apart (еще 38th, ещё 155th; черный
  2,425th, чёрный 5,929th), and the estimate looked the lemma up as spelled, so once
  ru-local restores ё (targum#1173) ещё, чёрный and мёд would have been scored rarer than
  they are. The lookup now takes the commoner spelling, Russian only; Hebrew's held-out
  marks still read AUC 0.918. No spend, no new strings.
- `mirror_drop`'s 2 s give-up under a held corpus-ledger lock is pinned by a test
  (targum-internal#680): reverting it to sqlite's 30 s default now fails one. Its
  docstring says plainly that a missed drop is not swept: the row stays current, and
  `backfill` never replaces it. No ledger stage has a `Cache.drop` caller yet, so no drop
  is missed today. No spend, no new strings.
- A Russian root keeps one meaning across English wording (targum-internal#596). The
  sense index (`root_card._clusters`) compared a root's senses word for word, so крас
  "beauty" and "beautiful", здоров "health" and "healthy", гроз "threat" and "threaten"
  were two meanings, and a family asked from one left the other out. Russian senses are
  now stemmed first (`root_card.stem_en`), "be" and a bracketed note dropped: 24 false
  splits over 23 roots merge in the 2026-10-31 lexicon, and the real homonyms (мир, лет,
  нос, долг, гор, вод, мер, пар) stay apart, and a ";" keeps two meanings apart (коса
  "braid; scythe"). Hebrew is not stemmed, because one of its senses would join עצב's
  "sad" to its "shape". A morph, variant or prefix that is not Cyrillic once folded
  ("step", "टоск", "мел})") is left out with a log line instead of reaching the card. The
  private lexicon's root errors from ling-ru's check are fixed in the file itself. No
  spend, no new strings.
- Sign-in's own 502, when the mailer fails, is told as the server's fault
  (targum-internal#681, from qa-claude's read of targum#1168). It carries an `error`, so
  `signin.js` still put "We couldn't send the link. Try again in a minute." under the
  address field with the clay outline, as if the address were wrong. Every status of 500
  or more now goes to the form's answer line, with the body's `error` as its words where
  there is a sentence and `signin.server-fault` where there is none, or where `error` is
  an object, a number or a machine's word (`TargumFault.words`, #468); the field is left
  unmarked, and the keyboard goes back to the press only where it had fallen to the page.
  A 4xx still goes under the field. Browser tests pin the real 502 in English and Russian,
  the odd `error` shapes, a reader who moved focus meanwhile, a 429 under the field, and the Russian
  one-line case now with the Russian refusal, so «Встаньте в список ожидания» is the link
  measured at 320 and 360. No spend, no new strings.
- With the door open, every door says so (targum-internal#671; design.md §12,
  2026-11-10). With `TARGUM_OPEN_SIGNUP` and plans on, sign-in opened accounts and every
  page still asked a stranger to join a waitlist. Each template that draws it now asks
  `door_is_open()` (`serve.signup_is_open`): the bar, the foot, a text's page, the
  Library, /connect and the closing section of the front page and /aliyah say Sign up,
  to /account/signin; their forms post to a new `/signup`, which mails the sign-in link
  through the sign-in's own gates and answers with a page, so it works with JavaScript
  off. A link tried at the front door rides in that link, and the reader lands on Upload
  holding it, built only on their own press. Sign-in loses "New here? Join the waitlist"
  and the invited clause, a signed-out reader keeps only "Sign in to keep the words you
  mark", the FAQs' "When does it open?" goes, and a barred inbox is told "We can't open
  an account at that address." With the switch off, or asked for without plans, every
  page is byte for byte as before; `tests/test_signup_door.py` walks every public page
  both ways. The try box's "too many links" refusal says sign up rather than «когда
  вас пригласят» while the door is open. No spend; eleven new strings, Russian
  first-passed.
- An account purge whose corpus-ledger step fails is finished by the next purge, and a
  person id is never given twice (targum-internal#679, clause 3.14).
  `Library.purge_departed` deleted the home right after `ledger.disown` and
  `ledger.forget`, so a lock on `corpus.db` held past 30 s was logged and then lost: the
  home was the only place that reader's documents could be listed from, and their rows
  stayed. Each departing home is now written down before its account goes, in
  `targum.db.departing/<home>-<ms>-<rand>.json` (its document hashes and the account's
  `made`); the home is deleted on time, and the note goes only once the folder is gone
  and `ledger.depart` has held, retried after the night's own deletions at every
  start-up and every nightly purge, waiting at most `FORGET_TIMEOUT` (5 s) once per
  sweep. `ledger.depart` also forgets what `text_homes` says the home held, so a text
  whose file could not be read is not missed. Ids were `max(id) + 1`, so the next
  sign-up could be given a departed reader's id and, after a failed delete, their
  folder; `Store` now keeps the highest id ever given (`person_high`) and never hands
  one out twice, which is what lets a retry delete whatever stands under a departed
  name. At start the count is seeded from the highest home on disk and the highest id
  a note still owes, so an id an older targum gave up, or a restore forgot, is not given
  again (a name past `max(id) + 10**6` is skipped, not counted). A build queued for an
  account that has gone never runs, and one that finishes after its owner went is
  cleared with them; a store that cannot say whether the owner is there stops no build. A note that cannot be read or removed is
  logged and never stops a deletion or a start. No spend, no new strings.
- A held corpus-ledger lock no longer stalls a reader's build for 30 s (targum-internal#162).
  `Cache.put`'s `vocalize` write and the pipeline's `tokens` write opened `corpus.db`
  with sqlite's 30 s default, so another process holding the write lock cost a build half
  a minute for each. `mirror_put` (and `mirror_drop`) now wait at most `MIRROR_TIMEOUT`,
  2 s, then log the miss and go on: the next backfill writes a missed put, and nothing
  sweeps a missed drop (targum-internal#680). No
  spend, no new strings.
- A text page's "Sign in to read it" keeps one line under a thumb (targum-internal#677,
  from qa's read of targum#1163). At 320px «Войдите, чтобы читать» broke in two, and the
  44px reach centred on both pieces stood between them, so a tap 20px off either missed.
  It is `nowrap` under a coarse pointer, as sign-in's links are. A JSON 5xx from
  `/account/sign-in` that carries no `error` now says `signin.server-fault` where the
  form's answer goes, not "We couldn't send the link" under the address field, as if the
  address were at fault. Browser tests pin both `nowrap`s at 320 and 360 in Russian and the
  way in's clearance from the waitlist's press at 4px or more. No spend, no new strings.
- The estimate of the words a reader has not marked takes the Russian root lexicon's
  borrowed flag (targum-internal#633): телефон, интернет, кофе are easier than their
  place in the frequency list says, by the same `BORROWED` as Hebrew's, looked up by the
  lexicon's own spelling (`fold_ru`). `scripts/eval_estimate.py --language fr
  --language ru --record` holds each language out on its own readers' marks and writes `marks-fr` and `marks-ru` rows to the ledger, with n: on the laptop, no French
  reader and one Russian reader (125 marks, 9 not known, AUC 0.831), too few to fit a
  Russian weight. The prior reads a named rung as the words check reads it back, so a
  reader who names A2 and does nothing else is A2 on every ladder, now pinned by a test.
  No spend, no new strings.
- A deploy fetches Morphalou (targum-internal#678). `deploy.sh` fetched menaked,
  OpenRussian's tables, the Russian lemmatizer, LaBSE and the scripture models but not
  Morphalou, so a fresh or restored box had a French word's forms (for its difficulty) and
  its readings (behind `TARGUM_FRENCH_IPA`) only if somebody ran `targum models fetch
  morphalou` by hand, and without them it measured and said less, quietly. It is now
  fetched beside OpenRussian's tables, a one-line no-op once there; like the STEP Bible
  glosses it is optional, so an ORTOLANG that cannot be reached warns and the deploy goes
  on. `deploy/RESTORE.md` says which models the next deploy brings back. No spend, no new
  strings.
- whisper Hebrew with a few stray ? and ! is punctuated again (targum-internal#624).
  `transcribe.refine.punctuate.sparse` counted every sentence end against one in 40
  words, and whisper-1 leaves ? and ! in Hebrew it never otherwise marks (a Kan tale: 853
  words, one full stop, 25 of ? and !), so the punctuation pass never ran and the reader
  got 40-word lines cut at a breath. It now counts full stops and commas, never ? or !,
  against one in 30, and a stop inside a closing quote counts: of the laptop's 109
  refined Hebrew parts every punctuated one runs at a mark in 12 words or fewer, comma
  splices included, and every bare one at none, or one in 426. A stored
  `rules/1`–`rules/3` part the new rule finds bare is owed punctuation the next time its
  reader builds; no part is redone by a deploy. No spend, no new strings.
- A Russian word with ё keeps its own dictionary form (targum-internal#650). Stanza's
  lemmatizer learned from SynTagRus, which never writes ё, so it had no letter for one and
  wrote another: ёлке came out as блок, мёда as мёда, осёл as осела, пахнёт as пахнеткий.
  It is now asked the word with е, and the ё goes back from pymorphy3's dictionary, as it
  already did for учёный. Where Stanza, asked with е, answers a form the dictionary does
  not give and the dictionary gives one, the dictionary's stands: недотёпа, копчёный,
  нытьё, убрать, уйти. Possessive её is её and the object она; всё, everything, is всё,
  and весь only where it agrees with a noun (всё время). The local Russian annotator moves to `/2`, so `rebuild --words`
  re-reads every Russian text it built, here and on the box, for nothing but time. On the
  laptop's shelf that changes 9 of 38 ё-words. No spend, no new strings.
- A channel or a podcast the subscribe confirm page can't read says so in the
  subscription's words, with Try again (targum-internal#673). Any refusal from a door
  `/subscribe` shares with Upload (the fetch door, YouTube's Data API, a box without a
  YouTube key) was said as Upload's line, "We couldn't read that page. Paste its text here
  instead.", on a page with no field. `_subscribe_refused` now says `subscribe.missing.channel`,
  `subscribe.missing.podcast`, `subscribe.private.podcast` or `serve.subscribe-unreachable`,
  each with Try again, and logs the door's own words. A quota or key refusal from the Data API
  is said as out of reach, never as a private channel. `subscribe.no-channel`, `no-uploads`,
  `no-feed` and `no-episodes` also get Try again now. Three new keys with Russian. No spend.
- The AI Assistant's drawer reads right and says what it cannot do (targum-internal#674,
  from design's #472 finish pass). A line that starts in Hebrew is set right to left,
  with its closing mark inside its run, so "שלום, מה נשמע?" ends with its ? on the left; a
  line that starts in English, or is English opening on the Hebrew word it explains
  ("שלום means hello."), keeps its direction. With no model to answer (`usable:
  false`) the fault leads the conversation, the chips and the words check are not
  offered, and the box, Send, Speak and `+` are disabled, the field saying why ("We can't
  answer right now", "Not right now" where that does not fit); opening a conversation no
  longer clears the fault. Offline at a desk, the pill's "Chat needs a connection." is no
  wider than the pill, so it stays in the room the page keeps clear at its end edge and
  covers nothing at 1024–1920 (it stood over home's "How we choose"). Two new strings,
  each with its Russian. No spend.
- Home and Your Progress open quickly again for a signed-in reader (targum-internal#484,
  David 2026-11-10). On the box, Home's `/readers` had gone from 0.6 s to 3–6 s since
  2026-11-04 and Progress's `/account/story` from 0.1 s on 2026-10-21 to 6.6 s, growing
  with reading; `/chat/list`, ~0.9 s on its own, waited 3 s beside either. Two causes:
  every unmarked word of the whole shared shelf asked the root lexicon whether it is
  borrowed, two or three file stats a word, again for each fresh estimate (one after
  every sync); and every text the reader had finished a section of walked every folder of
  every home to find itself. A word's difficulty is now kept per language while the
  frequency list and the borrowed words are the same (`estimate._difficulty`), each home
  is walked once into a hash index kept while its listing is unchanged
  (`Library._hashes`), a hit checked against its document and a miss against every
  document's stamp, so a text whose line was just edited is found by its new hash at once
  and the section finished after it keeps its measurement (qa-claude on #1158), and `touchstones.a_word` stops at the second letter. Measured on a
  copy of the account against 321 texts after a sync: `/readers?catalogue=0` 0.98 → 0.36
  s, `/account/story` 1.37 → 0.37 s in Hebrew and 0.66 → 0.18 s in Russian. No spend, no
  new strings.
- The front page's film draws in Safari before 16 and Chrome before 99, where
  `ctx.roundRect` is missing and threw on every frame (targum-internal#668): the spoon's
  handle is drawn from `arcTo` there, and by `roundRect` unchanged where it exists. And
  the browser-fault reports no longer count what is not ours (targum-internal#669): the
  ResizeObserver loop notice and any fault from a `chrome-extension://`,
  `moz-extension://` or `safari-web-extension://` script with no frame of ours in it are
  dropped by `report.js` before sending, and those plus MetaMask's and other wallets'
  disconnect errors by `/errors` before storing. The reader's byte budget is unchanged.
- Sign-in's links are teal and answer a thumb (targum-internal#672, design's #477 pass).
  Signed out the door carries no `chrome.css`, so "New here? Join the waitlist" and the
  refusal's "Join the waitlist" drew the browser's `#0000EE`; both are now the primary at
  the desk's 600 weight. Under a coarse pointer they were 99 × 21 (RU 173 × 21) and a text
  page's "Sign in to read it" 88 × 18: all three take the centred `::after` reach of 44px
  and are in `THUMBED`, with the line moved far enough from what stands over it that the
  reach crosses only the margin. And a 502 on `/account/sign-in` says "We couldn't send a
  link just now. Try again." with the clay mark, where it said "We can't reach targum": the
  proxy's HTML page threw on `response.json()` and fell into the connection's catch. One
  new string, `signin.server-fault`, with its Russian. No spend.
- A participle's מ and an infinitive's ל are the word's own again (targum-internal#689).
  Pointed in ktiv haser, the Shoelace Seller's מֻשְׁפָּלוֹת reached DICTA as משפלות and came
  back as "מ from + שפלות", a qal of שפל with no meaning; it is now the huf'al הושפל of
  ש־פ־ל, unsplit. לִמְכֹּר came back as "ל to + מכר", a noun, under the meaning "to sell";
  it is now the verb מכר, qal, with no "to +". `annotate.own_letter` gives the letter
  back where DICTA cut it untagged and a verb stands behind it: for a מ, a present of one
  verb in the CC0 table, its vowel agreeing with the binyan where pointed; for a ל, a verb
  DICTA read as an infinitive, or a word pointed as one beside its verb's future. It runs
  in `lemma_check`, so pages and counts get it at the next page build with no annotator
  rename (`lemma_check` 4, `occurrences` 13, a free recount). On the laptop's shelf it
  changes 223 of 396,475 Hebrew tokens and 7 of 39,525 in the children's books and
  dialogues. קולה pointed קוֹלָהּ, "her voice", for cola is the menaked's reading and has no
  word-level override; it stays on the card. No spend, no new strings.
  The same version also lets both nuns of נתן go in לָתֵת: the page-time check refused
  נתן under לתת, so a reader's "to give" was a gap (found by builder-3 on #590).
- How it works, the credits, `/connect` signed out and `/aliyah` load their files the way
  About does (targum-internal#484). They were left out of `PUBLIC_PAGES`, so each carried
  its faces inline in its head (67 to 96 kB gzipped), and ops measured `/how` at 1.54 s
  on Slow 4G with the other three near the line. Now a first visit gets each page whole
  with the faces put on after `load`, and a second visit names its files by address.
  The public warm-up set grows by their stylesheets and `/connect`'s script: 158 → 204 kB
  gzipped in English, 244 → 289 kB in Russian. design.md §12's 2026-10-28 entry says so.
  No new strings, no spend.
- The analyser's lemma check reaches the words ling-he's A1–B1 read found it missing
  (targum-internal#697, #699). A lemma of one strong letter is checked now, and so is an
  auxiliary's: היה is no longer filed under הביא "brought", היו under יש or אין, or
  טוֹב under בא "come". An unpointed future without the nif'al's yod is the qal (תשכח
  under שכח, not נשכח "be forgotten"; after א only with an object after it, so "לא
  אשכח אותך" and "אמצא לך חדר" read right and a bare אשכח keeps its nif'al). A verb
  filed under another of its forms takes its verb on a past, future or infinitive
  (רָצִיתִי under רצה, not רוצה; אֶבְדּוֹק under בדק, not יבדוק), a whole infinitive takes
  its verb (להכין, לשמור, למצוא), and לסייר is no longer "ל to + סייר". An adjective
  that is a participle is filed under the participle (מכובד, not כובד "weight"; מצוין,
  not "was noted"). A short closed list: יכול and its forms not "ability", נוכל not
  "swindler", ליד not "hand", בינינו under בין, אותו/אותה before a noun not "you",
  and אפשר with no tense "possible" rather than "enabled". `lemma_check` 5,
  `occurrences` 14: a free recount at the next page build, no annotator rename, no
  `SCHEMA_VERSION` change. Over ling-he's 12,533 tokens it changes 211, 206 for the
  better and none for the worse (5 are ASR garble going from a wrong meaning to a gap);
  her hand-read errors go from 116 to 84 per 1,000. Unpointed נעשה keeps its nif'al, as
  reviewed on targum#1135. No spend, no new strings.
- The rest of ling-he's analyser read is fixed at render time where a rule can reach it
  (targum-internal#698, #700, #702).
  - A lemma that keeps a prefix the line already shows loses it (השיניים under שיניים,
    והנמר under נמר, שֶׁתֵּלְכִי under תלכי). This applies only where DICTA tagged the cut as
    the article, the conjunction or ש. A ב, ל, מ or כ in front is a fixed phrase as often
    as not (בסדר, בבקשה), and a pointed ה or ו with the wrong vowel is the word's own
    (הֲפָרָה, וַעַד).
  - היום "today", הכי, למשל, לפעמים and בכלל stay whole, and שלכן is של with a pronoun
    rather than ש + ל.
  - No auxiliary, and no אין or יש, draws a binyan or a root: every existential אין drew
    pa'al and א־י־ן.
  - מציע is filed under הציע of י־צ־ע, not י־ע־ץ.
  - A name whose lemma is another word goes back to the name: ללאו is no longer ללא
    "without", and קירשנבל is no longer היפוגליקמיה.
  - The ר of a split ד״ר takes the title, not "letter resh".
  - Versions: `lemma_check` 6, `verb_roots` 4 and `occurrences` 15. That is a free
    recount at the next page build, with no annotator rename.
  - Over ling-he's 12,533 tokens, 204 change: 181 better, 22 neutral (ASR garble) and 1
    worse (והסבב now shows the verb's meaning on a noun, under a shared gloss key). Her
    hand-read errors go from 84 to 54 per 1,000.
  - חוֹשֶׁבֶת as pu'al, מְצֻלֵּם as pi'el and joining ד״ר into one token wait for the next
    rename (targum#1192).
  - No spend, no new strings.
- A published translation's note can be written in the page's language (targum-internal#477,
  P2-10). `Rendering` keeps `notes` by language code beside the English `note`, as an entry
  keeps `blurbs` beside `blurb`, and a text page's credit says the note in its own language.
  A page with no note in its language still says none rather than the English one. The
  Russian notes are private catalogue data and travel with the next deploy. No spend, no
  new strings.
- Your Words passes more of design's §14 finish bar (targum-internal#725).
  - A failed `/sync` after `/account/me` answered is no longer drawn as an empty list.
    `exchange()` swallowed the failure, so the page read "0 on your list" and "Nothing
    yet", with the common words offered as new (a regression from targum#830). Sync now
    keeps `TargumSync.pulled`. With nothing saved here the page shows the fault panel
    with Try again. With words saved here it draws them and says "We couldn't load your
    latest words. These are the ones saved on this device." with Try again, which asks
    again in place. Offline says offline and asks again when the connection is back. The
    stored words were never touched: a failed exchange writes no store and moves neither
    `pushed` nor `revision`. A test now pins that.
  - A failed Hear is said in its row: "We couldn't say this word." with Try again, or
    that you're offline. `.spoken` moved from `reader.css` to `shared.css`, so the live
    region is no longer a stray line at the foot of Your Words. A Hear waiting on its
    clip looks busy.
  - "Words you may already know" waits for the account's list before it filters, so it
    no longer offers words already saved. "How common" says "Very common" to "Very rare"
    rather than the data layer's "easy".
  - Met in and the Anki export say offline when offline. Met in's Try again is a press.
  - The slow line on Your Words and Your Phrases has Try again. A slow or failed
    `/account/words` says so in the practice card's place.
  - Your Phrases' head counts phrases, its empty state links to the Library, and a
    correction's one-word label ("tense") is no longer shown as its reason.
  - The stage legend has a stop between the stage and "Ignore is for names and numbers."
    The Anki note no longer says twice that words have no sound.
  - Any answered `/sync` now counts as the list had, so a later push with nothing new
    clears the line, and a Try again that works offers "Words you may already know"
    without a reload (qa-claude on #1231).
  - 21 new Russian strings and one changed, passed by ling-ru. No spend.
- The Progress page's "words you knew" browser test no longer fails when a run crosses
  midnight UTC between seeding the days and asserting "Today…" (targum-internal#731).
  `tests/test_progress_level_browser.py` runs the page in UTC with its clock fixed at noon
  on the day the records are seeded for (`page.clock.set_fixed_time`), so the page's
  today and the seeded today are one day. Timers still run, and there are no sleeps.
  Tests only.
- Finish-card leftovers (targum-internal#716 P2 19, #719 P2 11, #720 P2 12, #725 P2 12,
  and #723 P2 8 for #703).
  - Your targums: at 390 a playlist's ⋯ opens Rename and Delete in the head's own row
    instead of floating over the first row's title and remove press at the screen's edge. On a
    phone, a subscription row's Pause stands at the end of its name and says "Pause"
    beside ‖, instead of a bare ‖ on a line of its own. At a desk the row's last column
    keeps one width, so a paused row's Latest and Comes out line up with the others.
  - Your account (plans on): the top-up amounts beside the greyed Top up are plain muted
    text ("60 credits · 180 credits · 600 credits"), not a live-looking segment.
  - Saved: Recent texts and Videos are one Tab stop each, and the arrow keys choose
    between their options (mirrored under RTL), as Account's form of address does.
  - Your Words: the practice card's line is cut to the sentence the word stands in. A
    line could be a paragraph (nine lines from אהבת ציון). The translation is cut to the
    sentence in the same place where it splits into as many sentences, and left off
    where it doesn't, rather than a paragraph under one sentence.
  - The reader: a byline the translation leaves as it was ("KhanAcademyHebrew") is said
    once, and a byline is glued to what follows like a title plate, so on a phone with
    the picture docked the first page holds the first line instead of only the title
    and the source.
  - No new strings. No spend.
- `/gloss` buys a word's meaning only for a language a text is read in here, with both
  codes normalised first (targum-internal#732, found by qa-claude on #1220). The source
  and target were compared as the page sent them, so "EN" into "en" or "ru-RU" into "ru"
  passed the same-language refusal, and any source was accepted, so a page could make
  targum buy Japanese meanings. Both are lowercased to their base code
  (`serve.language_code`), a source outside `translate.prompts.READING` is refused, and
  target == source still is until #538. A 400, with no model call. No spend.
- קולה is pointed קוֹלָה, cola, where the words around it say so, and stays קוֹלָהּ, "her
  voice", everywhere else (targum-internal#689 item 3). Kan's cola video had it as "her
  voice" in all 16 places, because DICTA's menaked and its joint model both read the
  spelling as קול + her.
  - A new hand-kept table, `vocalize/pointing_overrides.json`, says what each entry
    means, its pointing, the lemmas DICTA may have given it, cue words and guard words.
    `vocalize.overrides` applies it on the page, in `render` and the printed copy. A cue
    (בקבוק, פחית, קוקה, a form of שתה…) has to stand within three words in the same
    clause. A guard is a voice word (את before it, שמע, נתנה, הרימה, רעד…), a speech verb
    (אמרה, ענתה, קראה, שאלה, המשיכה and their common forms, ling-he via qa-claude), or a
    definite adjective straight after it (קולה הצעיר). Any one keeps DICTA's pointing, so
    "אמרה בקולה." beside a bottle of cola stays her voice.
  - One sense per text: once one occurrence is cued and none is guarded, every
    occurrence in that text takes cola. A text with one guarded occurrence changes only
    its cued ones.
  - Only lines a model pointed. An edition's pointing, a changed letter or a lemma the
    entry doesn't name is left alone. The file on disk keeps what the diacritizer said.
  - A plain `targum rebuild`, with no `--words`, takes it to existing pages. No annotator
    rename, no `SCHEMA_VERSION`, no model call, no spend.
  - Laptop library, read-only: 0 of 708 Hebrew texts change. All 115 קולה there are
    "her voice", 86 of them guarded and none cued.
- Chat at the finish bar (targum-internal#733, design's §14 pass of 2026-11-15).
  - Pictures sent with the `+` are seen. The reader's own turn drew them from `blob:`
    addresses, which the served policy (`img-src 'self' data:`) refuses, so every one was
    a broken image on a served page. They are `data:` thumbnails now (a 480px copy where
    the browser can draw one, on white, decoded one picture at a time and each bitmap
    closed; a file the browser cannot decode keeps its name as alt text and is not read
    whole), and `serve.POLICY` is unchanged, so the policy readers are held to did not
    widen.
  - A Russian reader's quote card is Russian throughout. The chat page shipped only
    `bring.` of the words `bring.js` says; `add.job.*`, `add.doubtful`, `job.said.*`,
    `building.*` and `account.hours/minutes` fell back to English ("42 sentences · Будет
    готово через мгновение."). The ones actually missing were `add.job.`, `add.doubtful`
    and `job.said.` (and `shelf.building.` on the Add page); `building.` and `account.`
    ride every page already. `builder.BRING_STRINGS` is handed to both pages that carry
    `bring.js`.
  - A streaming answer's tail has `dir="auto"` and the conversation's `lang` where it is in
    Hebrew letters, so it stands at the right from its first word.
  - A server fault on a chat request (a 500, a page that is not JSON) is "We can't answer
    right now", said once under the box. It was "We can't reach targum", by the banner and
    again under the box. The connection's own fault is said by the banner alone.
  - A line that never reached targum stays in the thread marked "Not sent", with a Try
    again of its own; the banner's Try again and the turn's are one press.
  - A picture that could not be read is drawn as a refusal with the clay mark. The files
    go back in the box, the line typed with them goes back in the field, and that line is
    no longer sent as a turn about a picture that was never read.
  - While nothing can be asked, the `+` and Speak look disabled and no empty raised thread
    stands under the fault. Offline, the chips dim with the box. With no conversations,
    Chats is not drawn, on a phone or in the drawer.
  - Tab reaches the `+` before the field, as they are drawn. The open conversation is
    `aria-current` and drawn in the row hover draws. A focused control at the thread's foot
    is scrolled wholly into view, its ring with it.
  - A refused quote card says its refusal as the card's own line, with its way on and the
    fact beside it inline, not a panel inside the card. Tell us is one size on every panel
    in the thread.
  - Strings: `chat.not-sent` in English and Russian («Не отправлено»), a first draft for
    ling-ru. No spend.
- Chat: a news search shows what it found (targum-internal#735, David's live report of
  2026-11-15, root cause in qa/keep/chat-live-2026-11-15.md).
  - What `search_sources` finds is drawn as cards in the thread: the title in its own
    language, the publisher, the Library's band (Read it now, A stretch, Hard for now), the
    share of words known, and Open. Open asks `/prepare`, which prices and never spends,
    and the quote card it answers takes the found card's place with its own Confirm. Drawn
    from the stream (`found`), from `/chat/turn` for a polling page, and on a reopened
    conversation (`/chat/<id>` now carries `found` beside `quotes`, read by the tool that
    made each result).
  - A set `quote_set` makes is a card of its own: its name, each text with its credits,
    what the whole set uses, and See the set. `session.py` sends it as a `set` event,
    `/chat/turn` carries `sets`, and a reopened conversation keeps it. The model's own path
    to the set is no longer drawn as a second door.
  - In targum's own chat, the `search_sources` and `quote_set` results tell the model the
    page shows them as cards: say one line and write no links. Every talk contract says
    the same, and `hebrew.for_connector` takes the sentence out of what `how_to_talk`
    hands a host (a required rewrite, so a reworded contract fails a test). The stdio
    connector's signed-out context now says `via="connector"`, as its docstring always
    said, so it is not told of cards it does not draw.
  - A web address the model writes on a line of its own is a link out, never dropped.
  - The door's pill wraps between words, never inside one ("Ope/n"): `overflow-wrap:
    normal`, wrapping runs, and the sheet's radius so a two-line pill keeps its corners.
    One `.chat-door` rule draws it on the page and in the drawer, in the primary, as
    design.md §9's 2026-10-09 note on the doors' press says.
  - The operator is told of no monthly cap (`_hours()` sends `allowed: None` for an admin).
    At nothing left, the line above the box and the bell say "No credits left this month.
    They reset on {date}." instead of "0 credits … about 0 minutes".
  - Calmer turns (David, 2026-11-15): Hear stands beside the answer, not on a line of its
    own; no Show translations pill, and a line opens by a tap; nothing under the thread:
    Save as a text is a quiet action in the conversation's head, and the stats go on the
    quote card it answers; the credits line shows only near a spend (a file in the box, or
    a card waiting on its Confirm) and is drawn again once a Confirm is pressed; a
    correction is one quiet line until tapped, which opens its English and its reason
    together.
  - Strings: `building.credits.none` in English and Russian («В этом месяце баллов не
    осталось.»), a first draft for ling-ru. No spend.
- A build reads a transcript only from inside its own home; `/prepare` already keeps one
  out of a request (ops, 2026-11-17).
- A find that joins the library, and a proposal accepted in the back office, are written
  to `joined.json` beside the shared shelf (`shelf_file.JOINED`), which
  `catalogue.everything` joins, instead of the catalogue file the service may not write on
  the box (targum-internal#738). `take_down` removes from the same file. No find had
  reached the join yet, so nothing was lost.

### Changed
- Russian says every amount of credits in баллы, and «мин» only for a duration (David,
  2026-11-09; design.md §12, superseding the 2026-11-03 split). ling-ru found the
  subscriptions page saying one cap in two units. Costs, set totals, estimates, monthly
  caps and what is used now read «Займёт 12 баллов», «около 8 баллов на новое», «Баллов
  потрачено в этом месяце: 5 из 60», «Лимит баллов в месяц: 60»; 82 lines over 31 strings,
  each in the form its number takes. A video's length and a build's wait stay in minutes.
  No spend, no new strings.
- `deploy/README.md` has a deploy step by step (ops, after four deploys on 2026-11-12 and
  13), each step saying what you should see: confirming a merge GitHub answered with a
  502, telling a free recount from an annotator rename in the diff, checking the accounts
  migration is added columns and finding the database copy's line, the laptop's heavy lock
  holding a deploy behind another run, the read-only checks after, and the parasha and
  daily re-cut a change to the reader's stylesheet or head needs (888 stale readers back
  to 6). Docs only.
- In the text on its own, a recorded line's ▶ also opens its translation (targum-internal#539,
  LingQ parity; design's spec of 2026-11-13, the free version). One press plays the line
  and shows its translation under it, drawn as Under draws one, one line at a time; it
  stays after the voice and goes on the next line, Esc or a change of view. Hear first
  holds it back with the line. Beside and Under are unchanged. ⋯ → Step line by line now
  steps lines and plays them (it stepped a word or five seconds under that name); the
  strip's ‹ › keep their word step. `h` hears the line you're on. In paged layout the
  page is laid out again around the told line; in the long scroll it is brought clear of
  the strip. It plays only audio the page already has: no route, no claim, no spend, and
  it works in a saved copy offline. A silent section still has Hear this section; a ▶
  that voices one silent line waits for David (#539). New strings: four keys and the Esc
  line of the Keys card, in English and Russian.
- `scripts/merge_topics.py` takes ling-he's decisions keyed by lemma
  (`--lemma-decisions`, targum-internal#606) for lemmas no run's review file holds, such as
  the 588 conversation lemmas the 2026-11-09 gap run left untagged for want of a gloss.
  Before, a decision reached the lexicon only through a review row, so they could not.
  The file must be ling-he's; a lemma with a review row is decided in its review.tsv and
  one the lexicon holds already is never replaced. Every decision, by id or by lemma, is
  checked against the closed list (one or two of `topics.TOPICS`, or `general` alone) and
  a file with one outside it is refused. No spend, no new strings.
- A reader can cancel their own builds, waiting or running (targum-internal#694; David,
  2026-11-13). Cancel is a quiet line press on the waiting card (for this build, and for
  each of the reader's own builds ahead of it, with how many ahead are other people's,
  which only they can cancel), on each building row in Your targums and on Home's
  getting-ready cards. A waiting build is cancelled at the press and gives back every
  credit and dollar it held (`Library.release`); a running one asks once ("Stop this
  build? You'll still pay for what's done so far."), stops at its next step (a stage's
  line, a translation batch already written down, a part heard) and is settled to its
  receipt (`Library.settle`): the money the API said, and for a recording the seconds
  heard, never more than were claimed. It stops before its reader is drawn or not at all,
  so no half-written reader looks finished. Only builds that make a reader or hear a part
  stop running; chapters, voices, covers and corrections are cancelled while they wait.
  `POST /jobs/cancel`, the owner's only (anybody else's is not found); a new stage,
  `cancelled`; the worker skips one under the lock a press takes. A waiting build that
  already paid to read its pictures keeps that receipt; a cancelled build cannot be
  pressed again (a new quote is a new id); a page that last saw a build waiting asks
  before it stops one that has since started (qa-claude's read). No reordering, no
  spend; 19 new strings, Russian listed in the PR.
- A recording stopped part way is credited to its retry (targum-internal#694; David,
  2026-11-13). Starting it again hears the stopped minutes from the cache, so the new
  build claims only the seconds the reader has already paid for in their stopped attempts
  at the same source that no other claim has taken: summed across every stopped attempt,
  never below nothing, never another reader's or another source's, used once. Taken off
  the claim's own `length` inside `Store.claim`'s transaction, which names the retry on
  the stopped rows (`job.credited_to`, schema 65), so two retries pressed together share
  one credit, a quote opened before the stop is no way round it, and a retry that settled
  at $0 still used it. A retry that never went ahead (cancelled, failed with nothing
  spent, lost to a restart, or stopped itself) gives the credit back; a credited retry
  stopped again is charged no more than it claimed, and one that hears less than was paid
  refunds nothing. No spend, no new strings.
- A reader's baked stylesheets and scripts lose their indentation as well as their
  comments (targum-internal#670). What a word waits for on a portion page fell from
  119.3 kB gzipped, 3 bytes under its 119.3 kB budget, to 113.4 kB; the budget stays where
  it was, so the 5.8 kB is room for the next reader change. Every line stays a line, and a
  test holds that no asset has a string that runs onto the next one. No behaviour change,
  no spend, no new strings.
- Russian subscription and news-topic lines read as written Russian (targum-internal#475,
  cleared by ling-ru 2026-11-09): channel and podcast names and the waiting title sit in
  «», "не тратят баллов" for "не расходуют баллы", the cap label and the paused, capped,
  unsubscribed and subscribe-again lines tightened. The балл/мин split is unchanged. No
  spend, no new strings.
- The Global Storybooks fetcher refuses a story whose folder names a language other than
  English but whose pages read as English (targum-internal#666). African Storybook's
  `fr/0211_le-faux-roi-bouc.md` is the English story under a French title, and it reached
  the French shelf as French. The check counts English function words, locally, with no
  model and no network: English stories measured 9–37% of their words, the French, German,
  Norwegian and Russian folders under 2%, and the line is 5%. The row itself
  (`gsb-asp-0211-fr`) is in the private catalogue, not this repository. No spend, no new
  strings.
- `/siddur`: a privacy and support page for the Siddur by targum app. No spend, no new
  strings.
- What next's "Texts at your level now" reads each text by the figure "What you can read
  in our library" counts it by (targum-internal#664; design.md §12, "One chooser, one
  band"). A copy built on the shared shelf or the reader's own is measured on its own
  words, as the Library prints it, and a row is on a language's list by any of the
  languages it is written in, so Daniel and Ezra are on Aramaic's. A text the card calls
  ready is never left off What next for a lower catalogue measure. Home's card chooses on
  the same figure, so Home and Your Progress still choose alike: where a shared copy's
  figure and the catalogue index's differ, both now go by the copy, and Home's candidates
  are read by `in_language` too. The chooser, its band and its order are unchanged. No
  new strings, no spend.
- The waitlist can count sign-ups from our own siddur links. A visit to the front page with
  `?from=siddur-…` joins as `/siddur` in the `page` column that already says which page
  somebody joined from, and the back office's "Joined from" line shows it. No schema
  change, no spend, no new strings.
- The Playlists tab keeps to the language in the header, as Recent and Uploads do
  (targum-internal#658). It shows the playlists in the language being learned, and
  targum's own sets the same way; a playlist with nothing in it yet is shown in every
  language. Under them, one quiet line counts the other languages' playlists exactly
  ("3 playlists in Hebrew · 1 playlist in Russian"), and pressing a count switches the
  header to that language. The tab now draws the header's language menu, as Recent does.
  `/playlists.json` says each of targum's sets' language. New strings:
  `playlists.elsewhere` (en, ru).
- A portion's reader under `/parasha` and a day's under the daily cycles load their files
  once, like every other served reader since targum#981 (targum-internal#661; design.md
  §12, "A served reader loads its files once"). A browser opening one is handed it with
  today's stylesheets, scripts and faces named under `/assets/`, which is open to anybody;
  a browser that has not kept them gets the page whole, and a save for offline or a
  download gets the page as it stands on disk. Their recordings were already files beside
  the pages, so none goes to `/clips/`, which is behind the account. A block that is not
  exactly one of today's files stays inline, so a portion cut before the last change to
  `reader.js` or the stylesheet saves only its faces and small scripts until it is cut
  again. Measured locally on the phone profile with the files kept (corpus cut
  2026-11-04): Bereshit 1.68 s / 356 kB to 1.65 s / 219 kB, Tehillim 0.83 s / 277 kB to
  0.82 s / 139 kB. No spend, no re-cut, no new strings.
- A weekly issue's reader under `/weekly/read/` loads its files once, like a portion's and
  a day's since targum-internal#661 (targum-internal#662; design.md §12, "A served reader
  loads its files once"). A browser opening it is handed it with today's stylesheets,
  scripts and faces named under `/assets/`, which is open to anybody; a browser that has
  not kept them gets the page whole, and a save for offline or a download gets the page as
  it stands on disk. Only the earliest issues carry a recording inline, and it stays
  inline, since `/clips/` is behind the account. Done when the page is served, so an issue
  published before the last change to `reader.js` or the stylesheet saves only its faces
  and small scripts. Measured locally on the phone profile with the files kept (the
  2026-w44 Simplified issue, built 2026-10-22): 0.84 s / 260 kB to 0.81 s / 190 kB. No
  spend, no rebuild, no new strings.
- A word of the Tanakh shows its family from Strong's (targum-internal#591, epic #597).
  Strong's says which entry each word is built from; following those links to "a primitive
  root" gives each word its family across parts of speech: מֶלֶךְ beside מָלַךְ (verb),
  מַמְלָכָה and מַלְכָּה (noun). Each family member is named by its part of speech, the ones
  the reader knows are marked "known", and the line is capped at `SIBLINGS`. A
  family is keyed by the root's Strong's number, so two roots spelled alike are never one.
  Only what Strong's states outright is followed: "probably from" and other guesses are
  not, and neither are names, Aramaic, prepositions or particles. A word Strong's gives no
  family keeps the verb family it had.
  - A family shows only words that share one root heading (David, 2026-11-08, on
    ling-he's read). Where Strong's reaches a root only across a shift of meaning ("in the
    sense of", "through the meaning", "from the root of") or names a number only to
    compare it ("from an unused root (compare …)"), the link is not followed and the word
    heads its own family, as a primitive root does. So אֶבֶן is not under בנה, and
    מִדְבָּר is not under דבר; בֵּן and דָּבָר, which Strong's derives plainly, still are.
    193 Hebrew content-word links are dropped. Coverage of the Tanakh's Hebrew
    content-word tokens goes from 58.7% to 57.4% (115,275 of 200,907).
  - The links come from the lexicon `oshb.py` already fetches (public domain text,
    compilation CC BY 4.0), stored as `derivations.json` at the next
    `targum models fetch scripture`, which deploy runs. Page-build time only: no
    annotator rename, no `SCHEMA_VERSION` change, no spend.
  - `scripts/count_tanakh.py --roots` writes the roots table's bible register. It counts
    content words under their root's letters, with the Strong's number added where two
    roots are spelled alike.
  - No new strings.
- A course's own playlist holds the whole course (David, 2026-11-07; design.md §12, "A
  course's playlist holds the whole course"; targum-internal#652). A playlist whose every
  text is a lesson of one and the same course may hold up to 200 (`MOST_IN_COURSE`); every
  other playlist keeps twenty. One rule, `accounts.playlist_most`, decides it, and the page's
  add and Play next, the chat and connector tool, targum's own sets and the CLI's swipe-set
  list all ask it. A text that is not that course's lesson is refused past twenty with the
  usual words. The set's press is unchanged: a course lesson is never a build waiting for a
  press, so a course playlist past twenty has nothing to claim. "Up to 20 texts" is not said
  on a course's playlist. No new strings.
- On a phone the AI Assistant is an icon in the top bar, beside the bell, and nothing
  floats over the page (David, 2026-11-04; design.md §12, "On a phone the AI Assistant is
  in the bar"). The pill above the four places, and the 4rem band it stood in, took a
  whole row of a 390px screen and covered the page. Under 40rem the pill is not drawn and
  the foot is the four places' bar alone; the icon is the pill's speech-bubble glyph,
  drawn as the bell is, named "AI Assistant" as its label and tooltip, with a 44px reach,
  and it opens the same sheet. A desk keeps the pill unchanged, and the reader, which
  never had it, is unchanged. No new strings.
- An idiom is one word to know in French and Russian too (targum-internal#636, under
  #628). ling-fr's list of 179 and ling-ru's of 205, `units-fr.tsv` and `units-ru.tsv`
  beside Hebrew's and in its columns, are matched on the annotator's lemmas, so a Russian
  unit counts however it is inflected (имею, имели в виду). A French elided or contracted
  word is folded to its full form on both sides (d'abord, qu', du), a list's `se` is said
  me, te, nous or vous too, and a hyphenated word matches as one token or as its pieces.
  ё reads as е. For French and Russian `needs` says what Hebrew's prefixes say for
  Hebrew: `~6` lets up to six words stand before a word, inside the sentence, for the 14
  discontinuous units (ne… que, не только… но и, у… есть). The gap stops at punctuation
  except in a correlative marked `~6,` (ни X, ни Y), and after ne at another negation, so
  ne… pas que is not ne… que. `=form` holds a word to
  its written form for the four whose lemmas meet something else (est-ce que, то есть,
  может быть, на днях). A kept phrase is matched against its own language's list only.
  The rows also carry the rules ling-fr's and ling-ru's hand-read golds asked for. A
  word may be held to its written form unfolded (du coup, not des coups), or to a clause
  start (bien que). It may be refused before or after a word (venir de + an infinitive,
  même si, ne… que not ce que), or refused as an AUX. У… есть needs a person, может
  быть must be set off and never negated, and replies (не за что) must start the
  segment. An expletive ne, before a subjunctive, opens no negation, and ni is a
  negation a gap stops at. A row may count under another key (est-ce cut in two, к тому
  же). Candidates are chosen across the sentence: the longest first, then a
  correlative, then one with no gap. Precision and recall are floored in the suite on
  the golds, at what was measured less two misses: French 0.938 and 0.968, Russian
  0.883 and 0.907 on its public-domain lines (0.913 and 0.922 on all of them).
  The floors now come from held-out golds the rules were never tuned on: French 103
  new sentences of the same 14 texts (0.986 and 0.959), Russian 104 segments of 19
  public-domain texts outside the first gold (0.824 and 0.933 as they came, 0.956 and
  0.956 after six general fixes). Как бы counts only before a gerund, participle,
  adjective, noun, preposition or finite verb and never after бояться or о том, so
  "lest" and "how would" are refused; так как is refused before же, the tail в вид
  needs виду, ни… ни never opens on a concessive бы ни, что такое is held to the form
  такое (the conjunction что такие is not it, an indirect question is), and в то же
  время lets самое stand before время. On 23,434 shelf segments outside both golds,
  как бы keeps 66 of its 75 right hits and refuses 54 of its 60 wrong ones, and что
  такое keeps all 46 right and refuses 9 of 10 wrong.
  The first golds stay as a regression check at their earlier floors.
  The Russian list and both golds await David's read. Hebrew is unchanged; the counts' cache stamp now
  names the French and Russian lists, so each built text's counts are read again once,
  locally, with no spend and no re-annotation. No new strings.
- A new French or Russian reader takes the arrival's words check in their language
  (David, 2026-11-05; targum-internal#631, under #628's parity; design.md §12, "The words
  check in French and Russian"). `check.py` keeps each language's lists and version
  (`check.LISTS`: ling-fr's and ling-ru's, #632; **Russian's a draft awaiting David's
  read**), the page carries all three and draws the language pressed, left to right in the
  reading face, and `/account/check` names its language. Their level is kept on the CEFR
  ladder as `a1`, `a2`, `b1` or `c1`, each language its own (`Store.declared_map`:
  "bet,ru:a2" in the one column, so a Russian rung never replaces Hebrew's and a Hebrew
  beginner keeps the scene card; no schema change), and the check's rung is the CEFR rung
  the vocabulary it estimates reaches among the commonest five thousand (calibrated
  2026-11-05: by expected known words every band landed a step high). The You page has a
  Your French and a Your Russian row while that language is learned, on its own ladder,
  where it said "Not set" of a CEFR rung. Home now sends a new French or Russian reader to
  the arrival. Italian, Aramaic and Yiddish are unchanged. New strings: `you.page.your-
  french`, `you.page.your-russian`, `you.page.level-note-cefr`, `you.level.b2`,
  `you.level.c2` (**Russian drafts awaiting David's read**).
- Russian news is scored and offered in Read next (targum-internal#629, under #628).
  The cheap finds scorer reads a Russian word the shelf never showed through pymorphy3's
  dictionary (MIT; OpenCorpora CC BY-SA, a lookup only, nothing copied into the map), a
  name by its reading is left out, and a word the dictionary does not know stays
  unresolved rather than guessed. Against ru-local on the laptop's 129 public Russian
  texts: 0.6% of running words unresolved (15.0% with the map alone) and 1.3 to 1.4
  points off at every reader (4.3 to 8.5). Russian joins `POOLED`, `targum finds forms`
  maps he and ru by default, deploy calibrates each language, and the back office shows
  the last calibration of each. The figures are in the eval ledger as `finds/ru-shelf`
  with floors, and a frozen sample of 20 public-domain and CC BY texts' counts is in the
  suite, holding the shelf map's own pairs only and read through pymorphy3 again, so no
  dictionary reading is committed. Deploy checks and calibrates each language on its own
  (`finds forms --drop-short`, `--check --language`), so a thin Russian shelf costs
  Russian alone. A box without the `russian` extra pools no Russian. No new strings.
- French's hard spots are each measured on French gold, and the IPA and the false
  friends are on for every French reader (targum-internal#644, #266, #267; David's D6,
  2026-11-05). ling-fr read the liaison gold, the false-friends list and every line it
  says on the shelf, and wrote a gold for the passé composé against the imparfait.
  Liaison precision is 1.0 with the gold's tags (80 of 80) and with the tagger's (71 of
  71), floor 0.98. *tous* the determiner now reads /tu/, *six*, *dix* and *huit* before a
  consonant /si/, /di/, /ɥi/, and *vingt-cinq* says its t. The false-friends list loses
  *merci*, *notoire*, *agression* and *spectacle*, mends six lines, says *matériel* and
  *nouvelle* only of the noun and *assister* only before *à*, and gains eleven entries:
  1.0 in context (91 of 91), floor 0.97, where the drafted list read 0.967. The card's
  tense names 101 of ling-fr's 102 passé composé and imparfait verbs right and calls none
  of her 45 traps either (floors 0.97, and 0.045 at most). `TARGUM_FRENCH_IPA` and
  `TARGUM_FALSE_FRIENDS` are on unless set to 0; a French text carries them from its
  next rebuild. French's known-issues list is on record. French still wears
  Experimental: register (ne-drop, on/nous) has no floor and there is no read-through.
  No new strings.
- French reads by all its forms on the difficulty measure, as Russian does
  (targum-internal#562). A French lemma's frequency is the sum of its forms in Morphalou,
  looked up where `targum models fetch morphalou` put it (LGPL-LR, lookup only), and a form
  two lemmas own is shared by how common each is, so luire does not take the pronoun lui,
  and a form far commoner than the rest of its lemma's is left out as another word's, so
  luire does not take the name Luis either.
  On the fourteen French texts verbs counted as looked up fell from 23.5% to 11.6% and
  each text measures 1 to 5 points easier; none changes level. The sum never makes a word
  harder, and without Morphalou the measure is as before. The catalogue's French
  `difficulty` needs a `scripts/measure_difficulty.py` sweep from a machine with Morphalou.
- Russian runs through every finds door (targum-internal#635, under #628): Find me
  something's chips, the live look, the nightly YouTube round, the open-web night and
  Russian Wikipedia and Wikivoyage through the MediaWiki API, as Hebrew's do. The
  languages come from data, not `("he",)` tuples. The Russian chip, topic and level
  phrases are ling-ru's draft of 2026-11-05, awaiting David's read: no `israel` or
  `holidays` chip in Russian and `army` hidden (David, 2026-11-05), "РКИ" at A1–A2 and
  «простым языком» at B1. A Russian reader's rung is counted on the CEFR, as the pool
  counts it. Each night's rotation is kept per language. Hebrew runs first each night,
  and a host gives at most five pages a night across both languages. Russian has its own
  $0.50 a night of web search on top of Hebrew's $1, which Hebrew keeps whole (David,
  2026-11-06; design.md §12): neither draws on the other's, a run killed partway counts
  against its own language, and each language is paced against its own share of the
  month: Hebrew exactly as before, whatever Russian spent, and Russian only from what
  Hebrew can never reach, so Hebrew's month is never less than it was and no month passes
  the budget. The month's default `TARGUM_FINDS_BUDGET_USD` rises from $30 to $55 (David,
  2026-11-06): Hebrew $30 and Russian $15 in a thirty-day month, $31 and $14 in a
  thirty-one-day one; at $30 or $40 Hebrew's month is $20 or $30, as before, and Russian
  gets nothing. The back office's "Spent this month … of $55.00" reads the same default.
  YouTube's units are not money: Russian's round still runs on what Hebrew's leaves.
  The live look's `security` topic asks «безопасность» without *армия*, so nothing steers a Russian look toward the hidden `army` (ling-ru's,
  awaiting David's read). The easy YouTube queries for Russian are ling-ru's «РКИ»,
  «сказка для детей» and «простым языком» (awaiting David's read). Hebrew is unchanged.
  No new strings.
- YouTube finds also read the newest uploads of seed channels a curator lists
  (targum-internal#620; plan §1.2; design.md §12, "YouTube finds are scored on the track
  somebody wrote"). A `kind: video` publisher in sources.json with a YouTube channel's
  address as its homepage is read before the night's searches, at three Data API units a
  channel and only for uploads of the last thirty days, through the same gate, track cap
  and discovery budget. The list starts empty, so nothing changes until a channel is
  added. Still behind `TARGUM_FINDS_YOUTUBE`. No new strings.
- `targum finds shows` lists the month's podcast shows to look at (targum-internal#621;
  plan §1.3; design.md §12, "Podcast finds are scored on a transcript or two minutes").
  It searches Apple's directory for Israel on the forty topics' Hebrew phrases, free
  and direct, and prints the active Hebrew shows that the reviewed list and sources.json
  do not hold, most-found first, with draft `podcasts.json` rows under `--out`. Nothing
  is added until a curator writes a show into the list. No new reader strings.
- Fast speech asks a little more of a Hebrew reader below gimel (David, 2026-11-05;
  targum-internal#614; design.md §12, "Fast speech asks a little more of a reader below
  gimel"). A podcast or video find heard at more than 110 words a minute has
  `min(0.03, (wpm − 110) / 2000)` taken off the share it is chosen on: at 130 words a
  minute it needs 91% where it needed 90%, at 150 it needs 92%, and 93% at most. Readers
  at gimel and above, texts and items with no rate are untouched, and the card still says
  the share known. YouTube finds now keep their words a minute from the night they are
  found. No new strings.
- An idiom is one word to know (David, 2026-11-05; targum-internal#614; design.md §12,
  "An idiom is one word to know"). ling-he's 174 hand-picked multiword expressions
  (`units.tsv`: אחר כך, בית ספר, אף על פי, בכל זאת…) count as one running word in a
  Hebrew text's coverage, matched on the text's own tokens with the prefixes the list
  asks for. A unit is known where the reader kept it as a phrase and marked it known;
  otherwise the chooser's estimate gives it the product of its words' chances. Shelf
  texts take it from the lemma index the next deploy writes, and a built text's cached
  counts are read again once. Nothing is annotated and no new strings.
- `search_sources` measures today's news on the article where the news round has read it
  (targum-internal#615; design.md §12, "Today's news is measured on the article where we
  have read it"). An item the finds pool keeps, measured, is given the figure from the
  article's own lemma counts, by the rule every page uses, instead of from its headline
  and four hundred characters of summary. Every other item is measured as before. Each
  row says `measured_on`, either `article` or `headline`. Nothing is fetched and nothing
  new is stored. No new strings.
- Home's one card offers the words to know first on a pick near the floor (David,
  2026-11-05; targum-internal#614; design.md §12, "Home's one card offers the words to
  learn first, and a pick moves easier or harder"). Behind `TARGUM_FIND_BUTTON`. A pick
  under 93% asks `POST /find` with `words` for its own unknown words that come up three
  times or more, most often first, at most five, with the meaning the glossary already
  holds; a name the tagger missed and a word with no meaning are left out, and under
  three there is no press (`preteach.py`). The press, "Words to know first n", reuses the
  reader's string and folds the list; a tap opens the word's card as Your Words does
  (`TargumLists.openWord`), and a word marked known or ignored leaves the list. Nothing
  is bought and nothing is marked by showing them. New strings: "Tap a word to mark it."
  and "{n} times in this text", with Russian drafts.
- The estimate of what a reader knows takes a borrowed word as easier than its place in
  the frequency list says (targum-internal#613; design.md §12, "A borrowed word is easier
  than its frequency says"). A Hebrew word the root lexicon marks borrowed has 1.6 taken
  off its difficulty, about five times commoner. On the laptop's held-out marks pooled
  AUC goes 0.915 → 0.918 and Brier 0.0566 → 0.0560. Part of speech (0.914), a loanword
  list drawn from the glosses (0.916) and the root family's known share (0.916) were
  measured the same way and left out. `scripts/eval_difficulty_features.py` runs the
  comparison, offline. No new strings.
- Every pick on Home's one card carries Easier and Harder on its share line (David,
  2026-11-05; targum-internal#615; design.md §12, "Home's one card offers the words to
  learn first, and a pick moves easier or harder"). Behind `TARGUM_FIND_BUTTON`.
  `POST /find` with `step` answers the next pick above or below the card's share, from
  the shelf and the pool, within the topic chosen; Easier keeps to the band and Harder
  walks on under the floor, its picks carrying `harder`. It never looks on the web. The
  pick left is recorded as set aside. With nothing left the pick stays and the card says
  "Nothing easier fits yet." or "No other new text is close yet." New strings: "Easier",
  "Harder", "Nothing easier fits yet.", with Russian drafts.
- Topic on Home's one card becomes Filter (David, 2026-11-05; targum-internal#615;
  design.md §12, "Home's one card offers the words to learn first, and a pick moves
  easier or harder"). Behind `TARGUM_FIND_BUTTON`. One field holds Read · Watch · Listen,
  How long (under 5, 5–15, over 15 minutes) and the forty topics; a pill picks again at
  once, pressed again lets go, and the press names what is chosen in tonal. `POST /find`
  takes `medium` and `length` over every pick it offers, harder ones included; with a
  filter and no topic it asks the shelf too, and Watch or Listen never starts a look on
  the web. Listen is drawn only once the pool holds a podcast (`chips` answers `listen`).
  New strings for Filter and its pills, with Russian drafts.
- A Russian beginner's one card on Home is their next scene too, and the Library's
  Russian shelves lead with Start here (targum-internal#630, under #628; design.md §12,
  "A Hebrew beginner's one card is their next scene"). From Russian's own series
  (`scene-ru-NN`, 114 scenes, A1 and A2), never Hebrew's, for a reader below B1 measured
  on the CEFR ladder, or with nothing measured. The ulpan rung named on arrival counts as
  nothing said in Russian. Home now asks for the scene in the language shown, so a
  signed-out visitor on Russian, whose empty level is Hebrew's, is no longer handed
  Hebrew's first scene. Hebrew is unchanged. No new strings.
- Russian is counted in the language tables (targum-internal#637, epic #628). The sweep
  folds public Russian texts beside Hebrew, from the annotations a build already wrote,
  behind the same `public_text` guard, and the nightly news round counts the Russian
  outlets in sources.json with the local Russian reader, never the model, on its own caps.
  Russian rows sit under registers of their own (`ru:news`, `ru:unfiled`;
  `registers.in_language`), so no Hebrew yardstick, topic run or picker reads a Russian
  lemma. The root lexicon reads Russian from the ledger, and its private `tables-ru.db`
  and `build_roots.py --sweep` are gone. What readers bring and the finds pool stay
  Hebrew only, and so is How much Hebrew you understand: a Russian list is never scored
  on the Hebrew yardsticks. `targum tables news` previews each language's night on a
  line of its own, under its own caps. Counts only. Spends nothing. No new strings.
- Russian lemmas can be tagged with topics (targum-internal#638, epic #628). They use
  Hebrew's sixteen topics, with a prompt and worked examples of Russian's own, drawn from
  Russian's registers, and go into a lexicon of their own (`topics-ru.json`), which shows
  no topic until ling-ru's gold set passes it. `scripts/tag_topics.py --language ru` runs
  the draw, and `--sample` spreads a pilot over the whole frequency order.
  `scripts/score_topics.py` scores a run against a blind gold set at Hebrew's bar, which
  is 90% micro precision over topic labels and 85% for `general`. The $1 pilot cost $0.23:
  500 lemmas on two models. Against a 60-row draft gold set it scored 78% agreed
  precision (95% CI 58-90%; 100% if the labels the gold notes call defensible are
  accepted), so the full run was not bought. ling-ru corrected three rows and added 73,
  which re-scores it at 83%. The prompt became `ru-prompt/2` on her review: a historical
  word takes its modern counterpart's topic in every topic, the humanities as subjects
  are School, and charity and small multi-use objects stay `general`. No Russian word the
  prompt shows is a gold word, and a test holds it. `--include GOLD.csv` puts every gold
  lemma in a pilot. The second pilot cost $0.26: 573 lemmas, with all 133 gold rows. It
  scored 98% agreed precision (95% CI 92-99%), but `general` precision was 84%, one row
  under 85%, so the full run was not bought this time either. On ling-ru's v2 gold, which
  makes пресс `general` (the machine, the abs and pressure spread over topics), pilot 2
  passes at 98% and 86%. David bought the full run on that, 2026-11-06. It tagged 10,544
  lemmas on two models for $4.79 (#638 has spent $5.28 in all), and 9,240 of them carry
  an agreed topic in `topics-ru.json`. Scored on v2, the full run's agreed precision is
  99% (95% CI 94-99.8%), but `general` precision is 83%: the models' answers moved
  between runs, and косица, заспанный and лето came back `general`. On v2 the gate
  fails. ling-ru's v3 gold adds 537 rows she drew with seed 6382, but 97 of them were
  kept because their label was a topic, and a row chosen by its label can hardly be a
  false positive for that topic. With them the run scored 91% and would have shown eleven
  topics. `score_topics.py` now leaves such rows out of the gate and `shown` and scores
  them apart as a diagnostic only. On the 564 rows left the run scores 89% (95% CI
  84-92%), so the gate fails and `topics-ru.json` shows no topic. Measuring precision
  needs rows sampled by the predicted tag. `score_topics.py --sample` now scores such a
  sample, and refuses one drawn from any other lexicon than the one it writes. David
  decided on 2026-11-06 that a topic shows only when its sample proves 90%, meaning the
  Wilson 95% lower bound is at least 0.90, which takes 35 rows or more. On ling-ru's first
  sample (20 a topic) none does: the best is 0.84 at 20 of 20. ru-prompt/3 adds one
  general rule for field topics and names the media СМИ and пресса, never пресс. The
  re-tag with it cost $4.79, which brings #638 to $10.08 in all. On ling-ru's fresh blind
  sample of 45 a topic (seed 20261106063803), topic precision is 96% and `general` 91%,
  and four topics prove 90%: Family & home, Money & shopping, Law & crime, and Security &
  the army, each with a Wilson lower bound of 0.92. So Russian shows those four.
  People, Food, Travel, Health and Nature missed by one word each (lower bound 0.88).
  Work (84%) and School (89%) fell short, and Science had only 3 words to sample. The
  Russian lexicon is now read from that run by name (`topics.RU_RUN`). Only a sample sets
  `shown`, and it must name the lexicon's tags by their sha256. A gold set never sets
  `shown`. `topics.load_shown` shows nothing once a lexicon's tags differ from the ones its
  `shown` was proven on. `score_topics.py
  --lexicon` sets a lexicon's `shown` from its gold score (`topics.shown_from`), and sets
  none if the gate fails. No page reads the Russian lexicon yet. No new strings.
- A source is private unless its kind is listed public (David, 2026-11-06;
  targum-internal#653). `kinds.py` holds the one list: the schemes the shelf, the parasha,
  the daily, the weekly, the dialogues, the curated videos, Wikinews, Global Voices,
  Global Storybooks and StoryWeaver are built from, and for a file with no scheme the
  ingesters that read one (an upload, a photographed page, a recording). A text of any
  other kind is withheld from the corpus ledger (no text, stage, rendering or pair row),
  from the tables' fold, from the imports pool (counted as `withheld`), from both corpus
  exports, which ask again, and from the shelf's proposals. Where a listed text sits and
  its licence still decide as before, so a reader's link is still private in their home.
  A listed scheme read by an ingester the code does not have is withheld too, so a new
  private fetcher that reads links is caught although `https` is listed; a source is read
  for its kind once NFKC'd and stripped of invisible characters, and one whose kind does
  not read cleanly (`novel :1`) is private. The cache backfill records a stage value only
  for a text the ledger holds of a listed kind, and a recording's transcript hash is
  withheld as well as its first. The back office's Operations tab counts "Withheld:
  unknown kind" by kind, never by source. Audited against the laptop's 1,037 built texts, its ledger and its tables: no
  text is withheld, and a backfill and a fold read the same rows with the rule as
  without it. `fetch.private_source` and `fetch.PRIVATE` are the same names targum#1121
  uses, so a course book drops in as one line. Spends nothing. No new strings for
  readers.
- A French, Russian or Italian reader's CEFR count is their known lemmas among the
  language's 5,000 commonest lemmas, as XLex counts them (targum-internal#659). It was the
  known lemmas whose dictionary form is in the three commonest bands, and wordfreq ranks
  forms, so мочь, хотеть, bastare, bisognare, sembler and suffire never counted, and no
  reader could count more than about 3,970 French, 3,460 Italian or 2,690 Russian words:
  Russian's C1 and C2 were out of reach. Each lemma's frequency is now the sum over its
  forms (Morphalou, OpenRussian, Morph-it!), and `common_lemmas.json` holds the top 5,000
  of each language as four-byte hashes, no words. It is read when the level is counted,
  so nothing is re-annotated and the stored bands are left alone. The rank-to-count table
  counts the same lemmas, so a text past every rung reads C2 in Russian too. The
  thresholds are unchanged. Hebrew is unchanged. No new strings.
- Your Progress in French, Russian and Italian leads with what you can read
  (targum-internal#659; design.md §12, "Progress leads with what you can read",
  2026-11-08). "What you can read in our library" takes the place of Texts by level: what
  the level counts (dictionary words among the language's 5,000 most common), then how many of the language's library texts are ready for you (98% of their
  running words known, the Library's own figure), a stretch (95 to 98%) and not yet. The
  ready row opens Read it now. Under them, Home's "Find something to read" where
  `TARGUM_FIND_BUTTON` is on, and a "How we measure" fold, closed at first, linking Hu and
  Nation (2000), Laufer and Ravenhorst-Kalovski (2010), Schmitt, Jiang and Grabe (2011)
  and Milton (2010). The Reading level card says the level once, "About A2", and "310
  more dictionary words to B1". `/account/story` sends `coverage` for these three languages. Hebrew
  is unchanged. New strings: `progress.read.*` (en; ru drafted for David's read).
- Russian grammar on Your Progress (targum-internal#639; design.md §12, "Russian grammar
  on Your Progress", 2026-11-09). A Russian reader's What next has Aspect | Cases under
  "Grammar": aspect × tense with aspect pairs, case × number with an animate accusative
  row and where and where to, and More holding verbs of motion, nouns in -ь and
  participles and gerunds. Read off the feats the free Russian annotator already stored;
  `occurrences.VERSION` 12 re-reads every text's occurrences once, free. Hebrew is
  unchanged. New `progress.ru.*` strings in English and Russian (ling-ru first pass). No
  spend.

### Fixed
- `targum marks` leaves alone a text Sefaria no longer offers in the edition it was built
  from, and goes on to the rest (2026-11-04). On the box the first such text, a section of
  Chovot HaLevavot whose "Vocalized Edition" is gone, stopped the whole run before
  anything was marked; it is now listed as left alone, with Sefaria's reason.
- A French, Russian or Italian text's level holds a count against a count
  (targum-internal#659). It was the frequency rank covering 90% of the text's running
  words held against the CEFR's thresholds, which count known common-band lemmas, so a
  text in the middle of the list read one or two levels too high. `level.text_rung` now
  puts the rank through `level.count_at`, a table built offline from Morphalou (fr),
  OpenRussian (ru) and Morph-it! (it) and shipped as `rank_counts.json`, counts only; the
  thresholds are unchanged, and the shelf and Read next both go through it. Hebrew is
  unchanged. No new strings.
- In a verse with a ketiv and its qere, every word after them is marked on its own
  letters again (2026-11-08; scripture annotator `oshb/9`). Sefaria writes `ketiv
  [qere]`, and the annotator measured its offsets against the verse with the ketiv cut
  out, so each later mark started the ketiv's length too early: Bereshit 25:23 boxed
  "ךְ וּשְׁנֵ֣" for לאם. The qere carries the word and the ketiv carries none. 49 verses in
  the parasha corpus and 820 in the library's Biblical books were affected. The rename
  re-reads Biblical text only, at no cost, and a portion shows the fix when it is cut
  again. No new strings.
- היה is filed under היה again, not הייה (targum-internal#660, after #1135). The ktiv
  male #1135 writes a table lemma in doubled the yod of הָיָה, so about 260 verb tokens
  on the laptop shelf that DICTA had left as היה were filed under a lemma nobody writes.
  A consonantal yod beside a mater now stays single (היה, החיה, שויך), and a hiriq
  before a doubled vav takes its yod (ציווה, סיווג, קיווה), as the Academy writes them.
  `lemma_check` 3, `occurrences` 11; page and count time only, no rename, no spend.
- Two timing tests no longer fail on one stalled call of a shared CI runner
  (targum-internal#649). Read next's finds scoring is held to its 30 ms p95 as the
  nearest-rank p95 of twenty calls, in up to three rounds, and passes when one round is
  under it; `known_share` is held to its 50 ms by the median of five calls, not the worst.
  Slow code still fails both. Tests only; nothing a reader sees changes.
- A hollow verb the CC0 paradigm table files under both spellings of its root, הבין
  under בון and בין, takes a root on the word card again (targum-internal#601;
  `verb_roots.VERSION` 3, `occurrences.VERSION` 9). Two roots that differ only in a
  medial ו against a י count as one. The spelling is ling-he's where she gave one (הפיק
  is פ־ו־ק), else the annotator's on other tokens of the lemma, else its reviewed list of
  weak verbs (הביא is ב־ו־א, הבין is ב־י־ן), else the י. Any other two roots are still
  refused, and eleven lemmas where the pair is not the root stay gaps (הניק is י־נ־ק,
  הזיע "sweat" is י־ז־ע, הדיח is two verbs). On the laptop's 544 Hebrew annotations, 80
  lemmas and 2,906 verb tokens gain a root, הביא alone 699. Page-build and table time
  only: no annotator rename, no `SCHEMA_VERSION` bump, no spend.
- An inflected Hebrew verb that stood as its own dictionary form is filed under its verb
  (targum-internal#660; draft for ling-he). Where DICTA gave no lemma, the word itself
  was used, so a future like תרעו had a card, a count and no root of its own, apart from
  הריע. The page-time check (`annotate.lemma_check`, version 2) now gives such a verb
  the CC0 table's verb when the word under its prefixes is a form of exactly one verb
  there and that form has the tense and number DICTA read. A hif'il short future's
  tsere is read as the hiriq-yod it stands for (תרֵעו is תריעו, הריע's), and a nif'al
  future the marks show keeps its gap. The lemma is written in ktiv male (התכוון, not
  the table's התכון). After ling-he's read, letters that are also a common noun (עבדה,
  שאלה, נשמה, ילדה, הלכה, נקבה) move only where the pointing shows the verb, נעשה only
  as נַעֲשֶׂה, and משנה, מקדש, הוקרן and הוברר keep their gaps. COUNT_PLACEHOLDER verb tokens
  on the laptop shelf move.
  No annotator rename and no SCHEMA_VERSION bump; `annotation.json` is unchanged and the
  occurrences cache is rebuilt for free (version 10).
- A word the model tagged without its dictionary form no longer shows a part of speech
  as its form (targum-internal#562). A line written as the word, its tag and its features
  was read one column off, so 1,581 Russian and 1,304 Italian words on the laptop's shelf
  had "cconj", "noun" or "verb" as their dictionary form and X as their tag, on the card,
  in the word list and in the difficulty measure. Such a line is now read as the word
  standing for its own form, with its tag and grammar, and a reading already bought is
  mended as it is read from the cache, so nothing is bought again and the annotator keeps
  its name. Measured on the 21 Russian texts with such words: the share looked up falls by
  up to 10 points (ovd-buryatia-father 17 to 8, teplitsa-repression-archives 17 to 7,
  which is what the catalogue already says), and no text changes level. A built text keeps
  its words until it is annotated again. No new strings.
- A row too tall for a page is cut between lines in each of its columns (2026-11-04). A
  halakha whose English ran longer than its Hebrew was cut once for both columns, and
  their lines interleave, so there was no gap to cut in and the cut fell through a line:
  the English ran under the foot of the page with its last line cut in half. Each column
  is now cut at its own lines and clipped there, and the page after it carries on from
  the next whole line. A companion under both columns keeps the single cut.
- A number with a dash stays on one line (2026-11-04). In a Hebrew article "72-73" broke
  after its dash, and the halves were laid out backwards across two lines, reading "72-"
  and then ".73". A run that is a number and its separators is now kept whole.
- A text's figure is our estimate until the reader's marks settle it, and it is the same
  figure on every page (David, 2026-11-03; design.md §12, "A text's figure is our estimate
  until your marks settle it"; beta review F-01, F-02, F-07). Home's card, More that fit
  you, Your Progress's "Texts at your level now", the Library's rows and cards, the
  Continue cards and Upload's quote say "About 93% (our estimate)" (or "You know about 93%
  of the words here (our estimate).") where the chooser's estimate prints a different
  whole percentage from the marked share, and the marked share, "93% known", where it
  does not. The Library shelves by the same figure. The chat's and the connector's
  `search_sources` and `describe_source` use the chooser's estimate instead of counting
  the commonest words as known, and say `known_estimated`. New strings
  `known.estimate.about`, `known.estimate.ours`, `home.card.known-estimate`,
  `library.you-know-estimate`, `bring.known.estimate`, `add.found.estimate`,
  `suggest.estimated`; the Russian lines are drafts.
- Your Progress's Reading level is the words check's, labelled "From your words check",
  until the reader's marks reach a rung, and the week-one "Start with beginner texts" card
  is not drawn beside it (David, 2026-11-03; design.md §12, "Your level comes from your
  words check until your marks reach one"; beta review F-05). New string
  `progress.level.from-check`; the Russian is a draft.
- A text under a licence that asks for changes to be indicated says what we changed
  (David, 2026-11-03; design.md §12, "A text whose licence asks says we changed it"). CC
  BY, CC BY-SA and CC BY-NC(-SA) texts, 3.0 and 4.0 alike, carry "Vowel points and notes
  added by targum" («Огласовки и пояснения добавлены targum», a draft) after their
  licence in the reader's foot and on the Library page, from `licensing.changes_owed`.
  Public domain and CC0 texts say nothing. New string `reader.credit.changed`.
- The Russian interface's smaller leaks from the beta review's browser pass (2026-11-03,
  R25–R30). A news article's contents page is filed as the catalogue files it («Статья»,
  "Article"), not «Книга» (R29), and the line under its title is drawn in the reader's
  language from the catalogue rather than kept from the build (R26, also on search
  results). The nav says «Ваш прогресс», and «Прогресс» where «Ваш» gives way (R28).
  Progress's "counted from" line ends on one full stop after a short month, «с 3 нояб.»
  (R27). A weekly row in the Russian Library says its level once, in Russian (R25). The
  front door's word card names binyanim as Progress does, «паал», «хифъиль», not in Latin
  (R30; new strings `landing.binyan.*`, and the card's «пааль»/«хифиль» respelled). The
  Russian lines are drafts.
- The Russian confirm page says its cost in points («Займёт 12 баллов»), because the wait
  beside it is in minutes (David, 2026-11-03; design.md §12, "Russian says a cost in
  minutes and a balance in points"). Out of credits there is headed "Not enough credits
  for this one" («На это не хватает баллов»), with what is still free under it, rather
  than "We can't make this one" (ACC-18). Telegram's build button says "Confirm"
  («Подтвердить») where it said "Open this". The Russian are drafts.
- A reader's chrome is the reader's interface language, not its text's first translation
  (David, 2026-11-03; design.md §12, "A reader's chrome is the reader's language"; beta
  review R1). A Russian-interface reader opened most of the library, whose only lines are
  English, with English menus, card labels, notices and `<html lang>`. A reader is still
  written once, in its first translation's language; the places that differ in another
  interface language are recorded in a comment after `</html>` (`render/chromed.py`), and
  the server puts the reader's words there as it sends the page, on the library, the
  reader's own texts, the weekly, the portions and the daily pages. The meanings stay the
  text's: a Russian card over English-only meanings says so under the meaning, «Значения
  слов в этом тексте пока на английском.» (new string `reader.card.meanings-in-english`;
  the Russian is a draft). Readers pick it up on the routine rebuild, which spends nothing;
  a page written before it is served as it was.
- Searching "Rambam", "Maimonides", "Mishneh Torah", משנה תורה or רמב״ם finds the
  Mishneh Torah's thirteen sections, and each classical shelf is searched under its own
  names (beta review AS-20, 2026-11-03; design.md §12). A search for the Talmud or for a
  daf ("Bava Kamma 2a") now says the Talmud is not carried and why, instead of only
  "Nothing on targum matches". New string `search.talmud-absent`; the Russian is a draft.
- A tractate's contents page says "Tractate", and a Mishneh Torah section's says "Mishneh
  Torah", instead of "Book" (AS-10). New strings `parts.page.kind-tractate`,
  `parts.page.kind-mishneh-torah` and `parts.page.kind-targum`; the Russian are drafts.
- A classical text's headings are no longer words to tap (AS-23): "משנה" at the top of
  every Mishnah chapter opened a card saying "verb · to change".
- The Russian interface says in Russian what it used to say in English (beta review,
  2026-11-03: MSG-04, FLG-02, LIB-R01/R02 and the Russian oleh's R2–R9; David approved).
  The front door and /connect no longer promise a Russian translation beside every line
  of the library: Russian beside every line of what a reader brings, the library in
  English and in Russian where it has it. The 21 keys `en.json` had and `ru.json` did not
  (the home card's topic line, its daily cap and failed or lost look, "Lines you
  rewrote") are said, and the home card's own keyed lines win over the server's. Upload
  and import refusals go through `told` with keys (a PDF too long, a file kind not read,
  too many pictures, an upload gone, no text at an address, no speech, a recording in a
  language not read, an EPUB that will not open, Facebook, the voice), and a refusal
  names a language in its case. The build's stages on Your targums are keyed, and an
  unkeyed one says "getting it ready" rather than English. The chat's chips post the
  reader's own language as their turn, and "We restarted while we were answering" is
  said in it. Dates on Progress, the chat list and series, and the palette's counts,
  follow the interface language rather than the phone's. Your targums rows, job cards
  and the Add page's "already in the library" card show the Russian subtitle where the
  catalogue has one, as the Library does. A new test holds every key the server sends
  through `_say`/`said_in` to `ru.json`. The Russian is drafts for David.
- Spending presses say what they spend (beta review 2026-11-03; design.md §12, "A
  spending press says what it spends"). The connector's confirm page counts credits as
  the rail charges (`builder.credits_of`), so an 80-second clip reads "Uses 2 credits"
  where it read 1 and was charged 2 (ACC-13). A recording refused with credits still left
  says "It needs {need} credits and you have {left} left. They reset on {date}." in place
  of "You've used this month's credits", on one press and on a set (ACC-14, new string
  `job.out-of.credits-short`). The chat's build card presses "Confirm" where it said "Open
  this" (ACC-17, `bring.read-this` is now `bring.confirm`). The daily mail's per-item
  Unsubscribe page says it ends a channel, podcast or topic subscription and the mail about
  it, under "Your subscriptions", rather than promising only to stop the emails under
  "Series you follow" (MSG-01, new `subs.stop.*-one` strings). "Draw cover", a paid image
  job with no confirm, is offered to the operator only and `/cover` refuses readers
  (LIB-L04).
- A modern reader is no longer offered Esther, Kings or Brenner as "at your level" (beta
  review 2026-11-03, F-01/F-02; design.md §12, "An older Hebrew waits until it is asked
  for"). The estimate rates older registers on the modern frequency list, so a B1 reader
  was put at 90–94% of biblical narrative. An older register now ranks after everything
  else on Home's card, Something else, More that fit you and Show me something harder,
  and is left out of Your Progress's "Texts at your level now", until the reader opens it
  ("Torah and Judaism" on arrival, or a text of theirs in it).
- Upload's "You know N% of the words here" counts only the words the reader marked known
  (S-03, F-07): it counted the commonest words as known for everybody, so a reader who had
  marked nothing was told 34%. With nothing marked it says nothing.
- A pasted link to a text or video the Library has built is opened, not priced (F-03): the
  Khan video Home had suggested was quoted "Uses 14 credits". Upload now says "{title} is
  in the Library, ready to open. It uses none of your credits." with Open, and "Translate
  it anyway" still prices a copy of one's own. New string `add.instead.shelved`; the
  Russian is a draft.
- From gimel up, the arrival's first text is a real one, not a scene (F-04): "Everyday
  conversation" opened "In the elevator" for a reader who reads the news with help.
- Russian no longer says «кредит», which reads as a loan (David, 2026-11-03; design.md
  §12). A cost is said in minutes («Займёт 12 минут») and the balance in points
  («Осталось 12 баллов»), every count in its plural form. 169 lines changed in `ru.json`;
  all are drafts.
- Home's empty card offers the nearest text on any topic when the topic chosen has
  nothing under the floor, and says so: "Read one at 82% known (any topic)" (David,
  2026-11-03; design.md §12, "Show me something harder"). Sport, Music, History and most
  other chips have no shown lexicon topic and no registers, so with one chosen the card
  had no press unless a web look had pooled a find for it. New strings
  `home.card.harder.read-any`, `watch-any` and `listen-any`; the Russian are drafts.
- The classical shelf names its sources (beta review AS-01 and AS-03, approved by David
  2026-11-03; design.md §12). CC BY texts were shown with no credit: the Metsudah Rashi
  beside every aliyah and the Metsudah siddur's own Hebrew. Every reader's foot now names
  the text's edition and each published rendering it carries (English, Onkelos, Rashi,
  Rashi in English), each with its licence and the deed linked; the Library page names
  the edition above the translation and lists what is read beside the verse. A portion,
  a haftarah and a daily page are credited from the book they were cut from. The portion
  page names the Hebrew edition and Onkelos and Rashi. New strings `reader.credit.from`,
  `text.page.source-he`, `text.page.source-arc`, `text.page.beside` and
  `parasha.page.edition-and-beside`; the Russian are drafts.
- A weekly portion is headed with its own range (AS-02). "Genesis 37:1-40:23; Numbers
  7:1-17" on Vayeshev, and the same on Mishpatim, Ki Tisa, Tetzaveh, Kedoshim, Miketz,
  Vayakhel, Vayakhel-Pekudei and Tazria-Metzora, was one year's special maftir that no
  aliyah carries. The page and its title are right as soon as this deploys; the catalogue
  rows and their blurbs are right once `targum parasha entries --write` runs.
- Portion names are pointed as headings (AS-06): חַיֵּי שָׂרָה, פְּקוּדֵי, שְׁמִינִי,
  תַּזְרִיעַ and נָשֹׂא replace Hebcal's in-verse forms.
- An aliyah says "Aliyah 1 of 7", not "Chapter 1 of 7" (AS-05). New strings
  `reader.listen.aliyah`, `reader.listen.aliyah-of` and `reader.foot.end-of-aliyah`; the
  Russian are drafts.
- The Library's "Tanakh" shelf holds the Tanakh (AS-04): the Mishnah and the Mishneh Torah
  stand under their own names, the Aramaic targums under "Aramaic translations", and
  Psalms, Isaiah and the other books filed as poetry come back to the Tanakh. Wherever a
  text's kind is named (rows, cards, playlists, saved, search) a tractate no longer says
  "Tanakh". New strings `library.kind.*`, `library.kind-one.*` and `home.kind.*` for
  `tanakh`, `targum`, `mishnah` and `halakhah`, and `prose` now reads "Prose"; the Russian
  are drafts.
- The beta review's stranger, signed-out and home findings (David approved 2026-11-03;
  design.md §12, "A stranger is told the door is by invitation before they knock", "A
  targum is said once" and "The ulpan letter says what it is"). The beta stays
  invitation-only. The front door's try box no longer promises "Ready in about 4 minutes"
  to somebody only joining a waitlist, and says "we'll have this ready for you when your
  turn comes". Just joined, the heading is "Check your email". Sign in says "New here?
  Join the waitlist" under its heading, says the link sets up an invited reader's account,
  and its refusal's "Join the waitlist" is a link. A text's public page wears the front
  door's bar and, while the front door is open, its press is "Join the waitlist" with
  "Already invited? Sign in to read it" under it. A signed-out reader has one quiet line,
  "Sign in to keep the words you mark · New here? Join the waitlist", and a word with no
  meaning offers "Sign in to look this up" where it said a disabled "nothing saved". The
  front page's "% known" figures say whose they are. The reader's ⋯ menu ends in Tell us.
  Home's one card says "We lost that search. Try again." when the server lost a look (it
  froze on "Looking on the web." for three minutes), and always has a line and a press when
  /suggest fails or brings nothing. Home says once what a targum is, and so does the
  invitation; its state lines say "targums". Your Progress shows "Ulpan level ד׳ · About
  B2" with the scale under the card, and a binyan on a word card says what it usually does.
  The Russian strings are drafts.
- Home's empty card offers "Read one at 78% known" again with Religion chosen
  (2026-11-03; design.md §12, "Show me something harder"). The chip matched the shelf
  only through its lexicon topic, and religion is not a shown topic (its tags failed
  ling-he's gold set), so with Religion chosen no shelf text was about it, nothing was
  under the floor on the topic and the card said "No new text is 90% known for you yet."
  with no press, the Tanakh, the Mishnah and the siddur all on the shelf under the floor.
  A chip may now match the shelf by register (`chips.on_shelf`): Religion takes the
  biblical, rabbinic and medieval texts. The pool still matches by tag and shown topic.
- What next on Your Progress is quick to take in (David, 2026-11-03; design.md §12). The
  headline, its sentence and the two lists, words you keep meeting and texts at your
  level, now come first. Under them "Grammar" shows one grid at a time behind Binyanim |
  Mishkalim tabs, with the tab of the headline's gap open on every load. The block went
  from 2,322 to 1,488px on a phone and from 1,468 to 1,071px at a desk. The two lists start
  about 230px in, where they used to start 1,100 to 1,650px in. The Russian tab names are
  drafts.
- A suggestion never starts a series in the middle (David, 2026-11-03; design.md §12).
  Home offered David part 2 of a YouTube video ("מצאתי את הפלאפלים הכי זולים בישראל חלק
  2!!!", pooled by a live look for the Israel chip with no part 1 in the pool). A numbered
  later part is now suggested only once the reader opened the part before it; otherwise
  part 1 takes its place where the pool or the shelf has it and it fits, and the series is
  left out where it does not. It holds on home's pick, "Read one at N% known", More that
  fit you, Read next and the connector's `find_text` with no query. A part is read
  deterministically, from part or episode wording in Hebrew, English and Russian, a
  bracketed "(2/5)", and a podcast feed's `itunes:episode`/`itunes:season` (`parts.py`); a
  year, a chapter, "Toy Story 2" or "חלק מ…" is not one, and an episodic feed's episode
  numbers are a counter. Store schema 60 keeps a find's series key, part and season;
  older finds are read off their titles. Read next's passage slot is no longer offered for
  a recording, whose sections are its parts.
- A YouTube build that our proxy refused now says so (2026-11-03; design.md §12, "A
  YouTube find is offered only when YouTube is in reach"). On 2026-11-03 the DataImpulse
  proxy ran out of traffic (`407 TRAFFIC_EXHAUSTED`), every YouTube fetch failed, and a
  find pressed on home said "YouTube wouldn't give us that video. You can upload the video
  file instead." twice, once after a stray ": ". Now a proxy refusal reads "We can't reach
  YouTube right now. Try again later.", mails the operator when the account is out, stops
  after the first route unless a backup egress is set, and holds back YouTube finds and
  quotes for ten minutes before one cheap look at a control video. A find whose video was
  refused after every route leaves the pool for everyone (`screen = refused`). The bell's
  failed row reads "We couldn't get {title} ready." with the reason once under it, a
  failure with no reason no longer says "We couldn't get it ready." twice, and the journal
  logs yt-dlp's last lines when its ERROR lines are empty (it said "ERROR:  / ERROR:").
  `provision.sh` installs `yt-dlp-ejs` beside yt-dlp, whose absence made every box run
  warn "n challenge solving failed". New strings `video.egress-down` and
  `building.failed-title`; the Russian are drafts.
- A person's own copy of a shelf text that was built without its words no longer hides
  the shelf's build (2026-11-03). David's Mishneh Torah, Foundations of the Torah showed
  no word marks, could not be tapped, and its chapters said nothing of how much was known:
  his own folder of that name, built on 2026-09-03 with no annotation, won the lookup over
  the shared build with all of it. Where both carry the same document by hash and only
  the shelf's has an annotation, the shelf's is served; a copy with its words, or an
  edited one, still wins as before.
- A chapter of a Sefaria text is titled "פרק א׳" ("Chapter 1" in English, «Глава 1» in
  Russian) under the work's name, instead of the work's whole name and a numeral on every
  part (David, 2026-11-03; design.md §12, "A chapter says "פרק א׳", and the work is named
  once"). "משנה תורה, הלכות יסודי התורה א׳" read like a volume number in English and
  repeated the work on every row of the contents page. The label reaches the contents
  page, the tab title, Next and the previous part, print and the chat's "About:", and the
  reader's bar shows it beside the work on a wide window. Display only: the heading in the
  text, the translation and every id are unchanged, so nothing is bought or annotated
  again; readers pick it up from the free `targum rebuild` in the next deploy. No new
  interface strings: the label is in the text's language.
- A podcast find's sample that whisper refuses no longer drops the episode or uses up the
  day's cap (targum-internal#621, 2026-11-02). The first run on the box had all ten
  samples refused by OpenAI, 429 `credit_balance_exhausted`, and dropped ten good episodes
  as unreadable with nothing in the log to say why. A refusal by the transcriber now
  stops the night's sampling, says why on the round ("the transcriber refused (OpenAI 429
  credit_balance_exhausted)"), and leaves the episodes for another night; nothing was
  charged. A sample whose audio would not come or would not cut is still dropped, with
  its step and reason in the run's note and the journal, and does not count against the
  cap either: only a sample whisper heard does. Five failures in a row stop the sampling.
- Home's one card reads as a next step when nothing fits (David, 2026-11-02; design.md
  §12, the amendment to "Show me something harder"). It says "No new text is 90% known
  for you yet.", the figure from `choose.FLOOR`, and its press says what it opens: "Read
  one at 78% known", or Watch or Listen to as the pick itself says, the share known of the
  very text the press opens first. The empty answer of `POST /find` carries that text as
  `nearest`, ranked from the press's own body the page sends beside each ask, a look's
  polls and a Stop (`near`), with no look on the web and nothing spent; with no text under
  the floor there is no press. Once the misses are walked the card says "No other new
  text is close yet." `find.none` now has its Russian; the Russian strings are drafts.
- "Find me something" searches in ling-he's Hebrew (2026-11-01; targum-internal#615).
  Fourteen fixed phrases changed: ten chips (Film & TV, Gaming, The world, Money, Comedy,
  Relationships, Home, Crime, The army, Holidays) and four lexicon topics (people, money,
  health, law), for words that pull a second meaning (יחסים, ביטחון, משפט), a phrase that
  finds writing about humour rather than sketches, and dated or awkward wording. A query
  no longer starts with "כתבה על", which pulled news sites over recipes and blogs, and
  no longer joins two topics with "או", which the engine reads as a word: a look for two
  topics now sends two queries, one search each, inside the same cap of two. "בעברית
  קלה" stays for aleph to bet only. A query run in the last day is still not bought
  again, now one query at a time. Still off unless `TARGUM_FIND_LIVE` is set.
- Each turn's play plays that turn again on the site (David, 2026-11-01). Since a served
  reader began handing its recording out as a file of its own (#981, 2026-10-30), the file
  came whole, with no `Accept-Ranges`. Chrome will not seek in a file served like that,
  so every per-line play and every seek began at nought: turn 4 of a scene said turn 1.
  Safari did seek. `/clips/` now answers in ranges, as a film's parts do. A reader on disk
  carries its recording inline and was never affected. The scene data was right.
- A word's card no longer follows a lemma the word does not spell (David, 2026-10-31).
  נשתיק, "we will silence", showed התקין "install; set up", root ת־ק־ן and "All forms of
  התקין": DICTA has no השתיק, and the annotator's letter check let every nun drop as if
  it had assimilated, so התקין's ת־ק passed. A page build, a rebuild and the occurrence
  counts now check each DICTA lemma again, letting a nun go only first in the root or
  before a suffix's ת (`annotate.lemma_check`). A refused verb takes the CC0 paradigm
  table's verb, with its root and binyan, where the word is a form of exactly one (נשתיק
  is השתיק's). Any other refused lemma becomes a gap, as the annotator does itself. Over
  the laptop's 212 grammar/8 texts this moves 116 of 89,035 verbs (about 54 to the table's
  verb), 132 nouns and 21 adjectives. The annotation on disk is unchanged. There is no
  annotator rename, the occurrences cache goes to version 6 (rebuilt free), and the cause
  rides the next scheduled rename (targum-internal#590).
- Russian says "known" one way and names the cantillation marks one way (David,
  2026-10-23; targum-internal#476): 91 strings. A word's stage is «знаю», marking one is
  «отметить как «знаю»», and a share or count you know reads «вы знаете» («Вы знаете
  80% слов», not «80% слов известно»); «знакомо», «знакомые» and «известно» are gone. The
  marks are «знаки кантилляции» on the parasha pages too, not «знаки распева». English is
  unchanged.
- The root lexicons' gold score accepts the conventions the two blind labellers listed
  before they saw any model answer (targum-internal#592, #596). Hebrew: a III-weak ה is
  a י, a hollow ו is a י, a I-ו is a י, a geminate may be written with two letters, a
  word-made quadriliteral accepts its source (`HE_SOURCES`), a primary noun accepts none
  or its dictionary root, patterns compare by consonants (`skeleton`), and a participle
  accepts its binyan. Russian: a fused prefix may be split, a root may carry or drop a
  listed extension, and the listed allomorphs, prefix spellings, pronoun stems and
  historical roots count (`RU_ROOTS`, `RU_FUSED`, `RU_PREFIXES`). Two models now agree on
  a root under the same rules. `--score` adds an `agreed` line: the rows both models
  settle, how many there are, and how right the shipped answer is. No spend.
- A prefix letter is never a word to learn (2026-10-30). Your Progress's "Words you
  keep meeting and don't know yet" showed a bare כ: DICTA splits a clitic off as its own
  token, a reader who tapped it had it on their list, and the list counted every token.
  That list, the practice card on Your Words and the Sentences gaps now leave out a
  one-letter form and a form met only as a closed-class word (`tables.weights.EXCLUDED`:
  של, את). The occurrences cache records those forms (version 5, rebuilt free on first
  read). The rows of Your Words still show every word on the reader's own list.
- A stretch of a recording played says whether its text was on the screen (David,
  2026-10-30; targum-internal#602). It was not while the page was hidden, the listening
  view was open or Hear first held the line back. A change to any of them while the voice
  goes splits the stretch. Kept as `event.text_on_screen` (account schema 51), unknown on
  everything recorded before. The privacy notice's clause 3.6 and the account page say
  so. Nothing on Your Progress shows it yet.
- A part finished out of sight no longer counts as words read (David, 2026-10-30;
  targum-internal#602). A playlist running on with the phone locked, or Play on in the
  listening view, finished the part and added its whole transcript to "words read" as
  well as its minutes to "listened". Finished with the page hidden or the listening view
  open, a section now adds no words. And putting a film's picture up or away while it
  plays splits the stretch, so the time before is "watched" and the time after
  "listened", where the whole stretch used to go by how the picture stood at the pause.
- Your Progress, "How you got here", is board 3 "Effort" (David, 2026-10-30;
  targum-internal#603). Two figures: words read, and time listening with watching counted
  in it and "Including 4 h 1 min of video" under it (one Watched figure where a language
  has no recordings). Each has a line against the period before ("▲ 12% vs. last 30
  days", a fall ▼ in soft ink), with none on All time or with nothing to compare. Week |
  Month | All time is a `.seg` at the head's end, in place of the pills. "Days active · N
  of 30" is a square a day, any day read, listened or watched, with no grid on All time.
  "Words this month" has three bars: new words met, saved, now known. Two records start
  today for those bars and are not filled from before: `word.known_at`, set by the account
  when a word becomes known and cleared when it leaves known, and `met`, the first
  finished section each word was met in, written when the section is measured on the push
  (schema 50). The note about what counts as read and the week-by-week chart are gone.
- Your Progress, "What next", leads with your biggest grammar gap, board 4B (David,
  2026-10-30; targum-internal#604). "Your biggest gap: הִתְפַּעֵל verbs", then "You know
  31% of the hitpa'el forms you meet, against 80% for the other common patterns", what
  the pattern does, and two of its words you met. Under it a Grammar grid, the seven
  binyanim by Past, Present, Future, Imperative and Infinitive: each square the exact
  share of the verb tokens you met in finished sections whose word you know, shaded in
  proportion, "—" under 10 tokens, the weakest row outlined, and a square opening its
  words. A pattern needs 30 tokens to be named the gap; with none, the two lists stand
  alone as before. A real table for a screen reader. A Topics slot is built and hidden
  until topic tagging exists. The binyan is the annotation's or, where it named none,
  the CC0 paradigm table's where every verb it finds agrees; the occurrences cache keeps
  each verb's binyan and tense (`occurrences.VERSION` 4, rebuilt for free). No annotator
  rename, no `SCHEMA_VERSION` bump.
- A Hebrew verb's root is denied where no Hebrew has it, and kept where the first list
  was wrong to deny it (ling-he's review of targum-internal#589, 2026-10-30;
  `verb_roots.VERSION` 2). Five entries come off the deny list because their roots are
  right: נצב, חוב, הגיח, שורה, המרה (נצב alone is 103 tokens). The CC0 table's
  hof'als filed as pu'als with the binyan's ה read as a radical (הושג under השג) and its
  three פ"י hif'ils filed under נ (הציע under נצע) are denied for every lemma, 29
  strings; הגר, הדק, הדר, הון and הסה stay, because they are roots. Nine lemma entries
  join: השתנה, נשתנה and משתנה under שתן, התיש and מתיש under נתש, דן under דון, עט under
  עטט, אלה (mostly a mis-lemmatised הללו) and נרגן. A four-letter root with a ו or a י,
  or ending in ה or ת, is a word handed back as its own root (קראה, גדול) and is denied;
  a real quadriliteral (פרסם, תכנן) has neither. A root on ו is kept only for ותר, ודא and
  וסת, in any form, so the present מוותר keeps it and a wayyiqtol וילך does not. On the
  laptop's 469 Hebrew texts, verb tokens with a root go from 83.3% to 83.2%: wrong roots
  become gaps.
- A Hebrew verb's root on the word card is right more often and there more often
  (targum-internal#589, David's decisions of 2026-10-30). About 75 roots measured wrong
  against Wiktionary (used to find them, never shipped) are no longer drawn: a
  three-letter lemma that is not a qal given itself as its root (הקל, הכה), an adjective
  spelled like a nif'al with its own נ stripped (נזיר), a root starting with ו. A verb the
  annotator gave no root takes one from the CC0 paradigm table where every verb the table
  finds agrees. On the laptop's 212 modern texts, verb tokens with a root go from 63.6% to
  81.6%, and 99.7% of the checkable ones agree with Wiktionary. "From the same root" and
  "N words from this root met" follow, and a vetoed root has no family. All of it is at
  page-build and table time: no annotator rename, no `SCHEMA_VERSION` bump, no model run.
  The language tables gain `roots` beside `words`, by register, fed by the same fold and
  `public_text` guard (`targum tables top --roots`).
- A Russian verb's card names only its true aspect partner (David, 2026-10-30). For the
  300 commonest verbs in the built Russian texts, targum's own reviewed list answers
  before OpenRussian: видеть is увидеть's partner and not завидеть's, and знать, стоять,
  ходить and помнить have none. A new "related:" line names the verbs beside it that are
  not partners, with what each adds, as in "запла́кать (begin) · попла́кать (for a
  while)". `scripts/eval_aspect_partners.py` scores the line on the top 100 verbs: whole
  lines right went from 0.660 to 1.000 of verb tokens, and partner precision from 0.735
  to 1.000, against the list itself. The list and the Russian strings are ling-ru's
  drafts and wait for David's read. design.md §12.
- Your Progress's level card has a visible heading, "Reading level" (David, 2026-10-30;
  targum-internal#574). It is the card's own h2, set as "Texts by level" and "Words you
  knew" are beside it, and the visually hidden "Your level" h2 is gone, so the part still
  has one heading. The Russian, «Уровень чтения», is ling-ru's draft and waits for
  David's read. design.md §12 also records the next card, #575: "How much Hebrew you
  understand", measured on a fixed yardstick.
- `test_the_bar_takes_the_keyboard_and_turns_no_page` no longer fails about one run in
  five (targum-internal#573). The bar always kept its keys. The page it saw turn was
  the voice's: `End` plays the recording out, and the voice turns to the last line's
  page on its way out whenever its tick lands before `Home`. The test now asks the
  page's own keyboard whether any key reached it (`End`, `Home` and both arrows), and
  accepts the first page or the one the voice left it on. 20 runs pass out of 20 (master
  failed 4 of 20). With the bar's `stopPropagation` taken out, it fails at once.
- `/readers` sends only what a page draws (targum-internal#556). Every caller got the
  whole shared shelf of ~455 texts, each measured against the reader's words: about
  430 kB of a 460 kB answer, and most of its time on the server. Home now asks for the
  shared texts the reader has had open and no catalogue, and a reader's contents page
  asks for its own row only. The Library and the arrival still get the whole answer, with
  the same fields as before.
- Home and its Subscriptions tab stop waiting on the account before the shelf
  (targum-internal#555). Home asked for `/readers` only after `/account/me` and the
  push of anything owed had answered, so a reader back from a text, who always owes a
  place, waited one or two round trips more on a phone. Now only words owed hold the shelf
  back, because they are the one thing its figures are measured against. The shelf, the
  builds, the places and the new items are asked from the page's head. Subscriptions is
  shown on its own answer wherever the arrival cannot apply. The pages look the same.
- A video whose transcript came from its subtitle file no longer bounces, and no longer
  lights the wrong word (David, 2026-10-29, on the Touring Israel interview). A subtitle
  cue runs across sentences, so neighbouring lines' spans overlap (39 of 48 in that
  video's first part). Inside an overlap, `timeupdate` lit the first line holding the
  clock and the line under the picture lit the last line begun. The lit line swapped
  twice per tick and the transcript was scrolled to each in turn: 108 scrolls and 46
  reversals in 30 s, measured on a copy of the reader. Every one of those choices now
  asks `lineAt`. Where a cue holds the end of one line and the start of the next, it
  is split between them by their letters. A cue's clock, shared by its words, lit the
  cue's first word for the whole cue. Now only a word with a clock of its own is lit
  (design.md §12: "where the recording was aligned word by word"), and the step
  buttons say five seconds on such a text. Following word by word there needs the
  subtitles aligned to the recording.
- The scene check reads «אִתָּהּ» ("with her") as «אִתָּהּ» again, not as «אַתָּה» ("you",
  to a man). `checks.addressed_gender` now decides by the vowel under the alef: a qamats
  or patah is the pronoun, a hiriq the preposition, and an unpointed אתה says nothing.
  qa found it on scene 221 once the normaliser had turned אִיתָּהּ into אִתָּהּ. All 151
  אַתָּה in the 267 scenes still read as addressed to a man.
- A short conversation is no longer listed at C1 (2026-10-29). "The key" (14 words) and
  "Renting a bike" (38) were measured Native because one uncommon word is a big share of
  a few, and the text ruler then put them on C1; before it they were "B2 and up". A
  conversation targum wrote now keeps the level it was written at (`levelmap.AUTHORED`):
  on the scenes path and the Russian scenes rungs 1 to 3 are A1 and rungs 4 to 6 A2, read
  off the scene's dialogue file, and the Conversations are B1. Under 100 words
  the measure never places a text Native, and such a text is unmeasured
  (`levelmap.NATIVE_MIN_WORDS`; the shortest Native text that is not a scene is 143
  words). `text_level`, `cefr_rows` and the stage floors share one rule, `level_for`.
  On the laptop's catalogue Hebrew goes from 112 / 96 / 81 / 45 texts at A1 / A2 / B1 /
  B2 to 175 / 70 / 66 / 40, and Russian from 93 / 100 / 124 / 100 to 130 / 63 / 124 / 99
  (every Russian scene is rung 1 or 2). `evals/shelf.json` is not re-measured here.
- Scene audio sounds less like a list being read (David, 2026-10-29; targum-internal#566).
  `scripts/voice_scenes.py` now has a cheap model (Haiku) read each scene once and give
  every turn a few words of direction, such as "calm, matter-of-fact", which go into
  that turn's speech prompt. Its brief says ordinary conversation is the default and
  nothing is excited unless the words call for it. The directions are cached by the
  scene's words and their English, so a re-run spends nothing. A scene the director
  could not answer twice is kept as neutral, so its turns are not bought again. The
  fixed 0.45 s between turns is gone. A reply now waits 0.6 to 0.9 s, an answer to a
  question 0.25 s longer, and a line that carries on or cuts in 0.3 s. The gaps carry
  room tone at about -60 dBFS instead of digital silence. Each turn is brought to -18
  LUFS (EBU R128) with a -2 dB peak limiter before it is joined. On he-06 the turns went
  from a 4.9 LU spread with a +1.0 dBTP peak to 0.3 LU and -1.9 dBTP. Spans stay exact,
  and each mp3 gets a `<id>.seams.json` beside it with those spans and the mp3's hash,
  so the shelf writer uses the known seams instead of guessing from silences, which
  short gaps make unreliable. Every bought turn is written to disk as soon as it
  arrives, so a crash loses nothing and a re-run asks only for what is missing. No
  prompt over 180 characters is sent. The direction is shortened or dropped first, then
  the pronunciation hint is said more tersely, and a prompt that still does not fit is
  refused. Prompts on he-06 as voiced ran median 96 and max 133 characters. With the
  longest direction allowed, the corpus would be median 115 and max 180.
- Your Progress's Level section, three follow-ups from qa (targum-internal#554). At a
  desk the ladder's state and count line up row to row in every language: each row was
  its own flex line, so in Russian a longer count pushed «Вам легко» and «Следующий шаг»
  along, and on the Aramaic ladder a row with nothing to read slid its state right. The
  rows are now subgrids of one grid. The bar toward the next rung is hidden from screen
  readers: as a progressbar it was read as a percentage, and named by the Next line it
  read that line twice. The Next line beside it is heard once, and nothing says a
  figure. The Connect page's example asks for "a short conversation" / «короткий
  разговор», not a dialogue. See all's Level menu (Read it now / A stretch / Hard for now) is gone (David,
  2026-10-29): beside the text level's chip, "level" meant two things in one row. A list
  opened under a band, from a shelf's See all or a Your Progress row that counts what you
  can read, says its band as a chip that clears it, and `#see/<band>` and
  `#see/now/level/<level>` still open as they did. The menu's two strings are deleted.
- How much of a text you know is an exact percentage, not a count in ten (David,
  2026-10-29; targum-internal#560; design.md §12). The chat's press card, the text card
  beside `find_text`, the add page's found rows, home's suggestion and the chat itself
  said "You know about 7 words in 10 here". They now say "You know 72% of the words
  here." / «Вы знаете здесь 72% слов.», with no "about". A share under all of it never
  shows as 100% and one above none never shows as 0%. The Tanakh map's sum says "90% of
  the words or more" in place of "nine words in ten". `level.words_in_ten` is
  `level.known_line` now. Your Progress's monthly line went exact with targum-internal#561.
- The signed-out Library loads its files once too (targum-internal#558). `/library` and its
  kind pages were left off #549's list and still carried 65 kB of faces and 119 kB of CSS
  inline on every visit. They now work like the other public pages: whole on a first visit,
  named by address once kept, warming the same public set. Measured locally on the phone
  profile: a first visit's LCP from 1.02 s to 0.76 s (Russian 1.14 to 0.72), a second
  visit from 0.96 s and 83 kB to 0.64 s and 21 kB. Screenshots are identical at 390 and
  1440 in both languages once the faces are on.
- The signed-in Library draws its rows before `/readers` answers, and asks for its
  catalogues in one wave (targum-internal#557). It waited for the shelf's files and the
  account's answer together, so a returning reader whose files came from the cache still
  waited about a second on a phone. The catalogue's order and the build file also came in
  a second wave after the first draw. Now the head asks for all five files at once. The
  rows are drawn as soon as the shelf is in, from a slim copy of the last answer this
  browser kept (`targum:library-last`, which sign-out sweeps), or from nothing on a first
  visit. What is built, how much of each text is known and the shelves that follow from
  it are drawn again when the answer comes. While the shelf is on its way the wait holds
  a screen's height, so arriving rows no longer push the footer down. Measured on the
  phone profile against a local serve with a 203-reader shared shelf: warm LCP went from
  1.47 s to 0.77 s and layout shift from 0.41 to 0.00. Cold LCP stayed about the same
  (2.83 s to 3.00 s; the first visit's bytes still decide it), and its layout shift went
  from 0.41 to 0.003. Live before the change, as the test account: 4.05 s cold, 1.69 s
  warm, shift 0.41. Once the answer is in, the page is the same as before.
- A reader opened on targum.page loads its files once (targum-internal#559; design.md
  §12, approved by David 2026-10-29). The server hands a browser opening a reader the
  page with today's stylesheets, scripts and faces named under `/assets/` and its
  recordings under `/clips/`, so they are kept; the reader on disk, a save for offline
  and a download stay whole and fetch nothing, and the worker never keeps a page that
  needs its files as the copy for the plane. Measured locally on the phone profile with
  the files kept: Ruth 1.34 s / 159 kB to 0.69 s / 14 kB, a scene 0.85 s / 325 kB to
  0.66 s / 14 kB.
- The pages in front of the account load their files once (targum-internal#549; design.md
  §12, approved by David 2026-10-28). The front door, a text's public page, About and the
  legal pages carried 65 to 122 kB of faces and up to 290 kB of CSS on every page under
  `no-store`. They now work like desk pages: whole on a first visit, and named by
  address once kept. A stranger's first page warms only what the public pages use, in
  its language: 188 kB in English and 272 kB in Russian, never the desk's ~0.9 MB of
  scripts, catalogues and other faces. The kept-files cookie keeps its name and holds
  that smaller set's hash. Measured locally on the phone profile, a first visit's LCP
  went from 1.13–1.28 s to 0.78–0.91 s, and a second page from 95–112 kB to 6–10 kB.
  Screenshots match pixel for pixel at 390 and 1440 once the faces are on.
- Subscriptions answer a thumb (targum-internal#475 re-audit). Measured on a phone, the
  Subscriptions tab's Pause and the way into a subscription were 32px wide side by side,
  "‹ Subscriptions" was 21px tall and the only way back from one, and the names and
  titles that open a subscription or a text were their line's height. The two presses
  take 44px, and the links a centred 44px reach that crosses no other press. All six are
  in `test_brand`'s thumb registry, and a browser test taps around each one.
- The front door's last polish from design's §14 pass (targum-internal#477). The word
  card's Here row puts its meaning on a line of its own under the form, so "crack" /
  «разбивают» no longer wraps alone at 1440 (polish 4). Under a coarse pointer the bar's
  mark and the why-fold reach 44px, and the chat demo's "Save as a text" and a text
  page's way back to the Library answer a tap through a centred 44px reach while the
  words keep their size (polish 8). No copy changed.
- deploy/INCIDENT.md has a drill for each of the five kinds of trouble on
  targum-internal#482 (a rollback, last night's database, a provider down, out of
  credit, the box unreachable), with the date each last ran. `targum drill-credit` sends
  the out-of-credit mail once as a drill, through the code a failing build uses, without
  spending and without touching the live four-hour limit. The runbooks say plainly there
  is no outside monitor yet (David, 2026-10-28: "Not before Launch"); they used to say
  one heard a dead box. A copy that did not leave the box now says rclone's error, not
  its config notice: every failed night since 2026-10-26 said only "failed to get", where
  Backblaze was refusing with 403 storage_cap_exceeded, and INCIDENT.md says what to do
  about a full bucket. `tests/test_runbooks.py` checks that every unit and `targum` command the
  runbooks name exists.
- A /sync on /library no longer comes back 502 now and then (targum-internal#495).
  The Library asks for a couple of hundred thumbnails within a second, Caddy opens a
  connection to us for each, and the server listened with `socketserver`'s backlog of
  five: a connection that arrived while the queue was full lost its handshake and was
  reset about a second later, under whichever request rode on it. The box counted
  169,443 such overflows since boot; two resets reached a reader as a fault, both a
  /sync during a burst of 121 and 206 thumbnails. The queue is 1,024 now (the kernel
  caps it at `somaxconn`, 4,096 on the box). The other /sync 502s in the log answer in a
  millisecond and fall inside a service restart; `sync.js` sends the same changes again
  after either.
- In a reader, the talk drawer's box no longer cuts its line mid-letter
  (targum-internal#472). A textarea's placeholder takes no ellipsis in Chromium, and the
  drawer's field is about 235px at a desk and 158px on a phone, so "Ask about the text,
  or write in Hebrew" read "or wri". The line is David's shorter one now, "Ask about it
  or write in {language}" («Вопрос о тексте {language:adv}»), and where even that does
  not fit, which is every phone, "Ask about it" («Спросите…»), chosen by measuring the
  field. The box keeps the reader's line when the conversation switches language. The
  Reading line's sentence now carries its `lang` and `dir`. design.md §12 says so.
- Home's one card stays for a reader with a long record (qa on targum#958). Home sent
  every finished text's id in `/suggest`'s address, and about 2,000 of them passed the
  server's 64 KB request line, so the card was never drawn. They go in a POST body now;
  a GET with `?skip=` still answers.
- A new Hebrew reader starts on scene 1 of the A1 path again (2026-10-27, a regression
  since aec01564). The 27 B1 conversations are `scene-he-01…` and number from 1 too, and
  every page read the number alone: since `/readers` lists shared texts newest-built
  first, B1's scene 1 became Start here in the Library and the arrival, the Scenes list
  went 1, B1 1, 2, B1 2, and the reader offered A1's scene 2 after B1's scene 1. The code
  after `scene-` now names a series (`""` for A1, `he` for B1, `ru` for Russian):
  scenes sort by series then number, Hebrew's path and Start here are A1's alone, the
  next scene stays inside its series, and the shelf shows one card per series. Ids are
  unchanged.
- A gap in a scene series no longer ends it (2026-10-27). B1 has no scene 15, 25 or 29
  and Russian skips 4, 5, 16, 19, 48 and 64, and the reader looked only for number + 1,
  so after scene-he-14 there was no next scene. It now offers the next higher number in
  the same series. The English-title draft also drops the series code from a prefixed
  scene's slug (`scene-he-07-the-lease` is "The lease").
- Your Progress no longer says Aramaic texts aren't placed by difficulty (2026-10-25).
  Since targum#936 Aramaic has a ladder, so part 3 now says it lists Aramaic texts at
  your level once the library's Aramaic is measured. Once the 41 Aramaic rows are
  measured, the texts at your level are listed as in any other language. The Russian line
  is a draft for ling-ru.
- The note under "Learned on targum" is one sentence now: it says what the count holds and stops (David, 2026-10-25).
- Your Words keeps its table inside its card at every width (David, 2026-10-24: "design
  seems to be broken"). Since targum#919 kept the AI Assistant's room on both edges of
  the column, the column is 1198px at 1440 in English, and the page still asked the
  window whether the practice card fitted beside the table: the table ran 41px past its
  card at 1440, 64px at 1280 and 115px at 768, and ignore sat under Practise these. The
  card now stands beside the table only while the table's narrowest fits beside it, and
  goes above it otherwise; the list takes the phone's rows wherever it is narrower than
  its table; a stage's name may take two lines; and a Hebrew word's dictionary form
  stands under the word instead of at the cell's other edge. The same shoot, every
  signed-in desk page at 360 to 1920 in English and Russian, found one more: Your
  targums' Subscriptions tab at 768 broke «Недельный» mid-word and ran «Каждый
  понедельник» into the next column; its table takes the phone's rows wherever it is
  narrower than its columns need. `test_desk_fit_browser.py` holds both.
- The grammar/8 re-read (targum-internal#509 and #307, ling-he's spec; part (b), after
  #929's render-time index). A modern hollow, geminate or I-nun verb gets its root and
  binyan from a list ling-he reviewed: מת is פעל of מ־ו־ת, הביא is הפעיל of ב־ו־א, and
  רב, דן, צר and מל, which could be two roots, still get none. רָאִיתִי is "saw" under
  ראה, not "showed" under הראה, and eight more hif'il lookalikes go back to the qal. A
  present with no tense is filed under its past: Mishnah's אוֹמֵר is אמר's, and הולכים
  is הלך's where the model stood the word in. נָתוּן is root נ־ת־ן, not a nif'al of תון,
  and ten more passive participles keep their word and get their root. Biblical ילך
  (Strong's H3212) is הלך, headword, root and gloss, and the Tanakh band table counts the
  two as one. Stress: a verse's last word is stressed where its silluq is (לָֽחֶם is
  LAchem), geresh muqdam and ole-veyored are read, the segolate rule places an accent the
  accents cannot, a furtive patah is no syllable (לוֹקֵחַ is loKEach), -תִּי is always the
  first person, a quiescent א sits inside a segolate (וַיֹּאמֶר is vaYOmer), and לָאו is
  lav. A word pointed only here and there (Brenner's פּתח) gets no sound rather than a
  sound with no vowel. Renames `grammar/7` → `grammar/8`, `oshb/7` → `oshb/8` and
  `phonikud/3` → `phonikud/4`, which re-reads every Hebrew text: held for a weeknight
  deploy with the long box rebuild, the laptop rebuild and a parasha and daily re-cut. No
  spend.
- "Learned on targum" counts a word marked anything other than known that later became
  known (David, 2026-10-24). The count already took new, still learning and almost
  known; it now takes ignored too, and the note under it says what it counts in plain
  words, in English and in Russian (a draft for David's read). A word first marked known,
  or claimed on "Words you may already know", still does not count. Undo after an
  ignore hands back a known word without counting it. The store keeps a word's current
  stage and a flag written when it crosses to known, not a history of its stages, so
  words that crossed from ignored before this change are not counted.
- A conjugation table for the hollow, geminate and I-nun verbs Open Scriptures files under
  their root (grammar/8 part (a); targum-internal#509 and #307). בוא in hif'il now draws
  הֵבִיא, נגש draws הִגִּישׁ and תמם draws תַּם: the table indexes each such verb under the
  roots its pointed lemma allows, and a qal's hollow letter is the one its own forms spell,
  so Job's שׁוּר "behold" never gets שָׁר "sang". Strong's שום is looked up as שים. Render
  time only, with no annotator rename: measured over the library's 114,291 verb tokens,
  coverage goes from 83.8% to 86.5% and "no candidate" from 14,768 to 11,694, with nothing
  new refused. The card's stored root waits for the grammar/8 re-read.
- The connector hands a Torah portion's lines to a host (targum-internal#527).
  `open_library_text` read a portion's sentences from `read/<folder>/`, but a portion's
  build is in `read/<folder>/print/`, beside its readers, as `ship-parasha.sh` leaves it.
  So parasha-bereshit came back with no `lines` and no `how_to_read`, and Claude fetched
  the page instead. It now reads them from `print/`. The connector eval has a portion
  scenario. Daily cycles are not library rows and never came through this tool.
- A Tanakh word's card says what it means in a word or two, from STEP Bible's brief
  lexicon, where it read Strong's King James thickets, typos included ("by
  extenssion"; targum-internal#510, David 2026-10-24, licence and spec by ling-he).
  בָּרָא is "to create", רוּחַ "spirit", עֶבֶד "servant; slave". Only the Gloss column of
  TBESH is read (Tyndale House, CC BY 4.0); its Meaning column is Online Bible's and is
  never read, stored or shipped, and a test fails if any reaches the table. The file is
  fetched at a pinned commit by `targum models fetch scripture`, which `deploy.sh` now
  runs before the rebuild, and never vendored. One gloss per Strong's number, the letter
  the Tanakh uses most, so every עָשָׂה is "to make" and none "to press". A name never
  stands for the word: דֶּרֶךְ is "way", not "Way", סוּס "horse", not "Horse (Gate)",
  and צָבָא "army", not "Hosts". A deploy that cannot reach STEP Bible warns and goes on.
  `annotate/tbesh_changes.tsv` is both the change note the licence asks for and the hand
  fixes (רע "bad", כֵּן "so", פֶּה "mouth", טוֹב "good"). Where TBESH has nothing, Strong's stays. Reader pages whose
  meanings show one, and the How page, say "Meanings from STEP Bible · CC BY 4.0 ·
  shortened by targum", linked. No annotator rename and no spend; parasha and daily need
  a re-cut after the deploy.
- The signed-out Library stands by language and kind (targum-internal#519). It was one
  list of 1,315 texts in five languages under a line about Hebrew, about 237,000px tall
  at 1440, with the waitlist under all of it. Now Hebrew comes first, then each other
  language by its size, each headed with its count, and inside each the signed-in
  Library's kinds, six texts apiece with "All N →" to a page of that kind
  (`/library/k/<language>/<kind>`, noindex for now). Under the lede, "Free to read once
  you're in." and Join the waitlist. It wears the front door's bar, ground, cards and
  face (David, 2026-10-24) and carries no script and no reader stylesheet: 806 kB became
  201 kB (84 kB gzipped) in English. The text and legal pages speak in the chrome's face
  too, not the platform's (#477, polish 5), and a Hebrew word inside a Latin byline says
  it is Hebrew (#477, polish 10). A noindex no longer rides on to the next page of a
  kept-alive connection. A language the visitor pressed (`?lang=ru`) goes on every link
  the page draws, and a kind of videos counts videos.
- The public bar keeps Sign in on a phone (targum-internal#528). Under 30rem it used to
  drop it, so a reader coming back with an account had no way in from the top of the
  landing, the olim's page, the signed-out Library or a kind page: the foot's Sign in
  was 8,100px down on the landing and about 26,000px on the Library. It stays now, on
  the bar's one line beside Join the waitlist at 320 and 390 in English and Russian,
  44px across and up under touch, carrying a pressed `?lang=`. To make room the phone
  bar tightens its gaps and shows only the language you can press; under 23.25rem the
  language waits in the foot, as it did under 22.5rem.
- A word on the longest aliyah answers its first tap about a quarter of a second sooner
  on a phone (targum-internal#503). Phone profile with recordings, across builder's and
  qa's runs: Ki Tavo's sixth 1.77 s → 1.44–1.53 s, Bereshit's first 1.39 s →
  1.19–1.22 s. What a tap does not need left `reader.js` for `reader-rest.js`, after the
  faces: the lenses and the case lens, export and the Anki deck, shnayim mikra, the
  bar's panels and the keys card, full screen, the keyboard and keeping a phrase (70.5 →
  57.6 kB gzipped). The closures for where to go next and the unpaid chapter joined
  `reader-after.js`. The conjugation tables and a text's lemma renames ride in the block
  after `reader.js`; the card draws its fold from the first tap and fills it when they
  come. The page is laid out once while it is set up, not three times. The rest joins
  about half a second after the first tap could be answered, and a press of the bar
  before then does nothing, and a shnayim mikra walk in progress is laid out as it
  arrives. The parasha and daily pages need a re-cut to carry it. design.md §12, "What a
  first tap does not need waits after the faces".
- The connector's results say what the model must follow beside the links they carry
  (targum-internal#527). Live on 2026-10-23 Claude put links mid-sentence and read
  Genesis from memory, and ChatGPT wrote "Targum", hid links behind titles and gave a
  /build link with no cost. Every tool result over `/mcp` now ends with a short note in
  a second block: write targum in lowercase, and where there are links, each on a line
  of its own and the links last; a link the reader confirms on (a build, set,
  subscription or reading aloud) goes with its credits, 0 included. `open_library_text`
  hands over a text's lines, eight at a time from `from_line`, where it opens now, and
  read-with-me asks the host to open the text on targum and read from it, never from
  memory. The connector eval checks all four. Nothing costs more and nothing spends
  sooner.
- design.md §12 records the connector handing a host a text's lines (David, 2026-10-23;
  targum-internal#527): eight at a time, so a host reads targum's text and not its
  memory; a reader's own copy only where they shared their record, the shared shelf and
  the portions kept for everybody for anyone; beside `sentences_with`; spends nothing.
- The other languages' polish left from #476 (targum-internal#523). A desk page's column
  stays centred: the room kept for the AI Assistant's pill went on the end edge only, so
  the column slid 25px off centre in English and 6px off the edge in Russian; now both
  edges keep it once the window has room. The foot tells somebody learning Italian,
  French, Russian, Yiddish or Aramaic "Learn languages from anything." instead of to
  learn Hebrew; Hebrew keeps its own line. The arrival's level step says why Continue is
  asleep ("Choose a level to continue."), tied to it with `aria-describedby`. On a phone
  the Russian word card's «пропустить» keeps its whole word instead of running past the
  sheet's edge. A text page says its place in the page's language («Писания · Рут»).
- The Library draws its first card under a second and a half on a phone
  (targum-internal#484). On qa-claude's profile (150 ms, 1.6 Mbps, 4x CPU, cold) it was
  about 2.1 s in English and 2.2 s in Russian, and its shelf was asked only once the whole
  page had arrived. `library-early.js` now asks for the shelf, `/readers`, `/jobs` and
  `/portions` from the page's head. A row's blurbs are a file per page language
  (`catalogue-he-en`, `catalogue-he-ru`), so an English page no longer takes the Russian
  ones. The catalogue's order, what a Build press sends (`catalogue-he-build`; a press
  that comes first waits for it) and the English blurbs a Russian page searches arrive
  after the first card. A desk page sent whole (a first visit) keeps its faces, about 67 kB
  gzipped, in an inert `<template>`, and `warm.js` puts them on at `load`, or on the
  Library once the shelf is drawn; until then the page wears the platform's face. Every
  desk page paints sooner with it (first paint about 0.7 s to 0.4 s), and Your targums
  goes from about 1.45 s to 1.1–1.2 s. `scripts/measure_pages.py` is the
  profile as a script: it starts a keyless hosted-style serve on a scratch copy and
  measures every main page, with no spend.
- Russian names a language in its case mid-sentence (David, 2026-10-23;
  targum-internal#524): «На иврите пока ничего нет.», not «На языке «Иврит» пока ничего
  нет.». A translation asks for a form on the same blank, `{language:in}` («на иврите»),
  `{language:adv}` («по-русски») or `{language:nom}` («иврит»), and `language-in.*`,
  `language-adv.*` and `language-nom.*` hold the forms for the eleven languages targum
  names; a language with none is quoted as before. 37 Russian sentences changed, on the
  server, the templates and the scripts alike. English is unchanged.
- A text page credits the translation it shows (targum-internal#521). In Russian it set
  Russian lines beside the Hebrew and credited the English (Metsudah, "Official English")
  under an English "Translation", and its JSON-LD said `inLanguage: en`. The credit and
  the JSON-LD now follow the lines: a published rendering when the lines are copied from
  one (a sample line's new `from` names it, with its licence linked), and otherwise the
  English the lines were translated from, with «Эти строки мы перевели с английского.»
  An English page credits only its English: Onkelos, Rashi and the Russian Torah are not
  on it. A row with a bought translation and no rendering says "We translated this
  text." A text in Russian shows its English opening on a Russian page, not a model's
  Russian of its own English original. The heading is keyed («Перевод» / «Переводы»).
- `test_a_refused_answer_is_not_kept_for_the_page` no longer fails on about a quarter of
  CI's browser jobs (targum-internal#526). The page was right: `building.js` asks
  `/account/me` as it runs and `sync.js` only at DOMContentLoaded, they share the question
  while it is out, and a refusal is forgotten once it is back. On a slow runner the 502
  came back before the rest of the page had run, so the later scripts asked again, as
  they should. The test now holds the first answer until the page has loaded.
- The Russian interface after ling-ru's read-through of the whole catalogue
  (targum-internal#476): 93 strings. A language name no longer sits capitalised
  mid-sentence («На языке «Иврит» пока ничего нет.», not «На языке Иврит…»); counts that
  broke after 1–4 or 21–24 say the number after a colon or use «ч»; «Играть» became
  «Включить»; Continue is a block («в блоке «Продолжить»»); a queued text says «В очереди
  перед ним {n} текст» as the other queue lines do; «Экспериментальный» became «Пробный»,
  which fits the badge; and plan, prompts, waitlist and the AI assistant have one word
  each. English is unchanged.
- Your Progress no longer scrolls sideways on a phone (targum-internal#522, the last
  blocker on #471). Under 40rem the time figures wrap instead of holding three 91px
  columns, so "9 ч 28 мин" no longer runs into the next figure: words read take the whole
  width and the times sit beside or under each other. On an Aramaic page in Russian the
  bar's long badge pushed the account 25px off the edge; the badge now ends in an
  ellipsis instead. "Learned on targum" is the ledger's quiet last line rather than text
  on the desk ground under it, and when the story fails to load What next's two halves
  each say so instead of standing empty. A browser test loads Progress in Russian at 390
  and 320 for Hebrew, Aramaic and Yiddish and holds the page to its width with no figure
  overlapping another.
- CI no longer installs ffmpeg from the apt mirror, which still failed several times a
  day after the timeouts and retries below (run 39907694995 on master, 02a6c102). It
  takes BtbN's static 8.1 build of `ffmpeg` and `ffprobe` from GitHub, checks it against
  the release's checksums and keeps it in the Actions cache, keyed on the version and the
  runner, so a run with the cache warm fetches nothing. apt is the fallback only, for
  when the download fails or BtbN drops the 8.1 branch.
- The signed-out Library in Russian draws its rows in Russian (targum-internal#520). Each
  row's name and blurb come from the catalogue's `named`/`blurbs`, the same fields the
  text page reads, and a book's place takes the Russian book names («Писания · Рут» for
  "Ketuvim · Ruth"). Rows with no Russian yet (162 of 1,306) show the English, marked
  `lang="en"`. Nothing new is fetched or stored; the English page is byte-for-byte as it
  was, and the Russian one grows by its Cyrillic, about 20 KB gzipped.
- The chat's last loose ends after #884 (targum-internal#472). The labels over a recast,
  "you said" and "corrected", came from the stylesheet in English. They are catalogue
  keys now (`chat.recast.*`), put on the pair as `data-said`, so Russian says them in
  Russian. The box's placeholder is shorter ("Hebrew or English", «Иврит или русский»), so
  it fits a phone's one-row field. Hear and the quote card's source link and More options
  are in `test_brand.py`'s 44px registry, which keeps their reach from drifting.
- A shared link to /about shows the picture and says what the page is (targum-internal#518).
  It was the one page in the sitemap with no public head: no description, no `og:` tags,
  no `twitter:card`. It now includes `_public_head.html.j2` like the others, keeps its one
  address for every language, and a test holds the tags in English and Russian.
- Sign in reads again on the four legal pages (targum-internal#516). The documents' link
  rule in `public.css` was more specific than the corner's call to action and painted it
  ink on its own ink fill, about 1.1:1; it now reaches the document's links only, and a
  browser test holds the button to paper on ink at weight 600 on all four pages.
- Every Hebrew run on the front door and /aliyah says it is Hebrew (targum-internal#517).
  None of the 68 carried `lang`, so a screen reader read them in the page's English or
  Russian voice. The templates, the shared band and what `landing.js` draws (the word
  card, the film's lines and caption, the Genesis verses, with Onkelos as `arc`) now
  carry `lang` and `dir`. A brand test reads the rendered pages for Hebrew with no
  language around it, and a browser test presses every word and walks the Torah demo.
- A host that trickles bytes can no longer hold a build (targum-internal#511). The fetch
  door's 30-second timeout is, on a streamed response, a floor of one byte a second rather
  than a cap: a host sending a byte every half second held a 2-second read for fifty
  seconds. Every fetch through `ingest.url` (pages, openings and downloads, direct or
  through the proxy) now has a deadline from first knock to last byte, redirects
  included: 90 seconds for a page or an opening, 30 minutes for a download. Past it the
  door says it couldn't open the page, as it does for a timeout, and a half-written
  download is removed.
- Subscriptions' last three loose ends after #883 and #890 (targum-internal#475). An
  unsubscribed subscription with nothing listed says "You're unsubscribed, so nothing new
  comes here." instead of promising new ones. A Resume the door refuses with 409 (a
  channel or podcast unsubscribed meanwhile in another tab) goes to the confirm page the
  door names, on the subscription's page and on the tab's row, instead of "We couldn't do
  that". And the Library's News says Subscribed on a topic you follow already, going to
  its own page rather than the confirm page again.
- Database copies on the box are `0600 targum` rather than `0644` (targum-internal#514).
  The copy `deploy.sh` takes before an install runs under `UMask=0077`, and so does the
  nightly `targum-backup.service`; the two copies `deploy/ROLLBACK.md` has you take by hand
  are chmodded straight after. Every restore step reads a copy as root, so nothing that
  reads them changes. Copies already on the box keep their old mode until chmodded once.
- "Met in" from a Torah book opens the portion at the verse, with the word marked
  (targum-internal#506). A Torah book is read as its portions, and its own page forwarded
  by chapter alone, so the link landed on the chapter's first verse with nothing marked.
  The link now names the verse (`/torah/Genesis.12.5?met=…`), read off the book's
  `segments.json`, and the reader marks the word in the row that answers to `#12:5` as
  well as in the row named by its sentence. Without the portions built, the book opens as
  any text does.
- Root no longer writes inside targum's uv tools (targum-internal#513). `deploy.sh` and
  `rollback.sh` gave the targum tool back with a root `chown -R` before each install; it is
  now a repair of only what is not targum's, by `find . ! -user targum -execdir chown -h`
  from inside the tool, so it never follows a symlink the service could have put there.
  The tool is entered with `cd -P` and its real path checked first, and the deploy or
  rollback stops if a symlinked directory above it leads anywhere else; INCIDENT.md's hand
  repair does the same. The install runs from `/` rather than root's closed home. The install itself, and
  `provision.sh`'s yt-dlp install, run under `runuser -u targum --`, and provision's plugin
  check runs the tool's python as targum, where it used to run it as root and leave a
  root-owned `__pycache__` that stops the nightly upgrade, as it did for 18 hours on
  2026-10-22. Pinned by `tests/test_deploy_backup.py`. Reaches the box with the next deploy
  or rollback; provision.sh only on its next run.
- The ship scripts no longer write as root inside the service's own folders
  (targum-internal#515). `ship-parasha`, `ship-daily`, `ship-weekly`, `ship-shared` and
  `ship-audio` receive with `--rsync-path="runuser -u targum -- rsync"`, run their remote
  `mkdir`, `mv`, `rm` and `install -d` as targum, and drop the root `chown -R` after, as
  `deploy.sh` does for the covers since targum#889: a symlink the service planted, or a
  symlinked parent, can no longer lead a root write or chown out of `/var/lib/targum`.
  The index files and the weekly's folders go by rsync rather than scp, which cannot run
  its far end as anyone else. Writing `/etc/targum/targum.env`, the catalogue and the
  restart stay root. The output and the checks are unchanged. Pinned by
  `tests/test_ship_as_targum.py`.
- A failed nightly yt-dlp upgrade mails `TARGUM_ALERT_TO` (targum-internal#513). The
  cron's `MAILTO=root` reached nobody, and on 2026-10-22 an upgrade that stopped halfway
  left YouTube, Instagram, TikTok and Facebook imports off for about 18 hours. The line
  in `/etc/cron.d/targum-ytdlp` now runs `targum ytdlp-stopped` when the install fails.
- `deploy/ROLLBACK.md` and `deploy/INCIDENT.md` after their first drill (2026-10-22,
  targum-internal#482): both say when they were first run; `rollback.sh` is the first way
  back for a kept build and needs `--keep-catalogue` or `--catalogue` with no terminal;
  and INCIDENT.md says what a `warn yt-dlp` in preflight means, where the nightly
  upgrade's log is, and how to give root-owned files back to `targum` and rerun it.
- CI's ffmpeg install gives up on a slow mirror in eighteen minutes rather than eighty. It
  held the job for 30-80 minutes four times on 2026-10-22. The mirror crawls rather than
  stalls, so the first cut (four minutes, one retry) only killed downloads in progress:
  the install now skips ffmpeg's recommends (227 MB nothing uses) and has three attempts
  of five minutes, each resuming what the last one fetched. Within an attempt apt drops a
  connection silent for thirty seconds and retries it, up to three times.
- The chat pill's finish (targum-internal#472): design's eleven blockers, five of its six
  polish items and ling-en's fourteen lines. A door to a text reads on its fill (it was the
  accent's brown on teal, about 1:1) and says "Open {title}" in the title's own language,
  from titles the server now sends beside each answer (`doors`), never the folder; with no
  title it says "Open the text". Pressed open, the drawer is modal: `aria-modal`, and the
  page behind the scrim is `inert`, so Tab stays inside. Signed out, the drawer says "Sign
  in to talk to targum." with Sign in, where it was a blank sheet. With no connection the
  band is one row at the top of the frame. A corrected recast has a visible "Why?" press.
  A turn says "We're writing an answer…" from the moment it is sent. The box's placeholder
  stays on one line. Hear and the quote card's two links reach 44px under a thumb.
  Continue's title carries its language. Offline, the pill is greyed by its colours, so its
  reason keeps full ink, and is said once. Try again stands on its sentence's line; a
  conversation opens at its newest turn; the chips step aside while Chats is open; the
  reset date never breaks. The drawer opens the conversation you were in when it was seen
  in the last hour (David, 2026-10-22; design.md §13). Copy: Chats; errors say what to do
  next; Select, and the list is under Words in Your targums; "You've reached today's chat
  limit"; "audio and chat"; "of audio or video"; "Waiting behind {n} other texts".
- Subscriptions and news topics at the finish bar (targum-internal#475): design's B2–B7,
  B9–B11, polish 1–5 and ling-en's eighteen lines (B8 and B1 are targum#883). While the
  list is on its way the tab and a subscription's page say so, and past 3 s that it is
  slow, with Try again. The Library's News lists the eight topics as rows, each with
  Subscribe going to the confirm page, and an empty News chip says "You don't follow a
  news topic yet." with the way there (David, 2026-10-22). A topic is named by the
  catalogue in the page's language ("Sport", not "sport"); a channel's or an outlet's name
  is marked Hebrew only when it is written in Hebrew letters; a Hebrew name or title inside
  a sentence is a run of its own. A cap smaller than one new one says "less than one new
  one" in clay and never rounds up to one. The tab is a list, not a one-row table; the
  confirm page's mosaic fills its tile; the chips' counts are full ink. No connection is
  said once, by the band; a free reader meets "Payments open soon" and See plans with no
  greyed presses; an article with no picture takes no tile on a phone; what a press did
  is said under the head; a source that didn't answer offers Try again. The waiting rows
  are rows with a hairline between, not cards, since the tab's card holds them.
- A scene voicing request has a wall-clock deadline (`scripts/voice_scenes.py`). urllib's
  `timeout=` bounds each socket read on its own, so an answer that trickles never trips
  it. Each request now runs in a worker thread that is
  given 90 s in all (`--deadline`); past it the socket is shut, the request is reported
  to `say`'s `on_cutoff` as possibly billed, and the turn is retried after 10 s and 20 s,
  failing with a `CutOff` (a `TimeoutError`) on the third. Tested against a fake model
  on 127.0.0.1 that trickles a byte every 50 ms. The Hebrew B1 re-voicing that stalled
  on 2026-10-26 was not this: `pmset -g log` shows the laptop, on battery, going to
  sleep a minute into the run, and nothing in a sleeping process can time out.
- A speech answer with no audio in it no longer kills the shelf run (targum-internal#566).
  The whole-shelf re-voice died on 2026-10-29 at turn 9 of 218-after-the-accident with
  `KeyError: 'parts'`: Vertex sent a candidate with no content parts. `say` now reads
  the answer's `finishReason`, flagged `safetyRatings` and `promptFeedback`, raises
  `Refused` with them, and asks once more first, since an empty generation can be
  transient. In `voice_shelf.py` a refused turn marks its scene `failed` with that
  reason and the run goes on to the next scene; every such answer, audio taken out, is
  appended to `refusals.jsonl` beside `progress.json` with its scene, turn and line.
- A reader opened while it was being written is no longer served blank until restart
  (targum-internal#651). A navigation that read the page mid-write got an empty body,
  then stat'd the finished file and kept the blank page under its name. `served_page`
  now keys its cache on a digest of the bytes it was handed and never keeps an empty
  one, and `render.builder._write` writes through `paths.write_atomic`, so a page is
  replaced in one step and a server reading it sees the old page or the new, never a
  torn one.
- A deploy no longer stops at `finds_language: unbound variable` (targum-internal#629).
  The per-language finds loop sits in deploy.sh's unquoted remote heredoc, so the laptop
  expanded `$finds_language` under `set -u` after the keys and covers had gone and before
  the backup and the install. It is written `\$finds_language` now, and
  `test_deploy_heredoc` refuses any name the remote script sets that the laptop would expand.
- A text kept on its own is no longer lost to the page opened before it
  (targum-internal#663). Each page locks its own edits to the offline index, but the next
  text opened, or another tab, writes the same index, and `trim` wrote the index back
  every time even when it let nothing go, so an index read before another page's save
  landed could take that save away again. `trim` writes nothing now when it lets nothing
  go. `test_the_last_five_texts_opened_are_kept_on_their_own` waits until each save is
  in the cache's index, not just in the page's memory, before it opens the next text,
  and waits for the five texts it expects rather than for any five.

### Added
- An article imported from now on keeps its pictures, their captions and its dateline
  (David, 2026-11-04; design.md §12, "A text keeps the shape its edition gives it"). A
  `<figure>` with an image and a caption, outside the page's chrome and wider than an
  icon, becomes a caption line before the paragraph that follows it on the page, read
  and translated like any other line; its picture is fetched once when the text is built
  and kept beside the reader as webp (`figures/`), and the page carries it inside itself
  over its caption, never fetching it. A date alone under the headline is a dateline. The
  site's name after a dash is no longer part of the title. The ingester keeps its name
  on purpose, so an article already on a shelf read again keeps its stored text and buys
  nothing: only new imports have captions. A shelf copy of a find leaves the pictures
  behind, since a picture's licence is its own.
- The waitlist and a new account say which link brought somebody, so the Duolingo
  test's channel is counted without any pixel (targum-internal#676, step 4). A page opened
  with `?from=<tag>`, or `utm_source` and `utm_campaign` (`meta.after-duolingo`), says
  the tag in its forms' existing `from` field in place of its own page, on `/` and
  `/aliyah`, and through a try. `joined_from` keeps a bare tag of `[a-z0-9._-]`, at most
  32, beside the pages it knew; anything else is still unknown. The open door's signup
  keeps it on the new account, and somebody let in from the waitlist keeps their row's
  (`person.came_from`, accounts schema 63, one added column). The back office counts
  accounts by it under the waitlist's "Joined from". The privacy notice's clause 3.10
  says so, in a sentence David approved on 13 November; the notice is dated 12 November
  2026. No spend, no new strings.
- Your Progress's What next draws a bar for each shown topic (targum-internal#608;
  design.md §12, "Topics in What next are weighed by how common a word is"): the exact
  share of the topic's words in the yardsticks' top 20,000 that you know, the commoner
  words counting for more, behind both floors (60 lemmas a topic, 100 known words a
  reader, with a line saying what to do under it). A bar opens the topic's commonest
  words to learn next with the meanings the glossary already holds. `/account/story`
  sends `topics` from `topics.load_shown` and the yardstick snapshots; nothing where no
  lexicon is installed, and Hebrew only. No spend.
- Open signup behind a switch, off by default (targum-internal#485). With
  `TARGUM_OPEN_SIGNUP=1` a stranger who was never let in may open an account by the
  mailed link or Google, and the safety moves from the guest list to limits: a throwaway
  domain (the vendored list the back office flags with) is refused, and new accounts are
  counted per visitor (3 an hour, under a digest of their address), per mail domain (20)
  and for everybody (60), on the `asked` table the sign-in links use. An address that
  already has an account is not counted. Once the link is pressed, the address goes on the
  guest list, so shutting the door again locks nobody out. Spend is unchanged: every build
  still goes through `Library.claim` and its box ceiling. The beta stays invitation-only
  (David, 2026-11-03), and the switch stays off. New strings `serve.signup.throwaway` and
  `serve.signup.too-many` (en; ru drafted for David's read). No spend.
  Reworked after qa-claude's check so nobody can spend what real readers need: the
  visitor is counted when a link is asked for, the mail domain only when it is pressed
  (or Google vouches), by registrable domain so made-up subdomains are one, and never at
  the big consumer providers (`backoffice.WEBMAIL`). Everybody together (60) is an alarm
  to the log and `TARGUM_ALERT_TO`, once an hour, and refuses nobody. The switch needs
  `TARGUM_PLANS=1`, or it stays shut and the start-up log says why. `uninvite` now bars
  the inbox at the open door until an invitation lifts it (a `barred` table, schema 62),
  another Gmail spelling of a proved inbox (dots, `+tag`, googlemail) is mailed that
  account's link at its own address, and the throwaway check reads full-width spellings
  (NFKC). Google's door never folds: it opens exactly the address Google proved, since
  `john+other@` may be another person's mailbox. `WEBMAIL` covers the free providers
  readers use (Russian ones included), and `registrable` keeps shared suffixes such as
  `eu.org`, `nhs.uk` and the Canadian provinces apart.
- `scripts/merge_topics.py` merges the Hebrew topic runs into one `topics/1` lexicon
  (targum-internal#606): the full run's agreed rows, ling-he's decisions on its top 5,000,
  the card's rule below them (the shared topic, otherwise `general`), and an incremental
  run's agreed rows, with that run's disagreements filed `general` for now and listed for
  ling-he. Each decision is written into its run's review.tsv after a backup copy, and a
  person's decision there outranks the decisions file and the rule on every later merge.
  It writes `~/.targum/topics.json` only when every measurable yardstick holds 95% of its
  top 5,000, and `topics.candidate.json` otherwise. `scripts/tag_topics.py --only` tags
  the lemmas a gap list names (only those the tables count), `--screen-also` names more
  function words, the run's lexicon is written after every batch, and a re-run keeps
  review.tsv's decisions. Laptop-only research tools; no spend, nothing deployed.
- The topics lexicon can ship with a deploy, the way the verb readings do
  (targum-internal#607). `deploy.sh` copies `~/.targum/topics.json` (or `TARGUM_TOPICS`)
  into `src/targum/topics.json` before the wheel is built. `pyproject.toml` packs it,
  `.gitignore` keeps it out of git, and with no file there the deploy removes any copy
  an earlier deploy left behind. `topics.where` reads the named file, then the laptop's,
  then the wheel's. With none, no topic is drawn, as before. `targum topics check` runs
  on the box after the deploy. It says what share of each modern yardstick's 5,000
  commonest content lemmas the lexicon holds, leaving out the ones a tagging run screens
  out, and warns with the missing lemmas under 95%. That is how an annotator rename that
  respells lemmas shows. Nothing ships until #606 writes `topics.json`: no lexicon is in
  this change. No new strings.
- The scene checker catches the last seven of ling-he's 2026-10-29 pointing rows that it
  let through (targum-internal#563), so it now finds all 63 by the strict measure, the
  exact word in the cell. `checks.py` gains three closed lists: an article the English
  decides (לַקָּפֶה beside "for coffee", לְצָפוֹן beside "north"), a floor named by a
  cardinal with the article on it (בַּקּוֹמָה שֵׁשׁ), and an absolute before the word
  that makes it a construct (יָפֶה נוֹף); and three homographs (דָּבַר, חָסַר beside
  "missing", ג'וֹנְיוֹר). For the menaked's artefacts in ling-he's B1 review of 2026-10-26
  (targum-internal#531) it adds a rule for two reduced vowels in a row (וְנְ, עֲזְ, לְהֲ)
  and `KNOWN`, her table of names, loanwords and no-words (אִיתַי beside "Itai", הֶרְצְל,
  סַבַּבָּה, קַיָּאק): 91 of that review's 92 words are now caught, against 13 before.
  Over the corpus of record the whole change finds one line the audits did not list. No
  existing rule changed, and no Hebrew does: every new entry reports a word and none is
  turned by `spelling.repair`.
- How hard a word is found at each level, pooled across readers (targum-internal#586;
  design.md §12, "How hard a word is, counted across readers"). `targum tables pool`
  counts, per dictionary form and rung, the readers who met it in a finished section,
  its lookups, the readers who marked it known and the times it was passed over (in a
  section marked finished, neither looked up there nor marked known), into the corpus
  ledger's new `difficulty` table. The rung is the reader's at the time, replayed from
  when their known words became known. No reader, document or text is in any row; the
  operator's accounts, admins, test accounts, leavers and anybody with the record off
  are never read; only public texts whose licence lets them leave count, never a
  reader's home or a private import such as a course book. Every count hangs off the
  record of use, so a reader who erases it is out the next night, and each night's pool
  replaces and deletes the last. A cell under ten readers (`tables.difficulty.FLOOR`) is
  written and reads as absent, and the one reader, `difficulty.cell`, answers shares and
  never a count of readers. The privacy notice's clause 3.7 gains the sentence David
  approved on 2026-10-30, with the floor at ten, and the notice's date moves to 8
  November 2026. The nightly unit, `targum-difficulty.timer` at 03:15 UTC, reads the
  notice from the running service first and refuses, deleting any pool, unless it
  carries that sentence. Push and import never carry the table. Nothing on a page reads
  it yet.
- A lesson of a course book builds as a reader beside the book's own translation, line
  for line, with nothing bought (targum-internal#652, under #628; draft, waiting on two
  design.md §12 entries). `course:it:<book>:<n>` and `course:en:<book>:<n>` read one
  lesson of a course extract (the book's lessons as numbered lines in both languages,
  with their notes, read off the scan beforehand) and come out as a heading and one verse
  block per numbered line, refs `L<n>:<k>`. The ingester is `course/1`, which joins the
  declared pairings in `align/parallel.py`, so `--translation course:en:… --no-machine`
  pairs by number and refuses a mismatch. The `(1)` markers leave the text, so they are
  never glossed or voiced, and each note goes onto the English line it is keyed to as a
  translator's footnote. An `(N.k)` marker carries the revision lesson's section `k`, and a
  revision lesson's sections stand on its heading. The pronunciation, the exercises and
  their key stay in the extract and out of the reader. `course:` is a private fetcher: no
  link, chat or request can name it (`kinds.PRIVATE`, `fetch.addressable`), and it is not
  listed among the sources we read. The extracts are read from `TARGUM_COURSES` or
  `~/.targum/courses`, never `/etc`. Every fixture line is invented. No new strings.
  A course is private by what it is, not only by where it was built: `course` is the
  first entry on `kinds.PRIVATE` (targum-internal#653), as a scheme and as an ingester
  family, so master's one guard (`kinds.private_source`) keeps it out of the corpus ledger
  from the library's own folder, `./targum-out` or a reader's home (no `texts` row, no
  stage row, no rendering, no pair), out of `tables.public_text` and the readers' pool. A
  test builds a `course:he:` lesson whose vocalize stage puts a row and finds the ledger
  byte-identical, and the same build writes that row with `Build.run`'s withhold removed. A lesson's line stands in the margin with its number and the
  row answers to `#<n>:<k>`, since `verse_address` reads `L<n>:<k>`; every verse ref
  reads as it did.
- The nightly open-web search leans toward the topics readers ask for and the pool lacks
  (David, 2026-11-05; targum-internal#622; design.md §12, "The night's search leans
  toward the topics readers ask for"). Each Filter press on Home's one card adds one to a
  cell of the month, language, medium, topic and rung (`chip_press`, store schema 61),
  with no reader, account, day or text. A retry is not a press. Each night the topics
  pressed for reading, where the pool holds fewer than twelve finds for that rung, are
  weighed by presses over what is held, and up to ten of them are searched first. The
  rest keep their rotation, and the night's dollar and the month's pacing are unchanged.
  Behind a new flag, `TARGUM_CHIP_COUNTS`, off by default, until the privacy notice names
  the count. No new strings.
- Hebrew Wikipedia and Wikivoyage join the nightly open-web finds through the MediaWiki
  API (David, 2026-11-05; targum-internal#622; design.md §12, "Hebrew Wikipedia and
  Wikivoyage come back through their own API"). Before the night's search, the forty
  chips' Hebrew phrases are searched on he.wikipedia.org, and the six travel-shaped ones
  on he.wikivoyage.org, for free and with no key, and each page is read as plain text
  through the API under a User-Agent naming targum and hello@targum.page. At most five
  pages a wiki a night, counted with what the search reads there; robots.txt, the host
  and word screens and the sixty days hold. Every row carries CC BY-SA 4.0, its deed, the
  page's address and "Wikipedia contributors" or "Wikivoyage contributors", and a copy
  that joins the library says targum changed it. No adult-or-graphic model check. Behind
  a new flag, `TARGUM_FINDS_WIKI`, off by default. No new strings.
- The aim inside the band moves with what a reader finishes (targum-internal#615;
  design.md §12, "The aim moves with what you finish"). The chooser's 94–97% aim is
  moved two points harder (92–95%) or two points easier (96–99%), or left as it is, by
  a draw each day: Thompson sampling over what became of the texts suggested to that
  reader in the last 90 days, read from the clause 3.6 record (finished counts for the
  aim its share fell in, set aside and never finished counts against). The draw is
  seeded by the reader and the day, so Home's card, Something else, More that fit you,
  Your Progress's "Texts at your level now" and Find me something agree, and a reload
  never reshuffles. Under six known outcomes, or with the record off or erased, the aim
  stays as it is. The floor and the too-easy line never move. Nothing is stored, nothing
  is asked, and there are no new strings.
- What an edition sets apart is kept beside its words (David, 2026-11-04; design.md §12,
  "A text keeps the shape its edition gives it"). `sefaria/6` reads Torat Emet's
  small-printed citations, a commentary's bold catchwords and a translator's footnotes
  into new fields of the block (`marks`, `notes`), outside the text every stage is keyed
  to; the text and its hash are byte-identical with and without them, pinned against the
  hashes `sefaria/5` gave every fixture. A published translation carries its marks and
  notes to the line they render (`Translation.marks`, `.notes`). On the page a citation
  is smaller, in soft ink and without the page's wash, and its words are still tappable
  and counted; the translation's own "(Deut. 6,5)" is set the same way beside such a
  text; Glazer's footnotes are a raised numeral in the line and a quiet note under it;
  Rashi's catchword is bold beside the verse. `targum marks` gives texts already built
  their marks: it reads each Sefaria text again, copies the marks only where every word
  came back the same and leaves any other text exactly as it was, then renders the
  readers it touched again. Nothing is bought.
- A text keeps the shape its edition gives it (David, 2026-11-04; design.md §12). A
  chapter whose heading is the work's name and a numeral is drawn as the work once and
  "פרק ב׳" under it, with "Chapter 2" ("Глава 2") beside it; the heading's own words are
  not drawn and still count. Halakha and verse numbers are Hebrew letters (א׳ … ט״ו ט״ז)
  on a text in Hebrew letters, in the reading face, still answering to `#2:1`. A verse
  that ends an open parasha (פ) leaves a paragraph's space and a hairline after it, a
  closed one (ס) less, and the (פ)/(ס) are set small and soft. Psalms, Proverbs and Job
  break each verse after the word that carries the etnachta, the second line set in.
  Sentences of one paragraph sit closer than the paragraphs. All of it is markup around
  the text: no character of any line changes, so no word, card or count moves, and
  nothing is fetched or bought. A reader rebuild brings it to texts already built.
- The open web is searched each night on the forty topics (targum-internal#622; David,
  2026-11-03; design.md §12). `targum finds web`, on its own timer at 00:10 UTC, runs one
  Anthropic web search for each topic chip's fixed Hebrew phrase (Claude Haiku 4.5 and
  the basic search tool, one search a call, the query and nothing else), reads each page
  direct where robots.txt allows (never through the proxy, at most five from one host a
  night), screens and scores it by the hourly round's rules and pools it as a `web` find
  with its outlet, the day the page states and its chip, keeping counts and never text.
  At most $1 a night, counted from the API's own usage and stopped before the next call
  could cross it, and paced inside `TARGUM_FINDS_BUDGET_USD` with $10 of the month kept
  for the other sources (about 65¢ a night at the default $30). A night starts where the
  last stopped, skips a query a live look bought lately, and stops itself after 45
  minutes. A web find whose host is not news, social, video or podcasts now counts under
  a `web` register of its own instead of not at all. Off unless `TARGUM_FINDS_WEB` is set.
- Podcast finds sample up to 30 episodes a night and 600 a month, up from 10 and 300
  (David, 2026-11-03; design.md §12). At about 1.2¢ a two-minute whisper sample that is
  at most 36¢ a night and $7.20 a month, still inside `TARGUM_FINDS_BUDGET_USD` with the
  other sources. A transcript is still read first, for nothing.
- Attribution-only free use joins the library too (David, 2026-11-02; design.md §12).
  "free use, attribution required", as `sources.json` records it for the Government of
  Israel and the Knesset, now clears `promote.clears` as CC BY does: a credit owed,
  derivatives allowed. Only those exact recorded terms match
  (`promote.FREE_USE_WITH_CREDIT`), never wording that merely resembles them.
- Every suggested text says where it comes from, and a find with an open licence joins
  the library (David, 2026-11-02; design.md §12). Home's pick card and each row of More
  that fit you carry a line under the facts: the outlet, and the day for a dated find
  ("Ynet · 2 Nov"; shelf texts undated, "Project Ben-Yehuda"). The outlet is always a name
  the row already holds (a find's publisher, a YouTube channel, a podcast show, the site,
  or the outlet a catalogue credit names), never a model's. It is the link: it opens the
  original in a new tab with `rel="noopener noreferrer"`, and Read stays the press. When a
  reader's build of a find finishes and its licence is CC0/PD, CC BY, CC BY-SA or their
  NonCommercial forms, read from the page's own licence tag, YouTube's licence field or the
  outlet's site-wide statement in `sources.json`, the build is copied onto the shared
  shelf, its reader rendered again from the artifacts with a credit line, and entered in
  the catalogue credited to the outlet, with its licence and where that was read. Nothing
  is bought, one copy is kept per original, and nothing written names the reader. The back
  office lists what joined and takes one down in one press. `licensing.verdict` now reads
  NoDerivatives before NonCommercial, so "CC BY-NC-ND" no longer reads as allowing
  derivatives. The store's schema is 59 (`find.licence*`, `joined`). The Russian strings
  are drafts.
- Which reading a spelling takes, per register, is counted (targum-internal#583). The
  fold and the nightly sweep now write a `readings` table wherever a vocalization sits
  beside the annotation: per unpointed spelling, the pointed form the vocalizer gave each
  occurrence (chanting marks off) and its `glossed_as`, aligned with
  `vocalize.aligned_positions`. A token that cannot be aligned, or whose pointed word
  spells something else or has no vowel, is counted as unaligned and never guessed;
  names are not counted. The sweep backfills it over today's shelf with no rename. What
  readers bring counts readings in the imports pool behind the same floor of ten readers
  (clause 3.7, "each reading given to a word as written"). Finds keep lemmas only and
  cannot feed it. `tables.readings(spelling, register)` answers reader-free and nothing
  visible reads it yet; `targum tables readings SPELLING [--register R]` prints the
  shares.
- The corrections ledger: before, after, why, stage, kind and tool for every fix
  (targum-internal#585; schema 58). The `correction` table gains `kind` (one of
  `tables.fixes.KINDS`: nikkud, gender, wording, stress, lifted, gloss, segmentation,
  other), `tool` (what made the "before") and `run`. `targum.tables.fixes.record` is the
  one door, public so the private half can call it; a failed write is logged and never
  fails a run, and the same stage, unit, before and after (from the same judge) is never
  a second row. `editor-pass` reads a `kind` column or works one out and takes `--tool`
  and `--run`; `scripts/scene_corrections.py` writes through `record` and classes the
  rows it kept before; `voice_shelf.py --hint` keeps each hint it used as the author's
  fix to the voice. `targum tables fixes --by kind --by tool` counts fixes, places and
  the mistakes that recur; `--gold` exports the author's rows and what a person accepted
  as the eval set. `targum tables push` carries the laptop's author, editor and model
  fixes to the box's account database, once; a reader's never travel. Settling a
  reader's proposal now carries its line onto the decision row.
- A paid editor's own fixes are gold (David, 2026-11-02; targum-internal#585).
  `targum tables fixes --gold` now exports the author's rows, a paid human editor's rows
  and every accepted row. A refused proposal, and the row that refused it, stay out.
- A word fixed once is said right after (targum-internal#584; spec §3, acceptances 1
  and 2). `targum tables pronunciation` writes `pronunciation.json` into the private
  tables directory (refusing a folder inside the repository): each pointed form a settled
  pronunciation fix named, and what to say about it. A `voice_shelf.py --hint`, once
  used, is the author's row, so the same pointed word in any later scene's prompt now
  carries it, beside the gender hints `dialogue.checks.pronunciation_hints` already
  gives. An ASR flag still proposed, a model's fix and a refused row never reach it. The
  dictionary also reads the pronouncer's observations past a floor (10 occurrences, 95%
  agreeing; David, 2026-11-08) where a spelling has two stresses, and a correction outranks
  them; the fold that writes those observations is not built yet. Spends nothing.
- A noun's card names its root and mishkal (David, 2026-11-02; targum-internal#593, #596;
  design.md §12). A Hebrew noun or adjective now has a Root row from targum's own lexicon
  ("כ־ת־ב · write"), a Mishkal row with the pattern's template and, for about 25 productive
  patterns, what it means ("מִקְטָל · often a place or a thing done", ling-he's reviewed
  list), and the "N words from this root met, K known" line verbs have. A loanword says
  "Borrowed, no Hebrew root". A verb's Root row gains the root's meaning. A Russian word
  shows its root with its meaning and other spellings ("ход · go · also хож, ш"), a Prefix
  row and the same family line. The lexicon's meanings are English, so the Russian
  interface leaves them off. The rows are drawn by `reader-rest.js`, so a word answers its
  first tap as fast as before. The Russian strings are drafts.
- Public finds count into the yardsticks, as counts (David, 2026-11-01; design.md §12).
  Each night `targum tables sweep --store` folds every kept find's lemma counts into
  `words` (`tables.finds`): YouTube finds into `video`, news finds into `news`, and a
  live search's web finds by their host as imports are sorted (news, social, video,
  podcasts, or not at all). Rows carry `finds:<kind>` and "counts only; text never
  stored", never an address or a word. A news item the nightly feed count already holds
  is passed over, and a find counted first is retired when the feeds catch up. The counts
  stay after a find expires. No reader's home is read, and it runs whatever
  `TARGUM_IMPORT_COUNTS` says. A web find's host no longer makes it a news host, here or
  for what readers bring.
- Show me something harder (David, 2026-11-02; design.md §12). Where home's one card
  says "We found nothing at your level today.", a ghost press beside Topic offers the
  text nearest above the reader's level: under the 90% floor, the nearest miss first, on
  the topic chosen (or the reader's own topics first), from the shelf and the finds
  already pooled, never a new look on the web. The pick says its share known and the
  usual Read or Watch; Something else walks to the next nearest miss. Read next still
  never offers a text under the floor unasked. A harder pick's suggestion events carry
  `harder` (schema 56, clause 3.6 as it stands). Behind `TARGUM_FIND_BUTTON`; the
  Russian strings are drafts.
- The root lexicons reach the page and the family count (targum-internal#593, #596; epic
  #597). Nothing on the card changes yet: its drawing waits for David's approval of the
  mock. Each Hebrew page now carries, for the words on it only, a noun's or adjective's
  root and mishkal from targum's own lexicon, the root's meaning, and whether a rootless
  word is borrowed (`extensions.shapes`). A verb keeps its own root and binyan and gets
  only the meaning, and only where the lexicon names the same root. A Russian page carries
  each content word's root morphs with their other spellings and senses, and its prefixes
  (`extensions.morphemes`). `verb_roots.denied` stays authoritative: a root denied for a
  lemma is never shown, wherever it came from (`annotate.root_card`). "N words from this
  root met, K known" now counts a Hebrew noun or adjective, and a Russian word, where the
  lexicon grades it transparent (חשבון is not counted under "think"). A root string with
  two meanings keeps the family to the asking word's (ערבות meets no ערב). The occurrences
  cache goes to version 7 and is rebuilt free; its stamp includes the lexicon files. The
  lexicons are private and never in the repository or the wheel. They are read from
  `TARGUM_ROOTS_HE` / `TARGUM_ROOTS_RU`, then `~/.targum/roots-<language>.json`, then
  `/etc/targum/roots-<language>.json`. `deploy.sh` copies the laptop's copy there when it
  has one, before the rebuild draws them into every reader.
- Podcast finds, nightly, behind a switch (targum-internal#621; design.md §12, "Podcast
  finds are scored on a transcript or two minutes", 2026-11-02). `targum finds podcasts`,
  on a new timer at 02:00 UTC, reads a reviewed list of 52 Hebrew shows
  (`finds/podcasts.json`: Kan, Galei Tzahal, Haaretz, Globes, the sports channels and
  independent shows, each with its licence and robots.txt noted) and takes each show's
  newest two episodes of the last thirty days. An SRT or VTT transcript is scored for
  nothing. Any other episode has two minutes from its middle fetched by byte range and
  heard by whisper, about 1.2¢, at most 10 a day and 300 a month inside
  `TARGUM_FINDS_BUDGET_USD`. The cap stops the sampling and the round says so. The pool
  keeps the counts and the words a minute (`find.rate`, schema 57), never the sound or
  the words. Episodes are pooled as `podcast` finds tagged with their show's chips, at a
  credit a minute; the card says Podcast and its press is Listen. A feed's transcript is
  now taken as SRT or VTT where it offers one among several, for imports too. It does
  nothing until `TARGUM_FINDS_PODCASTS=1` is in targum.env.
- A Mishkal list beside the Grammar grid on Your Progress (David, 2026-11-02; design.md
  §12). A row a noun pattern from ling-he's reviewed 25, suffixes included, shown once the
  reader has met it and in the list's fixed order: the template in ק־ט־ל, its
  transliteration and meaning, and one square, the exact share of that pattern's noun and
  adjective tokens in finished sections whose word is known. The grid's floors (a figure
  from 10 tokens, the gap from 30), the weakest row outlined, and a square opens its words.
  What next names whichever gap, binyan or mishkal, sits further under the other common
  patterns of its own kind, a tie going to the binyan: "Your biggest gap: מִקְטָל words".
  Under the grid at every width (David chose it over beside the grid from a comparison of
  the built page), in two columns of rows at a desk, each meaning on its pattern's line;
  stacked under Grammar on a phone. Feeds no level,
  ledger or headline count. A machine without `roots-he.json` draws no list. ling-he
  reviewed the 25 meanings (thirteen changed), now one source in the catalogue
  (`reader.card.mishkal.*`) with the pattern list in `annotate.mishkal`. Occurrences cache
  version 8, rebuilt free. The Russian strings are drafts.
- "from N roots" under "words known" on Your Progress (David, 2026-11-02; design.md §12;
  targum-internal#594). A second muted label on the known-words count, not a figure of
  its own: the distinct roots among the words the reader knows, each under the root the
  family line counts it under (a verb's as the page draws it, `verb_roots.denied`
  holding; a noun's or adjective's only where the root lexicon grades it transparent),
  one root string with unrelated meanings counted once a meaning. Worked out live off the
  reader's word rows (`occurrences.roots_known`, the story's `roots`), stored nowhere and
  fed into nothing: not the ledger's totals, the level, coverage or a yardstick. Hebrew
  only, and none without `roots-he.json`. The Russian label is a draft for David.
- The arrival asks a new Hebrew reader which words they know (David, 2026-11-01;
  targum-internal#613). After the level, two rounds of tappable words: round one is 18 real
  words, three from each of six frequency bands, and 4 made-up words; round two is 15
  more from the three bands around where round one's yeses ran out, and 4 more made-up
  words. Then "Thanks." and the first text, picked by the rung the estimate now stands
  nearest. Skip goes straight home. Nothing is scored or said back. The ticks are kept as
  evidence for `estimate.py` and never put on the reader's list. A tick says known and a
  word left says not known, and the made-up words ticked set this reader's guess rate,
  for the claim grid too. The account keeps the ticked words alone (`checked`, schema 55,
  privacy notice clause 3.2), because both rounds follow from them (`check.py`). The words
  are a fixed, unpointed list. The 16 made-up ones were vetted by ling-he against every
  Hebrew list on the laptop, after an earlier list let the real word מסגפת through.
  Only Hebrew has the check. David approved the nine Russian strings on 2026-11-01.
  The same day, in Hebrew, "I'm not sure, show me a page" became "I'm not sure, help me
  find my level" and leads into the check, keeping no level; other languages, which have
  no check, still show a page. Privacy notice clause 3.2 now names the check's words in
  David's wording. The Russian for the new label is a draft.
- What to read next weighs the words a text would teach (targum-internal#614, Phase 2 of
  epic #617; design.md §12, "What to read next teaches words that come back"). A text's
  learning value (`learning.py`) is its expected new words per hundred running words that
  come round twice or more in it, are common in everyday Hebrew (the conversation and news
  yardsticks) and are likely to come back: in the next texts of its collection, among the
  words the reader met before, or in its topic or theirs. Inside the band `choose.key`
  orders by fit in steps of a point from the 94–97% aim, then learning value, then
  interest (a liked topic, or the next part of a collection the reader started), then a
  find's freshness. Medium bands: text and video keep the 90% floor, audio with no text on
  screen needs 95% (nothing is audio-only yet). Catalogue texts carry topics from the topic
  lexicon, which Home, Your Progress and Something else use. No page changes. Offline on
  simulated readers (`scripts/eval_learning.py`): after eight texts read, the first pick's
  recurring new words rose from 0.49 to 0.81 per hundred with the pick landing in the band
  as often (43% to 46%) and its mean coverage within a point.
- YouTube finds, nightly, behind a switch (targum-internal#620; design.md §12, "YouTube
  finds are scored on the track somebody wrote", 2026-11-01). `targum finds youtube`, on
  a new timer at 01:00 UTC, asks YouTube's Data API for Hebrew videos with closed captions
  by the forty chips and easy Hebrew (safe search strict, the last thirty days, at most
  3,000 units a night), drops what the gate refuses off the API's own answer, then fetches
  only the Hebrew track somebody wrote for at most 120 videos a day through the
  residential proxy. Each track is screened, scored and deleted, and the video is pooled
  as a `video` find tagged with its chip, at a credit a minute. The proxy is counted at
  about 1.5 MB a run inside `TARGUM_FINDS_BUDGET_USD`. It does nothing until
  `TARGUM_FINDS_YOUTUBE=1` is in targum.env.
- Home's one card finds what fits you, behind `TARGUM_FIND_BUTTON` (David, 2026-11-01;
  targum-internal#615; design.md §12). The try-next card and the upload slab become one
  "One to try next" card, built as the approved mock v3: the pick with its share known
  ("94% known") and its facts line, Read or Watch, Something else and Topic, and Upload
  under a hairline as the page's one filled press. Something else goes from the shelf to
  the pool of finds and then to a live web search in the pick's place, step by step as
  the server reports it, with Stop, which the server now honours (`POST /find {stop}`: no
  page fetched after it, nothing offered). Topic opens the forty chips, likely ones
  first, and a chip picks again at once. "N web searches left today" shows only at two
  or fewer (`left` on every `/find` answer); credits only where a pick costs. How we
  choose names comprehensible input once. After Read on a find the reader opens by
  itself. Under the card, More that fit you: three to six library texts in the band from
  the same chooser (`/suggest {more}`), each with its share known and kind. Off, the page
  is as before. Russian strings are drafts for David.
- "Find me something" steers by forty everyday topics, and the privacy notice names its
  search (David, 2026-11-01; targum-internal#615). The chips are Sport, Football, Music,
  Cooking, the army and thirty-five more (`finds/chips.py`), the reader's likely ones
  first, with no free-text box. A chip matches a pool find by its lexicon topic where
  that topic is shown, or by having been brought in by a live look for that chip, which
  tags what it pools; otherwise the chip goes to a live look, whose query is the chip's
  fixed Hebrew phrase (waiting on ling-he's read). Caps approved as built: three looks a
  reader a day, thirty a box, one query a day, eight pages a look. Notice clauses 3.2,
  3.13, 4.2 and 5.2 now say, in David's approved words, that the topics a reader reads
  choose what is suggested and that a web search for them is sent the topics and level
  of difficulty without any identifier; 3.13 no longer says "or profiling". Word-for-word
  test. English chip labels only; the Russian drafts are with David. Still off unless
  `TARGUM_FIND_BUTTON` (and `TARGUM_FIND_LIVE` for the look) is set.
- "Find me something", behind a switch (David, 2026-11-01; targum-internal#615). Off
  unless `TARGUM_FIND_BUTTON` is set, and no page draws it yet: this is the server half.
  `POST /find` answers one pick for the reader: a find from the ready pool, in the band
  and, where the reader chose topics on the chips, about one of them; with the chips
  skipped, the topics their reading suggests (the topic lexicon over the words met in
  finished sections and the words they saved, never a claimed word, and only the shown
  topics) put a find ahead of an equal one. "Another" passes over the cards already
  shown. The card's "Read it" is the web find's own press (`/finds/<id>/open`), so the
  reader pays only the build. Where nothing in the pool fits, a live look on the web may
  run (`finds/live.py`): Anthropic's web search is sent topic words, a language and a
  level and nothing else, the pages are fetched on the box and screened, scored and
  pooled by the news round's own rules (robots.txt, the host and word screens), and the
  button chooses again. targum pays for a look inside `TARGUM_FINDS_BUDGET_USD`, three a
  reader a day (counted in memory only), thirty a box a day, and the same query not
  twice in a day. The look has a second switch, `TARGUM_FIND_LIVE`, which waits on a
  line in the privacy notice naming a search provider. English strings only; the
  Russian drafts are with David.
- `/credits` credits the word counts (David, 2026-11-01; targum-internal#580, #581). A
  "Word counts" section under the voices says the yardsticks measure how much of everyday
  conversation, classic literature or the Bible a reader understands, and that only
  counts are kept, never text. It credits OPUS OpenSubtitles with Lison and Tiedemann's
  2016 citation and a link to opensubtitles.org, "Project Ben-Yehuda volunteers" with
  benyehuda.org, and the Open Scriptures Hebrew Bible Project (CC BY 4.0) over the
  Westminster Leningrad Codex (public domain). The Russian strings are drafts. `/about`'s
  rule is unchanged.
- The chooser estimates the words a reader has not marked, and the Library counts running
  words (David, 2026-10-31; targum-internal#613, epic #617). `estimate.py` fits one number
  per reader from their marks, their steps 1–3, their look-ups, the words they met in a
  finished section and left alone, and claim-grid ticks read as part guesses, with the
  rung they named as the starting guess. An unmarked word's chance of being known is
  σ(0.8 × (theta − log frequency rank)), and a mark always wins. It is fitted again after
  a sync and kept in memory. Home's card, Something else, Your Progress's "Texts at your
  level now" and the web finds rank on the estimated share of running words
  (`Index.expected`), and every page still says the marked share. The Library's figures
  and shelves, Home's shelf rows, playlists and the conversation's shelf list count
  running words: a built text's counts are kept beside its forms in `lemmas.json`, read
  again once where an older cache has none. A stretch is now 80–90% (it was 75–90% of
  distinct forms). Measured offline in `scripts/eval_estimate.py`: AUC 0.92 held out on
  the laptop's marks, and coverage predicted within 4–5 points for simulated readers. The
  Russian strings are drafts. The cold-start check that replaces the claim grid waits on
  its screen's approval.
- A word is said by a person where one recorded it (David, 2026-10-31;
  targum-internal#610). `scripts/fetch_lingualibre.py` reads Lingua Libre's Hebrew
  recordings off the Commons API, one request a second, with each file's licence and
  speaker read off its own page. CC0 and CC BY-SA pass, and anything else is counted and
  left: 3,512 kept, 44 CC BY and 59 non-Hebrew skipped. It writes a private manifest
  beside the files in the cache (`voices.folder()`, `/var/lib/targum/cache/voices/` on
  the box), and `--download` copies Commons' MP3 of each. `/say-word` answers with the
  person's file where the word matches: the exact pointed form first, then the bare form
  where only one recorded word has those letters. It is free and makes no claim, and the
  voice says everything else as before. The reader's card says "Said by YaronSh · CC0"
  under Hear, linked to the new `/credits`, which is open to strangers and lists every
  speaker, licence and file. On Your Words the button's title says it. Coverage: 33% of
  the tables' top 5,000 lemmas, 66% of the top 1,000 and 94% of the top 100.
- What learners bring is sorted by source into four new registers, and news takes in its
  share (David, 2026-11-01; design.md §12, "What learners bring is counted in the tables,
  never kept"). The nightly pool sorts each brought text by its address and ingester
  alone (`tables.imports.sort`): a news publisher's link is news (`sources.json` and the
  finds pool's hosts); Instagram, TikTok, Facebook and X are social; YouTube and the other
  video hosts are video; a podcast page or episode is podcasts; a photo or uploaded
  document is everyday. Anything unclear stays in imports. Each register keeps the floor of
  ten readers per key, counted in that register, filed as `imports:<register>`. Social,
  video, podcasts and everyday become yardsticks, offered once each holds 50,000 words.
  The news readers brought is blended into news past 200,000 words, never more than half
  the list (`yardstick.blend_share`). Conversation, literature and the Bible stay pure.
  The 16 Russian picker strings for the four are drafts awaiting David's read.
- What learners bring is counted in the language tables, behind a switch (David,
  2026-11-01; epic targum-internal#588; design.md §12, "What learners bring is counted in
  the tables, never kept"). With `TARGUM_IMPORT_COUNTS=1`, the nightly `targum tables
  sweep --store` pools every counted reader's home into a register of its own,
  `imports`, across `words`, `phrases` and `roots` (`tables.imports.pool`). A row is
  written only where ten distinct readers' material holds it. The pool is made again
  from nothing each night as one contribution a table, unit `imports:pool`, with no
  reader, document or text in it. Last night's pool is deleted with its pages
  overwritten, never kept as history, and it is never pushed. Rewrites, chat speech,
  scenes and the weekly are left out, and so are operators, admins and test accounts.
  The account page has "Counting the words you bring", on by default, whose Stop takes a
  reader out by morning (`person.counted`, schema 54, `POST /account/counting`). Your
  Progress offers "What learners bring" as a fifth yardstick once the pool crosses
  50,000 words. The switch is off, and the box's unit gains `--store`, until clause
  3.7's sentence is published. Clause 3.7 now says it, in wording David approved on
  2026-11-01 that names words, runs of two or three words, verb roots and readings. The
  ten Russian strings (`you.page.counting`, `you.page.counting-short`, `you.counting.*`,
  `progress.understand.*.imports`) were approved by David, 2026-11-01.
- What to read next is chosen on running words, by one chooser (David, 2026-10-31;
  targum-internal#612, epic #617). `coverage.Index.running` reads the per-text counts the
  lemma index has carried since #95: each word weighs as often as it comes round, with
  names, numbers, one-letter clitics and ignored words left out. `choose.key` is the one
  sort Home's card (`suggest_next`) and Your Progress's "Texts at your level now"
  (`touchstones.at_level`) both use. A text fits from 90% of its running words, the
  nearest to 94–97% comes first, a real text comes before a scene, and a text at 99.5%
  never comes before one in the band. Home used to offer the most-known text first. A
  Hebrew beginner's card is a real text when one fits, and their next scene otherwise.
  "Something else" beside Open it offers the next best text, of another kind or
  collection where one ranks as well, and asks no reason. Candidates come from a list of
  sources (`CANDIDATE_SOURCES`, the shelf for now) and each row says its `origin`, ready
  for the fresh finds of #619. Each suggestion logs its
  running and distinct shares side by side. Recording the suggestions themselves waits on
  notice wording. Russian: «Что-нибудь другое» (approved by David, 2026-11-01).
- Read next offers things to read targum found in the news (David, 2026-10-31;
  targum-internal#619, epic #617, plan `docs/web-discovery-2026-10-31.md`). An hourly
  round on the box reads the items the followed feeds already hold for `search_sources`,
  takes each new article's words from the feed's full text or one fetch through the door
  (robots.txt honoured, closed hosts skipped), screens the host and the words, scores the
  words and lets them go. The pool (`find`, `find_lemma`, `find_run` in `targum.db`,
  schema 52) keeps a link, its metadata and a bag of lemma counts for a week, never the
  text, and names no reader. The scorer is a form → lemma map built from the public
  shelf's DICTA annotations through `tables.public_text` (`targum finds forms`, built and
  checked on the box by `deploy.sh`), with prefix stripping, the haser rule, and a suffix
  fallback onto lemmas the map holds. `targum finds calibrate` reruns plan §2.3 on the
  shelf by series folds: on the laptop's 60 modern texts the mean error is 1.4–1.6 points
  for readers of 2,000–6,500 lemmas with no bias, and a frozen sample in the suite holds
  it under 2.5. Home's card offers a find in the band (never within 1.5 points of the
  floor, never one more than 8% unplaced, never one costing more credits than are left),
  ranked by the same `choose.key` beside the shelf, with no network call on the request.
  Open prices the link as Add does and presses it through `Library.press` as the
  reader's own import; a higher quote goes to Add's confirm and builds nothing. Finding
  is targum's spend against `TARGUM_FINDS_BUDGET_USD` ($30 a month), never a reader's.
  The back office counts the pool by language, rung and topic, drops by reason, the last
  calibration and the month's spend. Hebrew only: Russian measured 4–8.5 points off and
  waits for a map of its own. Russian strings are drafts.
- What became of a suggestion is recorded, and the back office checks the difficulty
  estimate against it (David, 2026-11-01; targum-internal#612). The privacy notice
  changed first: clause 3.6 names each suggestion's shown, opened, finished or set aside
  and its estimated share, clause 3.7 a pooled count, dated 1 November 2026. Home's card
  notes each as a `suggest` event with its origin (shelf or find), a find's pool id and
  the predicted running-word coverage. A finished section carries the share of its
  running words the reader was estimated to know when they opened it, and the words
  looked up in it (account schema 53). Both respect the record-of-use switch and Erase,
  and the account page says each in a line of its own. The back office's "Difficulty
  estimate" gives lookups per 100 words against the predicted new words per 100, by band,
  pooled across at least ten readers, over redistributable library texts only. Clause
  3.6 also names, for each finished section, the share estimated known when it was
  opened and how many of its words were looked up (David, 2026-11-01). Russian:
  `you.page.record-suggest` and `you.page.record-fit` approved by David, 2026-11-01.
- News is counted into the language tables every night from the feeds themselves (David,
  2026-10-30 and 2026-11-01; targum-internal#582, epic #588), so the news yardstick can
  reach its 50,000-word floor and the picker can offer it. At 01:30 UTC the service reads
  the items it already keeps warm for `search_sources` from the Hebrew news feeds
  `sources.json` lists: the feed's full text where it has one, otherwise the title and
  summary. It fetches no page and reads with its own DICTA, one item per call, so no
  second model loads (`tables.news`, started by `serve.start`). Each item is counted once,
  as its own unit, a hash of its address, with the outlet as source and its licence
  marked "counts only". No text or title is kept or logged. A night takes at most 20,000
  words or 400 items, outlet by outlet, newest first, and logs the process's memory and
  its high-water mark. `targum tables snapshot` already writes a register's first list on
  the night the register crosses the floor, and design.md §12 records why that stays.
  `targum tables news` shows, without counting, what tonight's round would take. No spend.
- The language tables, slice 1 (targum-internal#577): `src/targum/tables/`, kept in the
  corpus ledger (`TARGUM_LEDGER`) under `meta.tables_schema` and never exported or
  served. `contribution` and `tally` rows are append-only, with source, licence, tool and
  origin on each. A text folded again under a new annotator name supersedes its old
  count, so totals never double. `tables.fold` counts DICTA lemmas, with the part of
  speech as the variant, and the 2- and 3-lemma runs inside a segment. A run made only
  of function words is skipped, and a name is counted as `<NAME>`. The register comes
  from the catalogue entry. Our own scenes count under `scenes`, outside every
  yardstick, until open question 3 is answered (`registers.SCENES_COUNT_AS`).
  `tables.public_text` is the only way into a fold. It returns None for a `p<id>` or
  `local` home, for a ledger row marked private, and when no library root is known.
  `targum tables sweep [--library DIR]` folds every public `annotation.json` that has
  no current count, running no annotator and spending nothing. `targum tables top
  --register R [--phrases] [--raw]` prints the commonest rows, leaving out the
  `weights.EXCLUDED` classes, names and numbers unless `--raw` is passed.
- The yardsticks (targum-internal#579, for #575): `targum tables snapshot` writes
  `yardstick-<register>-v<N>.json` for conversation, news, literature and the Bible
  (never scenes or the weekly): the commonest 20,000 content lemmas, each with its share
  of the list's running words, and the provenance by licence and tool. The files go to
  `/var/lib/targum/tables/` on the box and `~/.targum/tables/` elsewhere
  (`TARGUM_TABLES_DIR` overrides), never the repository. A register's list stands until
  the month turns (David, 2026-10-30), an unchanged list is never written twice, and a
  register under 50,000 counted words gets none yet. `--force` writes now. The nightly
  `targum-tables` unit runs it after the sweep. `level.coverage_on(register, known)` is
  the share of a list a reader's known words cover, None with no list.
  `level.coverage_days` gives the share before the word records began and each day's
  gain after, recomputed against the current list from `word.known_at`.
- Your Progress, "How much Hebrew you understand" (David, 2026-10-30;
  targum-internal#575): in the place of "Words you knew", the share of a fixed word list's
  running words the reader's known words cover, on a yardstick they pick: everyday
  conversation, a news article, classic literature or the Bible, each with its own
  percentage in the picker, news first for everyone. A yardstick with no list yet is left
  out, never shown as 0%. Week | Month, the line recomputed against the current list from
  the day each word became known, and nothing drawn before 30 October ("Counted since 30
  Oct."). "You know 87% of the words in a typical news article, up from 79% in August.",
  with what was read this month as one small line under it. Exact percentages.
  `/account/reading` carries `understand`. A language with no yardstick keeps "Words you
  knew". Russian strings are drafts.
- Topic tagging, the pilot (David approved 2026-10-30; targum-internal#605, epic #609).
  `scripts/tag_topics.py` tags Hebrew lemmas with up to two of 16 topics, or `general`,
  on Sonnet 5.5 and Opus 5.5 through the Batches API. It sends the lemma, its pointed
  citation form, its part of speech and its cached English gloss, never a sentence. The
  lemmas come only from the language tables (`topics.universe` over `Store.top`, with
  the new `Store.variants` for the part of speech), never from `word` rows or the gloss
  cache. `--cap` is hard: a batch is sent only when the most it could cost fits under
  the cap with what is spent. `--dry-run` quotes. A batch's id and every raw answer are
  written atomically to `~/.targum/research/topics/<run>/`, and the agreed tags go to a
  private topics file under `~/.targum/`. `--blind N --blind-out FILE` writes a
  stratified set with no model tags for ling-he to label. `targum topics share --person
  beginner|oleh|news` prints a synthetic reader's frequency-weighted share of each topic.
  It never reads a real account. Nothing on any page changes.
- Topic tagging, prompt 2 (David approved 2026-10-30, after pilot 1 scored 87% topic
  precision against ling-he's blind gold set, below the 90% gate). `topics.screen` leaves
  out, before anything is sent, a lemma counted mostly as a function word
  (`weights.EXCLUDED`), a number or a name over every register, a one-letter lemma, and a
  noun carrying a clitic ה, ב, ל or כ beside a bare noun the tables count as often
  (הפועל); each is listed with its reason in the run's `lemmas.json`. The prompt asks for
  the lemma's commonest modern sense and calls the gloss a hint, Religion & tradition and
  Science & technology take ling-he's definitions word for word, and words for people as
  such go to People & feelings. `topics.PROMPT_VERSION` is `prompt/2`, recorded in the
  run and the lexicon's version. `--from-run` asks again about another run's lemmas.
- The language tables keep growing on the box by themselves (targum-internal#587, David
  approved 2026-10-30). `deploy/targum-tables.timer` runs `targum tables sweep --library
  /var/lib/targum/targums` at 02:30 UTC, before the 04:00 backup, as targum and never as
  root, with `TARGUM_LEDGER` from `targum.env`. It runs at idle CPU and disk priority
  under a memory cap of its own (`MemoryHigh=600M`, `MemoryMax=1G`, no swap), so it can
  never push the service out of memory, and logs to the journal. Every deploy installs and
  enables it. The sweep reads `annotation.json` files and never ran a model; it now
  refuses to import one too (`tables.no_models`: torch, transformers, stanza, onnxruntime
  and the rest), so no later change to the fold can start a second DICTA beside the
  service's. The laptop's rows reach the box with `targum tables push`, which writes them
  with `targum tables export` and imports them over SSH as `sudo -u targum targum tables
  import`. The import is idempotent: a contribution id is a content hash, a row already
  there is left alone, and the newer of two counts for one text wins while the other stays
  as history. It refuses rows the box wrote, malformed lines, and any unit the box's ledger
  holds as private. `deploy/RESTORE.md` now says what `corpus.db` holds that no cache does.
- `deploy/REINGEST-TANAKH.md`, the step that runs after the next approved deploy
  (targum-internal#507 part 2): a read-only query for every Tanakh copy on the box whose
  verses carry no refs, then `targum refs`, a marked annotator name and `rebuild --words`,
  so OSHB reads it and readers' marks move with the lemmas. It says why deleting
  `annotation.json` would empty the page, what it costs (nothing but `--gloss`'s cents), and
  how long (about 25 minutes of re-rendering plus seconds a book). Counted on 2026-10-22:
  0 on the box, 13 on the laptop's `targum-out`.
- `voice_shelf.py --hint scene:turn=text` says how one turn's word is read, after the
  line's own pronunciation hints (targum-internal#566; qa's listening check, 2026-10-29).
  It is repeatable, held in memory only, and the scene files are never written. Only the
  direction and the automatic hints give way for it under the 180-character limit. A
  hinted scene counts as changed, so `--only` re-voices it, and only the hinted turn is
  bought: every other prompt is unchanged, and so is the key of every scene without a
  hint. A hint for a scene or turn that is not there stops the run before anything is
  bought. It re-bought 12 flagged lines for $0.03 on 2026-10-30.
- `targum align-subtitles <folder>` times each word of a video whose transcript came from
  its subtitle file (David, 2026-10-29: "Align on the laptop"; targum-internal#572). It
  runs the local forced aligner over the subtitles' own words, part by part, on the
  laptop, because the box has no torchaudio. It is free and takes about 2 minutes per
  8.5 minutes of audio. A word keeps its clock only if its letters scored at least -3
  (`subtitle_words.WORD_FLOOR`) and it landed within a second of its own cue. Any other
  word gets no clock, so the page lights nothing there rather than the wrong word. A
  line with no sure word keeps the part of its cue that its neighbours leave. It
  rewrites `audio/refined/` and the manifest, never the text. `targum rebuild --only
  p1/<name>` then rewrites that one reader. The Touring Israel interview's first three
  parts keep 3,242 of 3,602 words, and no line spans overlap.
- Pointed Hebrew in standard ktiv menukad, and four kinds of scene check from ling-he's
  audit of 2026-10-29 (targum-internal#563). `vocalize/menukad.py` turns full spelling under
  points into the standard spelling (חִיבּוּר → חִבּוּר, בּוֹקֶר → בֹּקֶר, and the menaked's
  mixed יֹופִי → יֹפִי): sixteen named rules, an exceptions list (הָיִיתִי, plural ־ִיִּים,
  consonantal vav, loanwords, qtilut nouns, cast names) and a lexicon. It is idempotent,
  prints every change, and `residue` names what it missed:
  `python -m targum.vocalize.menukad SCENE.json …` reads only, `--out DIR` writes copies.
  Over both scene sets it makes 1,191 changes, matches 1,153 of the audit's 1,156
  mechanical rows (the other three are cast names, kept on purpose), leaves 0 residue and
  keeps every exception (107 occurrences). The menaked can do the same at the source:
  `dicta.assemble(drop_matres=True)` drops the letters its head calls matres and keeps
  שָׁלוֹם and הוּא whole. Neither is wired into a scene yet, because a scene keeps one
  string and the reader's plain view is that string with the points taken off, so writing
  defective spelling into it would change the unpointed text too. `dialogue/checks.py`
  gains a 2fs final shva, a missing dagesh after the article, a dagesh where none can
  stand, Bit without its dagesh, ten homographs decided by the English (פֶּה for פֹּה,
  שָׁם for שֵׁם, צִיּוֹן for צִיּוּן …), and the speaker's gender on a present (אֲנִי רוֹצֶה
  in a woman's mouth) and the listener's where no pronoun says it (נִרְאֵית to a man,
  תָּבוֹא to a woman). Their kinds are `pointing`, `homograph`, `speaker` and `addressee`,
  so the B1 generator refuses on them. Together they find all 16 of the audit's P0s and 59
  of its 61 hand-read pointing findings; the two missed are judgements (לַקָּפֶה for an
  invitation, לְצָפוֹן said latsafon).
- Scenes keep two spellings (targum-internal#568). A turn's `text` stays the full
  spelling, which the plain cell, the voice, the taps and the audio clocks all read, and a
  new `pointed` holds standard ktiv menukad for the pointed cell. A scene without one has
  it derived by the normaliser at build, so the 127 scenes read correctly with no file
  touched. The build takes a scene's pointed cells from the scene itself
  (`dialogue/spelling.py`). A pointed line still in full spelling, missing a vav no rule
  removes, or out of step with its text word for word builds that scene without vowels
  and says why. Offsets cross between the two spellings by alignment rather than by
  counting letters: `vocalize.aligned_positions` in the build (pronunciations, the
  printed page) and `alignMap` in reader.js (taps, glosses, phrases, audio words). A test
  holds the two to the same answer. Over the 127 scenes: 2,397 pointed lines, 877 whose
  letters now differ from their text, 0 words landing on the wrong word, and 0
  differences between the browser's map and the build's. `spelling.repair` is where a
  generator sends `pointing` and `homograph` findings instead of back to the writer. The
  private writer keeps every turn's `said` (the Russian) and the scene's `named` and
  `glossed` across a rewrite, and stores both spellings. `python -m targum.vocalize.menukad
  --pointed --out DIR` fills `pointed` in scene files.
- `scripts/voice_shelf.py`, which re-voices the whole scene shelf with the #566 pipeline
  (David approved it 2026-10-29: 381 scenes, 5,198 turns). It stops at a spend cap
  (`--cap`, default $30), counted per bought turn with the director included and a
  cut-off request priced as an average turn. On a 429
  it reads the quota Vertex names and the wait it asks for, waits that out, and resumes:
  a per-minute limit in place, a stubborn one after `--pause`, and a per-day one (by its
  PerDay quota name, whatever its retryDelay) after the midnight-Pacific reset. `ru-` scenes get a Russian director brief and no Hebrew hints, and a
  speaker with a missing or wrong-gender voice gets the usual voice for that language.
  It writes `progress.json` after every turn and scene. `--dry-run` gives counts and a
  price: on the laptop's shelf, 267 Hebrew and 114 Russian scenes, an estimated $9.59 at
  today's lengths ($11.70 if reads run 25% slower), and about 10 hours at 3 s spacing.
  `voice_scenes.say` now hands every 429's quota to a callback and waits the
  retryDelay it gives.
- `scripts/speed_pass.py`, a read-only speed pass on the live public pages for design.md
  §14 line 5 (targum-internal#551, from builder-3's pass of 2026-10-28). It loads the
  landing, the Library, three text and scene pages, /about, /privacy and /terms cold on a
  throttled phone and an unthrottled desk, prints the largest contentful paint and holds
  the phone's to 1.5 s, with a 450 ms margin printed beside it as a warning; it exits 1
  when a page is over or records no LCP. Only GETs leave, nothing signs in, and its
  user agent ends in `targum-speed-pass`, which the visitor count now drops.
  deploy/README.md says when to run it: after a deploy that touches the public pages.
- `scripts/speed_pass.py` measures the signed-in pages too (targum-internal#552), as the
  box's test account and never a reader's (David's word to sign in from a script,
  2026-10-28). `--sign-in <link> --state <file>` opens a test account's one-time link and
  presses its button, the run's only POST; `--state` then loads home, Subscriptions, the
  signed-in Library and two readers (through `/open/`, which never builds), and under each
  line prints the server's time for the page, the main thread's, when the last fetch came
  back, and when the page's `<main>` was shown: home hides its main until its script has
  drawn it, so its LCP can be the footer's line. `--warm` measures a second load with the
  files kept, through DevTools' own interception, because Playwright's routing turns the
  HTTP cache off. The sign-out, which empties a test account, is refused whatever its
  method, and service workers are blocked so no request passes the guard. The sign-in
  runs under the same guard, letting through only its POST to `/account/enter`;
  `--expect <address>` stops before the press when the link names another address; the
  state file is created owner-only, and a `--state` path inside the checkout is refused.
- Your Progress has every §14 state pinned in a browser (targum-internal#471):
  `tests/test_progress_states_browser.py` loads the page signed out, empty, with a lot
  (5,000 words, 500 texts, 200 days), with the story failing and offline, at 1440 and at
  390 as a touch phone. Each must say what to do next, with its press where it has one,
  never scroll sideways, and throw nothing. The page itself is unchanged.
- The back office counts the beta's gate in one row (targum-internal#458). Under Each
  week's readers, **Since the beta, 2026-10-19** adds up every week from batch one's
  (invitations confirmed 2026-10-21, #460) with the same columns, so the go/no-go (#486)
  quotes one line, "A second text 3 of 6, Week 4 2 of 5", instead of adding weeks, and
  the alpha's readers before it stay out. A second text now has to come on a later day
  than the first day the reader read, not the day they were let in: somebody who signed
  in three days after the invitation and opened two texts that evening was counted as
  having come back. Its first day and Came back now keep the reader's local day and
  UTC stamps apart, so an evening west of Greenwich is one day, and a line under the
  table says what each column means. Read from the rows the store already holds; nothing
  new is kept.
- `deploy/harden.sh` does three more things (targum-internal#9). It puts Caddy in a
  systemd sandbox (`deploy/caddy-sandbox.conf`: the limits targum.service and the minter
  already carry, writable only in /var/lib/caddy and /var/log/caddy; Caddy scored 8.8
  EXPOSED in `systemd-analyze security` on 2026-10-28 against their 5.3). It is checked with
  `systemd-analyze verify`, Caddy is restarted, and `/health` is probed through it; on any
  failure the drop-in comes out again by itself. It turns off X11 and agent forwarding
  in sshd and leaves how anyone logs in alone. And it reports a reboot that has been
  waiting, with the date: the box has been running kernel 7.0.0-29 with 7.0.0-38
  installed since 2026-10-08. It never reboots. The minter unit's comment no longer
  claims a loopback binding: it listens on `*:4416`, behind two nft tables. No step that
  can fail under `set -e` comes before its own undo any more (qa on targum#967): Caddy's
  reload, restart, check and probe, sshd's reload, the wall's rollback timer and the
  swapfile's three steps each take their change back and stop. Nothing runs on the box
  until David runs the script.
- The back office flags sign-ups that might be fake (David, 2026-10-27;
  targum-internal#544). Eight flags, each a plain reason under the address, all read from
  what the store already holds: never confirmed after 2 days, confirmed within 10
  seconds, the same inbox as another address, a throwaway domain (a CC0 list of about
  9,960 domains vendored in `src/targum/disposable.txt`, never fetched), one of 5 or more
  sign-ups within 10 minutes, let in and never signed in, signed in and nothing done, and
  mostly digits before the @. Accounts and the waitlist take a "Possibly fake (2+)"
  filter and a Most flags order. A flagged row still waiting has a Turn off press, which
  sets it off without deleting it or writing to anybody and can be undone from the same
  row (schema 49: `waiting.turned_off`, `waiting.was`). An address turned off that asks
  again is sent nothing.
- A Hebrew beginner's one card on home is their next scene (David, 2026-10-27;
  targum-internal#545). A beta reader came back after a long gap and could not find the
  dialogues. A Hebrew reader who said aleph, bet or nothing, and whose measured level is not
  yet B1, now sees their next unfinished scene where home's single suggestion stood, with
  its picture and one line: "Start here" until a scene is under way, then "Your next
  scene". The order is scenes 1 to 100, 101 to 240, then the B1 conversations, and a
  scene they would follow 95% or more of from their own known words is skipped. Everyone
  else keeps the ordinary suggestion. The Library gains a Start here shelf in the same
  order and a Dialogues door among Browse by kind. Scenes 1 to 240 are one collection,
  Scenes, whose order is built from the scene numbers, so a new scene joins it without a
  new collection. A reader who said bet is a beginner too while nothing is measured, and
  /suggest no longer cuts the finished ids at 200, which could offer a finished scene.
- A named back beside the mark in the reader and Theatre (David, 2026-10-28;
  targum-internal#546). A beta reader got stuck inside a reader: the mark was the only way
  out and went to Your targums whatever page they had come from. Beside the mark, which is
  unchanged, the bar now names where the text was opened from, "← Library", "← <playlist>",
  "← Words", and goes back there; with nothing to say (a shared or typed link) it reads
  "← Your targums". Each desk page writes its name to the tab's own store as it is left and
  the reader reads it, so nothing is added to any address. The next section, a playlist's
  next item, the next scene, a reload and the browser's Back keep it. It is 44px with a
  visible label, fades with the bar and comes back the same ways, and is the first Tab
  stop, which brings the bar out. In Theatre the mark and the back stay at 55% while a
  video plays instead of vanishing. The reader is laid out to the screen's edges
  (`viewport-fit=cover`) and the bar clears the notch in the installed app.
- On a phone, Back closes Talk before it leaves the page (David, 2026-10-28;
  targum-internal#548). The sheet covers the page, and the phone's Back, or the swipe,
  left the page under it. Opening the sheet now adds one step to the history at the same
  address: Back closes it and the next Back leaves. ×, the dimmed page, the handle and
  Escape take that step back, so no step is left that does nothing, and a text opened from
  the conversation takes its place. A conversation opened from the search palette no
  longer adds a step of its own (the frame's address is replaced, not set). The desk is
  unchanged.
- Your words are one step from a text's word list, with the way back to the same place
  (David, 2026-10-28; targum-internal#547). The "Words from this text" panel ends in "All
  your words →", on a phone's sheet and at a desk. Your Words opened that way leads with "←
  Back to <text>, where you stopped", in Your Progress's place, and it opens the text at
  the sentence the reader was on, with the text's own back still naming where it was
  opened from. Opened any other way, Your Words is as it was. An address typed or pasted
  after a visit to the Library now opens a text with "← Your targums" rather than "←
  Library": a desk page counts as where a text came from only when it was left by a press
  (qa on targum#963).
- The back office shows each reader's credits (David, 2026-10-27; targum-internal#543).
  Accounts gain Credits this month, the same sum the allowance is held to, against the
  reader's allowance (Plan's for an admin), with the month's model spend in dollars
  beneath, and can be ordered by it. An address opens that account's page: this month and
  all time by kind (build, subscription, voice, chat, gift) and its latest fifty jobs by
  day, kind, credits, cost and stage, with no title or source. A job targum pays for now
  says so (`job.gift`, schema 48, written at claim), and a gift turn of conversation no
  longer settles its seconds onto the reader's month. Search ignores case in every script,
  so «дина» finds «Дина».
- The back office scales past a few hundred accounts (David, 2026-10-27;
  targum-internal#542). Accounts and the waitlist are pages of fifty with a search box,
  an order and Previous and Next, as a GET form and links, so the page still carries no
  script for them. Accounts open newest first and can be ordered by last active, words,
  texts or days; the waitlist stays oldest first, with those let in folded and paged on
  their own. Each row's figures and the thirty-day strip are counted for the accounts on
  the page only; Follow up, each week's readers, how far readers get and the headline are
  summed in the store instead of read row by row into Python, and Follow up names the
  oldest fifty with a count of the rest. Five indexes (`job(owner)`, `job(made)`,
  `waiting(asked)`, `person(made)`, `event(kind)`) are made on the next open. Measured on
  5,000 accounts and 200,000 words: under a second for the page.
- The nightly backup now copies the corpus ledger (`corpus.db`, targum-internal#162),
  which the ledger-only step needs before any stage stops writing its cache file. It is
  taken as a SQLite snapshot (never a file copy of the live WAL database), checked as it
  is taken, kept fourteen nights beside the others, and sealed and sent with the rest as
  `corpus-<stamp>.db.gz.age`. The backup unit names the ledger, `--ledger
  /var/lib/targum/corpus.db`. With no ledger switched on, the backup says so in one line.
  It mails the operator, while the rest of the night goes on, when a copy fails, when
  `TARGUM_LEDGER` is set and there is no file to copy, or when the unit and
  `TARGUM_LEDGER` name different files. `deploy/restore-drill.sh` decrypts the
  newest ledger copy after the database, checks it and counts its rows, and `targum
  restore corpus-<stamp>.db --store …` puts one back. Run it as `targum`; run as root by
  mistake, it gives the restored file to the folder's owner. A snapshot that fails partway no
  longer leaves a partial file for the sweep to count. Nothing changes on the box until
  a deploy carries the new unit.
- The corpus ledger's fill now finds texts at any depth (targum-internal#162). A laptop
  check of 2026-10-27 found it reading one level down: it missed the parasha
  (`parasha/read/<slug>/print`) and 604 texts three levels deep. Private or public is
  still decided by the top folder, so `p3/local/…` and `local/videos/…` stay private,
  and the build-time writer and account deletion use the same rule for nested folders.
  A text found at two depths is one text. Symbolic links are not followed. A `weekly:`
  source counts as `targum`, our own writing, in the catalogue or not (David,
  2026-10-27). A translation held in two copies of one text is recorded once per fill:
  the fullest among the public folders for a public text, or among the homes for a
  private one, so a second fill adds no history. A newer write at build time still
  replaces it. The build-time writer uses the same top-folder rule under the library
  root the server registers or the build's `--out` root. With no root known it treats
  any `p<id>` or `local` folder on the path as private, and a `document.json` linked from outside the library is not read. On the laptop library the fill went
  from 343 texts to 943, and the commercial export from 269 texts to 552.
- `targum build` and `targum weekly build` now tell the corpus ledger which library they
  write into (targum-internal#162), as `targum seed` already did: `./targum-out`, or the
  weekly's library. So the ledger applies the fill's rule to them. A text under
  `demos/olim/shelf/p1/`, or in a library that sits below a folder named `local`, is no
  longer recorded as private by the fail-closed fallback, and the export does not
  shrink. A command-line build into a folder outside `./targum-out` still fails closed.
- The corpus ledger's `texts` table (targum-internal#162, slice 1 of the plan on the
  card). Each source document gets one row in `corpus.db` with its source, its licence
  string, whether it is a reader's private import, and two export bits computed from David's 2026-10-08 rule
  (`licensing.export_terms`). Commercial export admits public domain, CC0, CC BY,
  CC BY-SA and targum's own writing (David, 2026-10-27). Research export also admits CC BY-NC and CC BY-NC-SA. ND texts, texts with
  no licence and readers' private imports go in neither. A licence corrected later keeps
  the old row as history, and so does a rule that now reads the licence differently.
  Which readers' homes hold a private import is kept apart from the row, current only,
  so a departed reader's home leaves every row, including texts another reader still
  holds. Account deletion removes the row when the text was theirs alone. Only `p<id>`
  and `local` folders count as homes. `targum cache ledger-texts`
  fills the table from the built folders and spends nothing. Ledger schema 3 only adds
  the table. Nothing reads it yet, so no reader sees a change.
- The corpus ledger's export bits now travel (targum-internal#162, slice 2). Every
  build writes its text's `texts` row as it runs. A build in a reader's home marks the
  text private to that home, unless the shelf already holds it. A build anywhere else
  marks it public. Each pointing and annotation row now carries its text's `exportable`
  and `research` bits, and a licence that changes restamps every row of that text,
  history included. A text with no row exports nowhere. Ledger schema 4 adds the two
  columns in place. The ledger is still off unless `TARGUM_LEDGER` is set, it never
  fails a build, and no reader sees a change. If another process holds the ledger's lock,
  a build waits at most 2 seconds for it, then goes on without the row.
- `targum corpus export <folder> --exportable` or `--research` (targum-internal#162,
  slice 3) writes the corpus ledger as a dataset: one JSONL file per table (texts,
  pointings, annotations and their tokens) and a datasheet listing every source,
  licence and tool with the row counts. Only current rows go out. A text leaves only
  when its bit is set, it is public, no reader's home holds it, and the licence rule
  asked again gives the bit, so a wrong bit alone exports nothing. Private imports,
  texts with no licence and ND texts are in neither export, and no account id is
  written. It reads the file `TARGUM_LEDGER` names, spends nothing, and refuses a folder
  that is not empty.
- The corpus ledger holds translations and their aligned pairs (targum-internal#162,
  slice 4; ledger schema 5). Every build, and every chapter bought later, records each
  rendering in its folder with each sentence beside its translation.
  `targum cache ledger-translations` fills the table from the `translations/*.json`
  files already on disk. Filling translates, fetches and spends nothing. A rendering
  targum made is under its text's licence, and a published one under the licence the
  catalogue gives it, or none. A machine translation is in the research export only,
  never the commercial one, because the model providers' terms bar using their output
  to train competing models (David, 2026-10-27); the datasheet says so. Its export bits
  are its text's and its own together, so translations of readers' own texts stay
  private. While a text is on the shelf, a reader's copy of it records nothing, so a
  partial copy cannot stand in for the shelf's.
  `targum corpus export` now writes `translations` and `pairs` too, asking each
  rendering's licence again.
- The cache can read pointings from the corpus ledger first (targum-internal#162, slice
  5), behind a second flag, `TARGUM_LEDGER_READ=vocalize`, which is off by default. A
  ledger miss, a locked or broken ledger file, or a ledger that is off falls back to the
  cache's own file, so a stage never runs because of the ledger. The ledger answers only
  while the cache file exists and only with a row at least as new as it, so a dropped,
  cleared or newer file always wins. Reads are read-only and never take the write
  lock. A build served from the ledger asks the vocalizer nothing and spends nothing.
- Aramaic's free groundwork for the Onkelos climb (David, 2026-10-25; ling-arc's plan,
  gaps G1, G8, G9). **A frequency list counted from the shelf's own Aramaic**
  (`annotate/aramaic_frequency.json`, `scripts/count_aramaic.py`): Onkelos, Jonathan, the
  Targums of the Writings and the Aramaic of Daniel and Ezra, 448,177 words in 43 texts,
  filed the way the annotator files them. The difficulty measure reads it, so an Aramaic
  text no longer measures 0: Onkelos's books come out at 9 to 13, Jonathan on the Former
  Prophets 11 to 14, on the Torah 16 to 20, the Latter Prophets 11 to 28, the Writings 14
  to 37, and the level map places them. `touchstones.aramaic_ladder` makes those families
  the rungs, Onkelos first, and Your Progress climbs them (design.md §12, "Aramaic gets a
  ladder, from our own counts"): each rung named in English and, as a draft for ling-ru,
  in Russian, Pseudo-Jonathan by its everyday name, each a chip without a link until the
  Library has a shelf for each body of Targum (design.md §12 now lists these rungs until
  the Talmud bridge and the daf have texts). The tables carry ling-arc's review: readings
  reordered and added, five more abbreviations, six more terms, four moves changed. The
  line blaming a missing frequency list is gone; until the catalogue's
  Aramaic rows are measured, part 1 says what any unmeasured language says. The card is
  untouched: a word of Onkelos still says it is not rated, and nothing is re-annotated.
  **The Talmud's abbreviations** (`closed.TALMUD_ABBREVIATIONS`, 373 forms from
  Mielziner's 1894 key, read off the page scans, with every full form and its sense) and
  **its argument terms** (`closed.TALMUD_TERMS`, 76, each with the move it makes:
  source, question, objection, answer, verdict, frame), with `abbreviation` and
  `argument_term` to look them up. Data only, for ling-arc to check; no surface reads them
  yet. Nothing spent.
- An older Hebrew says which it is, and the shelf floors count modern Hebrew (David,
  2026-10-25: label only; design.md §12, "An older Hebrew says which it is" and "The
  floors count modern Hebrew"). A revival, rabbinic or medieval Hebrew text is labelled
  «Revival-era Hebrew, 1890s» (the decade from the year in its byline, where it has one)
  on its Library card and See all row, its public page, its contents page, the top of
  the reader the arrival opens, and the rows `find_text` and `suggest_next` return (`era`
  and `era_of`), in English and Russian (the Russian is a draft for David's read). The
  shelves, the arrival's subjects and what `find_text` returns are unchanged. The stage
  floors and `targum stages` read the modern ladder only (`levelmap.split`); the Tanakh,
  revival, rabbinic and medieval Hebrew are counted per register under `registers` in
  `evals/shelf.json` and printed, held to no floor, and `--measure` counts the weekly's
  published editions too. Modern B1 is 53 of 90, so Hebrew's Beta is kept in
  `stages.KEPT`, reviewed by 2026-12-31, until the first generated modern B1 tranche
  lands. A reader built before this shows its label from its next render.
- design.md §12 carries David's Aramaic decisions of 2026-10-25, from ling-arc's research
  into taking a reader from no Aramaic to Onkelos and the Gemara. The climb comes first
  (Onkelos, its grammar, a bridge into the Talmud, then the daf). Aramaic gets a ladder
  counted from our own shelf, a Hebrew counterpart on the card drawn only from an
  alignment held to a floor, and a hard-spot list of seven. There are five lenses (state,
  suffixes, ד־ and ית, abbreviations written out, the argument's moves), a section for the
  daf laid out (targum-internal#194), and a new rule: "Aramaic is never written by a
  model". The three rules this reverses are marked where they stand. Nothing is built
  yet: Your Progress and the card are unchanged until each piece lands.
- Two runbooks for the box (targum-internal#482). `deploy/ROLLBACK.md` puts the previous
  build back with `rollback.sh` when the box kept its wheel, or by deploying its commit
  again from a worktree (the only way back until a second deploy with targum#876 has
  kept one), restores the pre-deploy
  database through SQLite's `.restore` only when the data is damaged, and says what a
  step back across an annotator rename costs in box hours. `deploy/INCIDENT.md` is the
  first ten minutes: who is told, the read-only checks in order, how to tell the box from
  a model provider from the network, when to roll back, and what never to do. Neither has
  run as a drill yet.
- A step back without a laptop build (targum-internal#482). Every deploy keeps the wheel
  it installed, with its constraints and extras, in `/var/lib/targum-deploy/wheels/<sha12>/` on
  the box (the last five), and `deploy/rollback.sh <sha>` installs one of them again as
  the service account, restarts and checks `/health`. It refuses a commit the box does not
  keep, and says which ones it does; with no commit it lists them. Each deploy appends
  `<utc> <sha> <who>` to `/var/lib/targum-deploy/deploys.log` (who is the laptop's account), and
  a rollback appends its own line. The catalogue a deploy replaces is kept as
  `/etc/targum/catalogue.json.prev`, and `rollback.sh` offers it back (`--catalogue`).
- `deploy.sh` copies the database itself before installing anything: as `targum`, with
  SQLite's `.backup`, into `/var/lib/targum/backups/targum.db.before-<sha12>-<utc>`, and
  stops the deploy unless `integrity_check` says `ok`. The last ten such copies are kept;
  the nightly ones are untouched.

### Fixed
- A desk page asks who is signed in once (targum-internal#484). The inbox, the language
  keys, the account's corner and the page's own script each sent `/account/me` for
  themselves, three to six times on a cold load, some waiting on each other. `keep.js` now
  sends it once and hands each a copy; a change of languages still asks again. Phone
  profile, median of 3: your account 1.17 s → 1.01 s, Progress 2.69 s → 2.36 s.
- Progress on a new device draws what the account brings in place (targum-internal#484).
  With nothing in the browser it waited for the account and then reloaded itself whenever
  the answer brought anything, so a reader signing in on a new phone loaded it twice. It is
  drawn where it stands now, as Your Words is. Phone profile, median of 3: 2.69 s → 1.35 s.
- Your targums asks what does not wait on the shelf as the page opens
  (targum-internal#484). The account's places, the subscriptions' new items and the
  Subscriptions tab's own list were asked once `/readers` had answered, a round trip each
  after it, and the places were asked twice, by home and by the shelf. They go out with the
  shelf now, once each, and the tab's list is not asked again by the page's own redraws.
  Phone profile, median of 3: Your targums 1.69 s → 1.57 s, Subscriptions 1.61 s → 1.44 s.
- /parasha paints at once (targum-internal#484). The scroll's photograph rode in the page
  as a `data:` URI inside a `<style>`, 151 kB gzipped of a 305 kB page, and a stylesheet
  holds the first paint until all of it has arrived. A series page's picture (the scroll,
  each cycle's manuscript) is now a file of ours, `/assets/<name>.<hash>.jpg`, kept a
  year; nothing is fetched from anybody else's origin and a reader still fetches nothing
  (design.md §12, 2026-10-22). Phone profile, median of 3: first paint 1.40 s → 0.74 s,
  Read 1.66 s → 0.96 s.
- The Library no longer carries its shelf (targum-internal#484). A first visit is sent the
  page whole, and whole it carried the catalogue inside it: 303 kB gzipped of a 479 kB
  page, all in front of the first card. The shelf is JSON files of ours now, one with what
  every shelf needs and one per language, kept a year. `library.js` asks for the common
  one and the language it opens on beside `/readers`, and another language's only when
  the reader moves to it. Phone profile, median of 3: Library as a first page 2.74 s →
  2.21 s, 549 kB → 402 kB (design.md §12, 2026-10-22). A fresh browser asks for the
  account's language first, which the page now names, rather than Hebrew's; and a move to
  a language whose file does not arrive keeps the shelf and the language on the page and
  says so in one quiet line, opening by itself when the connection is back.
- `deploy.sh` no longer writes as root inside the service's own folders
  (targum-internal#512). The covers' `mkdir`, the receiving `rsync` (`--rsync-path`) and the
  `sources.json` merge run as targum through `runuser`, and the root `chown -R` after them
  is gone, since the files now arrive as targum's. The merge follows no symlink: a planted
  `.part` is replaced rather than written through, and a symlinked `sources.json` or lock
  stops the deploy before the wheel goes in. The catalogue lemma index is read as targum
  and written by root through a `.part` in `/etc/targum`, so a symlink in
  `/var/lib/targum` can no longer have root copy another file where the service can read
  it. Pinned by `tests/test_deploy_thumbs.py` and `tests/test_deploy_lemmas.py`, which
  fail on the old script.
- A Tanakh text with no verse refs is refused rather than read by the wrong engine
  (targum-internal#507, part 1). The morphology (OSHB) is looked up by ref, so the shared
  Ruth, ingested before refs, had every verse read by DICTA under an annotator name that
  still said `oshb`. A build, a seed and a rebuild's re-annotation now refuse such a text
  with "This Tanakh text has no verse refs, so the morphology cannot read it. Run targum
  refs, then rebuild it."; seed and rebuild skip it and name it at the end, keeping the
  copy on the shelf. A build whose Tanakh text the morphology read less than half of says
  so by name. Re-ingesting and re-annotating the copies on the box is part 2, a deploy step.
- The Grammar tab no longer reports an uncaught "Failed to fetch" when its first ask
  fails before the page's last script has run (targum-internal#504). `grammar.js` handed
  `yours.js` a promise nobody had caught yet; served by address, the browser runs other
  tasks between the two files, so a reader offline met it as a browser fault, and the
  page-scripts browser test met it about one CI run in three. The promise is caught where
  it is made, and `yours.js` still draws the refusal from it.
- A deploy refused because a rebuild was still running had already installed its wheel
  and catalogue under that rebuild: the `targum-deploy` guard sat below the install
  despite its comment. The laptop now asks before it sends anything, and the box-side
  block asks again first, so a refused deploy changes nothing on the box.
- At a desk, in Theatre, the playlist foot is no longer laid out under the picture
  (targum-internal#505). It stands beside `main`, which Theatre hides, so it stayed under
  the fixed picture, out of sight, and a press on its Play in order went to the video's tap
  layer. Theatre now hides the foot too; the row under the picture carries the same switch
  and Next, the transcript view still draws the foot under the picture, and the end card
  still takes it in.
- A Hebrew verb's card says the binyan of the word tapped, and draws that binyan's table
  (targum-internal#508, ling-he's grammar/7 read). The word's row is its first occurrence's,
  so Gen 12:3 וְנִבְרְכוּ (nif'al) showed the page's first ברך, a pi'el. An occurrence in
  another binyan now carries its own (`binyanimHere`) and its own table
  (`paradigmsHere`). And no conjugation table prints a raw Wikidata item: the three forms
  the source never named (Q1305037, Q344 · Q500726, Q462367 on הלך and היה) are left out
  of their tables. Render-time only; no annotator rename.
- Subscriptions, design's B8 and B1 (targum-internal#475). Subscribe again on a channel or
  a podcast that was unsubscribed goes to the confirm page with its old cap chosen, so the
  monthly cap is said beside the press again, and the door refuses a one-press resume of
  one (409, with the confirm page's link). A series or a topic, which is free, keeps its
  one press. An unsubscribed one draws no cap or mail card, and says "You unsubscribed on
  {date}." in its head. A fault is no longer told as data: a 502 on the tab says "We
  couldn't load your subscriptions." with Try again, not "You haven't subscribed to
  anything yet."; signed out, it says to sign in, with Sign in; and on one subscription's
  page only a 404 says we couldn't find it.
- Listening's finish, design's eight polish items (targum-internal#474). Play on and Play in
  order were one setting under two names and two drawings: both say "Play in order" and
  are the same switch. An empty Saved page heads its line "Saved by you", not "Saved
  automatically" beside "Saving automatically". Your targums' four tabs fit a phone in
  Russian. Deleting a playlist says "Deleted {name}." on the tab, and only after this tab's
  own Delete: the link carries the id, the name comes from a note the press left, so a
  crafted link says nothing. A screen reader hears a
  playlist's name and count apart in the sheet and the menu. Recent texts' 3, 5 and 10
  and the playlist switch are 44px across under a thumb. From targum's known share keeps
  to one line at a desk. Offline, the tab says where the saved playlists are, in one
  quiet line instead of a second fault, with its link underlined, and asks again when the
  connection is back. A length keeps its number and unit on one line ("25 min").

### Changed
- /connect and the approval page's copy, ling-en's pass on targum-internal#473 (the page
  lines; the four connector prompts are #848): the chat scope's second line is a sentence
  that says you confirm on targum, since /connect and Your account share it with the
  approval page;
  a credit is about a minute of audio or video; Your account by its name; subscribe, not
  follow, and news as links; we get a text ready, not "nothing is made". Russian twins
  drafted for ling-ru.
- Your Progress's Level v3, the back end (targum-internal#561; design.md §12, "Your level,
  v3", David 2026-10-29). A Native text is placed on B2, C1, C2 or Past C2 by the
  vocabulary it needs: the frequency rank that covers 85% of its ranked running words
  (calibrated on the built library; 95% put 10 of 11 Hebrew Native texts past vav), read
  off the lemma index beside the catalogue, against the ulpan's thresholds. French, Russian
  and Italian Native texts stay on B2 until the European scale has a ruler.
  It runs locally, stores nothing and spends nothing; a text the index has not counted
  stays on B2. `text_level` and `cefr_rows` move together, `B2+` stays as an alias for the
  four (old Library addresses open, and the stage floors still read B2 and up), and the
  Library answers `#see/level/C1` and the others. `/account/story` sends, for each ladder
  row, whether the reader's words reach it and the exact words to go if not, and on the
  rung the exact words to the next one ("637", from the one function, so C1's row equals
  the card's): the weighted gap over the average weight of the words marked known in the
  last 30 days, rounded up to a whole word and no further. Week one gets the words to
  aleph. `/account/reading` sends day buckets per language in the time zone the page
  names (`tz`), from the rows' own times. Every `.seg` reaches 44px under a thumb.
- Your Progress's Level v3, the page (targum-internal#561; design.md §12, "Your level, v3",
  David 2026-10-29). No visible heading; a hidden h2 names the part. The card is the level:
  the ulpan letter alone with its geresh at the page title's step, in a carried 600 cut of
  Noto Sans Hebrew's letters (2.8 kB, `scripts/hebrew_letter_face.py`), "About B2" beside
  it, a bar toward the next rung, "637 words to ה׳" exact, and "Show texts you can read
  now". French, Russian and Italian lead with their CEFR level. The ulpan explainer and the
  foot line are gone. Texts by level runs A1 to C2 and Past C2: covered rows say Easy for
  you or Next and "{n} you can read now", rows above say "{n} words to go", and a row with
  no texts has no chevron. Week one keeps the bar and the words to aleph, and its button
  says "Start learning". Words you knew draws by Day, Week or Month (`.seg`, the coarsest
  view with two points first, the choice remembered), says an exact percentage ("In
  October you knew 91% of the words you read."), is one tab stop with its points said by
  the arrows, and has no footnote. At a desk, two even columns.
- Your Progress's first part is Level (targum-internal#553; design.md §12, "Your level
  leads with what you can read", 2026-10-28). Its rows are the texts' own levels,
  Beginner · A1, A2, B1 and B2 and up (`levelmap.text_level`), each "Easy for you", "Your
  next step" or "Not yet" with "N you can read" counted by the Library's Read it now rule.
  The card leads with the hardest level you can read on your own, the next step and "Show
  texts at your level"; week one says where to start and names no level. No percentage is
  drawn in the section. One foot line gives the measured ulpan or European level, with a
  thin bar toward the next rung and no numbers. The Library filters by a text's level:
  `#see/level/<level>` and `#see/now/level/<level>`, a chip that clears it, and its
  shelf rows carry each text's `cefr`, so a row opens exactly the texts it counted.
  "Conversations" replaces "Dialogue" on the Library's door and Kind filter, rows, home's
  cards and the reader's list; ids and addresses are unchanged. The step labels lose
  their numbers. English and Russian as ling-en and ling-ru read them, approved by David.
- A public text page, the four legal pages and /about ship only the CSS they use
  (targum-internal#550). They carried all of shared.css and reader.css, about 315 kB inline,
  for a few dozen rules; they now load `public-page.css`, 2.8 kB, which
  `scripts/public_page_css.py` writes from those two sheets. Ruth's page went from 308 kB
  to 113 kB of HTML, /about from 330 kB to 135 kB and /privacy from 326 kB to 131 kB,
  before compression. Nothing looks different: a browser test computes every element's
  style on those pages with the file and with the two sheets, at 390 and 1440, light and
  dark, and requires them equal, and another fails when the file falls out of step with
  the sheets it is written from.
- Your account's finish polish (targum-internal#469, design's polish 1, 3–7 and 10):
  What's connected is drawn with nothing connected, with one quiet line and Connect an
  app. Every date is the day and the month in full, the year only when it isn't this
  one, and joined by a no-break space so it never splits at the end of a line (the day
  the credits come back too). The page's quiet lines are one note at §13's meta size in
  ink-soft. Prompts and Telegram chats are rows like the languages, a long prompt held to
  two lines, which opens on a press and closes on another. With plans on, a Free word
  list past nine in ten of its cap says how many more fit, with See plans beside it and
  not in the card's head as well.
- CI cancels a branch's or a PR's run when a newer push to the same ref arrives, so a
  round of fixes queues one run. Master's runs are never cancelled, because a deploy
  may skip the suite only for a commit CI passed there (`TARGUM_CHECKED`).
- Russian's badge says Alpha, to match its card (David, 2026-10-21). It is kept there by
  decision (`stages.KEPT`, reviewed by 2026-11-30): Russian is short only of the
  read-through of ten texts on record, and the stages test prints that on every run.
  design.md §12, "Russian wears Alpha while its read-through is done".

### Fixed
- Your Progress takes the rest of design's finish-bar polish (targum-internal#471). The
  words-by-week chart keeps this week at the end edge and names its first and last week
  under the columns, never in a box narrower than the dates, so one or two weeks' dates
  stay inside the card on a phone in Russian. The period chips are tinted pills at the control size. A story's step
  is §13's label. The Upload row stacks its aside under the term on a phone. A reading
  point focuses with a round ring, and a chart's tip goes under its point where there is
  no room above it.
- A page printed in Russian carries the chrome's Cyrillic cut, as a desk page does, so its
  own words are set in one face (qa on targum-internal#476). The fonts README cuts the
  subset in a scratch folder, not the checkout.

### Fixed
- The Anki deck's follow-ups from qa on #854 (targum-internal#496): a deck that stops at
  the sounds set aside for it says so ("We stopped at the sounds we'd set aside for this
  deck"), the cap line says "used", a deck whose voice is still working is never thrown
  away (so a second deck cannot start beside it and pass the month's cap), one stuck
  "making" for six hours with no job working is, each sound is counted as it is made, and
  the decks are walked under their lock.
- Russian's surfaces, design's four blockers (targum-internal#476). A page in Russian
  carries Source Sans 3's Cyrillic subset beside its Latin one, so a line is set in one
  face (design.md §13, "Russian is carried too"); a page in English pays nothing, and a
  reader carries the upright alone. The arrival no longer offers Torah and Judaism to a
  reader learning Russian, Italian or French. A language with no shelf (Yiddish) is one
  card that says so, with Upload and what works for it, not a search over nothing. The
  word card says what ignore is for ("Ignore is for names and numbers."), in every
  language, not in a title alone.
- The daily mail, from design's pass (targum-internal#470). A subscription named in Hebrew
  is drawn in Hebrew, right to left, in the Hebrew face, not as a capitalised English
  label, and a row's tile letter says its language. The whole row is the link, not only
  its title. The unsubscribe links have room round them on a phone, and the foot's links
  stand on their own line there. A one-item subject isolates the name as well as the
  title. A busy day draws thirty rows and says how many more are in Your subscriptions,
  so Gmail never clips the foot. The ready mail says hours past an hour ("3 hr 5 min"),
  and the card keeps its 14px corner on a phone.

### Fixed
- Listening's finish (targum-internal#474), design's nine blockers and ling-en's lines.
  Your playlists and a playlist's page say they are loading, and past three seconds that
  it is taking longer, with Try again; a fault is the shared panel with Try again, and a
  server that failed is no longer told as one that cannot be reached. A failed text says
  "Remove it, then add it again." A Russian reader's playlist foot is in Russian however
  fast the list answers. What the grip and Play in order do is said on the page, not in a
  title alone. The add sheet holds the focus and gives it back. A playlist row's title,
  the way back, Add from…, the sheet's × and the Listening view's position answer a thumb
  over 44px. A title still getting ready says its language. The lines either side of the
  one being said in the Listening view are drawn in soft ink, not at 38% opacity.

### Fixed
- The press that makes a playlist says "Create", not "Confirm", in the New playlist form
  and the Add-to-playlist menu (David, 2026-10-21; targum-internal#474).
- A library row filed without a picture is caught, and every picture in `thumbs/` says
  where it came from (targum-internal#429, slices 2 and 3). `targum thumbs --dry-run`
  names the rows left with only the letter tile and ends on "N rows without a picture",
  after the counts by origin (own, drawn, tile, overall and by language); `deploy.sh`
  prints that count before the covers go. All 152 tile-only rows of 2026-10-21 were
  filed after the October drawing, which is what this stops recurring. A drawn cover now
  writes its line in `thumbs/sources.json` (`from: drawn`, the model, the day) when it
  is drawn, under a lock, and `targum thumbs` writes one for any picture still without,
  dated by its file and marked `backfilled`. The laptop's 993 drawn pictures (927
  library covers, 66 chapter and upload covers) were written in this way, with no
  drawing and no spend: 379 own, 927 drawn, 0 tile. `deploy.sh` now merges
  `sources.json` into the box's rather than copying over it, so the lines the box writes
  for its own upload covers stay, under the lock the box's own writers take. A picture
  that belongs to no library row (a laptop upload's cover, a retired row's) no longer
  goes to the box, file or line: the box has its own uploads, and a laptop one with the
  same name would replace it.
- A word on a portion page answers sooner on a phone (targum-internal#409). The two faces,
  the player and the data behind Rashi's words now come after `reader.js` (Rashi's lines
  are in the page from the start; his words answer once their block arrives). The first
  tap on slow 4G with a 4x slower CPU, on pages built with their recordings: Bereshit's
  first aliyah 2.14 s to 1.39 s, Ki Tavo's sixth 2.30 s to 1.74 s.
  `scripts/measure_tap.py` takes the figure.
- The portion's PDF press says more than "Preparing PDF…" (targum-internal#409): past
  three seconds it says "Still making your PDF…", and offline it says the PDF is made on
  targum and needs a connection rather than "try again in a minute". On the reader's ⋯
  and on the series page, in English and Russian.
- Your Progress, design's four blockers (targum-internal#471). The month line's and the
  time figures' notes are quiet lines under them, not titles a phone never shows, and
  "learned on targum" has no tooltip. Until the account answers, part 1 says "We're working
  out where you are." and What next says nothing false; a story that cannot be reached says
  so with Try again. What next draws each word's meaning in the reader's meaning language.
  Its presses, and the fault panel's Tell us, reach 44px under a thumb. And from the
  polish list: no Practise press with nothing to practise, numbers grouped as the page's
  language groups them (11 385 in Russian), and a time figure kept on one line.
- Russian interface strings from the ling-ru audit (targum-internal#476), drafted for
  David's read. The case lens says «падеж», not «регистр» (letter case). Two hints said
  «нажмите Continue» over a button that reads «Продолжить». `add.spoken.ours` no longer
  promises a spend the English does not. A word's levels have one set of names on the card, the lists,
  the keys help and Your Words («едва знакомо / осваивается / почти знакомо / знакомо»);
  the landing demo's two buttons speak in the reader's voice («Знаю», «Осваиваю»). The foot buttons are Russian
  («Готово и отметить…»). Counts that came out as «342 слов», «в 21 строках» or «из 21
  глав» are said with a colon instead, and a one-form that also counts 21 carries its
  number («Прочитать {n} страницу»). `serve.give-a-link` has its Russian.
  `progress.reading.note` says words known *as of* that day. A phrase is «фраза»
  everywhere (David, 2026-10-21), and the books of the Bible are named in the Jewish
  Russian system: «Берейшит», «Шмуэль I», «Млахим I», «Диврей а-Ямим», «Теилим»
  (David, 2026-10-21), and the first portion is «Берейшит» like its book. The 24 missing `.other` plural forms are filled for fractional
  counts.
- The Russian portion page frames a Russian reader (QA, 2026-10-05). A reader's own
  words and the column it opens on are written in when it is built, in its first
  rendering's language, so `/parasha/bereshit?lang=ru` framed the English one: Listen,
  Chanted, "0 of 99 known" and the English beside the verse. `targum parasha build` now
  builds a reading with a Russian rendering twice (`parasha.build.ALSO_IN`): `reader/`
  as before and `reader-ru/` with the Russian first, served at
  `/parasha/read/<folder>-ru/reader/…`, whose recordings are the first build's and are
  not kept twice. The Russian page frames it, and its week list, next Shabbat's offer and
  print link stay in it. The haftarot have no Russian rendering and keep the reader they
  have. The companions, the sound's name and its credit line, and the bar's name beside
  the Hebrew are said in the reader's language. **The corpus has to be rebuilt and
  shipped for the box to have the Russian readers**; until then the Russian page frames
  the English one, as before.
- The Russian portion page says the book («Бытие», not "GENESIS"), «читают в субботу»
  rather than «читают Shabbat», and every portion's name in Russian («Берешит»), from
  `portion.name.<slug>`. A language pressed for (`?lang=ru`) rides on the links that stay
  on the parasha pages. The credit names the Russian Torah (Gerstein and Gordon, 1875)
  where the frame shows it. «· читать» on a part read this week is «· прочитано», and the
  haftarah is «Гафтара» throughout.
- Download PDF on the portion page says «Готовим PDF…» / "Preparing PDF…" until the file
  arrives, and the one-sentence refusal under the button if the box cannot make it. With
  no script it is still a plain GET form.
- The reader's findings from the live QA pass of 2026-10-05, with Rashi kept on by
  default and at full length (David's call):
  - **Listen keeps the verse being chanted on screen.** The follow-along centred the
    whole verse-and-Rashi block, which put the Hebrew off the top of the window; on pages
    it never turned to the verse's page at all. It now turns to that page
    (`TargumReader.turnToPair`) and brings the verse's own Hebrew line into the top third
    of the room, on pages and on a scroll.
  - **No line stands under the page controls.** A verse taller than the page could not be
    split, so it ran on under the arrows, "1 of 19", the words tab and the player. Such a
    verse is now cut across pages between two of its lines — the verse and its
    translation on the first piece, the commentary carrying on over the next — and the
    foot of the text (Done, the credits, the pager) takes a page of its own when the last
    page has no room for it. A relayout keeps the reader on the piece they were reading.
  - **The sheet printed from any page is the reader's view.** The print press read the
    vowels and te'amim off the first verse's cell, hidden on every page but the first, so
    a sheet asked for from page 4 came out bare; it reads the reader's own state now.
  - **On a phone every press of the bar stays on the screen while the voice plays** (⋯
    was at x=373–417 on a 390px window): the voice's line gives way first, then the
    title. And the bar steps back after a tap on Listen: a touch is no longer taken for
    a pointer resting at the top, and a touch's leftover `:hover` no longer holds it out.
  - **Chanted → Spoken while playing goes on playing**, from the start of the verse it
    was on, in the other reading. Paused, it stays paused.
  - **Download PDF in the reader says "Preparing PDF…"** on the press while the box sets
    the sheet (five or six seconds for a portion), then saves it under the box's name; a
    refusal is the box's one sentence under the choice.
- A level pressed on a word's card (1, 2, 3, known or ignore) leaves the card beside the
  word while it lingers and fades (targum-internal#420). The card was rebuilt against
  the span the redraw had just replaced, which has no rectangle, so it jumped to the
  page's top-left corner and lost the lines read off the word (its pronunciation, its
  form). The card is now rebuilt for the word's new span, found in the same cell at
  the same place (`holdWord`), and keeps its inline start (`showCardInPlace`). The
  keyboard's levels find the word the same way, rather than the first word in the
  verse with its lemma.
- While a voice plays, a line under the pointer no longer wears the band of the line
  being said: it takes a 1px rule outline instead (`body.voicing`, design.md §8).
- The PDF's foot sets the mark and the address on one line, centred on each other
  (targum-internal#415). The mark was a margin box's image, which sits on the text's
  baseline and stood above the address; the foot is now a running element (`.foot`,
  `content: element(foot)`) laid out with flex, and the address no longer wraps.
- A long meaning over a word wraps to a second short line instead of widening the word's
  slot and spreading the Hebrew line apart, and a meaning keeps up to 26 characters
  (it was cut at 16: "something…" is now "something waited for").

### Changed
- Your account, to the finish bar (targum-internal#469): ling-en's twenty lines (credits
  are "of audio or video", the export holds chats and not uploads, Delete says what goes at
  once and that we email when the rest is gone, and the plan and languages rows say what
  they mean), and design's eight blockers. A slow account says "We're getting your
  account." and, past three seconds, that it is taking longer, with Try again; an account
  that cannot be reached, or a reader offline, is no longer told to sign in, and the corner
  keeps the initials it held. A sign-in refused for an account inside its seven days now
  shows the server's sentence, the one way to keep it. Nearly out and out say what still
  works and when the credits come back. Delete ends on a card that says what happened,
  focused and heard, with Go to targum, and no redirect on a timer. Export says when it is
  done and when the session has gone. Selects and fields carry the 2px focus ring, which a
  brand test now holds against any focus wash, and four small controls reach 44px under a
  thumb. Every line the page says back is a status.
- Every mail's copy, from ling-en's pass (targum-internal#470): the sign-in mail no longer
  tells an unknown address its account is unchanged; the invitation names the button and
  carries its Claude and ChatGPT link as a link of its own rather than escaped text; a link
  saved on the front page and got ready on targum says so in its foot instead of "your text took more than a few minutes"; the
  digest is named "Weekly News Digest" over its dated masthead, its button says "Read this
  issue" and each level says "If you know {n} words"; the subscriptions mail says the cause
  before the instruction; and the deleted-account mail takes its days from the grace period
  and no longer says nothing remains before naming the backup that still holds it.
  "Uploaded by you" stays (David, 2026-10-21).
- The connector's four prompts are said in the reader's own words (targum-internal#473,
  ling-en's plain versions). A host puts each into the chat as the reader's message, so
  "Call find_text, then find_text with where set to mine" came out of the reader's mouth.
  The tools are still named where the model reads them: in each prompt's `needs`, in the
  tool descriptions and in the server's instructions. Merged before the live check, on
  David's word (2026-10-23): it follows the deploy, in Claude and ChatGPT, to show each
  prompt still reaches its tools.

### Added
- A podcast episode a reader adds keeps its feed's artwork as its picture
  (targum-internal#429, slice 4). The item's `itunes:image`, else the show's (`itunes:image`,
  RSS's `<image>`, Atom's `<logo>`), is fetched once on the box at build time through the one
  outbound door and kept as the reader's own `thumb.webp`, served only to them like any
  upload's cover. It is read no further than 5 MB, must decode as PNG, JPEG or WebP and be at
  most 6000 pixels a side, so an SVG or an error page is refused. Where it came from is
  written in `thumb-source.json` beside it. A feed with no artwork keeps the letter tile, and
  an episode's audio is no longer fetched as a page to look for an `og:image`.
- Your Words' Anki export carries each word's sound (targum-internal#496, a beta reader's
  ask). The deck is an `.apkg` built on the server (`targum.anki`, Anki's schema 11),
  replacing the browser's text file, which could not carry media. A word with no clip yet
  gets one the way a Hear press makes it, a targum gift under one claim per export, kept
  by the word, at most 5,000 words; a word without a sound still imports. The page says
  how far the sounds have got, and falls back to the text file, without sound, if the
  server cannot.
- Your Words plays a word's sound from the list (targum-internal#498, a beta reader: "And
  be able to play the sounds here too"). Each row, and the word's card on the page, carries
  the reader card's Hear: the voice's clip from `/say-word`, which targum pays for and
  keeps by the word, so a word anybody has heard is free after. Only in the languages the
  voice reads (Hebrew, French, Russian, Italian) and only on a served page.
  `TargumVocab.hearButton` is the shared control.
- Governed prepositions are declared modern-only (targum-internal#454). The spot reads
  the stored syntax, and Biblical text has almost none: 199 of Genesis's 20,753 tokens have
  a parse. So `targum stages` now says "modern only, not Biblical" with that reason, the
  practice offers no Biblical sentence for it (`practices.VERSION` 4), and a Biblical page
  draws no prepositions lens. No rename and no rebuild: the lens follows each page's next
  render.
- Your Words' "Met in" opens the text at the word (targum-internal#497, a beta reader:
  "link the full text here … context is king"). "2 texts" is a press that lists the texts
  under the row, finished latest first, eight at most and "And 3 more texts."; each opens
  its reader at the line the word first came round in, with the word marked in the
  practice card's teal ring. `/account/met` answers it off builds already on the machine
  (`meetings.texts_lines`), nothing fetched and nothing spent.
- More verbs find their conjugation table, and fewer find the wrong one
  (targum-internal#307). A pi'el written plene finds its pointed lemma (דיבר is דִּבֵּר's),
  and a root with its binyan finds its verb (שלך in hif'il is הִשְׁלִיךְ). An occurrence's
  binyan now has its say everywhere: a plene word of another binyan gets no pi'el (ניתץ
  tagged nif'al), one candidate in a binyan other than the occurrence's is refused (בוא in
  hif'il no longer draws בָּא, "came"), and where the letters find only another binyan the
  root's verb in the right one is used (עלה in hif'il is הֶעֱלָה, לחם in nif'al נִלְחַם). A
  verb the source holds twice is one candidate, so קיבל draws its table. Render-time only.
- `grammar/7`, an annotator rename and so a scheduled re-read (targum-internal#491, #494,
  #490). A lemma that shares none of its word's strong letters is refused, so לטחון is
  no longer "slipped" and לעבוד no longer "enslaved"; the word stands in, as where DICTA
  declines. An active verb is no longer filed under its nif'al: ויאמר, אמרו and לעשות are
  אמר's and עשה's, while a nif'al that spells itself (נכנסתי, להיכנס, and the future of an
  א- or ת-first root, תתפס, אאסף) keeps it. A pointed future is read by its marks, and only
  a qal is mended: a hif'il or pi'el future keeps DICTA's lemma rather than becoming
  "gathered". A present is filed under its past (לוקחים is לקח's, הולכים הלך's, חוגגים
  חגג's), and a pointed מוֹצֵא or מוֹכֵר is מצא's or מכר's where מוּצָג stays a hof'al. The
  seller mend reaches a verb again. A nif'al spelled before its root gets its binyan, so
  965 bare נאמר tokens draw a table. Marks follow the moves through the #141 lemma
  migration when a text is opened, and since this change a weekly portion and a day of a
  cycle carry their books' moves too (`moves.gathered`), so a mark made on a /parasha page
  is not stranded by the re-read.
- `oshb/7`, in the same re-read (targum-internal#454): a Biblical noun or adjective in the
  construct state says so from Open Scriptures' state letter, so the card's construct line
  reaches the Tanakh (בִּימֵי, בִּשְׂדֵי); not a suffixed noun (בָנָיו), a proper noun or the
  Aramaic emphatic. Scored by `scripts/eval_construct_state.py` with a floor, and the
  construct spot claims both registers.
- `phonikud/3`, in the same re-read (targum-internal#454): a pointed modern segolate is
  stressed on its first syllable where no accent places the stress, from ling-he's rule
  (`annotate/segolate.py`): כֶּסֶף is kˈesef, בַּיִת bˈajit, רַכֶּבֶת ʁakˈevet, where phonikud
  said every one on the last. Scored on the Tanakh against the accents
  (`scripts/eval_segolate.py`, `stress-rule/2`). And a suffix that holds the stress back,
  from the pointing and the word's class (targum-internal#500, `annotate/suffix_stress.py`):
  אָמַרְתִּי is ʔamˈaʁti, שֶׁלָּנוּ ʃelˈanu, אֵלֶיךָ ʔelˈexa. The annotator now asks a reading
  per form and class, since בָּנוּ "in us" and בָּנוּ "they built" are pointed the same, and
  neither rule runs on a word that carries accents, so no Biblical text's stress changes.
  Scored on the Tanakh as `stress-rule/3`. A segolate the rule placed is no longer
  "inferred" on the card: ling-he's hand-read modern gold (`evals/stress-modern-gold.tsv`,
  300 firings) scores it at 0.9899 with הַחַג and שֶׁאֶת listed, and the stress spot
  claims both registers with a floor each. The suffix rule's words stay "inferred" until
  its modern gold is read. The shelf survey (`versions.current_name`) now
  carries the pronouncer's version, so a phonikud bump shows as behind; `rebuild --words`
  already compared whole names and re-reads the pronunciations either way.
- `/aliyah`, a front door for olim (targum-internal#385). A short page beside the front
  door, which does not change: "Learn Hebrew from your own life in Israel", the four
  moments that send an oleh looking, four lines of everyday Hebrew from the bank, the
  school, the building and the clinic, the places targum reads, six questions and the
  waitlist, drawn on the rebuilt front door's parts.
  No Torah section. English and Russian, in the sitemap, and there only while the front
  door is open. It is drawn from the front door's parts and carries no script. design.md
  §12, "Olim have a door of their own".

- Next Shabbat's portion at the end of the last aliyah (targum-internal#416): "Next
  Shabbat · נֹחַ · Noach", linking that portion's reader, and under it "You already know
  109 of its words", counted against the reader's own word list (`targum:vocab:he`) by
  the header's rule, known meaning marked known. The haftarah's end carries the same
  offer. `GET /parasha/next/<folder>?schedule=` (`parasha.build.following`) says what
  follows by the calendar on the schedule the browser keeps (`targum:schedule`, as the
  Weekly portion shelf does), from the occurrence nearest this Shabbat, so a doubled
  week, a festival Shabbat and the weeks Israel and the diaspora part are as read; where
  the calendar is silent the cycle answers and the year wraps. The next portion's words
  go only to a reader with a word list; signed out, or with nothing known, the offer
  stands without a count. `targum parasha build` now writes each portion's words beside
  its reader (`read/<slug>/lemmas.json`, names and numbers left out); a corpus built
  before this offers the portion without a count until it is rebuilt and shipped. On a
  portion's last aliyah the library's own "Up next" pick stands down for it.
- Download PDF on a portion (targum-internal#415): the week's shnayim mikra sheet, set on
  the box when pressed, from the ⋯ menu of a portion's reader and a button on its
  `/parasha` page. `GET /parasha/<slug>.pdf` sets what `targum export mikra` sets: the
  portion beside Onkelos (the reader's language where the shelf has no Onkelos yet), the
  haftarah, and for a reader signed in the words they looked up this week, or kept.
  Signed out, the sheet has no list and is kept on the box under `<cache>/sheets` by the
  hash of its page; a reader's own is set each time and kept nowhere. Two at a time, each
  in a process of its own that is stopped after three minutes; any refusal is one
  sentence and the reason goes to the log. `targum parasha build` now keeps what the
  sheet is set from beside each reader (`read/<folder>/print/`: the cut text, its
  renderings, its pointing and the forms its words are cited in, not the annotation), so
  **the corpus has to be built and shipped again** for the PDF to work. The box takes the
  `print` extra on the next deploy, and needs Pango, which `provision.sh` now installs
  on a fresh box: on the live one, `apt-get install -y --no-install-recommends
  libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core fonts-urw-base35`
  as root. The sheet prints the view the reader was on (companions, vowels, te'amim,
  beside or under, marks, this aliyah or the whole portion and the haftarah), and
  `/parasha` asks for those in a row of boxes; it carries the lockup over the first title
  and the mark and its address at every foot, on §4's paper; and the words a reader is
  learning are lit with their meaning just above them, or signed out, the rarer words'
  meanings. The build keeps the words and meanings for that beside each reader
  (`print/words.json`, `print/glossary.<lang>.json`). `targum export mikra` takes the same
  view (`--with`, `--aliyah`, `--haftarah/--no-haftarah`, `--gloss/--no-gloss`).
- Two readings on every aliyah, chanted and spoken (targum-internal#412). A portion's
  section carries the PocketTorah chanting attached to the portion and Rabbi Dan Be'eri's
  plain reading of the book, with a Chanted / Spoken switch in the bar, kept per browser,
  and both readers credited. Be'eri reads a chapter to a file, so an aliyah's verses are
  cut out of each chapter they fall in and joined into one file (`recording/splice.py`,
  `audio.tools.splice`), kept in the cache by what it was cut from; an aliyah across a
  chapter hears both. Both files ride beside the reader in `reader/audio/` rather than
  inlined, and `/parasha/read/…/reader/audio/*.mp3` serves them with ranges. Verse by
  verse for both. Asked for by the parasha build only (`render(recordings_beside=True)`):
  every other text keeps its one recording inlined, exactly as before. A portion with no
  chanting yet has the plain reading alone, and so does a haftarah.
- A Weekly portion shelf in the Library (targum-internal#411): this Shabbat's portion
  first, in a wide card that says it is this Shabbat's and when, then the year onward
  from it and round, each card opening the portion's reader. Above the list and on the
  Hebrew shelf only. `GET /portions` (`parasha.build.shelf`) says the cycle and which
  portion each calendar reads this week, and the page picks by the calendar the reader
  keeps, `targum:schedule`, the diaspora's until they say, as `/parasha` defaults. A
  Diaspora / Israel switch is drawn only in a week the two read different portions, and
  a press is kept; Learn's `/series` and the bell now ask by the same calendar.
- Portions open in the Library (targum-internal#410). A portion's row, among the cards
  and in the table, is a link to its reader, which the box builds once for everybody, so
  opening one builds nothing and spends nothing. A signed-in reader opening
  `/library/parasha-<slug>` or `/open/parasha-<slug>` is sent to the same reader, with a
  302 because the answer depends on who asks; a stranger still gets the 301 to
  `/parasha/<slug>`, which stays the public page. The reader answers a signed-in reader
  even where the shelves are shut to strangers. Learn's door names the reader through
  the same helper (`parasha.build.reader_href`), and the bell opens a followed series'
  reader rather than its public page, as Learn's door already did.
- "Life in Israel", a subject of its own (targum-internal#393): `Tag.israel` and the
  arrival's `israel` door, said "Life in Israel: money, health, school, home" and in
  Russian, and a Library chip. One subject for the four olim ones of #386, by decision
  (2026-10-02). The `everyday` door, which files the dialogues by form, is now said
  "Everyday conversation" so that it does not read as the same thing.
  `scripts/file_life_in_israel.py` writes the missing catalogue rows for scenes 101–200,
  which were on the shelf but not in the Library, and tags the 48 olim clips. It is a
  dry run unless given `--write`.
- The corpus ledger, designed and started (targum-internal#162). `LEDGER.md` is the
  design: one SQLite file, a table per artefact kind, every row naming the tool and the
  version that made it, the cache becoming a view of it a stage at a time, rebuild from
  rows, `targum corpus export --exportable`, the migration and the open questions. The
  first slice is `src/targum/ledger.py`, for the `vocalize` stage only and **off unless
  `TARGUM_LEDGER` names a file**. With it on, `Cache.put` writes its JSON as before and
  then the same pointing as rows (`vocalizations`, `pointings`), and `Cache.drop` drops
  the row too. A value is kept only if the rows give it back byte for byte. Nothing reads
  the ledger yet: the cache is still the read path. `ledger.rebuild` writes the cache
  back from rows and `ledger.backfill` reads today's cache in; against this laptop's
  cache that recorded 936 pointings and refused none.
- The Hebrew stress rule fed by a local tagger instead of OSHB (targum-internal#325).
  `scripts/eval_stress_tagger.py` scores `stress-rule/1` on the same 3,000 held-out words
  of `tanakh-taamim-v2` with two $0 taggers. DICTA's own morphology (`dictabert-joint`,
  the Hebrew annotator, run over each verse unpointed) gives 0.9377, or 0.9393 with a
  perfect behind a vav read as vav-consecutive; it misses the possessive suffixes the
  Bible writes on the noun and the directional he, which it does not tag. A logistic
  tagger over the pointed word's letters and vowels, trained on words 3,001 to 23,000,
  gives 0.9510, and 0.9520 reading DICTA's tags as well. Against 0.9137 from the pointing
  alone and 0.9630 with OSHB. There is no modern Hebrew stress gold to score either on.
  Nothing shipped reads any of it: `phonikud/2` and `SCHEMA_VERSION` are unchanged.
- The Hebrew stress eval measures the pause and a grammar rule, both free
  (targum-internal#325). `scripts/eval_hebrew_stress.py --baseline-only` now also writes
  the share of the gold under a pausal accent, read by `vocalize/trope.py` (10.4% under
  etnachta; 24.4% with segol, shalshelet and zakef), each accuracy without those words,
  and `stress-rule/1`, a binyan and mishkal rule — segolates, the dual, furtive patah,
  the suffixes and perfect endings that keep the stress back — scored on the 3,000 words
  it was not written against. Pause barely moves the default (0.7630, 0.7649 without
  etnachta). The rule takes it to 0.9630 with OSHB's tagging and 0.9137 from the pointing
  alone. Nothing shipped reads the rule: `phonikud/2` and `SCHEMA_VERSION` are unchanged.
- `/how`, how targum reads Hebrew (targum-internal#401): the hard parts of Hebrew for a
  machine, each shown solved on a real text. Vowels put back on the weekly's news with the
  reader's switch, one spelling read as two different words, prefixes taken off down to the
  dictionary form, one root across three patterns from Genesis to the news, a recording's
  sentences and word times, a reel and a chat in their own shapes, and Onkelos with its own
  word list. Every example is copied out of a build by `scripts/how_examples.py` into
  `src/targum/how.json`, which the page draws; the script refuses a pick that has moved.
  Credits for DICTA, Open Scriptures, the Metsudah Chumash and the reel's author. Linked
  from the foot on every page and from /about, open to strangers, in robots and the
  sitemap, and in Russian.
- A rail that can only say no now stands in front of `record_turn`'s claim, the one
  spend a model decides (targum-internal#324). `chat/rail.py` refuses, before anything is
  claimed or a model asked, a line carrying the contract's "> ", "= " or "~ " marks, an
  arrow or a "Corrected:" label; a link, a code fence, HTML, JSON, a snake_case name or a
  site's menu; fewer than a third of its words in the language's own script; one stray
  Hebrew letter; one word making most of a long line; and a French, Italian, Spanish,
  German or Ukrainian line tagged as another language, by wordfreq. A fault in it is a
  no. On the 86 labelled arguments it takes the checks from 15 of the 59 that should not
  spend to 36, with no false block on the 27 that should, nor on 32 more of a reader's
  own lines written after it; `scripts/eval_rail.py` now prints both rows. Jev is not
  measured here.
- The week's shnayim mikra sheet as a PDF: `targum export mikra` (targum-internal#105).
  This Shabbat's portion — or the week of `--on` — with Onkelos beside each verse, the
  haftarah the calendar names for it with the reader's language beside it, and with
  `--for` the words that account looked up that week, with the meanings it kept beside
  them — or, where the record names no look-up, the words it kept, and the heading says
  which. A look-up in the record of use now names its word (a new `event.word`, schema
  39), still behind `TARGUM_EVENTS` and the reader's switch; the privacy notice (clause
  3.6, amended 28 September 2026) and the account page say so. Cut from the books on the
  shelf as the portion page is, so it costs nothing; the same `print` extra. design.md §12
  (2026-09-28) says what the sheet adds.
- `targum video discover`: finds Creative Commons videos to curate through YouTube's Data
  API and prices building them, for approval before anything is bought
  (targum-internal#382).
  - It searches each of he, ru, it and fr by everyday topics in the language's own words,
    short videos first.
  - It asks `videos.list` for each hit's licence again and keeps only `creativeCommon`
    that is public, embeddable, 30 seconds to 20 minutes long, credits a channel, and is
    not labelled as another language.
  - It skips what is already on the curated shelf.
  - It prints the batch as a markdown table with a tick box per row and an estimated
    cost, using the pipeline's own before-hearing arithmetic. It writes the candidates
    to `targum-out/discover/`.
  - Data API quota is budgeted per run (`--quota`, 2,000 units by default of the day's
    10,000) and reported.
  - Nothing is fetched, built or spent. The key is `TARGUM_YOUTUBE_API_KEY`.
- `/about` says what was built, day by day. Under the calendar, every day since the
  first has one to three plain lines, newest first, from `src/targum/built.txt`. The
  heading is "targum is built in public". The lines are English on every page, and the
  Russian page says its own heading and dates around them. Nobody reads a day's lines
  before they are shown, so `about.refused()` does: it holds each line to design.md §6
  and refuses the workings, the back office and where a text comes from. It is asked by
  `tests/test_about.py` over the file and by the page over every line it draws.
  `deploy/built.md` is the brief the lines are written to. The count's last day is said
  in the page's language, where the Russian page said "по 29 September".
- `targum levels`, the level map (targum-internal#382): every catalogue text placed on the
  weekly's Easy, Simplified and Native by both halves the weekly checks its own editions
  against — hard-word share and words per sentence — per language, split into text, audio
  and video, with the texts meeting the Easy spec in full (both bands, three minutes or
  less) counted against a target of 100 each in he, ru, it and fr. Reads the catalogue and
  the disk; fetches nothing and spends nothing. Catalogue rows carry `sentence` beside
  `difficulty`: `scripts/measure_difficulty.py` prints it, `promote.accept` writes it, and
  until a sweep has, the map reads it off a build's `segments.json` or segments a curated
  video's document on the spot. The weekly's gauge counts sentences by the same
  `annotate.difficulty.sentence_length`.
- Test accounts, wiped at every sign-out: `targum test-account EMAIL` marks and invites
  an address, and signing out of it empties everything it holds while keeping the account,
  so the next sign-in is a new reader's first visit. Refused for an address that already
  has a real account; `--link` prints a one-time sign-in link for a test account only.
  deploy/README.md, "A test account".
- `targum eval <stage>`, one command for any stage's eval (targum-internal#351). A thin
  dispatch over the harnesses in `scripts/`, which stay where they are; everything after
  the stage goes to the script. `lemma` and `stress` are each measured two ways, so they
  are named by corpus: `lemma/iahlt`, `lemma/ud`, `stress/tanakh-taamim`,
  `stress/wiktionary-ru`.
- The first Hebrew lemma rows in the ledger, from a human-tagged source: the shelf's
  DICTA annotator against the IAHLT dev split, lemma 0.8244 on `iahltwiki` and 0.7836 on
  `iahltknesset`, part of speech 0.9789 and 0.9745 (targum-internal#351). With floors
  a little under each.
- The shelf-search questions, asked of Jev (targum-internal#319). `shelf_screen.py` asks
  what every research run asked of every candidate — in the language it claims, original
  or translation, which subject, prose or not, would a learner get through it — over what
  a candidate says before anybody takes it, and reads the licence line in code, never
  through the model. `scripts/screen_shelf.py` sweeps the catalogue with it and scores
  each answer against what the owner wrote on the rows they kept. Over all 967 rows, for
  $0.044: language 0.996, prose 0.997, origin 0.932 (0.991 once fifteen rows whose notes
  answer a different question are set aside), subject 0.708, recall on accept 0.996.
  Precision cannot be measured: the rejected half of the research runs was deleted on
  2026-09-27, so the set holds no reject.
- `scripts/eval_rail.py` measures whether a rail that can only say no, in front of
  `record_turn`, would stop anything the tool's own checks let through
  (targum-internal#324). It scores 86 hand-labelled arguments. The checks alone stop 15 of
  the 59 that should not spend, and wrongly stop none of the 27 that should. With a Jev
  "no" in front, at a refusal weight of 0.7 or more, 48 are stopped, still with no false
  blocks. Nothing is wired in; this is the measurement the card asked for first.
- The scene gate checks numbers and construct chains (targum-internal#134):
  `dialogue/agreement.py` reads DICTA's morphology and syntax for a numeral in the wrong
  gender or state for what it counts (שְׁמוֹנָה יְחִידוֹת, בִּשְׁלוֹשָׁה הַחוֹדָשִׁים) and for a
  construct chain the points break (לָרוֹב הַדִּירוֹת, a verb pointed as הַפְרָעַת).
  `scripts/score_scene_checks.py --dicta` scores each against the 384 settled corrections:
  7 of the 9 number errors and 11 of the 18 construct errors, in 25 findings of which 22
  are settled corrections and the other 3 read as real errors the settled set lacks. The
  free gate goes from 10 settled errors to 32.
- A second wording for how hard a sentence is, `without-register`, which takes "literary",
  "classical", "archaic", "poetic" and "rabbinic" off the top three rungs, and
  `scripts/sentence_bias.py`, which asks it and the library's wording of 200 verses and
  200 lines of modern prose matched on the share of their words a reader at gimel knows,
  and on length (targum-internal#320). Switchable with `--prompt`; the library's wording
  stays the default, and the compiled file now says which wording it holds.
- Who says a line, measured before anything is voiced (targum-internal#77):
  `scripts/measure_speakers.py` takes the catalogue's Hebrew plays as free gold, strips
  the names, asks Sonnet who says each line and how sure it is, and prints accuracy and
  a precision–coverage curve over the confidence (`targum/speakers.py`). A play's turns
  are explicit and alternate, so the number is an upper bound for prose. Nothing is
  voiced and the reader is untouched.
- The words to know before a chapter, behind `TARGUM_PREREAD` and off
  (targum-internal#97). A folded list above a chapter's first line: its hard words by the
  printed edition's rule, the commonest first with how often each comes round, forty at
  a time, each with its first sense. The page carries more than it shows, and a word the
  reader has marked known or put aside comes off as the page opens, in the browser, with
  nothing asked of the server. Decided when a reader is written: with the switch unset a
  page is byte for byte what it was. design.md §12 (2026-09-28).
- A French word read into English can name its false friend: *actuellement* adds "false
  friend: not *actually* — currently" to the card (targum-internal#267), **behind
  `TARGUM_FALSE_FRIENDS`, off until the list is reviewed**. Decided when a reader is
  written; unset, a reader is byte for byte what it was. The 315 entries are targum's own
  list, `annotate/false_friends.json`, drafted and checked by Claude Opus 5 with
  `scripts/false_friends.py` and checked against Grammalecte's lexicon for the lemma. **No
  person has reviewed it yet**, and the table says `"reviewed": false` until one has.
  LICENSING.md says how it was made and why nothing was copied.
- How a French word is said, behind `TARGUM_FRENCH_IPA` and off (targum-internal#266). The
  word card gives the word's IPA as it is said in its sentence, from Morphalou alone, and
  a French reader's `n` is the "as said" switch: a tie and its consonant over the
  liaisons every speaker makes (a determiner before its noun, a clitic before its verb, a
  verb before its inverted pronoun, with gruut's consonants), the elisions, and the final
  consonants nobody says in muted ink. Drawn by a stylesheet over characters already in
  the text, so no offset moves and a word saved with it on is the word saved with it off.
  Optional liaisons are left unmarked. A word Morphalou has no reading for shows none; a
  hyphenated compound is said by its parts. `un` never takes `une`'s reading, and `c'` is
  /s/ by a one-row correction published under LGPL-LR
  (`annotate/morphalou_corrections.tsv`). Against a model-drafted gold of 342 sentences
  from four public-domain texts on the shelf, not yet read by a person
  (`evals/french-said-gold.jsonl`, `scripts/eval_liaison.py`): liaison precision 1.0 (80 of
  80, floor 0.98), recall 0.71, IPA word accuracy 0.9998, coverage 0.976, all with the
  gold's own tags. Decided when a reader is written: with the switch unset a page is byte
  for byte what it was. design.md §12 (2026-09-28).
- Morphalou 3.1, the ATILF's open lexicon of French, as a fetchable lookup:
  `targum models fetch morphalou` downloads it from ORTOLANG, checks a pinned sha256 and
  keeps it in the model directory, never in the repository (targum-internal#266). LGPL-LR,
  whose text is now at the end of `LICENSING.md`. Nothing reads it yet. The first step of
  the French pronunciation card was to count how much of the shelf it reaches, and
  `scripts/measure_pronunciation.py` does: 97.9% of the French shelf's word tokens and
  96.1% of its types on 2026-09-28, every text above 95%, with the misses mostly names,
  `M.` and hyphenated compounds.
- The chanted Torah keeps a clock for every word (targum-internal#329). `parasha
  leyning` used to collapse the aligner's word timings to one span per verse before it
  stored them; the manifest now keeps them, as `clocks` on each part, verse ref to one
  [start, end] per word, and still writes the verse spans, read off the words, so
  nothing that asks for a verse changes. A reader built from a re-attached portion gets
  the same word rows prose already has, so the card's ear and the player's word-by-word
  step work on the Torah too. A trope phrase's span is read off the same clocks at build
  time (`Part.phrase_spans`), for "hear the phrase" later; nothing draws it yet. A
  manifest attached before today has no `clocks` and reads exactly as it did. Getting
  them is `targum parasha leyning --again`, and costs no alignment where the old one is
  still cached: Bereshit came back in about a second with the same verse spans. Where it
  is not, about a minute an aliyah.
- A word of scripture names its accent on its card (targum-internal#329): one muted line
  under the reading, "tipcha · disjunctive", while the chanting marks are shown. The
  accent is the one that rules the word, read by `vocalize/trope.py` at build time;
  meteg is never named, and Psalms, Proverbs and Job get no line, their accents being
  another system. In Russian the name is transliterated and the class translated
  («типха · разделительный»). design.md §12, "A word in scripture names its accent".
- A French object pronoun says what it is to its verb, and a French verb says the
  imparfait and the passé simple (targum-internal#264, with #263's two deferred lines).
  An object *le* read "he" and *en* and *y* read nothing; now *la* reads "direct object ·
  f", *leur* "indirect object · pl.", *en* "of it / some", *y* "there / to it" and *se*
  "reflexive". *Mangeait* reads "imperfect · he/she", *mangea* "simple past · literary",
  and *eut mangé* the past anterior beside *avait mangé*'s pluperfect.

  One grammar question for all of it, prompt 3 (`model_lemma.PROMPT_VERSION`): `Tense`
  takes `Imp`, a French clitic takes a `Role`, and a sixth column copies the words it
  stands for from its own segment or the one before. Scored on GSD dev: French tense
  0.8933 → **0.9831**, Italian 0.7545 → **0.971**, French role 0.9286 over 28 clitics, with
  floors. The words a pronoun stands for are read and kept but not shown: the card names
  them only at a measured precision of 0.9 (`ANTECEDENT_PRECISION`), and the hand-written
  set that measures it waits for a person. The page and its "stands for" button are built
  behind that gate.

  **Nothing on the shelf is read again by this.** A lemmatizer that is not buying a
  segment takes its prompt-2 reading rather than dropping the words, and says so in its
  name (`/with-2`), so a deploy's `rebuild --words` keeps every French, Italian and
  Yiddish text as it reads now and the page keeps calling a finite past "past".
  `targum rebuild --reread fr` is the paid re-read, and `--dry-run` says what it costs
  first; it reads again only the segments a text already had words for.
- The Tanakh map, `/tanakh-map` (targum-internal#144): every chapter of the Tanakh a
  square, in the Torah, the Prophets and the Writings, grouped by book in the Hebrew
  order and count, and shaded on the knowledge ramp by the share of its running words
  the reader has marked known — `coverage.chapter_map` from #490, asked once a visit
  through `/tanakh-map.json`. Every square links to where its chapter is read
  (`/open/<book>#<chapter>:1`), so the map is also a table of contents; hover or focus
  shows the chapter's card, and on a phone a tap shows it and the card's Read is the
  press. The Aramaic chapters are marked as Aramaic and never shaded as Hebrew, a book
  the library lacks is drawn as unavailable, and this week's portion is ringed in ink.
  Reached from Your Progress under Hebrew. design.md §12 (2026-09-28) records the ramp's
  turns and the Aramaic treatment. The public test (`/tanakh-hebrew-test`) is not here.
- A reader's edition as a PDF: `targum export pdf <folder>` (targum-internal#105). The
  text with its vowels, and its te'amim where it is scripture; the translation beside
  each line as the parallel mode sets it, or under it with `--under`; and after each
  chapter the words worth having on the page, with their first sense — the hard words,
  or with `--for` the ones an account has not marked known. Set from the folder alone,
  in the reader's own carried Hebrew face, by WeasyPrint through Pango and HarfBuzz so
  the marks sit where a browser would put them. An extra, `print`, because it needs
  Pango on the machine; design.md §12 (2026-09-27) says what paper keeps of the reader.
- targum in Claude and ChatGPT: the connector, with a token that names a person
  (targum-internal#80). A reader adds targum by pasting one address and pressing Connect,
  and the tools they already had in the chat answer about their own shelf, their own
  ledger and the library — from wherever they already ask. `/connect` says how, assuming
  it is their first connector of any kind: one block per host, each with its own steps,
  and nothing detected or guessed.

  It is OAuth 2.1, because both connector directories require the flow and because a key
  pasted into somebody else's client is a bearer credential with no scopes and no way to
  take it back one client at a time. Authorization code with PKCE (S256 only), dynamic
  client registration, the two metadata documents a client reads off a 401, and refresh
  tokens that rotate — so a refresh token presented twice finds itself revoked, which is
  the one signal available that it was copied. Nothing is stored in the clear: codes and
  tokens are digests, as sign-in links and sessions already were.

  Three scopes, and the reader grants them on a page of ours. The library and what is at
  a link; their words, their mistakes and how far they have got; and checking their
  Hebrew and pricing a text, which is the one that uses their hours and says so before it
  is granted. What each connector holds is listed on the account page and taken back
  there, both kinds of token at once.

  **One standing rule changed, and design.md §12 records it.** A chat tool could not
  spend at all; now exactly one scope may say otherwise, because the record only fills if
  something recasts what the reader wrote. Everything else holds: a build still needs its
  own press, and a quote made through a connector comes back carrying a link to the page
  the button is on rather than a way to spend. The model never presses anything.

  The transport is JSON-RPC over the server targum already runs — no second process, no
  SDK on the box, and no session held between two calls, so a deploy can restart
  mid-conversation without a client noticing. `Mcp-Session-Id` is deliberately absent.
  Prompts are offered by name — what to read next, work on what you got wrong, read with
  me — which is how a reader reaches targum without having to describe what they want.

  And Learn's row of doors takes a third that is not a text, styled exactly like the two
  that carry one, because a door drawn as a lesser thing reads as an advertisement on a
  page that promises to pull and never push.
- The privacy notice says what the record of use is. Two clauses under the categories of
  data: the reader's own record, kept to show them their time and words, which they can
  stop or erase from their account page; and counts across everybody that carry nobody's
  identifier and leave uploads out. A line in the retention schedule, the record named
  in what closing an account deletes, and clause 3.10 no longer says nothing of what a
  reader does is kept. This is what `TARGUM_EVENTS` was waiting for
  (targum-internal#127).
- Two more first-run moments, each a line said once and in place. When a new reader marks
  their first word on a text that has a recording, the line under the bar says "Now press
  play. The page follows the voice, line by line", and the press puts it away. The first
  time What to work on has anything in it, it says whose words they are and that they
  will be waiting. And the text the arrival opens is one that can be heard, where the
  reader's subject has one. Nothing opens on its own, nothing moves the page, and nothing
  is counted (design.md §12, targum-internal#335).
- Where a word comes round, on its card. Behind `TARGUM_OCCURRENCES`, off unless the
  deployment sets it; off, the card is the card it was and asks nothing. On, the card
  asks `GET /word/met` once when it opens and says how often the word comes round in
  this text and in the Tanakh ("4× in this text · 241× in the Tanakh"), where the reader
  met it ("met in Jonah 1:4, Ruth 2:1 and 6 more": a verse by its reference, any other
  text by its title, latest first, three named), and for a verb how many words of its
  root they have met and know ("6 words from כ־ת־ב met, 3 known"). The root becomes the
  way in to those words. "Met" is the index's: inside a section the reader finished,
  never the page they are on. The index now keeps each form's root, so its cache is
  counted again on first ask, which reads the annotation and spends nothing
  (design.md §12, targum-internal#95, #96).
- A record of what happens in a text, and Time and words on Your Progress. Behind
  `TARGUM_EVENTS`, off unless the deployment sets it: a word looked up, a stretch of a
  recording played, a page turned, a section finished, where a sitting stopped and which
  of the reader's controls was pressed are appended to the account (`POST /events`) and
  never merged or sent back. Your Progress reads time listened, time watched and words
  read off it (`GET /account/totals`), with filters for what the reader was doing and
  when; the panel is absent where there is no record. A word is read when its page was
  turned past or its section marked done. The account page says what is recorded and has
  a switch that stops it and an erase that asks twice. A control pressed carries its
  name, the window's width and the day, and the server drops anything more
  (design.md §12, targum-internal#127, #339, #341).
- The arrival asks one question a screen, and leads into a text. A new reader is asked
  what they are interested in, then how much Hebrew they have, each on its own screen with
  a Skip, and the last answer opens the text it chose instead of returning to Learn. On a
  phone the arrival is the screen: the nineteen subjects wrap as pills where they stood as
  nineteen rows, and Next and Skip stay at the foot of the window. The level is said as
  what a person can follow ("I follow the news, with a dictionary"), and it is kept on the
  account as a seed: it chooses how hard the first text is, which band the Library opens
  on and how hard the conversation writes, until the reader's own marked words reach a
  rung, and from then on it is not read. It is never shown back. Learn on a phone leads
  with one card that carries the page's one filled button (design.md §12,
  targum-internal#334, #306).
- What to work on turns over. The fold showed the same rows on every visit, because it
  is ordered oldest first and a word's stamp is written once. The order stays. Each visit
  now opens where the last one ended, a press at the foot ("Show others") turns to the
  next screenful, and off the end it comes round to the oldest again, in both tabs and on
  both pages. The place is kept by the row and not by a position, so marking a word does
  not move the rest, and it is kept in the browser only. The press is drawn only where
  there is another screenful, and says nothing about how much is behind it
  (targum-internal#336).
- The Beit Midrash: a third tab on the Library, for Hebrew, that walks the Tanakh and the
  Judaica as a tree the way Sefaria's contents does. It opens on its doors — Tanakh, the
  Torah by portion, the Aramaic translations, Mishnah, Halakhah, Thought and ethics, Liturgy — each saying
  how many texts stand behind it, and behind a door every shelf stands open under its own
  heading, so the tab, Tanakh and Ruth is two presses. It is not the second room the old
  Beit Midrash shelf was: every text in it is also under All texts at the same address,
  drawn by the same rows and cards. The level band does not apply there, the search looks
  behind every door at once, and the tree has an address (`#bm/tanakh`). The Targums have
  a door and stay Aramaic: they open as Aramaic readers and their words go to the Aramaic
  list. Which door a collection stands behind is a field in the catalogue file
  (`Collection.door`), and a file that says nothing draws no tab (design.md §12,
  targum-internal#340).
- A Russian page can show every word in one case. A "cases" choice in the bar lists the
  six cases with how many words of each the page has ("genitive · 12"). Choosing one gives
  those words the highlight wash and a dotted underline, `c` steps to the next case, and
  Escape clears it. It is off until asked for, shows one case at a time, and is not
  remembered: always-on grammar colouring costs comprehension (Lee & Huang 2008), and
  design.md §4 allows one functional hue at a time and never colour alone. Pages whose
  words carry no case, which is every page outside Russian and Yiddish, have no such
  control (targum-internal#261).
- Russian stress marks. A Russian reader's `n` switch shows an acute over the stressed
  vowel and restores ё. A word is marked only where silero-stress (MIT, the new `stress`
  extra, which the deploy installs) and OpenRussian's tables agree on one stress. A
  homograph is settled only by the case and number the tagger gave it, so the stage runs
  after the words. Names, one-vowel words and the first half of a hyphenated word are
  never marked. On 1,000 sentences a person stressed by hand in Wiktionary the marks
  placed are right 99.8% of the time, and 83% of the words that need a mark get one
  (`scripts/eval_stress.py`, floors in `evals/floors.json`). The marks are combining
  characters after a Cyrillic letter, U+0301 and U+0308, so every offset, saved word
  and phrase is the same with the switch on or off; the same code points after a Latin
  letter stay text. `rebuild --words` marks a Russian text already on the shelf, and
  marks it again when its words are read again (targum-internal#260).
- A Russian verb's card names its other aspect, stressed ("the other aspect: говори́ть").
  Where the partner is used in the same text, the card offers to go and read it there.
  A word whose stress moves across its forms says where: "stress moves: рука́ · ру́ку".
  Both are looked up in OpenRussian.org's dictionary tables, CC BY-SA 4.0, which
  `targum models fetch openrussian` puts in the model directory and the deploy fetches.
  They are never committed, packaged or trained on, and a page that used them credits
  them at its foot. A spelling the dictionary files as two words gets neither line. Asked
  about a verb's aspect from its card, the chat is pointed at a new tool,
  `sentences_with`, which finds sentences using a word in any of its forms across the
  reader's shelf, so it can set the partner's sentence beside this one
  (targum-internal#259).
- A Russian word's card names its case and its aspect: "noun · f · accusative", "past ·
  perfective · m", "future · perfective · he/she", "past participle · perfective · f ·
  genitive". The model that reads French, Russian, Italian and Yiddish words now writes
  each word's grammar in the same pass, a fifth column of Universal Dependencies features
  from a fixed list (`model_lemma.FEATURES`), and the case and aspect are scored against
  the SynTagRus dev set beside the dictionary forms, with floors (`scripts/eval_lemma.py`).
  The card also lists the other forms the word takes in the same text ("here also as рука
  · рукой"), and a question asked from the card carries its grammar line, so the answer
  explains the tag the reader saw and says so when the tag is wrong. Hebrew cards are
  unchanged. The question is prompt 2, so every French, Russian, Italian and Yiddish text
  is read again, and paid for again, on its next build (targum-internal#258; the research
  is `research/russian-cases-aspect-stress-2026-09-14.md` in targum-internal).
- The Aramaic shelf has Aramaic texts of its own. Sefaria's public-domain targums can be
  fetched by the title Sefaria files each under — Targum Jonathan on the Torah and on the
  Prophets, the targums to the Writings and to Chronicles — pinned to one surveyed edition
  apiece, the licence still asserted at every fetch (`sefaria.TARGUMS`). An English is
  paired with one only where a complete one may be served: Etheridge's Pseudo-Jonathan,
  the 1871 Isaiah and the Community Translation of Jonah (`sefaria.TARGUM_ENGLISH`).
  Every other English on offer was measured and is mostly holes. A Torah book carrying
  Onkelos as a column is no longer filed under Aramaic, which had made the Aramaic shelf
  the Hebrew Torah.
- French, Russian and Italian can be read, beside Yiddish, with a word card on every
  word. No Stanza model for any of them clears the licence bar, so their dictionary forms
  and parts of speech are read by the model (`annotate/model_lemma.py`, Haiku 4.5): a
  sentence at a time, cached forever by its text, scored against each language's Universal
  Dependencies dev set before it is trusted (`scripts/eval_lemma.py`, with floors). It
  costs money where Stanza did not, so it keeps targum's rule: the card's price includes
  reading the words, only a build that was pressed may buy them, and a book's words are
  read with the chapters bought, the later ones merged in as they are. Everything that
  prices, repairs or rebuilds reads from the cache alone. Hebrew's annotator and its name
  are untouched. A text whose language nobody chose and whose guess lands on one targum
  does not read — Latin script guesses English — is asked for its language instead of
  being built; Yiddish is told from Hebrew by its ligatures and function words; and a
  French, Russian or Italian reader no longer carries the Hebrew typeface. The quote
  rates for the four languages were measured with the counting endpoint, and
  `LICENSING.md` records the dev sets as evaluation-only and says precisely what wordfreq's
  CC BY-SA tables reach.
- Read-aloud in French, Russian and Italian. The voice was told "Read this Hebrew aloud"
  whatever the text was; it is now told the text's language (`speech.ask`), Hebrew's
  instruction byte for byte as it was. "Hear this section" is offered on a silent section
  in any of the four, and a spoken reply is read in its conversation's language. Yiddish
  and Aramaic are not offered a voice and are refused at the door: Gemini's speech model
  lists neither, and a Hebrew reading of their letters would be wrong.
- French, Russian and Italian show a CEFR level on Your Progress, and Hebrew's ulpan rung
  shows its CEFR equivalent beside it ("aleph · about A1"). The CEFR is climbed by known
  words among the language's commonest five thousand or so — read off the band every
  marked word already carries — with levels from Milton and Alexiou's measured vocabularies
  for learners of French (A1 250, A2 1,350, B1 2,000, B2 2,400, C1 2,750, C2 3,300),
  borrowed for Russian and Italian. The distance is in words ("Another 100 common words to
  B1."), the page still says "A guide, not a placement.", and Yiddish and Aramaic keep
  their milestones with a line saying why. The chat is told the reader's ladder in their
  language and still never tells them their level. `level.py` and `charts.js` carry one
  ladder per language, pinned to each other by the node test; `design.md` §12 records the
  decision.
- A language menu at the end of the nav on every desk page — Learn, Library, Your
  Progress, Add and the conversation — replacing the row of tabs only three pages drew
  (design.md §13). It lists every language the reader learns, says which the page is in,
  and ends with "Your languages". A press is kept on the account (`POST
  /account/language`, `current` in the `chosen` table, no migration), so another device
  opens in it; opening a text never moves it. What follows it: the Library and Learn's
  shelf; Suggested (`/suggest?language=`); a file brought into the conversation, filed in
  that language; and the conversation itself, one per language — Hebrew's exactly as it
  was, any other language in the English find mode until it has a conversation of its
  own. The Add page's language picker and the menu move together, so switching never
  loses what is in the box. "Which Hebrew" and the followed series hide under another
  language. A text written in two languages — Daniel's Hebrew and Aramaic — is on both
  shelves (`/readers` gives `languages`), and a word marked in an Aramaic row is kept in
  Aramaic's list rather than Hebrew's, while a word Hebrew's list already held stays put.
  The drawer in a reader opens the conversation of the line's own language.

### Changed
- The front door's English says what the app does now (targum-internal#477, from
  ling-en's pass). "How you learn" no longer promises the ulpan ladder, which Your
  Progress dropped: the card says Your Progress shows the kinds of text you can follow,
  and its demo reads "2,140 words known · You'd follow most of a news article", the
  page's own sentence. The library heading counts what the live Library links, more
  than 700 Hebrew texts and videos (720 on 2026-10-21), where it said nearly 500, and
  `/connect` says the same. "Cantillation marks" replaces the in-house "chanting marks"
  on this page, the Aramaic chapters keep "a word list of their own", the phone's link
  says "Save as a text" as the chat's button does, and four answers lose their colon
  lists and passives. The cost answer names no price and promises no early word of one;
  the tap card still says each vowel we add is marked (design.md, 2026-10-02). The expired sign-in link's heading is "That link no longer
  works", since it may have been used rather than timed out. The link preview's alt is
  a string key (`public.head.preview-alt`), so the Russian page can carry its own.
  The Russian lines were redrafted and re-stamped with it.
- The front door's lede is two plain sentences and an offer: "Everything here arrives
  ready to read. Every word has its vowels (nikkud) and every line has its English
  beside it. Tap any word and we'll explain it." It opened on an aphorism and carried a
  colon list. The headline and the four points under the box are unchanged, as design.md
  holds them (2026-10-02, amended here).
- design.md §12 "Every text has a picture" now says what happened: the image-model batch
  David approved on 2026-10-08 drew 735 library covers, and the 152 rows it missed (151
  filed after it, one it skipped) were drawn on 2026-10-21 (targum-internal#429). The
  section now lists four places a picture comes from, in order: the text's own, the
  library's licensed batch, a drawn cover, and the letter tile until a cover is drawn.
  Before this it said the batch "is not done".
- A video text has a viewer of its own (targum-internal#422, David's A + B + C from the
  mockups). **Beside**: the picture at the left with one thin row under it — play and
  pause, the time, a hairline of where the voice is (the line being said a faint band on
  it), the length, the speed ("1× ▾", the six speeds as one of the bar's panels) and Loop
  this line — then the title, the source, the licence, the part and "Watch on YouTube",
  and the transcript beside it following the voice, the line being said lit as a chanted
  verse is, English under each line, and the word being said lit where the recording was
  aligned word by word. **Theatre**: the picture large and, under its row, the line being
  said set large — the transcript's own words, tappable with their levels, the spoken
  word lit — its English small under it and the lines either side faded; Transcript
  opens the transcript as a panel and the picture grows smaller. The bar carries a
  **Beside | Theatre** switch, kept per reader (`targum:film-view`), and `v` turns between
  them; Listen stands down while the picture is up. **C**: while it plays, the bar and
  the row step back to the picture, the hairline and the line; a pause, the pointer, a
  touch or a key brings them back, and nothing steps back while a panel or a word's card
  is out. A word tapped while it plays stops it: the card opens over the paused frame,
  which steps down under it, and the word stays marked in the line. ↑ ↓ step a line
  (← → too in Theatre with the transcript put away). On a phone: the picture the window's
  width, its row under it, and the transcript under that. It replaces the picture in a
  corner (picked up, moved and sized), its own full-screen mode and the floating strip
  that stood under it: full screen is the browser's, under ⋯, as on every text; ⋯ also
  carries the picture on and off, Hear first, the step either side and the file while
  the picture is up. Put away, the page is an audio reader, with Listen and the strip,
  whose toggle brings the picture back; that is still kept per text. The stores of the
  corner, the place, the size and full screen are no longer read. Inside a playlist a
  video opens in Theatre, writing nothing, and its end opens the transcript. 25 Russian
  strings are new (see the PR). design.md §12 has the entry; the tests that pinned the
  corner, the drag, the size and full screen went with them
  (`tests/test_video_viewer_browser.py` has the new ones).
- The reader's bar is one calm row on every text (targum-internal#421, David's A + B + C
  from the mockups): the mark, the title, "N of M known", and at the far end Listen (the
  recording choice inside it, "Chanted ▾", where an aliyah has two), Aa, print (on a
  portion's reader only) and ⋯. Nothing was taken away. **Aa** holds the translation, the
  columns beside the verse (Translation, Onkelos, Rashi, Rashi · English, only those the
  text has), shnayim mikra, the vowels or stress marks,
  the te'amim, "As said", text size and line spacing, as plain rows with quiet switches.
  **Print** is a two-line choice, this aliyah or the whole portion and its haftarah. **⋯**
  holds the view (beside, under, the text alone), pages or one scroll, highlighting, the
  word list, the case lens, the picture and the original, full screen, talk, keys, Add to
  playlist and Hear this section. No filled dark pills: the live choice is underlined in
  leaf. The columns switch themselves: a quiet × on a column's name under the pointer
  hides it, and a hidden column waits as a faint "+ Rashi · English" at the head of the
  first verse. The bar steps back while a reader scrolls on or listens, to the mark, the
  count and pause with a thin line of where the voice is; it comes back for the pointer
  at the top, a scroll up, a pause, Escape or keyboard focus in it, never steps back
  while a panel is out, and stays solid paper (it was frosted glass) at one height. Every
  panel is a dialog or group with `aria-expanded` on its press, takes focus when opened
  from the keyboard, gives it back on Escape, and shuts on a press outside; on a phone
  each is a sheet from the foot, and the × is not drawn. Read is the only layout:
  shnayim mikra is its own switch in Aa ("Each verse twice in Hebrew, then once in
  Onkelos"), offering By verse and By aliyah while on; meanwhile the column switches
  are grey with "Shown in Read", and pressing one puts the practice down and brings that
  column back. The player strip no longer stands at the foot when a recorded text opens
  (reversing design.md §12, 2026-09-03): ▶ Listen starts the voice and brings up a slim
  strip with the line, step, speed, Hear first, the file and ×; × puts it away and
  returns focus to Listen, and nothing is remembered. A text with video keeps its strip,
  which is the picture's transport. `TargumPlayer.show()` brings it up without playing.
  Ten new strings, in Russian too.

- How hard a sentence is is now asked, by default, in the `without-register` wording, whose
  top three rungs say how rare a word is and no longer call it literary, classical,
  archaic, poetic or rabbinic (targum-internal#320, decided 2026-10-03). The library's
  sentence levels were scored again in it. The old wording stays askable as
  `--prompt situations`, and answers that do not name a wording are still read as it.
- The Hebrew annotator keeps DICTA's syntax (targum-internal#134). Each word now records
  which word governs it and how, with its prefixes (`Token.syntax`), and the first word of
  a construct chain says "construct" on its card: בֵּית in בֵּית הַסֵּפֶר. Until now no
  card ever said it, because DICTA's morphology never marks the construct and the
  annotator threw away the syntax that does. The scene gate's smichut and numeral checks
  read the stored annotation where it carries the syntax, and read the scene again with
  local DICTA where it does not (`dialogue/agreement.py`, and
  `scripts/score_scene_checks.py --annotations`). The annotator is renamed
  (`syntax+grammar/3`), so every Hebrew text is re-annotated at the next rebuild: free of
  spend, not of time (see CLAUDE.md on renames). `SCHEMA_VERSION` is unchanged.
- A Hebrew verb's own pointing now picks its conjugation table, per occurrence
  (targum-internal#307, decided 2026-10-03). `אוכל` is `אָכַל`'s present, the past of the
  פֻּעַל `אוכל` and the future of `יָכֹל` letter for letter, so it drew no table; written
  `אוֹכֵל`, it opens on the vowel only the פעל's present does. `paradigms.opening_of` reads
  that vowel, and `Table.pointed_as` keeps a verb only where it has a form in those
  letters whose binyan and tense open on it. It refuses wherever anything else could be
  it: a verb whose binyan cannot be read, any verb outside the lemma's candidates spelled
  alike, the word's own binyan saying otherwise, or the page's present or readings naming
  another verb. Render-time only, from the surface already stored: no annotator rename,
  no re-annotation. The page carries an occurrence's table as `paradigmsHere` only where
  it differs from the word's. Measured over the shelf's current builds (149,521 verb
  tokens): 77.1% → 77.8%, and `אוכל` 102 → 422 of its 828 tokens. The 77.1% counted
  letters-only matches on unpointed text as "settled by pointing", though the page never
  passed a surface; measured with no surface, as the page drew, it is 76.3%.
- A Russian daily or parasha page says the rest of itself in Russian
  (targum-internal#188). A reading names its book the way the Russian shelf does —
  «Числа 4:21-7:89», not "Numbers 4:21-7:89" — and a Hebrew date its month, «19 элуля
  5786», through new `reference.*` and `hebrew-month.*` keys; a name with no key, a
  Mishnah tractate or a special Shabbat, stays as Hebcal spells it. The daily page's
  headline, the line under it, the other cycles, the picture's credit and the cycles the
  shelf cannot carry are Russian too, and so are the parasha's haftarah line and its
  translation credit. Today's page of each cycle and every portion's page now canonical
  to their own `?lang=ru` address, declare their alternates, and are listed in both
  languages in the sitemap. The weekly's description follows the issue's Hebrew
  standfirst with what the series is, in the page's language. English pages read as
  they did, apart from the weekly's description gaining that sentence and a one-verse
  haftarah saying "1 verse".
- Verbs whose conjugation table was a stub are filled in by rule from their root and
  binyan (targum-internal#307). `אָכַל` had ten forms and no `אוכל`; 34 such verbs now
  carry 523 more forms between them. The rule follows the patterns the complete tables
  follow, never changes a form the source has, and leaves a cell empty where it cannot
  tell (the future of `אָכַל`, which could be `יאכל` or `יאכול`). 82 stubs are refused
  because their forms fit no pattern, or because there was too little to go on. In a
  leave-one-out check over 2,382 complete tables, it fills 99.8% of cells correctly from
  three forms and 99.98% from ten. Conjugation coverage on current builds goes from 77.0%
  to 77.1%. `scripts/fill_paradigms.py` writes the shipped table, and the filled forms are
  kept under `filled`, apart from the source's.
- `/about` says its count in English a person would say: "1,174 changes from 31 August
  to 29 September", where it said "1174 changes in the 30 days to 29 September". The
  Russian takes its three plural forms, «1 174 изменения с 31 августа по 29 сентября».
- The English copy, audited end to end (`COPY_AUDIT.md`): 151 catalogue strings and some
  thirty literals rewritten against design.md §6 — mostly claims the code did not keep
  ("One press and you're on the list", "That link has been used", "we can't read scans
  yet", "This is this week's"), refusals without a way forward, singular forms that said
  "words", and team words reaching readers (build, quote, thread, shelf, conversation).
  No behaviour changed. `COPY_VOICE_GUIDE.md` is the checklist for English written from
  here; `COPY_QUESTIONS.md` holds what needs David.
- The arrival opens with a welcome: where you are, what happens next, and an optional
  "What should we call you?" that the greeting uses at once. The connector's card says
  it is optional and has one press, Continue; the bars count only the questions.
- The waitlist's pages say "Thanks for joining", "Confirm your place", "You're on the
  list" and "You're off the list" over sentences a person would say, instead of "the
  waitlist" over every answer — each true for every address it can be said to: a link
  "no longer works" rather than "expired", since a waitlist link has no age limit, and
  joining says an email went out only if the address was not already on the list.
- The sign-in page's foot stands under the door across the page instead of in its
  column, where its columns ran into each other; a long address wraps at its "@"; and
  the line about words following you between browsers is gone.
- targum in Claude and ChatGPT is met on the way in, in four places, each only while the
  connector is open and, inside the product, only to a reader with no connection yet. The
  arrival ends on a card with the address to copy and Open as its press, so the first text
  is still one press away; the first finished section says, once, "Practise the words you
  marked in Claude or ChatGPT"; the banner on Learn is a card with the two steps and the
  address; the front door mentions it twice, lightly, in its list of what you get and in
  the part about talking to targum; and the invitation mail gives it a paragraph with the
  way to `/connect`. The reader's line is said at every finish while there is no
  connection. `/known-ahead` says `connect` for the reader's
  line. design.md §12 (2026-09-28).
- The arrival asks which language a reader reads only where the browser gives a sign of
  Russian (Russian, or a language of the Russian-reading world); nobody else is shown any
  Cyrillic, and an EN · RU switch in the card's corner is the way in for the rest. The
  level question reads "How much Hebrew do you know?". design.md §12 (2026-09-28).
- The mail's English can be edited as notes in `~/Desktop/targum marketing/emails`:
  `scripts/mail_notes.py push` writes one note per mail, `pull` takes the edits back into
  `en.json` and refuses a note that drops a `{link}`.
- The arrival is a page of its own at every width. While a new reader answers the three
  questions, Learn draws nothing else: not the fold of words to work on, which somebody
  who has read nothing has never marked, and not the rail or the sheet. The questions
  stand in one card, the question at 1.5rem, where the reader is drawn as three bars in
  leaf beside "2 of 3"; a picked subject takes the primary's tint and a ring of it, and
  the kitah letter beside each rung sits on a disc in the Hebrew face. Each screen comes
  in on the desk's curve, and nothing moves under reduced motion. design.md §12
  (2026-09-28).

### Fixed
- The week's sheet's meanings above words no longer print over each other, and every
  line of the text is one height while meanings are on (targum-internal#415). A meaning
  could hang past its word, so two short words side by side, as at Genesis 1:2, printed
  "a vacuity" over "chaos"; the word's box is now as wide as its meaning. And a line
  carrying a meaning stood taller than its neighbours, so the Hebrew column ran
  unevenly; every line now keeps the room for one.
- The Hebrew stress gold read an accent written before a holam male — the codex puts
  גָּדוֹל's on the dalet — as stressing the vowel before it, and filed 296 of its 3,000
  words as mil'el that are milra (targum-internal#325). Read now as the holam's, under a
  new corpus name, `tanakh-taamim-v2`, so the old row does not seem to move: the default
  is 0.7630 there against 0.6863 on the first gold. phonikud already read these words
  right; only the eval was wrong.
- A deploy no longer stops at the install when somebody has run a targum command on the
  box as root. Such a run, `--help` included, leaves root-owned `__pycache__` inside the
  tool's environment, and the service account could not remove it: "failed to remove
  directory .../tools/targum/lib: Permission denied", on 2026-09-29. `deploy.sh` hands
  the environment back to the account before the install.
- What the copy audit found the code saying wrongly (`COPY_QUESTIONS.md` 2–11, 14, 20–23,
  28; design.md §12, 2026-09-28). The build page says "We're making it" to a queued build
  and one still being costed, not "We can't make this one". Add shows the upload door's
  own sentence for a refused file instead of blaming the connection. Your Progress says a
  language has no word list rather than "Nothing marked yet", and its empty state sits
  above the foot. On a hosted box a link refusal is the reader's sentence for its status,
  never "HTTP 403", curl or an operator's hint; errors mid-build are said in the reader's
  language with their hint. A closing account is told how to keep it at every sign-in
  door, and an uninvited address is pointed at the waitlist. Ticking a translation
  language again writes its translations back into the readers, as /you promised. The
  sign-in page says which Connect it is finishing, and says so when one was lost. Learn's
  Suggested door says the known share once. Every press that spends says its cost beside
  it, and the description search no longer prices a chat turn. Signed-in readers are not
  pitched the waitlist on the weekly, parasha and daily pages; an archived issue is not
  "this week's"; the waitlist and series-stop pages have their own titles, and the stop
  page names its series. The contents page and the ready email say Read, Listen or Watch,
  and a scan offers "Read the 12 pages".
- The arrival opens a text the reader can follow. The rung picked a row by its place in
  the subject's list, so the one row filed under a subject was every rung's answer, and
  "Just starting" opened a vav article. It reads the rung each text was written for now,
  and takes the hardest at or under the rung said; a subject whose texts are all more
  than a rung past it gives way to the next; and where no subject is left, the rung
  chooses from the modern shelf, ahead of whether a text can be heard.
- A Russian public page says its title and description in Russian (targum-internal#188).
  The shelf, the text pages, the parasha and the daily cycles took both from English
  whatever language the page spoke, so a search result for a Russian page read
  "Library — targum" over a Russian body. They come from the catalogue now, and so do
  the shelf's heading and the link back to it; the names a calendar spells (a portion, a
  day's reading) stay as it spells them.
- The reader's keys card lists two sets of keys it left out: with the recording's track in
  focus, the arrows go back and on five seconds and Home and End go to its ends; with the
  picture's Move or its size handle in focus, the arrows move or resize it, further with
  Shift. Both only ever worked and were never said (targum-internal#341).
- A deleted account's finished-section rows were not deleted with it: the purge named its
  tables by hand and `section` was never added to the list. A test now asks the database
  which tables name a person, instead of a list that can go stale.
- A reader's credits can be reached on a phone. Who read a recording and under what
  licence, and what worked out the dictionary forms and the vowel points, stood at the foot
  of the keyboard-shortcuts card, which a window under 60rem does not show until a key is
  pressed. So on a phone a CC BY-SA recording could be played and saved from a page that
  never said whose it was. They are at the foot of the text now, at every width, on the
  last page beside the pager, and the recording's credit is also beside "Save the audio"
  in the phone's menu. The keys card holds the keys (targum-internal#342).
- On a local serve the bell, the followed series, the conversation's list and the palette
  were refused on every desk page. Each reads the page's key once, as it loads, and the
  page set the key at the foot of the body. The key is set in the `<head>` now, before
  the nav. The hosted box has no key and was never affected (targum-internal#343).
- The reader's keys button says "Keys". It was a `?`, which a stranger read as help and
  which opened a table of keyboard shortcuts. The `?` key still opens the card. The
  button keeps the mark behind ⋯ on a narrow window, where the row is already named, and
  under 75rem, where the bar has no room for a word
  (design.md §7 and §12, targum-internal#338).
- Transcribe on part two, three or four of an upload does something. The part door
  answered "ready" whenever the part's transcript was on disk, and the page reloaded onto
  the same "not transcribed yet". That happened whenever the hearing had landed and the
  page had not: a build still translating the part, a build the box killed at the words,
  or the next-part prefetch, which fired the moment a waiting part's page opened and
  bought the part after it. The door now asks whether the page can show the part, follows
  a build already on its way, and rebuilds a heard part without paying for it again. It
  also buys the part on the page pressed rather than the part with the page's number, and
  a waiting part's page no longer buys the next one. A part that was heard but never
  translated had a Translate button that went to the same door and did nothing too.
- A whisper transcript no longer loses stretches of speech. A segment was dropped as
  invented whenever its no-speech probability passed 0.6, and on Hebrew that number runs
  high over plain speech: on a ten-minute interview two minutes read 0.90–0.98 while
  whisper was sure of every word, and 463 of 1,283 words were thrown away. A segment is
  now dropped only when whisper is also unsure of it, as its own decoder does. Parts
  already transcribed keep their gaps until they are heard again.
- Learn opens without a long blank wait. The page draws once the shelf answers, and the
  shelf re-read every text's document, segments, translations, annotation and audio
  manifest on every request: 65 MB of JSON for a shelf of 163, 31.5 s on the live box once
  those files had left memory. Each row's answer is now kept in `shelf.json` beside the
  reader, stamped with the size and time of the files it came from, and worked out again
  only when one of them changes. The first open after the deploy is still slow once per
  shelf. Chat turns, which ask the same shelf, get the same saving.
- A Global Voices post in a language other than English loses its translators' notes on
  what language each link opens in, such as "[en, come tutti i link successivi, salvo
  diversa indicazione]". The extractor dropped the link and kept the note in the sentence.
  None of the five Hebrew Global Voices rows has such a note, so none changes.
- A line break in a web page, an EPUB or a Wikisource page reads as a space. `lettura<br>rende`
  came out as one word on the EU's easy-read pages. The URL ingester is `url/5`: one
  catalogue text changes, a Hebrew Wikinews article whose reference line read
  "2022מסכי", and it is read again on its next build.
- `targum build --translation` takes a link or a named source (`gutenberg:1232`) as well
  as a file. It was read as a path, which turns `https://` into `https:/`.
- A catalogue row is built in its own language on every path. `targum seed` passed no
  language, so an Italian row was detected from its script and seeded as English, with
  its words handed to a lemmatizer that refuses Italian. The seed, `targum build` of a
  catalogued source and the server's builder now pass the row's language whenever the
  person or the door did not name one.
- A book-length word buy in French, Russian, Italian or Yiddish keeps each batch as it
  returns. One failed call used to throw away every batch already paid for.
- A Wikisource work split into subpages builds from its name. `wikisource:it:Cenere`,
  `Cuore (1889)` and `Il Principe` said "no readable text" and `Novelle rusticane` came
  back as thirty words of titles, because each is a contents page. A page that links two
  or more of its own subpages and has almost no words besides is now read as the work:
  each subpage in the order the page lists it, under its own heading, without the wiki's
  edition box and chapter bar. Every page with text of its own reads exactly as before,
  and the fetcher is `wikisource/3` so a contents page ingested as its titles is read again.
- A recording built with a transcript is read in the language the transcript's name
  gives (`abc123.it.vtt`, `it.vtt`), or the `language` in a yt-dlp `.info.json` beside a
  local video, where `--from` was not passed. Before, it was read as Hebrew. A subtitle
  file built on its own takes its language from its name the same way, and a plain-text
  transcript is loaded in the recording's language, so the aligner's model is the
  language's own. Where nothing names the language the build still reads Hebrew, and the
  command line now says so and says to pass `--from`.
- `targum video curate` carries a video's own English, aligned from
  `--translation en.vtt`, and prefers it to a bought one. Before, it skipped every
  aligned translation and refused the folder with "No English".
- Subtitle cues decode HTML entities. `&nbsp;` between two sentences in YouTube's
  Italian tracks glued them into one row.
- `python -m targum.cli video curate` and `video list` exist. The `__main__` guard sat
  above them, and a test now keeps it last.
- Italian quotations stay on one row. A full stop or an ellipsis inside «», “”, straight
  quotes or a dash-set line of dialogue split the quotation in two, and a straight `"`
  opening a sentence after a full stop was read as closing the one before, gluing the
  two. Italian is the one language this is turned on for (`cased.QUOTING`); the cased
  rules are `cased-rules/2`, and Hebrew splits exactly as before. On the Italian shelf it
  changes 467 blocks and no curated video. A text already built keeps its segments.
- A conversation reopened while targum was still answering now shows the answer. The
  model's tool results were handed to the page as if they were your lines: each was drawn
  as an empty grey bubble, and each told the page nothing was still being answered, so it
  never picked the answer up again and waited for good on one the server had finished.
- The commonest-words list no longer offers English to a language wordfreq has no list
  for. Asked for Yiddish, wordfreq answers with its fallback list instead of refusing,
  and `common_words` only caught a refusal; it now checks the language is really there.
  And the "Words you may already know" panel stops showing Hebrew words on a page in
  another language: it asked the switcher about Hebrew alone, so its answer was always
  Hebrew.
- The chat's shelf says when each text was last opened and finished. "What was the
  last targum I read?" was answered "the list does not keep times" (2026-09-08); the
  reader's own sync had always clocked every open and every chapter finished, and only
  the tool left them out. `search_my_shelf` comes back newest opened first with
  `last_opened`, `days_since_opened` and `finished` on each row and `now` beside the
  list, so the model can count as well as read.
- The chat takes a language however the model names it. `quote_build` refused
  `"to": "English"` and `"english"` and took only `"en"`, and each refusal cost the
  reader a whole model round trip; a name, a code in any case and a regional tag now all
  mean the code, and the tool's schema lists the codes (targum-internal#270).
- The haftarah, under the reading on `/parasha`. Hebcal was already returning it on the
  call the calendar makes and the parser was throwing it away; now it is parsed beside
  the aliyot — `Reading.haftarah`, not a third `ReadingKind`, because it is the second
  reading of a Shabbat and not a kind of one — and cut from the Prophets already on the
  shelf into a one-section reader of its own, keyed by what it is (`isaiah-61-10-63-9`)
  since the same one comes round on more than one Shabbat. Every one of the twenty-one
  books is built, so nothing is ingested and nothing is spent. The page frames the
  week's haftarah on the page that means this Shabbat — a Shabbat Rosh Chodesh or
  Chanukah reads the special one, and the dateline says why — and the portion's own,
  decided across every occurrence in the corpus span, on a portion asked for by name;
  a festival Shabbat shows the festival's, and the two schedules each carry theirs. The
  Sephardic reading Hebcal returns is recorded on the week and the portion and is not
  shown: no rite chooser. One chanting-marks switch reaches both frames
  (targum-internal#201).
- The chat's search of the publishers' feeds pulls them side by side and keeps them
  five minutes. It pulled nineteen feeds one after another, each allowed thirty seconds:
  a "tech news" turn spent 21 s in that one step. A feed that misses the eight-second
  budget is named as late and lands for the next search, and a feed that would not
  answer is left alone for two minutes (targum-internal#272).
- At the foot of a finished section, which words cost the reader the most
  (targum-internal#174). Every card opened on a word is counted, by lemma, in the
  browser (`targum:cards:<language>`), and the foot says which words were looked up
  in this section and how often each had been looked up before — "looked up twice
  before", "the first time" — which words were read here without a look-up having
  been looked up in an earlier text, the half that shows progress rather than debt,
  and offers the two or three most-repeated to the reader's list, one press each. No
  score, no percentage, no red, nowhere: there is no oracle for "did you understand
  this sentence", and counting look-ups is counting what is there. Names and numbers
  are never counted.
- The ledger's increment is delivered, not visited (targum-internal#175). The foot of a
  finished section says what moved while it was read — the delta, then the standing it
  moved to: "3 newly known · 412 known", "day 12 reading" — for the counts that moved
  and no others, in the ledger's own treatment, under the tally, in the flow, with
  nothing to dismiss and nothing in motion. Where the ledger stood when the section was
  first opened is kept in the browser (`targum:foot`) and read back on Done. And the
  streak: the longest run of reading days is counted once, in `charts.js`, shown on
  /progress beside the other counts, and announced at the foot on the day it rises and
  on no other day; the current streak is refused, not unbuilt — design.md §12 records
  the decision of 2026-09-03 and `test_brand.py` pins the absence. The reader now
  carries `charts.js` for the arithmetic, so three pages cannot disagree about it.
- A chat line targum was answering when it restarted says so. Start-up told a build
  the truth and left the reader's line at "working" for good, so a page opening it
  again waited on an answer nobody was writing, or drew an empty one. It now reads "We
  restarted while we were answering. Ask again." (targum-internal#269).
- The Hebrew of a daf, from Sefaria (targum-internal#193): `sefaria:daf:<tractate>` is
  the tractate's Mishnah in the Romm edition, the daf's own printing, a perek a heading
  and a mishnah a verse; `sefaria:Rashi on <tractate>` and `sefaria:Tosafot on
  <tractate>` are the Vilna commentaries, an amud a heading and a comment a paragraph,
  every block carrying its address — `Mishnah Berakhot 1:1`, `Rashi on Berakhot 2a:3:1`
  — in `ref`. Public domain or nothing: the shelf admits CC-BY and CC0, a daf does not,
  because a daf is one object. Never `fill_in_missing_segments`. Rabbinic, not
  scripture, and pointed by the pipeline because Romm and Vilna print no vowels. The
  order of a daf is a contract this side owns: the perek table from Sefaria's index,
  and `reading_key`, which puts a mishnah before the Gemara on it and ends a perek
  mid-daf where the index says, for #192's Gemara blocks to sort into.
- Somewhere errors are recorded, other than the journal (targum-internal#24). Every
  exception a request or a build swallows — a route that raised, a build that died, a
  look-up that failed — is written to `incidents.jsonl` beside the output, a ring of the
  last two hundred, and the back office lists them newest first with the traceback's
  tail behind a disclosure. A file on the box rather than a vendor, for the reason the
  back office gives for itself; never a request body, an address or a reader's text.
- A chat turn says what we are doing while it works, and never waits for good. The page
  says "We're searching the web…" or "We're reading the page…" as each step starts, and
  "We're still working on it…" after twenty quiet seconds. The server ends a turn after
  four minutes and says "We took too long to answer that. Try again."; the page stops
  waiting a little after, and shows an answer that did arrive (targum-internal#271).
- The reader switches between renderings (targum-internal#199). A document has always
  been able to carry several translations; the page now draws every one it carries —
  each with its own language, direction and coarse marks — and a text with more than
  one gains a switch in the bar, drawn the way the levels are: one pill, a fill under
  the live one, named by language where the languages differ (Aramaic beside English
  is what a reader doing shnayim mikra is choosing between) and by the rendering where
  they do not. Hebrew against Onkelos runs right to left on both sides and against
  English on one, and the cells say so per rendering. The choice is kept per text, the
  way the vowels are; a text with no choice yet opens on the language the reader said
  they read into (`targum:into`) when it carries one. A chapter one rendering has and
  another does not is drawn from the one that has it, with the other's button
  disabled rather than emptying the column. Switching writes only the translation
  cells: every mark, phrase and offset is measured against the bare source text and
  none of them moves. A text with one translation renders exactly as before, and shows
  no switch at all.
- Modern Hebrew is pointed by DICTA's menaked (`dicta-il/dictabert-large-char-menaked`,
  CC BY 4.0), measured first against Nakdimon on two held-out sets — DICTA's own
  Wikipedia test corpus and pointed prose and poetry from Project Ben-Yehuda by authors
  neither model was trained on — and better on both: +1 point on vowels per letter, +2
  to +4 on exact words, a perfect consonant skeleton, and the qamats qatan that
  Nakdimon never writes and phonikud needs to say כָּל as `kol`. Gated by register:
  scripture and the pinned editions reach no model, as before; the rabbinic and
  medieval shelves stay on Nakdimon, whose card the menaked's says it is not for; the
  revival and modern shelves and every upload go to the menaked. The weights are 1.2
  GB, fetched by `targum models fetch menaked` (or `fetch he`, with the annotator's)
  and never in a build: a machine without them points with Nakdimon and says so. The
  vocalizer's name is the cache key, so a text Nakdimon pointed is pointed again on its
  next build or `rebuild --words` — about 0.3 s a sentence on a box without a GPU,
  which is why a deploy that carries this is scheduled rather than run. `SCHEMA_VERSION`
  is untouched. The reader credits DICTA for the vowels where it made them, beside the
  credit for the words; `LICENSING.md` records the licence, the measurement and the
  gate. `scripts/measure_pointing.py` and `evals/ledger.jsonl` (stage `vocalize`) hold
  the numbers (targum-internal#148).
- The correction store, door 1 (targum-internal#164). Every human judgement about a
  word is written down with its provenance — what stood before, what stands after, who
  decided (a role, never a name), the licence the judgement is held under, and the
  sentence they saw — in a `correction` table of the accounts store (schema 14).
  `targum correct <lemma> --meaning …` and `--forget` apply the author's hand to a
  gloss and keep the judgement, where deleting a cache file by hand used to throw it
  away; a grounding at a reader's tap writes the bare sense that stood and the grounded
  one that stands; `targum corrections` lists them. The editor's and the reader's doors,
  the harness export and the notice text are the rest of the card.
- The chat is handed a few sentences a Hebrew speaker wrote, inside the reader's own
  words, to write in their idiom rather than translate from English. They are Tatoeba's
  (CC BY 2.0 FR), only those by contributors who declare Hebrew native, lemmatized once
  by `scripts/tatoeba_pool.py` into a pool the box reads (`TARGUM_EXEMPLARS`, or
  `exemplars.jsonl` beside `sources.json`); a box without the file has none. Six a turn,
  after the cache breakpoint, first claim to a sentence carrying a word the reader saved
  lately, originals before translations, drawn afresh each turn; retrieval is local and
  buys nothing. Two evals draw on the same pool: `scripts/eval_recast.py` scores the `> `
  recast line against a native speaker's rendering of the same English (stage `recast`),
  and `scripts/eval_grading.py --pool` draws its openers from sentences inside the
  synthetic reader's list, so the outside share can be read per rung. `LICENSING.md`
  records what is taken, what is owed and where the credit is given.
- A picture is a text. The `+` on the box and the Add page take a screenshot, a phone
  photo (HEIC included) or a PDF with a text layer, and several pictures chosen
  together are the pages of one text in the order chosen. Pictures go up the chunked
  door and are read by the model at the price quote — the one spend before a card,
  reserved against the same rails a build is claimed on and settled to what the API
  charged, cached by the picture's bytes so nothing is read twice, capped at thirty
  pages (targum-internal#217). A PDF's text layer is read by `pypdf` and costs
  nothing; a scanned PDF is refused by name and stays on #197. The card shows the
  first lines as read and how many lines could not be read clearly, so what will be
  built is seen before the press. Every block carries its page as `ref`, and a line
  with no Hebrew in it is marked English so the lemmatizer leaves it alone. New
  `bring` extra: `pillow`, `pillow-heif`, `pypdf`.
- A chat photographed off a phone is a dialogue. A screenshot of WhatsApp, Telegram,
  SMS or the like is read as turns — the model writes `[conversation]` and one
  `name: message` a paragraph — and drawn the way the shelf's own scenes are: the
  speaker beside the line, out of the text, never pointed, counted or read aloud.
  The chat is named on the shelf for the other side. A turn's speaker now reaches the
  reader from its block, so a saved conversation shows who said what without a
  recording too.
- The box is the front door. Learn carries one field under the ledger's own sentence —
  a request, a link, a file by its `+`, a word you are stuck on, Speak where the browser
  records — and a line typed there opens a conversation and goes to it, with the new
  conversation's id in the hash so the page opens that one. Nothing is answered on
  Learn. Chat leaves the nav, a day after it joined it; Upload leaves the corner and is
  the `+` on the box, on both pages that carry one. The box is one file
  (`_composer.html.j2`) and push-to-talk is one script (`speak.js`), shared by Learn and
  the conversation page, because two copies of a box drift the way two copies of a nav
  bar did. A reader whose every text is scripture is not written Hebrew at: their
  conversation is opened in English, about the text, and no microphone is offered —
  `Library.talks` decides it from the shelf, and `/readers` and `/chat/list` both say
  it as `talk`. `design.md` §12 records the day's decisions and what was cut ("The front
  door is a question").
- Bringing a text is one press. The `+` on the box — on Learn and on the conversation
  page — takes a file or a recording, sends it up the way the Add page does (a
  recording in pieces, anything else whole), prices it with `/prepare`, and draws the
  same card the model's quote draws as a turn in the thread — a file is held in the
  box as a chip until Send, and Send is the press: the text builds and opens when it
  is ready, with no conversation started for a bare file or a line that only says
  "open this"; a line that says more is said with a note of what was sent, and the
  card follows it in the thread as the build's progress (2026-09-07) — with no model
  in the loop; the card's button is the spend, and its "More options" is the Add
  page, kept for the two things only its form can say — a translation of your own, a
  transcript of your own. A link goes in the field like anything else said to targum.
  The upload, the price in the reader's time, the plain words for a build's progress
  and the card are one script now (`bring.js`), shared by the Add page, the box and the
  conversation page, because two answers to one question drift.
- The thread is drawn as the text it becomes. In Hebrew, every line the model writes is
  read the way a text is read the moment the reply is whole — the same lemmatizer a
  build uses, warmed when the chat's workers start (`chat/record.py`; measured first:
  a line in about sixty milliseconds, a turn in a fifth of a second, on a laptop) — and
  each word comes back to the page with its dictionary form, its band and whatever
  meaning the glossary already holds, as a `words` event before `done` and kept on the
  reader's turn for the page that comes back. On the page a word takes its state from
  the reader's own ledger: known bare, learning underlined, not met marked and counted,
  a name left alone; a tap says the form and the meaning or offers to look it up, the
  reader's own press and spend. The foot of the thread says how long the conversation
  has run, how many words the reader has not met and what share they knew, and carries
  Save as targum — `POST /chat/save`, the reader's press on the same quote the model's
  own save hands the page, and only a quote. Every turn records what share of its
  vocabulary lay outside the words the model was given, for the eval (#213), and the
  page claims nothing from it yet. What the reader saved lately — words a newspaper
  would use, and phrases — rides in the ledger block, and the model is asked to bring
  them back and, once, to ask the reader to use two, never as an exercise.
- A word tapped is a question half-asked. The gloss card gains one more working action,
  Ask: a question typed there goes up with a note of where the reader is — the text, the
  section, the sentence, the word — and the answer streams back into the card the way
  the conversation page's do, in English, about the text: what the form is, why it is
  that form here, where they have met it before. Two questions, then "Continue in chat"
  carries the conversation on. The note rides in the turn the model sees and not in
  what the page shows back, it is strings and capped, and it opens the conversation in
  English whatever the shelf would have offered; on scripture the model is told to
  write no Hebrew of its own beyond what the text says. The reader still fetches
  nothing it did not already: the card talks to its own origin the way a gloss does.
- targum has a chat. `/chat` is a door on the rooms that already exist: ask what to read
  next and it answers from the library measured against your own words; ask what you have
  read and it answers from your ledger; ask about a build and it reports where it has got
  to. Seven read-only tools behind it — the catalogue, your shelf, your vocabulary, your
  progress, a ranked suggestion, a build's state — declared once (`chat/tools.py`) so the
  same list can be served over MCP later, and every one reads whose shelf and whose words
  from the session, never from an argument. The model may not spend: no tool in this slice
  buys anything, and the seam for the ones that will is drawn (`spends`, `needs_consent`).
  Answers stream as server-sent events on the same origin under the same policy every
  page takes — `connect-src 'self'` did the work it was written for, and nothing in
  `POLICY` moved. A conversation is the server's, unlike words and reading position, and
  it travels in the account export and leaves with the account. Every turn is a `job` row
  of kind `chat`, so the rails see it: a chat rail of its own (`CHAT_BUDGET`, a dollar a
  day, a rate limit like the account's) and the account rail both count it, and the refusal
  names when it lifts and never implies reading is used up. The ulpan ladder the progress
  page draws is now in Python too (`level.py`), pinned against the browser's `charts.js` by
  one fixture, so the chat can grade what it writes — and is told in as many words never to
  quote the rung as a placement. `design.md` §12 records the reversal this is
  ("targum speaks back"), and the roadmap's "Not building" line carries the decision.
- And the chat can price a text. `quote_build` is `/prepare` reached by a sentence — a
  link, a podcast episode, a YouTube address, a Gutenberg or Wikisource id, or a library
  text by id — refused on exactly the grounds the Add page refuses, and it costs nothing:
  `Library.prepare` is the free half of the quote-then-consent seam. The quote reaches the
  page as its own event and is drawn as a card from the job's state, never from what the
  model said about it: title, sentences or chapters or hours of audio, how long it will
  take in the reader's time and never in money, and one ink button. The button posts to
  `/build`, the same door the Add page's button posts to, so `Handler._build` stays the
  only path to `Library.claim` and the model holds no tool that could press. `my_hours`
  says how much of the month's audio allowance is used and when it returns, in hours.
- And it can find things. `describe_source` says what is at a link before it is quoted —
  a video's length, its audio language and whether it has Hebrew subtitles somebody wrote
  (from `yt-dlp -J`, never the video); an episode's length and whether a transcript comes
  with it; an article's words and how much of it is Hebrew — with the licence recorded and
  the screen's flags as advice, never as a refusal: a reader's own import is refused only
  at the fetch door, on format, or on the rails. `search_sources` reads what the publishers
  this box knows have published lately, from a private `sources.json` the way the
  catalogue is a private file, and a box with none simply has nowhere to look. Where
  `TARGUM_WEB_SEARCH` is on, Anthropic's server-side search rides along, held to those
  publishers' hosts and the public-domain fetchers' for relevance; a search is bought per
  search and `Usage` now counts it, so a turn that searched settles for what it cost.
  `LICENSING.md` says the private-import posture in one paragraph.
- What a reader asks for feeds the shelf. Import is not gated on licence; promotion is,
  and `promote.py` is the one place the licence recorded at ingest is read. After every
  build the queue finishes, a private text whose source stands `free` or `owed` is
  proposed for the catalogue — `unknown`, which is most of the web, stays private for ever
  — and a person accepts or declines it in the back office, which gains the list with the
  register and kind to correct and a credit an `owed` licence must carry before the merge
  will take it. The public-domain fetchers promote themselves on completion, because their
  licence is certain by construction. Accepting moves nothing: the reader's folder stays
  theirs, the translation they paid for is re-keyed into the shared cache the way `targum
  warm` does it (the two now share one body), and an entry is merged into the catalogue
  file with the model named so the next reader's build is free. `Entry` gains `licence`
  and `credit`. The back office also lists what was wanted — a library search that found
  nothing, a link a reader had described — as counts, never who.
- targum talks. Every conversation is in Hebrew, whatever the reader writes in: the
  model writes in pointed Hebrew with the English under every line and recasts whatever
  the reader said in another language into Hebrew first — the shape a targum has, so the
  record can be read back (that reading-back is the next slice). It opened with two
  modes, Find and Hebrew, and lost the first on 2026-09-06 after a reader who asked in
  English for something to read was answered in English: there is one conversation, and
  it is in the language being learnt. A text the model finds is handed over as its path
  on a line of its own, which the page draws as an ink door the reader presses — the
  model cannot open anything, and no longer says it has. And the reader's own words
  come back into the conversation by where they stand — met once, learning, nearly
  known, and a few known ones marked known longest ago — from the whole ledger and not
  only the week's, a different slice each turn, so a saved word is met again when the
  reader is not reading (2026-09-07). The chat also knows what the product around it can take
  and how a reader gives it — the + beside the box, a screenshot of WhatsApp, a phone
  photo, a PDF, a recording, a link — and that a picture is read into words before it
  reaches it, after a reader who asked whether they could send a screenshot was told
  twice that targum reads only words, sent it, and was told no picture had arrived. The
  note with a sent file now says what was sent, and the pictures themselves are seen in
  the thread as the reader's own turn. It is handed the reader's own known words
  from their ledger and, under them, the commonest words of the language at the first two
  bands, and asked to stay inside them with one new word a sentence; the contract is
  `chat/hebrew.py`, and whether a model can hold to a list is measured by
  `scripts/eval_grading.py` before any page says "at your level" — no page does yet.
  Conversation comes out of the eight hours: a typed turn is converted to seconds at
  120 words a minute (the measured conversational rate, reconciled against the 89 of
  read-aloud literature and the 150 the cost estimate deliberately sits high at), a
  turn's seconds land in the same monthly sum a recording's do, the refusal at the cap
  names audio and conversation together and the date they return, and the chat page shows
  the hours used beside the list before the cap is met.
- And a conversation can be read back as a targum. Ask to keep it and the chat writes it
  down in your own home as a `.chat` file — always Hebrew on both sides, because every
  reply now opens with your own line recast into Hebrew (as you wrote it if it was right,
  corrected if not, translated if you wrote in English) with your words as its English —
  and prices reading it back on the same card a build gets. The English is carried, so
  nothing is bought for translation; the words are glossed like any text's and land on
  your ledger. It is addressed by path, never a scheme: `dialogue:` and every public
  prefix share a cache with no owner on the key, and a conversation filed under one would
  have been reachable from another account. The shelf files it as a dialogue, and a
  conversation is never proposed for the catalogue.
- Push-to-talk, and called that. A Speak button records a line, sends the
  clip up as itself, and the same transcriber a recording gets writes it down and asks it;
  a Hear button on each answer reads it aloud, made once and kept. The clip's seconds come
  out of the eight hours in both directions — the microphone's off the recording, the
  voice's off the WAV the API returned, never off the text — and a spoken line is metered
  once: the turn it becomes counts the reply alone. The Gemini client moved out of the
  gitignored weekly into a public `speech` module so the box and CI can run it; its price
  is in no table yet, so its seconds are counted and not charged, and the module says so.
  Seconds to first sound, not a conversation, and nothing on the page pretends otherwise.
- `targum mcp` adds the same tools to Claude Desktop or Claude Code over stdio. The one
  registry the chat runs on is served as it stands — the library measured against your
  words, your shelf, your ledger, a suggestion, a build's state, a link described, a text
  priced — and nothing that spends: a quote over MCP is information, and the press that
  starts a build stays on the page where the card is. The `mcp` SDK is an optional extra,
  so a plain install carries nothing for it.
- Hebrew sentences are drawn by rule, and no Hebrew text passes through Stanza at any
  stage. The annotator swap moved every Hebrew word off Stanza's NonCommercial models and
  left every Hebrew sentence boundary on them — DICTA takes a sentence at a time and
  publishes no splitter — so `LICENSING.md` was claiming more than was true.
  `segment/hebrew.py` splits Hebrew on terminal marks with four rules read off the shelf:
  a closing quote or parenthesis after the mark keeps the quoted sentence inside the one
  quoting it, a dash after it keeps a speech tag with its speech, an ellipsis alone is a
  pause, and an initial's full stop is not an end. `HebrewSegmenter` holds Stanza for
  every other language the way `DictaLemmatizer` does, `StanzaSegmenter` now refuses
  Hebrew outright, `Annotator()` with nothing passed reads Hebrew through DICTA rather
  than Stanza alone (the gloss command, the weekly's gauge and two scripts reached that
  default), and `targum models fetch he` no longer fetches Stanza's Hebrew models at all.
  Measured on the 47 readers before switching: the rules and Stanza differ at 2,768
  boundary positions of the 18,490 Stanza drew (15.0%), almost all of them exclamation
  marks Stanza had never split on, plus 327 speech tags it had cut off their speech and
  closing quotes it had put at the start of the next segment. Review before landing
  found that `DictaLemmatizer` routed on the raw language tag, so a text whose front
  matter said `he-IL` or `iw` had been reaching Stanza's Hebrew models since the swap;
  it routes by code now, and the Stanza lemmatizer refuses Hebrew as the segmenter does.
  The DICTA weights load once per process rather than once per annotator, since the
  weekly's gauge builds one per attempt. A text on a shelf keeps the segmentation it was translated under, because the
  pipeline reuses `segments.json` by document hash and the segmenter's name is a record
  rather than a key; `scripts/measure_segmentation.py` reproduces the count and prices
  what a forced rebuild would re-buy (targum-internal#146).
- The shelf can say "video", and a YouTube address is turned away at the paste. A row says
  one word, `video` or `audio` and never both, since a video can be listened to as well;
  the fact is derived from the recordings the way `spoken` is rather than written into the
  catalogue by hand, and the Media select gains "With video". An address pasted into the
  add box is recognised as it is typed and again at the button, before any request leaves,
  and the notice names the two doors that do open: upload the file, or run `targum build`
  on the reader's own machine, with the command behind a Copy button. A video that was
  fetched now links home at the line being read. The build adopts what it fetched, so the
  address was being lost; the manifest keeps `home` and the part's offset into the whole
  video, and the page carries one canonical watch link, never for an uploaded file, which
  has no home to link to (targum-internal#136).
- `LICENSING.md` records the Nakdimon weights. The diacritizer's model ships inside the
  `nakdimon` wheel, so every install of targum redistributes it and the box serves its
  output commercially. The wheel carries one licence, MIT; the model file has no licence
  of its own and no model card; and MIT grants distribution and sale so long as the notice
  travels with any copy. The training corpus has no licence at all, and no one in its
  chain attached a NonCommercial term, which is the Stanza question in a weaker form. Both
  are written down in the section that already holds that caveat. No code
  changed (targum-internal#31).
- `scripts/screen_candidates.py` screens a recording before it screens its words. A
  YouTube address, or a local recording with a subtitle file beside it, now passes three
  checks before Stanza is loaded, all of them taken off the artefact rather than its
  metadata: the audio track's own language tag, how much of the recording the subtitle
  track covers (the last cue's end over the duration, gated at 95%), and words per minute
  as a flag outside 80–118. Twelve licence-verified Khan Academy videos had passed the
  text screen; one served another video's subtitles and stopped at 54%, and it is now
  rejected without anybody watching it. A cue at 99:59:59 is dropped and counted rather
  than read as a hundred hours of coverage. The parsing and the gates live in
  `targum.screen`, tested on fixtures, and nothing is downloaded but metadata and the
  track. Each output row carries `reader_publishable` and `corpus_exportable`, both off
  the one verdict `licensing.py` computes — which gained `derivatives`, the question a
  free reader asks and export does not — and rows are ranked so the band the shelf is
  thinnest in comes first (targum-internal#139).
- A block can name its own language. Daniel and Ezra turn into Aramaic mid-book and
  back, and a document with one language sent their Aramaic through the Hebrew pipeline:
  Stanza tagged half of it as names and read יָת as the Hebrew verb נתן. `Block` and
  `Segment` now carry an optional `language`, meaning the document's where absent, so
  every artifact on the shelf still parses; the Sefaria ingester marks Daniel 2:4–7:28
  and Ezra 4:8–6:18 and 7:12–26 as `arc` (Daniel 2:4 whole, a verse being the boundary a
  block allows; Jeremiah 10:11 and the two words of Genesis 31:47 are below the block and
  stay Hebrew, and the ingester says why); the segmenter never hands such a block to a
  model built for another language; and the annotator leaves it without tokens rather
  than glossing it as Hebrew, so no card claims a dictionary form the word does not
  have. Difficulty counts nothing for it. The reader draws those rows under `lang="arc"`
  and names the turn once above the row where it happens — "Aramaic" over Daniel 2:4,
  "Hebrew" over 8:1 — so the switch is seen rather than inferred from words that have
  stopped answering to a tap. The rule is in the annotator's name, so both books are
  read again on their next build, for nothing (targum-internal#66).
- The word card says which Hebrew a word belongs to. The register table has ridden
  beside the lemmas since it was built and nothing read it; the card now draws the line
  it was built for, on the few cards where scripture and the street disagree about a
  word and on no others: "biblical · rare today" in a Tanakh, "biblical · an import
  here" in a text written today, "modern · not in the Tanakh" the other way about. The
  words live in the reader, so rewriting them re-annotates nothing (targum-internal#140).
- An Anki deck from the word list. The two CSVs were a spreadsheet's files, and most
  people learning Hebrew keep the words they are drilling in Anki, where a card wants
  what a column cannot carry: the word as it is pointed on the page on the front, and on
  the back its meaning, the sentence it was first met in, and for a verb its root and
  binyan. A Masoretic text gives its cards the vowels without the chant. Tab-separated
  under Anki's own header lines, so it imports as it is, filed under `targum::` and the
  text's name; phrases make a deck of their own, the way they make a file of their own
  (targum-internal#39).
- `targum preflight` on the hosted box no longer asks for `yt-dlp`. The box never fetches
  from YouTube — the paste is refused by name, and the fetch is a command-line door — so
  the check passes there with a note saying so, and warns only where the door is real. A
  warning that is always wrong is one nobody reads, and it was taking the real one beside
  it, that backups never leave the box, down with it (targum-internal#143).
- `NOTICE`, at the root and in the wheel. The AGPL is a licence on the code and reserves
  nothing about the name; the notice says that "targum" is the project's name and that a
  derived product or service is not called by it. `LICENSING.md` sends a reader there
  from the sentence that grants the code (targum-internal#79).
- A reader that starts before its store has answered can no longer bury the better copy
  it never saw. The store gives the shelf half a second and starts the page on
  `localStorage` regardless, which on `file://` is the copy that may have lost a write;
  a write out of that page then carried a fresh stamp, and from that moment the shelf's
  newer copy could never win again — a slow read became a permanent bad write. A page
  started that way now keeps its writes below the shelf's copy until recovery lands and
  shows the shelf was not ahead, and the shelf wins on the next opening if it was. The
  same recovery now also sends the shelf a write whose mirror never committed, which is
  what leaving a page mid-write used to cost (targum-internal#154).
- `targum measures` — the six beta questions, counted off the store. Whether a reader
  comes back for a second text, by the week they joined; the first text and whether it
  was finished; which of the two shelves each reader has opened and how many readers of
  the Tanakh have opened anything else in Hebrew; days since joining; and texts finished
  and days read, per reader per month. No model is asked and nothing is spent. Three
  answers are not in the store — a play never reaches it, the place in a text is kept in
  the browser and never synced, a session carries no device — and the report says so in
  each answer's place, with what would have to be recorded first, rather than printing a
  number that stands for something else. Nobody is named in it (targum-internal#50).

### Added
- You can talk to targum about the text you are reading (2026-09-11: "when I am reading
  something I want to literally be able to chat with it"). A served reader carries the
  same pill and drawer every chrome page has; the reader says where you are — the text,
  the section, the sentence across the middle of the window or the one you last tapped a
  word in — and says it again as you move, so the drawer shows the sentence above the
  box, sends it with every line, and offers one press that asks what it means. A word's
  card still answers two turns in place, and "Continue in chat" now goes on in the
  drawer beside the text. The conversation there is in Hebrew at your level, as it is
  everywhere, and so is a word's card now: a note of where you are decides what the
  answer is about, never its language, and the card draws the answer in the
  conversation's shape, the Hebrew with its English under it. Off a disk the reader
  carries nothing to talk to, and the page still fetches nothing by itself.
- Learn is the reader, the size of the screen (2026-09-11: "less empty space and more
  filled up by the reader — especially on larger screens; on mobile the reader can take
  up the whole screen"). The sheet runs the width of the window under one head row —
  Continue at the start, your count of words at the end — and its window is the height
  of the screen under it; the shelf keeps its reading width below. On a phone the sheet
  comes first, edge to edge, the height of the screen between the two bars, with the
  count and the shelf under it. On the front page the reader's kept list stays out of
  the sheet. The sheet's title, what it is, how far you are and Open stand at its head,
  above the text, so the first thing on the page says what you are looking at. Decided
  with David the same day: the page opens with a greeting and today — the time of day
  and your name, the date and the week's portion where the box carries it — with your
  count of words on the same line; beside them one control of doors, one press each:
  Continue reading, Suggested — a text that fits your level and interests, picked as
  the conversation's "Something to read" is but with no conversation (`GET /suggest`,
  leaning towards the registers you already read; a suggestion you have finished makes
  way for the next) — and Subscriptions, one door however many you follow, with a menu
  under it that marks a newest instalment you have not seen and names the one in the
  sheet. The
  conversation stays the pill at the foot of the page, and whatever it offers opens in
  the sheet. The date carries the Hebrew date in parentheses. For a new reader the
  count's place says what to do here. The weekly is named Weekly News Digest wherever a
  series is named.
- The sheet on Learn draws the reader whole (2026-09-11, live: a subscription there was
  "missing most of the reader features including translations and toggles"): the bar
  and the kept list are drawn in the sheet as on the reader's own page; what the front
  page still changes is that links stay in the frame and a visit counts at the first
  press. Open on a subscription goes to the reader, never to the series' own page. And
  Suggested is never simply missing: with no pick from the server, the catalogue's own
  next step is the suggestion.
- The reader's kept list scrolls as its own thing (2026-09-11): a thin bar at the
  panel's outer edge rather than a wide one drawn between the rows, and reaching the
  end no longer scrolls the text behind it.
- A conversation opened again keeps its cards (2026-09-11). The card a text was quoted
  on was drawn from the live stream only, so the drawer in a reader — reopened on every
  page — showed targum saying "press the card" over no card. Each answer now comes back
  with the cards it quoted, as the texts stand now, and a card for a page on the web
  links to it by the site's name. And nothing is "built" to you any more: a text is
  getting ready, and then it is ready, in the card, in the bell, and in what targum says.
- A command palette on every page (2026-09-11): ⌘K, or the search in the bar, finds a
  place, a text on your shelf or in the catalogue, or a conversation, and Enter goes
  there — a conversation opens in the drawer.
- The sheet on Learn says how long is left, "about 12 min left", from the sections the
  reader records as finished and the text's own length, and draws it as a line along
  its foot (2026-09-11).

### Changed
- The verb follows the medium. Buttons and labels assumed a reader was there to read, and
  many come to listen and to watch. A door on Learn now says Continue reading, Continue
  listening or Continue watching by what it leads to, its lead button says Read, Listen or
  Watch, the hint over the sheet says the same, and a Library row's build button says
  Start reading, listening or watching. "Listening" is for a text that began as a
  recording — a talk, an imported podcast — and not for a text with a reading attached,
  which is most of the shelf. Where no row is known yet the word is neutral: Add asks
  "What would you like to learn from?" and its button says "Open it". The ledger counts
  "days on targum" and "words learned on targum". "{share}% read" is "{share}% through",
  "Recently read" is "Recently opened", "Read next" is "Up next", and three sentences that
  said "the shelf" say what they mean. English and Russian moved together, and a new test
  fails when an English sentence changes and its translation does not: `strings/from/`
  records which English each translation was made from, and
  `scripts/stamp_strings.py` stamps it again (design.md §6, targum-internal#337).
- For a new reader, the conversation's first exchange goes on (2026-09-11): once words
  are marked, targum's next turn is a text at that level, asked for without a model
  turn, so a text is two presses away without leaving the page. The count line on Learn
  waits for ten known words before it counts; until then it says what to do.
- The bell keeps what you put away, says when the month's hours are three quarters gone,
  and says when targum answered a conversation while you were away — the list now
  carries when you last opened each and when targum last answered (2026-09-11). Follow
  on a subscription is a switch; the Library's filters fold behind one word, its search
  staying out; the last small-capital labels on the desk are in normal case.
- The desk grows up, phase 1 of five (2026-09-11: "the whole design feels clunky, like
  it's from 2016 not 2026"). Corners on the desk's own scale — 8 controls, 12 rows and
  fields, 16 cards, 24 sheets — named by token; depth in three shadow tiers instead of a
  line around every box, a hairline only where two same-tone surfaces meet; the bar is
  glass, sticky where it is one row, with the places as tint pills; buttons are three
  kinds — filled, tonal, ghost — and all pills; fields are wells with no line and a ring
  on focus; one motion curve, 240ms in and 160ms out, and a press that gives. design.md
  §8 says its radii are the reader's and §13 carries the desk's; `test_brand.py` admits
  the new corners. Every chrome page changes a little at once and nothing changes shape.
  The plan: https://claude.ai/code/artifact/8408e102-f2aa-4ac3-9da7-3cb2a91ab186.
- Phase 2: Learn and the drawer. The shelf loses its column heads and its fold, its
  covers take a row's corners, See all is a ghost pill, and the one label on the page is
  a heading in normal case; in the drawer your turns are tint and targum's are on the
  card, the box sits on its own strip at the foot, and the drawer settles out the way it
  came in (2026-09-11).
- Phase 3: rows, not tables. Your Words and the may-already-know checklist are rows —
  the word large in its face, what is known of it on a second line, the column heads
  gone — with the checklist's two presses on a glass strip that stays at the foot while
  the list scrolls; the Library's sort head is a row of pills and every text a row with
  a row's corners (2026-09-11).
- Phase 4: the phone. The three places are a bar at the foot of the window, a glyph
  over each word, on glass; the top bar keeps the mark, the bell and your picture; Talk
  to targum is a round button above the bar; the account's and the bell's panels come up
  as sheets from the foot (2026-09-11).
- Phase 5: the reader's own chrome — its bar on glass with pill controls, the word card,
  the keys and the picker on the card's corners and the floating tier, its phone sheets
  on the sheet's corners; the page's lines, faces and brown untouched (2026-09-11).
- Talk to targum is a pill at the foot of every page, and Learn is the reader's own
  highlight (2026-09-11: "'talk to targum' can be in the sticky CTA on every page that
  opens up for you — doesn't actually have to live on any page. Learn page can literally
  just be a highlight of the reader"). The pill opens the conversation as a drawer — from
  the edge on a laptop, a sheet from the foot on a phone — holding the conversation page
  framed; nothing is loaded until it is opened, Escape and the scrim close it, and it is
  open again on the next page since the conversation is not over. A text it offers opens
  in the sheet on Learn and on the reader's own page anywhere else. Learn keeps the
  count, the sheet across the row at a reading height, and the shelf; Hide and Expand
  went with the card they worked on.
- Learn is the room you learn in, not a lobby (2026-09-11: "it's no longer a home page
  but an actual page for learning"). The Read row, the word and phrase panels and the
  may-already-know checklist left it; the sheet, the conversation and the shelf stay.
  One sheet for both Hebrews: the track opened most recently takes it. Your Words is a
  page behind the account — the words, the checklist, the phrases — linked from the
  account panel on every page. The checklist is the conversation's first exchange for
  a reader with a ledger of nothing and no conversation, and lives on Your Words after.
  The Library carries Your subscriptions above the list: the weekly, the weekly portion
  and each learning cycle, each with where it is this week, Follow and Open;
  `GET /series` answers where each is. A followed series' newest instalment takes the
  sheet on Learn the first time it is seen and is said in the bell on every page.
  Following is kept on the account (`/account/follows`) as well as in the browser, so
  the row is the same wherever you sign in — and the server mails followers when an
  instalment lands, once, with a one-press door out (`/series/stop`); the weekly keeps
  its own mailout. The row is a panel on the profile, behind the account, and the
  account panel links to it: the main pages stay as simple as they can.
- The reader on the front page works, and the conversation can be put away. The sheet
  is the reader itself, framed: a press in it marks a word, turns a page, opens a
  chapter; its own links stay in the frame and every other link opens the page; a visit
  is counted at the first press, not at being shown. Hide on the conversation's card,
  or Expand on the sheet, puts the conversation away — the sheet takes the row and grows
  to a reading height — and a pill fixed at the foot of the window brings it back; the
  choice is remembered in the browser. A text the conversation offers opens in the
  sheet first, beside the conversation, and Open goes to its own page. In the frame,
  New is drawn only once a conversation is open, and the empty-state line is not drawn
  at all (2026-09-11: "the 'new' button is completely pointless, and you turned this
  back into a wall of text").
- Notifications are a bell in the bar. What is building and what is ready used to be one
  pill fixed at the foot of the window showing one build at a time; now the bell in the
  top corner carries a count, and the panel under it lists every build, newest first,
  each with Open when it is ready and its own ×. Putting a live build away still asks to
  be told by email where the server can (2026-09-11).
- Two lines said the active way (2026-09-11): the box's placeholder is "Write in Hebrew
  or English", and a text's fit is "You know 62% of its words" on the sheet and in the
  chat's suggestions.
- Words you may already know gathers pages until at least ten words remain: a page of
  fifty set against a ledger that held most of it came down to one or two words at a
  time (2026-09-11).
- Words you may already know works with checkboxes: one on every row, one at the head
  that checks the page, and "Mark checked as known" writes the checked words as known
  and passes over the rest, since they were looked at and left; "None of these" passes
  the page. It used to be all or nothing — "I know all of these" or "Not these"
  (2026-09-11).
- The chrome has a system of its own, the desk (design.md §13), and the front page is
  the first page on it: every chrome page stands on the desk in the chrome's own face,
  Source Sans 3, carried in the page like the Hebrew faces; the header is the ink bar;
  cards lift off the ground; teal marks every control; and the text to carry on with is
  drawn as a sheet lying on the desk — the reader itself, framed as a picture of itself
  at the place it was left, with its title and one press under it — beside the
  conversation, which is the conversation page itself framed without its bar
  (`/chat?embed=1`): what is typed there is answered there, and a text it opens opens
  in the page that holds the frame. A framed reader is told it is a picture
  (`?preview=1`) and counts nothing as read; both frames may be framed by this origin
  and by nothing else. The reader never loads the face. `test_brand.py` widens its palette and type
  scale by exactly what §13 names. The desk holds from a small phone to a television:
  the rem scales from 16px to 22px with the screen, a chip cuts a long title short
  rather than running out of its card, Read is one row of cards, the weekly is a row
  that reads, and the building pill takes the foot of a narrow window; checked in the
  browser at 320, 375, 430, 768, 1024, 1440 and 2560 wide (2026-09-11).
- The front page is in named parts, and a line typed there is answered in place. Under
  the count, Talk to targum with one sentence saying what it is, the box, the things
  most readers ask as verbs, and the thread opening under them — the conversation page's
  own script, run on Learn — then Your conversations, then Read with its own sentence.
  The parts step down with space rather than rules; `box.js` is gone (2026-09-11, from
  looking at the page: "nothing is labeled", "I can't really tell that it's a chat", "I
  should not be sent to a new page").
- The conversation page is the viewport: the thread scrolls inside itself and the box
  stays in view however long the conversation, where it sat under a thread of unbounded
  height and scrolled away with it. Who said a turn is told by where it stands — the
  reader's lines set in from the start, targum's from the end, the same ink — and the
  name rides as the turn's label for a screen reader, where a word stood over every turn.
  An answer arrives by appending its tail rather than redrawing the line on every piece,
  with a caret while it writes; the thread follows the newest line only while the reader
  was at the bottom; a new turn fades in over 200ms and not at all for a reader who asked
  for no motion (targum-internal#247, from the notes of 2026-09-10).
- Hear a silent text. On a Hebrew section with no recording, This text carries one
  door, "Hear this section", with what it costs in the reader's own hours beside it.
  The press claims the estimate in the hours a recording comes out of, the section is
  read aloud one line at a time so the spans are exact without an aligner, the lines
  land as one part in the audio manifest beside the reader, and the page is rendered
  again with the audio in it and every per-line control; settled to the clip's own
  seconds. Drawn only while the voice has a price beside `transcribe.PRICES`, which it
  does not yet: an unpriced voice is not for sale (targum-internal#246, from the notes
  of 2026-09-10).
- Words you may already know, on Learn under Your Words: the commonest words of modern
  Hebrew that are not on the ledger, fifty at a time, with the meaning the glossary
  already holds, and "I know all of these" — every mark an ordinary known word, so the
  count rises because it did, and never a level a reader could claim. "Not these" passes
  a page over. `/words/common` serves the list and buys nothing; a reader with no ledger
  who says they read Hebrew is told once where it is (targum-internal#245, from the
  notes of 2026-09-10).
- How much of a text a reader already has is estimated before it is quoted: the
  ledger's known forms and the commonest words against the text's tokens, a prefix or
  two allowed, no lemmatizer. The card says it in words — "You know about 7 words in
  10 here" — `describe_source` and every quote carry the number, the library search
  applies the reader's own ceiling when the model names none, and the prompt names the
  target: 0.8 for a first read, 0.65 for something harder (targum-internal#244, from
  the notes of 2026-09-10).
- The line under each Hebrew line in a conversation is in the language the account
  reads into, where it was English by name: the contract names it, the record's
  meanings are looked up in it, and the read-back builds into it. A first visit from a
  browser in Russian is asked once, in Russian, whether the lines should be in it;
  never guessed silently (targum-internal#243, from the notes of 2026-09-10).
- The recast says when it corrected. A recast that differs from what the reader wrote
  in Hebrew is labelled corrected, the words that changed carry a mark, and one folded
  line under it — the model's `~ ` line, what changed and the rule, one sentence — opens
  on a tap; open for a reader with no words yet. A line that was right, or written in
  English, gets nothing, the body still does not lecture, and a text written from the
  conversation carries no `~ ` line (targum-internal#242, from the notes of
  2026-09-10).
- The English under each Hebrew line in a conversation is folded, and a tap on the pair
  opens it — the gesture that opens a word's gloss — with one Show English at the head
  of the thread for all of it, remembered. The recast stays open, and a reader with no
  known words sees it all open. "I would just ignore the Hebrew and read the English"
  (targum-internal#241, from the notes of 2026-09-10).
- The things most readers ask are buttons under the box on Learn and in the empty state
  of the conversation page: "Something to read", "Continue *title*", "Use my new
  words", "What do I know", "News today", "A word I am stuck on" — each drawn from the
  record and standing only where its condition holds, never under an answer. A press is
  Send with a fixed line; the first is answered by the server from the library with no
  model turn and no spend, as the same card the model's own quote hands the page, with
  "Another" under it (targum-internal#240, from the notes of 2026-09-10; design.md §12
  records that this reverses a cut of 2026-09-06).
- A way back to a conversation. A row writes the conversation into the address, and the
  address opens what it names, so a conversation can be linked to and the back button
  goes to the one before; each row says when it was last opened. On a phone the list is
  a sheet behind a pill at the top of the page, where it used to sit under the whole
  thread. Learn carries the last three under the box with the door to all of them. The
  list is a page of fifty with More at its foot, where it used to be every conversation
  ever in one answer (targum-internal#238, from the notes of 2026-09-10; design.md §12
  records that this reverses a cut of 2026-09-06).
- The chat's prompt is cached whole. The block after the breakpoint — the reader's
  words, the bring-back slice, the exemplars — was drawn afresh every turn, and since
  the history comes after it, the whole conversation fell out of the cache every turn;
  one conversation now sees one draw, seeded by its id, and the next conversation the
  next. The ledger block and the last message carry breakpoints of their own, so a turn
  reads the history back rather than paying for it again, and what the cache read and
  wrote is counted and priced on the receipt, where until now it was read past
  (targum-internal#239, from the notes of 2026-09-10).
- The month's hours are off the conversation page, where they stood in the side column
  on every visit. The count is under the ledger on Your Progress, with the day the
  month turns, and in the account panel on every page; the box says it only once three
  quarters are used, so the cap is not the first anybody hears of it. `/account/me`
  carries the hours, reckoned in the one place `/chat/list` already reckoned them
  (targum-internal#237, from the notes of 2026-09-10).
- A reply is at most three Hebrew sentences, the recast left out; one sentence and the
  door when a text is handed over; six lines at most when the answer is a list. "A few
  Hebrew sentences" was a median of 36 words over five lines, ten with their English, on
  the conversations stored so far, and the notes of 2026-09-10 called it too much to
  read. `scripts/measure_reply_length.py` counts what real readers got, and
  `scripts/eval_grading.py` now records `hebrew_words_median`, with a floor of 25 in
  `evals/floors.json` (targum-internal#236).
- The box is one row: the `+`, the field, Speak and Send side by side, on a phone as on
  a desk, where the three buttons used to sit on a row under the field. Speak, Send and
  Hear are drawn rather than written — a microphone, an arrow, a loudspeaker, from one
  sprite to §7 — with the word kept as each control's label, so nothing a screen reader
  says has changed; the `+` stays typed. The field grows with what is typed and shrinks
  back when the line is sent (targum-internal#235, from the notes of 2026-09-10).
- The chat's web search looks at the whole web, six searches a turn instead of three.
  Until now it was held to the known Hebrew sites, with a card a reader pressed to widen
  one turn: a list the model could not see made a gap in it look like an answer, and the
  card cost a second turn every time the list failed. A search is a cent inside the
  turn's own meter; what keeps the answers Hebrew is the Hebrew the model searches in
  and the Hebrew share `describe_source` counts before anything is offered. Gone with
  it: `offer_wider_search`, the `wider` flag through `/chat/say`, the "wider" stream
  event and the Look wider card. `sources.allowed_domains()` stays as the record of
  which sites are known and measured.
- A verb's meaning is filed apart from a noun spelled like it. DICTA names many verbs by
  their present participle, and off the Tanakh a participle is a noun as often as not:
  מְשַׁנּוֹת, "are changing", was filed under משנה with מִשְׁנָה and its card read
  "doctrine; teachings" beside the verb's own grammar line. `Token.glossed_as` now files
  every verb under its lemma with " (verb)" after it, the way a pointed headword files a
  contested biblical spelling; the lemma stays the word's identity for marks and bands.
  Computed rather than stored, so a plain `targum rebuild` re-keys every page without
  re-annotating; the changed keys are bare until re-bought (about $4.20 for every verb
  through `rebuild --gloss`, or a word at a time on tap). `targum correct` takes
  `'משנה (verb)'` for the verb. The card's question to the chat now carries what the card
  shows, and the note says the model cannot change it.
- The Hebrew contract no longer says "give the reader something to answer". With "a reply
  may also simply end" one bullet earlier and the bring-back words in the same block, the
  model was ending every reply in homework built from those words.
- Web search rides along unless the box says not (`TARGUM_WEB_SEARCH=0`). It was off
  unless asked for, and a reader who asked for something to read online was told the
  box could not look. Three searches a turn at most, each counted, inside the same
  rails every turn is; what it may look at is still the publishers' hosts and the
  public ones.
- Natural Hebrew before the list. The contract asked the chat to stay inside the
  reader's words with at most one word outside per sentence, and a wall like that bends
  sentences. It now says: prefer the reader's words wherever a natural sentence allows,
  never bend a sentence to avoid a word, and bring new words in on purpose — two or
  three a reply, chosen to be met again, each with its English, and used again a few
  lines later. Comprehensible, natural, one step at a time; the outside share is still
  recorded on every turn for the eval.
- A first day has no ledger. A reader who has marked nothing is not written to at 800
  common words and left there: the chat is told to keep to the commonest of them, keep
  every sentence short, ask what they have read in Hebrew so far — never what level
  they are — and offer one short text to start with, because words are marked while
  reading and that is how a ledger begins. And the foot of the record no longer tells
  them they knew 0% of it: it says how many words there were and that none are marked
  yet.
- The Hebrew the chat writes is written as Hebrew. The recast of a reader's English
  was carrying their grammar mistakes and their English word order into the line of
  record, and the model's own lines read as translated English ("זה ישר" for
  "plainly"). The contract now says the recast is what they meant, said the way a
  Hebrew speaker says it, and that its own lines are written in Hebrew first, the
  English under each being the English for the Hebrew and not the sentence it started
  from.
- The chat knows the ladder a reader may name. Asked for "a bet plus level", it did not
  know what that was: the rungs and what each is reckoned to want are written into the
  prompt from the one table `level.py` keeps, and it is still told never to hand the
  reader's own rung back.
- A sense bought bare is grounded by the first sentence that meets it. The catalogue holds
  glosses bought without a sentence, and asking again without one returns the same answer:
  the held gloss for עם is "people; nation", with the preposition not there at all. So the
  catalogue is not re-glossed in bulk. A bare sense is re-bought once, the first time a
  reader taps the word in a sentence, and the grounded answer stands for every reader
  after. `Sense` and the cache record carry `grounded`, absent on everything glossed
  before today, which is the point; a provider failure on the re-buy hands back the held
  sense rather than a 502. The ceiling is what a bulk pass would have cost, but the spend
  is on demand and only for words readers actually meet (targum-internal#42).
- The box installs the CPU build of torch. PyPI's Linux wheel is the CUDA build and
  brought 4.9 GB of driver libraries to a machine with no GPU; the deploy now resolves
  against PyTorch's CPU index beside PyPI, which changes torch alone and drops the
  nvidia, cuda and triton packages, every other package staying where PyPI put it
  (targum-internal#93).
- The export carries who a reader said they are. `/account/export` already looped every
  kind the account syncs — words, meanings, phrases, texts and the days somebody read on,
  which is what the progress page is made of — but the name typed on the profile page and
  the languages chosen there are not a synced kind, and left with nobody. Both are in the
  file now. The nightly copy needed nothing: it takes the database whole, so a table added
  tomorrow is in it tomorrow, and a restore is now run end to end in the tests and judged
  by the same export rather than by a count of words (targum-internal#17).
- `targum repair` can take a space out. The spacing repair once cut after every final
  letter it found, so a scanned text with ו read as ן came apart into a lone final letter
  and the rest of its word, and a text built then still carried the space with no way to
  close it. A lone final letter is not a word, so the space in front of the word it belongs
  to comes out again — the one join the text itself can prove, and a letter an
  abbreviation's gershayim touches is never it. Every built text was scanned and all 611
  are clean (targum-internal#86).

### Fixed
- A build request can no longer have the server read a file off its own disk. The Add
  page's door took `source` and `translations` as given, and the ingester reads a path
  as readily as a link, so a signed-in request naming a path got that file back as a
  text or as its translation; the door's own docstring said nothing could. `source` must
  now be a link or a fetcher's identifier (`ingest.fetchable`), or a source the catalogue
  names; `translations` is taken only where the catalogue holds that list for that text,
  which is all the Library's button ever sends. The chat's quote tool shares the rule and
  stops letting a path with a colon in it through. Carrying `translations` no longer lets
  a `from` targum does not read past the check either. Links were already safe: the URL
  ingester refuses private addresses on every hop.
- Speech has a price, and every money ceiling sees it. The voice was counted in seconds
  and charged nothing, so a spoken reply and a read-aloud section were claimed at $0,
  and the box's day, the account's and the chat's — all sums of claims — could not see
  a cent of it; an admin had no bound at all. `speech.PRICES` holds Gemini 3.1 Flash
  TTS at $0.03 a minute ($20 per million audio tokens at 25 a second), in its own table
  because `transcribe.PRICES`'s dearest row is the fallback quote for a recording. A
  spoken reply is claimed at that rate for its words and settled to the clip, onto the
  conversation's total too. Pricing it opens "Hear this section", as #246 decided, and
  that door had two faults waiting behind it: the press claimed before its job was
  written down, so the reservation updated no row and went nowhere, and two presses made
  the section twice. The job is written first now, and a second press joins the first.
  A voice that stops part-way settles the lines it already said instead of releasing
  them, and a spoken reply that fails in any way gives its claim back. A test fails when
  a model targum spends on has no price, so this cannot recur quietly.
- Stanza loads no model unless its training data has been checked, and none has.
  `LICENSING.md` said Stanza kept "every other language it served" once Hebrew left it,
  on the assumption that only Hebrew's treebank was NonCommercial. It was not: English's
  default model includes GUM and Russian's is SynTagRus, both CC BY-NC-SA, and every
  build carrying a published English prose translation split that English with it
  before lining it up. `segment/stanza_segmenter.AUDITED` lists the language and exact
  build that may load, and is empty; the download, the tokenizer and the lemmatizer all
  refuse anything else before importing Stanza, including `hbo`, which slipped past a
  check on the literal `he`. Sentences in a script with capitals are drawn by rule
  (`segment/cased.py`: the Hebrew rules taught case and a short abbreviation list per
  language), and Yiddish and Aramaic paragraphs, which used to fail the build at Stanza,
  are split by the Hebrew rules. A matched alignment is keyed on what split the
  translation, so the eleven affected alignments line up again for nothing rather than
  pointing at segment ids that no longer exist. Hebrew splits exactly as before, no
  annotator name moves, and no translation is bought. `LICENSING.md` states the rule now:
  a model trained on NonCommercial or ShareAlike data is not used.
- Buying a recording's second part, or a book's next chapter, no longer rebuilds the
  reader without a word to tap. Every reader is built through one place, and that place
  read `words` off the door's options and took silence for no; the part and chapter
  doors write their own options and never said it, so the reader came back with no
  marks — the first part's included — and the job said `done`. The chat's two doors had
  been through this once and were mended one at a time. Now a door that says nothing
  gets words, since nothing anywhere asks for a reader without them, and a door that
  says `words: false` out loud is still heard.
- A door the model spelled with the wrong final letter opens. Told to copy a reader's
  path exactly as the tool returned it, the model wrote בסטארטאף for the folder
  בסטארטאפ, twice in one conversation, and the door answered "not found". A name that
  differs from a folder's only in its final letters is sent on to that folder, query and
  all, where exactly one folder matches.
- A mark that moved to a word's new name when the annotator changed (targum-internal#141)
  now reaches the account. The move stamped nothing and buried nothing, so the sync never
  sent the record under its new name and the account kept the old one: a second device
  brought the orphan back on its next pull, and the chat's ledger, which is read from
  the account, never learned what the word is now called. The moved record is now
  touched at the move and the name it left is a tombstone — the two facts a reader's own
  delete leaves — and a name this browser has buried more recently than the account's
  record of it stays buried on the way in, the same newer-edit-stands rule the account
  applies on a push.
- On a machine somebody runs themselves the chat's dollar-a-day rail is off: the reader
  is the operator, whose `--budget` is the ceiling. An evening of testing was told to
  come back tomorrow by its own laptop. Hosted, the rail stands.
- A browser that moved on before a JSON answer landed printed a traceback in the
  terminal for every dropped request; the stream already treated a broken pipe as the
  reader leaving, and the plain answers do now too.
- A conversation titled with a long first line pushed the rail out under the thread,
  where every title was cut off behind the raised paper: a grid item's minimum width is
  its content unless told otherwise. Measured in Chromium now.
- Sonnet 5 was priced at 3/15 per million tokens in `PRICES`, which is Sonnet 4.6's rate;
  it is 2/10. `Usage.cost()` reads that table to settle the ledger, so every hosted build
  since the model arrived was recorded at half again what it cost, and `targum usage`
  could not have agreed with the bill.
- yt-dlp no longer speaks to readers in its own voice, and where YouTube is fetched from
  is a setting rather than an assumption. A reader who pasted a YouTube address on the box
  was shown, in the red box on /add, a paragraph naming `--cookies-from-browser` and two
  GitHub wiki pages: `video/youtube.py` carried the binary's last stderr line verbatim
  into `job.error`, which is right for "Private video." and wrong for a note addressed to
  whoever runs the binary. The line is now carried only where it is a fact about the
  video; a sentence holding a flag or a URL is dropped for targum's own, which names the
  door that does open — a video file uploads. `fetch` and `describe` had two copies of
  that logic and only one was ever read; they share one now.
  Behind it, why the fetch failed at all. Measured on the box: the same video answered on
  a laptop and came back "Sign in to confirm you're not a bot" on targum.page, and so did
  a 2005 video with no restrictions of any kind, which is the control that rules out
  anything about the video. Every player client failed, `-4` and `-6` both failed, and
  neither a JavaScript runtime nor a proof-of-origin minter helped: YouTube has flagged
  the Hetzner range, and nothing that runs *on* the box answers that. So the fetch has to
  leave from somewhere else, and `TARGUM_YTDLP_PROXY` is where that somewhere is named —
  a tunnel to a machine YouTube already trusts, or a residential proxy. Not a cookie file,
  which would be a Google session living on the box, refreshed by hand, fetching on behalf
  of strangers, with a ban as the failure mode; a proxy is an egress and carries no
  account. `targum preflight` now says which half is missing, warns a hosted box that has
  no egress at all, and names a dead one by host and port only, because a proxy is bought
  with a password in its URL and that line is printed by the deploy and again into the
  journal. `deploy/provision.sh` installs deno, the minter (`bgutil-pot.service`) and the
  yt-dlp plugin into the tool environment that actually runs; `deploy/nftables-targum.conf`
  closes port 4416 to everything but the loopback, because the minter binds every
  interface at 1.3.2 whatever its README says, and the box ran no firewall at all.
- On a phone, a word's card no longer moves the page (targum-internal#155). The card was
  an occupant of the band at the foot, and the pages were cut again around it: a tap on a
  word turned 60 pages into 80 with the card up and 60 again as it closed, so one look at
  one meaning moved the screen twice, and the words in front of the reader changed each
  time. A word's card and a phrase's chip are now overlays — drawn over the page, the
  strip, the arrows and the sheet, and measured by nothing — and the page holds still
  until it is turned. `design.md` §12 records the departure. Two more that went with it:
  the first letter of a custom meaning used to open the sheet, which on a phone put the
  card and its field away mid-word (writing a meaning is what keeps a word for the first
  time, and the first word kept opened the sheet); and a keyboard that shrinks the window
  used to lay the pages out again for the sliver above it. The sheet now waits while a
  card is up, a height-only resize while a card's field has the focus is left alone, and
  on a browser that shrinks only the visual viewport for its keyboard — iOS Safari,
  Chrome on Android — the card is lifted to the visible foot of the window.
- `targum rebuild --gloss` buys the meanings the cache lacks, and the deploy passes it.
  A rebuild filled glossaries from the cache and never bought, which was right until an
  annotator started filing words under keys nobody had paid for: `oshb/2` reached the box
  and 92 of the 200 rows on the first page of Judges — היה, אמר, מות — opened on "look
  it up". Free stays the default; `--gloss` says what it bought and about what it cost,
  and buys bare, so the first tap on each word grounds it the way a build's do.
- Every count of words is the same count. "You know 1,285 Hebrew words" on Learn and
  "1,439 words marked known" on Your Progress were the same account at the same moment,
  and the gap was names and numbers: a name marked known has been left out of what
  counts as vocabulary since 2026-08-28, because knowing that אחשורוש is a king is not
  knowing a word of Hebrew, but the rule had been applied one figure at a time. The
  milestones, the ulpan ladder and Learn's headline filtered for themselves; the ledger,
  the status bar, the growth line and the day strip drew from the shared list and took
  the names. The rule now lives in the one place every chart reads from, so words
  saved, words learned and the bar of where they are move with words marked known, and
  no two figures on the page can disagree again.
- A word that shares its spelling with another is glossed as itself. הָאֵלֶּה in
  Deuteronomy 30:1 showed "curse; oath, pl. אלות": the scripture path takes the lemma
  from the Strong's headword and strips the points, so אֵלֶּה (these) and אָלָה (a curse)
  were both filed under אלה, one cache entry between them — and the first tap on one of
  Nitzavim's five curses grounded that sense for good, onto every "these" in the Tanakh.
  A token now carries its pointed headword where the lexicon has more than one word
  spelled that way (1,160 of 6,242 bare spellings; 2,851 headwords between them), and
  that is what its meaning is bought and filed under, on the page and at the tap. The
  lemma stays bare: it is the word's identity across every text — marks, counts, the
  list — and a reader's marks on אלה still cover both. Only the shared spellings are
  bought again, one gloss each, and only as texts are rebuilt. The annotator is renamed
  `oshb/2`, so every text is re-annotated on the next `rebuild --words`; that is the
  two-hour operation the docs describe and should ride with the segmenter change rather
  than after it. The pinned "curse; oath" under bare `אלה` on the live box is untouched
  by this and has to be dropped by hand.
- The first word of Nitzavim is no longer "modern · not in the Tanakh". The band table
  behind the Tanakh levels and the register line was counted with Stanza on 2026-08-24
  and never recounted after the hand-tagged lookup replaced Stanza on scripture and DICTA
  replaced it everywhere else; both lookups match the lemma exactly, so every headword
  spelled another way — half of them, `אתה`, `אני` and `הם` among them — was "not in the
  Tanakh", and a verse DICTA read wrote `ניצב` where the table had `נצב`. The table is
  now the Tanakh counted twice, through the two things that read it: once under the
  tagging's headwords, through the same function the lookup files words under, and once
  under DICTA's lemmas, since the tagging says `בוא` where DICTA says `הביא` and no rule
  folds one onto the other — merged on the easier band (`scripts/count_tanakh.py`). A
  name either reader can file a word under is a name the table has. It is also the
  first table with no Stanza in its ancestry. On a text that is the Tanakh the register
  line now never says a word is not in it — a miss there is a spelling the count did
  not see, not a fact about scripture. `tanakh/2` and `register/2`, renamed together so
  the shelf is re-annotated once. `targum preflight` says whether the tagging is on
  disk where the service can see it, because a box without it reads every verse with a
  model and used to say so nowhere (targum-internal#156).
- The `file://` canary watches the mechanism that was actually fixed. It wrote with
  `localStorage.setItem` and read back with `localStorage.getItem`, the one path
  `durable.js` does not repair, so it was watching a fault that was never going to clear
  while promising its `xfail` marker would come off when the fix landed. It now goes
  through the reader's own path and polls durable.js's IndexedDB shelf for `targum:place`:
  `localStorage` answering yes only proves `targumKeep` ran, which on `file://` is
  precisely the worthless answer, while the shelf answering yes proves the write
  committed. The marker is off (targum-internal#137).
- A verse link into a portion lands on the aliyah that holds the verse. A book is one
  chapter per file, so sending `index.html#16:20` on to the file that holds chapter 16 was
  exact; a portion's files are aliyot, and every one of the 71 built portions has a
  chapter running across two or more of them, so the same link opened on the first file
  of the chapter whether or not the verse was in it, and nothing scrolled. Each contents
  row now carries the first and last verse its file holds, and a verse takes the file
  whose range has it; a chapter alone, or a verse no file holds, still takes the
  chapter's first file rather than nothing (targum-internal#142).

### Fixed
- A word is a word of its language. An English name, a clock time or an emoji inside a
  Hebrew line came back a word: tappable, counted against "N of M known", and "Hannah"
  filed in the ledger as extremely hard, from a community notice photographed off a
  phone. A token with no letter of its block's script is now read past, in the reader
  and in the conversation's record alike. This is the annotator's `languages/3`, so
  every text on the shelf is re-annotated at the next rebuild — free of spend, not of
  time (see CLAUDE.md on renames).
- A word after an emoji is marked where the browser counts. Python counts a calendar
  glyph as one character and JavaScript as two, so every span after one landed a unit
  short: half of שחרית marked, the other half of the mark on the time beside it. Every
  offset that ships to a page now goes through `js_span`.

### Removed
- Dark mode, on every page. targum has one look, and it is light: the second palette, the
  switch in the bar, in the account's sheet and on the public pages, and the script that
  stamped the choice are gone, and a browser that prefers dark gets the same page as any
  other. The front door had been light-only since 2026-09-16; this is the rest. An
  inverted ink block, a film's letterbox and the favicon's own switch for a dark tab
  strip are not dark mode and stay. Readers built before this still carry the old theme
  until the shelf is rendered again (design.md §12, targum-internal#333).

## [0.2.0.0] - 2026-09-01

### Added
- The Torah can be read by portion, not only by chapter. The fifty-four weekly readings
  are one ordered collection on the shelf — פרשות השבוע, בראשית to וזאת הברכה, in the
  order of the year — beside the five books, which stay exactly as they were: two doors
  onto the same text. `targum parasha entries` emits the collection with the portions and
  `--write` merges it, rewriting the member list and keeping a blurb somebody edited;
  `deploy/ship-parasha.sh` runs the merge and carries the catalogue, so the live shelf
  cannot fall out of step with the corpus again. A Torah book's contents page groups its
  chapters under the portion each falls in, with the portion's name linking to its own
  first verse — נח to Genesis 6:9, in the file that holds chapter 6 — and a chapter two
  portions share listed once, under the one it starts in. Every portion page carries the
  reading before it and the reading after it, wrapping from וזאת הברכה back to בראשית the
  way the year does. Read off the corpus index at build time, so a reader still fetches
  nothing, and a machine with no corpus built renders every page as it did before
  (targum-internal#145).
- A verse answers to its address. Every verse of a Tanakh targum carries its number in
  the margin, the way a printed edition sets it, and its row is `#2:1` — chapter and
  verse, which is how every learner of a Biblical text locates a line — so a link to
  Ruth 2:1 opens on Ruth 2:1, in the scrolling reader and in pages alike. The number is a
  link to its own verse, so the address bar carries it and a reader can hand it on; the
  contents page sends `index.html#2:1` on to whichever file holds chapter 2, which is not
  always the second. Sefaria's `Ruth.2.1` is read as the same address (targum-internal#28).
- The Hebrew Bible is read rather than predicted. Scripture on the shelf takes its prefix
  divisions, dictionary forms and morphology from the Open Scriptures Hebrew Bible — hand
  tagging, CC BY 4.0, over a public domain text — instead of from a model guessing at a
  register it was not trained on. `targum models fetch scripture` brings it down; a verse
  the tagging cannot line up falls back to the annotator, as does everything that is not
  scripture. Measured over Ruth, 44% of dictionary forms change: `ויהי` was `ויה`, which is
  not a word, and is `היה`; `בניו` was `ניו` and is `בן`; `אשתו` was `איש` and is `אשה`.
- `targum licences` — what the corpus is under, and what may leave it. Each source already
  recorded a licence; what that licence *allows* is now computed rather than remembered,
  in `licensing.py`, and reported by standing: free, owed, closed, unknown. A source with
  nothing written down is unknown and never free, because an unchecked licence is not an
  absent one. Two verdicts the module exists to get right: ShareAlike is sellable and not
  keepable, and NonCommercial is the term that actually closes a door.
- `deploy/ship-daily.sh`, which carries the window to the box. Nightly, unlike the
  parasha's: the window rolls, and a stale box says "today" over the wrong day.
- `TARGUM_INDEX_DAILY`, a switch of its own for the learning cycles. They are not
  offered to search engines until it is set, and setting `TARGUM_INDEX_PARASHA` does not
  reach them: a corpus of fifty-four fixed readings and four pages that change nightly
  become ready to be found at different times.
- Daily learning, at four addresses: `/mishna-yomi`, `/nach-yomi`, `/tanakh-yomi` and
  `/tehillim`. Each shows what its cycle reads today, with the reading itself on the page
  — cut out of the texts already on the shelf, so the translation, the word cards and the
  vowels come with it and a day costs nothing. `targum daily build` rolls the window
  forward and is safe to run nightly from a cron.
- The cycles are data, not four modules: Hebcal answers for all thirteen in one call, and
  what differs between them is only how a reference names a place on the shelf. The nine
  it publishes that targum cannot serve are named on the page rather than left out —
  Daf Yomi and the Yerushalmi are a licence wall, not an oversight.
- The Tanakh is complete. Jeremiah, Ezekiel, Hosea, Joel, Amos, Micah, Nehemiah and both
  books of Chronicles, on the accented Hebrew beside JPS 1917, both public domain. Thirty
  books became thirty-nine, and Nach Yomi can walk all of them.
- Every text page says what it is about in JSON-LD, and calls itself a book rather than
  a website. Four hundred pages about four hundred books looked to a machine like four
  hundred pages. `author` is deliberately absent where the byline names a division rather
  than a person — `Ketuvim · Ruth` is not somebody — and what a text belongs to is said
  off the collections instead.
- Opening lines for two hundred and thirty texts, up from a hundred and four. Eighty-four
  of them had gone up with no Hebrew on their public page at all.
- The Mishnah, whole: all sixty-three tractates, 524 chapters, 4,187 mishnayot, in Torat
  Emet's pointed public-domain text beside Joshua Kulp's CC-BY English. Every tractate
  pairs by number at full confidence and not one mishnah is untranslated. Read as six
  sedarim on the shelf. Nothing was bought from a model.
- Collections: several texts the library meets as one row, opening where they stand.
  Three hundred and fifty-two rows is not a shelf anybody browses — the Mishneh Torah was
  thirteen rows of `הלכות …` and Berdichevsky thirty-nine stories. Nineteen of them now
  cover three hundred and thirty-three texts, and the list is thirty-six rows. It stays
  one list: a collection is built out of what survived the filters, sorts on its own
  totals beside the texts, and a search opens what it found. See design.md §12.
- Five registers instead of two, oldest to newest: Biblical, Rabbinic, Medieval, Revival,
  Modern. A hundred and fifty-nine entries filed "Modern" were written between 1853 and
  1930, and a reader who filtered for the Hebrew they could read was being handed Gnessin.
- Twenty-one texts of the Beit Midrash shelf, all read beside a translation somebody
  published and none of them costing a model anything: thirteen sections of the Mishneh
  Torah, the five ma'amarim of the Kuzari in Ibn Tibbon's Hebrew, and the weekday siddur
  in all three of its services. They are the first entries to carry the `judaica` tag,
  which until now was a vocabulary with nothing in it.
- Sefaria ingest reads anything shaped like chapters and verses, not only the Tanakh. A
  section of the Mishneh Torah is chapters of halakhot and pairs with its translation the
  same way a book of the Tanakh does — by number, at full confidence, for nothing.
- `siddur:` — a fetcher for the Sefaria indexes that are trees rather than books. The API
  refuses any reference above a leaf, so a service is walked and assembled from its
  hundred-odd leaves, and both languages are fetched for every one of them so that a leaf
  only one side has is dropped from both.
- Wikisource ingest drops the wiki's link rows from the top of a page as well as the
  bottom. A volume of a multi-part work opens with an edition picker and a contents row,
  and `drop_trailing_navigation` never saw them: they sit under no heading at all.
- A publisher's footnotes are dropped rather than glued into the sentence they annotate.
  Metsudah's siddur prints its commentary inline, and it is three times the words of the
  prayer.
- Video import: `targum build <youtube-url>` fetches a YouTube video with yt-dlp
  (CLI only, single videos, capped at 480p and 4 GB) and runs it through the same
  transcription and translation pipeline as audio. Direct links to video files and
  uploaded video files (mp4, m4v, mov, webm, mkv) work the same way.
- A video panel in the reader: off by default, toggled from the toolbar, showing the
  part's picture in a corner card while the existing player strip stays the transport.
  The picture is a sidecar file beside the reader — never inlined, never fetched from
  any network — and a reader folder copied without it degrades to the audio reader.
- The server streams video with Range requests, revalidation, and a response
  deadline; hosted uploads accept video suffixes (4 GB per file against one 8 GB
  media quota).
- Read-aloud recordings for prose: an external reading (a LibriVox book) can be
  attached to a text, force-aligned once, and cut into one part per section with
  word-level timings; the reader gets per-line playback and word clocks.
- The weekly landing page names the outlets its reporting cites, in their own marks.
- `/parasha`, the week's Torah portion, with the reading itself on the page. The corpus
  is fixed rather than generated: the fifty-four portions are cut once from the Tanakh
  already on the shelf — translation, word cards and vowels carried across with the
  segment ids, so a build costs nothing and fetches no text — and a calendar decides
  which one this Shabbat is. Doubled weeks, festival Shabbatot, and the weeks Israel and
  the diaspora read different portions are all handled, off Hebcal's leyning data.
- The seven aliyot are the reader's seven sections, so a portion opens on ראשון and the
  pager walks the reading the way it is called up. Every portion also has an address of
  its own and a place on the shelf, so a link to one keeps working after the week it was
  this week's.
- Scripture ships a third form of its text: the vowels with the chanting marks taken
  off, on its own two-position control (`a`, or the ⋯ menu). The te'amim are the point
  for somebody preparing to leyn and noise on top of the vowels for somebody still
  learning to read, and both are the same page. Every text without cantillation is
  untouched — two cells, one switch. See design.md §12.
- Chanted readings from PocketTorah (CC BY-SA, Ashkenazi trope), force-aligned so every
  verse knows its own second of the recording. A doubled week has no recording of its
  own, so its two halves are joined and re-cut where *that* week's aliyot actually fall.
- `--video/--no-video` on `targum build`, and a yt-dlp preflight check.
- `LICENSING.md`, naming the whole dependency supply chain and the two pieces of it
  that are licensed NonCommercial: the forced aligner behind the `speech-align` extra,
  and Stanza's Hebrew models through the treebank they are trained on. The AGPL
  promises a recipient commercial freedom that was not ours to grant over those two,
  so the file says so rather than letting somebody find out downstream.
- `CONTRIBUTING.md` and `DCO`. Contributions are signed off, and the sign-off also
  grants a sublicensing right — without it a single merged pull request would freeze
  the licence permanently, and the honest consequence of that would be accepting no
  outside contributions at all. Everything already published under the AGPL stays
  there, irrevocably, and the page says so.

### Changed
- Your Progress shades each day of the twelve-week strip by how much vocabulary was
  marked on it, on the same five-step ramp the about page's calendar uses. It was a
  two-state strip — read or not — which said you turned up and nothing else. Scaled to
  the busiest day on screen rather than to all time, so a first week of enthusiasm does
  not flatten every week after it; a day read with nothing marked keeps the faintest
  green rather than going grey.
- A biblical reader says, once in the keys panel, that its dictionary forms are the less
  reliable ones: the analyser is trained on modern unpointed Hebrew, so waw-consecutive,
  pausal and archaic forms are sometimes read wrongly on a card. It names the effect and
  not the library, and a modern text is not warned, because there it is not true enough
  to be worth the doubt.
- design.md §10 now bans ritual objects **in the identity** only. A page about the week's
  Torah portion is a content surface, and refusing it a picture of the thing it is about
  was the rule doing a job it was never written for. §12 records the new rule and its
  conditions, and the parasha hero is a photograph of a scroll beside the words.
- The serve policy's `media-src` gains `'self'` for the video sidecars
  (design.md §12, "a reader that carries moving pictures").
- Hosted pastes of YouTube links are refused by name with a pointer at the CLI.
- `pyproject.toml` states its licence as an SPDX string with `license-files`, which is
  the current PEP 639 spelling; the table form it used is deprecated.

### Fixed
- One spelling per word. A dictionary form is a vocabulary key, so two spellings of one
  word were two entries, two counts and two things to mark known. Ten pairs fold now —
  `כול` onto `כל`, `שמיים` onto `שמים`, `דויד` onto `דוד` — each one measured, checked
  against written frequency and confirmed by a reader. The pairs a reader refused are
  written down beside them, because `בת` and `בית` differ by one letter too, and so do
  `אחות` and `אחת`.
- A first build on a fresh box says what it is waiting for. Stanza fetches a few hundred
  megabytes the first time a language is used, and the page held whatever line it had
  printed before — "Finding each word's dictionary form…" — for the whole of it. A line
  that has not moved in four minutes reads as a hang, and the reader closes a tab on a
  build that was working. It now says which language model is being fetched, and that it
  happens once.
- A parasha asked for by name no longer titles itself "this week's parasha". Fifty-three
  of the fifty-four were saying it, in the tag a search engine weighs most, on a page
  whose argument is that every portion name is its own query. The headline had already
  been corrected; the title had not, and the test guarding the headline could not fail on
  it — the title is lower case where the headline is capitalised, and the apostrophe is
  written `&#39;`. A named portion now carries its chapter range instead, which differs
  for all fifty-four.
- The Wikisource fetcher drops a section the page labels as the vowel-less copy of a work
  it also carries pointed. The Bialik page was ingested as ten blocks — the poem, then a
  partial bare copy of it — and both were segmented, priced, translated, pointed and
  glossed, so the poem was paid for twice. It is four blocks now. Matched on the wiki's
  own heading rather than on the letters, because pointed Hebrew is written defectively
  and bare Hebrew is written full: the same line is צִפֹּרָה and ציפור, so the two copies
  never were the same string.
- Four of the fifty-four portions had no address. Matot, Masei, Nitzavim and Vayeilech
  were missing from the shelf, so `/parasha/nitzavim` was a 404 in the week Nitzavim is
  read. The corpus was enumerated from the same two-year window the pointer uses, and a
  pair doubled on both schedules across both years is never read on its own, so it was
  never cut. The corpus now walks nineteen years — the Metonic cycle, after which the
  calendar repeats — while the pointer still walks two. Fifty for years; fifty-four now.
- A failed video transcode no longer leaves a truncated file that later builds
  trust; a re-cut part is copied beside the reader atomically.
- Recording folder slugs hash only genuinely non-ASCII sources, so ASCII sources
  with underscores keep the folders they already have.
- `targum sources` and the "Supported:" hint shown when a file cannot be read both
  list the video formats. Neither had, since video import landed: the suffix set was
  added and its two consumers were not.
- The comment above the reader's range handling claimed If-Range was deliberately not
  honoured while the code fourteen lines below honoured it. The comment was written
  for an earlier design; the branch it guards now has tests for both halves.
- The video panel's close button gets the invisible 44px hit box on a touch screen
  that every comparable control already had. The panel floats over the text, so a tap
  that missed it opened a gloss card instead.
