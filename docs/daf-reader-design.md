# The daf, targum's way — design for phase 1 (targum-internal#775)

Decided by David 2026-12-01 and built for Berakhot 2a–2b in the real reader
(`builder.is_daf`, `assets/daf.js`). Screenshots are in the PR. Most of this is settled already in design.md §12,
"The daf is the Gemara, with its commentaries beside it" and "Aramaic's lenses" (both
2026-10-25). This says how phase 1 meets them and where it has to depart.

## What it is for

A learner who knows some Hebrew reads a real amud. Every word teaches: a Gemara word goes
to the Aramaic list, and a Mishnah, Rashi or Tosafot word goes to the Hebrew list. The
page explains a line when asked, with Steinsaltz, and shows the argument's moves when
asked. talmud.dev shows a daf with notes about it. targum's daf turns reading it into
learning its words.

## The page at desk width (≥ 48rem)

- **The bar:** the amud named in English and Hebrew (Berakhot 2a, ברכות ב.), then two
  switches, Vowels and Moves. Nothing else. Navigation between amudim arrives in phase 2,
  as the reader's own pager.
- **The daf:** the Vilna shape. The Mishnah and Gemara run down the centre, Rashi on
  the inner side, Tosafot on the outer, and the text wraps under the margins when they
  end. It's laid out by `daf-renderer` (below) in targum's own reading face, carried in
  the page. The centre is 17px on 31px leading. The margins are 12.5px, the size of the
  printed page's commentaries.
  - This scales the commentaries below the Gemara. design.md says never scale Hebrew
    below Latin, which this doesn't do: it scales Hebrew below Hebrew, as the printed
    page does. It needs a line in §12 anyway (below).
- **Line numbers:** each segment opens with its number, small, in the chrome face, like a
  verse number. The number is the press that explains the line.
- **The explanation:** pressing a line's number opens a column at the end side, 22rem.
  - It shows Steinsaltz's Hebrew in the reading face, then his English under it, muted as
    a translation is.
  - Previous line and Next line walk through the amud.
  - The line explained takes the raised band. Its comments in the margins take it too.
- **Hover:** a word lifts to the raised band. Hovering a comment puts the raised band on
  the line it comments on. While another line is being explained, it gets a 1px rule
  outline instead, so the band stays on the line being explained (§8).
- **The moves lens** is off until pressed. Then a cue line appears under the bar ("Each
  word lit opens a move of the argument"), and a chip for each move: Source, Question,
  Objection, Answer, Verdict. One move at a time, as "Aramaic's lenses" asks. Its words
  take the iris wash and dotted underline. Only the term is lit, never the clause after
  it.
- **Credits:** at the foot, per licence (below).

## The page at phone width (< 48rem)

As "The daf is the Gemara" asks:
- **The Gemara is the spine:** one column, the centre's text, with its line numbers.
- **Comments:** a line with comments ends with a quiet mark on its own line, aligned to the
  end ("3 comments"). Pressing it opens a sheet over the page with that line's Rashi, then
  its Tosafot. Every word in the sheet still opens its card.
- **Explanation:** pressing a line's number opens the same sheet with Steinsaltz first.
- **The card:** a word's card covers the foot of the page and doesn't move it (2026-09-03).

## What a tap does

| Tapped | Card | List |
|---|---|---|
| A Gemara word | Aramaic card: the word, its dictionary form where it differs, its meaning, the one-letter words on its front (ד־, ו־), an abbreviation written out, the move it makes if it opens one | Aramaic |
| A word inside ״…״ in the Gemara (a verse, the Mishnah quoted) | Hebrew card | Hebrew |
| A Mishnah, Rashi or Tosafot word | Hebrew card | Hebrew |

The card's one accent is Save. It says which list the word goes to ("to your Aramaic
words"). This matches "One page, two cards, no switch".

The prototype tells Hebrew from Aramaic by a rule: the Mishnah until the Gemara's print
head, then quotation marks. A built daf uses that rule plus #771's `HEBREW_IN_TALMUD` for
baraitot.

## Where the meanings come from — the gap the prototype found

On Berakhot 2a, targum's Aramaic hand table glosses **12 of the Gemara's 115 words**. The
table was built from Onkelos, and Talmudic words (היכא, קאי, מאי, שנא, תנא as a noun) aren't
in it. The argument-term table catches 10 moves and the abbreviation table 28 forms. So
the Aramaic card is mostly empty on a real daf until there's a Talmudic Aramaic source.
That's the first thing phase 1 needs, and it's David's call (below). Options:

1. **Steinsaltz's own word-for-word English.** The William Davidson English sets the
   literal translation of each Aramaic phrase in bold, inside the explanation. Aligning a
   bold span to its Aramaic words gives a meaning for each word in context. It's
   Orthodox, already licensed (CC BY-NC) and already fetched. It's not a dictionary:
   one bold span often covers several words. It's done by rule, plus a hand table for the
   commonest misses.
2. **Jastrow's dictionary** (1903, public domain, on Sefaria). It's thorough, and keyed
   by headword, so it needs the same lemmatising the hand table does. Whether it counts as
   an Orthodox source under the 2026-12-01 rule is David's call: Marcus Jastrow was a
   rabbi of the historical school.
3. **Grow the hand table by hand** from Berakhot's frequency list. This is ling-arc's
   work, slow, and the most accurate.

The recommendation is 1, with 3 for the 300 commonest Talmudic forms.

A Hebrew word's card in a built daf gets its meaning from the Hebrew annotator (DICTA)
and Klein's dictionary (targum#1393), like any Hebrew text. The prototype doesn't run
DICTA, so its Hebrew cards say so.

## Rashi and Tosafot linked to their words

Sefaria addresses each comment by the Gemara segment it's on (`Rashi on Berakhot
2a:1:2`), so a comment links to its line with no guessing. The dibbur hamatchil, its
opening words up to the dash, is set bold. In phase 1 a comment lights its line. Lighting
the exact words its opening quotes is a matching problem: the dibbur is unpointed and
often abbreviated (וכו׳). It comes in phase 2, by rule (the longest run of the dibbur's
letters in the line), and lights the line where the match fails.

## Vowels

The source is the William Davidson Edition's **vocalized** Gemara, and the Vowels switch
writes it unpointed, as printed. design.md (2026-10-25) says "The Gemara is unpointed, as
it was printed". That was written while the only pointed Gemara was out of reach under
its licence. Now that the commons takes CC BY-NC, the pointed edition is an option. That
choice is David's (below). The pointing and punctuation are the edition's, not a model's.

## Credits

At the foot of the daf, and on its public page:
- **The Gemara (vocalized) and the explanation (English and Hebrew):** the William
  Davidson Edition (Koren Noé Talmud, with commentary by Rabbi Adin Even-Israel
  Steinsaltz), via Sefaria, CC BY-NC 4.0, linked.
- **Rashi and Tosafot:** the Vilna Edition, via Sefaria, public domain.
- **The layout:** daf-renderer by Dan Jutan and Shaun Regenbaum, MIT. Its licence text is
  vendored beside it.
- **Aramaic meanings, abbreviations and argument terms:** targum's own tables.

## What is AI, and how it's labelled (phase 3 only)

Nothing on the phase 1 or 2 page is written by a model. Where David agrees a machine note
is useful (phase 3, for example a one-paragraph overview of an amud built only from
Steinsaltz), it:
- stands apart from the text, in the explanation column;
- is headed "Written by a machine from Steinsaltz's explanation";
- is never shown as Rashi's, Tosafot's or Steinsaltz's own words.

Aramaic is never written by a model.

## daf-renderer

- **Source:** github.com/TalmudLab/daf-renderer, v1.1.4 (commit b2818ad, 2021-06-14). It's
  the library talmud.dev depends on (`"daf-renderer": "^1.1.4"`).
- **Licence:** MIT, © 2020 Dan Jutan and Shaun Regenbaum. It can sit inside the AGPL
  with its notice kept. Vendored at `src/targum/render/assets/vendor/daf-renderer/` with
  its LICENSE.
- **How it lays out:** from text, not positions. It takes three HTML strings (centre,
  inner, outer) and an amud side, measures the rendered text, and inserts floated
  "spacers" so the three bodies wrap around each other in the Vilna shape. It isn't a
  facsimile: line breaks are the browser's, which "The daf is the Gemara" accepts ("a
  wrong line break costs a learner nothing").
- **Size:** the minified build is 15.7 kB, with no dependencies.
- **Origins:** none. There's no fetch, XHR or URL in the build. Its own Vilna and Rashi
  fonts aren't used: targum's reading face is passed in, and it's carried in the page.
- **Caveats:**
  - It re-measures on every render, so the page redraws on resize and when the
    explanation column opens. It must wait for the faces to load.
  - It ignores the comment-beside-its-passage rule. The margins flow in order, as
    printed, not aligned to their line. That conflicts with design.md's "each beside the
    passage it comments on" (below).

## What design.md would need (§12 entries)

1. **The daf may carry the William Davidson vocalized Gemara**, if David chooses it,
   amending "The Gemara is unpointed" and "The daf is still public domain only" in
   "Texts under CC BY-NC" (2026-12-01).
2. **The commentaries flow as printed at desk width**, not each pinned beside its
   passage, with the line link (hover and the explanation's band) standing in for
   adjacency. This amends "each beside the passage it comments on". The alternative is
   to keep the rule and not use daf-renderer's flow.
3. **The commentaries are set smaller than the Gemara**, as on the printed page. This is
   Hebrew below Hebrew, never Hebrew below Latin.
4. **The explanation column**, with Steinsaltz, explaining one line at a time, opened from
   the line's number.

## David's calls (2026-12-01, recorded on #775)

1. **Aramaic meanings:** Steinsaltz's bold literal spans read by rule, plus a hand table
   for the commonest misses; no model writes meanings. Built: `annotate/talmud_meanings`.
2. **Pointed by default**, with the vowels switch to unpoint it. Built: the daf's Gemara is
   vocalized from its own edition only.
3. **Margins flow as printed** with daf-renderer; tapping a comment lights the Gemara
   words it explains. Built: `assets/daf.js`.
4. **Steinsaltz** in a side column on a desk and a sheet on a phone. Built.

The §12 entry is "The daf is laid out as Vilna printed it, with Steinsaltz beside each
line" (2026-12-01).

## Estimate

- **Phase 1:** Berakhot 2a–2b in the real reader, built through the pipeline, with real
  cards, Save into the lists, the moves lens and credits. About 3–4 days, plus the
  Aramaic meanings source: about 2 days for Steinsaltz's bold spans, or ling-arc's time
  for the hand table.
- **Phase 2:** all of Berakhot (64 dapim), with the pager, progress, the "known on this
  daf" share and dibbur-to-words lighting. About 3–5 more days. Building it costs
  nothing: the texts are published, and the Hebrew annotator runs on the box. That's
  about 1 text a minute, so about 2 hours for Berakhot's commentaries, scheduled.
